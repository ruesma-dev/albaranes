# tests/f142_bbdd.py
"""F-142 · BBDD SQLite para la pestaña «Alias» de sv4.

- ``proveedor_alias`` con el DDL EXACTO de sv3 (dueño de la tabla), leído
  del propio ``phase2_ddl.py`` de sv3 con ``ast``: si sv3 cambia la tabla, este
  doble cambia con ella (sin importar el paquete de sv3, que choca de nombre
  con el de sv4).
- ``albaran_documents_merge`` (lo que lee la sugerencia) y ``undo_log`` (la
  forma de ``review_repository._ensure_undo_table``).
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

_PHASE2_SV3 = (
    Path(__file__).resolve().parents[2]
    / "albaranes-persistencia" / "infrastructure" / "database" / "phase2_ddl.py"
)


def ddl_proveedor_alias() -> str:
    """El ``CREATE TABLE`` de ``proveedor_alias`` de ``_PHASE2_DDL`` de sv3."""
    arbol = ast.parse(_PHASE2_SV3.read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.AnnAssign) and getattr(nodo.target, "id", "") == "_PHASE2_DDL":
            sentencias = ast.literal_eval(nodo.value)
            return next(s for s in sentencias if "proveedor_alias" in s)
    raise AssertionError("sv3 no declara _PHASE2_DDL")


class Fabrica:
    """``SessionFactory`` mínima sobre un engine."""

    def __init__(self, engine) -> None:
        self.engine = engine

    def create_session(self):
        return Session(self.engine)


def bbdd(tmp_path, *, con_alias: bool = True, con_undo: bool = True):
    engine = create_engine(f"sqlite:///{tmp_path / 'f142_sv4.db'}")
    with engine.begin() as con:
        con.execute(text(
            "CREATE TABLE albaran_documents_merge (id TEXT PRIMARY KEY, proveedor_cif TEXT, "
            "proveedor_nombre TEXT, obra_codigo TEXT, is_active BOOLEAN NOT NULL DEFAULT 1)"
        ))
        if con_alias:
            con.execute(text(ddl_proveedor_alias()))
        if con_undo:
            con.execute(text(
                "CREATE TABLE undo_log (id INTEGER PRIMARY KEY, created_at_utc VARCHAR(40) NOT NULL, "
                "action VARCHAR(40) NOT NULL, description TEXT NOT NULL, payload TEXT NOT NULL, "
                "undone BOOLEAN NOT NULL DEFAULT 0, actor VARCHAR(120), document_id VARCHAR(64))"
            ))
    return engine, Fabrica(engine)


def merge(engine, doc: str, cif: str | None, nombre: str | None, obra: str = "0711",
          *, activo: bool = True) -> None:
    with engine.begin() as con:
        con.execute(text(
            "INSERT INTO albaran_documents_merge VALUES (:d, :c, :n, :o, :a)"
        ), {"d": doc, "c": cif, "n": nombre, "o": obra, "a": activo})


def guardar(engine, doc: str, cif_antes: str | None, nombre_antes: str | None = None,
            *, accion: str = "guardar") -> None:
    """Una entrada de deshacer como la de ``ReviewService._guardar_y_aprobar``."""
    payload = {
        "restore": [{"table": "albaran_documents_merge", "values": {
            "id": doc, "proveedor_cif": cif_antes, "proveedor_nombre": nombre_antes,
        }}],
        "reinsert": [], "delete_created": [],
    }
    with engine.begin() as con:
        con.execute(text(
            "INSERT INTO undo_log (created_at_utc, action, description, payload, undone, "
            "actor, document_id) VALUES ('2026-12-01T00:00:00', :a, 'Guardar cabecera', :p, 0, "
            "'x', :d)"
        ), {"a": accion, "p": json.dumps(payload), "d": doc})


def alias(engine, cif: str, cif_alias: str, *, nombre=None, nombre_alias=None,
          creado_por="ana@ruesma.es") -> None:
    with engine.begin() as con:
        con.execute(text(
            "INSERT INTO proveedor_alias (cif, cif_alias, nombre, nombre_alias, creado_por, "
            "creado_at_utc) VALUES (:a, :b, :na, :nb, :p, '2026-12-15T10:00:00+00:00')"
        ), {"a": cif, "b": cif_alias, "na": nombre, "nb": nombre_alias, "p": creado_por})


def pares(engine) -> list[tuple]:
    with engine.connect() as con:
        return [tuple(r) for r in con.execute(text(
            "SELECT cif, cif_alias, nombre, nombre_alias, creado_por FROM proveedor_alias "
            "ORDER BY cif, cif_alias"
        ))]
