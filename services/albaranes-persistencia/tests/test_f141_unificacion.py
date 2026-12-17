# tests/test_f141_unificacion.py
"""F-141 · R23–R30, R33, R34 · la migración de las copias al contrato único.

- ``planificar`` (puro, T13): R25 (contrato canónico por identidad), R26 (una
  línea por ``ctrpro``, la más reciente) y los dos casos inconsistentes.
- El script ``scripts/unificar_contratos_f141.py`` (T14) sobre SQLite con el
  caso 12781: tres copias en el documento, copias en otros dos, una sin
  ``sigrid_ide``, una partida distinta, filas casadas con copias y un
  aprobado. Sin red ni BBDD real.
"""
from __future__ import annotations

import pytest


def _cab(id, codigo="CTSB26/0844", cif="B00000844", obra="0726", ide=8440,
         fetched="2026-12-01", doc=None):
    from domain.services.unificacion_contratos import Cabecera

    return Cabecera(id=id, codigo_contrato=codigo, cif_proveedor=cif, codigo_obra=obra,
                    sigrid_ide=ide, fetched_at_utc=fetched, document_id=doc)


def _lin(id, contrato_id, ide, fetched="2026-12-01"):
    from domain.services.unificacion_contratos import Linea

    return Linea(id=id, contrato_id=contrato_id, sigrid_ide=ide, fetched_at_utc=fetched)


# ------------------------------------------------------------------ #
# R25 · el canónico: con sigrid_ide, el más reciente, el mayor id
# ------------------------------------------------------------------ #
def test_f141_r25_planificar_canonico_con_sigrid_ide_mas_reciente_y_mayor_id():
    from domain.services.unificacion_contratos import planificar

    cabeceras = [
        _cab(1, ide=None, fetched="2026-12-14", doc="d1"),   # sin ide, la más reciente
        _cab(2, fetched="2026-12-10", doc="d2"),
        _cab(3, fetched="2026-12-10", doc="d3"),            # empate: mayor id
        _cab(4, fetched="2026-11-01", doc="d1"),
    ]
    plan = planificar(cabeceras, [])
    assert plan.canonica_de == {1: 3, 2: 3, 3: 3, 4: 3}
    assert plan.vinculos == {("d1", 3), ("d2", 3), ("d3", 3)}
    assert plan.cabeceras_a_borrar == [1, 2, 4]
    assert plan.cabeceras_sin_documento == [3]


def test_f141_r25_planificar_sin_sigrid_ide_el_mas_reciente_de_la_identidad():
    from domain.services.unificacion_contratos import planificar

    cabeceras = [_cab(5, ide=None, fetched="2026-12-02", doc="d1"),
                 _cab(6, ide=None, fetched="2026-12-01", doc="d2"),
                 _cab(7, codigo="OTRO/1", ide=None, doc="d1")]
    plan = planificar(cabeceras, [])
    assert plan.canonica_de == {5: 5, 6: 5, 7: 7}
    assert plan.vinculos == {("d1", 5), ("d2", 5), ("d1", 7)}


def test_f141_r25_planificar_misma_identidad_con_cif_y_obra_escritos_distinto():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, cif=" b00000844", doc="d1"), _cab(2, obra="0726 ", doc="d2")], [])
    assert plan.canonica_de == {1: 2, 2: 2}


# ------------------------------------------------------------------ #
# R26 · una línea por ctrpro: la más reciente, en el canónico
# ------------------------------------------------------------------ #
def test_f141_r26_planificar_una_linea_por_ctrpro():
    from domain.services.unificacion_contratos import planificar

    cabeceras = [_cab(1, doc="d1"), _cab(2, doc="d2", fetched="2026-12-05")]
    lineas = [
        _lin(10, 1, 100, "2026-12-01"), _lin(20, 2, 100, "2026-12-05"),   # gana la 20
        _lin(11, 1, 101, "2026-12-03"), _lin(21, 2, 101, "2026-12-03"),   # empate: la 21
        _lin(12, 1, 102, "2026-12-09"),                                   # solo en la copia
    ]
    plan = planificar(cabeceras, lineas)
    assert plan.linea_conservada == {100: 20, 101: 21, 102: 12}
    assert plan.remapeo == {10: 20, 11: 21}
    assert plan.lineas_a_borrar == [10, 11]
    assert plan.lineas_a_mover == {12: 2}


