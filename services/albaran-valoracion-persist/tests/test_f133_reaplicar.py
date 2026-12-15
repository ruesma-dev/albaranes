# tests/test_f133_reaplicar.py
"""F-133 · revalorar sobre las filas de la valoración directa (R16, R17).

Caracterización: ``SqlAlchemyValuationRepository._reaplicar`` (F-106) ya hace
lo que F-133 necesita; estos tests lo fijan para las filas que ahora nacen sin
contrato y sin importes. No se toca el repositorio.

- R16 (D4 = a): una fila puesta a mano (cabecera ``manual`` con derivada
  ``manual_override``, como la crea «Copiar sin casar → Nueva» de sv4) se
  conserva al revalorar sin contrato con ``force``; las demás blancas reciben
  su fila automática y la manual sustituye a la automática de su blanca.
- R17 (D5 = a): las filas automáticas de la valoración directa no cuentan como
  puestas a mano: revalorar con contrato las sustituye y solo se conserva la
  que el revisor editó.

BBDD SQLite en memoria (mismo montaje que ``test_f106_reaplicar.py``). Sin red.
"""
from __future__ import annotations

import json

from ruesma_comun.edicion_manual import es_fila_manual
from sqlalchemy import text
from sqlalchemy.orm import Session

from application.services.valoracion_directa import ValoracionDirectaBuilder
from domain.models.valuation_envelope import (
    AlbaranLineContextDto,
    DocumentoValoracionDto,
    ValuationContextDto,
    ValuationEnvelope,
    ValuationEnvelopeMeta,
)
from tests.test_f106_reaplicar import (
    DOC,
    _cab,
    _derivada,
    _editar,
    _filas,
    _linea,
    _motor,
    _repo,
    _valorar,
)

#: Las blancas del documento en ``_motor()`` de F-106.
BLANCAS = (701, 702, 704)


def _sobre_sin_importes():
    lineas = [
        AlbaranLineContextDto(
            merge_line_id=mid, line_index=i, descripcion=f"MATERIAL {mid}", unidad_medida="UD",
            cantidad=2.0, precio_unitario_albaran=None, importe_albaran=None,
            codigo_partida_albaran=None, descuento_albaran=None, precio_neto_albaran=None,
        )
        for i, mid in enumerate(BLANCAS)
    ]
    return ValuationEnvelope(
        status="no_contract",
        meta=ValuationEnvelopeMeta(document_id=DOC, codigo_contrato=None),
        data=DocumentoValoracionDto(lineas=[]),
        context=ValuationContextDto(lineas_albaran=lineas),
    )


def _valorar_sin_contrato(motor):
    cabecera, filas = ValoracionDirectaBuilder().construir(_sobre_sin_importes(), DOC)
    return _repo(motor).replace_valuation(header=cabecera, lines=filas)


def _fila_manual_de_sv4(motor, merge_line_id=701):
    """Lo que deja «Copiar sin casar → Nueva» (sv4) en un documento sin valoración."""
    with Session(motor) as s:
        # En PostgreSQL los contadores tienen DEFAULT; el ORM de SQLite no.
        s.execute(text("INSERT INTO albaran_valuations (id, document_id, status, total_valorado, total_lines, "
                       "lines_matched_exact, lines_matched_semantic, lines_matched_price_only, lines_unmatched, "
                       "review_required, created_at_utc) "
                       "VALUES ('val-manual', :d, 'manual', 0, 0, 0, 0, 0, 0, 0, 't')"), {"d": DOC})
        did = s.execute(text(
            "INSERT INTO contrato_lines_derived (created_by_valuation_id, source_document_id, codigo_contrato, "
            "descripcion_linea, unidad_medida, precio_unitario, codigo_partida, origen, created_at_utc) "
            "VALUES ('val-manual', :d, '', 'PUESTA A MANO', 'UD', 4.0, '05.01', 'manual_override', 't') "
            "RETURNING id"), {"d": DOC}).scalar_one()
        s.execute(text(
            "INSERT INTO albaran_line_valuations (valuation_id, merge_line_id, derived_contrato_line_id, "
            "precio_unitario_final, precio_unitario_source, precio_unitario_agreement, unidad_contrato, "
            "unidad_categoria, unidad_category_match, cantidad_albaran, cantidad_convertida, factor_conversion, "
            "importe_calculado, importe_source, codigo_partida_albaran, codigo_partida_final, partida_action, "
            "descripcion_linea, line_kind, match_confidence_pct, match_method, review_required, created_at_utc) "
            "VALUES ('val-manual', :m, :did, 4.0, 'manual_derived', 'manual', 'UD', 'manual', 1, 2.0, 2.0, 1.0, "
            "8.0, 'calculated', '05.01', '05.01', 'manual', 'PUESTA A MANO', 'from_albaran', 100.0, 'manual', "
            "0, 't')"), {"m": merge_line_id, "did": did})
        s.commit()


