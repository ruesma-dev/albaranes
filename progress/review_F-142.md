<!-- progress/review_F-142.md -->
# F-142 · Review (pasada principal)

Revisión incremental desde df150508 (pasada 2), delta `git diff df150508..HEAD`, HEAD `670fb976`.

## Pasada 2 · veredicto: APROBADO (APPROVED)

La pasada 1 (completa, sobre `552c7f39`) fue **RECHAZADA** por H1 (ALTA) más H2 y H3 (BAJA); su detalle se
resume abajo. El delta los cierra todos. Lo aprobado en la pasada 1 queda dado por bueno. El delta solo toca la
parte de búsqueda que ya revisé (pasos A/B de `enrich_merge_document`) y `quitar` en sv4: ninguna firma pública
ni fichero movido, así que no invalida nada de lo ya aprobado.

**Nivel de rigor:** `critico` (declarado). Mutación, RM1–RM7 y supervivientes: **pendiente: pasada de
evidencias** (T12).

| Hallazgo | Corrección | Comprobación |
|---|---|---|
| H1 ALTA, el leído no siempre ganaba | `8bb49a98` (código) y `df670e9d` (R5, design §2 y §5, D4 y regla 30); humano 2026-12-16, opción (a) | Orden A(leído) → B(leído) → A'(alias) → B'(alias). Hay un `return` tras cada acierto y los alias solo se leen si `fetch_contratos` del leído viene vacío |
| H2 BAJA, `[AVISO] Alias` rancio | `7bcdf650` | Se retira en toda búsqueda con CIF y obra (con puerto) y vuelve a ponerse solo si hay ambigüedad |
| H3 BAJA, MANUAL fuera de `current.md` | `290a28f6` | T13, T14, T15, T16 y T0 están en `current.md` con su comando exacto |
| O6, «Quitar» sin autor | `8f2b1454` | `quitar(…, quitado_por)` con `_reviewer_from_request` y 2 tests |

**H1, en detalle:**
- **Mis dos reproducciones de la pasada 1**, relanzadas sobre el código nuevo (scratchpad, dobles `f142_dobles`):
  - el contrato del leído en caché sin PDF ahora va a Sigrid con el leído (`cif = B10000001`, `seleccion = CL`,
    llamadas `[cache B10000001, sigrid B10000001]`, sin consultar el alias);
  - el aviso de alias se retira (`notas = None`).
  Las dos aserciones del defecto fallan ahora, que era lo esperado.
- **Tests:** el invertido es `test_f142_r5_el_leido_en_sigrid_gana_al_alias_en_cache`. Hay tests nuevos de la
  caché sin PDF (con `pdf_storage` presente, para que la caché se degrade de verdad) y fuera de vigencia, y uno
  de la caché del alias antes que Sigrid con el alias. El resto de órdenes de r5, r6, r7, r11 y desviación 8 está
  ajustado al orden nuevo.
- **Llamadas a Sigrid:** el camino normal no añade ninguna. Sin alias, o con contrato del leído, se hace lo mismo
  que en `dev` (A y B). Con un alias en caché se ahorra B'.
- **R13:** se mantiene. Un error de Sigrid con el leído sella `error` sin leer alias; uno con un alias, `error`
  con el leído.
- **Desviación 8** (alias aplicado desde la caché sin poder copiar): conserva su conducta con el orden nuevo (test).
- **Coherencia de la documentación:**
  - regla 30 de `ARCHITECTURE.md`: dice «el leído siempre gana» y el orden nuevo;
  - R5 y D4: llevan la enmienda con fecha y origen («humano 2026-12-16, opción a»), lo que cumple C3 ter;
  - `azure-apps` `d0a9878`: solo cambia `albaranes.md` §18, con el mismo orden. Commit aparte y sin push
    (`main` ahead 11), lo que cumple C3 quater.
- **H2, observación menor:** la retirada del aviso es un `remove_review_note_prefix` más por búsqueda (best-effort,
  con try). Es aceptable.

### init.sh (pasada 2)

`ARNES_SIN_CACHE=1 PYTHONPATH=<comun del worktree> bash harness/init.sh` ⇒ **exit 1, 3 fallos, todos ajenos y
ya verificados; ningún rojo nuevo**:
1. Raíz: `1 failed, 2069 passed, 18 skipped`. El rojo es
   `test_f059_r7_el_arranque_va_antes_y_se_para_al_terminar[…30-2-TIMEOUT]`, un caso de tiempo con la máquina
   cargada (el mismo que documentó el implementer). Aislado: `tests/test_f059_ejecucion.py` ⇒ `98 passed`.
2. sv3: `1 failed, 394 passed` en `test_f052_t19_script_arranca_como_script_desde_otra_carpeta`. Es la junction
   del `.venv` con la comun de `dev`, verificada en la pasada 1.
3. `PUERTA COBERTURA` 68,2 %: consecuencia del 2. Rehecho el `coverage.json` de sv3 sin ese test (`1686 passed,
   1 deselected`) ⇒ **`PUERTA COBERTURA: 94.4% de 503 líneas cambiadas cubiertas (475/503, umbral 90%)`**.
Resto en verde: sv1 514, sv2 586, sv4 2620, sv5 149, sv6 706, sv9 1219, comun 1516 (+5 skipped).
`PUERTA TAMAÑO` [OK], `CAPA E2E` N/A.

### Checkpoints tras la pasada 2

