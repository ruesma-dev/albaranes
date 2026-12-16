# F-133 · Albarán sin contrato: las líneas leídas pasan solas a «Líneas a Sigrid» — diseño

**Rigor `critico`** (D8 = a, humano 2026-12-14). Disparador 1 de `CHECKPOINTS.md` («registra dinero que se
contabiliza»): `services/albaran-valoracion-persist/application/services/valoracion_directa.py` y
`application/pipelines/run_valuation_pipeline.py` deciden qué filas (cantidad, partida o almacén, importe leído) llegan
a aprobarse y sv9 da de alta en Sigrid. F-075 se declaró `critico` sobre ese mismo fichero.

**Servicios:** sv5 (H1), sv6 (valoración directa y sintéticas), sv3 (disparo), sv4 (ficha). Sin DDL, sin mensajes ni
variables nuevas, sin versión nueva de comun. Despliegue: **sv5 ⇒ sv6 ⇒ sv3 ⇒ sv4** (§8). **Depende de F-143**
(aprobar avisa y no bloquea con filas incompletas): F-133 se integra y se despliega después.

**Enmiendas 2026-12-15.** (1) Sintéticas de código a 0 (R28 pasó después a F-143: avisar, no bloquear). (2)
«Crealas todas»: toda sintética de disparo leído, con reglas deterministas (§2 bis, D13–D16), H1 arreglado en sv5
(R35) y la partida de la obra también en las filas que crea sv4 (caso `41880aae…`, R38, D17).

## 1. Encaje y límite de servicio

La copia nace en **sv6** (D1 = a), dueño de las tablas de valoración, que ya tiene la rama desde F-075
(`ValoracionDirectaBuilder`): F-133 la abre a todo sobre `no_contract` con líneas. Ninguna responsabilidad nueva.

| Paso | Hoy | Con F-133 |
|---|---|---|
| sv3, al persistir | Publica `q-valoracion` sin contrato solo si trae importes (o con `force`) | Publica siempre que haya blancas (R1, R2) |
| sv5 | Sobre `no_contract`, sin IA y sin `contexto_linea` (H1) | Igual, sin IA, con `contexto_linea` (R35) |
| sv6, partidas | Normaliza (F-076, F-117) y asigna residuos (F-111) antes de la rama `no_contract` | Igual (R10, R11) |
| sv6, rama `no_contract` | Con importes, valoración directa; sin ellos, cabecera vacía | Con líneas, directa (R6); vacía solo sin líneas (R14) |
| sv6, sintéticas | Ninguna en la directa (F-075 R7) | Todas las de disparo leído, a 0 (R32, R33; §2 bis) |
| sv6, persistir | `replace_valuation` reaplica lo editado (F-106) | Igual (R16, R17, R34) |
| sv4, ficha | Sin valoración no hay botón; «Valorar ahora» exige contrato o importes | Botón siempre (R18); «Valorar ahora» siempre (R22, R24) |
| sv4, modo `nueva` | Copia la partida leída tal cual | La de la lista de la obra o su equivalente única (R38) |
| sv4, aprobar | Alguna fila sin importe ⇒ «sin valorar» (F-053 R37) | La regla de F-143: avisa y no bloquea (R28) |
| sv9 | Alta sin vincular de lo aprobado | Igual; las filas a 0 (R29) y las incompletas (F-143) no viajan |

## 2. «Lo demás» que no depende del contrato

