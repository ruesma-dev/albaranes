# tests/test_f142_alias_busqueda.py
"""F-142 · R5–R7, R9, R11–R14 (T5) · búsqueda del contrato con alias en sv3.

Orden (R5): caché con el leído → caché con cada alias → Sigrid con el leído →
Sigrid con cada alias; se para en el primer paso que da contratos. Si sale
por un alias, el merge pasa al alias ANTES de persistir los contratos (R7,
R8) y el sello lleva el CIF efectivo (R9). Varios alias con contrato en el
mismo paso ⇒ no se aplica ninguno (R11, D5). Sin red ni BBDD: dobles de
``f142_dobles`` con el orden de llamadas registrado.
"""
from __future__ import annotations

import logging

import pytest
from f142_dobles import (
    ALIAS,
    LEIDO,
    NOMBRE_ALIAS,
    NOMBRE_LEIDO,
    OBRA,
    OTRO_ALIAS,
    Alias,
    Cache,
    Cliente,
    RepoMem,
    contrato,
    servicio,
)

MOTIVO = f"proveedor_alias:{LEIDO}>{ALIAS}"


def _c_alias(codigo="CTSU99/0001", **kw):
    return contrato(codigo, ALIAS, nombre_proveedor=NOMBRE_ALIAS, **kw)


class _PdfSinUso:
    """pdf_storage presente (activa la degradación de la caché sin PDF);
    cualquier subida falla y el servicio la trata como best-effort."""

    def __getattr__(self, nombre):
        def _falla(*_a, **_k):
            raise RuntimeError(f"pdf_storage.{nombre} no disponible en el test")
        return _falla


def _montar(*, cache_hits=None, sigrid=(), alias=None, repo=None, error_con=None, con_cache=True):
    llamadas: list = []
    repo = repo or RepoMem()
    cache = Cache(cache_hits, llamadas=llamadas) if con_cache else None
    cliente = Cliente(sigrid, error_con=error_con, llamadas=llamadas)
    puerto = alias if alias is not None else Alias({LEIDO: [ALIAS]})
    return repo, cache, cliente, puerto, llamadas


def _buscar(repo, cliente, cache, puerto, *, force=False):
    return servicio(repo, cliente, cache=cache, alias=puerto).enrich_merge_document(
        merge_document_id="d", force_refetch=force,
    )


# ------------------------------------------------------------------ #
# R5 · orden de los pasos
# ------------------------------------------------------------------ #
def test_f142_r5_orden_completo_sin_contratos_en_ningun_paso():
    puerto = Alias({LEIDO: [ALIAS, OTRO_ALIAS]})
    repo, cache, cliente, puerto, llamadas = _montar(alias=puerto)

    assert _buscar(repo, cliente, cache, puerto) == 0
    assert llamadas == [
        ("cache", LEIDO), ("sigrid", LEIDO),
        ("cache", ALIAS), ("cache", OTRO_ALIAS),
        ("sigrid", ALIAS), ("sigrid", OTRO_ALIAS),
    ]
    assert repo.sellos == [(LEIDO, OBRA, "ninguno")]
    assert repo.cif == LEIDO and repo.alias_aplicados == []


def test_f142_r5_force_refetch_se_salta_los_dos_pasos_de_cache():
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, ALIAS): _c_alias()}, sigrid=[_c_alias("CTSU99/0002")],
    )
    assert _buscar(repo, cliente, cache, puerto, force=True) == 1
    assert llamadas == [("sigrid", LEIDO), ("sigrid", ALIAS)]
    assert repo.seleccion == "CTSU99/0002"


def test_f142_r5_el_leido_en_sigrid_gana_al_alias_en_cache():
    """(Review 1 H1, humano 2026-12-16, opción a) El leído siempre gana:
    Sigrid con el leído va antes que la caché del alias."""
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, ALIAS): _c_alias()}, sigrid=[contrato("CTX/1", LEIDO)],
    )
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO)]
    assert puerto.consultas == []
    assert repo.cif == LEIDO and repo.alias_aplicados == []
    assert repo.seleccion == "CTX/1"
    assert repo.sellos == [(LEIDO, OBRA, "encontrados")]


