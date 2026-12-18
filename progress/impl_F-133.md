<!-- progress/impl_F-133.md -->
# F-133 · Informe del implementer (2026-12-15, segunda pasada; 2026-12-17, merge de dev y T8)

Rama `feature/F-133-sin-contrato-lineas-a-sigrid`, worktree `../albaranes-F-133`. Rigor `critico`.
Suites con `PYTHONPATH=C:\Users\pgris\PycharmProjects\albaranes-F-133\services\albaranes-comun`.
`features.json`: F-133 `in_progress` (implementación en paralelo con F-137, F-141, F-142 y F-143, humano 2026-12-15;
`init.sh` no se quejó de varias activas en esta rama, así que no se tocó el estado de ninguna otra).

## 0. Qué queda y por qué

- **Merge de `dev` (2026-12-17, `23dacd7a`)**, con F-137, F-141, F-142 y F-143 en `done`. Conflictos: el docstring
  de `valoracion_directa.py` (lo de F-133 más el párrafo de F-143), la regla 25 de `ARCHITECTURE.md` (el bullet de
  F-133, con la regla de F-143 para aprobar escrita entera), `BACKLOG.md` (regenerado) y `progress/current.md`: en
  `dev` quedó **vacío** desde el merge de F-141 (`bac36903`, 667 líneas borradas, parece un accidente al resolver);
  aquí se conserva el de la rama. **Para el líder**: revisar `current.md` de `dev`. `features.json`: F-133
  `in_progress`, F-136 `blocked`, el resto como en `dev`. comun sin tocar por F-133 (sigue la 0.15.0 de `dev`).
- **T8 hecha** (`d0237b0a`), caracterización sin código: §1 y §6.
- **Tras la review APROBADA** (2026-12-17): H1, renombrados los 4 tests reescritos de F-075/F-115 a `test_f133_r6_…`,
  `test_f133_r6_r14_…` (sv6) y `test_f133_r1_…` (sv3), sin tocar aserciones (`b60fa7e4`; sv6 `29 passed`, sv3 `15
  passed`). H3, `current.md` parte del de `dev` (vacío) con una entrada al día de F-133 (`3e962e3a`). T11 espera a
  que terminen las evals de pago (junction `evals\inputs`).
- **T11 (mutación)**: hecha (§8, §9); 11 equivalentes pendientes de que los acepte el humano.
- **T13–T15**: MANUAL (§8). **T16**: `init.sh`, §7.

## 1. Tareas

| Tarea | Estado | Commit |
|---|---|---|
| T0–T7 | hechas (pasada anterior; detalle en el historial de este fichero, `git log`) | `80a514fd`…`42000698` |
| T8 R21, R28 y R29 con la regla de F-143 (caracterización) | [x] | `f1a3c408`, `d0237b0a` |
| T9 sv4 R27 (sin fila con importe ≠ 0 no hay valorado) | [x] | `9c406eb0` |
| T20 sv4 R38 (`partida_para_nueva`, `partida_de`) | [x] | `aceabbe8` |
| T17 sv6 extracción de `sinteticas_de_codigo` | [x] | `65833740` |
| T21 sv5 R35 (H1: `contexto_linea` en el sobre) | [x] | `68554612` |
| T22 sv6 `sinteticas_sin_contrato` (S1, S3, S5–S9, red de código, S12) | [x] | `41c7aec5` |
| T18 sv6 directa con sintéticas (R32, R33, R36, R9, R13, R31, R10) | [x] | `e73ff50a` |
| T19 sv6 R34 y R17 con sintéticas (caracterización) | [x] | `6cf34de1` |
| T10 docs (ARCHITECTURE 11/20/25, sv4.md, sv5.md) | [x] | `a23ad0fb` |
| T12 azure-apps `albaranes.md` §12 | [x] | `3f059e11` (azure-apps `9847547`) |
| T11 mutación · T13–T15 MANUAL · T16 init.sh | pendientes / §7 | — |

## 2. Ficheros tocados (esta pasada)

