<!-- progress/spec_F-133.md -->
# F-133 · informe del spec-author (2026-12-14)

Spec en `specs/F-133-sin-contrato-lineas-a-sigrid/` (`requirements.md` 149/150, `design.md` 224/250, `tasks.md` 17
tareas). `python -m harness.tamano --feature F-133`: dentro de los topes. Rama
`feature/F-133-sin-contrato-lineas-a-sigrid`, worktree `../albaranes-F-133`. No se tocó código ni `features.json`.

## 1. Diagnóstico (leído en el código; lo que dijo el líder, verificado)

Hay **tres** piezas, no dos. La tercera (sv3) no estaba en el encargo y es la que explica el caso 2:

1. **sv3 no publica.** `persist_albaran_pipeline.py`, `_trigger_valuation_safely` (603–689): sin contrato
   seleccionado solo publica `q-valoracion` si el albarán trae importes o viene con `force` (F-075 R4, F-115 R7). Un
   albarán nuevo sin contrato y sin importes **no tiene fila en `albaran_valuations`**. Por eso en el caso 2 no hay
   botón: la plantilla lo pinta dentro de `{% if valuation %}`.
2. **sv6, confirmado.** `run_valuation_pipeline.py` 260–300 y `valoracion_directa.py` 66–73: `aplica` exige algún
   importe leído; sin ninguno, cabecera vacía `no_contract_selected`. A esa rama solo se llega hoy con `force`.
   `ValoracionDirectaBuilder._linea` **ya sabe** construir una línea sin importe (importe nulo, revisión
   `sin_importe_en_albaran`): lo hace en los albaranes parciales de F-075. El cambio en sv6 es la condición de `aplica`.
3. **sv4, confirmado y ampliado.** El botón va dentro de `{% if valuation %}` (`document_detail.html` 621). Además
   «Valorar ahora» sin contrato exige importes: 409 en `app.py` (1427–1438) y tres funciones en `app.js` (1454–1473).
   El JS del botón y su endpoint (`add_conciliacion_for_merge_line`) **ya funcionan sin valoración**: el endpoint
   crea la cabecera `manual`. La parte 2 de la petición es un cambio de plantilla.

«Lo demás que no depende del contrato» ya está antes de la rama `no_contract` o dentro de la valoración directa:
normalización de partida (F-076, F-117; F-137 vive en el mismo `NormalizadorPartidas`), partida de residuos (F-111),
almacén (F-051), `completar_registros` (F-078) y reaplicar lo editado (F-106). Tabla en design §2.

**IVA por línea (F-128):** en `dev` no hay nada (ni código ni spec; todo está en su rama, `blocked`). F-133 no lo
toca. Las filas que crea son filas corrientes de `albaran_line_valuations`, así que F-128 las cubrirá sin trabajo extra.

**No pude consultar la BBDD de producción.** La consola no tenía las `PG_*` de Azure y los MCP de datos disponibles
apuntan a `sigrid_dm`, no a la base `albaranes`. No busqué credenciales por otra vía. Queda como T0 (solo lectura) con
las dos consultas escritas en design §9; devuelven recuentos y códigos, ningún importe. Consecuencia: el caso 1
(`70fe966a-…`) **no está diagnosticado con datos**. Si T0 muestra que tenía un contrato elegido sin líneas (M1 de
F-075), F-133 no lo arregla y hay que volver al humano (P1).

## 2. Decisiones que necesita el humano (tabla completa en design §12)

