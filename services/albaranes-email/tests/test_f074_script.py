# tests/test_f074_script.py
"""F-074 T7 · ``scripts/probar_segmentacion.py`` (R25, R26).

El segmentador y el intake son dobles: ni Gemini, ni colas, ni blobs, ni
BBDD. Los PDF se generan en memoria y se escriben en ``tmp_path``.
"""
from __future__ import annotations

import io
from io import BytesIO
from pathlib import Path

import pytest
from dobles_sv1 import IntakeDoble
from domain.models.segmentacion import LineaResumen, PaginaSegmentada, SegmentacionPdf
from domain.ports.segmentador_paginas import SegmentadorPaginas
from pypdf import PdfWriter

from scripts import probar_segmentacion as script

CENTINELA = "CENTINELA-F074"
AZURITE = (
    "DefaultEndpointsProtocol=http;AccountName=devstoreaccount1;AccountKey=inventada;"
    "BlobEndpoint=http://127.0.0.1:10000/devstoreaccount1;QueueEndpoint=http://127.0.0.1:10001/devstoreaccount1;"
)
ENTORNO_LOCAL = {"COLAS_CONNECTION_STRING": AZURITE, "PG_HOST": "localhost"}


def _pdf(paginas: int) -> bytes:
    escritor = PdfWriter()
    for _ in range(paginas):
        escritor.add_blank_page(width=200, height=200)
    salida = BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def _pagina(k, inicia, *, num="N-1", conf=95, lineas=None, cif=None, obra=None) -> PaginaSegmentada:
    return PaginaSegmentada(
        pagina=k, inicia_albaran=inicia, confianza_pct=conf, numero_albaran=num,
        indicio=f"indicio {CENTINELA}", lineas=lineas or [], proveedor_cif=cif, obra_codigo=obra,
    )


class SegmentadorFijo(SegmentadorPaginas):
    """Responde por número de páginas; una excepción se lanza."""

    def __init__(self, respuestas: dict[int, SegmentacionPdf | BaseException]) -> None:
        self._respuestas = respuestas
        self.llamadas = 0

    def segmentar(self, *, pdf_bytes, total_paginas, ficheros=None):
        self.llamadas += 1
        respuesta = self._respuestas[total_paginas]
        if isinstance(respuesta, BaseException):
            raise respuesta
        return respuesta


LINEAS = [LineaResumen(cantidad=1.5, importe=12.34)]
# 4 páginas: 1 abre; 2 continúa; 3 copia de la 1; 4 continuación sin número.
RESPUESTA_4 = SegmentacionPdf(paginas=[
    _pagina(1, True, num=f"77{CENTINELA}", lineas=LINEAS, cif="B-INVENTADO"),
    _pagina(2, False, num=f"77{CENTINELA}", obra="O-1"),
    _pagina(3, False, num=f"77{CENTINELA}", lineas=LINEAS),
    _pagina(4, False, num=None),
])
# 3 páginas: todo un albarán salvo confianza baja en la 3.
RESPUESTA_3 = SegmentacionPdf(paginas=[_pagina(1, True), _pagina(2, False), _pagina(3, False, conf=10)])


def _ejecutar(tmp_path, argv_extra, ficheros: dict[str, bytes], segmentador, **kwargs):
    rutas = []
    for nombre, datos in ficheros.items():
        ruta = tmp_path / nombre
        ruta.write_bytes(datos)
        rutas.append(str(ruta))
    salida = io.StringIO()
    codigo = script.main([*argv_extra, *rutas], segmentador=segmentador, salida=salida, **kwargs)
    return codigo, salida.getvalue()


# --- R25 · sin colas: respuesta, rangos, cortes y resumen ---------------- #
def test_f074_r25_escribe_respuesta_rangos_cortes_y_resumen(tmp_path):
    doble = SegmentadorFijo({4: RESPUESTA_4, 3: RESPUESTA_3})
    codigo, texto = _ejecutar(
        tmp_path, [], {"a.pdf": _pdf(4), "b.pdf": _pdf(3), "c.pdf": _pdf(1)}, doble, entorno={}
    )
    assert codigo == 0
    assert doble.llamadas == 2
    assert "pagina 1: inicia=si confianza=95 numero=si lineas=1 proveedor=si obra=no" in texto
    assert "pagina 2: inicia=no confianza=95 numero=si lineas=0 proveedor=no obra=si" in texto
    assert "segmentacion=ia rangos=1-2,3,4 cortes=3:copia,4:sin_numero copias=3<1" in texto
    assert "segmentacion=ia rangos=1-2,3 cortes=3:confianza copias=-" in texto
    assert "1 pagina(s): no se segmenta" in texto
    resumen = texto.split("== resumen")[1]
    assert "pdfs=3 multipagina=2 paginas=8 documentos=6" in resumen
    assert "continuaciones_sin_numero=1" in resumen
    assert "cortes: confianza=1 copia=1 sin_numero=1" in resumen
    assert "copias=1" in resumen
    assert "origen: ia=2" in resumen


