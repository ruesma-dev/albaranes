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


def _pdf_sin_paginas() -> bytes:
    salida = BytesIO()
    PdfWriter().write(salida)
    return salida.getvalue()


def test_f074_r34_un_pdf_sin_paginas_lleva_la_unidad_al_bloque_a_sin_llamar_a_la_ia(caplog):
    """Review del B, cambio 1: un PDF que pypdf lee con 0 páginas no entra en la unidad (R34, R36)."""
    adjuntos = [_pdf_att("a1"), _jpg("a2")]
    ficheros = {"a1": _pdf_sin_paginas(), "a2": _foto(200)}
    with caplog.at_level(logging.INFO):
        buzon_b, intake_b, seg_b = _ciclo(adjuntos, ficheros)
    buzon_a, intake_a, _ = _ciclo(adjuntos, ficheros, b=False)
    assert _de_unidad(seg_b) == []
    assert "msg=msg-1 unidad=exterior segmentacion_correo=bloque_a motivo=union:sin_paginas candidatos=2" in caplog.text
    assert [(e.filename, e.file_bytes, e.meta) for e in intake_b.envios] == [
        (e.filename, e.file_bytes, e.meta) for e in intake_a.envios
    ]
    assert buzon_b.movidos == buzon_a.movidos


def test_f074_r35_un_adjunto_que_llega_vacio_si_se_descargo_y_falla_al_unir(caplog):
    """Campaña de T22: 0 bytes no es una descarga fallida (D15), es un PDF ilegible (R34)."""
    with caplog.at_level(logging.INFO):
        buzon, intake, seg = _ciclo([_pdf_att("a1"), _jpg("a2"), _jpg("a3")],
                                    {"a1": b"", "a2": _foto(200), "a3": _foto(210)})
    assert seg.llamadas == []
    assert [e.file_bytes for e in intake.envios] == [_foto(200), _foto(210)]
    assert "msg=msg-1 unidad=exterior segmentacion_correo=bloque_a motivo=union:EmptyFileError candidatos=3" in caplog.text
    assert "candidato_fallido" not in caplog.text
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


# ===================================================== T19 · entregar (R31–R34, R36, R39)
def _misma(n_inicia: list[bool], **kw):
    return SegmentadorDoble(lambda n: _seg(n_inicia, **kw))


def test_f074_r31_un_tramo_de_imagen_sale_con_sus_bytes_y_el_meta_de_hoy():
    adjuntos = [_jpg("a1", "f1.jpg"), _jpg("a2", "f2.jpg")]
    ficheros = {"a1": _foto(200), "a2": _foto(210)}
    _, hoy, _ = _ciclo(adjuntos, ficheros, b=False)
    _, intake, seg = _ciclo(adjuntos, ficheros)

    assert len(seg.llamadas) == 1
    for viejo, nuevo in zip(hoy.envios, intake.envios, strict=True):
        assert (nuevo.filename, nuevo.file_bytes, nuevo.content_type) == (viejo.filename, viejo.file_bytes, viejo.content_type)
        assert _sin_claves_b(nuevo.meta) == viejo.meta
        assert (nuevo.meta["page_hasta"], nuevo.meta["segmentacion"]) == (1, "ia_correo")
        assert "copia_de_pagina" not in nuevo.meta and "union_adjuntos" not in nuevo.meta


def test_f074_r31_un_tramo_de_pdf_sale_como_el_bloque_a_con_ese_rango():
    pdf = _pdf(3)
    adjuntos = [_pdf_att("a1", "alb.pdf"), _jpg("a2")]
    _, solo_a, _ = _ciclo([_pdf_att("a1", "alb.pdf")], {"a1": pdf}, segmentador=_misma([True, False, True]), b=False)
    _, intake, seg = _ciclo(adjuntos, {"a1": pdf, "a2": _foto(300)}, segmentador=_misma([True, False, True, True]))

    assert [t for _, t, _ in seg.llamadas] == [4]                    # una sola llamada: la de la unidad
    assert [e.filename for e in intake.envios] == ["alb__pages_001-002_of_003.pdf", "alb__page_003_of_003.pdf", "foto.jpg"]
    for viejo, nuevo in zip(solo_a.envios, intake.envios[:2], strict=True):
        assert nuevo.file_bytes == viejo.file_bytes
        assert {**viejo.meta, "segmentacion": "ia_correo"} == nuevo.meta
    assert [(e.meta["page_number"], e.meta["page_hasta"], e.meta["total_pages"]) for e in intake.envios] == [
        (1, 2, 3), (3, 3, 3), (1, 1, 1)
    ]