| Regla | Dónde | ¿Sin contrato? |
|---|---|---|
| Proveedor, obra, fecha y pie (F-073, F-070, F-075) | sv3, antes del disparo | Sí, ya hoy |
| Partida de la obra y equivalente (F-076, F-117; F-137) | sv6 `NormalizadorPartidas`, antes de la rama: obra del merge y lista de sigrid-api, sin contrato | Sí (R10); en sv4 `nueva`, R38 |
| Partida de residuos del capítulo de gestión (F-111) | sv6 `AsignadorPartidaResiduos`, antes de la rama | Sí (R11) |
| Sin partida = almacén (F-051); fila completa (F-078); lo editado manda (F-065, F-106) | `_linea`, `completar_registros`, `replace_valuation` | Sí (R10, R12, R15–R17, R34) |
| Unidades | Unidad y cantidad del albarán, factor 1 | Sí; no hay unidad de contrato (R8) |
| IVA por línea (F-128) | Nada en `dev` (`blocked` en su rama) | No aplica; F-128 las tratará como cualquier fila |
| Sintéticas de disparo leído | §2 bis | Sí, a importe 0 (R32, R33) |
| IA3, IA4, `PriceReconciler`, `valorado_distinto_de_albaran` | Necesitan el contrato o su tarifa | No: es el paso que se salta (R13) |

**D17 (caso `41880aae…`):** la directa **ya** normaliza: `_normalizar_partidas` corre antes de la rama y solo pide la
obra del merge y la lista de sigrid-api, nunca el contrato. No normaliza sv4: el modo `nueva` copia `codigo_imputacion`
tal cual, y R18 multiplica ese camino (hipótesis del caso, P8). Sin lista de la obra, la leída sigue, como hoy.

## 2 bis. Sintéticas sin contrato (enmiendas 2026-12-15)

Criterio (humano, enmienda 2): se crea **toda** sintética cuyo disparo se lea de la blanca base (rol nulo o `base`) y
de su familia efectiva (`familia_efectiva`: la de la línea, si no la del documento; con H1 arreglado, también en
albaranes `mixto`); lo que solo existe porque el contrato lo tarifa no se inventa. Texto leído = `descripcion` +
`contexto_linea.descripcion_extendida`; horas = `notas_tiempo`. Todas a importe 0 y a revisión (R33). Mecanismo: D13.

| Id | Regla | Disparo leído | Cantidad · texto · fuente | Mecanismo |
|---|---|---|---|---|
| S1 | M1 incremento por año | toda base de hormigón | de la blanca; «INCREMENTO POR AÑO {AAAA} EN HORMIGÓN» con el año de `fecha_albaran` (D14, R37); `year_albaran` | nueva |
| S2 | M2 consistencia F/L/S | 2ª posición de la designación | de la blanca; `codigo_producto` | red de código |
| S3 | M3 árido | `arido_mm` leído ≠ 20 (estándar sin contrato, humano); sin árido leído, no | «INCREMENTO POR ÁRIDO {N} EN HORMIGÓN», `incremento_arido`, `codigo_producto` | nueva |
| S4 | M4 fibras /P/ | extra /P/ de la designación | `codigo_producto` | red de código |
| S5 | M4 fibras por observaciones | «FIBRA» en el texto (dedupe con S4 por la clave FIBRA) | `observaciones` | nueva |
| S6 | M4 «sin aditivo» | «SIN ADITIVO» en el texto | «INCREMENTO POR SIN ADITIVO», `observaciones` | nueva |
| S7 | M4 aditivos especiales | ANTICONGELANTE, ACELERANTE, RETARDANTE, HIDROFUGO (lista cerrada), sin SIN/NO delante en la frase | «INCREMENTO POR {ADITIVO}», `observaciones` | nueva |
| S8 | M6 tiempo de descarga (se mantiene aunque el proveedor no lo facture: humano) | `exceso_declarado_min`, o inicio y fin de descarga en `notas_tiempo`; no si una blanca `extra_tiempo` apunta a la base | minutos: el declarado o max(0, fin − inicio − 60) (D15); unidad `min`; `tiempo_exceso` | nueva |
| S9 | M7 carga incompleta (señal A) | `carga_incompleta` o «CARGA INCOMPLETA» en el texto (D16) | m³: max(0, 6 − leída); unidad de la blanca; `carga_incompleta` | nueva |
| S10 | M8 fratasado /F/ | extra /F/ tras la exposición | `codigo_producto` | red de código |
| S11 | M9 cemento SR | `cemento_es_sr` | `codigo_producto` | red de código |
| S12 | Incremento por LER (F-036 R16) | `codigo_ler` en `contexto_linea` (R35), familia residuos | contenedores sin contrato (R36); `gestion_residuos` | `REGLAS_SINTETICAS_RESIDUOS` |
| S13 | M5 gestión de residuos en hormigón | ninguno: cargo fijo del contrato | — | **no** (P6) |
| S14 | M4 aditivos de planta (AURAMIX, STRUCT…) | leído, pero es hormigón estándar: solo si el contrato los tarifa | — | **no** (P6) |
| S15 | M7 por cantidad < umbral (B) o m³ no transportados (C) | umbral y tarifa del contrato | — | **no** (D16, P6) |

