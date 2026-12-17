# tests/test_f143_aprobar.py
"""F-143 · sv4: aprobar no se para por una fila incompleta.

- Caracterización (T1): lo que hace HOY sv4 con el 60720 (rechaza con
  «Líneas sin cantidad o importe: 3»).
- R4–R7: se aprueba si queda alguna fila visible completa; con todas
  incompletas, no; las demás guardas, igual; regresión del 60720.
- R12: el mensaje de «Aprobar» del listado. R18–R20: lo que no cambia.

Repositorio real sobre SQLite (``f065_bbdd``: el albarán de METALFIRE con sus
filas 11, 12 y 13) y portal con un servicio falso. Sin red ni BBDD real.
"""
from __future__ import annotations

from datetime import UTC, datetime

import pytest
from domain.models.review_models import MergeDocumentUpdatePayload
from f053_sv4_bbdd import foto
from f065_bbdd import CABECERA, DOC, construir, documento, ejecutar, linea, repositorio
from sqlalchemy.orm import Session


def _motor_60720():
    """El 60720 con datos sintéticos: valoración ``ok`` con tres filas
    visibles; la tercera, sintética del incremento por descarga, con Q y sin
    importe (``modifier_identified_no_tariff``). La blanca 703 se queda sin
    fila (no se pinta ni numera)."""
    motor = construir()
    ejecutar(motor, "DELETE FROM albaran_line_valuations WHERE id = 13")
    with Session(motor) as s:
        linea(s, id=14, merge_line_id=None, parent_merge_line_id=702,
              line_kind="synthetic_modifier", matched_contrato_line_id=502,
              cantidad_albaran=10.0, cantidad_convertida=10.0, importe_calculado=None,
              precio_unitario_final=None, codigo_partida_final="01.02",
              descripcion_linea="INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA",
              review_reasons_json='["inherited_from_base_line", '
                                  '"modifier_identified_no_tariff"]')
        s.commit()
    return motor


# =================================================================== #
# R7 · regresión del 60720 (antes de F-143, T1: «Líneas sin cantidad o
# importe: 3» y no se aprobaba)
# =================================================================== #
class _Orquestador:
    def __init__(self):
        self.aprobados: list[dict] = []

    def notify_document_approved(self, **kwargs):
        self.aprobados.append(kwargs)
        return True


def _servicio(motor, monkeypatch=None):
    from application.services.review_service import ReviewService
    from domain.models.alta_sigrid_models import ConfigAltaSigrid

    repo = repositorio(motor)
    if monkeypatch is not None:
        monkeypatch.setattr(repo, "get_document_detail", lambda document_id: _detalle(motor))
    orquestador = _Orquestador()
    servicio = ReviewService(
        repo, "revisor", orquestador, ConfigAltaSigrid(desde=datetime(2026, 10, 1, tzinfo=UTC)),
    )
    return servicio, orquestador


def _detalle(motor):
    from domain.models.review_models import DocumentDetailPayload

    return DocumentDetailPayload(
        id=DOC, source_filename="x.pdf", provider_origin="merge", model_name="—",
        created_at_utc="2026-10-08T08:00:00+00:00",
        approved=bool(documento(motor)["approved"]),
    )


def test_f143_r7_60720_aprobar_del_listado_aprueba_y_pide_el_alta():
    motor = _motor_60720()
    servicio, orquestador = _servicio(motor)

    resultado = servicio.approve_document(document_id=DOC, approved_by="ana")

    assert resultado.paso_a_aprobado is True
    assert resultado.alta_pedida is True
    assert [a["document_id"] for a in orquestador.aprobados] == [DOC]
    assert documento(motor)["approved"] in (1, True)


def test_f143_r7_60720_guardar_y_aprobar_aprueba_y_pide_el_alta(monkeypatch):
    motor = _motor_60720()
    servicio, orquestador = _servicio(motor, monkeypatch)

    resultado = servicio.guardar(
        document_id=DOC,
        payload=MergeDocumentUpdatePayload(approved=True, approved_by="ana", **CABECERA),
        refetch_client=None,
    )

    assert resultado.aprobacion.paso_a_aprobado is True
    assert resultado.aprobacion.alta_pedida is True
    assert [a["document_id"] for a in orquestador.aprobados] == [DOC]
    assert documento(motor)["approved"] in (1, True)


# =================================================================== #
# R4 · con alguna fila completa, una incompleta no para el aprobar
# =================================================================== #
@pytest.mark.parametrize("sql", [
    "UPDATE albaran_line_valuations SET importe_calculado = NULL WHERE id = 12",
    ("UPDATE albaran_line_valuations SET cantidad_albaran = NULL, "
     "cantidad_convertida = NULL WHERE id = 11"),
    ("UPDATE albaran_line_valuations SET cantidad_albaran = NULL, cantidad_convertida = NULL, "
     "importe_calculado = NULL WHERE id IN (11, 12)"),
])
def test_f143_r4_aprobar_del_listado_con_una_completa_aprueba(sql):
    motor = construir()
    ejecutar(motor, sql)

    assert repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")
    assert documento(motor)["approved"] in (1, True)


def test_f143_r4_guardar_y_aprobar_con_una_completa_aprueba(monkeypatch):
    motor = construir()
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = NULL WHERE id = 12")
    repo = repositorio(motor)
    monkeypatch.setattr(repo, "get_document_detail", lambda document_id: "detalle")

    _, paso = repo.update_document_y_transicion(
        document_id=DOC, payload=MergeDocumentUpdatePayload(approved=True, **{**CABECERA, "numero_albaran": "Z"}))

    assert paso is True
    assert documento(motor)["approved"] in (1, True)
    assert documento(motor)["numero_albaran"] == "Z"


