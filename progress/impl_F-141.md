# F-141 · Informe del implementer (fase 1 + script de la fase 2)

Rama `feature/F-141-traer-lineas-contrato` (worktree `albaranes-F-141`), desde `61743af9`. Rigor `critico`.
Hecho: T1–T15 y T25. **Sin hacer a propósito**: T16 (campaña de mutación: va en la pasada de campaña tras el
APPROVED), T17–T21, T23, T24 (MANUAL) y la fase 3 (T22, T26–T27), que depende de la migración en producción.

## Qué cambió

- **comun 0.15.0** (`ruesma_comun/contratos/del_documento.py`): `SQL_IDS_CONTRATOS_DEL_DOCUMENTO` (vínculos ∪
  copias), `ids_contratos_del_documento` y `contrato_del_documento` (el de mayor id con ese código). R10, R11.
- **sv3**: ORM `AlbaranDocumentoContratoOrm`, columna `baja_en_sigrid_utc`, `SCHEMA_VERSION` 3 y espejo en
  `_ensure_compatible_schema` (sin índices únicos globales en el arranque). `upsert_contratos(document_id,
  contratos, desde_cache)`: cerrojo `pg_advisory_xact_lock` por contrato (solo PG), resolución por `sigrid_ide`
  o identidad, UPDATE en su sitio con COALESCE (nunca toca `document_id`), INSERT con `document_id` NULL,
  vínculo `ON CONFLICT DO NOTHING`, líneas por `(contrato_id, sigrid_ide)` y marca/desmarca de baja solo con
  respuesta completa. SQL portable (sin `pg_insert`). `ContratoEnrichmentService`: PDF reutilizado con
  `dataclasses.replace` (R4), caché con `desde_cache=True` (R7). Lecturas (`get_existing_pdf_paths`,
  `has_selected_contrato_with_lines` sin bajas, `contrato_exists_for_document`, rutas PDF/MD por id,
  `get_pertenencia_seleccion`) por comun. Borrado/reingreso: `_desvincular_contratos` (R8).
  Puerto con la firma nueva; `replace_contratos` queda como alias obsoleto.
- **sv3 migración**: `domain/services/unificacion_contratos.py` (`planificar`, `Plan`, `PlanInconsistente`) y
  `scripts/unificar_contratos_f141.py` (modos `--dry-run` por defecto, `--aplicar --confirmo unificar`,
  `--recuentos`, `--restaurar --confirmo unificar`, `--borrar-respaldo --confirmo unificar`; pasos 0–6 de §6;
  respaldo en `f141_respaldo_cabeceras/_lineas/_remapeo/_vinculos`; controles de R29; R30). **No se ha
  ejecutado contra ninguna BBDD real.**
- **sv5**: `load_context` toma `contrato_del_documento` y, en el override sin contrato del documento, el de
  mayor id del código con CIF y obra del documento (`contrato_es_del_albaran`); líneas sin bajas. R21, R22.
- **sv4**: `get_document_detail` con los contratos del documento por comun (fuera el «Fix jun 2026» y la
  fusión «Dedup de opciones»), `_lineas_del_contrato_in_session` (SQL de §9, orden D3), `get_contrato_pdf_url`
  y `_es_del_albaran_in_session` por comun. `domain/services/lineas_contrato.py` (`LineasContratoNoResueltas`,
  `Pedida`, `lineas_rechazadas`, `etiqueta_linea_contrato`). R19 todo o nada en
  `add_valuation_lines_from_contrato`, R20 en `set_line_conciliacion` y `add_conciliacion_for_merge_line`
  (devuelven `False`); `app.py` traduce la excepción a 400 «Las líneas {ids} no son del contrato de este
  albarán. Recarga la ficha y vuelve a elegirlas.». `hard_delete_document` solo desvincula (R8);
  `replace_contratos_and_select` (fallback local) en el modelo único; DDL defensivo (tabla de vínculos y
  columna); ORM: `document_id` nullable, sin la relación `contratos`, `baja_en_sigrid_utc` y la tabla de
  vínculos. `ContratoLinePayload` con `descripcion_partida`, `uds`, `pendiente_servir`, `linea`, `sigrid_ide`;
  `DocumentDetailPayload.etiqueta_linea`; `ConciliacionDisplay.precio_contrato_al_valorar`,
  `contrato_cambiado` y `aviso_contrato_cambiado` (R32). Plantilla: etiqueta en `<option>` y en el JSON,
  `nombrePartida`, aviso R32. `app.js`: `textoBusquedaLinea` (R15) y el texto de R16.
