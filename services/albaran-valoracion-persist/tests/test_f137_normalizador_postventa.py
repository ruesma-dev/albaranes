# tests/test_f137_normalizador_postventa.py
"""F-137 T3 · sv6 resuelve la partida de la obra de postventa (R11–R13).

- R11: si la obra del documento, canonizada, es la de postventa,
  ``NormalizadorPartidas.normalizar`` resuelve cada lectura con
  ``resolver_partida_postventa`` (la hoja de la obra reparada por la clave de
  su cod o por su descripción). En cualquier otra obra, VAR incluida, con
  ``resolver_partida_obra``, como hoy.
- R12: el rastro y la revisión son los de F-076 y F-117, sin motivos nuevos;
  una línea nunca va a almacén por esta búsqueda.
- R13: sin la lista de la obra, como hoy (``partidas_obra_no_disponibles``).

La obra se escribe con ``OBRA_POSTVENTA``/``OBRA_VARIOS`` (F-070 R5). Puerto
falso y listas sintéticas: sin red ni BBDD.
"""
from __future__ import annotations

from decimal import Decimal

import pytest
from application.services.normalizador_partidas import (
    MOTIVO_PARTIDA_AMBIGUA,
    MOTIVO_PARTIDA_FUERA_DE_LISTA,
    MOTIVO_PARTIDAS_NO_DISPONIBLES,
    NormalizadorPartidas,
)
from domain.models.valuation_envelope import AlbaranLineContextDto
from pydantic import ValidationError
from ruesma_comun.obras import OBRA_POSTVENTA, OBRA_VARIOS
from ruesma_comun.sigrid import ListaPartidasObra, PartidaObra, ResolucionPartida
from tests.f076_sobres import PuertoFalso, leidas, sobre

ALM = "ALM"


def _lista(*hojas: tuple[str, str]) -> ListaPartidasObra:
    return ListaPartidasObra(
        obra=OBRA_POSTVENTA,
        hojas=tuple(PartidaObra(codigo=c, descripcion=d, descripcion_agregada=None) for c, d in hojas),
        no_hojas=("CI",),
    )


#: Lista sintética de postventa: obras reparadas en el cod, una hoja que cita
#: la obra solo en su descripción y costes indirectos.
POSTV = _lista(
    ("0489", "Obra uno"),
    ("0593", "Obra dos"),
    ("0593B", "Obra dos, fase b"),
    ("0613-B", "Obra tres, fase b"),
    ("PV.01", "Repaso en la 0711"),
    ("CI.4.18", "Medios auxiliares"),
    ("CI.03A.02", "Limpieza"),
)


def _normalizador(puerto=None, *, equivalente: bool = False) -> NormalizadorPartidas:
    return NormalizadorPartidas(
        partidas=puerto if puerto is not None else PuertoFalso(POSTV),
        alm_codigo_partida=ALM, activo=True, equivalente=equivalente,
    )


def _normalizar(lineas, obra, **kw):
    return _normalizador(**kw).normalizar(envelope=sobre(lineas), obra=obra)


# ------------------------------------------------------------------ #
# R11 · la obra de postventa usa la búsqueda de postventa
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("obra", [OBRA_POSTVENTA, OBRA_POSTVENTA.lower(), f" {OBRA_POSTVENTA} "])
def test_f137_r11_postventa_resuelve_por_la_clave_de_la_obra(obra):
    n = _normalizar([(1, "593.B"), (2, "0613B"), (3, "711"), (4, "489"), (5, "0593")], obra)

    assert leidas(n.envelope) == {1: "0593B", 2: "0613-B", 3: "PV.01", 4: "0489", 5: "0593"}
    assert n.por_linea == {
        1: ResolucionPartida("0593B", "normalizada", "593.B"),
        2: ResolucionPartida("0613-B", "normalizada", "0613B"),
        3: ResolucionPartida("PV.01", "normalizada", "711"),
        4: ResolucionPartida("0489", "normalizada", "489"),
        5: ResolucionPartida("0593", "exacta", "0593"),
    }


