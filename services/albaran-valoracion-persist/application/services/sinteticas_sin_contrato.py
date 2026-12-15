# application/services/sinteticas_sin_contrato.py
"""F-133 · las sintéticas de la valoración directa (sin contrato).

Decisión del humano (D9 = b, 2026-12-15): «crealas todas, y luego ya se
borraran». Sin contrato se crea **toda** sintética cuyo disparo se lea de la
blanca base (rol nulo o ``base``) y de su familia efectiva; lo que solo existe
porque el contrato lo tarifa no se inventa (S13–S15, P6). Todas salen sin
tarifa (``no_match``); ``ValoracionDirectaBuilder`` las persiste a importe 0
y a revisión (R33).

Reglas (design §2 bis), por cada blanca base:

====  ==========================================  ===========================
Id    Disparo leído                                Sintética
====  ==========================================  ===========================
S1    toda base de hormigón                        incremento por año (R37)
S2    consistencia F/L/S de la designación         red de código
S3    árido leído distinto de 20 mm                incremento por árido
S4    extra /P/ de la designación                  red de código (fibras)
S5    «FIBRA» en el texto, sin negación            fibras (dedupe con S4)
S6    «SIN ADITIVO» en el texto                    incremento por sin aditivo
S7    aditivo especial de la lista, sin negación   incremento por {aditivo}
S8    exceso declarado, o inicio y fin de          minutos (D15); no si una
      descarga en ``notas_tiempo``                 ``extra_tiempo`` apunta a ella
S9    ``carga_incompleta`` o «CARGA INCOMPLETA»    m³ hasta 6 (D16)
S10   extra /F/ tras la exposición                 red de código
S11   cemento SR                                   red de código
S12   ``codigo_ler`` (residuos)                    ``REGLAS_SINTETICAS_RESIDUOS``
====  ==========================================  ===========================

Texto leído = ``descripcion`` + ``contexto_linea.descripcion_extendida``. Una
sintética no se duplica en la misma base (``_mod_ya_emitido``; S4/S5 por la
clave FIBRA). Solo corre en la directa: con contrato, M1 y la red de código
siguen en ``ValuationBuilder.build`` y M3–M7 en IA3 (R30).

Módulo PURO: sin red, sin BBDD y sin LLM.
"""
from __future__ import annotations

import logging
import re

from domain.models.valuation_envelope import LineValuationDto, ValuationEnvelope

from application.services.designacion_hormigon import (
    normalizar_texto,
    parsear_designacion_hormigon,
)
from application.services.residuos_incrementos import (
    REGLAS_SINTETICAS_RESIDUOS,
    claves_dedupe,
)
from application.services.valuation_builder import (
    _anio_de_fecha,
    _familia_de,
    _mod_ya_emitido,
    sinteticas_de_codigo,
)

logger = logging.getLogger(__name__)

#: (S3) Árido estándar sin contrato (humano, 2026-12-15): «el estandar es 20».
ARIDO_ESTANDAR_MM = 20

#: (S7) Aditivos especiales, lista cerrada. Los de planta (AURAMIX, STRUCT…)
#: son hormigón estándar: solo si el contrato los tarifa (S14, nunca aquí).
ADITIVOS_ESPECIALES = ("ANTICONGELANTE", "ACELERANTE", "RETARDANTE", "HIDROFUGO")

#: (S8, D15) Franquicia de descarga estándar de M6.1, en minutos.
FRANQUICIA_DESCARGA_MIN = 60

#: (S9, D16) Carga mínima estándar sin contrato, en m³.
CARGA_MINIMA_M3 = 6.0

_RE_NEGACION = re.compile(r"\b(SIN|NO)\b")
_RE_SEPARADOR_FRASE = re.compile(r"[.;,\n]")
_HORA = r"(\d{1,2})\s*[:H.]\s*(\d{2})"
_RE_INICIO_DESCARGA = re.compile(r"INICIO[\s_]*(?:DE[\s_]*)?(?:LA[\s_]*)?DESCARGA\D{0,15}?" + _HORA)
_RE_FIN_DESCARGA = re.compile(r"FIN[\s_]*(?:DE[\s_]*)?(?:LA[\s_]*)?DESCARGA\D{0,15}?" + _HORA)


def _texto_leido(blanca) -> str:
    """``descripcion_extendida`` + ``descripcion``, sin normalizar."""
    ctx = blanca.contexto_linea
    return " ".join(
        parte for parte in (
            getattr(ctx, "descripcion_extendida", None) or "",
            blanca.descripcion or "",
        ) if parte
    ).strip()