- **Docs** (T15): `ARCHITECTURE.md` (regla 4 ampliada y regla 30 nueva), `sv3.md`, `sv4.md`, `sv5.md`, `sv6.md`
  (la escritura única de la migración en `albaran_line_valuations`).
- **azure-apps** (T25): `albaranes.md` §2 y §3; commit `4080d73` en `main` de azure-apps (tras `git pull
  --rebase` sin conflicto), solo ese fichero, **sin push**.

Commits: `013da811` (estado), `3008e261` T1, `92c5d32a` T2, `4d6ad433` T3, `13d78e23` T4, `ad7f6592` T5,
`becf30fa` T6, `e442c5ca` T7, `491c2ece` T8, `0f962f28` T13, `c95e005b` T9–T12, `8fa85193` T14, `d6961567` T15,
`57b2857d` T25. 46 ficheros, +3.747 / −681.

## Decisiones y desviaciones (justificadas)

1. **F-136 → `blocked` SOLO en esta rama** (init.sh admite una sola activa). El líder lo deshace al integrar.
2. `test_f117…version_0140` pasa a `>= (0,14,0)` (como F-117 hizo con F-111): comun sube a 0.15.0.
3. Dobles de sv3 que implementaban `replace_contratos` pasan a `upsert_contratos` (f052, f062 —que reusan
   f063 y f073—, f115), con cita a F-141 R3; la fixture SQLite de `test_f115_seleccion_ajena` gana la tabla
   de vínculos (R10).
4. Tests que fijaban lo que F-141 sustituye: `test_f065_r23_una_linea_de_otro_contrato_se_ignora` →
   `…_se_rechaza` (R19); `test_f115_r12_contrato_compartido_del_mismo_proveedor_se_sigue_viendo` ahora vincula
   el documento (R10/R12: el compartido es del documento por vínculo, no por código);
   `test_f098_traer_lineas_contrato_busca_por_el_completo` extrae también `_normLine` y `textoBusquedaLinea`;
   `test_f043_contexto_clasificacion` (sv5) gana `document_id`, la tabla de vínculos y la columna de baja.
5. `f065_bbdd.construir(entre_hilos=True)` (StaticPool), opcional, para que la API de TestClient vea la misma
   BBDD en memoria (tests R18/R19 de API).
6. sv4 ORM toma parte de T11 en T9 (tabla de vínculos y `document_id` nullable): sin ella las lecturas por comun
   rompían toda la suite de sv4. T9–T12 van en **un solo commit** (los cuatro tocan `review_repository.py` y la
   suite de sv4 se validó junta); T13 se commiteó antes que T9–T12. El resto, un commit por tarea.
7. `replace_contratos_and_select` local (sv4, solo sin colas): si el contrato ya existe, **solo vincula** (como
   el acierto de caché de sv3, R7); refrescar líneas es de sv3. Así no borra líneas que las filas apuntan.
8. `_table_exists` de `hard_delete_document` pasa de `to_regclass` (solo PG) a `inspect().has_table` (portable).
9. Script: `bloq.ps1` no está en el repo, así que el «host esperado» es `--host` obligatorio que debe repetir
   el `PG_HOST` de la consola (no se versiona ningún servidor). `sslmode` por defecto `require`.
10. Planificador: agrupa por (código, CIF en mayúsculas sin espacios, obra sin espacios); también es
    inconsistente un `sigrid_ide` en dos identidades (rompería `uq_contratos_sigrid_ide`). Una línea sin
    `ctrpro` (hoy 0) se mueve al canónico sin fusionar.
11. Matiz transitorio (antes de migrar): el resolvedor de sv3 puede actualizar una copia distinta de la de
    mayor id que lee comun; lo resuelve la migración.
12. R32: `contrato_cambiado` usa la tolerancia de `_price_agreement` (±1 %, mín. 0,01).

## Fase RED (trazas reales, `python -m pytest -q --tb=line …`, PYTHONPATH a comun)

**T1 comun** (`tests/test_f141_del_documento.py`): 7 failed —
`ImportError: cannot import name 'contrato_del_documento' from 'ruesma_comun.contratos'` ·
`AttributeError: module 'ruesma_comun.contratos' has no attribute 'ids_contratos_del_documento'` ·
`AssertionError: assert '0.14.0' == '0.15.0'`.

**T2 sv3** (`tests/test_f141_ddl.py`): 3 failed —
`sqlalchemy.exc.NoSuchTableError: albaran_documento_contratos` · `assert 2 == 3` (SCHEMA_VERSION) · el espejo
`ADD COLUMN IF NOT EXISTS baja_en_sigrid_utc` no estaba en `_ensure_compatible_schema`.

