# tests/test_f074_cableado.py
"""F-074 T6 · settings ``SEGMENTACION_*`` y ``main.construir_segmentacion``
(R11, R20, R23).

El cliente de Gemini se sustituye por un espía: ni red ni clave real (la de
los tests es un texto inventado con centinela, que nunca debe salir al log).
"""
from __future__ import annotations

import importlib
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest
from application.services.segmentacion_service import SegmentacionService
from config.settings import Settings
from domain.models.segmentacion import PaginaSegmentada, SegmentacionPdf

RAIZ_SV1 = Path(__file__).resolve().parents[1]
RAIZ_REPO = RAIZ_SV1.parents[1]
CLAVE = "clave-inventada-CENTINELA-F074"
PDF = b"%PDF-1.7 sintetico"


@pytest.fixture
def entorno_minimo(monkeypatch):
    for nombre in ("SEGMENTACION_ENABLED", "GEMINI_API_KEY", "SEGMENTACION_MODELO", "SEGMENTACION_CONFIANZA_MIN",
                   "SEGMENTACION_MAX_PAGINAS", "SEGMENTACION_MAX_PAGINAS_GRUPO", "SEGMENTACION_PROMPT_PATH"):
        monkeypatch.delenv(nombre, raising=False)
    monkeypatch.setenv("MAILBOX_ADDRESS", "buzon@ejemplo.test")
    monkeypatch.setenv("GRAPH_KEY", "graph-inventada")
    monkeypatch.setenv("PG_PASSWORD", "pg-inventada")
    return monkeypatch


def _settings(**valores) -> Settings:
    return Settings(_env_file=None, **valores)


# --- settings ------------------------------------------------------------- #
def test_f074_r11_settings_por_defecto_apagada(entorno_minimo):
    s = _settings()
    assert s.segmentacion_enabled is False
    assert s.gemini_api_key == ""
    assert s.segmentacion_modelo == "gemini-4-argon"
    assert (s.segmentacion_confianza_min, s.segmentacion_max_paginas, s.segmentacion_max_paginas_grupo) == (80, 30, 10)
    assert Path(s.segmentacion_prompt_path) == RAIZ_SV1 / "config" / "prompt_segmentacion.yaml"
    assert Path(s.segmentacion_prompt_path).is_file()


def test_f074_r20_settings_desde_el_entorno(entorno_minimo):
    entorno_minimo.setenv("SEGMENTACION_ENABLED", "true")
    entorno_minimo.setenv("GEMINI_API_KEY", CLAVE)
    entorno_minimo.setenv("SEGMENTACION_MODELO", "gemini-3.7-flash")
    entorno_minimo.setenv("SEGMENTACION_CONFIANZA_MIN", "70")
    entorno_minimo.setenv("SEGMENTACION_MAX_PAGINAS", "20")
    entorno_minimo.setenv("SEGMENTACION_MAX_PAGINAS_GRUPO", "5")
    entorno_minimo.setenv("SEGMENTACION_PROMPT_PATH", "otro.yaml")
    s = _settings()
    assert s.segmentacion_enabled is True and s.gemini_api_key == CLAVE
    assert (s.segmentacion_modelo, s.segmentacion_confianza_min) == ("gemini-3.7-flash", 70)
    assert (s.segmentacion_max_paginas, s.segmentacion_max_paginas_grupo, s.segmentacion_prompt_path) == (20, 5, "otro.yaml")


@pytest.mark.parametrize(
    "nombre, valor",
    [("SEGMENTACION_CONFIANZA_MIN", "101"), ("SEGMENTACION_CONFIANZA_MIN", "-1"),
     ("SEGMENTACION_MAX_PAGINAS", "0"), ("SEGMENTACION_MAX_PAGINAS_GRUPO", "0")],
)
def test_f074_r20_settings_fuera_de_rango_no_arrancan(entorno_minimo, nombre, valor):
    entorno_minimo.setenv(nombre, valor)
    with pytest.raises(ValueError):
        _settings()


# --- construir_segmentacion ----------------------------------------------- #
class _ClienteEspia:
    creados: list[dict] = []  # noqa: RUF012 — registro del espía, se vacía en la fixture

    def __init__(self, api_key, *, retry_policy=None, call_logger=None) -> None:
        type(self).creados.append({"api_key": api_key, "retry_policy": retry_policy})
        self.llamadas: list[dict] = []

    def extract_document(self, **kwargs):
        self.llamadas.append(kwargs)
        return SegmentacionPdf(paginas=[
            PaginaSegmentada(pagina=1, inicia_albaran=True, confianza_pct=95, numero_albaran="N"),
            PaginaSegmentada(pagina=2, inicia_albaran=False, confianza_pct=75, numero_albaran="N"),
        ])


@pytest.fixture
def main_con_espia(monkeypatch):
    modulo = importlib.import_module("main")
    _ClienteEspia.creados = []
    monkeypatch.setattr(modulo, "GeminiGenAiVisionClient", _ClienteEspia)
    return modulo


