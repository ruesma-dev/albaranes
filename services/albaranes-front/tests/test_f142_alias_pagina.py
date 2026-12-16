# tests/test_f142_alias_pagina.py
"""F-142 · R20–R28 · pestaña «Alias» de sv4.

T8 (servicio y repositorio, sobre SQLite con el DDL de sv3):
- R21: el alta guarda el par canónico con las razones sociales de Sigrid,
  ``creado_por`` y la fecha, si los dos CIF pasan ``validar_par`` y son
  proveedores VIVOS de Sigrid (búsqueda de F-114).
- R22: con motivo, CIF no vivo, Sigrid caído o par ya existente, nada se guarda.
- R24: sin la tabla (sv4 desplegado antes que sv3), aviso y sin 500.
- R25, R26: sugerencias de los cambios de proveedor a mano repetidos (≥ N
  albaranes), sin alias existentes, CIF propios ni CIF parecidos; sugerir no
  escribe.
- R23, R28: quitar y editar.

T9 (rutas y plantilla, con ``TestClient``): R20, R23, R28 y el menú.
"""
from __future__ import annotations

import logging

import pytest
from domain.models.review_models import BusquedaProveedores, ProveedorOption
from f142_bbdd import alias, bbdd, guardar, merge, pares

ARIDOS, CORREDOR = "B83814855", "B84200617"
N_ARIDOS, N_CORREDOR = "HORMIGONES Y ARIDOS CORREDOR, S.L.", "HORMIGONES DEL CORREDOR, S.L."
OPEIN, FERRETERIA = "B76274075", "A28733558"
RUESMA = "A81873903"
VIVOS = {
    ARIDOS: N_ARIDOS, CORREDOR: N_CORREDOR, OPEIN: "MAQUINAS OPEIN, S.L.",
    FERRETERIA: "FERRETERIA Y MAQUINARIA, S.A.", "B18437421": "ANFERSA",
    "B18487421": "ANFERSA", RUESMA: "CONSTRUCCIONES RUESMA",
}


class _Sigrid:
    """Búsqueda global de F-114: por subcadena del CIF; registra las consultas."""

    def __init__(self, vivos=None, *, error: bool = False) -> None:
        self.vivos = dict(VIVOS if vivos is None else vivos)
        self.error = error
        self.consultas: list[str] = []

    def buscar_proveedores(self, *, texto):
        self.consultas.append(texto)
        if self.error:
            raise RuntimeError("sigrid-api caído")
        clave = texto.upper().replace("-", "").replace(" ", "")
        items = [
            ProveedorOption(cif=c, nombre=n, fichas=1)
            for c, n in sorted(self.vivos.items()) if clave in c
        ]
        # La búsqueda es por subcadena: un CIF más largo también casaría.
        items.append(ProveedorOption(cif=f"{clave}9", nombre="OTRO QUE CONTIENE", fichas=1))
        return BusquedaProveedores(items=items, mas=False)


def _servicio(fabrica, sigrid=None, n_min=3):
    from application.services.proveedor_alias_service import ProveedorAliasService
    from infrastructure.database.proveedor_alias_repository import (
        ProveedorAliasRepository,
    )

    return ProveedorAliasService(
        ProveedorAliasRepository(fabrica),
        _Sigrid() if sigrid is None else sigrid,
        n_min=n_min,
    )


@pytest.fixture()
def bd(tmp_path):
    return bbdd(tmp_path)


# ------------------------------------------------------------------ #
# R21 · alta
# ------------------------------------------------------------------ #
def test_f142_r21_alta_guarda_el_par_canonico_con_nombres_de_sigrid(bd):
    engine, fabrica = bd
    mensaje = _servicio(fabrica).crear(CORREDOR, " es-b83814855 ", "ana@ruesma.es")

    assert mensaje == "Alias guardado"
    assert pares(engine) == [(ARIDOS, CORREDOR, N_ARIDOS, N_CORREDOR, "ana@ruesma.es")]
    from sqlalchemy import text

    with engine.connect() as con:
        fecha = con.execute(text("SELECT creado_at_utc FROM proveedor_alias")).scalar()
    assert fecha.startswith("20") and fecha.endswith("+00:00")


