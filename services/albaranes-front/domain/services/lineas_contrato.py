# domain/services/lineas_contrato.py
"""F-141 · Las líneas del contrato que ofrece y acepta la ficha (sv4).

Sin E/S: el repositorio lee las líneas pedidas y el contrato del documento
(``ruesma_comun.contratos.contrato_del_documento``) y aquí se decide.

- :func:`lineas_rechazadas` (R19, R20): qué líneas pedidas no son del contrato
  del documento con el código seleccionado (de otro contrato, de baja en
  Sigrid o inexistentes). Si hay alguna, no se escribe nada (todo o nada).
- :class:`LineasContratoNoResueltas`: la excepción que lo dice. NO hereda de
  ``ValueError``: ``ValueError`` es el 422 de la ficha y esto es un 400.
- :func:`etiqueta_linea_contrato` (R14, D4 = a): el texto de cada opción.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

#: Separador de las piezas de la etiqueta (el de la ficha desde F-098).
SEPARADOR = " · "


class LineasContratoNoResueltas(Exception):
    """(F-141 R19, R20) Líneas pedidas que no son del contrato del documento.

    ``ids`` van ordenados; ``aviso`` es el texto del 400."""

    def __init__(self, ids: list[int]) -> None:
        self.ids = sorted(ids)
        texto = ", ".join(str(i) for i in self.ids)
        self.aviso = (
            f"Las líneas {texto} no son del contrato de este albarán. "
            "Recarga la ficha y vuelve a elegirlas."
        )
        super().__init__(self.aviso)


@dataclass(frozen=True)
class Pedida:
    """Lo que hace falta saber de una línea pedida: de qué contrato cuelga y
    si está de baja en Sigrid (``baja_en_sigrid_utc``, D9)."""

    contrato_id: int | None
    baja_en_sigrid_utc: str | None = None


def lineas_rechazadas(
    pedidas: dict[int, Pedida | None], contrato_id: int | None,
) -> list[int]:
    """(F-141 R19) Los ids pedidos que no valen, ordenados.

    ``pedidas`` lleva cada id pedido con su :class:`Pedida`, o ``None`` si la
    línea no existe (o la borró la migración). ``contrato_id`` es el contrato
    del documento con el código seleccionado; ``None`` (el documento no lo
    tiene) rechaza todas."""
    rechazadas = []
    for linea_id, pedida in pedidas.items():
        if (
            contrato_id is None
            or pedida is None
            or pedida.contrato_id != contrato_id
            or pedida.baja_en_sigrid_utc is not None
        ):
            rechazadas.append(linea_id)
    return sorted(rechazadas)


def _numero(valor: float) -> str:
    """Una cantidad sin ceros de más y con coma: «20», «2,5»."""
    texto = f"{float(valor):.6f}".rstrip("0").rstrip(".")
    return "0" if texto == "-0" else texto.replace(".", ",")


def _texto(valor: Any) -> str:
    return "" if valor is None else str(valor).strip()


def etiqueta_linea_contrato(
    linea: Any, partida_mostrada: Callable[[str | None], str | None],
) -> str:
    """(F-141 R14) «partida · descripción · precio €/unidad · Uds. N · Pdte. N ·
    nombre de la partida».

    La partida es la que pinta la ficha (``partida_mostrada``, F-098) o «—»; el
    precio con dos decimales y su unidad, o «—». Lo demás, solo si lo hay;
    ``Uds.`` y ``Pdte.`` solo con cantidad contratada (``uds`` no nulo ni 0).
    Empieza como la etiqueta anterior (partida, descripción), así que los
    asertos de F-098 siguen valiendo."""
    partida = _texto(partida_mostrada(getattr(linea, "codigo_partida", None)))
    piezas = [partida or "—"]
    descripcion = _texto(getattr(linea, "descripcion", None))
    if descripcion:
        piezas.append(descripcion)
    precio = getattr(linea, "precio_unitario", None)
    unidad = _texto(getattr(linea, "unidad_medida", None))
    if precio is None:
        piezas.append("—")
    else:
        piezas.append(f"{float(precio):.2f} €" + (f"/{unidad}" if unidad else ""))
    uds = getattr(linea, "uds", None)
    if uds is not None and float(uds) != 0:
        piezas.append(f"Uds. {_numero(uds)}")
        pendiente = getattr(linea, "pendiente_servir", None)
        if pendiente is not None:
            piezas.append(f"Pdte. {_numero(pendiente)}")
    nombre_partida = _texto(getattr(linea, "descripcion_partida", None))
    if nombre_partida:
        piezas.append(nombre_partida)
    return SEPARADOR.join(piezas)
