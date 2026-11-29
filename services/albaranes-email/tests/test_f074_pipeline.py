# tests/test_f074_pipeline.py
"""F-074 T4 · el pipeline entrega un documento por grupo (bloque A).

Buzón e intake son dobles (``dobles_sv1``); la IA es un ``SegmentadorPaginas``
doble con respuestas fijas. PDF generados en memoria (la página k mide
100 + k de ancho, para saber qué páginas lleva cada documento). Ni red, ni
BBDD, ni Gemini. Requisitos: R3, R11, R12, R13, R16, R17, R27.
"""
from __future__ import annotations

import hashlib
import logging
from io import BytesIO

import pytest
from application.pipelines.polling_pipeline import PollingPipeline
from application.services.segmentacion_service import SegmentacionService
from dobles_sv1 import (
    ID_ERRORES,
    ID_PROCESADOS,
    BuzonDoble,
    IntakeDoble,
    adjunto,
    construir_pipeline,
    ejecutar_ciclo,
    mensaje,
)
from domain.models.segmentacion import LineaResumen, PaginaSegmentada, SegmentacionPdf
from domain.ports.segmentador_paginas import SegmentadorPaginas
from eml_sinteticos import Fichero, a_bytes, correo, jpeg_bytes
from infrastructure.document.mime_documento_extractor import MimeDocumentoExtractor
from infrastructure.document.pdf_page_splitter import PdfPageSplitter
from pypdf import PdfReader, PdfWriter

ITEM = "#microsoft.graph.itemAttachment"
CENTINELA = "CENTINELA-F074"
CLAVES_NUEVAS = {"page_hasta", "segmentacion", "copia_de_pagina"}


def _pdf_marcado(paginas: int) -> bytes:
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


class SegmentadorDoble(SegmentadorPaginas):
    def __init__(self, respuesta: SegmentacionPdf | BaseException) -> None:
        self._respuesta = respuesta
        self.llamadas: list[tuple[bytes, int]] = []

    def segmentar(self, *, pdf_bytes, total_paginas, ficheros=None):
        self.llamadas.append((pdf_bytes, total_paginas))
        if isinstance(self._respuesta, BaseException):
            raise self._respuesta
        return self._respuesta


def _seg(*inicia: bool, num: str = "N1", lineas: dict[int, list[LineaResumen]] | None = None) -> SegmentacionPdf:
    lineas = lineas or {}
    return SegmentacionPdf(
        paginas=[
            PaginaSegmentada(
                pagina=k,
                inicia_albaran=v,
                confianza_pct=95,
                numero_albaran=num,
                indicio=f"indicio {CENTINELA}",
                lineas=lineas.get(k, []),
            )
            for k, v in enumerate(inicia, start=1)
        ]
    )


def _servicio(segmentador: SegmentadorPaginas) -> SegmentacionService:
    return SegmentacionService(segmentador=segmentador, confianza_min=80, max_paginas=30, max_paginas_grupo=10)


def _ciclo(adjuntos, ficheros, *, segmentador=None, splitter=None):
    buzon = BuzonDoble(mensajes=[mensaje("msg-1")], adjuntos={"msg-1": adjuntos}, ficheros=ficheros)
    intake = IntakeDoble()
    opciones = {} if segmentador is None else {"segmentacion": _servicio(segmentador)}
    if splitter is None:
        pipeline = construir_pipeline(buzon, intake, **opciones)
    else:
        pipeline = PollingPipeline(
            mailbox=buzon, orchestrator=intake, pdf_splitter=splitter,
            extractor_correo=MimeDocumentoExtractor(), **opciones,
        )
    ejecutar_ciclo(pipeline)
    return buzon, intake


def _pdf_directo(nombre: str = f"albaran {CENTINELA}.pdf", content_type: str = "application/pdf"):
    return adjunto("a1", nombre, content_type=content_type)


# --- R3 · un documento por grupo ------------------------------------------ #
def test_f074_r3_un_documento_por_grupo_con_sus_paginas_en_orden():
    pdf = _pdf_marcado(5)
    doble = SegmentadorDoble(_seg(True, False, True, False, False))
    buzon, intake = _ciclo([_pdf_directo("alb.pdf")], {"a1": pdf}, segmentador=doble)

    assert doble.llamadas == [(pdf, 5)]
    assert [_anchos(e.file_bytes) for e in intake.envios] == [[1, 2], [3, 4, 5]]
    assert [e.filename for e in intake.envios] == ["alb__pages_001-002_of_005.pdf", "alb__pages_003-005_of_005.pdf"]
    metas = [e.meta for e in intake.envios]
    assert [(m["page_number"], m["page_hasta"], m["total_pages"]) for m in metas] == [(1, 2, 5), (3, 5, 5)]
    assert {m["segmentacion"] for m in metas} == {"ia"}
    assert {m["attachment_sha256"] for m in metas} == {_sha(pdf)}
    assert [m["page_sha256"] for m in metas] == [_sha(e.file_bytes) for e in intake.envios]
    assert [m["attachment_size_bytes"] for m in metas] == [len(e.file_bytes) for e in intake.envios]
    assert all("copia_de_pagina" not in m for m in metas)
    assert buzon.movidos == [("msg-1", ID_PROCESADOS)]


