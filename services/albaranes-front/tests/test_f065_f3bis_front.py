# tests/test_f065_f3bis_front.py
"""F-065 · fase 3 bis · ajustes de front de las MANUAL T19/T27 (design §5.5).

- R29 v3: F7 abre «Dividir» y F6 ya no (queda para el navegador); la última
  parte de la ventana se rellena sola (Q − las demás), es de solo lectura y
  sale en rojo si queda a 0 o de otro signo; «Aceptar», con la regla de
  siempre. La columna «Acciones» no oculta nunca sus botones (y vuelve el
  bloque de columnas que T24 borró por error).
- R27 v3: el combo de partida no se reabre al elegir; al teclear, la lista
  vuelve arriba y «al», «alm», «almacén»… dejan «Almacén» marcada.

El JS se EJECUTA con node sobre un DOM mínimo (``tests/dom_falso.js``): las
funciones se sacan tal cual de ``static/app.js`` (patrón de
``test_f051_almacen_front.py``) y lo que no es suyo se sustituye por dobles.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest
from test_f051_almacen_front import _app_js, _funcion_js
from test_f065_f1_js import _NODE, _bloque, con_node

_RAIZ = Path(__file__).resolve().parent.parent
_DOM = (Path(__file__).resolve().parent / "dom_falso.js").read_text(encoding="utf-8")


def _fuente(js, nombre):
    """``_funcion_js`` con su ``async`` delante, si lo lleva."""
    fuente = _funcion_js(js, nombre)
    inicio = js.index(f"function {nombre}(")
    return ("async " + fuente) if js[max(0, inicio - 6):inicio] == "async " else fuente


def _ejecutar_dom(tmp_path, funciones, preparacion, programa):
    """Ejecuta ``programa`` (cuerpo de una función ``async``) con el DOM falso,
    las ``funciones`` de ``app.js`` y la ``preparacion`` (dobles y elementos,
    en el ámbito global: es donde las funciones de ``app.js`` los buscan);
    devuelve el JSON que imprime."""
    js = _app_js()
    fuente = "\n".join(_fuente(js, f) for f in dict.fromkeys(funciones))
    guion = tmp_path / "f065_3bis.js"
    guion.write_text(
        _DOM + "\n" + fuente + "\n" + preparacion + "\n(async function () {\n" + programa + "\n})()"
        ".catch(function (e) { console.error(e && e.stack || e); process.exit(1); });\n",
        encoding="utf-8",
    )
    salida = subprocess.run(
        [_NODE, str(guion)], capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert salida.returncode == 0, salida.stderr
    return json.loads(salida.stdout)


# =================================================================== #
# La ventana de «Dividir»: F7 y la última parte automática (R29 v3)
# =================================================================== #
_DIVIDIR = ["parseNumEs", "faltaPorRepartir", "repartoValido", "cuerpoDivision",
            "estadoReparto", "partidaValida", "codigoParaEnviar", "marcarPartida", "wireDividir"]

# Una fila con su «Dividir» (Q y partida en data-*) y la ventana de la
# plantilla, vacía. Lo que wireDividir usa y no es suyo, con dobles.
_FICHA = """
    const tabla = el("tbody", "", document.body);
    const tr = el("tr", "conciliacion-row concilia-editable", tabla);
    const celda = el("input", "js-cedit", el("td", "", tr));
    const boton = el("button", "js-dividir", el("td", "", tr));
    boton.dataset.valuationLineId = "12";
    boton.dataset.q = Q;
    boton.dataset.partida = "01.01";
    const dlg = el("dialog", "", document.body);
    dlg.id = "dividir-dialog";
    el("strong", "js-dividir-q", dlg);
    const nEl = el("input", "js-dividir-n", dlg);
    const cuerpo = el("tbody", "js-dividir-partes", dlg);
    const faltaEl = el("p", "js-dividir-falta", dlg);
    el("p", "js-dividir-error", dlg);
    const aceptar = el("button", "js-dividir-aceptar", dlg);
    el("button", "js-dividir-cancelar", dlg);
    var linesBody = tabla;
    var documentId = "DOC";
    function attachPartidaCombo() {}
    function cargarPartidasObra() { return Promise.resolve({items: [], error: false}); }
    function contarFilasConCambios() { return 0; }
    function avisoFilasSinGuardar() { return ""; }  // F-065 R29: la confirmación de «Dividir»
    let enviado = null;
    let envios = 0;
    function fetch(url, init) {
        enviado = {url: url, cuerpo: JSON.parse(init.body)};
        envios += 1;
        return Promise.resolve({ok: true});
    }
    wireDividir();
    function cantidades() { return cuerpo.querySelectorAll(".js-dividir-cantidad"); }
    function ultima() { const c = cantidades(); return c[c.length - 1]; }
    function foto() {
        return {
            valores: cantidades().map(function (i) { return i.value; }),
            mal: ultima().classList.contains("dividir-resto-mal"),
            mensaje: faltaEl.textContent,
            aceptar: !aceptar.disabled,
        };
    }