def test_f142_r5_cache_del_leido_sin_pdf_va_a_sigrid_con_el_leido():
    """(Review 1 H1) El caso de la review: el contrato del leído está en la
    caché pero sin PDF (se degrada a MISS para regenerarlo). Se va a Sigrid
    con el leído, no a la caché del alias."""
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, LEIDO): contrato("CTX/1", LEIDO, pdf=None), (OBRA, ALIAS): _c_alias()},
        sigrid=[contrato("CTX/1", LEIDO, pdf=None)],
    )
    resultado = servicio(
        repo, cliente, cache=cache, alias=puerto, pdf_storage=_PdfSinUso(),
    ).enrich_merge_document(merge_document_id="d")
    assert resultado == 1
    assert llamadas[:2] == [("cache", LEIDO), ("sigrid", LEIDO)]
    assert ("cache", ALIAS) not in llamadas and puerto.consultas == []
    assert repo.cif == LEIDO and repo.alias_aplicados == []


def test_f142_r5_cache_del_leido_fuera_de_vigencia_va_a_sigrid_con_el_leido():
    """(Review 1 H1) La caché no da el contrato del leído para la fecha del
    albarán (vigencia: la caché real devuelve None): Sigrid con el leído."""
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, ALIAS): _c_alias()}, sigrid=[contrato("CTX/1", LEIDO)],
    )
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert ("cache", ALIAS) not in llamadas
    assert repo.cif == LEIDO


def test_f142_r5_sin_contrato_del_leido_la_cache_del_alias_ahorra_sigrid_del_alias():
    """(Opción a) Tras Sigrid(leído) sin contratos, la caché del alias va
    antes que Sigrid con el alias."""
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, ALIAS): _c_alias()}, sigrid=[_c_alias("CTSU99/0002")],
    )
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO), ("cache", ALIAS)]
    assert repo.cif == ALIAS and repo.seleccion == "CTSU99/0001"


def test_f142_r5_sin_cache_va_de_sigrid_leido_a_sigrid_alias():
    repo, cache, cliente, puerto, llamadas = _montar(sigrid=[_c_alias()], con_cache=False)
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert llamadas == [("sigrid", LEIDO), ("sigrid", ALIAS)]
    assert repo.cif == ALIAS


def test_f142_r5_el_puerto_se_consulta_con_el_leido_normalizado():
    repo = RepoMem(cif=" b-10000001 ")
    puerto = Alias({LEIDO: [ALIAS]})
    _, cache, cliente, _, _ = _montar(sigrid=[_c_alias()])
    _buscar(repo, cliente, cache, puerto)
    assert puerto.consultas == [LEIDO]
    assert repo.cif == ALIAS


# ------------------------------------------------------------------ #
# R6 · con contratos del leído, ningún alias
# ------------------------------------------------------------------ #
def test_f142_r6_hit_de_cache_del_leido_no_consulta_alias():
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, LEIDO): contrato("CTL/1", LEIDO, nombre_proveedor="CANON")},
    )
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert llamadas == [("cache", LEIDO)]
    assert puerto.consultas == []
    assert repo.sellos == [(LEIDO, OBRA, "encontrados")]
    assert (repo.cif, repo.nombre, repo.seleccion) == (LEIDO, "CANON", "CTL/1")
    assert repo.motivos == [] and repo.notas is None


def test_f142_r6_sigrid_del_leido_no_consulta_alias():
    repo, cache, cliente, puerto, llamadas = _montar(sigrid=[contrato("CTL/1", LEIDO), _c_alias()])
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO)]  # opción a: ni la caché del alias
    assert puerto.consultas == []
    assert (repo.cif, repo.seleccion, repo.origen_seleccion) == (LEIDO, "CTL/1", "auto_unico")
    assert repo.alias_aplicados == [] and repo.sellos == [(LEIDO, OBRA, "encontrados")]