**T3 sv3** (`tests/test_f141_modelo.py`, 21 failed / 2 passed; las de las RED de la spec):
```
test_f141_modelo.py:96: assert 0 == 1                       # R3: sin vínculo
test_f141_modelo.py:192: AssertionError: assert None == 8440 # R4: PDF reutilizado pierde sigrid_ide
test_f141_modelo.py:254: KeyError: 91                         # R6: sin baja_en_sigrid_utc
test_f141_modelo.py:303: TypeError: SqlAlchemyAlbaranRepository.upsert_contratos() got an unexpected keyword argument 'desde_cache'  # R7
test_f141_modelo.py:345: assert (0 == 1)                      # R8: borrar se lleva el contrato
```
(En dev también fallan R1, R2, R5, R9: el `pg_insert` de dev no corre en SQLite y los helpers de R9 no existían.)

**T6 sv5** (`tests/test_f141_contexto.py`, 5 failed):
```
test_f141_contexto.py:109: AssertionError: assert 'OTRO PROVEEDOR' == 'EL DEL ALBARAN'      # R21
test_f141_contexto.py:119: AssertionError: assert 'COPIA DE OTRO' == 'COPIA DEL ALBARAN'    # R21 copias
test_f141_contexto.py:129: AssertionError: assert 'OTRO PROVEEDOR' == 'MISMA OBRA SIN CERO' # R21 override
test_f141_contexto.py:136: Failed: DID NOT RAISE KeyError                                   # R21
test_f141_contexto.py:147: assert [11, 12, 13] == [11, 13]                                  # R22 bajas
```

**T7 sv4** (`tests/test_f141_lineas_contrato.py`, 20 failed / 4 passed — los 4 verdes son caracterización:
R17, R20 con id inexistente, R20 reapuntar válido, R31):
```
:49: assert [501, 502, 503, 504, 511] == [502, 503, 501, 505]       # R12/R13: fusión, baja y otro contrato
:77: assert [501, 502, 503, 504, 511] == []                         # R16: sin contrato del documento
:91: assert 0 == 2                                                  # R18: el caso 12781 (repositorio)
:101: AssertionError: {"detail":"Ninguna de las líneas seleccionadas pertenece a un contrato de este albarán."}  # R18 API: el 400 de producción
:114: ModuleNotFoundError: No module named 'domain.services.lineas_contrato'   # R19
:141: AssertionError: {"ok":true,"document_id":"f065-doc-…359","created":1}     # R19 API: la ajena se ignoraba con 200
:155: assert (True is False)   # R20 «Origen ✎» con 511/504
:172: assert (True is False)   # R20 «+» con 511/504
AttributeError: 'ConciliacionDisplay' object has no attribute 'precio_contrato_al_valorar'  # R32
sqlite3.OperationalError: no such function: to_regclass             # R8 en sv4
```

**T12 JS** (`tests/test_f141_js.py`, 3 failed): `ValueError: substring not found` (no existía
`textoBusquedaLinea`) · el panel no filtraba con `textoBusquedaLinea(cl)` · no estaba el texto de R16.

**T13 sv3** (`tests/test_f141_unificacion.py -k planificar`): 10 failed —
`ModuleNotFoundError: No module named 'domain.services'`.

**T14** (script): los tests se escribieron con el script; no hay traza RED propia (el plan, su núcleo, la
tiene en T13). Tres expectativas mías erróneas se corrigieron tras la primera pasada (2 filas remapeadas, no
4; 2 `ctrpro` repetidos, no 3; el índice de expresión no lo lista el inspector de SQLite).

## Verificación (resultado real)

Primera entrega (2026-12-15): `init.sh` exit 0 (sv3 1665, sv4 2600, sv5 154 passed; sv6 R34 53 passed). Las cifras
vigentes, tras la corrección y la campaña, en «Evidencias».

## Verificaciones MANUAL pendientes (comandos exactos; nada ejecutado)

Las órdenes exactas de T17–T21 y T24, con `--host <PG_HOST>`, están en `progress/current.md` (H6 de la review 1).
T20 se lanza de noche (P4), tras un día de fase 1 sin incidencias. Fase 3 (T22, T26–T27) y T23: fuera de esta
entrega. **Push** (lo hace el humano): esta rama; y en `azure-apps`, `git pull` y luego `git push` (`4080d73`).

## Corrección tras review 1 (2026-12-16)

