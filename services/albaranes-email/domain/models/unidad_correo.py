# domain/models/unidad_correo.py
"""F-074 · bloque B: varios adjuntos de un mismo correo (dominio puro, sin E/S).

Una **unidad de correo** (D13) son los candidatos directos de un correo, o los
documentos de nivel 1 de un mismo correo adjunto. Sus páginas se numeran
1..T en orden (las de cada candidato seguidas) y la segmentación las agrupa
en rangos globales con las reglas del bloque A (R30). ``planificar_entregas``
traduce cada rango global a sus **tramos**: qué páginas locales de qué
candidato lleva (R31, R32). Los tramos cubren cada página de cada candidato
exactamente una vez (R36).
"""
from __future__ import annotations

from dataclasses import dataclass

#: ``(índice del candidato en la unidad, desde local, hasta local)``.
Tramo = tuple[int, int, int]

#: MIME reales que entran en una unidad (D14): PDF, JPEG y PNG. HEIC, WebP,
#: GIF, TIFF y lo demás salen solos, como hoy.
MIME_PDF = "application/pdf"
MIMES_IMAGEN = frozenset({"image/jpeg", "image/png"})


def es_mime_candidato(mime_real: str) -> bool:
    """El fichero de este MIME real puede entrar en una unidad (D14)."""
    return mime_real == MIME_PDF or mime_real in MIMES_IMAGEN


@dataclass(frozen=True)
class Candidato:
    """Un PDF o una imagen JPEG/PNG de la unidad (D14), ya descargado.

    ``nombre`` y ``content_type`` son los DECLARADOS (Graph o el extractor):
    el MIME real de F-113 se calcula al entregar, una sola vez. ``paginas``
    es 1 para una imagen. ``extra_meta`` es el ``meta`` propio del candidato
    (``correo_adjunto_id``/``_nivel`` de un documento interior), o ``None``.
    """

    att_id: str
    nombre: str
    content_type: str
    file_bytes: bytes
    sha256: str
    paginas: int
    extra_meta: dict | None = None


@dataclass(frozen=True)
class Entrega:
    """Un documento a entregar: el rango global ``desde``–``hasta`` (en 1..T)
    y sus tramos, en orden."""

    desde: int
    hasta: int
    tramos: tuple[Tramo, ...]

    @property
    def une_candidatos(self) -> bool:
        """El documento junta páginas de dos o más candidatos (R32)."""
        return len({indice for indice, _, _ in self.tramos}) > 1


def planificar_entregas(
    paginas: tuple[int, ...], rangos: tuple[tuple[int, int], ...]
) -> tuple[Entrega, ...]:
    """Cada rango global, traducido a sus tramos por candidato.

    ``paginas`` son las de cada candidato, en el orden de la unidad. Los
    rangos tienen que partir 1..T en orden, sin huecos ni solapes (es lo que
    da la segmentación); si no, o si un candidato no tiene páginas,
    ``ValueError``.
    """
    if not paginas or any(n < 1 for n in paginas):
        raise ValueError(f"unidad sin paginas en algun candidato: {paginas}")
    total = sum(paginas)
    esperada = 1
    for desde, hasta in rangos:
        if desde != esperada or hasta < desde:
            raise ValueError(f"rangos que no parten 1..{total}: {rangos}")
        esperada = hasta + 1
    if esperada != total + 1:
        raise ValueError(f"rangos que no parten 1..{total}: {rangos}")

    inicios: list[int] = []
    acumulado = 0
    for n in paginas:
        inicios.append(acumulado + 1)
        acumulado += n

    entregas: list[Entrega] = []
    for desde, hasta in rangos:
        tramos: list[Tramo] = []
        for indice, (inicio, n) in enumerate(zip(inicios, paginas, strict=True)):
            fin = inicio + n - 1
            if fin < desde or inicio > hasta:
                continue
            tramos.append((indice, max(desde, inicio) - inicio + 1, min(hasta, fin) - inicio + 1))
        entregas.append(Entrega(desde=desde, hasta=hasta, tramos=tuple(tramos)))
    return tuple(entregas)
