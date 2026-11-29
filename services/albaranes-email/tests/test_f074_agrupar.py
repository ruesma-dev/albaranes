# tests/test_f074_agrupar.py
"""F-074 T1 · dominio de la segmentación: qué páginas forman un albarán.

La IA propone (``inicia_albaran``); el código solo SEPARA (R1): confianza baja
(R5), número ilegible o distinto (R6 estricta), copia (R27), otro proveedor u
otra obra (R28) y grupo demasiado largo (R7). Datos sintéticos: ni números de
albarán, ni proveedores, ni importes reales.
"""
from __future__ import annotations

import random
from decimal import Decimal

import pytest
from domain.models.segmentacion import (
    TOPE_LINEAS,
    Agrupacion,
    LineaResumen,
    PaginaSegmentada,
    SegmentacionPdf,
    agrupar_paginas,
    normalizar,
    resumen_lineas,
)
from pydantic import ValidationError

CONF = 80
TOPE = 10


def _p(pagina: int, inicia: bool = False, *, conf: int = 95, num: str | None = "A1", **extra) -> PaginaSegmentada:
    return PaginaSegmentada(
        pagina=pagina, inicia_albaran=inicia, confianza_pct=conf, numero_albaran=num, **extra
    )


def _agrupar(paginas: list[PaginaSegmentada], *, total: int | None = None, tope: int = TOPE) -> Agrupacion | None:
    return agrupar_paginas(
        SegmentacionPdf(paginas=paginas),
        total_paginas=len(paginas) if total is None else total,
        confianza_min=CONF,
        max_paginas_grupo=tope,
    )


def _lineas(*pares: tuple[float | None, float | None]) -> list[LineaResumen]:
    return [LineaResumen(cantidad=c, importe=i) for c, i in pares]


# ----------------------------------------------------------------- modelos (R19)
def test_f074_r19_modelos_estrictos_rechazan_campos_de_mas():
    with pytest.raises(ValidationError):
        PaginaSegmentada(pagina=1, inicia_albaran=True, confianza_pct=90, otro="x")
    with pytest.raises(ValidationError):
        SegmentacionPdf(paginas=[], sobra=1)
    with pytest.raises(ValidationError):
        LineaResumen(cantidad=1, importe=2, unidad="m3")


@pytest.mark.parametrize("pagina, conf", [(0, 50), (1, -1), (1, 101)])
def test_f074_r19_rangos_de_pagina_y_confianza(pagina, conf):
    with pytest.raises(ValidationError):
        PaginaSegmentada(pagina=pagina, inicia_albaran=True, confianza_pct=conf)


def test_f074_r19_limites_validos_y_opcionales_por_defecto():
    p = PaginaSegmentada(pagina=1, inicia_albaran=False, confianza_pct=0)
    q = PaginaSegmentada(pagina=1, inicia_albaran=False, confianza_pct=100)
    assert q.confianza_pct == 100
    assert p.numero_albaran is None and p.indicio == "" and p.lineas == []
    assert p.proveedor_cif is None and p.proveedor_nombre is None
    assert p.obra_codigo is None and p.obra_nombre is None


# ----------------------------------------------------------------- normalizar (R6)
@pytest.mark.parametrize(
    "valor, esperado",
    [("12.345-a", "12345A"), (" ab 7/9 ", "AB79"), ("x", "X"), ("--", None), ("", None), (None, None)],
)
def test_f074_r6_normalizar(valor, esperado):
    assert normalizar(valor) == esperado


# ----------------------------------------------------------------- resumen (R27)
def test_f074_r27_resumen_redondea_y_quita_pares_vacios():
    p = _p(1, True, lineas=_lineas((1.23456, 10.005), (None, None), (2, None), (None, 3.14159)))
    assert resumen_lineas(p) == (
        (Decimal("1.235"), Decimal(str(round(10.005, 2)))),
        (Decimal(2), None),
        (None, Decimal("3.14")),
    )


def test_f074_r27_resumen_solo_las_primeras_ocho_con_valor():
    pares = [(None, None)] + [(float(i), float(i)) for i in range(1, 12)]
    p = _p(1, True, lineas=_lineas(*pares))
    resumen = resumen_lineas(p)
    assert TOPE_LINEAS == 8
    assert len(resumen) == 8
    assert resumen[0] == (Decimal("1.0"), Decimal("1.0"))
    assert resumen[-1] == (Decimal("8.0"), Decimal("8.0"))