| | Recomendado | Por qué |
|---|---|---|
| D1 dónde nace la copia | (a) sv6, abriendo la valoración directa de F-075; sv3 publica siempre | sv6 es el dueño de las tablas y ya tiene la rama. En sv4 las filas saldrían como «puestas a mano» y un contrato elegido después no las sustituiría |
| D2 precio e importe sin importe leído | (a) importe nulo, fila a revisión | F-118 es para líneas que inventa la app. Estas son material real: a 0, en un albarán mixto sv9 las omitiría sin avisar |
| D3 aprobar y alta | (a) sin cambio: no se aprueba hasta completar cada fila; sv9 intacto | Las otras opciones cambian F-053 y sv9 |
| D4 lo tocado a mano | (a) lo de hoy (sin `force` no se re-ejecuta; con `force`, F-106) | Sin código nuevo; una fila borrada reaparece al revalorar, como con contrato |
| D5 revalorar con contrato | (a) las filas automáticas se sustituyen, las editadas se conservan | Es lo que hace `_reaplicar` con una derivada `nueva_no_match` sin edición |
| D6 qué es «sin contrato» | (a) sin contrato seleccionado, haya o no candidatos | Criterio de F-075 R3 |
| D7 albaranes ya en la bandeja | (a) sin proceso masivo: «Valorar ahora» o el botón | Un republicado masivo escribe en colas de producción; decidirlo con el recuento de T0 |
| D8 rigor | (a) `critico`, disparador 1 | Mismo fichero y mecanismo que F-075. Dudoso: el cálculo de la fila no cambia, solo la puerta |

Preguntas: **P1** (caso 1, arriba) y **P2**: R27 hace que una valoración sin ninguna fila con importe enseñe «—» y no
«0,00 €» en ficha y bandeja. Hace falta para que los albaranes de F-133 no salgan como «valorados a 0», pero alcanza
también a valoraciones con contrato en ese estado.

## 3. Lo que el líder tiene que saber

- **`features.json` no nombra sv3** en `servicios` y la spec lo toca. Falta añadirlo; yo no lo edité.
- **Sustituye requisitos de F-075**: R3 y R4 (sv3), R8 (sv6) y R10 (sv4). Sus tests se reescriben citando el requisito
  nuevo (lista en design §4). La regla 25 de `docs/ARCHITECTURE.md` cambia (T10).
- **Frontera: sí, solo documental.** `azure-apps/albaranes.md` §12 describe cuándo publica sv3 sin contrato; deja de
  ser cierto. Commit aparte en `azure-apps` (T12). Sin endpoints, tablas, variables ni mensajes nuevos.
- **Despliegue sv6 ⇒ sv3 ⇒ sv4**, al revés de lo habitual. Con sv3 antes, el sv6 viejo dejaría cabeceras vacías que
  no se rehacen sin `force`.
- **Sin e2e**: ningún servicio declara el bloque `e2e`; todos los requisitos son `(capa: unit)`.
- **Atribución del commit**: lo firmé con el modelo que realmente lo escribió (`Claude Fable 5.2`), como manda la
  configuración de la sesión, y no con la línea `Claude Opus 5.5` del encargo.

## 4. Observaciones fuera de alcance

- **O1.** El banner de la ficha dirá «Albarán valorado · Contrato aplicado: —» en estos albaranes. Ya pasa con las
  valoraciones directas de F-075. No se incluye; es un retoque de plantilla si el humano lo quiere.
- **O2.** «Copiar sin casar → Nueva» calcula el importe como `cantidad × precio` y no normaliza la partida; la
  valoración directa usa el importe leído y sí la normaliza. Dos caminos, dos resultados para la misma blanca.
- **O3.** Con contrato seleccionado sin líneas de contrato, sv3 no publica nunca, ni con `force`: ese albarán no se
  puede valorar ni pasar a filas salvo con el botón. No es F-133.

## T0 · diagnóstico en producción (2026-12-14, solo lectura, lanzado por el humano)

| Documento | Contrato elegido | Candidatos | Aprobado | Blancas (con importe) | Valoración | Filas |
|---|---|---|---|---|---|---|
| caso 1, `70fe966a-…` | ninguno | 0 | sí | 1 (0) | `manual`, sin contrato | 1 |
| caso 2, `25113baf-…` | ninguno | 0 | no | 1 (0) | no existe | 0 |

- **Caso 2:** sin contrato y sin fila en `albaran_valuations` ⇒ sv3 no publicó `q-valoracion`. Es lo que arregla R1.
- **Caso 1 (P1, cerrada):** ni el documento ni su valoración tienen contrato, y no hay candidatos ⇒ no es M1; sigue
  dentro del alcance. Matiz: la foto es posterior al arreglo a mano (valoración `manual` con 1 fila, ya aprobado), así
  que el estado original no se ve; no hay rastro de que tuviera contrato.
- **D7:** 23 albaranes afectados (sin contrato elegido, sin aprobar, con líneas leídas y sin filas). La consulta no
  separa los que tienen candidatos por elegir.

