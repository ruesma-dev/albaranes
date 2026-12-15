# F-133 · Albarán sin contrato: las líneas leídas pasan solas a «Líneas a Sigrid» — diseño

**Rigor `critico`** (D8 = a, humano 2026-12-14). Disparador 1 de `CHECKPOINTS.md` («registra dinero que se
contabiliza»): `services/albaran-valoracion-persist/application/services/valoracion_directa.py` y
`application/pipelines/run_valuation_pipeline.py` deciden qué filas (cantidad, partida o almacén, importe leído) llegan
a aprobarse y sv9 da de alta en Sigrid. F-075 se declaró `critico` sobre ese mismo fichero.

**Servicios:** sv3 (disparo), sv6 (valoración directa), sv4 (ficha). Sin DDL, sin mensajes, sin variables nuevas, sin
versión nueva de comun. Despliegue: **sv6 ⇒ sv3 ⇒ sv4** (§8).

**Enmienda 2026-12-15** (humano, tras el bloqueo de T8): R28 lleva el aviso de hoy «No se puede aprobar un albarán sin
valorar» (opción a, sin código) y la valoración directa emite las sintéticas de la red de código de hormigón a importe
0 (§2 bis, R32–R34, D9–D12). sv6 toca además `valuation_builder.py`, solo para extraer esa red (§4).

## 1. Encaje y límite de servicio

La copia automática nace en **sv6** (D1 = a): es el dueño de `albaran_valuations`, `albaran_line_valuations` y
`contrato_lines_derived`, y ya tiene la rama que hace justo esto desde F-075 (`ValoracionDirectaBuilder`). Hoy esa rama
solo se abre si alguna línea trae importe; F-133 la abre a todo sobre `no_contract` con líneas. Ninguna responsabilidad
nueva: no hay servicio ni proyecto que extraer.

| Paso | Hoy | Con F-133 |
|---|---|---|
| sv3, al persistir | Publica `q-valoracion` sin contrato solo si trae importes (o con `force`) | Publica siempre que haya blancas (R1, R2) |
| sv5 | Sobre `no_contract`, sin IA | Igual, no se toca |
| sv6, partidas | Normaliza (F-076, F-117) y asigna residuos (F-111) antes de la rama `no_contract` | Igual: ya está antes (R10, R11) |
| sv6, rama `no_contract` | Con importes, valoración directa; sin ellos, cabecera vacía | Con líneas, valoración directa (R6); cabecera vacía solo sin líneas (R14) |
| sv6, sintéticas | Ninguna en la directa (F-075 R7) | Las de la red de código de hormigón, a 0 (R32, R33) |
| sv6, persistir | `replace_valuation` reaplica lo editado (F-106) | Igual (R16, R17, R34) |
| sv4, ficha | Sin valoración no hay botón; «Valorar ahora» exige contrato o importes | Botón siempre (R18); «Valorar ahora» siempre (R22, R24) |
| sv4, aprobar | Alguna fila sin importe ⇒ «sin valorar» (F-053 R37) | Igual (R28); las sintéticas a 0 no lo impiden (R29) |
| sv9 | Alta sin vincular de lo aprobado | Igual, no se toca; las filas a 0 no viajan (R29) |

## 2. «Lo demás» que no depende del contrato