def test_f074_r27_resumen_vacio_sin_lineas():
    assert resumen_lineas(_p(1, True)) == ()


# ----------------------------------------------------------------- agrupar (R4–R8, R13)
def test_f074_r4_una_pagina_que_no_inicia_se_une():
    r = _agrupar([_p(1, True), _p(2), _p(3)])
    assert r == Agrupacion(rangos=((1, 3),), cortes=(), copias=())


def test_f074_r4_inicia_albaran_abre_grupo_con_motivo_ia():
    r = _agrupar([_p(1, True), _p(2), _p(3, True, num="B2"), _p(4, num="B2")])
    assert r.rangos == ((1, 2), (3, 4))
    assert r.cortes == ((3, "ia"),)


def test_f074_r4_la_pagina_uno_siempre_abre_aunque_diga_false():
    r = _agrupar([_p(1, False, conf=10, num=None), _p(2, num=None)])
    assert r.rangos[0][0] == 1
    assert all(pagina >= 2 for pagina, _ in r.cortes)


def test_f074_r5_confianza_baja_abre_grupo():
    r = _agrupar([_p(1, True), _p(2, conf=CONF - 1)])
    assert r.rangos == ((1, 1), (2, 2))
    assert r.cortes == ((2, "confianza"),)


def test_f074_r5_confianza_en_el_umbral_se_une():
    assert _agrupar([_p(1, True), _p(2, conf=CONF)]).rangos == ((1, 2),)


@pytest.mark.parametrize("num1, num2", [(None, "A1"), ("A1", None), (None, None), ("--", "A1")])
def test_f074_r6_sin_numero_abre_grupo(num1, num2):
    r = _agrupar([_p(1, True, num=num1), _p(2, num=num2)])
    assert r.rangos == ((1, 1), (2, 2))
    assert r.cortes == ((2, "sin_numero"),)


def test_f074_r6_numero_distinto_abre_grupo():
    r = _agrupar([_p(1, True, num="A1"), _p(2, num="A2")])
    assert r.cortes == ((2, "numero_distinto"),)


def test_f074_r6_numero_igual_normalizado_se_une():
    assert _agrupar([_p(1, True, num="12.345-a"), _p(2, num="12345A")]).rangos == ((1, 2),)


def test_f074_r6_el_numero_del_grupo_es_el_de_la_pagina_que_lo_abrio():
    # La 3 trae el número de la 2, pero el grupo lo abrió la 1 con otro.
    r = _agrupar([_p(1, True, num="A1"), _p(2, num="A1"), _p(3, num="A1"), _p(4, num="A9")])
    assert r.rangos == ((1, 3), (4, 4))
    assert r.cortes == ((4, "numero_distinto"),)


def test_f074_r27_copia_abre_grupo_y_anota_la_primera_igual():
    lineas = _lineas((1, 10), (2, 20))
    r = _agrupar([_p(1, True, lineas=lineas), _p(2, lineas=_lineas((5, 5))), _p(3, lineas=lineas)])
    assert r.rangos == ((1, 2), (3, 3))
    assert r.cortes == ((3, "copia"),)
    assert r.copias == ((3, 1),)


def test_f074_r27_copia_con_inicia_true_es_motivo_ia_y_se_anota():
    lineas = _lineas((1, 10))
    r = _agrupar([_p(1, True, lineas=lineas), _p(2, True, lineas=lineas)])
    assert r.cortes == ((2, "ia"),)
    assert r.copias == ((2, 1),)


def test_f074_r27_copia_de_la_segunda_pagina_igual_del_grupo():
    a, b = _lineas((1, 1)), _lineas((2, 2))
    r = _agrupar([_p(1, True, lineas=a), _p(2, lineas=b), _p(3, lineas=b)])
    assert r.copias == ((3, 2),)


def test_f074_r27_copia_solo_dentro_del_grupo_en_curso():
    a = _lineas((1, 1))
    r = _agrupar([_p(1, True, lineas=a), _p(2, True, num="B", lineas=_lineas((3, 3))), _p(3, num="B", lineas=a)])
    assert r.rangos == ((1, 1), (2, 3))
    assert r.copias == ()


def test_f074_r27_pagina_sin_lineas_nunca_es_copia():
    r = _agrupar([_p(1, True), _p(2), _p(3, lineas=_lineas((None, None)))])
    assert r.rangos == ((1, 3),)
    assert r.copias == ()


def test_f074_r27_lineas_distintas_se_unen():
    r = _agrupar([_p(1, True, lineas=_lineas((1, 1))), _p(2, lineas=_lineas((1, 2)))])
    assert r.rangos == ((1, 2),)


