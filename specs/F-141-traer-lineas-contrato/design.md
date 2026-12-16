# F-141 · Un contrato único por contrato de Sigrid, y «Traer líneas contrato» con sus líneas — diseño

**Rigor: `critico`.** Disparadores de `CHECKPOINTS.md`: **1** (dinero): `add_valuation_lines_from_contrato`,
`set_line_conciliacion` y `add_conciliacion_for_merge_line` (sv4) crean filas con importe que sv9 registra en Sigrid, y
la migración reapunta 678 filas casadas (631 aprobadas); **2** (escritura en producción): el script de §6 escribe en la
BBDD `albaranes` (`psql-albaranes-rs9k2`, servidor compartido).

**Servicios:** sv3 (esquema, escritura, migración), sv4 (ficha), sv5 (contexto de la IA) y comun 0.15.0 (lectura). sv6
y sv9 sin cambios de código. Dos tandas de despliegue y una migración manual entre ellas (§7).

## 1. Datos (producción, 2026-12-15, solo lectura; recuentos, sin precios)

| Medida | Resultado |
|---|---|
| Cabeceras / con `sigrid_ide` / sin él | 1.005 / 256 / 749 (749 = copias del fallo del PDF reutilizado; 161 en diciembre) |
| `sigrid_ide` de cabecera distintos / códigos distintos | 85 / 109; ningún código con dos `sigrid_ide`, ni dos (CIF, obra) |
| Cabeceras sin `sigrid_ide`: con hermana con él / sin ella | 451 / 298 (24 contratos de los que nunca se guardó el `sigrid_ide`) |
| Líneas / con `sigrid_ide` / `sigrid_ide` distintos | 31.046 / 31.046 / 2.897: **toda línea tiene su `ctrpro`** |
| `ctrpro` con versiones distintas entre copias | 2.016 repetidos: 0 difieren en precio, descripción, unidad o Uds.; 4 en partida |
| Filas casadas / en aprobados / con alta / con `precio_unitario_contrato_db` | 678 / 631 / 621 / 678 (todas con línea con `ctrpro`) |
| Documentos con copias / pares (documento, código) | 827 / 881 (los vínculos que creará la migración) |
| FK hacia las dos tablas; tamaño | líneas → cabecera (CASCADE), `matched_contrato_line_id` (SET NULL); 11 MB en total |
| Sigrid (datamart `compras.contratos`) | 19.385 contratos y 435 códigos repetidos, todos de antes de 2025 y con otro CIF u obra |

Conclusiones: el código no basta como clave (D8); las líneas se unifican sin pérdida por `ctrpro`; las copias no
difieren en nada que cuente para el dinero.

## 2. Modelo (sv3, dueño; D7 = a: se conservan las dos tablas, sin renombrar)

- `albaran_contratos_merge`: **una fila por contrato**. `document_id` queda obsoleto: NULL tras migrar; la FK `SET
  NULL` se queda. Índices únicos que crea la migración: `uq_contratos_sigrid_ide` (`sigrid_ide`, parcial `IS NOT NULL`)
  y `uq_contratos_identidad` (`codigo_contrato, COALESCE(cif_proveedor,''), COALESCE(codigo_obra,'')`).
- `albaran_contrato_lines_merge`: **una fila por `ctrpro`**. Columna nueva `baja_en_sigrid_utc VARCHAR(64)` (D9). Índice
  único de la migración: `uq_contrato_lineas_sigrid_ide` (`sigrid_ide`, parcial). `uq_…_ctr_sigrid` sigue.
- **Nueva** `albaran_documento_contratos`: `document_id VARCHAR(64)` FK `albaran_documents_merge` `ON DELETE CASCADE`,
  `contrato_id INTEGER` FK `albaran_contratos_merge` `ON DELETE CASCADE`, `vinculado_at_utc VARCHAR(64) NOT NULL`, PK
  (`document_id`, `contrato_id`), índice por `contrato_id`.
- DDL idempotente: ORM `AlbaranDocumentoContratoOrm` en `orm_contrato_models.py`, `schema_contribution.py`
  (`SCHEMA_VERSION` 3) y el espejo de `_ensure_compatible_schema`. sv4 añade la tabla y la columna a su DDL defensivo
  (regla 4 de ARCHITECTURE, ampliada). Los índices únicos globales **no** van en el arranque de la fase 1: fallarían
  con copias. Los crea la migración, y en la fase 3 sv3 los declara con `IF NOT EXISTS` para las BBDD nuevas.

