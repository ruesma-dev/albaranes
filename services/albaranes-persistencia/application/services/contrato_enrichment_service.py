# application/services/contrato_enrichment_service.py
from __future__ import annotations

import dataclasses
import json
import logging

from ruesma_comun.contratos import contrato_es_del_albaran
from ruesma_comun.obras import normalizar_codigo_obra
from ruesma_comun.proveedores import normalizar_cif
from application.services.contrato_selector import (
    elegir_contrato_probable,
)
from domain.models.contrato_models import (
    BUSQUEDA_ENCONTRADOS,
    BUSQUEDA_ERROR,
    BUSQUEDA_NINGUNO,
    BUSQUEDA_SIN_DATOS,
    ContratoEnrichmentResult,
)
from domain.models.header_resolution_models import (
    MOTIVO_PROVEEDOR_ALIAS,
    NOTA_ALIAS_AMBIGUO_PREFIJO,
    NOTA_PROVEEDOR_ALIAS_PREFIJO,
)
from domain.ports.contrato_cache_port import ContratoCachePort
from domain.ports.contrato_enrichment_port import ContratoEnrichmentClient
from domain.ports.contrato_merge_repository_port import ContratoMergeRepository
from domain.ports.contrato_pdf_storage_port import ContratoPdfStorage
from domain.ports.proveedor_alias_port import ProveedorAliasPort

logger = logging.getLogger(__name__)

_LOG_PREFIX = "[contrato-enrichment]"

#: (F-142) Pasos de la búsqueda en los que puede salir un alias (log y nota).
_PASO_CACHE = "cache"
_PASO_SIGRID = "sigrid"


class _AliasAmbiguo(Exception):
    """(F-142 · R11) Varios alias dan contratos en el mismo paso."""

    def __init__(self, paso: str, candidatos: list[str]) -> None:
        super().__init__(paso)
        self.paso = paso
        self.candidatos = candidatos


def _fecha_iso_a_yyyymmdd(fecha_iso: str | None) -> int | None:
    """Convierte una fecha en formato ISO ``YYYY-MM-DD`` al entero
    ``YYYYMMDD`` que usa Sigrid en sus columnas de vigencia.

    Tolera entradas con espacios y otros separadores raros
    (``"2026/03/11"`` por ejemplo). Devuelve ``None`` si la fecha
    no es interpretable como una fecha de 8 dígitos.
    """
    if not fecha_iso:
        return None
    cleaned = (
        fecha_iso.strip()
        .replace("-", "")
        .replace("/", "")
        .replace(".", "")
        .replace(" ", "")
    )
    if len(cleaned) != 8 or not cleaned.isdigit():
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


