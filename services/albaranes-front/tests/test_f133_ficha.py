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


# ------------------------------------------------------------------ #
# T9 · R27 · sin ninguna fila con importe distinto de 0 no hay valorado
# ------------------------------------------------------------------ #
def _valuation(importes, *, sinteticas=(), total=0.0):
    """Valoración ``no_contract`` con una fila por importe y las sintéticas."""
    por_blanca = {
        i + 1: LineValuationPayload(valuation_line_id=i + 1, merge_line_id=i + 1, importe_calculado=imp)
        for i, imp in enumerate(importes)
    }
    sint = [LineValuationPayload(valuation_line_id=100 + i, merge_line_id=None, line_kind="synthetic_modifier",
                                 importe_calculado=imp) for i, imp in enumerate(sinteticas)]
    return ValuationPayload(valuation_id="v-r27", status="no_contract", total_valorado=total,
                            lines_by_merge_line_id=por_blanca, synthetic_lines=sint)


def test_f133_r27_modelo_filas_nulas_no_es_valorado():
    assert _doc([None, None]).model_copy(update={"valuation": _valuation([None, None])}).importe_valorado is None


def test_f133_r27_modelo_filas_nulas_y_sintetica_a_cero_no_es_valorado():
    doc = _doc([None]).model_copy(update={"valuation": _valuation([None], sinteticas=[0.0])})
    assert doc.importe_valorado is None
    solo_ceros = _doc([None]).model_copy(update={"valuation": _valuation([0.0], sinteticas=[0.0])})
    assert solo_ceros.importe_valorado is None


def test_f133_r27_modelo_con_un_importe_distinto_de_cero_como_hoy():
    doc = _doc([None, None]).model_copy(update={"valuation": _valuation([None, 50.0], sinteticas=[0.0],
                                                                       total=50.0)})
    assert doc.importe_valorado == 50.0
    sint = _doc([None]).model_copy(update={"valuation": _valuation([None], sinteticas=[12.5], total=12.5)})
    assert sint.importe_valorado == 12.5


def test_f133_r27_ficha_no_pinta_valorado(render_detalle):
    sin = _doc([None]).model_copy(update={"valuation": _valuation([None], sinteticas=[0.0])})
    assert "Valorado:" not in render_detalle(sin)
    con = _doc([None]).model_copy(update={"valuation": _valuation([30.0], total=30.0)})
    assert "Valorado:" in render_detalle(con)


#: Documentos de R27 sobre la BBDD de F-075: valoración con filas nulas
#: (``R27N``), nulas más una sintética a 0 (``R27S``) y control (``R27C``).
R27N, R27S, R27C = "f133-r27-nulas", "f133-r27-sint", "f133-r27-control"


def _bbdd_r27():
    from sqlalchemy import text
    from sqlalchemy.orm import Session

    from tests.f075_bbdd import SIEMBRA, construir

    siembra = dict(SIEMBRA)
    for doc, obra, cif in ((R27N, "0999", "B99999991"), (R27S, "0999", "B99999992"),
                           (R27C, "0998", "B99999993")):
        siembra[doc] = (obra, cif, [None, None], ("no_contract", 0.0, False), False, True)
    motor = construir(siembra)
    filas = {R27N: [(None, "from_albaran"), (None, "from_albaran")],
             R27S: [(None, "from_albaran"), (None, "from_albaran"), (0.0, "synthetic_modifier")],
             R27C: [(None, "from_albaran"), (25.0, "from_albaran"), (0.0, "synthetic_modifier")]}
    with Session(motor) as s:
        fila_id = 8000
        for doc, lista in filas.items():
            for importe, kind in lista:
                fila_id += 1
                s.execute(text("INSERT INTO albaran_line_valuations (id, valuation_id, importe_calculado, "
                               "line_kind) VALUES (:id, :v, :t, :k)"),
                          {"id": fila_id, "v": f"val-{doc}", "t": importe, "k": kind})
        s.execute(text("UPDATE albaran_valuations SET total_valorado = 25.0 WHERE id = :v"), {"v": f"val-{R27C}"})
        # Mandan las filas, no la cabecera: un total sin filas que lo respalden no es valorado.
        s.execute(text("UPDATE albaran_valuations SET total_valorado = 7.0 WHERE id = :v"), {"v": f"val-{R27S}"})
        s.commit()
    return motor


