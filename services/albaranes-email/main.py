# main.py
from __future__ import annotations

import logging
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

from application.pipelines.polling_pipeline import PollingPipeline
from application.services.segmentacion_service import SegmentacionService
from config.logging_config import configure_logging
from config.settings import Settings
from infrastructure.colas.intake_cola_adapter import IntakeColaClient
from infrastructure.document.mime_documento_extractor import MimeDocumentoExtractor
from infrastructure.document.pdf_page_splitter import PdfPageSplitter
from infrastructure.document.union_documentos import UnionDocumentos
from infrastructure.graph.mail_client import GraphMailClient
from infrastructure.graph.token_provider import GraphTokenProvider
from infrastructure.ia.segmentador_llm import SegmentadorLlm, cargar_prompt

from ruesma_comun.blobs.almacen import construir_almacen_desde_entorno
from ruesma_comun.colas.arranque import construir_publicador
from ruesma_comun.db.session_factory import SessionFactoryDesdeEngine
from ruesma_comun.llm.gemini_genai_client import GeminiGenAiVisionClient
from ruesma_comun.llm.retry_policy import RetryPolicy
from ruesma_comun.workflows.orm import crear_tablas
from ruesma_comun.workflows.repositorio import RepositorioWorkflows

logger = logging.getLogger(__name__)


def construir_segmentacion(settings) -> SegmentacionService | None:
    """F-074 (bloque A): el servicio de segmentación, o ``None`` si está
    apagada (por defecto, R11) o encendida sin ``GEMINI_API_KEY``.

    Un reintento como mucho (sv1 es síncrono). El log dice el modelo y los
    umbrales, nunca la clave. Un prompt que no carga impide arrancar.
    """
    if not settings.segmentacion_enabled:
        logger.info("segmentacion=DESACTIVADA (SEGMENTACION_ENABLED=false)")
        return None
    if not settings.gemini_api_key.strip():
        logger.warning("segmentacion=DESACTIVADA (sin GEMINI_API_KEY)")
        return None
    prompt = cargar_prompt(Path(settings.segmentacion_prompt_path))
    cliente = GeminiGenAiVisionClient(
        settings.gemini_api_key,
        retry_policy=RetryPolicy(max_retries=1),
    )
    logger.info(
        "segmentacion=ACTIVA modelo=%s confianza_min=%d max_paginas=%d max_paginas_grupo=%d",
        settings.segmentacion_modelo,
        settings.segmentacion_confianza_min,
        settings.segmentacion_max_paginas,
        settings.segmentacion_max_paginas_grupo,
    )
    return SegmentacionService(
        segmentador=SegmentadorLlm(
            cliente=cliente,
            modelo=settings.segmentacion_modelo,
            prompt=prompt,
        ),
        confianza_min=settings.segmentacion_confianza_min,
        max_paginas=settings.segmentacion_max_paginas,
        max_paginas_grupo=settings.segmentacion_max_paginas_grupo,
    )


def construir_union(settings, segmentacion: SegmentacionService | None) -> UnionDocumentos | None:
    """F-074 (bloque B): la unión de los adjuntos de un correo, o ``None`` si
    ``SEGMENTACION_CORREO_ENABLED`` está apagado (por defecto) o el bloque A
    no está activo (R37). Con ``None`` el pipeline hace solo el bloque A.
    """
    if not settings.segmentacion_correo_enabled:
        logger.info("segmentacion_correo=DESACTIVADA (SEGMENTACION_CORREO_ENABLED=false)")
        return None
    if segmentacion is None:
        logger.info("segmentacion_correo=DESACTIVADA (bloque A apagado)")
        return None
    logger.info("segmentacion_correo=ACTIVA")
    return UnionDocumentos()


def main() -> int:
    # Vuelca el .env a os.environ ANTES de construir nada. Settings ya lee
    # el .env por su cuenta (pydantic-settings), pero los builders de
    # ruesma_comun (construir_almacen_desde_entorno / construir_publicador)
    # leen de os.environ, así que COLAS_CONNECTION_STRING (blobs+colas),
    # BLOBS_* etc. deben estar en el entorno. Con override=False (por
    # defecto) NO pisa variables ya definidas en la Run Config o el sistema.
    load_dotenv(Path(__file__).resolve().parent / ".env")
    settings = Settings()
    configure_logging(Path(settings.log_dir), settings.log_level)
    logger.info("Arranque email-albaranes-ingestor (modo colas)")
    logger.info(
        "mailbox=%s poll=%ss source_folder=%s",
        settings.mailbox_address,
        settings.poll_interval_s,
        settings.source_folder,
    )

    # --- Buzón M365 (Microsoft Graph) — sin cambios ---
    token_provider = GraphTokenProvider(
        settings.graph_key,
        timeout_s=settings.graph_timeout_s,
    )
    mailbox = GraphMailClient(
        token_provider=token_provider,
        timeout_s=settings.graph_timeout_s,
    )

    # --- Intake por colas: workflow_runs (dedup) + blob input/ + q-extraccion ---
    engine = create_engine(
        settings.database_url, future=True, pool_pre_ping=True
    )
    crear_tablas(engine)  # DDL idempotente de workflow_runs.
    repositorio = RepositorioWorkflows(SessionFactoryDesdeEngine(engine))
    almacen = construir_almacen_desde_entorno()
    publicador = construir_publicador(emitido_por="ca-sv1-intake")
    orchestrator = IntakeColaClient(
        repositorio=repositorio,
        almacen=almacen,
        publicador=publicador,
    )

    # F-074: None (apagada) trocea por páginas como siempre (R11); la unión
    # del bloque B solo existe con el A activo (R37).
    segmentacion = construir_segmentacion(settings)
    union = construir_union(settings, segmentacion)
    PollingPipeline(
        mailbox=mailbox,
        orchestrator=orchestrator,
        pdf_splitter=PdfPageSplitter(),
        # F-054: abre los correos adjuntos (message/rfc822) y saca sus PDF e
        # imagenes validas; el pipeline solo conoce el puerto (R27).
        extractor_correo=MimeDocumentoExtractor(),
        correo_max_caracteres=settings.correo_max_caracteres,
        segmentacion=segmentacion,
        union=union,
        segmentacion_correo=union is not None,
    ).run_forever(settings)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
