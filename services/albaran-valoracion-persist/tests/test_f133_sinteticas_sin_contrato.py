# tests/test_f133_sinteticas_sin_contrato.py
"""F-133 T22 · reglas de las sintéticas sin contrato (design §2 bis, R32, R37).

Sin contrato se crea toda sintética cuyo disparo se lee de la blanca base
(rol nulo o ``base``) y de su familia efectiva, a importe 0 y a revisión
(«crealas todas, y luego ya se borraran», humano 2026-12-15). Aquí, regla a
regla, cuándo dispara y cuándo no: S1 (y R37), S3, S5–S9, las bases, el dedupe
S4/S5 por FIBRA, S12 con LER y S13–S15 nunca. La red de código (S2, S4, S10,
S11) es la de ``sinteticas_de_codigo`` con ``contrato_lines=[]``.

Módulo puro: sin red, sin BBDD y sin LLM.
"""
from __future__ import annotations

import pytest
from ruesma_comun.contratos import ClasificacionAlbaran
from ruesma_comun.contratos.contexto_linea import ContextoLinea

from application.services.sinteticas_sin_contrato import sinteticas_sin_contrato
from domain.models.valuation_envelope import (
    AlbaranLineContextDto,
    DocumentoValoracionDto,
    ValuationContextDto,
    ValuationEnvelope,
    ValuationEnvelopeMeta,
)

DOC = "7c1b2a10-0000-4000-8000-000000000222"


def _blanca(mid, descripcion="HORMIGON HA-25/B/20/XC2", *, cantidad=6.0, unidad="m3", **ctx):
    contexto = ContextoLinea(**ctx) if ctx else None
    return AlbaranLineContextDto(merge_line_id=mid, line_index=mid, descripcion=descripcion,
                                 unidad_medida=unidad, cantidad=cantidad, contexto_linea=contexto)


def _sobre(*blancas, familia="hormigon", fecha="2026-03-10", mixto=False):
    clasificacion = (None if familia is None else
                     ClasificacionAlbaran(familia=familia, confianza_pct=95.0, motivo="t", mixto=mixto))
    return ValuationEnvelope(
        status="no_contract",
        meta=ValuationEnvelopeMeta(document_id=DOC, codigo_contrato=None, fecha_albaran=fecha),
        data=DocumentoValoracionDto(lineas=[]),
        context=ValuationContextDto(lineas_albaran=list(blancas), clasificacion=clasificacion),
    )


def _sint(*blancas, **sobre):
    return sinteticas_sin_contrato(envelope=_sobre(*blancas, **sobre))


def _por_rol(dtos, rol):
    return [d for d in dtos if d.rol_linea == rol]


def _descripciones(dtos):
    return [d.descripcion_linea for d in dtos]


# ------------------------------------------------------------------ #
# Lo común (R33 en el DTO): sin tarifa, colgadas de su base
# ------------------------------------------------------------------ #
def test_f133_t22_todas_sin_tarifa_y_colgadas_de_su_base():
    dtos = _sint(_blanca(1, "HA-25/F/12/XC2/F/P", notas_tiempo="INICIO DESCARGA 10:00 FIN DESCARGA 11:15"))
    assert dtos
    for d in dtos:
        assert d.line_kind == "synthetic_modifier"
        assert d.merge_line_id is None and d.parent_merge_line_id == 1
        assert d.match_method == "no_match" and d.matched_contrato_line_id is None
        assert d.precio_unitario_contrato_db is None and d.precio_unitario_pdf_inferido is None
        assert d.match_confidence_pct == 0.0


def test_f133_t22_hormigon_completo():
    dtos = _sint(_blanca(1, "HA-25/F/12/XC2/F/P", notas_tiempo="INICIO DESCARGA 10:00 FIN DESCARGA 11:15"))
    assert sorted(_descripciones(dtos)) == sorted([
        "INCREMENTO POR AÑO 2026 EN HORMIGÓN",                 # S1
        "INCREMENTO POR CONSISTENCIA FLUIDA",                  # S2
        "INCREMENTO POR ÁRIDO 12 EN HORMIGÓN",                 # S3
        "INCREMENTO POR FIBRA DE POLIPROPILENO",               # S4
        "INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA",         # S8
        "INCREMENTO POR HORMIGÓN FRATASADO",                   # S10
    ])