def test_f142_r21_consulta_sigrid_con_cada_cif_normalizado(bd):
    _, fabrica = bd
    sigrid = _Sigrid()
    _servicio(fabrica, sigrid).crear("b-84200617", ARIDOS, "x")
    assert sigrid.consultas == [ARIDOS, CORREDOR]


def test_f142_r21_sin_creado_por_queda_nulo(bd):
    engine, fabrica = bd
    _servicio(fabrica).crear(ARIDOS, CORREDOR, None)
    assert pares(engine)[0][4] is None


# ------------------------------------------------------------------ #
# R22 · motivos para no guardar
# ------------------------------------------------------------------ #
@pytest.mark.parametrize(("a", "b", "texto"), [
    ("", CORREDOR, "Faltan"),
    (CORREDOR, "b84200617", "mismo"),
    (RUESMA, CORREDOR, "Construcciones Ruesma"),
])
def test_f142_r22_validar_par_no_guarda_y_no_pregunta_a_sigrid(bd, a, b, texto):
    engine, fabrica = bd
    sigrid = _Sigrid()
    mensaje = _servicio(fabrica, sigrid).crear(a, b, "x")
    assert texto in mensaje
    assert pares(engine) == [] and sigrid.consultas == []


def test_f142_r22_cif_no_vivo_en_sigrid(bd):
    engine, fabrica = bd
    mensaje = _servicio(fabrica).crear(ARIDOS, "B99999999", "x")
    assert "B99999999" in mensaje and "vivo" in mensaje
    assert pares(engine) == []


def test_f142_r22_subcadena_no_basta_hace_falta_el_cif_exacto(bd):
    engine, fabrica = bd
    sigrid = _Sigrid({ARIDOS: N_ARIDOS, f"{CORREDOR}9": "OTRO"})
    assert "vivo" in _servicio(fabrica, sigrid).crear(ARIDOS, CORREDOR, "x")
    assert pares(engine) == []


def test_f142_r22_sigrid_caido(bd):
    engine, fabrica = bd
    mensaje = _servicio(fabrica, _Sigrid(error=True)).crear(ARIDOS, CORREDOR, "x")
    assert "Sigrid" in mensaje and pares(engine) == []


def test_f142_r22_sin_cliente_de_sigrid(bd):
    from application.services.proveedor_alias_service import ProveedorAliasService
    from infrastructure.database.proveedor_alias_repository import (
        ProveedorAliasRepository,
    )

    engine, fabrica = bd
    servicio = ProveedorAliasService(ProveedorAliasRepository(fabrica), None, n_min=3)
    assert "Sigrid" in servicio.crear(ARIDOS, CORREDOR, "x")
    assert pares(engine) == []


@pytest.mark.parametrize(("a", "b"), [(ARIDOS, CORREDOR), (CORREDOR, ARIDOS)])
def test_f142_r22_par_ya_existente_en_cualquier_orden(bd, a, b):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR, creado_por="primero")
    sigrid = _Sigrid()
    mensaje = _servicio(fabrica, sigrid).crear(a, b, "x")
    assert "ya existe" in mensaje
    assert pares(engine) == [(ARIDOS, CORREDOR, None, None, "primero")]
    assert sigrid.consultas == []


# ------------------------------------------------------------------ #
# R23 · quitar
# ------------------------------------------------------------------ #
def test_f142_r23_quitar_borra_el_par(bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR)
    alias(engine, OPEIN, "B90000009")
    assert _servicio(fabrica).quitar(CORREDOR, ARIDOS) == "Alias quitado"
    assert [p[:2] for p in pares(engine)] == [(OPEIN, "B90000009")]


def test_f142_r23_quitar_uno_que_no_existe(bd):
    engine, fabrica = bd
    assert "no existía" in _servicio(fabrica).quitar(ARIDOS, CORREDOR)