def test_f074_r32_un_grupo_de_dos_candidatos_es_un_pdf_unido_con_su_meta():
    pdf, foto = _pdf(1, base=100), _foto(400)
    adjuntos = [_pdf_att("a1", f"alb {CENTINELA}.pdf"), _jpg("a2")]
    buzon, intake, _ = _ciclo(adjuntos, {"a1": pdf, "a2": foto}, segmentador=_misma([True, False]))

    assert len(intake.envios) == 1
    envio = intake.envios[0]
    assert envio.filename == f"alb {CENTINELA}__correo_001-002_of_002.pdf"
    assert envio.content_type == "application/pdf"
    assert _anchos(envio.file_bytes) == [101, _ancho_foto(400)]
    m = envio.meta
    assert (m["page_number"], m["page_hasta"], m["total_pages"], m["segmentacion"]) == (1, 2, 2, "ia_correo")
    assert m["attachment_sha256"] == m["page_sha256"] == _sha(envio.file_bytes)
    assert (m["attachment_filename"], m["attachment_content_type"]) == (envio.filename, "application/pdf")
    assert m["attachment_size_bytes"] == len(envio.file_bytes)
    assert m["union_adjuntos"] == [
        {"att_id": "a1", "sha256": _sha(pdf), "paginas": "1"},
        {"att_id": "a2", "sha256": _sha(foto), "paginas": "1"},
    ]
    assert "correo_adjunto_id" not in m and "copia_de_pagina" not in m
    assert "attachment_content_type_declarado" not in m
    assert buzon.movidos == [("msg-1", ID_PROCESADOS)]


def test_f074_r32_el_nombre_unido_sale_del_primer_candidato_y_el_declarado_va_por_candidato():
    foto, pdf = _foto(400), _pdf(2, base=100)
    adjuntos = [_jpg("a1", "foto", "application/octet-stream"), _pdf_att("a2")]
    _, intake, _ = _ciclo(adjuntos, {"a1": foto, "a2": pdf}, segmentador=_misma([True, False, True]))

    unido, suelto = intake.envios
    assert unido.filename == "foto__correo_001-002_of_003.pdf"
    assert _anchos(unido.file_bytes) == [_ancho_foto(400), 101]
    assert unido.meta["union_adjuntos"] == [
        {"att_id": "a1", "sha256": _sha(foto), "paginas": "1", "content_type_declarado": "application/octet-stream"},
        {"att_id": "a2", "sha256": _sha(pdf), "paginas": "1"},
    ]
    assert "attachment_content_type_declarado" not in unido.meta
    assert suelto.filename == "alb__page_002_of_002.pdf" and suelto.meta["page_number"] == 2


def test_f074_r32_tramos_de_varias_paginas_en_union_adjuntos():
    a, b = _pdf(3, base=100), _pdf(2, base=200)
    _, intake, _ = _ciclo([_pdf_att("a1"), _pdf_att("a2", "b.pdf")], {"a1": a, "a2": b},
                          segmentador=_misma([True, True, False, False, True]))
    assert [_anchos(e.file_bytes) for e in intake.envios] == [[101], [102, 103, 201], [202]]
    assert intake.envios[1].meta["union_adjuntos"] == [
        {"att_id": "a1", "sha256": _sha(a), "paginas": "2-3"},
        {"att_id": "a2", "sha256": _sha(b), "paginas": "1"},
    ]
    assert intake.envios[1].filename == "alb__correo_002-004_of_005.pdf"


def test_f074_r32_un_unido_de_correo_adjunto_lleva_su_id_y_nivel():
    eml = _eml(Fichero(datos=_pdf(1, base=100), nombre="x.pdf"), Fichero(datos=_pdf(1, base=200), nombre="y.pdf"))
    _, intake, _ = _ciclo([_eml_att("c1")], {"c1": eml}, segmentador=_misma([True, False]))
    (envio,) = intake.envios
    assert envio.filename == "x__correo_001-002_of_002.pdf"
    assert (envio.meta["correo_adjunto_id"], envio.meta["correo_adjunto_nivel"]) == ("c1", 1)
    assert [u["att_id"] for u in envio.meta["union_adjuntos"]] == ["c1", "c1"]


