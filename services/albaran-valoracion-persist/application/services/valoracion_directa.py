# application/services/valoracion_directa.py
"""(F-075, F-133) Valoración directa: sin contrato, manda el albarán.

Decisión del humano (2026-10-15): «si trae importes no hace valorar ni
contrato, pasa directo». Desde F-133 (2026-12-14) también sin importes: «si
no hay contrato no valorará, pero que se salte ese paso y haga lo demás».
Cuando sv5 devuelve el sobre ``no_contract`` con al menos una línea en
``context.lineas_albaran``, traiga o no importe LEÍDO
(``precio_neto_albaran``, el importe tras descuento sin IVA; sv5 lo manda
desde F-075 R5 bis), sv6 construye la valoración desde las propias líneas
del albarán:

- sin IA y sin contrato (R13);
- cabecera ``no_contract`` (D2: sin estado nuevo para ``esta_valorado`` ni sv9) con
  ``prompt_key`` y motivo ``valoracion_directa_albaran``, que la distinguen
  de la cabecera vacía de siempre;
- una línea ``from_albaran`` por cada línea del albarán (R6), con una
  derivada ``nueva_no_match`` con ``codigo_contrato=""`` (F-065: sin línea de
  contrato ni derivada la ficha no la pinta y no se aprueba).

- (F-133 R32, R33) las sintéticas de disparo leído de
  ``sinteticas_sin_contrato`` (S1–S12), colgadas de su blanca, a importe 0,
  sin precio, ``no_match`` y a revisión con ``sintetica_sin_contrato``; no
  cambian el total y cuentan en ``total_lines`` y ``lines_unmatched`` (R9).

Se usa el ``precio_neto`` PURO, no ``importe_albaran``, que sv5 deriva con la
fórmula cuando falta (P3): una línea sin importe leído queda con importe
nulo y va a revisión (``sin_importe_en_albaran``). Desde F-143 R3, el documento
cuenta como valorado si alguna otra línea tiene importe: se aprueba con aviso
y esa línea no va a Sigrid; sin ningún importe, no se aprueba. La aritmética
es la de ``ruesma_comun.importes``.

Puro: sin BBDD ni red. El pipeline aplica después ``completar_registros``
(F-078) y ``NormalizadorPartidas.anotar`` (F-076), como en la rama normal.
"""
from __future__ import annotations

from ruesma_comun.importes import difieren, importe_albaran, unitario_despejado

from application.services.residuos_container_calc import calcular_contenedores_residuos
from application.services.residuos_incrementos import (
    FUENTE_GESTION_RESIDUOS,
    RAZON_SIN_CANTIDAD,
)
from application.services.sinteticas_sin_contrato import sinteticas_sin_contrato
from domain.models.valuation_envelope import (
    AlbaranLineContextDto,
    LineValuationDto,
    ValuationEnvelope,
)
from domain.models.valuation_records import (
    DerivedContratoLineRecord,
    LineValuationRecord,
    PrecioUnitarioSource,
    ValuationHeaderRecord,
)

#: ``prompt_key`` y motivo de cabecera de una valoración directa.
PROMPT_KEY_DIRECTA = "valoracion_directa_albaran"
MOTIVO_DIRECTA = "valoracion_directa_albaran"
#: (R6) Motivo de una línea sin importe leído.
MOTIVO_SIN_IMPORTE = "sin_importe_en_albaran"
#: El motivo de cabecera que pone el builder cuando alguna línea va a revisión.
MOTIVO_CABECERA_REVISION = "at_least_one_line_requires_review"
#: (F-133 R33) Motivo de revisión de una sintética de la directa (a importe 0).
MOTIVO_SINTETICA_SIN_CONTRATO = "sintetica_sin_contrato"
#: (F-133 R33, humano 2026-12-16) Unidad de la S12: su cantidad son contenedores.
UNIDAD_CONTENEDORES = "UD"
#: (R12) Prefijo del motivo «el valorado se aparta del importe del albarán».
PREFIJO_VALORADO_DISTINTO = "valorado_distinto_de_albaran:"


