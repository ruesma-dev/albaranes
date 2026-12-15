# ruesma_comun/proveedores/alias.py
"""Alias de proveedor: regla pura del par (F-142 · R1–R3).

Un alias empareja dos CIF de proveedor de Sigrid que son, a efectos de
contrato, la misma empresa del grupo: la IA lee en la cabecera a una y el
contrato de la obra está a nombre de la otra (caso real, obra 0711:
«HORMIGONES Y ARIDOS CORREDOR» B83814855 ~ «HORMIGONES DEL CORREDOR»
B84200617). La tabla ``proveedor_alias`` (sv3) guarda los pares; sv3 busca
el contrato con el alias cuando el leído no lo tiene y sv4 los da de alta.

D3: el alias es SIMÉTRICO (un par vale en los dos sentidos) y solo DIRECTO
(A~B y B~C no dan A~C). Puro y sin E/S.
"""
from __future__ import annotations

from collections.abc import Iterable

from ruesma_comun.proveedores.identificador import normalizar_cif
from ruesma_comun.proveedores.propios import cifs_propios as _cifs_propios_por_defecto
from ruesma_comun.proveedores.propios import es_cif_propio

#: Motivos por los que un par no vale (R2), en el orden en que se miran.
MOTIVO_CIF_VACIO = "cif_vacio"
MOTIVO_CIF_IGUALES = "cif_iguales"
MOTIVO_CIF_PROPIO = "cif_propio"


def _propios(cifs_propios: frozenset[str] | None) -> frozenset[str]:
    return cifs_propios if cifs_propios is not None else _cifs_propios_por_defecto(None)


def par_canonico(cif_a: str | None, cif_b: str | None) -> tuple[str, str]:
    """(R1) Los dos CIF normalizados con el menor primero.

    Un par es el mismo en cualquier orden (D3). Un CIF vacío queda como
    cadena vacía (``validar_par`` lo rechaza antes de guardar nada).
    """
    a = normalizar_cif(cif_a) or ""
    b = normalizar_cif(cif_b) or ""
    return (a, b) if a <= b else (b, a)


def validar_par(
    cif_a: str | None,
    cif_b: str | None,
    *,
    cifs_propios: frozenset[str] | None = None,
) -> str | None:
    """(R2) Motivo por el que el par no vale, o ``None`` si vale.

    ``cif_vacio`` (alguno vacío tras normalizar), ``cif_iguales`` (los dos
    normalizados son el mismo) o ``cif_propio`` (alguno es de Construcciones
    Ruesma, regla 18; ``cifs_propios`` amplía la lista de serie).
    """
    a, b = normalizar_cif(cif_a), normalizar_cif(cif_b)
    if not a or not b:
        return MOTIVO_CIF_VACIO
    if a == b:
        return MOTIVO_CIF_IGUALES
    propios = _propios(cifs_propios)
    if es_cif_propio(a, propios) or es_cif_propio(b, propios):
        return MOTIVO_CIF_PROPIO
    return None


def alias_de(
    cif: str | None,
    pares: Iterable[tuple[str | None, str | None]],
    *,
    cifs_propios: frozenset[str] | None = None,
) -> list[str]:
    """(R3) Alias DIRECTOS de ``cif`` en cualquiera de los dos lados del par.

    Normalizados, sin repetir, sin el propio ``cif`` ni CIF propios y
    ordenados por CIF; nunca alias de alias. Con ``cif`` vacío o sin pares,
    lista vacía.
    """
    propio = normalizar_cif(cif)
    if not propio:
        return []
    propios = _propios(cifs_propios)
    encontrados: set[str] = set()
    for lado_a, lado_b in pares:
        a, b = normalizar_cif(lado_a), normalizar_cif(lado_b)
        if a == propio:
            otro = b
        elif b == propio:
            otro = a
        else:
            continue
        if otro and otro != propio and not es_cif_propio(otro, propios):
            encontrados.add(otro)
    return sorted(encontrados)
