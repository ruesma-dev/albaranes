# infrastructure/database/orm_models.py
from __future__ import annotations

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class AlbaranDocumentMergeOrm(Base):
    __tablename__ = "albaran_documents_merge"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    provider_origin: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_document_id: Mapped[str | None] = mapped_column(String(64), index=True)
    document_storage_ref: Mapped[str | None] = mapped_column(String(1024))
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_mime_type: Mapped[str] = mapped_column(String(255), nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    prompt_key: Mapped[str] = mapped_column(String(100), nullable=False)
    schema_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)

    proveedor_nombre: Mapped[str | None] = mapped_column(String(255))
    proveedor_cif: Mapped[str | None] = mapped_column(String(64))
    fecha: Mapped[str | None] = mapped_column(String(32))
    numero_albaran: Mapped[str | None] = mapped_column(String(128))
    forma_pago: Mapped[str | None] = mapped_column(String(128))
    obra_codigo: Mapped[str | None] = mapped_column(String(128))
    # Origen de la resolucion de cabecera (sv3): 'ia' | 'deterministic'
    # | 'manual' | NULL. Lo usa el calculo de confianza de valoracion.
    obra_codigo_origen: Mapped[str | None] = mapped_column(String(24))
    proveedor_cif_origen: Mapped[str | None] = mapped_column(String(24))
    obra_nombre: Mapped[str | None] = mapped_column(String(255))
    obra_direccion: Mapped[str | None] = mapped_column(String(255))

    # Código del contrato elegido para este albarán (ref. soft, no FK).
    # NULL = sin elegir (0 contratos encontrados, o >1 sin elegir aún).
    selected_contrato_codigo: Mapped[str | None] = mapped_column(String(64))
    # Origen de la seleccion del contrato (sv3): 'auto_unico' |
    # 'auto_multiple' (selector deterministico entre varios candidatos;
    # PENALIZA la confianza) | 'manual' | NULL.
    selected_contrato_origen: Mapped[str | None] = mapped_column(
        String(32)
    )

    sharepoint_relative_path: Mapped[str | None] = mapped_column(String(1024))
    sharepoint_web_url: Mapped[str | None] = mapped_column(String(1024))
    sharepoint_share_url: Mapped[str | None] = mapped_column(String(1024))

    raw_extraction_json: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_pct_calc: Mapped[float | None] = mapped_column(Float)
    review_required: Mapped[bool | None] = mapped_column(Boolean)
    review_reasons_json: Mapped[str | None] = mapped_column(Text)
    comparison_summary_json: Mapped[str | None] = mapped_column(Text)

    # F-043 R30 — clasificacion del DOCUMENTO decidida por IA1 (la
    # familia decide QUE PRECIO se aplica). Las escribe sv3, dueno del
    # schema, en `campos_clasificacion_merge`; sv4 SOLO LAS LEE, y por
    # eso no aparecen en `_review_schema_statements`: si sv4 declarase
    # aqui su propio ALTER con sus propias longitudes, una base creada
    # por sv3 y otra parcheada por sv4 acabarian con schemas distintos.
    # Mismo trato que `confidence_pct_calc` o `review_reasons_json`.
    tipologia: Mapped[str | None] = mapped_column(String(32))
    tipologia_confianza_pct: Mapped[float | None] = mapped_column(Float)
    tipologia_motivo: Mapped[str | None] = mapped_column(Text)
    tipologia_origen: Mapped[str | None] = mapped_column(String(16))
    tipologia_mixta: Mapped[bool | None] = mapped_column(Boolean)
    tipologia_secundarias_json: Mapped[str | None] = mapped_column(Text)

    approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approved_at_utc: Mapped[str | None] = mapped_column(String(64))
    approved_by: Mapped[str | None] = mapped_column(String(255))
    reviewed_at_utc: Mapped[str | None] = mapped_column(String(64))
    last_modified_at_utc: Mapped[str | None] = mapped_column(String(64))
    review_notes: Mapped[str | None] = mapped_column(Text)

    created_at_utc: Mapped[str] = mapped_column(String(64), nullable=False)

    # Soft-delete (jun 2026): borrado lógico desde la portada + papelera.
    # El schema y los índices únicos parciales los gobierna sv3; sv4 lee y
    # escribe estas columnas (borrar/restaurar). is_active default true.
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    deleted_at_utc: Mapped[str | None] = mapped_column(String(64))
    deleted_by: Mapped[str | None] = mapped_column(String(255))

    # F-052 R20 — rastro de la última búsqueda de contratos: con qué CIF y
    # obra (normalizados) se buscó, el resultado (`encontrados`, `ninguno`,
    # `error`, `sin_datos`) y la fecha ISO UTC. Dueño del schema: sv3
    # (`phase2_ddl.py`), que lo sella al buscar; sv4 lo LEE para el bloque
    # de contrato (R23–R27) y lo escribe solo en el fallback local (R22).
    # Mismas longitudes que el DDL de sv3; sin ALTER propio en sv4.
    contratos_busqueda_cif: Mapped[str | None] = mapped_column(String(64))
    contratos_busqueda_obra: Mapped[str | None] = mapped_column(String(32))
    contratos_busqueda_resultado: Mapped[str | None] = mapped_column(String(16))
    contratos_busqueda_at_utc: Mapped[str | None] = mapped_column(String(64))

    lines: Mapped[list["AlbaranLineMergeOrm"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
        order_by="AlbaranLineMergeOrm.line_index",
    )


class AlbaranLineMergeOrm(Base):
    __tablename__ = "albaran_lines_merge"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("albaran_documents_merge.id"),
        nullable=False,
        index=True,
    )
    provider_origin: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    line_index: Mapped[int] = mapped_column(Integer, nullable=False)
    external_line_id: Mapped[str | None] = mapped_column(String(64))
    cabecera_id: Mapped[str | None] = mapped_column(String(64))
    codigo: Mapped[str | None] = mapped_column(String(64))
    cantidad: Mapped[float | None] = mapped_column(Float)
    concepto: Mapped[str | None] = mapped_column(Text)
    precio: Mapped[float | None] = mapped_column(Float)
    descuento: Mapped[float | None] = mapped_column(Float)
    precio_neto: Mapped[float | None] = mapped_column(Float)
    codigo_imputacion: Mapped[str | None] = mapped_column(String(128))
    confianza_pct: Mapped[float | None] = mapped_column(Float)
    confidence_pct_calc: Mapped[float | None] = mapped_column(Float)
    line_match_score: Mapped[float | None] = mapped_column(Float)
    comparison_status_json: Mapped[str | None] = mapped_column(Text)
    field_scores_json: Mapped[str | None] = mapped_column(Text)

    document: Mapped[AlbaranDocumentMergeOrm] = relationship(back_populates="lines")


