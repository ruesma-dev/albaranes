# infrastructure/database/sqlalchemy_albaran_repository.py
from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Type

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError

from application.services.albaran_confidence_service import (
    UMBRAL_CLASIFICACION_CONFIANZA_POR_DEFECTO,
    AlbaranConfidenceService,
    LineMergeResult,
)
from domain.models.contrato_models import (
    RESULTADOS_BUSQUEDA_CONTRATOS,
    ContratoEnrichmentResult,
)
from domain.models.extraction_models import (
    CabeceraAlbaran,
    ExtractionEnvelope,
    LineaAlbaran,
    ProviderExtractionEnvelope,
)
from domain.models.header_resolution_models import (
    MOTIVO_PROVEEDOR_ALIAS,
    MOTIVO_PROVEEDOR_CORREGIDO,
    MOTIVO_PROVEEDOR_NO_CASA,
    NOTA_CIF_PROPIO_PREFIJO,
    NOTA_PROVEEDOR_ALIAS_PREFIJO,
    NOTA_PROVEEDOR_CORREGIDO_PREFIJO,
    MergeHeaderForResolution,
)
from domain.models.persistence_models import ExistingDocument, StoredFile
from domain.ports.albaran_repository import AlbaranRepository
from infrastructure.database.orm_contrato_models import (
    AlbaranContratoLineMergeOrm,
    AlbaranContratoMergeOrm,
)
from infrastructure.database.orm_models import (
    AlbaranDocumentMergeOrm,
    AlbaranDocumentOrm,
    AlbaranLineMergeOrm,
    AlbaranLineOrm,
    Base,
)
from infrastructure.database.session_factory import SessionFactory
from ruesma_comun.alta_sigrid import ESTADOS_ALTA_BLOQUEANTES
from ruesma_comun.contratos import ClasificacionAlbaran
from ruesma_comun.proveedores import normalizar_cif

logger = logging.getLogger(__name__)

DocumentOrmType = Type[AlbaranDocumentOrm] | Type[AlbaranDocumentMergeOrm]
LineOrmType = Type[AlbaranLineOrm] | Type[AlbaranLineMergeOrm]

# (F-053 · R45) Alta en Sigrid de los merges de un PDF, en solo lectura y con
# los merges bloqueados: ``save`` no borra uno con un alta bloqueante. Son DOS
# sentencias a propósito (H4): en READ COMMITTED la instantánea se toma al
# empezar la sentencia, así que una sola que esperase el cerrojo no vería el
# alta que sv9 confirma mientras tanto. Primero el cerrojo; después, ya con
# él, la lectura del alta con instantánea nueva. Ninguna filtra por
# ``is_active``: R45 cubre también la papelera.
_SQL_EXISTE_TABLA_ALTAS = text(
    "SELECT to_regclass('albaran_altas_sigrid') IS NOT NULL"
)
_SQL_BLOQUEAR_MERGES_DEL_SHA = text(
    "SELECT id FROM albaran_documents_merge WHERE source_sha256 = :sha FOR UPDATE"
)
_SQL_ALTAS_DE_LOS_MERGES = text(
    "SELECT document_id, estado, sigrid_cod FROM albaran_altas_sigrid "
    "WHERE document_id = ANY(:ids)"
)


def campos_clasificacion_merge(
    clasificacion: ClasificacionAlbaran | None,
) -> Dict[str, Any]:
    """Los seis campos de ``albaran_documents_merge`` (F-043 · R22).

    Traduce la clasificación de DOCUMENTO que decidió la IA a las
    columnas del merge. Se aplica SOLO a ``albaran_documents_merge``:
    las tablas por proveedor son auditoría forense y ni siquiera tienen
    esas columnas.

    ``None`` devuelve ``{}`` a propósito. Un envelope sin clasificación
    —un documento anterior a esta feature— deja las columnas a NULL:
    sv3 NO reconstruye la familia por código LER, texto ni CIF (R11,
    decisión del humano del 2026-08-25); lo que hace es marcar el
    documento a revisión con ``clasificacion_ausente``. Si aquí se
    escribiera ``generico``/0/``ausente``, sv5 leería una clasificación
    donde no la hay y los documentos viejos dejarían de comportarse como
    hoy, que es exactamente lo que R27 prohíbe.

    Los dos recortes son defensivos: ``tipologia`` es VARCHAR(32) y
    ``tipologia_origen`` VARCHAR(16), y un valor más largo no puede
    tumbar el INSERT del albarán entero por un campo informativo.
    """
    if clasificacion is None:
        return {}
    return {
        "tipologia": clasificacion.familia[:32],
        "tipologia_confianza_pct": clasificacion.confianza_pct,
        "tipologia_motivo": clasificacion.motivo,
        "tipologia_origen": clasificacion.origen[:16],
        "tipologia_mixta": clasificacion.mixto,
        "tipologia_secundarias_json": json.dumps(
            clasificacion.familias_secundarias,
            ensure_ascii=False,
        ),
    }


def _dump_contexto_linea(ctx) -> str | None:
    """Serializa un ``ContextoLinea`` (o equivalente) a JSON string.

    Usado al persistir líneas en ``albaran_lines`` y
    ``albaran_lines_merge``. Tolera:
      - ``None`` (la línea no es de familia compleja) → devuelve None.
      - Un ``BaseModel`` Pydantic con ``model_dump()`` → usa exclude_none.
      - Un dict (defensivo) → serializa filtrando Nones.
      - Cualquier otra cosa → None (nunca lanza).

    No guardamos ``{}`` — si el modelo no aporta nada, devolvemos None
    para que la columna quede limpia.
    """
    if ctx is None:
        return None
    try:
        data = ctx.model_dump(exclude_none=True)
    except AttributeError:
        if isinstance(ctx, dict):
            data = {k: v for k, v in ctx.items() if v is not None}
        else:
            return None
    except Exception:
        return None
    if not data:
        return None
    return json.dumps(data, ensure_ascii=False)


# =============================================================================
# NOTA HISTÓRICA — DDL de valoración eliminado.
#
# Antes existía aquí ``_VALUATION_DDL`` con las tablas de valoración
# (albaran_valuations, albaran_line_valuations, contrato_lines_derived)
# REPLICADAS desde el servicio 6. El servicio 3 las creaba al arrancar
# como "doble red de seguridad".
#
# Esa duplicación fue la causa del bug del 2026-05: cuando el sv6 añadió
# una columna nueva (``descuento_albaran_aplicado``), el sv3 la creaba
# con el schema viejo y el sv6 ya no podía actualizarla.
#
# Refactor "schema contributors" (mayo 2026):
#   * El sv6 es ahora la ÚNICA fuente de verdad para las tablas de
#     valoración. Expone ``GET /schema/ddl`` con su DDL.
#   * El sv7 (orquestador) descubre los contributors de sv3 y sv6 y
#     aplica todo el DDL en orden topológico al arrancar.
#   * El sv3 contribuye solo lo SUYO (ver ``schema_contribution.py``).
# =============================================================================


# ====================================================================== #
# Marcas de revision (ago 2026, F-002).
#
# Logica PURA de las tres marcas que dejan las redes deterministas sobre
# un documento: motivos en ``review_reasons_json`` (lista JSON) y notas en
# ``review_notes`` (texto, una nota por linea, con prefijo). Vive fuera de
# la clase a proposito: asi se puede probar sin BBDD, que es justo la
# parte con reglas (idempotencia, dedupe, JSON roto) donde estan los
# errores. La clase solo aporta la transaccion.
# ====================================================================== #

#: Prefijo de la nota que deja la red de obra. Tambien es la clave por la
#: que se RETIRA cuando la obra se valida (idempotencia en reprocesos).
NOTA_OBRA_PREFIJO = "[AVISO] Obra"

#: Prefijo de los motivos que retira ``retirar_revision_obra``.
MOTIVO_OBRA_PREFIJO = "obra_"


def _motivos_de_json(reasons_json: str | None) -> list[str]:
    """Lista de motivos a partir de la columna. JSON roto o de otro tipo
    se trata como lista vacia: perder un motivo es mejor que reventar la
    persistencia por un dato historico mal formado."""
    if not (reasons_json or "").strip():
        return []
    try:
        cargado = json.loads(reasons_json)
    except (TypeError, ValueError):
        logger.warning(
            "[revision] review_reasons_json no es JSON valido; se trata "
            "como lista vacia. valor=%r", reasons_json,
        )
        return []
    if not isinstance(cargado, list):
        logger.warning(
            "[revision] review_reasons_json no es una lista; se trata "
            "como lista vacia. tipo=%s", type(cargado).__name__,
        )
        return []
    return [str(m) for m in cargado]


def anadir_motivo_revision(reasons_json: str | None, motivo: str) -> str:
    """Devuelve el JSON con ``motivo`` anadido, SIN duplicarlo.

    Idempotente: reprocesar el mismo documento no engorda la lista.
    """
    motivos = _motivos_de_json(reasons_json)
    if motivo not in motivos:
        motivos.append(motivo)
    return json.dumps(motivos, ensure_ascii=False, indent=2)


def quitar_motivos_con_prefijo(
    reasons_json: str | None, prefijo: str,
) -> str | None:
    """Devuelve el JSON sin los motivos que empiecen por ``prefijo``.

    ``None`` si no queda ninguno (columna a NULL, como estaba antes de la
    primera marca).
    """
    motivos = [
        m for m in _motivos_de_json(reasons_json)
        if not m.startswith(prefijo)
    ]
    if not motivos:
        return None
    return json.dumps(motivos, ensure_ascii=False, indent=2)


def depurar_motivos_proveedor(
    reasons_json: str | None, cif_actual: str | None,
) -> tuple[str | None, bool]:
    """Motivos de proveedor que siguen vivos para el CIF actual del merge.

    (F-062 · R15, R16) Quita ``proveedor_cif_no_casa:<x>`` y
    ``proveedor_cif_corregido:<leido>><aplicado>`` cuyo CIF (``x`` o el
    aplicado, tras el ULTIMO ``>``) normalizado no es ``cif_actual``
    normalizado. Desde F-142 (R15) quita igual ``proveedor_alias:<leido>>
    <alias>``. Los demas motivos no se tocan.

    Devuelve ``(json, retiro_correccion)``. Sin nada que quitar devuelve
    el JSON tal cual llego (el llamador no escribe); si no queda ningun
    motivo, ``None`` (como ``quitar_motivos_con_prefijo``). Quien necesite
    saber si cayo un alias usa ``depurar_motivos_proveedor_con_alias``.
    """
    json_vivos, retiro_correccion, _ = depurar_motivos_proveedor_con_alias(
        reasons_json, cif_actual,
    )
    return json_vivos, retiro_correccion


def depurar_motivos_proveedor_con_alias(
    reasons_json: str | None, cif_actual: str | None,
) -> tuple[str | None, bool, bool]:
    """Como ``depurar_motivos_proveedor`` y, ademas, si cayo un alias.

    (F-142 · R15) Devuelve ``(json, retiro_correccion, retiro_alias)``: la
    tercera marca dice al llamador que quite la nota ``[ALIAS] Proveedor``.
    """
    actual = normalizar_cif(cif_actual)
    motivos = _motivos_de_json(reasons_json)
    vivos: list[str] = []
    retiro_correccion = False
    retiro_alias = False
    for motivo in motivos:
        if motivo.startswith(MOTIVO_PROVEEDOR_NO_CASA):
            cif = motivo[len(MOTIVO_PROVEEDOR_NO_CASA):]
        elif motivo.startswith(MOTIVO_PROVEEDOR_CORREGIDO):
            cif = motivo[len(MOTIVO_PROVEEDOR_CORREGIDO):].rpartition(">")[2]
        elif motivo.startswith(MOTIVO_PROVEEDOR_ALIAS):
            cif = motivo[len(MOTIVO_PROVEEDOR_ALIAS):].rpartition(">")[2]
        else:
            vivos.append(motivo)
            continue
        if normalizar_cif(cif) == actual:
            vivos.append(motivo)
            continue
        if motivo.startswith(MOTIVO_PROVEEDOR_CORREGIDO):
            retiro_correccion = True
        elif motivo.startswith(MOTIVO_PROVEEDOR_ALIAS):
            retiro_alias = True
    if len(vivos) == len(motivos):
        return reasons_json, False, False
    if not vivos:
        return None, retiro_correccion, retiro_alias
    return (
        json.dumps(vivos, ensure_ascii=False, indent=2),
        retiro_correccion,
        retiro_alias,
    )


