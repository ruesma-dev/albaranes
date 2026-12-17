# tests/test_f141_lineas_contrato.py
"""F-141 · R12–R20, R31, R32 · la ficha ofrece y valida las líneas del contrato
del documento (sv4).

Origen: el caso 12781 (Grúas Sánchez, CTSB26/0844). La ficha ofrecía las
líneas del código (de las copias de otros albaranes, fusionadas por partida y
descripción) y «Incorporar» las filtraba por las copias del propio documento:
0 creadas y HTTP 400. Ahora el contrato es único (sv3) y el documento lo tiene
por vínculo; la ficha ofrece y valida contra ``contrato_del_documento`` de
comun (R10). Esquema y datos en ``f141_bbdd``. Sin red ni BBDD real.
"""
from __future__ import annotations

import pytest
from f065_bbdd import DOC, DOC_AJENO, VAL_AJENO, ejecutar, filas, repositorio
from f141_bbdd import DOC_OTRA_OBRA, DOC_SIN, OFRECIDAS, construir_f141
from sqlalchemy import text
from sqlalchemy.orm import Session

AVISO_R19 = ("Las líneas {ids} no son del contrato de este albarán. Recarga la ficha y "
             "vuelve a elegirlas.")


@pytest.fixture
def motor():
    return construir_f141()


def _ofrecidas(motor, doc=DOC) -> list[int]:
    detalle = repositorio(motor).get_document_detail(doc)
    return [cl.id for cl in detalle.contrato_lines]


def _deshacer(motor) -> int:
    with Session(motor) as s:
        return s.execute(text("SELECT COUNT(*) FROM undo_log")).scalar_one()


def _servicio(motor):
    from application.services.review_service import ReviewService

    return ReviewService(repositorio(motor), "ana")


# ------------------------------------------------------------------ #
# R12, R13 · las líneas del contrato del documento, todas, en el orden de Sigrid
# ------------------------------------------------------------------ #
def test_f141_r12_r13_ofrece_las_del_contrato_del_documento_en_el_orden_de_sigrid(motor):
    assert _ofrecidas(motor) == OFRECIDAS


def test_f141_r12_no_fusiona_dos_lineas_iguales_salvo_el_ctrpro(motor):
    ofrecidas = _ofrecidas(motor)
    assert 501 in ofrecidas and 505 in ofrecidas


def test_f141_r12_no_ofrece_las_de_baja_ni_las_de_otro_contrato_del_mismo_codigo(motor):
    ofrecidas = _ofrecidas(motor)
    assert 504 not in ofrecidas and 511 not in ofrecidas


def test_f141_r12_el_documento_que_solo_tiene_vinculo_ve_las_mismas(motor):
    assert _ofrecidas(motor, DOC_AJENO) == OFRECIDAS


def test_f141_r12_las_lineas_traen_uds_pdte_y_nombre_de_partida(motor):
    detalle = repositorio(motor).get_document_detail(DOC)
    cl = next(c for c in detalle.contrato_lines if c.id == 502)
    assert (cl.uds, cl.pendiente_servir, cl.descripcion_partida, cl.linea, cl.sigrid_ide) == (
        20.0, 12.0, "CARPINTERIA METALICA", 1, 900502)


# ------------------------------------------------------------------ #
# R16, R17 · sin contrato del documento, o de otro proveedor u obra: nada
# ------------------------------------------------------------------ #
def test_f141_r16_sin_contrato_del_documento_no_ofrece_lineas(motor):
    assert _ofrecidas(motor, DOC_SIN) == []


def test_f141_r17_contrato_de_otra_obra_no_ofrece_lineas(motor):
    assert _ofrecidas(motor, DOC_OTRA_OBRA) == []


# ------------------------------------------------------------------ #
# R18 · incorporar las ofrecidas crea una fila por línea, casada con ella
# ------------------------------------------------------------------ #
def test_f141_r18_incorporar_en_un_albaran_que_comparte_el_contrato(motor):
    repo = repositorio(motor)
    creadas = repo.add_valuation_lines_from_contrato(
        document_id=DOC_AJENO, lineas=[(503, 2.0), (505, 1.0)])
    assert len(creadas) == 2
    casadas = [f["matched_contrato_line_id"] for f in filas(motor, VAL_AJENO)]
    assert casadas.count(503) == 1 and casadas.count(505) == 1


def test_f141_r18_la_api_responde_200(monkeypatch):
    motor = construir_f141(entre_hilos=True)
    respuesta = _cliente(monkeypatch, _servicio(motor)).post(
        f"/api/documents/{DOC_AJENO}/lines/from-contrato",
        json={"lineas": [{"contrato_line_id": 503, "cantidad": 2}]})
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["created"] == 1


