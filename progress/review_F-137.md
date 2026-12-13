<!-- progress/review_F-137.md -->
Revisión incremental desde 3c7de42a (pasada 2). Pasada 1 (completa, `7d64c443...82b2d74e`): APPROVED con condiciones.

# F-137 · Review: obras VAR y de postventa

- **Veredicto: APPROVED** (el código; `done` y despliegue siguen condicionados, ver «Condiciones»).
- **Nivel de rigor:** `critico`, declarado en `features.json`: fase RED, cobertura ≥ 90 % de lo cambiado, mutación con
  cero supervivientes salvo justificación aceptada por el humano, RM1–RM7. Capa e2e: N/A (sin bloque e2e).
- **Delta revisado:** `fea9888e`, `15bf2e30` (spec: D8 en design §8 y §10, R9 paso 3), `492293a5` (RED), `a567fca6`
  (código), `afcf0c1d` (test sv6), `ea4e0365`, `6a22a4ef`, `b763a7c6` (informes y mutación), `aac1f76f` (T10), `55dec183`.
  Producción: solo `ruesma_comun/sigrid/postventa.py` (regex y docstrings). Nada invalida lo aprobado en la pasada 1:
  ninguna firma pública cambia, ningún fichero se mueve, el alcance de la campaña no cambia de ficheros.
- **`rigor.local.json`:** el diff no lo toca.

## C1 — Arnés completo y en verde
- [x] `ARNES_SIN_CACHE=1 bash harness/init.sh` en el worktree con `PYTHONPATH` al comun de la rama: **ENTORNO LISTO**, exit 0.
  Raíz `3751 passed, 46 skipped`; sv1 514, sv2 629, sv3 1621, sv4 2562, sv5 149, sv6 723, sv9 1219, comun
  `1591 passed, 5 skipped` (0 failed). `PUERTA TAMAÑO` y `PUERTA CARRIL` en OK; aviso de RUTAS SENSIBLES (C4 ter).

## C2 — Estado coherente
- [x] Una sola activa (F-137 `in_review`). Rama `feature/F-137-obra-var-postventa-partida`. `current.md` limpio (O4 de la
  pasada 1 resuelta en `23fc7f46`).

## C3 — Arquitectura y convenciones
- [x] El cambio es una constante de expresión regular y su docstring en comun, función pura; sv6 sin tocar en producción.
- [x] Sin prints, sin secretos; primeras líneas con ruta intactas. C3 bis/ter/quater: como en la pasada 1 (N/A justificados).

## C4 — Verificación real
- [x] **D8 contra la spec.** R9 paso 3 (requirements) y D8 (design §10) dicen «solo `0NNN` y letra opcional, pegada o tras
  guion». El código: `(?<![^\W_])0[0-9]{3}(?:-?[A-Z])?(?![^\W_])`, solo en la descripción; la lectura sigue por
  `clave_obra_reparada` (R8/R10: `711` ⇒ `0711`, `PV.01`). Comprobado: «0593-BIS» da `0593`; «0711x2», «10711»,
  «7110», «131 VIV.», «1200 m2» no casan; NFKC de cifras anchas sí.
- [x] **Tests.** Nuevo `test_f137_r9_paso_3_d8_solo_cuenta_la_forma_0nnn` (131 VIV. no; 0131 sí con lectura `131`; 1200 m2
  no; 0613-B sí); «obra 711» y «obra 7110» pasan a «no casa». Los cambios «711» ⇒ «0711» y «593b» ⇒ «0593b» en otros tests
  son correctos: esos tests medían ambigüedad, letra y doble cita, no la forma corta.
- [x] **RED real** en `impl_F-137.md` §8: `2 failed, 97 passed` con el código anterior (`AssertionError 'normalizada' ==
  'fuera_de_lista'` en `[obra 711]` y en el test de D8). **Lo verifiqué yo** en una copia: con la regex anterior
  `[0-9]{3,4}`, `test_f137_postventa.py` da **2 failed**; con `[0-9]{4}`, 1 failed; con `[0-9]{3}`, 17 failed.
