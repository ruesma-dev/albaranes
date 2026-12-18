# tests/test_f133_sinteticas.py
"""F-133 T18 · la valoración directa con sus sintéticas (R32, R33, R36, R9,
R13, R31 y R10 con el caso ``02.14`` ⇒ ``02.14n``).

Sin contrato, cada sintética de disparo leído (``sinteticas_sin_contrato``,
T22) se persiste a importe 0, sin precio, ``no_match``, con derivada
``nueva_no_match`` y a revisión con ``sintetica_sin_contrato``; hereda de su
blanca la partida final (o almacén), el descuento, la unidad y la cantidad,
salvo S8 (minutos), S9 (m³ que faltan) y S12 (contenedores, R36). No cambian
el total (R31). Constructor y pipeline con repositorio falso. Sin red, sin
BBDD y sin LLM.
"""
from __future__ import annotations

import logging

from ruesma_comun.contratos import ClasificacionAlbaran
from ruesma_comun.contratos.contexto_linea import ContextoLinea
from ruesma_comun.valoracion import esta_valorado

from application.pipelines.run_valuation_pipeline import RunValuationRequest
from application.services.residuos_incrementos import RAZON_SIN_CANTIDAD
from application.services.valoracion_directa import (
    MOTIVO_SINTETICA_SIN_CONTRATO,
    ValoracionDirectaBuilder,
)
from domain.models.valuation_envelope import (
    AlbaranLineContextDto,
    DocumentoValoracionDto,
    ValuationContextDto,
    ValuationEnvelope,
    ValuationEnvelopeMeta,
)

DOC = "7c1b2a10-0000-4000-8000-000000000318"
HORMIGON = "HA-25/F/12/XC2/F/P"
NOTAS = "INICIO DESCARGA 10:00 FIN DESCARGA 11:15"


def _blanca(mid, descripcion=HORMIGON, *, cantidad=6.0, unidad="m3", neto=None, precio=None, dto=None,
            partida=None, **ctx):
    return AlbaranLineContextDto(
        merge_line_id=mid, line_index=mid, descripcion=descripcion, unidad_medida=unidad,
        unidad_categoria="volume", cantidad=cantidad, precio_unitario_albaran=precio,
        importe_albaran=neto, precio_neto_albaran=neto, descuento_albaran=dto,
        codigo_partida_albaran=partida, contexto_linea=ContextoLinea(**ctx) if ctx else None,
    )


def _sobre(*blancas, familia="hormigon", mixto=False, fecha="2026-03-10"):
    return ValuationEnvelope(
        status="no_contract",
        meta=ValuationEnvelopeMeta(document_id=DOC, codigo_contrato=None, fecha_albaran=fecha),
        data=DocumentoValoracionDto(lineas=[]),
        context=ValuationContextDto(
            lineas_albaran=list(blancas),
            clasificacion=ClasificacionAlbaran(familia=familia, confianza_pct=95.0, motivo="t", mixto=mixto),
        ),
    )


def _construir(*blancas, **sobre):
    return ValoracionDirectaBuilder().construir(_sobre(*blancas, **sobre), DOC)


def _sinteticas(filas):
    return [f for f in filas if f.line_kind == "synthetic_modifier"]


def _una(filas, fuente):
    (fila,) = [f for f in _sinteticas(filas) if f.modifier_source == fuente]
    return fila