def test_f142_r6_force_con_contratos_del_leido_no_consulta_el_puerto():
    repo, cache, cliente, puerto, llamadas = _montar(sigrid=[contrato("CTL/1", LEIDO)])
    _buscar(repo, cliente, cache, puerto, force=True)
    assert puerto.consultas == [] and llamadas == [("sigrid", LEIDO)]


# ------------------------------------------------------------------ #
# R7, R9 · el contrato sale por el alias
# ------------------------------------------------------------------ #
def test_f142_r7_por_sigrid_aplica_el_alias_antes_de_persistir_y_usa_el_cif_efectivo():
    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias()])

    assert _buscar(repo, cliente, cache, puerto) == 1

    assert repo.eventos[:2] == ["aplicar_alias", "upsert_contratos"]
    assert repo.desde_cache == [False]  # (F-141 R6) respuesta completa: marca bajas
    assert repo.alias_aplicados == [{
        "cif": ALIAS, "nombre": NOMBRE_ALIAS, "motivo": MOTIVO,
        "nota": repo.alias_aplicados[0]["nota"],
    }]
    assert (repo.cif, repo.nombre, repo.origen) == (ALIAS, NOMBRE_ALIAS, "alias")
    assert [c.codigo_contrato for c in repo.contratos] == ["CTSU99/0001"]
    assert (repo.seleccion, repo.origen_seleccion) == ("CTSU99/0001", "auto_unico")
    assert cache.pdf_paths_pedidos == [ALIAS]
    assert [c.cif_proveedor for c in cache.upserts] == [ALIAS]
    assert repo.sellos == [(ALIAS, OBRA, "encontrados")]


def test_f142_r7_por_cache_aplica_el_alias_copia_selecciona_y_sella():
    repo, cache, cliente, puerto, _ = _montar(cache_hits={(OBRA, ALIAS): _c_alias()})

    assert _buscar(repo, cliente, cache, puerto) == 1

    assert repo.eventos == ["aplicar_alias", "upsert_contratos"]
    assert repo.desde_cache == [True]  # (F-141 R7) la caché solo vincula
    assert repo.cif == ALIAS and repo.origen == "alias"
    assert repo.seleccion == "CTSU99/0001"
    assert repo.nombre == NOMBRE_ALIAS
    assert repo.sellos == [(ALIAS, OBRA, "encontrados")]


def test_f142_r7_la_nota_dice_leido_alias_y_obra():
    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias()])
    repo_hdr = repo

    class _ConCabecera:
        proveedor_nombre = NOMBRE_LEIDO

    repo_hdr.get_merge_header_for_resolution = lambda **_: _ConCabecera()
    _buscar(repo, cliente, cache, puerto)

    nota = repo.alias_aplicados[0]["nota"]
    assert nota.startswith("[ALIAS] Proveedor: ")
    assert f"leído {LEIDO} ({NOMBRE_LEIDO}) → {ALIAS} ({NOMBRE_ALIAS})" in nota
    assert f"obra {OBRA}" in nota
    assert "«Alias»" in nota


def test_f142_r7_sin_nombre_leido_la_nota_no_inventa():
    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias()])
    _buscar(repo, cliente, cache, puerto)
    assert f"leído {LEIDO} → {ALIAS} ({NOMBRE_ALIAS})" in repo.alias_aplicados[0]["nota"]


def test_f142_r7_log_de_aviso_con_el_paso(caplog):
    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias()])
    with caplog.at_level(logging.WARNING):
        _buscar(repo, cliente, cache, puerto)
    assert any(
        f"ALIAS leido={LEIDO} efectivo={ALIAS} paso=sigrid obra={OBRA}" in r.getMessage()
        for r in caplog.records
    )


