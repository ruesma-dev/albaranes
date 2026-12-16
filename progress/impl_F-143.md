# F-143 · Informe del implementer (`critico`)

Rama `feature/F-143-lineas-incompletas-no-bloquean` (worktree), desde `787637d9`. Humano, 2026-12-15:
D1–D7 = (a); P2 = sí, la marca sale también en los aprobados; P1 fuera de alcance.

## Qué cambió

Una fila **incompleta** (Q = convertida o, si no hay, la del albarán, nula; o
`importe_calculado` nulo; un 0 no cuenta) **ya no impide aprobar** si queda alguna
completa:
- **sv4** la avisa en la ficha, en el listado y en el panel del alta, y pide
  confirmación al aprobar.
- **sv9** la deja fuera de la petición, con un aviso `linea_sin_cantidad_o_importe`
  en `avisos_json`.
- Con **todas** incompletas, sigue sin aprobarse: «Ninguna línea tiene cantidad e
  importe: no hay nada que llevar a Sigrid (líneas 1, 2)».
- `esta_valorado` en `manual`/`no_contract` ya no exige que todas las filas tengan
  importe: basta con que una tenga importe ≠ 0.

## Commits (rama, todos con Co-Authored-By)

| Commit | Contenido |
|---|---|
| `5e779a0e` | F-143 a `in_progress`; F-136 a `blocked` **solo en la rama**, para que init.sh admita una sola activa (precedente de F-133, `3ff4f080`; en `dev` sigue `human_review`). Nota en `progress/current.md`. |
| `c55d2bd2` | T1 · tests de caracterización del 60720 |
| `6054b374` | T2 · comun: `es_linea_incompleta`, `va_a_sigrid`, `falta_de_linea` |
| `3560b950` | T3 · comun: `esta_valorado` ignora los nulos |
| `4468949b` | T4 · sv9: validador (omitir y avisar) |
| `65aa7a4b` | T5 · sv9: avisos en todo resultado tras `leer_datos` |
| `81b6e838` | T6 · sv4: guarda de aprobar |
| `3c16d67d` | T7 · sv4: modelo y API de la ficha |
| `eeb21e2c` | T8 · sv4: listado, mensaje al aprobar, texto del panel |
| `2b321864` | T9 · sv4: plantilla de la ficha y `app.js` |
| `1ec5e75f` | T10 · ARCHITECTURE |
| `d3a37c70` | T11 · marca de la tarea |
| `315fb1b9` | T15 · tests de F-075 R9 adaptados a R3 |

**Ecosistema:** `azure-apps` commit `b21f5ac` («F-143: albaranes.md…»), en
`C:\Users\pgris\PycharmProjects\azure-apps\albaranes.md`. Va en un punto nuevo de
§10 y en una nota de §12. Se hizo `pull --rebase` antes («up to date», sin
conflicto). **Sin push**: `main` queda 7 commits por delante de `origin`; los otros
6 no son míos.

## Ficheros tocados (producción)

- **comun**:
  - `alta_sigrid.py`: `falta_de_linea`, `es_linea_incompleta`, `va_a_sigrid` y `FALTA_*`.
  - `valoracion.py`: `esta_valorado`.
- **sv9**:
  - `validador_alta.py`: `va_a_sigrid`, `_clave_peticion`, `lineas_sin_datos`, `avisos_lineas_sin_datos`.
  - `alta_sigrid_service.py`: `_Paso.avisos_sin_datos`, antepuestos en `_resultado`; la excepción también pasa por `_resultado`.