# ------------------------------------------------------------------ #
# S1 · R37 · incremento por año
# ------------------------------------------------------------------ #
def test_f133_s1_con_fecha_lleva_el_anio_del_albaran():
    (s1,) = _por_rol(_sint(_blanca(1)), "incremento_year")
    assert s1.descripcion_linea == "INCREMENTO POR AÑO 2026 EN HORMIGÓN"
    assert s1.modifier_source == "year_albaran"


@pytest.mark.parametrize("fecha", [None, "", "sin fecha", "1999-01-01"])
def test_f133_s1_sin_fecha_valida_texto_generico(fecha):
    (s1,) = _por_rol(_sint(_blanca(1), fecha=fecha), "incremento_year")
    assert s1.descripcion_linea == "INCREMENTO POR AÑO EN HORMIGÓN"


def test_f133_s1_una_por_base_de_hormigon():
    dtos = _sint(_blanca(1), _blanca(2))
    assert sorted(d.parent_merge_line_id for d in _por_rol(dtos, "incremento_year")) == [1, 2]


def test_f133_s1_no_en_otra_familia():
    assert _sint(_blanca(1, "LADRILLO"), familia="generico") == []
    assert _sint(_blanca(1, "LADRILLO"), familia=None) == []


# ------------------------------------------------------------------ #
# S3 · árido distinto de 20 (estándar sin contrato)
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("texto, arido", [("HA-25/B/12/XC2", 12), ("HA-25/B/40/IIa", 40)])
def test_f133_s3_arido_distinto_de_20_dispara(texto, arido):
    (s3,) = _por_rol(_sint(_blanca(1, texto)), "incremento_arido")
    assert s3.descripcion_linea == f"INCREMENTO POR ÁRIDO {arido} EN HORMIGÓN"
    assert s3.modifier_source == "codigo_producto"


@pytest.mark.parametrize("texto", ["HA-25/B/20/XC2", "HORMIGON HA-25", "HORMIGON EN MASA"])
def test_f133_s3_arido_20_o_sin_arido_no(texto):
    assert _por_rol(_sint(_blanca(1, texto)), "incremento_arido") == []


def test_f133_s3_lee_la_descripcion_extendida():
    dtos = _sint(_blanca(1, "HORMIGON", descripcion_extendida="HA-30/B/16/XC2"))
    assert _descripciones(_por_rol(dtos, "incremento_arido")) == ["INCREMENTO POR ÁRIDO 16 EN HORMIGÓN"]


# ------------------------------------------------------------------ #
# S5 · fibras por observaciones; dedupe con S4
# ------------------------------------------------------------------ #
def test_f133_s5_fibra_en_el_texto():
    dtos = _sint(_blanca(1, "HA-25/B/20/XC2", descripcion_extendida="CON FIBRAS DE ACERO"))
    (s5,) = [d for d in dtos if "FIBRA" in d.descripcion_linea]
    assert s5.descripcion_linea == "INCREMENTO POR FIBRA"
    assert s5.modifier_source == "observaciones" and s5.rol_linea == "incremento_aditivo"


@pytest.mark.parametrize("texto", ["HA-25/B/20/XC2 SIN FIBRA", "HA-25/B/20/XC2. NO LLEVA FIBRAS"])
def test_f133_s5_con_negacion_delante_no(texto):
    assert [d for d in _sint(_blanca(1, texto)) if "FIBRA" in d.descripcion_linea] == []


def test_f133_s5_dedupe_con_s4_por_la_clave_fibra():
    dtos = _sint(_blanca(1, "HA-25/B/20/XC2/P", descripcion_extendida="FIBRA POLIPROPILENO"))
    assert _descripciones([d for d in dtos if "FIBRA" in d.descripcion_linea]) == [
        "INCREMENTO POR FIBRA DE POLIPROPILENO"]


# ------------------------------------------------------------------ #
# S6 · «sin aditivo»
# ------------------------------------------------------------------ #
def test_f133_s6_sin_aditivo():
    dtos = _sint(_blanca(1, "HM-20/P/20/I SIN ADITIVO"))
    (s6,) = [d for d in dtos if d.descripcion_linea == "INCREMENTO POR SIN ADITIVO"]
    assert s6.modifier_source == "observaciones" and s6.rol_linea == "incremento_aditivo"


