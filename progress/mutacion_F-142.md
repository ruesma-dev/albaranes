<!-- progress/mutacion_F-142.md -->
# F-142 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-142 --workers 4 --con-seleccion` el 2026-12-16 19:42.

## Alcance

Origen del diff: **rama** (`573a3e1a7d888d347251503e187df6ce25196394` .. `feature/F-142-alias-proveedor`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaranes-comun/ruesma_comun/__init__.py` | 1 | 0 — sin mutantes |
| `services/albaranes-comun/ruesma_comun/proveedores/__init__.py` | 14 | 0 — sin mutantes |
| `services/albaranes-comun/ruesma_comun/proveedores/alias.py` | 93 | 21 |
| `services/albaranes-comun/ruesma_comun/proveedores/identificador.py` | 22 | 16 |
| `services/albaranes-front/application/services/proveedor_alias_service.py` | 252 | 50 |
| `services/albaranes-front/config/settings.py` | 7 | 2 |
| `services/albaranes-front/domain/models/alias_models.py` | 59 | 3 |
| `services/albaranes-front/infrastructure/database/proveedor_alias_repository.py` | 144 | 13 |
| `services/albaranes-front/interface_adapters/web/app.py` | 76 | 4 |
| `services/albaranes-persistencia/application/services/contrato_enrichment_service.py` | 360 | 57 |
| `services/albaranes-persistencia/application/services/similitud_proveedor.py` | 3 | 0 — sin mutantes |
| `services/albaranes-persistencia/domain/models/header_resolution_models.py` | 11 | 0 — sin mutantes |
| `services/albaranes-persistencia/domain/ports/contrato_merge_repository_port.py` | 17 | 0 — sin mutantes |
| `services/albaranes-persistencia/domain/ports/proveedor_alias_port.py` | 21 | 0 — sin mutantes |
| `services/albaranes-persistencia/infrastructure/database/phase2_ddl.py` | 91 | 2 |
| `services/albaranes-persistencia/infrastructure/database/schema_contribution.py` | 2 | 0 — sin mutantes |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py` | 112 | 14 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_proveedor_alias_repository.py` | 37 | 3 |
| `services/albaranes-persistencia/interface_adapters/api/app.py` | 6 | 0 — sin mutantes |
| `services/albaranes-persistencia/interface_adapters/composition.py` | 6 | 0 — sin mutantes |
| **Total** | **1334** | **185** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 185 |
| Mutantes evaluados | 100 |
| Muertos | 84 |
| Supervivientes | 16 (2 podados sin ejecutar, 14 medidos) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 8151.9 s |
| SHA de HEAD medido | `6f300d5409095bbf01faf80477776ca5afa74d80` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_0/services/albaranes-comun` | 200.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_0/services/albaranes-front` | 836.8 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_0/services/albaranes-persistencia` | 71.1 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_1/services/albaranes-comun` | 226.5 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_1/services/albaranes-front` | 830.8 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_1/services/albaranes-persistencia` | 73.3 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_2/services/albaranes-comun` | 218.5 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_2/services/albaranes-front` | 847.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_2/services/albaranes-persistencia` | 73.0 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_3/services/albaranes-comun` | 226.2 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_3/services/albaranes-front` | 813.1 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-142_a5vxbev5/wk_3/services/albaranes-persistencia` | 72.9 |
| Media por mutante evaluado (s) | 81.5 |
| Timeout efectivo por mutante (s) | 1695 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 185 generados → 115 candidatos, uno por línea |
| Muestreo | sí — 100 de 115 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 115 candidatos, acotado a [100, 300] |
| Selección de tests | activa — mapa línea -> tests, poda y subconjuntos validados |
| SHA del mapa | `6f300d5409095bbf01faf80477776ca5afa74d80` |
| Medición del mapa (s) | `services/albaranes-comun`: 352.8; `services/albaranes-front`: 1085.0; `services/albaranes-persistencia`: 182.2 |
| Tests en la suite | `services/albaranes-comun`: 1521; `services/albaranes-front`: 2620; `services/albaranes-persistencia`: 1686 |
| Tamaño medio del subconjunto | 27.6 tests (92 mutantes) |
| Revalidados con la suite entera | 10 (0 murieron al revalidar) |
| Subconjuntos descartados | 0 |
| Podados (sin ejecutar) | 2 |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | 1694.9 |
| Media por mutante juzgado con la suite entera (s) | 497.0 (16 mutantes) |

## Cómo se juzgó

- **PODADO**: ningún proceso medido ejecuta la sentencia del mutante, así que no puede cambiar ninguna ejecución; es superviviente sin escribirlo ni correr nada. Un PODADO necesita la misma justificación escrita que uno medido. Riesgo residual: un subproceso que no hereda el entorno o usa otro intérprete no se mide, y sus líneas parecerían no ejecutadas; `--sin-seleccion` lo descarta.
- El **muerto** del subconjunto **no se revalida**: ese subconjunto se corrió antes SIN mutar y salió verde, así que el test que cae lo hace por el mutante, y ese test también está en la suite entera.
- Lo que el subconjunto no mata (superviviente, timeout, indeterminado) **sí se revalida** con la suite entera y el mutante aún aplicado: que no caiga ninguno de sus tests no prueba que no caiga ninguno de la suite, y el veredicto que cuenta es el de la suite entera.
- El **timeout** por mutante sigue saliendo de la **línea base** de la suite entera: es la única medida tomada con la contención de los W workers; un subconjunto no tiene base propia, medirla costaría más de lo que ahorra, y un mutante que cuelga cuelga igual con dos tests que con doscientos.


## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `services/albaranes-comun/ruesma_comun/proveedores/alias.py:29` [veracidad]

- Original: `return cifs_propios if cifs_propios is not None else _cifs_propios_por_defecto(None)`
- Mutado:   `return cifs_propios if cifs_propios else _cifs_propios_por_defecto(None)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Ningún test pasaba un conjunto de CIF propios VACÍO: con `None` y con uno no vacío las dos versiones coinciden.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): comun `test_f142_mutacion_lista_de_propios_vacia_es_ninguno_y_no_la_de_por_defecto`.

