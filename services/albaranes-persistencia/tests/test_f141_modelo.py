# tests/test_f141_modelo.py
"""F-141 · R1–R9 · sv3 guarda cada contrato de Sigrid una sola vez.

- R1/R2: un contrato por ``sigrid_ide`` (o por código + CIF + obra) y una
  línea por ``ctrpro``, aunque lo usen varios albaranes.
- R3: enriquecer VINCULA el documento al contrato (lo crea si falta).
- R4: el PDF reutilizado no pierde el ``sigrid_ide`` (fallo de la spec
  anterior, D6).
- R5: refrescar actualiza las líneas en su sitio, sin cambiar su ``id``.
- R6: la línea que ya no viene en la respuesta completa se marca de baja.
- R7: el acierto de la caché solo vincula.
- R8: borrar o reingresar un documento borra sus vínculos, no los contratos.
- R9: un cerrojo por contrato en PostgreSQL.

SQLite en un fichero temporal (``f141_bbdd``) y dobles de Sigrid; sin red.
"""
from __future__ import annotations

import logging

import pytest
from f141_bbdd import (
    CIF,
    CODIGO,
    CTR_IDE,
    OBRA,
    contrato,
    contratos,
    ejecutar,
    linea,
    lineas,
    merge,
    motor,
    repositorio,
    vinculos,
)
from sqlalchemy.orm import Session

DOC_A, DOC_B, DOC_C = "doc-12781", "doc-12790", "doc-12800"


@pytest.fixture
def bbdd(tmp_path):
    engine = motor(tmp_path)
    for doc in (DOC_A, DOC_B, DOC_C):
        merge(engine, doc)
    return engine, repositorio(engine)


def _dos_lineas(precio_1: float = 10.0):
    return [linea(91, precio=precio_1, pos=1), linea(92, precio=20.0, pos=2)]


# ------------------------------------------------------------------ #
# R1 · R2 · R3: un contrato y una línea por ctrpro, vinculados
# ------------------------------------------------------------------ #
def test_f141_r1_r3_dos_albaranes_con_el_mismo_contrato_un_solo_contrato(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato(_dos_lineas())])
    filas = contratos(engine)
    assert len(filas) == 1
    assert filas[0]["sigrid_ide"] == CTR_IDE
    assert filas[0]["document_id"] is None  # el contrato no es de ningún albarán
    assert vinculos(engine) == [(DOC_A, filas[0]["id"]), (DOC_B, filas[0]["id"])]


def test_f141_r2_una_linea_por_ctrpro(bbdd):
    engine, repo = bbdd
    for doc in (DOC_A, DOC_B, DOC_C):
        repo.upsert_contratos(document_id=doc, contratos=[contrato(_dos_lineas())])
    filas = lineas(engine)
    assert sorted(f["sigrid_ide"] for f in filas) == [91, 92]
    assert {f["contrato_id"] for f in filas} == {contratos(engine)[0]["id"]}


def test_f141_r1_sin_sigrid_ide_la_identidad_es_codigo_cif_y_obra(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(ide=None)])
    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato(ide=None)])
    # El mismo código con otro CIF es OTRO contrato (en Sigrid hay 435 así).
    repo.upsert_contratos(document_id=DOC_C, contratos=[contrato(ide=None, cif="A99999999")])
    filas = contratos(engine)
    assert [(f["codigo_contrato"], f["cif_proveedor"]) for f in filas] == [
        (CODIGO, CIF), (CODIGO, "A99999999"),
    ]
    assert vinculos(engine) == [
        (DOC_A, filas[0]["id"]), (DOC_B, filas[0]["id"]), (DOC_C, filas[1]["id"]),
    ]


def test_f141_r3_enriquecer_dos_veces_no_duplica_el_vinculo(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    assert len(contratos(engine)) == 1
    assert len(vinculos(engine)) == 1


def test_f141_r3_actualiza_la_copia_existente_y_la_vincula(bbdd):
    """Antes de migrar: hay una copia de otro albarán. Se actualiza esa (la de
    ``sigrid_ide``, la más reciente) y se vincula; no se crea otra."""
    engine, repo = bbdd
    ejecutar(engine, "INSERT INTO albaran_contratos_merge (id, document_id, sigrid_ide, "
             "codigo_contrato, cif_proveedor, codigo_obra, nombre_contrato, fetched_at_utc) "
             "VALUES (5, :d, :ide, :c, :cif, :o, 'VIEJO', '2026-12-01')",
             d=DOC_B, ide=CTR_IDE, c=CODIGO, cif=CIF, o=OBRA)
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(nombre="NUEVO")])
    filas = contratos(engine)
    assert [(f["id"], f["document_id"], f["nombre_contrato"]) for f in filas] == [
        (5, DOC_B, "NUEVO"),
    ]
    assert vinculos(engine) == [(DOC_A, 5)]