def test_f133_s6_no_sin_la_frase():
    assert [d for d in _sint(_blanca(1, "HM-20/P/20/I CON ADITIVO")) if "ADITIVO" in d.descripcion_linea] == []


# ------------------------------------------------------------------ #
# S7 · aditivos especiales (lista cerrada, sin negación en la frase)
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("texto, aditivo", [
    ("HA-25/B/20/XC2 ACELERANTE", "ACELERANTE"),
    ("HA-25/B/20/XC2 CON ANTICONGELANTE", "ANTICONGELANTE"),
    ("HA-25/B/20/XC2 RETARDANTE 2H", "RETARDANTE"),
    ("HA-25/B/20/XC2 HIDRÓFUGO", "HIDROFUGO"),
])
def test_f133_s7_aditivo_especial(texto, aditivo):
    (s7,) = [d for d in _sint(_blanca(1, texto)) if d.descripcion_linea == f"INCREMENTO POR {aditivo}"]
    assert s7.modifier_source == "observaciones" and s7.rol_linea == "incremento_aditivo"


@pytest.mark.parametrize("texto", [
    "HA-25/B/20/XC2 SIN ACELERANTE",
    "HA-25/B/20/XC2 NO RETARDANTE",
    "HA-25/B/20/XC2 AURAMIX 350",          # aditivo de planta: S14, nunca
    "HA-25/B/20/XC2 STRUCT",
])
def test_f133_s7_negado_o_de_planta_no(texto):
    dtos = _sint(_blanca(1, texto))
    assert [d for d in dtos if d.rol_linea == "incremento_aditivo"] == []


def test_f133_s7_la_negacion_es_de_su_frase():
    dtos = _sint(_blanca(1, "HA-25/B/20/XC2 SIN FIBRA. ANTICONGELANTE"))
    assert _descripciones(_por_rol(dtos, "incremento_aditivo")) == ["INCREMENTO POR ANTICONGELANTE"]


def test_f133_s7_dos_aditivos_dos_filas():
    dtos = _sint(_blanca(1, "HA-25/B/20/XC2 ACELERANTE E HIDROFUGO"))
    assert sorted(_descripciones(_por_rol(dtos, "incremento_aditivo"))) == [
        "INCREMENTO POR ACELERANTE", "INCREMENTO POR HIDROFUGO"]


# ------------------------------------------------------------------ #
# S8 · tiempo de descarga (D15)
# ------------------------------------------------------------------ #
def _s8(dtos):
    return [d for d in dtos if d.modifier_source == "tiempo_exceso"]


def test_f133_s8_declarado():
    (s8,) = _s8(_sint(_blanca(1, exceso_declarado_min=25.0,
                              notas_tiempo="INICIO DESCARGA 10:00 FIN DESCARGA 12:00")))
    assert s8.cantidad_override == 25.0
    assert s8.rol_linea == "incremento_tiempo"
    assert s8.descripcion_linea == "INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA"


@pytest.mark.parametrize("notas, minutos", [
    ("INICIO DESCARGA 10:00 FIN DESCARGA 11:15", 15.0),
    ("Carga 09:17, inicio descarga 09:58, fin descarga 10:28", 0.0),
    ("inicio_descarga=10:05; fin_descarga=11:40", 35.0),
    ("Hora inicio descarga 23:30 - hora fin descarga 00:45", 15.0),
])
def test_f133_s8_inicio_y_fin(notas, minutos):
    (s8,) = _s8(_sint(_blanca(1, notas_tiempo=notas)))
    assert s8.cantidad_override == minutos


@pytest.mark.parametrize("notas", [None, "", "Carga 09:17, llegada a obra 09:36", "fin descarga 10:28",
                                   "inicio descarga 10:00"])
def test_f133_s8_sin_horas_no(notas):
    assert _s8(_sint(_blanca(1, notas_tiempo=notas))) == []


def test_f133_s8_no_si_una_blanca_extra_tiempo_apunta_a_la_base():
    dtos = _sint(_blanca(1, notas_tiempo="INICIO DESCARGA 10:00 FIN DESCARGA 11:15"),
                 _blanca(2, "EXCESO DESCARGA", cantidad=15.0, unidad="min", rol_linea="extra_tiempo",
                         ref_linea_base=1))
    assert _s8(dtos) == []