def test_f142_r23_quitar_no_toca_los_albaranes(bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR)
    merge(engine, "d1", CORREDOR, N_CORREDOR)
    _servicio(fabrica).quitar(ARIDOS, CORREDOR)
    from sqlalchemy import text

    with engine.connect() as con:
        assert con.execute(text("SELECT proveedor_cif FROM albaran_documents_merge")).scalar() == CORREDOR


# ------------------------------------------------------------------ #
# R28 · editar
# ------------------------------------------------------------------ #
def test_f142_r28_editar_sustituye_el_par_con_quien_edita(bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, "B90000009", creado_por="antes")
    mensaje = _servicio(fabrica).editar((ARIDOS, "B90000009"), CORREDOR, ARIDOS, "luis@ruesma.es")
    assert mensaje == "Alias guardado"
    assert pares(engine) == [(ARIDOS, CORREDOR, N_ARIDOS, N_CORREDOR, "luis@ruesma.es")]


def test_f142_r28_editar_al_mismo_par_lo_vuelve_a_guardar(bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR, creado_por="antes")
    assert _servicio(fabrica).editar((CORREDOR, ARIDOS), ARIDOS, CORREDOR, "luis") == "Alias guardado"
    assert pares(engine) == [(ARIDOS, CORREDOR, N_ARIDOS, N_CORREDOR, "luis")]


@pytest.mark.parametrize(("a", "b", "texto"), [
    (ARIDOS, ARIDOS, "mismo"), (ARIDOS, "B99999999", "vivo"), (OPEIN, FERRETERIA, "ya existe"),
])
def test_f142_r28_editar_con_par_que_no_vale_no_cambia_nada(bd, a, b, texto):
    engine, fabrica = bd
    alias(engine, ARIDOS, "B90000009", creado_por="antes")
    alias(engine, FERRETERIA, OPEIN, creado_por="otro")
    antes = pares(engine)
    assert texto in _servicio(fabrica).editar((ARIDOS, "B90000009"), a, b, "luis")
    assert pares(engine) == antes


def test_f142_r28_editar_un_par_que_ya_no_existe(bd):
    engine, fabrica = bd
    mensaje = _servicio(fabrica).editar((ARIDOS, "B90000009"), ARIDOS, CORREDOR, "luis")
    assert "ya no existe" in mensaje and pares(engine) == []


def test_f142_r28_editar_es_una_transaccion(bd, monkeypatch):
    """Si el INSERT del par nuevo choca (PK) tras el DELETE del viejo, nada
    cambia: se fuerza saltándose la comprobación previa de «ya existe»."""
    from infrastructure.database.proveedor_alias_repository import (
        ProveedorAliasRepository,
    )

    engine, fabrica = bd
    alias(engine, ARIDOS, "B90000009", creado_por="antes")
    alias(engine, CORREDOR, "B95000009", creado_por="choca")
    antes = pares(engine)
    monkeypatch.setattr(ProveedorAliasRepository, "existe", lambda self, a, b: False)
    sigrid = _Sigrid({**VIVOS, "B95000009": "CHOCA"})
    mensaje = _servicio(fabrica, sigrid).editar((ARIDOS, "B90000009"), "B95000009", CORREDOR, "luis")
    assert "ya existe" in mensaje
    assert pares(engine) == antes


# ------------------------------------------------------------------ #
# R24 · sin la tabla
# ------------------------------------------------------------------ #
def test_f142_r24_sin_tabla_listar_avisa_y_no_sugiere(tmp_path):
    engine, fabrica = bbdd(tmp_path, con_alias=False)
    for doc in ("d1", "d2", "d3"):
        merge(engine, doc, CORREDOR, N_CORREDOR)
        guardar(engine, doc, ARIDOS, N_ARIDOS)
    listado = _servicio(fabrica).listar()
    assert listado.aviso == "La tabla de alias aún no existe"
    assert listado.pares == [] and listado.sugerencias == []


