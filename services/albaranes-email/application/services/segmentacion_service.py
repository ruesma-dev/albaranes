# application/services/segmentacion_service.py
"""F-074 · decide en qué rangos se entrega un PDF multipágina.

Pide la propuesta a la IA (UNA llamada por PDF, R2) y la agrupa con las
reglas del dominio. Nunca lanza: si hay demasiadas páginas (R10), la IA falla
(R9) o la respuesta no cubre 1..N (R8), la decisión es el troceo por páginas
de hoy, con el motivo en ``origen``.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from domain.models.segmentacion import FicheroUnidad, agrupar_paginas
from domain.models.unidad_correo import Entrega
from domain.ports.segmentador_paginas import SegmentadorPaginas

logger = logging.getLogger(__name__)

ORIGEN_IA = "ia"
#: Bloque B: grupos de una unidad de correo (R31, R32).
ORIGEN_IA_CORREO = "ia_correo"
_POR_PAGINAS = "por_paginas:"


@dataclass(frozen=True)
class DecisionSegmentacion:
    """Rangos ``(desde, hasta)`` y su origen: ``ia`` o ``por_paginas:<motivo>``.

    ``cortes`` y ``copias`` como en ``Agrupacion``; vacíos si no es ``ia``.
    """

    rangos: tuple[tuple[int, int], ...]
    origen: str
    cortes: tuple[tuple[int, str], ...] = ()
    copias: tuple[tuple[int, int], ...] = ()


def texto_rangos(rangos: tuple[tuple[int, int], ...]) -> str:
    """``((1, 2), (3, 3))`` ⇒ ``1-2,3`` (R17, R25)."""
    return ",".join(str(d) if d == h else f"{d}-{h}" for d, h in rangos)


def texto_cortes(cortes: tuple[tuple[int, str], ...]) -> str:
    """``((3, "ia"),)`` ⇒ ``3:ia``; sin cortes, ``-`` (R17, R25)."""
    return ",".join(f"{k}:{motivo}" for k, motivo in cortes) or "-"


def texto_entregas(entregas: tuple[Entrega, ...]) -> str:
    """Bloque B (R39, R40): ``1-2[c1],3-5[c2+c3]``; los candidatos, numerados
    desde 1 en el orden de la unidad (nunca sus nombres)."""
    partes = []
    for entrega in entregas:
        indices = sorted({indice for indice, _, _ in entrega.tramos})
        candidatos = "+".join(f"c{indice + 1}" for indice in indices)
        partes.append(f"{texto_rangos(((entrega.desde, entrega.hasta),))}[{candidatos}]")
    return ",".join(partes)


def por_paginas(total_paginas: int, motivo: str) -> DecisionSegmentacion:
    """El troceo de hoy: una página por rango."""
    return DecisionSegmentacion(
        rangos=tuple((k, k) for k in range(1, total_paginas + 1)),
        origen=f"{_POR_PAGINAS}{motivo}",
    )


class SegmentacionService:
    def __init__(
        self,
        *,
        segmentador: SegmentadorPaginas,
        confianza_min: int,
        max_paginas: int,
        max_paginas_grupo: int,
    ) -> None:
        self._segmentador = segmentador
        self._confianza_min = confianza_min
        self._max_paginas = max_paginas
        self._max_paginas_grupo = max_paginas_grupo

    @property
    def max_paginas(self) -> int:
        """Páginas por encima de las cuales no se llama a la IA (R10, R34)."""
        return self._max_paginas

    def decidir(
        self,
        *,
        pdf_bytes: bytes,
        total_paginas: int,
        ficheros: tuple[FicheroUnidad, ...] | None = None,
    ) -> DecisionSegmentacion:
        if total_paginas > self._max_paginas:
            return por_paginas(total_paginas, "demasiadas_paginas")
        try:
            respuesta = self._segmentador.segmentar(
                pdf_bytes=pdf_bytes, total_paginas=total_paginas, ficheros=ficheros
            )
        except Exception as exc:  # noqa: BLE001 — R9: cualquier fallo de la IA
            # Solo el tipo: el mensaje de un SDK puede citar la petición.
            motivo = f"error_ia:{type(exc).__name__}"
            logger.warning("segmentacion=por_paginas motivo=%s paginas=%d", motivo, total_paginas)
            return por_paginas(total_paginas, motivo)

        agrupacion = agrupar_paginas(
            respuesta,
            total_paginas=total_paginas,
            confianza_min=self._confianza_min,
            max_paginas_grupo=self._max_paginas_grupo,
        )
        if agrupacion is None:
            logger.warning(
                "segmentacion=por_paginas motivo=respuesta_invalida paginas=%d entradas=%d",
                total_paginas,
                len(respuesta.paginas),
            )
            return por_paginas(total_paginas, "respuesta_invalida")
        return DecisionSegmentacion(
            rangos=agrupacion.rangos,
            origen=ORIGEN_IA,
            cortes=agrupacion.cortes,
            copias=agrupacion.copias,
        )