- [x] (con la condición 2) Con `0[0-9]{2,3}` (acepta `0NN`, p. ej. «obra 071» para la lectura `071`/`0071`) la suite
  **sigue verde (99 passed)**. D8 dice `0NNN`; ningún test fija el límite inferior. Hoy no hay obra `00NN` en la lista
  real y el efecto sería `normalizada` hacia una hoja que lo cita: riesgo bajo, pero es la misma clase de fallo que D8
  vino a cerrar. Se arregla con un caso de test, sin cambio de código.
- [x] sv6: `test_f137_r12_..._a_revision[ambigua_por_descripcion]` adaptado a «0711» (sigue midiendo `ambigua`).
- [x] **T10 repetida** (`manual_F-137.md`, HEAD `b763a7c6`): 90 + 90 + 5 lecturas a su hoja, 0 fallos; el número de
  viviendas da `fuera_de_lista`. Coherente con D8.

## C4 bis — El rigor se cumple
- [x] Cobertura: `PUERTA COBERTURA` **100,0 % (51/51)**, umbral 90 %, en mi ejecución.
- [x] **Mutación de D8** (`--ficheros postventa.py`): 20 generados, 13 evaluados (uno por línea, completa ≤ tope 100),
  12 muertos, 1 superviviente, 0 timeouts, «Sin veredicto (base rota)» 0, sin «⚠ CAMPAÑA NO VÁLIDA». **Recalculado por
  mí** con `generar_mutantes` sobre las 132 líneas: **20 mutantes, 13 líneas**. Coincide. El superviviente existe:
  `:71`, `veracidad`, `if texto is None:` ⇒ `if not texto:`. El alcance por `--ficheros` es correcto: los otros ficheros
  de la campaña del 12-12 no cambian desde entonces y sus veredictos valen.
- [x] Muertos: «Tiempo total» 1006,7 s > 60 s ⇒ campaña no reejecutada (17 min según el informe); recálculo puro + RM.
- [x] **RM1:** SHA medido `ea4e0365`. De ahí a HEAD solo cambian `test_f137_t8_equivalentes.py`, `progress/`,
  `features.json` y `BACKLOG.md`: ningún fichero de producción del alcance. Vale.
- [x] **RM2:** bases 194,8–200,2 s, media 77,4 s (ratio ~0,4, con 12 de 13 muertos y `-x` es lo esperable);
  13 × 77,4 = 1006 s = «Tiempo total». Coherente.
- [x] **RM3:** ningún equivalente sale muerto.
- [x] **RM5 (muestra de uno, el nuevo `:71`):** reproducido en una copia de comun en mi scratchpad: con `if not texto:`,
  `test_f137_postventa + t8_equivalentes + f117 + f076` dan **306 passed** (el informe dice 305: le falta el test de
  demostración, añadido después). Sobrevive. **La equivalencia es real en el dominio del programa, pero la
  justificación la sobredimensiona:** dice «todo valor falso que llega (…) ya da `None` sin la guarda», y es falso para
  `Decimal("0.00")`/`Decimal("0.000")`: son falsos y el original da **`"0000"`**, el mutante `None` (lo ejecuté). El test
  de demostración prueba `Decimal(0)` (texto «0») y no lo ve. Lo que la hace equivalente es otra cosa: el único llamador
  de producción (`normalizador_partidas.py:162`) pasa `linea.codigo_partida_albaran`, `Optional[str]` de un modelo
  pydantic v2 que **rechaza** números (`ValidationError` con `0`, `0.0`, `Decimal`; lo comprobé), y las otras dos
  llamadas (`postventa.py:87`, `:126`) reciben `str` no vacía. En `str | None` el único falso es `""`, y da `None`.
  De ahí la condición 1: que el humano acepte lo cierto, no una afirmación general falsa.
- [x] Los 2 equivalentes de la pasada 1 (`:75 encaje`, `:124 clave`) siguen justificados: D8 no toca
  `clave_obra_reparada` ni `_RE_CLAVE`; sus demostraciones siguen en verde en mi `init.sh`.
- [x] **RM6:** no se quita ninguna guarda; las tres siguen en el código.
- [x] **RM7:** N/A justificado, como en la pasada 1 (orden de pasos dentro de una función pura, sin colaboradores).
- [x] Evidencias de `impl_F-137.md` actualizadas con la campaña de D8. Capa e2e: N/A.