def test_f074_r16_meta_es_el_de_hoy_mas_las_claves_nuevas():
    pdf = _pdf_marcado(2)
    _, hoy = _ciclo([_pdf_directo("a.pdf")], {"a1": pdf})
    _, nuevo = _ciclo([_pdf_directo("a.pdf")], {"a1": pdf}, segmentador=SegmentadorDoble(_seg(True, True, num="X")))
    for viejo, envio in zip(hoy.envios, nuevo.envios, strict=True):
        assert envio.file_bytes == viejo.file_bytes
        assert {k: v for k, v in envio.meta.items() if k not in CLAVES_NUEVAS} == viejo.meta
        assert envio.meta["page_hasta"] == envio.meta["page_number"]
        assert envio.meta["segmentacion"] == "ia"


def test_f074_r27_copia_de_pagina_en_el_meta_del_documento_que_abre():
    lineas = [LineaResumen(cantidad=2, importe=10)]
    doble = SegmentadorDoble(_seg(True, False, False, lineas={1: lineas, 3: lineas}))
    _, intake = _ciclo([_pdf_directo("a.pdf")], {"a1": _pdf_marcado(3)}, segmentador=doble)
    assert [_anchos(e.file_bytes) for e in intake.envios] == [[1, 2], [3]]
    assert "copia_de_pagina" not in intake.envios[0].meta
    assert intake.envios[1].meta["copia_de_pagina"] == 1


# --- R11 · apagada, exactamente como hoy ---------------------------------- #
def test_f074_r11_sin_segmentacion_el_meta_y_los_bytes_son_los_de_hoy():
    pdf = _pdf_marcado(3)
    _, intake = _ciclo([_pdf_directo("a.pdf")], {"a1": pdf})
    esperado = PdfPageSplitter().split(filename="a.pdf", mime_type="application/pdf", file_bytes=pdf)
    assert [e.file_bytes for e in intake.envios] == [p.file_bytes for p in esperado]
    assert [e.filename for e in intake.envios] == [p.filename for p in esperado]
    assert all(not CLAVES_NUEVAS & set(e.meta) for e in intake.envios)


def test_f074_r11_el_constructor_admite_no_pasar_la_segmentacion():
    pipeline = PollingPipeline(
        mailbox=BuzonDoble(mensajes=[], adjuntos={}, ficheros={}),
        orchestrator=IntakeDoble(),
        pdf_splitter=PdfPageSplitter(),
        extractor_correo=MimeDocumentoExtractor(),
    )
    assert pipeline._segmentacion is None


# --- R12 · 1 página, imagen u otro tipo: nunca llama a la IA ------------- #
@pytest.mark.parametrize(
    "nombre, content_type, datos",
    [
        ("una.pdf", "application/pdf", _pdf_marcado(1)),
        ("foto.jpg", "image/jpeg", jpeg_bytes(b"foto-f074")),
        ("nota.txt", "text/plain", b"texto"),
    ],
)
def test_f074_r12_una_pagina_imagen_u_otro_no_llaman_a_la_ia(nombre, content_type, datos):
    doble = SegmentadorDoble(_seg(True))
    _, con = _ciclo([adjunto("a1", nombre, content_type=content_type)], {"a1": datos}, segmentador=doble)
    _, sin = _ciclo([adjunto("a1", nombre, content_type=content_type)], {"a1": datos})
    assert doble.llamadas == []
    assert [e.meta for e in con.envios] == [e.meta for e in sin.envios]
    assert [e.file_bytes for e in con.envios] == [e.file_bytes for e in sin.envios]


# --- R9/R8 por el pipeline: troceo por páginas con su motivo ------------- #
def test_f074_r9_error_de_la_ia_trocea_por_paginas_con_los_bytes_de_hoy():
    pdf = _pdf_marcado(3)
    _, hoy = _ciclo([_pdf_directo("a.pdf")], {"a1": pdf})
    buzon, intake = _ciclo([_pdf_directo("a.pdf")], {"a1": pdf}, segmentador=SegmentadorDoble(RuntimeError("cuota")))
    assert [e.file_bytes for e in intake.envios] == [e.file_bytes for e in hoy.envios]
    assert [e.filename for e in intake.envios] == [e.filename for e in hoy.envios]
    assert {e.meta["segmentacion"] for e in intake.envios} == {"por_paginas:error_ia:RuntimeError"}
    assert buzon.movidos == [("msg-1", ID_PROCESADOS)]


def test_f074_r8_respuesta_invalida_por_el_pipeline():
    _, intake = _ciclo([_pdf_directo("a.pdf")], {"a1": _pdf_marcado(3)}, segmentador=SegmentadorDoble(_seg(True, False)))
    assert len(intake.envios) == 3
    assert {e.meta["segmentacion"] for e in intake.envios} == {"por_paginas:respuesta_invalida"}


