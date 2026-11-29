# infrastructure/ia/segmentador_llm.py
"""F-074 · el ``SegmentadorPaginas`` que pregunta a la IA (R18–R20).

UNA llamada por PDF a ``LlmVisionClient.extract_document`` con el PDF entero
como adjunto ``kind="pdf"``, el modelo que llega de configuración y
``response_model=SegmentacionPdf`` (estricto, R19). El adjunto va con un
nombre fijo: el cliente lo escribe en su log y el del fichero real podría
citar el correo (R17). No captura excepciones: las convierte en troceo por
páginas ``SegmentacionService`` (R9).

Con ``ficheros`` (bloque B, R29) el texto de usuario es ``texto_usuario_correo``,
que dice qué páginas del PDF de la unidad son de qué fichero (sin nombres).

El prompt vive en ``config/prompt_segmentacion.yaml``; ``cargar_prompt``
falla al arrancar si le falta una clave.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml
from domain.models.segmentacion import FicheroUnidad, SegmentacionPdf
from domain.ports.segmentador_paginas import SegmentadorPaginas
from ruesma_comun.llm.llm_attachment import LlmAttachment
from ruesma_comun.llm.llm_client import LlmVisionClient

NOMBRE_ADJUNTO = "segmentacion.pdf"
_MARCADOR_PAGINAS = "{total_paginas}"
_MARCADOR_FICHEROS = "{ficheros}"
_CLAVES = ("instrucciones", "texto_usuario", "texto_usuario_correo")
_TIPOS = {"pdf": "PDF", "imagen": "imagen"}


@dataclass(frozen=True)
class PromptSegmentacion:
    instrucciones: str
    texto_usuario: str
    texto_usuario_correo: str


def texto_ficheros(ficheros: tuple[FicheroUnidad, ...]) -> str:
    """``paginas 1-2: fichero 1 (PDF); pagina 3: fichero 2 (imagen)`` (R29).
    Los ficheros se numeran en el orden de la unidad: nunca van sus nombres."""
    partes = []
    for numero, fichero in enumerate(ficheros, start=1):
        if fichero.desde == fichero.hasta:
            paginas = f"pagina {fichero.desde}"
        else:
            paginas = f"paginas {fichero.desde}-{fichero.hasta}"
        partes.append(f"{paginas}: fichero {numero} ({_TIPOS.get(fichero.tipo, fichero.tipo)})")
    return "; ".join(partes)


def cargar_prompt(ruta: Path) -> PromptSegmentacion:
    """Lee el YAML del prompt. ``ValueError`` si falta una clave, no es texto,
    está vacía, ``texto_usuario`` no lleva ``{total_paginas}`` o
    ``texto_usuario_correo`` no lleva ``{ficheros}``."""
    datos = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(datos, dict):
        raise ValueError(f"prompt de segmentacion sin claves: {ruta}")  # noqa: TRY004 — prompt mal formado
    valores: dict[str, str] = {}
    for clave in _CLAVES:
        valor = datos.get(clave)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"prompt de segmentacion sin '{clave}': {ruta}")
        valores[clave] = valor
    if _MARCADOR_PAGINAS not in valores["texto_usuario"]:
        raise ValueError(f"texto_usuario sin {_MARCADOR_PAGINAS}: {ruta}")
    if _MARCADOR_FICHEROS not in valores["texto_usuario_correo"]:
        raise ValueError(f"texto_usuario_correo sin {_MARCADOR_FICHEROS}: {ruta}")
    return PromptSegmentacion(**valores)


class SegmentadorLlm(SegmentadorPaginas):
    def __init__(self, *, cliente: LlmVisionClient, modelo: str, prompt: PromptSegmentacion) -> None:
        self._cliente = cliente
        self._modelo = modelo
        self._prompt = prompt

    def segmentar(
        self,
        *,
        pdf_bytes: bytes,
        total_paginas: int,
        ficheros: tuple[FicheroUnidad, ...] | None = None,
    ) -> SegmentacionPdf:
        if ficheros is None:
            plantilla = self._prompt.texto_usuario
        else:
            plantilla = self._prompt.texto_usuario_correo.replace(_MARCADOR_FICHEROS, texto_ficheros(ficheros))
        respuesta = self._cliente.extract_document(
            model=self._modelo,
            instructions=self._prompt.instrucciones,
            user_text=plantilla.replace(_MARCADOR_PAGINAS, str(total_paginas)),
            attachment=LlmAttachment(
                kind="pdf",
                filename=NOMBRE_ADJUNTO,
                mime_type="application/pdf",
                data=pdf_bytes,
            ),
            response_model=SegmentacionPdf,
        )
        if not isinstance(respuesta, SegmentacionPdf):
            raise TypeError(f"respuesta de la IA de tipo {type(respuesta).__name__}")
        return respuesta