@pytest.mark.parametrize("obra", ["0678", OBRA_VARIOS, "0489"])
def test_f137_r11_otra_obra_sigue_con_resolver_partida_obra(obra):
    """Con la MISMA lista, fuera de la obra de postventa no hay paso por clave
    ni por descripción: ``593.B``, ``0613B`` y ``711`` quedan fuera de lista."""
    n = _normalizar([(1, "593.B"), (2, "0613B"), (3, "711"), (4, "489")], obra)

    assert leidas(n.envelope) == {1: "593.B", 2: "0613B", 3: "711", 4: "0489"}
    assert {k: r.motivo for k, r in n.por_linea.items()} == {
        1: "fuera_de_lista", 2: "fuera_de_lista", 3: "fuera_de_lista", 4: "normalizada",
    }


def test_f137_r11_la_lista_se_pide_para_la_obra_del_documento():
    puerto = PuertoFalso(POSTV)
    _normalizador(puerto).normalizar(envelope=sobre([(1, "593.B")]), obra=f" {OBRA_POSTVENTA} ")
    assert puerto.pedidas == [OBRA_POSTVENTA]


def test_f137_r11_el_sobre_original_no_se_muta():
    original = sobre([(1, "593.B")])
    copia = original.model_dump_json()
    n = _normalizador().normalizar(envelope=original, obra=OBRA_POSTVENTA)
    assert original.model_dump_json() == copia
    assert n.envelope is not original


def test_f137_r11_postventa_sin_lecturas_no_consulta():
    puerto = PuertoFalso(POSTV)
    n = _normalizador(puerto).normalizar(envelope=sobre([(1, None), (2, "alm")]), obra=OBRA_POSTVENTA)
    assert puerto.pedidas == []
    assert n.por_linea == {}


# ------------------------------------------------------------------ #
# R12 · el mismo rastro que F-076 y F-117, sin motivos nuevos
# ------------------------------------------------------------------ #
def _valorar(lineas, *, obra=OBRA_POSTVENTA, puerto=None, equivalente=False):
    from tests.f027_escenarios import construir_builder

    n = _normalizador(puerto, equivalente=equivalente).normalizar(envelope=sobre(lineas), obra=obra)
    cabecera, registros = construir_builder().build(envelope=n.envelope, existing_document_already_valued=False)
    previos = {r.merge_line_id: (r.review_required, list(r.review_reasons)) for r in registros}
    cabecera_antes = (cabecera.review_required, list(cabecera.review_reasons))
    NormalizadorPartidas.anotar(cabecera, registros, n)
    por = {r.merge_line_id: r for r in registros if r.line_kind == "from_albaran"}
    return n, cabecera, por, previos, cabecera_antes


def test_f137_r12_normalizada_deja_el_rastro_de_f076_sin_revision():
    _n, cabecera, por, previos, cabecera_antes = _valorar([(1, "593.B"), (2, "711")])

    assert por[1].codigo_partida_albaran == "593.B"  # regla 6: lo leído
    assert por[1].codigo_partida_final == "0593B"  # la decisión, de la lista
    assert "partida_normalizada:593.B>0593B" in por[1].review_reasons
    assert por[2].codigo_partida_final == "PV.01"
    assert "partida_normalizada:711>PV.01" in por[2].review_reasons
    for k in (1, 2):
        assert por[k].review_required == previos[k][0]
    assert (cabecera.review_required, cabecera.review_reasons) == cabecera_antes


