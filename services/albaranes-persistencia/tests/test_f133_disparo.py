# tests/test_f133_disparo.py
"""F-133 R1–R5 · sv3 publica la valoración sin contrato siempre que haya blancas.

- R1: sin contrato seleccionado y con al menos una blanca ⇒
  ``trigger_async(codigo_contrato=None)``, traiga o no importes, con ``force``
  tal cual. Sustituye a F-075 R3 y R4.
- R2: sin contrato ni blancas y sin ``force`` ⇒ no publica; con ``force``,
  publica como hoy (F-115 R7).
- R3: contrato seleccionado sin líneas de contrato ⇒ no publica ni lee las
  blancas, con o sin ``force`` (M1 de F-075).
- R4: si la lectura de las blancas falla y no hay ``force`` ⇒ no publica,
  registra el error y no rompe.
- R5: contrato con líneas ⇒ publica su código sin leer las blancas.

Sin red ni BBDD: repositorio y disparador falsos.
"""
from __future__ import annotations

import logging

import pytest
from application.pipelines.persist_albaran_pipeline import PersistAlbaranPipeline

DOC = "25113baf-0000-4000-8000-000000000133"


class _Trigger:
    def __init__(self):
        self.llamadas = []

    def trigger_async(self, *, document_id, codigo_contrato, force=False):
        self.llamadas.append((document_id, codigo_contrato, force))
        return True


class _Repo:
    def __init__(self, *, con_lineas=False, codigo=None, importes=(), rompe=False):
        self.con_lineas = con_lineas
        self.codigo = codigo
        self.importes = list(importes)
        self.rompe = rompe
        self.pedidos = []

    def has_selected_contrato_with_lines(self, *, document_id):
        return self.con_lineas, self.codigo

    def importes_leidos(self, *, document_id):
        self.pedidos.append(document_id)
        if self.rompe:
            raise RuntimeError("BBDD caída")
        return self.importes


def _disparar(repo, *, force=False):
    trigger = _Trigger()
    PersistAlbaranPipeline(
        repository=repo, document_storage=None, normalizer=None, valuation_trigger=trigger,
    )._trigger_valuation_safely(merge_document_id=DOC, force=force)
    return trigger.llamadas


# ------------------------------------------------------------------ #
# R1 · sin contrato y con blancas: publica, traiga o no importes
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("force", [False, True])
def test_f133_r1_sin_contrato_sin_importes_publica_con_contrato_nulo(force):
    repo = _Repo(importes=[None, None])
    assert _disparar(repo, force=force) == [(DOC, None, force)]


def test_f133_r1_una_sola_blanca_sin_importe_basta():
    repo = _Repo(importes=[None])
    assert _disparar(repo) == [(DOC, None, False)]
    assert repo.pedidos == [DOC]


@pytest.mark.parametrize("importes", [[10.0], [10.0, None], [-3.0, 2.0]])
def test_f133_r1_sin_contrato_con_importes_publica_como_f075(importes):
    assert _disparar(_Repo(importes=importes)) == [(DOC, None, False)]


def test_f133_r1_codigo_vacio_cuenta_como_sin_contrato():
    assert _disparar(_Repo(codigo="", importes=[None])) == [(DOC, None, False)]


# ------------------------------------------------------------------ #
# R2 · sin contrato ni blancas
# ------------------------------------------------------------------ #
def test_f133_r2_sin_blancas_y_sin_force_no_publica(caplog):
    with caplog.at_level(logging.INFO):
        assert _disparar(_Repo(importes=[])) == []
    assert any("SKIP" in r.getMessage() and DOC in r.getMessage() for r in caplog.records)


def test_f133_r2_sin_blancas_con_force_publica_como_hoy():
    assert _disparar(_Repo(importes=[]), force=True) == [(DOC, None, True)]


# ------------------------------------------------------------------ #
# R3 · contrato seleccionado sin líneas (M1)
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("force", [False, True])
def test_f133_r3_contrato_sin_lineas_no_publica_ni_lee_blancas(force):
    repo = _Repo(con_lineas=False, codigo="CTSU26/0001", importes=[None, 5.0])
    assert _disparar(repo, force=force) == []
    assert repo.pedidos == []


# ------------------------------------------------------------------ #
# R4 · la lectura de las blancas falla
# ------------------------------------------------------------------ #
def test_f133_r4_lectura_rota_sin_force_no_publica_y_lo_registra(caplog):
    with caplog.at_level(logging.ERROR):
        assert _disparar(_Repo(rompe=True)) == []
    assert any(DOC in r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR)


def test_f133_r4_lectura_rota_con_force_publica_sin_leer():
    repo = _Repo(rompe=True)
    assert _disparar(repo, force=True) == [(DOC, None, True)]


def test_f133_r4_lineas_leidas_devuelve_cero_ante_error():
    pipeline = PersistAlbaranPipeline(
        repository=_Repo(rompe=True), document_storage=None, normalizer=None, valuation_trigger=_Trigger(),
    )
    assert pipeline._lineas_leidas_safely(DOC) == 0


def test_f133_r4_lineas_leidas_cuenta_las_blancas():
    pipeline = PersistAlbaranPipeline(
        repository=_Repo(importes=[None, 3.0, None]), document_storage=None, normalizer=None,
        valuation_trigger=_Trigger(),
    )
    assert pipeline._lineas_leidas_safely(DOC) == 3


# ------------------------------------------------------------------ #
# R5 · contrato con líneas, como hoy
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("force", [False, True])
def test_f133_r5_contrato_con_lineas_publica_su_codigo_sin_leer_blancas(force):
    repo = _Repo(con_lineas=True, codigo="CTSU26/0313", importes=[None])
    assert _disparar(repo, force=force) == [(DOC, "CTSU26/0313", force)]
    assert repo.pedidos == []