def _config(**valores) -> SimpleNamespace:
    base = {
        "segmentacion_enabled": True,
        "gemini_api_key": CLAVE,
        "segmentacion_modelo": "modelo-de-prueba",
        "segmentacion_confianza_min": 80,
        "segmentacion_max_paginas": 30,
        "segmentacion_max_paginas_grupo": 10,
        "segmentacion_prompt_path": str(RAIZ_SV1 / "config" / "prompt_segmentacion.yaml"),
    }
    base.update(valores)
    return SimpleNamespace(**base)


def test_f074_r11_apagada_por_defecto_devuelve_none(main_con_espia, caplog):
    with caplog.at_level(logging.INFO):
        assert main_con_espia.construir_segmentacion(_config(segmentacion_enabled=False)) is None
    assert "segmentacion=DESACTIVADA (SEGMENTACION_ENABLED=false)" in caplog.text
    assert _ClienteEspia.creados == []


@pytest.mark.parametrize("clave", ["", "   "])
def test_f074_r23_encendida_sin_clave_queda_apagada(main_con_espia, caplog, clave):
    with caplog.at_level(logging.INFO):
        assert main_con_espia.construir_segmentacion(_config(gemini_api_key=clave)) is None
    assert "segmentacion=DESACTIVADA (sin GEMINI_API_KEY)" in caplog.text
    assert any(r.levelno == logging.WARNING for r in caplog.records)
    assert _ClienteEspia.creados == []


def test_f074_r20_encendida_con_clave_construye_el_servicio_sin_loguear_la_clave(main_con_espia, caplog):
    with caplog.at_level(logging.DEBUG):
        servicio = main_con_espia.construir_segmentacion(_config())
    assert isinstance(servicio, SegmentacionService)
    assert [c["api_key"] for c in _ClienteEspia.creados] == [CLAVE]
    assert _ClienteEspia.creados[0]["retry_policy"].max_retries == 1
    assert "segmentacion=ACTIVA modelo=modelo-de-prueba" in caplog.text
    assert "CENTINELA-F074" not in caplog.text


def test_f074_r20_el_servicio_usa_modelo_umbral_y_topes_de_settings(main_con_espia):
    servicio = main_con_espia.construir_segmentacion(_config(segmentacion_confianza_min=80))
    decision = servicio.decidir(pdf_bytes=PDF, total_paginas=2)
    assert decision.cortes == ((2, "confianza"),)
    cliente = servicio._segmentador._cliente
    assert cliente.llamadas[0]["model"] == "modelo-de-prueba"

    servicio = main_con_espia.construir_segmentacion(_config(segmentacion_confianza_min=70))
    assert servicio.decidir(pdf_bytes=PDF, total_paginas=2).rangos == ((1, 2),)

    servicio = main_con_espia.construir_segmentacion(_config(segmentacion_max_paginas=1))
    assert servicio.decidir(pdf_bytes=PDF, total_paginas=2).origen == "por_paginas:demasiadas_paginas"

    servicio = main_con_espia.construir_segmentacion(_config(segmentacion_confianza_min=70, segmentacion_max_paginas_grupo=1))
    assert servicio.decidir(pdf_bytes=PDF, total_paginas=2).rangos == ((1, 1), (2, 2))


def test_f074_r18_prompt_que_no_carga_impide_arrancar(main_con_espia, tmp_path):
    with pytest.raises(FileNotFoundError):
        main_con_espia.construir_segmentacion(_config(segmentacion_prompt_path=str(tmp_path / "no-existe.yaml")))