Un commit por hallazgo, con el RED antes del GREEN (`python -m pytest -q --tb=line tests/test_f141_unificacion.py -k hN`
en sv3, con PYTHONPATH a comun). Trazas completas en el scratchpad, `red/H1.txt`, `red/H2.txt`, `red/H4.txt`, `red/H5.txt`.

- **H3** (`162448a5`): `tests/f141_bbdd.py:motor()` activa `PRAGMA foreign_keys=ON` en cada conexión, y
  `albaran_line_valuations.matched_contrato_line_id` lleva su FK `ON DELETE SET NULL`. Los 57 `test_f141_*` de
  sv3 siguen en verde con las cascadas activas.
- **H1** (`64f164ff`): `planificar` reapunta a la canónica todo vínculo existente a una copia que se borra; el
  respaldo guarda `albaran_documento_contratos` ENTERA (`f141_respaldo_vinculos`) y, aparte, los vínculos nuevos
  (`f141_respaldo_vinculos_nuevos`); `--restaurar` borra los nuevos que no estaban y repone los que cayeron por
  CASCADE. Control (5) de R29: los vínculos de después son exactamente los de antes reapuntados más los nuevos.
  RED (4 de 5 fallaban; el 5.º, «vínculo a la canónica no es cambio», ya pasaba):
  ```
  E   AssertionError: assert {('dA', 2), ('dB', 2)} == {('dA', 2), (...2), ('dX', 2)}
  E   AssertionError: assert {'document_id': 'doc-fase-1', 'contrato_id': 3} in [{'document_id': 'doc-12781', … 'doc-otro-aprobado', 'contrato_id': 3}]
  E   AssertionError: assert {'contratos':...vinculos': []} == {'contratos':...rato_id': 4}]}   (restaurar)
  E   assert (0 == 1)                                                                          (control 5)
  4 failed, 1 passed, 26 deselected
  ```
  La prueba del reviewer (`scratchpad/f141/vinculo_perdido.py`) acaba ahora con `dA → 2`, `dB → 2` y `dX → 2`.
- **H2** (`2f5f26f5`, `f1de86a5`): `_ddl` antes de `_bloquear`; el `lock_timeout` de 10 s se fija antes del DDL.
  RED: `AssertionError: assert ['_bloquear', '_ddl'] == ['_ddl', '_bloquear']` (1 failed, 1 passed: sin la
  tabla, SQLite no pasa por el `LOCK`, así que el segundo test solo cubre que se crea y unifica).
- **H5** (`55b813a6`): un test parametrizado estropea tras `_aplicar_plan` lo que mira cada control (2), (3) y
  (4), y exige `ABORTADO: (n)`, `ROLLBACK` y la BBDD intacta. RED: el (4) salía como `IntegrityError: UNIQUE
  constraint failed: albaran_contrato_lines_merge.sigrid_ide`, porque el índice único se creaba antes de los
  controles. Ahora los controles van antes de `_crear_indices`, y el (4) aborta con su nombre (de 1 failed, 2 passed a 3 passed).
- **H4, primera parte** (`cba1eb03` y `0f9086de`, que corrige un paréntesis de más del primero, entrado con sus
  tests en rojo): los recuentos (`--dry-run`, ANTES y DESPUÉS, y `--recuentos`) incluyen «documentos con contrato
  seleccionado sin su contrato»: con `selected_contrato_codigo` y sin contrato de ese código, ni copia propia ni
  vínculo. RED: los dos tests fallaban porque la línea no existía. En sv4, `test_f115_r12_contrato_compartido_sin_vinculo_ni_copia_ya_no_se_ve`
  cubre el caso de forma explícita: la ficha no lista el contrato ni ofrece líneas (R16).
- **H4, segunda parte** (`98acd07a`; «H4: enlazar huérfanos (humano 2026-12-16)»): `planificar(…, huerfanos=)`
  vincula cada huérfano al canónico de su código + CIF + obra (normalizados como sv3); sin canónico o con varios,
  no: se cuenta y se lista `doc (código)` sin importes. Van en `plan.vinculos` (respaldo y `--restaurar`). Control
  (6) de R29: tras aplicar, solo quedan sin su contrato los no vinculables. RED (`-k h4`): `8 failed, 2 passed`
  (`ImportError: cannot import name 'Huerfano'`, el vínculo que faltaba, el recuento DESPUÉS en 1); GREEN 46 passed.
  sv4: `test_f141_h4_el_huerfano_enlazado_por_la_migracion_ve_su_contrato` (sin RED: la lectura por vínculo ya
  existía). Spec: R25, R29 y `design.md` §6 enmendados.