- **sv4**: `domain/models/review_models.py` (`hay_importe_valorado`, `EPSILON_IMPORTE`, `importe_valorado`),
  `infrastructure/database/review_repository.py` (`sql_valorado_documento`, `total_valorado` del listado,
  `add_conciliacion_for_merge_line(partida_de=…)`), `domain/services/partidas_ficha.py` (`partida_para_nueva`),
  `application/services/review_service.py` (`_partida_para_nueva`). Tests: `test_f133_ficha.py` (+11).
- **sv5**: `application/pipelines/value_albaran_pipeline.py` (`_raw_albaran_line_to_dict`). Tests nuevos:
  `test_f133_sobre_no_contract.py` (6).
- **sv6**: `application/services/valuation_builder.py` (extracción, sin cambio), `sinteticas_sin_contrato.py`
  (nuevo), `valoracion_directa.py` (`construir`, `_sintetica`, `alinear_sinteticas`,
  `MOTIVO_SINTETICA_SIN_CONTRATO`), `application/pipelines/run_valuation_pipeline.py` (`_persistir_directa`: alinear
  y log). Tests: `test_f133_sinteticas_sin_contrato.py` (60), `test_f133_sinteticas.py` (17),
  `test_f133_reaplicar.py` (+3), comentario en `test_f075_valoracion_directa.py::test_f075_r7_*`.
- **Docs**: `docs/ARCHITECTURE.md`, `services/albaranes-front/sv4.md`, `services/albaran-valoracion-api/sv5.md`.
- **azure-apps**: `albaranes.md` §12 (solo ese fichero; `git pull --rebase` antes: al día, sin conflicto).
- `harness/features.json` (`in_progress`), `specs/.../tasks.md` (marcas), `progress/current.md`.

## 3. Decisiones de diseño (esta pasada)

1. **R27**: la regla vive en `hay_importe_valorado` (sv4, dominio) con el mismo épsilon que `esta_valorado`
   (1e-9; comun no se toca). Mandan las filas, no la cabecera: un `total_valorado` sin ninguna fila con importe ≠ 0
   que lo respalde no se pinta ni suma (test con total 7 y filas nulas). Afecta a ficha, bandeja (columna, orden,
   filtro), «Importe pendiente», Obras y Proveedores (todos usan `sql_valorado_documento`).
2. **R38**: `codigo_partida_albaran` de la fila creada en `nueva` guarda la **leída** y `codigo_partida_final` y la
   derivada la de la lista (como hace sv6 con F-076/F-117: la leída queda como rastro). En `contract_line` no cambia
   nada. La lista de la obra se pide solo si la blanca trae partida.
3. **T22, reglas**: base = blanca con `rol_linea` nulo o `base`; texto leído = `descripcion_extendida` + `descripcion`
   normalizados; negación = «SIN»/«NO» antes de la clave **en la misma frase** (separadores `. ; , \n`). S8: el
   declarado manda (también 0); con horas, regex de «INICIO … DESCARGA hh:mm» y «FIN … DESCARGA hh:mm» (`:`, `.` o
   `H`), cruce de medianoche suma un día; con 0 min se emite igual (como M6). S9 sin cantidad leída ⇒
   `cantidad_override` nulo (fila sin cantidad, F-143). Textos: S1/S3 los de IA3; S5 «INCREMENTO POR FIBRA»; S7
   «INCREMENTO POR {ADITIVO}» (sin tilde: HIDROFUGO). Orden por base: S1, red de código, S3, S5, S6, S7, S8, S9; S12.
4. **T18**: `alinear_sinteticas` tras `AsignadorPartidaResiduos.anotar`: un residuo sin capítulo pasa de almacén a
   `no_action` y su S12 lo sigue (si no, la S12 quedaba en almacén, contra F-111 / R11). Partida de la derivada de la
   sintética = final de su blanca. `ia_reasoning` de la sintética = `razon_corta` del DTO (determinista).
5. **S12 y su unidad** (cerrado, humano 2026-12-16): S12 va en **`UD`** y categoría `count` (su cantidad son
   contenedores; con contrato también va en `UD`), aunque la blanca venga en `M3` o `TN`; la blanca no cambia.
   `UNIDAD_CONTENEDORES` en `valoracion_directa._sintetica`; R33 y design §4 enmendados. RED:
   `tests/test_f133_sinteticas.py -k s12_va_en_ud` ⇒ `AssertionError: assert ('M3', 'M3') == ('UD', 'UD')`,
   `1 failed`; GREEN: sv6 `816 passed in 18.27s`, `tests/test_f133_*.py` `110 passed in 4.69s`.

