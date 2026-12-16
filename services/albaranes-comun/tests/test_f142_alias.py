# tests/test_f142_alias.py
"""F-142 · R1–R3, R27 · regla pura del alias de proveedor.

Un alias es un PAR de CIF de proveedor de Sigrid (D3: simétrico y solo
directo). Caso real (obra 0711): la IA lee «HORMIGONES Y ARIDOS CORREDOR»
(B83814855) y el contrato es de «HORMIGONES DEL CORREDOR» (B84200617).
``distancia_edicion`` sube de sv3 a comun para que sv4 la use al filtrar las
sugerencias (R27).
"""
from __future__ import annotations

from pathlib import Path

import pytest
import ruesma_comun
from ruesma_comun.proveedores import cifs_propios, distancia_edicion
from ruesma_comun.proveedores.alias import alias_de, par_canonico, validar_par

ARIDOS, CORREDOR = "B83814855", "B84200617"
RUESMA = "A81873903"


# ------------------------------------------------------------------ #
# R1 · par canónico
# ------------------------------------------------------------------ #
def test_f142_r1_par_canonico_menor_primero_en_cualquier_orden():
    assert par_canonico(ARIDOS, CORREDOR) == (ARIDOS, CORREDOR)
    assert par_canonico(CORREDOR, ARIDOS) == (ARIDOS, CORREDOR)


def test_f142_r1_par_canonico_normaliza_los_dos():
    assert par_canonico(" es-b84200617 ", "b83814855") == (ARIDOS, CORREDOR)


def test_f142_r1_par_canonico_vacio_queda_como_cadena_vacia():
    assert par_canonico(None, CORREDOR) == ("", CORREDOR)
    assert par_canonico("  ", None) == ("", "")


# ------------------------------------------------------------------ #
# R2 · validar el par
# ------------------------------------------------------------------ #
def test_f142_r2_par_valido_no_da_motivo():
    assert validar_par(ARIDOS, CORREDOR) is None
    assert validar_par("b-84200617", "ES B83814855") is None


@pytest.mark.parametrize(("a", "b"), [(None, CORREDOR), (ARIDOS, ""), ("  ", " - ")])
def test_f142_r2_cif_vacio(a, b):
    assert validar_par(a, b) == "cif_vacio"


def test_f142_r2_cif_iguales_tras_normalizar():
    assert validar_par(CORREDOR, "es-b84200617") == "cif_iguales"


def test_f142_r2_cif_propio_por_defecto_y_ampliado():
    assert validar_par(RUESMA, CORREDOR) == "cif_propio"
    assert validar_par(CORREDOR, "a-81873903") == "cif_propio"
    propios = cifs_propios("B99999999")
    assert validar_par(ARIDOS, "B99999999", cifs_propios=propios) == "cif_propio"
    assert validar_par(ARIDOS, "B99999999") is None


def test_f142_r2_el_vacio_manda_sobre_los_demas_motivos():
    assert validar_par("", "") == "cif_vacio"
    assert validar_par(RUESMA, None) == "cif_vacio"


# ------------------------------------------------------------------ #
# R3 · alias directos
# ------------------------------------------------------------------ #
def test_f142_r3_alias_en_los_dos_lados_del_par():
    pares = [(ARIDOS, CORREDOR)]
    assert alias_de(ARIDOS, pares) == [CORREDOR]
    assert alias_de(CORREDOR, pares) == [ARIDOS]


def test_f142_r3_normaliza_el_cif_y_los_pares():
    assert alias_de("es-b83814855", [(" b84200617", "B83814855 ")]) == [CORREDOR]


def test_f142_r3_sin_repetir_ordenados_y_sin_el_propio_cif():
    pares = [
        (ARIDOS, "B90000009"), (CORREDOR, ARIDOS), (ARIDOS, CORREDOR),
        (ARIDOS, ARIDOS), (ARIDOS, "B10000001"),
    ]
    assert alias_de(ARIDOS, pares) == ["B10000001", CORREDOR, "B90000009"]


def test_f142_r3_nunca_alias_de_alias():
    pares = [(ARIDOS, CORREDOR), (CORREDOR, "B90000009")]
    assert alias_de(ARIDOS, pares) == [CORREDOR]
    assert alias_de(CORREDOR, pares) == [ARIDOS, "B90000009"]


def test_f142_r3_fuera_los_cif_propios():
    pares = [(ARIDOS, RUESMA), (ARIDOS, "B99999999"), (ARIDOS, CORREDOR)]
    assert alias_de(ARIDOS, pares) == [CORREDOR, "B99999999"]
    assert alias_de(ARIDOS, pares, cifs_propios=cifs_propios("B99999999")) == [CORREDOR]


def test_f142_r3_cif_vacio_o_sin_pares_lista_vacia():
    assert alias_de(None, [(ARIDOS, CORREDOR)]) == []
    assert alias_de("  ", [(ARIDOS, CORREDOR)]) == []
    assert alias_de(ARIDOS, []) == []
    assert alias_de(ARIDOS, [("B1", "B2")]) == []


def test_f142_r3_pares_con_huecos_no_rompen():
    assert alias_de(ARIDOS, [(ARIDOS, None), (None, ARIDOS), (ARIDOS, CORREDOR)]) == [CORREDOR]


# ------------------------------------------------------------------ #
# R27 · distancia_edicion vive en comun
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(("a", "b", "d"), [
    ("", "", 0), ("abc", "", 3), ("", "ab", 2), ("B18437421", "B18487421", 1),
    ("B41066863", "B41068883", 2), (ARIDOS, CORREDOR, 7), ("kitten", "sitting", 3),
    ("flaw", "lawn", 2),
])
def test_f142_r27_distancia_edicion(a, b, d):
    assert distancia_edicion(a, b) == d
    assert distancia_edicion(b, a) == d


def test_f142_r27_sv3_la_reexporta_con_el_mismo_objeto():
    """sv3 ``similitud_proveedor`` la importa de comun: una sola función."""
    raiz = Path(ruesma_comun.__file__).resolve().parents[2]
    fuente = (
        raiz / "albaranes-persistencia" / "application" / "services" / "similitud_proveedor.py"
    ).read_text(encoding="utf-8")
    assert "from ruesma_comun.proveedores import" in fuente
    assert "distancia_edicion" in fuente.split("from ruesma_comun.proveedores import", 1)[1][:200]
    assert "def distancia_edicion" not in fuente


def test_f142_version_sube_y_pyproject_coincide():
    assert tuple(int(x) for x in ruesma_comun.__version__.split(".")) >= (0, 15, 0)
    pyproject = (Path(ruesma_comun.__file__).resolve().parents[1] / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    assert f'version = "{ruesma_comun.__version__}"' in pyproject


def test_f142_mutacion_lista_de_propios_vacia_es_ninguno_y_no_la_de_por_defecto():
    """(Pasada de campaña, superviviente alias.py:29) Una lista explícita
    VACÍA de CIF propios significa «ninguno»; solo ``None`` usa la de por
    defecto. Con la vacía, el CIF de Ruesma no se rechaza ni se filtra."""
    assert validar_par(RUESMA, "B84200617", cifs_propios=frozenset()) is None
    assert alias_de(RUESMA, [(RUESMA, "B84200617")], cifs_propios=frozenset()) == ["B84200617"]
    assert validar_par(RUESMA, "B84200617") == "cif_propio"
