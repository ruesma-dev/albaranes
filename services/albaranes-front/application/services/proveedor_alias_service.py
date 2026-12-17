# application/services/proveedor_alias_service.py
"""Pestaña «Alias» de sv4 (F-142 · R20–R28): validación, Sigrid y sugerencias.

- Alta y edición (R21, R22, R28): el par pasa ``validar_par`` de comun, no
  existe ya (en cualquier orden) y los dos CIF son proveedores VIVOS de
  Sigrid (búsqueda global de F-114, con el CIF normalizado exacto). Se guarda
  el par canónico con las razones sociales de Sigrid.
- Sugerencias (R25, R26): los cambios de proveedor hechos a mano (CIF de la
  instantánea del «Guardar» ⇒ CIF del merge) que se repiten en N albaranes
  distintos. Solo lectura: nunca crea un alias; lo confirma una persona.
"""
from __future__ import annotations

import json
import logging
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from ruesma_comun.proveedores import (
    cifs_propios,
    distancia_edicion,
    es_cif_propio,
    normalizar_cif,
    par_canonico,
    validar_par,
)

from domain.models.alias_models import (
    AVISO_TABLA_ALIAS,
    AliasInexistente,
    AliasYaExiste,
    ListadoAlias,
    ParAlias,
    SugerenciaAlias,
    TablaAliasInexistente,
)

logger = logging.getLogger(__name__)

_LOG = "[alias]"

MENSAJE_GUARDADO = "Alias guardado"
MENSAJE_QUITADO = "Alias quitado"
MENSAJE_YA_EXISTE = "Ese alias ya existe."
MENSAJE_NO_EXISTIA = "Ese alias ya no existía."
MENSAJE_EDITADO_NO_EXISTE = "El alias que querías editar ya no existe."
MENSAJE_SIN_SIGRID = "Sigrid no está configurado en sv4: no se pueden comprobar los CIF."

#: (R22) Motivo de ``validar_par`` ⇒ texto para el revisor.
MENSAJES_VALIDACION = {
    "cif_vacio": "Faltan los dos CIF del alias.",
    "cif_iguales": "Los dos CIF son el mismo proveedor.",
    "cif_propio": "Un CIF es de Construcciones Ruesma: no puede ser alias de un proveedor.",
}

#: (D13) CIF a esta distancia o menos son una lectura errónea, no un alias.
DISTANCIA_CIF_PARECIDO = 2


