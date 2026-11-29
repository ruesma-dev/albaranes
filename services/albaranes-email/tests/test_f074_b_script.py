# tests/test_f074_b_script.py
"""F-074 T21 · ``probar_segmentacion --correo``: los ficheros son UN correo (R40).

El segmentador y el intake son dobles: ni Gemini, ni colas, ni blobs, ni
BBDD. PDF e imágenes sintéticos, escritos en ``tmp_path``.
"""
from __future__ import annotations

import io
from io import BytesIO

from dobles_sv1 import IntakeDoble
from domain.models.segmentacion import PaginaSegmentada, SegmentacionPdf
from domain.ports.segmentador_paginas import SegmentadorPaginas
from PIL import Image
from pypdf import PdfReader, PdfWriter

from scripts import probar_segmentacion as script

CENTINELA = "CENTINELA-F074B"
AZURITE = (
    "DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=inventada;"
    "BlobEndpoint=http://127.0.0.1:10000/devstoreaccount1;QueueEndpoint=http://127.0.0.1:10001/devstoreaccount1;"
)
ENTORNO_LOCAL = {"COLAS_CONNECTION_STRING": AZURITE, "PG_HOST": "localhost"}


def _pdf(paginas: int, base: int = 100) -> bytes:
    escritor = PdfWriter()
    for k in range(1, paginas + 1):
        escritor.add_blank_page(width=base + k, height=200)
    salida = BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def _foto(ancho: int = 300, formato: str = "JPEG") -> bytes:
    salida = BytesIO()
    Image.new("RGB", (ancho, 100), (90, 90, 200)).save(salida, formato)
    return salida.getvalue()


def _seg(*inicia: bool, num: str | None = f"7{CENTINELA}") -> SegmentacionPdf:
    return SegmentacionPdf(paginas=[
        PaginaSegmentada(pagina=k, inicia_albaran=v, confianza_pct=95, numero_albaran=num, indicio=CENTINELA)
        for k, v in enumerate(inicia, start=1)
    ])


class SegmentadorDoble(SegmentadorPaginas):
    def __init__(self, respuesta) -> None:
        self._respuesta = respuesta
        self.llamadas: list[tuple[bytes, int, tuple | None]] = []

    def segmentar(self, *, pdf_bytes, total_paginas, ficheros=None):
        self.llamadas.append((pdf_bytes, total_paginas, ficheros))
        if isinstance(self._respuesta, BaseException):
            raise self._respuesta
        return self._respuesta(total_paginas) if callable(self._respuesta) else self._respuesta


class _Constructor:
    def __init__(self) -> None:
        self.intake = IntakeDoble()
        self.llamadas = 0

    def __call__(self):
        self.llamadas += 1
        return self.intake


def _ejecutar(tmp_path, argv_extra, ficheros: dict[str, bytes], segmentador, **kwargs):
    rutas = []
    for nombre, datos in ficheros.items():
        ruta = tmp_path / nombre
        ruta.write_bytes(datos)
        rutas.append(str(ruta))
    salida = io.StringIO()
    codigo = script.main([*argv_extra, *rutas], segmentador=segmentador, salida=salida, **kwargs)
    return codigo, salida.getvalue()


