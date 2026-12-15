# tests/test_f142_repositorio.py
"""F-142 · R18, R19 (T3) y R8, R15 (T4) · tabla ``proveedor_alias`` y merge.

- R18: DDL idempotente de ``proveedor_alias`` en ``_PHASE2_DDL`` y semilla
  B83814855 ~ B84200617 SOLO cuando la tabla no existía en ese arranque
  (D14): quitar el alias no lo resucita.
- R19: el repositorio de alias lee los pares por cualquiera de las dos
  columnas y devuelve ``alias_de`` sobre ellos.
- R8: ``aplicar_alias_proveedor`` escribe CIF, nombre, origen ``alias``,
  motivo y nota en una transacción, sin tocar ``review_required``.
- R15: la depuración de motivos retira ``proveedor_alias:`` (y su nota)
  cuando el CIF del merge ya no es el aplicado.

SQLite en un fichero temporal: el SQL es el real del repositorio.
"""
from __future__ import annotations

import json

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

ARIDOS, CORREDOR = "B83814855", "B84200617"


class _Fabrica:
    generation = 1

    def __init__(self, engine) -> None:
        self.engine = engine

    def ensure_database_and_engine(self):
        return None

    def create_session(self):
        return Session(self.engine)


def _sentencias_alias() -> list[str]:
    from infrastructure.database.phase2_ddl import _PHASE2_DDL

    return [s for s in _PHASE2_DDL if "proveedor_alias" in s]


@pytest.fixture()
def fabrica_alias(tmp_path, monkeypatch):
    """Fábrica sobre SQLite con ``_PHASE2_DDL`` reducido a lo de alias.

    SQLite no admite ``ADD COLUMN IF NOT EXISTS``: el resto del DDL de fase 2
    se prueba en sus propias features; aquí, el orden real de
    ``apply_phase2_ddl`` con las sentencias de esta tabla.
    """
    from infrastructure.database import phase2_ddl

    monkeypatch.setattr(phase2_ddl, "_PHASE2_DDL", tuple(_sentencias_alias()))
    engine = create_engine(f"sqlite:///{tmp_path / 'f142.db'}")
    return _Fabrica(engine)


def _pares(engine) -> list[tuple]:
    with engine.connect() as con:
        return [tuple(r) for r in con.execute(text(
            "SELECT cif, cif_alias, nombre, nombre_alias, creado_por FROM proveedor_alias "
            "ORDER BY cif, cif_alias"
        ))]


# ------------------------------------------------------------------ #
# R18 · DDL y semilla
# ------------------------------------------------------------------ #
def test_f142_r18_ddl_crea_la_tabla_con_las_columnas_del_diseno():
    import re

    creates = [s for s in _sentencias_alias() if s.lstrip().startswith("CREATE TABLE")]
    assert len(creates) == 1
    sql = re.sub(r"\s+", " ", creates[0]).strip()
    assert sql == (
        "CREATE TABLE IF NOT EXISTS proveedor_alias ("
        "cif VARCHAR(64) NOT NULL, cif_alias VARCHAR(64) NOT NULL, "
        "nombre VARCHAR(255), nombre_alias VARCHAR(255), "
        "creado_por VARCHAR(255), creado_at_utc VARCHAR(64) NOT NULL, "
        "PRIMARY KEY (cif, cif_alias), CHECK (cif <> cif_alias))"
    )
    for prohibido in ("DROP", "RENAME", "DELETE FROM", "UPDATE ", "ALTER TABLE", "INSERT"):
        assert prohibido not in sql.upper(), prohibido


def test_f142_r18_va_al_final_tras_albaran_altas_sigrid():
    from infrastructure.database.phase2_ddl import _PHASE2_DDL

    indice_alias = next(i for i, s in enumerate(_PHASE2_DDL) if "proveedor_alias" in s)
    indice_altas = max(i for i, s in enumerate(_PHASE2_DDL) if "albaran_altas_sigrid" in s)
    assert indice_alias > indice_altas


def test_f142_r18_semilla_es_el_par_canonico_de_corredor():
    from infrastructure.database.phase2_ddl import SEMILLA_PROVEEDOR_ALIAS
    from ruesma_comun.proveedores import par_canonico

    assert SEMILLA_PROVEEDOR_ALIAS == (
        (ARIDOS, "HORMIGONES Y ARIDOS CORREDOR, S.L.", CORREDOR, "HORMIGONES DEL CORREDOR, S.L."),
    )
    for cif, _, cif_alias, _ in SEMILLA_PROVEEDOR_ALIAS:
        assert par_canonico(cif_alias, cif) == (cif, cif_alias)