# ------------------------------------------------------------------ #
# R32, R33 · el hormigón completo, sin importes
# ------------------------------------------------------------------ #
def test_f133_r32_r33_hormigon_sin_importes():
    _, filas = _construir(_blanca(1, notas_tiempo=NOTAS, dto=10.0, partida="02.14"))
    (blanca,) = [f for f in filas if f.line_kind == "from_albaran"]
    sint = _sinteticas(filas)
    assert sorted(f.descripcion_linea for f in sint) == sorted([
        "INCREMENTO POR AÑO 2026 EN HORMIGÓN", "INCREMENTO POR CONSISTENCIA FLUIDA",
        "INCREMENTO POR ÁRIDO 12 EN HORMIGÓN", "INCREMENTO POR FIBRA DE POLIPROPILENO",
        "INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA", "INCREMENTO POR HORMIGÓN FRATASADO",
    ])
    for f in sint:
        assert f.merge_line_id is None and f.parent_merge_line_id == 1
        assert f.importe_calculado == 0.0 and f.importe_source == "calculated"
        assert f.importe_albaran_declarado is None
        assert f.precio_unitario_final is None and f.precio_unitario_contrato_db is None
        assert f.precio_unitario_source == "none" and f.precio_unitario_agreement == "neither"
        assert f.match_method == "no_match" and f.matched_contrato_line_id is None
        assert f.match_confidence_pct == 0.0
        derivada = f.derived_contrato_line_record
        assert derivada.origen == "nueva_no_match" and derivada.codigo_contrato == ""
        assert derivada.precio_unitario is None and derivada.descripcion_linea == f.descripcion_linea
        assert derivada.codigo_partida == "02.14"
        assert f.review_required is True and MOTIVO_SINTETICA_SIN_CONTRATO in f.review_reasons
        assert f.codigo_partida_final == blanca.codigo_partida_final == "02.14"
        assert f.partida_action == blanca.partida_action == "new_line_created"
        assert f.codigo_partida_albaran is None
        assert f.descuento_albaran_aplicado == 10.0
        assert f.modifier_reason and f.rol_linea
    assert blanca.importe_calculado is None and blanca.cantidad_albaran == 6.0


def test_f133_r33_cantidad_y_unidad_heredadas_salvo_las_de_la_tabla():
    _, filas = _construir(_blanca(1, notas_tiempo=NOTAS))
    anio = _una(filas, "year_albaran")
    assert (anio.cantidad_albaran, anio.cantidad_convertida, anio.factor_conversion) == (6.0, 6.0, 1.0)
    assert (anio.unidad_albaran, anio.unidad_contrato, anio.unidad_categoria) == ("m3", "m3", "volume")
    assert anio.derived_contrato_line_record.unidad_medida == "m3"
    tiempo = _una(filas, "tiempo_exceso")                                   # S8: minutos
    assert (tiempo.cantidad_albaran, tiempo.cantidad_convertida) == (15.0, 15.0)
    assert (tiempo.unidad_albaran, tiempo.unidad_contrato, tiempo.unidad_categoria) == ("min", "min", "time")
    assert tiempo.derived_contrato_line_record.unidad_medida == "min"


def test_f133_r33_s9_metros_que_faltan():
    _, filas = _construir(_blanca(1, "HA-25/B/20/XC2", cantidad=4.0, carga_incompleta=True))
    carga = _una(filas, "carga_incompleta")
    assert (carga.cantidad_albaran, carga.cantidad_convertida, carga.unidad_albaran) == (2.0, 2.0, "m3")
    assert carga.importe_calculado == 0.0


def test_f133_r33_sin_partida_la_sintetica_va_a_almacen_como_su_blanca():
    _, filas = _construir(_blanca(1, "HA-25/B/20/XC2"))
    anio = _una(filas, "year_albaran")
    assert anio.codigo_partida_final is None and anio.partida_action == "almacen_sin_partida"


def test_f133_r33_sin_descuento_ni_rol_en_la_blanca():
    _, filas = _construir(_blanca(1, "HA-25/B/20/XC2"))
    anio = _una(filas, "year_albaran")
    assert anio.descuento_albaran_aplicado is None
    assert anio.rol_linea == "incremento_year"


# ------------------------------------------------------------------ #
# R9, R31 · la cabecera
# ------------------------------------------------------------------ #
def test_f133_r9_cabecera_cuenta_las_sinteticas():
    cabecera, filas = _construir(_blanca(1, notas_tiempo=NOTAS), _blanca(2, "LADRILLO", tipo_familia="otro"))
    assert len(filas) == 2 + 6
    assert cabecera.total_lines == 8 and cabecera.lines_unmatched == 8
    assert cabecera.total_valorado == 0.0
    assert cabecera.review_required is True
    assert cabecera.review_reasons == ["valoracion_directa_albaran", "at_least_one_line_requires_review"]
    assert "no_contract_selected" not in cabecera.review_reasons
    assert esta_valorado(cabecera.status, [f.importe_calculado for f in filas]) is False