### 2. `services/albaranes-front/application/services/proveedor_alias_service.py:67` [entero]

- Original: `n_min: int = 3,`
- Mutado:   `n_min: int = 4,`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Todos los tests construían el servicio con `n_min=3` explícito (el helper `_servicio`); el defecto del constructor no se ejercía.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_el_minimo_por_defecto_del_servicio_es_tres`.

### 3. `services/albaranes-front/application/services/proveedor_alias_service.py:73` [veracidad]

- Original: `self._propios = propios if propios is not None else cifs_propios(None)`
- Mutado:   `self._propios = propios if propios else cifs_propios(None)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que `alias.py:29`: nadie pasaba `propios=frozenset()`.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_propios_vacio_es_ninguno_y_no_los_de_por_defecto`.

### 4. `services/albaranes-front/application/services/proveedor_alias_service.py:97` [veracidad]

- Original: `minimo = self._n_min if n_min is None else n_min`
- Mutado:   `minimo = self._n_min if not n_min else n_min`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Solo difieren con `n_min=0` explícito, que ningún test pasaba (la configuración exige `ge=2`).
> Decisión: Hueco real (contrato del método). test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_n_min_explicito_manda_aunque_sea_cero`.

### 5. `services/albaranes-front/domain/models/alias_models.py:28` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Ningún test intentaba modificar un modelo: la inmutabilidad no se comprobaba.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_los_modelos_de_alias_son_inmutables` (parametrizado: `ParAlias`, `SugerenciaAlias`, `ListadoAlias`; cada mutante hace caer su caso).

### 6. `services/albaranes-front/domain/models/alias_models.py:40` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Ningún test intentaba modificar un modelo: la inmutabilidad no se comprobaba.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_los_modelos_de_alias_son_inmutables` (parametrizado: `ParAlias`, `SugerenciaAlias`, `ListadoAlias`; cada mutante hace caer su caso).

### 7. `services/albaranes-front/domain/models/alias_models.py:53` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Ningún test intentaba modificar un modelo: la inmutabilidad no se comprobaba.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_los_modelos_de_alias_son_inmutables` (parametrizado: `ParAlias`, `SugerenciaAlias`, `ListadoAlias`; cada mutante hace caer su caso).

