# scripts/unificar_contratos_f141.py
"""F-141 · Unifica las copias de los contratos en el contrato único (fase 2).

Antes de F-141, sv3 guardaba una copia del contrato (cabecera y líneas) por
albarán. Este script deja UNO por contrato de Sigrid y UNA línea por ``ctrpro``,
vincula cada documento con copias a su contrato (``albaran_documento_contratos``)
y remapea las filas casadas (``albaran_line_valuations.matched_contrato_line_id``,
de sv6: excepción de una sola vez, anotada en ``sv6.md``) a la línea conservada
con el mismo ``ctrpro``. El plan es puro: ``domain/services/unificacion_contratos``.

Modos (design §6):

- ``--dry-run`` (por defecto): lo hace todo y termina en ``ROLLBACK``, con los
  recuentos de antes y los de después simulados (R23).
- ``--aplicar --confirmo unificar``: lo mismo y ``COMMIT`` si los controles
  de R29 cuadran. Una segunda pasada no cambia nada y lo dice (R30).
- ``--recuentos``: solo lee y escribe los recuentos y las tablas de respaldo.
- ``--restaurar --confirmo unificar``: repone las copias, las líneas, el
  ``document_id`` y el remapeo desde ``f141_respaldo_*`` y quita los índices
  únicos y los vínculos que creó la migración.
- ``--borrar-respaldo --confirmo unificar``: borra ``f141_respaldo_*`` (fase 3).

Todo en UNA transacción, con las tablas bloqueadas para escritura
(``lock_timeout`` 10 s: si sv3 o sv4 escriben, aborta y se reintenta). Si un
control falla, ``ROLLBACK`` y dice cuál (R24, R29). La salida son recuentos e
ids: nunca precios, importes, nombres ni el servidor.

Credenciales SOLO del entorno de la consola (el ``.env`` de los servicios apunta
a local): ``PG_HOST``, ``PG_PORT`` (5432), ``PG_DB`` (``albaranes``), ``PG_USER``,
``PG_PASSWORD`` y ``PG_SSLMODE`` (``require``). Para no lanzarlo contra otro
servidor por error, ``--host`` debe repetir el ``PG_HOST`` de la consola. Lo
lanza SIEMPRE el humano, desde la raíz del repositorio:

    python services\\albaranes-persistencia\\scripts\\unificar_contratos_f141.py --host <PG_HOST> --dry-run
"""
from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    # Lanzado como fichero: el paquete de sv3 (``domain``, ``infrastructure``).
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import bindparam, create_engine, inspect, text  # noqa: E402
from sqlalchemy.engine import URL, Connection, Engine  # noqa: E402
from sqlalchemy.schema import CreateIndex, CreateTable  # noqa: E402

from domain.services.unificacion_contratos import (  # noqa: E402
    Huerfano,
    Cabecera,
    Linea,
    Plan,
    PlanInconsistente,
    planificar,
)

CONFIRMACION = "unificar"
RESPALDO_CABECERAS = "f141_respaldo_cabeceras"
RESPALDO_LINEAS = "f141_respaldo_lineas"
RESPALDO_REMAPEO = "f141_respaldo_remapeo"
RESPALDO_VINCULOS = "f141_respaldo_vinculos"
RESPALDO_VINCULOS_NUEVOS = "f141_respaldo_vinculos_nuevos"
TABLAS_RESPALDO = (RESPALDO_CABECERAS, RESPALDO_LINEAS, RESPALDO_REMAPEO, RESPALDO_VINCULOS,
                   RESPALDO_VINCULOS_NUEVOS)

#: (R1, R2, design §2) Los índices únicos del contrato único. No van en el
#: arranque de la fase 1 (fallarían con copias): los crea la migración.
INDICES_UNICOS = (
    ("uq_contratos_sigrid_ide",
     "CREATE UNIQUE INDEX IF NOT EXISTS uq_contratos_sigrid_ide "
     "ON albaran_contratos_merge (sigrid_ide) WHERE sigrid_ide IS NOT NULL"),
    ("uq_contratos_identidad",
     "CREATE UNIQUE INDEX IF NOT EXISTS uq_contratos_identidad "
     "ON albaran_contratos_merge (codigo_contrato, COALESCE(cif_proveedor, ''), "
     "COALESCE(codigo_obra, ''))"),
    ("uq_contrato_lineas_sigrid_ide",
     "CREATE UNIQUE INDEX IF NOT EXISTS uq_contrato_lineas_sigrid_ide "
     "ON albaran_contrato_lines_merge (sigrid_ide) WHERE sigrid_ide IS NOT NULL"),
)