## C4 ter — Rutas sensibles (`aviso`)
- [x] Sigue el aviso de evals (T11/T12 de pago, sin `progress/evals_F-137.md`); no cambia con D8. Condición de despliegue.

## C5 — Cierre
- [x] Commits `F-137 T2b:` del delta. Observación O6: `tasks.md` no tiene T2b (D8 sin tarea propia); añadirla o
  anotarla en T2 al cerrar.
- [x] T9, T11–T14 siguen abiertas y son MANUAL: bloquean `done` y despliegue, no la review del código.
- [x] Árbol: borré el `progress/mutacion_F-137.json` sin trackear (O5). Era el estado para `--incremental`; las
  condiciones de abajo solo tocan tests y `progress/`, así que no hará falta repetir la campaña.

## Cobertura requisito → test (cambios de la pasada 2 en negrita)
| Req. | Test(s) |
|---|---|
| R1–R7 | `albaranes-api/tests/test_f137_prompt_obras_contenedor.py` (sin cambios) |
| R8 | `albaranes-comun/tests/test_f137_postventa.py::test_f137_r8_*` |
| R9 | `…::test_f137_r9_*`; **paso 3 / D8: `…_d8_solo_cuenta_la_forma_0nnn`, `…_sin_limite_o_con_otra_clave_no_casa[obra 711, obra 7110]`, `…_con_letra`** |
| R10 | `…::test_f137_r10_lista_sintetica_de_postv2` (`711` ⇒ `PV.01`, la descripción cita `0711`) |
| R11–R13 | `albaran-valoracion-persist/tests/test_f137_normalizador_postventa.py` (**r12 ambigua por descripción, «0711»**) |
| R14, R15 | `test_f137_origen_datos_var.py`, `test_f137_postventa.py::test_f137_r15_*`, `test_f137_codigo_imputacion.py` |
| R16, R17 | MANUAL T9 + T11/T12 (pendientes) |
| R18 | MANUAL T10, en verde tras D8 (`manual_F-137.md`) |
| R19, R20 | Condición de despliegue; regla 30 de `ARCHITECTURE.md` |

## D8 y lo pendiente de la pasada 1
- La observación principal de la pasada 1 (el paso 3 leía «120 viviendas» como obra `0120`) **queda resuelta** con
  D8 = (a), decidida por el humano el 2026-12-13 y bien trasladada a spec, código, tests y T10.
- Siguen en pie, sin cambios: OK del humano a las desviaciones de R9 paso 4 y R10 (juicio en la pasada 1, `3c7de42a`),
  T9, T11–T14, y las observaciones O1 y O2 de la pasada 1.

## Condiciones antes de `done` y del despliegue (R19)
1. **Nueva.** Corregir la justificación del equivalente `postventa.py:71` en `progress/mutacion_F-137.md`
   (superviviente 1) y en el docstring de `services/albaranes-comun/tests/test_f137_t8_equivalentes.py` (punto 3) y
   su test `test_f137_t8_un_valor_falso_ya_da_none_sin_la_guarda`: es equivalente porque el dominio real es
   `str | None` (pydantic rechaza números), no «todo valor falso»; `Decimal("0.00")` es contraejemplo. Que el test pruebe
   ese dominio (`""`, `None`) y deje escrita la frontera (`clave_obra_reparada(Decimal("0.00")) == "0000"`).
2. **Nueva.** Un caso «no casa» con la forma `0NN` en `test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa`
   (p. ej. «obra 071» con lectura `0071`), para fijar el límite inferior de D8.
3. Aceptación escrita del humano de los **3** equivalentes (`postventa.py:71`, `:75`, `:124`), con la 1 hecha.
4. OK del humano a las desviaciones de R9 paso 4 y R10, y texto de la spec corregido.
5. T9 (caso Discoin), T11/T12 en verde (`progress/evals_F-137.md` fresco y `comparar_obra_F-137.md`) y T13 en local.

Las condiciones 1 y 2 son de tests y documentación: no reabren el código de producción ni la campaña. Las comprueba
el líder, o una pasada incremental corta, antes de `done`.
