<!-- progress/mutacion_F-137.md -->
# F-137 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-137 --ficheros services/albaranes-comun/ruesma_comun/sigrid/postventa.py --workers 4`
el 2026-12-13 20:36, tras D8 = (a) (T2b): solo se rehace `postventa.py`, el único fichero que cambia. La campaña
anterior (2026-12-12, alcance: el diff de la rama) queda resumida al final; sus resultados de
`normalizador_partidas.py` y `codigo.py` siguen valiendo porque esos ficheros no se han tocado.

## Alcance

Origen del diff: **ficheros** (alcance declarado en la orden).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaranes-comun/ruesma_comun/sigrid/postventa.py` | 132 | 20 |
| **Total** | **132** | **20** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 20 |
| Mutantes evaluados | 13 |
| Muertos | 12 |
| Supervivientes | 1 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 1006.7 s |
| SHA de HEAD medido | `ea4e03658457b347e9103a73c9b16f916deb06b2` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_5nqfxp77/wk_0/services/albaranes-comun` | 195.8 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_5nqfxp77/wk_1/services/albaranes-comun` | 200.2 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_5nqfxp77/wk_2/services/albaranes-comun` | 197.9 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_5nqfxp77/wk_3/services/albaranes-comun` | 194.8 |
| Media por mutante evaluado (s) | 77.4 |
| Timeout efectivo por mutante (s) | 401 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 20 generados → 13 candidatos, uno por línea |
| Muestreo | no: campaña completa (13 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 161.2 (13 mutantes) |

## Cómo se juzgó

- Cada mutante con la **suite entera**, como en la 1.9.0: la selección de tests está apagada por defecto (en la suite del propio arnés costó más de lo que ahorró). Se enciende con `--con-seleccion` en la orden o con `mutacion.seleccion_de_tests: true` en `harness/rigor.local.json`; la orden manda sobre la clave.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:71` [veracidad]

- Original: `if texto is None:`
- Mutado:   `if not texto:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-13)

> Estado (2026-12-14, review pasada 3): **muerto por el test de frontera**. Sobrevivía en la campaña del 13-12; desde `50cece62` lo mata `test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente`. Ya no es un equivalente pendiente de aceptación.
> Por qué sobrevivía en la campaña: ningún test de entonces pasaba un valor falso distinto de `None` y de `""` (corregido el 2026-12-13 tras la review, pasada 2: el texto anterior decía «todo valor falso ya da `None`», y es falso). Contraejemplo: `Decimal("0.00")` es falso, el original da `"0000"` y el mutante `None`. En producción la lectura solo puede ser `str | None`: el único llamador de producción (sv6, `normalizador_partidas.py:162`) pasa `linea.codigo_partida_albaran`, `Optional[str]` de `AlbaranLineContextDto` (pydantic v2), que **rechaza** números (`ValidationError` con `0`, `0.0`, `Decimal("0.00")`, `711`, `False`); las otras llamadas (`postventa.py:87`, `:126`) reciben `str` no vacía. En `str | None` el único falso distinto de `None` es `""`, y sin la guarda también da `None`.
> Reproducido a mano (campaña): con `if not texto:` en la línea 71, `pytest tests/test_f137_postventa.py tests/test_f137_t8_equivalentes.py tests/test_f117_equivalentes_partida.py tests/test_f076_partidas.py` daba `305 passed` (sobrevivía).
> Test que lo mata: `services/albaranes-comun/tests/test_f137_t8_equivalentes.py::test_f137_t8_frontera_fuera_del_dominio_no_es_equivalente` (`clave_obra_reparada(Decimal("0.00")) == "0000"`), reproducido a mano en una copia de comun con `if not texto:`: `1 failed, 3 passed`, `assert None == '0000'` (el reviewer lo reprodujo en la pasada 3). Una campaña nueva lo daría muerto. Contexto, no juicio: en producción la lectura es `str | None` (lo fijan `test_f137_t8_en_str_o_none_lo_falso_ya_da_none_sin_la_guarda` en comun y `test_f137_normalizador_postventa.py::test_f137_t8_el_modelo_rechaza_un_numero_en_la_partida` en sv6), así que el caso que lo mata queda fuera del dominio real.
> Decisión: **muerto por el test de frontera**; no requiere aceptación humana. La guarda se queda (RM6): evita plegar `None` a `"NONE"`.

La línea que cambia D8 (`_RE_CODIGO_EN_TEXTO`, línea 47) no da mutantes (es una constante de expresión regular);
la cubren `test_f137_r9_paso_3_d8_solo_cuenta_la_forma_0nnn` (RED en `progress/impl_F-137.md` §8) y los casos
«obra 711» / «obra 7110» de `test_f137_r9_paso_3_sin_limite_o_con_otra_clave_no_casa`.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:71` | veracidad | superviviente | 0 |