def test_f133_s8_la_extra_tiempo_de_otra_base_no_cuenta():
    dtos = _sint(_blanca(1, notas_tiempo="INICIO DESCARGA 10:00 FIN DESCARGA 11:15"),
                 _blanca(3, exceso_declarado_min=5.0),
                 _blanca(2, "EXCESO DESCARGA", cantidad=15.0, unidad="min", rol_linea="extra_tiempo",
                         ref_linea_base=3))
    assert [d.parent_merge_line_id for d in _s8(dtos)] == [1]


# ------------------------------------------------------------------ #
# S9 · carga incompleta, señal A (D16)
# ------------------------------------------------------------------ #
def _s9(dtos):
    return [d for d in dtos if d.modifier_source == "carga_incompleta"]


def test_f133_s9_senal_del_contexto():
    (s9,) = _s9(_sint(_blanca(1, cantidad=4.0, carga_incompleta=True)))
    assert s9.cantidad_override == 2.0
    assert s9.rol_linea == "incremento_carga_incompleta"
    assert s9.descripcion_linea == "INCREMENTO POR CARGA INCOMPLETA"


def test_f133_s9_senal_en_el_texto_y_sin_negativos():
    (s9,) = _s9(_sint(_blanca(1, "HA-25/B/20/XC2 CARGA INCOMPLETA", cantidad=7.0)))
    assert s9.cantidad_override == 0.0


def test_f133_s9_sin_cantidad_leida_cantidad_nula():
    (s9,) = _s9(_sint(_blanca(1, cantidad=None, carga_incompleta=True)))
    assert s9.cantidad_override is None


@pytest.mark.parametrize("extra", [{}, {"carga_incompleta": False}, {"m3_no_transportados": 2.0}])
def test_f133_s9_sin_senal_no(extra):
    # Una cuba pequeña sin señal no dispara (D16 b); m³ no transportados es S15: nunca.
    assert _s9(_sint(_blanca(1, cantidad=3.0, **extra))) == []


# ------------------------------------------------------------------ #
# Bases · familia efectiva
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("rol", ["transporte", "extra_tiempo", "operario", "otro"])
def test_f133_t22_solo_bases_con_rol_nulo_o_base(rol):
    assert _sint(_blanca(1, "HA-25/F/12/XC2 ACELERANTE", rol_linea=rol, ref_linea_base=9)) == []


def test_f133_t22_rol_base_explicito_si():
    assert _por_rol(_sint(_blanca(1, rol_linea="base")), "incremento_year")


def test_f133_t22_familia_por_linea_en_un_mixto():
    dtos = _sint(_blanca(1, tipo_familia="hormigon"), _blanca(2, "LADRILLO"), familia="hormigon", mixto=True)
    assert [d.parent_merge_line_id for d in _por_rol(dtos, "incremento_year")] == [1]


def test_f133_t22_la_familia_de_la_linea_manda():
    assert _sint(_blanca(1, "HA-25/F/12/XC2", tipo_familia="otro")) == []


# ------------------------------------------------------------------ #
# S12 · incremento por LER (residuos)
# ------------------------------------------------------------------ #
def test_f133_s12_residuos_con_ler():
    (s12,) = _sint(_blanca(1, "RCD MIXTO", cantidad=6.0, codigo_ler="17 09 04", volumen_m3=6.0),
                   familia="residuos")
    assert s12.descripcion_linea == "INCREMENTO LER 170904"
    assert s12.modifier_source == "gestion_residuos" and s12.rol_linea == "incremento_residuos"
    assert s12.match_method == "no_match" and s12.precio_unitario_contrato_db is None


def test_f133_s12_sin_ler_no():
    assert _sint(_blanca(1, "RCD MIXTO", volumen_m3=6.0), familia="residuos") == []


def test_f133_s12_en_un_mixto_con_familia_por_linea():
    dtos = _sint(_blanca(1, "RCD", tipo_familia="residuos", codigo_ler="170904"),
                 _blanca(2, "HA-25/B/20/XC2", tipo_familia="hormigon"), familia="hormigon", mixto=True)
    assert [d.parent_merge_line_id for d in _por_rol(dtos, "incremento_residuos")] == [1]