- **C1** `init.sh` exit 1 solo por rojos ajenos y ya verificados (arriba); [x] ficheros base.
- **C2** [x] (F-136 a `blocked` en la rama: O7). **C3** [x]. **C3 bis** N/A (no toca `docs/referencia/`).
  **C3 ter** [x]. **C3 quater** [x] (`dfac06e` y `d0a9878`).
- **C4** [x] trazabilidad (tabla abajo) · [x] unit sin red ni BBDD · [x] MANUAL en `current.md` (H3 cerrado) ·
  [x] dobles cruzados por script en la pasada 1; el delta no añade métodos a los dobles (`_PdfSinUso` no imita
  a ninguna clase: falla ante cualquier llamada).
- **C4 bis** [x] rigor · [x] fase RED (impl §5) · [x] cobertura (ver init.sh) · mutación: pendiente de la pasada
  de evidencias · [x] «Evidencias» · capa e2e N/A (`CAPA E2E: N/A`).
- **RM7 (para la pasada de evidencias):** el requisito central es un orden doble. Hay que mutar a mano en una
  copia:
  - bajar `_aplicar_alias_safely` por debajo de `replace_contratos` (R7);
  - subir la caché del alias por encima de `fetch_contratos(leído)`, que es justo H1. Debe caer
    `test_f142_r5_el_leido_en_sigrid_gana_al_alias_en_cache` o el de la caché sin PDF.

## Resumen de la pasada 1 (RECHAZADA, sobre `552c7f39`)

H1, H2 y H3 descritos en la tabla de arriba, ya cerrados. Observaciones que siguen vigentes (no bloquean):
- **O1:** el alias vuelve a pisar la corrección del revisor. Es así por la spec (R15, design §9: riesgo
  aceptado). Si el revisor vuelve a poner el leído sin contrato, el «Guardar» (refetch con `force`) aplica otra
  vez el alias. A diferencia de F-062 y F-063, no respeta `proveedor_cif_origen = 'manual'`, aunque hoy nadie
  escribe `manual`. El único remedio es quitar el alias, que vale para todas las obras. Que el líder se lo
  recuerde al humano.
- **O2:** desviación 8. Si Sigrid falla con el alias ya aplicado, el sello `error` lleva el alias, coherente con
  el merge. Si Sigrid da 0, el merge queda en el alias, con la nota y sin contrato; la siguiente búsqueda lo
  arregla con la caché.
- **O4:** sv4 no tiene CSRF en ningún formulario, así que en eso la pestaña es igual que el resto. Jinja escapa
  (lo prueba un test) y el `confirm('…{{ par.cif }}…')` es seguro porque los CIF guardados solo tienen
  `[A-Z0-9]`. Las sugerencias no escriben nada (R26) y no hay precios.
- **O5:** cada `GET /alias` carga todos los `payload` `guardar` de `undo_log`; vigilarlo si crece.
- **O7:** `features.json` de la rama pasa F-136 a `blocked`. Al fusionar hay que devolverla a su estado en `dev`
  (`human_review`).
- **Semilla:** `has_table` antes del CREATE, `ON CONFLICT DO NOTHING` y sin certeza no siembra; quitada, no
  vuelve (r18). Va en la transacción de todo el DDL de fase 2: si fallara, se desharía entero (tolerado y
  registrado).
- **D1:** UNA transacción (misma sesión y un solo commit); nota y origen `alias`; `review_required` intacto;
  varios alias ⇒ nada aplicado. Varios contratos de UN alias van al selector de siempre (R7).

**Choques con otras ramas (para el líder, no son motivo de rechazo):**
- comun **0.15.0**, también en F-137 y F-141: quien fusione segundo sube a 0.16.0.
- La **regla 30** de `ARCHITECTURE.md`, también en F-137 y F-141: hay que renumerar.
- `contrato_enrichment_service.py` con F-141: el diff de F-142 son los pasos A/B/A'/B', `_leer_cache`,
  `_copiar_cache_al_merge`, `_cerrar_hit_cache`, `cif_efectivo` y los métodos de alias.
- El §18 de `azure-apps`: revisar la numeración antes del push.

**Condición para el líder:** repetir `init.sh` en `dev` tras la fusión. Con la comun 0.15.0 en el árbol
principal desaparece el rojo de `f052_t19` y la cobertura sale sin rehacerla.

## Cobertura requisito → test (todos en verde)

| Req. | Tests |
|---|---|
| R1–R3, R27 | comun `test_f142_alias.py`: r1 ×3, r2 ×5, r3 ×7, r27 ×2 |
| R4 a–f | sv3 `test_f142_caracterizacion.py` (r4a…r4f) |
| R5, R6 | `test_f142_alias_busqueda.py`: r5 ×8 (orden nuevo, caché sin PDF, fuera de vigencia), r6 ×3 |
| R7, R9 | r7 ×10 (sello y caché con el CIF efectivo; desviación 8) |
| R8, R15 | `test_f142_repositorio.py`: r8 ×8, r15 ×7, sobre SQLite con el SQL real |
| R10 | r10 ×2 (repositorio real, con y sin `force_refetch`) |
| R11–R14 | r11 ×4, h2 ×3, r12 ×2, r13 ×2 (+parametrizado), r14 (con y sin `force`) |
| R16, R17 | r16 ×3, r17 ×2 (el r17 de composición lee el fuente) |
| R18, R19 | r18 ×9 (dos arranques, la semilla no vuelve y el fallo de `has_table` no siembra), r19 ×4 |
| R20–R26, R28 | sv4 `test_f142_alias_pagina.py`: r20 ×5, r21 ×5, r22 ×7, r23 ×4 (+o6 ×2), r24 ×4, r25 ×12, r26 ×3, r28 ×6 |
