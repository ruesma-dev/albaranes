# progress/review_F-143.md

Revisión de evidencias desde 6d87cf02 (pasada 2) · delta `git diff 6d87cf02..HEAD`, HEAD `ba207117`

**Pasada principal** (completa, `dev...35f8c4a3`, cerrada en `6d87cf02`): APROBADO, con H1–H3 bajos, H4–H5 informativos
y la mutación pendiente. Detalle en `git show 6d87cf02:progress/review_F-143.md`.

## Veredicto: APROBADO

**Nivel de rigor:** `critico` (declarado). Exige RED, cobertura ≥ 90 % y mutación bloqueante con RM1–RM7. Todo cumplido.

## Delta revisado

| Commit | Qué | Juicio |
|---|---|---|
| `0289fc2a` H1 | Docstring de `valoracion_directa.py` (sv6) alineado con R3 | OK. Solo texto |
| `83e76070` H2 | Renombra 3 tests de F-075 R9 | OK. Ninguna aserción cambia |
| `ab5ee1be` H3 | ruff limpio en los tests nuevos (de 1540 a 1532) | OK. Solo forma: ninguna aserción se debilita. El `--fix` global se descartó con razón (quitaba reexportaciones) |
| **`5a3c8f7e`** | **Producción, sv4**: listado con SAVEPOINT | OK (abajo) |
| `1e6ab774`, `22cf6dd8`, `ba207117` | Campaña, inventario e informe | Solo `progress/` y `tasks.md` |

### `5a3c8f7e` (`review_repository.py:837–860`), con el rigor de la pasada principal

- **El fallo era real.** El `session.rollback()` del `except` caducaba los ORM de `rows`, y el listado entero caía con
  `DetachedInstanceError`. Lo destapó el test nuevo y la traza está en `mutacion_F-143.md`.
- **El arreglo es correcto.**
  - La lectura va en `with session.begin_nested()`: si falla, se deshace solo el SAVEPOINT. En PostgreSQL la
    transacción exterior no queda abortada y las consultas siguientes (altas, contratos) funcionan.
  - El `.all()` dentro del bloque consume el cursor antes de liberarlo.
  - Es el mismo patrón ya usado en el repositorio (`:4125`, `:4750`) y vale en SQLAlchemy 2.0.52, con autobegin.
- **No oculta un error real.**
  - Solo envuelve esa lectura, y el `except` limpia `blancas_by_doc` y `filas_by_doc`: sin orden no se numera mal.
  - Deja un `logger.warning(..., exc_info=True)`, con la traza.
  - Lo fija el test `test_f143_r11_si_falla_el_orden_el_listado_sale_sin_marca_y_lo_registra` (nivel, `exc_info` y
    listado sin marca), que además mata el mutante `exc_info=False`.
- **El aviso no se pierde sin rastro.** En ese caso degradado el listado sale sin «⚠ N sin Sigrid» y sin la
  confirmación de «Aprobar», pero queda la traza en el log, y la ficha (`aviso_sin_sigrid`, que se calcula aparte) y el
  `avisos_json` de sv9 siguen avisando.
  - **Observación O1 · informativa.** Mientras dure ese fallo, aprobar desde el listado no pide confirmación. Es
    aceptable: es un fallo de BBDD transitorio y el rastro de sv9 se mantiene.
- Limitación del test: SQLite no aborta la transacción en un SELECT fallido, así que el test no prueba el
  comportamiento de PostgreSQL. Lo cubre el mecanismo estándar del SAVEPOINT.

## init.sh (`ARNES_SIN_CACHE=1`, worktree, PYTHONPATH a la comun de la rama) · EXIT 1 por el KO de entorno

| Bloque | Resultado |
|---|---|
| Raíz (bajo coverage) | **3751 passed, 46 skipped** (93 min, máquina cargada) |
| sv1 / sv2 / sv3 / sv4 / sv5 / sv6 / comun | 514 / 586 / 1608 / **2618** / 149 / 706 / 1520 (+5 skipped) passed |
| sv9 | `[KO]`: con `-x` se para en `test_f069_t15…` tras 902 passed. Relanzado sin `-x` y con ese test deseleccionado: **1240 passed** |
| PUERTA COBERTURA | **99.2 %** (121/122, umbral 90 %) |
| PUERTA TAMAÑO / CARRIL | OK / N/A (`critico`) |
| PUERTA RUTAS SENSIBLES [evals] | AVISO por H1 (solo docstring de sv6). No hace falta lanzar evals de pago: no cambia ningún prompt ni código |
| ruff | 1532 (vuelve a la base) |

El KO de sv9 es el mismo de la pasada principal: «ImportError: cannot import name 'falta_de_linea'» desde
`…\albaranes\services\albaranes-comun`, es decir, la comun del árbol principal a través de la junction del `.venv`. Es
de entorno, ajeno al código, con precedente en F-106. El TIMEOUT de la raíz no se reproduce: la raíz pasa entera.

## C4 bis · mutación (los puntos pendientes de la pasada principal)

- [x] **Informe real** (`progress/mutacion_F-143.md`):
  - sin «⚠ CAMPAÑA NO VÁLIDA» y con «Sin veredicto (base rota)» = 0;
  - línea base medida en sv9, comun y sv4;
  - ningún análisis ni declaración en `PENDIENTE`.
- [x] **Totales recalculados por mí** (recálculo puro, `alcance_de_feature("F-143", rama=5a3c8f7e)` y
  `generar_mutantes`): **332 líneas, 64 mutantes y 37 líneas distintas (= 37 candidatos)**. Coinciden fichero a
  fichero con el informe. Muestra completa: 37 ≤ tope 100.