# ------------------------------------------------------------------ #
# R4 · el PDF reutilizado conserva el sigrid_ide
# ------------------------------------------------------------------ #
class _RepoGrabador:
    """Lo justo para ``enrich_merge_document`` por la vía de Sigrid."""

    def __init__(self, pdfs):
        self.pdfs = pdfs
        self.guardados: list[tuple[list, bool]] = []

    def get_merge_cif_and_obra(self, *, document_id):
        return CIF, OBRA

    def get_pertenencia_seleccion(self, *, document_id):
        return None, []

    def clear_selected_contrato(self, *, document_id):
        return None

    def remove_review_note_prefix(self, *, document_id, prefijo):
        return None

    def append_review_note(self, *, document_id, nota):
        return None

    def update_merge_proveedor_nombre(self, *, document_id, nombre_proveedor):
        return False

    def get_existing_pdf_paths(self, *, document_id):
        return self.pdfs

    def upsert_contratos(self, *, document_id, contratos, desde_cache=False):
        self.guardados.append((list(contratos), desde_cache))

    def replace_contratos(self, *, document_id, contratos):
        self.guardados.append((list(contratos), False))

    def get_selected_contrato_codigo(self, *, document_id):
        return CODIGO

    def set_selected_contrato(self, *, document_id, codigo_contrato, origen=None):
        return None

    def get_merge_lines_for_scoring(self, *, document_id):
        return []

    def sellar_busqueda_contratos(self, *, document_id, cif, obra, resultado):
        return None

    def get_merge_fecha(self, *, document_id):
        return "2026-12-15"


class _Sigrid:
    def __init__(self, contratos_, error: Exception | None = None):
        self.contratos, self.error = contratos_, error

    def fetch_contratos(self, *, cif_proveedor, codigo_obra_normalizado):
        if self.error is not None:
            raise self.error
        return list(self.contratos)


def _servicio(repo, cliente, **kwargs):
    from application.services.contrato_enrichment_service import ContratoEnrichmentService

    return ContratoEnrichmentService(client=cliente, repository=repo, **kwargs)


def test_f141_r4_el_pdf_reutilizado_conserva_el_sigrid_ide():
    repo = _RepoGrabador({CODIGO: (77, "contratos/c.pdf", "https://x.invalid/c")})
    sigrid = _Sigrid([contrato(_dos_lineas(), gra=77)])
    assert _servicio(repo, sigrid).enrich_merge_document(
        merge_document_id=DOC_A, force_refetch=True) == 1
    ((guardados, desde_cache),) = repo.guardados
    (guardado,) = guardados
    assert guardado.sigrid_ide == CTR_IDE
    assert guardado.pdf_sharepoint_relative_path == "contratos/c.pdf"
    assert guardado.pdf_sharepoint_web_url == "https://x.invalid/c"
    assert [ln.sigrid_ide for ln in guardado.lines] == [91, 92]
    assert desde_cache is False


def test_f141_r4_reprocesar_con_el_pdf_reutilizado_no_crea_otro_contrato(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas(), gra=77)])
    repo.update_contrato_pdf_paths(document_id=DOC_A, codigo_contrato=CODIGO,
                                   relative_path="contratos/c.pdf", web_url="https://x.invalid/c")
    sigrid = _Sigrid([contrato(_dos_lineas(), gra=77)])
    _servicio(repo, sigrid).enrich_merge_document(merge_document_id=DOC_A, force_refetch=True)
    filas = contratos(engine)
    assert len(filas) == 1
    assert filas[0]["sigrid_ide"] == CTR_IDE
    assert filas[0]["pdf_sharepoint_relative_path"] == "contratos/c.pdf"


