# infrastructure/document/pdf_page_splitter.py
from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import List

from pypdf import PdfReader, PdfWriter

_MIME_PDF = "application/pdf"


@dataclass(frozen=True)
class PreparedDocument:
    filename: str
    mime_type: str
    file_bytes: bytes
    page_number: int
    page_count: int
    was_split: bool
    # F-074: última página del grupo y origen de la segmentación; ``None``
    # (los dos) cuando el fichero no pasó por la segmentación (R16).
    page_hasta: int | None = None
    segmentacion: str | None = None


def _es_pdf(filename: str, mime_type: str | None) -> bool:
    return (mime_type or "").lower() == _MIME_PDF or filename.lower().endswith(".pdf")


def _partes_del_nombre(filename: str) -> tuple[str, str]:
    safe_filename = filename or "document.pdf"
    return Path(safe_filename).stem or "document", Path(safe_filename).suffix or ".pdf"


class PdfPageSplitter:
    def contar_paginas(
        self,
        *,
        filename: str,
        mime_type: str | None,
        file_bytes: bytes,
    ) -> int:
        """Páginas del PDF, o 0 si no es PDF (la detección de ``split``)."""
        if not _es_pdf(filename or "document.pdf", mime_type):
            return 0
        return len(PdfReader(BytesIO(file_bytes)).pages)

    def split_por_rangos(
        self,
        *,
        filename: str,
        file_bytes: bytes,
        rangos: tuple[tuple[int, int], ...],
        segmentacion: str,
        plantilla: str = "pages",
    ) -> list[PreparedDocument]:
        """Un documento por rango ``(desde, hasta)`` con esas páginas en orden
        (F-074, R14, R15).

        ``k–k`` sale con el nombre y los bytes de ``split``; un rango de 2 o
        más, ``{stem}__{plantilla}_{desde}-{hasta}_of_{N}{ext}``. Los bytes
        dependen solo del PDF y del rango. Lanza ``ValueError`` si un rango
        se sale de 1..N o no hay rangos.
        """
        reader = PdfReader(BytesIO(file_bytes))
        page_count = len(reader.pages)
        if not rangos or any(not 1 <= desde <= hasta <= page_count for desde, hasta in rangos):
            raise ValueError(f"rangos fuera de 1..{page_count}: {rangos}")
        stem, suffix = _partes_del_nombre(filename)
        digits = max(3, len(str(page_count)))
        documents: list[PreparedDocument] = []
        for desde, hasta in rangos:
            writer = PdfWriter()
            for index in range(desde, hasta + 1):
                writer.add_page(reader.pages[index - 1])
            buffer = BytesIO()
            writer.write(buffer)
            if desde == hasta:
                etiqueta = f"page_{desde:0{digits}d}"
            else:
                etiqueta = f"{plantilla}_{desde:0{digits}d}-{hasta:0{digits}d}"
            documents.append(
                PreparedDocument(
                    filename=f"{stem}__{etiqueta}_of_{page_count:0{digits}d}{suffix}",
                    mime_type=_MIME_PDF,
                    file_bytes=buffer.getvalue(),
                    page_number=desde,
                    page_count=page_count,
                    was_split=True,
                    page_hasta=hasta,
                    segmentacion=segmentacion,
                )
            )
        return documents

    def split(
        self,
        *,
        filename: str,
        mime_type: str,
        file_bytes: bytes,
    ) -> List[PreparedDocument]:
        safe_filename = filename or "document.pdf"
        is_pdf = (
            (mime_type or "").lower() == "application/pdf"
            or safe_filename.lower().endswith(".pdf")
        )
        if not is_pdf:
            return [
                PreparedDocument(
                    filename=safe_filename,
                    mime_type=mime_type or "application/octet-stream",
                    file_bytes=file_bytes,
                    page_number=1,
                    page_count=1,
                    was_split=False,
                )
            ]

        reader = PdfReader(BytesIO(file_bytes))
        page_count = len(reader.pages)
        if page_count <= 1:
            return [
                PreparedDocument(
                    filename=safe_filename,
                    mime_type="application/pdf",
                    file_bytes=file_bytes,
                    page_number=1,
                    page_count=page_count or 1,
                    was_split=False,
                )
            ]

        stem = Path(safe_filename).stem or "document"
        suffix = Path(safe_filename).suffix or ".pdf"
        documents: List[PreparedDocument] = []
        digits = max(3, len(str(page_count)))

        for index, page in enumerate(reader.pages, start=1):
            writer = PdfWriter()
            writer.add_page(page)
            buffer = BytesIO()
            writer.write(buffer)
            page_filename = (
                f"{stem}__page_{index:0{digits}d}_of_{page_count:0{digits}d}"
                f"{suffix}"
            )
            documents.append(
                PreparedDocument(
                    filename=page_filename,
                    mime_type="application/pdf",
                    file_bytes=buffer.getvalue(),
                    page_number=index,
                    page_count=page_count,
                    was_split=True,
                )
            )

        return documents