def test_f142_r7_varios_contratos_del_alias_usan_el_selector_de_siempre():
    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias("CTA/1"), _c_alias("CTA/2")])
    assert _buscar(repo, cliente, cache, puerto) == 2
    assert repo.cif == ALIAS and repo.seleccion is None
    assert repo.sellos == [(ALIAS, OBRA, "encontrados")]


def test_f142_r7_fallo_aplicando_el_alias_no_deja_contratos_ajenos():
    repo, cache, cliente, puerto, _ = _montar(
        sigrid=[_c_alias()], repo=RepoMem(falla_aplicar_alias=True),
    )
    assert _buscar(repo, cliente, cache, puerto) == 0
    assert repo.contratos == [] and repo.seleccion is None
    assert repo.cif == LEIDO
    assert repo.sellos == [(LEIDO, OBRA, "ninguno")]
    assert cache.upserts == []


def test_f142_r7_fallo_aplicando_el_alias_desde_la_cache_tampoco_copia():
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, ALIAS): _c_alias()}, repo=RepoMem(falla_aplicar_alias=True),
    )
    assert _buscar(repo, cliente, cache, puerto) == 0
    assert repo.contratos == [] and repo.seleccion is None
    assert repo.sellos == [(LEIDO, OBRA, "ninguno")]
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO), ("cache", ALIAS)]


# ------------------------------------------------------------------ #
# R11 · varios alias con contrato en el mismo paso
# ------------------------------------------------------------------ #
def test_f142_r11_dos_alias_en_sigrid_no_aplica_ninguno():
    puerto = Alias({LEIDO: [ALIAS, OTRO_ALIAS]})
    repo, cache, cliente, puerto, _ = _montar(
        alias=puerto, sigrid=[_c_alias(), contrato("CTO/1", OTRO_ALIAS)],
    )
    repo.notas = "[AVISO] Alias: una anterior"

    assert _buscar(repo, cliente, cache, puerto) == 0

    assert repo.alias_aplicados == [] and repo.contratos == []
    assert repo.cif == LEIDO and repo.seleccion is None
    assert repo.sellos == [(LEIDO, OBRA, "ninguno")]
    assert repo.notas.count("[AVISO] Alias") == 1
    assert ALIAS in repo.notas and OTRO_ALIAS in repo.notas
    assert "una anterior" not in repo.notas


def test_f142_r11_dos_alias_en_cache_no_sigue_a_sigrid():
    puerto = Alias({LEIDO: [ALIAS, OTRO_ALIAS]})
    repo, cache, cliente, puerto, llamadas = _montar(
        alias=puerto,
        cache_hits={(OBRA, ALIAS): _c_alias(), (OBRA, OTRO_ALIAS): contrato("CTO/1", OTRO_ALIAS)},
        sigrid=[contrato("CTS/1", ALIAS)],
    )
    assert _buscar(repo, cliente, cache, puerto) == 0
    assert llamadas == [
        ("cache", LEIDO), ("sigrid", LEIDO), ("cache", ALIAS), ("cache", OTRO_ALIAS),
    ]
    assert repo.contratos == [] and repo.sellos == [(LEIDO, OBRA, "ninguno")]
    assert "[AVISO] Alias" in repo.notas


def test_f142_r11_un_solo_alias_con_contrato_entre_varios_se_aplica():
    puerto = Alias({LEIDO: [ALIAS, OTRO_ALIAS]})
    repo, cache, cliente, puerto, _ = _montar(alias=puerto, sigrid=[_c_alias()])
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert repo.cif == ALIAS


def test_f142_r11_el_aviso_anterior_se_retira_cuando_ya_no_hay_ambiguedad():
    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias()])
    repo.notas = "[AVISO] Alias: una anterior"
    _buscar(repo, cliente, cache, puerto)
    assert "[AVISO] Alias" not in (repo.notas or "")


