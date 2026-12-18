<!-- progress/review_F-133.md -->
Revisión de evidencias desde 8afdac3d (pasada 2) · delta `git diff 8afdac3d..e2ddba5e`, HEAD `e2ddba5e`

**Pasada principal** (completa, `dev...8afdac3d`, informe en `1961ca73`): APROBADO, con H1–H3 bajos y H4–H7
informativos, y la mutación pendiente. El detalle está en `git show 1961ca73:progress/review_F-133.md`.

## Veredicto: APROBADO

**Nivel de rigor:** `critico` (declarado). Exige fase RED, cobertura ≥ 90 % del nivel, mutación bloqueante con
cero supervivientes sin justificación aceptada por el humano, RM1–RM7 y las MANUAL listadas con su comando.

**Una condición antes del `done`:** la aceptación del humano de los 11 equivalentes tiene que constar **por
escrito en `progress/`**. Hoy `mutacion_F-133.md` los da como «pendientes de que los acepte el humano». El
coordinador me trasladó un «acepto» a las cuatro preguntas, pero no puedo dar por buena una aceptación que no
está en el repositorio. La anota el líder con su fecha. No hace falta otra pasada de review.

## Delta revisado (`8afdac3d..e2ddba5e`)

| Commit | Qué | Juicio |
|---|---|---|
| `b60fa7e4` H1 | 4 tests renombrados | OK, solo nombres; ninguna aserción cambia |
| `3e962e3a`, `6868b6e6`, `22bb997e` | `current.md` (H3) e informe con las evals | OK (abajo) |
| `315e823c`, `4208b3ad`, `b43e8633` | Tests que matan los supervivientes y demostraciones de los equivalentes | OK (abajo) |
| `b8ff146b`, `c9fdb5db`, `e2ddba5e` | Campaña, inventario, informe y `current.md` | OK |

**El delta no toca código de producción.** `git diff 8afdac3d..HEAD` solo cambia tests y `progress/`, así que lo
aprobado en la principal sigue intacto.

## C1 · `bash harness/init.sh` (worktree, 2026-12-18, tal cual) ⇒ **exit 0, en verde**

| Suite | Resultado |
|---|---|
| raíz | `3751 passed, 46 skipped` (1:06:23), con cobertura; `test_f059_r9_*` en verde |
| sv1 · sv2 · sv3 | `514 passed` · 631 · 1821 |
| sv4 · sv5 · sv6 · sv9 | `2771 passed` · 161 · `863 passed` · 1241 |
| comun | por caché (sin cambios desde mi relanzamiento sin caché de la principal: `1590 passed`) |

**Puertas:**
- `PUERTA COBERTURA`: 98,1 % (210/214).
- `PUERTA TAMAÑO`: OK. `PUERTA CARRIL` y `CAPA E2E`: N/A.
- `RUTAS SENSIBLES [evals]`: aviso; ver C4 ter.

**sv1 · `test_f048_r38`.** Ya no existe la junction `evals\inputs` del worktree. `test_f048_r39_captura.py` da
`20 passed` aislado y sv1 entera `514 passed` dentro de `init.sh`. El `evals\inputs` del checkout principal sigue
intacto (3 entradas): retirar la junction no lo vació.