def test_f133_r27_sql_valorado_documento():
    from sqlalchemy import text
    from sqlalchemy.orm import Session

    from infrastructure.database.review_repository import (
        sql_importe_mostrado,
        sql_valorado_documento,
    )

    with Session(_bbdd_r27()) as s:
        valorado = dict(s.execute(text(
            f"SELECT d.id, {sql_valorado_documento('d')} FROM albaran_documents_merge d")).all())
        mostrado = dict(s.execute(text(
            f"SELECT d.id, {sql_importe_mostrado('d')} FROM albaran_documents_merge d")).all())
    assert valorado[R27N] is None and valorado[R27S] is None
    assert valorado[R27C] == 25.0
    assert mostrado[R27N] is None and mostrado[R27S] is None and mostrado[R27C] == 25.0


def test_f133_r27_bandeja_columna_orden_filtro_y_pendiente():
    from domain.models.review_models import DocumentListFilters
    from tests.f075_bbdd import repositorio

    repo = repositorio(_bbdd_r27())
    items = {i.id: i for i in repo.list_documents(DocumentListFilters(approved="all", page_size=100)).items}
    for doc in (R27N, R27S):
        assert items[doc].total_valorado is None
        assert items[doc].importe_mostrado is None
    assert items[R27C].total_valorado == 25.0 and items[R27C].importe_mostrado == 25.0
    asc = [i.id for i in repo.list_documents(DocumentListFilters(
        approved="all", sort_by="importe", sort_dir="asc", page_size=100)).items]
    assert asc.index(R27C) < asc.index(R27N) and asc.index(R27C) < asc.index(R27S)
    assert set(asc[-4:]) == {"f075-nada", "f075-vacia", R27N, R27S}  # sin importe, al final
    filtrados = {i.id for i in repo.list_documents(DocumentListFilters(
        approved="all", max_importe=30.0, page_size=100)).items}
    assert R27C in filtrados and R27N not in filtrados and R27S not in filtrados
    # 350 de F-075 + 25 del control; las de R27 no suman (ni siquiera 0).
    assert repo.list_documents(DocumentListFilters(approved="all")).importe_pendiente_aprobar == 375.0


def test_f133_r27_obras_y_proveedores_sin_valorado():
    from tests.f075_bbdd import repositorio

    repo = repositorio(_bbdd_r27())
    obras = {o.obra_codigo: o for o in repo.list_obras_resumen()}
    assert obras["0999"].importe == 0.0 and obras["0998"].importe == 25.0
    provs = {p.proveedor_cif: p for p in repo.list_proveedores_resumen()}
    assert provs["B99999991"].importe == 0.0 and provs["B99999992"].importe == 0.0
    assert provs["B99999993"].importe == 25.0


# ------------------------------------------------------------------ #
# T20 · R38 · la fila de «Nueva» lleva la partida de la obra
# ------------------------------------------------------------------ #
_COLUMNAS_PARTIDAS = ["ide", "padide", "cod", "res"]
#: Obra 0404 (la del albarán de F-065) con ``02.14n`` (caso ``41880aae…``),
#: ``02.15`` y dos equivalentes de ``03.07`` (``03.07a`` y ``03.07b``).
FILAS_R38 = [
    [1, 0, "CD", "COSTES DIRECTOS"],
    [2, 1, "02", "ESTRUCTURA"],
    [3, 2, "02.14n", "Hormigón"],
    [4, 2, "02.15", "Encofrado"],
    [5, 1, "03", "VARIOS"],
    [6, 5, "03.07a", "Uno"],
    [7, 5, "03.07b", "Otro"],
]