@pytest.mark.parametrize("accion", ["crear", "editar", "quitar"])
def test_f142_r24_sin_tabla_las_escrituras_avisan(tmp_path, accion):
    _, fabrica = bbdd(tmp_path, con_alias=False)
    servicio = _servicio(fabrica)
    if accion == "crear":
        mensaje = servicio.crear(ARIDOS, CORREDOR, "x")
    elif accion == "editar":
        mensaje = servicio.editar((ARIDOS, "B9"), ARIDOS, CORREDOR, "x")
    else:
        mensaje = servicio.quitar(ARIDOS, CORREDOR)
    assert mensaje == "La tabla de alias aún no existe"


def test_f142_r24_otro_error_de_bbdd_no_se_disfraza(bd, monkeypatch):
    from infrastructure.database.proveedor_alias_repository import (
        ProveedorAliasRepository,
    )
    from sqlalchemy.exc import OperationalError

    _, fabrica = bd

    def _rota(self):
        raise OperationalError("SELECT 1", {}, Exception("conexión perdida"))

    monkeypatch.setattr(ProveedorAliasRepository, "listar", _rota)
    with pytest.raises(OperationalError):
        _servicio(fabrica).listar()


# ------------------------------------------------------------------ #
# R25, R26 · sugerencias
# ------------------------------------------------------------------ #
def _cambios(engine, n, antes, ahora, *, n_antes="ANTES", n_ahora="AHORA", obra="0711", desde=0):
    for i in range(desde, desde + n):
        doc = f"{antes}-{ahora}-{i}"
        merge(engine, doc, ahora, n_ahora, obra)
        guardar(engine, doc, antes, n_antes)


def test_f142_r25_par_repetido_tres_veces_se_sugiere_con_nombres_y_obras(bd):
    engine, fabrica = bd
    _cambios(engine, 2, ARIDOS, CORREDOR, n_antes=N_ARIDOS, n_ahora=N_CORREDOR)
    _cambios(engine, 1, ARIDOS, CORREDOR, n_antes=N_ARIDOS, n_ahora=N_CORREDOR, obra="0660", desde=5)

    [sug] = _servicio(fabrica).sugerencias()

    assert (sug.cif_leido, sug.cif_final) == (ARIDOS, CORREDOR)
    assert (sug.nombre_leido, sug.nombre_final) == (N_ARIDOS, N_CORREDOR)
    assert sug.albaranes == 3 and sug.obras == ["0660", "0711"]


def test_f142_r25_dos_veces_no_llega_al_minimo(bd):
    engine, fabrica = bd
    _cambios(engine, 2, ARIDOS, CORREDOR)
    assert _servicio(fabrica).sugerencias() == []
    assert len(_servicio(fabrica, n_min=2).sugerencias()) == 1


def test_f142_r25_cuenta_albaranes_distintos_no_entradas(bd):
    engine, fabrica = bd
    merge(engine, "d1", CORREDOR, N_CORREDOR)
    for _ in range(4):
        guardar(engine, "d1", ARIDOS)
    assert _servicio(fabrica).sugerencias() == []


def test_f142_r25_cif_parecidos_son_lecturas_erroneas_no_alias(bd):
    engine, fabrica = bd
    _cambios(engine, 3, "B18437421", "B18487421")   # ANFERSA: distancia 1
    _cambios(engine, 3, "B41066863", "B41068883")   # RONDÓN: distancia 2
    assert _servicio(fabrica).sugerencias() == []


def test_f142_r25_distancia_tres_si_se_sugiere(bd):
    engine, fabrica = bd
    _cambios(engine, 3, "B41066863", "B41068889")
    assert [s.cif_final for s in _servicio(fabrica).sugerencias()] == ["B41068889"]


@pytest.mark.parametrize(("a", "b"), [(ARIDOS, CORREDOR), (CORREDOR, ARIDOS)])
def test_f142_r25_alias_existente_en_cualquier_orden_no_se_sugiere(bd, a, b):
    engine, fabrica = bd
    alias(engine, a, b)
    _cambios(engine, 3, ARIDOS, CORREDOR)
    assert _servicio(fabrica).sugerencias() == []


