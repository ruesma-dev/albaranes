# tests/test_f143_aviso.py
"""F-143 · sv4: el aviso de las filas que no irán a Sigrid, que no se pierda.

- R8: la ficha enseña, aprobado o no, «Líneas sin cantidad o importe: 3. No
  irán a Sigrid.» encima de «Líneas a Sigrid», y cada fila incompleta lleva
  la marca «No va a Sigrid» con lo que le falta en el ``title``.
- R9: el detalle (``GET /api/documents/{id}``) lleva ``posiciones_sin_sigrid``
  y ``aviso_sin_sigrid``.
- R20: el total valorado y la suma de filas no cambian.

Modelo y plantilla reales (``documento_detalle``, ``render_detalle``) y portal
con un servicio falso. Sin red ni BBDD.
"""
from __future__ import annotations

import pytest
from domain.models.review_models import (
    ConciliacionDisplay,
    DisplayLine,
    LineValuationPayload,
    aviso_sin_sigrid,
    posiciones_sin_sigrid,
)


def _valoracion(vid, *, merge=None, q=1.0, convertida=None, importe=10.0, **extra):
    return LineValuationPayload(
        valuation_line_id=vid, merge_line_id=merge, cantidad_albaran=q,
        cantidad_convertida=convertida, importe_calculado=importe, **extra,
    )


def _fila(vid, *, merge=None, kind="from_albaran", concilia=True):
    return DisplayLine(
        line_kind=kind, merge_line_id=merge, valuation_line_id=vid, is_valued=True,
        concilia=ConciliacionDisplay(kind="assigned") if concilia else None,
    )


def _caso_60720(documento_detalle, **extra):
    """Tres filas visibles; la 3.ª (sintética) sin importe. La blanca 703 sin
    conciliación no se pinta ni numera."""
    lineas = [
        _valoracion(11, merge=701, q=8.0, importe=920.0),
        _valoracion(12, merge=702, q=10.0, importe=1150.0),
        _valoracion(14, q=10.0, importe=None),
    ]
    filas = [
        _fila(11, merge=701), _fila(12, merge=702),
        _fila(14, kind="synthetic_modifier"),
        _fila(None, merge=703, concilia=False),
    ]
    documento = documento_detalle(lineas_valoracion=lineas, display=filas)
    return documento.model_copy(update=extra) if extra else documento


# =================================================================== #
# R8 · el texto y las posiciones (dominio)
# =================================================================== #
@pytest.mark.parametrize(("posiciones", "aviso"), [
    ([3], "Líneas sin cantidad o importe: 3. No irán a Sigrid."),
    ([1, 4], "Líneas sin cantidad o importe: 1, 4. No irán a Sigrid."),
    ([], None),
])
def test_f143_r8_aviso_sin_sigrid(posiciones, aviso):
    assert aviso_sin_sigrid(posiciones) == aviso


def test_f143_r8_posiciones_con_la_numeracion_de_la_tabla():
    """Las filas sin conciliación no numeran; la incompleta sin
    ``valuation_line_id`` no puede existir."""
    faltas = {14: "sin importe", 30: "sin cantidad"}
    filas = [_fila(11), _fila(None, concilia=False), _fila(14), _fila(12), _fila(30)]
    assert posiciones_sin_sigrid(filas, faltas) == [2, 4]


def test_f143_r8_r9_el_detalle_lo_calcula(documento_detalle):
    documento = _caso_60720(documento_detalle)

    assert documento.posiciones_sin_sigrid == [3]
    assert documento.aviso_sin_sigrid == "Líneas sin cantidad o importe: 3. No irán a Sigrid."
    assert documento.falta_sin_sigrid(14) == "sin importe"
    assert documento.falta_sin_sigrid(11) is None
    assert documento.falta_sin_sigrid(None) is None


@pytest.mark.parametrize(("q", "convertida", "importe", "falta"), [
    (None, None, 5.0, "sin cantidad"),
    (None, None, None, "sin cantidad ni importe"),
    (None, 2.0, None, "sin importe"),
    (3.0, None, 0.0, None),     # R18: el importe 0 no es incompleto
])
def test_f143_r8_lo_que_falta_a_cada_fila(documento_detalle, q, convertida, importe, falta):
    documento = documento_detalle(
        lineas_valoracion=[_valoracion(11, merge=701, q=q, convertida=convertida,
                                       importe=importe)],
        display=[_fila(11, merge=701)],
    )
    assert documento.falta_sin_sigrid(11) == falta
    assert documento.posiciones_sin_sigrid == ([] if falta is None else [1])


def test_f143_r8_sin_valoracion_no_hay_aviso(documento_detalle):
    documento = documento_detalle()
    assert documento.posiciones_sin_sigrid == []
    assert documento.aviso_sin_sigrid is None


# =================================================================== #
# R9 · el detalle de la API
# =================================================================== #
def test_f143_r9_el_detalle_de_la_api_lleva_los_dos_campos(monkeypatch, documento_detalle):
    from test_f065_f1_cabecera import _cliente

    documento = _caso_60720(documento_detalle)

    class _Servicio:
        def initialize(self):
            return True

        def get_document(self, document_id, view_mode=None):
            return documento

    cuerpo = _cliente(monkeypatch, _Servicio()).get(f"/api/documents/{documento.id}").json()

    assert cuerpo["posiciones_sin_sigrid"] == [3]
    assert cuerpo["aviso_sin_sigrid"] == "Líneas sin cantidad o importe: 3. No irán a Sigrid."


def test_f143_r9_sin_incompletas_lista_vacia_y_null(documento_detalle):
    documento = documento_detalle(
        lineas_valoracion=[_valoracion(11, merge=701)], display=[_fila(11, merge=701)],
    )
    cuerpo = documento.model_dump(mode="json")
    assert cuerpo["posiciones_sin_sigrid"] == []
    assert cuerpo["aviso_sin_sigrid"] is None


# =================================================================== #
# R20 · el total valorado y la suma de filas no cambian
# =================================================================== #
def test_f143_r20_suma_filas_y_total_valorado_no_cambian():
    from f065_bbdd import DOC, construir, ejecutar, repositorio, total

    motor = construir()
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = NULL WHERE id = 13")

    detalle = repositorio(motor).get_document_detail(DOC)

    # La suma de las filas con importe (920 + 1150), como antes de F-143; el
    # total de la valoración lo escribe sv6 y F-143 no lo toca.
    assert detalle.suma_filas == 2070.0
    assert total(motor) == 2120.0
    assert detalle.posiciones_sin_sigrid == [3]
