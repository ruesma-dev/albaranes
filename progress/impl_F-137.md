<!-- progress/impl_F-137.md -->
# F-137 · Informe del implementer (T1–T8 y T15)

Rama `feature/F-137-obra-var-postventa-partida`, worktree `../albaranes-F-137`. Rigor `critico`. Un commit por
tarea: `dec6b470` T1, `75d92e2e` T2, `2151a3fb` T3, `1dfdb421` T4, `fb6fe230` T5, `c24bea9f` T6, `1153b16d` T7,
`7a66f24c` T8. Sin tocar: T9, T10, T13 (líder), T11, T12, T14 (humano). Sin IA de pago, sin Azure, sin BBDD real.

## 1. Qué cambió

- **IA1 (sv2, `config/prompts.yaml`, `albaran_factura_es.task`)**: sección nueva «## Obras contenedor: VAR y
  postventa» entre la viñeta `obra_codigo` y «## Obras entre las que elegir» (R1, R2, R4); la viñeta `obra_codigo`
  conserva su frase y remite a la sección (R3); una frase en «## Código de imputación manuscrito» (R5); en el
  correo, la «única excepción» justo tras «NUNCA la partida» (R6). Fase 2 la recibe por `{prompt_fase_1}` (R7).
  Añadí una frase no pedida literalmente, del riesgo de design §8: «VAR» dentro de otra palabra («VARILLA») o en la
  descripción de una línea no es la obra.
- **comun 0.15.0**: `OBRA_VARIOS`, `OBRA_POSTVENTA` y `es_obra_postventa` en `ruesma_comun/obras/codigo.py`
  (`CODIGOS_OBRA_SIN_CERO` se construye con ellas y no cambia); `ruesma_comun/sigrid/postventa.py` con
  `clave_obra_reparada` (R8) y `resolver_partida_postventa` (R9), exportadas en `ruesma_comun.sigrid`.
- **sv6**: `NormalizadorPartidas.normalizar` usa `resolver_partida_postventa` si `es_obra_postventa(obra)`; si no,
  `resolver_partida_obra` como hoy (R11). `anotar`, F-117 y la degradación sin lista, intactos (R12, R13).
- **docs**: regla 30 de `docs/ARCHITECTURE.md` (R20), con la nota para F-049.

## 2. Ficheros tocados

- `services/albaranes-comun/ruesma_comun/obras/codigo.py`, `obras/__init__.py`: constantes y `es_obra_postventa`.
- `services/albaranes-comun/ruesma_comun/sigrid/postventa.py` (nuevo), `sigrid/__init__.py`: exportación.
- `services/albaranes-comun/pyproject.toml`, `ruesma_comun/__init__.py`: 0.14.0 ⇒ 0.15.0.
- `services/albaranes-comun/tests/test_f117_equivalentes_partida.py`: su test de versión pasa de «== 0.14.0» a
  «>= 0.14.0 y pyproject igual al paquete», como hizo F-117 con el de F-111 (ninguna otra aserción tocada).
- `services/albaran-valoracion-persist/application/services/normalizador_partidas.py`: la rama de postventa.
- `services/albaranes-api/config/prompts.yaml`: 32 líneas añadidas, ninguna quitada.
- `docs/ARCHITECTURE.md`: regla 30.
- Tests nuevos: `albaranes-comun/tests/test_f137_postventa.py` (T1, T2), `albaranes-comun/tests/test_f137_t8_equivalentes.py`
  (T8), `albaran-valoracion-persist/tests/test_f137_normalizador_postventa.py` (T3),
  `albaranes-persistencia/tests/test_f137_codigo_imputacion.py` (T4), `albaranes-api/tests/test_f137_origen_datos_var.py`
  (T5), `albaranes-api/tests/test_f137_prompt_obras_contenedor.py` (T6).
- `progress/mutacion_F-137.md` (T8), `progress/current.md`, `specs/.../tasks.md` (T1–T8 marcadas).

## 3. Decisiones y desviaciones (justificadas)

1. **Paso 4 de R9: si los pasos 2 y 3 no encuentran nada, se devuelve lo del paso 1** (`fuera_de_lista`, o
   `ambigua` si F-076 ya la veía ambigua), y una lectura **sin clave de obra** (`CI.4.18`) no pasa por 2 ni 3. La
   letra de R9 dice «Si no, `fuera_de_lista`». Motivo: con la letra, una lectura de CI/CP que F-076 ve ambigua
   (`CI.004.18` con hojas `CI.4.18` y `CI.04.18`) pasaría a `fuera_de_lista` solo por estar en POSTV2, y su rastro
   cambiaría de `partida_ambigua_en_obra` a `partida_fuera_de_lista` (design §3: «lo demás, igual»). Tests:
   `test_f137_r9_lectura_sin_clave_no_busca_y_conserva_f076` y `..._con_clave_y_sin_hoja_conserva_la_ambigua_de_f076`.
