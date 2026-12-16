<!-- progress/review_F-142.md -->
# F-142 · Review (pasada principal)

Revisión completa (pasada 1), `git diff dev...HEAD` con HEAD `552c7f39`.

**Veredicto: RECHAZADO (CHANGES_REQUESTED).** Un hallazgo ALTO (H1) que pide decisión del humano sobre la
spec; el resto es menor. El código hace lo que dice R5, pero R5 contradice la protección en la que se apoya D4.

**Nivel de rigor:** `critico` (declarado en `features.json`). Exige fase RED, cobertura ≥ 90 % de lo cambiado,
mutación exigida con cero supervivientes sin justificar en la muestra y MANUAL listadas.

## Hallazgos

**H1 · ALTA · «el leído siempre gana» no se cumple: la caché del alias va antes que Sigrid con el leído.**
`contrato_enrichment_service.py:229-269`: si la caché no da contrato del leído, se prueba la caché del alias
ANTES de preguntar a Sigrid por el leído. Un fallo de caché no significa que el leído no tenga contrato en la obra.
Pasa en tres casos: la primera vez que el leído aparece en esa obra, cuando su contrato cacheado no tiene PDF
(`_leer_cache` lo trata como fallo, l. 1123-1139) y cuando su vigencia cacheada no cubre la fecha. En los tres, si
el alias tiene caché en la obra, el merge pasa al alias sin consultar Sigrid con el leído, y ese CIF es el que
sv9 manda a Sigrid. Comprobado:
- El propio test `test_f142_r5_para_en_la_cache_del_alias_sin_ir_a_sigrid` (`test_f142_alias_busqueda.py`)
  fija esta conducta: el leído tiene `CTX/1` en Sigrid, y aun así el merge acaba en el alias.
- Prueba mía en el scratchpad, con los dobles de `f142_dobles`: el leído tiene contrato en caché sin PDF y en
  Sigrid, y el alias tiene caché ⇒ `cif = B20000002`, `seleccion = CA` y **ninguna** llamada a Sigrid.

Esto contradice el motivo de D4 («global, protegido por "primero el leído"»), la regla 30 de `ARCHITECTURE.md`
(«Con contratos del leído, los alias ni se consultan: cada empresa conserva sus contratos en las otras obras») y
`azure-apps/albaranes.md` §18. Las rutas del pipeline (documento nuevo y duplicado) van sin `force_refetch`, así
que es el camino normal. Solo se da si las dos empresas tienen contrato en la misma obra; con Corredor, hoy no
(design §1).
**Cambio requerido (necesita decisión del humano; enmienda de spec):**
- (a) Recomendado: orden A(leído) → B(leído) → A(alias) → B(alias), es decir, solo se mira el alias cuando
  Sigrid confirma que el leído no tiene contrato. No cuesta llamadas nuevas: Sigrid con el leído ya se consulta
  hoy en cada fallo de caché. Habría que ajustar R5, el test anterior, la regla 30 y el §18 de azure-apps.
- (b) Que el humano acepte el orden actual sabiendo esto: se anota como D15, se corrige la frase de la regla 30
  y del §18, y no hay que tocar código.

**H2 · BAJA · el aviso `[AVISO] Alias` se queda aunque ya no haya ambigüedad.** `_cifs_alias` lo retira solo
cuando vuelve a leer alias, y eso solo ocurre si el leído falla. Si el revisor elige uno de los candidatos, la
búsqueda lo encuentra con el leído y la nota «No se ha aplicado ninguno» sigue en un merge que ya tiene contrato.
Lo reproduje en el scratchpad (sellos `ninguno` → `encontrados`, nota presente). Cambio: retirar el aviso en
cada búsqueda que llegue a validar CIF y obra, no solo en `_cifs_alias`. Lo mismo vale cuando falla el puerto (R12).

**H3 · BAJA · las MANUAL no están en `progress/current.md` con su comando exacto** (C4). La entrada de F-142
solo remite a impl §6. T14 (`.\infra\deploy.ps1 -Only sv3`, `check_deploy.ps1`, `-Only sv4`) y T15 (la SQL de
solo lectura de `tasks.md`) tienen que estar allí, como pide el checkpoint.

### Observaciones (no bloquean)

- **O1 · El alias vuelve a pisar la corrección manual del revisor.** Es así por la spec (R15, design §9: riesgo
  aceptado). Si el revisor vuelve a poner el leído sin contrato, el «Guardar» (refetch con `force`) aplica otra
  vez el alias. A diferencia de F-062 y F-063, `aplicar_alias_proveedor` no respeta `proveedor_cif_origen =
  'manual'`. Hoy nadie escribe `manual`, así que no tiene efecto. El único remedio es quitar el alias, y eso
  vale para todas las obras. Que el líder se lo recuerde al humano.
