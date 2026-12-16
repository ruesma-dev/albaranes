# F-142 · Informe del implementer (`critico`)

Rama `feature/F-142-alias-proveedor` (worktree `../albaranes-F-142`), desde `8e547120`. Spec
`specs/F-142-alias-proveedor/` aprobada el 2026-12-15 con la (a) en D1–D14.

## 1. Qué cambió

- **comun 0.15.0** (`ruesma_comun.proveedores.alias`): `par_canonico`, `validar_par`, `alias_de` (R1–R3);
  `distancia_edicion` sube de sv3 a `proveedores.identificador` y sv3 la reexporta (R27).
- **sv3**: tabla `proveedor_alias` en `_PHASE2_DDL` con la semilla Corredor SOLO si la tabla no existía en ese
  arranque (R18); repositorio de alias y puerto (R19); `aplicar_alias_proveedor` y depuración de
  `proveedor_alias:` (R8, R15); `ContratoEnrichmentService` busca caché(leído) → Sigrid(leído) → caché(alias) →
  Sigrid(alias) (orden de la review 1, §10), pasa el merge al alias ANTES de guardar contratos y sella con el CIF efectivo (R5–R14);
  inyección en `composition.py` y `api/app.py` (R16, R17).
- **sv4**: pestaña «Alias» (`/alias`, entrada del menú tras «Proveedores»): listado, alta, «Editar» en un
  `<details>`, «Quitar» con confirmación nativa y sugerencias con «Confirmar» (R20–R28); `ALIAS_SUGERENCIA_MIN`.
- **docs**: regla 30 de `docs/ARCHITECTURE.md`; `azure-apps/albaranes.md` §2 y §18 (commit `dfac06eb`, sin push).

Commits: `957e488c` (spec aprobada, in_progress, F-136 a `blocked` en esta rama), T1 `1905870a`, T2 `aa71c658`,
T3 `5da1e5c4`, T4 `e88c9be7`, T5 `e24ed7ab`, T6 `20b8e6a8`, T7 `2324c089`, T8 `9a866b1e`, T9 `78a684d6`,
T10 `e08f2d98`, T11 `6e763582`.

## 2. Ficheros

Lista completa: `git diff --stat 573a3e1a..feature/F-142-alias-proveedor`. Nuevos: comun `proveedores/alias.py`;
sv3 `domain/ports/proveedor_alias_port.py`, `infrastructure/database/sqlalchemy_proveedor_alias_repository.py`; sv4
`application/services/proveedor_alias_service.py`, `domain/models/alias_models.py`,
`infrastructure/database/proveedor_alias_repository.py`, `templates/alias.html`; tests `test_f142_*` y los dobles
`f142_dobles.py` (sv3) y `f142_bbdd.py` (sv4). Modificados: `contrato_enrichment_service.py`, `phase2_ddl.py`,
`sqlalchemy_albaran_repository.py`, el arranque de sv3 y sv4, `base.html`, `settings.py`, comun 0.15.0 y el test de
versión de F-117 («desde 0.14.0», como F-141), `docs/ARCHITECTURE.md` y la spec.

## 3. Decisiones de diseño y desviaciones (justificadas)

1. **`depurar_motivos_proveedor` conserva su firma** `(json, retiro_correccion)`: los tests de F-062 comparan la
   tupla. La marca nueva va en `depurar_motivos_proveedor_con_alias` → `(json, retiro_correccion, retiro_alias)`,
   que usan `retirar_motivos_proveedor` (quita la nota `[ALIAS] Proveedor`, R15) y `aplicar_alias_proveedor`.
2. **`aplicar_alias_proveedor` con SQL `text()`** (no ORM): misma transacción y misma conducta que la de F-062; si
   la depuración retira una corrección `proveedor_cif_corregido:` caducada, quita también su nota `[CORREGIDO]`.
3. **El puerto de alias se lee tarde**: solo cuando el leído falla en un paso, y una sola vez por búsqueda (design
   lo leía tras validar CIF y obra). Con contratos del leído no hay ni una consulta más (R6 más estricto). Recibe
   el CIF normalizado.
4. **`_resolver_paso` devuelve `(cif_alias, resultado)` y la ambigüedad lanza `_AliasAmbiguo`** (interna) en vez
   de devolver la lista de candidatos: el llamador cierra con la nota y el sello en un solo sitio.