"""


def _ficha(q="18"):
    return "const Q = " + json.dumps(q) + ";\n" + _FICHA


@con_node
def test_f065_r29v3_f7_abre_dividir_y_f6_no(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR, _ficha(), """
        celda.focus();
        const f6 = tecla(celda, "F6");
        const trasF6 = {abierta: dlg.open, prevenida: f6.defaultPrevented};
        const f7 = tecla(celda, "F7");
        console.log(JSON.stringify({
            f6: trasF6,
            f7: {abierta: dlg.open, prevenida: f7.defaultPrevented},
        }));
    """)

    assert casos == {
        "f6": {"abierta": False, "prevenida": False},  # F6 es del navegador
        "f7": {"abierta": True, "prevenida": True},
    }


@con_node
def test_f065_r29v3_f7_fuera_de_una_fila_no_hace_nada(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR, _ficha(), """
        const fuera = el("input", "", document.body);
        fuera.focus();
        const f7 = tecla(fuera, "F7");
        console.log(JSON.stringify({abierta: dlg.open, prevenida: f7.defaultPrevented}));
    """)

    assert casos == {"abierta": False, "prevenida": False}


def test_f065_r29v3_f7_en_titulos_y_nada_del_duplicar_antiguo():
    js = _app_js()
    plantilla = (_RAIZ / "templates" / "document_detail.html").read_text(encoding="utf-8")
    css = (_RAIZ / "static" / "styles.css").read_text(encoding="utf-8")

    assert '"F7"' in js and '"F6"' not in js
    assert "duplicateRow" not in js and "camposBody" not in js and "Duplicar" not in js
    assert "(F7)" in plantilla and "(F6)" not in plantilla
    assert not re.search(r"\bF6\b", plantilla + css)


@con_node
def test_f065_r29v3_f7_con_la_ventana_abierta_no_la_reinicia(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR, _ficha(), """
        celda.focus();
        tecla(celda, "F7");
        teclear(cantidades()[0], "6");
        celda.focus();
        const otra = tecla(celda, "F7");
        console.log(JSON.stringify({valores: foto().valores, prevenida: otra.defaultPrevented}));
    """)

    assert casos == {"valores": ["6", "12"], "prevenida": False}


@con_node
def test_f065_r29v3_ultima_parte_se_rellena_sola(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR, _ficha(), """
        boton.dispatchEvent(new Event("click"));
        const u = ultima();
        const inicial = foto();
        const forma = {soloLectura: u.readOnly, sinTab: u.tabIndex, auto: u.classList.contains("dividir-auto"),
                       primeraEditable: !cantidades()[0].readOnly, foco: document.activeElement === cantidades()[0]};
        teclear(cantidades()[0], "6");
        const seis = foto();
        teclear(cantidades()[0], "20");
        const veinte = foto();
        teclear(cantidades()[0], "18");
        const dieciocho = foto();
        teclear(cantidades()[0], "6");
        teclear(nEl, "3");
        const tres = foto();
        teclear(cantidades()[1], "7");
        const completo = foto();
        aceptar.dispatchEvent(new Event("click"));
        await tiempo();
        console.log(JSON.stringify({inicial, forma, seis, veinte, dieciocho, tres, completo, enviado}));
    """)

    assert casos["forma"] == {"soloLectura": True, "sinTab": -1, "auto": True,
                              "primeraEditable": True, "foco": True}
    assert casos["inicial"] == {"valores": ["", "18"], "mal": False,
                                "mensaje": "Falta la cantidad de la parte 1.", "aceptar": False}
    # Con 2 partes basta teclear la primera.
    assert casos["seis"] == {"valores": ["6", "12"], "mal": False,
                             "mensaje": "Reparto completo.", "aceptar": True}
    # Las demás se pasan: la última en rojo, negativa, y «Aceptar» apagado.
    assert casos["veinte"] == {"valores": ["20", "-2"], "mal": True, "mensaje": "Sobra: 2", "aceptar": False}
    # Las demás suman la original: la última quedaría a 0.
    assert casos["dieciocho"] == {"valores": ["18", "0"], "mal": True,
                                  "mensaje": "La última parte quedaría a 0.", "aceptar": False}
    # Al pasar a 3 se conservan las editables (no el resto viejo, que era 12).
    assert casos["tres"] == {"valores": ["6", "", "12"], "mal": False,
                             "mensaje": "Falta la cantidad de la parte 2.", "aceptar": False}
    assert casos["completo"] == {"valores": ["6", "7", "5"], "mal": False,
                                 "mensaje": "Reparto completo.", "aceptar": True}
    assert casos["enviado"] == {"url": "/api/documents/DOC/lines/12/dividir", "cuerpo": {"partes": [
        {"cantidad": 6, "codigo_partida": "01.01"},
        {"cantidad": 7, "codigo_partida": "01.01"},
        {"cantidad": 5, "codigo_partida": "01.01"},
    ]}}


@con_node
def test_f065_r29v3_ultima_parte_con_decimales_y_negativas(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR, _ficha("10.25"), """
        boton.dispatchEvent(new Event("click"));
        teclear(cantidades()[0], "4,1");
        const decimales = foto();
        teclear(cantidades()[0], "10,2549");
        const casi = foto();
        console.log(JSON.stringify({decimales, casi}));
    """)

    assert casos["decimales"] == {"valores": ["4,1", "6,15"], "mal": False,
                                  "mensaje": "Reparto completo.", "aceptar": True}
    # Sin el redondeo a milésimas de antes: el resto es exacto (y negativo).
    assert casos["casi"]["valores"] == ["10,2549", "-0,0049"] and casos["casi"]["mal"] is True


@con_node
def test_f065_r29v3_estado_del_reparto(tmp_path):
    casos = _ejecutar_dom(tmp_path, ["parseNumEs", "faltaPorRepartir", "estadoReparto"], "", """
        console.log(JSON.stringify([
            estadoReparto(18, ["6"]),
            estadoReparto(18, ["6", ""]),
            estadoReparto(18, ["6", "abc"]),
            estadoReparto(18, ["6", "0"]),
            estadoReparto(18, ["6", "-1"]),
            estadoReparto(18, ["10", "9"]),
            estadoReparto(18, ["10", "8"]),
            estadoReparto(-10, ["-4"]),
            estadoReparto(-10, ["4"]),
            estadoReparto(-10, ["-12"]),
            estadoReparto(1, ["0,1", "0,2"]),
            estadoReparto(-10, ["-10"]),
            estadoReparto(-10, ["0"]),
            estadoReparto(-10, ["-4", "1"]),
        ]));
    """)

    def e(resto, mal, mensaje):
        return {"resto": resto, "ultimaMal": mal, "mensaje": mensaje}

    assert casos == [
        e(12, False, "Reparto completo."),
        e(12, False, "Falta la cantidad de la parte 2."),
        e(12, False, "Falta la cantidad de la parte 2."),
        e(12, False, "La parte 2 no puede ser 0 ni de otro signo."),
        e(13, False, "La parte 2 no puede ser 0 ni de otro signo."),
        e(-1, True, "Sobra: 1"),
        e(0, True, "La última parte quedaría a 0."),
        e(-6, False, "Reparto completo."),
        e(-14, False, "La parte 1 no puede ser 0 ni de otro signo."),
        e(2, True, "Sobra: 2"),
        e(0.7, False, "Reparto completo."),
        e(0, True, "La última parte quedaría a 0."),
        e(-10, False, "La parte 1 no puede ser 0 ni de otro signo."),
        e(-7, False, "La parte 2 no puede ser 0 ni de otro signo."),
    ]


# =================================================================== #
# El combo de partida (R27 v3)
# =================================================================== #
_COMBO = ["_normLine", "opcionesPartida", "partidaValida", "siguienteActivo", "_scrollActive",
          "marcarPartida", "attachPartidaCombo"]
# Con lo que hace falta al teclear (R27 v3 y v4).
_COMBO_V4 = _COMBO + ["esAlmacenTecleado", "marcadaAlTeclear"]

# Una fila con su partida; las partidas de la obra (algunas con «al»), sin
# red; «Almacén» de la fila, con un doble que cuenta.
_FILA_COMBO = """
    const tr = el("tr", "conciliacion-row concilia-editable", document.body);
    const td = el("td", "", tr);
    const inp = el("input", "js-partida-combo", td);
    inp.value = "";  // sin partida: al abrir, la lista entera
    let avisos = 0;
    tr.addEventListener("input", function () { avisos += 1; });  // wireConciliaEdit
    let almacen = 0;
    function elegirAlmacen() { almacen += 1; }
    const ITEMS = ["01.01 · Cimentación", "02.03 · Puertas", "03.01 · Instalaciones",
                   "04.02 · Saneamiento general", "05.01 · Albañilería", "06.07 · Metales"]
        .map(function (l) { return {code: l.split(" · ")[0], label: l, norm: _normLine(l)}; });
    function cargarPartidasObra() { return Promise.resolve({items: ITEMS, error: false}); }
    attachPartidaCombo(inp);
    const panel = td.querySelector(".combo-panel");
    function activa() {
        const a = panel.children.filter(function (d) { return d.classList.contains("active"); });
        return a.length ? a[0].textContent : null;
    }
"""


@con_node
def test_f065_r27v3_combo_elegir_con_el_raton_lo_deja_cerrado(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        const abierto = !panel.hidden;
        panel.children[2].dispatchEvent(new Event("mousedown"));
        await tiempo();
        console.log(JSON.stringify({abierto, cerrado: panel.hidden, valor: inp.value, avisos,
                                    foco: document.activeElement === inp}));
    """)

    assert casos == {"abierto": True, "cerrado": True, "valor": "02.03", "avisos": 1, "foco": True}


@con_node
def test_f065_r27v3_combo_elegir_con_enter_lo_deja_cerrado(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        tecla(inp, "ArrowDown");
        tecla(inp, "ArrowDown");
        const enter = tecla(inp, "Enter");
        await tiempo();
        const tras = {cerrado: panel.hidden, valor: inp.value, avisos, prevenido: enter.defaultPrevented};
        // Con la lista cerrada, el siguiente Enter sigue siendo del combo (R27 v5: en la partida, Enter nunca
        // guarda la fila) y no hace nada.
        const otro = tecla(inp, "Enter");
        await tiempo();
        console.log(JSON.stringify({tras, otro: {prevenido: otro.defaultPrevented, cerrado: panel.hidden}}));
    """)

    assert casos == {
        "tras": {"cerrado": True, "valor": "01.01", "avisos": 1, "prevenido": True},
        "otro": {"prevenido": True, "cerrado": True},
    }


@con_node
def test_f065_r27v3_combo_teclear_sigue_abriendo_la_lista(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        tecla(inp, "Escape");
        const cerrado = panel.hidden;
        teclear(inp, "puer");
        await tiempo();
        console.log(JSON.stringify({cerrado, abierto: !panel.hidden,
                                    opciones: panel.children.map(function (d) { return d.textContent; })}));
    """)

    assert casos == {"cerrado": True, "abierto": True,
                     "opciones": ["Almacén (sin partida)", "02.03 · Puertas"]}


