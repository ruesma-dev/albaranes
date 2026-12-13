# tests/test_f137_t8_equivalentes.py
"""F-137 T8 · demostración ejecutable de los dos supervivientes equivalentes.

La campaña (``progress/mutacion_F-137.md``) deja vivos dos mutantes de
``ruesma_comun/sigrid/postventa.py``, los dos del operador «veracidad»
(``x is None`` ⇒ ``not x``). Son equivalentes si ``x`` nunca es un valor falso
distinto de ``None``; aquí se demuestra para cada uno (RM5 de CHECKPOINTS).

1. ``postventa.py:74`` ``if encaje is None`` ⇒ ``if not encaje``: ``encaje`` es
   lo que da ``re.Pattern.fullmatch``, ``None`` o un ``re.Match``, y un
   ``re.Match`` es siempre verdadero (aunque case la cadena vacía).
2. ``postventa.py:122`` ``if clave is None`` ⇒ ``if not clave``: ``clave`` es lo
   que da ``clave_obra_reparada``, ``None`` o 4–5 caracteres (3–4 cifras con
   ``zfill(4)`` y, como mucho, una letra): nunca ``""``.

3. (Campaña de D8, 2026-12-13) ``postventa.py:71`` ``if texto is None`` ⇒
   ``if not texto``: todo valor falso que llega (``""``, ``0``, ``0.0``,
   ``False``, colecciones vacías) ya da ``None`` sin la guarda, porque su texto
   plegado no tiene 3–4 cifras.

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


def test_f137_t8_un_valor_falso_ya_da_none_sin_la_guarda():
    from decimal import Decimal

    for falso in ("", 0, 0.0, False, Decimal(0), [], (), {}, set(), b""):
        assert not falso
        # Lo que haría el código sin la guarda: plegar, limpiar y casar.
        limpio = P._RE_NO_ALFANUMERICO.sub("", P._plegado(falso))
        assert P._RE_CLAVE.fullmatch(limpio) is None, (falso, limpio)
        assert P.clave_obra_reparada(falso) is None
