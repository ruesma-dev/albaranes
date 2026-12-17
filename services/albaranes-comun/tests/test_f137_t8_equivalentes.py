# tests/test_f137_t8_equivalentes.py
"""F-137 T8 · demostración ejecutable de los dos supervivientes equivalentes.

La campaña del 12-12 (``progress/mutacion_F-137.md``) dejó vivos dos mutantes de
``ruesma_comun/sigrid/postventa.py``, los dos del operador «veracidad»
(``x is None`` ⇒ ``not x``). Son equivalentes si ``x`` nunca es un valor falso
distinto de ``None``; aquí se demuestra para cada uno (RM5 de CHECKPOINTS).

1. ``postventa.py:75`` ``if encaje is None`` ⇒ ``if not encaje``: ``encaje`` es
   lo que da ``re.Pattern.fullmatch``, ``None`` o un ``re.Match``, y un
   ``re.Match`` es siempre verdadero (aunque case la cadena vacía).
2. ``postventa.py:124`` ``if clave is None`` ⇒ ``if not clave``: ``clave`` es lo
   que da ``clave_obra_reparada``, ``None`` o 4–5 caracteres (3–4 cifras con
   ``zfill(4)`` y, como mucho, una letra): nunca ``""``.

3. Aparte, NO equivalente: ``postventa.py:71`` ``if texto is None`` ⇒
   ``if not texto`` sobrevivía en la campaña de D8 (2026-12-13) y desde
   ``50cece62`` lo mata la frontera
   (``test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente``): está
   **muerto por el test de frontera**. Contexto: el único llamador de
   producción (sv6, ``normalizador_partidas.py``) pasa
   ``linea.codigo_partida_albaran``, ``Optional[str]`` de un modelo pydantic v2
   que rechaza números (lo fija sv6 en
   ``test_f137_normalizador_postventa.py::test_f137_t8_el_modelo_rechaza_un_numero_en_la_partida``);
   las otras llamadas (``postventa.py:87``, ``:126``) reciben ``str`` no
   vacía. En ``str | None`` el único falso distinto de ``None`` es ``""``, y da
   ``None`` también sin la guarda. El test de frontera pasa
   ``Decimal("0.00")``, falso: el original da ``"0000"`` y el mutante ``None``.

No se quita ninguna guarda (RM6): las tres siguen en el código.
"""
from __future__ import annotations

import itertools
import string

from ruesma_comun.sigrid import postventa as P


def test_f137_t8_un_match_es_siempre_verdadero():
    # El patrón no admite la cadena vacía; y aunque la admitiera, el Match es
    # verdadero: ``re.Match`` no define ``__bool__`` ni ``__len__``.
    assert P._RE_CLAVE.fullmatch("") is None
    for texto in ("489", "0489", "0593B", "1234Z"):
        encaje = P._RE_CLAVE.fullmatch(texto)
        assert encaje is not None and bool(encaje) is True
    vacio = __import__("re").compile(r"x?").fullmatch("")
    assert vacio is not None and bool(vacio) is True


def _entradas():
    """Barrido de entradas: vacías, separadores, cifras de 0 a 6 y letras."""
    yield from (None, "", " ", "-", ".", "_", " ", "　")
    alfabeto = "0123456789AB-. b"
    for n in range(1, 6):
        for tupla in itertools.product(alfabeto, repeat=n):
            yield "".join(tupla)
    for n in range(8):
        yield "0" * n
        yield "9" * n + "Z"
    yield from string.printable


def test_f137_t8_clave_es_none_o_no_vacia():
    vistas = 0
    for texto in _entradas():
        clave = P.clave_obra_reparada(texto)
        assert clave is None or 4 <= len(clave) <= 5, (texto, clave)
        vistas += 1
    assert vistas > 100_000  # el barrido no es trivial


def test_f137_t8_en_str_o_none_lo_falso_ya_da_none_sin_la_guarda():
    # Dominio real de la lectura: ``str | None``. Su único falso además de
    # ``None`` es ``""``, y sin la guarda también da ``None``.
    for falso in ("", None):
        assert not falso
        assert P.clave_obra_reparada(falso) is None
    # Lo que haría el código sin la guarda con ``""``: plegar, limpiar y casar.
    limpio = P._RE_NO_ALFANUMERICO.sub("", P._plegado(""))
    assert P._RE_CLAVE.fullmatch(limpio) is None


def test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente():
    # Fuera de ``str | None`` el mutante SÍ cambiaría el resultado: un
    # ``Decimal("0.00")`` es falso, pero se pliega a «0.00» ⇒ «000» ⇒ «0000».
    # Por eso la equivalencia depende de que pydantic rechace números (sv6).
    from decimal import Decimal

    for cero in (Decimal("0.00"), Decimal("0.000")):
        assert not cero
        assert P.clave_obra_reparada(cero) == "0000"