| Regla | Dónde | ¿Se aplica sin contrato? |
|---|---|---|
| Proveedor, obra, fecha y pie (F-073, F-070, F-075) | sv3, antes del disparo | Sí, ya hoy |
| Partida normalizada y equivalente (F-076, F-117; F-137 al implementarse) | sv6 `NormalizadorPartidas`, antes de la rama | Sí (R10) |
| Partida de residuos del capítulo de gestión (F-111) | sv6 `AsignadorPartidaResiduos`, antes de la rama | Sí (R11) |
| Sin partida = almacén (F-051) | `ValoracionDirectaBuilder._linea` | Sí (R10) |
| Fila con lo que la ficha enseña (F-078) | `completar_registros` | Sí (R12) |
| Lo editado manda (F-065, F-106) | `replace_valuation` | Sí (R15–R17, R34) |
| Unidades | Unidad y cantidad del albarán, factor 1 | Sí; no hay unidad de contrato a la que convertir (R8) |
| IVA por línea (F-128) | Nada en `dev`: F-128 está `blocked` en su rama | No aplica; F-128 las tratará como cualquier fila |
| Sintéticas de la red de código de hormigón | Disparo leído del albarán | Sí, a importe 0 (R32, R33; §2 bis) |
| IA3, IA4, M1, `PriceReconciler`, `valorado_distinto_de_albaran` | Necesitan el contrato o su tarifa | No: es el paso que se salta (R13) |

## 2 bis. Sintéticas sin contrato (enmienda 2026-12-15)

Dos fuentes: **IA3** (sv5, prompt M1–M9), que sin contrato no se llama, y las **redes deterministas de sv6**
(`valuation_builder.py`), que hoy solo corren dentro de `build`. Criterio: se genera sin contrato lo que se dispara
solo con lo leído **y** ya es regla determinista; lo que necesita el contrato para existir o solo lo emite IA3 no se
inventa.

| Regla | Dónde vive | Disparo | ¿Sin contrato? |
|---|---|---|---|
| M2 consistencia F/L/S, M8 fratasado /F/, M4 fibras /P/, M9 cemento SR | red de código (sv6) e IA3 | designación y cemento leídos de una blanca de hormigón | **Sí** (R32) |
| M1 incremento por año | red M1 (sv6) e IA3 | año del contrato (`CTSU{AA}`) < año del albarán | **No**: sin contrato no hay año de partida |
| M3 árido ≤ 12, M4 «sin aditivo» y aditivos de planta, M5 gestión de residuos, M7 carga incompleta | solo IA3 | solo si el contrato lo tarifa | **No**: lo decide el contrato |
| M4 aditivos especiales y fibras por observaciones, M6 tiempo de descarga | solo IA3 | leído (M6: umbral del contrato, del albarán o 60 min) | **No en F-133**: sería regla nueva (P5) |
| Incremento por LER (F-036 R16) | red de residuos (sv6) | LER de `contexto_linea` de la base | **No en F-133** (P3, H1) |
| Contenedores 3/6/9 (F-036, F-111) | `residuos_container_calc` | — | No es sintética: cambia la cantidad de la base; la blanca conserva la leída (R8) |

**H1 (hallazgo, viene de F-075):** en el sobre `no_contract` sv5 manda `contexto_linea_json` crudo y sv6 lo ignora
(`extra="ignore"`), así que `contexto_linea` llega nulo. La familia de la blanca sale solo de la clasificación del
documento (`familia_efectiva`; en un albarán `mixto`, ninguna ⇒ sin sintéticas), la designación se lee solo de
`descripcion` y el LER no llega. También deja `rol_linea` nulo en toda fila directa. Arreglarlo es sv5 (P4).

**Convivencia y ciclo de vida:**
- La sintética cuelga de su blanca (`parent_merge_line_id`) y la ficha la pinta con ella, como con contrato. La blanca
  sin importe sigue a `NULL` (R7) y bloquea aprobar con «sin valorar» (R28). La sintética no bloquea: tiene cantidad
  (la de la blanca) e importe 0 no nulo, y `esta_valorado` pide ningún importe nulo y alguno ≠ 0 (R29). Si la blanca
  no tiene cantidad, la sintética tampoco y las dos caen en F-065 R20, como hoy la blanca sola.
- sv9 no la manda (`es_linea_a_registrar(0)` es falso). Si el revisor le pone precio, F-106 recalcula el importe y
  entonces sí viaja.
- Revalorar: sin tocar, se sustituye (R17, R34); con contrato, la red la vuelve a emitir con la tarifa o, sin ella, en
  Forma C (nula: es F-118, fuera de aquí). Editada, F-106 la reaplica sobre su pareja (misma blanca y
  `modifier_source`).