_TROZO = 500
Escribir = Callable[[str], None]


class ControlFallido(Exception):
    """(R29) Un recuento de control no cuadra: la transacción se deshace."""


# ------------------------------------------------------------------ #
# Lecturas
# ------------------------------------------------------------------ #
# (H4, review 1) Seleccionaron un contrato pero no tienen ninguno con ese
# código (ni copia propia ni vínculo): la ficha no les ofrece líneas (R16).
# Antes los cubría el «Fix jun 2026» de sv4 (por código), que F-141 quitó.
_DE_LOS_HUERFANOS = (
    "FROM albaran_documents_merge m "
    "WHERE m.selected_contrato_codigo IS NOT NULL AND NOT EXISTS ("
    "SELECT 1 FROM albaran_contratos_merge c "
    "WHERE c.codigo_contrato = m.selected_contrato_codigo AND ("
    "c.document_id = m.id OR EXISTS (SELECT 1 FROM albaran_documento_contratos v "
    "WHERE v.contrato_id = c.id AND v.document_id = m.id)))"
)


def _escalar(con: Connection, sql: str, **p: Any) -> int:
    return int(con.execute(text(sql), p).scalar() or 0)


def recuentos(con: Connection) -> dict[str, int]:
    """(R23) Lo que se compara antes y después: sin precios ni importes."""
    return {
        "contratos": _escalar(con, "SELECT COUNT(*) FROM albaran_contratos_merge"),
        "contratos con document_id (copias)": _escalar(
            con, "SELECT COUNT(*) FROM albaran_contratos_merge WHERE document_id IS NOT NULL"),
        "líneas": _escalar(con, "SELECT COUNT(*) FROM albaran_contrato_lines_merge"),
        "ctrpro repetidos": _escalar(
            con, "SELECT COUNT(*) FROM (SELECT sigrid_ide FROM albaran_contrato_lines_merge "
                 "WHERE sigrid_ide IS NOT NULL GROUP BY sigrid_ide HAVING COUNT(*) > 1) r"),
        "vínculos": _escalar(con, "SELECT COUNT(*) FROM albaran_documento_contratos"),
        "filas casadas": _escalar(
            con, "SELECT COUNT(*) FROM albaran_line_valuations "
                 "WHERE matched_contrato_line_id IS NOT NULL"),
        "documentos con contrato seleccionado sin su contrato": _escalar(
            con, f"SELECT COUNT(*) {_DE_LOS_HUERFANOS}"),
    }


def _huerfanos(con: Connection) -> list[Huerfano]:
    """(H4) Los documentos de ese recuento, con su CIF y su obra."""
    return [
        Huerfano(document_id=r["id"], codigo_contrato=r["selected_contrato_codigo"],
                 cif_proveedor=r["proveedor_cif"], codigo_obra=r["obra_codigo"])
        for r in con.execute(text(
            "SELECT m.id, m.selected_contrato_codigo, m.proveedor_cif, m.obra_codigo "
            f"{_DE_LOS_HUERFANOS} ORDER BY m.id")).mappings()
    ]


def _cabeceras(con: Connection) -> list[Cabecera]:
    return [
        Cabecera(id=int(r["id"]), codigo_contrato=r["codigo_contrato"],
                 cif_proveedor=r["cif_proveedor"], codigo_obra=r["codigo_obra"],
                 sigrid_ide=r["sigrid_ide"], fetched_at_utc=r["fetched_at_utc"],
                 document_id=r["document_id"])
        for r in con.execute(text(
            "SELECT id, codigo_contrato, cif_proveedor, codigo_obra, sigrid_ide, "
            "fetched_at_utc, document_id FROM albaran_contratos_merge ORDER BY id"
        )).mappings()
    ]


def _lineas(con: Connection) -> list[Linea]:
    return [
        Linea(id=int(r["id"]), contrato_id=int(r["contrato_id"]), sigrid_ide=r["sigrid_ide"],
              fetched_at_utc=r["fetched_at_utc"])
        for r in con.execute(text(
            "SELECT id, contrato_id, sigrid_ide, fetched_at_utc "
            "FROM albaran_contrato_lines_merge ORDER BY id"
        )).mappings()
    ]