Tabla de la campaña del 13-12, tal cual. Desde `50cece62` ese mutante lo mata el test de frontera (ver arriba).

## Campaña anterior (2026-12-12, `--feature F-137 --workers 4`, HEAD `1153b16d`)

Alcance: el diff de la rama (6 ficheros, 185 líneas). 22 generados, 15 evaluados, 13 muertos, 2 supervivientes
equivalentes, 0 timeouts, 766,2 s. Los dos de `postventa.py` (veracidad en `encaje is None` y `clave is None`)
caen hoy con otro operador (comparación, `[1/13]` y `[12/13]` de esta campaña) y siguen siendo equivalentes para
el de veracidad: sus demostraciones ejecutables siguen en verde.

### Supervivientes de la campaña anterior (líneas de entonces; hoy 75 y 124)

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

#### 1. `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:74` (hoy `:75`) [veracidad]

- Original: `if encaje is None:`
- Mutado:   `if not encaje:`
- Juicio: MEDIDO

Análisis (implementer, 2026-12-12):

> Por qué ningún test lo caza: **mutante equivalente**. `encaje` es lo que da `_RE_CLAVE.fullmatch`: `None` o un `re.Match`, que es siempre verdadero (no define `__bool__` ni `__len__`; lo es incluso casando la cadena vacía). `not encaje` y `encaje is None` dan lo mismo para todo valor posible.
> Reproducido a mano: con `if not encaje:` en la línea 74 (hoy 75), `pytest tests/test_f137_postventa.py tests/test_f117_equivalentes_partida.py tests/test_f076_partidas.py` da `301 passed` (sobrevive).
> Decisión: equivalente, con demostración ejecutable `services/albaranes-comun/tests/test_f137_t8_equivalentes.py::test_f137_t8_un_match_es_siempre_verdadero`. La guarda se queda (RM6). Sigue vigente en `postventa.py:75`. Rigor `critico`: **aceptado por escrito por el humano el 2026-12-14** («si»).

#### 2. `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:122` (hoy `:124`) [veracidad]

- Original: `if clave is None:`
- Mutado:   `if not clave:`
- Juicio: MEDIDO

Análisis (implementer, 2026-12-12):

> Por qué ningún test lo caza: **mutante equivalente**. `clave` es lo que da `clave_obra_reparada`: `None` o `zfill(4)` de 3–4 cifras más, como mucho, una letra, es decir 4 o 5 caracteres; nunca `""` ni otro valor falso. `not clave` y `clave is None` coinciden siempre.
> Reproducido a mano: con `if not clave:` en la línea 122 (hoy 124), la misma orden da `301 passed` (sobrevive).
> Decisión: equivalente, con demostración ejecutable `services/albaranes-comun/tests/test_f137_t8_equivalentes.py::test_f137_t8_clave_es_none_o_no_vacia` (barrido de más de un millón de entradas: vacías, separadores, cifras, letras, `string.printable`). La guarda se queda (RM6): sin ella `None == None` casaría con hojas sin clave. Sigue vigente en `postventa.py:124`. Rigor `critico`: **aceptado por escrito por el humano el 2026-12-14** («si»).

### Ficheros sin mutantes de la campaña anterior

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

#### `services/albaranes-comun/ruesma_comun/__init__.py` — 1 líneas en alcance, 0 mutantes

Declaración (implementer, 2026-12-12):

> Solo cambia la cadena de versión (`0.14.0` ⇒ `0.15.0`): nada que mutar. La cubre `tests/test_f137_postventa.py::test_f137_t2_version_0150`.

#### `services/albaranes-comun/ruesma_comun/obras/__init__.py` — 9 líneas en alcance, 0 mutantes

Declaración (implementer, 2026-12-12):

> Solo docstring, imports y `__all__` (`OBRA_POSTVENTA`, `OBRA_VARIOS`, `es_obra_postventa`): nada que mutar. Los importa y usa `tests/test_f137_postventa.py` (T1, en RED con `ImportError` antes de existir).

#### `services/albaranes-comun/ruesma_comun/sigrid/__init__.py` — 8 líneas en alcance, 0 mutantes

Declaración (implementer, 2026-12-12):

> Solo docstring, el import de `postventa` y `__all__`: nada que mutar. Lo cubre `tests/test_f137_postventa.py::test_f137_t2_exportadas_desde_sigrid`.

