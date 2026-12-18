# tests/test_f133_directa_sin_importes.py
"""F-133 · valoración directa sin importes en sv6 (R6–R15, R30, R31).

Sin contrato, las líneas leídas pasan siempre a «Líneas a Sigrid»: la
valoración directa de F-075 se abre a los albaranes que no traen ningún
importe. Una línea sin importe queda con importe nulo y a revisión (D2 = a).

* ``r6 … r9, r13, r14`` — ``ValoracionDirectaBuilder`` (T1).
* ``pipeline`` — la rama ``no_contract`` del pipeline (T2): normalización,
  residuos, ``completar_registros``, ``force`` y lo que no cambia.

Sin red, sin BBDD y sin LLM.
"""
from __future__ import annotations

from application.pipelines.run_valuation_pipeline import (
    RunValuationPipeline,
    RunValuationRequest,
)
from application.services.valoracion_directa import ValoracionDirectaBuilder
from domain.models.valuation_envelope import (
    AlbaranLineContextDto,
    DocumentoValoracionDto,
    ValuationContextDto,
    ValuationEnvelope,
    ValuationEnvelopeMeta,
)
from ruesma_comun.valoracion import esta_valorado

DOC = "7c1b2a10-0000-4000-8000-000000000133"


def _linea(mid, *, neto=None, precio=None, cantidad=3.0, dto=None, partida=None,
           descripcion="LADRILLO PERFORADO", unidad="ud", importe=None):
    return AlbaranLineContextDto(
        merge_line_id=mid, line_index=mid, descripcion=descripcion, unidad_medida=unidad,
        cantidad=cantidad, precio_unitario_albaran=precio,
        importe_albaran=importe if importe is not None else neto,
        codigo_partida_albaran=partida, descuento_albaran=dto, precio_neto_albaran=neto,
    )


def _sobre(*lineas, status="no_contract"):
    return ValuationEnvelope(
        status=status,
        meta=ValuationEnvelopeMeta(document_id=DOC, codigo_contrato=None),
        data=DocumentoValoracionDto(lineas=[]),
        context=ValuationContextDto(lineas_albaran=list(lineas)),
    )


def _construir(*lineas):
    return ValoracionDirectaBuilder().construir(_sobre(*lineas), DOC)


# ------------------------------------------------------------------ #
# R6 · aplica a todo sobre no_contract con alguna línea
# ------------------------------------------------------------------ #
def test_f133_r6_aplica_sin_ningun_importe():
    assert ValoracionDirectaBuilder.aplica(_sobre(_linea(1), _linea(2, precio=4.0))) is True


def test_f133_r6_aplica_con_una_sola_linea_sin_importe():
    assert ValoracionDirectaBuilder.aplica(_sobre(_linea(1))) is True


def test_f133_r6_aplica_con_importes_como_en_f075():
    assert ValoracionDirectaBuilder.aplica(_sobre(_linea(1, neto=10.0))) is True


def test_f133_r6_no_aplica_con_contrato_aunque_no_haya_importes():
    assert ValoracionDirectaBuilder.aplica(_sobre(_linea(1), status="ok")) is False


def test_f133_r6_cabecera_y_filas_sin_importes():
    cabecera, filas = _construir(_linea(1), _linea(2, partida="CI.4.18"))
    assert cabecera.status == "no_contract"
    assert cabecera.contrato_codigo is None
    assert cabecera.prompt_key == "valoracion_directa_albaran"
    assert cabecera.review_reasons[0] == "valoracion_directa_albaran"
    assert [f.merge_line_id for f in filas] == [1, 2]
    assert [f.line_kind for f in filas] == ["from_albaran"] * 2
    for fila in filas:
        derivada = fila.derived_contrato_line_record
        assert derivada.origen == "nueva_no_match"
        assert derivada.codigo_contrato == ""
        assert derivada.descripcion_linea == "LADRILLO PERFORADO"
        assert derivada.unidad_medida == "ud"


# ------------------------------------------------------------------ #
# R7 · línea sin importe: importe nulo, a revisión, precio leído o nulo
# ------------------------------------------------------------------ #
def test_f133_r7_sin_importe_ni_precio_todo_nulo():
    (_, (fila,)) = _construir(_linea(1))
    assert fila.importe_calculado is None
    assert fila.importe_albaran_declarado is None
    assert fila.importe_source == "none"
    assert fila.review_required is True
    assert fila.review_reasons == ["sin_importe_en_albaran"]
    assert fila.precio_unitario_final is None
    assert fila.precio_unitario_source == "none"
    assert fila.derived_contrato_line_record.precio_unitario is None