Los contenedores 3/6/9 (F-036, F-111) no son sintética: cambian la cantidad de la base, y la blanca conserva la leída.
Las reglas nuevas solo corren en la directa: con contrato, M1 y la red de código siguen en `build` y M3–M7 en IA3 (R30).

**H1 (dentro, P4):** sv5 mandaba `contexto_linea_json` crudo y sv6 lo descartaba (`extra="ignore"`): sin rol, familia
por línea, `descripcion_extendida` ni LER. R35 lo arregla en sv5; las directas con importes ganan rol y familia por
línea (F-111 puede asignar partida de residuos en un `mixto`, con su IA si hay varias candidatas).

**Ciclo de vida:** cuelga de su blanca (`parent_merge_line_id`); no bloquea aprobar (F-143: tampoco sin cantidad, como
S12 sin contenedores; solo avisa). sv9 no la manda (`es_linea_a_registrar(0)`, o incompleta por F-143); con precio,
F-106 recalcula y viaja. Revalorar: R17, R34.

## 3. Ficheros a crear

- `services/albaran-valoracion-persist/application/services/sinteticas_sin_contrato.py` (D13 = a; §5).
- sv6 `tests/`: `test_f133_directa_sin_importes.py` (R6–R15, R30, R31), `test_f133_sinteticas.py` (R32, R33, R36, R9 y
  R13, R10 con `02.14` ⇒ `02.14n`; constructor y pipeline con repositorio falso), `test_f133_sinteticas_sin_contrato.py`
  (S1, S3, S5–S9 y R37: dispara y no dispara, regla a regla) y `test_f133_reaplicar.py` (R16, R17, R34; SQLite).
- `services/albaran-valoracion-api/tests/test_f133_sobre_no_contract.py` (R35).
- `services/albaranes-persistencia/tests/test_f133_disparo.py` (R1–R5).
- `services/albaranes-front/tests/test_f133_ficha.py` (R18, R19, R21–R23, R26–R29, R38) y `test_f133_js.py` (R20, R24, R25).

## 4. Ficheros a modificar

**sv5 · `services/albaran-valoracion-api/application/pipelines/value_albaran_pipeline.py`**
- `_raw_albaran_line_to_dict` añade `contexto_linea` = `_parse_contexto_linea_json(...)` (de `unit_category_prefilter`,
  tolera nulo e inválido) con `model_dump(exclude_none=True)` o `None` (R35); sin prefiltro: vale con `prefilter=None`.

**sv3 · `services/albaranes-persistencia/application/pipelines/persist_albaran_pipeline.py`**
- `_trigger_valuation_safely`: en la rama `not has_lines`, el SKIP pasa a `codigo or not (force or
  self._lineas_leidas_safely(merge_document_id) > 0)`. Con `codigo` no se leen las blancas (R3); con `force`, tampoco.
- `_trae_importes_safely` ⇒ `_lineas_leidas_safely(merge_document_id) -> int`; ante excepción, log y `0` (R4).