- **sv4**:
  - `review_models.py`:
    - textos de `LineasIncompletasError`;
    - `aviso_sin_sigrid`, `faltas_sin_sigrid`, `posiciones_sin_sigrid`, `posiciones_incompletas_de_filas`;
    - campos del detalle y de `DocumentListItem` (`lineas_sin_sigrid`, `confirmar_aprobar`).
  - `alta_sigrid_models.py`: `ResultadoAprobacion.lineas_sin_sigrid` y el texto de `linea_sin_cantidad_o_importe`.
  - `review_repository.py`: la guarda de aprobar; el listado numera como la ficha; nuevo `posiciones_sin_sigrid`, de solo lectura.
  - `review_service.py` y `app.py`: mensaje R12.
  - Plantillas:
    - `documents_list.html`: marca y confirmación;
    - `document_detail.html`: aviso, fila, marca y `data-aviso-sin-sigrid`.
  - `app.js`: `avisosAprobarVigentes` y `avisoAprobar`, con un solo `confirm`.
  - `styles.css`.
- **Documentación**: `docs/ARCHITECTURE.md` (3 puntos).
- **Tests nuevos**: `test_f143_comun.py` (31), `test_f143_alta.py` (22) y `test_f143_aprobar.py` + `test_f143_aviso.py` + `test_f143_js.py` (54).

## Decisiones de diseño y desviaciones (justificadas)

1. **`falta_de_linea` en comun** (no estaba en el design): un único texto de «qué
   falta» («sin importe», «sin cantidad», «sin cantidad ni importe»). Lo usan el
   `mensaje` del aviso de sv9 y el `title` de la marca de sv4, para que los dos no
   diverjan. `es_linea_incompleta` se apoya en ella.
2. **`posiciones_sin_sigrid(display_lines, faltas)`** recibe además `faltas`, para
   no recalcular. **`posiciones_incompletas_de_filas`** es nueva: numera desde filas
   de BBDD (listado y mensaje R12) con `orden_filas_ficha`, igual que la guarda.
3. **Singular** «(línea 1)» en el texto de R5 cuando hay una sola.
4. **Test de portal 200 con repo real, quitado.** SQLite en memoria no cruza los
   hilos de TestClient («no such table»). R7 queda cubierto a nivel de servicio,
   con el repo real, y del portal con un servicio falso.
5. Tests de otras features **adaptados a la regla nueva**, cada uno con un
   comentario F-143:
   - f053 comun y validador;
   - f053_t21b;
   - f065 f1/f2 y pasada2;
   - f078 y f106 (aprobar y fila);
   - f075 alta directa (R26);
   - f110 r8, que conserva su intención con Q = 0 y sin precio;
   - f053_t25 equivalentes (solo se re-indenta: la clave se movió a `_clave_peticion`);
   - f053_t18, al que se añade `posiciones_sin_sigrid` en el doble `_Repo`;
   - f077, f065_f3bis y f116 JS, solo los nombres de las funciones extraídas.
6. Al implementar T9, mi propio test R19 de la ficha buscaba la cadena
   `aviso-sin-sigrid`, que también aparece dentro del atributo
   `data-aviso-sin-sigrid`. Se afinó a `class="aviso-sin-sigrid"`.
7. **T12 (mutación)**: según `implementer.md`, se lanza en la **pasada de campaña**,
   tras el APPROVED del reviewer, relanzado por el líder. No se ha lanzado.
8. **Tests de F-075 R9 en sv4 y sv6.** La primera pasada de init.sh destapó tres
   que fijaban la regla que R3 sustituye a propósito:
   - `test_f075_ficha::…parcial_no_se_aprueba` y `…boton_aprobar_habilitado_o_no`;
   - en sv6, `test_f075_valoracion_directa::…r9_completa_esta_valorada_y_parcial_no` y `…pipeline_no_contract_parcial_no_queda_valorada`.

   Ahora lo parcial está «valorado» y solo «todas nulas» no lo está. **sv6: solo
   tests**, nada de producción. La spec no listaba estos tests entre los que había
   que adaptar.

## Fase RED (trazas reales)

Comando base de cada servicio (desde `services/<svc>`):
`PYTHONPATH="C:\Users\pgris\PycharmProjects\albaranes-F-143\services\albaranes-comun" ../../.venv/Scripts/python.exe -m pytest <tests> -q -p no:cacheprovider`.
Las trazas completas están en el scratchpad `f143/red/T2..T9.txt`; aquí van extractos literales.