@pytest.mark.parametrize(
    ("lectura", "hojas", "motivo"),
    [
        ("0999", POSTV, MOTIVO_PARTIDA_FUERA_DE_LISTA),
        ("593B", _lista(("0593B", "x"), ("0593-B", "y")), MOTIVO_PARTIDA_AMBIGUA),
        ("0711", _lista(("PV.01", "en la 0711"), ("PV.02", "y en la 0711")), MOTIVO_PARTIDA_AMBIGUA),
    ],
    ids=["fuera_de_lista", "ambigua_por_cod", "ambigua_por_descripcion"],
)
def test_f137_r12_fuera_de_lista_o_ambigua_a_revision_nunca_a_almacen(lectura, hojas, motivo):
    _n, cabecera, por, _p, _c = _valorar([(1, lectura)], puerto=PuertoFalso(hojas))

    fila = por[1]
    assert fila.codigo_partida_albaran == lectura
    assert fila.codigo_partida_final == lectura
    assert fila.codigo_partida_final != ALM
    assert motivo in fila.review_reasons
    assert fila.review_required is True
    assert cabecera.review_required is True
    assert motivo in cabecera.review_reasons
    nuevos = {m for m in fila.review_reasons if m.startswith("partida_")}
    assert nuevos == {motivo}


def test_f137_r12_fuera_de_lista_prueba_antes_la_equivalente_de_f117():
    """``CI.3.2`` no tiene clave de obra y no casa: la regla de la letra de
    F-117 propone ``CI.03A.02``, a revisión, en vez de ``partida_fuera_de_lista``."""
    _n, cabecera, por, _p, _c = _valorar([(1, "CI.3.2")], equivalente=True)

    fila = por[1]
    assert fila.codigo_partida_final == "CI.03A.02"
    assert "partida_equivalente:CI.3.2>CI.03A.02" in fila.review_reasons
    assert MOTIVO_PARTIDA_FUERA_DE_LISTA not in fila.review_reasons
    assert fila.review_required is True
    assert cabecera.review_required is True


def test_f137_r12_fuera_de_lista_sin_equivalente_va_como_siempre():
    _n, _c, por, _p, _ca = _valorar([(1, "0999")], equivalente=True)
    assert MOTIVO_PARTIDA_FUERA_DE_LISTA in por[1].review_reasons
    assert not any(m.startswith("partida_equivalente") for m in por[1].review_reasons)


def test_f137_r12_almacen_y_vacia_no_se_tocan_en_postventa():
    _n, _c, por, previos, _ca = _valorar([(1, None), (2, "ALM"), (3, "593.B")])
    for k in (1, 2):
        assert por[k].review_reasons == previos[k][1]


# ------------------------------------------------------------------ #
# R13 · sin la lista de la obra de postventa, como hoy
# ------------------------------------------------------------------ #
def test_f137_r13_sin_lista_de_postventa_valora_sin_normalizar():
    original = sobre([(1, "593.B")])
    n = _normalizador(PuertoFalso(None)).normalizar(envelope=original, obra=OBRA_POSTVENTA)

    assert n.envelope is original
    assert n.por_linea == {}
    assert n.motivos_cabecera == (MOTIVO_PARTIDAS_NO_DISPONIBLES,)


# --- T8 · dominio del equivalente ``postventa.py:71`` (review, pasada 2) -----
@pytest.mark.parametrize("numero", [0, 0.0, Decimal("0.00"), 711, False])
def test_f137_t8_el_modelo_rechaza_un_numero_en_la_partida(numero):
    """La lectura que sv6 pasa a ``resolver_partida_postventa`` es
    ``AlbaranLineContextDto.codigo_partida_albaran``: pydantic v2 rechaza un
    número ahí, así que solo llega ``str | None``. De eso depende que el mutante
    ``if not texto`` de ``postventa.py:71`` sea equivalente (con
    ``Decimal("0.00")`` no lo sería: ver ``test_f137_t8_equivalentes.py``)."""
    with pytest.raises(ValidationError):
        AlbaranLineContextDto(merge_line_id=1, line_index=0, codigo_partida_albaran=numero)


@pytest.mark.parametrize("lectura", ["", None, "0711"])
def test_f137_t8_el_modelo_admite_str_o_none_en_la_partida(lectura):
    linea = AlbaranLineContextDto(merge_line_id=1, line_index=0, codigo_partida_albaran=lectura)
    assert linea.codigo_partida_albaran == lectura