**sv6 · `services/albaran-valoracion-persist/`**
- `application/services/valoracion_directa.py`: `aplica` = `no_contract` con alguna línea (R6). `construir` añade al
  final las de `sinteticas_sin_contrato(...)` y las construye con `_sintetica(dto, fila_blanca, ctx)` (R33): del DTO,
  `line_kind`, `parent_merge_line_id`, `modifier_source`, `modifier_reason`, `rol_linea`, `descripcion_linea` y
  `cantidad_override` (S8, S9, con unidad `min` y categoría `time` en S8); de la fila de la blanca, cantidad, unidades,
  partida final, `partida_action` y descuento; en S12, unidad `UD` (humano 2026-12-16) y la cantidad de
  `calcular_contenedores_residuos(ctx, contrato_lines=[])` o nula con `RAZON_SIN_CANTIDAD` (R36); precio nulo (`'neither'`), `importe_calculado=0.0`,
  `importe_source='calculated'`, derivada `nueva_no_match` y `sintetica_sin_contrato`. `total_lines` y
  `lines_unmatched` cuentan todas las filas (R9). Docstring al día.
- `application/services/valuation_builder.py`: el cuerpo de `_sinteticas_codigo_faltantes` pasa a la función de módulo
  `sinteticas_de_codigo` y el método delega. Sin cambio de comportamiento (R30).
- `application/pipelines/run_valuation_pipeline.py`: docstring del paso 3 y log de `_persistir_directa` («N líneas, M
  sin importe, S sintéticas»). La cabecera vacía se queda solo para un sobre sin líneas (R14).

**sv4 · `services/albaranes-front/`**
- `templates/document_detail.html`: `#bulk-copy-btn` sale del `{% if valuation %}` (dentro de `{% if editable %}`);
  «Borrar todas» y «Almacén a todas» se quedan (R18, R19). «Valorar ahora» sin `data-trae-importes`, texto fijo (R24, R26).
- `static/app.js`: fuera `motivoNoValorar` y `puedeValorar`; `avisoSinContrato()` sin parámetro, texto de R25.
- `interface_adapters/web/app.py`, `valuate_document_api`: fuera el 409 «Elige un contrato antes de valorar» (R22, R23).
- `domain/models/review_models.py`, `importe_valorado`: `None` si ninguna fila tiene importe distinto de 0 (R27).
- `infrastructure/database/review_repository.py`: `sql_valorado_documento` y el `total_valorado` del listado exigen un
  importe no nulo y distinto de 0 (el épsilon de `esta_valorado`) (R27); `add_conciliacion_for_merge_line` recibe
  `partida_de: Callable[[str | None], str | None] | None` y, en modo `nueva`, guarda `partida_de(codigo_imputacion)` (R38).
- `domain/services/partidas_ficha.py`: `partida_para_nueva(lista, leida)` = `traducir_partida`; si sigue fuera de lista
  y `equivalentes_partida` da UNA, esa; sin lista, la leída. `review_service.add_conciliacion_for_merge_line` la pasa
  con la lista de `_lista_del_documento` (R38).
- `sv4.md` (la frase «Valorar ahora funciona sin contrato si el albarán trae importes»).

**Tests que cambian de regla** (se reescriben citando el requisito nuevo): `test_f075_disparo.py::test_f075_r4_*` ⇒
R1; `test_f075_valoracion_directa.py` (los dos de R8 ⇒ R6 y R14; el de R7 «sin sintéticas», si su fixture las dispara
⇒ R32); `test_f075_r10_*` de `test_f075_ficha.py` ⇒ R22, R24 y R25. Ya anotados en `progress/impl_F-133.md` §4.

**Docs:** `docs/ARCHITECTURE.md` reglas 25 (directa con o sin importes, sintéticas de disparo leído a 0), 20 (botón
siempre en la ficha editable) y 11 si P7 = sí; `sv5.md` (el sobre `no_contract` lleva `contexto_linea`).