## 4. Desviaciones (justificadas)

1. Commits de esta pasada: un commit por tarea, en el orden del líder (T9, T20, T17, T21, T22, T18, T19, T10, T12).
   Los arreglos de orden de imports (ruff I001) de los tests de T9/T22 entraron en el commit de la tarea siguiente.
2. T17 «731 hoy»: la suite de sv6 daba **735** antes y después de la extracción (medido con `git stash`).
3. `test_f075_valoracion_directa.py::test_f075_r7_sin_sinteticas_ni_ia` no se reescribe: su sobre no tiene familia y
   no dispara ninguna; se le añade un comentario que cita R32 (tasks.md: «si su fixture las dispara»).
4. RED de T22: primero se lanzó sin módulo (ImportError); para que la RED fuese por comportamiento se puso un stub
   que devolvía `[]` y se relanzó (traza abajo). El stub no se commiteó.

## 5. Fase RED (comandos y salidas reales, antes del código)

Pasada anterior (comandos completos en el historial del fichero, commit `cf6b696c`):
- **R6 (sv6)** `tests/test_f133_directa_sin_importes.py` ⇒ `8 failed, 17 passed`; `assert False is True`
  (`aplica` sin importes), `assert None == 'valoracion_directa_albaran'` (se guardaba la cabecera vacía).
- **R1 (sv3)** `tests/test_f133_disparo.py` ⇒ `5 failed, 12 passed`; `assert [] == [('25113baf-…', None, False)]`,
  `'PersistAlbaranPipeline' object has no attribute '_lineas_leidas_safely'`.
- **R18, R24, R26 (sv4)** `tests/test_f133_ficha.py` ⇒ `4 failed, 4 passed`; `assert None is not None`
  (`bulk-copy-btn` sin valoración), `data-trae-importes="1"`.
- **R22 (sv4)** `-k "r22 or r23"` ⇒ `2 failed, 3 passed`; `{"detail":"El documento no tiene contrato seleccionado…"}`,
  `assert 409 == 200`.
- **R24, R25 (sv4 JS)** `tests/test_f133_js.py` ⇒ `5 failed, 2 passed`; `function motivoNoValorar(codigo, traeImportes)`.

Esta pasada (desde el directorio de cada servicio: `../../.venv/Scripts/python -m pytest -q -p no:cacheprovider …`):

**R27 (sv4)** — `tests/test_f133_ficha.py -k r27`
```
E       AssertionError: assert 0.0 is None   (DocumentDetailPayload.importe_valorado, filas nulas)
E       'Valorado:' is contained here:   · Valorado: <strong>0,00 €</strong>
E       assert (0.0 is None)                 (sql_valorado_documento, filas nulas)
E       AssertionError: assert 0.0 is None   (DocumentListItem.total_valorado)
E       AssertionError: assert (7.0 == 0.0)  (ObraResumenItem.importe, cabecera sin filas que la respalden)
6 failed, 1 passed, 15 deselected in 12.26s
```
**R38 (sv4)** — `tests/test_f133_ficha.py -k r38`
```
E       ImportError: cannot import name 'partida_para_nueva' from 'domain.services.partidas_ficha'
E       AssertionError: assert ('CD.02.15', ...', 'CD.02.15') == ('02.15', 'CD.02.15', '02.15')
FAILED tests/test_f133_ficha.py::test_f133_r38_partida_para_nueva_pura - Impo...
FAILED tests/test_f133_ficha.py::test_f133_r38_nueva_con_lista_de_la_obra - A...
2 failed, 2 passed, 22 deselected in 12.00s
```
**R35 (sv5)** — `tests/test_f133_sobre_no_contract.py`
```
E       KeyError: 'contexto_linea'
FAILED tests/test_f133_sobre_no_contract.py::test_f133_r35_contexto_linea_deserializado
FAILED tests/test_f133_sobre_no_contract.py::test_f133_r35_pipeline_sin_prefiltro_lo_lleva
5 failed, 1 passed in 2.08s
```
**R32, R37 (sv6, T22)** — `tests/test_f133_sinteticas_sin_contrato.py` (stub que devolvía `[]`)
```
E       ValueError: not enough values to unpack (expected 1, got 0)      (×22)
E       AssertionError: assert [] == ['INCREMENTO ... EN HORMIGÓN']
34 failed, 26 passed in 2.73s
```
(los 26 que pasaban son los «no dispara», que con `[]` pasan por construcción.)
**R32, R33, R36, R9, R31, R10 (sv6, T18)** — `tests/test_f133_sinteticas.py` (con la constante ya definida)
```
E       ValueError: not enough values to unpack (expected 1, got 0)      (×10)
E       assert 2 == (2 + 6)
E       assert set() == {0.0}
FAILED tests/test_f133_sinteticas.py::test_f133_r32_r33_hormigon_sin_importes
FAILED tests/test_f133_sinteticas.py::test_f133_pipeline_r11_s12_sigue_a_su_blanca_nunca_almacen
16 failed, 1 passed in 3.42s
```
R17, R34 (T19) y R30 (T17) son caracterización: pasan a la primera, sin código (como dice tasks.md).