## 3. Ficheros a crear

- `services/albaranes-persistencia/tests/test_f133_disparo.py` (R1–R5).
- `services/albaran-valoracion-persist/tests/test_f133_directa_sin_importes.py` (R6–R15, R30, R31).
- `services/albaran-valoracion-persist/tests/test_f133_sinteticas.py` (R32, R33, R9 y R13 enmendados, R31 con
  sintéticas; constructor y pipeline con repositorio falso).
- `services/albaran-valoracion-persist/tests/test_f133_reaplicar.py` (R16, R17, R34: SQLite en memoria).
- `services/albaranes-front/tests/test_f133_ficha.py` (R18, R19, R21–R23, R26–R29) y `test_f133_js.py` (R20, R24, R25).

## 4. Ficheros a modificar

**sv3 · `services/albaranes-persistencia/application/pipelines/persist_albaran_pipeline.py`**
- `_trigger_valuation_safely`: en la rama `not has_lines`, el SKIP pasa a `codigo or not (force or
  self._lineas_leidas_safely(merge_document_id) > 0)`. Con `codigo` no se leen las blancas (R3); con `force`, tampoco.
- `_trae_importes_safely` ⇒ `_lineas_leidas_safely(merge_document_id) -> int`: número de blancas
  (`importe_albaran(self._repository.importes_leidos(...)).lineas`); ante excepción, log y `0` (R4).

**sv6 · `services/albaran-valoracion-persist/`**
- `application/services/valoracion_directa.py`: `aplica` = `no_contract` con alguna línea (R6). `construir` añade, al
  final y como las inyectadas por las redes en `build`, las sintéticas de `sinteticas_de_codigo` (con
  `contrato_lines=[]`, sin sintéticas previas, la clasificación del sobre y todas las blancas como bases), y las
  construye con `_sintetica(dto, fila_de_la_blanca)` (R33): del DTO, `line_kind`, `parent_merge_line_id`,
  `modifier_source`, `modifier_reason`, `rol_linea` y `descripcion_linea`; de la fila de la blanca, cantidad (albarán
  y convertida), unidades y categoría, partida final, `partida_action` y descuento; precio nulo (`'neither'`),
  `importe_calculado=0.0` e `importe_source='calculated'` (lo que `_build_synthetic_line` ya pone a una sintética con
  importe 0), derivada `nueva_no_match` y `sintetica_sin_contrato`. `total_lines` y `lines_unmatched` cuentan todas las filas (R9).
  Docstring al día («sin sintéticas» deja de ser cierto).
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
- `infrastructure/database/review_repository.py`: `sql_valorado_documento` exige dentro del `EXISTS` un importe no
  nulo y distinto de 0 (el épsilon de `esta_valorado`); en el listado, `total_valorado` igual (R27). Una regla en los
  tres sitios: «sin ninguna fila con importe distinto de 0 no hay valorado».
- `sv4.md` (la frase «Valorar ahora funciona sin contrato si el albarán trae importes»).

**Tests que cambian de regla** (se reescriben citando el requisito nuevo; no se borran sin más):
`test_f075_disparo.py::test_f075_r4_*` ⇒ R1; `test_f075_valoracion_directa.py` (los dos de R8) ⇒ R6 y R14, y el de
R7 «sin sintéticas», si usa un hormigón que las dispara ⇒ R32; los `test_f075_r10_*` de `test_f075_ficha.py` ⇒ R22,
R24 y R25. Desviaciones ya anotadas por el implementer en `progress/impl_F-133.md` §4.

**Docs:** `docs/ARCHITECTURE.md`, regla 25 («Sin contrato ⇒ valoración directa, con o sin importes, con las sintéticas
de código a 0») y regla 20 («Copiar sin casar → Nueva» siempre en la ficha editable).

## 5. Clases y funciones

