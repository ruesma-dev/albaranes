# domain/ports/proveedor_alias_port.py
"""Puerto de los alias de proveedor (F-142 · R19, design §5).

La búsqueda del contrato (``ContratoEnrichmentService``) pregunta por los
alias DIRECTOS del CIF leído; la implementación lee la tabla
``proveedor_alias`` y aplica la regla pura de comun
(``ruesma_comun.proveedores.alias_de``).
"""
from __future__ import annotations

from typing import Protocol


class ProveedorAliasPort(Protocol):
    def alias_de(self, cif: str) -> list[str]:
        """Alias directos de ``cif`` (normalizados, sin repetir, ordenados).

        Lista vacía si no tiene. Puede lanzar si la tabla no se puede leer:
        el servicio lo registra y busca solo con el leído (R12).
        """
        ...