# ------------------------------------------------------------------ #
# R19 · todo o nada: una línea que no es del contrato del documento, 400
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("ajena, motivo", [
    (511, "de otro contrato del mismo código"),
    (504, "de baja"),
    (999999, "inexistente"),
])
def test_f141_r19_una_linea_que_no_vale_rechaza_todas(motor, ajena, motivo):
    from domain.services.lineas_contrato import LineasContratoNoResueltas

    antes = filas(motor)
    deshacer = _deshacer(motor)
    with pytest.raises(LineasContratoNoResueltas) as exc:
        repositorio(motor).add_valuation_lines_from_contrato(
            document_id=DOC, lineas=[(503, 2.0), (ajena, 1.0)])
    assert exc.value.ids == [ajena], motivo
    assert filas(motor) == antes and _deshacer(motor) == deshacer


def test_f141_r19_sin_contrato_del_documento_rechaza_todas(motor):
    from domain.services.lineas_contrato import LineasContratoNoResueltas

    with pytest.raises(LineasContratoNoResueltas) as exc:
        repositorio(motor).add_valuation_lines_from_contrato(
            document_id=DOC_SIN, lineas=[(503, 2.0)])
    assert exc.value.ids == [503]


def test_f141_r19_la_api_responde_400_con_los_ids_sin_deshacer(monkeypatch):
    motor = construir_f141(entre_hilos=True)
    deshacer = _deshacer(motor)
    respuesta = _cliente(monkeypatch, _servicio(motor)).post(
        f"/api/documents/{DOC}/lines/from-contrato",
        json={"lineas": [{"contrato_line_id": 503, "cantidad": 2},
                         {"contrato_line_id": 511, "cantidad": 1}]})
    assert respuesta.status_code == 400, respuesta.text
    assert respuesta.json()["detail"] == AVISO_R19.format(ids="511")
    assert _deshacer(motor) == deshacer


# ------------------------------------------------------------------ #
# R20 · «Origen ✎» y el «+» validan igual que R19
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("ajena", [511, 504, 999999])
def test_f141_r20_origen_con_una_linea_que_no_vale_no_cambia_nada(motor, ajena):
    antes = filas(motor)
    ok = repositorio(motor).set_line_conciliacion(
        document_id=DOC, valuation_line_id=12, mode="contract_line",
        matched_contrato_line_id=ajena)
    assert ok is False and filas(motor) == antes


def test_f141_r20_origen_con_una_linea_ofrecida_reapunta(motor):
    ok = repositorio(motor).set_line_conciliacion(
        document_id=DOC_AJENO, valuation_line_id=21, mode="contract_line",
        matched_contrato_line_id=505)
    assert ok is True
    assert filas(motor, VAL_AJENO)[0]["matched_contrato_line_id"] == 505


@pytest.mark.parametrize("ajena", [511, 504])
def test_f141_r20_el_mas_de_una_blanca_con_una_linea_que_no_vale_no_cambia_nada(motor, ajena):
    antes = filas(motor)
    ok = repositorio(motor).add_conciliacion_for_merge_line(
        document_id=DOC, merge_line_id=703, mode="contract_line",
        matched_contrato_line_id=ajena)
    assert ok is False and filas(motor) == antes


# ------------------------------------------------------------------ #
# R31, R32 · un cambio de precio en Sigrid no toca las filas, y se avisa
# ------------------------------------------------------------------ #
def _precio_en_sigrid(motor, lid: int, precio: float) -> None:
    ejecutar(motor, "UPDATE albaran_contrato_lines_merge SET precio_unitario = :p "
             "WHERE id = :id", p=precio, id=lid)


def _concilia(motor, vid: int, doc=DOC):
    detalle = repositorio(motor).get_document_detail(doc)
    return next(d for d in detalle.display_lines if d.valuation_line_id == vid).concilia


def test_f141_r31_el_cambio_de_precio_no_toca_las_filas(motor):
    antes = filas(motor)
    _precio_en_sigrid(motor, 501, 120.0)
    repositorio(motor).get_document_detail(DOC)
    assert filas(motor) == antes


def test_f141_r32_avisa_cuando_el_precio_del_contrato_cambio(motor):
    ejecutar(motor, "UPDATE albaran_line_valuations SET precio_unitario_contrato_db = 115.0 "
             "WHERE id = 11")
    _precio_en_sigrid(motor, 501, 120.0)
    conc = _concilia(motor, 11)
    assert conc.precio_contrato_al_valorar == 115.0
    assert conc.contrato_cambiado is True
    assert conc.aviso_contrato_cambiado == (
        "El contrato ha cambiado desde la valoración: precio de contrato entonces "
        "115,00 €, ahora 120,00 €")


def test_f141_r32_sin_cambio_o_sin_precio_guardado_no_avisa(motor):
    ejecutar(motor, "UPDATE albaran_line_valuations SET precio_unitario_contrato_db = 115.0 "
             "WHERE id = 11")
    assert _concilia(motor, 11).contrato_cambiado is False
    assert _concilia(motor, 12).contrato_cambiado is False  # sin precio guardado
    assert _concilia(motor, 11).aviso_contrato_cambiado is None