2. **R10 «con dos hojas `0489`, `489` ⇒ `ambigua`»**: con dos hojas de cod literalmente igual, el paso 1
   (`resolver_partida_obra`, F-076) ya da `normalizada` (cuenta cods distintos) y R9 manda devolver eso. Lo probé con
   `0489` y `0489 ` (el cod con espacio final medido en Sigrid, design §1): dos cods con la misma clave ⇒ `ambigua`.
   Los pasos 2 y 3 sí cuentan **hojas**, como dice R9 (`test_f137_r9_paso_2_mismo_cod_repetido_cuenta_cada_hoja`).
   **A confirmar por el líder/humano** si R10 quería otra cosa.
3. Los pasos 2 y 3 solo miran hojas: un código NO hoja con la clave nunca es candidato.
4. El patrón de la descripción considera el `_` como límite (no es letra ni dígito, R9), igual que
   `clave_obra_reparada`, que lo quita.
5. La sección del prompt sigue el borrador de design §5 con las frases de R1–R6; la obra contenedor del correo se
   escribe «SOLO VAR o POSTV2» (sin comillas) para no chocar con «tal y como aparecen» de la viñeta `obra_codigos`.

## 4. Fase RED (trazas reales)

Todas con `PYTHONPATH=C:\Users\pgris\PycharmProjects\albaranes-F-137\services\albaranes-comun` y el `.venv` raíz.

**T1 (R11 base: `es_obra_postventa`)** — `python -m pytest -q tests/test_f070_codigo_obra.py tests/test_f137_postventa.py -k "obra_postventa or f070"` en `services/albaranes-comun`:
```
tests\test_f137_postventa.py:14: in <module>
    from ruesma_comun.obras import (
E   ImportError: cannot import name 'OBRA_POSTVENTA' from 'ruesma_comun.obras' (...\albaranes-F-137\services\albaranes-comun\ruesma_comun\obras\__init__.py)
ERROR tests/test_f137_postventa.py
1 error in 1.40s
```
Verde tras el cambio: `67 passed, 8 deselected`; el fichero entero, `13 passed`.

**T2 (R8–R10)** — `python -m pytest -q tests/test_f137_postventa.py`. Primero sin módulo:
```
E   ModuleNotFoundError: No module named 'ruesma_comun.sigrid.postventa'
ERROR tests/test_f137_postventa.py
1 error in 1.22s
```
Después con un esqueleto que lanza `NotImplementedError` (sustituido en el mismo commit):
```
FAILED tests/test_f137_postventa.py::test_f137_r8_clave_obra_reparada[489-0489_0]
FAILED tests/test_f137_postventa.py::test_f137_r8_clave_obra_reparada[0489-0489]
FAILED tests/test_f137_postventa.py::test_f137_r8_clave_obra_reparada[0593-B-0593B]
FAILED tests/test_f137_postventa.py::test_f137_r8_lo_que_no_es_codigo_de_obra_da_none[48]
...
81 failed, 16 passed in 4.02s
```
Los 16 que pasaban: los 13 de T1 y los 3 de R15 (caracterización de VAR, pasan desde el principio). Verde:
`test_f137_postventa.py + test_f117_* + test_f076_* + test_f111_*`: `319 passed`. Al escribir el verde corregí un
test mío mal planteado (`593.B` casa ya por F-076 con `0593-B`; pasé a `593B`).

