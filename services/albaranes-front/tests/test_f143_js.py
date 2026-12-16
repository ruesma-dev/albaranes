# tests/test_f143_js.py
"""F-143 · R10: «Guardar y aprobar» confirma antes con el aviso de las filas
que no irán a Sigrid.

El JS de ``static/app.js`` se EJECUTA con node sobre ``tests/dom_falso.js`` con
la escena de ``test_f077_guardar_y_aprobar_js`` (dos filas editables,
``#approve-btn`` con sus ``data-aviso-*`` y dobles de ``fetch``, ``confirm`` y
``location``). Aquí el GET del documento trae además ``aviso_sin_sigrid``.

- Sin filas guardadas: confirma con el aviso pintado (``data-aviso-sin-sigrid``).
- Con filas guardadas: primero las filas, luego el aviso vigente (GET), luego
  la confirmación y, si se acepta, el PUT.
- Con el de la suma también: una sola confirmación, la suma delante y la
  pregunta una vez, al final.
- Si se cancela, no se aprueba.
"""
from __future__ import annotations

import json

from test_f065_f1_js import con_node
from test_f077_guardar_y_aprobar_js import (
    AVISO_GET,
    AVISO_PINTADO,
    _correr,
    _patch,
    _put,
)

SIN_SIGRID = "Líneas sin cantidad o importe: 3. No irán a Sigrid."
SIN_SIGRID_GET = "Líneas sin cantidad o importe: 1, 3. No irán a Sigrid."
PREGUNTA = " ¿Aprobar igualmente?"
_GET = "GET /api/documents/DOC"


def _preparacion(*, suma_pintada: str = "", sin_sigrid_pintado: str = SIN_SIGRID) -> str:
    """Los ``data-aviso-*`` pintados y un GET que trae ``aviso_sin_sigrid``
    (``avisoSinSigridGet``) además del ``aviso_suma`` de la escena."""
    return f"""
        approveBtn.dataset.avisoSuma = {json.dumps(suma_pintada)};
        approveBtn.dataset.avisoSinSigrid = {json.dumps(sin_sigrid_pintado)};
        let avisoSinSigridGet = "";
        const _fetchEscena = globalThis.fetch;
        globalThis.fetch = function (url, init) {{
            const metodo = (init && init.method) || "GET";
            const promesa = _fetchEscena(url, init);
            if (metodo !== "GET") {{ return promesa; }}
            return promesa.then(function (r) {{
                const leer = r.json;
                return Object.assign({{}}, r, {{json: function () {{
                    return leer().then(function (c) {{
                        c.aviso_sin_sigrid = avisoSinSigridGet || null;
                        return c;
                    }});
                }}}});
            }});
        }};
    """


@con_node
def test_f143_r10_sin_filas_guardadas_confirma_con_el_aviso_pintado(tmp_path):
    casos = _correr(tmp_path, "await guardarCabecera(true);", _preparacion())

    assert casos["confirmaciones"] == [SIN_SIGRID + PREGUNTA]
    pet = casos["peticiones"]
    assert len(pet) == 1 and _put(pet[0], True)


@con_node
def test_f143_r10_con_filas_guardadas_lee_el_aviso_vigente_y_en_orden(tmp_path):
    casos = _correr(tmp_path, """
        f1.cant.value = "6";
        avisoSinSigridGet = SIN_GET;
        await guardarCabecera(true);
    """, "const SIN_GET = " + json.dumps(SIN_SIGRID_GET) + ";\n" + _preparacion())

    pet = casos["peticiones"]
    assert pet[:2] == [_patch(12, {"cantidad": 6}), _GET]
    assert len(pet) == 3 and _put(pet[2], True)
    assert casos["confirmaciones"] == [SIN_SIGRID_GET + PREGUNTA]


@con_node
def test_f143_r10_con_filas_guardadas_y_sin_aviso_vigente_no_pregunta(tmp_path):
    casos = _correr(tmp_path, """
        f1.cant.value = "6";
        await guardarCabecera(true);
    """, _preparacion())

    assert casos["confirmaciones"] == []
    assert _put(casos["peticiones"][-1], True)


@con_node
def test_f143_r10_un_solo_confirm_con_la_suma_delante(tmp_path):
    casos = _correr(tmp_path, "await guardarCabecera(true);",
                    _preparacion(suma_pintada=AVISO_PINTADO))

    suma_sin_pregunta = AVISO_PINTADO.removesuffix(PREGUNTA)
    assert casos["confirmaciones"] == [suma_sin_pregunta + "\n\n" + SIN_SIGRID + PREGUNTA]


@con_node
def test_f143_r10_un_solo_confirm_con_los_dos_vigentes(tmp_path):
    casos = _correr(tmp_path, """
        f2.cant.value = "4";
        avisoGet = AVISO_GET;
        avisoSinSigridGet = SIN_GET;
        await guardarCabecera(true);
    """, "const SIN_GET = " + json.dumps(SIN_SIGRID_GET) + ";\n"
         + _preparacion(suma_pintada=AVISO_PINTADO))

    assert casos["confirmaciones"] == [
        AVISO_GET.removesuffix(PREGUNTA) + "\n\n" + SIN_SIGRID_GET + PREGUNTA]


@con_node
def test_f143_r10_si_cancela_no_aprueba(tmp_path):
    casos = _correr(tmp_path, """
        respuestaConfirm = false;
        await guardarCabecera(true);
    """, _preparacion())

    assert casos["confirmaciones"] == [SIN_SIGRID + PREGUNTA]
    assert casos["peticiones"] == []
    assert casos["aprobarActivo"] is True


@con_node
def test_f143_r19_solo_la_suma_como_hoy(tmp_path):
    casos = _correr(tmp_path, "await guardarCabecera(true);",
                    _preparacion(suma_pintada=AVISO_PINTADO, sin_sigrid_pintado=""))

    assert casos["confirmaciones"] == [AVISO_PINTADO]


@con_node
def test_f143_r10_guardar_sin_aprobar_no_pregunta(tmp_path):
    casos = _correr(tmp_path, "await guardarCabecera(false);", _preparacion())

    assert casos["confirmaciones"] == []