def test_f074_r25_nunca_escribe_indicios_ni_valores_leidos(tmp_path):
    _, texto = _ejecutar(tmp_path, [], {"a.pdf": _pdf(4)}, SegmentadorFijo({4: RESPUESTA_4}), entorno={})
    assert CENTINELA not in texto
    assert "B-INVENTADO" not in texto and "12.34" not in texto and "O-1" not in texto


def test_f074_r25_error_de_la_ia_sale_por_paginas(tmp_path):
    codigo, texto = _ejecutar(tmp_path, [], {"a.pdf": _pdf(2)}, SegmentadorFijo({2: TimeoutError(CENTINELA)}), entorno={})
    assert codigo == 0
    assert "sin respuesta de la IA" in texto
    assert "segmentacion=por_paginas:error_ia:TimeoutError rangos=1,2 cortes=- copias=-" in texto
    assert "origen: por_paginas:error_ia:TimeoutError=1" in texto
    assert CENTINELA not in texto


def test_f074_r25_un_fichero_que_no_es_pdf_se_salta(tmp_path):
    doble = SegmentadorFijo({2: RESPUESTA_3.model_copy(update={"paginas": RESPUESTA_3.paginas[:2]})})
    codigo, texto = _ejecutar(tmp_path, [], {"roto.pdf": b"no soy un pdf", "a.pdf": _pdf(2)}, doble, entorno={})
    assert codigo == 0
    assert "roto.pdf: no se puede leer como PDF" in texto
    assert "pdfs=2 multipagina=1 paginas=2 documentos=1" in texto


def test_f074_r25_sin_ficheros_es_error_de_uso():
    with pytest.raises(SystemExit) as exc:
        script.main([], segmentador=SegmentadorFijo({}), salida=io.StringIO(), entorno={})
    assert exc.value.code != 0


def test_f074_r25_sin_clave_y_sin_segmentador_no_arranca(tmp_path):
    ruta = tmp_path / "a.pdf"
    ruta.write_bytes(_pdf(2))
    salida = io.StringIO()
    assert script.main([str(ruta)], salida=salida, entorno={}) == 2
    assert "GEMINI_API_KEY" in salida.getvalue()


def test_f074_r25_umbrales_desde_el_entorno(tmp_path):
    entorno = {"SEGMENTACION_CONFIANZA_MIN": "5", "SEGMENTACION_MAX_PAGINAS": "3"}
    _, texto = _ejecutar(tmp_path, [], {"b.pdf": _pdf(3)}, SegmentadorFijo({3: RESPUESTA_3}), entorno=entorno)
    assert "segmentacion=ia rangos=1-3 cortes=- copias=-" in texto
    entorno = {"SEGMENTACION_MAX_PAGINAS": "2", "SEGMENTACION_MAX_PAGINAS_GRUPO": "1"}
    _, texto = _ejecutar(tmp_path, [], {"b.pdf": _pdf(3)}, SegmentadorFijo({3: RESPUESTA_3}), entorno=entorno)
    assert "segmentacion=por_paginas:demasiadas_paginas" in texto


# --- R26 · --encolar con la guarda de Azurite y PG local ----------------- #
class _Constructor:
    def __init__(self) -> None:
        self.intake = IntakeDoble()
        self.llamadas = 0

    def __call__(self):
        self.llamadas += 1
        return self.intake


@pytest.mark.parametrize(
    "entorno",
    [
        {**ENTORNO_LOCAL, "COLAS_ACCOUNT_URL": "https://cuenta.queue.core.windows.net"},
        {**ENTORNO_LOCAL, "BLOBS_ACCOUNT_URL": "https://cuenta.blob.core.windows.net"},
        {**ENTORNO_LOCAL, "COLAS_CONNECTION_STRING": "DefaultEndpointsProtocol=https;AccountName=real;AccountKey=x;EndpointSuffix=core.windows.net"},
        {**ENTORNO_LOCAL, "COLAS_CONNECTION_STRING": AZURITE.replace("127.0.0.1", "10.0.0.5")},
        {**ENTORNO_LOCAL, "BLOBS_CONNECTION_STRING": "AccountName=real;BlobEndpoint=https://real.blob.core.windows.net"},
        {**ENTORNO_LOCAL, "PG_HOST": "servidor.postgres.database.azure.com"},
        {"PG_HOST": "localhost"},
    ],
)
def test_f074_r26_la_guarda_rechaza_lo_que_no_es_local_sin_enviar_nada(tmp_path, entorno):
    constructor = _Constructor()
    doble = SegmentadorFijo({2: RESPUESTA_3})
    codigo, texto = _ejecutar(tmp_path, ["--encolar"], {"a.pdf": _pdf(2)}, doble, entorno=entorno,
                              construir_intake=constructor)
    assert codigo != 0
    assert constructor.llamadas == 0 and doble.llamadas == 0
    assert "no se envia nada" in texto


