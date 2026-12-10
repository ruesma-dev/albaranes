# tests/test_f136_mismo_anio.py
"""F-136 · R1–R3 · la búsqueda de «alta a mano» solo mira el mismo año natural.

Proveedores que reinician la numeración cada año (caso real: un hormigonero)
casaban sus albaranes de este año con los de años anteriores y quedaban en
``ya_en_sigrid`` sin registrar. Ahora:

- R1: con ``fecha_albaran`` válida, la SQL añade el filtro de año sobre la
  fecha del albarán de Sigrid (``dca.fecdoc``; si es 0 o nula, ``con.fec``);
  sin ella, o ilegible, se busca como antes (sin filtro de año).
- R2: un albarán de otro año con el mismo número no corta: sigue a la previa.
- R3: uno del mismo año sigue dejando el alta en ``ya_en_sigrid``.

``httpx.MockTransport`` y dobles en memoria: sin red ni BBDD. CIF inventados.
"""
from __future__ import annotations

import pytest

from application.alta_sigrid_service import AltaSigridService
from domain.models.alta_models import (
    AccionAlta,
    AlbaranSigrid,
    EstadoAlta,
    ModoAlta,
    PeticionAlbaran,
)
from domain.services.validador_alta import anio_natural, validar_y_construir
from infrastructure.sigrid.sigrid_api_alta_client import (
    SQL_BUSCAR_ALBARANES,
    SQL_BUSCAR_ALBARANES_MISMO_ANIO,
)
from tests.f053_datos import CONFIG, HOY, USU, datos, sin_vincular
from tests.f053_fakes import AHORA, DESDE, ESPERA, PdfFalso, RepoFalso, SigridFalso, previa_ok
from tests.test_f053_cliente_sigrid import Servidor, _cliente, _lectura

SQL_ANIO_ESPERADO = (
    SQL_BUSCAR_ALBARANES
    + " AND (CASE WHEN ISNULL(d.fecdoc, 0) <> 0 THEN d.fecdoc ELSE ISNULL(c.fec, 0) END)"
    " BETWEEN ? AND ?"
)


# ------------------------------------------------------------------ #
# R1 · el año de la petición
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(("fecha", "anio"), [
    (20261003, 2026),
    (20260101, 2026),
    (20241231, 2024),
    ("20250615", 2025),
])
def test_f136_r1_anio_natural_de_una_fecha_valida(fecha, anio):
    assert anio_natural(fecha) == anio


@pytest.mark.parametrize("fecha", [None, 0, "", "abc", 20261332, 20260230, 2026, 999999999,
                                   -20261003, True])
def test_f136_r1_anio_natural_ilegible_es_none(fecha):
    assert anio_natural(fecha) is None


# ------------------------------------------------------------------ #
# R1 · la SQL y los parámetros del cliente
# ------------------------------------------------------------------ #
def test_f136_r1_sql_con_filtro_de_anio_exacta():
    assert SQL_BUSCAR_ALBARANES_MISMO_ANIO == SQL_ANIO_ESPERADO
    assert SQL_BUSCAR_ALBARANES_MISMO_ANIO.count("?") == SQL_BUSCAR_ALBARANES.count("?") + 2


def test_f136_r1_cliente_con_fecha_filtra_por_el_anio():
    servidor = Servidor(_lectura([[8800001, "AC26/900", 20261002]]))
    encontrados = _cliente(servidor).buscar_albaranes(
        "B00000000", "ALB-58260", "ALB-d1", fecha_albaran=20261003,
    )
    assert encontrados == [AlbaranSigrid(8800001, "AC26/900", 20261002)]
    (cuerpo,) = servidor.cuerpos()
    assert cuerpo["sql"] == SQL_ANIO_ESPERADO
    assert cuerpo["parameters"] == ["B00000000", "ALB58260", "ALB-d1", 20260101, 20261231]


