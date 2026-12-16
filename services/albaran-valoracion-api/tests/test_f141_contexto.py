# tests/test_f141_contexto.py
"""F-141 · R21, R22 · sv5 toma el contrato DEL DOCUMENTO y no pasa las bajas.

- R21 (D12 = a): la cabecera es la del contrato del documento con el código
  seleccionado (``ruesma_comun.contratos.contrato_del_documento``: vínculos y,
  hasta la fase 3, copias). Antes era «la de mayor ``id`` de ese código», que
  podía ser la copia de otro albarán o el contrato de otro proveedor con el
  mismo código (en Sigrid hay 435 repetidos). Si el documento no tiene
  ninguno con ese código (el override), la de mayor ``id`` de ese código con
  el CIF y la obra del documento.
- R22 (D9 = a): las líneas marcadas ``baja_en_sigrid_utc`` no llegan a la IA.

Regla 3 de ARCHITECTURE: sv5 lee con SQL crudo. El SQL se ejecuta tal cual
contra SQLite en un fichero temporal; sin red ni PostgreSQL.
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text

from infrastructure.database.session_factory import SessionFactory
from infrastructure.database.sqlalchemy_valuation_context_repository import (
    SqlAlchemyValuationContextRepository,
)

DOC = "doc-12781"
CODIGO = "CTSB26/0844"
CIF = "B00000844"
OBRA = "0726"

_DDL = (
    "CREATE TABLE albaran_documents_merge (id TEXT PRIMARY KEY, proveedor_cif TEXT, "
    "proveedor_nombre TEXT, obra_codigo TEXT, obra_nombre TEXT, "
    "selected_contrato_codigo TEXT, fecha TEXT, numero_albaran TEXT, tipologia TEXT, "
    "tipologia_confianza_pct REAL, tipologia_motivo TEXT, tipologia_origen TEXT, "
    "tipologia_mixta BOOLEAN, tipologia_secundarias_json TEXT)",
    "CREATE TABLE albaran_lines_merge (id INTEGER PRIMARY KEY, document_id TEXT, "
    "line_index INTEGER, codigo TEXT, concepto TEXT, unidad_medida TEXT, cantidad REAL, "
    "precio REAL, precio_neto REAL, descuento REAL, codigo_imputacion TEXT, "
    "contexto_linea_json TEXT)",
    "CREATE TABLE albaran_contratos_merge (id INTEGER PRIMARY KEY, document_id TEXT, "
    "codigo_contrato TEXT, nombre_contrato TEXT, cif_proveedor TEXT, nombre_proveedor TEXT, "
    "codigo_obra TEXT, nombre_obra TEXT, pdf_sharepoint_relative_path TEXT, "
    "pdf_sharepoint_web_url TEXT, md_sharepoint_relative_path TEXT)",
    "CREATE TABLE albaran_contrato_lines_merge (id INTEGER PRIMARY KEY, contrato_id INTEGER, "
    "linea INTEGER, codigo_contrato TEXT, codigo_producto TEXT, descripcion_linea TEXT, "
    "unidad_medida TEXT, precio_unitario REAL, codigo_partida TEXT, baja_en_sigrid_utc TEXT)",
    "CREATE TABLE albaran_documento_contratos (document_id TEXT, contrato_id INTEGER, "
    "vinculado_at_utc TEXT)",
)


def _bbdd(tmp_path, *, seleccion: str = CODIGO) -> str:
    url = f"sqlite:///{tmp_path / 'f141.db'}"
    engine = create_engine(url)
    with engine.begin() as con:
        for ddl in _DDL:
            con.execute(text(ddl))
        con.execute(text(
            "INSERT INTO albaran_documents_merge (id, proveedor_cif, obra_codigo, "
            "selected_contrato_codigo) VALUES (:d, :cif, :o, :s)"),
            {"d": DOC, "cif": CIF, "o": OBRA, "s": seleccion})
        con.execute(text(
            "INSERT INTO albaran_lines_merge (id, document_id, line_index, concepto, cantidad) "
            "VALUES (1, :d, 1, 'GRUA', 1.0)"), {"d": DOC})
    engine.dispose()
    return url


def _contrato(url, cid, *, codigo=CODIGO, cif=CIF, obra=OBRA, document_id=None,
              vinculo=None, nombre=None) -> None:
    engine = create_engine(url)
    with engine.begin() as con:
        con.execute(text(
            "INSERT INTO albaran_contratos_merge (id, document_id, codigo_contrato, "
            "nombre_contrato, cif_proveedor, codigo_obra) VALUES (:i, :d, :c, :n, :cif, :o)"),
            {"i": cid, "d": document_id, "c": codigo, "n": nombre or f"C{cid}", "cif": cif,
             "o": obra})
        if vinculo:
            con.execute(text(
                "INSERT INTO albaran_documento_contratos VALUES (:d, :i, 't')"),
                {"d": vinculo, "i": cid})
    engine.dispose()


def _linea(url, lid, cid, *, baja=None, pos=1) -> None:
    engine = create_engine(url)
    with engine.begin() as con:
        con.execute(text(
            "INSERT INTO albaran_contrato_lines_merge (id, contrato_id, linea, codigo_contrato, "
            "descripcion_linea, unidad_medida, precio_unitario, baja_en_sigrid_utc) "
            "VALUES (:l, :c, :p, :cod, 'L', 'UD', 1.0, :b)"),
            {"l": lid, "c": cid, "p": pos, "cod": CODIGO, "b": baja})
    engine.dispose()


def _cargar(url, **kwargs):
    return SqlAlchemyValuationContextRepository(SessionFactory(url)).load_context(
        document_id=DOC, **kwargs)


def test_f141_r21_toma_el_contrato_vinculado_al_documento(tmp_path):
    url = _bbdd(tmp_path)
    _contrato(url, 1, vinculo=DOC, nombre="EL DEL ALBARAN")
    _contrato(url, 2, cif="A99999999", obra="0100", nombre="OTRO PROVEEDOR")
    _linea(url, 11, 1)
    _linea(url, 21, 2)
    raw = _cargar(url)
    assert raw.contrato.nombre_contrato == "EL DEL ALBARAN"
    assert [ln.contrato_line_id for ln in raw.lineas_contrato] == [11]


def test_f141_r21_antes_de_migrar_la_copia_del_documento(tmp_path):
    url = _bbdd(tmp_path)
    _contrato(url, 1, document_id=DOC, nombre="COPIA DEL ALBARAN")
    _contrato(url, 2, document_id="otro-doc", nombre="COPIA DE OTRO")
    _linea(url, 11, 1)
    raw = _cargar(url)
    assert raw.contrato.nombre_contrato == "COPIA DEL ALBARAN"


def test_f141_r21_override_sin_contrato_del_documento_usa_cif_y_obra(tmp_path):
    url = _bbdd(tmp_path, seleccion="OTRO/1")
    _contrato(url, 1, codigo="OTRO/1", nombre="DEL PROVEEDOR Y OBRA")
    _contrato(url, 3, codigo="OTRO/1", obra="0999", nombre="OTRA OBRA")
    _contrato(url, 4, codigo="OTRO/1", cif="A99999999", nombre="OTRO PROVEEDOR")
    _contrato(url, 2, codigo="OTRO/1", obra="726", nombre="MISMA OBRA SIN CERO")
    raw = _cargar(url, codigo_contrato_override="OTRO/1")
    assert raw.contrato.nombre_contrato == "MISMA OBRA SIN CERO"
    assert raw.codigo_contrato_seleccionado == "OTRO/1"


def test_f141_r21_sin_ninguno_de_ese_codigo_del_proveedor_y_la_obra_keyerror(tmp_path):
    url = _bbdd(tmp_path)
    _contrato(url, 4, cif="A99999999", nombre="OTRO PROVEEDOR")
    with pytest.raises(KeyError):
        _cargar(url)


def test_f141_r22_las_lineas_de_baja_no_llegan_a_la_ia(tmp_path):
    url = _bbdd(tmp_path)
    _contrato(url, 1, vinculo=DOC)
    _linea(url, 11, 1, pos=1)
    _linea(url, 12, 1, baja="2026-12-15T00:00:00+00:00", pos=2)
    _linea(url, 13, 1, pos=3)
    raw = _cargar(url)
    assert [ln.contrato_line_id for ln in raw.lineas_contrato] == [11, 13]


def test_f141_r21_el_contrato_del_documento_con_id_0_no_cae_al_respaldo(tmp_path):
    # (T16) El 0 es un id como otro: el respaldo por CIF y obra es solo para
    # cuando el documento no tiene contrato de ese código.
    url = _bbdd(tmp_path)
    _contrato(url, 0, vinculo=DOC, nombre="EL DEL ALBARAN")
    _contrato(url, 5, nombre="OTRA COPIA DEL MISMO PROVEEDOR Y OBRA")
    _linea(url, 11, 0)
    assert _cargar(url).contrato.nombre_contrato == "EL DEL ALBARAN"
