# tests/test_f134_runner_fases.py
"""F-134 · C — El runner de evals no lanza la valoración si no se piden sus fases.

R15 (sin IA3, IA4 ni E2E no se invoca sv5 ni el build de sv6, y solo vuelven
las fases de sv2), R16 (sin esas fases no se exige la clave del proveedor de
valoración), R17 (con ellas, o sin `fases`, todo igual que hoy) y R18 (por la
línea de órdenes, `--con-llm --fases IA1` trae `FASES: IA1` y sv5 no recibe
nada).

Sin red: sv2, sv5 y sv6 se sustituyen por dobles. Los datos son sintéticos.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from evals import runner
from evals.procesos import sv2_extraccion, sv5_valoracion, sv6_build

CASO = "GEN-001"


def _escribir(directorio: Path, nombre: str, contenido: dict) -> None:
    directorio.mkdir(parents=True, exist_ok=True)
    (directorio / nombre).write_text(json.dumps(contenido), encoding="utf-8")


def _banco(tmp_path: Path) -> tuple[Path, Path]:
    """Un caso con IA1, INPUTS e IA3 sintéticos y su «albarán» en una carpeta aparte."""
    fixtures = tmp_path / "fixtures"
    _escribir(fixtures / "IA1", f"{CASO}.json", {
        "caso_id": CASO,
        "tipologia": "Generico",
        "tablas": {
            "cabeceras": [{"proveedor_nombre": "ACME", "numero_albaran": "A-1", "caso_id": CASO}],
            "lineas": [{"num_linea": 1, "cantidad": 2, "importe": 10.0}],
        },
    })
    _escribir(fixtures / "inputs", f"{CASO}.json", {
        "caso_id": CASO,
        "fase": "INPUTS",
        "tipologia": "Generico",
        "tablas": {
            "caso": [{"caso_id": CASO, "contrato_codigo": f"CT/{CASO}"}],
            "condiciones": [],
            "contrato_lineas": [{"caso_id": CASO, "codigo_producto": "P1", "descripcion_recurso": "x",
                                 "unidad": "u", "precio_unitario": 1.0, "codigo_partida": "01"}],
            "lineas_albaran": [{"caso_id": CASO, "num_linea": 1, "descripcion": "x", "cantidad": 2,
                                "unidad": "u", "precio_unitario": 1.0, "descuentos": None,
                                "importe": None, "codigo_imputacion": "01",
                                "observaciones_albaran": None}],
        },
    })
    _escribir(fixtures / "IA3", f"{CASO}.json", {"caso_id": CASO, "tablas": {
        "lineas_valoradas": [], "sinteticas_esperadas": [], "sinteticas_prohibidas": []}})
    albaranes = tmp_path / "albaranes"
    albaranes.mkdir()
    (albaranes / f"{CASO}.pdf").write_bytes(b"%PDF-1.4 sintetico")
    return fixtures, albaranes


class _Sv2:
    """sv2 sustituido: una IA1 mínima por proveedor pedido, sin LLM."""

    def __init__(self):
        self.trabajos: list[dict] = []

    def __call__(self, trabajo, interprete=None):
        self.trabajos.append(trabajo)
        documento = {
            "cabecera": {"proveedor_nombre": "ACME", "numero_albaran": "A-1"},
            "lineas": [{"concepto": "x", "cantidad": 2, "precio_neto": 10.0}],
        }
        return {"resultados": [
            {"caso_id": caso["caso_id"],
             "proveedores": {p: {"ia1": documento, "ia2": documento} for p in trabajo["proveedores"]}}
            for caso in trabajo["casos"]
        ]}


class _Registro:
    """sv5 o sv6 sustituido: apunta cada trabajo y responde vacío."""

    def __init__(self):
        self.trabajos: list[dict] = []

    def __call__(self, trabajo, interprete=None):
        self.trabajos.append(trabajo)
        if "proveedor" in trabajo:
            return {"proveedor": trabajo["proveedor"], "modelo": "m", "resultados": [
                {"caso_id": caso["caso_id"],
                 "envelope": sv5_valoracion.envelope_desde(caso["contexto"], [], trabajo["proveedor"], "m"),
                 "conciliaciones": []}
                for caso in trabajo["casos"]
            ]}
        return {"resultados": [
            {"caso_id": caso["caso_id"], "header": {}, "lineas": []} for caso in trabajo["casos"]
        ]}


@pytest.fixture
def dobles(monkeypatch):
    sv2, sv5, sv6 = _Sv2(), _Registro(), _Registro()
    monkeypatch.setattr(sv2_extraccion, "ejecutar_en_subproceso", sv2)
    monkeypatch.setattr(sv5_valoracion, "ejecutar_en_subproceso", sv5)
    monkeypatch.setattr(sv6_build, "ejecutar_en_subproceso", sv6)
    for variable in ("IA3_PROVIDER", "OPENAI_MODEL", "ANTHROPIC_MODEL", "GEMINI_MODEL",
                     "IA_PRIMERA_FASE", "IA_SEGUNDA_FASE"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("OPENAI_API_KEY", "clave-de-prueba")
    return sv2, sv5, sv6


# --- R15 · sin IA3, IA4 ni E2E no hay valoración ---------------------------------


@pytest.mark.parametrize("fases", [["IA1"], ["IA1", "IA2"]])
def test_f134_r15_sin_fases_de_valoracion_no_se_invoca_sv5_ni_sv6(tmp_path, dobles, fases):
    sv2, sv5, sv6 = dobles
    fixtures, albaranes = _banco(tmp_path)

    resultado, _ = runner.corrida_completa(fixtures, fases=fases, directorio_albaranes=albaranes)

    assert sv5.trabajos == [] and sv6.trabajos == []
    assert [fase.nombre for fase in resultado] == ["IA1", "IA2"]
    assert len(sv2.trabajos) == 1
    (ia1,) = [fase for fase in resultado if fase.nombre == "IA1"]
    assert [caso.caso_id for caso in ia1.casos] == [f"{CASO}/gemini"]


# --- R16 · sin valoración no se exige su clave -----------------------------------


def test_f134_r16_sin_valoracion_no_se_exige_la_clave_de_valoracion(tmp_path, dobles, monkeypatch):
    """IA1 e IA2 con Gemini; la valoración, por defecto OpenAI, sin clave."""
    monkeypatch.setenv("IA_SEGUNDA_FASE", "gemini")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    fixtures, albaranes = _banco(tmp_path)

    resultado, _ = runner.corrida_completa(fixtures, fases=["IA1"], directorio_albaranes=albaranes)

    assert [fase.nombre for fase in resultado] == ["IA1", "IA2"]
    assert dobles[0].trabajos[0]["proveedores"] == ["gemini"]


def test_f134_r16_las_claves_de_ia1_e_ia2_se_siguen_exigiendo(tmp_path, dobles, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    fixtures, albaranes = _banco(tmp_path)

    with pytest.raises(sv5_valoracion.ClavesAusentes, match="GEMINI_API_KEY"):
        runner.corrida_completa(fixtures, fases=["IA1"], directorio_albaranes=albaranes)
    assert dobles[0].trabajos == []


# --- R17 · con valoración, o sin fases, todo como hoy ----------------------------


@pytest.mark.parametrize("fases", [None, ["IA1", "IA3"], ["IA4"], ["E2E"]])
def test_f134_r17_con_fases_de_valoracion_se_valora_como_hoy(tmp_path, dobles, fases):
    _, sv5, _ = dobles
    fixtures, albaranes = _banco(tmp_path)

    resultado, _ = runner.corrida_completa(fixtures, fases=fases, directorio_albaranes=albaranes)

    assert [fase.nombre for fase in resultado] == ["IA1", "IA2", "IA3", "IA4", "E2E"]
    assert len(sv5.trabajos) == 1


def test_f134_r17_con_valoracion_su_clave_se_sigue_exigiendo(tmp_path, dobles, monkeypatch):
    monkeypatch.setenv("IA_SEGUNDA_FASE", "gemini")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    fixtures, albaranes = _banco(tmp_path)

    with pytest.raises(sv5_valoracion.ClavesAusentes, match="OPENAI_API_KEY"):
        runner.corrida_completa(fixtures, fases=["IA1", "IA3"], directorio_albaranes=albaranes)


# --- R18 · por la línea de órdenes ------------------------------------------------


def test_f134_r18_cli_fases_ia1_sin_trabajo_para_sv5(tmp_path, dobles, monkeypatch):
    _, sv5, sv6 = dobles
    fixtures, albaranes = _banco(tmp_path)
    monkeypatch.setattr(sv2_extraccion, "RUTA_ALBARANES", albaranes)
    informes = tmp_path / "informes"

    codigo = runner.main(["--con-llm", "--fases", "IA1", "--fixtures", str(fixtures),
                          "--informes", str(informes), "--feature", "F-134-test"])

    assert codigo in (0, 1)
    texto = (informes / "evals_F-134-test.md").read_text(encoding="utf-8")
    assert "FASES: IA1\n" in texto
    assert sv5.trabajos == [] and sv6.trabajos == []