def _vinculos(con: Connection) -> set[tuple[str, int]]:
    return {
        (r[0], int(r[1]))
        for r in con.execute(text(
            "SELECT document_id, contrato_id FROM albaran_documento_contratos"))
    }


def foto_filas(con: Connection) -> dict[int, tuple[int | None, int | None]]:
    """(R29) Cada fila casada → (línea, ``ctrpro`` de la línea)."""
    return {
        int(r[0]): (r[1], r[2])
        for r in con.execute(text(
            "SELECT lv.id, lv.matched_contrato_line_id, cl.sigrid_ide "
            "FROM albaran_line_valuations lv "
            "LEFT JOIN albaran_contrato_lines_merge cl ON cl.id = lv.matched_contrato_line_id "
            "WHERE lv.matched_contrato_line_id IS NOT NULL"))
    }


def _tablas_respaldo(con: Connection) -> list[str]:
    inspector = inspect(con)
    return [t for t in TABLAS_RESPALDO if inspector.has_table(t)]


# ------------------------------------------------------------------ #
# Escrituras
# ------------------------------------------------------------------ #
def _es_postgres(con: Connection) -> bool:
    return con.dialect.name == "postgresql"


def _limitar_espera(con: Connection) -> None:
    """Ningún cerrojo (tampoco el del DDL) espera más de 10 s."""
    if _es_postgres(con):
        con.execute(text("SET LOCAL lock_timeout = '10s'"))


def _bloquear(con: Connection) -> None:
    """(R24) sv3 y sv4 esperan; si no hay cerrojo en 10 s, aborta. Va tras el
    DDL (H2): ``SET LOCAL lock_timeout`` vale para el resto de la transacción."""
    if not _es_postgres(con):
        return
    _limitar_espera(con)
    con.execute(text(
        "LOCK TABLE albaran_contratos_merge, albaran_contrato_lines_merge, "
        "albaran_documento_contratos, albaran_line_valuations "
        "IN SHARE ROW EXCLUSIVE MODE"))


def _ddl(con: Connection) -> None:
    """Paso 1: la tabla de vínculos y la marca de baja, del esquema de sv3."""
    from infrastructure.database.orm_contrato_models import AlbaranDocumentoContratoOrm

    tabla = AlbaranDocumentoContratoOrm.__table__
    con.execute(CreateTable(tabla, if_not_exists=True))
    for indice in tabla.indexes:
        con.execute(CreateIndex(indice, if_not_exists=True))
    columnas = {c["name"] for c in inspect(con).get_columns("albaran_contrato_lines_merge")}
    if "baja_en_sigrid_utc" not in columnas:
        con.execute(text(
            "ALTER TABLE albaran_contrato_lines_merge ADD COLUMN baja_en_sigrid_utc VARCHAR(64)"))


def _trozos(ids: Iterable[int]) -> Iterable[list[int]]:
    lista = list(ids)
    for i in range(0, len(lista), _TROZO):
        yield lista[i:i + _TROZO]


def _en(con: Connection, sql: str, ids: Iterable[int], **p: Any) -> None:
    sentencia = text(sql).bindparams(bindparam("ids", expanding=True))
    for trozo in _trozos(ids):
        con.execute(sentencia, {"ids": trozo, **p})


def _respaldar(con: Connection, plan: Plan, filas_remapeadas: list[tuple[int, int]]) -> None:
    """Paso 3: lo que se va a tocar, para ``--restaurar``."""
    con.execute(text(f"CREATE TABLE {RESPALDO_CABECERAS} AS SELECT * FROM albaran_contratos_merge"))
    con.execute(text(f"CREATE TABLE {RESPALDO_LINEAS} AS SELECT * FROM albaran_contrato_lines_merge"))
    con.execute(text(
        f"CREATE TABLE {RESPALDO_REMAPEO} (valuation_line_id INTEGER PRIMARY KEY, "
        "matched_contrato_line_id INTEGER NOT NULL)"))
    # (H1) Todos los vínculos de antes (los de la fase 1 a una copia caen por
    # CASCADE al borrarla) y, aparte, los que crea la migración.
    con.execute(text(
        f"CREATE TABLE {RESPALDO_VINCULOS} AS SELECT * FROM albaran_documento_contratos"))
    con.execute(text(
        f"CREATE TABLE {RESPALDO_VINCULOS_NUEVOS} (document_id VARCHAR(64) NOT NULL, "
        "contrato_id INTEGER NOT NULL)"))
    if filas_remapeadas:
        con.execute(text(
            f"INSERT INTO {RESPALDO_REMAPEO} (valuation_line_id, matched_contrato_line_id) "
            "VALUES (:v, :l)"), [{"v": v, "l": linea} for v, linea in filas_remapeadas])
    if plan.vinculos:
        con.execute(text(
            f"INSERT INTO {RESPALDO_VINCULOS_NUEVOS} (document_id, contrato_id) VALUES (:d, :c)"),
            [{"d": d, "c": c} for d, c in sorted(plan.vinculos)])


