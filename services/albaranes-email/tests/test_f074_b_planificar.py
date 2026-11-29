# tests/test_f074_b_planificar.py
"""F-074 T14 · bloque B: ``Candidato``, ``Entrega`` y ``planificar_entregas``
(R30, R36). Dominio puro: sin PDF, sin IA, sin red.
"""
from __future__ import annotations

import dataclasses
import random

import pytest
from domain.models.unidad_correo import Candidato, Entrega, planificar_entregas


def _candidato(**valores) -> Candidato:
    base = {
        "att_id": "a1", "nombre": "albaran.pdf", "content_type": "application/pdf",
        "file_bytes": b"%PDF", "sha256": "0" * 64, "paginas": 1, "extra_meta": None,
    }
    base.update(valores)
    return Candidato(**base)


# --- modelos -------------------------------------------------------------- #
def test_f074_r29_candidato_y_entrega_son_inmutables():
    c = _candidato()
    e = Entrega(desde=1, hasta=1, tramos=((0, 1, 1),))
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.paginas = 2  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        e.hasta = 2  # type: ignore[misc]
    assert c.extra_meta is None and c.paginas == 1


def test_f074_r32_entrega_dice_si_une_varios_candidatos():
    assert Entrega(desde=1, hasta=2, tramos=((0, 1, 2),)).une_candidatos is False
    assert Entrega(desde=2, hasta=3, tramos=((0, 2, 2), (1, 1, 1))).une_candidatos is True


# --- planificar_entregas: casos -------------------------------------------- #
def test_f074_r30_un_rango_dentro_de_un_candidato_es_un_tramo_local():
    # candidato 0: páginas globales 1-3; candidato 1: 4; candidato 2: 5-6
    entregas = planificar_entregas((3, 1, 2), ((1, 2), (3, 3), (4, 4), (5, 6)))
    assert entregas == (
        Entrega(desde=1, hasta=2, tramos=((0, 1, 2),)),
        Entrega(desde=3, hasta=3, tramos=((0, 3, 3),)),
        Entrega(desde=4, hasta=4, tramos=((1, 1, 1),)),
        Entrega(desde=5, hasta=6, tramos=((2, 1, 2),)),
    )


def test_f074_r32_un_rango_que_cruza_candidatos_da_varios_tramos_en_orden():
    entregas = planificar_entregas((3, 1, 2), ((1, 1), (2, 5), (6, 6)))
    assert entregas[1] == Entrega(desde=2, hasta=5, tramos=((0, 2, 3), (1, 1, 1), (2, 1, 1)))
    assert entregas[0].tramos == ((0, 1, 1),) and entregas[2].tramos == ((2, 2, 2),)


def test_f074_r30_toda_la_unidad_en_un_rango():
    assert planificar_entregas((1, 1), ((1, 2),)) == (Entrega(desde=1, hasta=2, tramos=((0, 1, 1), (1, 1, 1))),)


@pytest.mark.parametrize(
    "paginas, rangos",
    [
        ((2, 1), ()),                    # sin rangos
        ((2, 1), ((0, 1), (2, 3))),      # empieza en 0
        ((2, 1), ((1, 4),)),             # se sale de 1..T
        ((2, 1), ((2, 1), (3, 3))),      # desde > hasta
        ((2, 1), ((1, 1), (3, 3))),      # deja la 2 sin cubrir
        ((2, 1), ((1, 2), (2, 3))),      # repite la 2
        ((2, 1), ((2, 3), (1, 1))),      # fuera de orden
        ((2, 0), ((1, 2),)),             # candidato sin páginas
        ((), ((1, 1),)),                 # unidad vacía
    ],
)
def test_f074_r36_rangos_que_no_parten_1_a_t_lanzan(paginas, rangos):
    with pytest.raises(ValueError):
        planificar_entregas(paginas, rangos)


# --- propiedad (R36) ------------------------------------------------------- #
def _particion(rng: random.Random, total: int) -> tuple[tuple[int, int], ...]:
    cortes = sorted(rng.sample(range(2, total + 1), rng.randint(0, total - 1))) if total > 1 else []
    inicios = [1, *cortes]
    finales = [c - 1 for c in cortes] + [total]
    return tuple(zip(inicios, finales, strict=True))


def test_f074_r36_propiedad_los_tramos_cubren_cada_pagina_de_cada_candidato_una_vez():
    rng = random.Random(20261128)
    for _ in range(800):
        paginas = tuple(rng.randint(1, 5) for _ in range(rng.randint(1, 6)))
        total = sum(paginas)
        rangos = _particion(rng, total)
        entregas = planificar_entregas(paginas, rangos)

        assert tuple((e.desde, e.hasta) for e in entregas) == rangos
        vistas = [(i, k) for e in entregas for i, d, h in e.tramos for k in range(d, h + 1)]
        esperadas = [(i, k) for i, n in enumerate(paginas) for k in range(1, n + 1)]
        assert vistas == esperadas
        for e in entregas:
            assert sum(h - d + 1 for _, d, h in e.tramos) == e.hasta - e.desde + 1
            assert all(1 <= d <= h <= paginas[i] for i, d, h in e.tramos)
            assert e.une_candidatos == (len({i for i, _, _ in e.tramos}) > 1)