@con_node
def test_f065_r27v3_combo_al_marca_almacen_arriba(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        tecla(inp, "ArrowDown");
        tecla(inp, "ArrowDown");
        tecla(inp, "ArrowDown");
        const antes = activa();
        panel.scrollTop = 150;  // la lista quedó bajada
        teclear(inp, "al");
        await tiempo();
        const tras = {activa: activa(), arriba: panel.scrollTop, primera: panel.children[0].textContent};
        const enter = tecla(inp, "Enter");
        await tiempo();
        console.log(JSON.stringify({antes, tras, almacen, cerrado: panel.hidden, prevenido: enter.defaultPrevented}));
    """)

    assert casos == {
        "antes": "02.03 · Puertas",
        "tras": {"activa": "Almacén (sin partida)", "arriba": 0, "primera": "Almacén (sin partida)"},
        "almacen": 1,
        "cerrado": True,
        "prevenido": True,
    }


@con_node
def test_f065_r27v4_combo_otro_texto_vuelve_arriba_y_marca_la_primera(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        tecla(inp, "ArrowDown");
        tecla(inp, "ArrowDown");
        panel.scrollTop = 90;
        teclear(inp, "0");
        await tiempo();
        console.log(JSON.stringify({activa: activa(), arriba: panel.scrollTop}));
    """)

    # R27 v4: con «0» la marcada es la primera partida que coincide (antes, ninguna).
    assert casos == {"activa": "01.01 · Cimentación", "arriba": 0}


@con_node
def test_f065_r27v3_que_cuenta_como_almacen(tmp_path):
    casos = _ejecutar_dom(tmp_path, ["_normLine", "esAlmacenTecleado"], "", """
        console.log(JSON.stringify([
            "a", "al", "AL", " alm ", "almacén", "ALMACEN", "Almacén (sin partida)", "almacenes",
            "", "  ", "01", "cal", "ala", "alb", "almacenar", "macen", "cen", "lmac"
        ].map(esAlmacenTecleado)));
    """)

    assert casos == [True, True, True, True, True, True, True, True,
                     False, False, False, False, False, False, True, False, False, False]


# Pasada 2, CR1 · R27 «solo admite valores de la lista» también tras elegir:
# el combo queda cerrado con el foco dentro y lo siguiente que se teclea NO
# es «el valor de antes» (antes de CR1, open(true) lo capturaba como tal y el
# blur o el Esc lo dejaban puesto).
@con_node
def test_f065_cr1_elegir_y_teclear_algo_fuera_de_la_lista_vuelve_la_elegida_al_salir(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        panel.children[2].dispatchEvent(new Event("mousedown"));
        await tiempo();
        teclear(inp, "02.0x");
        await tiempo();
        inp.blur();
        await tiempo();
        console.log(JSON.stringify({valor: inp.value, cerrado: panel.hidden}));
    """)

    assert casos == {"valor": "02.03", "cerrado": True}


@con_node
def test_f065_cr1_elegir_teclear_y_esc_vuelve_la_elegida(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        panel.children[2].dispatchEvent(new Event("mousedown"));
        await tiempo();
        teclear(inp, "02.0x");
        await tiempo();
        const esc = tecla(inp, "Escape");
        await tiempo();
        console.log(JSON.stringify({valor: inp.value, cerrado: panel.hidden, prevenido: esc.defaultPrevented}));
    """)

    assert casos == {"valor": "02.03", "cerrado": True, "prevenido": True}


@con_node
def test_f065_cr1_foco_esc_teclear_y_salir_vuelve_la_original(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.value = "01.01";
        inp.focus();
        await tiempo();
        tecla(inp, "Escape");
        teclear(inp, "zz");
        await tiempo();
        inp.blur();
        await tiempo();
        console.log(JSON.stringify({valor: inp.value, cerrado: panel.hidden}));
    """)

    assert casos == {"valor": "01.01", "cerrado": True}


@con_node
def test_f065_cr1_tras_elegir_teclear_vuelve_a_abrir_la_lista(tmp_path):
    """Elegir no deja el combo «mudo»: la tecla siguiente abre la lista filtrada."""
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        panel.children[2].dispatchEvent(new Event("mousedown"));
        await tiempo();
        const cerrado = panel.hidden;
        teclear(inp, "puer");
        await tiempo();
        console.log(JSON.stringify({cerrado, abierto: !panel.hidden,
                                    opciones: panel.children.map(function (d) { return d.textContent; })}));
    """)

    assert casos == {"cerrado": True, "abierto": True,
                     "opciones": ["Almacén (sin partida)", "02.03 · Puertas"]}


@con_node
def test_f065_cr1_teclear_pinchar_en_la_casilla_y_salir_vuelve_la_original(tmp_path):
    """Con la lista ABIERTA, pinchar otra vez en la casilla no convierte lo
    tecleado en «el valor de antes» (solo se toma al abrirla)."""
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.value = "01.01";
        inp.focus();
        await tiempo();
        teclear(inp, "zz");
        await tiempo();
        inp.dispatchEvent(new Event("click", {bubbles: true}));
        await tiempo();
        const abierto = !panel.hidden;
        inp.blur();
        await tiempo();
        console.log(JSON.stringify({abierto, valor: inp.value}));
    """)

    assert casos == {"abierto": True, "valor": "01.01"}


@con_node
def test_f065_cr1_teclear_una_valida_y_salir_la_deja(tmp_path):
    """La otra cara: lo que SÍ es de la lista se queda al salir."""
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        panel.children[2].dispatchEvent(new Event("mousedown"));
        await tiempo();
        teclear(inp, "05.01");
        await tiempo();
        inp.blur();
        await tiempo();
        console.log(JSON.stringify({valor: inp.value}));
    """)

    assert casos == {"valor": "05.01"}


# =================================================================== #
# Pasada 3 · H1 · R27 v4: al teclear se marca «Almacén» («al»…) o la primera
# partida que coincide; Enter elige la marcada y, SIN marcada, nada (antes caía
# en «Almacén», la primera de la lista, y la fila iba a almacén con un POST).
# =================================================================== #
@con_node
def test_f065_r27v4_que_marca_al_teclear(tmp_path):
    casos = _ejecutar_dom(tmp_path, ["_normLine", "esAlmacenTecleado", "marcadaAlTeclear"], "", """
        const ALM = {almacen: true, code: ""};
        const P = {code: "05.01"}, Q = {code: "05.02"};
        console.log(JSON.stringify([
            marcadaAlTeclear([ALM, P, Q], "alba"),
            marcadaAlTeclear([ALM, P], "05"),
            marcadaAlTeclear([ALM, P], "al"),
            marcadaAlTeclear([ALM, P], "Almacén"),
            marcadaAlTeclear([ALM], "al"),
            marcadaAlTeclear([ALM], "zzz"),
            marcadaAlTeclear([ALM, P, Q], ""),
            marcadaAlTeclear([ALM, P, Q], "   "),
        ]));
    """)

    assert casos == [1, 1, 0, 0, 0, -1, -1, -1]


def _enter_tras(texto, *, valor_inicial=""):
    """Programa: foco, teclear ``texto`` (si lo hay), foto de la marcada y Enter."""
    teclea = f'teclear(inp, {json.dumps(texto)});' if texto is not None else ""
    return f"""
        inp.value = {json.dumps(valor_inicial)};
        inp.focus();
        await tiempo();
        {teclea}
        await tiempo();
        const marcada = activa();
        const antes = avisos;
        const enter = tecla(inp, "Enter");
        await tiempo();
        console.log(JSON.stringify({{marcada, valor: inp.value, almacen, cerrado: panel.hidden,
                                     prevenido: enter.defaultPrevented, avisos: avisos - antes}}));
    """


@con_node
def test_f065_r27v4_alba_y_enter_elige_la_primera_que_coincide_no_almacen(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, _enter_tras("alba"))

    assert casos == {"marcada": "05.01 · Albañilería", "valor": "05.01", "almacen": 0, "cerrado": True,
                     "prevenido": True, "avisos": 1}