def test_f133_r7_con_unitario_leido_lo_conserva_sin_calcular_importe():
    (_, (fila,)) = _construir(_linea(1, precio=4.5, cantidad=10.0))
    assert fila.precio_unitario_final == 4.5
    assert fila.precio_unitario_source == "albaran_declared"
    assert fila.derived_contrato_line_record.precio_unitario == 4.5
    # Nunca cantidad × precio: el importe sigue nulo.
    assert fila.importe_calculado is None
    assert fila.importe_source == "none"


def test_f133_r7_importe_derivado_por_sv5_no_cuenta_como_leido():
    # sv5 rellena importe_albaran con la fórmula: no es un importe leído.
    (_, (fila,)) = _construir(_linea(1, precio=4.0, cantidad=2.0, importe=8.0))
    assert fila.importe_calculado is None
    assert fila.importe_albaran_declarado is None


def test_f133_r7_unitario_cero_es_nulo_y_nunca_importe_cero():
    (_, (fila,)) = _construir(_linea(1, precio=0.0))
    assert fila.precio_unitario_final is None
    assert fila.precio_unitario_source == "none"
    assert fila.importe_calculado is None


# ------------------------------------------------------------------ #
# R8 · cantidad, unidad, factor, método y descuento
# ------------------------------------------------------------------ #
def test_f133_r8_cantidad_unidad_factor_metodo_y_descuento():
    (_, (fila,)) = _construir(_linea(1, cantidad=12.5, unidad="m2", dto=15.0))
    assert fila.cantidad_albaran == fila.cantidad_convertida == 12.5
    assert fila.factor_conversion == 1.0
    assert fila.unidad_albaran == fila.unidad_contrato == "m2"
    assert fila.unidad_category_match is True
    assert fila.match_method == "no_match"
    assert fila.match_confidence_pct == 0.0
    assert fila.matched_contrato_line_id is None
    assert fila.descuento_albaran_aplicado == 15.0


def test_f133_r8_sin_cantidad_la_fila_existe_con_cantidad_nula():
    (_, (fila,)) = _construir(_linea(1, cantidad=None))
    assert fila.cantidad_albaran is None and fila.cantidad_convertida is None
    assert fila.importe_calculado is None


# ------------------------------------------------------------------ #
# R9 · cabecera cuando ninguna línea trae importe
# ------------------------------------------------------------------ #
def test_f133_r9_cabecera_sin_ningun_importe():
    cabecera, filas = _construir(_linea(1), _linea(2), _linea(3, precio=2.0))
    assert cabecera.total_valorado == 0.0
    assert cabecera.total_lines == 3 == len(filas)
    assert cabecera.lines_unmatched == 3
    assert (cabecera.lines_matched_exact, cabecera.lines_matched_semantic,
            cabecera.lines_matched_price_only) == (0, 0, 0)
    assert cabecera.review_required is True
    assert cabecera.review_reasons == ["valoracion_directa_albaran", "at_least_one_line_requires_review"]
    assert "no_contract_selected" not in cabecera.review_reasons


def test_f133_r9_sin_importes_no_esta_valorado():
    cabecera, filas = _construir(_linea(1, precio=2.0), _linea(2))
    assert esta_valorado(cabecera.status, [f.importe_calculado for f in filas]) is False


# ------------------------------------------------------------------ #
# R13 · sin IA4, sin ValuationBuilder, sin sintéticas
# ------------------------------------------------------------------ #
def test_f133_r13_sin_sinteticas_ni_ia_en_el_constructor():
    cabecera, filas = _construir(_linea(1), _linea(2))
    assert [f.line_kind for f in filas] == ["from_albaran"] * 2
    assert all(f.parent_merge_line_id is None and f.ia_reasoning is None for f in filas)
    assert cabecera.provider_ia is None and cabecera.model_name is None


# ------------------------------------------------------------------ #
# R14 · sobre no_contract sin líneas: no aplica (cabecera vacía de hoy)
# ------------------------------------------------------------------ #
def test_f133_r14_sin_lineas_no_aplica():
    assert ValoracionDirectaBuilder.aplica(_sobre()) is False


# ------------------------------------------------------------------ #
# Pipeline (T2) · R10–R12, R13, R14, R15, R30, R31
# ------------------------------------------------------------------ #
from domain.ports.valuation_repository import (
    ExistingValuationSummary,
    PersistedValuation,
)