## 5. Clases y funciones

| Elemento | Capa | Firma y responsabilidad |
|---|---|---|
| `_raw_albaran_line_to_dict` | sv5 application | Misma firma; añade `contexto_linea` deserializado (R35) |
| `PersistAlbaranPipeline._lineas_leidas_safely` | sv3 application | `(merge_document_id: str) -> int`. Blancas del merge; `0` ante error |
| `ValoracionDirectaBuilder.aplica` | sv6 application | `(envelope) -> bool`. `no_contract` con alguna línea |
| `sinteticas_de_codigo` | sv6 application (pura) | `(*, bases, albaran_by_id, clasificacion, contrato_lines, sinteticas) -> list[LineValuationDto]`: la red de hoy |
| `sinteticas_sin_contrato` | sv6 application (pura) | `(*, envelope) -> list[LineValuationDto]`: bases (rol nulo o `base`), `sinteticas_de_codigo` con `contrato_lines=[]`, reglas S1, S3, S5–S9 y `REGLAS_SINTETICAS_RESIDUOS`, deduplicadas por base con `_mod_ya_emitido` |
| `ValoracionDirectaBuilder._sintetica` | sv6 application | `(dto, fila_blanca, ctx) -> LineValuationRecord` (R33, R36) |
| `partida_para_nueva` | sv4 domain (pura) | `(lista, leida) -> str | None` (R38) |
| `valuate_document_api`, `importe_valorado`, `sql_valorado_documento` | sv4 | Sin 409 sin contrato; «sin ninguna fila con importe ≠ 0 no hay valorado» |

Sin puertos ni adaptadores nuevos. `sinteticas_sin_contrato` importa de `valuation_builder` (`sinteticas_de_codigo`,
`_mod_ya_emitido`, `_familia_de`), `designacion_hormigon` y `residuos_incrementos`; ninguno la importa: sin ciclo.

## 6. SQL

Ninguno: ni tablas ni columnas. Solo cambia una expresión de lectura de sv4 (`sql_valorado_documento`), portable.

## 7. Ficheros que NO se tocan

- `services/albaranes-comun/**` (sin versión nueva) y `services/albaranes-alta-sigrid/**` (sv9).
- sv5: el resto (prompts de IA3, prefiltro, sobre con contrato).
- sv6: `ValuationBuilder.build` y el resto de `valuation_builder.py` (solo la extracción de §4), `residuos_incrementos.py`,
  `residuos_container_calc.py`, `designacion_hormigon.py`, `normalizador_partidas.py`, `partida_residuos.py`,
  `fila_completa.py` y `sqlalchemy_valuation_repository.py` (`_reaplicar` se prueba, no se cambia).
- sv4: el PATCH de F-106, `traducir_partida` en la edición (F-098) y aprobar (de F-143; R28, R29: tests). sv3: su repositorio.

## 8. Despliegue y verificación (humano)

1. **Local primero** (Azurite, `infra/docs/levantar-pipeline-local.md`): sin contrato y sin importes ⇒ una fila por
   blanca, sin importe, y el botón; aprobar avisa y no bloquea (F-143); elegir contrato ⇒ no tocadas sustituidas.
   `HA-25/F/12/XC2/F/P` con horas de descarga y fecha ⇒ S1, S2, S3, S4, S8 y S10 a 0 y a revisión; residuos con LER y
   6 m³ ⇒ S12 con 1 contenedor; partida leída `02.14` en una obra con `02.14n` ⇒ la fila (directa y botón) con `02.14n`.
2. `.\infra\deploy.ps1 -Only sv5`, `.\check_deploy.ps1`; después `sv6`, `sv3` y `sv4`, uno a uno.
3. En producción, sobre `25113baf-…` y `70fe966a-…`: «Valorar ahora» sin contrato ⇒ filas (uso normal de la app).