# ------------------------------------------------------------------ #
# R12 · leer los alias falla
# ------------------------------------------------------------------ #
def test_f142_r12_fallo_del_puerto_busca_solo_con_el_leido(caplog):
    repo, cache, cliente, _, llamadas = _montar(sigrid=[_c_alias()])
    puerto = Alias(error=True)
    with caplog.at_level(logging.ERROR):
        assert _buscar(repo, cliente, cache, puerto) == 0
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO)]
    assert repo.sellos == [(LEIDO, OBRA, "ninguno")]
    assert any(r.exc_info for r in caplog.records)


def test_f142_r12_se_lee_el_puerto_una_sola_vez():
    puerto = Alias({LEIDO: [ALIAS]})
    repo, cache, cliente, puerto, _ = _montar(alias=puerto)
    _buscar(repo, cliente, cache, puerto)
    assert puerto.consultas == [LEIDO]


# ------------------------------------------------------------------ #
# R13 · Sigrid falla
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("cae", [LEIDO, ALIAS])
def test_f142_r13_sigrid_falla_sella_error_con_el_leido_sin_alias(cae):
    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias()], error_con={cae})
    assert _buscar(repo, cliente, cache, puerto) == 0
    assert repo.sellos == [(LEIDO, OBRA, "error")]
    assert repo.alias_aplicados == [] and repo.contratos == [] and repo.cif == LEIDO


def test_f142_r13_si_falla_el_leido_no_se_prueba_el_alias():
    repo, cache, cliente, puerto, llamadas = _montar(sigrid=[_c_alias()], error_con={LEIDO})
    _buscar(repo, cliente, cache, puerto)
    assert ("sigrid", ALIAS) not in llamadas


# ------------------------------------------------------------------ #
# R14 · repetir la búsqueda con el merge ya en el alias
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("force", [False, True])
def test_f142_r14_idempotente_la_segunda_busqueda_encuentra_con_el_leido(force):
    puerto = Alias({LEIDO: [ALIAS], ALIAS: [LEIDO]})
    repo, cache, cliente, puerto, llamadas = _montar(alias=puerto, sigrid=[_c_alias()])
    _buscar(repo, cliente, cache, puerto, force=force)
    nota, motivos = repo.notas, list(repo.motivos)
    llamadas.clear()

    assert _buscar(repo, cliente, cache, puerto, force=force) == 1

    assert llamadas[0][1] == ALIAS
    assert all(cif == ALIAS for _, cif in llamadas)
    assert len(repo.alias_aplicados) == 1
    assert repo.notas == nota and repo.motivos == motivos
    assert repo.sellos[-1] == (ALIAS, OBRA, "encontrados")


# ------------------------------------------------------------------ #
# R17 · sin puerto, como antes
# ------------------------------------------------------------------ #
def test_f142_r17_sin_puerto_no_busca_alias_ni_toca_el_merge():
    llamadas: list = []
    repo = RepoMem()
    cliente = Cliente([_c_alias()], llamadas=llamadas)
    n = servicio(repo, cliente, cache=Cache(llamadas=llamadas)).enrich_merge_document(
        merge_document_id="d",
    )
    assert n == 0
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO)]
    assert repo.cif == LEIDO and repo.sellos == [(LEIDO, OBRA, "ninguno")]


def test_f142_r7_alias_aplicado_desde_cache_sin_poder_copiar_sigue_a_sigrid_con_el_alias():
    """Si el merge ya pasó al alias y falla copiar el contrato cacheado, la
    búsqueda sigue a Sigrid con el alias (ya es el CIF del merge) y no
    vuelve a probar alias."""
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, ALIAS): _c_alias()}, sigrid=[_c_alias("CTSU99/0002")],
    )
    copias = {"n": 0}
    original = repo.upsert_contratos

    def _upsert(*, document_id, contratos, desde_cache=False):
        copias["n"] += 1
        if copias["n"] == 1:
            assert desde_cache is True  # la copia de la caché
            raise RuntimeError("fallo copiando la caché")
        original(document_id=document_id, contratos=contratos, desde_cache=desde_cache)

    repo.upsert_contratos = _upsert
    assert _buscar(repo, cliente, cache, puerto) == 1
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO), ("cache", ALIAS), ("sigrid", ALIAS)]
    assert len(repo.alias_aplicados) == 1
    assert repo.desde_cache == [False]  # el de Sigrid con el alias
    assert repo.sellos == [(ALIAS, OBRA, "encontrados")]