def test_f074_r32_copia_de_pagina_va_en_la_numeracion_de_la_unidad():
    l1 = [LineaResumen(cantidad=1, importe=10)]
    l2 = [LineaResumen(cantidad=2, importe=20)]
    l3 = [LineaResumen(cantidad=3, importe=30)]
    adjuntos = [_jpg(f"a{k}", f"f{k}.jpg") for k in range(1, 5)]
    ficheros = {f"a{k}": _foto(200 + k) for k in range(1, 5)}
    seg = _misma([True, False, False, False], lineas={1: l1, 2: l2, 3: l1, 4: l3})
    _, intake, _ = _ciclo(adjuntos, ficheros, segmentador=seg)
    assert [(e.meta["page_number"], e.meta["page_hasta"]) for e in intake.envios] == [(1, 2), (3, 4)]
    assert "copia_de_pagina" not in intake.envios[0].meta
    assert intake.envios[1].meta["copia_de_pagina"] == 1


def test_f074_r32_copia_de_pagina_en_un_tramo_suelto_tambien_es_de_la_unidad():
    l1 = [LineaResumen(cantidad=1, importe=10)]
    adjuntos = [_jpg("a1", "f1.jpg"), _jpg("a2", "f2.jpg")]
    seg = _misma([True, False], lineas={1: l1, 2: l1})
    _, intake, _ = _ciclo(adjuntos, {"a1": _foto(200), "a2": _foto(210)}, segmentador=seg)
    assert [e.meta.get("copia_de_pagina") for e in intake.envios] == [None, 1]


def test_f074_r33_la_misma_unidad_da_el_mismo_documento_unido_dos_veces():
    adjuntos = [_pdf_att("a1"), _jpg("a2")]
    ficheros = {"a1": _pdf(1), "a2": _foto(400)}
    _, uno, _ = _ciclo(adjuntos, ficheros, segmentador=_misma([True, False]))
    _, otro, _ = _ciclo(adjuntos, ficheros, segmentador=_misma([True, False]))
    assert uno.envios[0].meta["page_sha256"] == otro.envios[0].meta["page_sha256"]


@pytest.mark.parametrize(
    "caso, motivo",
    [("error_ia", "por_paginas:error_ia:TimeoutError"), ("invalida", "por_paginas:respuesta_invalida"),
     ("conversion", "union:OSError"), ("tope", "demasiadas_paginas"), ("ilegible", "union:PdfStreamError")],
)
def test_f074_r34_cada_fallo_vuelve_al_bloque_a_con_su_warning(caso, motivo, caplog):
    adjuntos = [_jpg("a1", "f1.jpg"), _jpg("a2", "f2.jpg")]
    ficheros = {"a1": _foto(200), "a2": _foto(210)}
    opciones: dict = {}
    if caso == "error_ia":
        opciones["segmentador"] = SegmentadorDoble(TimeoutError("cuota"))
    elif caso == "invalida":
        opciones["segmentador"] = SegmentadorDoble(_seg([True]))
    elif caso == "conversion":
        opciones["union"] = UnionQueFalla()
    elif caso == "tope":
        opciones["max_paginas"] = 1
    else:
        adjuntos.append(_pdf_att("a3", "roto.pdf"))
        ficheros["a3"] = b"%PDF-1.4\n roto"
    with caplog.at_level(logging.INFO):
        _, intake, seg = _ciclo(adjuntos, ficheros, **opciones)

    candidatos = len(adjuntos)
    assert f"msg=msg-1 unidad=exterior segmentacion_correo=bloque_a motivo={motivo} candidatos={candidatos}" in caplog.text
    assert [r.levelno for r in caplog.records if "segmentacion_correo=bloque_a" in r.getMessage()] == [logging.WARNING]
    llamadas_esperadas = 1 if caso in {"error_ia", "invalida"} else 0
    assert len(seg.llamadas) == llamadas_esperadas
    imagenes = [e for e in intake.envios if e.content_type == "image/jpeg"]
    assert [e.file_bytes for e in imagenes] == [_foto(200), _foto(210)]
    assert all("segmentacion" not in e.meta for e in imagenes)


def test_f074_r34_una_unidad_justo_en_el_tope_si_se_segmenta(caplog):
    """Campaña tras la review: el tope de R34 es «más de», como en el bloque A."""
    with caplog.at_level(logging.INFO):
        _, intake, seg = _ciclo([_jpg("a1"), _jpg("a2")], {"a1": _foto(200), "a2": _foto(210)},
                                segmentador=_misma([True, False]), max_paginas=2)
    assert len(_de_unidad(seg)) == 1
    assert "segmentacion_correo=bloque_a" not in caplog.text
    assert [e.meta["segmentacion"] for e in intake.envios] == ["ia_correo"]