# --- R13 · ninguna página se pierde ni se repite ------------------------- #
@pytest.mark.parametrize(
    "inicia",
    [(True, False), (True, True, True), (True, False, False, True, False, True), (True,) + (False,) * 11],
)
def test_f074_r13_los_documentos_cubren_las_n_paginas_una_vez(inicia):
    n = len(inicia)
    _, intake = _ciclo([_pdf_directo("a.pdf")], {"a1": _pdf_marcado(n)}, segmentador=SegmentadorDoble(_seg(*inicia)))
    assert [k for e in intake.envios for k in _anchos(e.file_bytes)] == list(range(1, n + 1))


# --- caminos: PDF interior de un correo adjunto y MIME octet-stream ------ #
def test_f074_r3_pdf_interior_de_un_correo_adjunto_se_segmenta():
    pdf = _pdf_marcado(3)
    eml = a_bytes(correo(adjuntos=[Fichero(datos=pdf, nombre="lote.pdf")]))
    correo_adj = adjunto("c1", f"RV: {CENTINELA}", content_type="message/rfc822", odata_type=ITEM, size=5000)
    doble = SegmentadorDoble(_seg(True, False, False))
    buzon, intake = _ciclo([correo_adj], {"c1": eml}, segmentador=doble)
    assert doble.llamadas == [(pdf, 3)]
    assert [e.filename for e in intake.envios] == ["lote__pages_001-003_of_003.pdf"]
    meta = intake.envios[0].meta
    assert (meta["correo_adjunto_id"], meta["correo_adjunto_nivel"], meta["segmentacion"]) == ("c1", 1, "ia")
    assert buzon.movidos == [("msg-1", ID_PROCESADOS)]


def test_f074_r3_pdf_con_mime_octet_stream_se_segmenta_con_el_mime_real():
    pdf = _pdf_marcado(2)
    doble = SegmentadorDoble(_seg(True, False))
    _, intake = _ciclo([_pdf_directo("escaneo", "application/octet-stream")], {"a1": pdf}, segmentador=doble)
    assert doble.llamadas == [(pdf, 2)]
    assert [e.filename for e in intake.envios] == ["escaneo__pages_001-002_of_002.pdf"]
    meta = intake.envios[0].meta
    assert meta["attachment_content_type"] == "application/pdf"
    assert meta["attachment_content_type_declarado"] == "application/octet-stream"


# --- fallo del troceo por rangos: como un fallo de split ------------------ #
class _TroceadorQueFallaPorRangos(PdfPageSplitter):
    def split_por_rangos(self, **kwargs):
        raise ValueError(f"roto {CENTINELA}")


def test_f074_r13_fallo_del_troceo_por_rangos_es_fallo_del_adjunto(caplog):
    with caplog.at_level(logging.ERROR):
        buzon, intake = _ciclo(
            [_pdf_directo("a.pdf")], {"a1": _pdf_marcado(2)},
            segmentador=SegmentadorDoble(_seg(True, False)), splitter=_TroceadorQueFallaPorRangos(),
        )
    assert intake.envios == []
    assert buzon.movidos == [("msg-1", ID_ERRORES)]
    assert any("att=a1" in r.getMessage() for r in caplog.records if r.levelno == logging.ERROR)


# --- R17 · la línea INFO por PDF multipágina ------------------------------ #
def _lineas_r17(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if "segmentacion=" in r.getMessage() and "rangos=" in r.getMessage()]


def test_f074_r17_linea_info_con_sha_rangos_y_cortes_sin_nombres_ni_indicios(caplog):
    pdf = _pdf_marcado(4)
    doble = SegmentadorDoble(_seg(True, False, True, True, num="N1"))
    with caplog.at_level(logging.INFO):
        _ciclo([_pdf_directo()], {"a1": pdf}, segmentador=doble)
    lineas = _lineas_r17(caplog)
    assert lineas == [
        f"msg=msg-1 att=a1 sha={_sha(pdf)[:8]} segmentacion=ia paginas=4 rangos=1-2,3,4 cortes=3:ia,4:ia"
    ]
    registro = next(r for r in caplog.records if r.getMessage() == lineas[0])
    assert registro.levelno == logging.INFO


def test_f074_r17_sin_cortes_y_por_paginas(caplog):
    with caplog.at_level(logging.INFO):
        _ciclo([_pdf_directo()], {"a1": _pdf_marcado(2)}, segmentador=SegmentadorDoble(_seg(True, False)))
        _ciclo([_pdf_directo()], {"a1": _pdf_marcado(2)}, segmentador=SegmentadorDoble(OSError("x")))
    lineas = _lineas_r17(caplog)
    assert [linea.split(" ", 3)[3] for linea in lineas] == [
        "segmentacion=ia paginas=2 rangos=1-2 cortes=-",
        "segmentacion=por_paginas:error_ia:OSError paginas=2 rangos=1,2 cortes=-",
    ]
    assert CENTINELA not in "\n".join(lineas)


def test_f074_r17_apagada_no_escribe_la_linea(caplog):
    with caplog.at_level(logging.INFO):
        _ciclo([_pdf_directo()], {"a1": _pdf_marcado(2)})
    assert _lineas_r17(caplog) == []