# ------------------------------------------------------------------ #
# R8 · borrar un documento borra sus vínculos, no el contrato compartido
# ------------------------------------------------------------------ #
def test_f141_r8_borrar_un_documento_no_borra_el_contrato_compartido(motor):
    repositorio(motor).hard_delete_document(document_id=DOC_AJENO)
    with Session(motor) as s:
        vinculos = s.execute(text(
            "SELECT document_id FROM albaran_documento_contratos ORDER BY document_id"
        )).scalars().all()
        lineas = s.execute(text(
            "SELECT COUNT(*) FROM albaran_contrato_lines_merge WHERE contrato_id = 1"
        )).scalar_one()
    assert vinculos == [DOC] and lineas == 5
    assert _ofrecidas(motor) == OFRECIDAS


def _cliente(monkeypatch, servicio):
    from config.settings import Settings
    from fastapi.testclient import TestClient
    from interface_adapters.web import app as modulo_app

    monkeypatch.setattr(modulo_app, "SessionFactory", lambda **_: object())
    monkeypatch.setattr(modulo_app, "AlbaranReviewRepository", lambda *_: object())
    monkeypatch.setattr(modulo_app, "WorkflowRunsPurger", lambda *_: object())
    monkeypatch.setattr(modulo_app, "ReviewService", lambda *_: servicio)
    ajustes = Settings.model_construct(pg_password="x", pg_admin_password="x")
    return TestClient(modulo_app.build_app(ajustes), follow_redirects=False)



# ------------------------------------------------------------------ #
# T8 · dominio: cada motivo de rechazo de R19 y la etiqueta de R14
# ------------------------------------------------------------------ #
def test_f141_r19_rechaza_cada_motivo_y_acepta_las_del_contrato():
    from domain.services.lineas_contrato import Pedida, lineas_rechazadas

    pedidas = {
        30: Pedida(contrato_id=1),
        10: Pedida(contrato_id=2),                          # de otro contrato
        20: Pedida(contrato_id=1, baja_en_sigrid_utc="t"),  # de baja
        40: None,                                           # inexistente
    }
    assert lineas_rechazadas(pedidas, 1) == [10, 20, 40]
    assert lineas_rechazadas({30: Pedida(contrato_id=1)}, 1) == []


def test_f141_r19_sin_contrato_del_documento_rechaza_todas_en_dominio():
    from domain.services.lineas_contrato import Pedida, lineas_rechazadas

    assert lineas_rechazadas({7: Pedida(contrato_id=1), 3: None}, None) == [3, 7]


def test_f141_r19_la_excepcion_no_es_un_valueerror_y_lleva_el_aviso():
    from domain.services.lineas_contrato import LineasContratoNoResueltas

    exc = LineasContratoNoResueltas([12, 4])
    assert not isinstance(exc, ValueError)
    assert exc.ids == [4, 12]
    assert exc.aviso == AVISO_R19.format(ids="4, 12")


class _Linea:
    def __init__(self, **campos):
        base = dict(codigo_partida="99.01.64", descripcion="Material", precio_unitario=115.0,
                    unidad_medida="UD", uds=20.0, pendiente_servir=12.5,
                    descripcion_partida="CARPINTERIA")
        base.update(campos)
        self.__dict__.update(base)


def _completa(cod):
    return {"99.01.64": "CD.99.01.64"}.get(cod, cod)


def test_f141_r14_etiqueta_completa():
    from domain.services.lineas_contrato import etiqueta_linea_contrato

    assert etiqueta_linea_contrato(_Linea(), _completa) == (
        "CD.99.01.64 · Material · 115.00 €/UD · Uds. 20 · Pdte. 12,5 · CARPINTERIA")


@pytest.mark.parametrize("campos, esperada", [
    ({"codigo_partida": None}, "— · Material · 115.00 €/UD · Uds. 20 · Pdte. 12,5 · CARPINTERIA"),
    ({"precio_unitario": None}, "CD.99.01.64 · Material · — · Uds. 20 · Pdte. 12,5 · CARPINTERIA"),
    ({"unidad_medida": None}, "CD.99.01.64 · Material · 115.00 € · Uds. 20 · Pdte. 12,5 · CARPINTERIA"),
    ({"uds": 0}, "CD.99.01.64 · Material · 115.00 €/UD · CARPINTERIA"),
    ({"uds": None}, "CD.99.01.64 · Material · 115.00 €/UD · CARPINTERIA"),
    ({"pendiente_servir": None}, "CD.99.01.64 · Material · 115.00 €/UD · Uds. 20 · CARPINTERIA"),
    ({"descripcion": " ", "descripcion_partida": None}, "CD.99.01.64 · 115.00 €/UD · Uds. 20 · Pdte. 12,5"),
])
def test_f141_r14_lo_que_falta_no_se_pinta_salvo_partida_y_precio(campos, esperada):
    from domain.services.lineas_contrato import etiqueta_linea_contrato

    assert etiqueta_linea_contrato(_Linea(**campos), _completa) == esperada
