# tests/test_f133_ficha.py
"""F-133 · la ficha de sv4 con un albarán sin contrato.

- T5 · R18, R19, R26: «Copiar sin casar → Nueva» siempre en la ficha
  editable (haya o no valoración); «Borrar todas» y «Almacén a todas las
  líneas» solo con valoración; texto fijo bajo «Valorar ahora» y el botón sin
  ``data-trae-importes`` (R24).
- T6 · R22, R23: ``POST /api/documents/{id}/valuate`` sin contrato publica la
  revaloración, traiga o no importes.
- T8 · R21, R28, R29: caracterización del repositorio (sin código nuevo).
- T9 · R27: sin ninguna fila con importe no hay «valorado».

Plantilla real con Jinja2 (``conftest.render_detalle``) y repositorio real
sobre SQLite. Sin red.
"""
from __future__ import annotations

import re

from domain.models.review_models import (
    DocumentDetailPayload,
    LineValuationPayload,
    MergeLinePayload,
    ValuationPayload,
)

TEXTO_R26 = (
    "Genera la valoración contra el contrato seleccionado arriba; sin contrato, pasa las líneas "
    "del albarán a «Líneas a Sigrid» sin valorarlas."
)


def _doc(netos=(None,), *, valoracion=False, filas=0, importes=None, **campos):
    """Documento de la vista merge; ``valoracion`` crea la cabecera, ``filas``
    el número de filas (con ``importes`` como sus ``importe_calculado``)."""
    valuation = None
    if valoracion:
        importes = list(importes) if importes is not None else [None] * filas
        por_blanca = {
            i + 1: LineValuationPayload(valuation_line_id=i + 1, merge_line_id=i + 1, importe_calculado=imp,
                                        importe_source="none" if imp is None else "declared_albaran")
            for i, imp in enumerate(importes)
        }
        valuation = ValuationPayload(valuation_id="v-f133", status="no_contract", total_valorado=0.0,
                                     lines_by_merge_line_id=por_blanca)
    return DocumentDetailPayload(
        id="f133-doc", source_filename="a.pdf", provider_origin="merge", model_name="m",
        created_at_utc="2026-12-14T08:00:00Z",
        lines=[MergeLinePayload(id=i + 1, line_index=i, concepto=f"L{i}", precio_neto=n)
               for i, n in enumerate(netos)],
        valuation=valuation, **campos,
    )


def _boton(html, ident):
    m = re.search(rf'<button[^>]*id="{ident}"[^>]*>', html)
    return m.group(0) if m else None


# ------------------------------------------------------------------ #
# R18 · «Copiar sin casar → Nueva» siempre en la ficha editable
# ------------------------------------------------------------------ #
def test_f133_r18_boton_copiar_sin_valoracion(render_detalle):
    html = render_detalle(_doc([None, None]))
    assert _boton(html, "bulk-copy-btn") is not None
    assert "Copiar sin casar → Nueva" in html


def test_f133_r18_boton_copiar_con_valoracion_sin_filas(render_detalle):
    assert _boton(render_detalle(_doc(valoracion=True, filas=0)), "bulk-copy-btn") is not None


def test_f133_r18_boton_copiar_con_valoracion_y_filas(render_detalle):
    assert _boton(render_detalle(_doc(valoracion=True, filas=1)), "bulk-copy-btn") is not None


def test_f133_r18_boton_copiar_va_delante_de_anadir_linea(render_detalle):
    html = render_detalle(_doc())
    assert html.index('id="bulk-copy-btn"') < html.index('id="add-line-btn"')


def test_f133_r18_solo_lectura_no_pinta_el_boton(render_detalle):
    assert _boton(render_detalle(_doc(is_editable=False)), "bulk-copy-btn") is None
    assert _boton(render_detalle(_doc(approved=True)), "bulk-copy-btn") is None
    assert _boton(render_detalle(_doc(valoracion=True, filas=1, approved=True)), "bulk-copy-btn") is None


# ------------------------------------------------------------------ #
# R19 · «Borrar todas» y «Almacén a todas» solo con valoración
# ------------------------------------------------------------------ #
def test_f133_r19_borrar_y_almacen_solo_con_valoracion(render_detalle):
    sin = render_detalle(_doc())
    assert _boton(sin, "bulk-delete-btn") is None
    assert _boton(sin, "almacen-todas-btn") is None
    con = render_detalle(_doc(valoracion=True, filas=1))
    assert _boton(con, "bulk-delete-btn") is not None
    assert _boton(con, "almacen-todas-btn") is not None


