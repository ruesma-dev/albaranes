# F-133 · Albarán sin contrato: las líneas leídas pasan solas a «Líneas a Sigrid» — diseño

**Rigor: `estandar` en `features.json`; se propone `critico` (D8).** Disparador 1 de `CHECKPOINTS.md` («registra
dinero que se contabiliza»): `services/albaran-valoracion-persist/application/services/valoracion_directa.py` y
`application/pipelines/run_valuation_pipeline.py` deciden qué filas (cantidad, partida o almacén, importe leído) llegan
a aprobarse y sv9 da de alta en Sigrid. F-075 se declaró `critico` sobre ese mismo fichero. En contra: el cálculo de la
fila no cambia, solo la puerta que decide si hay filas; por eso va como decisión y no como hecho.

**Servicios:** sv3 (disparo), sv6 (valoración directa), sv4 (ficha). Sin DDL, sin mensajes, sin variables nuevas, sin
versión nueva de comun. Despliegue: **sv6 ⇒ sv3 ⇒ sv4** (§8).

## 1. Encaje y límite de servicio

La copia automática nace en **sv6** (D1 = a): es el dueño de `albaran_valuations`, `albaran_line_valuations` y
`contrato_lines_derived`, y ya tiene la rama que hace justo esto desde F-075 (`ValoracionDirectaBuilder`). Hoy esa rama
solo se abre si alguna línea trae importe; F-133 la abre a todo sobre `no_contract` con líneas. Ninguna responsabilidad
nueva: no hay servicio ni proyecto que extraer.

Recorrido de un albarán sin contrato tras F-133:

| Paso | Hoy | Con F-133 |
|---|---|---|
| sv3, al persistir | Publica `q-valoracion` sin contrato solo si trae importes (o con `force`) | Publica siempre que haya blancas (R1, R2) |
| sv5 | Sobre `no_contract`, sin IA | Igual, no se toca |
| sv6, partidas | Normaliza (F-076, F-117) y asigna residuos (F-111) antes de la rama `no_contract` | Igual: ya está antes (R10, R11) |
| sv6, rama `no_contract` | Con importes, valoración directa; sin ellos, cabecera vacía | Con líneas, valoración directa (R6); cabecera vacía solo sin líneas (R14) |
| sv6, persistir | `replace_valuation` reaplica lo editado (F-106) | Igual (R16, R17) |
| sv4, ficha | Sin valoración no hay botón; «Valorar ahora» exige contrato o importes | Botón siempre (R18); «Valorar ahora» siempre (R22, R24) |
| sv4, aprobar | Rechaza filas sin cantidad o importe | Igual (R28) |
| sv9 | Alta sin vincular de lo aprobado | Igual, no se toca (R29) |

## 2. «Lo demás» que no depende del contrato

| Regla | Dónde | ¿Se aplica sin contrato? |
|---|---|---|
| Proveedor, obra, fecha y pie (F-073, F-070, F-075) | sv3, antes del disparo | Sí, ya hoy |
| Partida normalizada y equivalente (F-076, F-117; F-137 al implementarse) | sv6 `NormalizadorPartidas`, antes de la rama | Sí (R10) |
| Partida de residuos del capítulo de gestión (F-111) | sv6 `AsignadorPartidaResiduos`, antes de la rama | Sí (R11) |
| Sin partida = almacén (F-051) | `ValoracionDirectaBuilder._linea` | Sí (R10) |
| Fila con lo que la ficha enseña (F-078) | `completar_registros` | Sí (R12) |
| Lo editado manda (F-065, F-106) | `replace_valuation` | Sí (R15–R17) |
| Unidades | Unidad y cantidad del albarán, factor 1 | Sí; no hay unidad de contrato a la que convertir (R8) |
| IVA por línea (F-128) | Nada en `dev`: F-128 está `blocked` en su rama | No aplica; F-128 las tratará como cualquier fila |
| IA3, IA4, sintéticas M1–M7, contenedores de residuos, `PriceReconciler`, `valorado_distinto_de_albaran` | Necesitan precio o tarifa de contrato | No: es el paso que se salta (R13) |

## 3. Ficheros a crear

- `services/albaranes-persistencia/tests/test_f133_disparo.py` (R1–R5).
- `services/albaran-valoracion-persist/tests/test_f133_directa_sin_importes.py` (R6–R15, R30, R31: constructor y
  pipeline con repositorio falso).
