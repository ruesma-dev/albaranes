# tests/test_f141_mutacion.py
"""F-141 · T16 · los huecos que dejó la campaña de mutación en sv3.

Cada test nombra el superviviente que mata (``progress/mutacion_F-141.md``).
Lo que prueban es comportamiento de la spec, no la mutación: el plan vacío
(R30), la identidad del contrato (R1, R25), los controles de R29, el script
como orden de consola, los contadores del log de ``upsert_contratos`` y la DDL
de la tabla de vínculos (``design.md`` §2). SQLite; sin red ni BBDD real.
"""
from __future__ import annotations

import dataclasses
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest
from f141_bbdd import (
    CODIGO,
    consulta,
    contrato,
    ejecutar,
    linea,
    merge,
    motor,
    repositorio,
)
from test_f141_unificacion import _cab, _correr, caso  # noqa: F401  (fixture)

SV3 = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ #
# Dominio: el plan (R30), la identidad (R25) y los valores inmutables
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("campo, valor", [
    ("vinculos", {("d", 1)}), ("cabeceras_a_borrar", [1]),
    ("cabeceras_sin_documento", [1]), ("remapeo", {1: 2}),
    ("lineas_a_borrar", [1]), ("lineas_a_mover", {1: 2}),
])
def test_f141_r30_un_solo_cambio_basta_para_que_el_plan_no_este_vacio(campo, valor):
    from domain.services.unificacion_contratos import Plan

    assert Plan().vacio is True
    assert Plan(**{campo: valor}).vacio is False


def test_f141_r25_mismo_codigo_y_obra_con_otro_cif_es_otro_contrato():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, cif="A00000001", ide=None),
                       _cab(2, cif="B00000002", ide=None)], [])
    assert plan.canonica_de == {1: 1, 2: 2}
    assert plan.cabeceras_a_borrar == []


@pytest.mark.parametrize("nombre", ["Cabecera", "Linea", "Huerfano"])
def test_f141_los_datos_del_plan_son_inmutables(nombre):
    import domain.services.unificacion_contratos as modulo

    clase = getattr(modulo, nombre)
    valores = {f.name: None for f in dataclasses.fields(clase)}
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(clase(**valores), dataclasses.fields(clase)[0].name, 1)


# ------------------------------------------------------------------ #
# Script: los controles de R29 y la orden de consola
# ------------------------------------------------------------------ #
def _controles(engine, **kw):
    import scripts.unificar_contratos_f141 as script
    from domain.services.unificacion_contratos import Plan

    with engine.connect() as con:
        antes = script.recuentos(con)
        argumentos = {"foto": script.foto_filas(con), "antes": antes, "cabeceras": [],
                      "plan": Plan(), "vinculos_antes": set(), **kw}
        with pytest.raises(script.ControlFallido) as error:
            script.controles(con, **argumentos)
    return str(error.value)


def _ids_del_mensaje(mensaje: str) -> list:
    return eval(mensaje[mensaje.index("["):mensaje.rindex("]") + 1])  # noqa: S307


def test_f141_r29_el_control_2_lista_como_mucho_20_filas(caso):  # noqa: F811
    for vid in range(100, 121):  # 21 filas de la línea 60 (ctrpro 200)
        ejecutar(caso, "INSERT INTO albaran_line_valuations (id, valuation_id, "
                 "matched_contrato_line_id) VALUES (:v, 'val-x', 60)", v=vid)
    import scripts.unificar_contratos_f141 as script

    with caso.connect() as con:
        foto = {vid: (linea_id, 999) for vid, (linea_id, _) in script.foto_filas(con).items()}
    mensaje = _controles(caso, foto=foto)
    assert mensaje.startswith("(2)") and len(_ids_del_mensaje(mensaje)) == 20


def test_f141_r29_el_control_5_lista_como_mucho_20_vinculos(caso):  # noqa: F811
    _correr(caso, "--aplicar", "--confirmo", "unificar")  # (4) ya no salta
    perdidos = {(f"doc-{n:02d}", 3) for n in range(21)}
    mensaje = _controles(caso, vinculos_antes=perdidos)
    assert mensaje.startswith("(5)")
    assert len(_ids_del_mensaje(mensaje.split("perdidos: ")[1])) == 20


