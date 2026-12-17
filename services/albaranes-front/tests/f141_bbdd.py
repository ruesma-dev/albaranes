# tests/f141_bbdd.py
"""F-141 · BBDD SQLite de la ficha con el contrato único (design §10).

Sobre ``f065_bbdd.construir()`` (el albarán de METALFIRE, ``DOC``):

- el contrato 1 (``CTSU25/0359``, B12345678, obra 0404) es el contrato único:
  lo comparten ``DOC`` (copia con su ``document_id`` y vínculo) y
  ``DOC_AJENO`` (solo vínculo), como el caso 12781;
- sus líneas, en el orden de Sigrid (``linea``): 502 (1), 503 (2), 501 (3),
  505 (4, igual que la 501 en todo salvo el ``ctrpro``), y la 504 de baja;
- el contrato 2 tiene el MISMO código pero es de otro proveedor (su línea
  511): en Sigrid hay códigos repetidos;
- ``DOC_SIN`` selecciona el código pero no tiene contrato (R16);
- ``DOC_OTRA_OBRA`` selecciona el código y es de otra obra (R17, F-115 R12).

Sin red ni BBDD real.
"""
from __future__ import annotations

from f053_sv4_bbdd import _merge
from f065_bbdd import CONTRATO, DOC, DOC_AJENO, construir
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

DOC_SIN = "f141-doc-0000-0000-000000000001"
DOC_OTRA_OBRA = "f141-doc-0000-0000-000000000002"
#: El albarán (no cargado) del que es copia el contrato 2, de otro proveedor.
DOC_OTRO_PROVEEDOR = "f141-doc-0000-0000-000000000003"
CIF = "B12345678"
OBRA = "0404"
BAJA = "2026-12-15T00:00:00+00:00"

#: Las líneas que ofrece la ficha de ``DOC`` (R12, R13): sin la de baja ni las
#: del otro contrato del mismo código, en el orden de Sigrid.
OFRECIDAS = [502, 503, 501, 505]


def _ddl_f141(s: Session) -> None:
    """La tabla de vínculos y la marca de baja, si el ORM de sv4 aún no las
    crea (T11 las añade al ORM y al DDL defensivo)."""
    s.execute(text(
        "CREATE TABLE IF NOT EXISTS albaran_documento_contratos ("
        "document_id VARCHAR(64) NOT NULL, contrato_id INTEGER NOT NULL, "
        "vinculado_at_utc VARCHAR(64) NOT NULL, PRIMARY KEY (document_id, contrato_id))"))
    columnas = {c["name"] for c in inspect(s.connection()).get_columns(
        "albaran_contrato_lines_merge")}
    if "baja_en_sigrid_utc" not in columnas:
        s.execute(text(
            "ALTER TABLE albaran_contrato_lines_merge ADD COLUMN baja_en_sigrid_utc VARCHAR(64)"))


def _linea_contrato(s: Session, lid: int, cid: int, pos: int | None, desc: str,
                    partida: str | None, ide: int, *, baja: str | None = None,
                    precio: float | None = 115.0) -> None:
    s.execute(text(
        "INSERT INTO albaran_contrato_lines_merge (id, contrato_id, codigo_contrato, "
        "codigo_producto, descripcion_linea, unidad_medida, precio_unitario, codigo_partida, "
        "descripcion_partida, uds, pendiente_servir, linea, fetched_at_utc, sigrid_ide, "
        "baja_en_sigrid_utc) VALUES (:id, :cid, :c, 'PCF', :d, 'UD', :pu, :p, :dp, 20.0, "
        "12.0, :pos, 't', :ide, :b)"),
        {"id": lid, "cid": cid, "c": CONTRATO, "d": desc, "pu": precio, "p": partida,
         "dp": "CARPINTERIA METALICA" if partida else None, "pos": pos, "ide": ide,
         "b": baja})


def vincular(motor, document_id: str, contrato_id: int) -> None:
    with Session(motor) as s:
        s.execute(text(
            "INSERT INTO albaran_documento_contratos (document_id, contrato_id, "
            "vinculado_at_utc) VALUES (:d, :c, 't')"), {"d": document_id, "c": contrato_id})
        s.commit()


def construir_f141(**kwargs):
    """El motor de ``f065_bbdd.construir`` con el contrato único (ver módulo)."""
    motor = construir(**kwargs)
    with Session(motor) as s:
        _ddl_f141(s)
        s.execute(text(
            "UPDATE albaran_contratos_merge SET cif_proveedor = :cif, codigo_obra = :o "
            "WHERE id = 1"), {"cif": CIF, "o": OBRA})
        for lid, pos, partida in ((501, 3, "01.01"), (502, 1, "01.02"), (503, 2, "01.03")):
            s.execute(text(
                "UPDATE albaran_contrato_lines_merge SET linea = :pos, uds = 20.0, "
                "pendiente_servir = 12.0, descripcion_partida = 'CARPINTERIA METALICA' "
                "WHERE id = :id"), {"pos": pos, "id": lid})
        _linea_contrato(s, 504, 1, 5, "PUERTA DESCATALOGADA", "01.04", 900504, baja=BAJA)
        _linea_contrato(s, 505, 1, 4, "PUERTA CORTAFUEGOS EI2-60", "01.01", 900505)
        s.execute(text(
            "INSERT INTO albaran_contratos_merge (id, document_id, codigo_contrato, "
            "cif_proveedor, codigo_obra, fetched_at_utc) VALUES "
            "(2, :d, :c, 'A99999999', '0100', 't')"), {"d": DOC_OTRO_PROVEEDOR, "c": CONTRATO})
        _linea_contrato(s, 511, 2, 1, "LINEA DE OTRO PROVEEDOR", "09.09", 900511)
        for doc in (DOC, DOC_AJENO):
            s.execute(text(
                "INSERT INTO albaran_documento_contratos (document_id, contrato_id, "
                "vinculado_at_utc) VALUES (:d, 1, 't')"), {"d": doc})
        _merge(s, DOC_SIN, selected_contrato_codigo=CONTRATO)
        _merge(s, DOC_OTRA_OBRA, selected_contrato_codigo=CONTRATO, obra_codigo="9999")
        s.commit()
    return motor
