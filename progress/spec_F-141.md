# F-141 · spec rehecha (2026-12-15) — resumen para el humano

Spec: `specs/F-141-traer-lineas-contrato/` (rama `feature/F-141-traer-lineas-contrato`, worktree `../albaranes-F-141`).
Estado `spec_ready`, rigor `critico`, prioridad 0. Servicios: **sv3, sv4, sv5 y comun**. sv6 y sv9 no cambian de código.
Tu respuesta: «las líneas del contrato son independientes del albarán» → **opción (b)**, todo dentro de esta spec.

## Qué cambia

1. **Un contrato es una sola fila**, como en Sigrid. Su identidad es el `ctr.ide` y, si falta, el trío código + CIF +
   obra. Ojo: el código **solo no basta**, porque en Sigrid hay 435 códigos repetidos con otro proveedor u obra.
   **Una línea es una sola fila por `ctrpro`.** Se reutilizan las dos tablas de hoy, sin renombrar, para no tocar las
   ~20 consultas que leen la línea por su id (sv4, sv6 y sv9).
2. **El albarán ya no copia el contrato: lo referencia.** Va en una tabla nueva de vínculos, documento ↔ contrato.
   Borrar o reprocesar un albarán solo borra sus vínculos.
3. **sv3 refresca sin duplicar.** Si el contrato existe, lo actualiza; si no, lo crea. Las líneas se actualizan en su
   sitio, sin cambiar su id. Las que desaparecen de Sigrid se marcan de baja y no se borran. Un acierto de la caché solo
   vincula. Esto **resuelve por diseño el fallo del PDF reutilizado**, así que ya no hay F-142.
4. **La lectura «contratos de este albarán» vive en un solo sitio de comun**, que usan sv3, sv4 y sv5.
5. **La ficha**: «Traer líneas contrato» ofrece **todas** las líneas del contrato, sin fusionar, en el orden de Sigrid.
   Cada una se ve como en su Excel: partida, descripción, precio/unidad, Uds., Pdte. y nombre de partida.
   «Incorporar» funciona siempre. «Origen ✎» y el «+» validan igual: una línea que no es del contrato del albarán
   devuelve 400 «Recarga la ficha» y no crea nada.
6. **sv5** lee el contrato del albarán, no «el más reciente del código», y no pasa a la IA las líneas de baja.
7. **Trazabilidad**: si cambia un precio en Sigrid, las filas ya valoradas o aprobadas **no cambian**, porque guardan
   su propio precio de contrato, el final, el importe, la unidad y la partida. La ficha avisará en la fila: «El
   contrato ha cambiado desde la valoración: entonces X, ahora Y».

## Datos medidos hoy (producción, solo lectura, recuentos)

| Concepto | Hoy | Tras migrar |
|---|---|---|
| Cabeceras | 1.005 (749 sin `ctr.ide`) | 109 contratos |
| Líneas | 31.046 | 2.897 |
| Vínculos | — | unos 881 |

- Todas las líneas tienen su `ctrpro`.
- De 2.016 líneas repetidas, ninguna difiere en precio, descripción, unidad ni Uds.; 4 difieren en partida.
- Hay 678 filas casadas: 631 en albaranes aprobados y 621 con alta. Todas guardan su precio de contrato.

## Fases

| Fase | Qué | Quién |
|---|---|---|
| 1 | Todo el código. Lee **de los dos lados** (vínculos y copias viejas), así que funciona antes y después de migrar | Despliegue: sv3 → sv5 → sv4 |
| 2 | Migración de las copias | MANUAL tuya (abajo) |
| 3 | Limpieza: solo vínculos y fuera `document_id`. Una semana después, borrar el respaldo | Despliegue: sv3 → sv5 → sv4, y una orden tuya |

## Tarea MANUAL de migración (fase 2)

Script `services\albaranes-persistencia\scripts\unificar_contratos_f141.py`. Hace todo en **una transacción**, con las
tablas bloqueadas (espera 10 s como mucho y, si no consigue el bloqueo, aborta). Pasos:
1. Guarda un **respaldo** en tablas `f141_respaldo_*`.
2. Vincula cada albarán a su contrato canónico.
3. Reapunta las 678 filas a la línea conservada del mismo `ctrpro`, sin tocar ninguna otra columna.
4. Borra las copias y crea los índices únicos.
5. Comprueba los controles: mismas filas casadas, mismo `ctrpro` por fila (lo que manda sv9) y ningún duplicado. Si
   uno falla, hace `ROLLBACK` y dice cuál.
Es idempotente: una segunda pasada no cambia nada.

En una consola con las `PG_*` de Azure (como `bloq.ps1`):