# ------------------------------------------------------------------ #
# R5 · refrescar actualiza las líneas en su sitio
# ------------------------------------------------------------------ #
def test_f141_r5_refrescar_actualiza_en_su_sitio_y_crea_las_nuevas(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    antes = {f["sigrid_ide"]: f["id"] for f in lineas(engine)}
    id_contrato = contratos(engine)[0]["id"]
    nuevas = [
        linea(91, precio=11.0, descripcion="LINEA NUEVA", partida="02.02", unidad="M3",
              uds=7.0, pdte=3.0, pos=1),
        linea(92, precio=20.0, pos=2),
        linea(93, precio=30.0, pos=3),
    ]
    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato(nuevas)])
    despues = {f["sigrid_ide"]: f for f in lineas(engine)}
    assert despues[91]["id"] == antes[91] and despues[92]["id"] == antes[92]
    assert (despues[91]["precio_unitario"], despues[91]["descripcion_linea"],
            despues[91]["codigo_partida"], despues[91]["unidad_medida"],
            despues[91]["uds"], despues[91]["pendiente_servir"]) == (
        11.0, "LINEA NUEVA", "02.02", "M3", 7.0, 3.0)
    assert despues[93]["contrato_id"] == id_contrato
    assert contratos(engine)[0]["id"] == id_contrato


def test_f141_r5_linea_sin_sigrid_ide_se_salta_con_aviso(bbdd, caplog):
    engine, repo = bbdd
    with caplog.at_level(logging.WARNING):
        repo.upsert_contratos(document_id=DOC_A,
                              contratos=[contrato([linea(None), linea(91)])])
    assert [f["sigrid_ide"] for f in lineas(engine)] == [91]
    assert any("sin sigrid_ide" in r.getMessage() for r in caplog.records)


# ------------------------------------------------------------------ #
# R6 · bajas
# ------------------------------------------------------------------ #
def test_f141_r6_la_linea_que_no_viene_se_marca_de_baja_y_vuelve(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato([linea(91)])])
    marca = {f["sigrid_ide"]: f["baja_en_sigrid_utc"] for f in lineas(engine)}
    assert marca[91] is None and marca[92] is not None
    assert len(lineas(engine)) == 2  # no se borra
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    assert {f["sigrid_ide"]: f["baja_en_sigrid_utc"] for f in lineas(engine)} == {
        91: None, 92: None}


def test_f141_r6_contrato_sin_lineas_en_la_respuesta_las_marca_todas(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato([])])
    assert all(f["baja_en_sigrid_utc"] is not None for f in lineas(engine))


def test_f141_r6_desde_la_cache_no_marca_bajas(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato([linea(91)])],
                          desde_cache=True)
    assert all(f["baja_en_sigrid_utc"] is None for f in lineas(engine))


def test_f141_r6_respuesta_truncada_o_con_error_no_guarda_ni_marca():
    repo = _RepoGrabador({})
    sigrid = _Sigrid([], error=RuntimeError("truncada"))
    assert _servicio(repo, sigrid).enrich_merge_document(
        merge_document_id=DOC_A, force_refetch=True) == 0
    assert repo.guardados == []


def test_f141_r6_la_marca_no_toca_otros_contratos(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[
        contrato(_dos_lineas()),
        contrato([linea(81, codigo="OTRO/1")], ide=8100, codigo="OTRO/1"),
    ])
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato([linea(91)])])
    marca = {f["sigrid_ide"]: f["baja_en_sigrid_utc"] for f in lineas(engine)}
    assert marca[81] is None and marca[92] is not None


# ------------------------------------------------------------------ #
# R7 · la caché solo vincula
# ------------------------------------------------------------------ #
def test_f141_r7_desde_la_cache_con_el_contrato_existente_solo_vincula(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas(), nombre="SIGRID")])
    antes_c, antes_l = contratos(engine), lineas(engine)
    cacheado = contrato([linea(91, precio=99.0)], nombre="CACHE")
    repo.upsert_contratos(document_id=DOC_B, contratos=[cacheado], desde_cache=True)
    assert contratos(engine) == antes_c
    assert lineas(engine) == antes_l
    assert vinculos(engine) == [(DOC_A, antes_c[0]["id"]), (DOC_B, antes_c[0]["id"])]


def test_f141_r7_desde_la_cache_sin_el_contrato_lo_crea(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato(_dos_lineas())],
                          desde_cache=True)
    assert len(contratos(engine)) == 1 and len(lineas(engine)) == 2
    assert vinculos(engine) == [(DOC_B, contratos(engine)[0]["id"])]