@pytest.mark.parametrize("fecha", [None, 0, 20261399])
def test_f136_r1_cliente_sin_fecha_valida_busca_como_antes(fecha):
    servidor = Servidor(_lectura([]))
    assert _cliente(servidor).buscar_albaranes(
        "B00000000", "ALB-58260", "ALB-d1", fecha_albaran=fecha,
    ) == []
    (cuerpo,) = servidor.cuerpos()
    assert cuerpo["sql"] == SQL_BUSCAR_ALBARANES
    assert cuerpo["parameters"] == ["B00000000", "ALB58260", "ALB-d1"]


def test_f136_r1_cliente_sin_argumento_de_fecha_busca_como_antes():
    servidor = Servidor(_lectura([]))
    _cliente(servidor).buscar_albaranes("B00000000", "ALB-58260", "ALB-d1")
    (cuerpo,) = servidor.cuerpos()
    assert cuerpo["sql"] == SQL_BUSCAR_ALBARANES


# ------------------------------------------------------------------ #
# R1–R3 · el servicio
# ------------------------------------------------------------------ #
def _servicio(repo, sigrid, modo=ModoAlta.SIMULACION):
    return AltaSigridService(
        repo=repo, sigrid=sigrid, pdf=PdfFalso(), config=CONFIG, usuario_respaldo=USU,
        modo=modo, desde=DESDE, espera=ESPERA, tolerancia_eur=0.05,
        avisos_bloqueantes=frozenset({"producto_sin_historico"}), reloj=lambda: AHORA,
    )


def _peticion(d) -> PeticionAlbaran:
    peticion = validar_y_construir(d, CONFIG, HOY, USU)
    assert isinstance(peticion, PeticionAlbaran)
    return peticion


def test_f136_r1_el_servicio_pasa_la_fecha_del_albaran():
    sigrid = SigridFalso()
    repo = RepoFalso()
    doc = repo.anadir(datos(sin_vincular(1), fecha="2026-10-03"))
    _servicio(repo, sigrid).procesar(doc, AccionAlta.ALTA)
    assert sigrid.fechas_buscadas == [20261003]


@pytest.mark.parametrize("modo", [ModoAlta.SIMULACION, ModoAlta.REAL])
def test_f136_r2_mismo_numero_de_otro_anio_sigue_a_la_previa(modo):
    d = datos(sin_vincular(1), fecha="2026-10-03")
    sigrid = SigridFalso(
        encontrados=[AlbaranSigrid(ide=8800001, cod="AC24/900", fec=20241203)],
        previa=previa_ok(_peticion(d)),
        grabacion=previa_ok(_peticion(d), estado="creado"),
    )
    repo = RepoFalso()
    doc = repo.anadir(d)
    resultado = _servicio(repo, sigrid, modo).procesar(doc, AccionAlta.ALTA)
    esperado = EstadoAlta.SIMULADO if modo is ModoAlta.SIMULACION else EstadoAlta.REGISTRADO
    assert resultado.estado is esperado
    assert sigrid.operaciones()[:2] == ["buscar_albaranes", "alta_albaran"]


def test_f136_r3_mismo_numero_del_mismo_anio_sigue_en_ya_en_sigrid():
    sigrid = SigridFalso(encontrados=[
        AlbaranSigrid(ide=8800001, cod="AC24/900", fec=20241203),
        AlbaranSigrid(ide=8800002, cod="AC26/901", fec=20260115),
    ])
    repo = RepoFalso()
    doc = repo.anadir(datos(sin_vincular(1), fecha="2026-10-03"))
    resultado = _servicio(repo, sigrid).procesar(doc, AccionAlta.ALTA)
    assert resultado.estado is EstadoAlta.YA_EN_SIGRID
    guardado = repo.ultimo(doc)
    assert guardado.sigrid_con_ide == 8800002 and guardado.sigrid_cod == "AC26/901"
    assert [m.detalle for m in guardado.motivos] == ["AC26/901 (con.ide 8800002)"]
    assert sigrid.operaciones() == ["buscar_albaranes"]
