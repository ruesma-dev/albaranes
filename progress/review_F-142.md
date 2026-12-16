<!-- progress/review_F-142.md -->
# F-142 · Review

Revisión de evidencias desde 6f300d54 (delta `6f300d54..dc257e9a`; pasadas 1 y 2 dadas por buenas).

**Pasadas anteriores, en una línea cada una.** La pasada 1 (`552c7f39`) se RECHAZÓ: H1 ALTA (la caché del alias
iba antes que Sigrid con el leído), H2 y H3 BAJA. La pasada 2 (`670fb976`→`6f300d54`) se APROBÓ: H1 cerrado con la
opción (a) del humano (2026-12-16), y H2, H3 y O6 corregidos. El detalle está en el historial de git de este
fichero (`df150508`, `6f300d54`).

## Pasada de evidencias · veredicto: APROBADO (APPROVED)

**Nivel:** `critico` (declarado). Exige mutación con la regla del nivel y cero supervivientes sin justificar en la
muestra. **El delta no toca código de producción**: son 4 ficheros de tests (los 13 tests nuevos y ajustes de
imports hechos con ruff), `progress/` y `tasks.md`. Comprobado con `git diff --stat 6f300d54..HEAD`.

### Totales verificados de forma independiente

Los recalculé con `harness.alcance.alcance_de_feature` y `harness.mutacion.generar_mutantes`/`seleccionar`, con la
regla y la semilla de `_regla_configurada("F-142")`:
- **185 generados** en 20 ficheros, fichero a fichero igual que el informe;
- **115 candidatos** (uno por línea) y **tope 100**: el 60 % de 115 es 69, que se lleva al suelo de 100;
- **100 elegidos**.

Los **16 supervivientes** del informe salen todos en mi muestra con el mismo operador y el mismo texto original →
mutado. El JSON de la campaña (`progress/mutacion_F-142.json`, sin versionar) da 84 muertos y 16 supervivientes.
**Campaña no reejecutada: 8151,9 s según el informe** (> 60 s), así que vale el recálculo más RM1–RM7. Sin
cabecera «CAMPAÑA NO VÁLIDA», con «Sin veredicto (base rota)» 0, la línea base medida y 0 timeouts.

**Ficheros sin mutantes** (9): sus declaraciones no tienen ningún `PENDIENTE`. Hice la prueba de control con
`generar_mutantes` sobre el fichero entero, sin la exclusión de alcance: `similitud_proveedor.py` 66,
`composition.py` 2 y `header_resolution_models.py` 2. El generador funciona; el cero sale porque las líneas en
alcance son solo imports, constantes, docstrings o Protocols.

### C4 bis y RM1–RM7

- [x] **RM1** El SHA medido es `6f300d5409…`, el aprobado en la pasada 2. Desde entonces la producción no ha
  cambiado (solo tests y papeleo), así que el alcance medido es el que reviso.
- [x] **RM2** Media 81,5 s × 100 mutantes = 8150 s, frente a los 8151,9 s declarados: cuadra. Coste por mutante
  = 8151,9 × 4 workers ÷ 100 = 326 s, muy por encima de 1 s. La media queda por debajo de la línea base de sv4
  (~830 s) porque va con selección de tests (subconjunto medio de 27,6) y `-x`; frente a sv3 (~72 s) es del mismo
  orden. No hay saltos de orden de magnitud.
- [x] **RM3** Repasé en el JSON los 84 muertos de los operadores donde hay equivalentes plausibles (veracidad,
  booleano, entero). Ninguno es equivalente: todos cambian un valor devuelto, un índice, una marca o el texto
  guardado (`ensure_ascii`). Los 3 declarados equivalentes salen supervivientes.
- [x] **RM4** Usado como tercera vía. En una copia del scratchpad (`git archive HEAD`), con la comun de la copia
  en `PYTHONPATH`, cada mutante aplicado hace caer su test:
  - `:333` `return 0`→`1`: `1 failed`;
  - `phase2_ddl.py:234` `True`→`False`: `1 failed`;
  - `alias.py:29` `is not None`→veracidad: `1 failed`.
  Restaurado, la copia es idéntica al original (`diff`).