**T2** (comun, `tests/test_f143_comun.py`):
```
E   ImportError: cannot import name 'es_linea_incompleta' from 'ruesma_comun.alta_sigrid'
1 error in 2.99s
```

**T3** (comun, `-k "f143 or f053"`):
```
FAILED tests/test_f053_comun.py::test_f053_r38_esta_valorado[manual-importes4-True]
FAILED tests/test_f143_comun.py::test_f143_caracterizacion_manual_con_un_nulo_esta_valorado
FAILED tests/test_f143_comun.py::test_f143_r3_esta_valorado_ignora_los_nulos[manual-importes0-True]
FAILED tests/test_f143_comun.py::test_f143_r3_esta_valorado_ignora_los_nulos[no_contract-importes1-True]
4 failed, 88 passed, 1433 deselected in 87.86s
```

**T4** (sv9, `tests/test_f143_alta.py tests/test_f053_validador.py`). Primero, error de import:
```
E   ImportError: cannot import name 'avisos_lineas_sin_datos' from 'domain.services.validador_alta'
```
Con el import ya existente, en rojo:
```
FAILED tests/test_f143_alta.py::test_f143_r13_q_nula_con_importe_se_omite_y_no_da_cantidad_no_valida
E       AssertionError: assert ['1', '3'] == ['1']
```

**T5** (sv9, `tests/test_f143_alta.py -k r14`):
```
FAILED tests/test_f143_alta.py::test_f143_r14_60720_omite_la_sintetica_y_lo_apunta
FAILED tests/test_f143_alta.py::test_f143_r14_va_delante_de_los_avisos_de_sigrid_api
FAILED tests/test_f143_alta.py::test_f143_r14_en_real_queda_en_el_registrado   (y 3 más de r14)
E       AssertionError: assert () == ({'codigo': '...in importe'},)
  Right contains one more item: {'codigo': 'linea_sin_cantidad_o_importe', 'referencia_linea': '3', 'mensaje': 'sin importe'}
```

**T6** (sv4, `tests/test_f143_aprobar.py` y los tests f065/f078/f106 afectados):
```
E           domain.models.review_models.LineasIncompletasError: Líneas sin cantidad o importe: 3
E       AssertionError: assert 'Líneas sin c...orte: 1, 2, 3' == 'Ninguna líne...neas 1, 2, 3)'
E       AssertionError: assert 'Ninguna+l%C3%ADnea+tiene+cantidad+e+importe' in '/documents?approved=pending&message=L%C3%ADneas+sin+cantidad+o+importe%3A+1%2C+2%2C+3'
```

**T7** (sv4, `tests/test_f143_aviso.py`):
```
E   ImportError: cannot import name 'aviso_sin_sigrid' from 'domain.models.review_models'
```

**T8** (sv4, `tests/test_f143_aviso.py -k "r11 or r12 or r17 or r19"`):
```
E   AttributeError: 'DocumentListItem' object has no attribute 'lineas_sin_sigrid'
E   AttributeError: 'AlbaranReviewRepository' object has no attribute 'posiciones_sin_sigrid'
E   AttributeError: 'ResultadoAprobacion' object has no attribute 'lineas_sin_sigrid'
E   TypeError: ResultadoAprobacion.__init__() got an unexpected keyword argument 'lineas_sin_sigrid'
```
Más dos fallos de la plantilla del listado: falta el span de la marca y falta `data-confirmar`.

**T9** (sv4, `tests/test_f143_js.py tests/test_f143_aviso.py`, con la plantilla y `app.js` de antes):
```
E       AssertionError: assert [] == ['Líneas sin ... igualmente?']          (test_f143_js.py:59, :75, :119)
E       AssertionError: assert ['La suma de ... igualmente?'] == ['La suma de ... igualmente?']  (:95, :108)
E       assert 'class="aviso-sin-sigrid"' in '<!-- templates/document_detail.html -->...'
E       assert 'data-aviso-sin-sigrid=""' in '<!-- templates/document_detail.html -->...'
```

Todas pasan a verde tras su tarea; los resultados están en «Evidencias».