def sustituir_nota_por_prefijo(
    notas: str | None, *, prefijo: str, nota: str | None,
) -> str | None:
    """Reemplaza la nota vigente de ``prefijo`` por ``nota``.

    Con ``nota=None`` solo retira la vigente. Devuelve ``None`` cuando no
    queda texto. Es la operacion idempotente que necesitan las redes: la
    nota no se acumula al reprocesar y no contradice lo que ve el revisor.
    """
    lineas = [
        ln for ln in str(notas or "").splitlines()
        if not ln.strip().startswith(prefijo)
    ]
    if nota:
        lineas.append(nota)
    return "\n".join(lineas).strip() or None


@dataclass(frozen=True)
class RawProviderSpec:
    provider_origin: str
    provider_envelope: ProviderExtractionEnvelope
    ia_input_payload: Dict[str, Any]
    ia_output_payload: Dict[str, Any]
    ia_input_relative_path: str | None
    ia_input_web_url: str | None
    ia_output_relative_path: str | None
    ia_output_web_url: str | None
    document_confidence_pct: float | None


class SqlAlchemyAlbaranRepository(AlbaranRepository):
    def __init__(
        self,
        session_factory: SessionFactory,
        *,
        clasificacion_confianza_minima_pct: float = (
            UMBRAL_CLASIFICACION_CONFIANZA_POR_DEFECTO
        ),
    ) -> None:
        """``clasificacion_confianza_minima_pct`` (F-043 · R28) es el
        umbral por debajo del cual la clasificación de la IA manda el
        documento a revisión. Lo inyectan los dos puntos de composición
        desde `Settings`; el defecto deja el servicio en pie sin ellos."""
        self._session_factory = session_factory
        self._initialized_generation: int | None = None
        self._confidence_service = AlbaranConfidenceService(
            clasificacion_confianza_minima_pct=(
                clasificacion_confianza_minima_pct
            ),
        )

    def initialize(self) -> None:
        self._session_factory.ensure_database_and_engine()
        current_generation = self._session_factory.generation
        if self._initialized_generation == current_generation:
            return

        self._rename_legacy_merge_tables()
        Base.metadata.create_all(self._session_factory.engine)
        self._ensure_compatible_schema()
        self._initialized_generation = current_generation

    def _rename_legacy_merge_tables(self) -> None:
        statements = [
            (
                "ALTER TABLE IF EXISTS albaran_documents_gem "
                "RENAME TO albaran_documents_merge"
            ),
            (
                "ALTER TABLE IF EXISTS albaran_lines_gem "
                "RENAME TO albaran_lines_merge"
            ),
        ]
        with self._session_factory.create_session() as session:
            merge_exists = session.scalar(
                text(
                    "SELECT to_regclass('public.albaran_documents_merge') IS NOT NULL"
                )
            )
            if merge_exists:
                session.rollback()
                return
            for ddl in statements:
                session.execute(text(ddl))
            session.commit()

    def _ensure_compatible_schema(self) -> None:
        document_tables = (
            ("albaran_documents", "openai"),
            ("albaran_documents_merge", "gemini_filled"),
        )
        line_tables = (
            ("albaran_lines", "openai"),
            ("albaran_lines_merge", "gemini_filled"),
        )
        alter_statements: list[str] = []

        for table_name, default_provider in document_tables:
            alter_statements.extend(
                [
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS provider_origin VARCHAR(32)",
                    (
                        f"UPDATE {table_name} SET provider_origin = '{default_provider}' "
                        "WHERE provider_origin IS NULL"
                    ),
                    f"ALTER TABLE {table_name} ALTER COLUMN provider_origin SET NOT NULL",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS source_document_id VARCHAR(64)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS document_storage_ref VARCHAR(1024)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS source_attachment_filename VARCHAR(255)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS source_attachment_mime_type VARCHAR(255)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS source_attachment_sha256 VARCHAR(64)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS page_number INTEGER",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS page_count INTEGER",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS ia_input_json TEXT",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS ia_output_json TEXT",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS ia_input_relative_path VARCHAR(1024)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS ia_input_web_url VARCHAR(1024)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS ia_output_relative_path VARCHAR(1024)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS ia_output_web_url VARCHAR(1024)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS raw_context_json TEXT",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS confidence_pct_calc DOUBLE PRECISION",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS review_required BOOLEAN",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS review_reasons_json TEXT",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS comparison_summary_json TEXT",
                    # Soft-delete (jun 2026): borrado lógico + auditoría.
                    # is_active NOT NULL DEFAULT true marca como activas las
                    # filas existentes al migrar.
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT true",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS deleted_at_utc VARCHAR(64)",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS deleted_by VARCHAR(255)",
                    (
                        f"UPDATE {table_name} SET source_document_id = source_sha256 "
                        "WHERE source_document_id IS NULL"
                    ),
                    (
                        f"UPDATE {table_name} SET document_storage_ref = sharepoint_relative_path "
                        "WHERE document_storage_ref IS NULL"
                    ),
                ]
            )

        for table_name, default_provider in line_tables:
            alter_statements.extend(
                [
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS provider_origin VARCHAR(32)",
                    (
                        f"UPDATE {table_name} SET provider_origin = '{default_provider}' "
                        "WHERE provider_origin IS NULL"
                    ),
                    f"ALTER TABLE {table_name} ALTER COLUMN provider_origin SET NOT NULL",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS confidence_pct_calc DOUBLE PRECISION",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS line_match_score DOUBLE PRECISION",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS comparison_status_json TEXT",
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS field_scores_json TEXT",
                    # Unidad de medida por línea. Antes no se persistía
                    # (el svc5 leía NULL::text y el prefilter la
                    # clasificaba como 'unknown'). Ahora la guardamos
                    # para que el valorador pueda trabajar con la
                    # unidad real.
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS unidad_medida VARCHAR(32)",
                    # Contexto estructural de la línea (familia hormigón /
                    # combustible / alquiler_maquinaria / otro). Ver
                    # domain/models/contexto_linea.py. Idempotente.
                    f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS contexto_linea_json TEXT",
                ]
            )

        alter_statements.append(
            "ALTER TABLE albaran_documents_merge "
            "ADD COLUMN IF NOT EXISTS selected_contrato_codigo VARCHAR(64)"
        )

        # Columnas nuevas en albaran_contratos_merge.
        alter_statements.extend(
            [
                "ALTER TABLE albaran_contratos_merge "
                "ADD COLUMN IF NOT EXISTS gra_rep_ide INTEGER",
                "ALTER TABLE albaran_contratos_merge "
                "ADD COLUMN IF NOT EXISTS pdf_sharepoint_relative_path VARCHAR(1024)",
                "ALTER TABLE albaran_contratos_merge "
                "ADD COLUMN IF NOT EXISTS pdf_sharepoint_web_url VARCHAR(1024)",
                "ALTER TABLE albaran_contratos_merge "
                "ADD COLUMN IF NOT EXISTS md_sharepoint_relative_path VARCHAR(1024)",
                "ALTER TABLE albaran_contratos_merge "
                "ADD COLUMN IF NOT EXISTS md_sharepoint_web_url VARCHAR(1024)",
                "ALTER TABLE albaran_documents_merge "
                "ADD COLUMN IF NOT EXISTS selected_contrato_origen VARCHAR(32)",
                "ALTER TABLE albaran_documents_merge "
                "ADD COLUMN IF NOT EXISTS review_notes TEXT",
            ]
        )

        alter_statements.extend(
            [
                (
                    "ALTER TABLE albaran_contrato_lines_merge "
                    "ADD COLUMN IF NOT EXISTS codigo_partida VARCHAR(64)"
                ),
                (
                    "ALTER TABLE albaran_contrato_lines_merge "
                    "ADD COLUMN IF NOT EXISTS descripcion_partida TEXT"
                ),
            ]
        )

        constraint_statements = [
            (
                "ALTER TABLE albaran_documents "
                "DROP CONSTRAINT IF EXISTS albaran_documents_source_sha256_key"
            ),
            (
                "ALTER TABLE albaran_documents_merge "
                "DROP CONSTRAINT IF EXISTS uq_albaran_documents_gem_sha_provider"
            ),
            (
                "ALTER TABLE albaran_documents_merge "
                "DROP CONSTRAINT IF EXISTS albaran_documents_gem_source_sha256_key"
            ),
            # ------------------------------------------------------------ #
            # Soft-delete (jun 2026): unicidad por source_sha256 como ÍNDICE
            # PARCIAL «WHERE is_active».
            #
            # Migramos los UNIQUE globales a índices parciales: un albarán
            # borrado (is_active=false) deja de ocupar el "slot único", de
            # modo que el mismo PDF puede re-ingerirse creando uno nuevo
            # activo sin violar integridad. Cubrimos las dos formas posibles
            # (DROP CONSTRAINT y DROP INDEX) porque, según la versión, la
            # unicidad podía existir como constraint del ORM o como índice
            # creado a mano con el mismo nombre.
            # ------------------------------------------------------------ #
            # Tabla cruda por-proveedor (source_sha256, provider_origin).
            (
                "ALTER TABLE albaran_documents "
                "DROP CONSTRAINT IF EXISTS uq_albaran_documents_sha_provider"
            ),
            "DROP INDEX IF EXISTS uq_albaran_documents_sha_provider",
            (
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "uq_albaran_documents_sha_provider_active "
                "ON albaran_documents (source_sha256, provider_origin) "
                "WHERE is_active"
            ),
            # Tabla merge (la que consume sv4 y el dedup get_by_sha256).
            (
                "ALTER TABLE albaran_documents_merge "
                "DROP CONSTRAINT IF EXISTS uq_albaran_documents_merge_sha"
            ),
            "DROP INDEX IF EXISTS uq_albaran_documents_merge_sha",
            (
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "uq_albaran_documents_merge_sha_active "
                "ON albaran_documents_merge (source_sha256) "
                "WHERE is_active"
            ),
            (
                "CREATE INDEX IF NOT EXISTS ix_albaran_contratos_merge_document "
                "ON albaran_contratos_merge (document_id)"
            ),
            (
                "CREATE INDEX IF NOT EXISTS ix_albaran_contrato_lines_merge_contrato "
                "ON albaran_contrato_lines_merge (contrato_id)"
            ),
            (
                "CREATE INDEX IF NOT EXISTS ix_albaran_contrato_lines_merge_partida "
                "ON albaran_contrato_lines_merge (codigo_partida)"
            ),
            # ------------------------------------------------------------ #
            # Índices únicos PARCIALES que respaldan el UPSERT de contratos:
            #   - cabecera: ON CONFLICT (document_id, sigrid_ide)
            #   - líneas:   ON CONFLICT (contrato_id, sigrid_ide)
            # Sin ellos, el ON CONFLICT lanza "no unique or exclusion
            # constraint matching" y (antes de los savepoints) abortaba el
            # lote entero — causa raíz del e2e. Parciales (WHERE sigrid_ide
            # IS NOT NULL) para no chocar con filas legacy sin sigrid_ide.
            # IF NOT EXISTS → idempotente y seguro si ya se crearon a mano.
            # ------------------------------------------------------------ #
            (
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "uq_albaran_contratos_merge_doc_sigrid "
                "ON albaran_contratos_merge (document_id, sigrid_ide) "
                "WHERE sigrid_ide IS NOT NULL"
            ),
            (
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "uq_albaran_contrato_lines_merge_ctr_sigrid "
                "ON albaran_contrato_lines_merge (contrato_id, sigrid_ide) "
                "WHERE sigrid_ide IS NOT NULL"
            ),
        ]

        with self._session_factory.create_session() as session:
            for ddl in alter_statements + constraint_statements:
                session.execute(text(ddl))
            session.commit()

        # NOTA — El antiguo bloque que ejecutaba _VALUATION_DDL aquí
        # (creando las tablas de valoración del sv6) se ha eliminado.
        # Esa responsabilidad ahora vive en el sv6 (single source of
        # truth) y la aplica el orquestador sv7 vía su contributor.
        # Ver schema_contribution.py para los detalles.

    def get_by_sha256(self, source_sha256: str) -> ExistingDocument | None:
        self.initialize()
        with self._session_factory.create_session() as session:
            result_document = session.scalar(
                select(AlbaranDocumentMergeOrm).where(
                    AlbaranDocumentMergeOrm.source_sha256 == source_sha256,
                    # Soft-delete (jun 2026): un albarán borrado (papelera)
                    # NO cuenta como "ya existe", así que el mismo PDF se
                    # re-procesa creando uno nuevo activo. El índice único
                    # parcial «WHERE is_active» garantiza que no haya choque
                    # de claves con el borrado que sigue en la tabla.
                    AlbaranDocumentMergeOrm.is_active.is_(True),
                )
            )
            if result_document is None:
                return None
            stored_lines = session.scalar(
                select(func.count(AlbaranLineMergeOrm.id)).where(
                    AlbaranLineMergeOrm.document_id == result_document.id
                )
            )
            return ExistingDocument(
                document_id=result_document.id,
                source_sha256=result_document.source_sha256,
                sharepoint_url=(
                    result_document.sharepoint_share_url
                    or result_document.sharepoint_web_url
                ),
                stored_lines=int(stored_lines or 0),
            )

    def save(
        self,
        *,
        envelope: ExtractionEnvelope,
        context: Dict[str, Any],
        stored_file: StoredFile,
    ) -> ExistingDocument:
        self.initialize()

        email_ctx = context.get("email") or {}
        if not isinstance(email_ctx, dict):
            email_ctx = {}

        document_ctx = context.get("document") or {}
        if not isinstance(document_ctx, dict):
            document_ctx = {}

        openai_debug = envelope.debug if isinstance(envelope.debug, dict) else {}
        gemini_debug = (
            envelope.gemini.debug
            if envelope.gemini is not None and isinstance(envelope.gemini.debug, dict)
            else {}
        )
        claude_debug = (
            envelope.claude.debug
            if envelope.claude is not None and isinstance(envelope.claude.debug, dict)
            else {}
        )
        google_debug = (
            envelope.google_document_ai.debug
            if envelope.google_document_ai is not None
            and isinstance(envelope.google_document_ai.debug, dict)
            else {}
        )
        azure_debug = (
            envelope.azure_document_intelligence.debug
            if envelope.azure_document_intelligence is not None
            and isinstance(envelope.azure_document_intelligence.debug, dict)
            else {}
        )

        merge_analysis = self._confidence_service.build_merge_analysis(
            openai=envelope,
            gemini=envelope.gemini,
            claude=envelope.claude,
        )

        raw_provider_specs: list[RawProviderSpec] = [
            RawProviderSpec(
                provider_origin="openai",
                provider_envelope=envelope,
                ia_input_payload=self._coerce_dict(
                    openai_debug.get("openai_request")
                ),
                ia_output_payload=self._coerce_dict(
                    openai_debug.get("openai_response")
                ),
                ia_input_relative_path=stored_file.ia_input_relative_path,
                ia_input_web_url=stored_file.ia_input_web_url,
                ia_output_relative_path=stored_file.ia_output_relative_path,
                ia_output_web_url=stored_file.ia_output_web_url,
                document_confidence_pct=merge_analysis.openai_raw_confidence_pct,
            )
        ]
        if envelope.gemini is not None:
            raw_provider_specs.append(
                RawProviderSpec(
                    provider_origin="gemini",
                    provider_envelope=envelope.gemini,
                    ia_input_payload=self._coerce_dict(
                        gemini_debug.get("gemini_request")
                    ),
                    ia_output_payload=self._coerce_dict(
                        gemini_debug.get("gemini_response")
                    ),
                    ia_input_relative_path=stored_file.gem_input_relative_path,
                    ia_input_web_url=stored_file.gem_input_web_url,
                    ia_output_relative_path=stored_file.gem_output_relative_path,
                    ia_output_web_url=stored_file.gem_output_web_url,
                    document_confidence_pct=self._average_confidence(
                        envelope.gemini.data.lineas
                    ),
                )
            )
        if envelope.claude is not None:
            raw_provider_specs.append(
                RawProviderSpec(
                    provider_origin="claude",
                    provider_envelope=envelope.claude,
                    ia_input_payload=self._coerce_dict(
                        claude_debug.get("claude_request")
                    ),
                    ia_output_payload=self._coerce_dict(
                        claude_debug.get("claude_response")
                    ),
                    ia_input_relative_path=stored_file.cla_input_relative_path,
                    ia_input_web_url=stored_file.cla_input_web_url,
                    ia_output_relative_path=stored_file.cla_output_relative_path,
                    ia_output_web_url=stored_file.cla_output_web_url,
                    document_confidence_pct=self._average_confidence(
                        envelope.claude.data.lineas
                    ),
                )
            )
        if envelope.google_document_ai is not None:
            raw_provider_specs.append(
                RawProviderSpec(
                    provider_origin="google_document_ai",
                    provider_envelope=envelope.google_document_ai,
                    ia_input_payload=self._coerce_dict(
                        google_debug.get("google_document_ai_request")
                    ),
                    ia_output_payload=self._coerce_dict(
                        google_debug.get("google_document_ai_response")
                    ),
                    ia_input_relative_path=None,
                    ia_input_web_url=None,
                    ia_output_relative_path=None,
                    ia_output_web_url=None,
                    document_confidence_pct=self._average_confidence(
                        envelope.google_document_ai.data.lineas
                    ),
                )
            )
        if envelope.azure_document_intelligence is not None:
            raw_provider_specs.append(
                RawProviderSpec(
                    provider_origin="azure_document_intelligence",
                    provider_envelope=envelope.azure_document_intelligence,
                    ia_input_payload=self._coerce_dict(
                        azure_debug.get("azure_document_intelligence_request")
                    ),
                    ia_output_payload=self._coerce_dict(
                        azure_debug.get("azure_document_intelligence_response")
                    ),
                    ia_input_relative_path=None,
                    ia_input_web_url=None,
                    ia_output_relative_path=None,
                    ia_output_web_url=None,
                    document_confidence_pct=self._average_confidence(
                        envelope.azure_document_intelligence.data.lineas
                    ),
                )
            )

        raw_documents = [
            self._build_document_orm(
                orm_document_cls=AlbaranDocumentOrm,
                orm_line_cls=AlbaranLineOrm,
                document_id=str(uuid.uuid4()),
                provider_origin=provider_spec.provider_origin,
                provider_envelope=provider_spec.provider_envelope,
                context=context,
                email_ctx=email_ctx,
                document_ctx=document_ctx,
                stored_file=stored_file,
                ia_input_payload=provider_spec.ia_input_payload,
                ia_output_payload=provider_spec.ia_output_payload,
                ia_input_relative_path=provider_spec.ia_input_relative_path,
                ia_input_web_url=provider_spec.ia_input_web_url,
                ia_output_relative_path=provider_spec.ia_output_relative_path,
                ia_output_web_url=provider_spec.ia_output_web_url,
                raw_lines=provider_spec.provider_envelope.data.lineas,
                document_confidence_pct=provider_spec.document_confidence_pct,
                review_required=None,
                review_reasons=None,
                comparison_summary=None,
                line_results=None,
            )
            for provider_spec in raw_provider_specs
        ]

        if envelope.gemini is not None:
            merge_debug = gemini_debug
            merge_input_rel = stored_file.gem_input_relative_path
            merge_input_url = stored_file.gem_input_web_url
            merge_output_rel = stored_file.gem_output_relative_path
            merge_output_url = stored_file.gem_output_web_url
            merge_input_key = "gemini_request"
            merge_output_key = "gemini_response"
        elif envelope.claude is not None:
            merge_debug = claude_debug
            merge_input_rel = stored_file.cla_input_relative_path
            merge_input_url = stored_file.cla_input_web_url
            merge_output_rel = stored_file.cla_output_relative_path
            merge_output_url = stored_file.cla_output_web_url
            merge_input_key = "claude_request"
            merge_output_key = "claude_response"
        else:
            merge_debug = openai_debug
            merge_input_rel = stored_file.ia_input_relative_path
            merge_input_url = stored_file.ia_input_web_url
            merge_output_rel = stored_file.ia_output_relative_path
            merge_output_url = stored_file.ia_output_web_url
            merge_input_key = "openai_request"
            merge_output_key = "openai_response"

        merge_document_id = str(uuid.uuid4())
        merge_document = self._build_document_orm(
            orm_document_cls=AlbaranDocumentMergeOrm,
            orm_line_cls=AlbaranLineMergeOrm,
            document_id=merge_document_id,
            provider_origin=merge_analysis.provider_origin,
            provider_envelope=merge_analysis.merged_envelope,
            context=context,
            email_ctx=email_ctx,
            document_ctx=document_ctx,
            stored_file=stored_file,
            ia_input_payload=self._coerce_dict(merge_debug.get(merge_input_key)),
            ia_output_payload=self._coerce_dict(merge_debug.get(merge_output_key)),
            ia_input_relative_path=merge_input_rel,
            ia_input_web_url=merge_input_url,
            ia_output_relative_path=merge_output_rel,
            ia_output_web_url=merge_output_url,
            raw_lines=[item.merged_line for item in merge_analysis.line_results],
            document_confidence_pct=merge_analysis.document_confidence_pct,
            review_required=merge_analysis.review_required,
            review_reasons=merge_analysis.review_reasons,
            comparison_summary=merge_analysis.comparison_summary,
            line_results=merge_analysis.line_results,
            # (F-043 · R22) La clasificación de la IA, a sus seis
            # columnas. Solo en el merge; vacío si el envelope no la
            # traía (documento anterior a la feature).
            campos_clasificacion=campos_clasificacion_merge(
                merge_analysis.merged_envelope.data.clasificacion
            ),
        )

        with self._session_factory.create_session() as session:
            try:
                # (F-053 · R45, D1) Un merge con un alta en Sigrid
                # bloqueante NO se borra: el FK ON DELETE CASCADE se
                # llevaría el alta (también ``registrado``).
                conservado = self._conservar_por_alta(
                    session=session,
                    source_sha256=envelope.meta.source_sha256,
                )
                if conservado is not None:
                    return conservado
                self._delete_existing_records(
                    session=session,
                    source_sha256=envelope.meta.source_sha256,
                )
                for document in raw_documents:
                    session.add(document)
                session.add(merge_document)
                session.commit()
            except IntegrityError:
                session.rollback()
                existing = self.get_by_sha256(envelope.meta.source_sha256)
                if existing is None:
                    raise
                return existing

        return ExistingDocument(
            document_id=merge_document_id,
            source_sha256=envelope.meta.source_sha256,
            sharepoint_url=stored_file.share_url or stored_file.web_url,
            stored_lines=len(merge_analysis.line_results),
        )

    def update_merge_clasificacion(
        self,
        *,
        document_id: str,
        clasificacion: ClasificacionAlbaran | None,
    ) -> bool:
        """Escribe las seis columnas ``tipologia*`` de un merge EXISTENTE.

        ``save`` solo corre cuando el documento es nuevo. Un PDF ya
        persistido —re-publicar el mensaje en ``q-persistencia``, un
        re-proceso, el mismo adjunto que vuelve— entra por la rama de
        duplicado del pipeline, que re-enriquece pero no guarda: por eso
        el caso REAL SS-0003967 acabó con las seis columnas a NULL aunque
        sv2 había sellado ``residuos`` al 100 % (F-043 · R22, T31).

        ``clasificacion=None`` es un NO-OP deliberado (R27): un envelope
        sin clasificación deja las columnas como estaban. NO se infiere
        la familia por LER, producto, texto ni CIF: eso lo decide la IA.

        Devuelve ``True`` si escribió, ``False`` si no había nada que
        escribir o el documento no existe.
        """
        campos = campos_clasificacion_merge(clasificacion)
        if not campos:
            return False
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                logger.warning(
                    "[clasificacion][repo] merge %s no existe; no se "
                    "escribe la clasificación.",
                    document_id,
                )
                return False
            for columna, valor in campos.items():
                setattr(document, columna, valor)
            session.commit()
        logger.info(
            "[clasificacion][repo] doc=%s tipologia=%s confianza=%s "
            "origen=%s mixta=%s",
            document_id,
            campos["tipologia"],
            campos["tipologia_confianza_pct"],
            campos["tipologia_origen"],
            campos["tipologia_mixta"],
        )
        return True

    def update_merge_lineas_contexto(
        self,
        *,
        document_id: str,
        lineas: list[LineaAlbaran] | list[Any],
    ) -> int:
        """Escribe el ``contexto_linea`` de las líneas de un merge EXISTENTE.

        Hermana de ``update_merge_clasificacion`` y por el mismo motivo:
        ``save`` —donde ``_build_lines`` serializa el contexto— solo
        corre cuando el documento es nuevo. Un PDF ya persistido entra
        por la rama de duplicado, que no guarda, así que el contexto que
        IA2 acaba de emitir se perdía y la fila del merge se quedaba con
        el ``contexto_linea_json`` de la primera vez (NULL, si entonces
        no hubo fase 2 de familia).

        Es el dato del que cuelga TODA la maquinaria de residuos de sv6:
        ``volumen_m3`` para contar contenedores y ``codigo_ler`` para
        inyectar el incremento. El caso REAL SS-0003967 del 2026-09-11
        salió en 720,00 EUR (6 m3 × 120) en vez de 210,00 por esto,
        con la clasificación del documento correctamente puesta.

        Reglas, todas conservadoras:

        * se empareja por POSICIÓN (la línea n del sobre con la fila
          ``line_index = n``, que es como las numera ``_build_lines``) y
          solo si el sobre y el merge tienen el MISMO número de líneas;
          si no cuadran no se escribe nada y se avisa: meter el contexto
          de otra línea es peor que no meter ninguno;
        * un contexto ``None`` NO pisa lo que hubiera escrito: esto
          enriquece, no destruye (R27);
        * no se toca ningún otro campo de la línea — cantidad, concepto
          y precios son el dato del albarán y de la revisión humana.

        Devuelve cuántas filas se escribieron.
        """
        contextos = [
            _dump_contexto_linea(getattr(linea, "contexto_linea", None))
            for linea in lineas
        ]
        if not any(contextos):
            return 0
        self.initialize()
        with self._session_factory.create_session() as session:
            filas = session.scalars(
                select(AlbaranLineMergeOrm)
                .where(AlbaranLineMergeOrm.document_id == document_id)
                .order_by(AlbaranLineMergeOrm.line_index)
            ).all()
            if len(filas) != len(contextos):
                logger.warning(
                    "[contexto-linea][repo] doc=%s el sobre trae %s "
                    "líneas y el merge tiene %s; no se emparejan a "
                    "ciegas y no se escribe nada.",
                    document_id, len(contextos), len(filas),
                )
                return 0
            escritas = 0
            for fila, contexto_json in zip(filas, contextos):
                if contexto_json is None:
                    continue
                if fila.contexto_linea_json == contexto_json:
                    continue
                fila.contexto_linea_json = contexto_json
                escritas += 1
            if escritas:
                session.commit()
        logger.info(
            "[contexto-linea][repo] doc=%s líneas=%s actualizadas=%s",
            document_id, len(contextos), escritas,
        )
        return escritas

    # ================================================================== #
    # Puerto ObraMergeRepository (cumplido por duck-typing)
    # ================================================================== #
    def get_merge_obra_codigo(self, *, document_id: str) -> str | None:
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                return None
            return document.obra_codigo

    def get_merge_fecha(self, *, document_id: str) -> str | None:
        """Devuelve la fecha del albarán del merge en formato ISO."""
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                return None
            return document.fecha

    def update_merge_obra_fields(
        self,
        *,
        document_id: str,
        obra_nombre: str | None,
        obra_direccion: str | None,
    ) -> None:
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")
            document.obra_nombre = obra_nombre
            document.obra_direccion = obra_direccion
            session.commit()

    # ================================================================== #
    # Puerto HeaderMergeRepository (resolucion determinista de cabecera)
    # ================================================================== #
    def get_merge_header_for_resolution(
        self,
        *,
        document_id: str,
    ) -> MergeHeaderForResolution | None:
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                return None
            return MergeHeaderForResolution(
                obra_codigo=document.obra_codigo,
                obra_nombre=document.obra_nombre,
                obra_direccion=document.obra_direccion,
                proveedor_cif=document.proveedor_cif,
                proveedor_nombre=document.proveedor_nombre,
                proveedor_cif_origen=document.proveedor_cif_origen,
            )

    def update_merge_resolved_header(
        self,
        *,
        document_id: str,
        obra_codigo_det: str | None,
        proveedor_cif_det: str | None,
        proveedor_origen: str = "deterministic",
    ) -> None:
        """Persiste la resolucion determinista de cabecera de forma
        CONSERVADORA:
          - obra_codigo: si esta vacio y hay deduccion -> se fija y
            origen='deterministic'. Si ya habia codigo y el origen estaba
            sin marcar -> origen='ia'. Nunca pisa un origen 'manual' ni un
            codigo existente.
          - proveedor_cif: misma logica. ``proveedor_origen`` (jul 2026)
            indica COMO se dedujo el CIF: 'deterministic' (match de
            nombre, comportamiento clasico) o 'det_familia_obra'
            (deducido por familia de producto entre los proveedores con
            contrato en la obra; sv4 lo penaliza mas en la confianza).
            La columna es VARCHAR(24): se trunca defensivamente.
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")

            # El resolver SOLO devuelve *_det cuando decidio que el dato
            # actual falta o no es valido. Por eso, si llega un *_det, se
            # aplica (salvo que el revisor lo hubiera fijado a 'manual').
            # Si no llega *_det pero ya habia dato sin marcar -> 'ia'.
            cur_code = (document.obra_codigo or "").strip()
            cur_code_origen = (document.obra_codigo_origen or "").strip()
            if obra_codigo_det and cur_code_origen != "manual":
                document.obra_codigo = obra_codigo_det
                document.obra_codigo_origen = "deterministic"
            elif cur_code and not cur_code_origen:
                document.obra_codigo_origen = "ia"

            cur_cif = (document.proveedor_cif or "").strip()
            cur_cif_origen = (document.proveedor_cif_origen or "").strip()
            if proveedor_cif_det and cur_cif_origen != "manual":
                document.proveedor_cif = proveedor_cif_det
                document.proveedor_cif_origen = (
                    (proveedor_origen or "deterministic").strip()
                    or "deterministic"
                )[:24]
            elif cur_cif and not cur_cif_origen:
                document.proveedor_cif_origen = "ia"

            session.commit()

    # ================================================================== #
    # Puerto ContratoMergeRepository (cumplido por duck-typing)
    # ================================================================== #
    def get_merge_cif_and_obra(
        self,
        *,
        document_id: str,
    ) -> tuple[str | None, str | None]:
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                return None, None
            return document.proveedor_cif, document.obra_codigo

    def get_existing_pdf_paths(
        self,
        *,
        document_id: str,
    ) -> dict[str, tuple[int | None, str | None, str | None]]:
        """Mapa de PDFs ya subidos para los contratos de un documento."""
        self.initialize()
        result: dict[str, tuple[int | None, str | None, str | None]] = {}
        with self._session_factory.create_session() as session:
            rows = session.execute(
                select(
                    AlbaranContratoMergeOrm.codigo_contrato,
                    AlbaranContratoMergeOrm.gra_rep_ide,
                    AlbaranContratoMergeOrm.pdf_sharepoint_relative_path,
                    AlbaranContratoMergeOrm.pdf_sharepoint_web_url,
                ).where(AlbaranContratoMergeOrm.document_id == document_id)
            ).all()
            for codigo, ide, rel_path, web_url in rows:
                result[codigo] = (ide, rel_path, web_url)
        return result

    def importes_leidos(self, *, document_id: str) -> list[float | None]:
        """(F-075 R3) El importe leído (``precio_neto``: importe de la línea
        tras descuento, sin IVA) de cada línea del merge, en su orden. Solo
        lectura; la regla «trae importes» es ``ruesma_comun.importes``."""
        self.initialize()
        with self._session_factory.create_session() as session:
            filas = session.execute(
                text(
                    "SELECT precio_neto FROM albaran_lines_merge "
                    "WHERE document_id = :document_id "
                    "ORDER BY line_index, id"
                ),
                {"document_id": document_id},
            ).all()
        return [None if fila[0] is None else float(fila[0]) for fila in filas]

    def has_selected_contrato_with_lines(
        self,
        *,
        document_id: str,
    ) -> tuple[bool, str | None]:
        """Devuelve (hay_contrato_con_lineas, codigo_contrato_seleccionado).

        Se considera que el documento está "listo para valorar" si:
          1. ``albaran_documents_merge.selected_contrato_codigo`` no es NULL.
          2. Existe al menos una línea en ``albaran_contrato_lines_merge``
             asociada a ese contrato del documento.

        Este chequeo lo usa ``PersistAlbaranPipeline`` justo después del
        enrichment de contratos para decidir si dispara o no el trigger
        automático de valoración (servicio 6).
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            row = session.execute(
                text(
                    "SELECT d.selected_contrato_codigo AS codigo "
                    "FROM albaran_documents_merge d "
                    "WHERE d.id = :document_id "
                    "LIMIT 1"
                ),
                {"document_id": document_id},
            ).mappings().first()
            if row is None:
                return False, None

            codigo = row.get("codigo")
            if not codigo:
                return False, None

            has_lines = session.execute(
                text(
                    "SELECT 1 "
                    "FROM albaran_contratos_merge ch "
                    "JOIN albaran_contrato_lines_merge cl "
                    "  ON cl.contrato_id = ch.id "
                    "WHERE ch.document_id = :document_id "
                    "  AND ch.codigo_contrato = :codigo "
                    "LIMIT 1"
                ),
                {"document_id": document_id, "codigo": codigo},
            ).first()

            return (has_lines is not None, str(codigo))

    def get_selected_contrato_codigo(
        self,
        *,
        document_id: str,
    ) -> str | None:
        """Devuelve selected_contrato_codigo del merge. KeyError si el
        documento no existe (para que el endpoint PATCH responda 404)."""
        self.initialize()
        with self._session_factory.create_session() as session:
            row = session.execute(
                text(
                    "SELECT selected_contrato_codigo AS codigo "
                    "FROM albaran_documents_merge "
                    "WHERE id = :document_id "
                    "LIMIT 1"
                ),
                {"document_id": document_id},
            ).mappings().first()
            if row is None:
                raise KeyError(
                    f"Documento merge no encontrado: {document_id}"
                )
            codigo = row.get("codigo")
            return str(codigo) if codigo else None

    def contrato_exists_for_document(
        self,
        *,
        document_id: str,
        codigo_contrato: str,
    ) -> bool:
        """True si existe ``albaran_contratos_merge`` con ese par
        (document_id, codigo_contrato). Usado por el endpoint PATCH para
        evitar meter en BBDD un ``selected_contrato_codigo`` que apunte
        a un contrato que el enrichment no encontró."""
        self.initialize()
        with self._session_factory.create_session() as session:
            row = session.execute(
                text(
                    "SELECT 1 "
                    "FROM albaran_contratos_merge "
                    "WHERE document_id = :document_id "
                    "  AND codigo_contrato = :codigo "
                    "LIMIT 1"
                ),
                {
                    "document_id": document_id,
                    "codigo": codigo_contrato,
                },
            ).first()
            return row is not None

    def upsert_contratos(
        self,
        *,
        document_id: str,
        contratos: list[ContratoEnrichmentResult],
    ) -> None:
        """UPSERT de cabeceras + líneas de contrato por ``sigrid_ide``.

        Antes este método se llamaba ``replace_contratos`` y hacía
        DELETE+INSERT por ``document_id``. El problema: si dos albaranes
        traían el mismo contrato del ERP, en BBDD aparecían dos filas
        distintas con el mismo ``codigo_contrato`` (una por cada
        ``document_id``). Eso impedía la conciliación correcta entre
        valoraciones y contrato.

        Ahora cada cabecera y cada línea tiene un ``sigrid_ide`` (=
        ``ctr.ide`` y ``ctrpro.ide`` en el ERP, ambos INDICE PRIMARIO
        únicos y estables). Hacemos ``INSERT ... ON CONFLICT
        (sigrid_ide) DO UPDATE``: cuando el contrato ya existe se
        actualiza con los datos más frescos; cuando no, se inserta.

        Comportamiento clave (opción B — una fila de contrato POR
        DOCUMENTO):
          * La clave de UPSERT de la cabecera es ``(document_id,
            sigrid_ide)`` y la de las líneas ``(contrato_id,
            sigrid_ide)``: cada albarán tiene su PROPIA cabecera/líneas
            del contrato, con su ``document_id`` correcto. Antes la clave
            era solo ``sigrid_ide`` (una fila compartida) y el
            ``document_id`` quedaba con el del último albarán, rompiendo
            las búsquedas por documento.
          * Las líneas existentes que NO aparecen ya en la respuesta
            de Sigrid de hoy NO se borran. Si Sigrid quitara una línea
            (no debería pasar), preferimos conservarla histórica que
            eliminarla en silencio.
          * Filas SIN ``sigrid_ide`` (registros legacy o respuestas
            de Sigrid mal formadas) caen al modo INSERT clásico — se
            crean filas nuevas. Estas filas perderán el beneficio del
            UPSERT pero el sistema sigue funcionando.

        El método antiguo ``replace_contratos`` se mantiene como alias
        deprecado por compatibilidad con código que aún lo llamara.
        """
        self.initialize()
        now = datetime.now(timezone.utc).isoformat()
        with self._session_factory.create_session() as session:
            merge_doc = session.get(AlbaranDocumentMergeOrm, document_id)
            if merge_doc is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")

            cabeceras_upserted = 0
            cabeceras_inserted_legacy = 0
            cabeceras_failed = 0
            total_lines_upserted = 0
            total_lines_inserted_legacy = 0
            total_lines_failed = 0

            for contrato in contratos:
                # Savepoint por CABECERA: si el upsert de la cabecera falla
                # (p. ej. ON CONFLICT sin índice, dato corrupto), se revierte
                # SOLO este contrato y la transacción del lote sigue viva.
                cabecera_id = None
                was_upsert = False
                try:
                    with session.begin_nested():
                        cabecera_id, was_upsert = self._upsert_contrato_cabecera(
                            session=session,
                            contrato=contrato,
                            document_id=document_id,
                            now=now,
                        )
                except Exception:  # noqa: BLE001 — aislar el fallo de cabecera
                    cabecera_id = None
                    cabeceras_failed += 1
                    logger.exception(
                        "[contrato-enrichment][repo] upsert_contratos: "
                        "cabecera codigo=%s falló; se revierte su savepoint "
                        "y se continúa con el resto del lote.",
                        contrato.codigo_contrato,
                    )
                if cabecera_id is None:
                    logger.warning(
                        "[contrato-enrichment][repo] upsert_contratos: "
                        "no se pudo upsertar cabecera codigo=%s; "
                        "saltamos sus líneas.",
                        contrato.codigo_contrato,
                    )
                    continue
                if was_upsert:
                    cabeceras_upserted += 1
                else:
                    cabeceras_inserted_legacy += 1

                for line in (contrato.lines or []):
                    # Savepoint por LÍNEA: una línea defectuosa se omite sin
                    # arrastrar al resto (antes un único fallo abortaba la
                    # transacción y se perdían las 429 líneas en el commit).
                    try:
                        with session.begin_nested():
                            line_was_upsert = self._upsert_contrato_linea(
                                session=session,
                                line=line,
                                contrato_id=cabecera_id,
                                codigo_contrato=contrato.codigo_contrato,
                                now=now,
                            )
                    except Exception:  # noqa: BLE001 — aislar el fallo de línea
                        total_lines_failed += 1
                        logger.exception(
                            "[contrato-enrichment][repo] upsert_contratos: "
                            "línea de contrato codigo=%s falló; se revierte "
                            "su savepoint y se continúa.",
                            contrato.codigo_contrato,
                        )
                        continue
                    if line_was_upsert:
                        total_lines_upserted += 1
                    else:
                        total_lines_inserted_legacy += 1

            session.commit()
            logger.info(
                "[contrato-enrichment][repo] upsert_contratos: "
                "document_id=%s contratos=%s "
                "cabeceras_upsert=%s cabeceras_legacy_insert=%s "
                "cabeceras_failed=%s "
                "lineas_upsert=%s lineas_legacy_insert=%s "
                "lineas_failed=%s "
                "pdfs_con_path_inicial=%s",
                document_id,
                len(contratos),
                cabeceras_upserted,
                cabeceras_inserted_legacy,
                cabeceras_failed,
                total_lines_upserted,
                total_lines_inserted_legacy,
                total_lines_failed,
                sum(
                    1
                    for c in contratos
                    if c.pdf_sharepoint_relative_path is not None
                ),
            )

    def replace_contratos(
        self,
        *,
        document_id: str,
        contratos: list[ContratoEnrichmentResult],
    ) -> None:
        """Alias DEPRECADO de :meth:`upsert_contratos`.

        Se mantiene solo por compatibilidad con código antiguo (o tests
        que aún lo invocan). En cuanto todo el código llame a
        ``upsert_contratos``, este alias se podrá borrar.

        OJO: el comportamiento ya NO es DELETE+INSERT. Si por algún
        motivo necesitas el comportamiento antiguo de "limpiar todo lo
        del document_id y re-insertar", hablemos antes — probablemente
        es síntoma de otro problema.
        """
        logger.warning(
            "[contrato-enrichment][repo] replace_contratos() está DEPRECADO; "
            "usa upsert_contratos(). Se delega automáticamente."
        )
        return self.upsert_contratos(
            document_id=document_id,
            contratos=contratos,
        )

    @staticmethod
    def _upsert_contrato_cabecera(
        *,
        session: Any,
        contrato: ContratoEnrichmentResult,
        document_id: str,
        now: str,
    ) -> tuple[int | None, bool]:
        """Inserta o actualiza una cabecera de contrato.

        Returns
        -------
        tuple[int | None, bool]
            Par ``(cabecera_id, was_upsert)``. ``was_upsert`` es True
            si se hizo UPSERT por sigrid_ide; False si la fila no tenía
            sigrid_ide y se hizo INSERT clásico (modo legacy).
            ``cabecera_id`` es ``None`` solo si ambos caminos fallan.
        """
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        # Camino legacy: sin sigrid_ide no podemos UPSERTear → INSERT.
        if contrato.sigrid_ide is None:
            header_orm = AlbaranContratoMergeOrm(
                document_id=document_id,
                sigrid_ide=None,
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
                pdf_sharepoint_relative_path=contrato.pdf_sharepoint_relative_path,
                pdf_sharepoint_web_url=contrato.pdf_sharepoint_web_url,
                fetched_at_utc=now,
            )
            session.add(header_orm)
            session.flush()
            return int(header_orm.id), False

        # Camino normal: UPSERT por sigrid_ide.
        values = {
            "document_id": document_id,
            "sigrid_ide": contrato.sigrid_ide,
            "codigo_contrato": contrato.codigo_contrato,
            "nombre_contrato": contrato.nombre_contrato,
            "fecha_alta_contrato": contrato.fecha_alta_contrato,
            "fecha_contrato": contrato.fecha_contrato,
            "vigencia_desde": contrato.vigencia_desde,
            "vigencia_hasta": contrato.vigencia_hasta,
            "importe_total": contrato.importe_total,
            "cif_proveedor": contrato.cif_proveedor,
            "nombre_proveedor": contrato.nombre_proveedor,
            "codigo_obra": contrato.codigo_obra,
            "nombre_obra": contrato.nombre_obra,
            "gra_rep_ide": contrato.gra_rep_ide,
            "pdf_sharepoint_relative_path":
                contrato.pdf_sharepoint_relative_path,
            "pdf_sharepoint_web_url": contrato.pdf_sharepoint_web_url,
            "fetched_at_utc": now,
        }
        stmt = pg_insert(AlbaranContratoMergeOrm).values(**values)
        # Columnas a refrescar en conflicto: TODAS menos la CLAVE, que
        # ahora es (document_id, sigrid_ide). document_id forma parte de
        # la clave (opción B: una fila de contrato POR DOCUMENTO), así
        # que no se actualiza aquí.
        update_columns = {
            col: getattr(stmt.excluded, col)
            for col in (
                "codigo_contrato",
                "nombre_contrato",
                "fecha_alta_contrato",
                "fecha_contrato",
                "vigencia_desde",
                "vigencia_hasta",
                "importe_total",
                "cif_proveedor",
                "nombre_proveedor",
                "codigo_obra",
                "nombre_obra",
                "fetched_at_utc",
            )
        }
        # ------------------------------------------------------------ #
        # FIX (jun 2026) — los paths del PDF NUNCA regresan a NULL.
        #
        # Antes ``pdf_sharepoint_*`` y ``gra_rep_ide`` se machacaban con
        # EXCLUDED tal cual. El enrichment solo rellena esos campos en el
        # DTO cuando pudo REUTILIZAR un PDF previo (mismo gra_rep_ide);
        # en cualquier otro caso llegan a None y el UPSERT BORRABA los
        # paths ya guardados. Combinado con el filtro de descarga
        # "solo el contrato seleccionado" (Paso 5-bis del enrichment),
        # el resultado era: PDF subido a SharePoint pero fila sin URL →
        # el botón "Abrir contrato en SharePoint" desaparecía del
        # portal (bug reportado).
        #
        # Con COALESCE(EXCLUDED.x, tabla.x):
        #   - Si el DTO trae paths (reutilización o re-descarga ya
        #     resuelta) → se actualizan.
        #   - Si el DTO trae None → se CONSERVAN los de BBDD. Si el
        #     gra_rep_ide cambió de verdad, el Paso 7 del enrichment
        #     re-descarga y ``update_contrato_pdf_paths`` pisa los
        #     paths con los nuevos; aquí solo evitamos la regresión.
        # ------------------------------------------------------------ #
        update_columns["gra_rep_ide"] = func.coalesce(
            stmt.excluded.gra_rep_ide,
            AlbaranContratoMergeOrm.gra_rep_ide,
        )
        update_columns["pdf_sharepoint_relative_path"] = func.coalesce(
            stmt.excluded.pdf_sharepoint_relative_path,
            AlbaranContratoMergeOrm.pdf_sharepoint_relative_path,
        )
        update_columns["pdf_sharepoint_web_url"] = func.coalesce(
            stmt.excluded.pdf_sharepoint_web_url,
            AlbaranContratoMergeOrm.pdf_sharepoint_web_url,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["document_id", "sigrid_ide"],
            index_where=text("sigrid_ide IS NOT NULL"),
            set_=update_columns,
        ).returning(AlbaranContratoMergeOrm.id)
        try:
            cabecera_id = session.execute(stmt).scalar_one()
        except Exception:
            logger.exception(
                "[contrato-enrichment][repo] FALLO upsert cabecera "
                "sigrid_ide=%s codigo=%s",
                contrato.sigrid_ide,
                contrato.codigo_contrato,
            )
            return None, True
        return int(cabecera_id), True

    @staticmethod
    def _upsert_contrato_linea(
        *,
        session: Any,
        line,  # ContratoLineFromSigrid
        contrato_id: int,
        codigo_contrato: str,
        now: str,
    ) -> bool:
        """Inserta o actualiza una línea de contrato.

        Returns
        -------
        bool
            True si se hizo UPSERT por sigrid_ide; False si la línea no
            tenía sigrid_ide y se hizo INSERT clásico (legacy).
        """
        from sqlalchemy.dialects.postgresql import insert as pg_insert

        line_sigrid_ide = getattr(line, "sigrid_ide", None)

        if line_sigrid_ide is None:
            session.add(
                AlbaranContratoLineMergeOrm(
                    contrato_id=contrato_id,
                    sigrid_ide=None,
                    codigo_contrato=codigo_contrato,
                    linea=line.linea,
                    numero_linea=line.numero_linea,
                    codigo_producto=line.codigo_producto,
                    codigo_alternativo=line.codigo_alternativo,
                    unidad_medida=line.unidad_medida,
                    descripcion_linea=line.descripcion_linea,
                    uds=line.uds,
                    cantidad_servida=line.cantidad_servida,
                    cantidad_facturada=line.cantidad_facturada,
                    pendiente_servir=line.pendiente_servir,
                    precio_unitario=line.precio_unitario,
                    precio_bruto=line.precio_bruto,
                    descuentos=line.descuentos,
                    importe_linea=line.importe_linea,
                    cuota_iva=line.cuota_iva,
                    doc_origen=line.doc_origen,
                    codigo_partida=line.codigo_partida,
                    descripcion_partida=line.descripcion_partida,
                    fetched_at_utc=now,
                )
            )
            return False

        values = {
            "contrato_id": contrato_id,
            "sigrid_ide": line_sigrid_ide,
            "codigo_contrato": codigo_contrato,
            "linea": line.linea,
            "numero_linea": line.numero_linea,
            "codigo_producto": line.codigo_producto,
            "codigo_alternativo": line.codigo_alternativo,
            "unidad_medida": line.unidad_medida,
            "descripcion_linea": line.descripcion_linea,
            "uds": line.uds,
            "cantidad_servida": line.cantidad_servida,
            "cantidad_facturada": line.cantidad_facturada,
            "pendiente_servir": line.pendiente_servir,
            "precio_unitario": line.precio_unitario,
            "precio_bruto": line.precio_bruto,
            "descuentos": line.descuentos,
            "importe_linea": line.importe_linea,
            "cuota_iva": line.cuota_iva,
            "doc_origen": line.doc_origen,
            "codigo_partida": line.codigo_partida,
            "descripcion_partida": line.descripcion_partida,
            "fetched_at_utc": now,
        }
        stmt = pg_insert(AlbaranContratoLineMergeOrm).values(**values)
        update_columns = {
            col: getattr(stmt.excluded, col)
            for col in (
                # contrato_id forma parte de la CLAVE (contrato_id,
                # sigrid_ide): cada cabecera por-documento tiene su propia
                # copia de la línea, así que NO se actualiza aquí.
                "codigo_contrato",
                "linea",
                "numero_linea",
                "codigo_producto",
                "codigo_alternativo",
                "unidad_medida",
                "descripcion_linea",
                "uds",
                "cantidad_servida",
                "cantidad_facturada",
                "pendiente_servir",
                "precio_unitario",
                "precio_bruto",
                "descuentos",
                "importe_linea",
                "cuota_iva",
                "doc_origen",
                "codigo_partida",
                "descripcion_partida",
                "fetched_at_utc",
            )
        }
        stmt = stmt.on_conflict_do_update(
            index_elements=["contrato_id", "sigrid_ide"],
            index_where=text("sigrid_ide IS NOT NULL"),
            set_=update_columns,
        )
        try:
            session.execute(stmt)
        except Exception:
            logger.exception(
                "[contrato-enrichment][repo] FALLO upsert linea "
                "sigrid_ide=%s contrato_id=%s codigo_contrato=%s",
                line_sigrid_ide,
                contrato_id,
                codigo_contrato,
            )
            return False
        return True

    def update_contrato_pdf_paths(
        self,
        *,
        document_id: str,
        codigo_contrato: str,
        relative_path: str | None,
        web_url: str | None,
    ) -> None:
        """Actualiza los paths del PDF para un contrato concreto."""
        self.initialize()
        with self._session_factory.create_session() as session:
            session.execute(
                text(
                    "UPDATE albaran_contratos_merge "
                    "SET pdf_sharepoint_relative_path = :rel, "
                    "    pdf_sharepoint_web_url = :url "
                    "WHERE document_id = :doc_id "
                    "  AND codigo_contrato = :codigo"
                ),
                {
                    "rel": relative_path,
                    "url": web_url,
                    "doc_id": document_id,
                    "codigo": codigo_contrato,
                },
            )
            session.commit()
            logger.info(
                "[contrato-enrichment][repo] update_contrato_pdf_paths "
                "doc=%s codigo=%s rel=%s url=%s",
                document_id,
                codigo_contrato,
                relative_path,
                web_url,
            )

    def get_merge_lines_for_scoring(
        self, *, document_id: str
    ) -> list[dict]:
        """Lineas del albaran (codigo/concepto/contexto) para puntuar
        contratos cuando hay varios candidatos. Best-effort: si falla,
        devuelve lista vacia (no se auto-selecciona)."""
        self.initialize()
        try:
            with self._session_factory.create_session() as session:
                rows = session.execute(
                    text(
                        "SELECT codigo, concepto, contexto_linea_json "
                        "FROM albaran_lines_merge "
                        "WHERE document_id = :doc_id"
                    ),
                    {"doc_id": document_id},
                ).mappings().all()
            return [dict(r) for r in rows]
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "[contrato-selector] no se pudieron leer lineas para "
                "puntuar (%s)",
                exc,
            )
            return []

    def update_contrato_md_paths(
        self,
        *,
        document_id: str,
        codigo_contrato: str,
        relative_path: str | None,
        web_url: str | None,
    ) -> None:
        """Actualiza los paths del MARKDOWN para un contrato concreto.

        El sv5 prefiere el MD del contrato (lo manda como texto y no
        adjunta el PDF); para que lo encuentre, el enrichment persiste
        aquí el ``md_sharepoint_relative_path`` tras subirlo a SharePoint.
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            session.execute(
                text(
                    "UPDATE albaran_contratos_merge "
                    "SET md_sharepoint_relative_path = :rel, "
                    "    md_sharepoint_web_url = :url "
                    "WHERE document_id = :doc_id "
                    "  AND codigo_contrato = :codigo"
                ),
                {
                    "rel": relative_path,
                    "url": web_url,
                    "doc_id": document_id,
                    "codigo": codigo_contrato,
                },
            )
            session.commit()
            logger.info(
                "[contrato-enrichment][repo] update_contrato_md_paths "
                "doc=%s codigo=%s rel=%s url=%s",
                document_id,
                codigo_contrato,
                relative_path,
                web_url,
            )

    def set_selected_contrato(
        self,
        *,
        document_id: str,
        codigo_contrato: str | None,
        origen: str | None = None,
    ) -> None:
        """Guarda la selección. ``origen``: 'auto_unico' | 'auto_multiple'
        (selector determinista) | 'manual' | None (no tocar el origen).
        'auto_multiple' penaliza la confianza calculada en sv4."""
        self.initialize()
        with self._session_factory.create_session() as session:
            if origen is None:
                session.execute(
                    text(
                        "UPDATE albaran_documents_merge "
                        "SET selected_contrato_codigo = :codigo "
                        "WHERE id = :doc_id"
                    ),
                    {"codigo": codigo_contrato, "doc_id": document_id},
                )
            else:
                session.execute(
                    text(
                        "UPDATE albaran_documents_merge "
                        "SET selected_contrato_codigo = :codigo, "
                        "    selected_contrato_origen = :origen "
                        "WHERE id = :doc_id"
                    ),
                    {
                        "codigo": codigo_contrato,
                        "origen": origen,
                        "doc_id": document_id,
                    },
                )
            session.commit()

    def get_pertenencia_seleccion(
        self,
        *,
        document_id: str,
    ) -> tuple[str | None, list[tuple[str | None, str | None]]]:
        """(F-115 R2) Código seleccionado y ``(cif_proveedor, codigo_obra)``
        de sus filas: las del documento; si no hay, las de ese código en
        cualquier documento (``LIMIT 20``), igual que el detalle de sv4."""
        self.initialize()
        with self._session_factory.create_session() as session:
            fila = session.execute(
                text(
                    "SELECT selected_contrato_codigo FROM albaran_documents_merge "
                    "WHERE id = :doc_id"
                ),
                {"doc_id": document_id},
            ).first()
            codigo = fila[0] if fila else None
            if not codigo:
                return None, []
            propias = session.execute(
                text(
                    "SELECT cif_proveedor, codigo_obra FROM albaran_contratos_merge "
                    "WHERE document_id = :doc_id AND codigo_contrato = :codigo"
                ),
                {"doc_id": document_id, "codigo": codigo},
            ).all()
            if propias:
                return codigo, [(c, o) for c, o in propias]
            ajenas = session.execute(
                text(
                    "SELECT cif_proveedor, codigo_obra FROM albaran_contratos_merge "
                    "WHERE codigo_contrato = :codigo LIMIT 20"
                ),
                {"codigo": codigo},
            ).all()
            return codigo, [(c, o) for c, o in ajenas]

    def clear_selected_contrato(self, *, document_id: str) -> None:
        """(F-115 R2) Quita la selección de contrato y su origen."""
        self.initialize()
        with self._session_factory.create_session() as session:
            session.execute(
                text(
                    "UPDATE albaran_documents_merge "
                    "SET selected_contrato_codigo = NULL, "
                    "    selected_contrato_origen = NULL "
                    "WHERE id = :doc_id"
                ),
                {"doc_id": document_id},
            )
            session.commit()

    def remove_review_note_prefix(
        self, *, document_id: str, prefijo: str
    ) -> None:
        """Borra de ``review_notes`` las lineas que empiecen por ``prefijo``.

        Se usa para retirar el aviso "[ACCION REQUERIDA] ... falta CIF ..."
        cuando el dato YA se ha resuelto (p.ej. el revisor lo corrigio y el
        enrichment ya encuentra contratos). Si no, el aviso se queda pegado
        y contradice lo que ve el usuario en pantalla.
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            fila = session.execute(
                text(
                    "SELECT review_notes FROM albaran_documents_merge "
                    "WHERE id = :doc_id"
                ),
                {"doc_id": document_id},
            ).first()
            if not fila or not fila[0]:
                return
            lineas = [
                ln for ln in str(fila[0]).splitlines()
                if not ln.strip().startswith(prefijo)
            ]
            nuevo = "\n".join(lineas).strip() or None
            if nuevo == fila[0]:
                return
            session.execute(
                text(
                    "UPDATE albaran_documents_merge "
                    "SET review_notes = :notas WHERE id = :doc_id"
                ),
                {"notas": nuevo, "doc_id": document_id},
            )
            session.commit()
            logger.info(
                "[contrato-enrichment][repo] retirado aviso obsoleto (%s) "
                "de review_notes doc=%s",
                prefijo, document_id,
            )

    def append_review_note(
        self, *, document_id: str, nota: str
    ) -> None:
        """Añade una nota (nueva línea) a review_notes sin pisar lo que
        hubiera. Usada p.ej. para avisar de la auto-selección de contrato
        entre varios candidatos."""
        self.initialize()
        with self._session_factory.create_session() as session:
            # IDEMPOTENTE: si la MISMA nota ya esta, no la duplicamos (el
            # albaran puede reprocesarse/re-fetchearse varias veces).
            session.execute(
                text(
                    "UPDATE albaran_documents_merge "
                    "SET review_notes = CASE "
                    "  WHEN review_notes IS NULL OR review_notes = '' "
                    "    THEN :nota "
                    "  ELSE review_notes || E'\n' || :nota END "
                    "WHERE id = :doc_id "
                    "  AND (review_notes IS NULL "
                    "       OR POSITION(:nota IN review_notes) = 0)"
                ),
                {"nota": nota, "doc_id": document_id},
            )
            session.commit()

    def update_merge_proveedor_nombre(
        self,
        *,
        document_id: str,
        nombre_proveedor: str,
    ) -> bool:
        """Sobrescribe ``proveedor_nombre`` con la razon social canonica
        de Sigrid (``prv.raz``).

        Implementa el puerto declarado en
        ``domain/ports/contrato_merge_repository_port.py`` que hasta
        ahora NO tenia implementacion (la canonizacion del nombre de
        proveedor "existia" en el contrato del puerto pero nadie la
        ejecutaba — bug reportado: al elegir un proveedor existente, el
        nombre no se actualizaba con el de Sigrid).

        Devuelve True si cambio el valor; False si fue no-op (nombre
        vacio o identico). KeyError si el documento no existe.
        """
        nombre_clean = (nombre_proveedor or "").strip()
        if not nombre_clean:
            return False
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                raise KeyError(
                    f"Documento merge no encontrado: {document_id}"
                )
            actual = (document.proveedor_nombre or "").strip()
            if actual == nombre_clean:
                return False
            document.proveedor_nombre = nombre_clean
            session.commit()
            logger.info(
                "[contrato-enrichment][repo] proveedor_nombre canonizado "
                "doc=%s %r -> %r",
                document_id,
                actual or None,
                nombre_clean,
            )
            return True

    # ================================================================== #
    # Redes deterministas de identificacion (ago 2026, F-002)
    #
    # Escrituras sobre albaran_documents_merge (sv3 es su dueno):
    # obra_codigo, obra_codigo_origen, proveedor_nombre, review_required,
    # review_reasons_json y review_notes. Todas IDEMPOTENTES: el mismo
    # documento se reprocesa varias veces (duplicado, re-enrich de sv4) y
    # las marcas no pueden acumularse.
    # ================================================================== #
    def _leer_notas(self, *, session: Any, document_id: str) -> str | None:
        fila = session.execute(
            text(
                "SELECT review_notes FROM albaran_documents_merge "
                "WHERE id = :doc_id"
            ),
            {"doc_id": document_id},
        ).first()
        return fila[0] if fila else None

    def _escribir_notas(
        self, *, session: Any, document_id: str, notas: str | None,
    ) -> None:
        session.execute(
            text(
                "UPDATE albaran_documents_merge "
                "SET review_notes = :notas WHERE id = :doc_id"
            ),
            {"notas": notas, "doc_id": document_id},
        )

    def _sustituir_nota(
        self,
        *,
        session: Any,
        document_id: str,
        prefijo: str,
        nota: str | None,
    ) -> None:
        actuales = self._leer_notas(session=session, document_id=document_id)
        nuevas = sustituir_nota_por_prefijo(
            actuales, prefijo=prefijo, nota=nota,
        )
        if nuevas == actuales:
            return
        self._escribir_notas(
            session=session, document_id=document_id, notas=nuevas,
        )

    def marcar_revision_cabecera(
        self,
        *,
        document_id: str,
        motivo: str,
        nota: str,
        nota_prefijo: str,
    ) -> None:
        """Marca el documento a revision con un motivo y una nota.

        Una sola transaccion: ``review_required=true``, el motivo anadido
        sin duplicar a ``review_reasons_json`` y la nota sustituyendo a la
        anterior del mismo prefijo.
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")
            document.review_required = True
            document.review_reasons_json = anadir_motivo_revision(
                document.review_reasons_json, motivo,
            )
            session.flush()
            self._sustituir_nota(
                session=session,
                document_id=document_id,
                prefijo=nota_prefijo,
                nota=nota,
            )
            session.commit()
            logger.info(
                "[revision][repo] doc=%s marcado a revision motivo=%s",
                document_id, motivo,
            )

    def aplicar_correccion_proveedor(
        self,
        *,
        document_id: str,
        cif: str,
        nombre: str,
        motivo: str,
        nota: str,
    ) -> None:
        """Aplica el candidato claro de la red de proveedor (F-062 · R6, R7,
        R16), en UNA transaccion.

        ``proveedor_cif`` y ``proveedor_nombre`` pasan a los de Sigrid con
        origen ``deterministic`` (D5: sv4 ya lo pesa en la confianza),
        ``review_required=true`` (Q1), los motivos de proveedor caducados se
        retiran, se anade ``motivo`` sin duplicar y la nota ``[CORREGIDO]
        Proveedor`` sustituye a la anterior. Lo leido por la IA queda en el
        motivo, en la nota y en la fila cruda, que no se toca (R9).
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")
            document.proveedor_cif = cif
            document.proveedor_nombre = nombre
            document.proveedor_cif_origen = "deterministic"
            document.review_required = True
            depurados, _ = depurar_motivos_proveedor(
                document.review_reasons_json, cif,
            )
            document.review_reasons_json = anadir_motivo_revision(
                depurados, motivo,
            )
            session.flush()
            self._sustituir_nota(
                session=session,
                document_id=document_id,
                prefijo=NOTA_PROVEEDOR_CORREGIDO_PREFIJO,
                nota=nota,
            )
            session.commit()
            logger.warning(
                "[revision][repo] doc=%s proveedor CORREGIDO motivo=%s",
                document_id, motivo,
            )

    def aplicar_alias_proveedor(
        self,
        *,
        document_id: str,
        cif: str,
        nombre: str,
        motivo: str,
        nota: str,
    ) -> None:
        """Pasa el merge al alias con contrato en la obra (F-142 · R8, D1).

        En UNA transaccion: ``proveedor_cif`` = alias, ``proveedor_nombre`` =
        su razon social de Sigrid, origen ``alias`` (D9), motivos de
        proveedor caducados fuera (y, si cae una correccion de F-062, su
        nota), ``motivo`` anadido sin duplicar y la nota ``[ALIAS] Proveedor``
        sustituyendo a la anterior. ``review_required`` NO cambia (D6: el
        alias lo dio de alta una persona) y la fila cruda no se toca: lo
        leido queda en el motivo, la nota y ``albaran_documents``.
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            fila = session.execute(
                text(
                    "SELECT review_reasons_json FROM albaran_documents_merge "
                    "WHERE id = :doc_id"
                ),
                {"doc_id": document_id},
            ).first()
            if fila is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")
            depurados, retiro_correccion, _ = depurar_motivos_proveedor_con_alias(
                fila[0], cif,
            )
            session.execute(
                text(
                    "UPDATE albaran_documents_merge SET proveedor_cif = :cif, "
                    "proveedor_nombre = :nombre, proveedor_cif_origen = 'alias', "
                    "review_reasons_json = :motivos WHERE id = :doc_id"
                ),
                {
                    "cif": cif,
                    "nombre": nombre,
                    "motivos": anadir_motivo_revision(depurados, motivo),
                    "doc_id": document_id,
                },
            )
            if retiro_correccion:
                self._sustituir_nota(
                    session=session,
                    document_id=document_id,
                    prefijo=NOTA_PROVEEDOR_CORREGIDO_PREFIJO,
                    nota=None,
                )
            self._sustituir_nota(
                session=session,
                document_id=document_id,
                prefijo=NOTA_PROVEEDOR_ALIAS_PREFIJO,
                nota=nota,
            )
            session.commit()
            logger.warning(
                "[revision][repo] doc=%s proveedor por ALIAS motivo=%s",
                document_id, motivo,
            )

    def descartar_cif_propio(
        self, *, document_id: str, motivo: str, nota: str,
    ) -> None:
        """Descarta un CIF PROPIO leido como CIF del proveedor (F-063 · R4).

        En UNA transaccion: ``proveedor_cif`` y su origen a NULL,
        ``review_required=true``, ``motivo`` anadido sin duplicar y la nota
        ``[AVISO] CIF del cliente`` sustituyendo a la anterior. El
        ``proveedor_nombre`` leido NO se toca (con el se busca el proveedor
        bueno) y lo leido queda en motivo, nota y filas crudas (R13).
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")
            document.proveedor_cif = None
            document.proveedor_cif_origen = None
            document.review_required = True
            document.review_reasons_json = anadir_motivo_revision(
                document.review_reasons_json, motivo,
            )
            session.flush()
            self._sustituir_nota(
                session=session,
                document_id=document_id,
                prefijo=NOTA_CIF_PROPIO_PREFIJO,
                nota=nota,
            )
            session.commit()
            logger.warning(
                "[revision][repo] doc=%s CIF propio descartado motivo=%s",
                document_id, motivo,
            )

    def retirar_motivos_proveedor(
        self, *, document_id: str, cif_actual: str | None,
    ) -> None:
        """Retira los motivos de proveedor que ya no valen para el CIF
        actual (F-062 · R15, R16) y, si cae una correccion, su nota
        ``[CORREGIDO] Proveedor``; si cae un alias (F-142 · R15), la nota
        ``[ALIAS] Proveedor``.

        ``review_required`` NO baja: puede haber otros motivos vivos y
        cerrarlos es del revisor (D7 de F-002).
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                return
            nuevos, retiro_correccion, retiro_alias = (
                depurar_motivos_proveedor_con_alias(
                    document.review_reasons_json, cif_actual,
                )
            )
            if nuevos != document.review_reasons_json:
                document.review_reasons_json = nuevos
                session.flush()
            if retiro_correccion:
                self._sustituir_nota(
                    session=session,
                    document_id=document_id,
                    prefijo=NOTA_PROVEEDOR_CORREGIDO_PREFIJO,
                    nota=None,
                )
            # (F-142 · R15) El revisor eligio otro proveedor: el alias ya no
            # es el del merge y su nota no debe contradecir lo que ve.
            if retiro_alias:
                self._sustituir_nota(
                    session=session,
                    document_id=document_id,
                    prefijo=NOTA_PROVEEDOR_ALIAS_PREFIJO,
                    nota=None,
                )
            session.commit()

    def descartar_obra_no_valida(
        self,
        *,
        document_id: str,
        codigo_leido: str | None,
        motivo: str,
    ) -> None:
        """Deja el merge SIN obra y marcado a revision (R5/R6).

        Jamas debe quedar persistida una obra que no exista en Sigrid: el
        codigo y su origen pasan a NULL. ``obra_nombre`` y
        ``obra_direccion`` leidos se CONSERVAN (le sirven al revisor para
        localizar la obra buena).
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                raise KeyError(f"Documento merge no encontrado: {document_id}")
            document.obra_codigo = None
            document.obra_codigo_origen = None
            document.review_required = True
            document.review_reasons_json = anadir_motivo_revision(
                document.review_reasons_json, motivo,
            )
            session.flush()
            self._sustituir_nota(
                session=session,
                document_id=document_id,
                prefijo=NOTA_OBRA_PREFIJO,
                nota=(
                    f"{NOTA_OBRA_PREFIJO} el codigo leido "
                    f"'{codigo_leido or '—'}' no corresponde a ninguna obra "
                    "de Sigrid: se ha dejado SIN obra. Indica la obra "
                    "correcta y pulsa \"Guardar y volver a buscar\"."
                ),
            )
            session.commit()
            logger.warning(
                "[obra-enrichment][repo] doc=%s obra descartada "
                "codigo_leido=%r motivo=%s",
                document_id, codigo_leido, motivo,
            )

    def retirar_revision_obra(self, *, document_id: str) -> None:
        """Retira la nota y los motivos de obra cuando esta ya valida (R7).

        ``review_required`` NO baja a false: puede haber otros motivos
        vivos y cerrarlos es del revisor (decision D7).
        """
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                return
            nuevos = quitar_motivos_con_prefijo(
                document.review_reasons_json, MOTIVO_OBRA_PREFIJO,
            )
            cambio_motivos = nuevos != document.review_reasons_json
            if cambio_motivos:
                document.review_reasons_json = nuevos
                session.flush()
            self._sustituir_nota(
                session=session,
                document_id=document_id,
                prefijo=NOTA_OBRA_PREFIJO,
                nota=None,
            )
            session.commit()

    def set_merge_proveedor_nombre_canonico(
        self, *, document_id: str, nombre: str,
    ) -> None:
        """Sobrescribe ``proveedor_nombre`` con la razon social de ``prv``.

        Delega en ``update_merge_proveedor_nombre`` (misma escritura, ya
        probada en el camino del portal) para no tener dos implementaciones
        del mismo UPDATE.
        """
        self.update_merge_proveedor_nombre(
            document_id=document_id,
            nombre_proveedor=nombre,
        )

    def sellar_busqueda_contratos(
        self,
        *,
        document_id: str,
        cif: str | None,
        obra: str | None,
        resultado: str,
    ) -> None:
        """Rastro de la última búsqueda de contratos (F-052 · R20, R21).

        Sobrescribe las cuatro columnas ``contratos_busqueda_*`` del merge
        con lo que se buscó, el resultado y la fecha ISO UTC de ahora.
        Rechaza un resultado fuera de ``RESULTADOS_BUSQUEDA_CONTRATOS``
        antes de tocar la BBDD: sv4 decide el mensaje por ese valor.
        """
        if resultado not in RESULTADOS_BUSQUEDA_CONTRATOS:
            raise ValueError(
                f"resultado de búsqueda de contratos desconocido: {resultado!r}"
            )
        self.initialize()
        with self._session_factory.create_session() as session:
            session.execute(
                text(
                    "UPDATE albaran_documents_merge "
                    "SET contratos_busqueda_cif = :cif, "
                    "    contratos_busqueda_obra = :obra, "
                    "    contratos_busqueda_resultado = :resultado, "
                    "    contratos_busqueda_at_utc = :at_utc "
                    "WHERE id = :doc_id"
                ),
                {
                    "cif": cif,
                    "obra": obra,
                    "resultado": resultado,
                    "at_utc": datetime.now(timezone.utc).isoformat(),
                    "doc_id": document_id,
                },
            )
            session.commit()

    def get_merge_pie_para_guard(
        self, *, document_id: str,
    ) -> tuple[
        tuple[float | None, float | None, float | None, float | None],
        list[float | None],
    ]:
        """(F-075 R16) ``((base, tipo, cuota, total), importes_leidos)`` del
        merge. Sin documento, el pie vacío y ninguna línea. Solo lectura."""
        self.initialize()
        with self._session_factory.create_session() as session:
            fila = session.execute(
                text(
                    "SELECT base_imponible, tipo_iva_pct, cuota_iva, total_albaran "
                    "FROM albaran_documents_merge WHERE id = :document_id"
                ),
                {"document_id": document_id},
            ).first()
        if fila is None:
            return (None, None, None, None), []
        pie = tuple(None if v is None else float(v) for v in fila)
        return pie, self.importes_leidos(document_id=document_id)  # type: ignore[return-value]

    def retirar_revision_cabecera(
        self,
        *,
        document_id: str,
        motivo_prefijo: str,
        nota_prefijo: str,
    ) -> None:
        """(F-075 R17) Retira los motivos que empiezan por ``motivo_prefijo``
        y la nota de ``nota_prefijo``, en una transacción. Como
        ``retirar_motivos_proveedor``, ``review_required`` NO baja: puede
        haber otros motivos vivos y cerrarlos es del revisor."""
        self.initialize()
        with self._session_factory.create_session() as session:
            fila = session.execute(
                text(
                    "SELECT review_reasons_json FROM albaran_documents_merge "
                    "WHERE id = :document_id"
                ),
                {"document_id": document_id},
            ).first()
            if fila is None:
                return
            nuevos = quitar_motivos_con_prefijo(fila[0], motivo_prefijo)
            if _motivos_de_json(nuevos) != _motivos_de_json(fila[0]):
                session.execute(
                    text(
                        "UPDATE albaran_documents_merge SET review_reasons_json = :r "
                        "WHERE id = :document_id"
                    ),
                    {"r": nuevos, "document_id": document_id},
                )
            self._sustituir_nota(
                session=session,
                document_id=document_id,
                prefijo=nota_prefijo,
                nota=None,
            )
            session.commit()

    def get_merge_fechas_para_guard(
        self, *, document_id: str,
    ) -> tuple[str | None, str | None]:
        """``(fecha_albaran, email_received_datetime)`` del merge."""
        self.initialize()
        with self._session_factory.create_session() as session:
            document = session.get(AlbaranDocumentMergeOrm, document_id)
            if document is None:
                return None, None
            return document.fecha, document.email_received_datetime

    def buscar_conservado_por_alta(
        self, source_sha256: str
    ) -> ExistingDocument | None:
        """(F-053 · R45, decisión D3 del humano) La mirada de
        ``_conservar_por_alta`` en su propia sesión, para que el pipeline
        la haga antes de tocar nada. Solo lectura: la sesión se cierra sin
        confirmar (el ``FOR UPDATE`` se suelta al cerrarla)."""
        self.initialize()
        with self._session_factory.create_session() as session:
            return self._conservar_por_alta(
                session=session, source_sha256=source_sha256,
            )

    def _conservar_por_alta(
        self, *, session: Any, source_sha256: str
    ) -> ExistingDocument | None:
        """(F-053 · R45, decisión D1 del humano) Si algún merge con este
        ``source_sha256`` tiene un alta en Sigrid bloqueante (``en_curso``,
        ``incierto`` o ``registrado``), el reingreso lo trata como duplicado:
        no se borra nada, se deshace la transacción y se devuelve ese
        documento con ``conservado_por_alta``. Con otro estado, o sin alta,
        ``None`` y ``save`` sigue como hoy.

        Lee ``albaran_altas_sigrid`` (la escribe sv9; su DDL es de sv3) en
        solo lectura, DESPUÉS de bloquear los merges (``FOR UPDATE``, como
        sv9 al reclamar) y en otra sentencia, para ver el alta que sv9
        confirme mientras se espera el cerrojo (H4). Si la tabla no existe
        (DDL de la fase 2 sin aplicar), no se consulta."""
        if not session.execute(_SQL_EXISTE_TABLA_ALTAS).scalar():
            return None
        ids = [
            str(i) for i in session.execute(
                _SQL_BLOQUEAR_MERGES_DEL_SHA, {"sha": source_sha256}
            ).scalars()
        ]
        if not ids:
            return None
        filas = session.execute(_SQL_ALTAS_DE_LOS_MERGES, {"ids": ids}).mappings()
        bloqueante = next(
            (f for f in filas if f["estado"] in ESTADOS_ALTA_BLOQUEANTES), None
        )
        if bloqueante is None:
            return None
        document_id = str(bloqueante["document_id"])
        documento = session.get(AlbaranDocumentMergeOrm, document_id)
        lineas = session.scalar(
            select(func.count(AlbaranLineMergeOrm.id)).where(
                AlbaranLineMergeOrm.document_id == document_id
            )
        )
        session.rollback()
        logger.warning(
            "[persist][F-053 R45] reingreso del PDF sha256=%s: el documento %s "
            "tiene un alta en Sigrid %s (cod=%s); se conserva como duplicado "
            "(ni se borra ni se reprocesa)",
            source_sha256, document_id, bloqueante["estado"],
            bloqueante["sigrid_cod"] or "-",
        )
        return ExistingDocument(
            document_id=document_id,
            source_sha256=source_sha256,
            sharepoint_url=(
                (documento.sharepoint_share_url or documento.sharepoint_web_url)
                if documento is not None else None
            ),
            stored_lines=int(lineas or 0),
            conservado_por_alta=True,
        )

    def _delete_existing_records(self, *, session: Any, source_sha256: str) -> None:
        merge_docs = session.scalars(
            select(AlbaranDocumentMergeOrm).where(
                AlbaranDocumentMergeOrm.source_sha256 == source_sha256,
            )
        ).all()
        for document in merge_docs:
            session.execute(
                delete(AlbaranContratoMergeOrm).where(
                    AlbaranContratoMergeOrm.document_id == document.id
                )
            )
            session.delete(document)

        raw_docs = session.scalars(
            select(AlbaranDocumentOrm).where(
                AlbaranDocumentOrm.source_sha256 == source_sha256,
            )
        ).all()
        for document in raw_docs:
            session.delete(document)

        session.flush()

    @staticmethod
    def _coerce_dict(value: Any) -> Dict[str, Any]:
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _average_confidence(lines: list[LineaAlbaran]) -> float | None:
        values = [
            float(line.confianza_pct)
            for line in lines
            if line.confianza_pct is not None
        ]
        if not values:
            return None
        return round(sum(values) / len(values), 2)

    def _build_document_orm(
        self,
        *,
        orm_document_cls: DocumentOrmType,
        orm_line_cls: LineOrmType,
        document_id: str,
        provider_origin: str,
        provider_envelope: ExtractionEnvelope | ProviderExtractionEnvelope,
        context: Dict[str, Any],
        email_ctx: Dict[str, Any],
        document_ctx: Dict[str, Any],
        stored_file: StoredFile,
        ia_input_payload: Dict[str, Any],
        ia_output_payload: Dict[str, Any],
        ia_input_relative_path: str | None,
        ia_input_web_url: str | None,
        ia_output_relative_path: str | None,
        ia_output_web_url: str | None,
        raw_lines: list[LineaAlbaran],
        document_confidence_pct: float | None,
        review_required: bool | None,
        review_reasons: list[str] | None,
        comparison_summary: Dict[str, Any] | None,
        line_results: list[LineMergeResult] | None,
        campos_clasificacion: Dict[str, Any] | None = None,
    ) -> AlbaranDocumentOrm | AlbaranDocumentMergeOrm:
        """Construye la fila del documento.

        ``campos_clasificacion`` (F-043 · R22) solo se pasa para
        ``albaran_documents_merge``: las tablas por proveedor no tienen
        esas columnas y recibirlas reventaría el constructor del ORM.
        """
        cabecera: CabeceraAlbaran = provider_envelope.data.cabecera
        payload = provider_envelope.model_dump(by_alias=True)
        lines = self._build_lines(
            orm_line_cls=orm_line_cls,
            document_id=document_id,
            provider_origin=provider_origin,
            source_lines=raw_lines,
            line_results=line_results,
        )
        return orm_document_cls(
            id=document_id,
            provider_origin=provider_origin,
            source_document_id=provider_envelope.meta.source_sha256,
            document_storage_ref=stored_file.relative_path,
            source_filename=provider_envelope.meta.source_filename,
            source_mime_type=provider_envelope.meta.source_mime_type,
            source_sha256=provider_envelope.meta.source_sha256,
            source_attachment_filename=(
                str(document_ctx.get("source_attachment_filename") or "") or None
            ),
            source_attachment_mime_type=(
                str(document_ctx.get("source_attachment_mime_type") or "") or None
            ),
            source_attachment_sha256=(
                str(document_ctx.get("source_attachment_sha256") or "") or None
            ),
            page_number=(
                int(document_ctx["page_number"])
                if document_ctx.get("page_number") is not None
                else None
            ),
            page_count=(
                int(document_ctx["page_count"])
                if document_ctx.get("page_count") is not None
                else None
            ),
            prompt_key=provider_envelope.meta.prompt_key,
            schema_name=provider_envelope.meta.schema_name,
            model_name=provider_envelope.meta.model,
            proveedor_nombre=cabecera.proveedor_nombre,
            proveedor_cif=cabecera.proveedor_cif,
            fecha=cabecera.fecha,
            numero_albaran=cabecera.numero_albaran,
            forma_pago=cabecera.forma_pago,
            obra_codigo=cabecera.obra_codigo,
            obra_nombre=cabecera.obra_nombre,
            obra_direccion=cabecera.obra_direccion,
            # (F-075 R15) El pie, en las dos tablas.
            base_imponible=cabecera.base_imponible,
            tipo_iva_pct=cabecera.tipo_iva_pct,
            cuota_iva=cabecera.cuota_iva,
            total_albaran=cabecera.total_albaran,
            sharepoint_drive_id=stored_file.drive_id,
            sharepoint_item_id=stored_file.item_id,
            sharepoint_relative_path=stored_file.relative_path,
            sharepoint_web_url=stored_file.web_url,
            sharepoint_share_url=stored_file.share_url,
            ia_input_json=(
                json.dumps(ia_input_payload, ensure_ascii=False, indent=2)
                if ia_input_payload
                else None
            ),
            ia_output_json=(
                json.dumps(ia_output_payload, ensure_ascii=False, indent=2)
                if ia_output_payload
                else None
            ),
            ia_input_relative_path=ia_input_relative_path,
            ia_input_web_url=ia_input_web_url,
            ia_output_relative_path=ia_output_relative_path,
            ia_output_web_url=ia_output_web_url,
            email_id=str(email_ctx.get("id") or "") or None,
            email_subject=str(email_ctx.get("subject") or "") or None,
            email_sender=str(email_ctx.get("sender") or "") or None,
            email_received_datetime=(
                str(email_ctx.get("receivedDateTime") or "") or None
            ),
            raw_context_json=json.dumps(context, ensure_ascii=False, indent=2),
            raw_extraction_json=json.dumps(payload, ensure_ascii=False, indent=2),
            confidence_pct_calc=document_confidence_pct,
            review_required=review_required,
            review_reasons_json=(
                json.dumps(review_reasons, ensure_ascii=False, indent=2)
                if review_reasons is not None
                else None
            ),
            comparison_summary_json=(
                json.dumps(comparison_summary, ensure_ascii=False, indent=2)
                if comparison_summary is not None
                else None
            ),
            created_at_utc=provider_envelope.meta.processed_at_utc,
            lines=lines,
            **(campos_clasificacion or {}),
        )

    @staticmethod
    def _build_lines(
        *,
        orm_line_cls: LineOrmType,
        document_id: str,
        provider_origin: str,
        source_lines: list[LineaAlbaran],
        line_results: list[LineMergeResult] | None,
    ) -> list[AlbaranLineOrm | AlbaranLineMergeOrm]:
        if line_results is None:
            return [
                orm_line_cls(
                    document_id=document_id,
                    provider_origin=provider_origin,
                    line_index=index,
                    external_line_id=line.id,
                    cabecera_id=line.cabecera_id,
                    codigo=line.codigo,
                    cantidad=line.cantidad,
                    concepto=line.concepto,
                    unidad_medida=line.unidad_medida,
                    precio=line.precio,
                    descuento=line.descuento,
                    precio_neto=line.precio_neto,
                    codigo_imputacion=line.codigo_imputacion,
                    confianza_pct=line.confianza_pct,
                    confidence_pct_calc=None,
                    line_match_score=None,
                    comparison_status_json=None,
                    field_scores_json=None,
                    contexto_linea_json=_dump_contexto_linea(
                        getattr(line, "contexto_linea", None)
                    ),
                )
                for index, line in enumerate(source_lines, start=1)
            ]

        return [
            orm_line_cls(
                document_id=document_id,
                provider_origin=result.provider_origin,
                line_index=index,
                external_line_id=result.merged_line.id,
                cabecera_id=result.merged_line.cabecera_id,
                codigo=result.merged_line.codigo,
                cantidad=result.merged_line.cantidad,
                concepto=result.merged_line.concepto,
                unidad_medida=result.merged_line.unidad_medida,
                precio=result.merged_line.precio,
                descuento=result.merged_line.descuento,
                precio_neto=result.merged_line.precio_neto,
                codigo_imputacion=result.merged_line.codigo_imputacion,
                confianza_pct=result.raw_openai_confidence_pct,
                confidence_pct_calc=result.confidence_pct_calc,
                line_match_score=result.line_match_score,
                comparison_status_json=json.dumps(
                    result.comparison_status,
                    ensure_ascii=False,
                    indent=2,
                ),
                field_scores_json=json.dumps(
                    result.field_scores,
                    ensure_ascii=False,
                    indent=2,
                ),
                contexto_linea_json=_dump_contexto_linea(
                    getattr(result.merged_line, "contexto_linea", None)
                ),
            )
            for index, result in enumerate(line_results, start=1)
        ]