def test_f074_r28_cif_distinto_abre_grupo():
    r = _agrupar([_p(1, True, proveedor_cif="B00000001"), _p(2, proveedor_cif="B00000002")])
    assert r.cortes == ((2, "proveedor"),)


def test_f074_r28_cif_igual_manda_sobre_el_nombre():
    r = _agrupar([
        _p(1, True, proveedor_cif="b-0000000-1", proveedor_nombre="PROV UNO"),
        _p(2, proveedor_cif="B00000001", proveedor_nombre="OTRO"),
    ])
    assert r.rangos == ((1, 2),)


def test_f074_r28_sin_cif_en_uno_compara_nombres():
    r = _agrupar([
        _p(1, True, proveedor_cif="B00000001", proveedor_nombre="Prov Uno"),
        _p(2, proveedor_nombre="Prov Dos"),
    ])
    assert r.cortes == ((2, "proveedor"),)
    r = _agrupar([_p(1, True, proveedor_nombre="prov. uno"), _p(2, proveedor_nombre="PROV UNO")])
    assert r.rangos == ((1, 2),)


def test_f074_r28_falta_el_proveedor_no_separa():
    assert _agrupar([_p(1, True), _p(2, proveedor_cif="B1", proveedor_nombre="X")]).rangos == ((1, 2),)
    assert _agrupar([_p(1, True, proveedor_cif="B1"), _p(2)]).rangos == ((1, 2),)


def test_f074_r28_el_proveedor_del_grupo_es_el_primero_legible():
    # La 1 no trae proveedor; la 2 sí y se une; la 3 trae otro: separa.
    r = _agrupar([_p(1, True), _p(2, proveedor_cif="B1"), _p(3, proveedor_cif="B2")])
    assert r.rangos == ((1, 2), (3, 3))
    assert r.cortes == ((3, "proveedor"),)
    # El primero legible no lo pisa uno posterior distinto que ya separó.
    r = _agrupar([_p(1, True, proveedor_nombre="UNO"), _p(2, proveedor_nombre="UNO"), _p(3, proveedor_nombre="DOS")])
    assert r.cortes == ((3, "proveedor"),)


def test_f074_r28_obra_codigo_y_nombre():
    r = _agrupar([_p(1, True, obra_codigo="0001"), _p(2, obra_codigo="0002")])
    assert r.cortes == ((2, "obra"),)
    r = _agrupar([_p(1, True, obra_codigo="0001", obra_nombre="A"), _p(2, obra_codigo="0001", obra_nombre="B")])
    assert r.rangos == ((1, 2),)
    r = _agrupar([_p(1, True, obra_nombre="Obra A"), _p(2, obra_codigo="0002", obra_nombre="Obra B")])
    assert r.cortes == ((2, "obra"),)
    r = _agrupar([_p(1, True), _p(2, obra_nombre="Obra B"), _p(3, obra_nombre="Obra C")])
    assert r.cortes == ((3, "obra"),)
    assert _agrupar([_p(1, True, obra_codigo="1"), _p(2)]).rangos == ((1, 2),)


def test_f074_r4_orden_de_las_reglas_da_el_primer_motivo():
    lineas = _lineas((1, 1))
    base = {"lineas": lineas, "proveedor_cif": "B1", "obra_codigo": "O1"}
    otra = {"lineas": lineas, "proveedor_cif": "B2", "obra_codigo": "O2"}
    casos = [
        (dict(conf=10, num="Z", **otra), "confianza"),
        (dict(num=None, **otra), "sin_numero"),
        (dict(num="Z", **otra), "numero_distinto"),
        (dict(**otra), "copia"),
        ({"lineas": _lineas((9, 9)), "proveedor_cif": "B2", "obra_codigo": "O2"}, "proveedor"),
        ({"lineas": _lineas((9, 9)), "proveedor_cif": "B1", "obra_codigo": "O2"}, "obra"),
    ]
    for kwargs, motivo in casos:
        r = _agrupar([_p(1, True, **base), _p(2, **kwargs)])
        assert r.cortes == ((2, motivo),), motivo


def test_f074_r7_grupo_mayor_que_el_tope_sale_pagina_a_pagina():
    r = _agrupar([_p(1, True)] + [_p(k) for k in range(2, 5)] + [_p(5, True, num="B"), _p(6, num="B")], tope=3)
    assert r.rangos == ((1, 1), (2, 2), (3, 3), (4, 4), (5, 6))
    assert r.cortes == ((2, "tope_grupo"), (3, "tope_grupo"), (4, "tope_grupo"), (5, "ia"))