**Orden:** sv5 primero da `contexto_linea` a la primera directa (con el sv6 viejo solo cambia rol y familia de las
directas con importes). sv6 antes que sv3: con sv3 antes, el sv6 viejo dejaría cabeceras vacías que sin `force` no se
rehacen (R15).

## 9. T0 · diagnóstico en producción

Hecho el 2026-12-14: sin contrato elegido (P1 cerrada), caso 2 sin valoración (R1), 23 afectados (D7). `progress/spec_F-133.md` §T0.

## 10. Riesgos y alternativas descartadas

- **D1 (b) y (c), D2 (b):** descartadas el 2026-12-14; motivos en `progress/spec_F-133.md` §2. Las sintéticas sí van a
  0 (D11): las pone la app y no son material leído.
- **D13 (b), IA3 sin contrato:** una llamada de IA por albarán sin contrato (también los que no son hormigón), un modo
  nuevo del prompt de IA3 (pensado para casar con el PDF del contrato), resultado no determinista que la mutación de
  T11 no cubre, y es la IA que dejaba escapar la M1 (por eso existen las redes). La memoria «la clasificación la decide
  la IA» es solo de la clasificación; IA4 no interviene (no pone precios ni aquí hay precio).
- **Falsos positivos de las reglas de texto** (S5–S7, S9) y del parser de horas (S8): a 0 no mueven dinero; el
  revisor borra lo que sobre (es el principio del humano). Un `notas_tiempo` sin horas reconocibles no da S8.
- **Sintética duplicada con una línea leída** (p. ej. «SUPLEMENTO FIBRAS» impresa): solo se deduplica contra otras
  sintéticas, también con contrato (D12). A 0 no mueve dinero; si el revisor le pone precio, se cobraría dos veces.
- **Pareja ambigua al revalorar:** S2–S4, S10 y S11 comparten `codigo_producto` (y S5–S7, `observaciones`); con dos o más
  en la misma blanca, F-106 no encuentra pareja única y la edición se pierde con su aviso, como hoy con contrato.
- **ARCHITECTURE regla 11** («aditivos de hormigón: jamás») choca con S6 y S7 (y ya con M4 de IA3): P7.
- **Extracción en `valuation_builder.py`** (fichero crítico): se mueve código, no se cambia; la suite de sv6 entera,
  verde antes y después (T17), y la mutación de T11 lo cubren.
- **Un mensaje más por albarán sin contrato** (sin IA), R27 («—» en vez de «0,00 €», P2), filas antes de elegir
  contrato (D6), borrada que reaparece (D4 b), `app.js` en caché, mensaje no forzado tardío: como antes (R15).

## 11. Frontera

**¿Cruza la frontera del proyecto? Sí, solo en lo documentado.** No cambian endpoints, tablas, columnas, variables ni
contratos de mensajes entre proyectos (el sobre sv5 ⇒ sv6 es interno del monorepo), y sv9 llama a sigrid-api con los
mismos campos. `azure-apps/albaranes.md` §12 describe cuándo publica sv3 `q-valoracion` sin contrato y qué es una
valoración `no_contract`: se actualiza **ese documento y solo ese** (con las sintéticas a 0), en commit aparte en
`azure-apps` tras `git pull --rebase` (T12); el push es del humano.