## 3. Escritura y refresco (sv3)

`SqlAlchemyAlbaranRepository.upsert_contratos(*, document_id, contratos, desde_cache=False)`. Para cada contrato:
1. Cerrojo `pg_advisory_xact_lock(hashtext(clave))`, `clave` = `ctr:{sigrid_ide}` o la identidad; solo en PG (R9).
2. `_resolver_contrato_unico`: `SELECT id … WHERE sigrid_ide = :ide`; si no hay, por identidad; `ORDER BY (sigrid_ide IS
   NULL), fetched_at_utc DESC, id DESC LIMIT 1`. Así funciona antes de migrar (elige una copia) y después.
3. Si existe y `desde_cache`: solo el vínculo (R7). Si existe: `UPDATE` de los campos, `sigrid_ide =
   COALESCE(:ide, sigrid_ide)` y rutas de PDF con `COALESCE` como hoy, sin tocar `document_id`. Si no existe: `INSERT`
   con `document_id` NULL.
4. Vínculo: `INSERT … ON CONFLICT DO NOTHING`.
5. Líneas: por `(contrato_id, sigrid_ide)`, `UPDATE` (y `baja_en_sigrid_utc = NULL`) o `INSERT`. Una línea sin
   `sigrid_ide` se salta con WARNING (hoy, 0).
6. Sin `desde_cache` (respuesta completa; la truncada no llega aquí): `baja_en_sigrid_utc = :now` en las líneas del
   contrato con `sigrid_ide NOT IN (:ides)` que no la tengan (R6).
Savepoints por cabecera y por línea como hoy; `_upsert_contrato_cabecera`/`_linea` pasan a SQL portable (sin `pg_insert`).

`ContratoEnrichmentService`: la rama del PDF reutilizado (~l. 338) usa `dataclasses.replace` (R4) y `_try_cache_hit`, `desde_cache=True`. `update_contrato_pdf_paths` y `update_contrato_md_paths` hacen `UPDATE … WHERE id = :cid`,
con `cid` = el contrato del documento con ese código. `get_existing_pdf_paths`, `has_selected_contrato_with_lines`,
`contrato_exists_for_document` y `get_pertenencia_seleccion` leen con comun (§4). `_delete_existing_records`: el
vínculo cae por CASCADE y una copia solo se borra si nadie más la vincula (R8). El puerto
`contrato_merge_repository_port.py` refleja la firma nueva.

## 4. Lectura compartida y consumidores

`services/albaranes-comun/ruesma_comun/contratos/del_documento.py` (nuevo; R10, R11):

```python
SQL_IDS_CONTRATOS_DEL_DOCUMENTO: str   # vínculos ∪ copias con document_id (fase 3: solo vínculos)
def ids_contratos_del_documento(conexion, document_id: str) -> list[int]
def contrato_del_documento(conexion, document_id: str, codigo: str | None) -> int | None  # mayor id con ese código
```

`conexion`: `Session`/`Connection` de SQLAlchemy (comun ya depende de ella). Inventario (`grep` de las dos tablas fuera de `.venv`, 2026-12-15) y qué cambia:

| Consumidor | Usos | Cambio |
|---|---|---|
| sv3 `sqlalchemy_albaran_repository.py` | upsert, PDF/MD, selección, pertenencia, borrado, DDL | §2 y §3 |
| sv3 `contrato_enrichment_service.py`, puerto, ORM, `schema_contribution.py` | rama del PDF, caché, DDL | §2 y §3 |
| sv4 `review_repository.py` `get_document_detail` (~1085) | contratos del documento y líneas del panel | comun + §5; se borran el «Fix jun 2026» por código y la fusión |
| sv4 `get_contrato_pdf_url` (~5679), `_es_del_albaran_in_session` (~4634) | por `document_id` y, si no, por código | comun; se queda el respaldo por código de F-115 |
| sv4 `add_valuation_lines_from_contrato` (~3320) | líneas de copias del documento | §5 (R18, R19) |
| sv4 `set_line_conciliacion` (~2059), `add_conciliacion_for_merge_line` (~3030) | línea por id, sin validar | §5 (R20) |
| sv4 `hard_delete_document` (~5206), `replace_contratos_and_select` (~4362, local) | borra/crea copias | R8; el local escribe el modelo único |
| sv4 DDL (~523–592), `orm_models.py` | tabla de líneas, relación `contratos` | §2 (link y `baja`); la relación por `document_id` se borra |
| sv4 joins por `cl.id = lv.matched_contrato_line_id` (~311–362, 779, 1858, 1887, 2305, 2659, 3505), nombres (~741), desplegables (~1338) | por id o por código | sin cambio |
| sv5 `sqlalchemy_valuation_context_repository.py` | `_SQL_CONTRATO_HEADER` por código; líneas por `contrato_id` | R21 con `_SQL_CONTRATO_HEADER_DEL_DOCUMENTO` nuevo; líneas `AND baja_en_sigrid_utc IS NULL` (R22) |
| sv6 `orm_valuation_models.py`, `schema_contribution.py`, `sqlalchemy_valuation_repository.py` (~443), `rellenar_filas_f078.py` | FK y lecturas por id | sin cambio (R34); las filas las remapea §6 |
| sv9 `sql_alta_repository.py` `SQL_LINEAS` | `cl.sigrid_ide`, `cl.codigo_contrato` por id | sin cambio (R33) |
| comun `pertenencia.py`; `evals/procesos/sv5_*.py` y `tests/test_f084_contratos.py` (`_SQL_CONTRATO_HEADER`, que se queda); `scripts/medicion_F-111/m1_residuos.py`, sv3 `medir_admisibilidad_f053.py` | CIF/obra, por código o por id | sin cambio |

`contrato_lines_derived` no tiene FK a líneas: no se toca (R34). Docs: `docs/ARCHITECTURE.md` (regla 4 y una regla
nueva, «un contrato por `ctr.ide`, vinculado a sus documentos»), `sv3.md`, `sv4.md`, `sv5.md` y `sv6.md`. **NO se tocan**:
código de sv6 y sv9, la caché, `selected_contrato_codigo`, `update_line_conciliacion`, «Dividir» y
`_materializar_fila_in_session`.

## 5. La ficha (sv4)

- `services/albaranes-front/domain/services/lineas_contrato.py` (nuevo, domain): `LineasContratoNoResueltas(ids)` (no
  hereda de `ValueError`, que es el 422), `lineas_rechazadas(pedidas: dict[int, Pedida | None], contrato_id: int | None)
  -> list[int]` (de otro contrato, de baja o inexistente) y `etiqueta_linea_contrato(linea, partida_mostrada) -> str`
  (R14: `partida or "—"`, descripción, `"{precio:.2f} €/{unidad}"` o `"—"`, `Uds.`/`Pdte.` solo si `uds` no es nulo
  ni 0, nombre de partida, unidos con « · »; empieza como la etiqueta de hoy y siguen valiendo los asertos de F-098).
- `review_repository.py`: `_lineas_del_contrato_in_session(session, contrato_id)` (SQL de §9, sin las de baja) sustituye
  a `_fetch_contrato_lines_for_codigo_in_session`, que se borra con la fusión «Dedup de opciones». Las tres escrituras
  leen las pedidas con su `contrato_id` y `baja_en_sigrid_utc`, llaman a `lineas_rechazadas` contra
  `contrato_del_documento(...)` y, si hay rechazadas, lanzan la excepción **antes** de escribir (tras `_exigir_editable`).
  `set_line_conciliacion` y `add_conciliacion_for_merge_line` devuelven `False` (su 400 de hoy).
- `domain/models/review_models.py`: `ContratoLinePayload` gana `descripcion_partida`, `uds`, `pendiente_servir`,
  `linea` y `sigrid_ide`; `DocumentDetailPayload.etiqueta_linea(cl)`. `ConciliacionDisplay` gana
  `precio_contrato_al_valorar` (`lv.precio_unitario_contrato_db`) y `contrato_cambiado: bool` (con la tolerancia de
  `_price_agreement`) para R32.
- `interface_adapters/web/app.py`: la excepción ⇒ 400 «Las líneas {ids} no son del contrato de este albarán. Recarga la
  ficha y vuelve a elegirlas.». `templates/document_detail.html`: `label` = `document.etiqueta_linea(cl)`,
  `nombrePartida` en `#contrato-lines-json`, la etiqueta en la `<option>` de «Origen ✎» y el aviso de R32.
  `static/app.js`: `textoBusquedaLinea(cl)` de nivel superior (R15) y el texto de R16.

## 6. Migración (MANUAL; D11 = a)