def _es_manual(motor, fila):
    origen = (_derivada(motor, fila["derived_contrato_line_id"])["origen"]
              if fila["derived_contrato_line_id"] is not None else None)
    return es_fila_manual(
        line_kind=fila["line_kind"], bloqueada=bool(fila["bloqueada"]), derivada_origen=origen,
        precio_unitario_agreement=fila["precio_unitario_agreement"], partida_action=fila["partida_action"],
        edicion_manual_json=fila["edicion_manual_json"],
    )


# =================================================================== #
# R16 · revalorar sin contrato conserva lo puesto a mano
# =================================================================== #
def test_f133_r16_fila_manual_sustituye_a_la_automatica_de_su_blanca():
    motor = _motor()
    _fila_manual_de_sv4(motor, 701)

    _valorar_sin_contrato(motor)

    filas = _filas(motor)
    assert sorted(f["merge_line_id"] for f in filas) == [701, 702, 704]  # una por blanca, sin duplicar
    manual = next(f for f in filas if f["merge_line_id"] == 701)
    assert manual["descripcion_linea"] == "PUESTA A MANO"
    assert manual["importe_calculado"] == 8.0
    assert _derivada(motor, manual["derived_contrato_line_id"])["origen"] == "manual_override"
    for mid in (702, 704):
        auto = next(f for f in filas if f["merge_line_id"] == mid)
        assert auto["importe_calculado"] is None
        assert _derivada(motor, auto["derived_contrato_line_id"])["origen"] == "nueva_no_match"
        assert "sin_importe_en_albaran" in json.loads(auto["review_reasons_json"])
    cab = _cab(motor)
    assert cab["status"] == "no_contract"
    assert cab["prompt_key"] == "valoracion_directa_albaran"
    assert cab["total_valorado"] == 8.0  # R28 de F-106: total con las filas finales


def test_f133_r16_fila_editada_de_la_directa_sobrevive_a_revalorar_sin_contrato():
    motor = _motor()
    _valorar_sin_contrato(motor)
    _editar(motor, 702, {"importe"}, importe_calculado=30.0, precio_unitario_final=15.0)

    _valorar_sin_contrato(motor)

    filas = _filas(motor)
    assert sorted(f["merge_line_id"] for f in filas) == [701, 702, 704]
    editada = next(f for f in filas if f["merge_line_id"] == 702)
    assert editada["importe_calculado"] == 30.0
    assert [f["importe_calculado"] for f in filas if f["merge_line_id"] != 702] == [None, None]


# =================================================================== #
# R17 · las automáticas no son manuales; con contrato se sustituyen
# =================================================================== #
def test_f133_r17_filas_automaticas_no_cuentan_como_puestas_a_mano():
    motor = _motor()
    _valorar_sin_contrato(motor)
    filas = _filas(motor)
    assert len(filas) == 3
    assert all(f["edicion_manual_json"] is None for f in filas)
    assert not any(_es_manual(motor, f) for f in filas)


def test_f133_r17_revalorar_con_contrato_sustituye_las_automaticas_y_conserva_la_editada():
    motor = _motor()
    _valorar_sin_contrato(motor)
    _editar(motor, 702, {"importe"}, importe_calculado=30.0, precio_unitario_final=15.0)

    _valorar(motor, [_linea(701, matched=505, precio=5.0, dto=None), _linea(704)], contrato="C1")

    filas = _filas(motor)
    assert sorted(f["merge_line_id"] for f in filas) == [701, 702, 704]
    por_blanca = {f["merge_line_id"]: f for f in filas}
    # Las automáticas se sustituyen por la valoración contra el contrato.
    assert por_blanca[701]["matched_contrato_line_id"] == 505
    assert por_blanca[704]["matched_contrato_line_id"] == 504
    assert por_blanca[701]["importe_calculado"] == 50.0  # 10 × 5,00 del contrato
    # La editada (sin pareja en la valoración nueva) se conserva entera.
    assert por_blanca[702]["importe_calculado"] == 30.0
    assert por_blanca[702]["edicion_manual_json"] is not None
    cab = _cab(motor)
    assert cab["contrato_codigo"] == "C1" and cab["status"] == "ok"