**T3 (R11, R12)** — `python -m pytest -q tests/test_f137_normalizador_postventa.py` en `services/albaran-valoracion-persist`:
```
E       AssertionError: assert {1: '593.B', ...: '0489', ...} == {1: '0593B', ...: '0489', ...}
E       AssertionError: assert '593.B' == '0593B'
E       AssertionError: assert 'partida_ambigua_en_obra' in ['contract_unit_unknown', 'albaran_unitario_manda_derivado_coincide', 'no_ia_match_derived', 'ia_no_match', 'partida_fuera_de_lista']
FAILED tests/test_f137_normalizador_postventa.py::test_f137_r11_postventa_resuelve_por_la_clave_de_la_obra[POSTV2]
FAILED tests/test_f137_normalizador_postventa.py::test_f137_r11_postventa_resuelve_por_la_clave_de_la_obra[postv2]
FAILED tests/test_f137_normalizador_postventa.py::test_f137_r11_postventa_resuelve_por_la_clave_de_la_obra[ POSTV2 ]
FAILED tests/test_f137_normalizador_postventa.py::test_f137_r11_el_sobre_original_no_se_muta
FAILED tests/test_f137_normalizador_postventa.py::test_f137_r12_normalizada_deja_el_rastro_de_f076_sin_revision
FAILED tests/test_f137_normalizador_postventa.py::test_f137_r12_fuera_de_lista_o_ambigua_a_revision_nunca_a_almacen[ambigua_por_cod]
FAILED tests/test_f137_normalizador_postventa.py::test_f137_r12_fuera_de_lista_o_ambigua_a_revision_nunca_a_almacen[ambigua_por_descripcion]
7 failed, 10 passed in 3.63s
```
Los 10 que pasaban son R11 en otras obras (VAR incluida), R12 de `fuera_de_lista`/F-117/almacén y R13: lo que no
debe cambiar. Verde: `test_f137_normalizador_postventa.py + test_f076_* + test_f117_*`: `160 passed`.

**T6 (R1–R6)** — `python -m pytest -q tests/test_f137_prompt_obras_contenedor.py` en `services/albaranes-api`:
```
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r1_la_seccion_esta_una_vez_entre_obra_codigo_y_la_lista_de_obras
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r1_var_es_obra_y_su_numero_la_partida[VAR y POSTV2 son obras v\xe1lidas aunque no est\xe9n en la lista de obras]
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r2_postventa_es_obra_y_la_obra_reparada_su_codigo[Entonces cabecera.obra_codigo es "POSTV2"]
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r3_vineta_obra_codigo_conserva_su_frase_y_anade_la_excepcion
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r4_el_codigo_de_la_obra_contenedor_va_a_todas_las_lineas
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r5_imputacion_remite_a_la_seccion_con_una_sola_frase
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r6_correo_nunca_la_partida_con_su_unica_excepcion_al_lado
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r7_fase_1_entrega_la_seccion_entera
FAILED tests/test_f137_prompt_obras_contenedor.py::test_f137_r7_fase_2_recibe_la_seccion_una_sola_vez[albaran_revision_fase2_es]
...
20 failed, 5 passed in 6.36s
```
(lista recortada: 20 FAILED; los 5 que pasaban son «hay cuatro prompts de fase 2» y «fase 2 sin copia propia» ×4,
de no regresión.) Verde, la verificación de T6 entera (f137, f051, f048_r16, f064, f043, f002): `114 passed`.

**Caracterización (pasan desde el principio, sin RED por diseño)**: R14 (T5, `18 passed`), R15 de sv3 (T4,
`13 passed`) y de comun (3 tests en T2), R5/R6 de no regresión (`test_f051_prompt_partida.py`,
`test_f048_r16_prompt_yaml.py`, `test_f064_prompt_ia1_proveedor.py` sin tocar, en verde).

## 5. Tests y `init.sh` (incluye T15)

Tras T2, comun `1586 passed, 5 skipped`; `init.sh`: §9 y §10. Sin `PYTHONPATH=<worktree>\services\albaranes-comun`,
sv2/sv3/sv6 dan `ImportError` (sus venvs cargan el `ruesma_comun` del árbol principal): entorno, no código (`6fc7b2a2`).

## 6. Verificaciones MANUAL pendientes (no mías)

- T9 (líder): Discoin en el banco. T10 (líder, solo lectura): R18 con la lista real de POSTV2.
- T11, T12 (de pago): T12 pasa; T11 falló por GEN-003 (§10). Repetir T11 sobre `dcdbab9d` (líder).
- T13 (líder + humano): Discoin por el pipeline local con Azurite. T14 (humano): despliegue sv6 ⇒ sv2.
- **Aceptación escrita del humano** de los 2 mutantes equivalentes del 12-12 (`postventa.py:75` y `:124`); el de `:71` lo mata el test de frontera (§9).
- Confirmar las desviaciones 1 y 2 de §3. Frontera: design §9 dice «No cruza»; no toqué `azure-apps`.

## 8. D8 = (a) del humano (T2b, 2026-12-13)

