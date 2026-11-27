# tests/test_f074_servicio.py
"""F-074 T2 · ``SegmentacionService.decidir``: la IA propone y, si falla o
responde mal, se vuelve al troceo por páginas (R2, R8, R9, R10).

El segmentador es un doble: ni red ni Gemini. Datos sintéticos.
"""
from __future__ import annotations

import logging

import pytest
from application.services.segmentacion_service import (
    DecisionSegmentacion,
    SegmentacionService,
)
from domain.models.segmentacion import (
    FicheroUnidad,
    LineaResumen,
    PaginaSegmentada,
    SegmentacionPdf,
)
from domain.ports.segmentador_paginas import SegmentadorPaginas

PDF = b"%PDF-1.7 sintetico"


class SegmentadorDoble(SegmentadorPaginas):
    """Devuelve una respuesta fija o lanza la excepción que se le dé."""

    def __init__(self, respuesta: SegmentacionPdf | BaseException) -> None:
        self._respuesta = respuesta
        self.llamadas: list[dict] = []

    def segmentar(self, *, pdf_bytes, total_paginas, ficheros=None):
        self.llamadas.append({"pdf_bytes": pdf_bytes, "total_paginas": total_paginas, "ficheros": ficheros})
        if isinstance(self._respuesta, BaseException):
            raise self._respuesta
        return self._respuesta


def _seg(*inicia: bool, num: str = "N1") -> SegmentacionPdf:
    return SegmentacionPdf(
        paginas=[
            PaginaSegmentada(pagina=k, inicia_albaran=v, confianza_pct=90, numero_albaran=num)
            for k, v in enumerate(inicia, start=1)
        ]
    )


def _servicio(segmentador, *, max_paginas: int = 30, max_grupo: int = 10) -> SegmentacionService:
    return SegmentacionService(
        segmentador=segmentador, confianza_min=80, max_paginas=max_paginas, max_paginas_grupo=max_grupo
    )


def test_f074_r2_una_llamada_con_el_pdf_entero_y_n():
    doble = SegmentadorDoble(_seg(True, False, True))
    decision = _servicio(doble).decidir(pdf_bytes=PDF, total_paginas=3)
    assert doble.llamadas == [{"pdf_bytes": PDF, "total_paginas": 3, "ficheros": None}]
    assert decision == DecisionSegmentacion(rangos=((1, 2), (3, 3)), origen="ia", cortes=((3, "ia"),), copias=())


def test_f074_r2_las_copias_y_los_cortes_pasan_a_la_decision():
    lineas = [LineaResumen(cantidad=1, importe=1)]
    seg = SegmentacionPdf(
        paginas=[
            PaginaSegmentada(pagina=1, inicia_albaran=True, confianza_pct=90, numero_albaran="N", lineas=lineas),
            PaginaSegmentada(pagina=2, inicia_albaran=False, confianza_pct=90, numero_albaran="N", lineas=lineas),
        ]
    )
    decision = _servicio(SegmentadorDoble(seg)).decidir(pdf_bytes=PDF, total_paginas=2)
    assert decision.origen == "ia"
    assert decision.cortes == ((2, "copia"),)
    assert decision.copias == ((2, 1),)


def test_f074_r2_el_tope_de_grupo_del_servicio_llega_al_dominio():
    decision = _servicio(SegmentadorDoble(_seg(True, False, False)), max_grupo=2).decidir(pdf_bytes=PDF, total_paginas=3)
    assert decision.rangos == ((1, 1), (2, 2), (3, 3))
    assert decision.origen == "ia"


def test_f074_r2_la_confianza_minima_del_servicio_llega_al_dominio():
    seg = SegmentacionPdf(
        paginas=[
            PaginaSegmentada(pagina=1, inicia_albaran=True, confianza_pct=90, numero_albaran="N"),
            PaginaSegmentada(pagina=2, inicia_albaran=False, confianza_pct=85, numero_albaran="N"),
        ]
    )
    servicio = SegmentacionService(segmentador=SegmentadorDoble(seg), confianza_min=90, max_paginas=30, max_paginas_grupo=10)
    assert servicio.decidir(pdf_bytes=PDF, total_paginas=2).cortes == ((2, "confianza"),)


def test_f074_r2_ficheros_del_bloque_b_llegan_al_segmentador():
    doble = SegmentadorDoble(_seg(True, False))
    ficheros = (FicheroUnidad(desde=1, hasta=1, tipo="pdf"), FicheroUnidad(desde=2, hasta=2, tipo="imagen"))
    _servicio(doble).decidir(pdf_bytes=PDF, total_paginas=2, ficheros=ficheros)
    assert doble.llamadas[0]["ficheros"] == ficheros


def test_f074_r10_demasiadas_paginas_no_llama_a_la_ia(caplog):
    doble = SegmentadorDoble(_seg(True, False, False))
    with caplog.at_level(logging.INFO):
        decision = _servicio(doble, max_paginas=2).decidir(pdf_bytes=PDF, total_paginas=3)
    assert doble.llamadas == []
    assert decision == DecisionSegmentacion(rangos=((1, 1), (2, 2), (3, 3)), origen="por_paginas:demasiadas_paginas")


def test_f074_r10_en_el_tope_si_llama():
    doble = SegmentadorDoble(_seg(True, False))
    assert _servicio(doble, max_paginas=2).decidir(pdf_bytes=PDF, total_paginas=2).origen == "ia"
    assert len(doble.llamadas) == 1


@pytest.mark.parametrize("exc", [TimeoutError("texto con CENTINELA-F074"), ValueError("CENTINELA-F074"), RuntimeError("x")])
def test_f074_r9_cualquier_excepcion_vuelve_a_por_paginas_sin_el_mensaje(exc, caplog):
    with caplog.at_level(logging.WARNING):
        decision = _servicio(SegmentadorDoble(exc)).decidir(pdf_bytes=PDF, total_paginas=2)
    assert decision == DecisionSegmentacion(rangos=((1, 1), (2, 2)), origen=f"por_paginas:error_ia:{type(exc).__name__}")
    avisos = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(avisos) == 1
    assert f"error_ia:{type(exc).__name__}" in avisos[0].getMessage()
    assert "CENTINELA" not in caplog.text


def test_f074_r8_respuesta_invalida_vuelve_a_por_paginas(caplog):
    with caplog.at_level(logging.WARNING):
        decision = _servicio(SegmentadorDoble(_seg(True, False))).decidir(pdf_bytes=PDF, total_paginas=3)
    assert decision == DecisionSegmentacion(rangos=((1, 1), (2, 2), (3, 3)), origen="por_paginas:respuesta_invalida")
    avisos = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(avisos) == 1 and "respuesta_invalida" in avisos[0].getMessage()


def test_f074_r2_respuesta_buena_no_avisa(caplog):
    with caplog.at_level(logging.WARNING):
        _servicio(SegmentadorDoble(_seg(True, False))).decidir(pdf_bytes=PDF, total_paginas=2)
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


def test_f074_r2_la_decision_es_inmutable():
    import dataclasses

    decision = _servicio(SegmentadorDoble(_seg(True, False))).decidir(pdf_bytes=PDF, total_paginas=2)
    with pytest.raises(dataclasses.FrozenInstanceError):
        decision.origen = "otro"