def test_f141_r7_el_servicio_guarda_el_acierto_de_cache_con_desde_cache():
    class _Cache:
        def find_active_contrato(self, *, codigo_obra, cif_proveedor, fecha_albaran_yyyymmdd):
            return contrato(_dos_lineas(), rel="contratos/c.pdf")

    repo = _RepoGrabador({})
    sigrid = _Sigrid([], error=AssertionError("con acierto de caché no se llama a Sigrid"))
    assert _servicio(repo, sigrid, cache=_Cache()).enrich_merge_document(
        merge_document_id=DOC_A) == 1
    ((guardados, desde_cache),) = repo.guardados
    assert desde_cache is True
    assert guardados[0].sigrid_ide == CTR_IDE


# ------------------------------------------------------------------ #
# R8 · borrar o reingresar un documento
# ------------------------------------------------------------------ #
def _borrar(engine, repo, sha: str) -> None:
    with Session(engine) as s:
        repo._delete_existing_records(session=s, source_sha256=sha)
        s.commit()


def test_f141_r8_borrar_el_documento_borra_sus_vinculos_no_el_contrato(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato(_dos_lineas())])
    _borrar(engine, repo, f"sha-{DOC_A}")
    assert len(contratos(engine)) == 1 and len(lineas(engine)) == 2
    assert vinculos(engine) == [(DOC_B, contratos(engine)[0]["id"])]


def test_f141_r8_la_copia_solo_se_borra_si_nadie_mas_la_vincula(bbdd):
    engine, repo = bbdd
    for cid in (5, 6):
        ejecutar(engine, "INSERT INTO albaran_contratos_merge (id, document_id, sigrid_ide, "
                 "codigo_contrato, fetched_at_utc) VALUES (:i, :d, :ide, :c, 't')",
                 i=cid, d=DOC_A, ide=None, c=f"C/{cid}")
        ejecutar(engine, "INSERT INTO albaran_contrato_lines_merge (contrato_id, sigrid_ide, "
                 "codigo_contrato, fetched_at_utc) VALUES (:i, :ide, :c, 't')",
                 i=cid, ide=cid * 10, c=f"C/{cid}")
    ejecutar(engine, "INSERT INTO albaran_documento_contratos VALUES (:d, 5, 't')", d=DOC_B)
    _borrar(engine, repo, f"sha-{DOC_A}")
    assert [(f["id"], f["document_id"]) for f in contratos(engine)] == [(5, None)]
    assert [f["contrato_id"] for f in lineas(engine)] == [5]
    assert vinculos(engine) == [(DOC_B, 5)]


# ------------------------------------------------------------------ #
# R9 · cerrojo por contrato (PostgreSQL)
# ------------------------------------------------------------------ #
class _SesionPg:
    def __init__(self, dialecto: str = "postgresql"):
        self.dialecto = dialecto
        self.sentencias: list[tuple[str, dict]] = []

    def get_bind(self):
        class _Bind:
            class dialect:  # noqa: N801
                name = self.dialecto
        return _Bind()

    def execute(self, sentencia, parametros=None):
        self.sentencias.append((str(sentencia), dict(parametros or {})))


def test_f141_r9_cerrojo_por_sigrid_ide_o_por_identidad():
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository as Repo,
    )

    assert Repo._clave_cerrojo_contrato(contrato()) == f"ctr:{CTR_IDE}"
    assert Repo._clave_cerrojo_contrato(contrato(ide=None)) == f"ctr:{CODIGO}|{CIF}|{OBRA}"
    assert Repo._clave_cerrojo_contrato(contrato(ide=None, cif=None, obra=None)) == (
        f"ctr:{CODIGO}||")
    sesion = _SesionPg()
    Repo._cerrojo_contrato(sesion, contrato())
    assert sesion.sentencias == [
        ("SELECT pg_advisory_xact_lock(hashtext(:clave))", {"clave": f"ctr:{CTR_IDE}"}),
    ]


def test_f141_r9_sin_postgresql_no_hay_cerrojo():
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository as Repo,
    )

    sesion = _SesionPg("sqlite")
    Repo._cerrojo_contrato(sesion, contrato())
    assert sesion.sentencias == []