@pytest.mark.parametrize(("antes", "ahora"), [(RUESMA, CORREDOR), (ARIDOS, RUESMA)])
def test_f142_r25_cif_propio_no_se_sugiere(bd, antes, ahora):
    engine, fabrica = bd
    _cambios(engine, 3, antes, ahora)
    assert _servicio(fabrica).sugerencias() == []


def test_f142_r25_ignora_lo_que_no_es_un_cambio_de_proveedor(bd):
    engine, fabrica = bd
    for i in range(3):
        merge(engine, f"a{i}", CORREDOR, N_CORREDOR)
        guardar(engine, f"a{i}", "b-84200617")          # mismo CIF normalizado
        merge(engine, f"b{i}", CORREDOR, N_CORREDOR)
        guardar(engine, f"b{i}", None)                   # sin CIF antes
        merge(engine, f"c{i}", None, None)
        guardar(engine, f"c{i}", ARIDOS)                 # sin CIF ahora
        merge(engine, f"d{i}", CORREDOR, N_CORREDOR)
        guardar(engine, f"d{i}", ARIDOS, accion="cabecera")   # no es «guardar»
        merge(engine, f"e{i}", CORREDOR, N_CORREDOR, activo=False)
        guardar(engine, f"e{i}", ARIDOS)                 # albarán borrado
    assert _servicio(fabrica).sugerencias() == []


def test_f142_r25_payload_ilegible_no_rompe(bd):
    from sqlalchemy import text

    engine, fabrica = bd
    _cambios(engine, 3, ARIDOS, CORREDOR)
    merge(engine, "roto", CORREDOR, N_CORREDOR)
    with engine.begin() as con:
        con.execute(text(
            "INSERT INTO undo_log (created_at_utc, action, description, payload, document_id) "
            "VALUES ('x', 'guardar', 'g', 'no es json', 'roto'), "
            "('x', 'guardar', 'g', '{\"restore\": [{\"table\": \"otra\", \"values\": "
            "{\"proveedor_cif\": \"B83814855\"}}]}', 'roto'), "
            "('x', 'guardar', 'g', '[1, 2]', 'roto')"
        ))
    [sug] = _servicio(fabrica).sugerencias()
    assert sug.albaranes == 3


def test_f142_r25_orden_mas_albaranes_primero(bd):
    engine, fabrica = bd
    _cambios(engine, 3, OPEIN, FERRETERIA)
    _cambios(engine, 4, ARIDOS, CORREDOR)
    assert [s.cif_leido for s in _servicio(fabrica).sugerencias()] == [ARIDOS, OPEIN]


def test_f142_r25_sin_undo_log_lista_vacia(tmp_path):
    _, fabrica = bbdd(tmp_path, con_undo=False)
    assert _servicio(fabrica).sugerencias() == []


def test_f142_r25_el_minimo_se_lee_de_la_configuracion():
    from config.settings import Settings
    from pydantic import ValidationError

    assert Settings.model_fields["alias_sugerencia_min"].alias == "ALIAS_SUGERENCIA_MIN"
    assert Settings.model_fields["alias_sugerencia_min"].default == 3
    with pytest.raises(ValidationError):
        Settings(ALIAS_SUGERENCIA_MIN=1, PG_PASSWORD="x")


def test_f142_r26_sugerir_no_escribe_en_proveedor_alias(bd):
    engine, fabrica = bd
    _cambios(engine, 5, ARIDOS, CORREDOR)
    servicio = _servicio(fabrica)
    servicio.sugerencias()
    listado = servicio.listar()
    assert len(listado.sugerencias) == 1 and listado.pares == []
    assert pares(engine) == []


def test_f142_r26_confirmar_una_sugerencia_es_un_alta(bd):
    engine, fabrica = bd
    _cambios(engine, 3, ARIDOS, CORREDOR)
    servicio = _servicio(fabrica)
    [sug] = servicio.sugerencias()
    assert servicio.crear(sug.cif_leido, sug.cif_final, "ana") == "Alias guardado"
    assert servicio.sugerencias() == []


