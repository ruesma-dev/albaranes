# tests/test_f074_b_union.py
"""F-074 T15 · ``UnionDocumentos``: el PDF de una unidad de correo (R29, R32,
R33, R40).

Imágenes y PDF sintéticos, generados en memoria con Pillow y pypdf (la página
k de un PDF mide 100 + k de ancho para saber cuál es). Sin red ni disco.
"""
from __future__ import annotations

import hashlib
import time
from io import BytesIO
from pathlib import Path

import pytest
from domain.models.unidad_correo import Candidato
from infrastructure.document import union_documentos
from infrastructure.document.union_documentos import RESOLUCION_DPI, UnionDocumentos
from PIL import Image
from pypdf import PdfReader, PdfWriter

RAIZ_SV1 = Path(__file__).resolve().parents[1]
RAIZ_REPO = RAIZ_SV1.parents[1]
_PUNTOS = 72 / RESOLUCION_DPI


def _pdf_marcado(paginas: int, base: int = 100) -> bytes:
    escritor = PdfWriter()
    for k in range(1, paginas + 1):
        escritor.add_blank_page(width=base + k, height=200)
    salida = BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def _imagen(formato: str = "JPEG", *, tamano=(400, 200), modo: str = "RGB", color=(200, 30, 30), orientacion=None) -> bytes:
    imagen = Image.new(modo, tamano, color)
    salida = BytesIO()
    opciones = {}
    if orientacion is not None:
        exif = Image.Exif()
        exif[0x0112] = orientacion
        opciones["exif"] = exif.tobytes()
    imagen.save(salida, formato, **opciones)
    return salida.getvalue()


def _cand(datos: bytes, content_type: str = "application/pdf", nombre: str = "f.pdf", paginas: int = 1) -> Candidato:
    return Candidato(
        att_id="a", nombre=nombre, content_type=content_type, file_bytes=datos,
        sha256=hashlib.sha256(datos).hexdigest(), paginas=paginas,
    )


def _paginas(pdf: bytes):
    return PdfReader(BytesIO(pdf)).pages


def _tamano_pt(pagina) -> tuple[int, int]:
    return round(float(pagina.mediabox.width)), round(float(pagina.mediabox.height))


# --- paginas y tipo -------------------------------------------------------- #
def test_f074_r29_paginas_de_un_pdf_y_de_una_imagen():
    union = UnionDocumentos()
    assert union.paginas(_cand(_pdf_marcado(3))) == 3
    assert union.paginas(_cand(_imagen("JPEG"), "image/jpeg", "f.jpg")) == 1
    assert union.paginas(_cand(_imagen("PNG"), "image/png", "f.png")) == 1


def test_f074_r29_el_tipo_sale_de_los_bytes_no_del_declarado():
    union = UnionDocumentos()
    assert union.tipo(_cand(_pdf_marcado(2), "application/octet-stream", "sin_ext")) == "pdf"
    assert union.tipo(_cand(_imagen("JPEG"), "application/octet-stream", "foto")) == "imagen"
    assert union.tipo(_cand(_imagen("PNG"), "image/jpeg", "f.jpg")) == "imagen"
    assert union.paginas(_cand(_pdf_marcado(2), "application/octet-stream", "sin_ext")) == 2
    with pytest.raises(ValueError):
        union.tipo(_cand(_imagen("GIF", modo="P", color=1), "image/gif", "f.gif"))


# --- pdf_de_unidad --------------------------------------------------------- #
def test_f074_r32_paginas_de_pdf_en_orden_y_una_pagina_por_imagen():
    union = UnionDocumentos()
    unidad = [
        _cand(_pdf_marcado(2, base=100)),
        _cand(_imagen("JPEG", tamano=(400, 200)), "image/jpeg", "a.jpg"),
        _cand(_pdf_marcado(1, base=300)),
        _cand(_imagen("PNG", tamano=(200, 600)), "image/png", "b.png"),
    ]
    paginas = _paginas(union.pdf_de_unidad(unidad))
    assert len(paginas) == 5
    tamanos = [_tamano_pt(p) for p in paginas]
    assert tamanos[0] == (101, 200) and tamanos[1] == (102, 200) and tamanos[3] == (301, 200)
    assert tamanos[2] == (round(400 * _PUNTOS), round(200 * _PUNTOS))
    assert tamanos[4] == (round(200 * _PUNTOS), round(600 * _PUNTOS))