def test_f074_r34_un_fallo_al_preparar_el_unido_es_un_fallo_del_correo(monkeypatch, caplog):
    from infrastructure.document.pdf_page_splitter import PdfPageSplitter

    original = PdfPageSplitter.split_por_rangos

    def rota(self, **kwargs):
        if kwargs.get("plantilla") == "correo":
            raise ValueError("rota a proposito")
        return original(self, **kwargs)

    monkeypatch.setattr(PdfPageSplitter, "split_por_rangos", rota)
    adjuntos = [_jpg("a1"), _jpg("a2"), _jpg("a3")]
    with caplog.at_level(logging.INFO):
        buzon, intake, _ = _ciclo(adjuntos, {"a1": _foto(200), "a2": _foto(210), "a3": _foto(220)},
                                  segmentador=_misma([True, False, True]))
    assert [e.file_bytes for e in intake.envios] == [_foto(220)]
    assert "msg=msg-1 unidad=exterior error preparando el documento 1-2 (ValueError)" in caplog.text
    assert buzon.movidos == [("msg-1", ID_ERRORES)]
    # El documento que no se preparó no cuenta como página aceptada (campaña de T22).
    assert "msg=msg-1 movido a Errores (directos=3 correos_adjuntos=0 paginas_aceptadas=1)" in caplog.text


def test_f074_r38_si_el_intake_rechaza_el_unido_el_correo_va_a_errores():
    buzon, intake, _ = _ciclo([_jpg("a1"), _jpg("a2")], {"a1": _foto(200), "a2": _foto(210)},
                              segmentador=_misma([True, False]), fallar_intake=True)
    assert len(intake.envios) == 1
    assert buzon.movidos == [("msg-1", ID_ERRORES)]


def test_f074_r39_una_linea_por_unidad_con_rangos_candidatos_y_cortes_sin_nombres(caplog):
    adjuntos = [_pdf_att("a1", f"alb {CENTINELA}.pdf"), _pdf_att("a2", f"otro {CENTINELA}.pdf")]
    with caplog.at_level(logging.INFO):
        _ciclo(adjuntos, {"a1": _pdf(1), "a2": _pdf(2, base=200)}, segmentador=_misma([True, False, True]))
    lineas = [r for r in caplog.records if "segmentacion=ia_correo" in r.getMessage()]
    assert len(lineas) == 1 and lineas[0].levelno == logging.INFO
    assert lineas[0].getMessage() == (
        "msg=msg-1 unidad=exterior segmentacion=ia_correo paginas=3 candidatos=2 rangos=1-2[c1+c2],3[c2] cortes=3:ia"
    )


def test_f074_r39_la_unidad_de_un_correo_adjunto_se_nombra_por_su_id(caplog):
    eml = _eml(Fichero(datos=_pdf(1), nombre="x.pdf"), Fichero(datos=_pdf(1, base=200), nombre="y.pdf"))
    with caplog.at_level(logging.INFO):
        _ciclo([_eml_att("c1")], {"c1": eml})
    assert "msg=msg-1 unidad=c1 segmentacion=ia_correo paginas=2 candidatos=2 rangos=1[c1],2[c2] cortes=2:ia" in caplog.text


# --- propiedad (R36): ninguna página se pierde ni se repite ------------------- #
def test_f074_r36_propiedad_cada_pagina_de_cada_candidato_sale_una_sola_vez():
    import random

    rng = random.Random(20261128)
    for _ in range(40):
        adjuntos, ficheros, esperadas = [], {}, []
        for i in range(rng.randint(2, 4)):
            att = f"a{i}"
            if rng.random() < 0.3:
                px = 300 + 10 * i
                adjuntos.append(_jpg(att, f"f{i}.jpg"))
                ficheros[att] = _foto(px)
                esperadas.append(("img", px))
            else:
                n = rng.randint(1, 3)
                adjuntos.append(_pdf_att(att, f"d{i}.pdf"))
                ficheros[att] = _pdf(n, base=1000 * (i + 1))
                esperadas.extend(("pdf", 1000 * (i + 1) + k) for k in range(1, n + 1))
        inicia = [True] + [rng.random() < 0.4 for _ in range(len(esperadas) - 1)]
        por_ancho = {_ancho_foto(px): px for tipo, px in esperadas if tipo == "img"}
        _, intake, seg = _ciclo(adjuntos, ficheros, segmentador=_misma(inicia))

        assert len(seg.llamadas) == 1
        vistas = []
        for e in intake.envios:
            if e.content_type == "image/jpeg":
                vistas.append(("img", Image.open(BytesIO(e.file_bytes)).size[0]))
                continue
            for ancho in _anchos(e.file_bytes):
                vistas.append(("pdf", ancho) if ancho >= 1000 else ("img", por_ancho[ancho]))
        assert vistas == esperadas
