# tests/test_f137_postventa.py
"""F-137 · Obras contenedor (VAR y postventa): la parte de comun.

- T1: ``OBRA_POSTVENTA``, ``OBRA_VARIOS`` y ``es_obra_postventa`` en
  ``ruesma_comun.obras`` (los literales siguen viviendo solo en ``codigo.py``,
  F-070 R5).
- T2: ``clave_obra_reparada`` (R8) y ``resolver_partida_postventa`` (R9, R10)
  en ``ruesma_comun.sigrid.postventa``; la parte de comun de R15 (VAR no
  necesita código nuevo: «30» casa exacta y ``CD.30`` normalizada).

La obra de las listas se escribe con ``OBRA_POSTVENTA``/``OBRA_VARIOS``, nunca
con su literal (F-070 R5).

Sin red ni BBDD: listas de partidas sintéticas, sin datos reales.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import ruesma_comun
from ruesma_comun.obras import (
    CODIGOS_OBRA_SIN_CERO,
    OBRA_POSTVENTA,
    OBRA_VARIOS,
    canonizar_codigo_obra,
    es_obra_postventa,
)
from ruesma_comun.sigrid import (
    ListaPartidasObra,
    PartidaObra,
    codigo_completo,
    mostrar_partida,
    resolver_partida_obra,
)
from ruesma_comun.sigrid.postventa import (
    clave_obra_reparada,
    resolver_partida_postventa,
)


# ------------------------------------------------------------------ #
# T1 · las dos obras contenedor y la pregunta «¿es postventa?»
# ------------------------------------------------------------------ #
def test_f137_t1_obra_postventa_y_varios_son_las_de_f070():
    assert {OBRA_POSTVENTA, OBRA_VARIOS} == CODIGOS_OBRA_SIN_CERO
    assert canonizar_codigo_obra(OBRA_POSTVENTA) == OBRA_POSTVENTA
    assert canonizar_codigo_obra(OBRA_VARIOS) == OBRA_VARIOS
    assert OBRA_POSTVENTA != OBRA_VARIOS


@pytest.mark.parametrize(
    "valor",
    [OBRA_POSTVENTA, OBRA_POSTVENTA.lower(), f"  {OBRA_POSTVENTA.title()} ", f"\t{OBRA_POSTVENTA}\n"],
)
def test_f137_t1_obra_postventa_se_reconoce_canonizada(valor):
    assert es_obra_postventa(valor) is True


@pytest.mark.parametrize(
    "valor",
    [OBRA_VARIOS, "0489", "489", "", "   ", None, OBRA_POSTVENTA[:-1], OBRA_POSTVENTA + "X"],
)
def test_f137_t1_otra_obra_no_es_postventa(valor):
    assert es_obra_postventa(valor) is False


# ------------------------------------------------------------------ #
# Listas sintéticas
# ------------------------------------------------------------------ #
ALM = "ALM"


def _hoja(cod: str, descripcion: str | None = None, *, capitulo: str | None = None,
          agregada: str | None = None) -> PartidaObra:
    return PartidaObra(
        codigo=cod,
        descripcion=descripcion if descripcion is not None else f"Reparación {cod.lower()}x",
        descripcion_agregada=agregada,
        capitulo=capitulo,
        codigo_completo=codigo_completo(capitulo, cod),
    )


def _lista(*hojas: PartidaObra, obra: str = OBRA_POSTVENTA, no_hojas: tuple[str, ...] = ()) -> ListaPartidasObra:
    return ListaPartidasObra(obra=obra, hojas=tuple(hojas), no_hojas=no_hojas)


def _postv2(*extra: PartidaObra) -> ListaPartidasObra:
    """La lista de R10: obras reparadas en el cod, una hoja PV.01 que cita una
    obra solo en su descripción y hojas de costes indirectos."""
    return _lista(
        _hoja("0489", "Obra de la calle uno"),
        _hoja("0593", "Obra de la calle dos"),
        _hoja("0593B", "Obra de la calle dos, fase b"),
        _hoja("0613-B", "Obra de la calle tres, fase b"),
        _hoja("PV.01", "Repaso de humedades en la 0711 portal 2"),
        _hoja("CI.4.18", "Medios auxiliares", capitulo="CI"),
        _hoja("CP.01.02", "Personal de postventa", capitulo="CP"),
        *extra,
    )


def _resolver(lista: ListaPartidasObra, lectura, alm: str | None = ALM):
    r = resolver_partida_postventa(lista, lectura, alm)
    return r.motivo, r.codigo


# ------------------------------------------------------------------ #
# R8 · clave_obra_reparada
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(
    ("texto", "clave"),
    [
        ("489", "0489"),
        ("0489", "0489"),
        ("0489 ", "0489"),
        (489, "0489"),
        ("0593-B", "0593B"),
        ("0593.B", "0593B"),
        ("593B", "0593B"),
        ("0593 b", "0593B"),
        ("593.b", "0593B"),
        ("\uff10\uff15\uff19\uff13\uff42", "0593B"),  # ancho completo: NFKC
        ("0613_B", "0613B"),
    ],
)
def test_f137_r8_clave_obra_reparada(texto, clave):
    assert clave_obra_reparada(texto) == clave


@pytest.mark.parametrize(
    "texto",
    ["48", "12345", "CI.4.18", "", "   ", None, "0593BB", "B0593", "0489.1", "VAR30", "PV.01", "0 5 9 3 4"],
)
def test_f137_r8_lo_que_no_es_codigo_de_obra_da_none(texto):
    assert clave_obra_reparada(texto) is None


# ------------------------------------------------------------------ #
# R10 · la lista sintética de POSTV2
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(
    ("lectura", "esperado"),
    [
        ("489", ("normalizada", "0489")),
        ("0489", ("exacta", "0489")),
        ("0593", ("exacta", "0593")),
        ("593-B", ("normalizada", "0593B")),
        ("593.B", ("normalizada", "0593B")),  # lo que deja sv3 de «593-B» (R15)
        ("0593.B", ("normalizada", "0593B")),
        ("0613B", ("normalizada", "0613-B")),
        ("613.B", ("normalizada", "0613-B")),  # ya casaba por F-076
        ("711", ("normalizada", "PV.01")),
        ("0711", ("normalizada", "PV.01")),
        ("0999", ("fuera_de_lista", "0999")),
    ],
)
def test_f137_r10_lista_sintetica_de_postv2(lectura, esperado):
    assert _resolver(_postv2(), lectura) == esperado


def test_f137_r10_dos_hojas_con_la_misma_clave_es_ambigua():
    """Dos hojas de cod distinto con la clave 0489 (una con el espacio final que
    se midió en Sigrid, design §1): la lectura ``489`` no elige."""
    lista = _postv2(_hoja("0489 ", "Obra de la calle uno, bis"))
    assert _resolver(lista, "489") == ("ambigua", "489")


# ------------------------------------------------------------------ #
# R9 · el orden y sus bordes
# ------------------------------------------------------------------ #
def test_f137_r9_paso_1_manda_lo_que_ya_casa_por_f076():
    lista = _postv2()
    for lectura in ("0489", "489", "CI.4.18", "CI.04.18", "CP.1.2"):
        assert resolver_partida_postventa(lista, lectura, ALM) == resolver_partida_obra(lista, lectura, ALM)


@pytest.mark.parametrize("lectura", [None, "", "   ", "alm", " ALM "])
def test_f137_r9_vacia_o_almacen_no_aplica(lectura):
    r = resolver_partida_postventa(_postv2(), lectura, ALM)
    assert r.motivo == "no_aplica"
    assert r.cambia is False


def test_f137_r9_normalizada_guarda_la_leida_y_cambia():
    r = resolver_partida_postventa(_postv2(), " 593-B ", ALM)
    assert (r.motivo, r.codigo, r.leida, r.cambia) == ("normalizada", "0593B", " 593-B ", True)


def test_f137_r9_fuera_de_lista_no_cambia_la_lectura():
    r = resolver_partida_postventa(_postv2(), "0999", ALM)
    assert (r.motivo, r.codigo, r.leida, r.cambia) == ("fuera_de_lista", "0999", "0999", False)


def test_f137_r9_ambigua_no_cambia_la_lectura():
    lista = _postv2(_hoja("0489 ", "bis"))
    r = resolver_partida_postventa(lista, "489", ALM)
    assert (r.codigo, r.leida, r.cambia) == ("489", "489", False)


@pytest.mark.parametrize(
    ("hojas", "lectura"),
    [
        (("0593B",), "0593"),  # nunca por prefijo
        (("0593",), "0593B"),
        (("0593",), "593-B"),
        (("0489",), "4890"),
        (("04890",), "0489"),
    ],
)
def test_f137_r9_nunca_casa_por_prefijo(hojas, lectura):
    lista = _lista(*(_hoja(c, "Obra") for c in hojas))
    assert _resolver(lista, lectura)[0] == "fuera_de_lista"


def test_f137_r9_paso_2_dos_hojas_por_cod_es_ambigua_aunque_otra_la_cite():
    lista = _lista(_hoja("0593B", "x"), _hoja("0593-B", "y"), _hoja("PV.02", "en la 0593B"))
    assert _resolver(lista, "593B") == ("ambigua", "593B")


def test_f137_r9_paso_2_mismo_cod_repetido_cuenta_cada_hoja():
    """R9 cuenta hojas: el mismo cod en dos hojas no elige."""
    lista = _lista(_hoja("0593B", "x"), _hoja("0593B", "y"))
    assert _resolver(lista, "593.B") == ("ambigua", "593.B")


def test_f137_r9_paso_2_gana_al_paso_3():
    """Con una hoja por cod, la descripción de otra no cuenta."""
    lista = _lista(_hoja("0613-B", "Obra"), _hoja("PV.09", "como en la 0613B"))
    assert _resolver(lista, "0613B") == ("normalizada", "0613-B")


def test_f137_r9_paso_3_dos_hojas_por_descripcion_es_ambigua():
    lista = _lista(_hoja("PV.01", "repaso 0711"), _hoja("PV.02", "pintura 0711 y otras"))
    assert _resolver(lista, "0711") == ("ambigua", "0711")


@pytest.mark.parametrize(
    "descripcion",
    [
        "obra 0711",
        "0711",
        "(0711)",
        "obra-0711-portal",
        "OBRA\u00a00711.",
        "obra \uff10\uff17\uff11\uff11",
    ],
)
def test_f137_r9_paso_3_casa_con_limite_de_palabra(descripcion):
    lista = _lista(_hoja("PV.01", descripcion))
    assert _resolver(lista, "711") == ("normalizada", "PV.01")


@pytest.mark.parametrize(
    "descripcion",
    [
        "obra 07110",
        "obra A0711",
        "obra 0711B",
        "obra 0711-B",
        "obra 10711",
        "obra 0711x2",
        "ref 2711",
        "obra 711",  # D8: sin el 0 no es la forma de Sigrid
        "obra 071",  # D8, límite inferior: «0NN» no es «0NNN» (no es la obra 0071)
        "obra 7110",
        None,
        "",
    ],
)
def test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa(descripcion):
    lista = _lista(_hoja("PV.01", descripcion))
    if descripcion is None:
        lista = _lista(PartidaObra("PV.01", None, None))
    lectura = "0071" if descripcion == "obra 071" else "0711"
    assert _resolver(lista, lectura)[0] == "fuera_de_lista"


@pytest.mark.parametrize("descripcion", ["obra 0593-B", "obra 0593B", "obra 0593b", "obra 0593-b."])
def test_f137_r9_paso_3_con_letra(descripcion):
    lista = _lista(_hoja("PV.01", descripcion))
    assert _resolver(lista, "593-B") == ("normalizada", "PV.01")


def test_f137_r9_paso_3_letra_pegada_a_mas_letras_cuenta_sin_letra():
    """«0593-BIS»: la letra no tiene límite detrás, así que el código es 0593."""
    lista = _lista(_hoja("PV.01", "obra 0593-BIS"))
    assert _resolver(lista, "0593") == ("normalizada", "PV.01")
    assert _resolver(lista, "0593B")[0] == "fuera_de_lista"


def test_f137_r9_paso_3_d8_solo_cuenta_la_forma_0nnn():
    """D8 = (a): en la descripción solo cuenta ``0`` + 3 cifras (letra opcional);
    «131 VIV.» o «1200 m2» no son obras. La lectura ``131`` sí busca ``0131``."""
    assert _resolver(_lista(_hoja("PV.01", "Repaso 131 VIV. portal 2")), "131")[0] == "fuera_de_lista"
    assert _resolver(_lista(_hoja("PV.01", "Repaso 0131 portal 2")), "131") == ("normalizada", "PV.01")
    assert _resolver(_lista(_hoja("PV.01", "Solado 1200 m2")), "1200")[0] == "fuera_de_lista"
    assert _resolver(_lista(_hoja("PV.01", "obra 0613-B")), "613B") == ("normalizada", "PV.01")


def test_f137_r9_paso_3_mira_la_descripcion_no_la_agregada():
    lista = _lista(_hoja("PV.01", "repaso", agregada="POSTVENTA › obra 0711 › repaso"))
    assert _resolver(lista, "0711")[0] == "fuera_de_lista"


def test_f137_r9_paso_3_una_hoja_que_cita_dos_veces_cuenta_una():
    lista = _lista(_hoja("PV.01", "0711 y otra vez 0711"))
    assert _resolver(lista, "0711") == ("normalizada", "PV.01")


def test_f137_r9_lectura_sin_clave_no_busca_y_conserva_f076():
    """Desviación documentada: sin clave de obra no hay pasos 2 y 3, y vale lo
    de ``resolver_partida_obra`` (aquí, ``ambigua``, no ``fuera_de_lista``)."""
    lista = _lista(_hoja("CI.4.18", "x"), _hoja("CI.04.18", "y"))
    assert _resolver(lista, "CI.004.18") == ("ambigua", "CI.004.18")
    assert _resolver(_postv2(), "CI.9.99") == ("fuera_de_lista", "CI.9.99")


def test_f137_r9_lectura_con_clave_y_sin_hoja_conserva_la_ambigua_de_f076():
    lista = _lista(_hoja("00489", "x"), _hoja("000489", "y"))
    assert _resolver(lista, "489") == ("ambigua", "489")


def test_f137_r9_no_hoja_con_la_clave_no_se_cuenta():
    """Solo hojas: un capítulo 0489 no es candidato del paso 2."""
    lista = _lista(_hoja("PV.01", "repaso"), no_hojas=("0489",))
    assert _resolver(lista, "489")[0] == "fuera_de_lista"


# ------------------------------------------------------------------ #
# R15 (comun) · VAR: «30» casa sin código nuevo
# ------------------------------------------------------------------ #
def _var() -> ListaPartidasObra:
    return _lista(
        _hoja("29", "Trabajo 29", capitulo="CD"),
        _hoja("30", "Trabajo 30", capitulo="CD"),
        _hoja("CI.01", "Indirectos", capitulo="CI"),
        _hoja("CP.01", "Personal", capitulo="CP"),
        obra=OBRA_VARIOS,
    )


def test_f137_r15_var_30_casa_exacta():
    r = resolver_partida_obra(_var(), "30", ALM)
    assert (r.motivo, r.codigo) == ("exacta", "30")


def test_f137_r15_var_cd_30_casa_normalizada_con_el_cod():
    r = resolver_partida_obra(_var(), "CD.30", ALM)
    assert (r.motivo, r.codigo) == ("normalizada", "30")


def test_f137_r15_var_se_pinta_cd_30():
    assert mostrar_partida(_var(), "30") == "CD.30"


# ------------------------------------------------------------------ #
# T2 · versión de comun y exportación
# ------------------------------------------------------------------ #
def test_f137_t2_version_0150():
    assert ruesma_comun.__version__ == "0.15.0"
    pyproject = (Path(ruesma_comun.__file__).resolve().parents[1] / "pyproject.toml").read_text(
        encoding="utf-8"
    )
    assert 'version = "0.15.0"' in pyproject


def test_f137_t2_exportadas_desde_sigrid():
    import ruesma_comun.sigrid as S

    assert S.clave_obra_reparada is clave_obra_reparada
    assert S.resolver_partida_postventa is resolver_partida_postventa
    assert {"clave_obra_reparada", "resolver_partida_postventa"} <= set(S.__all__)