### Consultas de T0 (trasladadas desde design §9 el 2026-12-15 para dejar sitio a la enmienda)

Solo recuentos y códigos, ningún importe. Lectura: `selected_contrato_codigo` nulo y `status` nulo ⇒ sv3 no publicó
(R1); `status='no_contract'` con 0 filas ⇒ cabecera vacía (R6); `selected_contrato_codigo` no nulo ⇒ M1, fuera de
alcance. La segunda es el recuento de afectados de D7.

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

## Enmienda 2026-12-15 (spec-author, a petición del humano)

Origen: el bloqueo de T8 (`progress/impl_F-133.md` §0) y una petición nueva del humano. Spec enmendada en
`specs/F-133-sin-contrato-lineas-a-sigrid/` (`requirements.md` 149/150, `design.md` 243/250; T0–T7 intactas). No se
tocó código, tests ni `features.json` (F-133 sigue `blocked` hasta que el humano apruebe la enmienda).

### Qué cambia

1. **R28 = opción (a)** (decidido por el humano). Con filas sin importe, aprobar se rechaza con el aviso de hoy «No se
   puede aprobar un albarán sin valorar» (F-053 R37, `AlbaranSinValorarError`), en ficha y listado. Sin código nuevo.
   D3 anota la enmienda; design §1 (fila «aprobar») y T8 al día. Design §7 no lo citaba.
2. **Sintéticas sin contrato** («que también genere las líneas sintéticas que toquen, por ejemplo en hormigones»;
   importe «igual que F-118»). Nuevos **R32** (qué se emite), **R33** (cómo: importe 0, precio nulo, a revisión) y
   **R34** (revalorar). Enmendados **R9** (recuentos de cabecera con sintéticas), **R12**, **R13** (ya no «ni
   sintéticas»), **R17**, **R27** (el «—» pasa a «sin ninguna fila con importe distinto de 0», si no la sintética a 0
   pintaría «0,00 €»), **R29** (aprobable con sintéticas a 0; sv9 no las manda), **R30** y **R31**. Sustituye a F-075 R7
   en lo de las sintéticas. Design: §2 bis nuevo (tabla y ciclo de vida), §4 (sv6 toca `valuation_builder.py` solo para
   extraer la red de código a `sinteticas_de_codigo`), §5, §7, §8, §10, §11, §12 (D9–D12, P3–P5).
3. **Tareas nuevas:** T17 (extracción sin cambio de comportamiento), T18 (RED de R32/R33 y constructor), T19 (R34). T8,
   T9, T10, T12 y T13 cambian de texto. Para caber: el SQL de T0 pasó aquí (arriba), el texto de D1–D8 ya decididas
   se resumió y el origen y el diagnóstico de `requirements.md` se compactaron, sin tocar ningún requisito normativo.

### Tabla de las reglas sintéticas (detalle en design §2 bis)

| Regla | Dónde vive | ¿Sin contrato? | Por qué |
|---|---|---|---|
| M2 consistencia F/L/S | red de código sv6 (`_sinteticas_codigo_faltantes`) e IA3 | **Sí** | Disparo: 2ª posición de la designación leída |
| M8 fratasado /F/ | ídem | **Sí** | Extra /F/ tras la exposición, leído |
| M4 fibras /P/ | ídem | **Sí** | Extra /P/ de la designación, leído |
| M9 cemento SR | ídem | **Sí** | «SR» en el cemento del albarán, leído |
| M1 incremento por año | red M1 sv6 e IA3 | No | Necesita el año del contrato (prefijo `CTSU{AA}`); sin contrato `_sinteticas_m1_faltantes` devuelve [] |
| M3 árido ≤ 12 | solo IA3 | No | Solo «si el PDF tarifa ARIDO 6/12» |
| M4 «sin aditivo», aditivos de planta | solo IA3 | No | Solo si el contrato lo tarifa |
| M5 gestión de residuos en hormigón | solo IA3 | No | Es un cargo fijo del contrato |
| M7 carga incompleta | solo IA3 | No | «Si el contrato NO tarifa carga incompleta → NO emitas» |
| M6 tiempo de descarga | solo IA3 | No en F-133 (P5) | El disparo es leído (horas), pero no hay regla determinista: haría falta una nueva o IA3 sin contrato |
| M4 aditivos especiales, fibras por observaciones | solo IA3 | No en F-133 (P5) | Igual que M6 |
| Incremento por LER (F-036 R16) | red de residuos sv6 | No en F-133 (P3) | El LER va en `contexto_linea`, que no llega sin contrato (H1); la cantidad debe ser de contenedores (F-036 R19) y la directa no los cuenta |
| Contenedores 3/6/9 (F-036, F-111) | `residuos_container_calc` | No aplica | No genera líneas: cambia la cantidad de la base. La blanca conserva la cantidad leída (R8) |