class _Repositorio:
    def __init__(self, *, obra="0686", existente=False):
        self.obra = obra
        self.existente = existente
        self.guardados = []

    def get_by_document_id(self, *, document_id):
        if not self.existente:
            return None
        return ExistingValuationSummary(
            valuation_id="val-viejo", document_id=document_id, contrato_codigo=None, status="manual",
            total_valorado=0.0, total_lines=1, review_required=True, created_at_utc="x", updated_at_utc=None,
        )

    def obra_del_documento(self, *, document_id):
        return self.obra

    def replace_valuation(self, *, header, lines):
        self.guardados.append((header, list(lines)))
        return PersistedValuation(
            valuation_id="val-1", document_id=header.document_id, status=header.status,
            total_valorado=header.total_valorado, total_lines=header.total_lines,
            review_required=header.review_required,
        )


class _Sv5:
    def __init__(self, envelope):
        self.envelope = envelope
        self.llamadas = 0

    def value(self, *, document_id, codigo_contrato):
        self.llamadas += 1
        return self.envelope


class _BuilderQueNoSeUsa:
    def build(self, **_):
        raise AssertionError("la valoración directa no pasa por el ValuationBuilder")


class _Ia4QueNoSeUsa:
    def conciliar(self, **_):
        raise AssertionError("la valoración directa no llama a IA4")


def _pipeline(envelope, repo, **kw):
    return RunValuationPipeline(
        ia_client=_Sv5(envelope), repository=repo, builder=_BuilderQueNoSeUsa(),
        conciliacion_client=_Ia4QueNoSeUsa(), **kw,
    )


def _valorar(envelope, **kw):
    repo = _Repositorio()
    resultado = _pipeline(envelope, repo, **kw).run(RunValuationRequest(document_id=DOC))
    ((cabecera, filas),) = repo.guardados
    return resultado, cabecera, filas


def test_f133_pipeline_r6_r13_sin_importes_persiste_una_fila_por_linea_sin_ia():
    resultado, cabecera, filas = _valorar(_sobre(_linea(1), _linea(2, precio=4.0, descripcion="ARENA")))
    assert cabecera.status == "no_contract"
    assert cabecera.prompt_key == "valoracion_directa_albaran"
    assert cabecera.raw_ia_envelope_json is not None
    assert len(filas) == 2
    assert [f.derived_contrato_line_record.origen for f in filas] == ["nueva_no_match"] * 2
    assert [f.importe_calculado for f in filas] == [None, None]
    assert resultado.status == "no_contract" and resultado.duplicate is False
    assert resultado.total_lines == 2 and resultado.total_valorado == 0.0
    assert resultado.review_required is True
    assert "no_contract_selected" not in resultado.review_reasons


def test_f133_pipeline_r12_pasa_por_completar_registros():
    _, _, (fila,) = _valorar(_sobre(_linea(1, descripcion="ARENA FINA", unidad="t", precio=4.0)))
    # F-078: la fila guarda lo que la ficha enseña.
    assert fila.descripcion_linea == "ARENA FINA"
    assert fila.unidad_albaran == "t"
    assert fila.precio_unitario_final == 4.0


def test_f133_pipeline_r10_partida_normalizada_y_almacen_sin_importes():
    from application.services.normalizador_partidas import NormalizadorPartidas
    from tests.f076_sobres import PuertoFalso

    normalizador = NormalizadorPartidas(partidas=PuertoFalso(), alm_codigo_partida="ALM", activo=True)
    envelope = _sobre(_linea(1, partida="CI.04.18"), _linea(2), _linea(3, partida="ZZ.99"))
    _, cabecera, (normalizada, almacen, fuera) = _valorar(envelope, normalizador=normalizador)
    assert normalizada.codigo_partida_final == "CI.4.18"
    assert normalizada.partida_action == "new_line_created"
    assert normalizada.codigo_partida_albaran == "CI.04.18"
    assert "partida_normalizada:CI.04.18>CI.4.18" in normalizada.review_reasons
    assert almacen.partida_action == "almacen_sin_partida"
    assert almacen.codigo_partida_final is None
    assert "partida_fuera_de_lista" in fuera.review_reasons
    assert "partida_fuera_de_lista" in cabecera.review_reasons
    assert cabecera.review_reasons[0] == "valoracion_directa_albaran"


def _residuo_sin_importe():
    from tests.f036_escenarios_residuos import LineaResiduos
    from tests.test_f111_pipeline import _envelope

    linea = LineaResiduos(matched_contrato_line_id=None, precio_contrato_db=None, match_method="no_match")
    env = _envelope(linea, status="no_contract")
    env.context.lineas_albaran[0].precio_neto_albaran = None
    return env