- [x] **Los supervivientes existen** con el mismo operador y el mismo texto:
  - `validador_alta.py:206`, entero, `(1, linea.id, 0)` → `(1, linea.id, 1)`;
  - `review_repository.py:4958`, aritmético, `completas += 1` → `-= 1`.
- [x] **Ficheros sin mutantes** (`valoracion_directa.py`, `alta_sigrid_service.py`, `alta_sigrid_models.py`). Prueba
  de control sin exclusión de alcance: salen 33, 100 y 87 mutantes. El generador funciona, y el 0 viene de líneas sin
  operadores mutables (docstring, asignaciones, campo y diccionario), como declara el informe.
- [x] **Tiempo total 9156 s (> 60 s)**: campaña no reejecutada (2,5 h según el informe). Me quedo en el recálculo
  puro más RM1–RM6.
- [x] **RM1**: el SHA medido es `5a3c8f7e`, y lo que vino después (`1e6ab774..ba207117`) solo toca `progress/` y
  `tasks.md`, nada del alcance. No hace falta repetir.
- [x] **RM2**: línea base 90,5 / 188,1 / 343,5 s y media 247,5 s, del mismo orden. El tiempo total cuadra: 37 × 247,5 =
  9157 s frente a 9156,4 s. No hay salto de orden de magnitud.
- [x] **RM3**: he recorrido los 35 muertos del JSON y ninguno es equivalente. El único dudoso,
  `valoracion.py:37` (`> _EPSILON` → `>=`), lo fija de verdad `test_f053_t25_supervivientes.py:21`
  (`esta_valorado("manual", [1e-9]) is False`).
- [x] **RM4**: aplicado en el RM5.
- [x] **RM5** (`critico`, uno de los equivalentes, elegido por mí: `completas -= 1`). Lo reproduje en una copia de sv4
  en el scratchpad, sin tocar el árbol:
  - con el mutante, `test_f143_aprobar`, `test_f143_aviso`, `f065_f1`, `f078` y `f106_aprobar` dan **106 passed**;
  - control en la misma copia (ternario de `:4982` negado): **10 failed**, así que la copia es el código que se mide.
  - Es equivalente porque `completas` solo se lee por su verdad, y `-n` y `n` dan lo mismo.
  - El otro equivalente (`:206`) también lo acepto: el 3.er elemento de la clave solo desempata filas del mismo `id`,
    que es la PK, y además es código anterior que solo se trasladó.
- [x] **RM6**: no se quitó ninguna guarda para matar un mutante. El cambio de producción añade una defensa (SAVEPOINT),
  no la quita.
- [x] **RM7**: N/A, porque el requisito central de F-143 no es un orden entre colaboradores.
- **Capa e2e**: N/A (`CAPA E2E` N/A). La prueba de navegador es la MANUAL 1 (T13).

## Checkpoints (actualizados)

- [x] C1. Verde salvo el KO de entorno reproducido.
- [x] C2. R1–R20 trazados (tabla abajo), con 108 tests F-143.
- [x] C3, C3 bis y C3 quater, como en la pasada principal. El delta no cambia ficheros previstos ni la frontera.
- [x] C4. ruff de vuelta a la base.
- [x] C4 bis completo.
- [x] C5. T12 `[x]`. T13 y T14 son MANUAL, pendientes y declaradas.

## Cobertura requisito → test (sin cambios respecto a la pasada principal, más un test de R11)

| R | Test(s) |
|---|---|
| R1–R3 | `test_f143_comun::r1_*`, `r2_*`, `r3_*`, más f053 y F-075 adaptados |
| R4–R7 | `test_f143_aprobar::r4_*`, `r5_*` (5), `r6_*` (4), `r7_60720_*` (2) |
| R8, R9 | `test_f143_aviso::r8_*`, `r8_r9_*`, `r9_*` |
| R10 | `test_f143_js::r10_*` (8, con node) |
| R11, R12 | `test_f143_aviso::r11_*` (más `r11_si_falla_el_orden…`), `r12_*` |
| R13–R16 | `test_f143_alta::r13_*` (6), `r14_*` (9), `r15_*` (2), `r16_*` |
| R17 | `test_f143_aviso::r17_el_panel_tiene_el_texto_del_aviso` |
| R18–R20 | `test_f143_alta::r18_*`, `r19_*`; `test_f143_aviso::r19_*`, `r20_*`; `test_f143_js::r19_*` |

## Para el líder (al integrar)

- Anotar `spec_aprobada` (2026-12-15) en F-143.
- **F-136 está en `blocked` solo en esta rama**: al fusionar, conservar el `human_review` de `dev`.
- Repetir `bash harness/init.sh` en `dev` tras la fusión: con la comun nueva instalada, el KO de `f069_t15` desaparece.
- Queda sin seguimiento `progress/mutacion_F-143.json`. Ninguna feature versiona estos JSON: lo decide el líder.
- Siguen informativos H4 (una fila incompleta y el resto a 0 se aprueba y queda en `sin_lineas`) y H5 (el panel de sv9
  numera por `referencia_linea`), más O1.
- Fuera de alcance, para el humano: los 4 `except … session.rollback()` anteriores de `list_documents` (~723–833)
  tienen el mismo fallo latente que arregló `5a3c8f7e`. Propongo una feature aparte.
- Pendiente:
  - T13 (MANUAL 1, local con Azurite) y T14 (tras desplegar sv9 ⇒ sv4);
  - el push de `azure-apps` `b21f5ac`, que hace el humano.