En la descripción (R9 paso 3) solo cuenta la forma de Sigrid, `0NNN` y letra opcional; la lectura no cambia
(`711` sigue buscando `0711`). Test nuevo `test_f137_r9_paso_3_d8_solo_cuenta_la_forma_0nnn` y tres casos
adaptados a D8 («obra 711» pasa a «no casa»; «593b» ⇒ «0593b» y «711» ⇒ «0711» donde el test medía otra cosa).
**RED** (código anterior, `cd services/albaranes-comun && PYTHONPATH=<worktree>\services\albaranes-comun
../../.venv/Scripts/python -m pytest tests/test_f137_postventa.py -q`):
```
E       AssertionError: assert 'normalizada' == 'fuera_de_lista'
FAILED tests/test_f137_postventa.py::test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa[obra 711]
FAILED tests/test_f137_postventa.py::test_f137_r9_paso_3_d8_solo_cuenta_la_forma_0nnn
2 failed, 97 passed in 1.41s
```
VERDE (`a567fca6`): la misma orden con `test_f137_t8_equivalentes.py`, `101 passed in 3.56s`. Arrastre en sv6:
`test_f137_r12_..._a_revision[ambigua_por_descripcion]` citaba «711» ⇒ «0711» (`17 passed`). Mutación rehecha
sobre `postventa.py`: un superviviente nuevo (línea 71); hoy muerto por el test de frontera (§9, `progress/mutacion_F-137.md`).
`init.sh` en HEAD `6a22a4ef`: EXIT 0 (sustituido por §9 y §10).

## 9. Condiciones 1 y 2 de la review, pasada 2 (2026-12-14, solo tests y `progress/`)

**C1 (`50cece62`), mutante `postventa.py:71`.** La justificación anterior («todo valor falso ya da `None`»)
era falsa: `Decimal("0.00")` da `"0000"` con la guarda y `None` sin ella. En producción la lectura es
`str | None` (pydantic v2 rechaza números en `codigo_partida_albaran`). Tests: en comun,
`test_f137_t8_en_str_o_none_lo_falso_ya_da_none_sin_la_guarda` (antes `..._un_valor_falso_...`; prueba `""` y `None`)
y `test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente` (`Decimal("0.00")`/`("0.000")` ⇒ `"0000"`); en sv6,
`test_f137_t8_el_modelo_rechaza_un_numero_en_la_partida` (`0`, `0.0`, `Decimal("0.00")`, `711`, `False` ⇒
`ValidationError`) y `..._admite_str_o_none_...`. El test de frontera mata el mutante. Lo reproduje a
mano en una copia de comun del scratchpad con `if not texto:` (`pytest tests/test_f137_t8_equivalentes.py`):
```
E           AssertionError: assert None == '0000'
FAILED tests/test_f137_t8_equivalentes.py::test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente
1 failed, 3 passed in 4.04s
```
Reclasificado (review pasada 3): **muerto por el test de frontera**, no equivalente; una campaña nueva lo daría muerto.
Docstring de `test_f137_t8_equivalentes.py` y `mutacion_F-137.md` alineados. La misma orden en el worktree: `4 passed in 2.57s`.

**C2 (`2a88ecaa`), límite inferior de D8.** Caso «obra 071» con lectura `0071` en
`test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa`. Con la regex mutada a `0[0-9]{2,3}` (copia de comun del
scratchpad, `pytest tests/test_f137_postventa.py -k sin_limite_o_con_otra_clave_no_casa`):
```
E       AssertionError: assert 'normalizada' == 'fuera_de_lista'
FAILED tests/test_f137_postventa.py::test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa[obra 071]
1 failed, 11 passed, 88 deselected in 0.71s
```
Con el código actual, la misma orden en el worktree: `12 passed, 88 deselected in 0.24s`.

**Suites** (`PYTHONPATH=<worktree>\services\albaranes-comun`, `.venv` raíz): comun `1593 passed, 5 skipped in
196.16s`; sv6 `731 passed in 21.28s`. **`init.sh`** (misma variable, HEAD `2a88ecaa`): **EXIT 0**. Raíz `3751 passed,
46 skipped`; sv1 514, sv2 629, sv3 1621, sv4 2562, sv5 149, sv6 731, sv9 1219, comun 1593; `PUERTA COBERTURA: 100.0%
de 51 líneas`; `PUERTA TAMAÑO` dentro; `PUERTA CARRIL: N/A`; `CAPA E2E: N/A`; único aviso, RUTAS SENSIBLES [evals]
(T11/T12, de pago).

## 10. T11b y T11c: acotar el prompt (`7aa1a322` y `dcdbab9d`, 2026-12-15/16)

