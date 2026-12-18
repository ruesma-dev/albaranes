# tests/test_f133_js.py
"""F-133 · el JS de la ficha (``static/app.js``) con un albarán sin contrato.

- R20: «Copiar sin casar → Nueva» en una ficha SIN valoración pide
  confirmación con el número de blancas sin fila y manda, por cada una,
  ``POST …/lines/by-merge/{id}/conciliacion`` con ``{"mode": "nueva"}``;
  después recarga. Sin blancas pendientes, el aviso de siempre. Se EJECUTA
  con node sobre el DOM falso (``tests/dom_falso.js``).
- R24: «Valorar ahora» activo con o sin contrato y con o sin importes: fuera
  ``motivoNoValorar``, ``puedeValorar`` y ``data-trae-importes``.
- R25: al elegir «Sin contrato», el aviso fijo de ``avisoSinContrato()``.
"""
from __future__ import annotations

from test_f051_almacen_front import _app_js
from test_f065_f1_js import _bloque, con_node
from test_f065_f3bis_front import _ejecutar_dom

AVISO_R25 = (
    "Contrato eliminado. Sin contrato no se valora: pulsa «Valorar ahora» para pasar las líneas "
    "del albarán a «Líneas a Sigrid»."
)


# =================================================================== #
# R20 · «Copiar sin casar → Nueva» sin valoración
# =================================================================== #
def _manejador_copiar():
    """El bloque ``if (bulkCopyBtn) {…}`` de ``app.js`` tal cual."""
    js = _app_js()
    bloque = _bloque(js, "    if (bulkCopyBtn) {", "\n    }\n")
    return bloque + "\n    }\n"


def _ficha_sin_valoracion(blancas_con_boton, blancas_con_fila=()):
    """Tabla blanca: una fila por blanca; las pendientes llevan el «+»."""
    filas = []
    for mid in blancas_con_boton:
        filas.append(f"""
    {{ const tr = el("tr", "", tabla); tr.dataset.lineId = "{mid}";
       el("button", "js-add-concilia add-concilia-btn", el("td", "", tr)); }}""")
    for mid in blancas_con_fila:
        filas.append(f"""
    {{ const tr = el("tr", "", tabla); tr.dataset.lineId = "{mid}"; el("span", "al-matched", el("td", "", tr)); }}""")
    return """
    const documentId = "f133-doc";
    const tabla = el("tbody", "", document.body);
    const bulkCopyBtn = el("button", "btn", document.body);
    bulkCopyBtn.id = "bulk-copy-btn";
    bulkCopyBtn.textContent = "Copiar sin casar → Nueva";
    const llamadas = [];
    const confirmaciones = [];
    const avisos = [];
    window.confirm = function (m) { confirmaciones.push(m); return true; };
    window.alert = function (m) { avisos.push(m); };
    async function fetch(url, opciones) {
        llamadas.push({url: url, method: opciones.method, body: JSON.parse(opciones.body)});
        return {ok: true};
    }
    """ + "".join(filas) + "\n" + _manejador_copiar()


_FUNCIONES_COPIAR = ["collectMergeIdsSinCasar", "runBulk"]


@con_node
def test_f133_r20_copiar_sin_valoracion_crea_una_nueva_por_blanca(tmp_path):
    resultado = _ejecutar_dom(tmp_path, _FUNCIONES_COPIAR, _ficha_sin_valoracion(["11", "12"], ["13"]), """
        bulkCopyBtn.click();
        await tiempo(); await tiempo(); await tiempo();
        console.log(JSON.stringify({confirmaciones, llamadas, avisos, recargas: window._recargas}));
    """)
    (confirmacion,) = resultado["confirmaciones"]
    assert "2 línea(s) sin casar" in confirmacion
    assert resultado["llamadas"] == [
        {"url": "/api/documents/f133-doc/lines/by-merge/11/conciliacion", "method": "POST",
         "body": {"mode": "nueva"}},
        {"url": "/api/documents/f133-doc/lines/by-merge/12/conciliacion", "method": "POST",
         "body": {"mode": "nueva"}},
    ]
    assert resultado["avisos"] == []
    assert resultado["recargas"] == 1


@con_node
def test_f133_r20_sin_blancas_pendientes_el_aviso_de_hoy(tmp_path):
    resultado = _ejecutar_dom(tmp_path, _FUNCIONES_COPIAR, _ficha_sin_valoracion([], ["13"]), """
        bulkCopyBtn.click();
        await tiempo();
        console.log(JSON.stringify({confirmaciones, llamadas, avisos, recargas: window._recargas}))
    """)
    assert resultado == {
        "confirmaciones": [], "llamadas": [], "recargas": 0,
        "avisos": ["No hay líneas sin casar: todas tienen ya su línea de contrato."],
    }


# =================================================================== #
# R24 · «Valorar ahora» no depende del contrato ni de los importes
# =================================================================== #
def test_f133_r24_fuera_las_reglas_de_f075_en_app_js():
    js = _app_js()
    assert "function motivoNoValorar(" not in js
    assert "function puedeValorar(" not in js
    assert "motivoNoValorar(" not in js and "puedeValorar(" not in js
    assert "traeImportes" not in js
    assert "trae-importes" not in js


def test_f133_r24_triggervaluate_no_exige_contrato():
    js = _app_js()
    disparo = _bloque(js, "async function triggerValuate()", "valuateBtn.disabled = true")
    assert "Selecciona un contrato" not in disparo
    assert "return;" not in disparo.split("if (!valuateBtn) return;", 1)[1]


def test_f133_r24_estado_inicial_y_sin_contrato_dejan_el_boton_activo():
    js = _app_js()
    inicial = _bloque(js, "// ---- Estado inicial ----", "async function persistSelection()")
    assert "valuateBtn.disabled = !" not in inicial
    assert "valuateBtn.disabled = true" not in inicial
    sin = _bloque(js, "if (sinContrato) {\n", "return;")
    assert "valuateBtn.disabled = false" in sin
    assert "valuateBtn.disabled = true" not in sin and "valuateBtn.disabled = !" not in sin


# =================================================================== #
# R25 · el aviso al quitar el contrato
# =================================================================== #
@con_node
def test_f133_r25_aviso_sin_contrato_fijo(tmp_path):
    from test_f065_f1_js import _ejecutar

    salida = _ejecutar(tmp_path, ["avisoSinContrato"], """
        console.log(JSON.stringify([avisoSinContrato(), avisoSinContrato(true), avisoSinContrato(false)]));
    """)
    assert salida == [AVISO_R25] * 3


def test_f133_r25_la_rama_sin_contrato_usa_el_aviso():
    js = _app_js()
    sin = _bloque(js, "if (sinContrato) {\n", "return;")
    assert "avisoSinContrato()" in sin
