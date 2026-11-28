# tests/test_f074_b_pipeline.py
"""F-074 T18–T19 · bloque B en el pipeline: varios adjuntos del mismo correo.

Buzón e intake son dobles (``dobles_sv1``); la IA es un ``SegmentadorPaginas``
doble. PDF e imágenes sintéticos, en memoria: la página k de un PDF de
``base`` mide ``base + k`` puntos de ancho, y cada imagen Pillow tiene un
tamaño propio, para saber qué páginas lleva cada documento. Ni red, ni BBDD,
ni Gemini. Requisitos: R29–R39.
"""
from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable
from io import BytesIO

import pytest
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
from eml_sinteticos import Anidado, Fichero, a_bytes, correo
from infrastructure.document.union_documentos import RESOLUCION_DPI, UnionDocumentos
from PIL import Image
from pypdf import PdfReader, PdfWriter

CENTINELA = "CENTINELA-F074B"
ITEM = "#microsoft.graph.itemAttachment"
_PT = 72 / RESOLUCION_DPI


# --------------------------------------------------------------- utilidades
def _pdf(paginas: int, base: int = 100) -> bytes:
    escritor = PdfWriter()
    for k in range(1, paginas + 1):
        escritor.add_blank_page(width=base + k, height=200)
    salida = BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def _foto(ancho_px: int, formato: str = "JPEG") -> bytes:
    salida = BytesIO()
    Image.new("RGB", (ancho_px, 100), (120, 40, 40)).save(salida, formato)
    return salida.getvalue()


def _anchos(pdf: bytes) -> list[int]:
    return [round(float(p.mediabox.width)) for p in PdfReader(BytesIO(pdf)).pages]


def _ancho_foto(ancho_px: int) -> int:
    return round(ancho_px * _PT)