class AlbaranContratoMergeOrm(Base):
    """Contratos (proveedor × obra) asociados al merge doc.

    ``importe_total`` = ``ctr.totbas`` (sin IVA).
    ``gra_rep_ide`` = id del PDF principal del contrato en ``ruesma_rep.gra``
    (usable para descarga vía ``/api/documents/read``).
    ``pdf_sharepoint_relative_path`` / ``pdf_sharepoint_web_url`` =
    ubicación en SharePoint del PDF ya descargado y subido (rellenados
    tras el enrichment automático en el servicio 3 o tras el re-fetch
    manual en el servicio 4).
    """

    __tablename__ = "albaran_contratos_merge"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # (F-141) Obsoleto: el contrato es único y el documento lo tiene por
    # vínculo (``albaran_documento_contratos``). Solo lo llevan las copias
    # anteriores a la migración; los nuevos van con NULL.
    document_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("albaran_documents_merge.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    codigo_contrato: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    nombre_contrato: Mapped[str | None] = mapped_column(Text)
    fecha_alta_contrato: Mapped[int | None] = mapped_column(Integer)
    fecha_contrato: Mapped[int | None] = mapped_column(Integer)
    vigencia_desde: Mapped[int | None] = mapped_column(Integer)
    vigencia_hasta: Mapped[int | None] = mapped_column(Integer)
    importe_total: Mapped[float | None] = mapped_column(Float)
    cif_proveedor: Mapped[str | None] = mapped_column(String(32))
    nombre_proveedor: Mapped[str | None] = mapped_column(String(255))
    codigo_obra: Mapped[str | None] = mapped_column(String(32))
    nombre_obra: Mapped[str | None] = mapped_column(String(255))
    gra_rep_ide: Mapped[int | None] = mapped_column(Integer)
    pdf_sharepoint_relative_path: Mapped[str | None] = mapped_column(String(1024))
    pdf_sharepoint_web_url: Mapped[str | None] = mapped_column(String(1024))
    fetched_at_utc: Mapped[str] = mapped_column(String(64), nullable=False)


class AlbaranContratoLineMergeOrm(Base):
    """Líneas de detalle (``ctrpro``) de un contrato.

    Incluye partida (``obrparpar.cod`` / ``obrparpar.res``).
    Poblada por el enrichment (servicios 3 y 4).
    """

    __tablename__ = "albaran_contrato_lines_merge"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    contrato_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("albaran_contratos_merge.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    codigo_contrato: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    linea: Mapped[int | None] = mapped_column(Integer)
    numero_linea: Mapped[int | None] = mapped_column(Integer)
    codigo_producto: Mapped[str | None] = mapped_column(String(64))
    codigo_alternativo: Mapped[str | None] = mapped_column(String(64))
    unidad_medida: Mapped[str | None] = mapped_column(String(32))
    descripcion_linea: Mapped[str | None] = mapped_column(Text)
    uds: Mapped[float | None] = mapped_column(Float)
    cantidad_servida: Mapped[float | None] = mapped_column(Float)
    cantidad_facturada: Mapped[float | None] = mapped_column(Float)
    pendiente_servir: Mapped[float | None] = mapped_column(Float)
    precio_unitario: Mapped[float | None] = mapped_column(Float)
    precio_bruto: Mapped[float | None] = mapped_column(Float)
    descuentos: Mapped[float | None] = mapped_column(Float)
    importe_linea: Mapped[float | None] = mapped_column(Float)
    cuota_iva: Mapped[float | None] = mapped_column(Float)
    doc_origen: Mapped[str | None] = mapped_column(String(64))
    codigo_partida: Mapped[str | None] = mapped_column(String(64), index=True)
    descripcion_partida: Mapped[str | None] = mapped_column(Text)
    fetched_at_utc: Mapped[str] = mapped_column(String(64), nullable=False)
    # (F-141 R6, D9) La línea ya no viene en la respuesta completa de Sigrid:
    # no se ofrece ni se acepta (R12, R19). La escribe sv3.
    baja_en_sigrid_utc: Mapped[str | None] = mapped_column(String(64))


class AlbaranDocumentoContratoOrm(Base):
    """(F-141 R3) Vínculo documento ↔ contrato único. Dueño: sv3 (aquí, para
    leerlo y para el esquema de los tests; sv4 solo lo borra con el documento,
    R8)."""

    __tablename__ = "albaran_documento_contratos"

    document_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("albaran_documents_merge.id", ondelete="CASCADE"),
        primary_key=True,
    )
    contrato_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("albaran_contratos_merge.id", ondelete="CASCADE"),
        primary_key=True,
    )
    vinculado_at_utc: Mapped[str] = mapped_column(String(64), nullable=False)

    __table_args__ = (
        Index("ix_albaran_documento_contratos_contrato", "contrato_id"),
    )