- `services/albaran-valoracion-persist/tests/test_f133_reaplicar.py` (R16, R17: SQLite en memoria, como
  `test_f106_reaplicar.py`).
- `services/albaranes-front/tests/test_f133_ficha.py` (R18, R19, R21–R23, R26–R29: plantilla, ruta y repositorio con
  los fixtures `f075_bbdd` y `f065_bbdd`).
- `services/albaranes-front/tests/test_f133_js.py` (R20, R24, R25: con `tests/dom_falso.js`, como `test_f106_js.py`).

## 4. Ficheros a modificar

**sv3 · `services/albaranes-persistencia/application/pipelines/persist_albaran_pipeline.py`**
- `_trigger_valuation_safely` (hoy 603–689): en la rama `not has_lines`, la condición de SKIP pasa a
  `codigo or not (force or self._lineas_leidas_safely(merge_document_id) > 0)`. El orden importa: con `codigo` no se
  leen las blancas (R3) y con `force` tampoco hace falta. Docstring y texto del log al día.
- `_trae_importes_safely` se sustituye por `_lineas_leidas_safely(merge_document_id) -> int`: el número de blancas,
  `importe_albaran(self._repository.importes_leidos(...)).lineas`; ante cualquier excepción, log y `0` (R4). El
  repositorio no cambia (`importes_leidos` ya devuelve una entrada por blanca).

**sv6 · `services/albaran-valoracion-persist/`**
- `application/services/valoracion_directa.py`: `ValoracionDirectaBuilder.aplica` pasa a
  `status == "no_contract"` y `context.lineas_albaran` no vacío. `construir` y `_linea` no cambian: ya dejan nulo el
  importe de una línea sin importe leído y la mandan a revisión (R7–R9 fijan ese comportamiento para el albarán
  entero). Docstring del módulo al día (la frase «alguna línea trae importe» deja de ser condición).
- `application/pipelines/run_valuation_pipeline.py`: docstring del paso 3, comentario de la rama y log de
  `_persistir_directa` («… valoración directa con N líneas, M sin importe»). La rama de cabecera vacía se queda, ya
  solo para un sobre sin líneas (R14).

**sv4 · `services/albaranes-front/`**
- `templates/document_detail.html`: `#bulk-copy-btn` sale del `{% if valuation %}` (queda dentro de
  `{% if editable %}`, delante de «Añadir línea»); «Borrar todas» y «Almacén a todas las líneas» se quedan dentro
  (R18, R19). El botón «Valorar ahora» pierde `data-trae-importes` y su texto es fijo (R24, R26).
- `static/app.js`: desaparecen `motivoNoValorar` y `puedeValorar` y sus tres usos (`triggerValuate`, el estado inicial
  del combo de contrato y la rama «Sin contrato»); `avisoSinContrato()` no recibe parámetro y devuelve el texto de R25.
  El manejador de `bulkCopyBtn` no cambia: no depende de que haya filas.
- `interface_adapters/web/app.py`, `valuate_document_api`: se retiran `sin_contrato_con_importes` y el 409 «Elige un
  contrato antes de valorar». La guarda de «sin líneas leídas» y `comprobar_editable` se quedan (R22, R23).
- `domain/models/review_models.py`, `importe_valorado`: `None` si ninguna fila (de blanca o sintética) tiene
  `importe_calculado` (R27).
- `infrastructure/database/review_repository.py`: `sql_valorado_documento` añade `AND alv.importe_calculado IS NOT
  NULL` dentro del `EXISTS`; en el listado, `total_valorado` solo si algún importe de `importes_by_doc[row.id]` no es
  nulo (R27). Una sola regla en los tres sitios: «sin ninguna fila con importe no hay valorado».
- `sv4.md` (la frase «Valorar ahora funciona sin contrato si el albarán trae importes»).

**Tests que cambian de regla** (se reescriben citando el requisito que los sustituye; no se borran sin más):
- `albaranes-persistencia/tests/test_f075_disparo.py`: `test_f075_r4_sin_importes_no_publica` ⇒ R1.
- `albaran-valoracion-persist/tests/test_f075_valoracion_directa.py`: `test_f075_r8_sin_ningun_importe_no_aplica` y
  `test_f075_pipeline_r8_no_contract_sin_importes_persiste_la_cabecera_vacia` ⇒ R6 y R14.
