# tests/test_f142_caracterizacion.py
"""F-142 · R4 · caracterización de la búsqueda del contrato ANTES del alias.

Fija lo que ``ContratoEnrichmentService.enrich_merge_document`` hace hoy sin
puerto de alias, para que T5 (pasos A/B con alias) no cambie ni una línea de
esa conducta (R6, R17):

(a) hit de caché ⇒ contrato copiado, seleccionado, nombre canonizado y sello
    ``encontrados``, sin llamar a Sigrid;
(b) fallo de caché ⇒ Sigrid por (CIF, obra); un contrato ⇒ ``auto_unico``;
(c) cero contratos ⇒ sello ``ninguno``, sin selección;
(d) Sigrid lanza ⇒ sello ``error``;
(e) ``force_refetch`` no lee la caché;
(f) sin CIF u obra ⇒ ``sin_datos`` y nota ``[ACCION REQUERIDA]``, sin buscar.

En ningún caso el merge cambia de CIF. Escrito en verde sobre el código de
``dev`` (T1), sin tocar el servicio.
"""
from __future__ import annotations

import pytest

from f142_dobles import Cache, Cliente, LEIDO, NOMBRE_LEIDO, OBRA, RepoMem, contrato, servicio


def _hit():
    return contrato("CTSU99/0007", LEIDO, nombre_proveedor="ARIDOS CANONICO, S.L.")


def test_f142_r4a_hit_de_cache_copia_selecciona_canoniza_y_sella():
    llamadas: list = []
    repo = RepoMem()
    cache = Cache({(OBRA, LEIDO): _hit()}, llamadas=llamadas)
    cliente = Cliente(llamadas=llamadas)

    n = servicio(repo, cliente, cache=cache).enrich_merge_document(merge_document_id="d")

    assert n == 1
    assert llamadas == [("cache", LEIDO)]
    assert [c.codigo_contrato for c in repo.contratos] == ["CTSU99/0007"]
    assert repo.desde_cache == [True]  # (F-141 R7) la caché solo vincula
    assert repo.seleccion == "CTSU99/0007"
    assert repo.nombre == "ARIDOS CANONICO, S.L."
    assert repo.sellos == [(LEIDO, OBRA, "encontrados")]
    assert repo.cif == LEIDO


def test_f142_r4b_fallo_de_cache_va_a_sigrid_y_un_contrato_es_auto_unico():
    llamadas: list = []
    repo = RepoMem()
    cache = Cache(llamadas=llamadas)
    cliente = Cliente([contrato("CTSU99/0008", LEIDO)], llamadas=llamadas)

    n = servicio(repo, cliente, cache=cache).enrich_merge_document(merge_document_id="d")

    assert n == 1
    assert llamadas == [("cache", LEIDO), ("sigrid", LEIDO)]
    assert repo.seleccion == "CTSU99/0008"
    assert repo.origen_seleccion == "auto_unico"
    assert [c.codigo_contrato for c in cache.upserts] == ["CTSU99/0008"]
    assert cache.pdf_paths_pedidos == [LEIDO]
    assert repo.sellos == [(LEIDO, OBRA, "encontrados")]
    assert repo.cif == LEIDO


def test_f142_r4c_cero_contratos_sella_ninguno_sin_seleccion():
    repo = RepoMem()
    n = servicio(repo, Cliente(), cache=Cache()).enrich_merge_document(merge_document_id="d")

    assert n == 0
    assert repo.seleccion is None
    assert repo.contratos == []
    assert repo.sellos == [(LEIDO, OBRA, "ninguno")]
    assert repo.cif == LEIDO and repo.nombre == NOMBRE_LEIDO


def test_f142_r4d_sigrid_lanza_sella_error():
    repo = RepoMem()
    cliente = Cliente(error_con={LEIDO})
    n = servicio(repo, cliente, cache=Cache()).enrich_merge_document(merge_document_id="d")

    assert n == 0
    assert repo.sellos == [(LEIDO, OBRA, "error")]
    assert repo.contratos == [] and repo.cif == LEIDO


def test_f142_r4e_force_refetch_no_lee_la_cache():
    llamadas: list = []
    repo = RepoMem()
    cache = Cache({(OBRA, LEIDO): _hit()}, llamadas=llamadas)
    cliente = Cliente([contrato("CTSU99/0008", LEIDO)], llamadas=llamadas)

    n = servicio(repo, cliente, cache=cache).enrich_merge_document(
        merge_document_id="d", force_refetch=True,
    )

    assert n == 1
    assert llamadas == [("sigrid", LEIDO)]
    assert repo.seleccion == "CTSU99/0008"
    assert repo.sellos == [(LEIDO, OBRA, "encontrados")]


@pytest.mark.parametrize(("cif", "obra", "falta"), [
    (None, OBRA, "CIF del proveedor"),
    (LEIDO, None, "codigo de obra"),
    ("  ", "", "CIF del proveedor y codigo de obra"),
])
def test_f142_r4f_sin_cif_u_obra_sella_sin_datos_y_avisa_sin_buscar(cif, obra, falta):
    llamadas: list = []
    repo = RepoMem(cif=cif, obra=obra)
    cache = Cache(llamadas=llamadas)
    cliente = Cliente(llamadas=llamadas)

    n = servicio(repo, cliente, cache=cache).enrich_merge_document(merge_document_id="d")

    assert n == 0
    assert llamadas == []
    assert repo.sellos[-1][2] == "sin_datos"
    assert repo.notas.startswith("[ACCION REQUERIDA]")
    assert f"falta {falta}." in repo.notas
    assert repo.cif == cif