| Elemento | Capa | Firma y responsabilidad |
|---|---|---|
| `PersistAlbaranPipeline._lineas_leidas_safely` | sv3 application | `(merge_document_id: str) -> int`. Blancas del merge; `0` ante error |
| `PersistAlbaranPipeline._trigger_valuation_safely` | sv3 application | Misma firma. Sin contrato seleccionado publica si hay blancas o `force` |
| `ValoracionDirectaBuilder.aplica` | sv6 application | `(envelope) -> bool`. `no_contract` con alguna línea |
| `sinteticas_de_codigo` | sv6 application (pura) | `(*, bases: list[int], albaran_by_id, clasificacion, contrato_lines, sinteticas) -> list[LineValuationDto]`: la red de código de hoy, sin estado |
| `ValoracionDirectaBuilder._sintetica` | sv6 application | `(dto, fila_blanca: LineValuationRecord) -> LineValuationRecord` (R33) |
| `valuate_document_api` | sv4 interface_adapters | Misma ruta y respuesta. Deja de exigir contrato o importes |
| `DocumentDetailPayload.importe_valorado` | sv4 domain | `None` sin ninguna fila con importe distinto de 0 |
| `sql_valorado_documento` | sv4 infrastructure | Misma firma; solo valoraciones con alguna fila con importe distinto de 0 |

Sin puertos ni adaptadores nuevos. La composición no cambia. `valoracion_directa` importa de `valuation_builder` (que
no la importa: sin ciclo).

## 6. SQL

Ninguno: ni tablas ni columnas. Solo cambia una expresión de lectura de sv4 (`sql_valorado_documento`), portable.

## 7. Ficheros que NO se tocan

- `services/albaranes-comun/**`: `importe_albaran`, `esta_valorado`, `es_linea_a_registrar` y `es_fila_manual` ya dan
  lo que hace falta. Sin versión nueva.
- `services/albaranes-alta-sigrid/**` (sv9) y `services/albaran-valoracion-api/**` (sv5, también con H1 abierto: P4).
- sv6: `ValuationBuilder.build` y el resto de `valuation_builder.py` (solo la extracción de §4), `residuos_incrementos.py`,
  `residuos_container_calc.py`, `normalizador_partidas.py`, `partida_residuos.py`, `fila_completa.py` y
  `sqlalchemy_valuation_repository.py` (`_reaplicar` se prueba, no se cambia).
- sv4: `add_conciliacion_for_merge_line`, el PATCH de F-106 y la validación de aprobar (R28 y R29 se fijan con tests).
- sv3: `sqlalchemy_albaran_repository.py` y el enriquecimiento de contratos.

## 8. Despliegue y verificación (humano)

1. **Local primero** (Azurite, `infra/docs/levantar-pipeline-local.md`): un albarán sin contrato y sin importes ⇒ una
   fila por blanca, sin importe, y el botón; precio en todas ⇒ se aprueba; elegir contrato ⇒ las no tocadas se
   sustituyen. Un hormigón `HA-25/F/20/XC2/F/P` sin contrato ⇒ sintéticas de consistencia, fratasado y fibras a 0 y a
   revisión; con importe en las blancas se aprueba y sv9 no manda las sintéticas.
2. `.\infra\deploy.ps1 -Only sv6`, `.\check_deploy.ps1`; después `-Only sv3`; después `-Only sv4`.
3. En producción, sobre `25113baf-…` y `70fe966a-…`: «Valorar ahora» sin contrato ⇒ filas (uso normal de la app).

**Por qué sv6 primero:** si sv3 publicara antes, el sv6 viejo dejaría cabeceras `no_contract` vacías y, como sin
`force` no se re-ejecuta (R15), esos albaranes se quedarían sin filas hasta un «Valorar ahora».

## 9. T0 · diagnóstico en producción

Hecho el 2026-12-14 (solo lectura, lanzado por el humano). Consultas y resultado en `progress/spec_F-133.md` (§T0):
ninguno de los dos casos tenía contrato elegido (P1 cerrada; no es M1) y el caso 2 no tenía valoración (lo arregla
R1). D7: 23 albaranes afectados.

