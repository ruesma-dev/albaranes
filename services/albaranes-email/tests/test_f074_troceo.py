# tests/test_f074_troceo.py
"""F-074 T3 · ``PdfPageSplitter.split_por_rangos`` y ``contar_paginas`` (R14, R15).

PDF generados en memoria; cada página con un ancho distinto para poder
comprobar qué páginas lleva cada documento y en qué orden.
"""
from __future__ import annotations

import hashlib
from io import BytesIO

import pytest
from dobles_sv1 import pdf_de_paginas
from infrastructure.document.pdf_page_splitter import PdfPageSplitter, PreparedDocument
from pypdf import PdfReader, PdfWriter


def _pdf_marcado(paginas: int) -> bytes:
    """PDF de ``paginas`` páginas en blanco; la página k mide 100 + k de ancho."""
    escritor = PdfWriter()
    for k in range(1, paginas + 1):
        escritor.add_blank_page(width=100 + k, height=200)
    salida = BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def _anchos(pdf: bytes) -> list[int]:
    return [int(p.mediabox.width) - 100 for p in PdfReader(BytesIO(pdf)).pages]


def _sha(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


TROCEADOR = PdfPageSplitter()


def test_f074_r14_prepared_document_gana_dos_campos_opcionales_al_final():
    doc = PreparedDocument("a.pdf", "application/pdf", b"x", 1, 1, False)
    assert doc.page_hasta is None and doc.segmentacion is None


def test_f074_r14_rangos_dan_un_documento_por_grupo_con_sus_paginas_en_orden():
    pdf = _pdf_marcado(6)
    docs = TROCEADOR.split_por_rangos(
        filename="albaran.pdf", file_bytes=pdf, rangos=((1, 2), (3, 3), (4, 6)), segmentacion="ia"
    )
    assert [_anchos(d.file_bytes) for d in docs] == [[1, 2], [3], [4, 5, 6]]
    assert [d.filename for d in docs] == [
        "albaran__pages_001-002_of_006.pdf",
        "albaran__page_003_of_006.pdf",
        "albaran__pages_004-006_of_006.pdf",
    ]
    assert [(d.page_number, d.page_hasta, d.page_count) for d in docs] == [(1, 2, 6), (3, 3, 6), (4, 6, 6)]
    assert all(d.was_split and d.mime_type == "application/pdf" and d.segmentacion == "ia" for d in docs)


def test_f074_r14_relleno_crece_con_n_y_conserva_la_extension():
    pdf = pdf_de_paginas(1000)
    docs = TROCEADOR.split_por_rangos(
        filename="Scan.PDF", file_bytes=pdf, rangos=((1, 999), (1000, 1000)), segmentacion="ia"
    )
    assert [d.filename for d in docs] == ["Scan__pages_0001-0999_of_1000.PDF", "Scan__page_1000_of_1000.PDF"]


def test_f074_r14_sin_nombre_usa_el_de_siempre():
    docs = TROCEADOR.split_por_rangos(filename="", file_bytes=_pdf_marcado(2), rangos=((1, 2),), segmentacion="ia")
    assert docs[0].filename == "document__pages_001-002_of_002.pdf"


def test_f074_r14_plantilla_correo_para_el_bloque_b():
    docs = TROCEADOR.split_por_rangos(
        filename="a.pdf", file_bytes=_pdf_marcado(3), rangos=((1, 3),), segmentacion="ia_correo", plantilla="correo"
    )
    assert docs[0].filename == "a__correo_001-003_of_003.pdf"


def test_f074_r15_k_k_da_exactamente_lo_mismo_que_split():
    pdf = _pdf_marcado(4)
    hoy = TROCEADOR.split(filename="alb.pdf", mime_type="application/pdf", file_bytes=pdf)
    nuevos = TROCEADOR.split_por_rangos(
        filename="alb.pdf", file_bytes=pdf, rangos=tuple((k, k) for k in range(1, 5)), segmentacion="por_paginas:x"
    )
    for viejo, nuevo in zip(hoy, nuevos, strict=True):
        assert nuevo.file_bytes == viejo.file_bytes
        assert nuevo.filename == viejo.filename
        assert (nuevo.page_number, nuevo.page_count, nuevo.mime_type, nuevo.was_split) == (
            viejo.page_number, viejo.page_count, viejo.mime_type, viejo.was_split
        )
        assert nuevo.page_hasta == nuevo.page_number


def test_f074_r15_bytes_deterministas_por_rango():
    pdf = _pdf_marcado(5)
    uno = TROCEADOR.split_por_rangos(filename="a.pdf", file_bytes=pdf, rangos=((1, 3), (4, 5)), segmentacion="ia")
    dos = TROCEADOR.split_por_rangos(filename="b.pdf", file_bytes=pdf, rangos=((4, 5), (1, 3)), segmentacion="ia")
    assert _sha(uno[0].file_bytes) == _sha(dos[1].file_bytes)
    assert _sha(uno[1].file_bytes) == _sha(dos[0].file_bytes)


@pytest.mark.parametrize("rangos", [((0, 1),), ((2, 1),), ((1, 4),), ()])
def test_f074_r13_rangos_fuera_de_1_a_n_lanzan(rangos):
    with pytest.raises(ValueError):
        TROCEADOR.split_por_rangos(filename="a.pdf", file_bytes=_pdf_marcado(3), rangos=rangos, segmentacion="ia")


@pytest.mark.parametrize(
    "nombre, mime, datos, esperado",
    [
        ("a.pdf", "application/pdf", _pdf_marcado(3), 3),
        ("a.bin", "application/pdf", _pdf_marcado(2), 2),
        ("a.PDF", "application/octet-stream", _pdf_marcado(1), 1),
        ("foto.jpg", "image/jpeg", b"\xff\xd8\xff", 0),
        ("nota.txt", None, b"x", 0),
    ],
)
def test_f074_r12_contar_paginas(nombre, mime, datos, esperado):
    assert TROCEADOR.contar_paginas(filename=nombre, mime_type=mime, file_bytes=datos) == esperado