def test_f133_r31_con_importes_las_sinteticas_no_cambian_el_total():
    cabecera, filas = _construir(_blanca(1, "HA-25/B/12/XC2", neto=480.0, precio=80.0),
                                 _blanca(2, "HA-25/B/20/XC2", neto=320.5))
    assert cabecera.total_valorado == 800.5
    assert [f.importe_calculado for f in filas if f.line_kind == "from_albaran"] == [480.0, 320.5]
    assert {f.importe_calculado for f in _sinteticas(filas)} == {0.0}
    assert len(_sinteticas(filas)) == 3          # S1 ×2 y S3 (árido 12)
    assert cabecera.total_lines == 5 and cabecera.lines_unmatched == 5
    # Las sintéticas a 0 van a revisión: la cabecera también.
    assert cabecera.review_required is True
    assert cabecera.review_reasons == ["valoracion_directa_albaran", "at_least_one_line_requires_review"]
    assert esta_valorado(cabecera.status, [f.importe_calculado for f in filas]) is True


def test_f133_r31_sin_familia_ni_sinteticas_como_f075():
    cabecera, filas = _construir(_blanca(1, "LADRILLO", neto=10.0), familia="generico")
    assert _sinteticas(filas) == []
    assert cabecera.review_required is False and cabecera.review_reasons == ["valoracion_directa_albaran"]


# ------------------------------------------------------------------ #
# R36 · S12 con los contenedores sin contrato
# ------------------------------------------------------------------ #
def test_f133_r36_residuos_seis_metros_un_contenedor():
    _, filas = _construir(_blanca(1, "RCD MIXTO", unidad="M3", codigo_ler="170904", volumen_m3=6.0),
                          familia="residuos")
    (blanca,) = [f for f in filas if f.line_kind == "from_albaran"]
    ler = _una(filas, "gestion_residuos")
    assert ler.descripcion_linea == "INCREMENTO LER 170904"
    assert (ler.cantidad_albaran, ler.cantidad_convertida) == (1.0, 1.0)
    assert ler.importe_calculado == 0.0 and RAZON_SIN_CANTIDAD not in ler.review_reasons
    assert blanca.cantidad_albaran == 6.0 and blanca.cantidad_convertida == 6.0    # R8


def test_f133_r36_contenedores_explicitos():
    _, filas = _construir(_blanca(1, "RCD", codigo_ler="170904", contenedores=2.0), familia="residuos")
    assert _una(filas, "gestion_residuos").cantidad_albaran == 2.0


def test_f133_r36_sin_volumen_cantidad_nula_y_motivo():
    _, filas = _construir(_blanca(1, "RCD", codigo_ler="170904"), familia="residuos")
    ler = _una(filas, "gestion_residuos")
    assert ler.cantidad_albaran is None and ler.cantidad_convertida is None
    assert ler.factor_conversion is None
    assert RAZON_SIN_CANTIDAD in ler.review_reasons and ler.review_required is True
    assert ler.importe_calculado == 0.0


def test_f133_r36_en_un_mixto_con_contexto_linea():
    _, filas = _construir(
        _blanca(1, "RCD", tipo_familia="residuos", rol_linea="base", codigo_ler="170904", volumen_m3=3.0),
        _blanca(2, "HA-25/B/20/XC2", tipo_familia="hormigon", rol_linea="base"),
        familia="hormigon", mixto=True,
    )
    assert _una(filas, "gestion_residuos").parent_merge_line_id == 1
    assert _una(filas, "year_albaran").parent_merge_line_id == 2
    assert [f.rol_linea for f in filas if f.line_kind == "from_albaran"] == ["base", "base"]   # R35


# ------------------------------------------------------------------ #
# Pipeline · R13, R10 (02.14 ⇒ 02.14n), R11 con S12 y el log
# ------------------------------------------------------------------ #
def _valorar(envelope, **kw):
    from tests.test_f133_directa_sin_importes import _pipeline, _Repositorio

    repo = _Repositorio()
    _pipeline(envelope, repo, **kw).run(RunValuationRequest(document_id=DOC))
    ((cabecera, filas),) = repo.guardados
    return cabecera, filas