- **O2 · Desviación 8 (alias aplicado desde la caché sin poder copiar el contrato).** Aceptable y con test. Si
  después Sigrid falla con el alias, el sello `error` lleva el alias y no el leído, como dice R13. Es coherente
  porque el merge ya está en el alias. Si Sigrid da 0, el merge queda en el alias, con la nota `[ALIAS]` y sin
  contrato; la siguiente búsqueda lo arregla con la caché. La desviación 6 está bien salvo el hueco de H2.
- **O4 · sv4 sin CSRF.** Igual que todos los formularios de sv4 (no hay token en ninguno; Easy Auth). El
  escapado lo hace Jinja (autoescape); el `confirm('…{{ par.cif }}…')` es seguro porque los CIF guardados pasan
  por `normalizar_cif` (`[A-Z0-9]`). Las sugerencias no escriben nada (R26 con 3 tests) y no hay precios.
- **O5** Cada `GET /alias` carga todos los `payload` `guardar` de `undo_log` (vigilarlo si crece). **O6**
  «Quitar» no registra quién quita, y la edición sí: haría falta para auditar la tabla.
- **O7 · `features.json` de la rama pasa F-136 a `blocked`** para dejar una sola activa. Al fusionar, el líder
  tiene que devolver F-136 a su estado real (`human_review` en `dev`).

## Choques con otras ramas (para el líder; no son motivo de rechazo)

- comun **0.15.0** (F-137 y F-141 también suben a esa versión): quien fusione segundo sube a 0.16.0. La
  **regla 30** de `ARCHITECTURE.md` (F-137 y F-141): hay que renumerar. `contrato_enrichment_service.py` (F-141):
  el diff de F-142 son los pasos A/B, `_leer_cache`, `_copiar_cache_al_merge`, `cif_efectivo` y los métodos de
  alias. El §18 de `azure-apps`: revisar la numeración antes del push (`main` va 10 commits por delante).

## init.sh

`ARNES_SIN_CACHE=1 PYTHONPATH=<comun del worktree> bash harness/init.sh` ⇒ **exit 1, 4 fallos, ninguno de F-142**:
1. Raíz: `1 failed, 1271 passed` (-x, 4 h 24 min, máquina suspendida por la noche). El test es
   `test_f040_r17_punta_a_punta…` con `TimeoutExpired … after -1338.6 seconds`: el plazo ya había vencido al
   reanudar. Aislado: `1 passed in 11.70s`. Raíz entera sin `-x`, relanzada por mí: **`3751 passed, 46 skipped in 2106.44s`**.
2. sv3: `1 failed, 394 passed`, en `test_f052_t19_script_arranca_como_script_desde_otra_carpeta`.
   **Explicación verificada:** `.venv` es una junction al árbol principal y su `ruesma_comun` es el de `dev`
   (`0.14.0`, sin `distancia_edicion`). El test quita `PYTHONPATH`, así que lo carga. Aislado: el mismo
   `ImportError`. Sin ese test, bajo coverage: **`1680 passed, 1 deselected`**.
3. `PUERTA COBERTURA` 69,9 %: consecuencia del 2. Rehecho el `coverage.json` de sv3 con la suite completa
   (punto 2) ⇒ **`PUERTA COBERTURA: 95.4% de 482 líneas cambiadas cubiertas (460/482, umbral 90%)`**.
4. `PUERTA TAMAÑO`: un borrador de este informe a medias, con 145 líneas; esta versión cabe en el tope.
Resto en verde: sv1 514, sv2 586, sv4 2618, sv5 149, sv6 706, sv9 1219, comun 1516 (+5 skipped).
**Condición para el líder:** repetir `init.sh` en `dev` tras la fusión (comun 0.15.0 en el árbol principal).

## Checkpoints

- **C1** [ ] `init.sh` exit 1, aunque los 4 fallos están explicados y verificados (§ init.sh) · [x] ficheros base.
- **C2** [x] una sola activa (F-136 a `blocked`, O7) · [x] prioridad · [x] rama · [x] `current.md` · [x] history.
- **C3** [x] hexagonal: el puerto en `domain/ports`, el repositorio en `infrastructure`, el servicio de sv4 solo
  importa `domain` y comun, y la composición en `interface_adapters` · [x] primera línea con la ruta en los 14
  ficheros nuevos · [x] sin `print`, sin secretos (la semilla son dos CIF públicos de proveedor, design §7) ·
  [x] trampas: (1) sobre merge [x]; (2) tabla nueva con sus lectores listados (sv3 y sv4; sv5 y sv6 no) y el
  valor `alias` de `proveedor_cif_origen` (VARCHAR(24)) [x]; (3) sin importes [x].