# =================================================================== #
# T19 · R34 y R17 con las sintéticas de la directa (caracterización)
# =================================================================== #
def _sobre_con_hormigon():
    """701 es una base de hormigón (S1 por año y S3 por árido 12); 702 y 704, no."""
    from ruesma_comun.contratos.contexto_linea import ContextoLinea

    sobre = _sobre_sin_importes()
    sobre.meta.fecha_albaran = "2026-03-10"
    sobre.context.lineas_albaran[0].descripcion = "HA-25/B/12/XC2"
    sobre.context.lineas_albaran[0].contexto_linea = ContextoLinea(tipo_familia="hormigon", rol_linea="base")
    return sobre


def _valorar_hormigon_sin_contrato(motor):
    cabecera, filas = ValoracionDirectaBuilder().construir(_sobre_con_hormigon(), DOC)
    return _repo(motor).replace_valuation(header=cabecera, lines=filas)


def _sinteticas_de(motor):
    return sorted((f for f in _filas(motor) if f["line_kind"] == "synthetic_modifier"),
                  key=lambda f: f["modifier_source"])


def _editar_fila(motor, fila_id, campos, **columnas):
    """``_editar`` de F-106 por id de fila (las sintéticas no tienen blanca propia)."""
    from ruesma_comun.edicion_manual import registrar_edicion

    antes = next(f for f in _filas(motor) if f["id"] == fila_id)
    edicion = registrar_edicion(antes.get("edicion_manual_json"), fila_antes=antes,
                                fila_despues={**antes, **columnas}, campos=campos)
    asignaciones = ", ".join(f"{c} = :{c}" for c in columnas)
    with motor.begin() as c:
        c.execute(text(f"UPDATE albaran_line_valuations SET {asignaciones}, edicion_manual_json = :e "
                       "WHERE id = :i"), {**columnas, "e": edicion, "i": fila_id})


def test_f133_r17_sinteticas_de_la_directa_no_cuentan_como_puestas_a_mano():
    motor = _motor()
    _valorar_hormigon_sin_contrato(motor)
    sint = _sinteticas_de(motor)
    assert [(f["modifier_source"], f["parent_merge_line_id"]) for f in sint] == [
        ("codigo_producto", 701), ("year_albaran", 701)]
    assert all(f["importe_calculado"] == 0.0 for f in sint)
    assert not any(_es_manual(motor, f) for f in sint)


def test_f133_r34_sintetica_sin_tocar_se_sustituye_al_revalorar_con_contrato():
    motor = _motor()
    _valorar_hormigon_sin_contrato(motor)

    _valorar(motor, [_linea(701, matched=505, precio=5.0, dto=None), _linea(704)], contrato="C1")

    assert _sinteticas_de(motor) == []
    assert sorted(f["merge_line_id"] for f in _filas(motor)) == [701, 704]
    assert _cab(motor)["contrato_codigo"] == "C1"


def test_f133_r34_sintetica_editada_se_reaplica_sobre_su_pareja_al_revalorar_sin_contrato():
    motor = _motor()
    _valorar_hormigon_sin_contrato(motor)
    arido = next(f for f in _sinteticas_de(motor) if f["modifier_source"] == "codigo_producto")
    _editar_fila(motor, arido["id"], {"precio_unitario"}, precio_unitario_final=12.0, importe_calculado=24.0)

    _valorar_hormigon_sin_contrato(motor)

    sint = _sinteticas_de(motor)
    assert [(f["modifier_source"], f["parent_merge_line_id"]) for f in sint] == [
        ("codigo_producto", 701), ("year_albaran", 701)]           # sin duplicar
    nueva_arido, anio = sint
    assert nueva_arido["precio_unitario_final"] == 12.0
    assert nueva_arido["importe_calculado"] == 24.0                 # 2 × 12, recalculado (F-106)
    assert nueva_arido["edicion_manual_json"] is not None
    assert anio["importe_calculado"] == 0.0 and anio["edicion_manual_json"] is None
    assert _cab(motor)["total_valorado"] == 24.0