@con_node
def test_f065_r27v4_codigo_y_enter_elige_la_primera_que_coincide(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, _enter_tras("02.0"))

    assert casos == {"marcada": "02.03 · Puertas", "valor": "02.03", "almacen": 0, "cerrado": True,
                     "prevenido": True, "avisos": 1}


@con_node
def test_f065_r27v4_al_y_enter_elige_almacen(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, _enter_tras("al"))

    assert casos["marcada"] == "Almacén (sin partida)" and casos["almacen"] == 1 and casos["cerrado"] is True


@con_node
def test_f065_r27v4_sin_coincidencias_enter_no_elige_nada(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, _enter_tras("zzz", valor_inicial="01.01"))

    # Nada: ni almacén, ni aviso de cambios; la lista sigue abierta (un segundo
    # Enter tampoco guardaría «zzz») y el Enter no llega al «Guardar» de la fila.
    assert casos == {"marcada": None, "valor": "zzz", "almacen": 0, "cerrado": False,
                     "prevenido": True, "avisos": 0}


@con_node
def test_f065_r27v4_sin_coincidencias_al_salir_vuelve_la_de_antes(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.value = "01.01";
        inp.focus();
        await tiempo();
        teclear(inp, "zzz");
        await tiempo();
        tecla(inp, "Enter");
        tecla(inp, "Enter");
        inp.blur();
        await tiempo();
        console.log(JSON.stringify({valor: inp.value, almacen}));
    """)

    assert casos == {"valor": "01.01", "almacen": 0}


@con_node
def test_f065_r27v4_foco_y_enter_sin_teclear_no_elige_nada(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, _enter_tras(None, valor_inicial="01.01"))

    assert casos == {"marcada": None, "valor": "01.01", "almacen": 0, "cerrado": False,
                     "prevenido": True, "avisos": 0}


@con_node
def test_f065_r27v4_foco_vacio_y_enter_no_manda_a_almacen(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, _enter_tras(None))

    assert casos["almacen"] == 0 and casos["valor"] == "" and casos["marcada"] is None


@con_node
@pytest.mark.parametrize("borrado", ["", "   "])
def test_f065_r27v4_borrar_lo_tecleado_y_enter_no_elige_nada(tmp_path, borrado):
    """Sin texto (o solo espacios) la lista enseña todas, pero ninguna marcada."""
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.value = "01.01";
        inp.focus();
        await tiempo();
        teclear(inp, "0");
        await tiempo();
        teclear(inp, """ + json.dumps(borrado) + """);
        await tiempo();
        const marcada = activa();
        const opciones = panel.children.length;
        tecla(inp, "Enter");
        await tiempo();
        console.log(JSON.stringify({marcada, opciones, valor: inp.value, almacen, cerrado: panel.hidden}));
    """)

    assert casos == {"marcada": None, "opciones": 7, "valor": borrado, "almacen": 0, "cerrado": False}


@con_node
def test_f065_r27v4_las_flechas_mandan_sobre_la_marcada(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4, _FILA_COMBO, """
        inp.focus();
        await tiempo();
        teclear(inp, "0");
        await tiempo();
        const marcada = activa();
        tecla(inp, "ArrowDown");
        const bajada = activa();
        tecla(inp, "Enter");
        await tiempo();
        const elegida = inp.value;
        teclear(inp, "0");
        await tiempo();
        tecla(inp, "ArrowUp");
        const subida = activa();
        tecla(inp, "Enter");
        await tiempo();
        console.log(JSON.stringify({marcada, bajada, elegida, subida, almacen}));
    """)

    assert casos == {"marcada": "01.01 · Cimentación", "bajada": "02.03 · Puertas", "elegida": "02.03",
                     "subida": "Almacén (sin partida)", "almacen": 1}


# En la ventana «Dividir», con el combo de verdad (no el doble de _FICHA).
_FICHA_CON_COMBO = _ficha().replace("function attachPartidaCombo() {}", "") + """
    let almacen = 0;
    function elegirAlmacen() { almacen += 1; }
    const ITEMS = ["01.01 · Cimentación", "02.03 · Puertas", "05.01 · Albañilería"]
        .map(function (l) { return {code: l.split(" · ")[0], label: l, norm: _normLine(l)}; });
    function cargarPartidasObra() { return Promise.resolve({items: ITEMS, error: false}); }
    function partidasVentana() { return cuerpo.querySelectorAll(".js-dividir-partida"); }
"""


@con_node
def test_f065_r27v4_en_la_ventana_dividir_lo_mismo(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR + _COMBO_V4, _FICHA_CON_COMBO, """
        boton.dispatchEvent(new Event("click"));
        teclear(cantidades()[0], "6");
        const aceptar = dlg.querySelector(".js-dividir-aceptar");
        const p1 = partidasVentana()[0];
        p1.focus();
        await tiempo();
        const sinTeclear = tecla(p1, "Enter");
        await tiempo();
        const trasFocoEnter = {valor: p1.value, enviado: enviado, prevenido: sinTeclear.defaultPrevented};
        teclear(p1, "alba");
        await tiempo();
        tecla(p1, "Enter");
        await tiempo();
        const trasAlba = {valor: p1.value, enviado: enviado};
        const otro = tecla(p1, "Enter");  // lista cerrada: R27 v5, en la partida Enter NUNCA acepta
        await tiempo();
        const trasOtroEnter = {enviado: enviado, prevenido: otro.defaultPrevented};
        aceptar.click();  // se acepta con el botón (o Enter en una cantidad)
        await tiempo();
        console.log(JSON.stringify({trasFocoEnter, trasAlba, trasOtroEnter, almacen,
                                    partes: enviado && enviado.cuerpo.partes}));
    """)

    assert casos["trasFocoEnter"] == {"valor": "01.01", "enviado": None, "prevenido": True}
    assert casos["trasAlba"] == {"valor": "05.01", "enviado": None}
    assert casos["trasOtroEnter"] == {"enviado": None, "prevenido": True}
    assert casos["almacen"] == 0  # el «Almacén» de la fila nunca se llama en la ventana
    assert casos["partes"] == [{"cantidad": 6, "codigo_partida": "05.01"},
                               {"cantidad": 12, "codigo_partida": "01.01"}]


# =================================================================== #
# Pasada 4 · R27 v5: en la partida, Enter NUNCA guarda la fila ni acepta
# «Dividir»; la lista se abre al momento («Cargando partidas…»); una partida
# cambiada que no es de la lista no se guarda por ningún camino.
# =================================================================== #
_GUARDAR = ["parseNumEs", "numerosIguales", "partidaParaEnviar", "_camposCambiados", "importeDeFila",
            "codigoParaEnviar", "marcarPartida", "partidasMalas", "filasConCambios", "motivoDeRespuesta",
            "enviarFila", "consolidarFila", "wireConciliaEdit",
            # F-116 R22, R23: los «Guardar» esperan antes a la Cola y «Guardar
            # todas» elige con filasParaGuardar.
            "_estadoCola", "encolar", "filasParaGuardar"]