def test_f142_r18_primer_arranque_crea_la_tabla_con_la_semilla(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    assert not inspect(fabrica_alias.engine).has_table("proveedor_alias")
    apply_phase2_ddl(fabrica_alias)

    assert _pares(fabrica_alias.engine) == [(
        ARIDOS, CORREDOR, "HORMIGONES Y ARIDOS CORREDOR, S.L.",
        "HORMIGONES DEL CORREDOR, S.L.", "semilla F-142",
    )]
    with fabrica_alias.engine.connect() as con:
        fecha = con.execute(text("SELECT creado_at_utc FROM proveedor_alias")).scalar()
    assert fecha and fecha.startswith("20") and "T" in fecha


def test_f142_r18_dos_arranques_no_fallan_ni_duplican(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    apply_phase2_ddl(fabrica_alias)
    apply_phase2_ddl(fabrica_alias)
    assert len(_pares(fabrica_alias.engine)) == 1


def test_f142_r18_quitar_la_semilla_no_la_resucita(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    apply_phase2_ddl(fabrica_alias)
    with fabrica_alias.engine.begin() as con:
        con.execute(text("DELETE FROM proveedor_alias"))
    apply_phase2_ddl(fabrica_alias)
    assert _pares(fabrica_alias.engine) == []


def test_f142_r18_con_la_tabla_ya_creada_no_siembra(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    with fabrica_alias.engine.begin() as con:
        con.execute(text(_sentencias_alias()[0]))
    apply_phase2_ddl(fabrica_alias)
    assert _pares(fabrica_alias.engine) == []


def test_f142_r18_el_check_impide_un_par_consigo_mismo(fabrica_alias):
    from sqlalchemy.exc import IntegrityError

    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    apply_phase2_ddl(fabrica_alias)
    with pytest.raises(IntegrityError):
        with fabrica_alias.engine.begin() as con:
            con.execute(text(
                "INSERT INTO proveedor_alias (cif, cif_alias, creado_at_utc) "
                "VALUES ('B1', 'B1', 'x')"
            ))


def test_f142_r18_schema_contribution_documenta_la_tabla():
    import infrastructure.database.schema_contribution as contribucion

    assert "proveedor_alias" in (contribucion.__doc__ or "")


# ------------------------------------------------------------------ #
# R19 · repositorio de alias
# ------------------------------------------------------------------ #
@pytest.fixture()
def repo_alias(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl
    from infrastructure.database.sqlalchemy_proveedor_alias_repository import (
        SqlAlchemyProveedorAliasRepository,
    )

    apply_phase2_ddl(fabrica_alias)
    with fabrica_alias.engine.begin() as con:
        con.execute(text(
            "INSERT INTO proveedor_alias (cif, cif_alias, creado_at_utc) VALUES "
            "('B10000001', 'B20000002', 'x'), ('B20000002', 'B30000003', 'x'), "
            "('A81873903', 'B10000001', 'x')"
        ))
    return SqlAlchemyProveedorAliasRepository(fabrica_alias)


def test_f142_r19_lee_por_los_dos_lados_del_par(repo_alias):
    assert repo_alias.alias_de(ARIDOS) == [CORREDOR]
    assert repo_alias.alias_de(CORREDOR) == [ARIDOS]


def test_f142_r19_normaliza_el_cif_y_no_encadena(repo_alias):
    assert repo_alias.alias_de(" es-b10000001 ") == ["B20000002"]
    assert repo_alias.alias_de("B20000002") == ["B10000001", "B30000003"]


def test_f142_r19_sin_pares_o_cif_vacio_lista_vacia(repo_alias):
    assert repo_alias.alias_de("B99999999") == []
    assert repo_alias.alias_de("") == []
    assert repo_alias.alias_de(None) == []


def test_f142_r19_cumple_el_puerto():
    import inspect as ins

    from domain.ports.proveedor_alias_port import ProveedorAliasPort
    from infrastructure.database.sqlalchemy_proveedor_alias_repository import (
        SqlAlchemyProveedorAliasRepository,
    )

    assert list(ins.signature(ProveedorAliasPort.alias_de).parameters) == ["self", "cif"]
    assert list(ins.signature(SqlAlchemyProveedorAliasRepository.alias_de).parameters) == [
        "self", "cif",
    ]