def test_f133_pipeline_r11_residuos_sin_partida_reciben_la_del_capitulo_sin_importes():
    from tests.test_f111_pipeline import _base, _guardado, _pipeline, _Repo

    repo = _Repo()
    _pipeline(_residuo_sin_importe(), repo).run(RunValuationRequest(document_id=DOC))
    cabecera, filas = _guardado(repo)
    base = _base(filas)
    assert cabecera.prompt_key == "valoracion_directa_albaran"
    assert base.codigo_partida_final == "32.01"
    assert "partida_residuos:32.01" in base.review_reasons
    assert base.partida_action != "almacen_sin_partida"
    assert base.importe_calculado is None
    assert "sin_importe_en_albaran" in base.review_reasons


def test_f133_pipeline_r11_residuos_sin_capitulo_a_revision_nunca_almacen():
    from application.services.partida_residuos import MOTIVO_SIN_CAPITULO
    from tests.test_f111_pipeline import (
        SIN_CAPITULO,
        _base,
        _guardado,
        _pipeline,
        _Puerto,
        _Repo,
    )

    repo = _Repo()
    _pipeline(_residuo_sin_importe(), repo, puerto=_Puerto(SIN_CAPITULO)).run(RunValuationRequest(document_id=DOC))
    _, filas = _guardado(repo)
    base = _base(filas)
    assert base.partida_action == "no_action"
    assert base.codigo_partida_final is None
    assert MOTIVO_SIN_CAPITULO in base.review_reasons
    assert base.review_required is True


def test_f133_pipeline_r14_sin_lineas_persiste_la_cabecera_vacia():
    resultado, cabecera, filas = _valorar(_sobre())
    assert filas == []
    assert cabecera.prompt_key is None
    assert cabecera.total_valorado == 0.0
    assert cabecera.review_reasons == ["no_contract_selected"]
    assert resultado.review_reasons == ["no_contract_selected"]


def test_f133_pipeline_r15_existente_sin_force_no_reejecuta_ni_escribe():
    repo = _Repositorio(existente=True)
    sv5 = _Sv5(_sobre(_linea(1)))
    pipeline = RunValuationPipeline(ia_client=sv5, repository=repo, builder=_BuilderQueNoSeUsa())
    resultado = pipeline.run(RunValuationRequest(document_id=DOC))
    assert sv5.llamadas == 0
    assert repo.guardados == []
    assert resultado.duplicate is True and resultado.valuation_id == "val-viejo"


def test_f133_pipeline_r15_con_force_si_reejecuta():
    repo = _Repositorio(existente=True)
    sv5 = _Sv5(_sobre(_linea(1)))
    pipeline = RunValuationPipeline(ia_client=sv5, repository=repo, builder=_BuilderQueNoSeUsa())
    pipeline.run(RunValuationRequest(document_id=DOC, force=True))
    assert sv5.llamadas == 1
    ((cabecera, filas),) = repo.guardados
    assert cabecera.prompt_key == "valoracion_directa_albaran" and len(filas) == 1


def test_f133_pipeline_r31_con_importes_en_todas_igual_que_f075():
    _, cabecera, filas = _valorar(_sobre(_linea(1, neto=100.0, precio=50.0), _linea(2, neto=20.5)))
    esperada, esperadas = ValoracionDirectaBuilder().construir(
        _sobre(_linea(1, neto=100.0, precio=50.0), _linea(2, neto=20.5)), DOC,
    )
    assert cabecera.total_valorado == esperada.total_valorado == 120.5
    assert cabecera.review_required is False
    assert cabecera.review_reasons == ["valoracion_directa_albaran"]
    assert [f.importe_calculado for f in filas] == [f.importe_calculado for f in esperadas]
    assert esta_valorado(cabecera.status, [f.importe_calculado for f in filas]) is True


def test_f133_pipeline_r30_con_contrato_sin_importes_no_toma_la_rama_directa():
    from tests.f027_escenarios import construir_builder
    from tests.f076_sobres import linea_contrato, sobre

    envelope = sobre([(1, "CI.4.18", 501)], contrato=[linea_contrato(501, "CI.4.18")])
    repo = _Repositorio()
    RunValuationPipeline(ia_client=_Sv5(envelope), repository=repo, builder=construir_builder()).run(
        RunValuationRequest(document_id=DOC, codigo_contrato="CTSU26/0313"),
    )
    ((cabecera, filas),) = repo.guardados
    from application.services.fila_completa import completar_registros

    esperada, esperadas = construir_builder().build(envelope=envelope, existing_document_already_valued=False)
    esperadas = completar_registros(esperadas, envelope)
    assert cabecera.status == "ok"
    assert cabecera.prompt_key != "valoracion_directa_albaran"
    assert [vars(f) for f in filas] == [vars(f) for f in esperadas]
    assert cabecera.total_valorado == esperada.total_valorado
    assert cabecera.review_reasons == esperada.review_reasons
