# domain/services/unificacion_contratos.py
"""F-141 · El plan de la migración de las copias al contrato único (puro).

Antes de F-141, sv3 guardaba una copia del contrato (cabecera y líneas) por
albarán. La migración (``scripts/unificar_contratos_f141.py``) deja uno por
contrato de Sigrid y una línea por ``ctrpro``. Aquí se decide qué se hace, sin
E/S, para que el script solo ejecute y los tests lo prueben sin BBDD:

- R25: las cabeceras se agrupan por identidad (código, CIF, obra; sin
  espacios y el CIF en mayúsculas). El canónico del grupo es el de
  ``sigrid_ide``, el ``fetched_at_utc`` más reciente y el mayor ``id``, por
  ese orden. Cada documento con copias queda vinculado al canónico.
- R26: por cada ``ctrpro`` (``sigrid_ide`` de línea) se conserva la versión
  más reciente (en empate, la de mayor ``id``), colgada del canónico; las
  demás se borran y sus filas se remapean a la conservada (R27). Una línea
  sin ``ctrpro`` (hoy, ninguna) no se puede fusionar: se mueve al canónico.
- :class:`PlanInconsistente`: un grupo con dos ``sigrid_ide``, un
  ``sigrid_ide`` en dos grupos o un ``ctrpro`` en dos grupos. Hoy, ninguno.
- R30: sobre lo ya unificado, el plan sale vacío.
- H1 (review 1): un vínculo que ya existe (fase 1) a una copia que no es la
  canónica se reapunta a la canónica; si no, el CASCADE de la FK se lo
  llevaría al borrar la copia y el documento se quedaría sin contrato.
- H4 (review 1; enlazar huérfanos, humano 2026-12-16): un documento que
  seleccionó un contrato y no tiene ni copia propia ni vínculo con ese
  código (lo veía el «Fix jun 2026» de sv4) se vincula al canónico de su
  código + CIF + obra (el CIF sin espacios y en mayúsculas, la obra
  normalizada). Sin canónico o con más de uno, no se vincula: se informa.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ruesma_comun.obras.codigo import normalizar_codigo_obra


class PlanInconsistente(Exception):
    """Los datos no admiten un contrato único sin decidir a mano."""


@dataclass(frozen=True)
class Cabecera:
    id: int
    codigo_contrato: str
    cif_proveedor: str | None
    codigo_obra: str | None
    sigrid_ide: int | None
    fetched_at_utc: str | None
    document_id: str | None


@dataclass(frozen=True)
class Linea:
    id: int
    contrato_id: int
    sigrid_ide: int | None
    fetched_at_utc: str | None


@dataclass(frozen=True)
class Huerfano:
    """(H4) Documento con ``selected_contrato_codigo`` sin contrato de ese
    código: ni copia propia ni vínculo. CIF y obra, los del documento."""
    document_id: str
    codigo_contrato: str
    cif_proveedor: str | None
    codigo_obra: str | None


@dataclass
class Plan:
    """Lo que hay que hacer. ``canonica_de``: cabecera → su canónica;
    ``linea_conservada``: ``ctrpro`` → línea que queda; ``remapeo``: línea
    que se borra → la conservada; ``lineas_a_mover``: línea conservada →
    canónica de la que pasa a colgar; ``cabeceras_sin_documento``: canónicas
    a las que hay que poner ``document_id`` NULL."""

    canonica_de: dict[int, int] = field(default_factory=dict)
    vinculos: set[tuple[str, int]] = field(default_factory=set)
    cabeceras_a_borrar: list[int] = field(default_factory=list)
    cabeceras_sin_documento: list[int] = field(default_factory=list)
    linea_conservada: dict[int, int] = field(default_factory=dict)
    remapeo: dict[int, int] = field(default_factory=dict)
    lineas_a_borrar: list[int] = field(default_factory=list)
    lineas_a_mover: dict[int, int] = field(default_factory=dict)
    # (H4) Huérfano → canónico al que se vincula; los que no se vinculan.
    huerfanos_enlazados: dict[str, int] = field(default_factory=dict)
    huerfanos_sin_canonico: list[str] = field(default_factory=list)
    huerfanos_ambiguos: dict[str, list[int]] = field(default_factory=dict)

    @property
    def vacio(self) -> bool:
        """(R30) Nada que cambiar: ya estaba unificado. Los huérfanos que no
        se pueden vincular no cuentan: se informa de ellos y nada más."""
        return not (self.vinculos or self.cabeceras_a_borrar
                    or self.cabeceras_sin_documento or self.remapeo
                    or self.lineas_a_borrar or self.lineas_a_mover)


def _identidad(c: Cabecera) -> tuple[str, str, str]:
    return (
        (c.codigo_contrato or "").strip(),
        (c.cif_proveedor or "").strip().upper(),
        (c.codigo_obra or "").strip(),
    )


def _identidad_enlace(codigo: str | None, cif: str | None,
                      obra: str | None) -> tuple[str, str, str]:
    """(H4) La identidad con la que se busca el canónico de un huérfano:
    como la de sv3 al buscar en Sigrid (CIF sin espacios y en mayúsculas,
    obra normalizada; si no es válida, tal cual)."""
    obra_limpia = (obra or "").strip()
    return (
        (codigo or "").strip(),
        (cif or "").strip().upper().replace(" ", ""),
        normalizar_codigo_obra(obra_limpia) or obra_limpia,
    )


def _clave_canonica(c: Cabecera) -> tuple:
    # Mayor es mejor: con sigrid_ide, más reciente, mayor id.
    return (c.sigrid_ide is not None, c.fetched_at_utc or "", c.id)


def _clave_linea(linea: Linea) -> tuple:
    return (linea.fetched_at_utc or "", linea.id)


def planificar(
    cabeceras: list[Cabecera],
    lineas: list[Linea],
    *,
    vinculos_existentes: set[tuple[str, int]] | None = None,
    huerfanos: list[Huerfano] | None = None,
) -> Plan:
    """El plan de R25–R27 para estas cabeceras y líneas (ver el módulo).

    ``vinculos_existentes``: los que ya hay. Los que van a la canónica no
    cuentan como cambio; los que van a una copia se reapuntan (H1).
    ``huerfanos``: los documentos que se vinculan a su canónico (H4)."""
    plan = Plan()
    ya = vinculos_existentes or set()

    grupos: dict[tuple[str, str, str], list[Cabecera]] = {}
    for c in cabeceras:
        grupos.setdefault(_identidad(c), []).append(c)

    grupo_de_ide: dict[int, tuple[str, str, str]] = {}
    for identidad, grupo in grupos.items():
        ides = {c.sigrid_ide for c in grupo if c.sigrid_ide is not None}
        if len(ides) > 1:
            raise PlanInconsistente(
                f"El contrato {identidad[0]} (CIF {identidad[1]}, obra {identidad[2]}) "
                f"tiene varios sigrid_ide: {sorted(ides)}"
            )
        for ide in ides:
            if ide in grupo_de_ide:
                raise PlanInconsistente(
                    f"El sigrid_ide {ide} está en dos identidades: "
                    f"{grupo_de_ide[ide]} y {identidad}"
                )
            grupo_de_ide[ide] = identidad
        canonica = max(grupo, key=_clave_canonica)
        for c in grupo:
            plan.canonica_de[c.id] = canonica.id
            if c.document_id is not None and (c.document_id, canonica.id) not in ya:
                plan.vinculos.add((c.document_id, canonica.id))
            if c.id != canonica.id:
                plan.cabeceras_a_borrar.append(c.id)
            elif c.document_id is not None:
                plan.cabeceras_sin_documento.append(c.id)

    # (H1) Los vínculos de la fase 1 a una copia que se va a borrar.
    for documento, contrato_id in ya:
        canonica = plan.canonica_de.get(contrato_id)
        if canonica is not None and canonica != contrato_id and (documento, canonica) not in ya:
            plan.vinculos.add((documento, canonica))

    # (H4) Los huérfanos, al canónico de su identidad si hay uno solo.
    canonicas_de: dict[tuple[str, str, str], set[int]] = {}
    for c in cabeceras:
        if plan.canonica_de[c.id] == c.id:
            clave = _identidad_enlace(c.codigo_contrato, c.cif_proveedor, c.codigo_obra)
            canonicas_de.setdefault(clave, set()).add(c.id)
    for h in sorted(huerfanos or [], key=lambda h: h.document_id):
        candidatas = sorted(canonicas_de.get(
            _identidad_enlace(h.codigo_contrato, h.cif_proveedor, h.codigo_obra), set()))
        if len(candidatas) == 1:
            plan.huerfanos_enlazados[h.document_id] = candidatas[0]
            plan.vinculos.add((h.document_id, candidatas[0]))
        elif candidatas:
            plan.huerfanos_ambiguos[h.document_id] = candidatas
        else:
            plan.huerfanos_sin_canonico.append(h.document_id)

    por_ctrpro: dict[int, list[Linea]] = {}
    for linea in lineas:
        if linea.contrato_id not in plan.canonica_de:
            continue  # de una cabecera que no se migra
        if linea.sigrid_ide is None:
            destino = plan.canonica_de[linea.contrato_id]
            if destino != linea.contrato_id:
                plan.lineas_a_mover[linea.id] = destino
            continue
        por_ctrpro.setdefault(linea.sigrid_ide, []).append(linea)

    for ctrpro, versiones in por_ctrpro.items():
        canonicas = {plan.canonica_de[v.contrato_id] for v in versiones}
        if len(canonicas) > 1:
            raise PlanInconsistente(
                f"El ctrpro {ctrpro} está en varios contratos: {sorted(canonicas)}"
            )
        destino = canonicas.pop()
        conservada = max(versiones, key=_clave_linea)
        plan.linea_conservada[ctrpro] = conservada.id
        if conservada.contrato_id != destino:
            plan.lineas_a_mover[conservada.id] = destino
        for v in versiones:
            if v.id != conservada.id:
                plan.remapeo[v.id] = conservada.id
                plan.lineas_a_borrar.append(v.id)

    plan.cabeceras_a_borrar.sort()
    plan.cabeceras_sin_documento.sort()
    plan.lineas_a_borrar.sort()
    return plan