# ------------------------------------------------------------------ #
# R26 · texto fijo bajo «Valorar ahora»; R24 · sin data-trae-importes
# ------------------------------------------------------------------ #
def _pista(html):
    m = re.search(r'<span class="valuate-hint[^"]*">(.*?)</span>', html, re.DOTALL)
    assert m, "no se pinta el texto bajo «Valorar ahora»"
    return " ".join(m.group(1).split())


def test_f133_r26_texto_fijo_con_y_sin_importes(render_detalle):
    assert _pista(render_detalle(_doc([10.0]))) == TEXTO_R26
    assert _pista(render_detalle(_doc([None]))) == TEXTO_R26
    assert _pista(render_detalle(_doc([None], selected_contrato_codigo="CT/1"))) == TEXTO_R26


def test_f133_r24_boton_valorar_sin_data_trae_importes(render_detalle):
    for doc in (_doc([10.0]), _doc([None])):
        boton = _boton(render_detalle(doc), "valuate-btn")
        assert boton is not None
        assert "data-trae-importes" not in boton


# ------------------------------------------------------------------ #
# T6 · R22, R23 · «Valorar ahora» sin contrato, traiga o no importes
# ------------------------------------------------------------------ #
def _post_valuate(monkeypatch, documento, *, error=None):
    from test_f075_ficha import _post_valuate as post_f075
    from test_f075_ficha import _Servicio

    if error is not None:
        def comprobar_editable(self, document_id):
            raise error

        monkeypatch.setattr(_Servicio, "comprobar_editable", comprobar_editable)
    return post_f075(monkeypatch, documento)


def test_f133_r22_sin_contrato_sin_importes_publica_la_revaloracion(monkeypatch):
    from ruesma_comun.colas import COLA_PERSISTENCIA

    respuesta, publicador = _post_valuate(monkeypatch, _doc([None, None]))
    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["accepted"] is True and cuerpo["codigo_contrato"] is None
    assert "Elige un contrato" not in cuerpo["message"]
    assert "Líneas a Sigrid" in cuerpo["message"]
    ((cola, mensaje),) = publicador.publicados
    assert cola == COLA_PERSISTENCIA
    assert mensaje.document_id == "f133-doc" and mensaje.force is True


def test_f133_r22_sin_contrato_con_importes_publica_igual(monkeypatch):
    respuesta, publicador = _post_valuate(monkeypatch, _doc([10.0, None]))
    assert respuesta.status_code == 200
    assert respuesta.json()["codigo_contrato"] is None
    assert len(publicador.publicados) == 1


def test_f133_r22_con_contrato_como_hoy(monkeypatch):
    respuesta, publicador = _post_valuate(monkeypatch, _doc([None], selected_contrato_codigo="CT/1"))
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["codigo_contrato"] == "CT/1"
    assert cuerpo["message"].startswith("Valoración encolada. Refresca")
    assert len(publicador.publicados) == 1


def test_f133_r23_sin_blancas_ok_false_sin_publicar(monkeypatch):
    respuesta, publicador = _post_valuate(monkeypatch, _doc([]))
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["ok"] is False and cuerpo["accepted"] is False
    assert "no tiene líneas leídas" in cuerpo["message"]
    assert publicador.publicados == []


def test_f133_r23_aprobado_o_alta_bloqueante_409_sin_publicar(monkeypatch):
    from domain.models.alta_sigrid_models import AlbaranBloqueadoError
    from domain.models.review_models import AlbaranAprobadoError

    for error in (AlbaranAprobadoError("f133-doc"), AlbaranBloqueadoError("f133-doc", "pendiente", None)):
        respuesta, publicador = _post_valuate(monkeypatch, _doc([None]), error=error)
        assert respuesta.status_code == 409, respuesta.text
        assert publicador.publicados == []


# ------------------------------------------------------------------ #
# T8 · R21, R28, R29 · caracterización (sin código nuevo)
# ------------------------------------------------------------------ #
def _sin_valoracion():
    """El albarán de F-065 sin contrato y sin valoración."""
    from f065_bbdd import DOC, VAL, construir, ejecutar

    motor = construir()
    ejecutar(motor, "UPDATE albaran_documents_merge SET selected_contrato_codigo = NULL WHERE id = :d", d=DOC)
    ejecutar(motor, "DELETE FROM albaran_line_valuations WHERE valuation_id = :v", v=VAL)
    ejecutar(motor, "DELETE FROM contrato_lines_derived WHERE created_by_valuation_id = :v", v=VAL)
    ejecutar(motor, "DELETE FROM albaran_valuations WHERE id = :v", v=VAL)
    return motor