- **H6** (`3e58445e`): `--host <PG_HOST>` en las órdenes de T20 y T24 de `tasks.md`; `current.md` sin el párrafo
  de `spec_ready` y con las verificaciones MANUAL.
- **H8**: sin cambiar. Alinear el fallback local de sv4 con el orden de sv3 no es una línea (son dos consultas y
  `MAX(id)` pasa a `ORDER BY … LIMIT 1`), y H1 ya reapunta en la migración cualquier vínculo a una copia no
  canónica. **H7, H9 y H10**: notas, sin cambios.

## Pasada de campaña (2026-12-16/17, tras el APPROVED de la pasada 2)

- **T16** (`ac655327`): `python -m harness.mutacion --feature F-141` sobre `1e84894`, 4 workers: 123 de 204 candidatos
  (nivel `critico`), **85 muertos, 38 supervivientes, 0 timeouts**, 5791,7 s. Cada superviviente se reprodujo a mano
  antes de tocar nada (mutante aplicado, suite ENTERA del servicio sin el test nuevo en verde, restaurado). **37
  muertos con tests nuevos** (sv3 `test_f141_mutacion.py` 23, sv4 `test_f141_mutacion.py` 9, uno en sv5 y uno en
  comun), cada uno con código 1 con su mutante; **sin tocar código de producción** (RM6). **1 equivalente** (el 28,
  `sys.path.insert(0 → 1)`), con demostración ejecutable: necesita la **aceptación escrita del humano**. Fila en el
  inventario de F-039 (`cb5456bc`; la exige `test_f039_r2`, rojo en la 1.ª init; va tras F-110, lejos de F-142).
- **O1** (`1e848949`): el motor SQLite de los tests de sv3 lleva DDL transaccional (receta de SQLAlchemy para
  pysqlite), como PostgreSQL: `test_f141_o1_dry_run_no_deja_respaldo` (RED: `--recuentos` listaba las
  `f141_respaldo_*` tras el dry-run; GREEN). El script no cambia. **O2**: pasos 1–6 en `design.md` §6.

## Evidencias

Pasada de campaña: `PYTHONPATH=…\albaranes-comun bash harness/init.sh` tras T16 (2026-12-17): **exit 1 solo
por la raíz**, que paró con `-x` en el test de tiempo `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (máquina
cargada). Aparte: `tests/test_f059_ejecucion.py` **98 passed**; la raíz sin él, **3750 passed, 46 skipped, 1 deselected**.

| Evidencia | Valor medido |
|---|---|
| Tests ejecutados | raíz 3750 passed + 46 skipped (35 min 29 s, aparte) y f059 98 passed; sv1 514, sv2 586, sv3 1709, sv4 2611, sv5 155, sv6 706, sv9 1219 y comun 1497 passed (5 skipped): medidos en la pasada anterior del mismo día, en verde por caché en la última. 0 fallos de F-141 |
| Cobertura de líneas cambiadas | `[OK] PUERTA COBERTURA: 96.3% de 676 líneas cambiadas cubiertas (651/676, umbral 90% (del nivel critico)…)` |
| Tamaño | `[OK] PUERTA TAMAÑO: … (requirements 149/150, design 250/250, impl 218/220, review 109/140)` |
| Carril / rutas sensibles | `PUERTA CARRIL: N/A (nivel critico)` · `PUERTA RUTAS SENSIBLES [evals]: N/A` |
| Capa e2e | `[OK] CAPA E2E: N/A (ningún servicio declara el bloque e2e)` |
| Mutantes | 299 generados, 123 evaluados (muestreo `critico`), 85 muertos, **38 supervivientes: 37 muertos con tests nuevos y 1 equivalente** (aceptación del humano pendiente); 0 timeouts; 4 workers; 5791,7 s. `progress/mutacion_F-141.md` |

Avisos de init (no bloquean, ajenos a F-141): features `blocked` (F-136 en esta rama), deuda de ruff (los ficheros
de F-141 suman ~33 avisos de estilo), `infra` sin tests y marcas `[ADAPTAR]` de F-034/F-035.

## Aceptación del humano: mutante equivalente nº 28 (nivel `critico`)

2026-12-17. Pregunta del líder en el chat: «¿Integro en dev F-143, F-137 y F-141, en ese orden, y aceptas por escrito el mutante equivalente nº 28 de F-141?» (el 28: `sys.path.insert(0 → 1)` en el arranque de `unificar_contratos_f141.py`; `sys.path[0]` es `scripts/`, sin nada que tape a sv3; demostración en `progress/mutacion_F-141.md`). Respuesta del humano: «Ok». Queda aceptado.
