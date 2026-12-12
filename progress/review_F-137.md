<!-- progress/review_F-137.md -->
Revisión completa (pasada 1), diff `7d64c443...82b2d74e` (merge-base con `dev` .. HEAD de la rama).

# F-137 · Review: obras VAR y de postventa

- **Veredicto: APPROVED** (el código; desplegar sigue condicionado por R19, ver «Condiciones»).
- **Nivel de rigor:** `critico`, declarado en `features.json`. Exige fase RED, cobertura ≥ 90 % de lo cambiado, mutación
  con cero supervivientes salvo justificación aceptada por el humano, RM1–RM7. Capa e2e: informativa (N/A, sin bloque e2e).
- **`rigor.local.json`:** el diff no lo toca.

## C1 — Arnés completo y en verde
- [x] `ARNES_SIN_CACHE=1 bash harness/init.sh` ejecutado por mí en el worktree, con `PYTHONPATH` al comun de la rama
  (los `.venv` son *junctions* al árbol principal): **ENTORNO LISTO**, exit 0. Raíz `3751 passed, 46 skipped`; sv1 514,
  sv2 629, sv3 1621, sv4 2562, sv5 149, sv6 723, sv9 1219, comun `1588 passed, 5 skipped`. Única feature activa: F-137.

## C2 — Estado coherente
- [x] Una sola activa (F-137 `in_review`; F-136 y F-134 `blocked`). Rama `feature/F-137-obra-var-postventa-partida`.
- [x] `current.md` describe la sesión, pero **su primer párrafo está viejo** (implementer «T15 BLOQUEADA», HEAD
  `6fc7b2a2`) y el segundo aún dice «D1 revisada pendiente de confirmar» y «P1–P3 sin contestar». Observación O4.

## C3 — Arquitectura y convenciones
- [x] Hexagonal: la búsqueda es una función pura en `ruesma_comun/sigrid/postventa.py` (sin red ni BBDD); sv6 solo elige
  el resolver en `application/services/normalizador_partidas.py`. La lógica compartida vive en comun, no copiada.
- [x] Primera línea con la ruta en los 7 ficheros nuevos; sin `print`/`breakpoint`; `ruff check` limpio en los cambiados.
- [x] Sin secretos. Literales `VAR`/`POSTV2` solo en `obras/codigo.py` (F-070 R5): los tests usan las constantes.
- [x] Reglas de `ARCHITECTURE.md`: regla 6 (sv3 no escribe la decisión en `codigo_imputacion`), F-076/F-117 intactas
  (`partidas.py` sin tocar), «sin partida es almacén» igual. Solo los ficheros previstos en design §3.
- [x] C3 bis: N/A, no entra ningún documento externo. C3 ter: la spec cita al humano con fecha (2026-12-11/12) y origen.
- [x] C3 quater: N/A justificado. Design §9 dice que no cruza la frontera, y lo confirmo en el diff: sin endpoints,
  tablas, variables ni mensajes; sv9 manda el mismo campo. `azure-apps` no se toca.

## C4 — Verificación real
- [x] Cada requisito con test trazable y en verde (tabla abajo). R16–R19 son MANUAL.
- [x] Los unit tests no tocan red ni BBDD: listas sintéticas, `PuertoFalso` de F-076 sin cambios. Ningún doble nuevo.
- [x] MANUAL: T11–T14 en `current.md`, con comando exacto en `tasks.md` T11–T14 (y design §6).

## C4 bis — El rigor se cumple
- [x] Fase RED con salida real para R1–R6 (T6, 20 FAILED), R8–R10 (T2, ImportError/ModuleNotFoundError y 81 FAILED) y
  R11–R12 (T3, 7 FAILED con los `AssertionError`). Caracterización declarada como tal: R3, R5, R7 parcial, R13–R15.
- [x] Cobertura: `PUERTA COBERTURA` 100 % (51/51) en mi ejecución.
- [x] Mutación: `progress/mutacion_F-137.md`, 22 generados, 15 evaluados (uno por línea, campaña completa ≤ tope 100),
  13 muertos, 2 supervivientes con análisis completado, 0 timeouts, «Sin veredicto (base rota)» 0, sin «⚠ CAMPAÑA NO VÁLIDA».
  **Recalculado por mí** con `harness.alcance` y `generar_mutantes`: 6 ficheros, 185 líneas, **22 mutantes** (1/0/0/1/0/20),
  15 líneas con mutante. Coincide. Los dos supervivientes existen con el mismo operador (`veracidad`) y texto:
  `:74 if encaje is None:` ⇒ `if not encaje:`, y `:122 if clave is None:` ⇒ `if not clave:`.
- [x] Muertos: «Tiempo total» 766,2 s > 60 s, así que la campaña no se reejecuta (lo dice la regla). Me quedo en
  el recálculo puro y RM1–RM6.
- [x] Sin mutantes (los tres `__init__.py`), con la **prueba de control** de `generar_mutantes` sobre el fichero
  entero, sin exclusión: dan 0 igualmente (solo docstring, imports, `__all__` y la cadena de versión). El generador funciona: sobre
  `normalizador_partidas.py`, `codigo.py` y `postventa.py` da 57, 20 y 20. El cero es legítimo.