# ------------------------------------------------------------------ #
# R10 (T6) · caso real con datos sintéticos, repositorio real sobre SQLite
# ------------------------------------------------------------------ #
@pytest.fixture()
def bbdd_r10(tmp_path):
    """Merge, contratos y ``proveedor_alias`` reales (ORM + DDL de sv3)."""
    import infrastructure.database.orm_contrato_models  # noqa: F401 - registra las tablas
    from infrastructure.database.orm_models import Base
    from infrastructure.database.phase2_ddl import _PHASE2_DDL
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository,
    )
    from infrastructure.database.sqlalchemy_proveedor_alias_repository import (
        SqlAlchemyProveedorAliasRepository,
    )
    from sqlalchemy import create_engine, text
    from sqlalchemy.orm import Session

    engine = create_engine(f"sqlite:///{tmp_path / 'r10.db'}")
    Base.metadata.create_all(engine)
    with engine.begin() as con:
        for columna in ("review_notes TEXT", "selected_contrato_codigo TEXT",
                        "selected_contrato_origen TEXT"):
            con.execute(text(f"ALTER TABLE albaran_documents_merge ADD COLUMN {columna}"))
        con.execute(text(next(s for s in _PHASE2_DDL if "proveedor_alias" in s)))
        con.execute(text(
            "INSERT INTO proveedor_alias (cif, cif_alias, creado_at_utc) "
            "VALUES (:a, :b, '2026-12-15T00:00:00+00:00')"
        ), {"a": LEIDO, "b": ALIAS})
        con.execute(text(
            "INSERT INTO albaran_documents_merge (id, proveedor_cif, proveedor_nombre, "
            "proveedor_cif_origen, obra_codigo, fecha, review_required, provider_origin, "
            "source_filename, source_mime_type, source_sha256, prompt_key, schema_name, "
            "model_name, raw_extraction_json, created_at_utc) VALUES (:d, :c, :n, 'ia', :o, "
            "'2026-12-01', 0, 'merge', 'f.pdf', 'application/pdf', 's', 'p', 's', 'm', '{}', 'x')"
        ), {"d": "d", "c": LEIDO, "n": NOMBRE_LEIDO, "o": OBRA})

    class _Fabrica:
        generation = 1

        def ensure_database_and_engine(self):
            return None

        def create_session(self):
            return Session(engine)

    repo = SqlAlchemyAlbaranRepository(_Fabrica())
    repo._initialized_generation = 1
    return repo, SqlAlchemyProveedorAliasRepository(_Fabrica()), engine


@pytest.mark.parametrize("force", [False, True])
def test_f142_r10_caso_real_sintetico_el_merge_pasa_al_alias(bbdd_r10, force):
    import json

    from sqlalchemy import text

    repo, alias_repo, engine = bbdd_r10
    cliente = Cliente([contrato("CTSU99/0001", ALIAS, nombre_proveedor=NOMBRE_ALIAS)])

    n = servicio(repo, cliente, cache=Cache(), alias=alias_repo).enrich_merge_document(
        merge_document_id="d", force_refetch=force,
    )

    assert n == 1
    with engine.connect() as con:
        fila = con.execute(text(
            "SELECT proveedor_cif, proveedor_nombre, proveedor_cif_origen, "
            "selected_contrato_codigo, selected_contrato_origen, contratos_busqueda_cif, "
            "contratos_busqueda_obra, contratos_busqueda_resultado, review_reasons_json, "
            "review_notes, review_required FROM albaran_documents_merge WHERE id = 'd'"
        )).one()
        contratos = con.execute(text(
            "SELECT codigo_contrato, cif_proveedor FROM albaran_contratos_merge"
        )).all()
    (cif, nombre, origen, sel, origen_sel, sello_cif, sello_obra, sello, motivos, notas,
     revision) = fila
    assert (cif, nombre, origen) == (ALIAS, NOMBRE_ALIAS, "alias")
    assert (sel, origen_sel) == ("CTSU99/0001", "auto_unico")
    assert (sello_cif, sello_obra, sello) == (ALIAS, OBRA, "encontrados")
    assert json.loads(motivos) == [f"proveedor_alias:{LEIDO}>{ALIAS}"]
    assert notas.startswith(f"[ALIAS] Proveedor: leído {LEIDO} ({NOMBRE_LEIDO}) → {ALIAS}")
    assert revision in (0, False)
    assert [tuple(c) for c in contratos] == [("CTSU99/0001", ALIAS)]


