# domain/models/alias_models.py
"""Modelos de la pestaña «Alias» de sv4 (F-142 · R20–R28).

Un alias es un par de CIF de proveedor de Sigrid que, a efectos de contrato,
son la misma empresa del grupo (regla pura en ``ruesma_comun.proveedores``).
La tabla ``proveedor_alias`` la crea sv3; sv4 la lista y la edita.
"""
from __future__ import annotations

from dataclasses import dataclass, field

#: (R24) sv4 desplegado antes que sv3: la tabla aún no existe.
AVISO_TABLA_ALIAS = "La tabla de alias aún no existe"


class TablaAliasInexistente(Exception):
    """La tabla ``proveedor_alias`` no existe todavía (R24)."""


class AliasYaExiste(Exception):
    """El par ya está dado de alta, en cualquier orden (R22)."""


class AliasInexistente(Exception):
    """El par que se quiere editar o quitar ya no existe (R23, R28)."""


@dataclass(frozen=True)
class ParAlias:
    """Una fila de ``proveedor_alias`` (par canónico: ``cif`` < ``cif_alias``)."""

    cif: str
    cif_alias: str
    nombre: str | None
    nombre_alias: str | None
    creado_por: str | None
    creado_at_utc: str | None


@dataclass(frozen=True)
class SugerenciaAlias:
    """(R25) Cambio de proveedor hecho a mano que se repite: CIF leído ⇒
    CIF final, con nombres, albaranes distintos y obras."""

    cif_leido: str
    cif_final: str
    nombre_leido: str | None
    nombre_final: str | None
    albaranes: int
    obras: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ListadoAlias:
    """Lo que pinta ``GET /alias``: pares, sugerencias y el aviso de R24."""

    pares: list[ParAlias]
    sugerencias: list[SugerenciaAlias]
    aviso: str | None = None
