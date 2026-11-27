# infrastructure/ia/segmentador_llm.py
"""F-074 · el ``SegmentadorPaginas`` que pregunta a la IA (R18–R20).

UNA llamada por PDF a ``LlmVisionClient.extract_document`` con el PDF entero
como adjunto ``kind="pdf"``, el modelo que llega de configuración y
``response_model=SegmentacionPdf`` (estricto, R19). El adjunto va con un
nombre fijo: el cliente lo escribe en su log y el del fichero real podría
citar el correo (R17). No captura excepciones: las convierte en troceo por
páginas ``SegmentacionService`` (R9).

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


@dataclass(frozen=True)
class PromptSegmentacion:
    instrucciones: str
    texto_usuario: str


def cargar_prompt(ruta: Path) -> PromptSegmentacion:
    """Lee el YAML del prompt. ``ValueError`` si falta una clave, no es texto,
    está vacía o ``texto_usuario`` no lleva ``{total_paginas}``."""
    datos = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    if not isinstance(datos, dict):
        raise ValueError(f"prompt de segmentacion sin claves: {ruta}")  # noqa: TRY004 — prompt mal formado
    valores: dict[str, str] = {}
    for clave in ("instrucciones", "texto_usuario"):
        valor = datos.get(clave)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"prompt de segmentacion sin '{clave}': {ruta}")
        valores[clave] = valor
    if _MARCADOR_PAGINAS not in valores["texto_usuario"]:
        raise ValueError(f"texto_usuario sin {_MARCADOR_PAGINAS}: {ruta}")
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
        if ficheros is not None:
            # Bloque B (T17): necesita ``texto_usuario_correo``.
            raise NotImplementedError("segmentacion por correo: aun no disponible")
        respuesta = self._cliente.extract_document(
            model=self._modelo,
            instructions=self._prompt.instrucciones,
            user_text=self._prompt.texto_usuario.replace(_MARCADOR_PAGINAS, str(total_paginas)),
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
