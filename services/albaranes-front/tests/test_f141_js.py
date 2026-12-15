# tests/test_f141_js.py
"""F-141 · R15, R16 · el filtro de las líneas del contrato y el aviso sin
contrato (``static/app.js``), EJECUTADO con node.

- R15: ``textoBusquedaLinea(cl)`` junta partida (cod y completo), descripción
  y nombre de la partida, sin acentos ni mayúsculas: el filtro del panel
  «Traer líneas contrato» encuentra una línea por el nombre de su partida. El
  combo de «Origen ✎» busca en la etiqueta, que ya lleva ese nombre (R14).
- R16: sin líneas, el panel dice «Este albarán no tiene las líneas de su
  contrato. Pulsa «Guardar y volver a buscar».».

Patrón de ``test_f065_f1_js.py`` (funciones sacadas del fuente).
"""
from __future__ import annotations

from test_f065_f1_js import _app_js, _ejecutar, con_node

_LINEA = """
const CL = {id: 502, part: "99.01.64", partMostrada: "CD.99.01.64", desc: "Grúa móvil 40 T",
            nombrePartida: "Maquinaria de Elevación", unidad: "H", precio: 115,
            label: "CD.99.01.64 · Grúa móvil 40 T · 115.00 €/H · Maquinaria de Elevación"};
"""


@con_node
def test_f141_r15_el_texto_de_busqueda_lleva_el_nombre_de_la_partida(tmp_path):
    casos = _ejecutar(tmp_path, ["_normLine", "textoBusquedaLinea"], _LINEA + """
        const t = textoBusquedaLinea(CL);
        console.log(JSON.stringify({
            t: t,
            nombre: t.indexOf("maquinaria de elevacion") !== -1,
            completo: t.indexOf("cd.99.01.64") !== -1,
            cod: t.indexOf("99.01.64") !== -1,
            desc: t.indexOf("grua movil") !== -1,
            vacia: textoBusquedaLinea({id: 1}),
        }));
    """)
    assert casos["nombre"] and casos["completo"] and casos["cod"] and casos["desc"]
    assert casos["vacia"] == ""


def test_f141_r15_el_panel_filtra_con_textoBusquedaLinea():
    js = _app_js()
    panel = js[js.index("(function wireTraerContrato()"):]
    panel = panel[:panel.index("btn.addEventListener")]
    assert "textoBusquedaLinea(cl)" in panel


def test_f141_r16_el_panel_sin_lineas_dice_que_pulse_guardar_y_volver_a_buscar():
    js = _app_js()
    assert ("Este albarán no tiene las líneas de su contrato. "
            "Pulsa «Guardar y volver a buscar».") in js
    assert "El contrato seleccionado no tiene líneas" not in js