**Convivencia:** la sintética cuelga de su blanca (`parent_merge_line_id`), hereda cantidad, unidad, partida final (o
almacén) y descuento, y va a importe 0 con precio nulo. La blanca sin importe sigue a `NULL` y bloquea con «sin
valorar» (R28); la sintética no bloquea (importe no nulo y cantidad la de la blanca; `esta_valorado` solo pide ningún
nulo y alguno ≠ 0; F-065 R20 solo mira cantidad e importe nulos). sv9 no la manda (`es_linea_a_registrar(0)` falso).
**Revalorar:** sin tocar se sustituye (con contrato, la red la vuelve a emitir con tarifa o en Forma C); editada, F-106
la reaplica sobre su pareja (misma blanca y `modifier_source`).

### Decisiones nuevas (design §12)

| | Opciones | Recomendado |
|---|---|---|
| D9 qué sintéticas | (a) solo las cuatro de la red de código de hormigón; (b) además LER (sv5 + contenedores); (c) además reglas nuevas para M6 y aditivos leídos | (a) |
| D10 en qué directas | (a) todas, traiga o no importes (como con contrato); (b) solo si la blanca padre no trae importe | (a) |
| D11 importe y precio | (a) importe 0, precio nulo, a revisión `sintetica_sin_contrato`; (b) importe 0 y precio 0; (c) nulos | (a). **Importe 0 ya decidido** por el humano |
| D12 sintética que ya cobra una línea leída | (a) como con contrato, solo dedupe contra sintéticas; (b) además no emitirla si otra blanca nombra la clave | (a) |

### Preguntas para el humano

- **P3.** Incremento por LER sin contrato: el recargo lo fija el contrato del gestor; F-036 R17 lo emite aunque no esté
  tarifado. ¿Existe sin contrato? Si sí, exige H1 (sv5) y contar contenedores en la directa: feature aparte.
- **P4.** **Hallazgo H1** (viene de F-075, no lo causa F-133): en el sobre `no_contract` sv5 manda `contexto_linea_json`
  crudo y sv6 lo descarta (`extra="ignore"`; comprobado: `AlbaranLineContextDto.model_validate` deja `contexto_linea`
  en `None`). Consecuencias: `rol_linea` nulo en toda fila directa, familia solo por la clasificación del documento
  (albarán `mixto` ⇒ sin sintéticas), designación leída solo de `descripcion`, LER perdido. ¿Feature aparte de sv5
  (recomendado) o dentro de F-133 (añade sv5 y cambia el orden de despliegue)?
- **P5.** M6 con horas leídas y aditivos especiales o fibras por observaciones solo los emite IA3. ¿Se quieren sin
  contrato? Sería regla determinista nueva o IA3 sin contrato. Recomendado: fuera de F-133.
- **F-118 no tiene spec ni código** (`pending`). «Igual que F-118» se toma de su decisión registrada en `features.json`
  (importe 0, no bloquea, no viaja a Sigrid). Sus preguntas abiertas (precio 0 o nulo, motivo de revisión) son las de
  D11: si F-118 decide otra cosa, D11 se alinea.

### Verificación

- `python -m harness.tamano --feature F-133`: «PUERTA TAMAÑO: F-133 dentro de los topes (requirements 149/150,
  design 243/250, impl 197/220)».
