# tests/f141_bbdd.py
"""F-141 · BBDD SQLite de sv3 para el contrato único (design §10).

Tablas del ORM de sv3 (incluida la de vínculos de T2) más las columnas que el
DDL idempotente añade al merge (``selected_contrato_codigo``, ``review_notes``)
y una ``albaran_line_valuations`` mínima (de sv6) para las filas casadas.
Sin red ni BBDD real: un fichero SQLite por test, con ``PRAGMA foreign_keys=ON``.

El caso es el del fallo del 2026-12-15 (Grúas Sánchez nº 12781, obra 0726,
contrato ``CTSB26/0844``), con datos inventados: ni precios ni CIF reales.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session

CIF = "B00000844"
OBRA = "0726"
CODIGO = "CTSB26/0844"
CTR_IDE = 8440

DDL_EXTRA = (
    "ALTER TABLE albaran_documents_merge ADD COLUMN selected_contrato_codigo VARCHAR(64)",
    "ALTER TABLE albaran_documents_merge ADD COLUMN selected_contrato_origen VARCHAR(32)",
    "ALTER TABLE albaran_documents_merge ADD COLUMN review_notes TEXT",
    # De sv6 (dueño): lo justo para las filas casadas.
    # (H3 de la review 1) Con la FK de producción: ``SET NULL`` al borrar la línea.
    "CREATE TABLE albaran_line_valuations (id INTEGER PRIMARY KEY, "
    "valuation_id TEXT, matched_contrato_line_id INTEGER "
    "REFERENCES albaran_contrato_lines_merge(id) ON DELETE SET NULL, "
    "precio_unitario_final REAL, importe_calculado REAL)",
)


class Fabrica:
    """``SessionFactory`` mínima sobre un motor SQLite."""

    generation = 1

    def __init__(self, engine) -> None:
        self.engine = engine

    def ensure_database_and_engine(self) -> None:
        return None

    def create_session(self) -> Session:
        return Session(self.engine)


def motor(tmp_path) -> Any:
    from infrastructure.database.orm_models import Base
    import infrastructure.database.orm_contrato_models  # noqa: F401  (registra)

    engine = create_engine(f"sqlite:///{tmp_path / 'f141.db'}")

    # (H3 de la review 1) Claves ajenas activas en cada conexión, como en
    # PostgreSQL: el CASCADE de los vínculos y de las líneas y el SET NULL de
    # ``matched_contrato_line_id`` se ejercen de verdad.
    # (O1 de la review 2) DDL transaccional, como en PostgreSQL: pysqlite no
    # abre transacción con un ``CREATE TABLE`` y lo confirma solo, así que un
    # ``--dry-run`` dejaba las tablas f141_respaldo_*. La receta de SQLAlchemy:
    # sin el BEGIN implícito del driver y con un BEGIN explícito.
    @event.listens_for(engine, "connect")
    def _claves_ajenas(dbapi, _registro) -> None:
        dbapi.isolation_level = None
        dbapi.execute("PRAGMA foreign_keys=ON")

    @event.listens_for(engine, "begin")
    def _begin(con) -> None:
        con.exec_driver_sql("BEGIN")

    Base.metadata.create_all(engine)
    with engine.begin() as con:
        for ddl in DDL_EXTRA:
            con.execute(text(ddl))
    return engine


def repositorio(engine):
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository,
    )

    repo = SqlAlchemyAlbaranRepository(Fabrica(engine))  # type: ignore[arg-type]
    repo._initialized_generation = 1  # sin el DDL de PostgreSQL
    return repo


def merge(engine, document_id: str, *, sha: str | None = None, cif: str = CIF,
          obra: str = OBRA, seleccion: str | None = CODIGO) -> None:
    with engine.begin() as con:
        con.execute(text(
            "INSERT INTO albaran_documents_merge (id, provider_origin, source_filename, "
            "source_mime_type, source_sha256, prompt_key, schema_name, model_name, "
            "proveedor_cif, obra_codigo, raw_extraction_json, created_at_utc, is_active, "
            "selected_contrato_codigo) VALUES (:id, 'merge', 'a.pdf', 'application/pdf', "
            ":sha, 'p', 's', 'm', :cif, :obra, '{}', 't', 1, :sel)"),
            {"id": document_id, "sha": sha or f"sha-{document_id}", "cif": cif,
             "obra": obra, "sel": seleccion})


def linea(ide: int | None, *, precio: float | None = 10.0, descripcion: str = "LINEA",
          partida: str | None = "01.01", unidad: str | None = "UD", uds: float | None = 5.0,
          pdte: float | None = 5.0, pos: int | None = None, codigo: str = CODIGO):
    from domain.models.contrato_models import ContratoLineFromSigrid

    return ContratoLineFromSigrid(
        codigo_contrato=codigo, linea=pos, numero_linea=None, codigo_producto="P",
        codigo_alternativo=None, unidad_medida=unidad, descripcion_linea=descripcion,
        uds=uds, cantidad_servida=None, cantidad_facturada=None, pendiente_servir=pdte,
        precio_unitario=precio, precio_bruto=None, descuentos=None, importe_linea=None,
        cuota_iva=None, doc_origen=None, codigo_partida=partida,
        descripcion_partida="PARTIDA", sigrid_ide=ide,
    )


def contrato(lineas=(), *, ide: int | None = CTR_IDE, codigo: str = CODIGO,
             cif: str | None = CIF, obra: str | None = OBRA, nombre: str = "GRUAS",
             gra: int | None = None, rel: str | None = None, url: str | None = None):
    from domain.models.contrato_models import ContratoEnrichmentResult

    return ContratoEnrichmentResult(
        codigo_contrato=codigo, nombre_contrato=nombre, fecha_alta_contrato=20260101,
        fecha_contrato=20260101, vigencia_desde=20260101, vigencia_hasta=20261231,
        importe_total=None, cif_proveedor=cif, nombre_proveedor="GRUAS SANCHEZ",
        codigo_obra=obra, nombre_obra="OBRA", gra_rep_ide=gra,
        pdf_sharepoint_relative_path=rel, pdf_sharepoint_web_url=url,
        sigrid_ide=ide, lines=list(lineas),
    )


def consulta(engine, sql: str, **parametros: Any) -> list[dict[str, Any]]:
    with engine.connect() as con:
        return [dict(r) for r in con.execute(text(sql), parametros).mappings().all()]


def ejecutar(engine, sql: str, **parametros: Any) -> None:
    with engine.begin() as con:
        con.execute(text(sql), parametros)


def contratos(engine) -> list[dict[str, Any]]:
    return consulta(engine, "SELECT * FROM albaran_contratos_merge ORDER BY id")


def lineas(engine) -> list[dict[str, Any]]:
    return consulta(engine, "SELECT * FROM albaran_contrato_lines_merge ORDER BY id")


def vinculos(engine) -> list[tuple[str, int]]:
    return [
        (r["document_id"], r["contrato_id"])
        for r in consulta(engine, "SELECT document_id, contrato_id FROM "
                                  "albaran_documento_contratos ORDER BY document_id, contrato_id")
    ]
