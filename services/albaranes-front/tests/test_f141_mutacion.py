# tests/test_f141_mutacion.py
"""F-141 · T16 · los huecos que dejó la campaña de mutación en sv4.

Cada test nombra el comportamiento que cubre; el superviviente que mata consta
en ``progress/mutacion_F-141.md``. SQLite (``f141_bbdd``); sin red ni BBDD real.
"""
from __future__ import annotations

import dataclasses
from types import SimpleNamespace

import pytest
from f065_bbdd import CONTRATO, repositorio
from f141_bbdd import CIF, DOC_SIN, OBRA, construir_f141
from sqlalchemy import text
from sqlalchemy.orm import Session


def _sql(motor, sql: str, **p) -> list:
    with Session(motor) as s:
        filas = s.execute(text(sql), p).all() if sql.lstrip().upper().startswith("SELECT") \
            else s.execute(text(sql), p)
        s.commit()
        return filas


def _contrato(motor, cid: int, *, url: str | None = None, vinculo: str | None = None,
              linea: int | None = None) -> None:
    _sql(motor, "INSERT INTO albaran_contratos_merge (id, codigo_contrato, cif_proveedor, "
                "codigo_obra, pdf_sharepoint_web_url, fetched_at_utc) "
                "VALUES (:i, :c, :cif, :o, :u, 't')",
         i=cid, c=CONTRATO, cif=CIF, o=OBRA, u=url)
    if vinculo:
        _sql(motor, "INSERT INTO albaran_documento_contratos (document_id, contrato_id, "
                    "vinculado_at_utc) VALUES (:d, :c, 't')", d=vinculo, c=cid)
    if linea:
        _sql(motor, "INSERT INTO albaran_contrato_lines_merge (id, contrato_id, "
                    "codigo_contrato, descripcion_linea, precio_unitario, linea, "
                    "fetched_at_utc, sigrid_ide) VALUES (:l, :c, :cod, 'L', 1.0, 1, 't', :l)",
             l=linea, c=cid, cod=CONTRATO)


# ------------------------------------------------------------------ #
# Dominio
# ------------------------------------------------------------------ #
def test_f141_r32_sin_datos_la_fila_no_avisa_de_contrato_cambiado():
    from domain.models.review_models import ConciliacionDisplay

    fila = ConciliacionDisplay(kind="sigrid")
    assert fila.contrato_cambiado is False
    assert fila.aviso_contrato_cambiado is None


def test_f141_r19_la_linea_pedida_es_inmutable():
    from domain.services.lineas_contrato import Pedida

    with pytest.raises(dataclasses.FrozenInstanceError):
        Pedida(contrato_id=1).contrato_id = 2  # type: ignore[misc]


def test_f141_r14_un_valor_0_se_pinta_como_texto():
    from domain.services.lineas_contrato import etiqueta_linea_contrato

    linea = SimpleNamespace(codigo_partida="01.01", descripcion=0, precio_unitario=1.0,
                            unidad_medida="UD", uds=None, descripcion_partida=None)
    assert etiqueta_linea_contrato(linea, lambda c: c) == "01.01 · 0 · 1.00 €/UD"


# ------------------------------------------------------------------ #
# ORM: lo que sv4 crea en una BBDD nueva (local) es lo de sv3
# ------------------------------------------------------------------ #
def test_f141_orm_de_sv4_igual_que_el_ddl_de_sv3():
    from infrastructure.database.orm_models import (
        AlbaranContratoLineMergeOrm,
        AlbaranContratoMergeOrm,
    )

    assert AlbaranContratoMergeOrm.__table__.c.document_id.nullable is True
    baja = AlbaranContratoLineMergeOrm.__table__.c.baja_en_sigrid_utc
    assert (str(baja.type), baja.nullable) == ("VARCHAR(64)", True)


# ------------------------------------------------------------------ #
# Repositorio: ids que valen 0, el modo local y el PDF del contrato
# ------------------------------------------------------------------ #
@pytest.fixture
def motor():
    return construir_f141()


def test_f141_r12_el_contrato_del_documento_con_id_0_ofrece_sus_lineas(motor):
    _contrato(motor, 0, vinculo=DOC_SIN, linea=600)
    detalle = repositorio(motor).get_document_detail(DOC_SIN)
    assert [cl.id for cl in detalle.contrato_lines] == [600]


def _respuesta(*, ide=None, lineas=()):
    return SimpleNamespace(
        codigo_contrato=CONTRATO, nombre_contrato="GRUAS", fecha_alta_contrato=None,
        fecha_contrato=None, vigencia_desde=None, vigencia_hasta=None, importe_total=None,
        cif_proveedor=CIF, nombre_proveedor="P", codigo_obra=OBRA, nombre_obra="O",
        gra_rep_ide=None, pdf_sharepoint_relative_path=None, pdf_sharepoint_web_url=None,
        sigrid_ide=ide, lines=list(lineas))


def _vinculos(motor, doc) -> list[int]:
    return [r[0] for r in _sql(motor, "SELECT contrato_id FROM albaran_documento_contratos "
                                      "WHERE document_id = :d ORDER BY 1", d=doc)]


def test_f141_r1_local_sin_sigrid_ide_vincula_el_de_su_identidad(motor):
    # El contrato 1 de la ficha ya tiene ese código, CIF y obra.
    repositorio(motor).replace_contratos_and_select(
        document_id=DOC_SIN, contratos=[_respuesta()])
    assert _vinculos(motor, DOC_SIN) == [1]


def test_f141_r1_local_vincula_el_de_su_identidad_aunque_su_id_sea_0(motor):
    _sql(motor, "UPDATE albaran_contratos_merge SET codigo_obra = '0001' WHERE id = 1")
    _contrato(motor, 0)
    repositorio(motor).replace_contratos_and_select(
        document_id=DOC_SIN, contratos=[_respuesta()])
    assert _vinculos(motor, DOC_SIN) == [0]


def test_f141_r1_local_sin_ninguno_de_su_identidad_crea_el_contrato_sin_documento(motor):
    _sql(motor, "UPDATE albaran_contratos_merge SET codigo_obra = '0001' WHERE id = 1")
    repositorio(motor).replace_contratos_and_select(
        document_id=DOC_SIN, contratos=[_respuesta()])
    nuevo = _vinculos(motor, DOC_SIN)
    assert len(nuevo) == 1 and nuevo[0] not in (1, 2)
    assert _sql(motor, "SELECT document_id FROM albaran_contratos_merge WHERE id = :i",
                i=nuevo[0]) == [(None,)]


def test_f141_r10_el_pdf_es_el_del_contrato_del_documento(motor):
    # Otro contrato con el mismo código y menor id tiene también su PDF: el
    # del documento es el suyo, no el primero que salga por código.
    _sql(motor, "UPDATE albaran_contratos_merge SET pdf_sharepoint_web_url = 'https://x/a.pdf' "
                "WHERE id = 1")
    _contrato(motor, 3, url="https://x/del-documento.pdf", vinculo=DOC_SIN)
    assert repositorio(motor).get_contrato_pdf_url(DOC_SIN) == "https://x/del-documento.pdf"
