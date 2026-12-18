<!-- progress/mutacion_F-133.md -->
# F-133 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-133 --workers 4` el 2026-12-17 19:03.

## Alcance

Origen del diff: **rama** (`1517b4600f7a46bf380575c7f7c6204808358897` .. `feature/F-133-sin-contrato-lineas-a-sigrid`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaran-valoracion-api/application/pipelines/value_albaran_pipeline.py` | 14 | 3 |
| `services/albaran-valoracion-persist/application/pipelines/run_valuation_pipeline.py` | 20 | 5 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py` | 289 | 94 |
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py` | 134 | 23 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py` | 204 | 42 |
| `services/albaranes-front/application/services/review_service.py` | 18 | 6 |
| `services/albaranes-front/domain/models/review_models.py` | 26 | 8 |
| `services/albaranes-front/domain/services/partidas_ficha.py` | 18 | 11 |
| `services/albaranes-front/infrastructure/database/review_repository.py` | 28 | 3 |
| `services/albaranes-front/interface_adapters/web/app.py` | 9 | 2 |
| `services/albaranes-persistencia/application/pipelines/persist_albaran_pipeline.py` | 22 | 4 |
| **Total** | **782** | **201** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 201 |
| Mutantes evaluados | 97 |
| Muertos | 73 |
| Supervivientes | 24 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 9541.0 s |
| SHA de HEAD medido | `6868b6e626f13fd6cdc1843830b6155eb79540b3` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_0/services/albaran-valoracion-api` | 133.3 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_0/services/albaran-valoracion-persist` | 102.9 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_0/services/albaranes-front` | 1321.1 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_0/services/albaranes-persistencia` | 384.2 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_1/services/albaran-valoracion-persist` | 104.8 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_1/services/albaranes-front` | 1239.6 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_2/services/albaran-valoracion-persist` | 104.9 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_2/services/albaranes-front` | 1238.8 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_3/services/albaran-valoracion-persist` | 104.9 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_3/services/albaranes-front` | 1234.0 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-133_klplzumh/wk_3/services/albaranes-persistencia` | 277.6 |
| Media por mutante evaluado (s) | 98.4 |
| Timeout efectivo por mutante (s) | 2643 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 201 generados → 97 candidatos, uno por línea |
| Muestreo | no: campaña completa (97 candidatos ≤ tope 100 del nivel `critico`) |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 217.8 (97 mutantes) |

## Cómo se juzgó

- Cada mutante con la **suite entera**, como en la 1.9.0: la selección de tests está apagada por defecto (en la suite del propio arnés costó más de lo que ahorró). Se enciende con `--con-seleccion` en la orden o con `mutacion.seleccion_de_tests: true` en `harness/rigor.local.json`; la orden manda sobre la clave.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

**Resumen del análisis (implementer, 2026-12-18).** Los 24 se reprodujeron a mano (mutación aplicada en el
fichero, la suite de HEAD `6868b6e6` en verde con ella; revertida después). Resultado: **13 huecos reales,
muertos** con tests nuevos (`315e823c`, `4208b3ad`): con cada mutante aplicado a mano, su test falla.
**11 equivalentes**, cada uno con una demostración ejecutable que pasa con el mutante aplicado (`315e823c`,
`4208b3ad` y el pase de hoy). **0 sin analizar.**

| # | Línea | Decisión |
|---|---|---|
| 1, 3, 4, 5, 8, 9, 10 | `sinteticas_sin_contrato.py` 96, 123, 125, 182, 241, 245, 259 | muertos |
| 12, 13, 14, 15 | `valoracion_directa.py` 187, 190, 201, 220 | muertos |
| 21, 22 | `valuation_builder.py` 446, 469 | muertos |
| 2, 6, 7 | `sinteticas_sin_contrato.py` 102, 188, 229 | equivalentes |
| 11, 16 | `valoracion_directa.py` 165, 224 | equivalentes |
| 17, 18, 19, 20, 23 | `valuation_builder.py` 375, 389, 398, 404, 485 | equivalentes |
| 24 | `review_repository.py` 3127 (sv4) | equivalente |

**Equivalentes aceptados por escrito por el humano el 2026-12-18** (respondió «Acepto» a las cuatro preguntas del líder, una por grupo: sv6 sintéticas 102/188/229, sv6 directa 165/224, sv6 builder 375/389/398/404/485 y sv4 3127):

1. `sinteticas_sin_contrato.py:102` `match is None` → `not match`: un `re.Match` siempre es verdadero.
2. `sinteticas_sin_contrato.py:188` índice `0` → `1` de la base: `sinteticas_de_codigo` lo descarta.
3. `sinteticas_sin_contrato.py:229` `ctx is not None` → `ctx`: un `ContextoLinea` (pydantic) siempre es verdadero.
4. `valoracion_directa.py:165` `cantidad is None` → `not cantidad`: los contenedores son `None` o ≥ 1, nunca 0.
5. `valoracion_directa.py:224` derivada `is not None` → verdad: un `DerivedContratoLineRecord` siempre es verdadero.
6–9. `valuation_builder.py:375, 389, 398, 404` `tarifa is not None` → `tarifa`: un `ContratoLineContextDto` siempre
   es verdadero (375 solo cambia un log).
10. `valuation_builder.py:485` `desig is not None` → `desig`: un `DesignacionHormigon` siempre es verdadero.
11. `review_repository.py:3127` `partida_de is not None` → `partida_de`: una función siempre es verdadera.

### 1. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:96` [entero]

- Original: `if pos >= 0 and not _RE_NEGACION.search(frase[:pos]):`
- Mutado:   `if pos >= 1 and not _RE_NEGACION.search(frase[:pos]):`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test ponía la clave (FIBRA, un aditivo) en la posición 0 de su frase: todos llevaban la designación delante. Con `>= 1` una frase que empieza por la clave no dispara S5/S7.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_s5_s7_la_clave_al_principio_de_la_frase_dispara` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 2. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:102` [veracidad]

- Original: `if match is None:`
- Mutado:   `if not match:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: `re.Match` no define `__bool__` ni `__len__`: todo match es verdadero, así que `match is None` y `not match` dan lo mismo para cualquier valor que devuelva `re.search` (un `Match` o `None`).
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_un_match_de_re_siempre_es_verdadero` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); pasa con el mutante aplicado, como debe.

