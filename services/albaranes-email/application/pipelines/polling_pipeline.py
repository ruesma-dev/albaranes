# application/pipelines/polling_pipeline.py
"""Loop de polling. sv1 detecta correos nuevos y delega TODO el
procesamiento al orquestador (sv7). sv1 ya no llama a sv2 ni a sv3.

Flujo (run_once):
  1. Lista mensajes no leídos con adjuntos del SOURCE_FOLDER vía Graph.
  2. Para cada mensaje:
     a. Lista adjuntos y los clasifica en UNA pasada, en el orden de Graph:
        - correo adjunto (``message/rfc822``, item o file, no inline, no
          reference, bajo el límite; F-054 R1-R2). Uno de tipo correo
          descartado no se trata como directo;
        - directo: la regla de siempre (descarta inline, item, reference
          y los que exceden el límite; ningún filtro de tipo, R3).
     b'. Si hay alguno, pide UNA vez el asunto y la parte única del cuerpo
         del correo EXTERIOR y construye el contexto (F-048, R2-R5). Si
         falla, se sigue sin contexto: no es motivo para ir a 'Errores'.
     c. Para cada adjunto, en orden:
        - directo: descarga sus bytes vía Graph;
        - correo adjunto: descarga su MIME (``$value``) y el extractor
          inyectado saca sus PDF e imágenes válidas (5 niveles, todo o
          nada); cada documento interior bajo el límite sigue el camino
          del directo con ``correo_adjunto_id``/``_nivel`` en el meta.
        Camino del directo:
        i.   Si es PDF, lo divide por páginas (cada página es un evento
             independiente — la idempotencia evita procesar dos veces lo
             mismo). Con la segmentación (F-074, bloque A) inyectada, un
             PDF de 2+ páginas se entrega en un documento por GRUPO de
             páginas (un albarán) según la IA; si la IA falla o responde
             mal, por páginas como siempre.
        ii.  Calcula sha256 del fichero y de cada página (o grupo).
        iii. Lo entrega al intake (dedup, blob ``input/``, q-extraccion).
     c'. F-074, bloque B (``SEGMENTACION_CORREO_ENABLED``, apagado por
         defecto): en vez de c., dos fases. Recoger: se descargan todos los
         adjuntos y los PDF, JPEG y PNG forman unidades (los directos, una;
         cada correo adjunto, otra con sus documentos de nivel 1); lo demás
         va por c. en ese momento. Entregar: una segmentación por unidad de
         2+ candidatos con el PDF de todas sus páginas, y un documento por
         grupo (unido si junta ficheros). Si algo falla, cada candidato va
         por c. (bloque A). Nunca se junta entre unidades.
     d. Mueve el email a:
        - 'Procesados' si nada falló (descarga, extracción, troceo, intake,
          tope de anidamiento) y al menos una página fue aceptada
          (accepted=true, incluso si duplicate=true).
        - 'Errores' en otro caso, o si no había nada que procesar. Un
          correo adjunto sin documentos válidos no es fallo (WARNING).

Notas:
  - La idempotencia la garantiza sv7 (correlation_key UNIQUE):
    `email:{message_id}:{page_sha256}`. Si sv1 reenvía el mismo evento,
    sv7 devuelve duplicate=true sin reabrir el workflow.
  - sv7 responde 202 inmediatamente y procesa en BackgroundTask.
  - El loop es síncrono (bloqueante) — un error en una página no impide
    procesar el siguiente adjunto/email; solo afecta al move final.
"""
from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import NamedTuple

from application.services.segmentacion_service import (
    ORIGEN_IA,
    ORIGEN_IA_CORREO,
    DecisionSegmentacion,
    SegmentacionService,
    texto_cortes,
    texto_rangos,
)
from domain.models.email_models import DocumentoInterior, EmailAttachment, EmailMessage
from domain.models.segmentacion import FicheroUnidad
from domain.models.unidad_correo import (
    Candidato,
    Entrega,
    es_mime_candidato,
    planificar_entregas,
)
from domain.ports.extractor_correo_adjunto import (
    CorreoAdjuntoIlegible,
    ExtractorCorreoAdjunto,
)
from domain.ports.mailbox_client import MailboxClient
from domain.ports.orchestrator_port import OrchestratorClient, OrchestratorError
from infrastructure.document.pdf_page_splitter import (
    PdfPageSplitter,
    PreparedDocument,
)
from infrastructure.document.union_documentos import UnionDocumentos
from ruesma_comun.correo import (
    MAX_CARACTERES_DEFECTO,
    ContextoCorreo,
    construir_contexto_correo,
)
from ruesma_comun.mime import detectar_mime, nombre_coherente, normalizar_mime

logger = logging.getLogger(__name__)


_ODATA_REFERENCE = "#microsoft.graph.referenceAttachment"

# Tipos de adjunto que vienen en Graph y NO son archivos reales que
# queramos procesar como directos (referencias a otros items, mensajes
# embebidos…). Un itemAttachment de tipo correo NO llega aquí: lo abre la
# rama de correos adjuntos (F-054).
_NON_FILE_ODATA_TYPES = frozenset({
    "#microsoft.graph.itemAttachment",
    _ODATA_REFERENCE,
})

# ``contentType`` de Graph de un correo adjunto (F-054, R1).
_CONTENT_TYPE_CORREO = "message/rfc822"
_CONTENT_TYPE_PDF = "application/pdf"


class _ResultadoAdjunto(NamedTuple):
    """Lo que deja un adjunto (directo o correo adjunto) para R21."""

    ok: bool
    paginas_aceptadas: int


def _es_tipo_correo(att: EmailAttachment) -> bool:
    """El adjunto es de tipo correo (``message/rfc822``, sin mayúsculas)."""
    return (att.content_type or "").lower() == _CONTENT_TYPE_CORREO