def test_f141_r29_el_control_3_mira_todo_document_id_no_nulo(caso):  # noqa: F811
    from domain.services.unificacion_contratos import Cabecera, Plan

    # Un ``document_id`` vacío (no nulo) también exige su vínculo.
    cab = Cabecera(id=3, codigo_contrato=CODIGO, cif_proveedor=None, codigo_obra=None,
                   sigrid_ide=None, fetched_at_utc=None, document_id="")
    mensaje = _controles(caso, cabeceras=[cab], plan=Plan(canonica_de={3: 3}))
    assert mensaje.startswith("(3)") and "('', 3)" in mensaje


def test_f141_r30_sobre_lo_unificado_solo_aplicar_confirma_los_indices(caso):  # noqa: F811
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    ejecutar(caso, "DROP INDEX uq_contratos_sigrid_ide")

    def _hay_indice() -> bool:
        return bool(consulta(caso, "SELECT name FROM sqlite_master WHERE type = 'index' "
                                   "AND name = 'uq_contratos_sigrid_ide'"))

    codigo, salida = _correr(caso)
    assert codigo == 0 and salida.rstrip().endswith("ROLLBACK (dry-run)")
    assert not _hay_indice()
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0 and "COMMIT (solo los índices únicos" in salida
    assert _hay_indice()


def test_f141_restaurar_sin_respaldo_aborta_con_codigo_1(caso):  # noqa: F811
    codigo, salida = _correr(caso, "--restaurar", "--confirmo", "unificar")
    assert codigo == 1 and "ABORTADO: faltan tablas f141_respaldo_*" in salida


def test_f141_main_sin_variables_de_entorno_no_conecta(monkeypatch):
    from scripts.unificar_contratos_f141 import main

    for nombre in ("PG_HOST", "PG_USER", "PG_PASSWORD"):
        monkeypatch.delenv(nombre, raising=False)
    salida: list[str] = []
    assert main(["--recuentos"], escribir=salida.append) == 2
    assert salida == ["Faltan variables de entorno: PG_HOST, PG_USER, PG_PASSWORD"]


def test_f141_motor_desde_entorno_con_los_valores_por_defecto(monkeypatch):
    from scripts.unificar_contratos_f141 import _motor_desde_entorno

    monkeypatch.setenv("PG_HOST", "servidor-a")
    monkeypatch.setenv("PG_USER", "u")
    monkeypatch.setenv("PG_PASSWORD", "x")
    for nombre in ("PG_PORT", "PG_DB", "PG_SSLMODE"):
        monkeypatch.delenv(nombre, raising=False)
    url = _motor_desde_entorno().url  # sin conectar
    assert (url.host, url.port, url.database) == ("servidor-a", 5432, "albaranes")
    assert url.query == {"sslmode": "require"}


def test_f141_main_help_describe_el_script(capsys):
    import scripts.unificar_contratos_f141 as script

    with pytest.raises(SystemExit):
        script.main(["--help"])
    assert script.__doc__.splitlines()[0] in capsys.readouterr().out