def test_f074_r33_la_misma_unidad_da_el_mismo_sha256_separada_mas_de_un_segundo():
    unidad = [_cand(_pdf_marcado(2)), _cand(_imagen("JPEG"), "image/jpeg", "a.jpg"), _cand(_imagen("PNG"), "image/png", "b.png")]
    primero = UnionDocumentos().pdf_de_unidad(unidad)
    time.sleep(1.1)
    segundo = UnionDocumentos().pdf_de_unidad(unidad)
    assert hashlib.sha256(primero).hexdigest() == hashlib.sha256(segundo).hexdigest()


def test_f074_r33_la_imagen_convertida_no_lleva_fechas_variables():
    datos = _imagen("JPEG")
    primero = union_documentos._imagen_a_pdf(datos)
    time.sleep(1.1)
    segundo = union_documentos._imagen_a_pdf(datos)
    assert primero == segundo
    info = PdfReader(BytesIO(primero)).metadata
    assert info["/CreationDate"] == info["/ModDate"] == "D:20000101000000Z"


def test_f074_r33_otro_orden_u_otro_candidato_dan_otro_pdf():
    a, b = _cand(_pdf_marcado(1, base=100)), _cand(_pdf_marcado(1, base=300))
    union = UnionDocumentos()
    assert union.pdf_de_unidad([a, b]) != union.pdf_de_unidad([b, a])
    assert [_tamano_pt(p)[0] for p in _paginas(union.pdf_de_unidad([b, a]))] == [301, 101]


# --- _imagen_a_pdf (D12 (a)) ----------------------------------------------- #
def test_f074_r32_la_foto_de_movil_se_endereza_con_su_orientacion_exif():
    # Orientación 6: la foto está girada 90° y el visor la enseña en vertical.
    girada = _imagen("JPEG", tamano=(400, 200), orientacion=6)
    pagina = _paginas(union_documentos._imagen_a_pdf(girada))[0]
    assert _tamano_pt(pagina) == (round(200 * _PUNTOS), round(400 * _PUNTOS))


@pytest.mark.parametrize(
    "formato, modo, color",
    [("PNG", "RGBA", (10, 20, 30, 128)), ("PNG", "P", 3), ("PNG", "LA", (40, 255)), ("JPEG", "CMYK", (0, 0, 0, 0)),
     ("PNG", "1", 1)],
)
def test_f074_r32_cualquier_modo_se_convierte_a_una_pagina_rgb(formato, modo, color):
    pdf = union_documentos._imagen_a_pdf(_imagen(formato, modo=modo, color=color, tamano=(300, 150)))
    pagina = _paginas(pdf)[0]
    assert _tamano_pt(pagina) == (round(300 * _PUNTOS), round(150 * _PUNTOS))
    imagenes = pagina.images
    assert len(imagenes) == 1 and imagenes[0].image.mode == "RGB"


@pytest.mark.parametrize("modo, color", [("RGB", (1, 2, 3)), ("L", 7)])
def test_f074_r32_rgb_y_gris_se_quedan_en_su_modo(modo, color):
    pagina = _paginas(union_documentos._imagen_a_pdf(_imagen("PNG", modo=modo, color=color)))[0]
    assert pagina.images[0].image.mode == modo


def test_f074_r32_lo_transparente_queda_blanco():
    pdf = union_documentos._imagen_a_pdf(_imagen("PNG", modo="RGBA", color=(0, 0, 0, 0), tamano=(40, 40)))
    pixel = _paginas(pdf)[0].images[0].image.getpixel((20, 20))
    assert all(canal >= 250 for canal in pixel)


def test_f074_r34_una_imagen_ilegible_lanza():
    with pytest.raises(Exception):  # noqa: B017 — cualquier excepción vale: el pipeline vuelve al bloque A
        UnionDocumentos().pdf_de_unidad([_cand(b"\xff\xd8\xff\xe0 roto", "image/jpeg", "x.jpg")])


# --- requirements (R40) ---------------------------------------------------- #
@pytest.mark.parametrize(
    "ruta", [RAIZ_SV1 / "requirements.txt", RAIZ_REPO / "infra" / "manifests" / "sv1" / "requirements.txt"]
)
def test_f074_r40_los_dos_requirements_traen_pillow(ruta):
    lineas = [linea.split("#")[0].strip().lower() for linea in ruta.read_text(encoding="utf-8").splitlines()]
    assert "pillow>=10.0" in lineas