def test_f141_r26_planificar_linea_sin_ctrpro_se_mueve_sin_fusionar():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, doc="d1"), _cab(2, doc="d2")],
                      [_lin(10, 1, None), _lin(20, 2, None)])
    assert plan.lineas_a_mover == {10: 2}
    assert plan.lineas_a_borrar == [] and plan.remapeo == {}


def test_f141_r30_planificar_lo_ya_unificado_da_un_plan_vacio():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1), _cab(2, codigo="OTRO/1", ide=9)],
                      [_lin(10, 1, 100), _lin(20, 2, 200)])
    assert plan.vacio is True


def test_f141_r30_planificar_vinculo_que_ya_existe_no_cuenta_como_cambio():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, doc="d1")], [], vinculos_existentes={("d1", 1)})
    assert plan.vinculos == set() and plan.cabeceras_sin_documento == [1]


# ------------------------------------------------------------------ #
# Inconsistentes: el plan no se hace (hoy, 0 y 0)
# ------------------------------------------------------------------ #
def test_f141_planificar_dos_sigrid_ide_en_una_identidad_es_inconsistente():
    from domain.services.unificacion_contratos import PlanInconsistente, planificar

    with pytest.raises(PlanInconsistente, match="CTSB26/0844"):
        planificar([_cab(1, ide=8440), _cab(2, ide=8441)], [])


def test_f141_planificar_un_ctrpro_en_dos_contratos_es_inconsistente():
    from domain.services.unificacion_contratos import PlanInconsistente, planificar

    with pytest.raises(PlanInconsistente, match="ctrpro 100"):
        planificar([_cab(1), _cab(2, codigo="OTRO/1", ide=9)],
                   [_lin(10, 1, 100), _lin(20, 2, 100)])


def test_f141_planificar_un_sigrid_ide_en_dos_identidades_es_inconsistente():
    from domain.services.unificacion_contratos import PlanInconsistente, planificar

    with pytest.raises(PlanInconsistente, match="8440"):
        planificar([_cab(1), _cab(2, obra="0999")], [])


# =================================================================== #
# T14 · el script sobre SQLite: el caso 12781
# =================================================================== #
import ast  # noqa: E402
from pathlib import Path  # noqa: E402

from f141_bbdd import ejecutar, merge, motor  # noqa: E402

D1, D2, D3 = "doc-12781", "doc-otro-1", "doc-otro-aprobado"
_SV9 = (Path(__file__).resolve().parents[2] / "albaranes-alta-sigrid" / "infrastructure"
        / "database" / "sql_alta_repository.py")


def _sql_lineas_sv9() -> str:
    """``SQL_LINEAS`` de sv9 leído del fuente, sin importarlo (R33)."""
    for nodo in ast.parse(_SV9.read_text(encoding="utf-8")).body:
        if isinstance(nodo, ast.Assign) and getattr(nodo.targets[0], "id", "") == "SQL_LINEAS":
            return ast.literal_eval(nodo.value)
    raise AssertionError("sv9 ya no declara SQL_LINEAS")


def _copia(engine, cid, doc, *, ide=8440, fetched, codigo="CTSB26/0844"):
    ejecutar(engine, "INSERT INTO albaran_contratos_merge (id, document_id, codigo_contrato, "
             "cif_proveedor, codigo_obra, sigrid_ide, fetched_at_utc) VALUES "
             "(:i, :d, :c, 'B00000844', '0726', :ide, :f)",
             i=cid, d=doc, c=codigo, ide=ide, f=fetched)


