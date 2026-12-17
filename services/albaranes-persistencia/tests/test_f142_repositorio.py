# tests/test_f142_repositorio.py
"""F-142 · R18, R19 (T3) y R8, R15 (T4) · tabla ``proveedor_alias`` y merge.

- R18: DDL idempotente de ``proveedor_alias`` en ``_PHASE2_DDL`` y semilla
  B83814855 ~ B84200617 SOLO cuando la tabla no existía en ese arranque
  (D14): quitar el alias no lo resucita.
- R19: el repositorio de alias lee los pares por cualquiera de las dos
  columnas y devuelve ``alias_de`` sobre ellos.
- R8: ``aplicar_alias_proveedor`` escribe CIF, nombre, origen ``alias``,
  motivo y nota en una transacción, sin tocar ``review_required``.
- R15: la depuración de motivos retira ``proveedor_alias:`` (y su nota)
  cuando el CIF del merge ya no es el aplicado.

SQLite en un fichero temporal: el SQL es el real del repositorio.
"""
from __future__ import annotations

import json
import logging

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

ARIDOS, CORREDOR = "B83814855", "B84200617"


class _Fabrica:
    generation = 1

    def __init__(self, engine) -> None:
        self.engine = engine

    def ensure_database_and_engine(self):
        return None

    def create_session(self):
        return Session(self.engine)


def _sentencias_alias() -> list[str]:
    from infrastructure.database.phase2_ddl import _PHASE2_DDL

    return [s for s in _PHASE2_DDL if "proveedor_alias" in s]


@pytest.fixture()
def fabrica_alias(tmp_path, monkeypatch):
    """Fábrica sobre SQLite con ``_PHASE2_DDL`` reducido a lo de alias.

    SQLite no admite ``ADD COLUMN IF NOT EXISTS``: el resto del DDL de fase 2
    se prueba en sus propias features; aquí, el orden real de
    ``apply_phase2_ddl`` con las sentencias de esta tabla.
    """
    from infrastructure.database import phase2_ddl

    monkeypatch.setattr(phase2_ddl, "_PHASE2_DDL", tuple(_sentencias_alias()))
    engine = create_engine(f"sqlite:///{tmp_path / 'f142.db'}")
    return _Fabrica(engine)


def _pares(engine) -> list[tuple]:
    with engine.connect() as con:
        return [tuple(r) for r in con.execute(text(
            "SELECT cif, cif_alias, nombre, nombre_alias, creado_por FROM proveedor_alias "
            "ORDER BY cif, cif_alias"
        ))]


# ------------------------------------------------------------------ #
# R18 · DDL y semilla
# ------------------------------------------------------------------ #
def test_f142_r18_ddl_crea_la_tabla_con_las_columnas_del_diseno():
    import re

    creates = [s for s in _sentencias_alias() if s.lstrip().startswith("CREATE TABLE")]
    assert len(creates) == 1
    sql = re.sub(r"\s+", " ", creates[0]).strip()
    assert sql == (
        "CREATE TABLE IF NOT EXISTS proveedor_alias ("
        "cif VARCHAR(64) NOT NULL, cif_alias VARCHAR(64) NOT NULL, "
        "nombre VARCHAR(255), nombre_alias VARCHAR(255), "
        "creado_por VARCHAR(255), creado_at_utc VARCHAR(64) NOT NULL, "
        "PRIMARY KEY (cif, cif_alias), CHECK (cif <> cif_alias))"
    )
    for prohibido in ("DROP", "RENAME", "DELETE FROM", "UPDATE ", "ALTER TABLE", "INSERT"):
        assert prohibido not in sql.upper(), prohibido


def test_f142_r18_va_al_final_tras_albaran_altas_sigrid():
    from infrastructure.database.phase2_ddl import _PHASE2_DDL

    indice_alias = next(i for i, s in enumerate(_PHASE2_DDL) if "proveedor_alias" in s)
    indice_altas = max(i for i, s in enumerate(_PHASE2_DDL) if "albaran_altas_sigrid" in s)
    assert indice_alias > indice_altas