## 6. Fase GREEN (salidas reales tras el código)

- sv4 T9: `tests/test_f133_ficha.py tests/test_f075_bandeja.py tests/test_f075_vistas.py tests/test_f075_ficha.py`
  ⇒ `81 passed in 60.09s`. T20: `test_f133_ficha.py test_f098_ficha_partida.py test_f098_lista_sv4.py
  test_f098_combo_js.py test_f051_almacen_front.py` ⇒ `203 passed in 94.55s`.
- sv4 suite entera tras T9 (con `-x`): `1 failed, 647 passed` — el fallo
  (`test_f053_t19_cerrojo.py::test_f053_r26_…`, lee el fuente del repositorio) se debió a que edité
  `review_repository.py` con la suite corriendo; aislado, con y sin el cambio: `1 passed`. Suite completa en `init.sh`.
- sv6 T17: suite entera `735 passed` antes y después. T22: `60 passed in 2.86s`. T18: suite entera
  `812 passed in 27.38s`; verificación de T18 `185 passed in 11.49s`. T19: `test_f133_reaplicar.py
  test_f106_reaplicar.py` ⇒ `33 passed in 7.58s`.
- sv5 T21: verificación `34 passed in 5.11s`; suite entera `155 passed in 37.94s`.
- Tras el merge de `dev` (2026-12-17): sv6 `841 passed in 55.57s`, sv5 `161 passed in 24.89s`.
- T8 (caracterización con F-143, sin RED: pasan sin código de F-133; dos ajustes de fixture al escribirlos: las
  filas se completan con `update_line_conciliacion` para que cuadren, y «guardar y aprobar» manda la cabecera sin
  contrato, si no salta `ValoracionDeOtroContratoError` de F-115). Directa con 701 y 703 completadas, 702 sin importe
  y una S12 sin cantidad a 0: `posiciones_sin_sigrid` ⇒ `[2, 4]`; aprobar del listado y «guardar y aprobar» ⇒
  aprobado, alta pedida, `lineas_sin_sigrid == (2, 4)`; sin ninguna con importe ⇒ `AlbaranSinValorarError` sin
  cambios; `va_a_sigrid` (la de sv9) ⇒ solo 11 y 13. Verificación: `test_f133_ficha.py test_f065_f1_aprobar.py
  test_f106_aprobar.py test_f143_aprobar.py test_f143_aviso.py test_f143_js.py` ⇒ `130 passed in 92.88s`; sv9
  `test_f143_alta.py test_f075_alta_directa.py` ⇒ `25 passed`; comun `test_f143_comun.py` ⇒ `31 passed`.

## 7. `bash harness/init.sh` (2026-12-17, tras el merge de `dev` y T8, HEAD `d0237b0a`)