def _aplicar_plan(con: Connection, plan: Plan, foto: dict[int, tuple]) -> list[tuple[int, int]]:
    """Paso 4. Devuelve las filas remapeadas (fila, línea vieja)."""
    ahora = datetime.now(timezone.utc).isoformat()
    if plan.vinculos:
        con.execute(text(
            "INSERT INTO albaran_documento_contratos (document_id, contrato_id, vinculado_at_utc) "
            "VALUES (:d, :c, :t) ON CONFLICT DO NOTHING"),
            [{"d": d, "c": c, "t": ahora} for d, c in sorted(plan.vinculos)])
    # (R27) Solo ``matched_contrato_line_id``, antes de borrar la línea vieja
    # (su FK es SET NULL: borrarla antes dejaría la fila sin línea).
    remapeadas = [(vid, linea) for vid, (linea, _) in sorted(foto.items())
                  if linea in plan.remapeo]
    if remapeadas:
        con.execute(text(
            "UPDATE albaran_line_valuations SET matched_contrato_line_id = :nueva WHERE id = :vid"),
            [{"nueva": plan.remapeo[linea], "vid": vid} for vid, linea in remapeadas])
    # Las versiones viejas, antes de mover las conservadas: el índice
    # (contrato_id, sigrid_ide) no admite dos del mismo ctrpro en el canónico.
    _en(con, "DELETE FROM albaran_contrato_lines_merge WHERE id IN :ids", plan.lineas_a_borrar)
    if plan.lineas_a_mover:
        con.execute(text(
            "UPDATE albaran_contrato_lines_merge SET contrato_id = :c WHERE id = :l"),
            [{"c": c, "l": linea} for linea, c in sorted(plan.lineas_a_mover.items())])
    # (R28) ``document_id`` obsoleto, y fuera las copias (ya sin líneas).
    con.execute(text(
        "UPDATE albaran_contratos_merge SET document_id = NULL WHERE document_id IS NOT NULL"))
    _en(con, "DELETE FROM albaran_contratos_merge WHERE id IN :ids", plan.cabeceras_a_borrar)
    return remapeadas


def _crear_indices(con: Connection) -> None:
    """Paso 5 (R1, R2)."""
    for _, sql in INDICES_UNICOS:
        con.execute(text(sql))