def _texto(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpio = valor.strip()
    return limpio or None


def _numero(valor: float | None) -> float | None:
    """El importe leído como número finito (``importe_albaran`` decide qué
    cuenta como importe: lo mismo aquí, línea a línea)."""
    resumen = importe_albaran([valor])
    return resumen.total


class ValoracionDirectaBuilder:
    """Construye la valoración directa de un sobre ``no_contract`` (design §5)."""

    @staticmethod
    def aplica(envelope: ValuationEnvelope) -> bool:
        """(F-133 R6, R14) ``no_contract`` y al menos una línea, traiga o no
        importes. Sin líneas, el pipeline guarda la cabecera vacía de siempre."""
        return envelope.status == "no_contract" and bool(envelope.context.lineas_albaran)

    def construir(
        self, envelope: ValuationEnvelope, document_id: str,
    ) -> tuple[ValuationHeaderRecord, list[LineValuationRecord]]:
        """(R5, R6) Cabecera, una línea por cada línea del albarán y (F-133
        R32) las sintéticas de disparo leído, detrás, a importe 0 (R33)."""
        lineas = [self._linea(l) for l in envelope.context.lineas_albaran]
        filas = {f.merge_line_id: f for f in lineas}
        contextos = {
            l.merge_line_id: l.contexto_linea for l in envelope.context.lineas_albaran
        }
        lineas += [
            self._sintetica(dto, filas[dto.parent_merge_line_id], contextos[dto.parent_merge_line_id])
            for dto in sinteticas_sin_contrato(envelope=envelope)
        ]
        resumen = importe_albaran(l.importe_calculado for l in lineas)
        revision = any(l.review_required for l in lineas)
        motivos = [MOTIVO_DIRECTA]
        if revision:
            motivos.append(MOTIVO_CABECERA_REVISION)
        cabecera = ValuationHeaderRecord(
            document_id=document_id,
            contrato_codigo=None,
            status="no_contract",
            provider_ia=None,
            model_name=None,
            prompt_key=PROMPT_KEY_DIRECTA,
            total_valorado=round(resumen.total or 0.0, 2),
            total_lines=len(lineas),
            lines_matched_exact=0,
            lines_matched_semantic=0,
            lines_matched_price_only=0,
            lines_unmatched=len(lineas),
            review_required=revision,
            review_reasons=motivos,
            raw_ia_envelope_json=None,
        )
        return cabecera, lineas

    @staticmethod
    def _sintetica(
        dto: LineValuationDto, fila_blanca: LineValuationRecord, ctx,
    ) -> LineValuationRecord:
        """(F-133 R33, R36) La fila de una sintética sin contrato.

        Del DTO: tipo, base, fuente, motivo, rol, descripción y, en S8 y S9,
        la cantidad (S8 en minutos, unidad ``min`` y categoría ``time``; S12 en
        ``UD`` y ``count``, humano 2026-12-16). De la
        fila de su blanca: cantidad, unidades, partida final, ``partida_action``
        y descuento. En S12, la cantidad son los contenedores sin contrato
        (``calcular_contenedores_residuos``) o nula con ``RAZON_SIN_CANTIDAD``.
        Importe 0, sin precio, ``no_match``, derivada ``nueva_no_match`` y a
        revisión con ``sintetica_sin_contrato``.
        """
        cantidad = fila_blanca.cantidad_albaran
        unidad = fila_blanca.unidad_albaran
        categoria = fila_blanca.unidad_categoria
        motivos = [MOTIVO_SINTETICA_SIN_CONTRATO]
        if dto.modifier_source == "tiempo_exceso":
            cantidad, unidad, categoria = dto.cantidad_override, "min", "time"
        elif dto.modifier_source == "carga_incompleta":
            cantidad = dto.cantidad_override
        elif dto.modifier_source == FUENTE_GESTION_RESIDUOS:
            # (R33, humano 2026-12-16) En UD, como con contrato: cuenta contenedores.
            unidad, categoria = UNIDAD_CONTENEDORES, "count"
            contenedores = calcular_contenedores_residuos(contexto_linea=ctx, contrato_lines=[])
            cantidad = (
                float(contenedores.num_contenedores)
                if contenedores.num_contenedores is not None else None
            )
            if cantidad is None:
                motivos.append(RAZON_SIN_CANTIDAD)
        return LineValuationRecord(
            merge_line_id=None,
            matched_contrato_line_id=None,
            derived_contrato_line_record=DerivedContratoLineRecord(
                codigo_contrato="",
                codigo_producto=None,
                descripcion_linea=dto.descripcion_linea,
                unidad_medida=unidad,
                precio_unitario=None,
                codigo_partida=fila_blanca.codigo_partida_final,
                origen="nueva_no_match",
            ),
            precio_unitario_contrato_db=None,
            precio_unitario_pdf_inferido=None,
            precio_unitario_final=None,
            precio_unitario_source="none",
            precio_unitario_agreement="neither",
            unidad_albaran=unidad,
            unidad_contrato=unidad,
            unidad_categoria=categoria,
            unidad_category_match=True,
            cantidad_albaran=cantidad,
            cantidad_convertida=cantidad,
            factor_conversion=1.0 if cantidad is not None else None,
            importe_calculado=0.0,
            importe_albaran_declarado=None,
            importe_source="calculated",
            codigo_partida_albaran=None,
            codigo_partida_final=fila_blanca.codigo_partida_final,
            partida_action=fila_blanca.partida_action,
            match_confidence_pct=0.0,
            match_method="no_match",
            review_required=True,
            review_reasons=motivos,
            ia_reasoning=dto.razon_corta or None,
            rol_linea=dto.rol_linea,
            line_kind="synthetic_modifier",
            parent_merge_line_id=dto.parent_merge_line_id,
            modifier_source=dto.modifier_source,
            modifier_reason=dto.modifier_reason,
            descripcion_linea=dto.descripcion_linea,
            descuento_albaran_aplicado=fila_blanca.descuento_albaran_aplicado,
        )

    @staticmethod
    def alinear_sinteticas(lineas: list[LineValuationRecord]) -> None:
        """(F-133 R33, R11) Cada sintética vuelve a tomar la partida final y el
        ``partida_action`` de su blanca, en su sitio. El pipeline la llama tras
        ``AsignadorPartidaResiduos.anotar``, que solo toca las ``from_albaran``
        (un residuo sin capítulo pasa de almacén a ``no_action``: su S12 también)."""
        blancas = {l.merge_line_id: l for l in lineas if l.line_kind == "from_albaran"}
        for linea in lineas:
            blanca = blancas.get(linea.parent_merge_line_id)
            if linea.line_kind != "synthetic_modifier" or blanca is None:
                continue
            linea.codigo_partida_final = blanca.codigo_partida_final
            linea.partida_action = blanca.partida_action
            if linea.derived_contrato_line_record is not None:
                linea.derived_contrato_line_record.codigo_partida = blanca.codigo_partida_final

    @staticmethod
    def _unitario(linea: AlbaranLineContextDto, importe: float | None) -> tuple[float | None, PrecioUnitarioSource]:
        """(R6) El unitario leído o, si falta (o es 0, como en ``PriceReconciler``),
        el despejado del importe leído."""
        leido = _numero(linea.precio_unitario_albaran)
        if leido is not None and leido != 0.0:
            return leido, "albaran_declared"
        despejado = unitario_despejado(
            importe=importe, cantidad=linea.cantidad, descuento_pct=linea.descuento_albaran,
        )
        if despejado is not None:
            return despejado, "albaran_calculated"
        return None, "none"

    def _linea(self, linea: AlbaranLineContextDto) -> LineValuationRecord:
        importe = _numero(linea.precio_neto_albaran)
        unitario, fuente = self._unitario(linea, importe)
        partida = _texto(linea.codigo_partida_albaran)
        sin_importe = importe is None
        rol = linea.contexto_linea.rol_linea if linea.contexto_linea is not None else None
        return LineValuationRecord(
            merge_line_id=linea.merge_line_id,
            matched_contrato_line_id=None,
            derived_contrato_line_record=DerivedContratoLineRecord(
                codigo_contrato="",
                codigo_producto=None,
                descripcion_linea=_texto(linea.descripcion),
                unidad_medida=linea.unidad_medida,
                precio_unitario=unitario,
                codigo_partida=partida,
                origen="nueva_no_match",
            ),
            precio_unitario_contrato_db=None,
            precio_unitario_pdf_inferido=None,
            precio_unitario_final=unitario,
            precio_unitario_source=fuente,
            precio_unitario_agreement="neither",
            unidad_albaran=linea.unidad_medida,
            unidad_contrato=linea.unidad_medida,
            unidad_categoria=linea.unidad_categoria,
            unidad_category_match=True,
            cantidad_albaran=linea.cantidad,
            cantidad_convertida=linea.cantidad,
            factor_conversion=1.0,
            importe_calculado=importe,
            importe_albaran_declarado=importe,
            importe_source="none" if sin_importe else "declared_albaran",
            codigo_partida_albaran=linea.codigo_partida_albaran,
            codigo_partida_final=partida,
            partida_action="new_line_created" if partida is not None else "almacen_sin_partida",
            match_confidence_pct=0.0,
            match_method="no_match",
            review_required=sin_importe,
            review_reasons=[MOTIVO_SIN_IMPORTE] if sin_importe else [],
            ia_reasoning=None,
            rol_linea=rol,
            descuento_albaran_aplicado=linea.descuento_albaran,
        )


def anotar_valorado_distinto(header: ValuationHeaderRecord, envelope: ValuationEnvelope) -> None:
    """(F-075 R12) Con contrato: si el albarán trae importes leídos y el
    ``total_valorado`` se aparta de su suma en 0,01 € o más (sintéticas, o
    líneas sin importe valoradas con el contrato), la cabecera va a revisión
    con ``valorado_distinto_de_albaran:<valorado>!=<albarán>``.

    No toca importes ni sintéticas: solo añade el motivo (sin duplicarlo, en
    una lista nueva) y ``review_required``."""
    albaran = importe_albaran(
        linea.precio_neto_albaran for linea in envelope.context.lineas_albaran
    )
    if not albaran.trae_importes or not difieren(header.total_valorado, albaran.total):
        return
    motivo = f"{PREFIJO_VALORADO_DISTINTO}{header.total_valorado:.2f}!={albaran.total:.2f}"
    if motivo not in header.review_reasons:
        header.review_reasons = [*header.review_reasons, motivo]
    header.review_required = True
