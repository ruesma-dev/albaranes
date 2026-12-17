# ruesma_comun/sigrid/postventa.py
"""(F-137) La partida de una línea de postventa: la hoja de la obra reparada.

En la obra de postventa (``ruesma_comun.obras.OBRA_POSTVENTA``) cada obra
reparada tiene su hoja, y en Sigrid su código está en el **cod** de la hoja
(``0489``, ``0593B``, ``0613-B``; medido el 2026-12-11, design §1). IA1 lee
«POSTV2-0489» y escribe ``0489`` como ``codigo_imputacion`` en todas las
líneas; sv3 lo normaliza (``593-B`` ⇒ ``593.B``) y sv6 lo resuelve aquí contra
la lista de la obra, en ``NormalizadorPartidas``.

Dos funciones puras, sin red ni BBDD:

- :func:`clave_obra_reparada`: la clave con que se comparan dos códigos de
  obra (``593-B`` ≡ ``0593B``; ``489`` ≡ ``0489``).
- :func:`resolver_partida_postventa`: :func:`resolver_partida_obra` y, si no
  casa, la hoja por la clave de su cod y, si no, por un código de obra en su
  descripción. Nunca por prefijo (``0593`` ≠ ``0593B``) ni por parecido.

La resolución tiene los mismos motivos que la de F-076, así que quien la usa
deja el mismo rastro (``partida_normalizada``, ``partida_ambigua_en_obra``,
``partida_fuera_de_lista``) sin motivos nuevos (R12).
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any

from ruesma_comun.sigrid.partidas import (
    RESOLUCION_AMBIGUA,
    RESOLUCION_EXACTA,
    RESOLUCION_NO_APLICA,
    RESOLUCION_NORMALIZADA,
    ListaPartidasObra,
    ResolucionPartida,
    resolver_partida_obra,
)

#: Todo lo que no es letra ni dígito (Unicode; el «_» se añade a mano).
_RE_NO_ALFANUMERICO = re.compile(r"[\W_]+")
#: (R8) La clave: 3 o 4 cifras y, como mucho, una letra.
_RE_CLAVE = re.compile(r"([0-9]{3,4})([A-Z]?)")
#: (R9 paso 3, D8) Un código de obra dentro de un texto ya en NFKC y mayúsculas,
#: en la forma de Sigrid: ``0`` y 3 cifras, con una letra opcional pegada o tras
#: un guion, y límite a cada lado (ni letra ni dígito). «131 VIV.» o «1200 m2»
#: no cuentan. «0593-BIS» da ``0593``: la «B» no tiene límite.
_RE_CODIGO_EN_TEXTO = re.compile(r"(?<![^\W_])0[0-9]{3}(?:-?[A-Z])?(?![^\W_])")

#: Motivos de :func:`resolver_partida_obra` que ya deciden (R9 paso 1).
_DECIDIDOS = frozenset({RESOLUCION_EXACTA, RESOLUCION_NORMALIZADA, RESOLUCION_NO_APLICA})


def _plegado(texto: Any) -> str:
    return unicodedata.normalize("NFKC", str(texto)).upper()


def clave_obra_reparada(texto: Any) -> str | None:
    """(R8) Clave de comparación de un código de obra; ``None`` si no lo es.

    NFKC, mayúsculas y sin nada que no sea letra o dígito; quedan 3 o 4 cifras
    seguidas, como mucho, de una letra, y con 3 cifras se antepone ``0``.

    Ejemplos:
        >>> clave_obra_reparada("489"), clave_obra_reparada("0489 ")
        ('0489', '0489')
        >>> clave_obra_reparada("0593-B"), clave_obra_reparada("593.b")
        ('0593B', '0593B')
        >>> clave_obra_reparada("CI.4.18") is None, clave_obra_reparada("12345") is None
        (True, True)
    """
    if texto is None:
        return None
    limpio = _RE_NO_ALFANUMERICO.sub("", _plegado(texto))
    encaje = _RE_CLAVE.fullmatch(limpio)
    if encaje is None:
        return None
    return encaje.group(1).zfill(4) + encaje.group(2)


def _claves_en_texto(texto: str | None) -> set[str]:
    """Las claves de los códigos de obra que cita ``texto`` (R9 paso 3)."""
    if not texto:
        return set()
    return {
        clave
        for codigo in _RE_CODIGO_EN_TEXTO.findall(_plegado(texto))
        if (clave := clave_obra_reparada(codigo)) is not None
    }


def _una_o_ambigua(cods: list[str], leida: str | None) -> ResolucionPartida:
    """Con UNA hoja, ``normalizada`` con su cod; con dos o más, ``ambigua``."""
    if len(cods) == 1:
        return ResolucionPartida(cods[0], RESOLUCION_NORMALIZADA, leida)
    return ResolucionPartida(leida, RESOLUCION_AMBIGUA, leida)


def resolver_partida_postventa(lista: ListaPartidasObra, lectura: Any, alm: str | None) -> ResolucionPartida:
    """(R9) La partida de una lectura en la obra de postventa.

    En este orden:

    1. :func:`resolver_partida_obra` da ``exacta``, ``normalizada`` o
       ``no_aplica`` (lectura vacía o de almacén) ⇒ eso.
    2. Las hojas cuyo **cod** tiene la misma :func:`clave_obra_reparada` que la
       lectura: con una, ``normalizada`` con su cod; con dos o más (se cuentan
       hojas), ``ambigua``.
    3. Si no hay ninguna, las hojas cuya ``descripcion`` (no la agregada) cita
       un código de obra con esa clave en la forma de Sigrid (``0NNN`` y letra
       opcional, D8), con límite de palabra a cada lado: con
       una, ``normalizada`` con su cod (D7: sin revisión); con dos o más,
       ``ambigua``.
    4. Si no, lo que dio el paso 1: ``fuera_de_lista`` (o ``ambigua``, si
       F-076 ya la veía ambigua). Una lectura sin clave de obra (``CI.4.18``)
       no pasa por 2 ni 3.

    Nunca casa por prefijo: ``0593`` no es ``0593B`` ni al revés. Solo mira
    hojas: un código NO hoja nunca es candidato.
    """
    base = resolver_partida_obra(lista, lectura, alm)
    if base.motivo in _DECIDIDOS:
        return base
    clave = clave_obra_reparada(lectura)
    if clave is None:
        return base
    por_cod = [h.codigo for h in lista.hojas if clave_obra_reparada(h.codigo) == clave]
    if por_cod:
        return _una_o_ambigua(por_cod, base.leida)
    por_descripcion = [h.codigo for h in lista.hojas if clave in _claves_en_texto(h.descripcion)]
    if por_descripcion:
        return _una_o_ambigua(por_descripcion, base.leida)
    return base