def _linea_copia(engine, lid, cid, ctrpro, *, fetched, partida="01.01", codigo="CTSB26/0844"):
    ejecutar(engine, "INSERT INTO albaran_contrato_lines_merge (id, contrato_id, codigo_contrato, "
             "descripcion_linea, precio_unitario, codigo_partida, sigrid_ide, fetched_at_utc) "
             "VALUES (:l, :c, :cod, 'GRUA', 115.0, :p, :s, :f)",
             l=lid, c=cid, cod=codigo, p=partida, s=ctrpro, f=fetched)


def _fila(engine, vid, doc, linea):
    ejecutar(engine, "INSERT INTO albaran_line_valuations (id, valuation_id, "
             "matched_contrato_line_id, precio_unitario_final, importe_calculado) "
             "VALUES (:v, :val, :l, 115.0, 230.0)", v=vid, val=f"val-{doc}", l=linea)


@pytest.fixture
def caso(tmp_path):
    """Tres copias en D1 (una sin sigrid_ide), una en D2 y otra en D3 (aprobado),
    con una partida distinta en una versión; un segundo contrato en D1; filas
    casadas con copias. El canónico de CTSB26/0844 es la copia 3."""
    engine = motor(tmp_path)
    ejecutar(engine, "CREATE TABLE albaran_valuations (id TEXT PRIMARY KEY, document_id TEXT, "
             "status TEXT, contrato_codigo TEXT)")
    for col in ("merge_line_id INTEGER", "derived_contrato_line_id INTEGER",
                "cantidad_albaran REAL", "cantidad_convertida REAL", "unidad_albaran TEXT",
                "codigo_partida_final TEXT", "descripcion_linea TEXT", "producto_sigrid TEXT",
                "descuento_albaran_aplicado REAL"):
        ejecutar(engine, f"ALTER TABLE albaran_line_valuations ADD COLUMN {col}")
    for doc in (D1, D2, D3):
        merge(engine, doc)
        ejecutar(engine, "INSERT INTO albaran_valuations (id, document_id, status) "
                 "VALUES (:v, :d, 'ok')", v=f"val-{doc}", d=doc)
    ejecutar(engine, "ALTER TABLE albaran_documents_merge ADD COLUMN approved BOOLEAN")
    ejecutar(engine, "UPDATE albaran_documents_merge SET approved = 1 WHERE id = :d", d=D3)
    _copia(engine, 1, D1, ide=None, fetched="2026-12-14")
    _copia(engine, 2, D1, fetched="2026-12-10")
    _copia(engine, 3, D1, fetched="2026-12-12")
    _copia(engine, 4, D2, fetched="2026-12-11")
    _copia(engine, 5, D3, fetched="2026-12-05")
    _copia(engine, 6, D1, ide=9000, fetched="2026-12-12", codigo="OTRO/1")
    lid = 10
    for cid, fetched in ((1, "2026-12-14"), (2, "2026-12-10"), (3, "2026-12-12"),
                         (4, "2026-12-11"), (5, "2026-12-05")):
        _linea_copia(engine, lid, cid, 100, fetched=fetched)
        _linea_copia(engine, lid + 1, cid, 101, fetched=fetched,
                     partida="02.02" if cid == 4 else "01.01")
        lid += 10
    _linea_copia(engine, 52, 5, 102, fetched="2026-12-05")
    _linea_copia(engine, 60, 6, 200, fetched="2026-12-12", codigo="OTRO/1")
    _fila(engine, 1, D1, 10)   # ctrpro 100 de la copia 1
    _fila(engine, 2, D1, 60)   # el otro contrato
    _fila(engine, 3, D2, 41)   # ctrpro 101 de la copia 4 (partida distinta)
    _fila(engine, 4, D3, 52)   # aprobado: ctrpro 102, solo en la copia 5
    _fila(engine, 5, D3, 51)   # ctrpro 101 de la copia 5
    return engine


def _correr(engine, *args):
    from scripts.unificar_contratos_f141 import main

    salida: list[str] = []
    codigo = main(list(args), motor=lambda: engine, escribir=salida.append)
    return codigo, "\n".join(salida)