# Una fila editable de verdad: combo de partida + wireConciliaEdit (Enter =
# «Guardar», botón «Guardar» con su PATCH). Las partidas llegan cuando el test
# llama a soltar(...): hasta entonces, «cargando» (Sigrid tarda segundos).
_FILA_GUARDAR = """
    const tbody = el("tbody", "", document.body);
    var linesBody = tbody;
    var documentId = "DOC";
    const tr = el("tr", "conciliacion-row concilia-editable", tbody);
    tr.dataset.forValuationLineId = "12";
    const part = el("input", "cell-input js-cedit js-partida-combo", el("td", "concilia-td", tr));
    part.dataset.field = "codigo_partida";
    part.value = PARTIDA;
    part.defaultValue = PARTIDA;
    part.title = "Cimentación";
    const cant = el("input", "cell-input js-cedit", el("td", "concilia-td", tr));
    cant.dataset.field = "cantidad";
    cant.dataset.numeric = "1";
    cant.value = "8";
    cant.defaultValue = "8";
    const guardar = el("button", "js-cedit-save", el("td", "concilia-td td-acciones", tr));
    const peticiones = [];
    function fetch(url, init) {
        peticiones.push({url: url, metodo: init && init.method,
                         cuerpo: init && init.body ? JSON.parse(init.body) : null});
        return Promise.resolve({ok: true, json: function () { return Promise.resolve({}); }});
    }
    let almacen = 0;
    function elegirAlmacen() { almacen += 1; }
    const alertas = [];
    window.alert = function (m) { alertas.push(m); };
    let soltar = null;
    const respuesta = new Promise(function (r) { soltar = r; });
    function cargarPartidasObra() { return respuesta; }
    const ITEMS = ["01.01 · Cimentación", "02.03 · Puertas", "05.01 · Albañilería"]
        .map(function (l) { return {code: l.split(" · ")[0], label: l, norm: _normLine(l)}; });
    function lista() { soltar({items: ITEMS, error: false}); }
    attachPartidaCombo(part);
    wireConciliaEdit();
    const panel = tr.querySelector(".combo-panel");
    function textos() { return panel.children.map(function (d) { return d.textContent; }); }
    function activa() {
        const a = panel.children.filter(function (d) { return d.classList.contains("active"); });
        return a.length ? a[0].textContent : null;
    }
    function marca() {
        return {roja: part.classList.contains("partida-invalida"), aria: part.getAttribute("aria-invalid"),
                titulo: part.title};
    }
"""


def _fila_guardar(partida="01.01"):
    return "const PARTIDA = " + json.dumps(partida) + ";\n" + _FILA_GUARDAR


_NO_VALIDA = "Partida no válida: elige una de la lista (vacía = almacén)"


@con_node
def test_f065_r27v5_la_lista_se_abre_ya_cargando_y_enter_no_guarda(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        part.focus();
        const cargando = {visible: !panel.hidden, textos: textos()};
        teclear(part, "zzzz");
        const enter = tecla(part, "Enter");
        await tiempo();
        const antes = peticiones.length;
        lista();
        await tiempo();
        console.log(JSON.stringify({cargando, antes, despues: peticiones.length, prevenido: enter.defaultPrevented,
                                    abierta: !panel.hidden, textos: textos()}));
    """)

    assert casos == {"cargando": {"visible": True, "textos": ["Cargando partidas…"]}, "antes": 0, "despues": 0,
                     "prevenido": True, "abierta": True, "textos": ["Almacén (sin partida)"]}


@con_node
def test_f065_r27v5_al_y_enter_cargando_no_hace_nada_y_al_llegar_marca_almacen(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        part.focus();
        teclear(part, "al");
        tecla(part, "Enter");
        await tiempo();
        const durante = {peticiones: peticiones.length, almacen: almacen};
        lista();
        await tiempo();
        const marcada = activa();
        tecla(part, "Enter");
        await tiempo();
        console.log(JSON.stringify({durante, marcada, almacen, peticiones: peticiones.length}));
    """)

    assert casos == {"durante": {"peticiones": 0, "almacen": 0}, "marcada": "Almacén (sin partida)",
                     "almacen": 1, "peticiones": 0}


@con_node
def test_f065_r27v5_esc_mientras_carga_la_lista_no_vuelve_sola(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        part.focus();
        tecla(part, "Escape");
        lista();
        await tiempo();
        console.log(JSON.stringify({cerrada: panel.hidden, valor: part.value}));
    """)

    assert casos == {"cerrada": True, "valor": "01.01"}


@con_node
def test_f065_r27v5_enter_con_la_lista_cerrada_tampoco_guarda(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        lista();
        part.focus();
        await tiempo();
        teclear(part, "02");
        await tiempo();
        panel.children[1].dispatchEvent(new Event("mousedown"));  // 02.03: la lista se cierra
        await tiempo();
        const enter = tecla(part, "Enter");
        await tiempo();
        console.log(JSON.stringify({valor: part.value, cerrada: panel.hidden, peticiones: peticiones.length,
                                    prevenido: enter.defaultPrevented}));
    """)

    assert casos == {"valor": "02.03", "cerrada": True, "peticiones": 0, "prevenido": True}


@con_node
def test_f065_r27v5_boton_guardar_con_partida_fuera_de_la_lista_no_envia(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        lista();
        part.value = "zzzz";  // sin pasar por el combo (F8, pegar…): el botón es la última barrera
        part.dispatchEvent(new Event("input", {bubbles: true}));
        guardar.click();
        await tiempo();
        guardar.click();  // dos intentos: el title de antes no se pierde
        await tiempo();
        const mala = {peticiones: peticiones.length, marca: marca()};
        teclear(part, "02.03");  // corregirla quita el rojo
        const corregida = marca();
        guardar.click();
        await tiempo();
        console.log(JSON.stringify({mala, corregida, peticiones: peticiones}));
    """)

    assert casos["mala"] == {"peticiones": 0, "marca": {"roja": True, "aria": "true", "titulo": _NO_VALIDA}}
    assert casos["corregida"] == {"roja": False, "aria": None, "titulo": "Cimentación"}
    assert casos["peticiones"] == [{"url": "/api/documents/DOC/lines/12/conciliacion/campos?bloquear=1",
                                    "metodo": "PATCH", "cuerpo": {"codigo_partida": "02.03"}}]


@con_node
def test_f065_r27v5_enter_en_otra_celda_con_partida_mala_no_envia(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        lista();
        part.value = "al";
        cant.focus();
        teclear(cant, "6");
        const enter = tecla(cant, "Enter");
        await tiempo();
        console.log(JSON.stringify({peticiones: peticiones.length, roja: marca().roja,
                                    prevenido: enter.defaultPrevented}));
    """)

    assert casos == {"peticiones": 0, "roja": True, "prevenido": True}


@con_node
@pytest.mark.parametrize("partida, cuerpo", [
    ("02.03", {"codigo_partida": "02.03", "cantidad": 6}),
    ("", {"codigo_partida": "", "cantidad": 6}),          # vacía = almacén: vale
    ("01.01", {"cantidad": 6}),                             # sin cambiar: no viaja
])
def test_f065_r27v5_lo_valido_se_sigue_guardando(tmp_path, partida, cuerpo):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        lista();
        part.value = """ + json.dumps(partida) + """;
        cant.focus();
        teclear(cant, "6");
        tecla(cant, "Enter");
        await tiempo();
        console.log(JSON.stringify({cuerpos: peticiones.map(function (p) { return p.cuerpo; }), roja: marca().roja}));
    """)

    assert casos == {"cuerpos": [cuerpo], "roja": False}


@con_node
def test_f065_r27v5_una_partida_vieja_sin_tocar_no_se_valida(tmp_path):
    """La que ya tenía la fila (aunque no esté en la lista de hoy) no viaja: se guarda la fila."""
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar("99.99"), """
        lista();
        cant.value = "6";
        guardar.click();
        await tiempo();
        console.log(JSON.stringify({cuerpos: peticiones.map(function (p) { return p.cuerpo; }), roja: marca().roja}));
    """)

    assert casos == {"cuerpos": [{"cantidad": 6}], "roja": False}


@con_node
def test_f065_r27v5_sin_lista_de_sigrid_solo_vale_almacen(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        soltar({items: [], error: true});
        part.value = "02.03";
        guardar.click();
        await tiempo();
        const mala = {peticiones: peticiones.length, roja: marca().roja};
        part.value = "";
        guardar.click();
        await tiempo();
        console.log(JSON.stringify({mala, cuerpos: peticiones.map(function (p) { return p.cuerpo; })}));
    """)

    assert casos == {"mala": {"peticiones": 0, "roja": True}, "cuerpos": [{"codigo_partida": ""}]}