## 12. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Dónde nace la copia | (a) sv6; (b) sv3; (c) sv4 | (a) | (a), humano 2026-12-14 |
| D2 Línea sin importe leído | (a) importe nulo, a revisión; (b) importe 0 | (a) | (a), humano 2026-12-14 |
| D3 Aprobar y alta | (a) sin cambio; (b) aprobar y que sv9 omita; (c) alta a 0 | (a) | (a) el 12-14; (b) el 12-15 («simplemente debe avisar»), en F-143 |
| D4 Lo tocado a mano | (a) lo de hoy; (b) recordar borradas | (a) | (a), humano 2026-12-14 |
| D5 Revalorar con contrato | (a) automáticas sustituidas, editadas conservadas; (b) conservar todas | (a) | (a), humano 2026-12-14 |
| D6 Qué es «sin contrato» | (a) sin seleccionado; (b) sin candidatos | (a) | (a), humano 2026-12-14 |
| D7 Albaranes ya en la bandeja | (a) sin proceso masivo; (b) script | (a) | (a), humano 2026-12-14 |
| D8 Rigor | (a) `critico`; (b) `estandar` | (a) | (a), humano 2026-12-14 |
| D9 Qué sintéticas sin contrato | (a) solo la red de código; (b) todas las de disparo leído (§2 bis), con H1 y LER | (b) | (b), humano 2026-12-15 («crealas todas») |
| D10 En qué directas | (a) todas, traiga o no importes; (b) solo si la blanca no trae importe | (a): una regla; a 0 no cambian el total | |
| D11 Importe y precio de la sintética | (a) importe 0, precio nulo, `sintetica_sin_contrato`; (b) precio 0; (c) nulos | (a) | importe 0, humano 2026-12-15; precio y motivo pendientes |
| D12 Sintética que ya cobra una línea leída | (a) solo dedupe entre sintéticas; (b) además contra blancas que nombran la clave | (a): a 0 no viaja | |
| D13 Mecanismo de las reglas que hoy solo tiene IA3 | (a) reglas deterministas nuevas en sv6 (`sinteticas_sin_contrato.py`); (b) IA3 (o un modo) sin contrato | (a): sin coste de IA, determinista y con mutación (§10) | |
| D14 Texto de S1 sin año de contrato | (a) año de `fecha_albaran`, y sin fecha texto genérico; (b) siempre genérico | (a): el revisor ve el año que se cobraría | |
| D15 Minutos de S8 | (a) declarado; si no, fin − inicio − 60 (franquicia estándar de M6.1); sin horas, no se emite; (b) además con horas ilegibles, cantidad nula | (a): sin minutos la fila no dice nada | |
| D16 Disparo de S9 | (a) solo la señal explícita, cantidad con 6 m³ estándar; (b) además leída < 6 m³ sin señal; (c) ninguna | (a): (b) dispara en cada cuba pequeña | |
| D17 Partida de la obra sin contrato | (a) la directa ya normaliza (R10, test del caso) y sv4 `nueva` traduce y usa la equivalente única (R38); (b) solo la directa; (c) además el PATCH de edición | (a): R18 multiplica el camino de sv4 | |

**Preguntas:**
- **P1** (cerrada, T0) y **P2** (aceptada): ver `progress/spec_F-133.md`. **P3, P4 y P5**: decididas por el humano el
  2026-12-15 dentro de F-133 (LER sí, H1 dentro, M6 y aditivos sí): D9 = b, R35, S5–S8 y S12.
- **P6.** S13–S15 no tienen disparo legible fuera del contrato (M5, aditivos de planta, M7 por umbral o m³ no
  transportados). Recomendado: no crearlas. ¿Alguna se quiere igual (p. ej. M5 en todo hormigón)?
- **P7.** `docs/ARCHITECTURE.md` regla 11 dice «aditivos de hormigón: jamás (ninguna sintética de aditivo)», pero el
  humano pide hoy S6 y S7, y IA3 ya emite M4. ¿Se enmienda en T10 a «aditivos de planta, nunca; "sin aditivo" y
  aditivos especiales, sintética a revisar»? Recomendado: sí. Si no, S6 y S7 salen de la tabla.
- **P8.** Confirmar el principio de D17 (partida de la obra en toda fila sin contrato) y la hipótesis del caso
  `41880aae…` con una lectura: `prompt_key` y `review_reasons_json` de su valoración.
- **F-118** sigue `pending`: «igual que F-118» se toma de su decisión (importe 0, no bloquea, no viaja). Si F-118
  decide otra cosa para el precio o el motivo, D11 se alinea con ella.