- [x] **RM5** (critico). Los 3 equivalentes traen una demostración argumentada, no ejecutable (ver O9). La hice
  ejecutable para los tres:
  - `alias_de("B1", [("B1",""),("B1",None),("","B1"),(None,"B1"),("B1","  "),("B1","-")])` ⇒ `[]`, así que
    `alias_sigrid` nunca es `""` y `:362` es equivalente;
  - `bool(SqlAlchemyProveedorAliasRepository(None))` ⇒ `True`, sin `__bool__` ni `__len__` (`:731`);
  - el método ligado `get_merge_header_for_resolution` ⇒ `True` (`:806`).
  Muestra de UNO reproducida: `:362` mutado con la suite entera de sv3 en la copia ⇒ `1689 passed, 1
  deselected`, superviviente, coherente con la equivalencia.
- [x] **RM6** N/A justificado: ningún mutante se mató quitando código (el delta no toca producción). Los
  `is None` mutados siguen en su sitio.
- [x] **RM7**, mutaciones de orden a mano, en la copia y nunca en el árbol:
  - (a) Bajar el bloque `_aplicar_alias_safely` de la ruta Sigrid por debajo de `replace_contratos` ⇒ **`4 failed,
    49 passed`**: `r7_por_sigrid_aplica_el_alias_antes_de_persistir…`, `r7_fallo_aplicando_el_alias_no_deja_
    contratos_ajenos` y `r10_caso_real_sintetico…[False]` y `[True]`. Coincide con lo que dice el implementer.
  - (b) Subir la caché del alias (A') por encima de Sigrid con el leído, es decir, deshacer H1 ⇒ **`13 failed,
    32 passed`**, entre ellos `r5_cache_del_leido_sin_pdf_va_a_sigrid_con_el_leido`, `…fuera_de_vigencia…` y
    `r6_sigrid_del_leido_no_consulta_alias`.
  Las dos caen con tests de F-142, así que no hace falta repetir sin `-x`.
- [x] **Supervivientes**: 13 cazados con test nuevo y 3 equivalentes; ninguno en `PENDIENTE`.
- [x] **Capa e2e** N/A (`CAPA E2E: N/A`: ningún servicio declara el bloque e2e).

### Los 13 tests nuevos

Matan su mutante (RM4 con 3 de muestra, más el informe) y casi todos prueban conducta:
- propios vacío ≠ `None` en comun y sv4: validación y sugerencias;
- `n_min` por defecto y explícito 0: sugerencias;
- POST fuera del OpenAPI: el esquema servido;
- la línea de arranque con el puerto: lo que se mira tras desplegar (T16);
- la rama «alias de caché sin copiar y Sigrid falla»: sello `error` con el alias, 0 y sin contratos;
- `has_table` que falla: la tabla vacía, sin semilla y con el error en el log.

**O8 (BAJA, no bloquea).** `test_f142_mutacion_los_modelos_de_alias_son_inmutables` mira
`__dataclass_params__.frozen` (un detalle de implementación) en lugar de asignar y esperar
`FrozenInstanceError`. Caza el mutante, pero si mañana el modelo pasa a ser inmutable por otra vía, falla en falso.
Se puede mejorar en una feature posterior.

### Observaciones de esta pasada (no bloquean)

- **O9 · RM5:** las demostraciones de los equivalentes son argumentos, no código ejecutable. Las ejecuté yo
  (arriba). Propuesta de automejora para `implementer.md`: pegar en el informe de mutación la orden de una línea
  que demuestra el dominio de valores.
- **O10 · el SHA citado no existe en la rama:** `impl_F-142.md` §11 y `inventario_mutacion_F-039.md` nombran
  `dc158c70`, que no es antepasado de HEAD (lo rehicieron como `6dde5771`, con el mismo mensaje). Hay que
  corregir la referencia antes de cerrar.
- **O11 · reproducciones en el árbol real:** el informe dice «mutación aplicada en el árbol ⇒ el test cae». El
  árbol está limpio (`git status`: solo el JSON de la campaña sin versionar), pero esas reproducciones se hacen
  en una copia, nunca en el árbol de trabajo. El JSON `progress/mutacion_F-142.json` queda sin versionar: que el
  líder decida si entra en el commit o se borra.
- **O12 · `PYTHONPATH` relativo:** el implementer usó `PYTHONPATH=../albaranes-comun` para que cada worker mutase
  la comun de su worktree. Es correcto: con una ruta absoluta, los mutantes de comun se habrían juzgado contra la
  comun sin mutar. Merece pasar a la guía del arnés.

### init.sh (pasada de evidencias)

`ARNES_SIN_CACHE=1 PYTHONPATH=<comun del worktree> bash harness/init.sh` ⇒ **exit 1, 2 fallos, los dos ajenos y ya
verificados; ningún rojo nuevo**:
1. sv3 `1 failed, 394 passed`, en `test_f052_t19_script_arranca_como_script_desde_otra_carpeta`: la junction del
   `.venv` con la comun de `dev`, verificada en la pasada 1.
2. `PUERTA COBERTURA` 68,2 %, por el 1. Rehecho el `coverage.json` de sv3 sin ese test (`1689 passed, 1 deselected`)
   ⇒ **`PUERTA COBERTURA: 95.8% de 503 líneas cambiadas cubiertas (482/503, umbral 90%)`**.
Resto en verde: raíz **`3751 passed, 46 skipped`** (esta vez sin el rojo por tiempo de f059), sv1 514, sv2 586,
sv4 2627, sv5 149, sv6 706, sv9 1219, comun 1517 (+5 skipped); `PUERTA TAMAÑO` [OK].

## Vigente de las pasadas anteriores (para el líder)

- **O1:** el alias vuelve a pisar la corrección del revisor (R15, design §9: riesgo aceptado); no respeta el
  origen `manual` y el único remedio es quitar el alias, que vale para todas las obras. Que se lo recuerde al
  humano.
- **O4:** sv4 no tiene CSRF en ningún formulario (igual que el resto); el escapado es correcto.
- **O5:** `GET /alias` carga todos los `payload` `guardar` de `undo_log`.
- **O7:** la rama pasa F-136 a `blocked`; al fusionar hay que devolverla a `human_review`.
- **Choques:** comun 0.15.0 (con F-137 y F-141), la regla 30 de `ARCHITECTURE.md` (con F-137 y F-141),
  `contrato_enrichment_service.py` (con F-141) y la numeración del §18 de `azure-apps` (`dfac06e` y `d0a9878`,
  sin push).
- **Condición:** repetir `init.sh` en `dev` tras la fusión. Con la comun 0.15.0 en el árbol principal desaparece
  el rojo de `f052_t19` y la cobertura sale sin rehacerla.
- **MANUAL pendientes:** T13, T14, T15, T16 y T0, con su comando en `progress/current.md`.

## Cobertura requisito → test (todos en verde)

| Req. | Tests |
|---|---|
| R1–R3, R27 | comun `test_f142_alias.py`: r1 ×3, r2 ×5, r3 ×7, r27 ×2, más mutación ×1 |
| R4 a–f | sv3 `test_f142_caracterizacion.py` |
| R5–R7, R9–R14 | sv3 `test_f142_alias_busqueda.py`: r5 ×8, r6 ×3, r7 ×10, r10 ×2, r11 ×4, h2 ×3, r12–r14, más mutación ×2 |
| R8, R15, R18, R19 | sv3 `test_f142_repositorio.py`: r8 ×8, r15 ×7, r18 ×9, r19 ×4, más mutación ×1 |
| R16, R17 | r16 ×3, r17 ×2 |
| R20–R26, R28 | sv4 `test_f142_alias_pagina.py`: r20–r26 y r28, o6 ×2, más mutación ×6 |