@con_node
def test_f065_r27v5_guardar_todas_con_una_partida_mala_no_envia_nada(tmp_path):
    js = _app_js()
    bloque = _bloque(js, 'const saveAllLinesBtn = document.getElementById("save-all-lines-btn");', "if (addLineBtn)")
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar() + """
        const todas = el("button", "", document.body);
        todas.id = "save-all-lines-btn";
    """ + bloque, """
        lista();
        part.value = "zzzz";
        cant.value = "6";
        todas.click();
        await tiempo();
        const mala = {peticiones: peticiones.length, roja: marca().roja, alertas: alertas.slice()};
        part.value = "02.03";
        todas.click();
        await tiempo();
        console.log(JSON.stringify({mala, cuerpos: peticiones.map(function (p) { return p.cuerpo; })}));
    """)

    assert casos["mala"] == {"peticiones": 0, "roja": True, "alertas": [
        "Hay partidas no válidas (en rojo): elige una de la lista o déjala vacía (almacén)."]}
    assert casos["cuerpos"] == [{"codigo_partida": "02.03", "cantidad": 6}]


@con_node
def test_f065_r27v5_guardar_y_aprobar_marca_la_partida_mala(tmp_path):
    # F-077 R3: ya no avisa «Hay 1 línea…» (F-065 R19 sustituido): guarda antes
    # las filas, y con una partida mala no envía nada (ni PATCH ni PUT).
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR + [
        "marcarFilaNoGuardada", "limpiarFilasNoGuardadas", "guardarFilasPendientes", "avisosAprobarVigentes", "avisoAprobar",
        "filasParaGuardar",  # F-116 R22
        "guardarCabecera",
        # F-108 R18: la guarda de la fecha (sin #fecha, no para nada).
        "parseFechaEs", "avisoFechaNoValida", "marcarFechaNoValida", "fechaEscritaValida"],
        _fila_guardar() + """
        var approveBtn = null;
        var saveBtn = null;
        let guardados = 0;
        function sendSave() { guardados += 1; }
    """, """
        lista();
        part.value = "zzzz";
        await guardarCabecera(true);
        console.log(JSON.stringify({guardados, roja: marca().roja, alertas, peticiones: peticiones.length}));
    """)

    assert casos == {"guardados": 0, "roja": True, "peticiones": 0, "alertas": [
        "Hay partidas no válidas (en rojo): elige una de la lista o déjala vacía (almacén)."]}


@con_node
def test_f065_r27v5_dividir_con_una_partida_mala_no_acepta(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR + _COMBO_V4 + ["marcarPartida"], _FICHA_CON_COMBO, """
        boton.dispatchEvent(new Event("click"));
        teclear(cantidades()[0], "6");
        const aceptar = dlg.querySelector(".js-dividir-aceptar");
        const errorEl = dlg.querySelector(".js-dividir-error");
        const p2 = partidasVentana()[1];
        p2.value = "zzzz";
        aceptar.click();
        await tiempo();
        const mala = {enviado: enviado, roja: p2.classList.contains("partida-invalida"),
                      error: errorEl.hidden ? null : errorEl.textContent};
        p2.value = "";
        aceptar.click();
        await tiempo();
        console.log(JSON.stringify({mala, partes: enviado && enviado.cuerpo.partes}));
    """)

    assert casos["mala"] == {"enviado": None, "roja": True,
                             "error": "Hay partidas no válidas (en rojo): elige una de la lista o déjala vacía (almacén)."}
    assert casos["partes"] == [{"cantidad": 6, "codigo_partida": "01.01"}, {"cantidad": 12, "codigo_partida": None}]


@con_node
def test_f065_r27v5_dividir_la_partida_de_la_propia_fila_vale(tmp_path):
    """La de la fila (aunque ya no esté en la lista de la obra) se puede repartir tal cual."""
    casos = _ejecutar_dom(tmp_path, _DIVIDIR + _COMBO_V4 + ["marcarPartida"],
                          _FICHA_CON_COMBO.replace('boton.dataset.partida = "01.01";',
                                                   'boton.dataset.partida = "99.99";'), """
        boton.dispatchEvent(new Event("click"));
        teclear(cantidades()[0], "6");
        dlg.querySelector(".js-dividir-aceptar").click();
        await tiempo();
        console.log(JSON.stringify({partes: enviado && enviado.cuerpo.partes}));
    """)

    assert casos["partes"] == [{"cantidad": 6, "codigo_partida": "99.99"}, {"cantidad": 12, "codigo_partida": "99.99"}]


def test_f065_r27v5_la_partida_mala_se_ve_en_rojo():
    """Que la regla GANE la cascada (motor de la pasada 2) en la fila y en «Dividir»."""
    css = (_RAIZ / "static" / "styles.css").read_text(encoding="utf-8")
    fila = [{"tag": "input", "clases": {"cell-input", "js-cedit", "js-partida-combo", "cedit-ok", "cedit-dirty",
                                         "partida-invalida"}},
            {"tag": "div", "clases": {"combo", "combo-lines", "combo-partida"}},
            {"tag": "td", "clases": {"concilia-td"}, "atributos": {"data-col": "partida"}},
            {"tag": "tr", "clases": {"conciliacion-row", "salmon-row", "concilia-editable"}},
            {"tag": "tbody"}, _TABLA]
    ventana = [{"tag": "input", "clases": {"cell-input", "js-dividir-partida", "partida-invalida"}},
               {"tag": "div", "clases": {"combo", "combo-lines", "combo-partida"}},
               {"tag": "td"}, {"tag": "tr"}, {"tag": "tbody", "clases": {"js-dividir-partes"}},
               {"tag": "table", "clases": {"table", "dividir-partes"}},
               {"tag": "form", "clases": {"dividir-form"}}, {"tag": "dialog", "clases": {"dividir-dialog"}}]
    for cadena in (fila, ventana):
        assert _gana(css, cadena, "border-color")[0] == "var(--danger, #b42318)"
        assert _gana(css, cadena, "background")[0] == "#fdecea"
        assert _gana(css, cadena, "color")[0] == "var(--danger, #b42318)"


# =================================================================== #
# Pasada 5 · CR4 (review, pasada 4): lo que se valida es EXACTAMENTE lo que
# se envía, también si la casilla cambia mientras llegan las partidas; un
# segundo clic durante la espera no manda otro PATCH. O6: salir de la partida
# antes de que llegue la lista no deshace lo tecleado a ciegas (se decide al
# llegar). O7: «Dividir» no manda dos POST con dos Enter seguidos.
# =================================================================== #
def _todas():
    bloque = _bloque(_app_js(), 'const saveAllLinesBtn = document.getElementById("save-all-lines-btn");',
                     "if (addLineBtn)")
    return """
        const todas = el("button", "", document.body);
        todas.id = "save-all-lines-btn";
    """ + bloque


@con_node
@pytest.mark.parametrize("boton", ["guardar", "todas"])
def test_f065_cr4_lo_validado_es_lo_enviado_aunque_cambie_durante_la_carga(tmp_path, boton):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar() + _todas(), """
        part.value = "zzzz";  // fuera de la lista, sin pasar por el combo
        """ + boton + """.click();
        await tiempo();
        part.value = "02.03";  // cambia mientras Sigrid tarda
        lista();
        await tiempo();
        await tiempo();
        console.log(JSON.stringify({cuerpos: peticiones.map(function (p) { return p.cuerpo; }), roja: marca().roja}));
    """)

    # Se valida «02.03» y se manda «02.03» (antes: se validaba «02.03» y se mandaba «zzzz»).
    assert casos == {"cuerpos": [{"codigo_partida": "02.03"}], "roja": False}


@con_node
@pytest.mark.parametrize("boton", ["guardar", "todas"])
def test_f065_cr4_lo_que_se_vuelve_malo_durante_la_carga_no_se_envia(tmp_path, boton):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar() + _todas(), """
        part.value = "02.03";
        """ + boton + """.click();
        await tiempo();
        part.value = "zzzz";
        lista();
        await tiempo();
        await tiempo();
        console.log(JSON.stringify({peticiones: peticiones.length, roja: marca().roja,
                                    activo: !""" + boton + """.disabled}));
    """)

    assert casos == {"peticiones": 0, "roja": True, "activo": True}  # y el botón vuelve a servir


