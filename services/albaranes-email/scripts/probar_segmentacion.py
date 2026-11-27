# scripts/probar_segmentacion.py
"""F-074 · prueba local de la segmentación de PDF multipágina (R25, R26).

Por cada PDF escribe lo que dice la IA de cada página (si empieza albarán,
confianza, si trae número, cuántas líneas y si trae proveedor u obra; nunca
el ``indicio`` ni valores leídos), los rangos, los cortes y las copias. Al
final cuenta las continuaciones sin número, los cortes por motivo y las
copias: la base para revisar D11. Sin ``--encolar`` no toca colas, blobs ni
BBDD; cada PDF de 2+ páginas gasta UNA llamada a Gemini.

Con ``--encolar`` (D9) cada PDF entra como un correo por ``PollingPipeline``
con el intake de colas, y SOLO si el entorno es local: Azurite en las cadenas
de conexión, sin ``COLAS_ACCOUNT_URL`` ni ``BLOBS_ACCOUNT_URL`` y ``PG_HOST``
local. Si no, no envía nada y sale con código 3.

Uso (lo ejecuta el humano o el líder, con ``GEMINI_API_KEY`` en la consola)::

    cd services\\albaranes-email
    python -m scripts.probar_segmentacion [--encolar] <PDF> [<PDF> ...]
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

from application.pipelines.polling_pipeline import PollingPipeline
from application.services.segmentacion_service import (
    DecisionSegmentacion,
    SegmentacionService,
    texto_cortes,
    texto_rangos,
)
from config.settings import Settings
from domain.models.email_models import ContenidoCorreo, EmailAttachment, EmailMessage
from domain.models.segmentacion import FicheroUnidad, SegmentacionPdf, normalizar
from domain.ports.mailbox_client import MailboxClient
from domain.ports.orchestrator_port import OrchestratorAck, OrchestratorClient
from domain.ports.segmentador_paginas import SegmentadorPaginas
from dotenv import load_dotenv
from infrastructure.colas.intake_cola_adapter import IntakeColaClient
from infrastructure.document.mime_documento_extractor import MimeDocumentoExtractor
from infrastructure.document.pdf_page_splitter import PdfPageSplitter
from infrastructure.ia.segmentador_llm import SegmentadorLlm, cargar_prompt
from ruesma_comun.blobs.almacen import construir_almacen_desde_entorno
from ruesma_comun.colas.arranque import construir_publicador
from ruesma_comun.db.session_factory import SessionFactoryDesdeEngine
from ruesma_comun.llm.gemini_genai_client import GeminiGenAiVisionClient
from ruesma_comun.llm.retry_policy import RetryPolicy
from ruesma_comun.workflows.orm import crear_tablas
from ruesma_comun.workflows.repositorio import RepositorioWorkflows
from sqlalchemy import create_engine

_RAIZ_SV1 = Path(__file__).resolve().parents[1]
_HOSTS_LOCALES = frozenset({"localhost", "127.0.0.1", "::1"})
_HOST_DE_ENDPOINT = re.compile(r"endpoint=https?://([^:/;]+)")
#: El mismo tope por adjunto que sv1 (``MAX_ATTACHMENT_MB``, defecto de Settings).
_MAX_ADJUNTO = int(Settings.model_fields["max_attachment_mb"].default) * 1024 * 1024
CODIGO_SIN_CLAVE = 2
CODIGO_NO_LOCAL = 3


# ------------------------------------------------------------------ #
# Guarda de --encolar (R26)
# ------------------------------------------------------------------ #
def _es_azurite(cadena: str) -> bool:
    c = cadena.lower()
    if "usedevelopmentstorage=true" in c:
        return True
    if "accountname=devstoreaccount1" not in c:
        return False
    hosts = _HOST_DE_ENDPOINT.findall(c)
    return bool(hosts) and all(h in _HOSTS_LOCALES for h in hosts)


def motivo_no_local(entorno: Mapping[str, str]) -> str | None:
    """Por qué el entorno NO es local, o ``None`` si lo es (D9, R26)."""
    for nombre in ("COLAS_ACCOUNT_URL", "BLOBS_ACCOUNT_URL"):
        if entorno.get(nombre):
            return f"{nombre} definida"
    if not _es_azurite(entorno.get("COLAS_CONNECTION_STRING", "")):
        return "COLAS_CONNECTION_STRING no es de Azurite"
    blobs = entorno.get("BLOBS_CONNECTION_STRING")
    if blobs and not _es_azurite(blobs):
        return "BLOBS_CONNECTION_STRING no es de Azurite"
    if entorno.get("PG_HOST", "localhost").strip().lower() not in _HOSTS_LOCALES:
        return "PG_HOST no es local"
    return None


# ------------------------------------------------------------------ #
# Buzón de ficheros: cada fichero es un correo con un adjunto
# ------------------------------------------------------------------ #
class BuzonDeFicheros(MailboxClient):
    """Buzón en memoria para ``--encolar``: un mensaje por fichero, con un id
    estable (el mismo fichero da el mismo mensaje y el intake lo deduplica)."""

    def __init__(self, rutas: list[Path]) -> None:
        self._rutas = {f"probar-{hashlib.sha256(r.read_bytes()).hexdigest()[:16]}": r for r in rutas}
        self._entregados = False
        self.movidos: list[tuple[str, str]] = []

    def assert_folder_accessible(self, mailbox: str, folder: str) -> None:
        return None

    def ensure_folder(self, mailbox: str, display_name: str) -> str:
        return f"carpeta-{display_name}"

    def list_unread_with_attachments(self, mailbox: str, folder: str, top: int) -> list[EmailMessage]:
        if self._entregados:
            return []
        self._entregados = True
        recibido = datetime.now(UTC).isoformat().replace("+00:00", "Z")
        return [
            EmailMessage(id=msg_id, subject="probar_segmentacion F-074", sender="probar@local", received_datetime=recibido)
            for msg_id in self._rutas
        ]

    def list_attachments(self, mailbox: str, message_id: str) -> list[EmailAttachment]:
        ruta = self._rutas[message_id]
        return [
            EmailAttachment(
                id="fichero-1", name=ruta.name, content_type="application/pdf", size=ruta.stat().st_size, is_inline=False
            )
        ]

    def download_attachment_value(self, mailbox: str, message_id: str, attachment_id: str) -> bytes:
        return self._rutas[message_id].read_bytes()

    def move_message(self, mailbox: str, message_id: str, destination_folder_id: str) -> None:
        self.movidos.append((message_id, destination_folder_id))

    def get_contenido(self, mailbox: str, message_id: str) -> ContenidoCorreo:
        return ContenidoCorreo(asunto="probar_segmentacion F-074", cuerpo_unico="")


class _IntakeQueCuenta(OrchestratorClient):
    def __init__(self, interno: OrchestratorClient) -> None:
        self._interno = interno
        self.encolados = 0
        self.aceptados = 0

    def submit_email_received(self, **kwargs) -> OrchestratorAck:
        self.encolados += 1
        ack = self._interno.submit_email_received(**kwargs)
        self.aceptados += 1 if ack.accepted else 0
        return ack


# ------------------------------------------------------------------ #
# Segmentación que apunta lo que pasa (para escribirlo)
# ------------------------------------------------------------------ #
class _SegmentadorQueApunta(SegmentadorPaginas):
    def __init__(self, interno: SegmentadorPaginas) -> None:
        self._interno = interno
        self.ultima: SegmentacionPdf | None = None

    def segmentar(
        self, *, pdf_bytes: bytes, total_paginas: int, ficheros: tuple[FicheroUnidad, ...] | None = None
    ) -> SegmentacionPdf:
        self.ultima = None
        self.ultima = self._interno.segmentar(pdf_bytes=pdf_bytes, total_paginas=total_paginas, ficheros=ficheros)
        return self.ultima


class _ServicioQueApunta(SegmentacionService):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.ultima: DecisionSegmentacion | None = None

    def decidir(self, **kwargs) -> DecisionSegmentacion:
        self.ultima = super().decidir(**kwargs)
        return self.ultima


def _entero(entorno: Mapping[str, str], nombre: str, campo: str) -> int:
    valor = entorno.get(nombre)
    return int(valor) if valor else int(Settings.model_fields[campo].default)


def _segmentador_real(entorno: Mapping[str, str]) -> SegmentadorPaginas | None:
    clave = entorno.get("GEMINI_API_KEY", "").strip()
    if not clave:
        return None
    ruta_prompt = entorno.get("SEGMENTACION_PROMPT_PATH") or Settings.model_fields["segmentacion_prompt_path"].default
    return SegmentadorLlm(
        cliente=GeminiGenAiVisionClient(clave, retry_policy=RetryPolicy(max_retries=1)),
        modelo=entorno.get("SEGMENTACION_MODELO") or Settings.model_fields["segmentacion_modelo"].default,
        prompt=cargar_prompt(Path(ruta_prompt)),
    )


def _intake_local() -> OrchestratorClient:
    """El intake de colas como en ``main.py`` (solo tras la guarda de R26)."""
    engine = create_engine(Settings().database_url, future=True, pool_pre_ping=True)
    crear_tablas(engine)
    return IntakeColaClient(
        repositorio=RepositorioWorkflows(SessionFactoryDesdeEngine(engine)),
        almacen=construir_almacen_desde_entorno(),
        publicador=construir_publicador(emitido_por="probar-segmentacion-local"),
    )


# ------------------------------------------------------------------ #
# Escritura
# ------------------------------------------------------------------ #
def _si(valor: object) -> str:
    return "si" if valor else "no"


def _escribir_pdf(
    salida: TextIO, nombre: str, paginas: int, respuesta: SegmentacionPdf | None, decision: DecisionSegmentacion
) -> None:
    print(f"== {nombre}: {paginas} paginas", file=salida)
    if respuesta is None:
        print("  sin respuesta de la IA", file=salida)
    else:
        for p in sorted(respuesta.paginas, key=lambda q: q.pagina):
            print(
                f"  pagina {p.pagina}: inicia={_si(p.inicia_albaran)} confianza={p.confianza_pct}"
                f" numero={_si(normalizar(p.numero_albaran))} lineas={len(p.lineas)}"
                f" proveedor={_si(p.proveedor_cif or p.proveedor_nombre)}"
                f" obra={_si(p.obra_codigo or p.obra_nombre)}",
                file=salida,
            )
    copias = ",".join(f"{k}<{c}" for k, c in decision.copias) or "-"
    print(
        f"  segmentacion={decision.origen} rangos={texto_rangos(decision.rangos)}"
        f" cortes={texto_cortes(decision.cortes)} copias={copias}",
        file=salida,
    )


def main(
    argv: list[str] | None = None,
    *,
    segmentador: SegmentadorPaginas | None = None,
    entorno: Mapping[str, str] | None = None,
    construir_intake: Callable[[], OrchestratorClient] | None = None,
    salida: TextIO | None = None,
) -> int:
    salida = salida or sys.stdout
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("pdfs", nargs="+", type=Path, help="PDF a segmentar")
    parser.add_argument("--encolar", action="store_true", help="entregar por el pipeline local (Azurite y PG local)")
    args = parser.parse_args(argv)
    if entorno is None:
        load_dotenv(_RAIZ_SV1 / ".env", override=False)
        entorno = os.environ

    if args.encolar:
        motivo = motivo_no_local(entorno)
        if motivo is not None:
            print(f"ERROR: {motivo}: no se envia nada.", file=salida)
            return CODIGO_NO_LOCAL

    segmentador = segmentador or _segmentador_real(entorno)
    if segmentador is None:
        print("ERROR: falta GEMINI_API_KEY en la consola.", file=salida)
        return CODIGO_SIN_CLAVE
    apuntador = _SegmentadorQueApunta(segmentador)
    servicio = _ServicioQueApunta(
        segmentador=apuntador,
        confianza_min=_entero(entorno, "SEGMENTACION_CONFIANZA_MIN", "segmentacion_confianza_min"),
        max_paginas=_entero(entorno, "SEGMENTACION_MAX_PAGINAS", "segmentacion_max_paginas"),
        max_paginas_grupo=_entero(entorno, "SEGMENTACION_MAX_PAGINAS_GRUPO", "segmentacion_max_paginas_grupo"),
    )
    intake = _IntakeQueCuenta((construir_intake or _intake_local)()) if args.encolar else None

    splitter = PdfPageSplitter()
    total_paginas = multipagina = documentos = continuaciones = 0
    cortes: Counter[str] = Counter()
    origenes: Counter[str] = Counter()
    copias = 0
    for ruta in args.pdfs:
        datos = ruta.read_bytes()
        try:
            n = splitter.contar_paginas(filename=ruta.name, mime_type="application/pdf", file_bytes=datos)
        except Exception as exc:  # noqa: BLE001 - un fichero roto no para los demás
            print(f"== {ruta.name}: no se puede leer como PDF ({type(exc).__name__}): se salta", file=salida)
            continue
        total_paginas += n
        apuntador.ultima, servicio.ultima = None, None
        if intake is not None:
            PollingPipeline(
                mailbox=BuzonDeFicheros([ruta]),
                orchestrator=intake,
                pdf_splitter=splitter,
                extractor_correo=MimeDocumentoExtractor(),
                segmentacion=servicio,
            ).run_once(
                mailbox="probar", source_folder="probar", processed_folder_id="probar-procesados",
                errors_folder_id="probar-errores", top=1, max_attachment_bytes=_MAX_ADJUNTO,
            )
        elif n >= 2:
            servicio.decidir(pdf_bytes=datos, total_paginas=n)
        decision = servicio.ultima
        if decision is None:
            print(f"== {ruta.name}: {n} pagina(s): no se segmenta", file=salida)
            documentos += 1
            continue
        multipagina += 1
        documentos += len(decision.rangos)
        origenes[decision.origen] += 1
        cortes.update(motivo for _, motivo in decision.cortes)
        copias += len(decision.copias)
        if apuntador.ultima is not None:
            continuaciones += sum(
                1 for p in apuntador.ultima.paginas if not p.inicia_albaran and normalizar(p.numero_albaran) is None
            )
        _escribir_pdf(salida, ruta.name, n, apuntador.ultima, decision)

    print("== resumen", file=salida)
    print(
        f"pdfs={len(args.pdfs)} multipagina={multipagina} paginas={total_paginas} documentos={documentos}",
        file=salida,
    )
    print(f"continuaciones_sin_numero={continuaciones}", file=salida)
    print("cortes: " + (" ".join(f"{m}={n}" for m, n in sorted(cortes.items())) or "-"), file=salida)
    print(f"copias={copias}", file=salida)
    print("origen: " + (" ".join(f"{o}={n}" for o, n in sorted(origenes.items())) or "-"), file=salida)
    if intake is not None:
        print(f"encolados={intake.encolados} aceptados={intake.aceptados}", file=salida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
