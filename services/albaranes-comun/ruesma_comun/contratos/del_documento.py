# ruesma_comun/contratos/del_documento.py
"""«Los contratos del documento», en un solo sitio (F-141, R10 y R11).

Desde F-141 un contrato de Sigrid es UNA fila de ``albaran_contratos_merge``
y el albarán lo referencia con un VÍNCULO (``albaran_documento_contratos``).
Hasta la fase 3 conviven las COPIAS de antes de la migración: cabeceras con
su ``document_id``. Esta lectura une las dos vías (R11), así que vale antes,
durante y después de la migración.

La usan sv3 (al enriquecer), sv4 (la ficha y sus escrituras) y sv5 (el
contexto de la IA). ``conexion`` es una ``Session`` o una ``Connection`` de
SQLAlchemy: las dos tienen ``execute``. SQL portable (PostgreSQL y SQLite).
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import text

#: Ids de los contratos del documento: los vinculados y, hasta la fase 3, las
#: copias con su ``document_id`` (R11). ``UNION`` quita los repetidos.
SQL_IDS_CONTRATOS_DEL_DOCUMENTO = (
    "SELECT contrato_id FROM albaran_documento_contratos WHERE document_id = :doc "
    "UNION SELECT id FROM albaran_contratos_merge WHERE document_id = :doc"
)

_SQL_CONTRATO_DEL_DOCUMENTO = (
    "SELECT MAX(id) FROM albaran_contratos_merge "
    "WHERE codigo_contrato = :codigo AND id IN ("
    + SQL_IDS_CONTRATOS_DEL_DOCUMENTO
    + ")"
)


def ids_contratos_del_documento(conexion: Any, document_id: str) -> list[int]:
    """Ids de los contratos del documento, de menor a mayor."""
    filas = conexion.execute(
        text(SQL_IDS_CONTRATOS_DEL_DOCUMENTO), {"doc": document_id},
    ).all()
    return sorted(int(fila[0]) for fila in filas)


def contrato_del_documento(
    conexion: Any, document_id: str, codigo: str | None,
) -> int | None:
    """Id del contrato del documento con ese código (R10).

    Si hay varios con el mismo código, el de mayor ``id``. Sin código, o sin
    ninguno con ese código, ``None``.
    """
    if not codigo:
        return None
    valor = conexion.execute(
        text(_SQL_CONTRATO_DEL_DOCUMENTO), {"doc": document_id, "codigo": codigo},
    ).scalar()
    return None if valor is None else int(valor)