def _estado(engine):
    from f141_bbdd import consulta

    return {
        "contratos": consulta(engine, "SELECT id, document_id, sigrid_ide FROM "
                                      "albaran_contratos_merge ORDER BY id"),
        "lineas": consulta(engine, "SELECT id, contrato_id, sigrid_ide, codigo_partida FROM "
                                   "albaran_contrato_lines_merge ORDER BY id"),
        "filas": consulta(engine, "SELECT id, matched_contrato_line_id, precio_unitario_final, "
                                  "importe_calculado FROM albaran_line_valuations ORDER BY id"),
        "vinculos": consulta(engine, "SELECT document_id, contrato_id FROM "
                                     "albaran_documento_contratos ORDER BY document_id, contrato_id"),
    }


def _sv9(engine):
    from f141_bbdd import consulta

    sql = _sql_lineas_sv9()
    return {doc: [(r["id"], r["ctrpro_ide"], r["contrato_linea"])
                  for r in consulta(engine, sql, document_id=doc)] for doc in (D1, D2, D3)}


def test_f141_r23_dry_run_por_defecto_acaba_en_rollback_sin_cambios(caso):
    antes = _estado(caso)
    codigo, salida = _correr(caso)
    assert codigo == 0
    assert "ANTES" in salida and "DESPUÉS (simulado)" in salida
    assert salida.rstrip().endswith("ROLLBACK (dry-run)")
    assert "  contratos: 6" in salida and "  contratos: 2" in salida
    assert "  filas remapeadas: 2" in salida and "  copias borradas: 4" in salida
    assert _estado(caso) == antes


def test_f141_r23_la_salida_no_lleva_precios_ni_importes(caso):
    _, salida = _correr(caso)
    assert "115" not in salida and "230" not in salida and "€" not in salida


def test_f141_aplicar_exige_la_confirmacion(caso):
    antes = _estado(caso)
    codigo, salida = _correr(caso, "--aplicar")
    assert codigo == 2 and "--confirmo unificar" in salida
    assert _estado(caso) == antes


def test_f141_r25_r28_aplicar_deja_un_contrato_por_identidad_y_sus_vinculos(caso):
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0 and salida.rstrip().endswith("COMMIT"), salida
    estado = _estado(caso)
    assert estado["contratos"] == [{"id": 3, "document_id": None, "sigrid_ide": 8440},
                                   {"id": 6, "document_id": None, "sigrid_ide": 9000}]
    assert estado["vinculos"] == [{"document_id": d, "contrato_id": c}
                                  for d, c in ((D1, 3), (D1, 6), (D2, 3), (D3, 3))]


def test_f141_r26_aplicar_deja_una_linea_por_ctrpro_la_mas_reciente(caso):
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert [(r["id"], r["contrato_id"], r["sigrid_ide"]) for r in _estado(caso)["lineas"]] == [
        (10, 3, 100), (11, 3, 101), (52, 3, 102), (60, 6, 200)]


def test_f141_r27_r29_las_filas_apuntan_al_mismo_ctrpro_sin_tocar_lo_demas(caso):
    antes = _estado(caso)["filas"]
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    despues = _estado(caso)["filas"]
    assert [f["matched_contrato_line_id"] for f in despues] == [10, 60, 11, 52, 11]
    sin_linea = [{k: v for k, v in f.items() if k != "matched_contrato_line_id"} for f in antes]
    assert [{k: v for k, v in f.items() if k != "matched_contrato_line_id"}
            for f in despues] == sin_linea


def test_f141_r33_sql_lineas_de_sv9_da_los_mismos_ctrpro(caso):
    antes = _sv9(caso)
    assert antes[D1] == [(1, 100, "CTSB26/0844"), (2, 200, "OTRO/1")]
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert _sv9(caso) == antes


def test_f141_r33_sql_lineas_de_sv9_igual_tras_un_refresco_de_sv3(caso):
    from f141_bbdd import contrato, linea, repositorio

    _correr(caso, "--aplicar", "--confirmo", "unificar")
    antes = _sv9(caso)
    repositorio(caso).upsert_contratos(
        document_id=D2, contratos=[contrato([linea(100), linea(101), linea(102), linea(103)])])
    assert _sv9(caso) == antes