@con_node
@pytest.mark.parametrize("boton", ["guardar", "todas"])
def test_f065_cr4_dos_clics_durante_la_carga_un_solo_patch(tmp_path, boton):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar() + _todas(), """
        cant.value = "6";
        """ + boton + """.click();
        """ + boton + """.click();
        lista();
        await tiempo();
        await tiempo();
        console.log(JSON.stringify({cuerpos: peticiones.map(function (p) { return p.cuerpo; })}));
    """)

    assert casos == {"cuerpos": [{"cantidad": 6}]}


@con_node
def test_f065_cr4_guardar_todas_sin_cambios_avisa_y_no_envia(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar() + _todas(), """
        lista();
        todas.click();
        await tiempo();
        console.log(JSON.stringify({peticiones: peticiones.length, alertas}));
    """)

    assert casos == {"peticiones": 0, "alertas": ["No hay cambios en las líneas."]}


@con_node
def test_f065_cr4_guardar_todas_si_durante_la_carga_se_deshace_no_envia(tmp_path):
    """Las filas con cambios se cuentan tras la espera: una que volvió a como estaba no se manda (ni bloquea)."""
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar() + _todas(), """
        cant.value = "6";
        todas.click();
        await tiempo();
        cant.value = "8";
        lista();
        await tiempo();
        await tiempo();
        console.log(JSON.stringify({peticiones: peticiones.length}));
    """)

    assert casos == {"peticiones": 0}