def _menciona(texto_norm: str, clave: str) -> bool:
    """¿Alguna frase de ``texto_norm`` nombra ``clave`` sin «SIN»/«NO» delante?"""
    for frase in _RE_SEPARADOR_FRASE.split(texto_norm):
        pos = frase.find(clave)
        if pos >= 0 and not _RE_NEGACION.search(frase[:pos]):
            return True
    return False


def _minutos(match) -> int | None:
    if match is None:
        return None
    horas, minutos = int(match.group(1)), int(match.group(2))
    if horas > 23 or minutos > 59:
        return None
    return horas * 60 + minutos


def minutos_exceso_descarga(ctx) -> float | None:
    """(S8, D15) Los minutos de exceso de descarga, o ``None`` si no hay.

    El declarado (``exceso_declarado_min``) manda; si no, con inicio y fin de
    descarga en ``notas_tiempo``: ``max(0, fin − inicio − 60)`` (con el fin
    pasada la medianoche, se le suma un día). Sin las dos horas, ``None``.
    """
    declarado = getattr(ctx, "exceso_declarado_min", None)
    if declarado is not None:
        return float(declarado)
    notas = normalizar_texto(getattr(ctx, "notas_tiempo", None))
    inicio = _minutos(_RE_INICIO_DESCARGA.search(notas))
    fin = _minutos(_RE_FIN_DESCARGA.search(notas))
    if inicio is None or fin is None:
        return None
    if fin < inicio:
        fin += 24 * 60
    return float(max(0, fin - inicio - FRANQUICIA_DESCARGA_MIN))


def _dto(base, *, rol: str, fuente: str, descripcion: str, motivo: str,
         cantidad_override: float | None = None) -> LineValuationDto:
    """DTO de una sintética sin contrato: sin tarifa, a revisión (R33)."""
    logger.info(
        "[directa][sintetica-sin-contrato] base merge=%s %s (%s).",
        base.merge_line_id, descripcion, motivo,
    )
    return LineValuationDto(
        merge_line_id=None,
        line_kind="synthetic_modifier",
        parent_merge_line_id=base.merge_line_id,
        modifier_source=fuente,
        modifier_reason=f"Sin contrato: {motivo}.",
        descripcion_linea=descripcion,
        cantidad_override=cantidad_override,
        rol_linea=rol,
        match_method="no_match",
        razon_corta="Sintética sin contrato: importe a poner por el revisor",
    )


def _es_base(blanca) -> bool:
    return getattr(blanca.contexto_linea, "rol_linea", None) in (None, "base")


def _con_extra_tiempo(blancas) -> set[int]:
    """``line_index`` de las bases a las que apunta una blanca ``extra_tiempo``."""
    return {
        blanca.contexto_linea.ref_linea_base
        for blanca in blancas
        if getattr(blanca.contexto_linea, "rol_linea", None) == "extra_tiempo"
        and blanca.contexto_linea.ref_linea_base is not None
    }