`PYTHONPATH=…\albaranes-comun bash harness/init.sh` ⇒ **exit 0, en verde**. Raíz `3751 passed, 46 skipped in
3719.66s`; sv1 514, sv2 631, sv3 1821, sv4 `2770 passed in 951.80s`, sv5 161, sv6 841, sv9 1241, comun `1590 passed,
5 skipped`; activa: `['F-133']`. `PUERTA COBERTURA: 98.1% de 214 líneas cambiadas cubiertas (210/214, … nivel
critico; diff desde 1517b4600f)`; `PUERTA TAMAÑO: … impl 206/220`; `PUERTA CARRIL: N/A`; `CAPA E2E: N/A`. **Aviso**
`PUERTA RUTAS SENSIBLES [evals]`: falta `progress/evals_F-133.md` (evals de pago: las lanza el coordinador, §8).
**2026-12-18, tras T11 (HEAD `c9fdb5db`)**: exit 1 solo por `tests/test_f059_ejecucion.py::test_f059_r9_…` de la raíz
(`FileNotFoundError … nieto.pid`, el mismo fallo de carga de la pasada del 15-12); relanzado aparte: `98 passed`. sv3
`1821`, sv4 `2771`, sv6 `863` en verde; sv1, sv2, sv5, sv9 y comun por caché; cobertura 98,1 % (210/214). Sin la
junction `evals\inputs`, `test_f048_r39_captura.py` de sv1 (con `test_f048_r38_…`) ⇒ `20 passed`.

## 8. MANUAL y externas pendientes (no ejecutadas)

- **T11 (mutación, hecha 2026-12-18)**: `progress/mutacion_F-133.md`. Falta solo la **aceptación escrita del humano** de
  los 11 equivalentes (lista en el propio informe).
- **T12 (azure-apps)**: commit `9847547` local en `C:\Users\pgris\PycharmProjects\azure-apps`, **sin push**. Para el
  humano: `git -C C:\Users\pgris\PycharmProjects\azure-apps pull` y después `git -C … push`.
- **T13 (líder + humano, local con Azurite, `infra/docs/levantar-pipeline-local.md`)**: un albarán sin contrato y sin
  importes ⇒ una fila por blanca sin importe y el botón; aprobar avisa y no bloquea (F-143); al elegir contrato las
  no tocadas se sustituyen; `HA-25/F/12/XC2/F/P` con horas y fecha ⇒ S1, S2, S3, S4, S8 y S10 a 0 y a revisión;
  residuos con LER y 6 m³ ⇒ S12 con 1 contenedor; partida `02.14` en obra con `02.14n` ⇒ `02.14n` (directa y botón).
- **T14 (humano)**: desde `infra/`: `.\deploy.ps1 -Only sv5`, `.\check_deploy.ps1`; luego `-Only sv6`, `-Only sv3` y
  `-Only sv4`, uno a uno (F-143 ya está en `dev`). Vuelta atrás: imágenes anteriores en orden inverso.
- **Evals de pago (hechas, 2026-12-17, las lanzó el coordinador)** ⇒ `progress/evals_F-133.md` (sin versionar).
  Frente al banco completo de F-137 (16-12, mismos modelos y casos, sin F-133): IA2, IA3, IA4 y extremo a extremo
  **idénticos caso a caso** (críticos 0, 124, 27 y 253); IA1 38 frente a 38 (GEN-002 de 5 a 6, RES-012 de 1 a 0:
  ruido de la extracción, que F-133 no toca). **Ningún crítico nuevo.** Veredicto ROJO, el mismo que da `dev` (la
  puerta exige VERDE y `dev` no lo cumple), como se aceptó con F-137.
- **T15 (humano, producción)**: «Valorar ahora» sin contrato en `70fe966a-…` y `25113baf-…`.

## 9. Evidencias

| Evidencia | Valor |
|---|---|
| Tests nuevos de F-133 | sv6 110 (directa 25, reaplicar 7, sinteticas 18, sin_contrato 60), sv3 17, sv4 38 (ficha 31 + JS 7), sv5 6 |
| Suites completas (2026-12-17) | raíz 3751, sv4 2770, sv5 161, sv6 841, sv9 1241, comun 1590: todo en verde |
| Cobertura de líneas cambiadas | 98,1 % (210/214), `PUERTA COBERTURA` |
| Mutación | 97 evaluados (completa, 201 generados), 73 muertos, 24 supervivientes: 13 muertos con tests nuevos y 11 equivalentes por aceptar (`progress/mutacion_F-133.md`) |
| Tiempo de la suite | raíz 1:01:59, sv4 15:51, sv5 0:55, sv6 0:48 |
| Capa e2e | N/A: todos los requisitos son `(capa: unit)` |