def _lista_r38():
    from ruesma_comun.sigrid import ListaPartidasObra

    return ListaPartidasObra.desde_filas("0404", _COLUMNAS_PARTIDAS, FILAS_R38)


def test_f133_r38_partida_para_nueva_pura():
    from domain.services.partidas_ficha import partida_para_nueva

    lista = _lista_r38()
    assert partida_para_nueva(lista, "CD.02.15") == "02.15"     # traducida (F-098)
    assert partida_para_nueva(lista, "02.15") == "02.15"        # ya es la de la lista
    assert partida_para_nueva(lista, "02.14") == "02.14n"       # una equivalente (F-117)
    assert partida_para_nueva(lista, "03.07") == "03.07"        # dos equivalentes: la leída
    assert partida_para_nueva(lista, "77.77") == "77.77"        # sin equivalente: la leída
    assert partida_para_nueva(None, "02.14") == "02.14"         # sin lista: la leída
    assert partida_para_nueva(lista, None) is None
    assert partida_para_nueva(lista, "  ") == "  "


class _PartidasR38:
    """``PartidasObraPort`` falso con la lista de R38 (o ninguna)."""

    def __init__(self, lista) -> None:
        self._lista = lista
        self.pedidas: list[str | None] = []

    def lista(self, obra):
        self.pedidas.append(obra)
        return self._lista

    def consultar(self, obra):
        return self._lista, self._lista is not None


def _nueva_por_servicio(lista, leidas):
    """Copia en modo ``nueva`` las tres blancas del albarán de F-065 (sin
    valoración) por ``ReviewService``; devuelve {blanca: (final, albarán, derivada)}."""
    from f065_bbdd import DOC, ejecutar, repositorio
    from sqlalchemy import text
    from sqlalchemy.orm import Session

    from application.services.review_service import ReviewService

    motor = _sin_valoracion()
    for blanca, leida in leidas.items():
        ejecutar(motor, "UPDATE albaran_lines_merge SET codigo_imputacion = :p WHERE id = :i", p=leida, i=blanca)
    partidas = _PartidasR38(lista)
    servicio = ReviewService(repositorio(motor), "ana", None, None, partidas)
    for blanca in leidas:
        assert servicio.add_conciliacion_for_merge_line(document_id=DOC, merge_line_id=blanca, mode="nueva")
    with Session(motor) as s:
        filas = s.execute(text(
            "SELECT lv.merge_line_id, lv.codigo_partida_final, lv.codigo_partida_albaran, d.codigo_partida "
            "FROM albaran_line_valuations lv JOIN contrato_lines_derived d ON d.id = lv.derived_contrato_line_id"
        )).all()
    return {m: (final, alb, der) for m, final, alb, der in filas}, partidas


def test_f133_r38_nueva_con_lista_de_la_obra():
    filas, partidas = _nueva_por_servicio(_lista_r38(), {701: "CD.02.15", 702: "02.14", 703: "03.07"})
    assert filas[701] == ("02.15", "CD.02.15", "02.15")
    assert filas[702] == ("02.14n", "02.14", "02.14n")
    assert filas[703] == ("03.07", "03.07", "03.07")
    assert set(partidas.pedidas) == {"0404"}


def test_f133_r38_nueva_sin_lista_la_leida():
    filas, _ = _nueva_por_servicio(None, {701: "CD.02.15", 702: "02.14"})
    assert filas[701] == ("CD.02.15", "CD.02.15", "CD.02.15")
    assert filas[702] == ("02.14", "02.14", "02.14")


def test_f133_r38_nueva_sin_partida_leida_sigue_sin_partida():
    filas, _ = _nueva_por_servicio(_lista_r38(), {701: None})
    assert filas[701] == (None, None, None)