5. **Texto de la nota**: «…o quita el alias en «Alias»» (design decía «Proveedores»; con D11 la pestaña es «Alias»).
6. **El aviso `[AVISO] Alias` anterior se retira** cada vez que se vuelven a evaluar los alias (si sigue habiendo
   ambigüedad, se vuelve a poner): sin esto, un aviso viejo contradiría un alias ya resuelto.
7. **Semilla**: `INSERT … ON CONFLICT (cif, cif_alias) DO NOTHING` dentro de la misma transacción del DDL, solo si
   `inspect(engine).has_table` dijo que no existía; dos réplicas que arrancan a la vez no tumban su DDL. Si no se
   puede comprobar, no se siembra (peor que vuelva tras quitarla que que falte; T14 lo comprueba).
8. **Alias aplicado desde la caché pero sin poder copiar el contrato**: la búsqueda sigue a Sigrid con el alias
   (ya es el CIF del merge) y no vuelve a probar alias (test `..._sin_poder_copiar_sigue_a_sigrid_con_el_alias`).
9. **sv4**: `listar()` devuelve `ListadoAlias(pares, sugerencias, aviso)` (design: `list | AvisoTabla`); el servicio
   se construye por petición con `app.state.sigrid_lookup_client`. «Tabla inexistente» solo cuando el error de BBDD
   nombra `proveedor_alias` (o `undo_log` en las sugerencias); cualquier otro error se propaga (test R24).
   Editar a un par igual al viejo vuelve a guardarlo (quien edita, fecha y nombres de Sigrid).
10. **Choques con las ramas en paralelo** (los resuelve el líder en el rebase): comun **0.15.0** (F-137 y F-141 suben
    a la misma), **regla 30** de `ARCHITECTURE.md` (F-137 y F-141 también la usan) y `contrato_enrichment_service.py`
    (F-141): el diff de F-142 ahí son los pasos A/B, `_leer_cache`/`_copiar_cache_al_merge` y `cif_efectivo`.
11. `contrato_refetch_service.py` no se toca (design §3): su mensaje al revisor sigue nombrando el CIF leído.

## 4. Tests por requisito

| Req. | Tests |
|---|---|
| R1–R3, R27 | comun `test_f142_alias.py` (`r1_*`, `r2_*`, `r3_*`, `r27_*`, versión) |
| R4 | sv3 `test_f142_caracterizacion.py` (a–f; verde en el código de `dev`, T1) |
| R5–R7, R9, R11–R14, R17 | sv3 `test_f142_alias_busqueda.py` (orden de llamadas registrado) |
| R8, R15, R18, R19 | sv3 `test_f142_repositorio.py` (SQLite, SQL real; semilla por `apply_phase2_ddl`) |
| R10 | sv3 `test_f142_alias_busqueda.py::test_f142_r10_*` (repositorio real + alias real sobre SQLite, con y sin `force_refetch`) |
| R16 | `r16_*`: `reenrich_by_merge_id`, `ContratoRefetchService.refetch` y las tres rutas del pipeline |
| R20–R28 | sv4 `test_f142_alias_pagina.py` (servicio y repositorio sobre SQLite con el DDL de sv3 leído por `ast`; rutas con `TestClient`) |

## 5. Fase RED (comandos reales; trazas recortadas)

Todos con `PYTHONPATH=C:\Users\pgris\PycharmProjects\albaranes-F-142\services\albaranes-comun` y el `python` del
`.venv` (sv4: el suyo).