def test_f141_r30_la_segunda_pasada_no_cambia_nada_y_lo_dice(caso):
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    tras_la_primera = _estado(caso)
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0 and "Nada que unificar" in salida
    assert _estado(caso) == tras_la_primera


def test_f141_r28_crea_los_indices_unicos(caso):
    from f141_bbdd import consulta

    _correr(caso, "--aplicar", "--confirmo", "unificar")
    # El de identidad es de expresión: el inspector de SQLite no lo lista.
    nombres = {r["name"] for r in consulta(
        caso, "SELECT name FROM sqlite_master WHERE type = 'index'")}
    assert {"uq_contratos_sigrid_ide", "uq_contratos_identidad",
            "uq_contrato_lineas_sigrid_ide"} <= nombres


def test_f141_r24_r29_un_control_que_falla_aborta_sin_cambios(caso, monkeypatch):
    import scripts.unificar_contratos_f141 as script

    original = script._aplicar_plan

    def _pierde_una_fila(con, plan, foto):
        remapeadas = original(con, plan, foto)
        from sqlalchemy import text
        con.execute(text("UPDATE albaran_line_valuations SET matched_contrato_line_id = NULL "
                         "WHERE id = 4"))
        return remapeadas

    monkeypatch.setattr(script, "_aplicar_plan", _pierde_una_fila)
    antes = _estado(caso)
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 1 and "ABORTADO: (1)" in salida and salida.rstrip().endswith("ROLLBACK")
    assert _estado(caso) == antes


def test_f141_r24_un_plan_inconsistente_aborta_sin_cambios(caso):
    ejecutar(caso, "UPDATE albaran_contratos_merge SET sigrid_ide = 8441 WHERE id = 5")
    antes = _estado(caso)
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 1 and "ABORTADO" in salida and "8441" in salida
    assert _estado(caso) == antes


def test_f141_recuentos_solo_lee(caso):
    antes = _estado(caso)
    codigo, salida = _correr(caso, "--recuentos")
    assert codigo == 0 and "  ctrpro repetidos: 2" in salida
    assert "ninguna tabla f141_respaldo_*" in salida
    assert _estado(caso) == antes


def test_f141_restaurar_vuelve_a_las_copias(caso):
    antes = _estado(caso)
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    codigo, salida = _correr(caso, "--restaurar", "--confirmo", "unificar")
    assert codigo == 0 and "COMMIT" in salida
    assert _estado(caso) == antes
    _, salida = _correr(caso, "--recuentos")
    assert "f141_respaldo_cabeceras" in salida


def test_f141_borrar_respaldo(caso):
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    codigo, _ = _correr(caso, "--borrar-respaldo", "--confirmo", "unificar")
    assert codigo == 0
    _, salida = _correr(caso, "--recuentos")
    assert "ninguna tabla f141_respaldo_*" in salida


def test_f141_main_sin_host_coincidente_no_conecta(monkeypatch):
    from scripts.unificar_contratos_f141 import main

    monkeypatch.setenv("PG_HOST", "servidor-a")
    monkeypatch.setenv("PG_USER", "u")
    monkeypatch.setenv("PG_PASSWORD", "x")
    salida: list[str] = []
    assert main(["--recuentos", "--host", "servidor-b"], escribir=salida.append) == 2
    assert "no coincide" in salida[0]


# ------------------------------------------------------------------ #
# H1 de la review 1 · los vínculos de la fase 1 a una copia no canónica
# ------------------------------------------------------------------ #
DX = "doc-fase-1"


def test_f141_h1_planificar_reapunta_al_canonico_un_vinculo_a_una_copia():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(1, doc="dA", fetched="2026-12-10"),
                       _cab(2, doc="dB", fetched="2026-12-12")], [],
                      vinculos_existentes={("dX", 1)})
    assert plan.vinculos == {("dA", 2), ("dB", 2), ("dX", 2)}