- `services/albaranes-persistencia/domain/services/unificacion_contratos.py` (nuevo, puro): `Cabecera`, `Linea` y
  `Plan` (`canonica_de`, `linea_conservada` por `ctrpro`, `remapeo` línea vieja → conservada, `vinculos`, cabeceras y
  líneas a borrar). `planificar(cabeceras, lineas, vinculos_existentes, huerfanos) -> Plan` agrupa por identidad (código,
  CIF, obra), aplica R25 y R26, reapunta a la canónica los vínculos a copias (H1) y vincula los huérfanos (H4: enlazar
  huérfanos, humano 2026-12-16; CIF y obra normalizados como en sv3). `PlanInconsistente`: un grupo con dos `sigrid_ide`
  o un `ctrpro` en dos grupos (hoy, 0 y 0).
- `services/albaranes-persistencia/scripts/unificar_contratos_f141.py` (infrastructure; `print` permitido en scripts):
  conexión con las `PG_*` de la consola, como `bloq.ps1`, que rechaza un host que no sea el esperado. Pasos, en UNA
  transacción:
  0. `SET LOCAL lock_timeout = '10s'`, DDL de §2 (`IF NOT EXISTS`) y, tras él (H2), `LOCK TABLE` de las dos tablas,
     los vínculos y `albaran_line_valuations` `IN SHARE ROW EXCLUSIVE MODE` (sin cerrojo, aborta y se reintenta).
  2. Recuentos «antes» (con los huérfanos), la foto `fila → ctrpro`, cabeceras, líneas y huérfanos ⇒ `planificar`.
  3. Respaldo `f141_respaldo_*`: cabeceras, líneas, remapeo, todos los vínculos de antes y los nuevos (H1, H4).
  4. Vínculos; `UPDATE albaran_line_valuations … FROM tmp_remapeo` (solo `matched_contrato_line_id`); `UPDATE` del
     `contrato_id` de las conservadas; `DELETE` de las demás líneas; `document_id = NULL`; `DELETE` de las copias.
  5. Controles de R29 (si falla uno, `ROLLBACK`) y, después (H5), los índices únicos de §2.
  6. `--dry-run` ⇒ `ROLLBACK`, con los «después» simulados; `--aplicar` ⇒ `COMMIT`. `--aplicar` exige además
     `--confirmo unificar`. Una segunda pasada encuentra el plan vacío y lo dice (R30).
- Esperado hoy: quedan 109 contratos, 2.897 líneas y ~881 vínculos; se borran 896 cabeceras y 28.149 líneas.
- Vuelta atrás: la fase 1 vale para los dos lados (§3); `--restaurar` repone copias, remapeo y vínculos (fase 3: borrado).
- Escribir en `albaran_line_valuations` (de sv6) es una excepción de una sola vez a la propiedad: se anota en `sv6.md`.

## 7. Fases y orden de despliegue (D11 = a: lectura de los dos lados)

| Fase | Qué | Despliegue | Compatibilidad |
|---|---|---|---|
| 1 | Código de §2–§5 (vínculos ∪ copias) y script | `.\infra\deploy.ps1 -Only sv3`, después `-Only sv5` y `-Only sv4` | Con sv3 nuevo y sv5/sv4 viejos, un documento vinculado a la copia de otro sigue encontrando su contrato: sv5 y la ficha vieja buscan por código. «Incorporar» ya fallaba |
| 2 | Migración: `--dry-run`, y si cuadra, `--aplicar` | ninguno | El código de la fase 1 lee vínculos y copias: igual antes y después |
| 3 | Lectura solo por vínculos; fuera `document_id` en sv3/sv4; índices en el DDL; borrar el respaldo | `-Only sv3`, `-Only sv5`, `-Only sv4` | Solo tras la fase 2 verificada (T21) |

sv6 y sv9 no se despliegan. comun va en la imagen de cada servicio (versión 0.15.0).

## 8. Trazabilidad (D10)

La fila guarda lo valorado (`precio_unitario_contrato_db` en 678 de 678, `precio_unitario_final`, `unidad_contrato`,
`codigo_partida_final`, `descripcion_linea`, `importe_calculado`) y sv9 manda eso más el `ctrpro`, que no cambia. De la
línea, en vivo, solo lee la ficha (precio de contrato, Uds., Pdte., partida y nombre, aviso de `_price_agreement`) y,
a propósito, el crear o reapuntar una fila. Un cambio en Sigrid se verá en todas las fichas del contrato, sin tocar
filas ni altas (R31), y R32 lo avisa. Hoy ningún `ctrpro` tiene precios distintos entre copias. (b) y (c) cuestan DDL y
escritura, y la (c) rompe la unicidad por `ctrpro` de la que depende sv9. Recomendado: (a).