class ProveedorAliasService:
    def __init__(
        self,
        repository: Any,
        sigrid_client: Any | None,
        *,
        n_min: int = 3,
        propios: frozenset[str] | None = None,
    ) -> None:
        self._repo = repository
        self._sigrid = sigrid_client
        self._n_min = n_min
        self._propios = propios if propios is not None else cifs_propios(None)

    # ------------------------------------------------------------------ #
    # Lectura
    # ------------------------------------------------------------------ #
    def listar(self) -> ListadoAlias:
        """(R20, R24) Pares y sugerencias; sin tabla, solo el aviso."""
        try:
            pares = self._repo.listar()
        except TablaAliasInexistente:
            return ListadoAlias(pares=[], sugerencias=[], aviso=AVISO_TABLA_ALIAS)
        return ListadoAlias(pares=pares, sugerencias=self._sugerencias(pares))

    def sugerencias(self, n_min: int | None = None) -> list[SugerenciaAlias]:
        """(R25, R26) Sugerencias, en solo lectura. Sin tabla, ninguna."""
        try:
            pares = self._repo.listar()
        except TablaAliasInexistente:
            return []
        return self._sugerencias(pares, n_min)

    def _sugerencias(
        self, pares: list[ParAlias], n_min: int | None = None,
    ) -> list[SugerenciaAlias]:
        minimo = self._n_min if n_min is None else n_min
        existentes = {par_canonico(p.cif, p.cif_alias) for p in pares}
        grupos: dict[tuple[str, str], dict[str, Any]] = defaultdict(
            lambda: {"docs": set(), "obras": set(), "nombres": (None, None)}
        )
        for doc, payload, cif_ahora, nombre_ahora, obra in self._repo.cambios_de_proveedor():
            antes = _proveedor_anterior(payload)
            if antes is None:
                continue
            cif_antes, nombre_antes = antes
            leido, final = normalizar_cif(cif_antes), normalizar_cif(cif_ahora)
            if not leido or not final or leido == final:
                continue
            grupo = grupos[(leido, final)]
            grupo["docs"].add(doc)
            if obra:
                grupo["obras"].add(obra)
            grupo["nombres"] = (nombre_antes, nombre_ahora)
        sugerencias = [
            SugerenciaAlias(
                cif_leido=leido, cif_final=final,
                nombre_leido=g["nombres"][0], nombre_final=g["nombres"][1],
                albaranes=len(g["docs"]), obras=sorted(g["obras"]),
            )
            for (leido, final), g in grupos.items()
            if len(g["docs"]) >= minimo
            and par_canonico(leido, final) not in existentes
            and not es_cif_propio(leido, self._propios)
            and not es_cif_propio(final, self._propios)
            and distancia_edicion(leido, final) > DISTANCIA_CIF_PARECIDO
        ]
        sugerencias.sort(key=lambda s: (-s.albaranes, s.cif_leido, s.cif_final))
        return sugerencias

    # ------------------------------------------------------------------ #
    # Escritura (siempre por una persona: R26)
    # ------------------------------------------------------------------ #
    def crear(self, cif_a: str | None, cif_b: str | None, creado_por: str | None) -> str:
        """(R21, R22) Alta (o «Confirmar» de una sugerencia)."""
        try:
            par, error = self._preparar(cif_a, cif_b, creado_por, viejo=None)
            if error:
                return error
            self._repo.insertar(par)
        except TablaAliasInexistente:
            return AVISO_TABLA_ALIAS
        except AliasYaExiste:
            return MENSAJE_YA_EXISTE
        logger.info("%s alta %s ~ %s por %s", _LOG, par.cif, par.cif_alias, creado_por)
        return MENSAJE_GUARDADO

    def editar(
        self,
        viejo: tuple[str | None, str | None],
        cif_a: str | None,
        cif_b: str | None,
        creado_por: str | None,
    ) -> str:
        """(R28) Sustituye el par ``viejo`` por el nuevo en una transacción."""
        viejo_canonico = par_canonico(*viejo)
        try:
            par, error = self._preparar(cif_a, cif_b, creado_por, viejo=viejo_canonico)
            if error:
                return error
            self._repo.sustituir(viejo_canonico, par)
        except TablaAliasInexistente:
            return AVISO_TABLA_ALIAS
        except AliasYaExiste:
            return MENSAJE_YA_EXISTE
        except AliasInexistente:
            return MENSAJE_EDITADO_NO_EXISTE
        logger.info(
            "%s edición %s ~ %s ⇒ %s ~ %s por %s", _LOG, *viejo_canonico,
            par.cif, par.cif_alias, creado_por,
        )
        return MENSAJE_GUARDADO

    def quitar(
        self, cif_a: str | None, cif_b: str | None, quitado_por: str | None = None,
    ) -> str:
        """(R23) Borra el par; los albaranes ya resueltos no se tocan.

        Quién lo quita queda en el log (review 1, O6): la fila se borra.
        """
        a, b = par_canonico(cif_a, cif_b)
        try:
            quitado = self._repo.quitar(a, b)
        except TablaAliasInexistente:
            return AVISO_TABLA_ALIAS
        if not quitado:
            return MENSAJE_NO_EXISTIA
        logger.info("%s baja %s ~ %s por %s", _LOG, a, b, quitado_por)
        return MENSAJE_QUITADO

    def _preparar(
        self,
        cif_a: str | None,
        cif_b: str | None,
        creado_por: str | None,
        *,
        viejo: tuple[str, str] | None,
    ) -> tuple[ParAlias | None, str | None]:
        """Valida (R2), comprueba que no existe y que los dos son vivos en
        Sigrid. Devuelve ``(par, None)`` o ``(None, motivo en claro)``."""
        motivo = validar_par(cif_a, cif_b, cifs_propios=self._propios)
        if motivo:
            return None, MENSAJES_VALIDACION[motivo]
        cif, cif_alias = par_canonico(cif_a, cif_b)
        if (cif, cif_alias) != viejo and self._repo.existe(cif, cif_alias):
            return None, MENSAJE_YA_EXISTE
        if self._sigrid is None:
            return None, MENSAJE_SIN_SIGRID
        nombres: list[str | None] = []
        for uno in (cif, cif_alias):
            try:
                nombre = self._proveedor_vivo(uno)
            except Exception as exc:  # noqa: BLE001 - se dice en claro
                logger.warning("%s Sigrid falló comprobando %s: %r", _LOG, uno, exc)
                return None, f"Error consultando Sigrid: no se ha guardado nada ({exc})."
            if nombre is False:
                return None, f"El CIF {uno} no es un proveedor vivo en Sigrid."
            nombres.append(nombre)
        return ParAlias(
            cif=cif, cif_alias=cif_alias, nombre=nombres[0], nombre_alias=nombres[1],
            creado_por=(creado_por or "").strip() or None,
            creado_at_utc=datetime.now(timezone.utc).isoformat(),
        ), None

    def _proveedor_vivo(self, cif: str) -> str | None | bool:
        """Razón social del proveedor vivo con ese CIF exacto; ``False`` si
        Sigrid no lo tiene (la búsqueda es por subcadena: se exige el CIF)."""
        busqueda = self._sigrid.buscar_proveedores(texto=cif)
        for item in busqueda.items:
            if normalizar_cif(item.cif) == cif:
                return item.nombre
        return False


def _proveedor_anterior(payload: Any) -> tuple[str | None, str | None] | None:
    """(R25) CIF y nombre del proveedor en la instantánea ``restore`` del
    merge que guarda el «Guardar»; ``None`` si no se puede leer."""
    try:
        datos = json.loads(payload) if isinstance(payload, str) else payload
    except (TypeError, ValueError):
        return None
    if not isinstance(datos, dict):
        return None
    for instantanea in datos.get("restore") or []:
        if not isinstance(instantanea, dict):
            continue
        if instantanea.get("table") != "albaran_documents_merge":
            continue
        valores = instantanea.get("values") or {}
        if isinstance(valores, dict):
            return valores.get("proveedor_cif"), valores.get("proveedor_nombre")
    return None