# ------------------------------------------------------------------ #
# S13–S15 · nunca
# ------------------------------------------------------------------ #
def test_f133_s13_a_s15_nunca():
    dtos = _sint(_blanca(1, "HA-25/B/20/XC2 AURAMIX GESTION DE RESIDUOS", cantidad=3.0,
                         m3_no_transportados=3.0))
    assert _descripciones(dtos) == ["INCREMENTO POR AÑO 2026 EN HORMIGÓN"]


# ------------------------------------------------------------------ #
# T11 · mutación: los huecos que dejaron vivos los supervivientes
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("texto, esperada", [
    ("FIBRAS DE POLIPROPILENO", "INCREMENTO POR FIBRA"),   # la clave al principio de la frase
    ("ANTICONGELANTE 2 KG", "INCREMENTO POR ANTICONGELANTE"),
    ("HA-25/B/20/XC2. FIBRA METALICA", "INCREMENTO POR FIBRA"),
])
def test_f133_t11_s5_s7_la_clave_al_principio_de_la_frase_dispara(texto, esperada):
    assert _descripciones(_por_rol(_sint(_blanca(1, texto)), "incremento_aditivo")) == [esperada]


@pytest.mark.parametrize("notas, minutos", [
    ("INICIO DESCARGA 10:00 FIN DESCARGA 10:00", 0.0),     # mismo minuto: no es pasar la medianoche
    ("INICIO DESCARGA 00:00 FIN DESCARGA 01:30", 30.0),    # medianoche es una hora válida
    ("INICIO DESCARGA 23:00 FIN DESCARGA 00:00", 0.0),
])
def test_f133_t11_s8_horas_limite(notas, minutos):
    (s8,) = _s8(_sint(_blanca(1, notas_tiempo=notas)))
    assert s8.cantidad_override == minutos


def test_f133_t11_s1_motivo_con_y_sin_fecha():
    (con,) = _por_rol(_sint(_blanca(1)), "incremento_year")
    (sin,) = _por_rol(_sint(_blanca(1), fecha=None), "incremento_year")
    assert con.modifier_reason == "Sin contrato: incremento por año 2026."
    assert sin.modifier_reason == "Sin contrato: incremento por año, sin fecha del albarán."


def test_f133_t11_s9_cantidad_leida_cero_faltan_seis():
    (s9,) = _s9(_sint(_blanca(1, cantidad=0.0, carga_incompleta=True)))
    assert s9.cantidad_override == 6.0
    assert s9.modifier_reason == "Sin contrato: carga incompleta (leída 0.0, mínimo 6)."


def test_f133_t11_s9_sin_cantidad_el_motivo_lo_dice():
    (s9,) = _s9(_sint(_blanca(1, cantidad=None, carga_incompleta=True)))
    assert s9.modifier_reason == "Sin contrato: carga incompleta (leída —, mínimo 6)."


def test_f133_t11_s12_dedupe_por_rol_entre_reglas(monkeypatch):
    """Una segunda regla de residuos con el mismo rol y sin el LER en el texto
    es la misma sintética: no se emite dos veces (dedupe por rol, no solo por
    claves)."""
    from application.services import sinteticas_sin_contrato as modulo
    from domain.models.valuation_envelope import LineValuationDto

    def otra(*, ctx, base, contrato_lines):
        return LineValuationDto(merge_line_id=None, line_kind="synthetic_modifier",
                                parent_merge_line_id=base.merge_line_id, rol_linea="incremento_residuos",
                                descripcion_linea="OTRO INCREMENTO DE GESTION", match_method="no_match")

    monkeypatch.setattr(modulo, "REGLAS_SINTETICAS_RESIDUOS", [*modulo.REGLAS_SINTETICAS_RESIDUOS, otra])
    dtos = _sint(_blanca(1, "RCD MIXTO", codigo_ler="170904", volumen_m3=6.0), familia="residuos")
    assert _descripciones(dtos) == ["INCREMENTO LER 170904"]


# Mutantes equivalentes (T11), con su demostración ejecutable.
def test_f133_t11_equivalente_un_match_de_re_siempre_es_verdadero():
    """``if match is None`` ⇔ ``if not match`` en ``_minutos``: ``re.Match`` no
    define ``__bool__`` ni ``__len__``, así que todo match es verdadero."""
    import re

    match = re.search(r"(\d\d):(\d\d)", "00:00")
    assert match is not None and bool(match) is True
    assert not hasattr(type(match), "__bool__") and not hasattr(type(match), "__len__")