**`test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (raíz) es intermitente por carga.** Hoy pasa en `init.sh` y
aislado 3 de 3 veces (unos 6 s cada una). El motivo de que falle a veces:
- El test da `timeout_s=3` a un `con_nieto.py`. En esos 3 s ese script tiene que arrancar un intérprete,
  lanzar el nieto y escribir `nieto.pid`.
- Con la máquina cargada (4 workers de mutación más las suites), arrancar el intérprete del venv en Windows
  supera esos 3 s. `taskkill` mata el árbol antes de que exista el fichero, y `read_text()` lanza
  `FileNotFoundError`, que es justo lo que vio el implementer.
- Es una carrera del test de `harness/e2e` (F-059) con el reloj, no un fallo del código: F-133 no lo toca.
- Propuesta de automejora, fuera de F-133: que el test espere a `nieto.pid` antes de contar el timeout, o que
  suba `timeout_s` a ~10 s.

## C4 bis · mutación (los puntos pendientes de la principal)

- [x] **Existe y es válida.** `progress/mutacion_F-133.md` y su `.json`: `fiable: true`, sin la cabecera «⚠ CAMPAÑA
  NO VÁLIDA» y con 0 «sin veredicto (base rota)».
  - Campaña completa: 201 generados, 97 candidatos (≤ tope 100 del nivel, uno por línea) y 97 evaluados.
  - Resultado: 73 muertos, 24 supervivientes, 0 timeouts.
  - Corrió la línea base en cada servicio y worker.
- [x] **Totales recalculados.** Cuadran con el JSON: 97 entradas, 73 `muerto` y 24 `superviviente`. «Tiempo
  total» 9541 s > 60 s, así que **no reejecuté la campaña entera**: recálculo, más RM1–RM7 y las reproducciones de
  abajo.
- [x] **RM1.** Midió `6868b6e6`. Entre ese commit y HEAD no cambia ningún fichero del alcance (solo tests y
  `progress/`), así que lo medido es lo que se aprueba.
- [x] **RM2.** Media por mutante 98,4 s × 97 = 9545 s ≈ total 9541 s. La juzgada con suite entera es 217,8 s y
  las líneas base van de 103 s (sv6) a 1321 s (sv4), con 4 workers y `-x`. No hay saltos de orden de magnitud.
- [x] **RM3.** Leí los 73 muertos uno a uno y ninguno es equivalente.
  - Los que podían parecerlo cambian algo que se ve: el `sum(2 …)` del log de `run_valuation_pipeline.py:397` lo
    caza `test_f133_pipeline_log_cuenta_las_sinteticas`.
  - Los `+`→`-` sobre cadenas de regex revientan al importar.
  - `if minutos:` cambia S8 con 0 minutos.
- [x] **Los 13 huecos reales están muertos con tests nuevos** (`315e823c`, `4208b3ad`). Lo comprobé con RM4: en una
  copia de sv6 en el scratchpad apliqué el n.º 1 (`pos >= 0` → `pos >= 1`) y
  `test_f133_t11_s5_s7_la_clave_al_principio_de_la_frase_dispara` cae (`2 failed`). Los tests nuevos comprueban lo
  que dicen: medianoche, mismo minuto, 0 m³ con motivo, motivo de S1, dedupe por rol con una segunda regla
  inyectada y descripción extendida en la red de código.
- [x] **RM5, los 11 equivalentes, revisados uno a uno de forma adversaria** (y uno reproducido):
  - `re.Match`, `ContextoLinea` y `ContratoLineContextDto` (pydantic), y `DerivedContratoLineRecord` y
    `DesignacionHormigon` (dataclasses): ninguno define `__bool__` ni `__len__`. Lo afirman las demostraciones
    ejecutables y lo confirmé en el código. Los únicos valores posibles son el objeto o `None`.
  - `bases=[(0, base)]`→`(1, base)`: `sinteticas_de_codigo` hace `for _, base in bases`, así que el índice no cuenta.
  - `partida_de`: solo llega `None` o el cierre de `_partida_para_nueva`.
  - **El n.º 11 (contenedores 0) es el único con razonamiento no trivial, y lo reproduje.**
    - En `calcular_contenedores_residuos` los explícitos exigen ≥ 1 y la resta también.
    - Con volumen > 0, `_elegir_tamano` devuelve 1 si cabe y, si no, `ceil(m3 / paquete)` ≥ 2. Nunca sale 0.
    - En la copia, con `if not cantidad:` aplicado, la suite entera de sv6 da `863 passed`.
  - Ninguno oculta un hueco: todos son pruebas de verdad sobre objetos que no pueden ser falsos.
- [x] **RM6.** N/A: no se quitó código defensivo, porque el delta no toca producción.
- [x] **RM7.** El orden que protege R11 / R33 es que `alinear_sinteticas` vaya **después** de
  `AsignadorPartidaResiduos.anotar`. En la copia puse `alinear` delante y la suite de sv6 se pone en rojo con un
  test de F-133 (`test_f133_pipeline_r11_s12_sigue_a_su_blanca_nunca_almacen`, `1 failed`). La feature ve ese orden
  por sí misma.
- [x] **Supervivientes:** 0 sin analizar; 13 muertos con test y 11 equivalentes con demostración. Su aceptación
  escrita por el humano es la condición de arriba.
- [x] **Inventario.** La fila de F-133 en `progress/inventario_mutacion_F-039.md` coincide con el informe (SHA,
  workers, 97/73/24, 9541,0 s).

Mis copias de sv6 viven solo en el scratchpad. El worktree queda limpio (`git status` vacío antes del commit de
este informe).

## C4 ter · evals de pago (aviso)

`progress/evals_F-133.md` existe en disco: lo excluye `.gitignore:46`, como a todos los informes de evals. Se
midió sobre `6868b6e6`, después del último commit que tocó rutas sensibles (`23dacd7a`), así que está fresco.

Da **ROJO**, igual que `dev`. Según `impl_F-133.md` §8, IA2, IA3, IA4 y el extremo a extremo salen idénticos caso a
caso al banco de F-137, y no hay ningún crítico nuevo. La exigencia es `aviso`, así que no bloquea; el motivo
queda escrito aquí. Se aceptó igual con F-137.

## C2 · C4 · C5

- [x] **`current.md` (H3 resuelto).** Parte del de `dev` con una sola entrada al día: S12 en `UD`, T11 hecha y
  las MANUAL T13–T15 con su comando exacto.
  - Queda una frase desactualizada: dice que `azure-apps` `9847547` está «local, sin push», y ya está en
    `origin/main` (lo mismo en `impl_F-133.md` §8). Es para el líder, no bloquea.
- [x] **C4.** Los tests nuevos son unitarios y sin red. Las MANUAL están listadas con su comando.
- [x] **C5.** T11 está hecha, aunque en `tasks.md` siga `[ ]`: se marca al cerrar, igual que T16, que hoy está en
  verde. T13–T15 son MANUAL y están pendientes. `features.json` sigue en `in_progress` y lo pasa el líder.

## Pendiente para cerrar (líder y humano)

1. Escribir en `progress/` la aceptación del humano de los 11 equivalentes, con fecha (condición del veredicto).
2. Marcar T11 y T16 en `tasks.md` y corregir lo de «sin push» de `azure-apps`.
3. T13 (local, Azurite), T14 (despliegue sv5 ⇒ sv6 ⇒ sv3 ⇒ sv4) y T15 (producción), del humano.
