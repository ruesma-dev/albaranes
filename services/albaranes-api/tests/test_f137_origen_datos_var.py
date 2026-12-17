# tests/test_f137_origen_datos_var.py
"""F-137 T5 · el resolver de F-048 no cambia: caracterización de R14.

Con la obra contenedor en el correo, R6 pide a IA1 que en
``lectura_correo.obra_codigos`` ponga SOLO la obra (``VAR``/``POSTV2``), sin
el código que la acompaña. Así ``sellar_origen_datos`` la trata como cualquier
obra: con ella en la lista de obras conocidas, ``correo_unico``. Si IA1 se
equivocara y pusiera «VAR 30», no casa con ninguna obra: ``correo_fuera_de_lista``
y manda la obra del papel, sin tocarla.

La obra se escribe con ``OBRA_VARIOS``/``OBRA_POSTVENTA`` (F-070 R5). Sin red,
BBDD ni LLM; textos inventados.
"""
from __future__ import annotations

import pytest
from application.services.origen_datos_resolver import sellar_origen_datos
from ruesma_comun.contratos.origen_datos import (
    FUENTE_CORREO,
    FUENTE_PAPEL,
    MOTIVO_CORREO_FUERA_DE_LISTA,
    MOTIVO_CORREO_UNICO,
    OrigenDatos,
    normalizar_codigo,
)
from ruesma_comun.correo import construir_contexto_correo
from ruesma_comun.obras import OBRA_POSTVENTA, OBRA_VARIOS

CORREO = construir_contexto_correo("Albaranes", "Os paso el albarán de la obra contenedor.")
OBRAS = {
    normalizar_codigo(OBRA_VARIOS): OBRA_VARIOS,
    normalizar_codigo(OBRA_POSTVENTA): OBRA_POSTVENTA,
    "945": "0945",
}


def _sellar(papel: str | None, *codigos: str) -> tuple[dict, OrigenDatos]:
    lectura = {"obra_codigos": list(codigos), "evidencia": "la obra contenedor"}
    envelope = {
        "meta": {"phase": "phase_2"},
        "data": {"cabecera": {"obra_codigo": papel}, "lineas": [], "lectura_correo": lectura},
    }
    final = sellar_origen_datos(envelope, lectura=lectura, correo=CORREO, obras_conocidas=OBRAS)
    return final, OrigenDatos.model_validate(final["data"]["origen_datos"])


@pytest.mark.parametrize("obra", [OBRA_VARIOS, OBRA_POSTVENTA])
@pytest.mark.parametrize("papel", [None, "0945"])
def test_f137_r14_obra_contenedor_sola_en_el_correo_es_correo_unico(obra, papel):
    final, origen = _sellar(papel, obra)

    assert origen.obra.motivo == MOTIVO_CORREO_UNICO
    assert origen.obra.fuente == FUENTE_CORREO
    assert origen.obra.valor_final == obra
    assert final["data"]["cabecera"]["obra_codigo"] == obra
    assert origen.obra.discrepancia is (papel is not None)


@pytest.mark.parametrize("obra", [OBRA_VARIOS, OBRA_POSTVENTA])
def test_f137_r14_correo_y_papel_con_la_misma_obra_contenedor(obra):
    final, origen = _sellar(obra.lower(), obra)
    assert origen.obra.motivo == MOTIVO_CORREO_UNICO
    assert origen.obra.discrepancia is False
    assert final["data"]["cabecera"]["obra_codigo"] == obra


@pytest.mark.parametrize(
    "leido", [f"{OBRA_VARIOS} 30", f"{OBRA_VARIOS}-30", f"{OBRA_POSTVENTA}-0489", f"{OBRA_POSTVENTA} 0593-B"],
)
@pytest.mark.parametrize("papel", [None, OBRA_VARIOS, "0945"])
def test_f137_r14_obra_con_su_codigo_es_correo_fuera_de_lista_y_manda_el_papel(leido, papel):
    final, origen = _sellar(papel, leido)

    assert origen.obra.motivo == MOTIVO_CORREO_FUERA_DE_LISTA
    assert origen.obra.fuente == FUENTE_PAPEL
    assert origen.obra.candidatos_correo == [leido]
    assert origen.obra.valor_final == papel
    assert final["data"]["cabecera"]["obra_codigo"] == papel