@pytest.mark.parametrize(
    "entorno",
    [ENTORNO_LOCAL, {"COLAS_CONNECTION_STRING": "UseDevelopmentStorage=true"},
     {"COLAS_CONNECTION_STRING": AZURITE.replace("127.0.0.1", "localhost"), "PG_HOST": "127.0.0.1"}],
)
def test_f074_r26_con_azurite_y_pg_local_encola_un_documento_por_grupo(tmp_path, entorno):
    constructor = _Constructor()
    doble = SegmentadorFijo({4: RESPUESTA_4, 3: RESPUESTA_3})
    codigo, texto = _ejecutar(tmp_path, ["--encolar"], {"a.pdf": _pdf(4), "b.pdf": _pdf(3)}, doble,
                              entorno=entorno, construir_intake=constructor)
    assert codigo == 0
    assert constructor.llamadas == 1 and doble.llamadas == 2
    envios = constructor.intake.envios
    assert [(e.meta["page_number"], e.meta["page_hasta"]) for e in envios] == [(1, 2), (3, 3), (4, 4), (1, 2), (3, 3)]
    assert envios[1].meta["copia_de_pagina"] == 1
    assert len({e.meta["email_message_id"] for e in envios}) == 2
    assert "segmentacion=ia rangos=1-2,3,4" in texto
    assert "encolados=5 aceptados=5" in texto


def test_f074_r26_el_mismo_fichero_da_el_mismo_mensaje(tmp_path):
    datos = _pdf(2)
    ids = []
    for _ in range(2):
        constructor = _Constructor()
        _ejecutar(tmp_path, ["--encolar"], {"a.pdf": datos}, SegmentadorFijo({2: RESPUESTA_3.model_copy(update={"paginas": RESPUESTA_3.paginas[:2]})}),
                  entorno=ENTORNO_LOCAL, construir_intake=constructor)
        ids.append(constructor.intake.envios[0].meta["email_message_id"])
    assert ids[0] == ids[1] and ids[0].startswith("probar-")


def test_f074_r26_buzon_de_ficheros_entrega_cada_fichero_como_un_correo(tmp_path):
    ruta = tmp_path / "x.pdf"
    ruta.write_bytes(_pdf(1))
    buzon = script.BuzonDeFicheros([ruta])
    mensajes = buzon.list_unread_with_attachments(mailbox="m", folder="f", top=10)
    assert len(mensajes) == 1
    adjuntos = buzon.list_attachments(mailbox="m", message_id=mensajes[0].id)
    assert [(a.name, a.content_type, a.is_inline) for a in adjuntos] == [("x.pdf", "application/pdf", False)]
    assert buzon.download_attachment_value(mailbox="m", message_id=mensajes[0].id, attachment_id=adjuntos[0].id) == ruta.read_bytes()
    assert buzon.list_unread_with_attachments(mailbox="m", folder="f", top=10) == []
    buzon.move_message(mailbox="m", message_id=mensajes[0].id, destination_folder_id="carpeta-procesados")
    assert buzon.movidos == [(mensajes[0].id, "carpeta-procesados")]
    assert buzon.get_contenido(mailbox="m", message_id=mensajes[0].id).asunto
    assert buzon.ensure_folder("m", "Procesados") == "carpeta-Procesados"
    buzon.assert_folder_accessible("m", "inbox")


# --- cierre de supervivientes de la campaña de T11 ------------------------ #
def test_f074_r26_la_guarda_sale_con_el_codigo_3(tmp_path):
    codigo, _ = _ejecutar(tmp_path, ["--encolar"], {"a.pdf": _pdf(2)}, SegmentadorFijo({}), entorno={},
                          construir_intake=_Constructor())
    assert codigo == script.CODIGO_NO_LOCAL == 3


def test_f074_r26_el_id_del_mensaje_es_el_sha_abreviado_del_fichero(tmp_path):
    ruta = tmp_path / "x.pdf"
    ruta.write_bytes(_pdf(1))
    import hashlib

    mensajes = script.BuzonDeFicheros([ruta]).list_unread_with_attachments(mailbox="m", folder="f", top=1)
    assert mensajes[0].id == "probar-" + hashlib.sha256(ruta.read_bytes()).hexdigest()[:16]


def test_f074_r26_el_tope_por_adjunto_es_el_de_sv1():
    from config.settings import Settings

    assert script._MAX_ADJUNTO == Settings.model_fields["max_attachment_mb"].default * 1024 * 1024 == 25 * 1024 * 1024