def _sha(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _seg(inicia: list[bool], *, num: str = "N1", lineas: dict[int, list[LineaResumen]] | None = None) -> SegmentacionPdf:
    lineas = lineas or {}
    return SegmentacionPdf(paginas=[
        PaginaSegmentada(pagina=k, inicia_albaran=v, confianza_pct=95, numero_albaran=num,
                         indicio=f"indicio {CENTINELA}", lineas=lineas.get(k, []))
        for k, v in enumerate(inicia, start=1)
    ])


class SegmentadorDoble(SegmentadorPaginas):
    """Responde con ``respuesta(total_paginas)``, una respuesta fija o lanza."""

    def __init__(self, respuesta: Callable[[int], SegmentacionPdf] | SegmentacionPdf | BaseException | None = None):
        self._respuesta = respuesta if respuesta is not None else (lambda n: _seg([True] * n))
        self.llamadas: list[tuple[bytes, int, tuple | None]] = []

    def segmentar(self, *, pdf_bytes, total_paginas, ficheros=None):
        self.llamadas.append((pdf_bytes, total_paginas, ficheros))
        if isinstance(self._respuesta, BaseException):
            raise self._respuesta
        if callable(self._respuesta):
            return self._respuesta(total_paginas)
        return self._respuesta


class IntakeQueApunta(IntakeDoble):
    """Apunta cada envío en la lista de llamadas del buzón, para ver el orden."""

    def __init__(self, buzon: BuzonDoble, **kwargs) -> None:
        super().__init__(**kwargs)
        self._buzon = buzon

    def submit_email_received(self, **kwargs):
        self._buzon.llamadas.append(("submit", kwargs["filename"]))
        return super().submit_email_received(**kwargs)


class UnionQueFalla(UnionDocumentos):
    def pdf_de_unidad(self, candidatos):
        raise OSError("conversion rota a proposito")


def _ciclo(adjuntos, ficheros, *, segmentador=None, b=True, union=None, fallar_intake=False, max_paginas=30):
    buzon = BuzonDoble(mensajes=[mensaje("msg-1")], adjuntos={"msg-1": adjuntos}, ficheros=ficheros)
    intake = IntakeQueApunta(buzon, fallar=fallar_intake)
    segmentador = segmentador if segmentador is not None else SegmentadorDoble()
    servicio = SegmentacionService(segmentador=segmentador, confianza_min=80, max_paginas=max_paginas,
                                   max_paginas_grupo=10)
    opciones = {"segmentacion": servicio}
    if b:
        opciones.update(union=union or UnionDocumentos(), segmentacion_correo=True)
    ejecutar_ciclo(construir_pipeline(buzon, intake, **opciones))
    return buzon, intake, segmentador


def _jpg(att_id: str, nombre: str = "foto.jpg", content_type: str = "image/jpeg"):
    return adjunto(att_id, nombre, content_type=content_type)


def _pdf_att(att_id: str, nombre: str = "alb.pdf"):
    return adjunto(att_id, nombre)


def _eml_att(att_id: str):
    return adjunto(att_id, f"Asunto {CENTINELA}", content_type="message/rfc822", odata_type=ITEM)


def _eml(*ficheros) -> bytes:
    return a_bytes(correo(adjuntos=list(ficheros)))


def _de_unidad(seg: SegmentadorDoble) -> list:
    """Las llamadas de una unidad del bloque B (con ``ficheros``)."""
    return [llamada for llamada in seg.llamadas if llamada[2] is not None]


def _sin_claves_b(meta: dict) -> dict:
    return {k: v for k, v in meta.items() if k not in {"page_hasta", "segmentacion", "copia_de_pagina"}}


# ===================================================== T18 · recoger (R29, R30, R35, R37, R38)
def test_f074_r29_una_sola_llamada_por_unidad_con_las_paginas_en_orden_y_sus_ficheros():
    adjuntos = [_pdf_att("a1"), _jpg("a2"), _pdf_att("a3")]
    ficheros = {"a1": _pdf(2, base=100), "a2": _foto(400), "a3": _pdf(1, base=300)}
    _, _, seg = _ciclo(adjuntos, ficheros)

    de_unidad = _de_unidad(seg)
    assert len(de_unidad) == 1
    pdf_unidad, total, lista = de_unidad[0]
    assert total == 4
    assert _anchos(pdf_unidad) == [101, 102, _ancho_foto(400), 301]
    assert [(f.desde, f.hasta, f.tipo) for f in lista] == [(1, 2, "pdf"), (3, 3, "imagen"), (4, 4, "pdf")]


def test_f074_r29_todos_los_candidatos_se_descargan_antes_de_ingerir_ninguno():
    adjuntos = [_jpg("a1"), _jpg("a2"), _jpg("a3")]
    buzon, intake, _ = _ciclo(adjuntos, {"a1": _foto(200), "a2": _foto(210), "a3": _foto(220)})
    orden = [nombre for nombre, _ in buzon.llamadas if nombre in {"download_attachment_value", "submit"}]
    assert orden == ["download_attachment_value"] * 3 + ["submit"] * 3
    assert len(intake.envios) == 3


def test_f074_r29_el_candidato_se_reconoce_por_su_mime_real():
    # Foto de WhatsApp con octet-stream (F-113): es candidata.
    adjuntos = [_jpg("a1", "foto", "application/octet-stream"), _jpg("a2")]
    _, _, seg = _ciclo(adjuntos, {"a1": _foto(200), "a2": _foto(210)})
    assert len(seg.llamadas) == 1 and seg.llamadas[0][1] == 2


def test_f074_r30_nunca_mezcla_el_exterior_con_un_correo_adjunto_ni_dos_correos_adjuntos():
    adjuntos = [_pdf_att("a1"), _eml_att("c1"), _jpg("a2"), _eml_att("c2")]
    ficheros = {
        "a1": _pdf(1, base=100),
        "a2": _foto(400),
        "c1": _eml(Fichero(datos=_pdf(1, base=200), nombre="x.pdf"), Fichero(datos=_pdf(1, base=210), nombre="y.pdf")),
        "c2": _eml(Fichero(datos=_pdf(2, base=300), nombre="z.pdf"),
                   Fichero(datos=_foto(500), maintype="image", subtype="jpeg", nombre="f.jpg")),
    }
    _, intake, seg = _ciclo(adjuntos, ficheros)

    assert [_anchos(pdf) for pdf, _, _ in _de_unidad(seg)] == [
        [101, _ancho_foto(400)],          # exterior: a1 y a2
        [201, 211],                       # c1
        [301, 302, _ancho_foto(500)],     # c2
    ]
    assert len(intake.envios) == 7


def test_f074_r37_lo_que_no_es_candidato_y_el_nivel_2_van_solos_por_el_bloque_a():
    gif = b"GIF89a" + b"\x00" * 20
    interior = correo(adjuntos=[Fichero(datos=_pdf(1, base=400), nombre="n2.pdf")])
    adjuntos = [_jpg("a1"), adjunto("a2", "anim.gif", content_type="image/gif"), _eml_att("c1"), _jpg("a3")]
    ficheros = {
        "a1": _foto(200), "a2": gif, "a3": _foto(220),
        "c1": _eml(Fichero(datos=_pdf(1, base=300), nombre="n1.pdf"), Anidado(interior)),
    }
    buzon, intake, seg = _ciclo(adjuntos, ficheros)

    # Una sola llamada: el exterior (a1 y a3). El GIF y el PDF de nivel 2 salen solos;
    # el correo c1 se queda con un único candidato de nivel 1: bloque A, sin llamada.
    assert [total for _, total, _ in seg.llamadas] == [2]
    por_nombre = {e.filename: e for e in intake.envios}
    assert por_nombre["anim.gif"].file_bytes == gif
    assert por_nombre["n2.pdf"].meta["correo_adjunto_nivel"] == 2
    assert "segmentacion" not in por_nombre["n2.pdf"].meta and "segmentacion" not in por_nombre["n1.pdf"].meta
    assert buzon.movidos == [("msg-1", ID_PROCESADOS)]


def test_f074_r37_una_unidad_de_un_candidato_es_el_bloque_a_exacto():
    pdf = _pdf(3)
    seg_a = SegmentadorDoble(lambda n: _seg([True, False, True], num="X"))
    _, solo_a, _ = _ciclo([_pdf_att("a1")], {"a1": pdf}, segmentador=seg_a, b=False)
    seg_b = SegmentadorDoble(lambda n: _seg([True, False, True], num="X"))
    _, con_b, llamadas_b = _ciclo([_pdf_att("a1")], {"a1": pdf}, segmentador=seg_b)
    assert [(e.filename, e.file_bytes, e.meta) for e in con_b.envios] == [
        (e.filename, e.file_bytes, e.meta) for e in solo_a.envios
    ]
    assert [(t, f) for _, t, f in llamadas_b.llamadas] == [(3, None)]


@pytest.mark.parametrize("apagado", [{"b": False}, {"b": True, "sin_union": True}, {"b": True, "sin_interruptor": True}])
def test_f074_r37_con_el_bloque_b_apagado_cada_adjunto_va_por_el_bloque_a(apagado):
    adjuntos = [_pdf_att("a1"), _jpg("a2"), _pdf_att("a3")]
    ficheros = {"a1": _pdf(2), "a2": _foto(300), "a3": _pdf(1)}
    buzon = BuzonDoble(mensajes=[mensaje("msg-1")], adjuntos={"msg-1": adjuntos}, ficheros=ficheros)
    intake = IntakeDoble()
    seg = SegmentadorDoble()
    opciones = {"segmentacion": SegmentacionService(segmentador=seg, confianza_min=80, max_paginas=30,
                                                    max_paginas_grupo=10)}
    if apagado["b"]:
        opciones["union"] = None if apagado.get("sin_union") else UnionDocumentos()
        opciones["segmentacion_correo"] = not apagado.get("sin_interruptor")
    ejecutar_ciclo(construir_pipeline(buzon, intake, **opciones))
    assert [(t, f) for _, t, f in seg.llamadas] == [(2, None)]   # solo el PDF de 2 páginas, como el bloque A
    assert len(intake.envios) == 4


def test_f074_r35_si_falla_la_descarga_de_un_candidato_los_demas_van_por_el_bloque_a(caplog):
    adjuntos = [_pdf_att("a1"), _jpg("a2"), _jpg("a3")]
    ficheros = {"a1": _pdf(2), "a2": ConnectionError("Graph caido"), "a3": _foto(300)}
    with caplog.at_level(logging.INFO):
        buzon, intake, seg = _ciclo(adjuntos, ficheros, segmentador=SegmentadorDoble(lambda n: _seg([True, False])))
    assert [(t, f) for _, t, f in seg.llamadas] == [(2, None)]     # solo el PDF de 2 páginas, por el bloque A
    assert [e.meta.get("segmentacion") for e in intake.envios] == ["ia", None]
    assert "msg=msg-1 unidad=exterior segmentacion_correo=bloque_a motivo=candidato_fallido candidatos=2" in caplog.text
    assert buzon.movidos == [("msg-1", ID_ERRORES)]


def test_f074_r35_un_correo_adjunto_ilegible_falla_como_hoy_y_el_exterior_sigue():
    adjuntos = [_jpg("a1"), _eml_att("c1"), _jpg("a2")]
    buzon, intake, seg = _ciclo(adjuntos, {"a1": _foto(200), "a2": _foto(210), "c1": b""})
    assert [t for _, t, _ in seg.llamadas] == [2]
    assert len(intake.envios) == 2
    assert buzon.movidos == [("msg-1", ID_ERRORES)]


def test_f074_r38_un_contexto_por_correo_y_procesados_si_todo_entra():
    adjuntos = [_jpg("a1"), _eml_att("c1"), _jpg("a2")]
    ficheros = {"a1": _foto(200), "a2": _foto(210),
                "c1": _eml(Fichero(datos=_pdf(1), nombre="x.pdf"), Fichero(datos=_pdf(1, base=150), nombre="y.pdf"))}
    buzon, intake, _ = _ciclo(adjuntos, ficheros)
    assert buzon.veces("get_contenido") == 1
    assert {id(e.contexto_correo) for e in intake.envios} == {id(intake.envios[0].contexto_correo)}
    assert buzon.movidos == [("msg-1", ID_PROCESADOS)]


def test_f074_r38_un_correo_adjunto_sin_documentos_validos_no_es_fallo():
    adjuntos = [_jpg("a1"), _eml_att("c1"), _jpg("a2")]
    vacio = _eml(Fichero(datos=b"texto", maintype="text", subtype="plain", nombre="nota.txt"))
    buzon, intake, _ = _ciclo(adjuntos, {"a1": _foto(200), "a2": _foto(210), "c1": vacio})
    assert len(intake.envios) == 2
    assert buzon.movidos == [("msg-1", ID_PROCESADOS)]