### 3. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:123` [veracidad]

- Original: `if inicio is None or fin is None:`
- Mutado:   `if not inicio or fin is None:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test tenía una hora 00:00, que da 0 minutos: con `not inicio` la medianoche se tomaba por «sin hora» y S8 no salía.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_s8_horas_limite` (00:00 → 01:30 = 30 min; services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 4. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:125` [comparacion]

- Original: `if fin < inicio:`
- Mutado:   `if fin <= inicio:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test tenía inicio y fin en el mismo minuto; con `<=` se sumaba un día y salían 1380 min en vez de 0.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_s8_horas_limite` (10:00 → 10:00 = 0 min; services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 5. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:182` [comparacion]

- Original: `motivo=(f"incremento por año {anio}" if anio is not None`
- Mutado:   `motivo=(f"incremento por año {anio}" if anio is None`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Los tests de S1 miraban la descripción, no el motivo (`modifier_reason`), que lleva el año o «sin fecha del albarán».
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_s1_motivo_con_y_sin_fecha` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 6. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:188` [entero]

- Original: `bases=[(0, base)], albaran_by_id={mid: blanca},`
- Mutado:   `bases=[(1, base)], albaran_by_id={mid: blanca},`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: `sinteticas_de_codigo` descarta el índice de cada base (`for _, base in bases`): `(0, base)` y `(1, base)` dan la misma salida.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_el_indice_de_la_base_no_cuenta` (compara las dos salidas; services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); pasa con el mutante aplicado, como debe.

### 7. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:229` [veracidad]

- Original: `if ctx is not None and blanca.line_index not in con_extra_tiempo:`
- Mutado:   `if ctx and blanca.line_index not in con_extra_tiempo:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: `ctx` es `None` o un `ContextoLinea` (pydantic), que no define `__bool__` ni `__len__`: vacío también es verdadero. `ctx is not None` y `ctx` coinciden.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_un_contexto_linea_siempre_es_verdadero` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); pasa con el mutante aplicado, como debe.

### 8. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:241` [veracidad]

- Original: `faltan = None if leida is None else max(0.0, CARGA_MINIMA_M3 - float(leida))`
- Mutado:   `faltan = None if not leida else max(0.0, CARGA_MINIMA_M3 - float(leida))`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test leía 0 m³ con carga incompleta: con `not leida` faltaban `None` en vez de 6.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_s9_cantidad_leida_cero_faltan_seis` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 9. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:245` [veracidad]

- Original: `motivo=(f"carga incompleta (leída {leida if leida is not None else '—'}, "`
- Mutado:   `motivo=(f"carga incompleta (leída {leida if leida else '—'}, "`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: El motivo de S9 no se comprobaba; con 0 m³ leídos el mutante escribía «—».
> Decisión: **hueco real, muerto** con tests nuevos `test_f133_t11_s9_cantidad_leida_cero_faltan_seis` y `..._sin_cantidad_el_motivo_lo_dice` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 10. `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:259` [ternario]