- `PYTHONPATH=<worktree>/services/albaranes-comun bash harness/init.sh`, salida real (exit 0): «3751 passed, 46 skipped
  in 3723.56s (1:02:03)», `[OK] pytest en verde (con medición de cobertura)`, los ocho servicios en verde, «PUERTA
  COBERTURA: 100.0% de 7 líneas cambiadas cubiertas», «PUERTA TAMAÑO: F-133 dentro de los topes (requirements 149/150,
  design 243/250, impl 203/220)», «ENTORNO LISTO. Puedes trabajar.». Avisos previos: F-133 y otras `blocked`, ruff
  (deuda previa), infra sin tests, marcas [ADAPTAR] de F-034/F-035.
- Mientras corría init.sh entró en la rama el commit `7e428f52` (informe del implementer, ajeno a esta enmienda);
  la enmienda va encima en `8905265a`, sin conflicto.

## Enmienda 2 (2026-12-15) (spec-author, a petición del humano y del líder)

Origen: el humano, tras revisar la enmienda 1: «pon el incremento por año. arido sino hay contrato, el estandar ees
20, sino linea. tiempo de descarga aditivos especiales o sin aditivos igual. incremento por leer igual. crealas todas,
y luego ya se borraran». Después, el añadido del líder con el caso `41880aae…` (alta `no_admitido`, partida leída
`02.14`, en la obra `02.14n`) y la confirmación del humano de que la sintética de tiempo de descarga se mantiene.
Sin código ni tests tocados; `features.json` solo gana `sv5-valoracion-api` en `servicios` (F-133 sigue `blocked`).

### Qué cambia

1. **Principio** (D9 = b, decidido por el humano): sin contrato se crea toda sintética cuyo disparo se lea de la
   blanca base y de su familia efectiva, a importe 0 y a revisión; el revisor borra lo que sobre. P3, P4 y P5 quedan
   **decididas dentro de F-133** (LER sí, H1 dentro, M6 y aditivos sí).
2. **Mecanismo (D13, recomendado a):** reglas deterministas nuevas en sv6 (`sinteticas_sin_contrato.py`), que componen
   la red de código extraída, las reglas nuevas y `REGLAS_SINTETICAS_RESIDUOS` con `contrato_lines=[]`. Solo corren en
   la directa: con contrato nada cambia (R30). (b) IA3 sin contrato se descarta: coste de IA por albarán, prompt
   pensado para casar con el PDF, no determinista (la mutación de T11 no lo cubre) y es la IA que dejaba escapar la M1.
   La memoria «la clasificación la decide la IA» solo rige la clasificación; IA4 no interviene (aquí no hay precios).
3. **H1 se arregla en sv5 (R35):** `_raw_albaran_line_to_dict` añade `contexto_linea` con `_parse_contexto_linea_json`,
   sin prefiltro (los tests de F-075 y F-043 con `prefilter=None` siguen valiendo). Da rol, familia por línea
   (también en `mixto`), `descripcion_extendida` y LER. Despliegue **sv5 ⇒ sv6 ⇒ sv3 ⇒ sv4**.
4. **Incremento por LER (S12, R36):** cantidad = contenedores de `calcular_contenedores_residuos` sin contrato
   (explícitos, 3/6/9 m³ por volumen o resta; F-036 R22, F-111); sin calcularse, cantidad nula y
   `residuos_sintetica_sin_cantidad` (F-036 R19); con F-143 no bloquea aprobar: avisa y no viaja (punto 8).
5. **Partida de la obra (D17, R10 y R38).** Comprobado en el código: la directa **ya** normaliza
   (`run_valuation_pipeline._normalizar_partidas` antes de la rama `no_contract`; `NormalizadorPartidas` solo usa la obra
   del merge y la lista de sigrid-api, con la equivalente única de F-117; nada del contrato). R10 lo fija ahora con el
   caso `02.14` ⇒ `02.14n`. El hueco está en **sv4**: `add_conciliacion_for_merge_line` en modo `nueva`
   (`review_repository.py`, `partida = ml["codigo_imputacion"]`) copia la leída tal cual, y `traducir_partida` (F-098)
   solo se aplica al editar y no busca equivalentes. R38: al crear en `nueva`, la partida se traduce a la lista de la
   obra o, fuera de lista con UNA equivalente, esa. **Hipótesis del caso** (no la pude leer en producción): sin contrato
   ni importes no había valoración (sv3 no publicaba), así que las filas salieron del botón o de «Nueva línea» de sv4.
   Lectura que lo confirma (P8), solo códigos y motivos:
   `SELECT v.status, v.prompt_key, v.review_reasons_json FROM albaran_valuations v WHERE v.document_id::text LIKE '41880aae%';`
   (status `manual` ⇒ sv4; `valoracion_directa_albaran` ⇒ la directa, y entonces habría que ver
   por qué no normalizó: lista de la obra no disponible o `PARTIDAS_OBRA_NORMALIZAR_ENABLED`).