class AlbaranDocumentBaseOrm(Base):
    __tablename__ = "albaran_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    provider_origin: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_document_id: Mapped[str | None] = mapped_column(String(64), index=True)
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    proveedor_nombre: Mapped[str | None] = mapped_column(String(255))
    fecha: Mapped[str | None] = mapped_column(String(32))
    numero_albaran: Mapped[str | None] = mapped_column(String(128))
    obra_codigo: Mapped[str | None] = mapped_column(String(128))
    raw_extraction_json: Mapped[str] = mapped_column(Text, nullable=False)
    ia_output_json: Mapped[str | None] = mapped_column(Text)
    created_at_utc: Mapped[str] = mapped_column(String(64), nullable=False)

    lines: Mapped[list["AlbaranLineBaseOrm"]] = relationship(
        order_by="AlbaranLineBaseOrm.line_index",
        viewonly=True,
    )


class AlbaranLineBaseOrm(Base):
    __tablename__ = "albaran_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("albaran_documents.id"),
        nullable=False,
        index=True,
    )
    provider_origin: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    line_index: Mapped[int] = mapped_column(Integer, nullable=False)
    external_line_id: Mapped[str | None] = mapped_column(String(64))
    cabecera_id: Mapped[str | None] = mapped_column(String(64))
    codigo: Mapped[str | None] = mapped_column(String(64))
    cantidad: Mapped[float | None] = mapped_column(Float)
    concepto: Mapped[str | None] = mapped_column(Text)
    precio: Mapped[float | None] = mapped_column(Float)
    descuento: Mapped[float | None] = mapped_column(Float)
    precio_neto: Mapped[float | None] = mapped_column(Float)
    codigo_imputacion: Mapped[str | None] = mapped_column(String(128))
    confianza_pct: Mapped[float | None] = mapped_column(Float)