def test_f142_r18_semilla_es_el_par_canonico_de_corredor():
    from infrastructure.database.phase2_ddl import SEMILLA_PROVEEDOR_ALIAS
    from ruesma_comun.proveedores import par_canonico

    assert SEMILLA_PROVEEDOR_ALIAS == (
        (ARIDOS, "HORMIGONES Y ARIDOS CORREDOR, S.L.", CORREDOR, "HORMIGONES DEL CORREDOR, S.L."),
    )
    for cif, _, cif_alias, _ in SEMILLA_PROVEEDOR_ALIAS:
        assert par_canonico(cif_alias, cif) == (cif, cif_alias)


def test_f142_r18_primer_arranque_crea_la_tabla_con_la_semilla(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    assert not inspect(fabrica_alias.engine).has_table("proveedor_alias")
    apply_phase2_ddl(fabrica_alias)

    assert _pares(fabrica_alias.engine) == [(
        ARIDOS, CORREDOR, "HORMIGONES Y ARIDOS CORREDOR, S.L.",
        "HORMIGONES DEL CORREDOR, S.L.", "semilla F-142",
    )]
    with fabrica_alias.engine.connect() as con:
        fecha = con.execute(text("SELECT creado_at_utc FROM proveedor_alias")).scalar()
    assert fecha and fecha.startswith("20") and "T" in fecha


def test_f142_r18_dos_arranques_no_fallan_ni_duplican(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    apply_phase2_ddl(fabrica_alias)
    apply_phase2_ddl(fabrica_alias)
    assert len(_pares(fabrica_alias.engine)) == 1


def test_f142_r18_quitar_la_semilla_no_la_resucita(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    apply_phase2_ddl(fabrica_alias)
    with fabrica_alias.engine.begin() as con:
        con.execute(text("DELETE FROM proveedor_alias"))
    apply_phase2_ddl(fabrica_alias)
    assert _pares(fabrica_alias.engine) == []


def test_f142_r18_con_la_tabla_ya_creada_no_siembra(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl

    with fabrica_alias.engine.begin() as con:
        con.execute(text(_sentencias_alias()[0]))
    apply_phase2_ddl(fabrica_alias)
    assert _pares(fabrica_alias.engine) == []


def test_f142_r18_el_check_impide_un_par_consigo_mismo(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl
    from sqlalchemy.exc import IntegrityError

    apply_phase2_ddl(fabrica_alias)
    with pytest.raises(IntegrityError), fabrica_alias.engine.begin() as con:
        con.execute(text(
            "INSERT INTO proveedor_alias (cif, cif_alias, creado_at_utc) "
            "VALUES ('B1', 'B1', 'x')"
        ))


def test_f142_r18_schema_contribution_documenta_la_tabla():
    import infrastructure.database.schema_contribution as contribucion

    assert "proveedor_alias" in (contribucion.__doc__ or "")


# ------------------------------------------------------------------ #
# R19 · repositorio de alias
# ------------------------------------------------------------------ #
@pytest.fixture()
def repo_alias(fabrica_alias):
    from infrastructure.database.phase2_ddl import apply_phase2_ddl
    from infrastructure.database.sqlalchemy_proveedor_alias_repository import (
        SqlAlchemyProveedorAliasRepository,
    )

    apply_phase2_ddl(fabrica_alias)
    with fabrica_alias.engine.begin() as con:
        con.execute(text(
            "INSERT INTO proveedor_alias (cif, cif_alias, creado_at_utc) VALUES "
            "('B10000001', 'B20000002', 'x'), ('B20000002', 'B30000003', 'x'), "
            "('A81873903', 'B10000001', 'x')"
        ))
    return SqlAlchemyProveedorAliasRepository(fabrica_alias)


def test_f142_r19_lee_por_los_dos_lados_del_par(repo_alias):
    assert repo_alias.alias_de(ARIDOS) == [CORREDOR]
    assert repo_alias.alias_de(CORREDOR) == [ARIDOS]


def test_f142_r19_normaliza_el_cif_y_no_encadena(repo_alias):
    assert repo_alias.alias_de(" es-b10000001 ") == ["B20000002"]
    assert repo_alias.alias_de("B20000002") == ["B10000001", "B30000003"]


def test_f142_r19_sin_pares_o_cif_vacio_lista_vacia(repo_alias):
    assert repo_alias.alias_de("B99999999") == []
    assert repo_alias.alias_de("") == []
    assert repo_alias.alias_de(None) == []


def test_f142_r19_cumple_el_puerto():
    import inspect as ins

    from domain.ports.proveedor_alias_port import ProveedorAliasPort
    from infrastructure.database.sqlalchemy_proveedor_alias_repository import (
        SqlAlchemyProveedorAliasRepository,
    )

    assert list(ins.signature(ProveedorAliasPort.alias_de).parameters) == ["self", "cif"]
    assert list(ins.signature(SqlAlchemyProveedorAliasRepository.alias_de).parameters) == [
        "self", "cif",
    ]


# ------------------------------------------------------------------ #
# R8 · aplicar el alias al merge (SQL real sobre SQLite)
# ------------------------------------------------------------------ #
DOC = "doc-f142"
LEIDO, EFECTIVO = "B10000001", "B20000002"
MOTIVO_ALIAS = f"proveedor_alias:{LEIDO}>{EFECTIVO}"
NOTA_ALIAS = (
    f"[ALIAS] Proveedor: leído {LEIDO} (ARIDOS DEL GRUPO, S.L.) → {EFECTIVO} "
    "(HORMIGONES QUE FACTURA, S.L.)."
)


@pytest.fixture()
def repo_merge(tmp_path):
    from infrastructure.database.orm_models import AlbaranDocumentMergeOrm
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository,
    )

    engine = create_engine(f"sqlite:///{tmp_path / 'merge.db'}")
    # La tabla del ORM (``retirar_motivos_proveedor`` lee el merge por ORM)
    # más ``review_notes``, que el ORM no declara (la añade el DDL de sv3).
    AlbaranDocumentMergeOrm.__table__.create(engine)
    with engine.begin() as con:
        con.execute(text("ALTER TABLE albaran_documents_merge ADD COLUMN review_notes TEXT"))
        con.execute(text(
            "CREATE TABLE albaran_documents (id TEXT PRIMARY KEY, proveedor_cif TEXT, "
            "proveedor_nombre TEXT)"
        ))
        con.execute(text(
            "INSERT INTO albaran_documents_merge (id, proveedor_cif, proveedor_nombre, "
            "proveedor_cif_origen, review_required, review_reasons_json, review_notes, "
            "provider_origin, source_filename, source_mime_type, source_sha256, prompt_key, "
            "schema_name, model_name, raw_extraction_json, created_at_utc) VALUES "
            "(:d, :c, 'ARIDOS DEL GRUPO, S.L.', 'ia', 0, :m, :n, 'merge', 'f', 'm', 's', 'p', "
            "'s', 'm', '{}', 'x'), ('otro', 'B1', 'OTRO', 'ia', 0, NULL, NULL, 'merge', 'f', 'm', "
            "'s', 'p', 's', 'm', '{}', 'x')"
        ), {
            "d": DOC, "c": LEIDO,
            "m": json.dumps([f"proveedor_cif_no_casa:{LEIDO}", "fecha_albaran_fuera_de_rango:x"]),
            "n": "[NOTA] del revisor\n[ALIAS] Proveedor: una anterior",
        })
        con.execute(text("INSERT INTO albaran_documents VALUES ('crudo', :c, 'ARIDOS')"), {"c": LEIDO})
    repo = SqlAlchemyAlbaranRepository(_Fabrica(engine))
    repo._initialized_generation = 1
    return repo, engine


def _fila(engine, doc=DOC):
    with engine.connect() as con:
        return con.execute(text(
            "SELECT proveedor_cif, proveedor_nombre, proveedor_cif_origen, review_required, "
            "review_reasons_json, review_notes FROM albaran_documents_merge WHERE id = :d"
        ), {"d": doc}).one()


def _aplicar(repo, **cambios):
    datos = {"document_id": DOC, "cif": EFECTIVO, "nombre": "HORMIGONES QUE FACTURA, S.L.",
             "motivo": MOTIVO_ALIAS, "nota": NOTA_ALIAS}
    datos.update(cambios)
    repo.aplicar_alias_proveedor(**datos)


def test_f142_r8_aplica_cif_nombre_origen_motivo_y_nota(repo_merge):
    repo, engine = repo_merge
    _aplicar(repo)

    cif, nombre, origen, revision, motivos, notas = _fila(engine)
    assert (cif, nombre, origen) == (EFECTIVO, "HORMIGONES QUE FACTURA, S.L.", "alias")
    assert json.loads(motivos) == ["fecha_albaran_fuera_de_rango:x", MOTIVO_ALIAS]
    assert notas == f"[NOTA] del revisor\n{NOTA_ALIAS}"
    assert revision in (0, False)


def test_f142_r8_no_toca_review_required_si_ya_estaba(repo_merge):
    repo, engine = repo_merge
    with engine.begin() as con:
        con.execute(text("UPDATE albaran_documents_merge SET review_required = 1"))
    _aplicar(repo)
    assert _fila(engine)[3] in (1, True)


def test_f142_r8_idempotente_sin_duplicar_motivo_ni_nota(repo_merge):
    repo, engine = repo_merge
    _aplicar(repo)
    _aplicar(repo)
    _, _, _, _, motivos, notas = _fila(engine)
    assert json.loads(motivos).count(MOTIVO_ALIAS) == 1
    assert notas.count("[ALIAS] Proveedor") == 1


def test_f142_r8_no_toca_la_fila_cruda_ni_otros_merges(repo_merge):
    repo, engine = repo_merge
    _aplicar(repo)
    with engine.connect() as con:
        assert con.execute(text("SELECT proveedor_cif FROM albaran_documents")).scalar() == LEIDO
    assert _fila(engine, "otro")[:3] == ("B1", "OTRO", "ia")


def test_f142_r8_documento_inexistente_lanza_y_no_escribe(repo_merge):
    repo, engine = repo_merge
    with pytest.raises(KeyError):
        _aplicar(repo, document_id="no-existe")
    assert _fila(engine)[0] == LEIDO


def test_f142_r8_una_transaccion_si_falla_la_nota_nada_cambia(repo_merge, monkeypatch):
    repo, engine = repo_merge

    def _rota(**_):
        raise RuntimeError("fallo escribiendo la nota")

    monkeypatch.setattr(repo, "_sustituir_nota", _rota)
    with pytest.raises(RuntimeError):
        _aplicar(repo)
    assert _fila(engine)[:3] == (LEIDO, "ARIDOS DEL GRUPO, S.L.", "ia")


def test_f142_r8_constantes_en_el_dominio():
    from domain.models.header_resolution_models import (
        MOTIVO_PROVEEDOR_ALIAS,
        NOTA_ALIAS_AMBIGUO_PREFIJO,
        NOTA_PROVEEDOR_ALIAS_PREFIJO,
    )

    assert MOTIVO_PROVEEDOR_ALIAS == "proveedor_alias:"
    assert NOTA_PROVEEDOR_ALIAS_PREFIJO == "[ALIAS] Proveedor"
    assert NOTA_ALIAS_AMBIGUO_PREFIJO == "[AVISO] Alias"


def test_f142_r8_el_puerto_declara_aplicar_alias_proveedor():
    import inspect as ins

    from domain.ports.contrato_merge_repository_port import ContratoMergeRepository

    firma = ins.signature(ContratoMergeRepository.aplicar_alias_proveedor)
    assert list(firma.parameters) == ["self", "document_id", "cif", "nombre", "motivo", "nota"]
    assert all(
        p.kind is ins.Parameter.KEYWORD_ONLY for n, p in firma.parameters.items() if n != "self"
    )


# ------------------------------------------------------------------ #
# R15 · depurar motivos de proveedor con el alias
# ------------------------------------------------------------------ #
def test_f142_r15_el_motivo_de_alias_sigue_vivo_con_el_cif_aplicado():
    from infrastructure.database.sqlalchemy_albaran_repository import (
        depurar_motivos_proveedor,
        depurar_motivos_proveedor_con_alias,
    )

    original = json.dumps([MOTIVO_ALIAS])
    assert depurar_motivos_proveedor_con_alias(original, EFECTIVO) == (original, False, False)
    assert depurar_motivos_proveedor_con_alias(original, " b-20000002 ") == (original, False, False)
    assert depurar_motivos_proveedor(original, EFECTIVO) == (original, False)


def test_f142_r15_otro_cif_retira_el_motivo_de_alias_y_marca_la_nota():
    from infrastructure.database.sqlalchemy_albaran_repository import (
        depurar_motivos_proveedor,
        depurar_motivos_proveedor_con_alias,
    )

    original = json.dumps([MOTIVO_ALIAS, "otro_motivo"])
    nuevos, retiro_correccion, retiro_alias = depurar_motivos_proveedor_con_alias(original, LEIDO)
    assert json.loads(nuevos) == ["otro_motivo"]
    assert (retiro_correccion, retiro_alias) == (False, True)
    assert depurar_motivos_proveedor(original, LEIDO) == (nuevos, False)
    assert depurar_motivos_proveedor_con_alias(json.dumps([MOTIVO_ALIAS]), "B9") == (
        None, False, True,
    )


def test_f142_r15_el_alias_usa_el_cif_tras_el_ultimo_separador():
    from infrastructure.database.sqlalchemy_albaran_repository import (
        depurar_motivos_proveedor_con_alias,
    )

    raro = json.dumps(["proveedor_alias:A>B>B20000002"])
    assert depurar_motivos_proveedor_con_alias(raro, EFECTIVO)[2] is False
    assert depurar_motivos_proveedor_con_alias(raro, "B")[2] is True


def test_f142_r15_correccion_y_alias_se_marcan_por_separado():
    from infrastructure.database.sqlalchemy_albaran_repository import (
        depurar_motivos_proveedor_con_alias,
    )

    ambos = json.dumps([f"proveedor_cif_corregido:X>{LEIDO}", MOTIVO_ALIAS])
    nuevos, corr, alias = depurar_motivos_proveedor_con_alias(ambos, LEIDO)
    assert (json.loads(nuevos), corr, alias) == ([f"proveedor_cif_corregido:X>{LEIDO}"], False, True)
    nuevos, corr, alias = depurar_motivos_proveedor_con_alias(ambos, EFECTIVO)
    assert (json.loads(nuevos), corr, alias) == ([MOTIVO_ALIAS], True, False)


def test_f142_r15_retirar_motivos_quita_la_nota_de_alias(repo_merge):
    repo, engine = repo_merge
    _aplicar(repo)
    with engine.begin() as con:  # el revisor elige otro proveedor en sv4
        con.execute(text("UPDATE albaran_documents_merge SET proveedor_cif = 'B30000003'"))

    repo.retirar_motivos_proveedor(document_id=DOC, cif_actual="B30000003")

    _, _, _, _, motivos, notas = _fila(engine)
    assert json.loads(motivos) == ["fecha_albaran_fuera_de_rango:x"]
    assert notas == "[NOTA] del revisor"


def test_f142_r15_retirar_con_el_cif_aplicado_conserva_motivo_y_nota(repo_merge):
    repo, engine = repo_merge
    _aplicar(repo)
    repo.retirar_motivos_proveedor(document_id=DOC, cif_actual=EFECTIVO)
    _, _, _, _, motivos, notas = _fila(engine)
    assert MOTIVO_ALIAS in json.loads(motivos)
    assert NOTA_ALIAS in notas


def test_f142_r15_aplicar_alias_retira_la_correccion_caducada_y_su_nota(repo_merge):
    repo, engine = repo_merge
    with engine.begin() as con:
        con.execute(text(
            "UPDATE albaran_documents_merge SET review_reasons_json = :m, review_notes = :n"
        ), {"m": json.dumps([f"proveedor_cif_corregido:X>{LEIDO}"]),
            "n": "[CORREGIDO] Proveedor: leído X → B10000001"})
    _aplicar(repo)
    _, _, _, _, motivos, notas = _fila(engine)
    assert json.loads(motivos) == [MOTIVO_ALIAS]
    assert notas == NOTA_ALIAS


def test_f142_mutacion_si_no_se_sabe_si_existe_la_tabla_no_se_siembra(fabrica_alias, monkeypatch, caplog):
    """(Pasada de campaña, superviviente phase2_ddl.py:234, rama sin
    ejecutar) Si ``has_table`` falla, sin certeza no se siembra: la tabla se
    crea igual y queda vacía, con el error en el log."""
    import infrastructure.database.phase2_ddl as ddl

    class _InspectorRoto:
        def has_table(self, _nombre):
            raise RuntimeError("catálogo no disponible")

    monkeypatch.setattr(ddl, "inspect", lambda _engine: _InspectorRoto())
    with caplog.at_level(logging.ERROR):
        ddl.apply_phase2_ddl(fabrica_alias)
    assert _pares(fabrica_alias.engine) == []
    assert any("no se siembra" in r.getMessage() and r.exc_info for r in caplog.records)