def test_f141_r9_los_contratos_se_bloquean_en_orden_de_clave(bbdd, monkeypatch):
    """Dos réplicas con los mismos contratos piden los cerrojos en el mismo
    orden: sin abrazo mortal."""
    from infrastructure.database.sqlalchemy_albaran_repository import (
        SqlAlchemyAlbaranRepository as Repo,
    )

    _, repo = bbdd
    pedidos: list[str] = []
    monkeypatch.setattr(Repo, "_cerrojo_contrato",
                        staticmethod(lambda s, c: pedidos.append(Repo._clave_cerrojo_contrato(c))))
    repo.upsert_contratos(document_id=DOC_A, contratos=[
        contrato(ide=9000, codigo="Z/1"), contrato(ide=1000, codigo="A/1"),
    ])
    assert pedidos == ["ctr:1000", "ctr:9000"]


def test_f141_r9_el_puerto_declara_desde_cache():
    import inspect

    from domain.ports.contrato_merge_repository_port import ContratoMergeRepository

    firma = inspect.signature(ContratoMergeRepository.upsert_contratos)
    assert list(firma.parameters)[1:] == ["document_id", "contratos", "desde_cache"]
    assert firma.parameters["desde_cache"].default is False


# ------------------------------------------------------------------ #
# R10 · sv3 lee «los contratos del documento» con comun
# ------------------------------------------------------------------ #
def test_f141_r10_las_lecturas_de_sv3_ven_el_contrato_vinculado(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas(), gra=77)])
    repo.upsert_contratos(document_id=DOC_B, contratos=[contrato(_dos_lineas(), gra=77)])
    repo.update_contrato_pdf_paths(document_id=DOC_B, codigo_contrato=CODIGO,
                                   relative_path="c.pdf", web_url="https://x.invalid/c")
    repo.update_contrato_md_paths(document_id=DOC_B, codigo_contrato=CODIGO,
                                  relative_path="c.md", web_url="https://x.invalid/m")
    (fila,) = contratos(engine)
    assert (fila["pdf_sharepoint_relative_path"], fila["md_sharepoint_relative_path"]) == (
        "c.pdf", "c.md")
    assert repo.get_existing_pdf_paths(document_id=DOC_A) == {
        CODIGO: (77, "c.pdf", "https://x.invalid/c")}
    assert repo.contrato_exists_for_document(document_id=DOC_A, codigo_contrato=CODIGO)
    assert not repo.contrato_exists_for_document(document_id=DOC_C, codigo_contrato=CODIGO)
    assert repo.has_selected_contrato_with_lines(document_id=DOC_A) == (True, CODIGO)
    assert repo.has_selected_contrato_with_lines(document_id=DOC_C) == (False, CODIGO)
    assert repo.get_pertenencia_seleccion(document_id=DOC_A) == (CODIGO, [(CIF, OBRA)])


def test_f141_r10_sin_lineas_vigentes_no_esta_listo_para_valorar(bbdd):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato(_dos_lineas())])
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato([])])  # todas de baja
    assert repo.has_selected_contrato_with_lines(document_id=DOC_A) == (False, CODIGO)


def test_f141_r10_rutas_de_un_contrato_que_el_documento_no_tiene_no_tocan_nada(bbdd, caplog):
    engine, repo = bbdd
    repo.upsert_contratos(document_id=DOC_A, contratos=[contrato()])
    with caplog.at_level(logging.WARNING):
        repo.update_contrato_pdf_paths(document_id=DOC_C, codigo_contrato=CODIGO,
                                       relative_path="otro.pdf", web_url="u")
    assert contratos(engine)[0]["pdf_sharepoint_relative_path"] is None
    assert any("no tiene contrato" in r.getMessage() for r in caplog.records)


def test_f141_r10_con_copias_gana_la_de_mayor_id(bbdd):
    engine, repo = bbdd
    for cid, rel in ((5, "viejo.pdf"), (9, "nuevo.pdf")):
        ejecutar(engine, "INSERT INTO albaran_contratos_merge (id, document_id, codigo_contrato, "
                 "gra_rep_ide, pdf_sharepoint_relative_path, fetched_at_utc) "
                 "VALUES (:i, :d, :c, 1, :r, 't')", i=cid, d=DOC_A, c=CODIGO, r=rel)
    assert repo.get_existing_pdf_paths(document_id=DOC_A) == {CODIGO: (1, "nuevo.pdf", None)}
    repo.update_contrato_pdf_paths(document_id=DOC_A, codigo_contrato=CODIGO,
                                   relative_path="x.pdf", web_url=None)
    assert [f["pdf_sharepoint_relative_path"] for f in contratos(engine)] == [
        "viejo.pdf", "x.pdf"]
