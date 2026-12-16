# tests/test_f141_del_documento.py
"""F-141 · R10, R11 · «los contratos del documento», en un solo sitio de comun.

Un documento tiene contratos por dos vías mientras no se entregue la fase 3:
los VÍNCULOS (``albaran_documento_contratos``, el modelo nuevo) y las COPIAS
(cabeceras de ``albaran_contratos_merge`` con su ``document_id``, el modelo de
antes de la migración). La resolución lee las dos (R11) y, si hay varios con
el mismo código, gana el de mayor ``id`` (R10).

SQLite en memoria; sin red ni BBDD real.
"""
from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

DOC = "doc-12781"
OTRO = "doc-otro"
CODIGO = "CTSB26/0844"

_DDL = (
    "CREATE TABLE albaran_contratos_merge (id INTEGER PRIMARY KEY, document_id TEXT, "
    "codigo_contrato TEXT NOT NULL)",
    "CREATE TABLE albaran_documento_contratos (document_id TEXT NOT NULL, "
    "contrato_id INTEGER NOT NULL, vinculado_at_utc TEXT NOT NULL, "
    "PRIMARY KEY (document_id, contrato_id))",
)


@pytest.fixture
def sesion():
    motor = create_engine("sqlite://")
    with Session(motor) as s:
        for ddl in _DDL:
            s.execute(text(ddl))
        yield s


def _contrato(s, cid: int, codigo: str, document_id: str | None = None) -> None:
    s.execute(
        text("INSERT INTO albaran_contratos_merge (id, document_id, codigo_contrato) "
             "VALUES (:i, :d, :c)"),
        {"i": cid, "d": document_id, "c": codigo},
    )


def _vinculo(s, document_id: str, cid: int) -> None:
    s.execute(
        text("INSERT INTO albaran_documento_contratos (document_id, contrato_id, "
             "vinculado_at_utc) VALUES (:d, :c, 't')"),
        {"d": document_id, "c": cid},
    )


def test_f141_r10_se_exporta_desde_ruesma_comun_contratos():
    from ruesma_comun import contratos

    assert callable(contratos.ids_contratos_del_documento)
    assert callable(contratos.contrato_del_documento)
    assert "albaran_documento_contratos" in contratos.SQL_IDS_CONTRATOS_DEL_DOCUMENTO


def test_f141_r10_los_vinculados(sesion):
    from ruesma_comun.contratos import contrato_del_documento, ids_contratos_del_documento

    _contrato(sesion, 7, CODIGO)
    _contrato(sesion, 8, "OTRO/1")
    _contrato(sesion, 9, "AJENO/1")
    _vinculo(sesion, DOC, 7)
    _vinculo(sesion, DOC, 8)
    _vinculo(sesion, OTRO, 9)
    assert ids_contratos_del_documento(sesion, DOC) == [7, 8]
    assert contrato_del_documento(sesion, DOC, CODIGO) == 7
    assert contrato_del_documento(sesion, DOC, "AJENO/1") is None


def test_f141_r11_tambien_las_copias_con_document_id(sesion):
    """Antes de migrar, el documento solo tiene copias; durante, de las dos."""
    from ruesma_comun.contratos import contrato_del_documento, ids_contratos_del_documento

    _contrato(sesion, 3, CODIGO, DOC)        # copia del documento
    _contrato(sesion, 4, CODIGO, OTRO)       # copia de otro documento
    _contrato(sesion, 5, "OTRO/1")
    _vinculo(sesion, DOC, 5)
    assert ids_contratos_del_documento(sesion, DOC) == [3, 5]
    assert contrato_del_documento(sesion, DOC, CODIGO) == 3
    assert contrato_del_documento(sesion, OTRO, CODIGO) == 4


def test_f141_r10_varios_con_el_mismo_codigo_gana_el_de_mayor_id(sesion):
    from ruesma_comun.contratos import contrato_del_documento, ids_contratos_del_documento

    _contrato(sesion, 3, CODIGO, DOC)   # copia antigua
    _contrato(sesion, 12, CODIGO)       # contrato único, vinculado
    _contrato(sesion, 10, CODIGO)       # otro del mismo código, vinculado
    _vinculo(sesion, DOC, 12)
    _vinculo(sesion, DOC, 10)
    _vinculo(sesion, DOC, 3)            # vinculado Y copia: aparece una vez
    assert ids_contratos_del_documento(sesion, DOC) == [3, 10, 12]
    assert contrato_del_documento(sesion, DOC, CODIGO) == 12


def test_f141_r10_sin_codigo_o_sin_contratos_none(sesion):
    from ruesma_comun.contratos import contrato_del_documento, ids_contratos_del_documento

    assert ids_contratos_del_documento(sesion, DOC) == []
    assert contrato_del_documento(sesion, DOC, CODIGO) is None
    _contrato(sesion, 3, CODIGO, DOC)
    assert contrato_del_documento(sesion, DOC, None) is None
    assert contrato_del_documento(sesion, DOC, "") is None


def test_f141_r10_vale_tambien_con_una_connection(sesion):
    """``conexion`` puede ser una ``Connection`` de SQLAlchemy, no solo una ``Session``."""
    from ruesma_comun.contratos import contrato_del_documento

    motor = create_engine("sqlite://")
    with motor.begin() as conexion:
        for ddl in _DDL:
            conexion.execute(text(ddl))
        conexion.execute(text(
            "INSERT INTO albaran_contratos_merge (id, document_id, codigo_contrato) "
            "VALUES (1, :d, :c)"), {"d": DOC, "c": CODIGO})
        assert contrato_del_documento(conexion, DOC, CODIGO) == 1


def test_f141_version_0_15_0():
    import ruesma_comun

    assert ruesma_comun.__version__ == "0.15.0"


def test_f141_r10_un_contrato_con_id_0_tambien_es_del_documento(sesion):
    # (T16) El 0 es un id como otro: solo ``None`` es «no tiene».
    from ruesma_comun.contratos import contrato_del_documento

    _contrato(sesion, 0, CODIGO, document_id=DOC)
    assert contrato_del_documento(sesion, DOC, CODIGO) == 0
