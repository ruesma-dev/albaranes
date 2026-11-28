# tests/test_f074_segmentador_llm.py
"""F-074 T5 · ``SegmentadorLlm`` y el prompt de segmentación (R18, R19, R20).

El cliente de IA es un ``LlmVisionClient`` doble: ni red ni Gemini. Se
comprueba UNA llamada con el PDF entero, nombre fijo, ``response_model``
estricto y el modelo que llega de configuración; y que el YAML versionado
dice lo que pide R18.
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest
from domain.models.segmentacion import FicheroUnidad, PaginaSegmentada, SegmentacionPdf
from domain.ports.segmentador_paginas import SegmentadorPaginas
from infrastructure.ia.segmentador_llm import (
    NOMBRE_ADJUNTO,
    PromptSegmentacion,
    SegmentadorLlm,
    cargar_prompt,
    texto_ficheros,
)
from ruesma_comun.llm.llm_client import LlmVisionClient

RAIZ_SV1 = Path(__file__).resolve().parents[1]
RUTA_PROMPT = RAIZ_SV1 / "config" / "prompt_segmentacion.yaml"
PDF = b"%PDF-1.7 sintetico CENTINELA-F074"


class ClienteDoble(LlmVisionClient):
    def __init__(self, respuesta=None, error: BaseException | None = None) -> None:
        self._respuesta = respuesta
        self._error = error
        self.llamadas: list[dict] = []

    def extract_document(self, **kwargs):
        self.llamadas.append(kwargs)
        if self._error is not None:
            raise self._error
        return self._respuesta


def _respuesta(n: int = 2) -> SegmentacionPdf:
    return SegmentacionPdf(
        paginas=[PaginaSegmentada(pagina=k, inicia_albaran=k == 1, confianza_pct=90) for k in range(1, n + 1)]
    )


PROMPT = PromptSegmentacion(
    instrucciones="INSTRUCCIONES",
    texto_usuario="El PDF tiene {total_paginas} paginas.",
    texto_usuario_correo="Correo de {total_paginas} paginas: {ficheros}.",
)
_CORREO = "\ntexto_usuario_correo: 'de {ficheros}'\n"


# --- la llamada (R2, R20) ------------------------------------------------- #
def test_f074_r20_una_llamada_con_el_pdf_entero_y_el_modelo_de_settings():
    respuesta = _respuesta(3)
    cliente = ClienteDoble(respuesta)
    segmentador = SegmentadorLlm(cliente=cliente, modelo="modelo-de-settings", prompt=PROMPT)
    assert isinstance(segmentador, SegmentadorPaginas)

    assert segmentador.segmentar(pdf_bytes=PDF, total_paginas=3) is respuesta
    assert len(cliente.llamadas) == 1
    llamada = cliente.llamadas[0]
    assert llamada["model"] == "modelo-de-settings"
    assert llamada["instructions"] == "INSTRUCCIONES"
    assert llamada["user_text"] == "El PDF tiene 3 paginas."
    assert llamada["response_model"] is SegmentacionPdf
    adjunto = llamada["attachment"]
    assert (adjunto.kind, adjunto.filename, adjunto.mime_type, adjunto.data) == (
        "pdf", "segmentacion.pdf", "application/pdf", PDF
    )
    assert NOMBRE_ADJUNTO == "segmentacion.pdf"
    assert "attachments" not in llamada


def test_f074_r9_el_segmentador_no_captura_las_excepciones():
    segmentador = SegmentadorLlm(cliente=ClienteDoble(error=TimeoutError("x")), modelo="m", prompt=PROMPT)
    with pytest.raises(TimeoutError):
        segmentador.segmentar(pdf_bytes=PDF, total_paginas=2)


def test_f074_r19_una_respuesta_de_otro_tipo_es_un_error():
    segmentador = SegmentadorLlm(cliente=ClienteDoble({"paginas": []}), modelo="m", prompt=PROMPT)
    with pytest.raises(TypeError):
        segmentador.segmentar(pdf_bytes=PDF, total_paginas=2)


def test_f074_r29_con_ficheros_usa_el_texto_del_correo_y_dice_que_paginas_son_de_cada_fichero():
    respuesta = _respuesta(4)
    cliente = ClienteDoble(respuesta)
    segmentador = SegmentadorLlm(cliente=cliente, modelo="m", prompt=PROMPT)
    ficheros = (FicheroUnidad(1, 2, "pdf"), FicheroUnidad(3, 3, "imagen"), FicheroUnidad(4, 4, "pdf"))
    assert segmentador.segmentar(pdf_bytes=PDF, total_paginas=4, ficheros=ficheros) is respuesta
    llamada = cliente.llamadas[0]
    assert llamada["user_text"] == (
        "Correo de 4 paginas: paginas 1-2: fichero 1 (PDF); pagina 3: fichero 2 (imagen); pagina 4: fichero 3 (PDF)."
    )
    assert llamada["instructions"] == "INSTRUCCIONES"
    assert (llamada["attachment"].filename, llamada["attachment"].data) == ("segmentacion.pdf", PDF)
    assert llamada["response_model"] is SegmentacionPdf


def test_f074_r29_texto_ficheros_no_lleva_nombres():
    assert texto_ficheros((FicheroUnidad(1, 1, "imagen"),)) == "pagina 1: fichero 1 (imagen)"
    assert texto_ficheros((FicheroUnidad(1, 3, "pdf"), FicheroUnidad(4, 5, "imagen"))) == (
        "paginas 1-3: fichero 1 (PDF); paginas 4-5: fichero 2 (imagen)"
    )


def test_f074_r29_sin_ficheros_el_texto_del_correo_no_se_usa():
    cliente = ClienteDoble(_respuesta(2))
    SegmentadorLlm(cliente=cliente, modelo="m", prompt=PROMPT).segmentar(pdf_bytes=PDF, total_paginas=2, ficheros=None)
    assert cliente.llamadas[0]["user_text"] == "El PDF tiene 2 paginas."


def test_f074_r29_el_prompt_versionado_trae_el_texto_del_correo_con_la_regla_de_ficheros():
    prompt = cargar_prompt(RUTA_PROMPT)
    texto = prompt.texto_usuario_correo.lower()
    assert "{ficheros}" in texto and "{total_paginas}" in texto
    for frase in ("ficheros distintos", "mismo número", "mismo proveedor", "misma obra"):
        assert frase in texto, frase


# --- cargar_prompt -------------------------------------------------------- #
def test_f074_r18_el_prompt_versionado_carga():
    prompt = cargar_prompt(RUTA_PROMPT)
    assert prompt.instrucciones.strip() and "{total_paginas}" in prompt.texto_usuario
    assert "7" in prompt.texto_usuario.format(total_paginas=7)


@pytest.mark.parametrize(
    "contenido",
    [
        "texto_usuario: 'tiene {total_paginas}'" + _CORREO,
        "instrucciones: 'x'" + _CORREO,
        "instrucciones: ''\ntexto_usuario: 'tiene {total_paginas}'" + _CORREO,
        "instrucciones: 'x'\ntexto_usuario: 'sin marcador'" + _CORREO,
        "instrucciones: 3\ntexto_usuario: 'tiene {total_paginas}'" + _CORREO,
        "instrucciones: 'x'\ntexto_usuario: 'tiene {total_paginas}'\n",
        "instrucciones: 'x'\ntexto_usuario: 'tiene {total_paginas}'\ntexto_usuario_correo: 'sin marcador'\n",
        "instrucciones: 'x'\ntexto_usuario: 'tiene {total_paginas}'\ntexto_usuario_correo: ''\n",
        "- una lista\n",
    ],
)
def test_f074_r18_un_prompt_incompleto_falla_al_cargar(tmp_path, contenido):
    ruta = tmp_path / "prompt.yaml"
    ruta.write_text(contenido, encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_prompt(ruta)


def test_f074_r18_cargar_prompt_admite_un_prompt_minimo(tmp_path):
    ruta = tmp_path / "prompt.yaml"
    ruta.write_text("instrucciones: 'x'\ntexto_usuario: 'tiene {total_paginas}'\notra: 1" + _CORREO, encoding="utf-8")
    assert cargar_prompt(ruta) == PromptSegmentacion(
        instrucciones="x", texto_usuario="tiene {total_paginas}", texto_usuario_correo="de {ficheros}"
    )


# --- lo que dice el prompt (R18) ------------------------------------------ #
@pytest.mark.parametrize(
    "frase",
    [
        "suma y sigue",
        "suma anterior",
        "Página k de N",
        "cabecera",
        "TODAS las páginas",
        "nulo",
        "condiciones",
        "reverso",
        "en blanco",
        "copia",
        "duplicado",
        "proveedor",
        "obra",
        "ante la duda",
        "totales",
    ],
)
def test_f074_r18_el_prompt_nombra_cada_regla(frase):
    prompt = cargar_prompt(RUTA_PROMPT)
    assert frase.lower() in prompt.instrucciones.lower()


@pytest.mark.parametrize(
    "campo",
    ["pagina", "inicia_albaran", "confianza_pct", "numero_albaran", "indicio", "lineas", "cantidad", "importe",
     "proveedor_cif", "proveedor_nombre", "obra_codigo", "obra_nombre"],
)
def test_f074_r19_el_prompt_explica_cada_campo_del_esquema(campo):
    assert campo in cargar_prompt(RUTA_PROMPT).instrucciones


# --- sin SDK en domain ni application (R20) ------------------------------- #
def _importados(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    nombres: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres.update(alias.name.split(".")[0] for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nombres.add(nodo.module.split(".")[0])
    return nombres


def test_f074_r20_domain_y_application_no_importan_sdk_de_ia():
    ficheros = [*RAIZ_SV1.glob("domain/**/*.py"), *RAIZ_SV1.glob("application/**/*.py")]
    assert ficheros
    for ruta in ficheros:
        assert not _importados(ruta) & {"google", "openai", "anthropic"}, ruta


def test_f074_r18_el_prompt_cargado_es_inmutable():
    import dataclasses

    with pytest.raises(dataclasses.FrozenInstanceError):
        cargar_prompt(RUTA_PROMPT).instrucciones = "otra"