6. **Requisitos:** cambian R10, R13, R32, R33; nuevos R35 (H1), R36 (LER), R37 (texto de S1), R38 (sv4 `nueva`).
   Para caber en 150 se compactaron cabecera, origen, diagnóstico y los textos de R4, R5, R13, R14 y R28 sin perder
   nada normativo (cinco pierden la marca `(capa: unit)`, que es el valor por defecto según `specs/SPECS.md`).
   **Design:** §1, §2 (D17), §2 bis (tabla S1–S15), §3–§5, §7, §8, §10–§12 (D13–D17, P6–P8); D1–D8 resumidas en la
   tabla y sus descartes enlazados a este informe (§2). **Tareas:** nuevas T20 (sv4 R38), T21 (sv5 R35) y T22 (reglas);
   T18, T10, T12, T13 y T14 cambian de texto; T0–T7 intactas. Orden: T8, T9, T20, T17, T21, T22, T18, T19, T10…
7. **Verificado contra F-036, F-075 y F-111:** F-036 R16/R17 (LER aunque no esté tarifado) y R19 (contenedores, sin
   heredar m³) se respetan; F-111 da el tamaño 3/6/9 sin contrato y la partida de residuos ya corre antes de la rama;
   F-075 R7 («sin sintéticas») queda sustituido por R32, como en la enmienda 1.

8. **Aprobar con filas incompletas pasa a F-143** (decisión del humano del 2026-12-15, tras intentar aprobar con una
   sintética sin importe: «eso no puede ser un error. simplemente debe avisar, y registrar sin llevar la linea a
   sigrid»). Una fila sin cantidad o sin importe no bloquea aprobar ni registrar: se avisa y sv9 no la envía. Lo
   implementa **F-143** (rama `feature/F-143-lineas-incompletas-no-bloquean`), que sale antes. En F-133: R28 reescrito
   («aprobar sigue la regla de F-143»), R29 (sv9 omite las sintéticas a 0 y las filas de R28), D3 (ahora la (b), en
   F-143), design §1, §2 bis (ciclo de vida), §7, §8 y D15, T8 (requiere F-143 en `dev`; caracterización sin código de
   aprobar: si falla, es de F-143 y se para) y T13. **Dependencia declarada** en los tres ficheros: F-133 se integra y
   se despliega después de F-143. No se duplica nada de su implementación. `features.json` no tiene aún F-143 y no
   tiene campo de dependencias: el líder decide si lo anota allí.

### Tabla de reglas (detalle en design §2 bis)