def test_f133_t11_equivalente_un_contexto_linea_siempre_es_verdadero():
    """``ctx is not None`` ⇔ ``ctx`` en S8: un ``ContextoLinea`` (pydantic) no
    define ``__bool__`` ni ``__len__``; vacío también es verdadero."""
    assert bool(ContextoLinea()) is True
    assert not hasattr(ContextoLinea, "__bool__") and not hasattr(ContextoLinea, "__len__")


def test_f133_t11_equivalente_el_indice_de_la_base_no_cuenta():
    """``bases=[(0, base)]`` ⇔ ``[(1, base)]``: ``sinteticas_de_codigo`` descarta
    el índice (``for _, base in bases``)."""
    from application.services.valuation_builder import sinteticas_de_codigo
    from domain.models.valuation_envelope import LineValuationDto

    blanca = _blanca(1, "HA-25/F/12/XC2/F/P")
    base = LineValuationDto(merge_line_id=1, match_method="no_match")
    clasificacion = _sobre(blanca).context.clasificacion

    def con(indice):
        return [d.model_dump() for d in sinteticas_de_codigo(
            bases=[(indice, base)], albaran_by_id={1: blanca}, clasificacion=clasificacion,
            contrato_lines=[], sinteticas=[])]

    assert con(0) == con(1) and con(0)


def test_f133_t11_red_de_codigo_lee_la_descripcion_extendida():
    dtos = _sint(_blanca(1, "HORMIGON", descripcion_extendida="HA-25/F/20/XC2"))
    assert "INCREMENTO POR CONSISTENCIA FLUIDA" in _descripciones(dtos)


def test_f133_t11_red_de_codigo_tarifa_solo_por_el_nombre():
    """(R30, código extraído en T17) Con contrato, la consistencia se tarifa
    por «CONSISTENCIA + nombre» y, si no, solo por el nombre."""
    from application.services.valuation_builder import sinteticas_de_codigo
    from domain.models.valuation_envelope import (
        ContratoLineContextDto,
        LineValuationDto,
    )

    blanca = _blanca(1, "HA-25/F/20/XC2")
    linea = ContratoLineContextDto(contrato_line_id=77, codigo_contrato="C", descripcion="PLUS HORMIGON FLUIDA",
                                   precio_unitario=4.5)
    (s2,) = sinteticas_de_codigo(
        bases=[(0, LineValuationDto(merge_line_id=1, match_method="no_match"))], albaran_by_id={1: blanca},
        clasificacion=_sobre(blanca).context.clasificacion, contrato_lines=[linea], sinteticas=[])
    assert (s2.matched_contrato_line_id, s2.precio_unitario_contrato_db, s2.match_method) == (77, 4.5, "semantic")


def test_f133_t11_equivalente_una_tarifa_siempre_es_verdadera():
    """``tarifa is not None`` ⇔ ``tarifa`` en ``_dto_red_codigo`` (log,
    ``match_method``, precio y razón): la tarifa es un ``ContratoLineContextDto``
    (pydantic) sin ``__bool__`` ni ``__len__``."""
    from domain.models.valuation_envelope import ContratoLineContextDto

    tarifa = ContratoLineContextDto(contrato_line_id=1, codigo_contrato="C")
    assert bool(tarifa) is True
    assert not hasattr(ContratoLineContextDto, "__bool__") and not hasattr(ContratoLineContextDto, "__len__")


def test_f133_t11_equivalente_una_designacion_siempre_es_verdadera():
    """``desig is not None`` ⇔ ``desig`` en la red de código:
    ``DesignacionHormigon`` es un dataclass congelado sin ``__bool__`` ni
    ``__len__``."""
    from application.services.designacion_hormigon import (
        DesignacionHormigon,
        parsear_designacion_hormigon,
    )

    desig = parsear_designacion_hormigon("HA-25/B/20/XC2")
    assert isinstance(desig, DesignacionHormigon) and bool(desig) is True
    assert not hasattr(DesignacionHormigon, "__bool__") and not hasattr(DesignacionHormigon, "__len__")