- [x] **RM1:** SHA medido `1153b16d` (T7), no HEAD. De `1153b16d..HEAD` solo cambian tests, `progress/`, `tasks.md`,
  `features.json` y `BACKLOG.md`. Ningún fichero de producción del alcance cambia, así que la campaña sigue valiendo.
- [x] **RM2:** media 51,1 s frente a bases de 63–213 s (ratio ~0,25–0,8, sin salto de orden de magnitud; con 13 de 15
  muertos y `-x` es lo esperable). 15 × 51,1 = 766 s = «Tiempo total». Coherente.
- [x] **RM3:** ningún mutante equivalente sale muerto. Los dos equivalentes son los dos supervivientes.
- [x] **RM5 (critico, muestra de uno):** reproduje el de `:122` en una copia de comun en mi scratchpad (`git archive`,
  sin tocar el árbol): con `if not clave:`, `test_f137_postventa + t8_equivalentes + f117 + f076` dan
  **`303 passed`**, así que sobrevive. Con `if clave is not None:`, en cambio, `test_f137_postventa` da **25 failed**:
  la suite sí ve esa línea. La equivalencia es correcta: `clave_obra_reparada` devuelve `None` o `zfill(4)`+letra opcional, de
  4 o 5 caracteres, nunca `""`. La de `:74` también lo es, porque un `re.Match` siempre es verdadero.
- [x] **RM6:** no se quitó ninguna guarda; las dos siguen en el código.
- [x] **RM7:** N/A justificado. El requisito central (R9) es el orden de pasos dentro de una función pura, no el orden
  entre llamadas a colaboradores distintos (ERP, escritura, subida).
- [x] Supervivientes con análisis completo (ninguno en `PENDIENTE`). **Falta la aceptación escrita del humano**, que
  en `critico` es obligatoria para los 2 equivalentes. No es un defecto del código: la demostración existe y la reproduje. Por eso
  queda como **condición para pasar a `done`**, como en F-100 (O1).
- [x] Sección «Evidencias» con los cuatro números y la fila de capa e2e. Le falta el nº de workers, que sí trae el informe de mutación (4).
- [x] Capa e2e: N/A (`CAPA E2E: N/A`, ningún servicio declara el bloque e2e; sin requisitos `(capa: e2e)`).

## C4 ter — Rutas sensibles (exigencia `aviso`)
- [x] La puerta avisa: faltan los evals de `prompts.yaml` y `normalizador_partidas.py`, porque no existe
  `progress/evals_F-137.md`. **El motivo, por escrito:** T11/T12 son evals de pago que lanza el humano, y hoy
  no hay crédito en Gemini. No bloquea el código. Sí es **condición de despliegue (R19)**: sin T11/T12 en verde no
  se despliega sv2, y el informe tiene que ser fresco (posterior a `c24bea9f` y `2151a3fb`).

## C5 — Cierre
- [x] T1–T8, T10 y T15 en `[x]` con su commit `F-137 Tn:`. Siguen abiertas, y son MANUAL: T9 y T13 (líder), T11, T12 y T14
  (humano). No bloquean la review del código: bloquean `done` y el despliegue.
- [x] `features.json`: F-137 `in_review`, `critico`. Árbol: un solo artefacto sin trackear, `progress/mutacion_F-137.json`, subproducto de la campaña. Ninguna otra
  campaña lo versiona: que el líder lo borre antes del merge (O5).

## Cobertura requisito → test
| Req. | Test(s) |
|---|---|
| R1, R2 | `albaranes-api/tests/test_f137_prompt_obras_contenedor.py::test_f137_r1_*`, `::test_f137_r2_*` |
| R3, R4, R5 | `…::test_f137_r3_vineta_obra_codigo_*`, `::test_f137_r4_*`, `::test_f137_r5_*` (+ f051, f064 sin tocar) |
| R6 | `…::test_f137_r6_correo_nunca_la_partida_*` (+ `test_f048_r16_prompt_yaml.py` sin tocar) |
| R7 | `…::test_f137_r7_fase_1_*`, `::test_f137_r7_fase_2_recibe_*` ×4, `::test_f137_r7_fase_2_no_lleva_copia_propia` ×4 |
| R8 | `albaranes-comun/tests/test_f137_postventa.py::test_f137_r8_*` (todos los ejemplos de la spec) |
| R9 | `…::test_f137_r9_*` (orden, no_aplica, prefijo, pasos 2/3, límite de palabra, descripción ≠ agregada, no hojas) |
| R10 | `…::test_f137_r10_lista_sintetica_de_postv2`, `::test_f137_r10_dos_hojas_con_la_misma_clave_es_ambigua` |
| R11–R13 | `albaran-valoracion-persist/tests/test_f137_normalizador_postventa.py::test_f137_r11_*`, `r12_*`, `r13_*` |
| R14 | `albaranes-api/tests/test_f137_origen_datos_var.py::test_f137_r14_*` |
| R15 | `test_f137_postventa.py::test_f137_r15_*` (comun) y `albaranes-persistencia/tests/test_f137_codigo_imputacion.py` |
| R16, R17 | MANUAL T9 + T11/T12 (pendientes) |
| R18 | MANUAL T10, en verde (`progress/manual_F-137.md`: 90 + 90 + 5 lecturas a su hoja, 0 ambiguas) |
| R19, R20 | Condición de despliegue; regla 30 de `docs/ARCHITECTURE.md`, revisada: recoge R1–R6, R9, R11, §3 y la nota de F-049 |