# F-113: el MIME declarado, en el meta, cuando el real es otro (R14).
_CLAVE_DECLARADO = "attachment_content_type_declarado"

# F-074, bloque B: la unidad de los directos del correo (D13).
_UNIDAD_EXTERIOR = "exterior"


class _Pendiente(NamedTuple):
    """Un candidato ya descargado, con su nombre y MIME DECLARADOS: F-113 se
    aplica una sola vez, al ingerirlo o al entregarlo (§9.1)."""

    att_id: str
    nombre: str
    content_type: str
    file_bytes: bytes
    extra_meta: dict | None


@dataclass
class _Unidad:
    """Una unidad de correo mientras se recoge: ``exterior`` o el id del
    correo adjunto. ``incompleta`` si falló la descarga de un directo (D15)."""

    etiqueta: str
    pendientes: list[_Pendiente] = field(default_factory=list)
    incompleta: bool = False


def _es_candidato(pendiente: _Pendiente) -> bool:
    """PDF, JPEG o PNG por su MIME real (D14), sin log."""
    real = detectar_mime(pendiente.file_bytes, declarado=pendiente.content_type, nombre=pendiente.nombre)
    return es_mime_candidato(real)


def _texto_entregas(entregas: tuple[Entrega, ...]) -> str:
    """R39: ``1-2[c1],3-5[c2+c3]``; los candidatos, numerados desde 1 en el
    orden de la unidad (nunca sus nombres)."""
    partes = []
    for entrega in entregas:
        indices = sorted({indice for indice, _, _ in entrega.tramos})
        candidatos = "+".join(f"c{indice + 1}" for indice in indices)
        partes.append(f"{texto_rangos(((entrega.desde, entrega.hasta),))}[{candidatos}]")
    return ",".join(partes)


def _a_candidato(pendiente: _Pendiente, union: UnionDocumentos) -> Candidato:
    """El ``Candidato`` del dominio, con su sha256 y sus páginas (lanza si el
    PDF no se lee)."""
    base = Candidato(
        att_id=pendiente.att_id,
        nombre=pendiente.nombre,
        content_type=pendiente.content_type,
        file_bytes=pendiente.file_bytes,
        sha256=hashlib.sha256(pendiente.file_bytes).hexdigest(),
        paginas=1,
        extra_meta=pendiente.extra_meta,
    )
    return replace(base, paginas=union.paginas(base))