**T11b**: viñeta de acotación tras R4 (RED `6 failed, 20 passed`); no bastó: GEN-003 (Pavimarsa) leía las cifras a mano
de PRECIO/NETO en 3 de 3 pasadas (5 críticos; dev, 0). **T11c**: R4 empujaba a leer lo manuscrito de la línea. ANTES: `- En una obra contenedor su código va a TODAS las líneas del albarán,
también a las que traen un código manuscrito propio y a los complementos: manda sobre cualquier otro código.` + la viñeta
de T11b. DESPUÉS: `- En una obra contenedor su código es el codigo_imputacion de TODAS las líneas del albarán y de sus
complementos: en ese campo sustituye al código manuscrito que traiga una línea.` y `- Esta regla solo decide
cabecera.obra_codigo y codigo_imputacion. Las cifras escritas a mano en las columnas de precio, neto o importe no son
precio ni importe del albarán: esos campos se rellenan con las reglas generales de este prompt.` Nada más del prompt;
«Código de imputación manuscrito» (manuscrito = imputación) no se contradice. Test: FRASE_R4/FRASE_ACOTA_R4 nuevas y
`test_f137_t11c_r4_ya_no_arrastra_lo_manuscrito_de_la_linea` (frases retiradas ausentes). RED (`cd services/albaranes-api
&& pytest tests/test_f137_prompt_obras_contenedor.py -q`): `8 failed, 19 passed`, `E AssertionError: también a las que
traen un código manuscrito propio`, `E assert 0 == 1`. VERDE con f051/f064/f048_r16: `140 passed in 11.09s`. Spec y
ARCHITECTURE:1095 dicen lo mismo de la imputación: sin tocar. **`init.sh` (HEAD
`dcdbab9d`, PYTHONPATH a comun del worktree; sin `evals/inputs`): EXIT 0**; raíz `3751 passed, 46 skipped` (3254 s, máquina
cargada), sv2 `631 passed`, sv1/sv3/sv4/sv5/sv6/sv9/comun en verde por caché; COBERTURA 100 % (51/51); TAMAÑO dentro; CARRIL
N/A; E2E N/A; aviso RUTAS SENSIBLES [evals] (las lanza el líder). Condición 2 de la review 4: T11b/T11c en tasks, R4 alineada, design §5 y §10 (tamaño en verde).

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests ejecutados | 12 769 passed, 51 skipped, 0 failed (raíz 3751 + sv1 514 + sv2 629 + sv3 1621 + sv4 2562 + sv5 149 + sv6 731 + sv9 1219 + comun 1593), `init.sh` de §9 |
| Cobertura de las líneas cambiadas | 100,0 % (51/51 líneas cambiadas; umbral 90 % del nivel `critico`), línea `PUERTA COBERTURA` |
| Mutantes | Campaña de D8 (2026-12-13, solo `postventa.py`, `--ficheros`): 20 generados, 13 evaluados (completa), 12 muertos, 1 superviviente (`postventa.py:71`) que desde `50cece62` está **muerto por el test de frontera** `test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente` (§9), 0 timeouts, 1006,7 s. Campaña de 2026-12-12 (diff de la rama): 22/15/13, 2 equivalentes pendientes de aceptación humana (`postventa.py:75` y `:124`). `progress/mutacion_F-137.md` |
| Tiempo de la suite | raíz 2422,2 s (con cobertura); servicios 182,9 + 97,0 + 105,5 + 539,7 + 159,1 + 79,4 + 53,2 + 178,9 s (§9) |
| Capa e2e | N/A: ningún requisito `(capa: e2e)`; `CAPA E2E: N/A (ningún servicio declara el bloque e2e)` |

## Condición 1 de la review 4 (R17), medida por el líder el 2026-12-17

Decisión del humano (2026-12-16): «ok a todo» ⇒ (a) y (c) medidas, (b) aceptada (dev del 15-12 y rama del 16-12, mismos modelos y banco).
- (a) IA1 en FER-002 y RES-013, 2 pasadas sobre `b8c524e3`: FER-002 1 y 0 críticos (fecha nula en 1 de 2: ruido); RES-013 1 y 1, el número de albarán, el mismo fallo que da dev. Sin efecto de F-137.
- (c) `comparar_obra` con el prompt nuevo (rama `b8c524e3` frente a dev `8f1e66da`), 1 repetición de los 6 de residuos: **ningún caso sale VAR ni POSTV2** en ninguna variante; las diferencias son obra real frente a nula, la misma inestabilidad que dev tiene consigo mismo en la medición del 15-12 (6 de 6 inestables).
Informes sin valores en el scratchpad del líder (`t11_F-137/informes/evals_F-137-r17a-r*.md`, `comparar_obra_F-137_r17c.md`).