- `albaranes-front/tests/test_f075_ficha.py`: los `test_f075_r10_*` que fijan «sin contrato solo con importes» (el
  409, `data-trae-importes` y las tres funciones de `app.js`) ⇒ R22, R24 y R25.
- `test_f115_disparo_force.py` no debería cambiar (con `force` se publicaba ya); si alguno falla, se para y se anota.

**Docs:** `docs/ARCHITECTURE.md`, regla 25 (punto «Sin contrato y con importes ⇒ valoración directa»: pasa a «Sin
contrato ⇒ valoración directa, con o sin importes», incluida su frase «`no_contract` si no los trae») y, en la regla
20, que «Copiar sin casar → Nueva» está siempre en la ficha editable.

## 5. Clases y funciones

| Elemento | Capa | Firma y responsabilidad |
|---|---|---|
| `PersistAlbaranPipeline._lineas_leidas_safely` | sv3 application | `(merge_document_id: str) -> int`. Blancas del merge; `0` ante error. Sustituye a `_trae_importes_safely` |
| `PersistAlbaranPipeline._trigger_valuation_safely` | sv3 application | Misma firma. Sin contrato seleccionado publica si hay blancas o `force` |
| `ValoracionDirectaBuilder.aplica` | sv6 application | `(envelope) -> bool`. `no_contract` con alguna línea |
| `valuate_document_api` | sv4 interface_adapters | Misma ruta y respuesta. Deja de exigir contrato o importes |
| `DocumentDetailPayload.importe_valorado` | sv4 domain | `None` sin ninguna fila con importe |
| `sql_valorado_documento` | sv4 infrastructure | Misma firma; solo valoraciones con alguna fila con importe |

Sin puertos ni adaptadores nuevos. La composición no cambia.

## 6. SQL

Ninguno: ni tablas ni columnas. Solo cambia una expresión de lectura de sv4 (`sql_valorado_documento`), que sigue
siendo portable (PostgreSQL y SQLite).

## 7. Ficheros que NO se tocan

- `services/albaranes-comun/**`: `importe_albaran`, `esta_valorado`, `es_linea_a_registrar` y `es_fila_manual` ya dan
  lo que hace falta. Sin versión nueva.
- `services/albaranes-alta-sigrid/**` (sv9) y `services/albaran-valoracion-api/**` (sv5).
- sv6: `valuation_builder.py`, `normalizador_partidas.py`, `partida_residuos.py`, `fila_completa.py` y
  `infrastructure/database/sqlalchemy_valuation_repository.py` (`_reaplicar` se prueba, no se cambia).
- sv4: `add_conciliacion_for_merge_line`, el PATCH de fila de F-106 y la validación de aprobar (se fijan con tests).
- sv3: `sqlalchemy_albaran_repository.py` y el enriquecimiento de contratos.

## 8. Despliegue y verificación (humano)

1. **Local primero** (Azurite, `infra/docs/levantar-pipeline-local.md`): un albarán sin contrato y sin importes ⇒ la
   ficha abre con una fila por blanca, sin importe, y con el botón; poner precio a todas ⇒ se aprueba. Elegir después
   un contrato ⇒ las filas no tocadas se sustituyen por las del contrato.
2. `.\infra\deploy.ps1 -Only sv6`, `.\check_deploy.ps1`; después `-Only sv3`; después `-Only sv4`.
3. En producción, sobre `25113baf-…` y `70fe966a-…`: «Valorar ahora» sin contrato ⇒ filas (uso normal de la app).

**Por qué sv6 primero:** si sv3 publicara antes, el sv6 viejo dejaría cabeceras `no_contract` vacías y, como sin
`force` no se re-ejecuta (R15), esos albaranes se quedarían sin filas hasta un «Valorar ahora».

## 9. T0 · diagnóstico en producción (solo lectura; lo lanza el humano o el líder con las `PG_*` de Azure)

No se pudo ejecutar al redactar: la consola no tenía las `PG_*` de Azure y los MCP de datos apuntan a `sigrid_dm`,
no a la base `albaranes`. La consulta devuelve solo recuentos y códigos, ningún importe:

```sql
SELECT d.id, d.selected_contrato_codigo, d.approved,
       (SELECT COUNT(*) FROM albaran_lines_merge l WHERE l.document_id = d.id)            AS blancas,
       (SELECT COUNT(l.precio_neto) FROM albaran_lines_merge l WHERE l.document_id = d.id) AS con_importe,
       (SELECT COUNT(*) FROM albaran_contratos_merge c WHERE c.document_id = d.id)        AS candidatos,
       v.status, v.prompt_key, v.contrato_codigo, v.review_reasons_json,
       (SELECT COUNT(*) FROM albaran_line_valuations lv WHERE lv.valuation_id = v.id)     AS filas
FROM albaran_documents_merge d LEFT JOIN albaran_valuations v ON v.document_id = d.id
WHERE d.id IN ('70fe966a-4305-4258-b26c-5f2d12411cdf', '25113baf-81e5-40a2-be2a-18ab25f1fad7');
```

Lectura: `selected_contrato_codigo` nulo y `status` nulo ⇒ sv3 no publicó (R1 lo arregla); `status='no_contract'` con
0 filas ⇒ cabecera vacía (R6); **`selected_contrato_codigo` no nulo ⇒ PARAR**: es M1 (contrato sin líneas), fuera de
alcance. Para D7, el recuento de afectados:

```sql
SELECT COUNT(*) FROM albaran_documents_merge d
WHERE COALESCE(d.selected_contrato_codigo, '') = '' AND d.approved = FALSE AND d.deleted_at_utc IS NULL
  AND EXISTS (SELECT 1 FROM albaran_lines_merge l WHERE l.document_id = d.id)
  AND NOT EXISTS (SELECT 1 FROM albaran_line_valuations lv JOIN albaran_valuations v ON v.id = lv.valuation_id
                  WHERE v.document_id = d.id);
```

## 10. Riesgos y alternativas descartadas

- **D1 (b), sv3 escribe las filas:** sv3 escribiría en tablas de sv6 y duplicaría el constructor; dos servicios
  decidiendo la partida final va contra la regla 23, que la pone en sv6.
- **D1 (c), sv4 al abrir la ficha:** una lectura que escribe y que depende de que alguien abra el albarán (la bandeja
  seguiría sin filas). Además la copia de sv4 crea derivadas `manual_override`, que cuentan como puestas a mano:
  al elegir contrato después, revalorar las conservaría todas y el contrato no las sustituiría nunca (contra D5). Y no
  pasa por la normalización de partidas ni por la de residuos.
- **D2 (b), importe 0:** F-118 habla de la línea «que puso la app» sin tarifa; aquí la línea es material real leído
  del papel. Con 0, `esta_valorado` seguiría en falso si todas van a 0 (mensaje «no valorado», menos claro que «Líneas
  sin cantidad o importe») y, en un albarán mixto, se aprobaría y sv9 **omitiría sin avisar** las líneas a 0
  (`es_linea_a_registrar`): material recibido que no llega a Sigrid. Con nulo, el revisor lo ve y decide.
- **El botón crea filas manuales:** «Copiar sin casar → Nueva» (R18) sigue creando derivadas `manual_override` con
  importe `cantidad × precio` y sin normalizar la partida; revalorar las conserva («Revalorar conserva N líneas
  puestas a mano»). Es lo de hoy. Tras F-133 su uso natural queda en los albaranes viejos y en las filas borradas.
- **Más mensajes en `q-valoracion`:** uno por albarán sin contrato. sv5 responde sin IA y sv6 no llama a IA4; el
  coste es la lectura de la lista de partidas de la obra (en caché, F-076).
- **Sin contrato seleccionado pero con candidatos (D6):** el albarán recibe filas automáticas mientras el revisor no
  elige; al elegir (`force`) se sustituyen (R17). Ya ocurre desde F-075 con los que traen importes.
- **Fila borrada que reaparece:** si el revisor borra una fila automática y luego revalora, vuelve (como con
  contrato). Evitarlo exige recordar los borrados: estado nuevo, descartado en D4 (b).
- **R27 cambia una cifra que ya se ve hoy:** una valoración con contrato cuyas filas no tienen ningún importe pasa de
  «0,00 €» a «—» en ficha y bandeja. Es la misma regla y es más veraz, pero es un cambio visible fuera de «sin
  contrato».