| Id | Regla | Disparo leído | ¿Se crea? | Mecanismo |
|---|---|---|---|---|
| S1 | M1 incremento por año | toda base de hormigón; texto con el año de `fecha_albaran` (D14) | Sí | regla nueva (sin contrato no hay año de partida) |
| S2 | M2 consistencia F/L/S | 2ª posición de la designación | Sí | red de código (ya en la enmienda 1) |
| S3 | M3 árido | `arido_mm` ≠ 20 (estándar sin contrato); sin árido leído, no | Sí | regla nueva |
| S4 | M4 fibras /P/ | extra /P/ | Sí | red de código |
| S5 | M4 fibras por observaciones | «FIBRA» en descripción o `descripcion_extendida` | Sí | regla nueva (dedupe con S4) |
| S6 | M4 «sin aditivo» | «SIN ADITIVO» en el texto | Sí (P7) | regla nueva |
| S7 | M4 aditivos especiales | lista cerrada: anticongelante, acelerante, retardante, hidrófugo; sin negación | Sí (P7) | regla nueva |
| S8 | M6 tiempo de descarga | `exceso_declarado_min` o inicio y fin en `notas_tiempo` (D15); se mantiene aunque el proveedor no lo facture | Sí | regla nueva |
| S9 | M7 carga incompleta (señal A) | `carga_incompleta` o «CARGA INCOMPLETA» (D16) | Sí | regla nueva, 6 m³ estándar |
| S10 | M8 fratasado /F/ | extra /F/ tras la exposición | Sí | red de código |
| S11 | M9 cemento SR | `cemento_es_sr` | Sí | red de código |
| S12 | Incremento por LER (F-036 R16) | `codigo_ler` (con H1 arreglado) | Sí | `REGLAS_SINTETICAS_RESIDUOS` + contenedores (R36) |
| S13 | M5 gestión de residuos en hormigón | ninguno: cargo fijo del contrato | No (P6) | — |
| S14 | M4 aditivos de planta | leído, pero es hormigón estándar salvo tarifa del contrato | No (P6) | — |
| S15 | M7 por cantidad < umbral o m³ no transportados | umbral y tarifa del contrato | No (D16, P6) | — |
| — | Contenedores 3/6/9 | — | No es sintética | cambia la cantidad de la base; la blanca conserva la leída |

### Decisiones nuevas (design §12)

| | Opciones | Recomendado |
|---|---|---|
| D9 | (a) solo red de código; (b) todas las de disparo leído | **(b), decidido por el humano** |
| D13 mecanismo | (a) reglas deterministas en sv6; (b) IA3 sin contrato | (a) |
| D14 texto de S1 | (a) año de `fecha_albaran`, sin fecha genérico; (b) siempre genérico | (a) |
| D15 minutos de S8 | (a) declarado o fin − inicio − 60; sin horas, no se emite; (b) además con horas ilegibles, cantidad nula | (a): sin minutos la fila no dice nada |
| D16 disparo de S9 | (a) solo señal explícita, 6 m³ estándar; (b) además leída < 6 m³; (c) ninguna | (a) |
| D17 partida de la obra | (a) directa ya normaliza (test del caso) + sv4 `nueva` traduce y usa la equivalente única; (b) solo la directa; (c) además el PATCH de edición | (a) |

Siguen abiertas D10, D11 (precio y motivo) y D12, con las recomendaciones de la enmienda 1.

### Preguntas que quedan

- **P6.** S13–S15 no tienen disparo legible fuera del contrato. Recomendado: no crearlas. ¿Alguna se quiere igual?
- **P7.** `docs/ARCHITECTURE.md` regla 11: «Aditivos de hormigón: jamás (Ruesma no los usa; ninguna sintética de
  aditivo)» (2026-08-12, del documento de dominio v2) choca con S6 y S7 y ya con M4 de IA3. ¿Se enmienda en T10 a
  «aditivos de planta, nunca; "sin aditivo" y aditivos especiales, sintética a revisar»? Recomendado: sí; si no, S6 y
  S7 salen de la tabla.
- **P8.** Confirmar el principio de D17 (partida de la obra en toda fila sin contrato, también las de sv4) y la
  hipótesis del caso `41880aae…` con la lectura del punto 5.
- **F-118** sigue sin spec: D11 se alinea con lo que decida.

### Verificación (enmienda 2)

- `python -m harness.tamano --feature F-133`: «PUERTA TAMAÑO: F-133 dentro de los topes (requirements 150/150, design
  250/250, impl 203/220)», medido después del cambio de F-143.
- `PYTHONPATH=<worktree>/services/albaranes-comun bash harness/init.sh`, salida real (exit 0): «3751 passed, 46 skipped
  in 2413.42s (0:40:13)», `[OK] pytest en verde (con medición de cobertura)`, los ocho servicios en verde, «PUERTA
  COBERTURA: 100.0% de 7 líneas cambiadas cubiertas», «PUERTA TAMAÑO: … requirements 150/150, design 250/250», «ENTORNO
  LISTO. Puedes trabajar.». Avisos previos: features `blocked`, ruff (deuda previa), infra sin tests, marcas [ADAPTAR]
  de F-034/F-035. init.sh arrancó antes de la reescritura de R28 (F-143); solo tocó Markdown de la spec y el tamaño se
  midió al final de la ejecución, ya con ella.
