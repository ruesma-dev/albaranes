<!-- progress/review_F-137.md -->
Revisión incremental desde b0753bbe (pasada 3). Pasada 1 (completa, `7d64c443...82b2d74e`) y pasada 2 (incremental
desde `3c7de42a`, D8): APPROVED con condiciones; su detalle está en el historial de este fichero (`b0753bbe`).

# F-137 · Review: obras VAR y de postventa

- **Veredicto: APPROVED** (el código; `done` y despliegue siguen condicionados, ver «Condiciones»).
- **Nivel de rigor:** `critico`, declarado en `features.json`: fase RED, cobertura ≥ 90 % de lo cambiado, mutación con
  cero supervivientes salvo justificación aceptada por el humano, RM1–RM7. Capa e2e: N/A (sin bloque e2e).
- **Alcance de esta pasada (acotada por el líder):** las condiciones 1 y 2 de la pasada 2. Delta `b0753bbe..36d45a60`:
  `6f1283bd`, `50cece62` (C1), `2a88ecaa` (C2), `29babe7e` (traza en `impl_F-137.md` §9), `36d45a60` (in_review).
  **Sin código de producción:** solo `test_f137_postventa.py`, `test_f137_t8_equivalentes.py` (comun),
  `test_f137_normalizador_postventa.py` (sv6) y `progress/`. Nada invalida lo aprobado: ninguna firma, fichero
  movido ni cambio del alcance de la campaña.
- **`rigor.local.json`:** el diff no lo toca.

## C1 — Arnés y suites en verde
- [x] Suites que tocan el delta, en el worktree con `PYTHONPATH` al comun de la rama y el `.venv` de la rama, sin caché:
  comun **`1593 passed, 5 skipped`** (140 s); sv6 **`731 passed`** (14 s). 0 failed.
- [x] `init.sh` completo: no lo repetí. Motivo: el delta son solo tests de comun y sv6 (ejecutados arriba) y
  `progress/`; el implementer lo da en EXIT 0 en `2a88ecaa` (§9) y de ahí a HEAD solo cambian `progress/`,
  `features.json` y `BACKLOG.md`. Mi última ejecución completa sin caché es la de la pasada 2 (exit 0).

## C2 — Estado coherente
- [x] Una sola activa (F-137 `in_review`), rama `feature/F-137-obra-var-postventa-partida`, árbol limpio al empezar.

## C3 — Arquitectura y convenciones
- [x] Solo tests: primeras líneas con ruta intactas, sin prints ni secretos. El test de sv6 importa el DTO de dominio
  (`domain.models.valuation_envelope`) y `pydantic`: correcto para fijar el contrato de entrada.

## C4 — Condición 2 de la pasada 2 (límite inferior de D8): CUMPLIDA
- [x] Nuevo caso `"obra 071"` con lectura `0071` en `test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa`.
- [x] **Demostración del implementer reproducida, y es cierta.** En una copia de comun en mi scratchpad, con la regex
  mutada a `0[0-9]{2,3}` (línea 47), `_claves_en_texto("OBRA 071")` da `{'0071'}` y
  `test_f137_postventa.py` da **`1 failed, 99 passed`**: cae exactamente
  `test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa[obra 071]` (`'normalizada' == 'fuera_de_lista'`). Con la
  regex real, el fichero entero en verde. El límite inferior de D8 queda fijado por un test.

## C4 bis — Condición 1 de la pasada 2 (equivalente `postventa.py:71`): CUMPLIDA, con una consecuencia
- [x] Justificación corregida al dominio `str | None` en `mutacion_F-137.md`, en el docstring (punto 3) de
  `test_f137_t8_equivalentes.py` y en `impl_F-137.md` §9. El test antiguo se sustituye por
  `test_f137_t8_en_str_o_none_lo_falso_ya_da_none_sin_la_guarda` (`""`, `None`) y la frontera queda escrita en
  `test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente` (`Decimal("0.00")`/`("0.000")` ⇒ `"0000"`).
- [x] sv6 fija el dominio: `test_f137_t8_el_modelo_rechaza_un_numero_en_la_partida` (`0`, `0.0`, `Decimal("0.00")`,
  `711`, `False` ⇒ `ValidationError` en `AlbaranLineContextDto.codigo_partida_albaran`) y
  `..._admite_str_o_none_...` (`""`, `None`, `"0711"`). En verde en mi ejecución de sv6.
- [x] **El test de frontera mata el mutante: comprobado.** Copia de comun en mi scratchpad (confirmé que el import
  resuelve a la copia), línea 71 `if texto is None:` ⇒ `if not texto:`; `test_f137_t8_equivalentes + f137_postventa
  + f117_equivalentes_partida + f076_partidas` dan **`1 failed, 307 passed`**, cae
  `test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente` (`assert None == '0000'`). Control con la guarda
  original: verde.
- [x] **Respuesta a la pregunta del líder: el mutante de la línea 71 deja de necesitar la aceptación humana como
  equivalente.** Motivo: ya no es superviviente. La unidad mutada es `clave_obra_reparada(texto: Any)`; para
  `Decimal("0.00")` su comportamiento observable cambia, y hay un test de la suite que lo ve. No es un equivalente en
  el sentido de RM3 (no puede haber test que lo cace), sino un mutante muerto por un caso de frontera. El argumento del
  dominio `str | None` sigue siendo útil como contexto (por qué en producción no se notaría), no como equivalencia.