- **`app.js` en caché:** un navegador con el `app.js` viejo y la plantilla nueva (sin `data-trae-importes`) deja
  «Valorar ahora» desactivado sin contrato hasta refrescar. Sin riesgo de datos.
- **Mensaje no forzado tardío:** si el revisor crea filas con el botón antes de que llegue el primer mensaje de
  sv6, R15 las protege (hay valoración `manual` ⇒ no se re-ejecuta); las demás blancas se quedan sin fila hasta
  «Valorar ahora» o el botón.

## 11. Frontera

**¿Cruza la frontera del proyecto? Sí, solo en lo documentado.** No cambian endpoints, tablas, columnas, variables ni
contratos de mensajes, y sv9 llama a sigrid-api con los mismos campos. Pero `azure-apps/albaranes.md` §12 describe
cuándo publica sv3 `q-valoracion` sin contrato («si alguna línea trae `precio_neto`») y qué significa una valoración
`no_contract`; las dos frases dejan de ser ciertas. Se actualiza **ese documento y solo ese**, en commit aparte en
`azure-apps` tras `git pull --rebase` (T12); el push es del humano.

## 12. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Dónde nace la copia automática | (a) sv6, abriendo la valoración directa de F-075 a las líneas sin importe, con sv3 publicando siempre que no haya contrato seleccionado; (b) sv3 al persistir, escribiendo él las filas; (c) sv4 al abrir la ficha | (a) || (a), humano 2026-12-14 |
| D2 Precio e importe de una línea que el albarán trae sin importe | (a) importe nulo y precio el unitario leído si lo hay; fila a revisión con `sin_importe_en_albaran` (lo que F-075 ya hace con las parciales); (b) importe 0, por analogía con F-118 | (a): F-118 es para líneas que inventa la app; estas son material real y a 0 sv9 las omitiría sin avisar (§10) || (a), humano 2026-12-14 |
| D3 Aprobar y alta en Sigrid de esas filas | (a) sin cambio: no se aprueba hasta que cada fila tenga cantidad e importe (el revisor pone precio o importe, borra la fila, o elige contrato y revalora); sv9 intacto, alta sin vincular; (b) dejar aprobar con filas sin importe y que sv9 las omita; (c) darlas de alta en Sigrid a precio 0 | (a): (b) y (c) cambian F-053 y sv9 y piden ficha propia || (a), humano 2026-12-14 |
| D4 Lo que el revisor ya tocó a mano | (a) lo de hoy, sin código nuevo: sin `force` sv6 no re-ejecuta; con `force`, F-106 reaplica lo editado y conserva las filas manuales; una fila borrada reaparece al revalorar; (b) además, recordar las filas borradas para no recrearlas | (a) || (a), humano 2026-12-14 |
| D5 Revalorar después con un contrato | (a) las filas automáticas no son «puestas a mano»: elegir contrato las sustituye por la valoración contra el contrato y solo se conservan las editadas; (b) conservarlas todas como manuales | (a) || (a), humano 2026-12-14 |
| D6 Qué es «sin contrato» | (a) sin contrato seleccionado, haya o no candidatos (criterio de F-075 R3); (b) solo si Sigrid no devuelve ningún contrato para CIF y obra | (a) || (a), humano 2026-12-14 |
| D7 Albaranes que ya están en la bandeja sin filas | (a) sin proceso masivo: «Valorar ahora» (que pasa a funcionar sin contrato y sin importes) o «Copiar sin casar → Nueva»; (b) además, un script que lanza el humano tras desplegar y republica la valoración de los no aprobados sin contrato y sin filas (escribe en colas de producción) | (a), y decidir (b) con el recuento de T0 || (a), humano 2026-12-14 |
| D8 Nivel de rigor | (a) `critico`, disparador 1 (cabecera); (b) `estandar`, como está en `features.json` | (a): mismo fichero y mismo mecanismo que F-075 || (a), humano 2026-12-14 |

**Preguntas:**
- **P1.** El caso 1 (`70fe966a-…`), ¿tenía un contrato elegido sin líneas? Si T0 dice que sí, F-133 no lo arregla (§9). **Cerrada por T0 (2026-12-14): no tenía; sigue en alcance.**
- **P2.** (Aceptada por el humano el 2026-12-14.) R27 («—» en vez de «0,00 €» sin ninguna fila con importe) alcanza también a valoraciones con contrato. ¿De acuerdo?
