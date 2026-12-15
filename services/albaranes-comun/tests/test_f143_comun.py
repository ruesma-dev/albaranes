# tests/test_f143_comun.py
"""F-143 · comun: una sola regla para «fila incompleta» y «va a Sigrid».

- Caracterización (T1): lo que hace HOY ``esta_valorado`` con un nulo en una
  valoración manual.
- R1: ``es_linea_incompleta``: Q (convertida o, si no hay, la del albarán)
  nula o importe nulo. Un 0 no la hace incompleta.
- R2: ``va_a_sigrid`` = a registrar (importe ≠ 0) y no incompleta.
- R3: ``esta_valorado`` en ``manual``/``no_contract`` ignora los nulos.

Funciones puras: sin red ni BBDD.
"""
from __future__ import annotations

import pytest

from ruesma_comun.alta_sigrid import (
    es_linea_a_registrar,
    es_linea_incompleta,
    falta_de_linea,
    va_a_sigrid,
)
from ruesma_comun.valoracion import esta_valorado


# ------------------------------------------------------------------ #
# T1 · caracterización (lo de hoy, antes de F-143)
# ------------------------------------------------------------------ #
def test_f143_caracterizacion_manual_con_un_nulo_esta_valorado():
    """Antes de F-143 (T1) era ``False``; desde R3, ``True`` (traza RED en el
    informe)."""
    assert esta_valorado("manual", [10.0, None]) is True


# ------------------------------------------------------------------ #
# R1 · es_linea_incompleta
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(
    ("cantidad_albaran", "cantidad_convertida", "importe", "esperado"),
    [
        (10.0, 10.0, 50.0, False),
        (10.0, None, 50.0, False),       # Q = la del albarán
        (None, 4.0, 50.0, False),        # Q = la convertida
        (None, None, 50.0, True),        # sin Q
        (10.0, 10.0, None, True),        # sin importe
        (None, None, None, True),        # sin las dos
        (10.0, 10.0, 0.0, False),        # importe 0: completa
        (0.0, None, 50.0, False),        # Q 0: completa (otra regla la rechaza)
        (None, 0.0, 0.0, False),
    ],
)
def test_f143_r1_es_linea_incompleta(cantidad_albaran, cantidad_convertida, importe, esperado):
    assert es_linea_incompleta(cantidad_albaran, cantidad_convertida, importe) is esperado


@pytest.mark.parametrize(
    ("cantidad_albaran", "cantidad_convertida", "importe", "esperado"),
    [
        (10.0, 10.0, 50.0, None),
        (10.0, 10.0, None, "sin importe"),
        (None, None, 50.0, "sin cantidad"),
        (None, None, None, "sin cantidad ni importe"),
        (None, 3.0, None, "sin importe"),
        (10.0, 10.0, 0.0, None),
    ],
)
def test_f143_r1_falta_de_linea(cantidad_albaran, cantidad_convertida, importe, esperado):
    assert falta_de_linea(cantidad_albaran, cantidad_convertida, importe) == esperado


# ------------------------------------------------------------------ #
# R2 · va_a_sigrid
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(
    ("cantidad_albaran", "cantidad_convertida", "importe", "esperado"),
    [
        (10.0, 10.0, 50.0, True),
        (10.0, None, -50.0, True),       # abono: va
        (10.0, 10.0, 0.0, False),        # importe 0: no va (como hoy)
        (10.0, 10.0, None, False),       # sin importe
        (None, None, 50.0, False),       # sin Q
        (0.0, None, 50.0, True),         # Q 0: va y la rechaza cantidad_no_valida
    ],
)
def test_f143_r2_va_a_sigrid(cantidad_albaran, cantidad_convertida, importe, esperado):
    assert va_a_sigrid(cantidad_albaran, cantidad_convertida, importe) is esperado


def test_f143_r2_es_linea_a_registrar_no_cambia():
    assert es_linea_a_registrar(None) is False
    assert es_linea_a_registrar(0.0) is False
    assert es_linea_a_registrar(1e-12) is False
    assert es_linea_a_registrar(-3.0) is True


# ------------------------------------------------------------------ #
# R3 · esta_valorado ignora los nulos en manual / no_contract
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(
    ("status", "importes", "esperado"),
    [
        ("manual", [10.0, None], True),
        ("no_contract", [None, -3.5, None], True),
        ("manual", [None, 0.0], False),          # ninguna con importe ≠ 0
        ("no_contract", [None], False),
        ("manual", [None, None], False),
        ("manual", [1e-12, None], False),        # por debajo del épsilon
        ("ok", [None, None], True),              # ok, como hoy
        ("partial", [10.0, None], False),        # los demás, como hoy
    ],
)
def test_f143_r3_esta_valorado_ignora_los_nulos(status, importes, esperado):
    assert esta_valorado(status, importes) is esperado