- **C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** [x]: la petición del humano va literal y con fecha, y D1–D14 con «humano 2026-12-15».
- **C3 quater** [x]: `azure-apps` `dfac06e` solo toca `albaranes.md` (§2 y §18), en commit aparte, sin push
  (`main` ahead 10) y coherente con la Frontera de la spec. Su §18 repite la frase de H1.
- **C4** [x] trazabilidad (tabla abajo; todos pasan) · [x] unit sin red ni BBDD (SQLite en fichero temporal y
  dobles) · [ ] MANUAL en `current.md` (H3) · [x] dobles cruzados con el original **por script**
  (`f142_dobles.RepoMem/Cache/Cliente/Alias` contra `SqlAlchemyAlbaranRepository`,
  `SqlAlchemyContratoCacheRepository`, `SigridApiContratoClient` y `SqlAlchemyProveedorAliasRepository`): sin
  métodos inventados ni kwargs de más, y todo lo que invoca el servicio existe. sv4 usa los modelos reales
  `BusquedaProveedores` y `ProveedorOption`.
- **C4 bis** [x] rigor declarado · [x] fase RED: trazas reales de T2–T9 en impl §5 (T6 sin RED propia, cubierta
  por la de T5; aceptable) · [x] cobertura 95,4 % (rehecha, § init.sh 3) · Mutación, RM1–RM7 y supervivientes: **pendiente: pasada de
  evidencias** (T12) · [x] «Evidencias» con los cuatro números y la fila e2e · capa e2e N/A (`CAPA E2E: N/A`,
  ningún servicio declara el bloque e2e).
- **RM7** (para la pasada de evidencias): el requisito central es un orden («el merge pasa al alias ANTES de
  persistir los contratos», R7). Hay que bajar `_aplicar_alias_safely` por debajo de `replace_contratos` y
  exigir rojo de un test de F-142.

## Cobertura requisito → test (todos en verde)

| Req. | Tests |
|---|---|
| R1–R3, R27 | comun `test_f142_alias.py`: r1 ×3, r2 ×5, r3 ×7, r27 ×2 |
| R4 a–f | sv3 `test_f142_caracterizacion.py` (r4a…r4f) |
| R5, R6 | `test_f142_alias_busqueda.py` r5 ×5, r6 ×3 (orden de llamadas registrado) |
| R7, R9 | r7 ×10 (sello con el CIF efectivo y la caché con `cif_efectivo`) |
| R8, R15 | `test_f142_repositorio.py` r8 ×8 y r15 ×7, sobre SQLite con el SQL real |
| R10 | r10 ×2 (repositorio real, con y sin `force_refetch`) |
| R11–R14 | r11 ×4, r12 ×2, r13 ×2 (+parametrizado), r14 (con y sin `force`) |
| R16, R17 | r16 ×3, r17 ×2 (el r17 de composición lee el fuente: las 12 líneas de arranque sin cubrir) |
| R18, R19 | r18 ×9 (dos arranques, la semilla no vuelve y el fallo de `has_table` no siembra), r19 ×4 |
| R20–R26, R28 | sv4 `test_f142_alias_pagina.py`: r20 ×5, r21 ×5, r22 ×7, r23 ×4, r24 ×4, r25 ×12, r26 ×3, r28 ×6 |

## Lo que pidió el líder

1. **D1:** una transacción (misma sesión y un solo commit) [x]; nota y origen `alias` [x]; `review_required`
   intacto [x]; varios alias ⇒ nada aplicado, nota y sello `ninguno` [x]. Varios contratos de UN alias van al
   selector de siempre (R7). La corrección del revisor: O1.
2. **Orden:** si falla el puerto o falta la tabla, se busca solo con el leído (r12) [x]. «El leído siempre
   gana»: **no** (H1).
3. **Semilla:** `has_table` antes del CREATE, `ON CONFLICT DO NOTHING` y sin certeza no siembra; quitada, no
   vuelve (r18) [x]. Va en la transacción de todo el DDL de fase 2: si fallara, se desharía entero (tolerado).
4. **sv4:** O4 [x]. **Desviaciones 1–11:** aceptadas (la 6 y la 8 en O2 y H2).