## Salida de `bash harness/init.sh`

Comando: `PYTHONPATH=…\albaranes-F-143\services\albaranes-comun bash harness/init.sh` (worktree; la máquina
iba muy cargada: la suite raíz tardó 4 h 43 min).

**Pasada 1** (tras T11):
- Raíz verde: 3751 passed, 46 skipped.
- sv4 y sv6 en rojo por los tests de F-075 R9 (Desviaciones 8). Corregidos en el último commit.

**Pasada 2** (final, HEAD `315fb1b9`):
- `[OK]` sv1–sv6 y comun:
  - sv4: 2617 passed;
  - sv6: 706 passed;
  - comun: verde.
- `[KO]` raíz. Con `-x` se paró en `tests/test_mutacion_prueba_de_verdad.py::test_C_regresion_el_escenario_del_bytecode_aguanta_la_variable_puesta`: «TIMEOUT tras 258 s… No es un rojo: no llegó a dar veredicto» (el pytest anidado tardó 24 min). Lanzado aparte: `1 passed in 16.84s`. En la pasada 1, la raíz entera estaba en verde y entre medias solo cambiaron tests de sv4 y sv6.
- `[KO]` sv9: `test_f069_t15_supervivientes.py::test_f069_t15_script_arranca_fuera_de_sv9…`, «ImportError: cannot import name 'falta_de_linea' from 'ruesma_comun.alta_sigrid' (C:\…\albaranes\services\albaranes-comun\…)». Es un KO del entorno del worktree: el subproceso con env vacío carga el comun del repo principal. Mismo precedente aceptado en F-106, F-053 y F-062. sv9 completo con ese test deseleccionado: **1240 passed** (tras T7; T8 y T9 no tocan sv9). Con el comun de la rama instalado, desaparece.
- `PUERTA COBERTURA`: 95.8 % de 120 líneas cambiadas cubiertas (115/120, umbral 90 %, nivel `critico`).
- `PUERTA CARRIL`: N/A (nivel `critico`).
- `CAPA E2E`: N/A (ningún servicio declara el bloque e2e).
- `PUERTA TAMAÑO`: OK.
- Aviso: F-143 sin `spec_aprobada` en features.json. Lo anota el líder (la aprobó el humano el 2026-12-15).

## Pendiente (MANUAL y fuera de alcance)

- **T12 · Mutación `critico`**: queda para la pasada de campaña (tras el APPROVED; la relanza el líder).
- **T13 · MANUAL 1** (líder, local con Azurite, design §10): aviso, confirmación, aprobado y alta `simulado` con el aviso. **No ejecutado.**
- **T14 · MANUAL 2** (humano, tras desplegar sv9 ⇒ sv4, solo lectura en producción). **No ejecutado.**
- **Despliegue**: sv9 → sv4. comun entra en las dos imágenes.
- **Push**: no se ha hecho ninguno.
  - Rama del monorepo: lista para que el humano haga push o merge.
  - `azure-apps`: `b21f5ac`, push del humano (`pull` y después `push`).
- **F-136** está en `blocked` solo en esta rama. Al integrar, se conserva el estado de `dev` (`human_review`).
- **Fuera de alcance**: P1, la revaloración de aprobados, en F-145.

## Evidencias

| Evidencia | Valor real |
|---|---|
| Tests F-143 | 107 passed: comun 31, sv9 22, sv4 54 (incluye 8 con node) |
| Suites por servicio | sv4 2617 passed (375 s, en solitario) · sv6 706 · sv9 1240 + 1 KO de entorno · raíz 3751 + 46 skipped (pasada 1) |
| Cobertura de líneas cambiadas | **95.8 %** (115/120), `PUERTA COBERTURA` |
| Mutación | **No lanzada**: pasada de campaña tras el APPROVED (T12) |
| Tiempo de la suite | raíz 16995 s con la máquina sobresuscrita; sv4 375,65 s; sv9 80 s; sv6 25,8 s |
| Capa e2e | `CAPA E2E: N/A` |
