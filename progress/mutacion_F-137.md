<!-- progress/mutacion_F-137.md -->
# F-137 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-137 --workers 4` el 2026-12-12 19:01.

## Alcance

Origen del diff: **rama** (`7d64c443536ffe242bd7ff29d0de4c02ec2a1418` .. `feature/F-137-obra-var-postventa-partida`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaran-valoracion-persist/application/services/normalizador_partidas.py` | 13 | 1 |
| `services/albaranes-comun/ruesma_comun/__init__.py` | 1 | 0 — sin mutantes |
| `services/albaranes-comun/ruesma_comun/obras/__init__.py` | 9 | 0 — sin mutantes |
| `services/albaranes-comun/ruesma_comun/obras/codigo.py` | 24 | 1 |
| `services/albaranes-comun/ruesma_comun/sigrid/__init__.py` | 8 | 0 — sin mutantes |
| `services/albaranes-comun/ruesma_comun/sigrid/postventa.py` | 130 | 20 |
| **Total** | **185** | **22** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 22 |
| Mutantes evaluados | 15 |
| Muertos | 13 |
| Supervivientes | 2 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 766.2 s |
| SHA de HEAD medido | `1153b16d0e6b35792678b76530b16e5de702e2af` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_rk34mdfr/wk_0/services/albaran-valoracion-persist` | 63.5 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_rk34mdfr/wk_0/services/albaranes-comun` | 170.2 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_rk34mdfr/wk_1/services/albaranes-comun` | 212.6 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_rk34mdfr/wk_2/services/albaranes-comun` | 212.7 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-137_rk34mdfr/wk_3/services/albaranes-comun` | 208.0 |
| Media por mutante evaluado (s) | 51.1 |
| Timeout efectivo por mutante (s) | 426 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 22 generados → 15 candidatos, uno por línea |
| Muestreo | no: campaña completa (15 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 75.8 (15 mutantes) |

## Cómo se juzgó

- Cada mutante con la **suite entera**, como en la 1.9.0: la selección de tests está apagada por defecto (en la suite del propio arnés costó más de lo que ahorró). Se enciende con `--con-seleccion` en la orden o con `mutacion.seleccion_de_tests: true` en `harness/rigor.local.json`; la orden manda sobre la clave.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:74` [veracidad]

- Original: `if encaje is None:`
- Mutado:   `if not encaje:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-12)

> Por qué ningún test lo caza: **mutante equivalente**. `encaje` es lo que da `_RE_CLAVE.fullmatch`: `None` o un `re.Match`, que es siempre verdadero (no define `__bool__` ni `__len__`; lo es incluso casando la cadena vacía). `not encaje` y `encaje is None` dan lo mismo para todo valor posible.
> Reproducido a mano: con `if not encaje:` en la línea 74, `pytest tests/test_f137_postventa.py tests/test_f117_equivalentes_partida.py tests/test_f076_partidas.py` da `301 passed` (sobrevive).
> Decisión: equivalente, con demostración ejecutable `services/albaranes-comun/tests/test_f137_t8_equivalentes.py::test_f137_t8_un_match_es_siempre_verdadero`. La guarda se queda (RM6). Rigor `critico`: **pendiente de la aceptación escrita del humano**.

### 2. `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:122` [veracidad]

- Original: `if clave is None:`
- Mutado:   `if not clave:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-12)

> Por qué ningún test lo caza: **mutante equivalente**. `clave` es lo que da `clave_obra_reparada`: `None` o `zfill(4)` de 3–4 cifras más, como mucho, una letra, es decir 4 o 5 caracteres; nunca `""` ni otro valor falso. `not clave` y `clave is None` coinciden siempre.
> Reproducido a mano: con `if not clave:` en la línea 122, la misma orden da `301 passed` (sobrevive).
> Decisión: equivalente, con demostración ejecutable `services/albaranes-comun/tests/test_f137_t8_equivalentes.py::test_f137_t8_clave_es_none_o_no_vacia` (barrido de más de un millón de entradas: vacías, separadores, cifras, letras, `string.printable`). La guarda se queda (RM6): sin ella `None == None` casaría con hojas sin clave. Rigor `critico`: **pendiente de la aceptación escrita del humano**.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:74` | veracidad | superviviente | 0 |
| `services/albaranes-comun/ruesma_comun/sigrid/postventa.py:122` | veracidad | superviviente | 0 |

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `services/albaranes-comun/ruesma_comun/__init__.py` — 1 líneas en alcance, 0 mutantes

#### Declaración (implementer, 2026-12-12)

> Solo cambia la cadena de versión (`0.14.0` ⇒ `0.15.0`): nada que mutar. La cubre `tests/test_f137_postventa.py::test_f137_t2_version_0150`.

### `services/albaranes-comun/ruesma_comun/obras/__init__.py` — 9 líneas en alcance, 0 mutantes

#### Declaración (implementer, 2026-12-12)

> Solo docstring, imports y `__all__` (`OBRA_POSTVENTA`, `OBRA_VARIOS`, `es_obra_postventa`): nada que mutar. Los importa y usa `tests/test_f137_postventa.py` (T1, en RED con `ImportError` antes de existir).

### `services/albaranes-comun/ruesma_comun/sigrid/__init__.py` — 8 líneas en alcance, 0 mutantes

#### Declaración (implementer, 2026-12-12)

> Solo docstring, el import de `postventa` y `__all__`: nada que mutar. Lo cubre `tests/test_f137_postventa.py::test_f137_t2_exportadas_desde_sigrid`.

