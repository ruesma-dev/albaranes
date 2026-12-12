# tests/test_f137_postventa.py
"""F-137 · Obras contenedor (VAR y postventa): la parte de comun.

- T1: ``OBRA_POSTVENTA``, ``OBRA_VARIOS`` y ``es_obra_postventa`` en
  ``ruesma_comun.obras`` (los literales siguen viviendo solo en ``codigo.py``,
  F-070 R5).

Sin red ni BBDD: listas de partidas sintéticas, sin datos reales.
"""
from __future__ import annotations

import pytest

from ruesma_comun.obras import (
    CODIGOS_OBRA_SIN_CERO,
    OBRA_POSTVENTA,
    OBRA_VARIOS,
    canonizar_codigo_obra,
    es_obra_postventa,
)


# ------------------------------------------------------------------ #
# T1 · las dos obras contenedor y la pregunta «¿es postventa?»
# ------------------------------------------------------------------ #
def test_f137_t1_obra_postventa_y_varios_son_las_de_f070():
    assert {OBRA_POSTVENTA, OBRA_VARIOS} == CODIGOS_OBRA_SIN_CERO
    assert canonizar_codigo_obra(OBRA_POSTVENTA) == OBRA_POSTVENTA
    assert canonizar_codigo_obra(OBRA_VARIOS) == OBRA_VARIOS
    assert OBRA_POSTVENTA != OBRA_VARIOS


@pytest.mark.parametrize(
    "valor",
    [OBRA_POSTVENTA, OBRA_POSTVENTA.lower(), f"  {OBRA_POSTVENTA.title()} ", f"\t{OBRA_POSTVENTA}\n"],
)
def test_f137_t1_obra_postventa_se_reconoce_canonizada(valor):
    assert es_obra_postventa(valor) is True


@pytest.mark.parametrize(
    "valor",
    [OBRA_VARIOS, "0489", "489", "", "   ", None, OBRA_POSTVENTA[:-1], OBRA_POSTVENTA + "X"],
)
def test_f137_t1_otra_obra_no_es_postventa(valor):
    assert es_obra_postventa(valor) is False