## 10. Riesgos y alternativas descartadas

- **D1 (b), sv3 escribe las filas:** escribiría en tablas de sv6 y duplicaría el constructor; dos servicios decidiendo
  la partida final va contra la regla 23. **D1 (c), sv4 al abrir la ficha:** una lectura que escribe; sus derivadas
  `manual_override` cuentan como puestas a mano (revalorar con contrato no las sustituiría, contra D5) y no pasa por
  las normalizaciones de partida.
- **D2 (b), importe 0 en la blanca sin importe:** es material real leído; a 0, en un albarán mixto se aprobaría y sv9
  **omitiría sin avisar** esas líneas (`es_linea_a_registrar`). Con nulo, el revisor lo ve y decide. Las sintéticas sí
  van a 0 (D11): las pone la app y no son material leído.
- **El botón crea filas manuales:** «Copiar sin casar → Nueva» crea derivadas `manual_override` con `cantidad ×
  precio` y sin normalizar la partida; revalorar las conserva. Su uso natural queda en los albaranes viejos.
- **Más mensajes en `q-valoracion`:** uno por albarán sin contrato; sv5 responde sin IA y sv6 no llama a IA4.
- **Sin contrato seleccionado pero con candidatos (D6):** filas automáticas mientras el revisor no elige; al elegir
  (`force`) se sustituyen (R17). Ya ocurre desde F-075.
- **Fila borrada que reaparece** al revalorar (como con contrato); evitarlo exige recordar los borrados (D4 b).
- **R27 cambia una cifra visible:** una valoración, con o sin contrato, sin ninguna fila con importe distinto de 0 pasa
  de «0,00 €» a «—» (P2 aceptada para el caso nulo; el 0 de las sintéticas lo extiende).
- **Sintética duplicada con una línea leída** que ya cobra el incremento (p. ej. «SUPLEMENTO FIBRAS» impresa): la red
  solo deduplica contra otras sintéticas, también con contrato (D12). A 0 no mueve dinero; si el revisor le pone
  precio, se cobraría dos veces.
- **Pareja ambigua al revalorar:** las cuatro sintéticas de código comparten `modifier_source='codigo_producto'`; con
  dos o más en la misma blanca, F-106 no encuentra pareja única y la edición se pierde con su aviso, como hoy con
  contrato.
- **Extracción en `valuation_builder.py`** (fichero crítico): se mueve código, no se cambia; la suite de sv6 entera,
  verde antes y después (T17), y la mutación de T11 lo cubren.
- **`app.js` en caché:** con el viejo, «Valorar ahora» queda desactivado sin contrato hasta refrescar. Sin riesgo de datos.
- **Mensaje no forzado tardío:** si el revisor crea filas con el botón antes del primer mensaje de sv6, R15 las
  protege; las demás blancas se quedan sin fila hasta «Valorar ahora» o el botón.

## 11. Frontera

**¿Cruza la frontera del proyecto? Sí, solo en lo documentado.** No cambian endpoints, tablas, columnas, variables ni
contratos de mensajes, y sv9 llama a sigrid-api con los mismos campos. Pero `azure-apps/albaranes.md` §12 describe
cuándo publica sv3 `q-valoracion` sin contrato («si alguna línea trae `precio_neto`») y qué es una valoración
`no_contract` (ahora, también con las sintéticas de código a 0). Se actualiza **ese documento y solo ese**, en commit
aparte en `azure-apps` tras `git pull --rebase` (T12); el push es del humano.