def _hormigon(blanca, base, *, envelope, emitidas, con_extra_tiempo) -> list[LineValuationDto]:
    """S1–S11 de una base de hormigón."""
    ctx = blanca.contexto_linea
    mid = base.merge_line_id
    nuevas: list[LineValuationDto] = []

    def emitir(dto: LineValuationDto, *, roles=(), claves=()) -> None:
        if not _mod_ya_emitido(emitidas, mid, roles=roles, claves=claves):
            emitidas.append((len(emitidas), dto))
            nuevas.append(dto)

    # S1 (R37): una por base, con el año del albarán o genérica.
    anio = _anio_de_fecha(getattr(envelope.meta, "fecha_albaran", None))
    emitir(_dto(
        base, rol="incremento_year", fuente="year_albaran",
        descripcion=(f"INCREMENTO POR AÑO {anio} EN HORMIGÓN" if anio is not None
                     else "INCREMENTO POR AÑO EN HORMIGÓN"),
        motivo=(f"incremento por año {anio}" if anio is not None
                else "incremento por año, sin fecha del albarán"),
    ), roles=("incremento_year",))

    # S2, S4, S10, S11: la red de código, sin contrato.
    for dto in sinteticas_de_codigo(
        bases=[(0, base)], albaran_by_id={mid: blanca},
        clasificacion=envelope.context.clasificacion,
        contrato_lines=[], sinteticas=list(emitidas),
    ):
        emitir(dto)

    texto = _texto_leido(blanca)
    texto_norm = normalizar_texto(texto)

    # S3: árido leído distinto del estándar.
    desig = parsear_designacion_hormigon(texto) if texto else None
    if desig is not None and desig.arido_mm is not None and desig.arido_mm != ARIDO_ESTANDAR_MM:
        emitir(_dto(
            base, rol="incremento_arido", fuente="codigo_producto",
            descripcion=f"INCREMENTO POR ÁRIDO {desig.arido_mm} EN HORMIGÓN",
            motivo=f"árido {desig.arido_mm} mm en {desig.texto} (estándar {ARIDO_ESTANDAR_MM})",
        ), roles=("incremento_arido",))

    # S5: fibras por observaciones (dedupe con S4 por la clave FIBRA).
    if _menciona(texto_norm, "FIBRA"):
        emitir(_dto(
            base, rol="incremento_aditivo", fuente="observaciones",
            descripcion="INCREMENTO POR FIBRA", motivo="fibras en el texto del albarán",
        ), claves=("FIBRA",))

    # S6: «sin aditivo».
    if "SIN ADITIVO" in texto_norm:
        emitir(_dto(
            base, rol="incremento_aditivo", fuente="observaciones",
            descripcion="INCREMENTO POR SIN ADITIVO", motivo="«sin aditivo» en el texto del albarán",
        ), claves=("SIN ADITIVO",))

    # S7: aditivos especiales, sin negación en su frase.
    for aditivo in ADITIVOS_ESPECIALES:
        if _menciona(texto_norm, aditivo):
            emitir(_dto(
                base, rol="incremento_aditivo", fuente="observaciones",
                descripcion=f"INCREMENTO POR {aditivo}", motivo=f"aditivo {aditivo.lower()} en el texto",
            ), claves=(aditivo,))

    # S8: tiempo de descarga, salvo que una blanca extra_tiempo ya lo cobre.
    if ctx is not None and blanca.line_index not in con_extra_tiempo:
        minutos = minutos_exceso_descarga(ctx)
        if minutos is not None:
            emitir(_dto(
                base, rol="incremento_tiempo", fuente="tiempo_exceso",
                descripcion="INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA",
                motivo=f"{minutos:g} min de exceso de descarga", cantidad_override=minutos,
            ), roles=("incremento_tiempo",))

    # S9: carga incompleta con señal explícita; m³ hasta la carga mínima.
    if getattr(ctx, "carga_incompleta", None) is True or "CARGA INCOMPLETA" in texto_norm:
        leida = blanca.cantidad
        faltan = None if leida is None else max(0.0, CARGA_MINIMA_M3 - float(leida))
        emitir(_dto(
            base, rol="incremento_carga_incompleta", fuente="carga_incompleta",
            descripcion="INCREMENTO POR CARGA INCOMPLETA",
            motivo=(f"carga incompleta (leída {leida if leida is not None else '—'}, "
                    f"mínimo {CARGA_MINIMA_M3:g})"),
            cantidad_override=faltan,
        ), roles=("incremento_carga_incompleta",))
    return nuevas


def _residuos(blanca, base, *, emitidas) -> list[LineValuationDto]:
    """S12: las reglas de residuos, sin contrato."""
    nuevas: list[LineValuationDto] = []
    for regla in REGLAS_SINTETICAS_RESIDUOS:
        dto = regla(ctx=blanca.contexto_linea, base=base, contrato_lines=[])
        if dto is None or _mod_ya_emitido(
            emitidas, base.merge_line_id,
            roles=(dto.rol_linea,) if dto.rol_linea else (), claves=claves_dedupe(dto),
        ):
            continue
        emitidas.append((len(emitidas), dto))
        nuevas.append(dto)
    return nuevas


def sinteticas_sin_contrato(*, envelope: ValuationEnvelope) -> list[LineValuationDto]:
    """(F-133 R32) Las sintéticas de disparo leído de un sobre ``no_contract``.

    Por cada blanca base (rol nulo o ``base``) de familia efectiva hormigón
    (S1–S11) o residuos (S12). Devuelve los DTO sin tarifa; los construye y
    pone a 0 ``ValoracionDirectaBuilder`` (R33).
    """
    blancas = list(envelope.context.lineas_albaran)
    clasificacion = envelope.context.clasificacion
    con_extra_tiempo = _con_extra_tiempo(blancas)
    emitidas: list[tuple[int, LineValuationDto]] = []
    nuevas: list[LineValuationDto] = []
    for blanca in blancas:
        if not _es_base(blanca):
            continue
        base = LineValuationDto(merge_line_id=blanca.merge_line_id, match_method="no_match")
        familia = _familia_de(blanca.contexto_linea, clasificacion)
        if familia == "hormigon":
            nuevas += _hormigon(blanca, base, envelope=envelope, emitidas=emitidas,
                                con_extra_tiempo=con_extra_tiempo)
        elif familia == "residuos":
            nuevas += _residuos(blanca, base, emitidas=emitidas)
    return nuevas