- Original: `roles=(dto.rol_linea,) if dto.rol_linea else (), claves=claves_dedupe(dto),`
- Mutado:   `roles=(dto.rol_linea,) if not dto.rol_linea else (), claves=claves_dedupe(dto),`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Hoy hay una sola regla de residuos, así que el dedupe por rol nunca se ejercía; con el ternario invertido una segunda regla del mismo rol sin el LER en el texto se emitiría dos veces.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_s12_dedupe_por_rol_entre_reglas` (añade una segunda regla con `monkeypatch`; services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 11. `services/albaran-valoracion-persist/application/services/valoracion_directa.py:165` [veracidad]

- Original: `if cantidad is None:`
- Mutado:   `if not cantidad:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: `calcular_contenedores_residuos` devuelve `None` o un entero ≥ 1 (explícitos exigen ≥ 1, el volumen redondea hacia arriba, la resta exige ≥ 1): `cantidad` nunca es 0.0, así que `is None` y `not` coinciden.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_nunca_hay_cero_contenedores` (recorre los casos límite; services/albaran-valoracion-persist/tests/test_f133_sinteticas.py, `4208b3ad`); pasa con el mutante aplicado, como debe.

### 12. `services/albaran-valoracion-persist/application/services/valoracion_directa.py:187` [booleano]

- Original: `unidad_category_match=True,`
- Mutado:   `unidad_category_match=False,`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test miraba `unidad_category_match` de la sintética.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_r33_sinteticas_con_su_razon_y_la_unidad_casada` (services/albaran-valoracion-persist/tests/test_f133_sinteticas.py, `4208b3ad`); con el mutante aplicado a mano, el test falla.

### 13. `services/albaran-valoracion-persist/application/services/valoracion_directa.py:190` [veracidad]

- Original: `factor_conversion=1.0 if cantidad is not None else None,`
- Mutado:   `factor_conversion=1.0 if cantidad else None,`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ninguna sintética con cantidad 0 (S8 con 0 min de exceso): con `if cantidad` el factor salía nulo.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_r33_s8_con_cero_minutos_cantidad_cero_y_factor_uno` (services/albaran-valoracion-persist/tests/test_f133_sinteticas.py, `315e823c`); con el mutante aplicado a mano, el test falla.

### 14. `services/albaran-valoracion-persist/application/services/valoracion_directa.py:201` [logico]

- Original: `ia_reasoning=dto.razon_corta or None,`
- Mutado:   `ia_reasoning=dto.razon_corta and None,`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test miraba `ia_reasoning` de las sintéticas (R13 solo lo exigía nulo en las `from_albaran`).
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_r33_sinteticas_con_su_razon_y_la_unidad_casada` (services/albaran-valoracion-persist/tests/test_f133_sinteticas.py, `4208b3ad`); con el mutante aplicado a mano, el test falla.

### 15. `services/albaran-valoracion-persist/application/services/valoracion_directa.py:220` [logico]

- Original: `if linea.line_kind != "synthetic_modifier" or blanca is None:`
- Mutado:   `if linea.line_kind != "synthetic_modifier" and blanca is None:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test pasaba una sintética sin su blanca a `alinear_sinteticas`; con `and` se intentaba leer la partida de `None`.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_alinear_deja_la_sintetica_huerfana_como_esta` (services/albaran-valoracion-persist/tests/test_f133_sinteticas.py, `4208b3ad`); con el mutante aplicado a mano, el test falla.

### 16. `services/albaran-valoracion-persist/application/services/valoracion_directa.py:224` [veracidad]

- Original: `if linea.derived_contrato_line_record is not None:`
- Mutado:   `if linea.derived_contrato_line_record:`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: La derivada es `None` o un `DerivedContratoLineRecord` (dataclass sin `__bool__` ni `__len__`, siempre verdadero): las dos condiciones coinciden.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_una_derivada_siempre_es_verdadera` (services/albaran-valoracion-persist/tests/test_f133_sinteticas.py, `4208b3ad`); pasa con el mutante aplicado, como debe.

### 17. `services/albaran-valoracion-persist/application/services/valuation_builder.py:375` [veracidad]

- Original: `"sí" if tarifa is not None else "no",`
- Mutado:   `"sí" if tarifa else "no",`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Solo cambia el texto del log, y además `tarifa` es `None` o un `ContratoLineContextDto` (pydantic, siempre verdadero): `tarifa` y `tarifa is not None` coinciden. Código extraído tal cual en T17.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_una_tarifa_siempre_es_verdadera` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `4208b3ad`); pasa con el mutante aplicado, como debe.