## 12. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Dónde nace la copia automática | (a) sv6, abriendo la valoración directa de F-075, con sv3 publicando siempre que no haya contrato seleccionado; (b) sv3 al persistir; (c) sv4 al abrir la ficha | (a) | (a), humano 2026-12-14 |
| D2 Precio e importe de una línea sin importe leído | (a) importe nulo, precio el unitario leído si lo hay, a revisión con `sin_importe_en_albaran`; (b) importe 0, por analogía con F-118 | (a): es material real; a 0 sv9 lo omitiría sin avisar (§10) | (a), humano 2026-12-14 |
| D3 Aprobar y alta de esas filas | (a) sin cambio: no se aprueba hasta que cada fila tenga importe; sv9 intacto; (b) aprobar y que sv9 las omita; (c) alta a precio 0 | (a) | (a), humano 2026-12-14; R28 con el aviso «sin valorar», humano 2026-12-15 |
| D4 Lo que el revisor ya tocó a mano | (a) lo de hoy (sin `force` no se re-ejecuta; con `force`, F-106); (b) además recordar las filas borradas | (a) | (a), humano 2026-12-14 |
| D5 Revalorar después con un contrato | (a) las automáticas se sustituyen y las editadas se conservan; (b) conservarlas todas | (a) | (a), humano 2026-12-14 |
| D6 Qué es «sin contrato» | (a) sin contrato seleccionado, haya o no candidatos; (b) solo si Sigrid no devuelve ninguno | (a) | (a), humano 2026-12-14 |
| D7 Albaranes ya en la bandeja sin filas | (a) sin proceso masivo: «Valorar ahora» o el botón; (b) además un script que republica | (a), con el recuento de T0 | (a), humano 2026-12-14 |
| D8 Nivel de rigor | (a) `critico`, disparador 1; (b) `estandar` | (a) | (a), humano 2026-12-14 |
| D9 Qué sintéticas sin contrato (§2 bis) | (a) solo las cuatro de la red de código de hormigón; (b) además el incremento por LER (exige sv5, H1, y contar contenedores en la directa); (c) además reglas nuevas para M6 y aditivos leídos | (a): disparo solo leído y regla que ya existe; (b) y (c) son trabajo propio (P3–P5) | |
| D10 En qué valoraciones directas | (a) en todas, traiga o no importes el albarán (con contrato también salen con importes, F-075 v2-P3); (b) solo si la blanca padre no trae importe | (a): una sola regla; a 0 no cambian el total. Sustituye a F-075 R7 en lo de las sintéticas | |
| D11 Importe y precio de la sintética | (a) importe 0, precio nulo, a revisión con `sintetica_sin_contrato`; (b) importe 0 y precio 0; (c) nulos | (a): no se inventa tarifa y, al poner precio, F-106 recalcula | importe 0: humano 2026-12-15 («igual que F-118»); precio y motivo, pendientes |
| D12 Sintética que ya cobra una línea leída | (a) como con contrato: solo se deduplica contra otras sintéticas; (b) además no emitirla si otra blanca nombra su clave (CONSISTENCIA, FRATASAD, FIBRA, SULFORRES) | (a): una sola regla y a 0 no viaja; (b) es lógica nueva solo para la directa | |

**Preguntas:**
- **P1** (cerrada por T0, 2026-12-14) y **P2** (aceptada, 2026-12-14): ver `progress/spec_F-133.md`.
- **P3.** Incremento por LER sin contrato: F-036 R17 lo emite aunque el contrato no lo tarife, pero el recargo lo fija
  el contrato del gestor. ¿Existe sin contrato? Si sí, exige H1 (sv5) y contar contenedores en la directa: feature aparte.
- **P4.** H1 (`contexto_linea` perdido en el sobre `no_contract`): ¿feature aparte de sv5 (recomendado) o dentro de F-133?
- **P5.** M6 (tiempo de descarga con horas leídas) y aditivos especiales o fibras por observaciones solo los emite IA3.
  ¿Se quieren sin contrato? Sería una regla determinista nueva o IA3 sin contrato: fuera de F-133 (recomendado).
- **F-118** sigue `pending`, sin spec ni código: «igual que F-118» se toma de su decisión (importe 0, no bloquea, no
  viaja). Si F-118 decide otra cosa para el precio o el motivo, D11 se alinea con ella.