def test_f141_h1_planificar_vinculo_al_canonico_no_cuenta_como_cambio():
    from domain.services.unificacion_contratos import planificar

    plan = planificar([_cab(2)], [], vinculos_existentes={("dX", 2)})
    assert plan.vacio is True


@pytest.fixture
def caso_fase_1(caso):
    """El caso 12781 con un documento de la fase 1 (sin copia) vinculado a la
    copia 4, que no es la canónica: el CASCADE lo borraría con ella."""
    merge(caso, DX)
    ejecutar(caso, "INSERT INTO albaran_documento_contratos (document_id, contrato_id, "
             "vinculado_at_utc) VALUES (:d, 4, 't')", d=DX)
    return caso


def test_f141_h1_aplicar_conserva_el_vinculo_de_la_fase_1_en_el_canonico(caso_fase_1):
    codigo, salida = _correr(caso_fase_1, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0, salida
    assert {"document_id": DX, "contrato_id": 3} in _estado(caso_fase_1)["vinculos"]


def test_f141_h1_restaurar_repone_el_vinculo_de_la_fase_1(caso_fase_1):
    antes = _estado(caso_fase_1)
    _correr(caso_fase_1, "--aplicar", "--confirmo", "unificar")
    codigo, salida = _correr(caso_fase_1, "--restaurar", "--confirmo", "unificar")
    assert codigo == 0, salida
    assert _estado(caso_fase_1) == antes


def test_f141_h1_r29_un_vinculo_perdido_aborta_sin_cambios(caso_fase_1, monkeypatch):
    import scripts.unificar_contratos_f141 as script

    original = script._aplicar_plan

    def _pierde_el_vinculo(con, plan, foto):
        from sqlalchemy import text
        remapeadas = original(con, plan, foto)
        con.execute(text("DELETE FROM albaran_documento_contratos WHERE document_id = :d"),
                    {"d": DX})
        return remapeadas

    monkeypatch.setattr(script, "_aplicar_plan", _pierde_el_vinculo)
    antes = _estado(caso_fase_1)
    codigo, salida = _correr(caso_fase_1, "--aplicar", "--confirmo", "unificar")
    assert codigo == 1 and "ABORTADO: (5)" in salida and salida.rstrip().endswith("ROLLBACK")
    assert _estado(caso_fase_1) == antes


# ------------------------------------------------------------------ #
# H2 de la review 1 · el DDL va antes del cerrojo (la tabla puede no existir)
# ------------------------------------------------------------------ #
def test_f141_h2_el_ddl_va_antes_del_cerrojo(caso, monkeypatch):
    import scripts.unificar_contratos_f141 as script

    orden: list[str] = []
    for nombre in ("_ddl", "_bloquear"):
        original = getattr(script, nombre)

        def _anota(con, _nombre=nombre, _original=original):
            orden.append(_nombre)
            return _original(con)

        monkeypatch.setattr(script, nombre, _anota)
    _correr(caso)
    assert orden == ["_ddl", "_bloquear"]


def test_f141_h2_sin_la_tabla_de_vinculos_la_crea_y_unifica(caso):
    ejecutar(caso, "DROP TABLE albaran_documento_contratos")
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0, salida
    assert len(_estado(caso)["vinculos"]) == 4


# ------------------------------------------------------------------ #
# H5 de la review 1 · cada control de R29 tiene un test que lo hace fallar
# ------------------------------------------------------------------ #
_ESTROPEAR = {
    # (2) la fila 2 (ctrpro 200) pasa a una línea con otro ctrpro
    "(2)": "UPDATE albaran_line_valuations SET matched_contrato_line_id = 10 WHERE id = 2",
    # (3) el documento D2 se queda sin su vínculo
    "(3)": "DELETE FROM albaran_documento_contratos WHERE document_id = 'doc-otro-1'",
    # (4) queda un ctrpro repetido
    "(4)": "INSERT INTO albaran_contrato_lines_merge (id, contrato_id, codigo_contrato, "
           "sigrid_ide, fetched_at_utc) VALUES (99, 6, 'OTRO/1', 100, 't')",
}


@pytest.mark.parametrize("control", sorted(_ESTROPEAR))
def test_f141_h5_r29_cada_control_aborta_sin_cambios(caso, monkeypatch, control):
    import scripts.unificar_contratos_f141 as script

    original = script._aplicar_plan

    def _estropea(con, plan, foto):
        from sqlalchemy import text
        remapeadas = original(con, plan, foto)
        con.execute(text(_ESTROPEAR[control]))
        return remapeadas

    monkeypatch.setattr(script, "_aplicar_plan", _estropea)
    antes = _estado(caso)
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 1 and f"ABORTADO: {control}" in salida, salida
    assert salida.rstrip().endswith("ROLLBACK")
    assert _estado(caso) == antes


# ------------------------------------------------------------------ #
# H4 de la review 1 (primera parte) · los documentos que se quedan sin su
# contrato: lo seleccionaron, pero no tienen copia propia ni vínculo (los que
# veían el contrato por el «Fix jun 2026» de sv4, que F-141 quitó)
# ------------------------------------------------------------------ #
_SIN_SU_CONTRATO = "  documentos con contrato seleccionado sin su contrato: "


def test_f141_h4_dry_run_cuenta_los_documentos_sin_su_contrato(caso):
    merge(caso, "doc-sin-copia")                   # selecciona CTSB26/0844
    merge(caso, "doc-sin-seleccion", seleccion=None)
    _, salida = _correr(caso)
    antes, despues = salida.split("DESPUÉS")
    assert _SIN_SU_CONTRATO + "1" in antes and _SIN_SU_CONTRATO + "0" in despues


def test_f141_h4_recuentos_cuenta_los_documentos_sin_su_contrato(caso):
    merge(caso, "doc-sin-copia")
    _, salida = _correr(caso, "--recuentos")
    assert _SIN_SU_CONTRATO + "1" in salida
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    _, salida = _correr(caso, "--recuentos")
    # (H4, segunda parte) La migración lo enlaza: ya no le falta su contrato.
    assert _SIN_SU_CONTRATO + "0" in salida


# ------------------------------------------------------------------ #
# H4 de la review 1 (segunda parte, humano 2026-12-16) · la migración
# enlaza los huérfanos con el canónico de su código + CIF + obra
# ------------------------------------------------------------------ #
def _huerfano(doc, codigo="CTSB26/0844", cif="B00000844", obra="0726"):
    from domain.services.unificacion_contratos import Huerfano

    return Huerfano(document_id=doc, codigo_contrato=codigo, cif_proveedor=cif,
                    codigo_obra=obra)


def test_f141_h4_planificar_enlaza_el_huerfano_con_el_canonico_de_su_identidad():
    from domain.services.unificacion_contratos import planificar

    # CIF con espacios y en minúsculas y la obra con 3 cifras: misma identidad.
    plan = planificar([_cab(1, doc="dA"), _cab(2, doc="dB", fetched="2026-12-12")], [],
                      huerfanos=[_huerfano("dH", cif=" b00000844 ", obra="726")])
    assert plan.huerfanos_enlazados == {"dH": 2}
    assert ("dH", 2) in plan.vinculos


def test_f141_h4_planificar_sin_canonico_o_con_dos_no_enlaza():
    from domain.services.unificacion_contratos import planificar

    plan = planificar(
        [_cab(1, doc="dA"), _cab(7, obra="726", ide=None)], [],
        huerfanos=[_huerfano("dSin", obra="0999"), _huerfano("dDos")])
    assert plan.huerfanos_enlazados == {}
    assert plan.huerfanos_sin_canonico == ["dSin"]
    assert plan.huerfanos_ambiguos == {"dDos": [1, 7]}
    assert {d for d, _ in plan.vinculos} == {"dA"}


def test_f141_h4_planificar_solo_huerfanos_enlazables_no_es_vacio():
    from domain.services.unificacion_contratos import planificar

    assert planificar([_cab(2)], [], huerfanos=[_huerfano("dH")]).vacio is False
    assert planificar([_cab(2)], [], huerfanos=[_huerfano("dH", obra="0999")]).vacio is True


H = "doc-huerfano"


def test_f141_h4_aplicar_enlaza_el_huerfano_con_el_canonico(caso):
    merge(caso, H)
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0, salida
    assert {"document_id": H, "contrato_id": 3} in _estado(caso)["vinculos"]
    assert "  huérfanos enlazados: 1" in salida


def test_f141_h4_sin_canonico_o_con_dos_no_enlaza_y_lo_lista(caso):
    merge(caso, "doc-sin-canonico", obra="0999")
    merge(caso, "doc-dos-canonicos", seleccion="OTRO/1")
    # Un segundo contrato OTRO/1 con la misma identidad salvo la obra, que en
    # una se guardó con 3 cifras: dos canónicos para el mismo documento.
    ejecutar(caso, "UPDATE albaran_contratos_merge SET codigo_obra = '0726', "
             "cif_proveedor = 'B00000844' WHERE id = 6")
    ejecutar(caso, "INSERT INTO albaran_contratos_merge (id, codigo_contrato, cif_proveedor, "
             "codigo_obra, fetched_at_utc) VALUES (7, 'OTRO/1', 'B00000844', '726', 't')")
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0, salida
    documentos = {v["document_id"] for v in _estado(caso)["vinculos"]}
    assert not {"doc-sin-canonico", "doc-dos-canonicos"} & documentos
    assert "  huérfanos sin contrato canónico: 1" in salida
    assert "  huérfanos con varios canónicos: 1" in salida
    assert "huérfano sin canónico: doc-sin-canonico (CTSB26/0844)" in salida
    assert "huérfano con varios canónicos: doc-dos-canonicos (OTRO/1) → [6, 7]" in salida


def test_f141_h4_restaurar_deshace_el_enlace_del_huerfano(caso):
    merge(caso, H)
    antes = _estado(caso)
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    codigo, salida = _correr(caso, "--restaurar", "--confirmo", "unificar")
    assert codigo == 0, salida
    assert _estado(caso) == antes


def test_f141_h4_segunda_pasada_no_hace_nada(caso):
    merge(caso, H)
    _correr(caso, "--aplicar", "--confirmo", "unificar")
    despues = _estado(caso)
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0 and "Nada que unificar" in salida, salida
    assert _estado(caso) == despues


def test_f141_h4_r29_un_documento_sin_su_contrato_aborta_sin_cambios(caso, monkeypatch):
    import scripts.unificar_contratos_f141 as script

    merge(caso, H)
    original = script._aplicar_plan

    def _deja_un_documento_sin_contrato(con, plan, foto):
        # Los vínculos cuadran (no salta el 5), pero un documento queda sin
        # el contrato que seleccionó: solo lo ve el recuento del control (6).
        from sqlalchemy import text
        remapeadas = original(con, plan, foto)
        con.execute(text("UPDATE albaran_documents_merge SET selected_contrato_codigo = "
                         "'NO/EXISTE' WHERE id = :d"), {"d": D2})
        return remapeadas

    monkeypatch.setattr(script, "_aplicar_plan", _deja_un_documento_sin_contrato)
    antes = _estado(caso)
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 1 and "ABORTADO: (6)" in salida, salida
    assert _estado(caso) == antes


# ------------------------------------------------------------------ #
# O1 de la review 2 · el --dry-run no deja tablas f141_respaldo_*
# ------------------------------------------------------------------ #
def test_f141_o1_dry_run_no_deja_respaldo(caso):
    codigo, salida = _correr(caso)
    assert codigo == 0 and salida.rstrip().endswith("ROLLBACK (dry-run)"), salida
    _, salida = _correr(caso, "--recuentos")
    assert "Respaldo: ninguna tabla f141_respaldo_*" in salida
    codigo, salida = _correr(caso, "--aplicar", "--confirmo", "unificar")
    assert codigo == 0, salida