## 9. SQL nuevo (portable: lo ejecutan también los tests en SQLite)

```sql
-- comun: contratos del documento (fase 1-2; en la fase 3 sin la segunda rama)
SELECT contrato_id FROM albaran_documento_contratos WHERE document_id = :doc
UNION SELECT id FROM albaran_contratos_merge WHERE document_id = :doc;
-- sv4 y sv5: líneas de un contrato (R12, R13 con D3 = a, R22)
SELECT id, codigo_contrato, codigo_partida, descripcion_partida, descripcion_linea, precio_unitario, unidad_medida,
       codigo_producto, uds, pendiente_servir, linea, sigrid_ide
FROM albaran_contrato_lines_merge WHERE contrato_id = :cid AND baja_en_sigrid_utc IS NULL
ORDER BY (linea IS NULL), linea, (sigrid_ide IS NULL), sigrid_ide, id;
```

## 10. Tests (sin red ni BBDD; SQLite en memoria)

- **sv3**: `tests/f141_bbdd.py` (esquema SQLite) y `test_f141_modelo.py` (R1–R9, repositorio y enrichment con dobles
  de Sigrid y caché; RED: R3, R4, R6, R7, R8). `test_f141_unificacion.py`: `planificar` y el script sobre SQLite con el
  caso 12781 (3 copias en el documento, copias en otros 2, una sin `sigrid_ide`, una partida distinta, filas casadas con
  copias, un aprobado): R23–R30 y R33 con `SQL_LINEAS` de sv9 leído del fuente por AST, como `test_f084_contratos.py`.
- **comun**: `tests/test_f141_del_documento.py` (R10, R11 y la variante de la fase 3, R35).
- **sv4**: `tests/f141_bbdd.py` sobre `f065_bbdd.construir()`, con vínculos, un contrato compartido por dos documentos,
  una línea de baja y otra igual a otra en todo salvo el `ctrpro`. `test_f141_lineas_contrato.py` (R12–R20, R31, R32) y
  `test_f141_js.py` (R15, R16, con node). RED: R12, R16, R18, R19, R20, R32.
- **sv5**: `tests/test_f141_contexto.py` (R21, R22). RED: los dos.
- **sv6/sv9**: caracterización, R34 con `test_f078_relleno.py` y `test_f106_reaplicar.py` en verde, sin cambios.
- Tests que cambian: los que fijan «las ajenas se ignoran» (`ignorad`, `from_contrato` en sv4) y los de sv3 que montan
  copias por documento (`test_f115_seleccion_ajena.py`, `test_f052_rastro_busqueda.py`, `test_f062_r8_…`). Cada
  cambio cita el requisito que lo sustituye. Nombres `test_f141_rN_…`.

## 11. Riesgos y alternativas descartadas

- **Un cambio de precio en Sigrid se ve en todas las fichas** (§8, R32). **Fichas abiertas con ids viejos** tras migrar
  ⇒ 400 «Recarga la ficha» (R19), sin crear nada.
- **Cerrojo de la migración**: espera como mucho 10 s; si sv3 está en mitad de un enrichment, se reintenta. Conviene
  lanzarla fuera de horas (P4).
- **Volver a una imagen anterior a la fase 1 tras migrar** rompe sv3: su `ON CONFLICT (document_id, sigrid_ide)`
  insertaría copias que chocan con `uq_contratos_sigrid_ide`. Antes hay que `--restaurar`. Se dice en el resumen.
- Descartadas: **D7 (b)** tablas nuevas (renombrar ~20 consultas de sv4, la FK y el stub de sv6, sv9, evals y scripts);
  **D7 (c)** la caché (borra y reinserta líneas: ids inestables; clave con `fecha_alta_contrato`); **D11 (b)** parada
  única (sv3 y sv4 a 0 réplicas): menos código, pero corte del servicio y sin vuelta atrás limpia.

## 12. Frontera

