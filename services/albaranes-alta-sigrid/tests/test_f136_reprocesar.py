# tests/test_f136_reprocesar.py
"""F-136 · R4 · un alta en ``ya_en_sigrid`` se PROCESA de nuevo ante un mensaje
de alta de ``q-feedback`` (antes R7 de F-053 la ignoraba).

Así, tras desplegar, Administración relanza los falsos duplicados con
Desaprobar y Aprobar (sv4 publica ``q-feedback`` en el paso a aprobado y
``ya_en_sigrid`` no bloquea el desaprobar). El resto de reglas de
``reclamacion.py`` y ``ESTADOS_ALTA_REPETIBLES`` de comun no cambian.

Dobles en memoria: sin red ni BBDD. CIF inventados.
"""
from __future__ import annotations

from datetime import timedelta

import pytest
from ruesma_comun.alta_sigrid import ESTADOS_ALTA_REPETIBLES

from application.alta_sigrid_service import AltaSigridService
from domain.models.alta_models import (
    AccionAlta,
    AlbaranSigrid,
    AltaActual,
    Decision,
    EstadoAlta,
    EstadoDocumento,
    ModoAlta,
    Motivo,
    PeticionAlbaran,
)
from domain.services.reclamacion import decidir
from domain.services.validador_alta import validar_y_construir
from tests.f053_datos import CONFIG, HOY, USU, datos, sin_vincular
from tests.f053_fakes import (
    AHORA,
    APROBADO,
    DESDE,
    ESPERA,
    PdfFalso,
    RepoFalso,
    SigridFalso,
    previa_ok,
)

DOC_OK = EstadoDocumento(activo=True, aprobado=True, approved_at_utc=APROBADO, approved_by="ana")

#: Un ``ya_en_sigrid`` guardado antes de F-136: casó con un albarán de 2024.
YA_EN_SIGRID = AltaActual(
    estado=EstadoAlta.YA_EN_SIGRID, modo="simulacion", sigrid_con_ide=8800001,
    sigrid_cod="AC24/900", motivos=(Motivo("alta_a_mano", "AC24/900 (con.ide 8800001)"),),
    intentos=1, ultimo_intento_at_utc=AHORA - timedelta(days=3),
)


def _decidir(alta, accion=AccionAlta.ALTA, documento=DOC_OK, desde=DESDE):
    return decidir(documento, alta, accion=accion, ahora=AHORA, desde=desde, espera=ESPERA)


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


# ------------------------------------------------------------------ #
# decidir
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("minutos", [0, 5, 600, None])
def test_f136_r4_decidir_ya_en_sigrid_se_procesa(minutos):
    ultimo = None if minutos is None else AHORA - timedelta(minutes=minutos)
    alta = AltaActual(estado=EstadoAlta.YA_EN_SIGRID, ultimo_intento_at_utc=ultimo)
    reclamacion = _decidir(alta)
    assert reclamacion.decision is Decision.PROCESAR
    assert reclamacion.alta is alta and reclamacion.approved_by == "ana"


def test_f136_r4_ya_en_sigrid_sigue_sin_ser_repetible_en_comun():
    """sv4 no cambia: no ofrece «Solicitar alta» para ``ya_en_sigrid`` (R5)."""
    assert "ya_en_sigrid" not in ESTADOS_ALTA_REPETIBLES


def test_f136_r4_ya_en_sigrid_respeta_r6():
    """Documento no aprobado, en la papelera o DESDE vacía: se sigue ignorando."""
    assert _decidir(YA_EN_SIGRID, desde=None).decision is Decision.IGNORAR
    no_aprobado = EstadoDocumento(activo=True, aprobado=False, approved_at_utc=None,
                                  approved_by=None)
    assert _decidir(YA_EN_SIGRID, documento=no_aprobado).decision is Decision.IGNORAR


def test_f136_r4_ya_en_sigrid_no_verifica_anulacion():
    reclamacion = _decidir(YA_EN_SIGRID, accion=AccionAlta.VERIFICAR_ANULACION)
    assert reclamacion.decision is Decision.IGNORAR


# ------------------------------------------------------------------ #
# de punta a punta en el servicio
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("modo", [ModoAlta.SIMULACION, ModoAlta.REAL])
def test_f136_r4_ya_en_sigrid_de_otro_anio_se_reprocesa_hasta_la_previa(modo):
    d = datos(sin_vincular(1), fecha="2026-10-03")
    sigrid = SigridFalso(
        encontrados=[AlbaranSigrid(ide=8800001, cod="AC24/900", fec=20241203)],
        previa=previa_ok(_peticion(d)),
        grabacion=previa_ok(_peticion(d), estado="creado"),
    )
    repo = RepoFalso()
    doc = repo.anadir(d, alta=YA_EN_SIGRID)
    resultado = _servicio(repo, sigrid, modo).procesar(doc, AccionAlta.ALTA)

    reclamada = repo.tras_reclamar[doc]
    assert reclamada.estado is EstadoAlta.EN_CURSO
    assert reclamada.intentos == 2 and reclamada.ultimo_intento_at_utc == AHORA
    assert reclamada.modo == modo.value
    esperado = EstadoAlta.SIMULADO if modo is ModoAlta.SIMULACION else EstadoAlta.REGISTRADO
    assert resultado.estado is esperado
    final = repo.altas[doc]
    assert final.estado is esperado and final.intentos == 2
    # La fila se reutiliza: el «alta a mano» de 2024 ya no queda en ella.
    assert final.sigrid_cod == "AC26/16001"
    assert all(m.codigo != "alta_a_mano" for m in final.motivos)
    assert sigrid.operaciones()[:2] == ["buscar_albaranes", "alta_albaran"]
    assert sigrid.fechas_buscadas == [20261003]


def test_f136_r4_ya_en_sigrid_del_mismo_anio_vuelve_a_ya_en_sigrid():
    sigrid = SigridFalso(encontrados=[AlbaranSigrid(ide=8800003, cod="AC26/77", fec=20260901)])
    repo = RepoFalso()
    doc = repo.anadir(datos(sin_vincular(1), fecha="2026-10-03"), alta=YA_EN_SIGRID)
    resultado = _servicio(repo, sigrid).procesar(doc, AccionAlta.ALTA)
    assert resultado.estado is EstadoAlta.YA_EN_SIGRID
    final = repo.altas[doc]
    assert final.sigrid_con_ide == 8800003 and final.sigrid_cod == "AC26/77"
    assert final.intentos == 2
    assert [e for _d, e in repo.reclamaciones] == [Decision.PROCESAR]
    assert [r.estado for _d, r in repo.guardados] == [EstadoAlta.EN_CURSO,
                                                     EstadoAlta.YA_EN_SIGRID]
    assert sigrid.operaciones() == ["buscar_albaranes"]