def controles(con: Connection, *, foto: dict[int, tuple], antes: dict[str, int],
              cabeceras: list[Cabecera], plan: Plan,
              vinculos_antes: set[tuple[str, int]] | None = None) -> None:
    """(R29) Si algo no cuadra, :class:`ControlFallido` con lo que falla."""
    despues = foto_filas(con)
    if recuentos(con)["filas casadas"] != antes["filas casadas"]:
        raise ControlFallido("(1) cambia el número de filas casadas")
    sin_linea = sorted(set(foto) - set(despues))
    if sin_linea:
        raise ControlFallido(f"(1) filas que se quedan sin línea: {sin_linea[:20]}")
    otro_ctrpro = sorted(v for v, (_, ide) in foto.items() if despues[v][1] != ide)
    if otro_ctrpro:
        raise ControlFallido(f"(2) filas con otro ctrpro: {otro_ctrpro[:20]}")
    vinculos = _vinculos(con)
    faltan = sorted({(c.document_id, plan.canonica_de[c.id]) for c in cabeceras
                     if c.document_id is not None} - vinculos)
    if faltan:
        raise ControlFallido(f"(3) documentos sin vínculo a su contrato: {faltan[:20]}")
    repetidos = _escalar(
        con, "SELECT COUNT(*) FROM (SELECT sigrid_ide FROM albaran_contratos_merge "
             "WHERE sigrid_ide IS NOT NULL GROUP BY sigrid_ide HAVING COUNT(*) > 1) r")
    if repetidos or recuentos(con)["ctrpro repetidos"]:
        raise ControlFallido("(4) quedan sigrid_ide repetidos")
    # (5, H1) Cada vínculo de antes sigue, a la canónica de su contrato, y no
    # hay más vínculos que los de antes (reapuntados) más los nuevos.
    esperados = {(d, plan.canonica_de.get(c, c)) for d, c in (vinculos_antes or set())}
    esperados |= plan.vinculos
    perdidos = sorted(esperados - vinculos)
    if perdidos or len(vinculos) != len(esperados):
        raise ControlFallido(
            f"(5) vínculos antes {len(esperados)} y después {len(vinculos)}; "
            f"perdidos: {perdidos[:20]}")
    # (6, H4) Los documentos que siguen sin su contrato son justo los huérfanos
    # que no se podían vincular (que los enlazados lo están, lo ve el 5).
    quedan = _escalar(con, f"SELECT COUNT(*) {_DE_LOS_HUERFANOS}")
    no_enlazables = len(plan.huerfanos_sin_canonico) + len(plan.huerfanos_ambiguos)
    if quedan != no_enlazables:
        raise ControlFallido(
            f"(6) documentos sin su contrato: {quedan}, esperados {no_enlazables}")


def _imprimir(escribir: Escribir, titulo: str, valores: dict[str, int]) -> None:
    escribir(titulo)
    for clave, valor in valores.items():
        escribir(f"  {clave}: {valor}")


def _informar_huerfanos(escribir: Escribir, plan: Plan, huerfanos: list[Huerfano]) -> None:
    """(H4) Los huérfanos que no se vinculan, uno por línea y sin importes."""
    codigo = {h.document_id: h.codigo_contrato for h in huerfanos}
    for doc in plan.huerfanos_sin_canonico:
        escribir(f"  huérfano sin canónico: {doc} ({codigo[doc]})")
    for doc, candidatas in sorted(plan.huerfanos_ambiguos.items()):
        escribir(f"  huérfano con varios canónicos: {doc} ({codigo[doc]}) → {candidatas}")


# ------------------------------------------------------------------ #
# Modos
# ------------------------------------------------------------------ #
def unificar(engine: Engine, *, aplicar: bool, escribir: Escribir = print) -> int:
    """``--dry-run`` (``aplicar=False``) o ``--aplicar``. 0 si va bien."""
    with engine.connect() as con:
        transaccion = con.begin()
        try:
            # (H2, review 1) El DDL primero: el cerrojo incluye la tabla de
            # vínculos, que en una BBDD anterior a la fase 1 aún no existe.
            _limitar_espera(con)
            _ddl(con)
            _bloquear(con)
            antes = recuentos(con)
            foto = foto_filas(con)
            cabeceras = _cabeceras(con)
            vinculos_antes = _vinculos(con)
            huerfanos = _huerfanos(con)
            plan = planificar(cabeceras, _lineas(con), vinculos_existentes=vinculos_antes,
                              huerfanos=huerfanos)
            _imprimir(escribir, "ANTES", antes)
            _informar_huerfanos(escribir, plan, huerfanos)
            if plan.vacio:
                _crear_indices(con)
                escribir("Nada que unificar: ya estaba hecho (R30).")
                if aplicar:
                    transaccion.commit()
                    escribir("COMMIT (solo los índices únicos, si faltaban)")
                else:
                    transaccion.rollback()
                    escribir("ROLLBACK (dry-run)")
                return 0
            if _tablas_respaldo(con):
                raise ControlFallido(
                    "ya hay tablas f141_respaldo_*: restaura o bórralas antes de repetir")
            remapeadas = [(vid, linea) for vid, (linea, _) in sorted(foto.items())
                          if linea in plan.remapeo]
            _respaldar(con, plan, remapeadas)
            _aplicar_plan(con, plan, foto)
            # (H5) Los controles antes que los índices: con un sigrid_ide
            # repetido, el control (4) lo dice con su nombre; el índice único
            # fallaría con un error de BBDD.
            controles(con, foto=foto, antes=antes, cabeceras=cabeceras, plan=plan,
                      vinculos_antes=vinculos_antes)
            _crear_indices(con)
            _imprimir(escribir, "DESPUÉS" + ("" if aplicar else " (simulado)"), {
                **recuentos(con),
                "copias borradas": len(plan.cabeceras_a_borrar),
                "líneas borradas": len(plan.lineas_a_borrar),
                "líneas movidas al contrato único": len(plan.lineas_a_mover),
                "vínculos nuevos": len(plan.vinculos),
                "filas remapeadas": len(remapeadas),
                "huérfanos enlazados": len(plan.huerfanos_enlazados),
                "huérfanos sin contrato canónico": len(plan.huerfanos_sin_canonico),
                "huérfanos con varios canónicos": len(plan.huerfanos_ambiguos),
            })
            escribir("Controles de R29: OK")
        except (PlanInconsistente, ControlFallido) as exc:
            transaccion.rollback()
            escribir(f"ABORTADO: {exc}")
            escribir("ROLLBACK")
            return 1
        except Exception:
            transaccion.rollback()
            escribir("ROLLBACK (error inesperado)")
            raise
        if aplicar:
            transaccion.commit()
            escribir("COMMIT")
        else:
            transaccion.rollback()
            escribir("ROLLBACK (dry-run)")
        return 0


