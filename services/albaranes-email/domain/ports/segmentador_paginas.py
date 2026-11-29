# domain/ports/segmentador_paginas.py
"""Puerto de la segmentación por IA (F-074): qué páginas empiezan albarán.

La implementación (``infrastructure/ia/segmentador_llm.py``) llama a la IA;
el dominio y la aplicación solo conocen este puerto (R20).
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from domain.models.segmentacion import FicheroUnidad, SegmentacionPdf


class SegmentadorPaginas(ABC):
    @abstractmethod
    def segmentar(
        self,
        *,
        pdf_bytes: bytes,
        total_paginas: int,
        ficheros: tuple[FicheroUnidad, ...] | None = None,
    ) -> SegmentacionPdf:
        """Una llamada con el PDF entero; puede lanzar cualquier excepción."""
        raise NotImplementedError
