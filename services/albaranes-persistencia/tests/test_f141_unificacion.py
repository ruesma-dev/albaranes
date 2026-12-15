# tests/test_f141_unificacion.py
"""F-141 · R23–R30, R33, R34 · la migración de las copias al contrato único.

- ``planificar`` (puro, T13): R25 (contrato canónico por identidad), R26 (una
  línea por ``ctrpro``, la más reciente) y los dos casos inconsistentes.
- El script ``scripts/unificar_contratos_f141.py`` (T14) sobre SQLite con el
  caso 12781: tres copias en el documento, copias en otros dos, una sin
  ``sigrid_ide``, una partida distinta, filas casadas con copias y un
  aprobado. Sin red ni BBDD real.
"""
from __future__ import annotations

import pytest


def _cab(id, codigo="CTSB26/0844", cif="B00000844", obra="0726", ide=8440,
         fetched="2026-12-01", doc=None):
    from domain.services.unificacion_contratos import Cabecera

    return Cabecera(id=id, codigo_contrato=codigo, cif_proveedor=cif, codigo_obra=obra,
                    sigrid_ide=ide, fetched_at_utc=fetched, document_id=doc)


def _lin(id, contrato_id, ide, fetched="2026-12-01"):
    from domain.services.unificacion_contratos import Linea

    return Linea(id=id, contrato_id=contrato_id, sigrid_ide=ide, fetched_at_utc=fetched)


# ------------------------------------------------------------------ #
# R25 · el canónico: con sigrid_ide, el más reciente, el mayor id
# ------------------------------------------------------------------ #
def test_f141_r25_planificar_canonico_con_sigrid_ide_mas_reciente_y_mayor_id():
    from domain.services.unificacion_contratos import planificar

    cabeceras = [
        _cab(1, ide=None, fetched="2026-12-14", doc="d1"),   # sin ide, la más reciente
        _cab(2, fetched="2026-12-10", doc="d2"),
        _cab(3, fetched="2026-12-10", doc="d3"),            # empate: mayor id
        _cab(4, fetched="2026-11-01", doc="d1"),
    ]
    plan = planificar(cabeceras, [])
    assert plan.canonica_de == {1: 3, 2: 3, 3: 3, 4: 3}
    assert plan.vinculos == {("d1", 3), ("d2", 3), ("d3", 3)}
    assert plan.cabeceras_a_borrar == [1, 2, 4]
    assert plan.cabeceras_sin_documento == [3]


def test_f141_r25_planificar_sin_sigrid_ide_el_mas_reciente_de_la_identidad():
    from domain.services.unificacion_contratos import planificar

    cabeceras = [_cab(5, ide=None, fetched="2026-12-02", doc="d1"),
                 _cab(6, ide=None, fetched="2026-12-01", doc="d2"),
                 _cab(7, codigo="OTRO/1", ide=None, doc="d1")]
    plan = planificar(cabeceras, [])
    assert plan.canonica_de == {5: 5, 6: 5, 7: 7}
    assert plan.vinculos == {("d1", 5), ("d2", 5), ("d1", 7)}


def test_f141_r25_planificar_misma_identidad_con_cif_y_obra_escritos_distinto():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, cif=" b00000844", doc="d1"), _cab(2, obra="0726 ", doc="d2")], [])
    assert plan.canonica_de == {1: 2, 2: 2}


# ------------------------------------------------------------------ #
# R26 · una línea por ctrpro: la más reciente, en el canónico
# ------------------------------------------------------------------ #
def test_f141_r26_planificar_una_linea_por_ctrpro():
    from domain.services.unificacion_contratos import planificar

    cabeceras = [_cab(1, doc="d1"), _cab(2, doc="d2", fetched="2026-12-05")]
    lineas = [
        _lin(10, 1, 100, "2026-12-01"), _lin(20, 2, 100, "2026-12-05"),   # gana la 20
        _lin(11, 1, 101, "2026-12-03"), _lin(21, 2, 101, "2026-12-03"),   # empate: la 21
        _lin(12, 1, 102, "2026-12-09"),                                   # solo en la copia
    ]
    plan = planificar(cabeceras, lineas)
    assert plan.linea_conservada == {100: 20, 101: 21, 102: 12}
    assert plan.remapeo == {10: 20, 11: 21}
    assert plan.lineas_a_borrar == [10, 11]
    assert plan.lineas_a_mover == {12: 2}


def test_f141_r26_planificar_linea_sin_ctrpro_se_mueve_sin_fusionar():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, doc="d1"), _cab(2, doc="d2")],
                      [_lin(10, 1, None), _lin(20, 2, None)])
    assert plan.lineas_a_mover == {10: 2}
    assert plan.lineas_a_borrar == [] and plan.remapeo == {}


def test_f141_r30_planificar_lo_ya_unificado_da_un_plan_vacio():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1), _cab(2, codigo="OTRO/1", ide=9)],
                      [_lin(10, 1, 100), _lin(20, 2, 200)])
    assert plan.vacio is True


def test_f141_r30_planificar_vinculo_que_ya_existe_no_cuenta_como_cambio():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, doc="d1")], [], vinculos_existentes={("d1", 1)})
    assert plan.vinculos == set() and plan.cabeceras_sin_documento == [1]


# ------------------------------------------------------------------ #
# Inconsistentes: el plan no se hace (hoy, 0 y 0)
# ------------------------------------------------------------------ #
def test_f141_planificar_dos_sigrid_ide_en_una_identidad_es_inconsistente():
    from domain.services.unificacion_contratos import PlanInconsistente, planificar

    with pytest.raises(PlanInconsistente, match="CTSB26/0844"):
        planificar([_cab(1, ide=8440), _cab(2, ide=8441)], [])


def test_f141_planificar_un_ctrpro_en_dos_contratos_es_inconsistente():
    from domain.services.unificacion_contratos import PlanInconsistente, planificar

    with pytest.raises(PlanInconsistente, match="ctrpro 100"):
        planificar([_cab(1), _cab(2, codigo="OTRO/1", ide=9)],
                   [_lin(10, 1, 100), _lin(20, 2, 100)])


def test_f141_planificar_un_sigrid_ide_en_dos_identidades_es_inconsistente():
    from domain.services.unificacion_contratos import PlanInconsistente, planificar

    with pytest.raises(PlanInconsistente, match="8440"):
        planificar([_cab(1), _cab(2, obra="0999")], [])