# --- sin colas ----------------------------------------------------------- #
def test_f074_r40_correo_una_sola_llamada_con_las_paginas_de_todos_los_ficheros(tmp_path):
    doble = SegmentadorDoble(_seg(True, False, False, True))
    codigo, texto = _ejecutar(
        tmp_path, ["--correo"], {"a.pdf": _pdf(2), "b.jpg": _foto(300), "c.png": _foto(310, "PNG")}, doble, entorno={}
    )
    assert codigo == 0
    assert len(doble.llamadas) == 1
    pdf_unidad, total, ficheros = doble.llamadas[0]
    assert total == 4 and len(PdfReader(BytesIO(pdf_unidad)).pages) == 4
    assert [(f.desde, f.hasta, f.tipo) for f in ficheros] == [(1, 2, "pdf"), (3, 3, "imagen"), (4, 4, "imagen")]
    assert "== correo: 3 ficheros, 4 paginas" in texto
    assert "  fichero 1: a.pdf (pdf, paginas 1-2)" in texto
    assert "  fichero 3: c.png (imagen, pagina 4)" in texto
    assert "segmentacion=ia rangos=1-3[c1+c2],4[c3] cortes=4:ia copias=-" in texto
    resumen = texto.split("== resumen")[1]
    assert "pdfs=3 multipagina=1 paginas=4 documentos=2" in resumen
    assert "origen: ia=1" in resumen
    assert CENTINELA not in texto


def test_f074_r40_correo_con_error_de_la_ia_dice_que_iria_por_el_bloque_a(tmp_path):
    doble = SegmentadorDoble(TimeoutError(CENTINELA))
    codigo, texto = _ejecutar(tmp_path, ["--correo"], {"a.jpg": _foto(), "b.jpg": _foto(310)}, doble, entorno={})
    assert codigo == 0
    assert "sin respuesta de la IA" in texto
    assert "segmentacion=por_paginas:error_ia:TimeoutError" in texto
    assert "cada fichero iria por el bloque A" in texto
    assert CENTINELA not in texto


def test_f074_r40_correo_que_no_se_puede_unir_no_llama_a_la_ia(tmp_path):
    doble = SegmentadorDoble(_seg(True, True))
    codigo, texto = _ejecutar(tmp_path, ["--correo"], {"a.jpg": b"\xff\xd8\xff\xe0 roto", "b.jpg": _foto()}, doble,
                              entorno={})
    assert codigo == 0 and doble.llamadas == []
    assert "== correo: la unidad no se puede construir (" in texto
    assert "cada fichero iria por el bloque A" in texto


def test_f074_r40_correo_con_menos_de_dos_candidatos_no_es_una_unidad(tmp_path):
    doble = SegmentadorDoble(_seg(True))
    codigo, texto = _ejecutar(tmp_path, ["--correo"], {"a.jpg": _foto(), "nota.txt": b"texto"}, doble, entorno={})
    assert codigo == 0 and doble.llamadas == []
    assert "nota.txt: no es PDF, JPEG ni PNG: saldria solo" in texto
    assert "== correo: 1 fichero(s) candidato(s): no hay unidad" in texto


def test_f074_r40_correo_por_encima_del_tope_no_llama(tmp_path):
    doble = SegmentadorDoble(_seg(True, True, True))
    _, texto = _ejecutar(tmp_path, ["--correo"], {"a.pdf": _pdf(2), "b.jpg": _foto()}, doble,
                         entorno={"SEGMENTACION_MAX_PAGINAS": "2"})
    assert doble.llamadas == []
    assert "segmentacion=por_paginas:demasiadas_paginas" in texto


# --- con --encolar --------------------------------------------------------- #
def test_f074_r40_encolar_correo_es_un_mensaje_con_varios_adjuntos(tmp_path):
    constructor = _Constructor()
    doble = SegmentadorDoble(_seg(True, False, True))
    codigo, texto = _ejecutar(tmp_path, ["--encolar", "--correo"], {"a.pdf": _pdf(1), "b.jpg": _foto(300), "c.pdf": _pdf(1, 300)},
                              doble, entorno=ENTORNO_LOCAL, construir_intake=constructor)
    assert codigo == 0
    assert constructor.llamadas == 1 and len(doble.llamadas) == 1
    envios = constructor.intake.envios
    assert len({e.meta["email_message_id"] for e in envios}) == 1
    assert [e.filename for e in envios] == ["a__correo_001-002_of_003.pdf", "c.pdf"]
    assert [u["att_id"] for u in envios[0].meta["union_adjuntos"]] == ["fichero-1", "fichero-2"]
    assert "segmentacion=ia rangos=1-2[c1+c2],3[c3] cortes=3:ia" in texto
    assert "encolados=2 aceptados=2" in texto