```powershell
python services\albaranes-persistencia\scripts\unificar_contratos_f141.py --dry-run
# el líder revisa los recuentos; si cuadran:
python services\albaranes-persistencia\scripts\unificar_contratos_f141.py --aplicar --confirmo unificar
```

Antes, el líder la prueba en local sobre una copia de la BBDD (T17). El `pg_dump` lo sacas tú y nunca entra al
repositorio. Para deshacer: `--restaurar`. Para el borrado de la fase 3: `--borrar-respaldo --confirmo unificar`.

## Orden de despliegue

1. **Fase 1**: `.\infra\deploy.ps1 -Only sv3`, luego `-Only sv5` y `-Only sv4`, con `.\infra\check_deploy.ps1` tras
   cada uno. Con sv3 nuevo y los otros aún viejos no se rompe nada: sv5 y la ficha vieja buscan por código.
2. **Fase 2**: la migración de arriba, cuando la fase 1 lleve un día sana (P4).
3. **Fase 3**: los mismos tres despliegues, solo tras comprobar la migración (T21).
4. sv6 y sv9 no se despliegan.

## Decisiones (design §13). Recomendada la (a) en todas

| | Decisión | Recomendado |
|---|---|---|
| D1, D2, D6 | **Retiradas** (copia vigente, resolver copias ajenas, F-142) | — |
| D3 | Orden de las líneas | (a) el de Sigrid |
| D4 | Qué enseña cada línea | (a) partida, descripción, precio/unidad, Uds., Pdte. y nombre de partida |
| D5 | «Origen ✎» y el «+» | (a) misma lista y misma validación |
| D7 | Dónde vive el contrato único | (a) las dos tablas de hoy deduplicadas más la tabla de vínculos (no tablas nuevas ni la caché) |
| D8 | Identidad | (a) `ctr.ide` y, sin él, código + CIF + obra (no el código solo) |
| D9 | Línea que desaparece de Sigrid | (a) marcarla de baja y no ofrecerla (ni borrar ni dejar como hoy) |
| D10 | Trazabilidad | (a) basta con lo que guarda la fila, más el aviso en la ficha (sin histórico ni versiones) |
| D11 | Transición | (a) tres fases leyendo de los dos lados (no una parada única) |
| D12 | Qué contrato lee sv5 | (a) el del albarán |
| D13 | La caché `contratos_cache` | (a) se queda; retirarla, en otra feature |

## Preguntas

- **P1.** Las líneas sin precio (p. ej. «CANON MEDIOAMBIENTAL…») se ofrecen y la fila no se aprueba sin precio. ¿Vale?
  ¿O mejor fuera del panel, o con importe 0 como F-118?
- **P2.** Resuelta por diseño: sin copias, sv5 ya no puede casar con la de otro albarán.
- **P3.** Solo queda una fila creada con «Traer líneas contrato», de octubre. ¿La administrativa lo usaba y le fallaba?
- **P4.** ¿Cuándo migramos? Propuesta: fuera de horario, tras un día de la fase 1 sana.

## Riesgos

- Un cambio de precio en Sigrid se verá en las fichas de todos los albaranes de ese contrato. No cambia filas ni altas,
  y la ficha lo avisa.
- Tras migrar, **no se puede volver a una imagen de sv3 anterior a la fase 1** sin `--restaurar` antes.
- Una ficha abierta antes de migrar manda ids borrados: 400 «Recarga la ficha», sin crear nada.
- La migración escribe en `albaran_line_valuations`, que es de sv6. Es una excepción de una sola vez y queda anotada.
- `critico`: fase RED, cobertura y mutación en dos campañas, una por fase de código.

## Frontera

Sí. Cambia el esquema de la BBDD `albaranes`: tabla de vínculos, columna de baja, unicidad y `document_id` obsoleto. La
migración escribe en producción, en el servidor compartido, solo en esa BBDD. Ningún otro proyecto lee estas tablas.
T25 actualiza `azure-apps/albaranes.md` en un commit aparte; el push lo haces tú.

## Notas para el líder

- Lecturas hechas en solo lectura:
  - BBDD `albaranes` con `scratchpad/f141/f141d.ps1` (patrón de `bloq.ps1`, `read_only`, solo recuentos).
  - Datamart con `bbdd-ruesma-azure`: unicidad de `codigo_contrato` en `compras.contratos`.
- No se escribió nada ni se copiaron las capturas.
- `init.sh` en verde en el worktree (con `PYTHONPATH` a la comun del worktree): 3751 passed, 46 skipped; puerta de tamaño 146/150 y 250/250.
- `features.json`: servicios `sv3-persistencia`, `sv4-front`, `sv5-valoracion-api` y `comun`. `BACKLOG.md`
  regenerado.
- La fase 3 depende de la migración en producción. La feature no pasa a `done` hasta T27.
