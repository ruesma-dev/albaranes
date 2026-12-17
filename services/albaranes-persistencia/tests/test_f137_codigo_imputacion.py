# tests/test_f137_codigo_imputacion.py
"""F-137 T4 · sv3 no cambia: caracterización de R15 (parte de sv3).

sv3 normaliza el ``codigo_imputacion`` que escribe IA1 como siempre
(``normalize_codigo_imputacion``) y la obra con F-070. En una obra contenedor
eso basta:

- VAR: ``30`` queda ``30`` (casa exacta en la hoja ``CD.30``, R15 de comun).
- Postventa: ``0489`` queda ``0489`` y ``0593-B`` queda ``0593.B``, cuya clave
  de obra es ``0593B``: sv6 la casa por el paso 2 de R9.

Y el riesgo de design §8: si IA1 escribiera «VAR 30» o «POSTV2-0489» como
código, sv3 lo deja ``VAR30`` / ``POSTV2.0489``, sin clave de obra; sv6 lo
manda a revisión (fuera de lista). Sin red ni BBDD.
"""
from __future__ import annotations

import pytest
from application.services.albaran_normalizer import AlbaranNormalizer
from ruesma_comun.obras import OBRA_POSTVENTA, OBRA_VARIOS
from ruesma_comun.sigrid import clave_obra_reparada


@pytest.mark.parametrize(
    ("leido", "guardado", "clave"),
    [
        ("30", "30", None),
        (" 30 ", "30", None),
        ("0489", "0489", "0489"),
        ("489", "489", "0489"),
        ("0593-B", "0593.B", "0593B"),
        ("593-B", "593.B", "0593B"),
        ("0593B", "0593B", "0593B"),
        ("0613 B", "0613B", "0613B"),
    ],
)
def test_f137_r15_sv3_deja_el_codigo_de_la_obra_contenedor(leido, guardado, clave):
    assert AlbaranNormalizer.normalize_codigo_imputacion(leido) == guardado
    assert clave_obra_reparada(guardado) == clave


@pytest.mark.parametrize(
    ("leido", "guardado"),
    [(f"{OBRA_VARIOS} 30", f"{OBRA_VARIOS}30"), (f"{OBRA_POSTVENTA}-0489", f"{OBRA_POSTVENTA}.0489")],
)
def test_f137_r15_obra_y_codigo_juntos_no_tienen_clave_de_obra(leido, guardado):
    """Lo que R1 y R2 prohíben a IA1: sv3 no lo arregla y sv6 no lo casa."""
    assert AlbaranNormalizer.normalize_codigo_imputacion(leido) == guardado
    assert clave_obra_reparada(guardado) is None


@pytest.mark.parametrize(
    ("leida", "sellada"),
    [
        (OBRA_VARIOS.lower(), OBRA_VARIOS),
        (f" {OBRA_POSTVENTA.lower()} ", OBRA_POSTVENTA),
        ("489", "0489"),
    ],
)
def test_f137_r15_sv3_sella_la_obra_contenedor_como_f070(leida, sellada):
    assert AlbaranNormalizer.normalize_obra_codigo(leida) == sellada