class PollingPipeline:
    """Pipeline principal del sv1.

    ``extractor_correo`` (F-054) es obligatorio: lo construye ``main.py``
    y el pipeline solo conoce su puerto (R27).

    ``segmentacion`` (F-074, bloque A) es opcional: ``None`` (por defecto)
    trocea exactamente como siempre (R11).

    ``union`` y ``segmentacion_correo`` (F-074, bloque B): con los dos y la
    segmentación, los candidatos de una unidad de correo se segmentan juntos
    (R29); si falta cualquiera, solo el bloque A (R37).
    """

    def __init__(
        self,
        *,
        mailbox: MailboxClient,
        orchestrator: OrchestratorClient,
        pdf_splitter: PdfPageSplitter,
        extractor_correo: ExtractorCorreoAdjunto,
        correo_max_caracteres: int = MAX_CARACTERES_DEFECTO,
        segmentacion: SegmentacionService | None = None,
        union: UnionDocumentos | None = None,
        segmentacion_correo: bool = False,
    ) -> None:
        self._mailbox = mailbox
        self._orchestrator = orchestrator
        self._splitter = pdf_splitter
        self._extractor_correo = extractor_correo
        self._correo_max_caracteres = correo_max_caracteres
        self._segmentacion = segmentacion
        self._union = union
        self._segmentacion_correo = segmentacion_correo

    # ----------------------------------------------------------- #
    # Bucle infinito (lo invoca main.py).
    # ----------------------------------------------------------- #
    def run_forever(self, settings) -> None:
        """Polling con sleep entre iteraciones. Se rompe solo con
        SIGINT/SIGTERM (uvicorn no aplica aquí: sv1 no es API)."""
        # Pre-checks: el folder fuente debe ser accesible y los
        # destinos de Procesados/Errores deben existir (los crea si
        # no existen). Hacerlo al arranque evita errores tardíos.
        self._mailbox.assert_folder_accessible(
            settings.mailbox_address,
            settings.source_folder,
        )
        processed_folder_id = self._mailbox.ensure_folder(
            settings.mailbox_address,
            settings.folder_procesados,
        )
        errors_folder_id = self._mailbox.ensure_folder(
            settings.mailbox_address,
            settings.folder_errores,
        )

        logger.info(
            "Pre-checks OK. procesados_id=%s errores_id=%s",
            processed_folder_id,
            errors_folder_id,
        )

        max_attachment_bytes = settings.max_attachment_mb * 1024 * 1024

        while True:
            try:
                self.run_once(
                    mailbox=settings.mailbox_address,
                    source_folder=settings.source_folder,
                    processed_folder_id=processed_folder_id,
                    errors_folder_id=errors_folder_id,
                    top=settings.max_emails,
                    max_attachment_bytes=max_attachment_bytes,
                )
            except Exception:
                # Cualquier excepción no controlada: log y seguimos.
                # El sistema debe ser resiliente a errores transitorios
                # de Graph o del orquestador.
                logger.exception("error en run_once, continuando…")

            time.sleep(settings.poll_interval_s)

    # ----------------------------------------------------------- #
    # Una iteración del polling (testeable, sin sleep).
    # ----------------------------------------------------------- #
    def run_once(
        self,
        *,
        mailbox: str,
        source_folder: str,
        processed_folder_id: str,
        errors_folder_id: str,
        top: int,
        max_attachment_bytes: int,
    ) -> None:
        messages = self._mailbox.list_unread_with_attachments(
            mailbox=mailbox,
            folder=source_folder,
            top=top,
        )
        if not messages:
            logger.debug("sin mensajes nuevos")
            return

        logger.info("polling: %d mensaje(s) con adjuntos", len(messages))
        for msg in messages:
            try:
                self._process_message(
                    msg=msg,
                    mailbox=mailbox,
                    processed_folder_id=processed_folder_id,
                    errors_folder_id=errors_folder_id,
                    max_attachment_bytes=max_attachment_bytes,
                )
            except Exception:
                # Salvavidas por mensaje: si uno falla, los demás siguen.
                logger.exception(
                    "msg=%s error inesperado, intentando mover a Errores",
                    msg.id,
                )
                self._safe_move(
                    mailbox=mailbox,
                    message_id=msg.id,
                    target_folder_id=errors_folder_id,
                )

    # ----------------------------------------------------------- #
    # Procesamiento de un mensaje individual.
    # ----------------------------------------------------------- #
    def _process_message(
        self,
        *,
        msg: EmailMessage,
        mailbox: str,
        processed_folder_id: str,
        errors_folder_id: str,
        max_attachment_bytes: int,
    ) -> None:
        logger.info(
            "msg=%s subject=%r sender=%s received=%s",
            msg.id,
            msg.subject,
            msg.sender,
            msg.received_datetime,
        )

        attachments = self._mailbox.list_attachments(
            mailbox=mailbox,
            message_id=msg.id,
        )

        # UNA pasada en el orden de Graph (F-054, R20): cada adjunto es un
        # correo adjunto elegible, un adjunto de tipo correo descartado
        # (R2: no cae a la regla de los directos) o un candidato a directo
        # con la regla de siempre (R3).
        a_procesar: list[tuple[bool, EmailAttachment]] = []
        for att in attachments:
            if _es_tipo_correo(att):
                if self._es_correo_adjunto(att, max_attachment_bytes):
                    a_procesar.append((True, att))
                continue
            if self._is_eligible(att, max_attachment_bytes):
                a_procesar.append((False, att))

        if not a_procesar:
            logger.warning(
                "msg=%s sin adjuntos elegibles: ni directos ni correos adjuntos (total=%d) → Errores",
                msg.id,
                len(attachments),
            )
            self._safe_move(
                mailbox=mailbox,
                message_id=msg.id,
                target_folder_id=errors_folder_id,
            )
            return

        # UNA petición por mensaje: el mismo contexto va a todas las
        # páginas de todos sus adjuntos (F-048, R6), también a las de los
        # documentos de un correo adjunto: el del EXTERIOR (F-054, R17).
        contexto = self._contexto_del_correo(msg=msg, mailbox=mailbox)

        resultados: list[_ResultadoAdjunto] = []
        if self._bloque_b_activo:
            # F-074, bloque B: recoger y después entregar por unidades (§9.1).
            resultados = self._procesar_por_unidades(
                msg=msg,
                a_procesar=a_procesar,
                mailbox=mailbox,
                contexto=contexto,
                max_attachment_bytes=max_attachment_bytes,
            )
        else:
            for es_correo, att in a_procesar:
                if es_correo:
                    resultado = self._process_correo_adjunto(
                        msg=msg,
                        attachment=att,
                        mailbox=mailbox,
                        contexto=contexto,
                        max_attachment_bytes=max_attachment_bytes,
                    )
                else:
                    resultado = self._process_attachment(
                        msg=msg,
                        attachment=att,
                        mailbox=mailbox,
                        contexto=contexto,
                    )
                resultados.append(resultado)

        # R21: Procesados si y solo si nada falló y entró al menos una página.
        paginas_aceptadas = sum(r.paginas_aceptadas for r in resultados)
        all_ok = all(r.ok for r in resultados) and paginas_aceptadas >= 1
        target = processed_folder_id if all_ok else errors_folder_id
        target_label = "Procesados" if all_ok else "Errores"
        self._safe_move(
            mailbox=mailbox,
            message_id=msg.id,
            target_folder_id=target,
        )
        correos_adjuntos = sum(1 for es_correo, _ in a_procesar if es_correo)
        logger.info(
            "msg=%s movido a %s (directos=%d correos_adjuntos=%d paginas_aceptadas=%d)",
            msg.id,
            target_label,
            len(a_procesar) - correos_adjuntos,
            correos_adjuntos,
            paginas_aceptadas,
        )

    def _process_attachment(
        self,
        *,
        msg: EmailMessage,
        attachment: EmailAttachment,
        mailbox: str,
        contexto: ContextoCorreo | None,
    ) -> _ResultadoAdjunto:
        """Adjunto directo. ``ok`` si TODAS sus páginas se aceptaron."""
        file_bytes = self._descargar_directo(msg=msg, attachment=attachment, mailbox=mailbox)
        if file_bytes is None:
            return _ResultadoAdjunto(ok=False, paginas_aceptadas=0)

        return self._ingerir(
            msg=msg,
            att_id=attachment.id,
            nombre=attachment.name,
            content_type=attachment.content_type,
            file_bytes=file_bytes,
            contexto=contexto,
            extra_meta=None,
        )

    def _descargar_directo(
        self,
        *,
        msg: EmailMessage,
        attachment: EmailAttachment,
        mailbox: str,
    ) -> bytes | None:
        """Bytes de un adjunto directo, o ``None`` si Graph falla (con su log)."""
        logger.info(
            "msg=%s att=%s name=%r type=%s size=%dB",
            msg.id,
            attachment.id,
            attachment.name,
            attachment.content_type,
            attachment.size,
        )

        try:
            return self._mailbox.download_attachment_value(
                mailbox=mailbox,
                message_id=msg.id,
                attachment_id=attachment.id,
            )
        except Exception as exc:
            logger.error(
                "msg=%s att=%s error descarga Graph: %s",
                msg.id,
                attachment.id,
                exc,
            )
            return None

    def _process_correo_adjunto(
        self,
        *,
        msg: EmailMessage,
        attachment: EmailAttachment,
        mailbox: str,
        contexto: ContextoCorreo | None,
        max_attachment_bytes: int,
    ) -> _ResultadoAdjunto:
        """Correo adjunto (F-054): descarga su MIME, saca sus documentos y
        mete cada uno por el camino del directo.

        Nunca se loguea ``attachment.name``: Graph pone ahí el asunto del
        correo interior (R25, DA6).
        """
        documentos = self._documentos_del_correo_adjunto(
            msg=msg,
            attachment=attachment,
            mailbox=mailbox,
            max_attachment_bytes=max_attachment_bytes,
        )
        if isinstance(documentos, _ResultadoAdjunto):
            return documentos

        resultados: list[_ResultadoAdjunto] = []
        for doc in documentos:
            self._log_documento_interior(msg=msg, att_id=attachment.id, doc=doc)
            resultados.append(
                self._ingerir(
                    msg=msg,
                    att_id=attachment.id,
                    nombre=doc.filename,
                    content_type=doc.content_type,
                    file_bytes=doc.file_bytes,
                    contexto=contexto,
                    extra_meta={
                        "correo_adjunto_id": attachment.id,
                        "correo_adjunto_nivel": doc.nivel,
                    },
                )
            )

        return _ResultadoAdjunto(
            ok=all(r.ok for r in resultados),
            paginas_aceptadas=sum(r.paginas_aceptadas for r in resultados),
        )

    def _documentos_del_correo_adjunto(
        self,
        *,
        msg: EmailMessage,
        attachment: EmailAttachment,
        mailbox: str,
        max_attachment_bytes: int,
    ) -> list[DocumentoInterior] | _ResultadoAdjunto:
        """Descarga y extracción de un correo adjunto (F-054), con sus logs.

        Devuelve los documentos interiores bajo el límite o, si no hay nada
        que ingerir, el resultado del correo adjunto tal como hoy: fallo de
        descarga, ilegible o tope de anidamiento (``ok=False``), o sin
        documentos válidos (``ok=True``, R22).
        """
        logger.info(
            "msg=%s att=%s correo adjunto type=%s size=%dB",
            msg.id,
            attachment.id,
            attachment.content_type,
            attachment.size,
        )

        try:
            raw_mime = self._mailbox.download_attachment_value(
                mailbox=mailbox,
                message_id=msg.id,
                attachment_id=attachment.id,
            )
        except Exception as exc:
            # Solo el tipo: el texto del error de Graph podría citar el correo.
            logger.error(
                "msg=%s att=%s error descarga Graph del correo adjunto (%s)",
                msg.id,
                attachment.id,
                type(exc).__name__,
            )
            return _ResultadoAdjunto(ok=False, paginas_aceptadas=0)

        try:
            extraccion = self._extractor_correo.extraer(raw_mime=raw_mime)
        except CorreoAdjuntoIlegible as exc:
            logger.error(
                "msg=%s att=%s correo adjunto ilegible: %s",
                msg.id,
                attachment.id,
                exc,
            )
            return _ResultadoAdjunto(ok=False, paginas_aceptadas=0)

        if extraccion.tope_excedido:
            # R9: todo o nada, tampoco entran los de niveles permitidos.
            logger.error(
                "msg=%s att=%s correo adjunto excede el tope de anidamiento tope=%d:"
                " no se ingiere ningun documento",
                msg.id,
                attachment.id,
                self._extractor_correo.nivel_maximo,
            )
            return _ResultadoAdjunto(ok=False, paginas_aceptadas=0)

        documentos = []
        for doc in extraccion.documentos:
            if max_attachment_bytes > 0 and len(doc.file_bytes) > max_attachment_bytes:
                logger.warning(
                    "msg=%s att=%s documento interior name=%r tamaño %dB excede límite %dB → descartado",
                    msg.id,
                    attachment.id,
                    doc.filename,
                    len(doc.file_bytes),
                    max_attachment_bytes,
                )
                continue
            documentos.append(doc)

        if not documentos:
            # R22: no es un fallo; el destino lo decide R21(c).
            logger.warning(
                "msg=%s att=%s correo adjunto sin ningun documento interior valido (partes_ignoradas=%d)",
                msg.id,
                attachment.id,
                extraccion.partes_ignoradas,
            )
            return _ResultadoAdjunto(ok=True, paginas_aceptadas=0)

        pdfs = sum(1 for doc in documentos if doc.content_type == _CONTENT_TYPE_PDF)
        logger.info(
            "msg=%s att=%s documentos interiores: %d PDF y %d imagen(es), partes_ignoradas=%d",
            msg.id,
            attachment.id,
            pdfs,
            len(documentos) - pdfs,
            extraccion.partes_ignoradas,
        )
        return documentos

    @staticmethod
    def _log_documento_interior(*, msg: EmailMessage, att_id: str, doc: DocumentoInterior) -> None:
        logger.info(
            "msg=%s att=%s documento interior name=%r type=%s nivel=%d size=%dB",
            msg.id,
            att_id,
            doc.filename,
            doc.content_type,
            doc.nivel,
            len(doc.file_bytes),
        )

    # ----------------------------------------------------------- #
    # F-074, bloque B: varios adjuntos del mismo correo (§9).
    # ----------------------------------------------------------- #
    @property
    def _bloque_b_activo(self) -> bool:
        """Con el interruptor, la unión y la segmentación (R37)."""
        return self._segmentacion_correo and self._union is not None and self._segmentacion is not None

    def _procesar_por_unidades(
        self,
        *,
        msg: EmailMessage,
        a_procesar: list[tuple[bool, EmailAttachment]],
        mailbox: str,
        contexto: ContextoCorreo | None,
        max_attachment_bytes: int,
    ) -> list[_ResultadoAdjunto]:
        """Dos fases (§9.1). **Recoger**, en el orden de hoy: cada directo se
        descarga y, si es candidato, va a la unidad ``exterior``; cada correo
        adjunto se extrae y sus documentos candidatos de nivel 1 forman su
        unidad (D13). Lo que no es candidato y lo de nivel ≥ 2 se ingiere en
        ese momento por el bloque A (D14). **Entregar**: cada unidad, cuando
        ya tiene todos sus candidatos descargados (R29).
        """
        resultados: list[_ResultadoAdjunto] = []
        exterior = _Unidad(etiqueta=_UNIDAD_EXTERIOR)
        unidades = [exterior]
        for es_correo, att in a_procesar:
            if es_correo:
                documentos = self._documentos_del_correo_adjunto(
                    msg=msg,
                    attachment=att,
                    mailbox=mailbox,
                    max_attachment_bytes=max_attachment_bytes,
                )
                if isinstance(documentos, _ResultadoAdjunto):
                    resultados.append(documentos)
                    continue
                unidad = _Unidad(etiqueta=att.id)
                unidades.append(unidad)
                for doc in documentos:
                    self._log_documento_interior(msg=msg, att_id=att.id, doc=doc)
                    pendiente = _Pendiente(
                        att_id=att.id,
                        nombre=doc.filename,
                        content_type=doc.content_type,
                        file_bytes=doc.file_bytes,
                        extra_meta={"correo_adjunto_id": att.id, "correo_adjunto_nivel": doc.nivel},
                    )
                    if doc.nivel == 1 and _es_candidato(pendiente):
                        unidad.pendientes.append(pendiente)
                    else:
                        resultados.append(self._ingerir_pendiente(msg=msg, pendiente=pendiente, contexto=contexto))
                continue

            file_bytes = self._descargar_directo(msg=msg, attachment=att, mailbox=mailbox)
            if file_bytes is None:
                # D15: sin unión parcial; el resto de la unidad, por el bloque A.
                exterior.incompleta = True
                resultados.append(_ResultadoAdjunto(ok=False, paginas_aceptadas=0))
                continue
            pendiente = _Pendiente(
                att_id=att.id,
                nombre=att.name,
                content_type=att.content_type,
                file_bytes=file_bytes,
                extra_meta=None,
            )
            if _es_candidato(pendiente):
                exterior.pendientes.append(pendiente)
            else:
                resultados.append(self._ingerir_pendiente(msg=msg, pendiente=pendiente, contexto=contexto))

        for unidad in unidades:
            resultados.extend(self._entregar_unidad(msg=msg, unidad=unidad, contexto=contexto))
        return resultados

    def _entregar_unidad(
        self,
        *,
        msg: EmailMessage,
        unidad: _Unidad,
        contexto: ContextoCorreo | None,
    ) -> list[_ResultadoAdjunto]:
        """Una segmentación por unidad (R29) o, si no se puede, el bloque A
        para cada candidato (R34, R35, R37)."""
        if len(unidad.pendientes) < 2 and not unidad.incompleta:
            return self._por_bloque_a(msg=msg, unidad=unidad, contexto=contexto, motivo=None)
        if unidad.incompleta:
            return self._por_bloque_a(msg=msg, unidad=unidad, contexto=contexto, motivo="candidato_fallido")

        union = self._union
        segmentacion = self._segmentacion
        try:
            candidatos = tuple(_a_candidato(p, union) for p in unidad.pendientes)
        except Exception as exc:  # noqa: BLE001 — R34: un PDF ilegible no se une
            return self._por_bloque_a(
                msg=msg, unidad=unidad, contexto=contexto, motivo=f"union:{type(exc).__name__}"
            )
        total = sum(c.paginas for c in candidatos)
        if total > segmentacion.max_paginas:
            return self._por_bloque_a(msg=msg, unidad=unidad, contexto=contexto, motivo="demasiadas_paginas")
        try:
            pdf_unidad = union.pdf_de_unidad(candidatos)
        except Exception as exc:  # noqa: BLE001 — R34: fallo de conversión
            return self._por_bloque_a(
                msg=msg, unidad=unidad, contexto=contexto, motivo=f"union:{type(exc).__name__}"
            )

        ficheros: list[FicheroUnidad] = []
        desde = 1
        for c in candidatos:
            ficheros.append(FicheroUnidad(desde=desde, hasta=desde + c.paginas - 1, tipo=union.tipo(c)))
            desde += c.paginas
        decision = segmentacion.decidir(pdf_bytes=pdf_unidad, total_paginas=total, ficheros=tuple(ficheros))
        if decision.origen != ORIGEN_IA:
            return self._por_bloque_a(msg=msg, unidad=unidad, contexto=contexto, motivo=decision.origen)

        entregas = planificar_entregas(tuple(c.paginas for c in candidatos), decision.rangos)
        return self._enviar_entregas(
            msg=msg,
            unidad=unidad,
            candidatos=candidatos,
            pdf_unidad=pdf_unidad,
            entregas=entregas,
            decision=decision,
            contexto=contexto,
        )

    def _enviar_entregas(
        self,
        *,
        msg: EmailMessage,
        unidad: _Unidad,
        candidatos: tuple[Candidato, ...],
        pdf_unidad: bytes,
        entregas: tuple[Entrega, ...],
        decision: DecisionSegmentacion,
        contexto: ContextoCorreo | None,
    ) -> list[_ResultadoAdjunto]:
        """Un documento por ``Entrega`` (R31–R33) y la línea INFO de R39.

        F-113 se aplica una vez por candidato (``_mime_real``). Un resultado
        por documento: R21 de F-054 decide igual (R38). ``copia_de_pagina``
        va en la numeración 1..T de la unidad, también en un tramo suelto.
        """
        total = sum(c.paginas for c in candidatos)
        logger.info(
            "msg=%s unidad=%s segmentacion=%s paginas=%d candidatos=%d rangos=%s cortes=%s",
            msg.id,
            unidad.etiqueta,
            ORIGEN_IA_CORREO,
            total,
            len(candidatos),
            _texto_entregas(entregas),
            texto_cortes(decision.cortes),
        )
        reales = [
            self._mime_real(
                msg=msg,
                att_id=c.att_id,
                nombre=c.nombre,
                content_type=c.content_type,
                file_bytes=c.file_bytes,
                extra_meta=c.extra_meta,
            )
            for c in candidatos
        ]
        copias = dict(decision.copias)
        resultados: list[_ResultadoAdjunto] = []
        for entrega in entregas:
            try:
                if entrega.une_candidatos:
                    prepared, attachment_sha256, extra_meta = self._documento_unido(
                        entrega=entrega, candidatos=candidatos, reales=reales, pdf_unidad=pdf_unidad
                    )
                else:
                    prepared, attachment_sha256, extra_meta = self._documento_de_un_tramo(
                        entrega=entrega, candidatos=candidatos, reales=reales
                    )
            except Exception as exc:  # noqa: BLE001 — como un fallo de troceo de hoy
                logger.error(
                    "msg=%s unidad=%s error preparando el documento %d-%d (%s)",
                    msg.id,
                    unidad.etiqueta,
                    entrega.desde,
                    entrega.hasta,
                    type(exc).__name__,
                )
                resultados.append(_ResultadoAdjunto(ok=False, paginas_aceptadas=0))
                continue
            ok = self._submit_page_to_orchestrator(
                msg=msg,
                attachment_sha256=attachment_sha256,
                prepared=prepared,
                contexto=contexto,
                extra_meta=extra_meta,
                copia_de_pagina=copias.get(entrega.desde),
            )
            resultados.append(_ResultadoAdjunto(ok=ok, paginas_aceptadas=1 if ok else 0))
        return resultados

    def _documento_de_un_tramo(
        self,
        *,
        entrega: Entrega,
        candidatos: tuple[Candidato, ...],
        reales: list[tuple[str, str, dict | None]],
    ) -> tuple[PreparedDocument, str, dict | None]:
        """R31: lo que sacaría el bloque A con ese rango local del candidato:
        una imagen o un PDF de 1 página, sus bytes y nombre de hoy; un PDF de
        más, ``split_por_rangos`` del candidato."""
        ((indice, desde, hasta),) = entrega.tramos
        candidato = candidatos[indice]
        nombre, content_type, extra_meta = reales[indice]
        if candidato.paginas == 1:
            (hoy,) = self._splitter.split(filename=nombre, mime_type=content_type, file_bytes=candidato.file_bytes)
            prepared = replace(hoy, page_hasta=hoy.page_number, segmentacion=ORIGEN_IA_CORREO)
        else:
            (prepared,) = self._splitter.split_por_rangos(
                filename=nombre,
                file_bytes=candidato.file_bytes,
                rangos=((desde, hasta),),
                segmentacion=ORIGEN_IA_CORREO,
            )
        return prepared, candidato.sha256, extra_meta

    def _documento_unido(
        self,
        *,
        entrega: Entrega,
        candidatos: tuple[Candidato, ...],
        reales: list[tuple[str, str, dict | None]],
        pdf_unidad: bytes,
    ) -> tuple[PreparedDocument, str, dict]:
        """R32: UN PDF con las páginas del rango, sacado del PDF de la unidad,
        con el nombre del primer candidato y ``union_adjuntos`` (sin nombres).
        No hay un original: ``attachment_sha256`` es el del documento."""
        primero = entrega.tramos[0][0]
        stem = Path(reales[primero][0]).stem or "document"
        (prepared,) = self._splitter.split_por_rangos(
            filename=f"{stem}.pdf",
            file_bytes=pdf_unidad,
            rangos=((entrega.desde, entrega.hasta),),
            segmentacion=ORIGEN_IA_CORREO,
            plantilla="correo",
        )
        union_adjuntos = []
        for indice, desde, hasta in entrega.tramos:
            entrada = {
                "att_id": candidatos[indice].att_id,
                "sha256": candidatos[indice].sha256,
                "paginas": texto_rangos(((desde, hasta),)),
            }
            declarado = (reales[indice][2] or {}).get(_CLAVE_DECLARADO)
            if declarado is not None:
                entrada["content_type_declarado"] = declarado
            union_adjuntos.append(entrada)
        # El meta propio de la unidad (correo_adjunto_id/_nivel), sin el
        # declarado de F-113, que va por candidato.
        extra_meta = {k: v for k, v in (candidatos[primero].extra_meta or {}).items() if k != _CLAVE_DECLARADO}
        extra_meta["union_adjuntos"] = union_adjuntos
        return prepared, hashlib.sha256(prepared.file_bytes).hexdigest(), extra_meta

    def _por_bloque_a(
        self,
        *,
        msg: EmailMessage,
        unidad: _Unidad,
        contexto: ContextoCorreo | None,
        motivo: str | None,
    ) -> list[_ResultadoAdjunto]:
        """Cada candidato de la unidad por ``_ingerir``, como sin bloque B.
        Con ``motivo``, el WARNING de R34/R35 (ids y recuentos, sin nombres)."""
        if motivo is not None:
            logger.warning(
                "msg=%s unidad=%s segmentacion_correo=bloque_a motivo=%s candidatos=%d",
                msg.id,
                unidad.etiqueta,
                motivo,
                len(unidad.pendientes),
            )
        return [
            self._ingerir_pendiente(msg=msg, pendiente=pendiente, contexto=contexto)
            for pendiente in unidad.pendientes
        ]

    def _ingerir_pendiente(
        self,
        *,
        msg: EmailMessage,
        pendiente: _Pendiente,
        contexto: ContextoCorreo | None,
    ) -> _ResultadoAdjunto:
        return self._ingerir(
            msg=msg,
            att_id=pendiente.att_id,
            nombre=pendiente.nombre,
            content_type=pendiente.content_type,
            file_bytes=pendiente.file_bytes,
            contexto=contexto,
            extra_meta=pendiente.extra_meta,
        )

    def _ingerir(
        self,
        *,
        msg: EmailMessage,
        att_id: str,
        nombre: str,
        content_type: str,
        file_bytes: bytes,
        contexto: ContextoCorreo | None,
        extra_meta: dict | None,
    ) -> _ResultadoAdjunto:
        """Troceo, sha256 e intake de un fichero (directo o interior).

        ``ok`` si TODAS sus páginas se aceptaron; ``paginas_aceptadas``
        cuenta las aceptadas, nuevas o duplicadas (DA7).

        F-113: antes de trocear se calcula el MIME real (``_mime_real``).

        F-074 (bloque A): con la segmentación inyectada, un PDF de 2+ páginas
        se entrega por los rangos que decide ``SegmentacionService`` (un
        documento por albarán) y con una línea INFO por PDF (R17); sin ella,
        con 1 página o con un fichero que no es PDF, como siempre (R11, R12).
        Un fallo del troceo por rangos es como uno de ``split``.
        """
        nombre, content_type, extra_meta = self._mime_real(
            msg=msg,
            att_id=att_id,
            nombre=nombre,
            content_type=content_type,
            file_bytes=file_bytes,
            extra_meta=extra_meta,
        )

        attachment_sha256 = hashlib.sha256(file_bytes).hexdigest()

        # Splitting de PDF: si el adjunto es PDF multi-página, devuelve
        # una página por elemento; si es 1 página o no es PDF, una sola
        # PreparedDocument con was_split=False.
        copias: dict[int, int] = {}
        try:
            prepared_pages = self._splitter.split(
                filename=nombre,
                mime_type=content_type,
                file_bytes=file_bytes,
            )
            if (
                self._segmentacion is not None
                and len(prepared_pages) >= 2
                and prepared_pages[0].was_split
            ):
                total_paginas = len(prepared_pages)
                decision = self._segmentacion.decidir(
                    pdf_bytes=file_bytes, total_paginas=total_paginas
                )
                prepared_pages = self._splitter.split_por_rangos(
                    filename=nombre,
                    file_bytes=file_bytes,
                    rangos=decision.rangos,
                    segmentacion=decision.origen,
                )
                self._log_segmentacion(
                    msg=msg,
                    att_id=att_id,
                    attachment_sha256=attachment_sha256,
                    total_paginas=total_paginas,
                    decision=decision,
                )
                copias = dict(decision.copias)
        except Exception as exc:
            logger.error(
                "msg=%s att=%s error splitting PDF: %s",
                msg.id,
                att_id,
                exc,
            )
            return _ResultadoAdjunto(ok=False, paginas_aceptadas=0)

        all_pages_ok = True
        aceptadas = 0
        for prepared in prepared_pages:
            page_ok = self._submit_page_to_orchestrator(
                msg=msg,
                attachment_sha256=attachment_sha256,
                prepared=prepared,
                contexto=contexto,
                extra_meta=extra_meta,
                copia_de_pagina=copias.get(prepared.page_number),
            )
            all_pages_ok = all_pages_ok and page_ok
            aceptadas += 1 if page_ok else 0

        return _ResultadoAdjunto(ok=all_pages_ok, paginas_aceptadas=aceptadas)

    def _mime_real(
        self,
        *,
        msg: EmailMessage,
        att_id: str,
        nombre: str,
        content_type: str,
        file_bytes: bytes,
        extra_meta: dict | None,
    ) -> tuple[str, str, dict | None]:
        """F-113: el MIME REAL por los bytes y un nombre coherente con él.

        Graph declara ``application/octet-stream`` en fotos de WhatsApp;
        troceo, meta e intake usan los dos (R11). Si el MIME real difiere del
        declarado, el meta lleva además ``attachment_content_type_declarado``
        (R14); si coincide, el declarado sigue tal cual y el meta no cambia
        (R15). Los WARNING llevan ids y tipos, nunca el nombre (R36 de
        F-048). Extraído tal cual de ``_ingerir`` (F-074).
        """
        real = detectar_mime(file_bytes, declarado=content_type, nombre=nombre)
        nombre_real = nombre_coherente(nombre, real)
        if real != normalizar_mime(content_type):
            logger.warning(
                "msg=%s att=%s mime corregido declarado=%s real=%s",
                msg.id,
                att_id,
                content_type,
                real,
            )
            extra_meta = {**(extra_meta or {}), _CLAVE_DECLARADO: content_type}
            content_type = real
        if nombre_real != nombre:
            logger.warning(
                "msg=%s att=%s nombre corregido a la extension de %s",
                msg.id,
                att_id,
                real,
            )
            nombre = nombre_real
        return nombre, content_type, extra_meta

    @staticmethod
    def _log_segmentacion(
        *,
        msg: EmailMessage,
        att_id: str,
        attachment_sha256: str,
        total_paginas: int,
        decision: DecisionSegmentacion,
    ) -> None:
        """F-074, R17: ids, sha abreviado, N, origen, rangos y cortes. Nunca
        el nombre del fichero, el ``indicio`` ni valores leídos por la IA."""
        logger.info(
            "msg=%s att=%s sha=%s segmentacion=%s paginas=%d rangos=%s cortes=%s",
            msg.id,
            att_id,
            attachment_sha256[:8],
            decision.origen,
            total_paginas,
            texto_rangos(decision.rangos),
            texto_cortes(decision.cortes),
        )

    def _submit_page_to_orchestrator(
        self,
        *,
        msg: EmailMessage,
        attachment_sha256: str,
        prepared: PreparedDocument,
        contexto: ContextoCorreo | None,
        extra_meta: dict | None,
        copia_de_pagina: int | None = None,
    ) -> bool:
        page_sha256 = hashlib.sha256(prepared.file_bytes).hexdigest()

        meta = {
            "email_message_id": msg.id,
            "email_received_at_utc": _to_iso_utc(msg.received_datetime),
            "from_address": msg.sender or "",
            "subject": msg.subject or "",
            "attachment_filename": prepared.filename,
            "attachment_sha256": attachment_sha256,
            "attachment_content_type": prepared.mime_type,
            "attachment_size_bytes": len(prepared.file_bytes),
            "page_number": prepared.page_number,
            "total_pages": prepared.page_count,
            "page_sha256": page_sha256,
        }
        # F-074, R16: solo si el fichero pasó por la segmentación; si no, el
        # dict de siempre (R11).
        if prepared.segmentacion is not None:
            meta["page_hasta"] = prepared.page_hasta
            meta["segmentacion"] = prepared.segmentacion
            if copia_de_pagina is not None:
                meta["copia_de_pagina"] = copia_de_pagina
        # F-054, R15: la página de un documento interior lleva además de
        # qué correo adjunto sale; la de un directo, el dict de siempre (R16).
        if extra_meta is not None:
            meta.update(extra_meta)

        try:
            ack = self._orchestrator.submit_email_received(
                meta=meta,
                file_bytes=prepared.file_bytes,
                filename=prepared.filename,
                content_type=prepared.mime_type,
                contexto_correo=contexto,
            )
        except OrchestratorError as exc:
            logger.error(
                "msg=%s page=%d/%d ERROR sv7: %s",
                msg.id,
                prepared.page_number,
                prepared.page_count,
                exc,
            )
            return False

        logger.info(
            "msg=%s page=%d/%d → sv7 wf=%s duplicate=%s msg=%r",
            msg.id,
            prepared.page_number,
            prepared.page_count,
            ack.workflow_id or "?",
            ack.duplicate,
            ack.message,
        )
        return ack.accepted

    # ----------------------------------------------------------- #
    # Helpers.
    # ----------------------------------------------------------- #
    def _contexto_del_correo(
        self,
        *,
        msg: EmailMessage,
        mailbox: str,
    ) -> ContextoCorreo | None:
        """Asunto + parte única del cuerpo del mensaje, o ``None`` (F-048).

        Sin ``uniqueBody`` el contexto lleva solo el asunto (R3): nunca se
        pide el ``body``. Si Graph falla, se sigue sin contexto (R5). Los
        logs llevan la huella abreviada, los caracteres y ``truncado``,
        nunca el texto (R36); del error, solo el tipo, porque su mensaje
        podría citar el correo.
        """
        try:
            contenido = self._mailbox.get_contenido(
                mailbox=mailbox,
                message_id=msg.id,
            )
            contexto = construir_contexto_correo(
                contenido.asunto,
                contenido.cuerpo_unico,
                max_caracteres=self._correo_max_caracteres,
                recibido_utc=_to_iso_utc(msg.received_datetime) or None,
            )
        except Exception as exc:  # noqa: BLE001 — cualquier fallo: sin contexto
            logger.warning(
                "msg=%s sin contexto de correo (%s): se sigue con los adjuntos",
                msg.id,
                type(exc).__name__,
            )
            return None

        logger.info(
            "msg=%s contexto de correo sha=%s caracteres=%d truncado=%s",
            msg.id,
            contexto.sha256[:8],
            contexto.caracteres_originales,
            contexto.truncado,
        )
        return contexto

    @staticmethod
    def _es_correo_adjunto(att: EmailAttachment, max_bytes: int) -> bool:
        """Un adjunto de tipo correo se abre si no es inline, ni
        ``referenceAttachment``, ni supera el límite (F-054, R1-R2).

        Los logs llevan id, tipo y tamaño, NUNCA ``att.name``: Graph pone
        ahí el asunto del correo interior (R25).
        """
        if att.is_inline:
            logger.info(
                "att=%s correo adjunto inline type=%s size=%dB → descartado",
                att.id,
                att.content_type,
                att.size,
            )
            return False
        if att.odata_type == _ODATA_REFERENCE:
            logger.info(
                "att=%s correo adjunto referenceAttachment type=%s size=%dB → descartado",
                att.id,
                att.content_type,
                att.size,
            )
            return False
        if max_bytes > 0 and att.size > max_bytes:
            logger.warning(
                "att=%s correo adjunto type=%s tamaño %dB excede límite %dB → descartado",
                att.id,
                att.content_type,
                att.size,
                max_bytes,
            )
            return False
        return True

    @staticmethod
    def _is_eligible(att: EmailAttachment, max_bytes: int) -> bool:
        """Filtra adjuntos válidos: no inline, no item/reference, y
        bajo el límite de tamaño configurado."""
        if att.is_inline:
            return False
        if att.odata_type and att.odata_type in _NON_FILE_ODATA_TYPES:
            return False
        if max_bytes > 0 and att.size > max_bytes:
            logger.warning(
                "att=%s name=%r tamaño %dB excede límite %dB → descartado",
                att.id,
                att.name,
                att.size,
                max_bytes,
            )
            return False
        return True

    def _safe_move(
        self,
        *,
        mailbox: str,
        message_id: str,
        target_folder_id: str,
    ) -> None:
        """Mueve un email tolerando errores (los loguea pero no relanza)."""
        try:
            self._mailbox.move_message(
                mailbox=mailbox,
                message_id=message_id,
                destination_folder_id=target_folder_id,
            )
        except Exception:
            logger.exception(
                "msg=%s no se pudo mover al folder destino %s",
                message_id,
                target_folder_id,
            )


def _to_iso_utc(value) -> str:
    """Normaliza un timestamp ISO (string o datetime) a ISO-8601 UTC con Z."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return str(value)