### 18. `services/albaran-valoracion-persist/application/services/valuation_builder.py:389` [veracidad]

- Original: `"semantic" if tarifa is not None else "no_match"`
- Mutado:   `"semantic" if tarifa else "no_match"`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Igual que la 375: `tarifa` es `None` o un `ContratoLineContextDto` sin `__bool__` ni `__len__`.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con misma demostración ejecutable `test_f133_t11_equivalente_una_tarifa_siempre_es_verdadera` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `4208b3ad`); pasa con el mutante aplicado, como debe.

### 19. `services/albaran-valoracion-persist/application/services/valuation_builder.py:398` [veracidad]

- Original: `tarifa.precio_unitario if tarifa is not None else None`
- Mutado:   `tarifa.precio_unitario if tarifa else None`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Igual que la 375 (precio de la tarifa).
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con misma demostración ejecutable `test_f133_t11_equivalente_una_tarifa_siempre_es_verdadera` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `4208b3ad`); pasa con el mutante aplicado, como debe.

### 20. `services/albaran-valoracion-persist/application/services/valuation_builder.py:404` [veracidad]

- Original: `"" if tarifa is not None`
- Mutado:   `"" if tarifa`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Igual que la 375 (texto de `razon_corta`).
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con misma demostración ejecutable `test_f133_t11_equivalente_una_tarifa_siempre_es_verdadera` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `4208b3ad`); pasa con el mutante aplicado, como debe.

### 21. `services/albaran-valoracion-persist/application/services/valuation_builder.py:446` [logico]

- Original: `getattr(ctx, "descripcion_extendida", None) or "",`
- Mutado:   `getattr(ctx, "descripcion_extendida", None) and "",`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: La red de código (extraída en T17) no tenía ningún test con la designación solo en `descripcion_extendida`; con `and ""` se perdía ese texto.
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_red_de_codigo_lee_la_descripcion_extendida` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `4208b3ad`); con el mutante aplicado a mano, el test falla.

### 22. `services/albaran-valoracion-persist/application/services/valuation_builder.py:469` [logico]

- Original: `or _tarifa_por_claves(contrato_lines, todas=(nombre,))`
- Mutado:   `and _tarifa_por_claves(contrato_lines, todas=(nombre,))`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: Ningún test tarifaba la consistencia solo por su nombre (línea de contrato sin «CONSISTENCIA»).
> Decisión: **hueco real, muerto** con test nuevo `test_f133_t11_red_de_codigo_tarifa_solo_por_el_nombre` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, `4208b3ad`); con el mutante aplicado a mano, el test falla.

### 23. `services/albaran-valoracion-persist/application/services/valuation_builder.py:485` [veracidad]

- Original: `desig is not None`
- Mutado:   `desig`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: `desig` es `None` o un `DesignacionHormigon` (dataclass congelado sin `__bool__` ni `__len__`): `desig` y `desig is not None` coinciden.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_una_designacion_siempre_es_verdadera` (services/albaran-valoracion-persist/tests/test_f133_sinteticas_sin_contrato.py, este pase); pasa con el mutante aplicado, como debe.

### 24. `services/albaranes-front/infrastructure/database/review_repository.py:3127` [veracidad]

- Original: `partida_de(partida_albaran) if partida_de is not None`
- Mutado:   `partida_de(partida_albaran) if partida_de`
- Juicio: MEDIDO

#### Análisis (implementer, 2026-12-18)

> Reproducido a mano: sobrevivía a la suite de HEAD `6868b6e6`.
> Por qué ningún test lo caza: `partida_de` es `None` o la función que da `ReviewService._partida_para_nueva`; una función es siempre verdadera, así que `partida_de` y `partida_de is not None` coinciden.
> Decisión: **mutante equivalente** (aceptado por escrito por el humano el 2026-12-18), con demostración ejecutable `test_f133_t11_equivalente_partida_de_siempre_es_verdadera` (services/albaranes-front/tests/test_f133_ficha.py, este pase); pasa con el mutante aplicado, como debe.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:96` | entero | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:102` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:123` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:125` | comparacion | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:182` | comparacion | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:188` | entero | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:229` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:241` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:245` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py:259` | ternario | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py:165` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py:187` | booleano | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py:190` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py:201` | logico | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py:220` | logico | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valoracion_directa.py:224` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py:375` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py:389` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py:398` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py:404` | veracidad | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py:446` | logico | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py:469` | logico | superviviente | 0 |
| `services/albaran-valoracion-persist/application/services/valuation_builder.py:485` | veracidad | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/review_repository.py:3127` | veracidad | superviviente | 0 |