### 8. `services/albaranes-front/interface_adapters/web/app.py:865` [booleano]

- Original: `@app.post("/alias/crear", include_in_schema=False)`
- Mutado:   `@app.post("/alias/crear", include_in_schema=True)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `include_in_schema` solo cambia el OpenAPI; ningún test lo miraba.
> Decisión: Hueco real (los POST de formulario de sv4 no son API). test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_los_post_de_formulario_no_salen_en_el_esquema`, que cae con cada una de las tres rutas.

### 9. `services/albaranes-front/interface_adapters/web/app.py:875` [booleano]

- Original: `@app.post("/alias/editar", include_in_schema=False)`
- Mutado:   `@app.post("/alias/editar", include_in_schema=True)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `include_in_schema` solo cambia el OpenAPI; ningún test lo miraba.
> Decisión: Hueco real (los POST de formulario de sv4 no son API). test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_los_post_de_formulario_no_salen_en_el_esquema`, que cae con cada una de las tres rutas.

### 10. `services/albaranes-front/interface_adapters/web/app.py:890` [booleano]

- Original: `@app.post("/alias/quitar", include_in_schema=False)`
- Mutado:   `@app.post("/alias/quitar", include_in_schema=True)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `include_in_schema` solo cambia el OpenAPI; ningún test lo miraba.
> Decisión: Hueco real (los POST de formulario de sv4 no son API). test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv4 `test_f142_mutacion_los_post_de_formulario_no_salen_en_el_esquema`, que cae con cada una de las tres rutas.

### 11. `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:128` [comparacion]

- Original: `type(alias).__name__ if alias is not None else "None",`
- Mutado:   `type(alias).__name__ if alias is None else "None",`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Es la línea de log del arranque; ningún test la leía.
> Decisión: Hueco real: dice tras desplegar si el puerto de alias está cableado (R17, T16). test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv3 `test_f142_mutacion_el_arranque_dice_si_hay_puerto_de_alias`.

### 12. `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:333` [entero]

- Original: `return 0`
- Mutado:   `return 1`
- Juicio: PODADO (sin ejecutar: ningún proceso medido ejecuta su sentencia)

#### Análisis

> Por qué ningún test lo caza: Rama sin ejecutar: alias aplicado desde la caché, copia fallida y Sigrid falla con el alias.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv3 `test_f142_mutacion_alias_de_cache_sin_copiar_y_sigrid_falla_sella_error_con_el_alias` (devuelve 0, sello `error` con el alias, sin contratos).

### 13. `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:362` [veracidad]

- Original: `if alias_sigrid is not None:`
- Mutado:   `if alias_sigrid:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `alias_sigrid` es `None` o un CIF devuelto por `_resolver_paso`, que solo devuelve CIF de `cifs_alias`; esos salen de `alias_de`, que descarta los vacíos (`if otro and ...`). Nunca es `""`, así que `is not None` y la veracidad coinciden.
> Decisión: Mutante EQUIVALENTE.

### 14. `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:731` [veracidad]

- Original: `if self._alias is None:`
- Mutado:   `if not self._alias:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `self._alias` es `None` o un `ProveedorAliasPort`; ni el Protocol ni su única implementación (`SqlAlchemyProveedorAliasRepository`, solo `__init__` y `alias_de`) definen `__bool__` ni `__len__`, así que cualquier instancia es verdadera.
> Decisión: Mutante EQUIVALENTE.

### 15. `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:806` [veracidad]

- Original: `if lector is None:`
- Mutado:   `if not lector:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `lector` es `getattr(repo, "get_merge_header_for_resolution", None)`: `None` o un método ligado, que siempre es verdadero.
> Decisión: Mutante EQUIVALENTE.

### 16. `services/albaranes-persistencia/infrastructure/database/phase2_ddl.py:234` [booleano]

- Original: `return True`
- Mutado:   `return False`
- Juicio: PODADO (sin ejecutar: ningún proceso medido ejecuta su sentencia)

#### Análisis