# ------------------------------------------------------------------ #
# Listado (lo que pinta R20)
# ------------------------------------------------------------------ #
def test_f142_r20_listar_devuelve_los_pares_ordenados(bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR, nombre=N_ARIDOS, nombre_alias=N_CORREDOR)
    alias(engine, FERRETERIA, OPEIN, nombre="FERRETERIA", nombre_alias="OPEIN")
    listado = _servicio(fabrica).listar()
    assert listado.aviso is None
    assert [(p.cif, p.cif_alias) for p in listado.pares] == [(FERRETERIA, OPEIN), (ARIDOS, CORREDOR)]
    assert listado.pares[1].nombre == N_ARIDOS and listado.pares[1].creado_por == "ana@ruesma.es"


# ------------------------------------------------------------------ #
# T9 · rutas, plantilla y menú (TestClient sobre el build_app real)
# ------------------------------------------------------------------ #
CABECERA = "X-MS-CLIENT-PRINCIPAL-NAME"


def _app(monkeypatch, fabrica, sigrid=None):
    from config.settings import Settings
    from fastapi.testclient import TestClient
    from interface_adapters.web import app as modulo_app

    class _Revision:
        def initialize(self):
            return True

        def list_proveedores_resumen(self, search=None):
            return []

    class _Publicador:
        def publicar(self, nombre_cola, mensaje):
            return True

    monkeypatch.setattr(modulo_app, "SessionFactory", lambda **_: fabrica)
    monkeypatch.setattr(modulo_app, "AlbaranReviewRepository", lambda *_: object())
    monkeypatch.setattr(modulo_app, "WorkflowRunsPurger", lambda *_: object())
    monkeypatch.setattr(modulo_app, "ReviewService", lambda *_: _Revision())
    monkeypatch.setattr(modulo_app, "construir_publicador", lambda **_: _Publicador())
    ajustes = Settings.model_construct(pg_password="x", pg_admin_password="x",
                                       default_reviewer="revisor-local", alias_sugerencia_min=3)
    app = modulo_app.build_app(ajustes)
    app.state.sigrid_lookup_client = _Sigrid() if sigrid is None else sigrid
    return TestClient(app, follow_redirects=False)


def _mensaje(respuesta):
    from urllib.parse import parse_qs, urlparse

    assert respuesta.status_code == 303
    destino = urlparse(respuesta.headers["location"])
    assert destino.path == "/alias"
    return parse_qs(destino.query)["message"][0]


def test_f142_r20_el_menu_tiene_alias_tras_proveedores(monkeypatch, bd):
    _, fabrica = bd
    html = _app(monkeypatch, fabrica).get("/proveedores").text
    nav = html.split('<nav class="topnav">', 1)[1].split("</nav>", 1)[0]
    assert '<a href="/proveedores">Proveedores</a>' in nav
    assert '<a href="/alias">Alias</a>' in nav
    assert nav.index('href="/proveedores"') < nav.index('href="/alias"')


def test_f142_r20_get_alias_pinta_pares_alta_y_sugerencias(monkeypatch, bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR, nombre=N_ARIDOS, nombre_alias=N_CORREDOR)
    _cambios(engine, 3, OPEIN, FERRETERIA, n_antes="MAQUINAS OPEIN", n_ahora="FERRETERIA")

    html = _app(monkeypatch, fabrica).get("/alias").text

    assert ARIDOS in html and CORREDOR in html and N_ARIDOS in html and N_CORREDOR in html
    assert "ana@ruesma.es" in html
    assert 'action="/alias/quitar"' in html and 'action="/alias/editar"' in html
    assert 'action="/alias/crear"' in html
    assert "Sugerencias" in html and "MAQUINAS OPEIN" in html and "Confirmar" in html
    assert "nada se crea sin confirmar" in html.lower()
    assert "No hay alias" not in html


def test_f142_r20_sin_pares_dice_no_hay_alias(monkeypatch, bd):
    _, fabrica = bd
    html = _app(monkeypatch, fabrica).get("/alias").text
    assert "No hay alias" in html