def test_f142_r10_repetir_la_busqueda_no_duplica_motivo_ni_nota(bbdd_r10):
    import json

    from sqlalchemy import text

    repo, alias_repo, engine = bbdd_r10
    cliente = Cliente([contrato("CTSU99/0001", ALIAS, nombre_proveedor=NOMBRE_ALIAS)])
    for _ in range(2):
        servicio(repo, cliente, cache=Cache(), alias=alias_repo).enrich_merge_document(
            merge_document_id="d", force_refetch=True,
        )
    with engine.connect() as con:
        motivos, notas = con.execute(text(
            "SELECT review_reasons_json, review_notes FROM albaran_documents_merge"
        )).one()
    assert json.loads(motivos) == [f"proveedor_alias:{LEIDO}>{ALIAS}"]
    assert notas.count("[ALIAS] Proveedor") == 1


# ------------------------------------------------------------------ #
# R16, R17 (T7) · rutas que buscan contratos y composición
# ------------------------------------------------------------------ #
def test_f142_r16_reenrich_by_merge_id_aplica_el_alias():
    """``MensajePersistencia(force=True)`` de sv4 ⇒ ``reenrich_by_merge_id``."""
    from application.pipelines.persist_albaran_pipeline import PersistAlbaranPipeline

    repo, cache, cliente, puerto, llamadas = _montar(sigrid=[_c_alias()])
    pipeline = PersistAlbaranPipeline(
        repository=repo, document_storage=None, normalizer=None,
        contrato_enrichment_service=servicio(repo, cliente, cache=cache, alias=puerto),
    )
    assert pipeline.reenrich_by_merge_id(merge_document_id="d", force_refetch=True) is True
    assert llamadas == [("sigrid", LEIDO), ("sigrid", ALIAS)]
    assert repo.cif == ALIAS and repo.seleccion == "CTSU99/0001"


def test_f142_r16_las_rutas_nueva_y_duplicado_pasan_por_el_mismo_servicio():
    """Documento nuevo, duplicado y reenriquecido llaman al MISMO paso
    (``_enrich_contratos_safely`` ⇒ ``enrich_merge_document``): el alias va
    dentro del servicio y lo heredan las tres."""
    import inspect as ins

    from application.pipelines import persist_albaran_pipeline as modulo

    fuente = ins.getsource(modulo.PersistAlbaranPipeline)
    assert fuente.count("self._enrich_contratos_safely(") == 3
    assert fuente.count("self._contrato_enrichment_service.enrich_merge_document(") == 1


def test_f142_r16_refetch_del_portal_aplica_el_alias():
    from application.services.contrato_refetch_service import ContratoRefetchService

    repo, cache, cliente, puerto, _ = _montar(sigrid=[_c_alias()])
    refetch = ContratoRefetchService(
        enrichment=servicio(repo, cliente, cache=cache, alias=puerto), repository=repo,
    )
    resultado = refetch.refetch(document_id="d")
    assert resultado.status == "found_single"
    assert resultado.selected_contrato_codigo == "CTSU99/0001"
    assert repo.cif == ALIAS and repo.origen == "alias"


