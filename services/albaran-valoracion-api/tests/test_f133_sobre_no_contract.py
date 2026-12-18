# tests/test_f133_sobre_no_contract.py
"""F-133 R35 (H1) · el sobre ``no_contract`` lleva ``contexto_linea``.

Hasta F-133 sv5 mandaba el ``contexto_linea_json`` crudo y sv6 lo descartaba
(``extra="ignore"``): la directa sin contrato no tenía rol, familia por línea,
``descripcion_extendida`` ni LER. Ahora cada línea lleva ``contexto_linea``
deserializado con ``_parse_contexto_linea_json`` (nulo si falta o no es
válido), sin IA y sin prefiltro. Sin red, sin BBDD y sin LLM.
"""
from __future__ import annotations

import json

from application.pipelines.value_albaran_pipeline import _raw_albaran_line_to_dict
from tests.test_f075_no_contract import _linea, _pipeline, _Request

CTX_HORMIGON = {
    "tipo_familia": "hormigon",
    "rol_linea": "base",
    "descripcion_extendida": "HA-25/F/12/XC2/F/P",
    "notas_tiempo": "INICIO DESCARGA 10:00 FIN DESCARGA 11:15",
}
CTX_RESIDUOS = {"tipo_familia": "residuos", "rol_linea": "base", "codigo_ler": "170904",
                "volumen_m3": 6.0}


def test_f133_r35_contexto_linea_deserializado():
    linea = _raw_albaran_line_to_dict(_linea(contexto_linea_json=json.dumps(CTX_HORMIGON)))
    assert linea["contexto_linea"] == CTX_HORMIGON


def test_f133_r35_contexto_de_residuos_con_ler():
    linea = _raw_albaran_line_to_dict(_linea(contexto_linea_json=json.dumps(CTX_RESIDUOS)))
    assert linea["contexto_linea"] == CTX_RESIDUOS
    assert linea["contexto_linea"]["codigo_ler"] == "170904"


def test_f133_r35_sin_nulos_en_el_volcado():
    linea = _raw_albaran_line_to_dict(_linea(contexto_linea_json=json.dumps({"rol_linea": "transporte",
                                                                             "notas_tiempo": None})))
    assert linea["contexto_linea"] == {"rol_linea": "transporte"}


def test_f133_r35_nulo_con_json_nulo_vacio_o_invalido():
    for crudo in (None, "", "   ", "{no es json", "[1, 2]", '{"rol_linea": "inventado"}'):
        assert _raw_albaran_line_to_dict(_linea(contexto_linea_json=crudo))["contexto_linea"] is None, crudo


def test_f133_r35_el_crudo_sigue_viajando():
    crudo = json.dumps(CTX_HORMIGON)
    assert _raw_albaran_line_to_dict(_linea(contexto_linea_json=crudo))["contexto_linea_json"] == crudo


def test_f133_r35_pipeline_sin_prefiltro_lo_lleva():
    sobre = _pipeline([
        _linea(contexto_linea_json=json.dumps(CTX_HORMIGON)),
        _linea(merge_line_id=8, line_index=1, contexto_linea_json=None),
    ]).run(_Request())
    assert sobre["status"] == "no_contract"
    lineas = sobre["context"]["lineas_albaran"]
    assert [l["contexto_linea"] for l in lineas] == [CTX_HORMIGON, None]
    json.dumps(sobre)  # el sobre sigue siendo serializable
