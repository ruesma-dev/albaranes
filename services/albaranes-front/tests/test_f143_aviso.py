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
# R8 · la ficha (plantilla)
# =================================================================== #
@pytest.mark.parametrize("aprobado", [False, True])
def test_f143_r8_la_ficha_ensena_el_aviso_y_la_marca(documento_detalle, render_detalle, aprobado):
    documento = _caso_60720(documento_detalle, approved=aprobado)

    html = render_detalle(documento)

    assert 'class="aviso-sin-sigrid"' in html
    assert "Líneas sin cantidad o importe: 3. No irán a Sigrid." in html
    assert html.index("aviso-sin-sigrid") < html.index("Líneas a Sigrid")
    assert html.count('class="marca-sin-sigrid"') == 1
    assert 'title="No va a Sigrid: sin importe"' in html
    assert html.count("fila-sin-sigrid") == 1


def test_f143_r8_la_marca_va_en_la_fila_incompleta(documento_detalle, render_detalle):
    import re

    html = render_detalle(_caso_60720(documento_detalle))

    filas = re.findall(r'<tr class="conciliacion-row[^"]*"[^>]*>', html)
    marcadas = [f for f in filas if "fila-sin-sigrid" in f]
    assert len(marcadas) == 1
    assert 'data-for-valuation-line-id="14"' in marcadas[0]


def test_f143_r8_el_boton_de_aprobar_lleva_el_aviso(documento_detalle, render_detalle):
    html = render_detalle(_caso_60720(documento_detalle))
    assert 'data-aviso-sin-sigrid="Líneas sin cantidad o importe: 3. No irán a Sigrid."' in html


def test_f143_r19_sin_filas_incompletas_la_ficha_no_cambia(documento_detalle, render_detalle):
    documento = documento_detalle(
        lineas_valoracion=[_valoracion(11, merge=701)], display=[_fila(11, merge=701)],
    )
    html = render_detalle(documento)
    assert 'class="aviso-sin-sigrid"' not in html
    assert "marca-sin-sigrid" not in html
    assert "fila-sin-sigrid" not in html
    assert 'data-aviso-sin-sigrid=""' in html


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


# =================================================================== #
# R11 · el listado: marca, title y confirmación de «Aprobar»
# =================================================================== #
def _items(motor):
    from domain.models.review_models import DocumentListFilters
    from f065_bbdd import repositorio

    resultado = repositorio(motor).list_documents(DocumentListFilters(approved="all"))
    return {item.id: item for item in resultado.items}


def _motor_60720():
    from test_f143_aprobar import _motor_60720 as motor

    return motor()


def test_f143_r11_el_listado_trae_las_posiciones_de_la_ficha():
    from f065_bbdd import DOC, DOC_AJENO

    items = _items(_motor_60720())

    assert items[DOC].lineas_sin_sigrid == [3]
    assert items[DOC].aviso_sin_sigrid == "Líneas sin cantidad o importe: 3. No irán a Sigrid."
    assert items[DOC].confirmar_aprobar == (
        "Líneas sin cantidad o importe: 3. No irán a Sigrid. ¿Aprobar igualmente?")
    assert items[DOC_AJENO].lineas_sin_sigrid == []
    assert items[DOC_AJENO].aviso_sin_sigrid is None
    assert items[DOC_AJENO].confirmar_aprobar is None


def test_f143_r11_si_falla_el_orden_el_listado_sale_sin_marca_y_lo_registra(monkeypatch, caplog):
    """Si no se puede leer el orden de las blancas, el listado sale igual,
    sin marca «sin Sigrid» en ningún documento, y deja la traza del error
    en el log (``exc_info``) para poder diagnosticarlo."""
    import logging

    from f065_bbdd import DOC
    from infrastructure.database import review_repository
    from sqlalchemy import text

    monkeypatch.setattr(review_repository, "_SQL_BLANCAS_EN_ORDEN_DOCS", text(
        "SELECT document_id, id FROM tabla_que_no_existe WHERE document_id IN :ids"))
    with caplog.at_level(logging.WARNING, logger=review_repository.logger.name):
        items = _items(_motor_60720())

    assert all(item.lineas_sin_sigrid == [] for item in items.values())
    assert items[DOC].confirmar_aprobar is None
    (registro,) = [r for r in caplog.records if "sin marca «sin Sigrid»" in r.getMessage()]
    assert registro.levelno == logging.WARNING
    assert registro.exc_info is not None and registro.exc_info[0] is not None


def test_f143_r11_las_huerfanas_no_cuentan_ni_numeran():
    """Mismo orden y numeración que la ficha (``orden_filas_ficha``): la
    sintética va tras su blanca y la fila sin línea no se pinta."""
    from f065_bbdd import DOC, construir, ejecutar, linea
    from sqlalchemy.orm import Session

    motor = construir()
    ejecutar(motor, "UPDATE albaran_line_valuations SET importe_calculado = NULL WHERE id = 11")
    with Session(motor) as s:
        linea(s, id=29, merge_line_id=None, line_kind="manual", importe_calculado=None)
        linea(s, id=15, merge_line_id=None, parent_merge_line_id=701,
              line_kind="synthetic_modifier", matched_contrato_line_id=501,
              importe_calculado=None)
        s.commit()

    # 11 (1.ª, sin importe), su sintética 15 (2.ª, sin importe), 12, 13.
    assert _items(motor)[DOC].lineas_sin_sigrid == [1, 2]