class ContratoEnrichmentService:
    """Orquesta la búsqueda y persistencia de contratos proveedor×obra.

    Flujo:
      1. Lee (cif, obra) del merge.
      2. Normaliza y valida.
      3. Llama a Sigrid → lista de contratos con ``gra_rep_ide``.
      4. Lee el MAPA de PDFs existentes ANTES del replace (para reutilizar
         los que no hayan cambiado de versión).
      5. Para cada contrato: si el ``gra_rep_ide`` coincide con el
         previamente guardado, inyecta los paths en el DTO para que
         ``replace_contratos`` los persista directamente.
      6. ``replace_contratos`` (borra + inserta todo).
      7. Para los contratos donde el ``gra_rep_ide`` cambió o es nuevo,
         descarga el PDF de Sigrid y lo sube a SharePoint. Tras cada
         upload, actualiza los paths en BBDD vía
         ``update_contrato_pdf_paths``.
      8. Si hay EXACTAMENTE 1 contrato, lo auto-selecciona.

    Best-effort a nivel de PDF: un fallo de descarga/subida no rompe
    el enrichment global. El contrato queda persistido sin PDF y la
    próxima ejecución reintenta.

    El storage es OPCIONAL: si no se inyecta, toda la lógica de PDF se
    omite y el servicio se comporta como la versión anterior.
    """

    def __init__(
        self,
        *,
        client: ContratoEnrichmentClient,
        repository: ContratoMergeRepository,
        cache: ContratoCachePort | None = None,
        pdf_storage: ContratoPdfStorage | None = None,
        enabled: bool = True,
        alias: ProveedorAliasPort | None = None,
    ) -> None:
        self._client = client
        self._repository = repository
        self._cache = cache
        self._pdf_storage = pdf_storage
        self._enabled = enabled
        # (F-142 · R17) Sin puerto, la búsqueda es la de siempre (R4).
        self._alias = alias
        logger.info(
            "%s ContratoEnrichmentService INSTANCIADO "
            "(enabled=%s client=%s repo=%s cache=%s pdf_storage=%s alias=%s)",
            _LOG_PREFIX,
            enabled,
            type(client).__name__,
            type(repository).__name__,
            type(cache).__name__ if cache is not None else "None",
            type(pdf_storage).__name__ if pdf_storage is not None else "None",
            type(alias).__name__ if alias is not None else "None",
        )

    def enrich_merge_document(
        self,
        *,
        merge_document_id: str,
        force_refetch: bool = False,
    ) -> int:
        """Asegura que el merge document tiene contratos asociados.

        Si ``force_refetch=False`` (por defecto): primero intenta hit
        en la caché por ``(codigo_obra, cif_proveedor, fecha_albaran)``
        usando vigencia. Si lo encuentra, copia el contrato cacheado
        directamente a ``albaran_contratos_merge`` y termina sin tocar
        Sigrid.

        Si ``force_refetch=True`` (botón "refrescar contrato" del
        front), siempre llama a Sigrid e ignora la caché para LECTURA,
        pero igualmente actualiza la caché con los datos frescos.
        """
        logger.info(
            "%s enrich_merge_document() INVOCADO document_id=%s force_refetch=%s",
            _LOG_PREFIX,
            merge_document_id,
            force_refetch,
        )

        if not self._enabled:
            return 0

        cif, obra_raw = self._repository.get_merge_cif_and_obra(
            document_id=merge_document_id,
        )
        cif_clean = (cif or "").strip().upper().replace(" ", "") or None
        obra_norm = normalizar_codigo_obra(obra_raw)
        # (F-115 R2–R5) Antes de buscar, en cualquier rama (también
        # sin_datos y error): un contrato que no es del proveedor y la obra
        # actuales no sobrevive al cambio.
        self._retirar_seleccion_ajena_safely(merge_document_id, cif, obra_raw)
        if not cif_clean or not obra_norm:
            logger.warning(
                "%s Faltan datos o no validan; se OMITE. cif=%r obra=%r",
                _LOG_PREFIX,
                cif_clean,
                obra_norm,
            )
            # El albaran NO puede buscar contrato sin CIF+obra, asi que se
            # queda sin valorar. ANTES esto pasaba en SILENCIO (el revisor
            # no se enteraba de por que el documento no avanzaba). Ahora se
            # deja un AVISO visible en "Notas de revision" indicando que
            # falta exactamente, para que lo corrija y pulse "Guardar y
            # volver a buscar".
            faltan = []
            if not cif_clean:
                faltan.append("CIF del proveedor")
            if not obra_norm:
                faltan.append("codigo de obra")
            try:
                self._repository.append_review_note(
                    document_id=merge_document_id,
                    nota=(
                        "[ACCION REQUERIDA] No se ha podido buscar contrato "
                        f"en Sigrid: falta {' y '.join(faltan)}. El albaran "
                        "queda SIN VALORAR. Corrige el dato arriba y pulsa "
                        "\"Guardar y volver a buscar\"."
                    ),
                )
            except Exception:  # noqa: BLE001 - best-effort
                logger.exception(
                    "%s no se pudo dejar la nota de revision.", _LOG_PREFIX
                )
            self._sellar_busqueda_safely(
                merge_document_id, cif_clean, obra_norm, BUSQUEDA_SIN_DATOS,
            )
            return 0

        # Llegados aqui, CIF + obra SI son validos: si habia un aviso previo
        # de "falta CIF/obra" (de un intento anterior), lo RETIRAMOS para que
        # no contradiga lo que el revisor ve en pantalla.
        try:
            self._repository.remove_review_note_prefix(
                document_id=merge_document_id,
                prefijo="[ACCION REQUERIDA]",
            )
        except Exception:  # noqa: BLE001 - best-effort
            logger.exception(
                "%s no se pudo retirar el aviso obsoleto.", _LOG_PREFIX
            )

        # (F-142 · R11, review 1 H2) El aviso de alias ambiguo de una
        # búsqueda anterior se retira en TODA búsqueda con CIF y obra: si
        # sigue habiendo ambigüedad, ``_cerrar_alias_ambiguo`` lo vuelve a
        # poner; si el leído ya tiene contrato (el revisor eligió a uno de
        # los candidatos) o el puerto falla, no debe quedarse.
        if self._alias is not None:
            try:
                self._repository.remove_review_note_prefix(
                    document_id=merge_document_id,
                    prefijo=NOTA_ALIAS_AMBIGUO_PREFIJO,
                )
            except Exception:  # noqa: BLE001 - best-effort
                logger.exception(
                    "%s no se pudo retirar el aviso de alias anterior. doc=%s",
                    _LOG_PREFIX, merge_document_id,
                )

        # (F-142 · R5, orden corregido tras review 1: humano 2026-12-16,
        # opción a) El leído siempre gana: caché(leído) → Sigrid(leído) →
        # caché(alias) → Sigrid(alias). Los alias se leen UNA vez y solo si
        # el leído no da contratos en ninguno de sus dos pasos (R6).
        usar_cache = self._cache is not None and not force_refetch
        cif_efectivo = cif_clean

        # ----------------------------------------------------------------
        # Paso A — caché con el leído (si hay caché y no se fuerza).
        # ----------------------------------------------------------------
        if usar_cache:
            cached = self._try_cache_hit(
                merge_document_id=merge_document_id,
                codigo_obra=obra_norm,
                cif_proveedor=cif_clean,
            )
            if cached is not None:
                return self._cerrar_hit_cache(
                    merge_document_id, cached, cif_clean, obra_norm,
                )

        # ----------------------------------------------------------------
        # Paso B — Sigrid con el leído (flujo original).
        # ----------------------------------------------------------------
        try:
            contratos = self._client.fetch_contratos(
                cif_proveedor=cif_clean,
                codigo_obra_normalizado=obra_norm,
            )
        except Exception:
            # Incluye SigridRespuestaTruncada (R13): sin todas las lineas
            # no se guarda nada y el rastro dice que la busqueda fallo.
            logger.exception("%s ERROR llamando a Sigrid.", _LOG_PREFIX)
            self._sellar_busqueda_safely(
                merge_document_id, cif_clean, obra_norm, BUSQUEDA_ERROR,
            )
            return 0

        alias_sigrid: str | None = None
        if not contratos and self._alias is not None:
            cifs_alias = self._cifs_alias(merge_document_id, cif_clean)

            # ------------------------------------------------------------
            # Paso A' — caché con cada alias.
            # ------------------------------------------------------------
            if usar_cache and cifs_alias:
                try:
                    alias_hit, cached_alias = self._resolver_paso(
                        _PASO_CACHE,
                        cifs_alias,
                        lambda cif: self._leer_cache(
                            merge_document_id=merge_document_id,
                            codigo_obra=obra_norm,
                            cif_proveedor=cif,
                        ),
                    )
                except _AliasAmbiguo as ambiguo:
                    return self._cerrar_alias_ambiguo(
                        merge_document_id, cif_clean, obra_norm, ambiguo,
                    )
                if alias_hit is not None:
                    if not self._aplicar_alias_safely(
                        merge_document_id=merge_document_id,
                        cif_leido=cif_clean,
                        cif_alias=alias_hit,
                        obra=obra_norm,
                        nombre_alias=cached_alias.nombre_proveedor,
                        paso=_PASO_CACHE,
                    ):
                        self._sellar_busqueda_safely(
                            merge_document_id, cif_clean, obra_norm,
                            BUSQUEDA_NINGUNO,
                        )
                        return 0
                    cif_efectivo = alias_hit
                    cached = self._copiar_cache_al_merge(
                        merge_document_id=merge_document_id,
                        cached=cached_alias,
                    )
                    if cached is not None:
                        return self._cerrar_hit_cache(
                            merge_document_id, cached, cif_efectivo, obra_norm,
                        )
                    # El merge ya pasó al alias pero no se pudo copiar el
                    # contrato cacheado: Sigrid con el alias, que ya es el
                    # CIF del merge (y no se prueba ningún otro alias).
                    cif_clean = cif_efectivo
                    cifs_alias = []
                    try:
                        contratos = self._client.fetch_contratos(
                            cif_proveedor=cif_clean,
                            codigo_obra_normalizado=obra_norm,
                        )
                    except Exception:
                        logger.exception("%s ERROR llamando a Sigrid.", _LOG_PREFIX)
                        self._sellar_busqueda_safely(
                            merge_document_id, cif_clean, obra_norm, BUSQUEDA_ERROR,
                        )
                        return 0

            # ------------------------------------------------------------
            # Paso B' — Sigrid con cada alias.
            # ------------------------------------------------------------
            if not contratos and cifs_alias:
                try:
                    alias_sigrid, contratos_alias = self._resolver_paso(
                        _PASO_SIGRID,
                        cifs_alias,
                        lambda cif: self._client.fetch_contratos(
                            cif_proveedor=cif,
                            codigo_obra_normalizado=obra_norm,
                        ) or None,
                    )
                except _AliasAmbiguo as ambiguo:
                    return self._cerrar_alias_ambiguo(
                        merge_document_id, cif_clean, obra_norm, ambiguo,
                    )
                except Exception:
                    # F-142 · R13: si falla con un alias, sello con el leído.
                    logger.exception("%s ERROR llamando a Sigrid.", _LOG_PREFIX)
                    self._sellar_busqueda_safely(
                        merge_document_id, cif_clean, obra_norm, BUSQUEDA_ERROR,
                    )
                    return 0
                if alias_sigrid is not None:
                    contratos = contratos_alias

        if alias_sigrid is not None:
            # (F-142 · R7) El merge pasa al alias ANTES de persistir sus
            # contratos: si no se puede, no quedan contratos de otro CIF en
            # un merge que no cambió.
            if not self._aplicar_alias_safely(
                merge_document_id=merge_document_id,
                cif_leido=cif_clean,
                cif_alias=alias_sigrid,
                obra=obra_norm,
                nombre_alias=contratos[0].nombre_proveedor,
                paso=_PASO_SIGRID,
            ):
                self._sellar_busqueda_safely(
                    merge_document_id, cif_clean, obra_norm, BUSQUEDA_NINGUNO,
                )
                return 0
            cif_efectivo = alias_sigrid

        logger.info(
            "%s Sigrid devolvió %s contrato(s)", _LOG_PREFIX, len(contratos)
        )

        # ------------------------------------------------------------ #
        # Canonización del nombre del proveedor (jun 2026).
        #
        # El SQL de contratos devuelve ahora la razón social CANÓNICA
        # del maestro (``prv.raz``). Al confirmarse que el CIF del merge
        # existe en Sigrid (hay contratos), sobrescribimos
        # ``proveedor_nombre`` de la cabecera con ese canónico — es la
        # pieza que el puerto ``update_merge_proveedor_nombre``
        # declaraba pero que nunca llegó a cablearse.
        # ------------------------------------------------------------ #
        if contratos:
            self._canonize_proveedor_nombre_safely(
                merge_document_id=merge_document_id,
                nombre_proveedor=contratos[0].nombre_proveedor,
            )

        # Paso 4: mapa de PDFs ya guardados ANTES del replace.
        # Si el repo no implementa get_existing_pdf_paths (caso de
        # compatibilidad hacia atrás con mocks), se queda vacío.
        existing_pdfs: dict[str, tuple[int | None, str | None, str | None]] = {}
        try:
            existing_pdfs = self._repository.get_existing_pdf_paths(
                document_id=merge_document_id,
            )
        except Exception:
            logger.exception(
                "%s No se pudo leer mapa de PDFs existentes; se ignora.",
                _LOG_PREFIX,
            )

        # Paso 4-bis (jun 2026): segundo nivel de reutilizacion — la
        # CACHE GLOBAL (contratos_cache). Cubre el caso "cambie de
        # contrato/obra y volvi": el replace de contratos del documento
        # pudo borrar las filas locales (y sus paths), pero la cache
        # global conserva el PDF por (obra, cif, codigo_contrato). Si el
        # gra_rep_ide sigue siendo el mismo, se reutiliza sin descargar.
        cache_pdfs: dict[str, tuple[int | None, str | None, str | None]] = {}
        if self._cache is not None:
            try:
                cache_pdfs = self._cache.get_pdf_paths_for_codigos(
                    codigo_obra=obra_norm,
                    cif_proveedor=cif_efectivo,
                    codigos=[c.codigo_contrato for c in contratos],
                )
            except AttributeError:
                # Implementaciones/mocks antiguos sin el metodo: se ignora.
                cache_pdfs = {}
            except Exception:
                logger.exception(
                    "%s No se pudo leer PDFs de la cache global; se ignora.",
                    _LOG_PREFIX,
                )

        # Paso 5: si el gra_rep_ide del contrato nuevo coincide con el
        # previo, reutilizamos los paths directamente en el DTO para
        # que el replace los persista sin tener que volver a subir.
        reused_count = 0
        contratos_with_maybe_reused: list[ContratoEnrichmentResult] = []
        pending_pdf_indices: list[int] = []  # índices en contratos_with_maybe_reused
        for idx, contrato in enumerate(contratos):
            # Nivel 1: PDFs ya guardados en ESTE documento. Nivel 2: la
            # cache global (otro albaran o una seleccion anterior). En
            # ambos casos la identidad es (codigo_contrato, gra_rep_ide):
            # si Sigrid cambio el documento del contrato (gra_rep_ide
            # distinto), NO se reutiliza y se vuelve a descargar.
            prev = existing_pdfs.get(contrato.codigo_contrato)
            if not (
                prev is not None
                and prev[0] is not None
                and contrato.gra_rep_ide is not None
                and prev[0] == contrato.gra_rep_ide
                and prev[1] is not None
            ):
                prev = cache_pdfs.get(contrato.codigo_contrato)
            if (
                prev is not None
                and prev[0] is not None
                and contrato.gra_rep_ide is not None
                and prev[0] == contrato.gra_rep_ide
                and prev[1] is not None
            ):
                # Reutilización: inyectamos paths previos en el DTO.
                contratos_with_maybe_reused.append(
                    ContratoEnrichmentResult(
                        codigo_contrato=contrato.codigo_contrato,
                        nombre_contrato=contrato.nombre_contrato,
                        fecha_alta_contrato=contrato.fecha_alta_contrato,
                        fecha_contrato=contrato.fecha_contrato,
                        vigencia_desde=contrato.vigencia_desde,
                        vigencia_hasta=contrato.vigencia_hasta,
                        importe_total=contrato.importe_total,
                        cif_proveedor=contrato.cif_proveedor,
                        nombre_proveedor=contrato.nombre_proveedor,
                        codigo_obra=contrato.codigo_obra,
                        nombre_obra=contrato.nombre_obra,
                        gra_rep_ide=contrato.gra_rep_ide,
                        pdf_sharepoint_relative_path=prev[1],
                        pdf_sharepoint_web_url=prev[2],
                        lines=contrato.lines,
                    )
                )
                reused_count += 1
            else:
                contratos_with_maybe_reused.append(contrato)
                if contrato.gra_rep_ide is not None and self._pdf_storage is not None:
                    pending_pdf_indices.append(idx)

        # Paso 5-bis (jun 2026): si el documento tiene un contrato
        # SELECCIONADO y esta entre los recuperados, limitamos la
        # descarga de PDFs a ESE contrato. Los demas, si no se pudieron
        # reutilizar, quedan sin PDF hasta que alguien los seleccione
        # (se descargara entonces, en su propio re-fetch). Esto hace que
        # cambiar de contrato en el combo cueste UNA descarga como
        # maximo, en lugar de re-bajar todos los del proveedor+obra.
        # Sin seleccion (pipeline automatico), comportamiento original.
        selected_codigo: str | None = None
        try:
            selected_codigo = self._repository.get_selected_contrato_codigo(
                document_id=merge_document_id,
            )
        except Exception:  # noqa: BLE001
            selected_codigo = None
        if selected_codigo and any(
            c.codigo_contrato == selected_codigo
            for c in contratos_with_maybe_reused
        ):
            before = len(pending_pdf_indices)
            pending_pdf_indices = [
                i
                for i in pending_pdf_indices
                if contratos_with_maybe_reused[i].codigo_contrato
                == selected_codigo
            ]
            logger.info(
                "%s Seleccion activa (%s): descarga de PDFs limitada "
                "%s -> %s pendiente(s).",
                _LOG_PREFIX,
                selected_codigo,
                before,
                len(pending_pdf_indices),
            )

        logger.info(
            "%s PDFs reutilizados=%s pendientes_descargar=%s",
            _LOG_PREFIX,
            reused_count,
            len(pending_pdf_indices),
        )

        # Paso 6: replace atómico (con paths ya rellenos para reutilizados).
        try:
            self._repository.replace_contratos(
                document_id=merge_document_id,
                contratos=contratos_with_maybe_reused,
            )
        except Exception:
            logger.exception("%s ERROR guardando contratos.", _LOG_PREFIX)
            # La consulta funciono pero el documento se queda sin los
            # contratos: ni 'encontrados' ni 'ninguno' serian verdad.
            self._sellar_busqueda_safely(
                merge_document_id, cif_efectivo, obra_norm, BUSQUEDA_ERROR,
            )
            return 0

        # Paso 7: descargar + subir PDFs pendientes, y actualizar paths.
        #
        # IMPORTANTE: _download_and_store_pdf devuelve los paths
        # finales (relative_path, web_url) si la operación fue OK.
        # Los usamos para RECONSTRUIR el DTO en la lista local
        # (los DTOs son frozen=True, hay que crear uno nuevo). Sin
        # esto, el paso C (caché) verá pdf_sharepoint_* = None y
        # escribirá una caché que no sirve para reutilizar.
        if self._pdf_storage is not None:
            for idx in pending_pdf_indices:
                rel_path, web_url = self._download_and_store_pdf(
                    document_id=merge_document_id,
                    contrato=contratos_with_maybe_reused[idx],
                )
                if rel_path is None and web_url is None:
                    # Fallo en algún paso (descarga, subida o UPDATE):
                    # ya está logueado por el método; aquí no propagamos
                    # nada al DTO y la caché mantendrá None para este
                    # contrato (consistente con la realidad de BBDD).
                    continue
                old = contratos_with_maybe_reused[idx]
                # Reconstruimos el DTO con solo los 2 campos que cambian.
                # Usamos ``dataclasses.replace`` para no acoplar este
                # código a la lista completa de campos del DTO (que
                # puede haber crecido: sigrid_ide, gra_rep_ide, etc.).
                contratos_with_maybe_reused[idx] = dataclasses.replace(
                    old,
                    pdf_sharepoint_relative_path=rel_path,
                    pdf_sharepoint_web_url=web_url,
                )
        elif any(c.gra_rep_ide is not None for c in contratos_with_maybe_reused):
            logger.info(
                "%s Hay %s contrato(s) con PDF pero no se ha inyectado "
                "pdf_storage; se omite descarga/subida.",
                _LOG_PREFIX,
                sum(
                    1
                    for c in contratos_with_maybe_reused
                    if c.gra_rep_ide is not None
                ),
            )

        # ----------------------------------------------------------------
        # Paso C — Persistir en caché (mejora de rendimiento futura).
        # Esta operación es best-effort: un fallo aquí no impide el
        # éxito del enrichment porque ``albaran_contratos_merge`` ya
        # tiene los datos.
        # ----------------------------------------------------------------
        if self._cache is not None and contratos:
            try:
                self._cache.upsert_contratos(contratos=contratos_with_maybe_reused)
            except Exception:
                logger.exception(
                    "%s FALLO upsertando contratos en caché (no afecta "
                    "al enrichment).",
                    _LOG_PREFIX,
                )

        # Paso 8: auto-selección.
        #   - 1 contrato  -> ese.
        #   - VARIOS      -> selector DETERMINISTA por familia/palabras
        #     (p.ej. albaran de hormigon -> contrato de hormigon, no el de
        #     mortero). Si no esta claro, no selecciona (decide el humano),
        #     que es el comportamiento de siempre.
        codigo = None
        origen_sel = None
        if len(contratos) == 1:
            codigo = contratos[0].codigo_contrato
            origen_sel = "auto_unico"
        elif len(contratos) > 1:
            try:
                lineas_raw = self._repository.get_merge_lines_for_scoring(
                    document_id=merge_document_id,
                )
                lineas = [_LineaScoring(r) for r in lineas_raw]
                codigo = elegir_contrato_probable(
                    contratos=contratos,
                    lineas_albaran=lineas,
                )
                origen_sel = "auto_multiple" if codigo else None
            except Exception:  # noqa: BLE001
                logger.exception(
                    "%s ERROR en el selector determinista de contrato.",
                    _LOG_PREFIX,
                )
                codigo = None

        if codigo:
            try:
                self._repository.set_selected_contrato(
                    document_id=merge_document_id,
                    codigo_contrato=codigo,
                    origen=origen_sel,
                )
                if origen_sel == "auto_multiple":
                    # Aviso VISIBLE para el revisor + baja de confianza
                    # (sv4 penaliza origen 'auto_multiple' al calcular el
                    # % del documento).
                    self._repository.append_review_note(
                        document_id=merge_document_id,
                        nota=(
                            f"[AVISO] Contrato {codigo} elegido "
                            f"AUTOMATICAMENTE entre {len(contratos)} "
                            "candidatos (criterio deterministico por "
                            "familia/palabras). Verificar que es el "
                            "correcto."
                        ),
                    )
                    logger.warning(
                        "%s contrato %s AUTO-SELECCIONADO entre %s "
                        "candidatos (penaliza confianza).",
                        _LOG_PREFIX,
                        codigo,
                        len(contratos),
                    )
            except Exception:
                logger.exception("%s ERROR auto-seleccionando contrato.", _LOG_PREFIX)

        # ------------------------------------------------------------ #
        # Paso 9 (jun 2026) — GARANTÍA de PDF para el contrato
        # seleccionado.
        #
        # De aquí en adelante: si tras todo el enrichment el contrato
        # SELECCIONADO sigue sin PDF en BBDD pero tiene gra_rep_ide,
        # forzamos UNA descarga de su PDF. Cubre los caminos en los que
        # los pasos 5-7 no lo bajaron (p.ej. cache-hit con PDF NULL que
        # no degradó a miss, o el contrato ya estaba en la fila pero sin
        # path). Sin esto, sv5 no descarga el PDF (Fase 1B desaparece) y
        # la línea base del hormigón se queda sin precio de contrato, y
        # además el botón "Abrir contrato en SharePoint" no aparece.
        #
        # Best-effort y barato: una sola descarga, solo del seleccionado,
        # solo si falta el PDF. El COALESCE del UPSERT garantiza que el
        # path escrito aquí ya no volverá a NULL en futuros enriquecimientos.
        # ------------------------------------------------------------ #
        self._ensure_pdf_for_selected_contrato(
            merge_document_id=merge_document_id,
            contratos=contratos_with_maybe_reused,
        )

        self._sellar_busqueda_safely(
            merge_document_id, cif_efectivo, obra_norm,
            BUSQUEDA_ENCONTRADOS if contratos else BUSQUEDA_NINGUNO,
        )
        return len(contratos)

    # ------------------------------------------------------------------ #
    # Alias de proveedor (F-142 · R5–R14)
    # ------------------------------------------------------------------ #
    def _cerrar_hit_cache(
        self,
        merge_document_id: str,
        cached: ContratoEnrichmentResult,
        cif: str,
        obra: str,
    ) -> int:
        """Hit válido de la caché (del leído o del alias): el contrato ya
        está en albaran_contratos_merge. Lo autoselecciona (un hit es
        siempre uno), canoniza el nombre del proveedor y sella con ``cif``
        (el efectivo: R7)."""
        try:
            self._repository.set_selected_contrato(
                document_id=merge_document_id,
                codigo_contrato=cached.codigo_contrato,
            )
        except Exception:
            logger.exception(
                "%s ERROR auto-seleccionando contrato cacheado.",
                _LOG_PREFIX,
            )
        # Canonización del nombre del proveedor TAMBIÉN en hit de caché
        # (jun 2026): antes el nombre canónico solo llegaba por Sigrid.
        self._canonize_proveedor_nombre_safely(
            merge_document_id=merge_document_id,
            nombre_proveedor=cached.nombre_proveedor,
        )
        self._sellar_busqueda_safely(
            merge_document_id, cif, obra, BUSQUEDA_ENCONTRADOS,
        )
        return 1

    def _cifs_alias(self, merge_document_id: str, cif_leido: str) -> list[str]:
        """Alias directos del leído; ``[]`` sin puerto o si falla (R12)."""
        if self._alias is None:
            return []
        try:
            cifs = list(self._alias.alias_de(normalizar_cif(cif_leido) or cif_leido))
        except Exception:  # noqa: BLE001 - R12: se busca solo con el leído
            logger.exception(
                "%s no se pudieron leer los alias de %s; se busca solo con "
                "el leído. doc=%s", _LOG_PREFIX, cif_leido, merge_document_id,
            )
            return []
        return cifs

    @staticmethod
    def _resolver_paso(paso, cifs_alias, consulta):
        """Aplica ``consulta`` a cada alias del paso.

        Devuelve ``(cif_alias, resultado)`` del ÚNICO alias con resultado o
        ``(None, None)`` si ninguno lo tiene. Con más de uno lanza
        ``_AliasAmbiguo`` (R11). Una excepción de ``consulta`` (Sigrid) se
        propaga (R13).
        """
        con_resultado = []
        for cif in cifs_alias:
            resultado = consulta(cif)
            if resultado:
                con_resultado.append((cif, resultado))
        if len(con_resultado) > 1:
            raise _AliasAmbiguo(paso, [cif for cif, _ in con_resultado])
        if con_resultado:
            return con_resultado[0]
        return None, None

    def _cerrar_alias_ambiguo(
        self,
        merge_document_id: str,
        cif_leido: str,
        obra: str,
        ambiguo: _AliasAmbiguo,
    ) -> int:
        """(R11, D5) Sin aplicar ningún alias: nota con los candidatos y
        sello ``ninguno`` con el leído. Decide el revisor."""
        candidatos = ", ".join(ambiguo.candidatos)
        logger.warning(
            "%s ALIAS AMBIGUO leido=%s candidatos=%s paso=%s obra=%s doc=%s",
            _LOG_PREFIX, cif_leido, candidatos, ambiguo.paso, obra,
            merge_document_id,
        )
        try:
            self._repository.remove_review_note_prefix(
                document_id=merge_document_id,
                prefijo=NOTA_ALIAS_AMBIGUO_PREFIJO,
            )
            self._repository.append_review_note(
                document_id=merge_document_id,
                nota=(
                    f"{NOTA_ALIAS_AMBIGUO_PREFIJO}: el proveedor leído "
                    f"{cif_leido} no tiene contrato en la obra {obra} y "
                    f"varios de sus alias sí ({candidatos}). No se ha "
                    "aplicado ninguno: elige el proveedor con «Elegir "
                    "proveedor»."
                ),
            )
        except Exception:  # noqa: BLE001 - best-effort
            logger.exception(
                "%s no se pudo dejar la nota de alias ambiguo. doc=%s",
                _LOG_PREFIX, merge_document_id,
            )
        self._sellar_busqueda_safely(
            merge_document_id, cif_leido, obra, BUSQUEDA_NINGUNO,
        )
        return 0

    def _nombre_leido(self, merge_document_id: str) -> str | None:
        """Razón social del merge para la nota; ``None`` si no se sabe."""
        lector = getattr(self._repository, "get_merge_header_for_resolution", None)
        if lector is None:
            return None
        try:
            cabecera = lector(document_id=merge_document_id)
        except Exception:  # noqa: BLE001 - la nota sale sin el nombre
            return None
        nombre = (getattr(cabecera, "proveedor_nombre", None) or "").strip()
        return nombre or None

    def _aplicar_alias_safely(
        self,
        *,
        merge_document_id: str,
        cif_leido: str,
        cif_alias: str,
        obra: str,
        nombre_alias: str | None,
        paso: str,
    ) -> bool:
        """(R7, R8) Pasa el merge al alias. ``False`` si no se pudo: el
        llamador no persiste contratos de otro CIF y sella ``ninguno``."""
        nombre_leido = self._nombre_leido(merge_document_id)
        razon = (nombre_alias or "").strip() or cif_alias
        leido_txt = f"{cif_leido} ({nombre_leido})" if nombre_leido else cif_leido
        nota = (
            f"{NOTA_PROVEEDOR_ALIAS_PREFIJO}: leído {leido_txt} → {cif_alias} "
            f"({razon}). No tiene contrato en la obra {obra}; el contrato "
            "está a nombre de su alias. Si no es así, elige otro proveedor o "
            "quita el alias en «Alias»."
        )
        try:
            self._repository.aplicar_alias_proveedor(
                document_id=merge_document_id,
                cif=cif_alias,
                nombre=razon,
                motivo=f"{MOTIVO_PROVEEDOR_ALIAS}{cif_leido}>{cif_alias}",
                nota=nota,
            )
        except Exception:  # noqa: BLE001 - el merge no cambió
            logger.exception(
                "%s no se pudo aplicar el alias %s -> %s; se deja sin "
                "contrato. doc=%s", _LOG_PREFIX, cif_leido, cif_alias,
                merge_document_id,
            )
            return False
        logger.warning(
            "%s ALIAS leido=%s efectivo=%s paso=%s obra=%s doc=%s",
            _LOG_PREFIX, cif_leido, cif_alias, paso, obra, merge_document_id,
        )
        return True

    # ------------------------------------------------------------------ #
    # Selección ajena (F-115 · R2–R5)
    # ------------------------------------------------------------------ #
    def _retirar_seleccion_ajena_safely(
        self,
        merge_document_id: str,
        cif_raw: str | None,
        obra_raw: str | None,
    ) -> str | None:
        """Quita la selección si es AJENA al CIF y la obra del merge.

        Ajena = hay filas de ese código y ninguna es del albarán
        (``contrato_es_del_albaran``). Sin filas no se sabe y se deja. Al
        retirar: selección y origen a NULL, fuera la nota de auto-selección
        de ese código e INFO. Devuelve el código retirado (o ``None``).
        Best-effort (R5): un fallo se registra y el enriquecimiento sigue.
        """
        lector = getattr(self._repository, "get_pertenencia_seleccion", None)
        if lector is None:
            # Repositorios/mocks anteriores a F-115: no-op, como en la
            # canonizacion del nombre.
            return None
        try:
            codigo, filas = lector(document_id=merge_document_id)
            if not codigo or not filas:
                return None
            if any(
                contrato_es_del_albaran(
                    contrato_cif=fila_cif,
                    contrato_obra=fila_obra,
                    albaran_cif=cif_raw,
                    albaran_obra=obra_raw,
                )
                for fila_cif, fila_obra in filas
            ):
                return None
            self._repository.clear_selected_contrato(document_id=merge_document_id)
            self._repository.remove_review_note_prefix(
                document_id=merge_document_id,
                prefijo=f"[AVISO] Contrato {codigo} elegido",
            )
            logger.info(
                "%s contrato %s retirado: no es del proveedor ni de la obra "
                "actuales del albaran. doc=%s",
                _LOG_PREFIX, codigo, merge_document_id,
            )
            return codigo
        except Exception:  # noqa: BLE001 - best-effort (R5)
            logger.exception(
                "%s no se pudo comprobar o retirar la seleccion ajena. doc=%s",
                _LOG_PREFIX, merge_document_id,
            )
            return None

    # ------------------------------------------------------------------ #
    # Rastro de la busqueda (F-052 · R21)
    # ------------------------------------------------------------------ #
    def _sellar_busqueda_safely(
        self,
        merge_document_id: str,
        cif: str | None,
        obra: str | None,
        resultado: str,
    ) -> None:
        """Sella con que CIF y obra (normalizados) se busco y que salio.

        Best-effort: si el sellado falla (BBDD, repositorio sin el
        metodo), se loguea y el enrichment devuelve lo mismo que sin el.
        """
        try:
            self._repository.sellar_busqueda_contratos(
                document_id=merge_document_id,
                cif=cif,
                obra=obra,
                resultado=resultado,
            )
        except Exception:  # best-effort: el rastro no bloquea
            logger.exception(
                "%s no se pudo sellar el rastro de la busqueda "
                "(resultado=%s). doc=%s",
                _LOG_PREFIX, resultado, merge_document_id,
            )

    # ------------------------------------------------------------------ #
    # Cache lookup helper
    # ------------------------------------------------------------------ #
    def _canonize_proveedor_nombre_safely(
        self,
        *,
        merge_document_id: str,
        nombre_proveedor: str | None,
    ) -> None:
        """Sobrescribe ``proveedor_nombre`` de la cabecera con la razón
        social canónica de Sigrid (``prv.raz``). Best-effort: cualquier
        fallo se loguea y NO rompe el enrichment.

        Tolerante a repositorios/mocks antiguos sin el método
        (AttributeError → no-op).
        """
        nombre = (nombre_proveedor or "").strip()
        if not nombre:
            return
        try:
            updater = getattr(
                self._repository, "update_merge_proveedor_nombre", None
            )
            if updater is None:
                logger.info(
                    "%s repo sin update_merge_proveedor_nombre; "
                    "canonización omitida. doc=%s",
                    _LOG_PREFIX,
                    merge_document_id,
                )
                return
            updater(
                document_id=merge_document_id,
                nombre_proveedor=nombre,
            )
        except Exception:
            logger.exception(
                "%s FALLO canonizando proveedor_nombre. doc=%s",
                _LOG_PREFIX,
                merge_document_id,
            )

    # ------------------------------------------------------------------ #
    # Garantía de PDF para el contrato seleccionado (jun 2026)
    # ------------------------------------------------------------------ #
    def _ensure_pdf_for_selected_contrato(
        self,
        *,
        merge_document_id: str,
        contratos: list[ContratoEnrichmentResult],
    ) -> None:
        """Si el contrato SELECCIONADO no tiene PDF en BBDD pero sí
        ``gra_rep_ide``, fuerza una descarga + subida + UPDATE.

        Best-effort: cualquier fallo se loguea y NO rompe el enrichment.
        No-op si no hay pdf_storage, si no hay selección, si el contrato
        seleccionado no está entre los recuperados, o si ya tiene PDF.
        """
        if self._pdf_storage is None:
            return

        try:
            selected_codigo = self._repository.get_selected_contrato_codigo(
                document_id=merge_document_id,
            )
        except Exception:  # noqa: BLE001
            selected_codigo = None
        if not selected_codigo:
            return

        # ¿Ya tiene PDF COMPLETO en BBDD? Necesitamos AMBOS:
        #   - relative_path → para que sv5 pueda descargar el PDF.
        #   - web_url       → para que el portal muestre el botón
        #                     "Abrir contrato en SharePoint".
        # La caché puede tener relative_path pero web_url=None (su filtro
        # solo exige relative_path). Si reutilizamos esa fila, el merge
        # se queda sin web_url y el botón no aparece aunque la valoración
        # funcione. Por eso re-descargamos si falta CUALQUIERA de los dos.
        try:
            existing = self._repository.get_existing_pdf_paths(
                document_id=merge_document_id,
            )
        except Exception:  # noqa: BLE001
            existing = {}
        prev = existing.get(selected_codigo)
        if prev is not None and prev[1] and prev[2]:
            # prev = (gra_rep_ide, relative_path, web_url) — completo.
            return

        # Buscamos el DTO del contrato seleccionado para tener su
        # gra_rep_ide (necesario para descargar de Sigrid).
        target = next(
            (c for c in contratos if c.codigo_contrato == selected_codigo),
            None,
        )
        if target is None or target.gra_rep_ide is None:
            logger.info(
                "%s Paso 9: contrato seleccionado %s sin gra_rep_ide o no "
                "recuperado; no se puede garantizar PDF. doc=%s",
                _LOG_PREFIX, selected_codigo, merge_document_id,
            )
            return

        logger.info(
            "%s Paso 9: contrato seleccionado %s con PDF incompleto "
            "(rel=%s web_url=%s); forzando descarga (gra_rep_ide=%s). doc=%s",
            _LOG_PREFIX, selected_codigo,
            bool(prev[1]) if prev else False,
            bool(prev[2]) if prev else False,
            target.gra_rep_ide, merge_document_id,
        )
        rel_path, web_url = self._download_and_store_pdf(
            document_id=merge_document_id,
            contrato=target,
        )
        if rel_path is None and web_url is None:
            logger.warning(
                "%s Paso 9: no se pudo garantizar el PDF del contrato %s. "
                "doc=%s",
                _LOG_PREFIX, selected_codigo, merge_document_id,
            )

    def _try_cache_hit(
        self,
        *,
        merge_document_id: str,
        codigo_obra: str,
        cif_proveedor: str,
    ) -> ContratoEnrichmentResult | None:
        """Intenta servir el contrato desde caché. Si hay hit, copia el
        contrato cacheado a ``albaran_contratos_merge`` con el
        ``document_id`` actual y devuelve el contrato encontrado.

        Devuelve ``None`` en cualquier caso de miss (incluyendo errores
        de lectura, fecha del albarán no parseable o ausencia de
        ``ContratoCachePort``).

        F-142: es ``_leer_cache`` (decide el hit, sin escribir) más
        ``_copiar_cache_al_merge``; la conducta no cambia (R4).
        """
        cached = self._leer_cache(
            merge_document_id=merge_document_id,
            codigo_obra=codigo_obra,
            cif_proveedor=cif_proveedor,
        )
        if cached is None:
            return None
        return self._copiar_cache_al_merge(
            merge_document_id=merge_document_id, cached=cached,
        )

    def _leer_cache(
        self,
        *,
        merge_document_id: str,
        codigo_obra: str,
        cif_proveedor: str,
    ) -> ContratoEnrichmentResult | None:
        """Decide el hit de caché para (obra, CIF, fecha del albarán) SIN
        escribir nada (F-142: así se prueba un alias antes de pasar a él).
        ``None`` en cualquier miss."""
        # Necesitamos la fecha del albarán para evaluar la vigencia.
        try:
            fecha_iso = self._repository.get_merge_fecha(
                document_id=merge_document_id,
            )
        except AttributeError:
            # Fallback si el repositorio no tiene get_merge_fecha
            # (compatibilidad hacia atrás): cache miss.
            logger.info(
                "%s repo.get_merge_fecha no disponible; sin cache. doc=%s",
                _LOG_PREFIX,
                merge_document_id,
            )
            return None
        except Exception:
            logger.exception(
                "%s Fallo leyendo fecha del merge; cache miss. doc=%s",
                _LOG_PREFIX,
                merge_document_id,
            )
            return None

        fecha_int = _fecha_iso_a_yyyymmdd(fecha_iso)
        if fecha_int is None:
            logger.info(
                "%s fecha_albaran no parseable (%r); cache miss. doc=%s",
                _LOG_PREFIX,
                fecha_iso,
                merge_document_id,
            )
            return None

        try:
            assert self._cache is not None
            cached = self._cache.find_active_contrato(
                codigo_obra=codigo_obra,
                cif_proveedor=cif_proveedor,
                fecha_albaran_yyyymmdd=fecha_int,
            )
        except Exception:
            logger.exception(
                "%s Fallo consultando caché; se delega a Sigrid. doc=%s",
                _LOG_PREFIX,
                merge_document_id,
            )
            return None

        if cached is None:
            logger.info(
                "%s CACHE MISS obra=%s cif=%s fecha=%s. doc=%s",
                _LOG_PREFIX,
                codigo_obra,
                cif_proveedor,
                fecha_int,
                merge_document_id,
            )
            return None

        # Reparación de caché incompleta (jun 2026): si el contrato
        # cacheado NO tiene PDF en SharePoint y tenemos pdf_storage,
        # degradamos el hit a MISS para que el flujo siga a Sigrid,
        # aplique la selección de documentos vigente (Words combinados /
        # PDF sin audit-trail), suba el PDF y reescriba la caché ya
        # completa. Sin esto, una caché escrita cuando el PDF fallaba
        # (o cuando el criterio antiguo ignoraba los contratos cuyo
        # único documento es Word) propagaba "sin PDF" a TODOS los
        # albaranes futuros del mismo proveedor+obra, y la valoración
        # corría sin contrato (Fase 1B imposible).
        if (
            cached.pdf_sharepoint_relative_path is None
            and self._pdf_storage is not None
        ):
            logger.info(
                "%s CACHE HIT INCOMPLETO (sin PDF) obra=%s cif=%s "
                "codigo=%s gra_rep_ide=%s -> se trata como MISS para "
                "regenerar el PDF desde Sigrid. doc=%s",
                _LOG_PREFIX,
                codigo_obra,
                cif_proveedor,
                cached.codigo_contrato,
                cached.gra_rep_ide,
                merge_document_id,
            )
            return None

        logger.info(
            "%s CACHE HIT obra=%s cif=%s fecha=%s -> codigo=%s "
            "vigencia=[%s, %s] fecha_alta=%s gra_rep_ide=%s pdf_path=%s. doc=%s",
            _LOG_PREFIX,
            codigo_obra,
            cif_proveedor,
            fecha_int,
            cached.codigo_contrato,
            cached.vigencia_desde,
            cached.vigencia_hasta,
            cached.fecha_alta_contrato,
            cached.gra_rep_ide,
            cached.pdf_sharepoint_relative_path,
            merge_document_id,
        )
        return cached

    def _copiar_cache_al_merge(
        self,
        *,
        merge_document_id: str,
        cached: ContratoEnrichmentResult,
    ) -> ContratoEnrichmentResult | None:
        """Hit: copia el contrato cacheado al merge con ``replace_contratos``
        (reusa los paths del PDF si los tenía). ``None`` si falla."""
        try:
            self._repository.replace_contratos(
                document_id=merge_document_id,
                contratos=[cached],
            )
        except Exception:
            logger.exception(
                "%s FALLO escribiendo contrato cacheado al merge. doc=%s",
                _LOG_PREFIX,
                merge_document_id,
            )
            return None

        return cached

    def _download_and_store_pdf(
        self,
        *,
        document_id: str,
        contrato: ContratoEnrichmentResult,
    ) -> tuple[str | None, str | None]:
        """Descarga + sube + actualiza BBDD para un contrato concreto.

        Silencia todas las excepciones: el objetivo es que un contrato
        con problema de PDF no impida procesar los otros. Lo grave se
        loguea como exception; lo esperado como warning.

        Returns
        -------
        tuple[str | None, str | None]
            ``(relative_path, web_url)`` si la descarga + subida + UPDATE
            de BBDD ha ido bien. ``(None, None)`` en cualquier otro
            caso (sin pdf_storage, sin gra_rep_ide, fallo de descarga,
            fallo de subida o fallo de UPDATE).

            El caller debe usar estos paths para reconstruir el DTO en
            memoria (``ContratoEnrichmentResult`` es ``frozen=True``,
            no se puede mutar). De lo contrario, el paso C (caché) verá
            ``pdf_sharepoint_* = None`` y persistirá una caché inútil.
        """
        if self._pdf_storage is None:
            return None, None
        if contrato.gra_rep_ide is None:
            return None, None

        try:
            payload = self._client.download_contrato_pdf(
                gra_rep_ide=contrato.gra_rep_ide,
            )
        except Exception:
            logger.exception(
                "%s FALLO descarga PDF. codigo=%s gra_rep_ide=%s",
                _LOG_PREFIX,
                contrato.codigo_contrato,
                contrato.gra_rep_ide,
            )
            return None, None

        if payload is None:
            logger.warning(
                "%s Descarga PDF devolvió vacío. codigo=%s gra_rep_ide=%s",
                _LOG_PREFIX,
                contrato.codigo_contrato,
                contrato.gra_rep_ide,
            )
            return None, None

        try:
            stored = self._pdf_storage.upload_contrato_pdf(
                filename=payload.filename,
                file_bytes=payload.content,
                codigo_contrato=contrato.codigo_contrato,
                gra_rep_ide=contrato.gra_rep_ide,
            )
        except Exception:
            logger.exception(
                "%s FALLO subida PDF a SharePoint. codigo=%s gra_rep_ide=%s",
                _LOG_PREFIX,
                contrato.codigo_contrato,
                contrato.gra_rep_ide,
            )
            return None, None

        try:
            self._repository.update_contrato_pdf_paths(
                document_id=document_id,
                codigo_contrato=contrato.codigo_contrato,
                relative_path=stored.relative_path,
                web_url=stored.web_url,
            )
            logger.info(
                "%s PDF OK codigo=%s gra_rep_ide=%s -> %s",
                _LOG_PREFIX,
                contrato.codigo_contrato,
                contrato.gra_rep_ide,
                stored.relative_path,
            )
        except Exception:
            logger.exception(
                "%s FALLO persistiendo paths del PDF. codigo=%s",
                _LOG_PREFIX,
                contrato.codigo_contrato,
            )
            return None, None

        # ---- Markdown del contrato (markitdown / LibreOffice) ----
        # Se sube junto al PDF para que la IA (sv5) lo consuma. Best-effort:
        # si falla, el contrato sigue valiendo (se mantiene el PDF). El
        # ``markdown`` lo genera el cliente Sigrid al combinar las fuentes.
        md_text = getattr(payload, "markdown", None)
        if md_text:
            try:
                stored_md = self._pdf_storage.upload_contrato_md(
                    markdown=md_text,
                    codigo_contrato=contrato.codigo_contrato,
                    gra_rep_ide=contrato.gra_rep_ide,
                )
                logger.info(
                    "%s MD OK codigo=%s -> %s (%s chars)",
                    _LOG_PREFIX,
                    contrato.codigo_contrato,
                    stored_md.relative_path,
                    len(md_text),
                )
                # Persistimos el path del MD si el repositorio lo soporta
                # (defensivo: funciona aunque aún no exista el método).
                _persist_md = getattr(
                    self._repository, "update_contrato_md_paths", None
                )
                if callable(_persist_md):
                    _persist_md(
                        document_id=document_id,
                        codigo_contrato=contrato.codigo_contrato,
                        relative_path=stored_md.relative_path,
                        web_url=stored_md.web_url,
                    )
            except Exception:
                logger.exception(
                    "%s FALLO subiendo/persistiendo MD codigo=%s (se continua).",
                    _LOG_PREFIX,
                    contrato.codigo_contrato,
                )
        else:
            logger.info(
                "%s sin markdown en el payload del contrato codigo=%s "
                "(revisa que LibreOffice/markitdown esten disponibles).",
                _LOG_PREFIX,
                contrato.codigo_contrato,
            )

        # El UPDATE de BBDD ha ido bien. Devolvemos los paths al caller
        # para que reconstruya el DTO en memoria. Si NO los propagara,
        # el paso C (caché) escribiría pdf_sharepoint_* = None en
        # contratos_cache y rompería la reutilización de PDFs en
        # albaranes futuros que apunten al mismo contrato.
        return stored.relative_path, stored.web_url


class _LineaScoring:
    """Adaptador de una fila de albaran_lines_merge para el selector."""

    def __init__(self, row: dict) -> None:
        self.codigo = row.get("codigo")
        self.concepto = row.get("concepto")
        self.contexto_linea = None
        raw = row.get("contexto_linea_json")
        if raw:
            try:
                data = json.loads(raw) if isinstance(raw, str) else raw
                if isinstance(data, dict):
                    self.contexto_linea = _CtxScoring(data)
            except Exception:  # noqa: BLE001
                self.contexto_linea = None


class _CtxScoring:
    def __init__(self, data: dict) -> None:
        self.tipo_familia = data.get("tipo_familia")
        self.descripcion_extendida = data.get("descripcion_extendida")