def test_f074_r40_encolar_correo_respeta_la_guarda(tmp_path):
    constructor = _Constructor()
    doble = SegmentadorDoble(_seg(True, True))
    codigo, _ = _ejecutar(tmp_path, ["--encolar", "--correo"], {"a.jpg": _foto(), "b.jpg": _foto(310)}, doble,
                          entorno={"PG_HOST": "localhost"}, construir_intake=constructor)
    assert codigo == script.CODIGO_NO_LOCAL
    assert constructor.llamadas == 0 and doble.llamadas == []


def test_f074_r40_encolar_correo_que_vuelve_al_bloque_a_lo_dice(tmp_path):
    constructor = _Constructor()
    doble = SegmentadorDoble(_seg(True))       # respuesta inválida para 2 páginas
    _, texto = _ejecutar(tmp_path, ["--encolar", "--correo"], {"a.jpg": _foto(), "b.jpg": _foto(310)}, doble,
                         entorno=ENTORNO_LOCAL, construir_intake=constructor)
    assert "segmentacion=por_paginas:respuesta_invalida" in texto
    assert "cada fichero iria por el bloque A" in texto
    assert "encolados=2 aceptados=2" in texto


def test_f074_r40_buzon_de_un_correo_con_varios_ficheros(tmp_path):
    rutas = []
    for nombre, datos in {"a.pdf": _pdf(1), "b.jpg": _foto(), "c.png": _foto(310, "PNG")}.items():
        ruta = tmp_path / nombre
        ruta.write_bytes(datos)
        rutas.append(ruta)
    buzon = script.BuzonDeFicheros(rutas, un_correo=True)
    (msg,) = buzon.list_unread_with_attachments(mailbox="m", folder="f", top=10)
    adjuntos = buzon.list_attachments(mailbox="m", message_id=msg.id)
    assert [(a.id, a.name, a.content_type) for a in adjuntos] == [
        ("fichero-1", "a.pdf", "application/pdf"), ("fichero-2", "b.jpg", "image/jpeg"), ("fichero-3", "c.png", "image/png"),
    ]
    assert buzon.download_attachment_value(mailbox="m", message_id=msg.id, attachment_id="fichero-3") == rutas[2].read_bytes()
    otro = script.BuzonDeFicheros(rutas, un_correo=True).list_unread_with_attachments(mailbox="m", folder="f", top=1)
    assert otro[0].id == msg.id
    import hashlib

    huella = "".join(hashlib.sha256(r.read_bytes()).hexdigest() for r in rutas)
    assert msg.id == "probar-" + hashlib.sha256(huella.encode()).hexdigest()[:16]
    assert script.BuzonDeFicheros(rutas[::-1], un_correo=True).list_unread_with_attachments(
        mailbox="m", folder="f", top=1)[0].id != msg.id


def test_f074_r40_encolar_correo_que_el_pipeline_no_segmenta_lo_dice(tmp_path):
    """Por encima del tope el pipeline no llama a la IA: el script no inventa una decisión."""
    constructor = _Constructor()
    doble = SegmentadorDoble(_seg(True, True, True))
    _, texto = _ejecutar(tmp_path, ["--encolar", "--correo"], {"a.pdf": _pdf(2), "b.jpg": _foto()}, doble,
                         entorno={**ENTORNO_LOCAL, "SEGMENTACION_MAX_PAGINAS": "2"}, construir_intake=constructor)
    assert [ficheros for _, _, ficheros in doble.llamadas] == [None]   # solo el PDF de 2 páginas, por el A
    assert "sin segmentacion de la unidad: cada fichero iria por el bloque A" in texto
    assert "encolados=3 aceptados=3" in texto
