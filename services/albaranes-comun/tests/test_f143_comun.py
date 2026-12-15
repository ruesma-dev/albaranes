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

from ruesma_comun.valoracion import esta_valorado


# ------------------------------------------------------------------ #
# T1 · caracterización (lo de hoy, antes de F-143)
# ------------------------------------------------------------------ #
def test_f143_caracterizacion_manual_con_un_nulo_hoy_no_esta_valorado():
    assert esta_valorado("manual", [10.0, None]) is False