**T2 (comun)** `python -m pytest tests/test_f142_alias.py -q`
```
E   ImportError: cannot import name 'distancia_edicion' from 'ruesma_comun.proveedores' (...albaranes-F-142\services\albaranes-comun\ruesma_comun\proveedores\__init__.py)
ERROR tests/test_f142_alias.py
1 error in 0.60s
```
**T3 (sv3)** `python -m pytest tests/test_f142_repositorio.py -q -k "r18 or r19"`
```
E       ModuleNotFoundError: No module named 'domain.ports.proveedor_alias_port'
FAILED tests/test_f142_repositorio.py::test_f142_r18_primer_arranque_crea_la_tabla_con_la_semilla
FAILED tests/test_f142_repositorio.py::test_f142_r18_quitar_la_semilla_no_la_resucita
10 failed, 3 errors in 3.64s
```
**T4 (sv3)** `python -m pytest tests/test_f142_repositorio.py -q -k "r8 or r15"`
```
tests\test_f142_repositorio.py:273: AttributeError
FAILED tests/test_f142_repositorio.py::test_f142_r8_aplica_cif_nombre_origen_motivo_y_nota
FAILED tests/test_f142_repositorio.py::test_f142_r15_retirar_motivos_quita_la_nota_de_alias
15 failed, 13 deselected in 4.82s
```
**T5 (sv3, el núcleo)** `python -m pytest tests/test_f142_alias_busqueda.py -q`
```
E       TypeError: ContratoEnrichmentService.__init__() got an unexpected keyword argument 'alias'
FAILED tests/test_f142_alias_busqueda.py::test_f142_r13_sigrid_falla_sella_error_con_el_leido_sin_alias[B20000002]
FAILED tests/test_f142_alias_busqueda.py::test_f142_r14_idempotente_la_segunda_busqueda_encuentra_con_el_leido[False]
27 failed, 1 passed in 3.32s
```
(El que pasaba era `r17_sin_puerto_*`, la conducta de antes.) **T6** (R10) se escribió tras T5 y pasó a la primera:
su RED es la de T5 (el servicio no tenía alias).

**T7 (sv3)** `python -m pytest tests/test_f142_alias_busqueda.py -q -k "r16 or r17"`
```
tests\test_f142_alias_busqueda.py:522: AssertionError
FAILED tests/test_f142_alias_busqueda.py::test_f142_r17_los_dos_puntos_de_composicion_inyectan_el_puerto[interface_adapters/composition.py]
FAILED tests/test_f142_alias_busqueda.py::test_f142_r17_los_dos_puntos_de_composicion_inyectan_el_puerto[interface_adapters/api/app.py]
2 failed, 4 passed, 31 deselected in 2.22s
```
(Los 4 de R16 ya pasaban: las rutas heredan el alias del servicio de T5, que es lo que dice design §3.)

**T8 (sv4)** `python -m pytest tests/test_f142_alias_pagina.py -q` → `44 failed in 10.33s`
(`ModuleNotFoundError: application.services.proveedor_alias_service`).
**T9 (sv4)** mismo comando → `12 failed, 44 passed` (las 12 de rutas, plantilla y menú; 404 en `/alias`).

Tras el código, en verde: comun `test_f142_alias.py` 27 passed; sv3 `test_f142_*` 73 passed; sv4
`test_f142_alias_pagina.py` 56 passed.

## 6. Salida de `bash harness/init.sh`

Comando: `PYTHONPATH=C:\Users\pgris\PycharmProjects\albaranes-F-142\services\albaranes-comun bash harness/init.sh`
(HEAD `6e763582`). **Resultado real: exit 1, «3 comprobaciones fallidas»**, las tres explicadas y ninguna de F-142:

1. Raíz: `1 failed, 2058 passed, 18 skipped in 1677.54s`. El único rojo es
   `tests/test_f059_ejecucion.py::test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (máquina cargada: había otras
   ramas en paralelo). Aparte: `python -m pytest tests/test_f059_ejecucion.py` → `98 passed in 33.93s`.
2. sv3: `1 failed, 394 passed` y para (`-x`) en `test_f052_t19_script_arranca_como_script_desde_otra_carpeta`,
   **artefacto del worktree**: quita `PYTHONPATH` y lanza el script con el `.venv` (junction al árbol principal), cuya
   comun editable es la de `dev`, sin `distancia_edicion`. Pasará tras la fusión. Sin él: `1680 passed, 1 deselected`.
3. `PUERTA COBERTURA` 69,9 %, por el 2 (el `coverage.json` de sv3 paró en el test 395). Rehecho con la suite
   completa: **`PUERTA COBERTURA: 95.4% (460/482, umbral 90%)`**.

Resto en verde: sv1 514, sv2 586, sv4 2618, sv5 149, sv6 706, sv9 1219, comun 1516 (+5 skipped); `PUERTA TAMAÑO`
(requirements 143/150, design 216/250, impl 161/220); `PUERTA CARRIL` N/A (critico); `CAPA E2E` N/A; rama correcta.
**Para el líder**: el verde formal de init.sh llegará en `dev` tras la fusión (o con la comun del worktree
instalada en un `.venv` propio); conviene repetirlo allí.

## 7. MANUAL pendientes y qué queda fuera

T0 (opcional), T13, T14, T15 y T16, con su comando exacto, en `progress/current.md` (entrada de F-142, H3). Fuera
(spec §E): sv9, sigrid-api, sv5, sv6, resolución sin CIF (D8), combo de la ficha (D7), F-144. Falta: T13–T16 y el
push del humano (rama y `azure-apps` `dfac06eb`, `d0a9878`).

## 9. Evidencias

| Evidencia | Valor real |
|---|---|
| Tests ejecutados | raíz 2058 passed + 1 failed (f059, verde aparte: 98 passed); sv3 1680 passed (1 deselected, artefacto); sv4 2618; comun 1516 (+5 skipped); sv1 514; sv2 586; sv5 149; sv6 706; sv9 1219 |
| Tests de F-142 | comun 27, sv3 73 (8 de caracterización + 28 de repositorio + 37 de búsqueda), sv4 56 |
| Cobertura de líneas cambiadas | **95,4 %** (460/482, umbral 90 % de `critico`), con el `coverage.json` de sv3 completo (§6.3) |
| Sin cubrir (22) | `composition.py` y `api/app.py` (6 + 6, sin tests en el arranque real; R17 los comprueba leyendo el fuente); `contrato_enrichment_service.py` 7 (ramas de log/except de `_nombre_leido` y `_aplicar_alias_safely`); `phase2_ddl.py` 3 (`_tabla_alias_existe` con error ⇒ no siembra); sv4 10 (ramas de error del repositorio y del servicio) |
| Mutación | **100 mutantes, 84 muertos, 16 supervivientes** (0 timeouts, 8151,9 s): 13 cazados con tests nuevos y 3 equivalentes; ver §11 y `progress/mutacion_F-142.md` |
| Tiempo de las suites | raíz 1677,5 s (cargada); sv3 84,4 s; sv4 724,8 s (en init) / 434,9 s (sola); comun 176,0 s |
| Capa e2e | N/A (`CAPA E2E: N/A`, ningún servicio declara el bloque e2e) |

## 10. Corrección tras review 1 (2026-12-16)

- **H2** (`7bcdf650`): la retirada de `[AVISO] Alias` sale de `_cifs_alias` y pasa a toda búsqueda que valida CIF y
  obra (si hay puerto de alias), justo tras retirar `[ACCION REQUERIDA]`; `_cerrar_alias_ambiguo` la vuelve a poner
  si sigue la ambigüedad. Tests `test_f142_h2_*` (3). RED,
  `python -m pytest tests/test_f142_alias_busqueda.py -q -k h2` (sv3):
  ```
  E       AssertionError: assert '[AVISO] Alias' not in '[AVISO] Ali...RA] se queda'
  FAILED tests/test_f142_alias_busqueda.py::test_f142_h2_el_aviso_se_retira_si_el_leido_ya_tiene_contrato[True]
  FAILED tests/test_f142_alias_busqueda.py::test_f142_h2_el_aviso_se_retira_si_falla_el_puerto
  2 failed, 1 passed, 37 deselected in 4.12s
  ```
  (El caso `[False]` ya pasaba con el orden viejo.) GREEN: sv3 `1683 passed, 1 deselected` (artefacto `f052_t19`).
- **O6** (`8f2b1454`): `ProveedorAliasService.quitar(..., quitado_por=None)` y la ruta le pasa el revisor de Easy
  Auth; queda en el log (`[alias] baja A ~ B por <revisor>`), porque la fila se borra. RED,
  `python -m pytest tests/test_f142_alias_pagina.py -q -k o6` (sv4):
  ```
  E           TypeError: ProveedorAliasService.quitar() got an unexpected keyword argument 'quitado_por'
  FAILED tests/test_f142_alias_pagina.py::test_f142_o6_quitar_registra_quien_quita
  FAILED tests/test_f142_alias_pagina.py::test_f142_o6_post_quitar_pasa_el_revisor
  2 failed, 56 deselected, 1 warning in 4.94s
  ```
  GREEN: `test_f142_alias_pagina.py` `58 passed`.
- **H3**: T14 y T15 con su comando exacto en `progress/current.md` (entrada de F-142).
- **H1** (`8bb49a98`, enmienda `df670e9d`, `azure-apps` `d0a9878` sin push): opción (a) del humano (2026-12-16),
  caché(leído) → Sigrid(leído) → caché(alias) → Sigrid(alias). Pasos A' y B' solo tras A y B del leído sin
  contratos; hit de caché cerrado en `_cerrar_hit_cache` (leído o alias). Tests: `r5_el_leido_en_sigrid_gana_al_
  alias_en_cache` (el antiguo `r5_para_en_la_cache_del_alias_sin_ir_a_sigrid`, invertido), `r5_cache_del_leido_sin_
  pdf_…`, `r5_cache_del_leido_fuera_de_vigencia_…` y `r5_sin_contrato_del_leido_la_cache_del_alias_ahorra_…`; cuatro
  tests viejos cambian solo la secuencia de llamadas esperada (r5 orden completo, r6 Sigrid del leído, r7 ×2, r11
  caché). RED, `python -m pytest tests/test_f142_alias_busqueda.py -q` (sv3):
  ```
  E         At index 1 diff: ('cache', 'B20000002') != ('sigrid', 'B10000001')
  FAILED tests/test_f142_alias_busqueda.py::test_f142_r5_el_leido_en_sigrid_gana_al_alias_en_cache
  FAILED tests/test_f142_alias_busqueda.py::test_f142_r5_cache_del_leido_sin_pdf_va_a_sigrid_con_el_leido
  5 failed, 38 passed in 5.78s
  ```
  GREEN: `test_f142_*` 79 passed; sv3 `1686 passed, 1 deselected`. Regla 30, R5, design §2/§5 y D4 alineados.
- init.sh (HEAD `6517160d`): exit 1 con los 3 rojos conocidos: raíz `f059_r7` por tiempo (aparte `98 passed`), sv3 `f052_t19` (artefacto; sv3 sin él bajo coverage `1686 passed, 1 deselected`) y, por eso, la cobertura; rehecha: **`PUERTA COBERTURA: 94.4% (475/503)`**. sv4 2620 passed; resto verde; `PUERTA TAMAÑO` OK; `CAPA E2E` N/A.

## 11. Pasada de campaña (T12, 2026-12-16)

- `python -m harness.mutacion --feature F-142 --con-seleccion` sobre `6f300d5` (aprobado), 4 workers, con
  `PYTHONPATH=../albaranes-comun` (relativa: cada worker importa la comun de SU worktree; con la absoluta, los
  mutantes de comun se habrían juzgado contra la comun sin mutar) y `PYTEST_ADDOPTS=--deselect …test_f052_t19_…`: la
  primera campaña abortó con la línea base de sv3 roja por ese artefacto (§6.2). Resultado: **100 mutantes, 84
  muertos, 16 supervivientes, 0 timeouts**. Informe completo, con el análisis de cada uno: `progress/mutacion_F-142.md`.
- **13 huecos reales, cerrados con tests nuevos** (`dc158c70`), cada uno reproducido a mano (mutación aplicada ⇒ el
  test cae; revertida ⇒ verde): propios vacío ≠ `None` (comun y sv4), `n_min` por defecto y explícito 0, modelos
  inmutables (×3), POST de alias fuera del OpenAPI (×3), línea de arranque con el puerto, rama «alias de caché sin
  copiar y Sigrid falla» y `has_table` que falla ⇒ no se siembra. **3 equivalentes**: `:362`, `:731`, `:806`.
  Ningún cambio de código de producción.
- **RM7**: bajar `_aplicar_alias_safely` por debajo de `replace_contratos` (a mano) hace caer 4 tests de F-142
  (`r7_por_sigrid_aplica_el_alias_antes_de_persistir…`, `r7_fallo_aplicando_el_alias_no_deja_contratos_ajenos`,
  `r10_caso_real_sintetico…[False]` y `[True]`): `4 failed, 75 passed`. No hace falta test nuevo.
- No se repitió la campaña con `--incremental`: el delta borra líneas de tests (orden de imports de ruff), así que
  la herramienta exige una campaña completa (otras ~2 h 15 min con la máquina cargada). Las 13 muertes están
  reproducidas a mano. Fila nueva en `progress/inventario_mutacion_F-039.md` (la pide `test_f039_r2`).
- init.sh (HEAD `279c28de`): exit 1 solo por el artefacto `f052_t19` de sv3 y la cobertura que arrastra. Raíz **`3751 passed, 46 skipped`** (sin rojos); resto de servicios en verde; sv3 sin el artefacto bajo coverage `1689 passed, 1 deselected`; cobertura rehecha **`95.8% (482/503)`**; `PUERTA TAMAÑO` OK; `CAPA E2E` N/A.