def test_f141_el_script_se_lanza_como_orden_desde_la_raiz(tmp_path):
    """T17/T20 lo lanzan como fichero (``python services\\…\\script.py``),
    no como módulo: ``domain`` tiene que resolverse solo."""
    entorno = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    entorno["PYTHONPATH"] = os.pathsep.join(
        p for p in sys.path if "albaranes-comun" in p)
    r = subprocess.run(
        [sys.executable, str(SV3 / "scripts" / "unificar_contratos_f141.py"), "--help"],
        cwd=tmp_path, env=entorno, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    assert "--borrar-respaldo" in r.stdout


# ------------------------------------------------------------------ #
# Repositorio: el log de upsert_contratos y los ids que valen 0
# ------------------------------------------------------------------ #
DOC_A, DOC_B = "doc-12781", "doc-12790"


@pytest.fixture
def bbdd(tmp_path):
    engine = motor(tmp_path)
    for doc in (DOC_A, DOC_B):
        merge(engine, doc)
    return engine, repositorio(engine)


def _resumen(caplog) -> str:
    return [r.getMessage() for r in caplog.records if "upsert_contratos: document_id" in
            r.getMessage()][-1]


def test_f141_upsert_contratos_resume_en_el_log_lo_que_hizo(bbdd, caplog):
    engine, repo = bbdd
    caplog.set_level(logging.INFO)
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(
        [linea(91, pos=1), linea(92, pos=2), linea(93, pos=3)])])
    assert ("creados=1 actualizados=0 solo_vinculo=0 fallidos=0 lineas_ok=3 "
            "lineas_fallidas=0 lineas_de_baja=0") in _resumen(caplog)

    original = repo._upsert_contrato_linea

    def _falla_la_92(**kw):
        if kw["line"].sigrid_ide == 92:
            raise RuntimeError("línea 92")
        return original(**kw)

    repo._upsert_contrato_linea = _falla_la_92
    # La 0 es una identidad de Sigrid como otra (no se salta: solo None).
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(
        [linea(91, pos=1), linea(92, pos=2), linea(0, pos=4)])])
    assert ("creados=0 actualizados=1 solo_vinculo=0 fallidos=0 lineas_ok=2 "
            "lineas_fallidas=1 lineas_de_baja=1") in _resumen(caplog)
    assert {r["sigrid_ide"] for r in consulta(
        engine, "SELECT sigrid_ide FROM albaran_contrato_lines_merge")} == {0, 91, 92, 93}

    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato([linea(91)])],
                          desde_cache=True)
    assert ("creados=0 actualizados=0 solo_vinculo=1 fallidos=0 lineas_ok=0 "
            "lineas_fallidas=0 lineas_de_baja=0") in _resumen(caplog)


def _contrato_id_0(engine, doc: str) -> None:
    """Un contrato con ``id`` 0 (un id como otro), copia de ``doc``, con una línea."""
    ejecutar(engine, "INSERT INTO albaran_contratos_merge (id, document_id, codigo_contrato, "
             "fetched_at_utc) VALUES (0, :d, :c, 't')", d=doc, c=CODIGO)
    ejecutar(engine, "INSERT INTO albaran_contrato_lines_merge (id, contrato_id, "
             "codigo_contrato, sigrid_ide, fetched_at_utc) VALUES (500, 0, :c, 91, 't')",
             c=CODIGO)


def test_f141_r10_el_contrato_del_documento_con_id_0_cuenta(bbdd):
    engine, repo = bbdd
    _contrato_id_0(engine, DOC_A)
    assert repo.has_selected_contrato_with_lines(document_id=DOC_A) == (True, CODIGO)
    repo.update_contrato_pdf_paths(document_id=DOC_A, codigo_contrato=CODIGO,
                                   relative_path="c/0.pdf", web_url="https://x/0.pdf")
    assert consulta(engine, "SELECT pdf_sharepoint_web_url AS u FROM albaran_contratos_merge "
                            "WHERE id = 0") == [{"u": "https://x/0.pdf"}]


def test_f141_rutas_sin_contrato_del_documento_avisan_con_la_columna(bbdd, caplog):
    _, repo = bbdd
    caplog.set_level(logging.WARNING)
    repo.update_contrato_md_paths(document_id=DOC_B, codigo_contrato="NO/EXISTE",
                                  relative_path="c.md", web_url=None)
    assert any("(md_sharepoint_relative_path)" in r.getMessage() for r in caplog.records)


# ------------------------------------------------------------------ #
# DDL de la tabla de vínculos (design.md §2): la que crea sv3 en PostgreSQL
# ------------------------------------------------------------------ #
def test_f141_ddl_postgresql_de_la_tabla_de_vinculos():
    from sqlalchemy.dialects import postgresql
    from sqlalchemy.schema import CreateTable

    from infrastructure.database.orm_contrato_models import AlbaranDocumentoContratoOrm

    ddl = " ".join(str(CreateTable(AlbaranDocumentoContratoOrm.__table__).compile(
        dialect=postgresql.dialect())).split())
    assert ddl == (
        "CREATE TABLE albaran_documento_contratos ( document_id VARCHAR(64) NOT NULL, "
        "contrato_id INTEGER NOT NULL, vinculado_at_utc VARCHAR(64) NOT NULL, "
        "PRIMARY KEY (document_id, contrato_id), "
        "FOREIGN KEY(document_id) REFERENCES albaran_documents_merge (id) ON DELETE CASCADE, "
        "FOREIGN KEY(contrato_id) REFERENCES albaran_contratos_merge (id) ON DELETE CASCADE )"
    )
