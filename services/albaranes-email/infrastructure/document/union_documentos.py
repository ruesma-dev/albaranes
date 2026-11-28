# infrastructure/document/union_documentos.py
"""F-074 · bloque B: el PDF de una unidad de correo (R29, R32, R33; D12 (a)).

``pdf_de_unidad`` pone en UN PDF las páginas de los candidatos de una unidad,
en su orden: las de un PDF se copian con pypdf como en el troceo (R14) y cada
imagen JPEG/PNG es una página, convertida con Pillow (``_imagen_a_pdf``). Es
el PDF que va a la IA y del que salen los documentos unidos.

Los bytes dependen solo de los candidatos y su orden (R33): la conversión
endereza la foto con su orientación EXIF, pasa a RGB lo que no es RGB ni gris
(lo transparente, sobre blanco) y fija las fechas del PDF, que Pillow pone
con la hora de cada llamada. El JPEG se recodifica: no va tal cual (D12).
Cualquier fallo de lectura lanza; el pipeline vuelve entonces al bloque A (R34).
"""
from __future__ import annotations

import time
from collections.abc import Sequence
from io import BytesIO

from domain.models.unidad_correo import Candidato
from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter
from ruesma_comun.mime import MIME_PDF, detectar_mime

#: Puntos por pulgada con que se maqueta una imagen: a 200, una foto de
#: 2480 × 3508 px sale en A4 (la página no afecta a la lectura de la IA).
RESOLUCION_DPI = 200.0
#: Calidad del JPEG recodificado: alta, para que la letra pequeña se lea.
CALIDAD_JPEG = 90
#: Fecha fija de creación y modificación del PDF de una imagen (R33).
FECHA_FIJA = time.struct_time((2000, 1, 1, 0, 0, 0, 5, 1, 0))

TIPO_PDF = "pdf"
TIPO_IMAGEN = "imagen"
_MIMES_IMAGEN = frozenset({"image/jpeg", "image/png"})
_MODOS_DIRECTOS = frozenset({"RGB", "L"})
_BLANCO = (255, 255, 255)


def _imagen_a_pdf(datos: bytes) -> bytes:
    """Una página PDF con la imagen, enderezada y en RGB o gris (D12 (a))."""
    with Image.open(BytesIO(datos)) as original:
        imagen = ImageOps.exif_transpose(original)
        if imagen.mode not in _MODOS_DIRECTOS:
            rgba = imagen.convert("RGBA")
            imagen = Image.new("RGB", rgba.size, _BLANCO)
            imagen.paste(rgba, mask=rgba.getchannel("A"))
        salida = BytesIO()
        imagen.save(
            salida,
            format="PDF",
            resolution=RESOLUCION_DPI,
            quality=CALIDAD_JPEG,
            creationDate=FECHA_FIJA,
            modDate=FECHA_FIJA,
        )
    return salida.getvalue()


class UnionDocumentos:
    """Cuenta las páginas de un candidato y construye el PDF de su unidad."""

    def tipo(self, candidato: Candidato) -> str:
        """``pdf`` o ``imagen``, por los bytes (F-113); ``ValueError`` si no
        es PDF, JPEG ni PNG (D14)."""
        real = detectar_mime(candidato.file_bytes, declarado=candidato.content_type, nombre=candidato.nombre)
        if real == MIME_PDF:
            return TIPO_PDF
        if real in _MIMES_IMAGEN:
            return TIPO_IMAGEN
        raise ValueError(f"candidato de tipo {real}: solo PDF, JPEG o PNG")

    def paginas(self, candidato: Candidato) -> int:
        """Páginas del PDF, o 1 si es una imagen."""
        if self.tipo(candidato) == TIPO_IMAGEN:
            return 1
        return len(PdfReader(BytesIO(candidato.file_bytes)).pages)

    def pdf_de_unidad(self, candidatos: Sequence[Candidato]) -> bytes:
        """Las páginas de todos los candidatos, en orden, en UN PDF (R29, R32)."""
        escritor = PdfWriter()
        for candidato in candidatos:
            if self.tipo(candidato) == TIPO_IMAGEN:
                datos = _imagen_a_pdf(candidato.file_bytes)
            else:
                datos = candidato.file_bytes
            for pagina in PdfReader(BytesIO(datos)).pages:
                escritor.add_page(pagina)
        salida = BytesIO()
        escritor.write(salida)
        return salida.getvalue()