@con_node
def test_f065_o6_salir_con_una_valida_antes_de_la_lista_la_deja(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        part.focus();
        teclear(part, "02.03");
        part.blur();
        const alSalir = part.value;
        lista();
        await tiempo();
        console.log(JSON.stringify({alSalir, alLlegar: part.value, cerrada: panel.hidden}));
    """)

    assert casos == {"alSalir": "02.03", "alLlegar": "02.03", "cerrada": True}


@con_node
def test_f065_o6_salir_con_una_mala_antes_de_la_lista_vuelve_al_llegar(tmp_path):
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar(), """
        part.focus();
        teclear(part, "zzzz");
        part.blur();
        lista();
        await tiempo();
        console.log(JSON.stringify({valor: part.value, cerrada: panel.hidden}));
    """)

    assert casos == {"valor": "01.01", "cerrada": True}


@con_node
def test_f065_o6_esc_cargando_con_una_partida_vieja_no_reabre(tmp_path):
    """Con la de antes fuera de la lista («99.99») y el foco dentro: al llegar, ni cambia ni se abre."""
    casos = _ejecutar_dom(tmp_path, _COMBO_V4 + _GUARDAR, _fila_guardar("99.99"), """
        part.focus();
        tecla(part, "Escape");
        lista();
        await tiempo();
        await tiempo();
        console.log(JSON.stringify({valor: part.value, cerrada: panel.hidden}));
    """)

    assert casos == {"valor": "99.99", "cerrada": True}


@con_node
def test_f065_o7_dividir_dos_enter_seguidos_un_solo_post(tmp_path):
    casos = _ejecutar_dom(tmp_path, _DIVIDIR + _COMBO_V4, _FICHA_CON_COMBO, """
        boton.dispatchEvent(new Event("click"));
        teclear(cantidades()[0], "6");
        tecla(cantidades()[0], "Enter");
        tecla(cantidades()[0], "Enter");
        await tiempo();
        await tiempo();
        console.log(JSON.stringify({envios}));
    """)

    assert casos == {"envios": 1}


# =================================================================== #
# «Acciones» sin recortar y las columnas de vuelta (R29 v3)
# =================================================================== #
def _regla_css(css, selector):
    """Cuerpo de la ÚLTIMA regla con exactamente ese selector (la que manda)."""
    cuerpos = re.findall(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert cuerpos, selector
    return cuerpos[-1]


def test_f065_r29v3_acciones_siempre_a_la_vista():
    """Lo que vio el humano: con una fila «Desbloquear» la tabla se ensanchaba y
    «Guardar» y «Dividir» quedaban fuera de la vista (scroll horizontal). La
    columna va pegada a la derecha, opaca, y sus botones bajan de línea antes
    que recortarse."""
    css = (_RAIZ / "static" / "styles.css").read_text(encoding="utf-8")

    celda = _regla_css(css, ".salmon-table td.td-acciones")
    cabecera = _regla_css(css, '.salmon-table thead tr.salmon-head th[data-col="acciones"]')
    boton = _regla_css(css, ".salmon-table td.td-acciones .btn")
    for regla in (celda, cabecera):
        assert "position: sticky" in regla and "right: 0" in regla
    assert "nowrap" not in celda
    assert "overflow: visible" in celda
    assert "white-space: nowrap" in boton  # cada botón entero


# Pasada 2, CR2 · que la regla no solo EXISTA sino que GANE la cascada. Un
# mini motor de cascada: qué reglas de styles.css casan con la celda y la
# cabecera de «Acciones» tal como las pinta la plantilla, y cuál manda en cada
# propiedad (especificidad y, a igualdad, la última). Simplificaciones, del
# lado prudente para lo que se mira aquí: sin !important; una pseudoclase
# (:hover, :nth-child…), un pseudoelemento (::before), un atributo con otro
# operador que «=» o un combinador «+»/«~» hacen que la regla NO case (en
# styles.css ninguna de esas fija position, right, z-index, overflow ni
# white-space en estas celdas); las @media se toman como si aplicaran.
_SIMPLE = r"::?[\w-]+(?:\([^)]*\))?|[#.][\w-]+|\[[^\]]+\]"
_COMPUESTO = re.compile(r"^([a-z][a-z0-9]*|\*)?((?:" + _SIMPLE + r")*)$", re.I)


def _partes(compuesto):
    m = _COMPUESTO.match(compuesto)
    assert m, compuesto
    return (m.group(1) or "").lower(), re.findall(_SIMPLE, m.group(2))


def _especificidad(selector):
    a = b = c = 0
    for compuesto in re.split(r"\s*>\s*|\s+", selector.strip()):
        tag, simples = _partes(compuesto)
        c += 1 if tag and tag != "*" else 0
        a += sum(1 for s in simples if s.startswith("#"))
        b += sum(1 for s in simples if not s.startswith("#"))
    return (a, b, c)


def _casa_compuesto(compuesto, nodo):
    tag, simples = _partes(compuesto)
    if tag and tag != "*" and tag != nodo["tag"]:
        return False
    for s in simples:
        if s.startswith("#") and nodo.get("id") != s[1:]:
            return False
        if s.startswith(".") and s[1:] not in nodo.get("clases", ()):
            return False
        if s.startswith(":"):
            return False
        if s.startswith("["):
            m = re.match(r'^\[([\w-]+)(?:="([^"]*)")?\]$', s)
            atributos = nodo.get("atributos", {})
            if not m or m.group(1) not in atributos or (
                    m.group(2) is not None and atributos[m.group(1)] != m.group(2)):
                return False
    return True


def _casa(selector, cadena):
    """``cadena``: del elemento hacia arriba ([elemento, padre, abuelo…])."""
    if re.search(r"[+~]", selector):
        return False
    tokens = re.split(r"(\s*>\s*|\s+)", selector.strip())
    compuestos, combinadores = tokens[0::2], [x.strip() or " " for x in tokens[1::2]]

    def desde(i_comp, i_nodo):
        if not _casa_compuesto(compuestos[i_comp], cadena[i_nodo]):
            return False
        if i_comp == 0:
            return True
        if combinadores[i_comp - 1] == ">":
            return i_nodo + 1 < len(cadena) and desde(i_comp - 1, i_nodo + 1)
        return any(desde(i_comp - 1, j) for j in range(i_nodo + 1, len(cadena)))

    return desde(len(compuestos) - 1, 0)


def _gana(css, cadena, propiedad, *, puede_faltar=False):
    """Valor de ``propiedad`` que manda en el elemento de ``cadena`` y su
    selector; ``(None, None)`` si ninguna regla la fija y ``puede_faltar``."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    candidatos = []
    for orden, m in enumerate(re.finditer(r"([^{}@]+)\{([^{}]*)\}", css)):
        valores = re.findall(r"(?:^|;)\s*" + re.escape(propiedad) + r"\s*:\s*([^;]+)", m.group(2))
        if not valores:
            continue
        for selector in m.group(1).split(","):
            selector = selector.strip()
            if selector and _casa(selector, cadena):
                candidatos.append((_especificidad(selector), orden, valores[-1].strip(), selector))
    if not candidatos and puede_faltar:
        return None, None
    assert candidatos, propiedad
    ganador = max(candidatos)
    return ganador[2], ganador[3]


_TABLA = {"tag": "table", "id": "lines-table", "clases": {"table", "editable-table", "salmon-table"}}
_CABECERA = [
    {"tag": "th", "atributos": {"data-col": "acciones", "data-col-fixed": ""}},
    {"tag": "tr", "clases": {"salmon-head"}},
    {"tag": "thead"},
    _TABLA,
]
_CELDA = [
    {"tag": "td", "clases": {"concilia-td", "td-acciones"}, "atributos": {"data-col": "acciones"}},
    {"tag": "tr", "clases": {"conciliacion-row", "salmon-row", "concilia-contract", "concilia-editable"}},
    {"tag": "tbody"},
    _TABLA,
]


def test_f065_cr2_el_motor_de_cascada_se_comporta():
    """El motor en sí: especificidad, combinadores y orden."""
    assert _especificidad(".salmon-table thead tr.salmon-head th") == (0, 2, 3)
    assert _especificidad('.salmon-table thead th[data-col="acciones"]') == (0, 2, 2)
    assert _especificidad("#lines-table td.line-index-cell") == (1, 1, 1)
    assert _casa("tr.conciliacion-row > td.concilia-td", _CELDA)
    assert not _casa("thead > td.concilia-td", _CELDA)
    assert not _casa(".docs-table td", _CELDA)
    assert not _casa(".salmon-table tbody tr:hover td.concilia-td", _CELDA)
    css = (".a td { position: relative; } .salmon-table td.td-acciones { position: sticky; } "
           "td.td-acciones { position: static; } .x::before { position: fixed; } td + td { position: fixed; }")
    assert _gana(css, _CELDA, "position") == ("sticky", ".salmon-table td.td-acciones")
    css = ".salmon-table td { position: sticky; } table td { position: static; } .salmon-table td { position: fixed; }"
    assert _gana(css, _CELDA, "position")[0] == "fixed"


def test_f065_cr2_la_cabecera_de_acciones_gana_la_cascada():
    """Antes, ``.salmon-table thead tr.salmon-head th`` (0,2,3) le ganaba con
    ``position: relative`` y la cabecera se iba con el scroll."""
    css = (_RAIZ / "static" / "styles.css").read_text(encoding="utf-8")

    assert _gana(css, _CABECERA, "position")[0] == "sticky"
    assert _gana(css, _CABECERA, "right")[0] == "0"
    assert _gana(css, _CABECERA, "background")[0].startswith("var(--brand")  # opaca
    assert _gana(css, _CABECERA, "cursor")[0] == "default"  # fija: no se arrastra
    assert "rgba" in _gana(css, _CABECERA, "box-shadow")[0]


def test_f065_cr2_la_celda_de_acciones_gana_la_cascada():
    css = (_RAIZ / "static" / "styles.css").read_text(encoding="utf-8")

    assert _gana(css, _CELDA, "position")[0] == "sticky"
    assert _gana(css, _CELDA, "right")[0] == "0"
    assert _gana(css, _CELDA, "overflow")[0] == "visible"
    # Sin nowrap (los botones bajan de línea): ninguna regla se lo pone a la celda.
    assert _gana(css, _CELDA, "white-space", puede_faltar=True)[0] in (None, "normal")
    for k in range(1, len(_CELDA)):  # ni la hereda de la fila, el tbody o la tabla
        assert _gana(css, _CELDA[k:], "white-space", puede_faltar=True)[0] in (None, "normal")
    assert _gana(css, _CELDA, "text-align")[0] == "right"
    assert "rgba" in _gana(css, _CELDA, "box-shadow")[0]
    # Opaca: el fondo que manda es el de la fila (#f7f4f5), sin transparencia.
    fondo, selector = _gana(css, _CELDA, "background")
    assert fondo == "#f7f4f5" and selector == "tr.conciliacion-row > td.concilia-td"
    boton = [{"tag": "button", "clases": {"btn", "small", "success", "js-cedit-save"}}] + _CELDA
    assert _gana(css, boton, "white-space")[0] == "nowrap"  # cada botón entero


def test_f065_r29v3_acciones_ancho_estable_y_botones_compactos():
    """El ancho no depende de qué botones salgan: columna fija (no se arrastra
    a otro sitio: es la pegada a la derecha) con su ancho por defecto, y
    «Borrar» compacto (✕ con su title)."""
    plantilla = (_RAIZ / "templates" / "document_detail.html").read_text(encoding="utf-8")

    assert '<col data-col="acciones" data-w="200">' in plantilla
    assert '<th data-col="acciones" data-col-fixed>' in plantilla
    borrar = re.search(r'<button[^>]*js-concilia-remove[^>]*>([^<]*)</button>', plantilla)
    assert borrar and borrar.group(1) == "✕"
    assert 'aria-label="Borrar"' in borrar.group(0) and 'title="Borrar esta línea' in borrar.group(0)
    for etiqueta in ("Guardar", "Dividir", "Desbloquear"):  # la lógica de qué botones salen, igual
        assert re.search(r'<button[^>]*>' + etiqueta + '</button>', plantilla), etiqueta


def test_f065_r29v3_columnas_el_bloque_esta_cableado():
    js = _app_js()

    assert 'var gridApi = enhanceTable(document.getElementById("lines-table"));' in js
    assert "document.querySelectorAll('table[data-cols-store]')" in js  # también la bandeja
    assert 'document.getElementById("reset-cols-btn")' in js
    assert "gridApi.reset()" in js


_LOCAL_STORAGE = """
    const LS = {};
    const localStorage = {
        getItem: function (k) { return k in LS ? LS[k] : null; },
        setItem: function (k, v) { LS[k] = String(v); },
        removeItem: function (k) { delete LS[k]; },
    };
    var MIN_W = 56;
"""


@con_node
def test_f065_r29v3_columnas_anchos_orden_y_restablecer(tmp_path):
    casos = _ejecutar_dom(tmp_path, ["rj", "wj", "enhanceTable"], _LOCAL_STORAGE, """
        const tabla = el("table", "", document.body);
        tabla.setAttribute("data-cols-store", "t");
        tabla.setAttribute("data-resizable", "1");
        const cg = el("colgroup", "", tabla);
        const htr = el("tr", "", el("thead", "", tabla));
        const fila = el("tr", "", el("tbody", "", tabla));
        [["partida", 150], ["acciones", 230]].forEach(function (c) {
            const col = el("col", "", cg);
            col.setAttribute("data-col", c[0]);
            col.setAttribute("data-w", String(c[1]));
            el("th", "", htr).setAttribute("data-col", c[0]);
            el("td", "", fila).setAttribute("data-col", c[0]);
        });
        LS["t.width.v1"] = JSON.stringify({partida: 20});  // por debajo del mínimo: no vale
        LS["t.order.v1"] = JSON.stringify(["acciones", "partida"]);
        function orden(tr) { return tr.children.map(function (n) { return n.getAttribute("data-col"); }); }
        const api = enhanceTable(tabla);
        const guardado = {
            cabecera: orden(htr), fila: orden(fila),
            anchos: cg.children.map(function (c) { return [c.getAttribute("data-col"), c.style.width]; }),
            tabla: tabla.style.width,
        };
        api.reset();
        console.log(JSON.stringify({guardado, reset: {cabecera: orden(htr), fila: orden(fila), claves: Object.keys(LS)}}));
    """)

    assert casos == {
        "guardado": {
            "cabecera": ["acciones", "partida"], "fila": ["acciones", "partida"],
            "anchos": [["acciones", "230px"], ["partida", "150px"]],
            "tabla": "380px",
        },
        "reset": {"cabecera": ["partida", "acciones"], "fila": ["partida", "acciones"], "claves": []},
    }