def _listado_html(monkeypatch, item):
    from config.settings import Settings
    from domain.models.review_models import PaginatedDocuments
    from fastapi.testclient import TestClient
    from interface_adapters.web import app as modulo_app

    class _Servicio:
        def initialize(self):
            return True

        def list_documents(self, filters):
            return PaginatedDocuments(items=[item], total=1, page=1, page_size=25,
                                      total_pages=1, approved_count=0, pending_count=1,
                                      review_required_count=0)

    monkeypatch.setattr(modulo_app, "SessionFactory", lambda **_: object())
    monkeypatch.setattr(modulo_app, "AlbaranReviewRepository", lambda *_: object())
    monkeypatch.setattr(modulo_app, "WorkflowRunsPurger", lambda *_: object())
    monkeypatch.setattr(modulo_app, "ReviewService", lambda *_: _Servicio())
    ajustes = Settings.model_construct(pg_password="x", pg_admin_password="x")
    return TestClient(modulo_app.build_app(ajustes)).get("/documents?approved=all").text


def _item(**campos):
    from domain.models.review_models import DocumentListItem

    base = {"id": "f143-doc", "source_filename": "a.pdf", "provider_origin": "merge",
            "created_at_utc": "2026-12-15T08:00:00+00:00", "valorado": True}
    base.update(campos)
    return DocumentListItem(**base)


@pytest.mark.parametrize("aprobado", [False, True])
def test_f143_r11_la_marca_sale_aprobado_o_no(monkeypatch, aprobado):
    html = _listado_html(monkeypatch, _item(approved=aprobado, lineas_sin_sigrid=[1, 3]))

    assert ('<span class="marca-sin-sigrid" title="Líneas sin cantidad o importe: 1, 3. '
            'No irán a Sigrid.">⚠ 2 sin Sigrid</span>') in html


def test_f143_r11_aprobar_pide_confirmacion(monkeypatch):
    import re

    html = _listado_html(monkeypatch, _item(lineas_sin_sigrid=[3]))

    formulario = re.search(r'<form method="post" action="/documents/f143-doc/approve"[^>]*>',
                           html).group(0)
    assert ('data-confirmar="Líneas sin cantidad o importe: 3. No irán a Sigrid. '
            '¿Aprobar igualmente?"') in formulario
    assert 'onsubmit="return confirm(this.dataset.confirmar);"' in formulario


def test_f143_r19_sin_incompletas_el_listado_no_cambia(monkeypatch):
    import re

    html = _listado_html(monkeypatch, _item())

    assert "marca-sin-sigrid" not in html
    formulario = re.search(r'<form method="post" action="/documents/f143-doc/approve"[^>]*>',
                           html).group(0)
    assert formulario == '<form method="post" action="/documents/f143-doc/approve">'


# =================================================================== #
# R12 · el mensaje al aprobar desde el listado
# =================================================================== #
def test_f143_r12_el_repositorio_da_las_posiciones_de_un_documento():
    from f065_bbdd import DOC, repositorio

    motor = _motor_60720()
    assert repositorio(motor).posiciones_sin_sigrid(document_id=DOC) == [3]


def test_f143_r12_aprobar_del_listado_trae_las_posiciones():
    from f065_bbdd import DOC
    from test_f143_aprobar import _servicio

    servicio, _ = _servicio(_motor_60720())

    resultado = servicio.approve_document(document_id=DOC, approved_by="ana")

    assert resultado.lineas_sin_sigrid == (3,)


@pytest.mark.parametrize(("lineas", "alta_pedida", "texto"), [
    ((3,), True, "Documento aprobado. Líneas sin cantidad o importe: 3. No irán a Sigrid."),
    ((), True, "Documento aprobado"),
    ((), False, ("Documento aprobado, pero el alta en Sigrid no se pudo pedir: pulsa "
                 "«Solicitar alta en Sigrid» en la ficha")),
    ((1, 3), False, ("Documento aprobado. Líneas sin cantidad o importe: 1, 3. No irán a "
                     "Sigrid. Pero el alta en Sigrid no se pudo pedir: pulsa «Solicitar alta "
                     "en Sigrid» en la ficha")),
])
def test_f143_r12_el_mensaje_de_vuelta(monkeypatch, lineas, alta_pedida, texto):
    from urllib.parse import parse_qs, urlsplit

    from domain.models.alta_sigrid_models import ResultadoAprobacion
    from test_f065_f1_cabecera import _cliente

    class _Servicio:
        def initialize(self):
            return True

        def approve_document(self, **_):
            return ResultadoAprobacion(paso_a_aprobado=True, alta_pedida=alta_pedida,
                                       lineas_sin_sigrid=lineas)

    respuesta = _cliente(monkeypatch, _Servicio()).post(
        "/documents/f143-doc/approve", data={"redirect_query": "approved=pending"})

    assert respuesta.status_code == 303
    assert parse_qs(urlsplit(respuesta.headers["location"]).query)["message"] == [texto]


# =================================================================== #
# R17 · el panel del alta enseña el aviso de sv9
# =================================================================== #
def test_f143_r17_el_panel_tiene_el_texto_del_aviso():
    from domain.models.alta_sigrid_models import TEXTOS_MOTIVO_ALTA, AltaSigridVista

    assert TEXTOS_MOTIVO_ALTA["linea_sin_cantidad_o_importe"] == (
        "Sin cantidad o importe: no se llevó a Sigrid")
    vista = AltaSigridVista(estado="registrado", avisos=[
        {"codigo": "linea_sin_cantidad_o_importe", "referencia_linea": "4696",
         "mensaje": "sin importe"}])
    assert vista.avisos_sigrid == [{
        "codigo": "linea_sin_cantidad_o_importe",
        "texto": "Sin cantidad o importe: no se llevó a Sigrid",
        "mensaje": "sin importe", "referencia_linea": "4696"}]