> Por qué ningún test lo caza: Rama sin ejecutar: `has_table` fallando.
> Decisión: Hueco real. test nuevo, verificado a mano (mutación aplicada en el árbol ⇒ el test cae; revertida ⇒ verde): sv3 `test_f142_mutacion_si_no_se_sabe_si_existe_la_tabla_no_se_siembra` (tabla creada, vacía, error en el log).

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaranes-comun/ruesma_comun/proveedores/alias.py:29` | veracidad | superviviente | 0 |
| `services/albaranes-front/application/services/proveedor_alias_service.py:67` | entero | superviviente | 0 |
| `services/albaranes-front/application/services/proveedor_alias_service.py:73` | veracidad | superviviente | 0 |
| `services/albaranes-front/application/services/proveedor_alias_service.py:97` | veracidad | superviviente | 0 |
| `services/albaranes-front/domain/models/alias_models.py:28` | booleano | superviviente | 0 |
| `services/albaranes-front/domain/models/alias_models.py:40` | booleano | superviviente | 0 |
| `services/albaranes-front/domain/models/alias_models.py:53` | booleano | superviviente | 0 |
| `services/albaranes-front/interface_adapters/web/app.py:865` | booleano | superviviente | 0 |
| `services/albaranes-front/interface_adapters/web/app.py:875` | booleano | superviviente | 0 |
| `services/albaranes-front/interface_adapters/web/app.py:890` | booleano | superviviente | 0 |
| `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:128` | comparacion | superviviente | 0 |
| `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:333` | entero | superviviente | sin ejecutar |
| `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:362` | veracidad | superviviente | 0 |
| `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:731` | veracidad | superviviente | 0 |
| `services/albaranes-persistencia/application/services/contrato_enrichment_service.py:806` | veracidad | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/phase2_ddl.py:234` | booleano | superviviente | sin ejecutar |

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `services/albaranes-comun/ruesma_comun/__init__.py` — 1 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Solo la cadena `__version__ = "0.15.0"`. La cubre `test_f142_alias.py::test_f142_version_*` (RED de T2).

### `services/albaranes-comun/ruesma_comun/proveedores/__init__.py` — 14 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Solo imports y `__all__` (reexporta `alias_de`, `par_canonico`, `validar_par`, `distancia_edicion`). Lo cubren los imports de `test_f142_alias.py` (RED de T2: `ImportError`).

### `services/albaranes-persistencia/application/services/similitud_proveedor.py` — 3 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Solo el import de `distancia_edicion` desde comun en lugar de la definición local. Lo cubre `test_f142_r27_*` (sv3 reexporta la de comun) y la suite de F-073.

### `services/albaranes-persistencia/domain/models/header_resolution_models.py` — 11 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Solo constantes de cadena (`MOTIVO_PROVEEDOR_ALIAS`, prefijos de nota); las comprueban `test_f142_r8_*` y `test_f142_r11_*` por su texto.

### `services/albaranes-persistencia/domain/ports/contrato_merge_repository_port.py` — 17 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Solo la firma `aplicar_alias_proveedor` de un Protocol (sin cuerpo ejecutable). La comprueba el cruce de dobles con el original de la review y `test_f142_r8_*` sobre el repositorio real.

### `services/albaranes-persistencia/domain/ports/proveedor_alias_port.py` — 21 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Protocol y docstring, sin cuerpo ejecutable. Lo cubre `test_f142_r19_cumple_el_puerto` (RED de T3).

### `services/albaranes-persistencia/infrastructure/database/schema_contribution.py` — 2 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Solo docstring. Lo cubre `test_f142_r18_schema_contribution_documenta_la_tabla`.

### `services/albaranes-persistencia/interface_adapters/api/app.py` — 6 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Solo el import y el kwarg `alias=SqlAlchemyProveedorAliasRepository(session_factory)` del arranque. Lo cubre `test_f142_r17_los_dos_puntos_de_composicion_inyectan_el_puerto` (RED de T7) y, en ejecución, la línea de arranque (`test_f142_mutacion_el_arranque_dice_si_hay_puerto_de_alias`).

### `services/albaranes-persistencia/interface_adapters/composition.py` — 6 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: Igual que `api/app.py`: import y kwarg; `test_f142_r17_*` (RED de T7).

