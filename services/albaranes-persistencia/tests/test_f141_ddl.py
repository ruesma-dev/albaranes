# tests/test_f141_ddl.py
"""F-141 · design §2 (T2) · DDL de sv3: la tabla de vínculos y la marca de baja.

- Nueva ``albaran_documento_contratos`` (documento ↔ contrato), con las dos FK
  en ``ON DELETE CASCADE``, PK (``document_id``, ``contrato_id``) e índice por
  ``contrato_id``.
- Columna nueva ``albaran_contrato_lines_merge.baja_en_sigrid_utc`` (D9).
- ``SCHEMA_VERSION`` 3 y el espejo en ``_ensure_compatible_schema``.
- Los índices únicos GLOBALES (``uq_contratos_sigrid_ide``,
  ``uq_contratos_identidad``, ``uq_contrato_lineas_sigrid_ide``) NO van en el
  arranque de la fase 1: fallarían con las copias. Los crea la migración.

Sin BBDD real: SQLite en memoria para el ORM y el texto de las sentencias.
"""
from __future__ import annotations

import inspect
import re

from sqlalchemy import create_engine, inspect as sa_inspect

UNICOS_GLOBALES = (
    "uq_contratos_sigrid_ide", "uq_contratos_identidad", "uq_contrato_lineas_sigrid_ide",
)


def _normalizar(sql: str) -> str:
    return re.sub(r"\s+", " ", sql).strip()


def test_f141_t2_el_orm_crea_la_tabla_de_vinculos_y_la_columna_en_sqlite():
    from infrastructure.database.orm_models import Base
    import infrastructure.database.orm_contrato_models  # noqa: F401  (registra)

    motor = create_engine("sqlite://")
    Base.metadata.create_all(motor)
    insp = sa_inspect(motor)
    columnas = {c["name"]: c for c in insp.get_columns("albaran_documento_contratos")}
    assert set(columnas) == {"document_id", "contrato_id", "vinculado_at_utc"}
    assert columnas["vinculado_at_utc"]["nullable"] is False
    assert insp.get_pk_constraint("albaran_documento_contratos")["constrained_columns"] == [
        "document_id", "contrato_id",
    ]
    fks = {
        fk["referred_table"]: fk for fk in insp.get_foreign_keys("albaran_documento_contratos")
    }
    assert fks["albaran_documents_merge"]["constrained_columns"] == ["document_id"]
    assert fks["albaran_documents_merge"]["options"].get("ondelete") == "CASCADE"
    assert fks["albaran_contratos_merge"]["constrained_columns"] == ["contrato_id"]
    assert fks["albaran_contratos_merge"]["options"].get("ondelete") == "CASCADE"
    indices = {i["name"]: i["column_names"] for i in insp.get_indexes("albaran_documento_contratos")}
    assert ["contrato_id"] in indices.values()
    lineas = {c["name"] for c in insp.get_columns("albaran_contrato_lines_merge")}
    assert "baja_en_sigrid_utc" in lineas


def test_f141_t2_schema_contribution_v3_con_la_tabla_y_la_columna():
    from infrastructure.database import schema_contribution as sc

    assert sc.SCHEMA_VERSION == 3
    sentencias = [_normalizar(sql) for _, sql in sc.get_ddl_statements()]
    assert any(
        s.startswith("CREATE TABLE IF NOT EXISTS albaran_documento_contratos (")
        for s in sentencias
    )
    assert (
        "ALTER TABLE albaran_contrato_lines_merge "
        "ADD COLUMN IF NOT EXISTS baja_en_sigrid_utc VARCHAR(64)"
    ) in sentencias
    assert "albaran_documento_contratos" in sc.get_owned_table_names()
    # La tabla de vínculos se crea después de las dos a las que apunta.
    orden = [s for s in sentencias if s.startswith("CREATE TABLE")]
    pos = {s.split()[5]: i for i, s in enumerate(orden)}
    assert pos["albaran_documento_contratos"] > pos["albaran_contratos_merge"]
    assert pos["albaran_documento_contratos"] > pos["albaran_documents_merge"]


def test_f141_t2_el_arranque_no_crea_los_indices_unicos_globales():
    from infrastructure.database import schema_contribution as sc
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository,
    )

    texto = " ".join(sql for _, sql in sc.get_ddl_statements())
    texto += inspect.getsource(SqlAlchemyAlbaranRepository._ensure_compatible_schema)
    for nombre in UNICOS_GLOBALES:
        assert nombre not in texto, nombre


def test_f141_t2_espejo_en_ensure_compatible_schema():
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository,
    )

    fuente = _normalizar(inspect.getsource(SqlAlchemyAlbaranRepository._ensure_compatible_schema))
    assert (
        '"ALTER TABLE albaran_contrato_lines_merge " '
        '"ADD COLUMN IF NOT EXISTS baja_en_sigrid_utc VARCHAR(64)"'
    ) in fuente