# --- main inyecta la segmentación ----------------------------------------- #
def test_f074_r11_main_pasa_la_segmentacion_al_pipeline(monkeypatch):
    modulo = importlib.import_module("main")
    construido: dict = {}

    class _Pipeline:
        def __init__(self, **kwargs) -> None:
            construido.update(kwargs)

        def run_forever(self, settings) -> None:
            construido["arrancado"] = settings

    settings = SimpleNamespace(
        log_dir="logs-de-prueba", log_level="INFO", mailbox_address="b@ejemplo.test", poll_interval_s=60,
        source_folder="inbox", graph_key="g", graph_timeout_s=5, database_url="postgresql://ejemplo.test/x",
        correo_max_caracteres=100, segmentacion_correo_enabled=False,
    )
    centinela = object()
    nulo = lambda *a, **k: SimpleNamespace()
    for nombre in ("GraphTokenProvider", "GraphMailClient", "create_engine", "SessionFactoryDesdeEngine",
                   "RepositorioWorkflows", "construir_almacen_desde_entorno", "construir_publicador",
                   "IntakeColaClient"):
        monkeypatch.setattr(modulo, nombre, nulo)
    monkeypatch.setattr(modulo, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setattr(modulo, "Settings", lambda: settings)
    monkeypatch.setattr(modulo, "configure_logging", lambda *a, **k: None)
    monkeypatch.setattr(modulo, "crear_tablas", lambda *a, **k: None)
    monkeypatch.setattr(modulo, "construir_segmentacion", lambda s: centinela if s is settings else None)
    monkeypatch.setattr(modulo, "PollingPipeline", _Pipeline)

    assert modulo.main() == 0
    assert construido["segmentacion"] is centinela
    assert construido["arrancado"] is settings


# --- requirements (R23) --------------------------------------------------- #
@pytest.mark.parametrize(
    "ruta", [RAIZ_SV1 / "requirements.txt", RAIZ_REPO / "infra" / "manifests" / "sv1" / "requirements.txt"]
)
def test_f074_r23_los_dos_requirements_traen_google_genai_y_pyyaml(ruta):
    lineas = [linea.split("#")[0].strip().lower() for linea in ruta.read_text(encoding="utf-8").splitlines()]
    assert "google-genai>=1.0" in lineas
    assert "pyyaml>=6.0" in lineas
    assert not any(linea.startswith(("anthropic", "openai")) for linea in lineas)


@pytest.mark.parametrize("valor", ["0", "100"])
def test_f074_r20_confianza_minima_admite_los_extremos(entorno_minimo, valor):
    entorno_minimo.setenv("SEGMENTACION_CONFIANZA_MIN", valor)
    assert _settings().segmentacion_confianza_min == int(valor)


# --- bloque B: SEGMENTACION_CORREO_ENABLED y construir_union (T16, R37) ---- #
def test_f074_r37_settings_correo_apagado_por_defecto_y_desde_el_entorno(entorno_minimo):
    entorno_minimo.delenv("SEGMENTACION_CORREO_ENABLED", raising=False)
    assert _settings().segmentacion_correo_enabled is False
    entorno_minimo.setenv("SEGMENTACION_CORREO_ENABLED", "true")
    assert _settings().segmentacion_correo_enabled is True


def test_f074_r37_correo_apagado_no_construye_la_union(main_con_espia, caplog):
    with caplog.at_level(logging.INFO):
        assert main_con_espia.construir_union(SimpleNamespace(segmentacion_correo_enabled=False), object()) is None
    assert "segmentacion_correo=DESACTIVADA (SEGMENTACION_CORREO_ENABLED=false)" in caplog.text


def test_f074_r37_correo_encendido_con_el_bloque_a_apagado_queda_desactivado(main_con_espia, caplog):
    with caplog.at_level(logging.INFO):
        assert main_con_espia.construir_union(SimpleNamespace(segmentacion_correo_enabled=True), None) is None
    registro = next(r for r in caplog.records if "segmentacion_correo=" in r.getMessage())
    assert registro.getMessage() == "segmentacion_correo=DESACTIVADA (bloque A apagado)"
    assert registro.levelno == logging.INFO


def test_f074_r37_correo_encendido_con_el_bloque_a_activo_construye_la_union(main_con_espia, caplog):
    from infrastructure.document.union_documentos import UnionDocumentos

    with caplog.at_level(logging.INFO):
        union = main_con_espia.construir_union(SimpleNamespace(segmentacion_correo_enabled=True), object())
    assert isinstance(union, UnionDocumentos)
    assert "segmentacion_correo=ACTIVA" in caplog.text


@pytest.mark.parametrize("union", [None, "una-union"])
def test_f074_r37_main_pasa_la_union_y_el_interruptor_al_pipeline(monkeypatch, union):
    modulo = importlib.import_module("main")
    construido: dict = {}

    class _Pipeline:
        def __init__(self, **kwargs) -> None:
            construido.update(kwargs)

        def run_forever(self, settings) -> None:
            return None

    settings = SimpleNamespace(
        log_dir="logs-de-prueba", log_level="INFO", mailbox_address="b@ejemplo.test", poll_interval_s=60,
        source_folder="inbox", graph_key="g", graph_timeout_s=5, database_url="postgresql://ejemplo.test/x",
        correo_max_caracteres=100,
    )
    segmentacion = object()
    nulo = lambda *a, **k: SimpleNamespace()
    for nombre in ("GraphTokenProvider", "GraphMailClient", "create_engine", "SessionFactoryDesdeEngine",
                   "RepositorioWorkflows", "construir_almacen_desde_entorno", "construir_publicador",
                   "IntakeColaClient", "load_dotenv", "configure_logging", "crear_tablas"):
        monkeypatch.setattr(modulo, nombre, nulo)
    monkeypatch.setattr(modulo, "Settings", lambda: settings)
    monkeypatch.setattr(modulo, "construir_segmentacion", lambda s: segmentacion)
    vistos: list = []
    monkeypatch.setattr(modulo, "construir_union", lambda s, seg: vistos.append((s, seg)) or union)
    monkeypatch.setattr(modulo, "PollingPipeline", _Pipeline)

    assert modulo.main() == 0
    assert vistos == [(settings, segmentacion)]
    assert construido["segmentacion"] is segmentacion
    assert construido["union"] == union
    assert construido["segmentacion_correo"] is (union is not None)


def test_f074_r37_el_pipeline_admite_union_y_correo_apagado_por_defecto():
    from application.pipelines.polling_pipeline import PollingPipeline

    pipeline = PollingPipeline(mailbox=None, orchestrator=None, pdf_splitter=None, extractor_correo=None)
    assert pipeline._union is None and pipeline._segmentacion_correo is False