- [ ] → **condición nueva 1 (solo documentación).** `mutacion_F-137.md` (superviviente 1, «Decisión: equivalente en
  el dominio `str | None` … pendiente de la aceptación escrita del humano»), la fila «Mutantes» de «Evidencias» de
  `impl_F-137.md` («1 superviviente equivalente») y el punto 3 del docstring de `test_f137_t8_equivalentes.py`
  siguen clasificándolo como equivalente pendiente de aceptación, a la vez que dicen que un test lo mata. Es
  contradictorio y, si se repite la campaña, RM3 leería «equivalente que sale MUERTO» e invalidaría la campaña
  entera. Hay que reclasificarlo como **muerto por `test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente`**
  (verificado a mano: implementer §9 y esta pasada), con los totales efectivos de la campaña de D8 en
  **13 evaluados, 13 muertos, 0 supervivientes** y la tabla original de `ea4e0365` como histórico.
- [x] **No hace falta repetir la campaña.** RM1: de `ea4e0365` (SHA medido) a HEAD **no cambia ningún fichero de
  producción** (`git diff --name-only`: solo tests, `progress/`, `features.json`, `BACKLOG.md`); tests nuevos solo
  pueden matar más. La verificación del único superviviente se hizo por RM4 (subconjunto sobre copia).
- [x] Los otros dos equivalentes (`:75 encaje`, `:124 clave`, campaña del 12-12) no cambian y siguen con sus
  demostraciones en verde. RM3: ninguno sale muerto. RM6: ninguna guarda quitada. RM7: N/A, como en la pasada 1
  (orden de pasos dentro de una función pura, sin colaboradores). Cobertura: sin cambio de producción, sigue el
  100,0 % (51/51) de la pasada 2 y de `init.sh` en `2a88ecaa`.

## C4 ter — Rutas sensibles (`aviso`)
- [x] Sigue el aviso de evals (T11/T12 de pago, sin `progress/evals_F-137.md`). Condición de despliegue.

## C5 — Cierre
- [x] Commits `F-137 T8:` y `F-137 T2b:` del delta. Sigue la observación O6 (T2b sin tarea propia en `tasks.md`).
- [x] T9, T11–T14 siguen abiertas y son MANUAL: bloquean `done` y despliegue, no la review del código.
- [x] Árbol limpio tras mi pasada (las copias mutadas viven solo en el scratchpad).

## Cobertura requisito → test (cambios de la pasada 3 en negrita)
| Req. | Test(s) |
|---|---|
| R1–R7 | `albaranes-api/tests/test_f137_prompt_obras_contenedor.py` |
| R8 | `albaranes-comun/tests/test_f137_postventa.py::test_f137_r8_*`; **frontera `Decimal("0.00")` en `test_f137_t8_equivalentes.py`** |
| R9 | `…::test_f137_r9_*`; paso 3 / D8: `…_d8_solo_cuenta_la_forma_0nnn`, `…_sin_limite_o_con_otra_clave_no_casa[obra 711, obra 7110, **obra 071**]`, `…_con_letra` |
| R10 | `…::test_f137_r10_lista_sintetica_de_postv2` |
| R11–R13 | `albaran-valoracion-persist/tests/test_f137_normalizador_postventa.py` (**+ dominio `str | None` de la partida**) |
| R14, R15 | `test_f137_origen_datos_var.py`, `test_f137_postventa.py::test_f137_r15_*`, `test_f137_codigo_imputacion.py` |
| R16, R17 | MANUAL T9 + T11/T12 (pendientes) |
| R18 | MANUAL T10, en verde tras D8 (`manual_F-137.md`) |
| R19, R20 | Condición de despliegue; regla 30 de `ARCHITECTURE.md` |

## Condiciones antes de `done` y del despliegue (R19)
Cerradas en esta pasada: las condiciones 1 (justificación de `:71`) y 2 (`0NN`) de la pasada 2.

Siguen abiertas:
1. **Nueva (documentación, sin código ni campaña).** Reclasificar el mutante `postventa.py:71` como muerto por el test
   de frontera en `progress/mutacion_F-137.md`, en «Evidencias» de `progress/impl_F-137.md` y en el punto 3 del
   docstring de `services/albaranes-comun/tests/test_f137_t8_equivalentes.py` (ver C4 bis). La puede comprobar el
   líder.
2. Aceptación escrita del humano de los **2** equivalentes que quedan (`postventa.py:75` y `:124`, campaña del 12-12).
   El de la línea 71 ya no la necesita.
3. OK del humano a las desviaciones de R9 paso 4 y R10 (pasada 1, `3c7de42a`), y texto de la spec corregido.
4. T9 (caso Discoin), T11/T12 en verde (`progress/evals_F-137.md` fresco y `comparar_obra_F-137.md`) y T13 en local.
5. Observaciones O1, O2 (pasada 1) y O6 (`tasks.md` sin T2b) al cerrar.

## Automejora (propuesta, no aplicada)
- `reviewer.md`, RM5: añadir que un «equivalente» cuya demostración deja escrita una frontera fuera del dominio debe
  comprobarse contra RM3 (si el test de frontera mata el mutante, ya no es equivalente y sale de la lista de
  aceptación). Lo ocurrido aquí: el implementer documentó a la vez «equivalente pendiente de aceptación» y «un test
  lo mata».