# =================================================================== #
# R5 · todas las filas visibles incompletas: no se aprueba
# =================================================================== #
def _todas_incompletas(motor):
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = NULL "
             "WHERE id IN (11, 12)")
    ejecutar(motor, "UPDATE albaran_line_valuations SET cantidad_albaran = NULL, "
             "cantidad_convertida = NULL WHERE id = 13")


AVISO_R5 = ("Ninguna línea tiene cantidad e importe: no hay nada que llevar a Sigrid "
            "(líneas 1, 2, 3)")


def test_f143_r5_aprobar_del_listado_con_todas_incompletas_no_aprueba():
    from domain.models.review_models import LineasIncompletasError

    motor = construir()
    _todas_incompletas(motor)
    antes = foto(motor)

    with pytest.raises(LineasIncompletasError) as error:
        repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")

    assert error.value.posiciones == [1, 2, 3]
    assert error.value.aviso == AVISO_R5 == str(error.value)
    assert foto(motor) == antes


def test_f143_r5_guardar_y_aprobar_con_todas_incompletas_no_escribe(monkeypatch):
    from domain.models.review_models import LineasIncompletasError

    motor = construir()
    _todas_incompletas(motor)
    repo = repositorio(motor)
    monkeypatch.setattr(repo, "get_document_detail", lambda document_id: "detalle")

    with pytest.raises(LineasIncompletasError) as error:
        repo.update_document_y_transicion(
            document_id=DOC, payload=MergeDocumentUpdatePayload(approved=True, **{**CABECERA, "numero_albaran": "Z"}))

    assert error.value.aviso == AVISO_R5
    assert documento(motor)["approved"] in (0, False)
    assert documento(motor)["numero_albaran"] != "Z"


def test_f143_r5_una_sola_fila_incompleta_lo_dice_en_singular():
    from domain.models.review_models import LineasIncompletasError

    assert LineasIncompletasError(DOC, [1]).aviso == (
        "Ninguna línea tiene cantidad e importe: no hay nada que llevar a Sigrid (línea 1)")


def test_f143_r5_sin_filas_visibles_no_es_r5():
    """Sin ninguna fila visible no hay «todas incompletas» (hay al menos una
    en R5): esta guarda no lanza por posiciones."""
    motor = construir()
    ejecutar(motor, "DELETE FROM albaran_line_valuations WHERE valuation_id = 'f065-val-1'")

    assert repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")


def test_f143_r5_el_portal_lo_dice_en_el_listado_y_en_la_ficha(monkeypatch):
    from domain.models.review_models import LineasIncompletasError
    from test_f065_f1_cabecera import _cliente

    class _Servicio:
        def initialize(self):
            return True

        def approve_document(self, **_):
            raise LineasIncompletasError(DOC, [1, 2, 3])

        def guardar(self, **_):
            raise LineasIncompletasError(DOC, [1, 2, 3])

    cliente = _cliente(monkeypatch, _Servicio())
    lista = cliente.post(f"/documents/{DOC}/approve", data={"redirect_query": "approved=pending"})
    put = cliente.put(f"/api/documents/{DOC}", json={"approved": True})

    assert lista.status_code == 303
    assert "Ninguna+l%C3%ADnea+tiene+cantidad+e+importe" in lista.headers["location"]
    assert put.status_code == 409
    assert put.json()["detail"] == AVISO_R5


# =================================================================== #
# R6 · las demás guardas no cambian
# =================================================================== #
def test_f143_r6_la_incompleta_no_cuenta_como_sin_descripcion_ni_no_cuadra():
    from domain.models.review_models import LineasIncompletasError

    motor = construir()
    # 12 sin importe (incompleta, sin descripción y sin vincular: no cuenta);
    # 13 sin vincular sin descripción y con importe: sí bloquea (F-078 R17).
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = NULL, "
             "matched_contrato_line_id = NULL, derived_contrato_line_id = 601 WHERE id = 12")
    ejecutar(motor, "UPDATE albaran_line_valuations SET descripcion_linea = NULL WHERE id = 13")

    with pytest.raises(LineasIncompletasError) as error:
        repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")

    assert error.value.posiciones == []
    assert error.value.sin_descripcion == [3]
    assert error.value.no_cuadran == []
    assert error.value.aviso == "Líneas sin descripción: 3"


def test_f143_r6_no_cuadra_sigue_bloqueando_junto_a_una_incompleta():
    from domain.models.review_models import LineasIncompletasError

    motor = construir()
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = NULL WHERE id = 12")
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = 999.0 WHERE id = 11")

    with pytest.raises(LineasIncompletasError) as error:
        repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")

    assert error.value.posiciones == []
    assert error.value.no_cuadran == [1]


def test_f143_r6_las_huerfanas_siguen_bloqueando():
    from domain.models.review_models import LineasIncompletasError

    motor = construir()
    with Session(motor) as s:
        linea(s, id=29, merge_line_id=None, line_kind="manual", importe_calculado=None)
        s.commit()

    with pytest.raises(LineasIncompletasError) as error:
        repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")

    assert error.value.posiciones == []
    assert error.value.huerfanas == 1


def test_f143_r6_sin_valorar_sigue_bloqueando():
    from domain.models.alta_sigrid_models import AlbaranSinValorarError

    motor = construir(status="partial")
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = NULL WHERE id = 12")

    with pytest.raises(AlbaranSinValorarError):
        repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")