¿Cruza la frontera del proyecto? **Sí.** Cambia el esquema de la BBDD `albaranes` (tabla de vínculos, `baja_en_sigrid_utc`,
unicidad, `document_id` obsoleto) y se escribe en producción en el servidor compartido `psql-albaranes-rs9k2`, solo en
esa BBDD y sin tocar el servidor. Ningún otro proyecto lee estas tablas (`grep` en `azure-apps`). Se actualiza
`C:\Users\pgris\PycharmProjects\azure-apps\albaranes.md` §2 y §3 (tarea T25: `git pull --rebase`, commit aparte, push del humano).

## 13. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1, D2, D6 (spec anterior) | **Retiradas**: sin copias no hay «copia vigente» (D1), ni línea de la copia de otro albarán que resolver (D2), ni copias de más en sv3 (D6, resuelto por R4 y §3) | — | |
| D3 Orden de las líneas | (a) el de Sigrid (`ctrpro.pos`); (b) partida y descripción, como hoy | (a) | |
| D4 Qué enseña cada línea | (a) partida, descripción, precio/unidad, Uds., Pdte. y nombre de partida; (b) solo unidad y nombre de partida; (c) como hoy | (a) | |
| D5 «Origen ✎» y el «+» | (a) misma lista y misma validación que «Traer»; (b) solo la lista nueva, sin validar | (a) | |
| D7 Dónde vive el contrato único | (a) las dos tablas de hoy, deduplicadas, más la tabla de vínculos; (b) tablas nuevas; (c) la caché | (a) | |
| D8 Identidad del contrato | (a) `sigrid_ide` y, sin él, (código, CIF, obra); (b) solo el código (en Sigrid hay 435 repetidos) | (a) | |
| D9 Línea que desaparece de Sigrid | (a) marcarla de baja y no ofrecerla (ni a la IA); (b) conservarla sin marca, como hoy; (c) borrarla (las filas perderían su línea) | (a) | |
| D10 Trazabilidad de precios | (a) basta con lo que guarda la fila, con aviso en la ficha (R32); (b) histórico de cambios de línea; (c) versiones de línea | (a) | |
| D11 Transición | (a) tres fases, con lectura de los dos lados y migración entre despliegues; (b) parada única | (a) | |
| D12 Qué contrato lee sv5 | (a) el del documento con ese código (R21); (b) el más reciente del código, como hoy | (a) | |
| D13 La caché `contratos_cache` | (a) se queda: el acierto solo vincula (R7); (b) retirarla aquí | (a) | |

## 14. Fuera de alcance

Retirar `contratos_cache` (D13 b) y borrar `document_id` (features aparte, con la fase 3 estable); leer Sigrid en vivo;
la regla de aprobar sin precio (P1); refrescar Uds. y Pdte. sin enriquecer.

## 15. Verificación MANUAL (`tasks.md` T17–T21, T23, T24)

- **Local (líder)**: sobre una copia local de la BBDD (`pg_dump` de solo lectura que saca el humano; nunca al repo):
  `--dry-run`, `--aplicar` y otra vez `--aplicar` (R30); después sv4 con Azurite y el caso 12781 en Chrome.
- **Fase 1 (humano)**: `.\infra\deploy.ps1 -Only sv3`, `-Only sv5` y `-Only sv4`, cada uno con
  `.\infra\check_deploy.ps1`. Después, el líder comprueba en solo lectura que los documentos nuevos tienen vínculos.
- **Fase 2 (humano)**, en una consola con las `PG_*` de Azure (patrón de `bloq.ps1`):
  `python services\albaranes-persistencia\scripts\unificar_contratos_f141.py --host <PG_HOST> --dry-run`, y si cuadran,
  `… --aplicar --confirmo unificar`. El líder lee después `--recuentos`.
- **Fase 3 (humano)**: los tres despliegues y, una semana después, `… --borrar-respaldo --confirmo unificar`.

## 16. Preguntas para el humano

- **P1.** Las líneas de Sigrid sin precio (p. ej. «CANON MEDIOAMBIENTAL…») se ofrecen. La fila nace sin importe y no se
  aprueba sin precio (F-065 R21). ¿Vale, o fuera del panel, o con importe 0 como F-118? Propuesta: vale.
- **P2.** (sv5 y la copia de otro albarán.) **Resuelta por diseño** (sin copias; D12). Las copias no difieren en precio.
- **P3.** Solo queda en BBDD una fila creada con «Traer líneas contrato», de octubre. ¿La administrativa lo usaba y le
  fallaba, o lo usa poco?
- **P4.** ¿Cuándo se lanza la migración? Propuesta: fuera de horario de revisión, tras un día de la fase 1 en
  producción sin incidencias.