## Juicio de los puntos que pide el líder
1. **Paso 4 de R9 (devolver lo del paso 1, que puede ser `ambigua`):** lo acepto. La letra («si no, `fuera_de_lista`»)
   haría que una lectura CI/CP que F-076 ve ambigua pasara a `fuera_de_lista` solo por estar en POSTV2. Y eso es **menos
   seguro**: con `fuera_de_lista` entra F-117, que con UNA equivalente cambia la partida, sobre un caso que F-076
   no supo desambiguar. Contradice además design §3 («lo demás, igual»). Recomiendo corregir el texto de R9, paso 4, con el OK del humano.
2. **R10 «dos hojas 0489»:** lo acepto. Con dos cods literalmente iguales, el paso 1 (F-076, que cuenta cods
   distintos) ya da `normalizada`, y R9 lo manda devolver: R9 y R10 se contradicen en ese caso. El resultado escrito
   es el mismo cod, y T10 mide 0 cods repetidos en la lista real. El caso con `0489 `, el medido en Sigrid, sí da
   `ambigua`. Que R10 se reescriba («dos hojas de cod distinto con la clave 0489»), con el OK del humano.
3. **Frase extra del prompt** («VAR» dentro de otra palabra o en una descripción no es la obra): la acepto. Baja el riesgo de
   design §8 sin contradecir R1, y no rompe ningún test. Su efecto real solo lo miden T11/T12 (R17: ningún caso pasa a VAR).
4. **comun 0.15.0 y test de F-117 a `>= 0.14.0`:** lo acepto. Sigue el precedente de F-117 con F-111, y añade que pyproject y
   paquete coincidan. El de F-137 exige la exacta 0.15.0. sv6 instala el comun del repo (`Dockerfile`), sin pin.
5. **Dos equivalentes:** correctos, y reproduje uno (RM5, arriba). Falta la aceptación escrita del humano.

## Observación del líder sobre el paso 3 (D7 a): la comparto, y es el hallazgo principal
El patrón de la descripción acepta **3 o 4 cifras** con límite de palabra. Por eso «Reparación 120 viviendas» se lee
como la obra `0120`. Hoy no hace daño porque dos hojas citan el mismo número y sale `ambigua`, y nada se aplica
sin revisión. Basta con que se edite, se borre o se añada una sola hoja para que una lectura `120`/`0120`, de una obra
sin hoja propia en POSTV2, se impute **sin revisión** a la hoja de otra obra. Es dinero mal contabilizado y no lo ve nadie.
La recomendación de D7 (a) se apoyaba en «hoy no ocurre (§1)», y T10 ha mostrado que los únicos números de las
descripciones **no son códigos de obra**. El código cumple la spec, y por eso no lo rechazo. Pero **propongo al humano, antes de desplegar sv6**,
una de estas dos opciones (F-137 bis o enmienda):
- (a) D7 → (b): lo hallado solo por la descripción se aplica pero va a revisión;
- (b) que en el paso 3 solo valga la forma con que Sigrid escribe la obra, `0NNN` de 4 cifras y letra opcional (84 de 90
  hojas), sin el atajo de 3 cifras.
Las dos se resuelven en `postventa.py` y sus tests.

## Otras observaciones (no bloquean)
- O1. Si la clave de la lectura choca con un código NO hoja, F-076 no normaliza nunca hacia otra fila. El paso 2 sí
  puede llegar a una hoja con esa clave, porque R9 lo manda así. Con la lista real no ocurre: las 23 no hojas son capítulos.
- O2. sv4 (`partidas_ficha._conciliacion`/`misma_partida`) usa la clave de F-076. Una línea resuelta solo por clave
  (`593.B` ⇒ `0593B`) podría seguir pintando ⚠ en la ficha. No lo he verificado y queda fuera del alcance (design §4):
  que T13 lo mire.
- O4. Limpiar `current.md`: el párrafo viejo del implementer y «pendiente de confirmar», «sin contestar».
- O5. Borrar el `progress/mutacion_F-137.json` sin trackear.

## Condiciones antes de `done` y del despliegue (R19)
1. Aceptación escrita del humano de los 2 mutantes equivalentes (`postventa.py:74` y `:122`).
2. OK del humano a las desviaciones de R9 paso 4 y R10, y texto de la spec corregido.
3. Decisión del humano sobre el paso 3 (D7), arriba.
4. T9 (caso Discoin), T11/T12 en verde (`progress/evals_F-137.md` fresco y `comparar_obra_F-137.md`) y T13 en local.
