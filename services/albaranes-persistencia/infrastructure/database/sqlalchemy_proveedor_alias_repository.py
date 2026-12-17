# infrastructure/database/sqlalchemy_proveedor_alias_repository.py
"""Lectura de ``proveedor_alias`` para la búsqueda del contrato (F-142 · R19).

Lee los pares en los que el CIF (normalizado) está en cualquiera de las dos
columnas y devuelve sus alias directos con la regla pura de comun. Solo
lectura: los pares los escribe sv4 (pestaña «Alias») y la semilla, el DDL.
"""
from __future__ import annotations

from sqlalchemy import text

from infrastructure.database.session_factory import SessionFactory
from ruesma_comun.proveedores import alias_de, normalizar_cif

_SQL_PARES = (
    "SELECT cif, cif_alias FROM proveedor_alias "
    "WHERE cif = :c OR cif_alias = :c"
)


class SqlAlchemyProveedorAliasRepository:
    """Implementa ``ProveedorAliasPort`` sobre la BBDD ``albaranes``."""

    def __init__(self, session_factory: SessionFactory) -> None:
        self._session_factory = session_factory

    def alias_de(self, cif: str | None) -> list[str]:
        """Alias directos de ``cif``; lista vacía sin CIF o sin pares.

        Un fallo de BBDD se propaga: lo decide el servicio (R12).
        """
        normalizado = normalizar_cif(cif)
        if not normalizado:
            return []
        with self._session_factory.create_session() as session:
            filas = session.execute(text(_SQL_PARES), {"c": normalizado}).all()
        return alias_de(normalizado, [(fila[0], fila[1]) for fila in filas])