def test_f133_pipeline_r13_sin_ia_ni_builder_con_sinteticas():
    # _pipeline falla si se llama a IA4 o al ValuationBuilder.
    cabecera, filas = _valorar(_sobre(_blanca(1, notas_tiempo=NOTAS)))
    assert len(_sinteticas(filas)) == 6
    assert cabecera.provider_ia is None and cabecera.model_name is None
    assert all(f.ia_reasoning is None for f in filas if f.line_kind == "from_albaran")


def test_f133_pipeline_r10_partida_de_la_obra_0214_a_0214n():
    from application.services.normalizador_partidas import NormalizadorPartidas
    from tests.f076_sobres import PuertoFalso, lista_obra

    puerto = PuertoFalso(lista_obra("02.14n", "02.15", obra="0686"))
    normalizador = NormalizadorPartidas(partidas=puerto, alm_codigo_partida="ALM", activo=True,
                                        equivalente=True)
    cabecera, filas = _valorar(_sobre(_blanca(1, "HA-25/B/20/XC2", partida="02.14")), normalizador=normalizador)
    (blanca,) = [f for f in filas if f.line_kind == "from_albaran"]
    assert blanca.codigo_partida_final == "02.14n"
    assert blanca.codigo_partida_albaran == "02.14"
    assert "partida_equivalente:02.14>02.14n" in blanca.review_reasons
    assert blanca.partida_action == "new_line_created"
    anio = _una(filas, "year_albaran")
    assert anio.codigo_partida_final == "02.14n"
    assert anio.derived_contrato_line_record.codigo_partida == "02.14n"
    assert "partida_equivalente:02.14>02.14n" in cabecera.review_reasons


def test_f133_pipeline_r11_s12_sigue_a_su_blanca_nunca_almacen():
    from application.services.partida_residuos import MOTIVO_SIN_CAPITULO
    from tests.test_f111_pipeline import (
        SIN_CAPITULO,
        _guardado,
        _pipeline,
        _Puerto,
        _Repo,
    )
    from tests.test_f133_directa_sin_importes import _residuo_sin_importe

    repo = _Repo()
    _pipeline(_residuo_sin_importe(), repo, puerto=_Puerto(SIN_CAPITULO)).run(RunValuationRequest(document_id=DOC))
    _, filas = _guardado(repo)
    (base,) = [f for f in filas if f.line_kind == "from_albaran"]
    ler = _una(filas, "gestion_residuos")
    assert MOTIVO_SIN_CAPITULO in base.review_reasons and base.partida_action == "no_action"
    assert ler.partida_action == "no_action" and ler.codigo_partida_final is None


def test_f133_pipeline_r11_s12_con_la_partida_del_capitulo():
    from tests.test_f111_pipeline import _guardado, _pipeline, _Repo
    from tests.test_f133_directa_sin_importes import _residuo_sin_importe

    repo = _Repo()
    _pipeline(_residuo_sin_importe(), repo).run(RunValuationRequest(document_id=DOC))
    _, filas = _guardado(repo)
    (base,) = [f for f in filas if f.line_kind == "from_albaran"]
    ler = _una(filas, "gestion_residuos")
    assert base.codigo_partida_final == "32.01"
    assert ler.codigo_partida_final == "32.01" and ler.partida_action == base.partida_action
    assert ler.derived_contrato_line_record.codigo_partida == "32.01"


def test_f133_pipeline_log_cuenta_las_sinteticas(caplog):
    caplog.set_level(logging.INFO, logger="application.pipelines.run_valuation_pipeline")
    _valorar(_sobre(_blanca(1, notas_tiempo=NOTAS), _blanca(2, "LADRILLO", tipo_familia="otro", neto=5.0)))
    (mensaje,) = [r.getMessage() for r in caplog.records if "valoración directa" in r.getMessage()]
    assert "con 8 líneas, 1 sin importe, 6 sintéticas" in mensaje