def _directa_sin_importes():
    """El albarán de F-065 con la valoración directa de F-133: sin contrato,
    una fila por blanca, sin importe (lo que escribe sv6, R6–R9)."""
    from f065_bbdd import DOC, VAL, construir, ejecutar

    motor = construir(status="no_contract")
    ejecutar(motor, "UPDATE albaran_documents_merge SET selected_contrato_codigo = NULL WHERE id = :d", d=DOC)
    ejecutar(motor, "UPDATE albaran_valuations SET contrato_codigo = NULL, total_valorado = 0, "
             "review_reasons_json = :m WHERE id = :v",
             m='["valoracion_directa_albaran", "at_least_one_line_requires_review"]', v=VAL)
    for fila, blanca, derivada, concepto in ((11, 701, 611, "PUERTA EI2-60"), (12, 702, 612, "PUERTA EI2-90"),
                                             (13, 703, 601, "PORTES")):
        if derivada != 601:
            ejecutar(motor, "INSERT INTO contrato_lines_derived (id, created_by_valuation_id, codigo_contrato, "
                     "descripcion_linea, unidad_medida, precio_unitario, codigo_partida, origen) VALUES "
                     "(:i, :v, '', :c, 'UD', NULL, NULL, 'nueva_no_match')", i=derivada, v=VAL, c=concepto)
        ejecutar(motor, "UPDATE albaran_line_valuations SET matched_contrato_line_id = NULL, "
                 "derived_contrato_line_id = :d, precio_unitario_final = NULL, importe_calculado = NULL, "
                 "importe_source = 'none', precio_unitario_agreement = 'neither', codigo_partida_final = NULL, "
                 "partida_action = 'almacen_sin_partida', descripcion_linea = :c, review_required = 1, "
                 "review_reasons_json = '[\"sin_importe_en_albaran\"]' WHERE id = :f",
                 d=derivada, c=concepto, f=fila)
    ejecutar(motor, "UPDATE contrato_lines_derived SET codigo_contrato = '', precio_unitario = NULL, "
             "codigo_partida = NULL WHERE id = 601")
    return motor


def test_f133_r21_copiar_en_un_documento_sin_valoracion_crea_cabecera_manual():
    from f065_bbdd import DOC, repositorio
    from sqlalchemy import text
    from sqlalchemy.orm import Session

    motor = _sin_valoracion()
    assert repositorio(motor).add_conciliacion_for_merge_line(
        document_id=DOC, merge_line_id=701, mode="nueva") is True

    with Session(motor) as s:
        (cabecera,) = s.execute(text(
            "SELECT id, status, contrato_codigo FROM albaran_valuations WHERE document_id = :d"),
            {"d": DOC}).mappings().all()
        (fila,) = s.execute(text(
            "SELECT merge_line_id, derived_contrato_line_id, matched_contrato_line_id, line_kind "
            "FROM albaran_line_valuations WHERE valuation_id = :v"), {"v": cabecera["id"]}).mappings().all()
        derivada = s.execute(text(
            "SELECT origen, codigo_contrato, descripcion_linea FROM contrato_lines_derived WHERE id = :i"),
            {"i": fila["derived_contrato_line_id"]}).mappings().one()
    assert cabecera["status"] == "manual" and cabecera["contrato_codigo"] is None
    assert fila["merge_line_id"] == 701 and fila["matched_contrato_line_id"] is None
    assert fila["line_kind"] == "from_albaran"
    assert derivada["origen"] == "manual_override"
    assert derivada["codigo_contrato"] == ""
    assert derivada["descripcion_linea"] == "PUERTA EI2-60"


# R28: pendiente de decisión del humano (``progress/impl_F-133.md``, bloqueo de
# T8). El código rechaza con «No se puede aprobar un albarán sin valorar»
# (F-053 R37, ``AlbaranSinValorarError``), no con «Líneas sin cantidad o
# importe: …» como dice R28.


def test_f133_r29_completadas_todas_con_el_patch_se_aprueba():
    from f065_bbdd import DOC, documento, filas, repositorio

    from ruesma_comun.valoracion import esta_valorado

    motor = _directa_sin_importes()
    repo = repositorio(motor)
    assert repo.update_line_conciliacion(document_id=DOC, valuation_line_id=11,
                                         campos={"precio_unitario": 115.0}, cuadrar=None) is True
    assert repo.update_line_conciliacion(document_id=DOC, valuation_line_id=12,
                                         campos={"importe": 1150.0}, cuadrar=None) is True
    assert repo.update_line_conciliacion(document_id=DOC, valuation_line_id=13,
                                         campos={"precio_unitario": 50.0}, cuadrar=None) is True
    importes = [f["importe_calculado"] for f in filas(motor)]
    assert all(i is not None for i in importes)
    assert esta_valorado("no_contract", importes) is True
    assert repo.set_approved(document_id=DOC, approved=True, approved_by="ana") is True
    assert documento(motor)["approved"] in (1, True)
