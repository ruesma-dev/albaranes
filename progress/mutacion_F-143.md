<!-- progress/mutacion_F-143.md -->
# F-143 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-143 --workers 1` el 2026-12-16 22:55.

## Alcance

Origen del diff: **rama** (`573a3e1a7d888d347251503e187df6ce25196394` .. `feature/F-143-lineas-incompletas-no-bloquean`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py` | 5 | 0 — sin mutantes |
| `services/albaranes-alta-sigrid/application/alta_sigrid_service.py` | 16 | 0 — sin mutantes |
| `services/albaranes-alta-sigrid/domain/services/validador_alta.py` | 45 | 11 |
| `services/albaranes-comun/ruesma_comun/alta_sigrid.py` | 46 | 11 |
| `services/albaranes-comun/ruesma_comun/valoracion.py` | 8 | 4 |
| `services/albaranes-front/application/services/review_service.py` | 7 | 1 |
| `services/albaranes-front/domain/models/alta_sigrid_models.py` | 6 | 0 — sin mutantes |
| `services/albaranes-front/domain/models/review_models.py` | 113 | 25 |
| `services/albaranes-front/infrastructure/database/review_repository.py` | 79 | 8 |
| `services/albaranes-front/interface_adapters/web/app.py` | 7 | 4 |
| **Total** | **332** | **64** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 64 |
| Mutantes evaluados | 37 |
| Muertos | 35 |
| Supervivientes | 2 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 9156.4 s |
| SHA de HEAD medido | `5a3c8f7ee7b5b4f458cf6c0eb50fa420a25e4480` |
| Línea base (s) — `services/albaranes-alta-sigrid` | 90.5 |
| Línea base (s) — `services/albaranes-comun` | 188.1 |
| Línea base (s) — `services/albaranes-front` | 343.5 |
| Media por mutante evaluado (s) | 247.5 |
| Timeout efectivo por mutante (s) | 687 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 1 |
| Un mutante por línea | sí — 64 generados → 37 candidatos, uno por línea |
| Muestreo | no: campaña completa (37 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 230.5 (37 mutantes) |

## Cómo se juzgó

- Cada mutante con la **suite entera**, como en la 1.9.0: la selección de tests está apagada por defecto (en la suite del propio arnés costó más de lo que ahorró). Se enciende con `--con-seleccion` en la orden o con `mutacion.seleccion_de_tests: true` en `harness/rigor.local.json`; la orden manda sobre la clave.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `services/albaranes-alta-sigrid/domain/services/validador_alta.py:206` [entero]

- Original: `return (1, linea.id, 0)`
- Mutado:   `return (1, linea.id, 1)`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-16)

> Por qué ningún test lo caza: `_clave_peticion` es la clave de ordenación de la petición (H26). Las filas sin
> `line_index` dan `(1, linea.id, 0)`. El tercer elemento solo se compara si coinciden los dos primeros, es decir,
> con dos filas del mismo `id`, y `id` es la clave primaria de `albaran_line_valuations`. Cualquier constante en
> esa posición ordena igual.
> Decisión: **mutante equivalente**. Es código anterior a F-143 (antes, la función local `clave` de
> `lineas_a_registrar`), solo trasladado al módulo para reutilizarlo en `lineas_sin_datos`. La tupla de tres
> elementos se mantiene por el tipo común con la rama `(0, line_index, id)`.

> _Análisis traído de la campaña anterior de esta feature: el mutante volvió a sobrevivir con el mismo operador y el mismo texto. Reléelo si el código de alrededor ha cambiado._

### 2. `services/albaranes-front/infrastructure/database/review_repository.py:4958` [aritmetico]

- Original: `completas += 1`
- Mutado:   `completas -= 1`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-16)

> Por qué ningún test lo caza: `completas` es un contador que solo se lee en
> `posiciones = [] if completas else incompletas` (línea 4982), y no tiene ningún otro uso en
> `_exigir_lineas_completas`. Con `-=` vale `-n` en vez de `n`, y los dos son verdaderos en los mismos casos (n > 0)
> y 0 en el mismo caso (ninguna completa). Ya salió en la primera campaña, como timeout por carga. Reproducido a mano
> entonces: `113 passed`.
> Decisión: **mutante equivalente**. Los mutantes no equivalentes de la misma lógica mueren: `completas = 0` → `1`
> (línea 4933) y el ternario negado (línea 4982).

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaranes-alta-sigrid/domain/services/validador_alta.py:206` | entero | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/review_repository.py:4958` | aritmetico | superviviente | 0 |

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `services/albaran-valoracion-persist/application/services/valoracion_directa.py` — 5 líneas en alcance, 0 mutantes

#### Declaración (implementer, 2026-12-16)

> Solo docstring (hallazgo H1 de la review): no hay código que mutar.

### `services/albaranes-alta-sigrid/application/alta_sigrid_service.py` — 16 líneas en alcance, 0 mutantes

#### Declaración (implementer, 2026-12-16)

> Asignaciones y desempaquetado de tuplas, sin operadores mutables: `_Paso.avisos_sin_datos`, la llamada a
> `avisos_lineas_sin_datos` tras `leer_datos`, `(*paso.avisos_sin_datos, *campos.pop(...))` en `_resultado` y el
> `_cerrar_por_excepcion` por `_resultado`. Los cubren los tests R14 de `test_f143_alta.py`, en rojo en la fase RED
> de T5: simulado, delante de los avisos de sigrid-api, real registrado, motivos locales, usuario no resuelto,
> retomar un incierto y excepción.

### `services/albaranes-front/domain/models/alta_sigrid_models.py` — 6 líneas en alcance, 0 mutantes

#### Declaración (implementer, 2026-12-16)

> Un campo con valor por defecto (`ResultadoAprobacion.lineas_sin_sigrid: tuple[int, ...] = ()`), una entrada de
> diccionario (`TEXTOS_MOTIVO_ALTA["linea_sin_cantidad_o_importe"]`) y comentarios. Los cubren `test_f143_aviso.py`:
> los R12, en rojo en la fase RED de T8 (`ResultadoAprobacion` sin `lineas_sin_sigrid`), y el R17 (texto del panel).


## Historia de la pasada de campaña (implementer, 2026-12-16)

**Primer intento**, con 4 workers. Abortado por base roja en sv9: solo el KO de entorno `test_f069_t15…`, que carga
la comun del árbol principal. Sin informe.

**Campaña 1**, con 1 worker:
- HEAD `ab5ee1be`, 14527,8 s.
- 37 evaluados: 32 muertos, 2 supervivientes y 3 timeouts.
- Los timeouts, reproducidos a mano sobre el árbol limpio (sv4: `test_f143_*`, `test_f106_aprobar`, `test_f078_aprobar` y `test_f065_f1_aprobar`):

  | Mutante | Resultado |
  |---|---|
  | `review_models.py:1234` `is None` → `is not None` | 10 failed en 26 s: **muerto** (fue la carga) |
  | `review_models.py:1239` `is not None` → `is None` | 13 failed en 25 s: **muerto** |
  | `review_repository.py` `completas += 1` → `-= 1` | 113 passed: **equivalente** (superviviente 2 de arriba) |

- **Superviviente `review_repository.py:852` (`exc_info=True` → `False`)**:
  - Lo mata un **test nuevo**, `test_f143_aviso.py::test_f143_r11_si_falla_el_orden_el_listado_sale_sin_marca_y_lo_registra`.
  - El test **destapó un fallo real, sin mutar nada**: tras el `session.rollback()` del `except`, las filas del listado caducaban y el listado caía entero.

    ```
    $ python -m pytest tests/test_f143_aviso.py -q -p no:cacheprovider -k si_falla_el_orden   (sv4, antes del arreglo)
    infrastructure\database\review_repository.py:875: in list_documents
    E   sqlalchemy.orm.exc.DetachedInstanceError: Instance <AlbaranDocumentMergeOrm at 0x19be5743230> is not bound to a Session; attribute refresh operation cannot proceed
    1 failed, 31 deselected in 3.34s
    ```

  - **Toca código de producción**: commit `5a3c8f7e`. La lectura va dentro de `session.begin_nested()` (SAVEPOINT) y el `except` ya no hace `rollback`. Tras el cambio, sv4 completo da 2618 passed.
  - En la campaña 2, ese mutante (ya en la línea 857) sale **muerto**.

**Campaña 2**, `--incremental`, con 1 worker:
- HEAD `5a3c8f7e`, 9156,4 s.
- La herramienta la **midió entera** porque el delta tocaba producción.
- 37 evaluados: **35 muertos, 2 supervivientes (los dos equivalentes, arriba), 0 timeouts**. Es este informe.

**Condiciones**: desde el worktree, `PYTHONPATH` a la comun del worktree, `ARNES_SIN_CACHE=1` y
`PYTEST_ADDOPTS=--deselect=tests/test_f069_t15_supervivientes.py::test_f069_t15_script_arranca_fuera_de_sv9_y_su_ayuda_es_la_primera_linea`.
Es el mismo precedente que en F-106. Con varios workers, cada worktree importaría la comun sin mutar del
`PYTHONPATH`: por eso, en serie.

**Fuera de alcance, para el líder y el humano**: los cuatro `except` anteriores de `list_documents` (~723, 742, 761 y
833) siguen el mismo patrón `session.rollback()` y tienen el mismo fallo latente. Es anterior a F-143.

## Resultado tras el análisis

37 evaluados: 35 muertos y 2 supervivientes **equivalentes, justificados**. **0 supervivientes sin justificar.**