def test_f074_r25_la_ayuda_dice_que_hace_el_script(capsys):
    with pytest.raises(SystemExit):
        script.main(["--help"], segmentador=SegmentadorFijo({}), entorno={})
    assert "prueba local de la segmentación de PDF multipágina" in capsys.readouterr().out


def test_f074_r25_sin_entorno_carga_el_env_de_sv1_y_lee_os_environ(tmp_path, monkeypatch):
    cargados = []
    monkeypatch.setattr(script, "load_dotenv", lambda ruta, override: cargados.append((ruta, override)))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    ruta = tmp_path / "a.pdf"
    ruta.write_bytes(_pdf(2))
    salida = io.StringIO()
    assert script.main([str(ruta)], salida=salida) == script.CODIGO_SIN_CLAVE
    assert cargados == [(Path(script.__file__).resolve().parents[1] / ".env", False)]
    assert script._RAIZ_SV1 == Path(__file__).resolve().parents[1]


def test_f074_r25_con_entorno_vacio_no_lee_os_environ(tmp_path, monkeypatch):
    monkeypatch.setattr(script, "load_dotenv", lambda *a, **k: pytest.fail("no debe cargar el .env"))
    monkeypatch.setenv("GEMINI_API_KEY", "clave-inventada-CENTINELA-F074")
    ruta = tmp_path / "a.pdf"
    ruta.write_bytes(_pdf(2))
    assert script.main([str(ruta)], salida=io.StringIO(), entorno={}) == script.CODIGO_SIN_CLAVE


class _ClienteGeminiEspia:
    def __init__(self, clave, *, retry_policy=None, call_logger=None) -> None:
        self.clave, self.retry_policy = clave, retry_policy


def test_f074_r25_el_segmentador_real_usa_la_clave_el_modelo_y_el_prompt_por_defecto(monkeypatch):
    monkeypatch.setattr(script, "GeminiGenAiVisionClient", _ClienteGeminiEspia)
    assert script._segmentador_real({}) is None
    segmentador = script._segmentador_real({"GEMINI_API_KEY": " clave-inventada "})
    assert segmentador._cliente.clave == "clave-inventada"
    assert segmentador._cliente.retry_policy.max_retries == 1
    assert segmentador._modelo == "gemini-4-argon"
    assert "{total_paginas}" in segmentador._prompt.texto_usuario


def test_f074_r25_el_segmentador_real_acepta_modelo_y_prompt_del_entorno(monkeypatch, tmp_path):
    monkeypatch.setattr(script, "GeminiGenAiVisionClient", _ClienteGeminiEspia)
    prompt = tmp_path / "p.yaml"
    prompt.write_text(
        "instrucciones: 'OTRAS'\ntexto_usuario: 'n={total_paginas}'\ntexto_usuario_correo: 'f={ficheros}'\n",
        encoding="utf-8",
    )
    segmentador = script._segmentador_real(
        {"GEMINI_API_KEY": "k", "SEGMENTACION_MODELO": "gemini-3.7-flash", "SEGMENTACION_PROMPT_PATH": str(prompt)}
    )
    assert (segmentador._modelo, segmentador._prompt.instrucciones) == ("gemini-3.7-flash", "OTRAS")


def test_f074_r26_el_intake_local_es_el_de_main(monkeypatch):
    from types import SimpleNamespace

    llamadas: dict = {}
    monkeypatch.setattr(script, "Settings", lambda: SimpleNamespace(database_url="postgresql://localhost/x"))
    monkeypatch.setattr(script, "create_engine", lambda url, **kw: llamadas.setdefault("engine", (url, kw)) and "motor")
    monkeypatch.setattr(script, "crear_tablas", lambda motor: llamadas.setdefault("tablas", motor))
    monkeypatch.setattr(script, "SessionFactoryDesdeEngine", lambda motor: ("sesiones", motor))
    monkeypatch.setattr(script, "RepositorioWorkflows", lambda sesiones: ("repo", sesiones))
    monkeypatch.setattr(script, "construir_almacen_desde_entorno", lambda: "almacen")
    monkeypatch.setattr(script, "construir_publicador", lambda **kw: llamadas.setdefault("publicador", kw) and "pub")
    monkeypatch.setattr(script, "IntakeColaClient", lambda **kw: kw)
    intake = script._intake_local()
    assert llamadas["engine"] == ("postgresql://localhost/x", {"future": True, "pool_pre_ping": True})
    assert llamadas["publicador"] == {"emitido_por": "probar-segmentacion-local"}
    assert llamadas["tablas"] == "motor"
    assert intake == {"repositorio": ("repo", ("sesiones", "motor")), "almacen": "almacen", "publicador": "pub"}