@pytest.mark.parametrize("modulo", ["interface_adapters/composition.py", "interface_adapters/api/app.py"])
def test_f142_r17_los_dos_puntos_de_composicion_inyectan_el_puerto(modulo):
    from pathlib import Path

    fuente = " ".join(
        (Path(__file__).resolve().parents[1] / modulo).read_text(encoding="utf-8").split()
    )
    assert "SqlAlchemyProveedorAliasRepository" in fuente
    assert "alias=SqlAlchemyProveedorAliasRepository(session_factory)" in fuente
    bloque = fuente.split("contrato_enrichment_service = ContratoEnrichmentService(", 1)[1]
    assert "alias=SqlAlchemyProveedorAliasRepository(session_factory)" in bloque.split(
        "enabled=True", 1
    )[0]


# ------------------------------------------------------------------ #
# Review 1 · H2: el aviso de alias ambiguo no sobrevive a una búsqueda
# que ya no lo justifica (el revisor eligió a uno de los candidatos y
# ahora el leído tiene contrato, o el puerto falla).
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("en_cache", [True, False])
def test_f142_h2_el_aviso_se_retira_si_el_leido_ya_tiene_contrato(en_cache):
    repo = RepoMem(cif=ALIAS)
    repo.notas = "[AVISO] Alias: no se ha aplicado ninguno\n[OTRA] se queda"
    cache_hits = {(OBRA, ALIAS): _c_alias()} if en_cache else None
    sigrid = () if en_cache else [_c_alias()]
    repo, cache, cliente, puerto, llamadas = _montar(
        repo=repo, cache_hits=cache_hits, sigrid=sigrid,
        alias=Alias({ALIAS: [LEIDO, OTRO_ALIAS]}),
    )

    assert _buscar(repo, cliente, cache, puerto) == 1

    if en_cache:  # R6: con contrato del leído en la caché, ni se consultan
        assert puerto.consultas == []
    assert "[AVISO] Alias" not in (repo.notas or "")
    assert "[OTRA] se queda" in repo.notas


def test_f142_h2_el_aviso_se_retira_si_falla_el_puerto():
    repo, cache, cliente, _, _ = _montar()
    repo.notas = "[AVISO] Alias: no se ha aplicado ninguno"
    assert _buscar(repo, cliente, cache, Alias(error=True)) == 0
    assert "[AVISO] Alias" not in (repo.notas or "")


def test_f142_mutacion_el_arranque_dice_si_hay_puerto_de_alias(caplog):
    """(Pasada de campaña, superviviente contrato_enrichment_service.py:128)
    La línea de arranque dice si el puerto de alias está cableado (R17): es
    lo que se mira en el log tras desplegar."""
    with caplog.at_level(logging.INFO):
        servicio(RepoMem(), Cliente(), alias=Alias())
        servicio(RepoMem(), Cliente())
    lineas = [r.getMessage() for r in caplog.records if "INSTANCIADO" in r.getMessage()]
    assert "alias=Alias)" in lineas[0] and "alias=None)" in lineas[1]


def test_f142_mutacion_alias_de_cache_sin_copiar_y_sigrid_falla_sella_error_con_el_alias():
    """(Pasada de campaña, superviviente :333, rama sin ejecutar) El merge ya
    pasó al alias desde la caché, no se pudo copiar el contrato y Sigrid
    falla con el alias: 0, sello ``error`` con el alias (ya es el CIF del
    merge, O2 de la review) y sin contratos."""
    repo, cache, cliente, puerto, llamadas = _montar(
        cache_hits={(OBRA, ALIAS): _c_alias()}, error_con={ALIAS},
    )

    def _upsert(*, document_id, contratos, desde_cache=False):
        raise RuntimeError("fallo copiando la caché")

    repo.upsert_contratos = _upsert
    assert _buscar(repo, cliente, cache, puerto) == 0
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO), ("cache", ALIAS), ("sigrid", ALIAS)]
    assert repo.sellos == [(ALIAS, OBRA, "error")]
    assert repo.contratos == [] and repo.seleccion is None