def test_f074_r7_grupo_igual_al_tope_se_conserva():
    assert _agrupar([_p(1, True), _p(2), _p(3)], tope=3).rangos == ((1, 3),)


def test_f074_r7_el_tope_conserva_el_corte_de_la_primera_del_grupo():
    r = _agrupar([_p(1, True), _p(2, True, num="B"), _p(3, num="B"), _p(4, num="B")], tope=2)
    assert r.rangos == ((1, 1), (2, 2), (3, 3), (4, 4))
    assert r.cortes == ((2, "ia"), (3, "tope_grupo"), (4, "tope_grupo"))


@pytest.mark.parametrize(
    "paginas, total",
    [([1, 2], 3), ([1, 1, 2], 3), ([1, 3], 2), ([2, 3], 2), ([], 1), ([1, 2, 3], 2)],
)
def test_f074_r8_respuesta_que_no_cubre_1_a_n_es_none(paginas, total):
    assert _agrupar([_p(k, True) for k in paginas], total=total) is None


def test_f074_r8_paginas_desordenadas_se_recorren_en_orden():
    r = _agrupar([_p(3), _p(1, True), _p(2)])
    assert r.rangos == ((1, 3),)


# ----------------------------------------------------------------- propiedades (R1, R13)
def _pagina_aleatoria(rng: random.Random, k: int) -> PaginaSegmentada:
    pequeno = lambda opciones: rng.choice(opciones)
    return PaginaSegmentada(
        pagina=k,
        inicia_albaran=rng.random() < 0.3,
        confianza_pct=rng.choice([0, 50, 79, 80, 81, 100]),
        numero_albaran=pequeno([None, "A1", "a-1", "B2", "", "c3"]),
        lineas=_lineas(*[(pequeno([None, 1.0, 2.0]), pequeno([None, 1.0])) for _ in range(rng.randint(0, 3))]),
        proveedor_cif=pequeno([None, "B1", "B2"]),
        proveedor_nombre=pequeno([None, "UNO", "DOS"]),
        obra_codigo=pequeno([None, "O1", "O2"]),
        obra_nombre=pequeno([None, "OBRA A", "OBRA B"]),
    )


def _entradas(n_casos: int = 600):
    rng = random.Random(20261127)
    for _ in range(n_casos):
        n = rng.randint(1, 16)
        paginas = [_pagina_aleatoria(rng, k) for k in range(1, n + 1)]
        rng.shuffle(paginas)
        yield paginas, n, rng.randint(1, 6)


def test_f074_r13_propiedad_cubre_1_a_n_una_sola_vez():
    for paginas, n, tope in _entradas():
        r = _agrupar(paginas, total=n, tope=tope)
        cubiertas = [k for desde, hasta in r.rangos for k in range(desde, hasta + 1)]
        assert cubiertas == list(range(1, n + 1))
        assert all(desde <= hasta and hasta - desde + 1 <= tope for desde, hasta in r.rangos)
        aperturas = {desde for desde, _ in r.rangos if desde >= 2}
        assert {k for k, _ in r.cortes} == aperturas


def test_f074_r1_propiedad_nunca_une_lo_que_debe_separarse():
    for paginas, n, tope in _entradas():
        por_pagina = {p.pagina: p for p in paginas}
        r = _agrupar(paginas, total=n, tope=tope)
        for desde, hasta in r.rangos:
            grupo = [por_pagina[k] for k in range(desde, hasta + 1)]
            if len(grupo) == 1:
                continue
            numeros = {normalizar(p.numero_albaran) for p in grupo}
            assert None not in numeros and len(numeros) == 1
            assert all(not p.inicia_albaran for p in grupo[1:])
            assert all(p.confianza_pct >= CONF for p in grupo[1:])
            resumenes = [resumen_lineas(p) for p in grupo if resumen_lineas(p)]
            assert len(resumenes) == len(set(resumenes))
            for campo in ("proveedor_cif", "obra_codigo"):
                assert len({normalizar(getattr(p, campo)) for p in grupo} - {None}) <= 1


def test_f074_r27_un_cero_es_un_valor_y_entra_en_el_resumen():
    p = _p(1, True, lineas=_lineas((None, 0.0), (0.0, None), (None, None)))
    assert resumen_lineas(p) == ((None, Decimal("0.0")), (Decimal("0.0"), None))