def test_f142_r20_el_mensaje_de_la_redireccion_se_pinta(monkeypatch, bd):
    _, fabrica = bd
    html = _app(monkeypatch, fabrica).get("/alias", params={"message": "Alias guardado"}).text
    assert "Alias guardado" in html


def test_f142_r21_post_crear_guarda_con_el_usuario_de_easy_auth(monkeypatch, bd):
    engine, fabrica = bd
    cliente = _app(monkeypatch, fabrica)
    r = cliente.post("/alias/crear", data={"cif": CORREDOR, "cif_alias": ARIDOS},
                     headers={CABECERA: "ana@ruesma.es"})
    assert _mensaje(r) == "Alias guardado"
    assert pares(engine) == [(ARIDOS, CORREDOR, N_ARIDOS, N_CORREDOR, "ana@ruesma.es")]


def test_f142_r21_sin_easy_auth_usa_el_revisor_por_defecto(monkeypatch, bd):
    engine, fabrica = bd
    _app(monkeypatch, fabrica).post("/alias/crear", data={"cif": CORREDOR, "cif_alias": ARIDOS})
    assert pares(engine)[0][4] == "revisor-local"


def test_f142_r22_post_crear_con_motivo_vuelve_con_el_motivo(monkeypatch, bd):
    engine, fabrica = bd
    r = _app(monkeypatch, fabrica).post("/alias/crear", data={"cif": ARIDOS, "cif_alias": ARIDOS})
    assert "mismo" in _mensaje(r) and pares(engine) == []


def test_f142_r23_post_quitar(monkeypatch, bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR)
    r = _app(monkeypatch, fabrica).post("/alias/quitar", data={"cif": ARIDOS, "cif_alias": CORREDOR})
    assert _mensaje(r) == "Alias quitado" and pares(engine) == []


def test_f142_r28_post_editar(monkeypatch, bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, "B90000009", creado_por="antes")
    r = _app(monkeypatch, fabrica).post("/alias/editar", data={
        "cif_viejo": ARIDOS, "cif_alias_viejo": "B90000009", "cif": ARIDOS, "cif_alias": CORREDOR,
    }, headers={CABECERA: "luis@ruesma.es"})
    assert _mensaje(r) == "Alias guardado"
    assert pares(engine) == [(ARIDOS, CORREDOR, N_ARIDOS, N_CORREDOR, "luis@ruesma.es")]


def test_f142_r24_pagina_y_alta_sin_tabla_no_dan_500(monkeypatch, tmp_path):
    engine, fabrica = bbdd(tmp_path, con_alias=False)
    cliente = _app(monkeypatch, fabrica)
    pagina = cliente.get("/alias")
    assert pagina.status_code == 200
    assert "La tabla de alias aún no existe" in pagina.text
    assert 'action="/alias/crear"' not in pagina.text and "Sugerencias" not in pagina.text
    r = cliente.post("/alias/crear", data={"cif": ARIDOS, "cif_alias": CORREDOR})
    assert _mensaje(r) == "La tabla de alias aún no existe"


def test_f142_r26_pintar_la_pagina_no_escribe(monkeypatch, bd):
    engine, fabrica = bd
    _cambios(engine, 4, ARIDOS, CORREDOR)
    html = _app(monkeypatch, fabrica).get("/alias").text
    assert "Confirmar" in html and pares(engine) == []


def test_f142_t9_la_plantilla_escapa_los_nombres(monkeypatch, bd):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR, nombre="<script>x</script>")
    html = _app(monkeypatch, fabrica).get("/alias").text
    assert "<script>x</script>" not in html and "&lt;script&gt;" in html


# ------------------------------------------------------------------ #
# Review 1 · O6: «Quitar» deja quién quitó el alias (el par se borra,
# así que queda en el log, como el alta y la edición).
# ------------------------------------------------------------------ #
def test_f142_o6_quitar_registra_quien_quita(bd, caplog):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR)
    with caplog.at_level(logging.INFO):
        assert _servicio(fabrica).quitar(CORREDOR, ARIDOS, quitado_por="ana@ruesma.es") == "Alias quitado"
    assert any(
        "baja" in r.getMessage() and ARIDOS in r.getMessage() and "ana@ruesma.es" in r.getMessage()
        for r in caplog.records
    )