def ver_recuentos(engine: Engine, *, escribir: Escribir = print) -> int:
    with engine.connect() as con:
        _imprimir(escribir, "RECUENTOS", recuentos(con))
        tablas = _tablas_respaldo(con)
        escribir("Respaldo: " + (", ".join(tablas) if tablas else "ninguna tabla f141_respaldo_*"))
        con.rollback()
    return 0


def _columnas_comunes(con: Connection, tabla: str, respaldo: str) -> str:
    inspector = inspect(con)
    actuales = [c["name"] for c in inspector.get_columns(tabla)]
    guardadas = {c["name"] for c in inspector.get_columns(respaldo)}
    return ", ".join(c for c in actuales if c in guardadas)


def restaurar(engine: Engine, *, escribir: Escribir = print) -> int:
    """Vuelve a las copias desde ``f141_respaldo_*`` (todo o nada)."""
    with engine.connect() as con:
        transaccion = con.begin()
        try:
            if len(_tablas_respaldo(con)) != len(TABLAS_RESPALDO):
                escribir("ABORTADO: faltan tablas f141_respaldo_*")
                transaccion.rollback()
                return 1
            _bloquear(con)
            for nombre, _ in INDICES_UNICOS:
                con.execute(text(f"DROP INDEX IF EXISTS {nombre}"))
            cols = _columnas_comunes(con, "albaran_contratos_merge", RESPALDO_CABECERAS)
            con.execute(text(
                f"INSERT INTO albaran_contratos_merge ({cols}) SELECT {cols} FROM "
                f"{RESPALDO_CABECERAS} r WHERE r.id NOT IN (SELECT id FROM albaran_contratos_merge)"))
            con.execute(text(
                "UPDATE albaran_contratos_merge SET document_id = (SELECT r.document_id FROM "
                f"{RESPALDO_CABECERAS} r WHERE r.id = albaran_contratos_merge.id) "
                f"WHERE id IN (SELECT id FROM {RESPALDO_CABECERAS})"))
            con.execute(text(
                "UPDATE albaran_contrato_lines_merge SET contrato_id = (SELECT r.contrato_id FROM "
                f"{RESPALDO_LINEAS} r WHERE r.id = albaran_contrato_lines_merge.id) "
                f"WHERE id IN (SELECT id FROM {RESPALDO_LINEAS})"))
            cols = _columnas_comunes(con, "albaran_contrato_lines_merge", RESPALDO_LINEAS)
            con.execute(text(
                f"INSERT INTO albaran_contrato_lines_merge ({cols}) SELECT {cols} FROM "
                f"{RESPALDO_LINEAS} r WHERE r.id NOT IN (SELECT id FROM albaran_contrato_lines_merge)"))
            con.execute(text(
                "UPDATE albaran_line_valuations SET matched_contrato_line_id = (SELECT "
                f"r.matched_contrato_line_id FROM {RESPALDO_REMAPEO} r "
                "WHERE r.valuation_line_id = albaran_line_valuations.id) "
                f"WHERE id IN (SELECT valuation_line_id FROM {RESPALDO_REMAPEO})"))
            # Fuera los vínculos que creó la migración (salvo que ya estuvieran
            # antes) y de vuelta los de antes que cayeron por CASCADE (H1).
            con.execute(text(
                "DELETE FROM albaran_documento_contratos WHERE EXISTS (SELECT 1 FROM "
                f"{RESPALDO_VINCULOS_NUEVOS} r "
                "WHERE r.document_id = albaran_documento_contratos.document_id "
                "AND r.contrato_id = albaran_documento_contratos.contrato_id) "
                f"AND NOT EXISTS (SELECT 1 FROM {RESPALDO_VINCULOS} r "
                "WHERE r.document_id = albaran_documento_contratos.document_id "
                "AND r.contrato_id = albaran_documento_contratos.contrato_id)"))
            con.execute(text(
                "INSERT INTO albaran_documento_contratos (document_id, contrato_id, "
                f"vinculado_at_utc) SELECT r.document_id, r.contrato_id, r.vinculado_at_utc "
                f"FROM {RESPALDO_VINCULOS} r WHERE NOT EXISTS (SELECT 1 FROM "
                "albaran_documento_contratos v WHERE v.document_id = r.document_id "
                "AND v.contrato_id = r.contrato_id)"))
            _imprimir(escribir, "RESTAURADO", recuentos(con))
        except Exception:
            transaccion.rollback()
            escribir("ROLLBACK")
            raise
        transaccion.commit()
        escribir("COMMIT (las tablas f141_respaldo_* se quedan)")
        return 0


