# ruesma_comun/proveedores/__init__.py
"""Identificador fiscal de los proveedores (F-062 · R1, R2).

Una sola regla del CIF/NIF/NIE para todos los servicios: hoy la importa
sv3 (red de proveedor); sv4 y F-055 la querrán al elegir o verificar un
proveedor.

F-063: la lista de CIF propios (Construcciones Ruesma), que nunca son el
proveedor de un albarán.

F-142: el alias de proveedor (par de CIF de empresas del grupo, regla pura
en ``alias``) y ``distancia_edicion``, que sube desde sv3 para que sv4 la
use al sugerir alias.
"""
from ruesma_comun.proveedores.alias import (
    alias_de,
    par_canonico,
    validar_par,
)
from ruesma_comun.proveedores.identificador import (
    distancia_edicion,
    identificador_fiscal_valido,
    normalizar_cif,
)
from ruesma_comun.proveedores.propios import (
    CIFS_PROPIOS_POR_DEFECTO,
    cifs_propios,
    es_cif_propio,
)

__all__ = [
    "CIFS_PROPIOS_POR_DEFECTO",
    "alias_de",
    "cifs_propios",
    "distancia_edicion",
    "es_cif_propio",
    "identificador_fiscal_valido",
    "normalizar_cif",
    "par_canonico",
    "validar_par",
]
