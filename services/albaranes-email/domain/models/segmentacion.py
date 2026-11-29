# domain/models/segmentacion.py
"""F-074 · qué páginas de un PDF forman cada albarán (dominio puro, sin E/S).

La IA propone, página a página, si cada una empieza albarán
(``SegmentacionPdf``, R19). ``agrupar_paginas`` convierte esa propuesta en
rangos contiguos y SOLO separa por su cuenta, nunca junta (R1): confianza baja
(R5), número ilegible o distinto (R6, estricta: D11), copia de otra página del
grupo (R27), otro proveedor u otra obra (R28) y grupo de más de
``max_paginas_grupo`` páginas (R7). Una respuesta que no trae exactamente una
entrada por página 1..N no se agrupa (R8): ``None``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

#: Líneas con algún valor que entran en el resumen de una página (R27).
TOPE_LINEAS = 8

_NO_ALFANUMERICO = re.compile(r"[^0-9A-Z]")

Resumen = tuple[tuple[Decimal | None, Decimal | None], ...]


class LineaResumen(BaseModel):
    """Cantidad e importe de una línea, tal como los lee la IA (R27)."""

    model_config = ConfigDict(extra="forbid")

    cantidad: float | None = None
    importe: float | None = None


class PaginaSegmentada(BaseModel):
    """Lo que la IA dice de UNA página del PDF."""

    model_config = ConfigDict(extra="forbid")

    pagina: int = Field(ge=1)
    inicia_albaran: bool
    confianza_pct: int = Field(ge=0, le=100)
    numero_albaran: str | None = None
    indicio: str = ""
    lineas: list[LineaResumen] = []
    proveedor_cif: str | None = None
    proveedor_nombre: str | None = None
    obra_codigo: str | None = None
    obra_nombre: str | None = None


class SegmentacionPdf(BaseModel):
    """Respuesta de la IA: una entrada por página (``response_model``)."""

    model_config = ConfigDict(extra="forbid")

    paginas: list[PaginaSegmentada]


@dataclass(frozen=True)
class FicheroUnidad:
    """Bloque B: qué páginas ``desde``–``hasta`` (en 1..T) son de un mismo
    fichero y de qué tipo (``pdf`` o ``imagen``). Nunca lleva nombres."""

    desde: int
    hasta: int
    tipo: str


@dataclass(frozen=True)
class Agrupacion:
    """Rangos ``(desde, hasta)`` en orden, cortes y copias.

    ``cortes``: ``(página, motivo)`` de cada página ≥ 2 que abre grupo.
    ``copias``: ``(página, copia_de_pagina)`` de cada página que repite el
    resumen de otra del grupo en curso (R27).
    """

    rangos: tuple[tuple[int, int], ...]
    cortes: tuple[tuple[int, str], ...] = ()
    copias: tuple[tuple[int, int], ...] = ()


def normalizar(valor: str | None) -> str | None:
    """Mayúsculas y solo ``[0-9A-Z]``; vacío ⇒ ``None`` (R6): ``12.345-a`` ⇒ ``12345A``."""
    if valor is None:
        return None
    limpio = _NO_ALFANUMERICO.sub("", valor.upper())
    return limpio or None


def _redondear(valor: float | None, decimales: int) -> Decimal | None:
    return None if valor is None else Decimal(str(round(valor, decimales)))


def resumen_lineas(pagina: PaginaSegmentada) -> Resumen:
    """Las ``TOPE_LINEAS`` primeras líneas con algún valor, como pares
    (cantidad a 3 decimales, importe a 2), en el orden impreso (R27)."""
    con_valor = [
        linea for linea in pagina.lineas if linea.cantidad is not None or linea.importe is not None
    ]
    return tuple(
        (_redondear(linea.cantidad, 3), _redondear(linea.importe, 2))
        for linea in con_valor[:TOPE_LINEAS]
    )


@dataclass
class _Grupo:
    """El grupo en curso al recorrer las páginas en orden."""

    desde: int
    hasta: int
    numero: str | None
    cif: str | None = None
    proveedor: str | None = None
    obra_codigo: str | None = None
    obra_nombre: str | None = None
    resumenes: list[tuple[int, Resumen]] = field(default_factory=list)

    def absorber(self, pagina: PaginaSegmentada, resumen: Resumen) -> None:
        """La página entra: cada valor del grupo es el primero legible."""
        self.hasta = pagina.pagina
        self.cif = self.cif or normalizar(pagina.proveedor_cif)
        self.proveedor = self.proveedor or normalizar(pagina.proveedor_nombre)
        self.obra_codigo = self.obra_codigo or normalizar(pagina.obra_codigo)
        self.obra_nombre = self.obra_nombre or normalizar(pagina.obra_nombre)
        if resumen:
            self.resumenes.append((pagina.pagina, resumen))

    def copia_de(self, resumen: Resumen) -> int | None:
        """Primera página del grupo con el mismo resumen no vacío."""
        if not resumen:
            return None
        for pagina, otro in self.resumenes:
            if otro == resumen:
                return pagina
        return None


def _difieren(principal: tuple[str | None, str | None], respaldo: tuple[str | None, str | None]) -> bool:
    """R28: compara el principal si los dos lo traen; si no, el respaldo; si
    falta en alguno de los dos, no difieren."""
    if principal[0] is not None and principal[1] is not None:
        return principal[0] != principal[1]
    if respaldo[0] is not None and respaldo[1] is not None:
        return respaldo[0] != respaldo[1]
    return False


def _motivo_de_corte(
    grupo: _Grupo, pagina: PaginaSegmentada, *, copia: bool, confianza_min: int
) -> str | None:
    """El primer motivo para que la página abra grupo, o ``None`` si se une
    (R4: R5, R6, R27 y R28, por ese orden)."""
    if pagina.inicia_albaran:
        return "ia"
    if pagina.confianza_pct < confianza_min:
        return "confianza"
    numero = normalizar(pagina.numero_albaran)
    if numero is None or grupo.numero is None:
        return "sin_numero"
    if numero != grupo.numero:
        return "numero_distinto"
    if copia:
        return "copia"
    if _difieren(
        (grupo.cif, normalizar(pagina.proveedor_cif)),
        (grupo.proveedor, normalizar(pagina.proveedor_nombre)),
    ):
        return "proveedor"
    if _difieren(
        (grupo.obra_codigo, normalizar(pagina.obra_codigo)),
        (grupo.obra_nombre, normalizar(pagina.obra_nombre)),
    ):
        return "obra"
    return None


def _abrir(pagina: PaginaSegmentada, resumen: Resumen) -> _Grupo:
    grupo = _Grupo(desde=pagina.pagina, hasta=pagina.pagina, numero=normalizar(pagina.numero_albaran))
    grupo.absorber(pagina, resumen)
    return grupo


def agrupar_paginas(
    seg: SegmentacionPdf,
    *,
    total_paginas: int,
    confianza_min: int,
    max_paginas_grupo: int,
) -> Agrupacion | None:
    """Rangos de páginas por albarán, o ``None`` si la respuesta no trae
    exactamente una entrada por cada página 1..N (R8).

    La salida cubre 1..N exactamente una vez (R13).
    """
    numeros = sorted(p.pagina for p in seg.paginas)
    if total_paginas < 1 or numeros != list(range(1, total_paginas + 1)):
        return None

    ordenadas = sorted(seg.paginas, key=lambda p: p.pagina)
    grupos: list[_Grupo] = []
    cortes: list[tuple[int, str]] = []
    copias: list[tuple[int, int]] = []
    for pagina in ordenadas:
        resumen = resumen_lineas(pagina)
        if not grupos:
            grupos.append(_abrir(pagina, resumen))
            continue
        grupo = grupos[-1]
        copia_de = grupo.copia_de(resumen)
        if copia_de is not None:
            copias.append((pagina.pagina, copia_de))
        motivo = _motivo_de_corte(grupo, pagina, copia=copia_de is not None, confianza_min=confianza_min)
        if motivo is None:
            grupo.absorber(pagina, resumen)
            continue
        cortes.append((pagina.pagina, motivo))
        grupos.append(_abrir(pagina, resumen))

    rangos: list[tuple[int, int]] = []
    for grupo in grupos:
        if grupo.hasta - grupo.desde + 1 > max_paginas_grupo:
            rangos.extend((k, k) for k in range(grupo.desde, grupo.hasta + 1))
            cortes.extend((k, "tope_grupo") for k in range(grupo.desde + 1, grupo.hasta + 1))
        else:
            rangos.append((grupo.desde, grupo.hasta))
    return Agrupacion(rangos=tuple(rangos), cortes=tuple(sorted(cortes)), copias=tuple(copias))