def test_f133_r33_s12_va_en_ud_aunque_la_blanca_venga_en_m3_o_tn():
    # Enmienda de R33 (humano 2026-12-16): su cantidad son contenedores; con contrato también va en UD.
    for unidad in ("M3", "TN"):
        _, filas = _construir(_blanca(1, "RCD", unidad=unidad, codigo_ler="170904", volumen_m3=6.0),
                              familia="residuos")
        ler = _una(filas, "gestion_residuos")
        assert (ler.unidad_albaran, ler.unidad_contrato) == ("UD", "UD")
        assert ler.unidad_categoria == "count"
        assert ler.derived_contrato_line_record.unidad_medida == "UD"
        (blanca,) = [f for f in filas if f.line_kind == "from_albaran"]
        assert blanca.unidad_albaran == unidad                                  # la blanca no cambia


def test_f133_t11_r33_s8_con_cero_minutos_cantidad_cero_y_factor_uno():
    """(T11, mutación) Una cantidad 0 es cantidad: factor 1, no nulo como la
    S12 sin volumen."""
    _, filas = _construir(_blanca(1, notas_tiempo="INICIO DESCARGA 10:00 FIN DESCARGA 10:30"))
    s8 = _una(filas, "tiempo_exceso")
    assert (s8.cantidad_albaran, s8.cantidad_convertida, s8.factor_conversion) == (0.0, 0.0, 1.0)


def test_f133_t11_r33_sinteticas_con_su_razon_y_la_unidad_casada():
    """(T11) La razón corta del DTO va a ``ia_reasoning`` y la unidad es la de
    su propia derivada: ``unidad_category_match`` siempre verdadero."""
    _, filas = _construir(_blanca(1, notas_tiempo=NOTAS))
    sinteticas = _sinteticas(filas)
    assert sinteticas
    for fila in sinteticas:
        assert fila.ia_reasoning                      # la red de código trae la suya
        assert fila.unidad_category_match is True
    assert _una(filas, "tiempo_exceso").ia_reasoning == "Sintética sin contrato: importe a poner por el revisor"


def test_f133_t11_alinear_deja_la_sintetica_huerfana_como_esta():
    """(T11) Una sintética cuya blanca no está en la lista no se toca (ni
    rompe): alinear solo copia de una blanca que exista."""
    _, filas = _construir(_blanca(1, partida="01.02", notas_tiempo=NOTAS))
    huerfanas = _sinteticas(filas)
    antes = [(f.codigo_partida_final, f.partida_action) for f in huerfanas]
    ValoracionDirectaBuilder.alinear_sinteticas(huerfanas)
    assert [(f.codigo_partida_final, f.partida_action) for f in huerfanas] == antes


def test_f133_t11_equivalente_una_derivada_siempre_es_verdadera():
    """``derived_contrato_line_record is not None`` ⇔ ``derived_contrato_line_record``
    en ``alinear_sinteticas``: ``DerivedContratoLineRecord`` es un dataclass sin
    ``__bool__`` ni ``__len__``."""
    from domain.models.valuation_records import DerivedContratoLineRecord

    _, filas = _construir(_blanca(1, notas_tiempo=NOTAS))
    derivada = _sinteticas(filas)[0].derived_contrato_line_record
    assert isinstance(derivada, DerivedContratoLineRecord) and bool(derivada) is True
    assert not hasattr(DerivedContratoLineRecord, "__bool__")
    assert not hasattr(DerivedContratoLineRecord, "__len__")


def test_f133_t11_equivalente_nunca_hay_cero_contenedores():
    """``cantidad is None`` ⇔ ``not cantidad`` en la S12: el cálculo de
    contenedores da ``None`` o un entero ≥ 1, nunca 0 (explícitos < 1 no
    cuentan; el volumen redondea hacia arriba; la resta exige ≥ 1)."""
    from application.services.residuos_container_calc import (
        calcular_contenedores_residuos,
    )

    casos = [
        {}, {"contenedores": 0.0}, {"contenedores": 0.4}, {"volumen_m3": 0.0}, {"volumen_m3": 0.01},
        {"volumen_m3": 6.0}, {"contenedores_entregados": 1.0, "contenedores_retirados": 1.0},
        {"contenedores_entregados": 2.0, "contenedores_retirados": 1.0},
    ]
    for campos in casos:
        num = calcular_contenedores_residuos(contexto_linea=ContextoLinea(**campos),
                                             contrato_lines=[]).num_contenedores
        assert num is None or num >= 1, (campos, num)
