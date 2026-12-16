# infrastructure/database/proveedor_alias_repository.py
"""SQL de la pestaña «Alias» (F-142 · R20–R28), sin ORM.

La tabla ``proveedor_alias`` la crea sv3 (dueño del esquema, con la semilla);
sv4 la lee y la escribe, como ``albaran_altas_sigrid`` con sv9. Si sv4 llega
antes que sv3, la tabla no existe: se traduce a ``TablaAliasInexistente``
(R24) en vez de un 500. Las sugerencias leen ``undo_log`` y el merge, en solo
lectura (R25, R26).
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError, ProgrammingError

from domain.models.alias_models import (
    AliasInexistente,
    AliasYaExiste,
    ParAlias,
    TablaAliasInexistente,
)

_TABLA = "proveedor_alias"

_SQL_LISTAR = (
    "SELECT cif, cif_alias, nombre, nombre_alias, creado_por, creado_at_utc "
    "FROM proveedor_alias ORDER BY cif, cif_alias"
)
_SQL_EXISTE = (
    "SELECT 1 FROM proveedor_alias WHERE (cif = :a AND cif_alias = :b) "
    "OR (cif = :b AND cif_alias = :a)"
)
_SQL_INSERTAR = (
    "INSERT INTO proveedor_alias "
    "(cif, cif_alias, nombre, nombre_alias, creado_por, creado_at_utc) "
    "VALUES (:cif, :cif_alias, :nombre, :nombre_alias, :creado_por, :creado_at_utc)"
)
_SQL_BORRAR = (
    "DELETE FROM proveedor_alias WHERE (cif = :a AND cif_alias = :b) "
    "OR (cif = :b AND cif_alias = :a)"
)
#: (R25) Cambios de proveedor hechos a mano: el CIF anterior va en la
#: instantánea ``restore`` del «Guardar» y el actual en el merge activo.
_SQL_CAMBIOS = (
    "SELECT u.document_id, u.payload, m.proveedor_cif, m.proveedor_nombre, "
    "m.obra_codigo FROM undo_log u JOIN albaran_documents_merge m "
    "ON m.id = u.document_id WHERE u.action = 'guardar' AND m.is_active"
)


def _falta_tabla(exc: Exception, tabla: str) -> bool:
    """¿El error es que ``tabla`` no existe? (PG: ``relation … does not
    exist``; SQLite: ``no such table``). Cualquier otro se propaga."""
    mensaje = str(getattr(exc, "orig", exc)).lower()
    return tabla in mensaje and ("does not exist" in mensaje or "no such table" in mensaje)


class ProveedorAliasRepository:
    """Lectura y escritura de ``proveedor_alias`` con SQL ``text()``."""

    def __init__(self, session_factory: Any) -> None:
        self._session_factory = session_factory

    def _ejecutar(self, funcion):
        try:
            with self._session_factory.create_session() as session:
                return funcion(session)
        except (ProgrammingError, OperationalError) as exc:
            if _falta_tabla(exc, _TABLA):
                raise TablaAliasInexistente(_TABLA) from exc
            raise

    def listar(self) -> list[ParAlias]:
        def _listar(session):
            return [
                ParAlias(*fila) for fila in session.execute(text(_SQL_LISTAR)).all()
            ]
        return self._ejecutar(_listar)

    def existe(self, cif_a: str, cif_b: str) -> bool:
        """¿Está el par, en cualquier orden?"""
        def _existe(session):
            return session.execute(text(_SQL_EXISTE), {"a": cif_a, "b": cif_b}).first() is not None
        return self._ejecutar(_existe)

    def insertar(self, par: ParAlias) -> None:
        """Inserta el par; ``AliasYaExiste`` si choca con la clave."""
        def _insertar(session):
            try:
                session.execute(text(_SQL_INSERTAR), _parametros(par))
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise AliasYaExiste(f"{par.cif}~{par.cif_alias}") from exc
        self._ejecutar(_insertar)

    def sustituir(self, viejo: tuple[str, str], nuevo: ParAlias) -> None:
        """(R28) Borra el viejo e inserta el nuevo en UNA transacción.

        ``AliasInexistente`` si el viejo ya no estaba; ``AliasYaExiste`` si el
        nuevo choca. En los dos casos, nada cambia.
        """
        def _sustituir(session):
            borradas = session.execute(
                text(_SQL_BORRAR), {"a": viejo[0], "b": viejo[1]},
            ).rowcount
            if not borradas:
                session.rollback()
                raise AliasInexistente(f"{viejo[0]}~{viejo[1]}")
            try:
                session.execute(text(_SQL_INSERTAR), _parametros(nuevo))
            except IntegrityError as exc:
                session.rollback()
                raise AliasYaExiste(f"{nuevo.cif}~{nuevo.cif_alias}") from exc
            session.commit()
        self._ejecutar(_sustituir)

    def quitar(self, cif_a: str, cif_b: str) -> bool:
        """Borra el par en cualquier orden; ``False`` si no estaba."""
        def _quitar(session):
            borradas = session.execute(text(_SQL_BORRAR), {"a": cif_a, "b": cif_b}).rowcount
            session.commit()
            return bool(borradas)
        return self._ejecutar(_quitar)

    def cambios_de_proveedor(self) -> list[tuple[Any, ...]]:
        """(R25) Filas (document_id, payload, cif actual, nombre actual, obra)
        de los «Guardar» de albaranes activos. Sin ``undo_log``, vacía."""
        try:
            with self._session_factory.create_session() as session:
                return [tuple(f) for f in session.execute(text(_SQL_CAMBIOS)).all()]
        except (ProgrammingError, OperationalError) as exc:
            if _falta_tabla(exc, "undo_log"):
                return []
            raise


def _parametros(par: ParAlias) -> dict[str, Any]:
    return {
        "cif": par.cif, "cif_alias": par.cif_alias, "nombre": par.nombre,
        "nombre_alias": par.nombre_alias, "creado_por": par.creado_por,
        "creado_at_utc": par.creado_at_utc,
    }