def borrar_respaldo(engine: Engine, *, escribir: Escribir = print) -> int:
    with engine.begin() as con:
        for tabla in TABLAS_RESPALDO:
            con.execute(text(f"DROP TABLE IF EXISTS {tabla}"))
    escribir("Borradas las tablas f141_respaldo_*")
    return 0


# ------------------------------------------------------------------ #
# Consola
# ------------------------------------------------------------------ #
_OBLIGATORIAS = ("PG_HOST", "PG_USER", "PG_PASSWORD")


def _motor_desde_entorno() -> Engine:
    url = URL.create(
        "postgresql+psycopg",
        username=os.environ["PG_USER"], password=os.environ["PG_PASSWORD"],
        host=os.environ["PG_HOST"], port=int(os.environ.get("PG_PORT") or 5432),
        database=os.environ.get("PG_DB") or "albaranes",
        query={"sslmode": os.environ.get("PG_SSLMODE") or "require"},
    )
    return create_engine(url)


def main(argv: list[str] | None = None, *,
         motor: Callable[[], Engine] | None = None, escribir: Escribir = print) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--dry-run", action="store_true", help="por defecto: acaba en ROLLBACK")
    modo.add_argument("--aplicar", action="store_true")
    modo.add_argument("--recuentos", action="store_true")
    modo.add_argument("--restaurar", action="store_true")
    modo.add_argument("--borrar-respaldo", action="store_true")
    parser.add_argument("--confirmo", default="", help=f"«{CONFIRMACION}» para escribir")
    parser.add_argument("--host", default="", help="repite el PG_HOST de la consola")
    args = parser.parse_args(argv)

    escribe = args.aplicar or args.restaurar or args.borrar_respaldo
    if escribe and args.confirmo != CONFIRMACION:
        escribir(f"Para escribir hace falta --confirmo {CONFIRMACION}")
        return 2
    if motor is None:
        faltan = [n for n in _OBLIGATORIAS if not os.environ.get(n, "").strip()]
        if faltan:
            escribir(f"Faltan variables de entorno: {', '.join(faltan)}")
            return 2
        if args.host.strip() != os.environ["PG_HOST"].strip():
            escribir("--host no coincide con el PG_HOST de la consola: no se conecta")
            return 2
        motor = _motor_desde_entorno
    engine = motor()
    try:
        if args.recuentos:
            return ver_recuentos(engine, escribir=escribir)
        if args.restaurar:
            return restaurar(engine, escribir=escribir)
        if args.borrar_respaldo:
            return borrar_respaldo(engine, escribir=escribir)
        return unificar(engine, aplicar=args.aplicar, escribir=escribir)
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