def test_f142_o6_post_quitar_pasa_el_revisor(monkeypatch, bd, caplog):
    engine, fabrica = bd
    alias(engine, ARIDOS, CORREDOR)
    with caplog.at_level(logging.INFO):
        r = _app(monkeypatch, fabrica).post(
            "/alias/quitar", data={"cif": ARIDOS, "cif_alias": CORREDOR},
            headers={CABECERA: "luis@ruesma.es"},
        )
    assert _mensaje(r) == "Alias quitado"
    assert any("baja" in x.getMessage() and "luis@ruesma.es" in x.getMessage() for x in caplog.records)


def test_f142_mutacion_n_min_explicito_manda_aunque_sea_cero(bd):
    """(Pasada de campaña, superviviente proveedor_alias_service.py:97) Solo
    ``None`` usa el mínimo del servicio; un ``n_min`` explícito, aunque sea
    0, manda (el de la configuración nunca es 0: ``ge=2``)."""
    engine, fabrica = bd
    _cambios(engine, 1, ARIDOS, CORREDOR)
    servicio = _servicio(fabrica, n_min=3)
    assert servicio.sugerencias() == []
    assert len(servicio.sugerencias(n_min=0)) == 1


def test_f142_mutacion_propios_vacio_es_ninguno_y_no_los_de_por_defecto(bd):
    """(Pasada de campaña, superviviente proveedor_alias_service.py:73) Un
    conjunto explícito VACÍO de CIF propios significa «ninguno»: solo
    ``None`` usa los de por defecto (que excluyen a Ruesma)."""
    from application.services.proveedor_alias_service import ProveedorAliasService
    from infrastructure.database.proveedor_alias_repository import (
        ProveedorAliasRepository,
    )

    engine, fabrica = bd
    _cambios(engine, 3, RUESMA, CORREDOR)
    assert _servicio(fabrica).sugerencias() == []
    sin_propios = ProveedorAliasService(
        ProveedorAliasRepository(fabrica), _Sigrid(), n_min=3, propios=frozenset(),
    )
    assert [(s.cif_leido, s.cif_final) for s in sin_propios.sugerencias()] == [(RUESMA, CORREDOR)]


@pytest.mark.parametrize("modelo", ["ParAlias", "SugerenciaAlias", "ListadoAlias"])
def test_f142_mutacion_los_modelos_de_alias_son_inmutables(modelo):
    """(Pasada de campaña, superviviente alias_models.py:40) Los modelos de
    la pestaña son valores: nadie (la plantilla tampoco) los modifica."""
    import dataclasses

    from domain.models import alias_models

    clase = getattr(alias_models, modelo)
    assert dataclasses.is_dataclass(clase) and clase.__dataclass_params__.frozen


def test_f142_mutacion_los_post_de_formulario_no_salen_en_el_esquema(monkeypatch, bd):
    """(Pasada de campaña, superviviente app.py:865) Como el resto de POST
    de formulario de sv4, los de alias no son API: fuera del OpenAPI."""
    _, fabrica = bd
    rutas = _app(monkeypatch, fabrica).app.openapi()["paths"]
    assert not {"/alias/crear", "/alias/editar", "/alias/quitar"} & set(rutas)


def test_f142_mutacion_el_minimo_por_defecto_del_servicio_es_tres(bd):
    """(Pasada de campaña, superviviente proveedor_alias_service.py:67) Sin
    ``n_min``, el servicio usa 3 (D12), el mismo defecto que
    ``ALIAS_SUGERENCIA_MIN``."""
    from application.services.proveedor_alias_service import ProveedorAliasService
    from infrastructure.database.proveedor_alias_repository import (
        ProveedorAliasRepository,
    )

    engine, fabrica = bd
    _cambios(engine, 3, ARIDOS, CORREDOR)
    servicio = ProveedorAliasService(ProveedorAliasRepository(fabrica), _Sigrid())
    assert len(servicio.sugerencias()) == 1
