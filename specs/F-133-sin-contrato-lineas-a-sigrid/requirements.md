# F-133 · Albarán sin contrato: las líneas leídas pasan solas a «Líneas a Sigrid» — requisitos

Rigor `critico` (D8 = a). Servicios: **sv3** (disparo), **sv6** (directa y sintéticas), **sv4** (ficha), **sv5** (solo
H1); comun, sv2 y sv9 no cambian. Decisiones en `design.md`. **Enmiendas 2026-12-15**: (1) R28 y sintéticas de código
(R32–R34, D9–D12); (2) sintéticas de disparo leído, H1, LER y partida de la obra (D13–D17; R10, R13, R32, R33, R35–R38);
(3) aprobar con filas incompletas sigue a **F-143**, que se integra antes (R28, R29, D3).

Casos sin contrato: `70fe966a-…`, `25113baf-…` (foto sin importes) y `41880aae…` (alta `no_admitido`: partida leída
`02.14`, en la obra `02.14n`). Pide el humano: (1) las blancas pasan **siempre** a «Líneas a Sigrid», sin el revisor; (2)
«Copiar sin casar → Nueva» sale sin valoración ni filas; (3) «si no hay contrato no valorará, pero que se salte ese paso
y haga lo demás»; (4) las sintéticas «que toquen»; (5) «crealas todas, y luego ya se borraran» (tiempo de descarga, también).

Glosario: **blanca** = línea leída (`albaran_lines_merge`); **fila** = línea a Sigrid (`albaran_line_valuations`);
**sin contrato** = sin contrato seleccionado en el merge (D6). **Diagnóstico** (T0): sv3 no publica sin contrato ni
importes (F-075 R4), sv6 guarda cabecera vacía (F-075 R8) y sv4 esconde el botón y rechaza «Valorar ahora» (F-075 R10).

## A. sv3 · disparo de la valoración

R1. CUANDO sv3 termina de persistir o de reenriquecer un merge **sin contrato seleccionado** que tiene al menos una
blanca, debe publicar `q-valoracion` con `codigo_contrato` nulo, traiga o no importes el albarán, propagando `force`
tal cual. Sustituye a F-075 R3 y R4. (capa: unit)

R2. SI el merge no tiene contrato seleccionado ni ninguna blanca y `force` es falso, ENTONCES sv3 no debe publicar
(sv5 respondería 400). Con `force`, sigue publicando como hoy (F-115 R7). (capa: unit)

R3. SI el merge tiene contrato seleccionado sin líneas (M1 de F-075), ENTONCES sv3 no publica ni lee blancas, ni con `force`.

R4. SI la lectura de las blancas falla y `force` es falso, ENTONCES sv3 no publica, registra el error y sigue. (capa: unit)

R5. MIENTRAS el merge tenga contrato seleccionado con líneas, sv3 publica su código como hoy, sin leer las blancas.

## B. sv6 · valoración directa sin importes

R6. CUANDO el sobre de sv5 es `no_contract` y trae al menos una línea, sv6 debe persistir la valoración directa de
F-075, traiga o no importes: cabecera `no_contract` con `prompt_key` y motivo `valoracion_directa_albaran`, y una fila
`from_albaran` por línea, con su derivada `nueva_no_match` y `codigo_contrato=""`. Sustituye a F-075 R8. (capa: unit)

R7. (D2 = a) Una línea sin importe leído debe quedar con `importe_calculado` nulo, `importe_source='none'`,
`review_required` y el motivo `sin_importe_en_albaran`. Su precio es el unitario leído si lo trae y no es 0; si no,
nulo. Nunca un importe 0, ni `cantidad × precio`, ni un precio inventado. (capa: unit)

R8. La fila de R7 debe llevar la cantidad leída en `cantidad_albaran` y `cantidad_convertida`, factor 1, la unidad del
albarán en `unidad_albaran` y `unidad_contrato`, `match_method='no_match'` y el descuento leído. (capa: unit)

R9. CUANDO ninguna línea trae importe, la cabecera debe quedar con `total_valorado` 0, `total_lines` y
`lines_unmatched` igual al número de filas (las de R6 más las sintéticas de R32), `review_required` y los motivos
`valoracion_directa_albaran` y `at_least_one_line_requires_review`. No debe llevar `no_contract_selected`. (capa: unit)

R10. (D17) La partida de cada fila y sus sintéticas debe ser la normalizada contra las partidas de la obra del merge
(F-076, F-117; sigrid-api, sin contrato): fuera de lista con UNA equivalente, esa (`02.14` ⇒ `02.14n`, motivo
`partida_equivalente:02.14>02.14n`); con partida, `new_line_created`; sin ella, almacén. Normaliza antes, `anotar` después.

R11. Una línea de residuos sin partida debe recibir la del capítulo de gestión de residuos o ir a revisión, nunca a
almacén (F-111), también sin importes: `AsignadorPartidaResiduos` antes y su `anotar` después. (capa: unit)

R12. Las filas de R6 y R32 deben pasar por `completar_registros` (F-078) antes de persistirse. (capa: unit)

R13. La directa no debe llamar a IA3, IA4 ni a `ValuationBuilder.build`; sus sintéticas son deterministas (D13).

R14. SI el sobre `no_contract` no trae líneas, ENTONCES sv6 persiste la cabecera vacía de hoy (`no_contract_selected`).

R15. MIENTRAS exista una valoración del documento y `force` sea falso, sv6 no debe re-ejecutar ni escribir nada: un
mensaje repetido no pisa lo que el revisor hizo a mano. (capa: unit)

R16. (D4 = a) CUANDO se revalora con `force` y sin contrato, sv6 debe conservar las filas tocadas a mano como hoy
(F-106 R23–R27): la manual de una blanca sustituye a su automática y las demás blancas reciben la suya. (capa: unit)

R17. (D5 = a) Las filas automáticas de R6 y R32 no deben contar como puestas a mano (`es_fila_manual` falso). CUANDO
se revalora con `force` y con contrato, sv6 debe sustituirlas por la valoración contra el contrato. (capa: unit)

R32. (D9 = b, D10 = a) CUANDO sv6 construye la valoración directa, por cada blanca base (`rol_linea` nulo o `base`)
debe emitir, traiga o no importes, cada sintética «sí» de design §2 bis (S1–S11 en hormigón, S12 en residuos) cuyo
disparo se lea de esa blanca y de su familia efectiva, sin tarifa ni duplicar otra de la misma base; ninguna «no».

R33. (D11) Cada sintética de R32: `importe_calculado` 0 (no nulo, como F-118), `importe_source='calculated'`, precio
nulo, `no_match`, derivada `nueva_no_match` con `codigo_contrato=""` y a revisión con `sintetica_sin_contrato`; hereda
de su blanca partida final (o almacén), descuento, unidad y cantidad, salvo la tabla (S8 minutos, S9 m³ que faltan,
S12 contenedores de R36, en unidad `UD`: humano 2026-12-16, como con contrato). (capa: unit)

R34. CUANDO se revalora con `force`, una sintética de R32 sin tocar debe sustituirse como cualquier fila automática
(R17) y una editada debe reaplicarse sobre su pareja (misma blanca y `modifier_source`, F-106). (capa: unit)

R35. (H1; P4 decidida: dentro) CUANDO sv5 devuelve el sobre `no_contract`, cada línea debe llevar `contexto_linea`
deserializado de `contexto_linea_json` (nulo si falta o no es válido), sin IA; sv6 debe usarlo para el `rol_linea`
de la fila, la familia por línea, la designación de `descripcion_extendida` y el LER. (capa: unit)

R36. (F-036 R19, F-111) La S12 (incremento por LER) debe llevar de cantidad los contenedores de
`calcular_contenedores_residuos` sin contrato (explícitos, volumen en 3/6/9 m³ o resta); si no se pueden calcular,
cantidad nula y el motivo `residuos_sintetica_sin_cantidad`. La blanca conserva su cantidad leída (R8). (capa: unit)

R37. (D14) La S1 debe decir «INCREMENTO POR AÑO {AAAA} EN HORMIGÓN» con el año de `fecha_albaran`, una por base de
hormigón; sin fecha válida, «INCREMENTO POR AÑO EN HORMIGÓN». (capa: unit)

## C. sv4 · ficha

R18. MIENTRAS la ficha sea editable, debe pintar el botón `#bulk-copy-btn` «Copiar sin casar → Nueva», haya o no
valoración y haya o no filas. En la ficha de solo lectura no se pinta. (capa: unit)

R19. «Borrar todas» y «Almacén a todas las líneas» deben seguir pintándose solo con valoración. (capa: unit)

R20. CUANDO se pulsa «Copiar sin casar → Nueva» en una ficha sin valoración, el JS debe pedir confirmación con el
número de blancas sin fila y enviar, por cada una, `POST …/lines/by-merge/{id}/conciliacion` con `{"mode":"nueva"}`;
después recarga. Sin blancas pendientes, el aviso de hoy. (capa: unit)

R21. CUANDO `add_conciliacion_for_merge_line` recibe `mode='nueva'` sin valoración, debe crear la cabecera `manual` y
la fila con derivada `manual_override` (lo de hoy, que R18 hace alcanzable). (capa: unit)

R38. (D17) CUANDO sv4 crea una fila en modo `nueva` (R20, R21), su partida debe ser la leída traducida a la lista de
la obra (`traducir_partida`, F-098) o, fuera de lista con UNA equivalente, esa; sin lista, la leída. (capa: unit)

R22. CUANDO se pide `POST /api/documents/{id}/valuate` sin contrato seleccionado y con blancas, sv4 debe publicar la
revaloración sin contrato, traiga o no importes, sin el 409 de F-075 R10, al que sustituye. (capa: unit)

R23. SI el documento no tiene blancas, está aprobado o tiene un alta bloqueante, ENTONCES `valuate` debe responder
como hoy (`ok: false` sin publicar, y 409 en los otros dos). (capa: unit)

R24. «Valorar ahora» debe estar activo con o sin contrato y con o sin importes: `app.js` deja de consultar
`data-trae-importes` para activarlo o para avisar, y el botón deja de llevar ese atributo. (capa: unit)

R25. CUANDO el revisor elige «Sin contrato» en el combo, el aviso debe ser siempre: «Contrato eliminado. Sin contrato
no se valora: pulsa «Valorar ahora» para pasar las líneas del albarán a «Líneas a Sigrid».» (capa: unit)

R26. El texto bajo «Valorar ahora» debe decir siempre: «Genera la valoración contra el contrato seleccionado arriba;
sin contrato, pasa las líneas del albarán a «Líneas a Sigrid» sin valorarlas.» (capa: unit)

R27. MIENTRAS ninguna fila tenga importe distinto de 0 (las sintéticas de R33 no cuentan), la ficha no pinta
«Valorado» y la bandeja (columna «Importe», su orden y su filtro), «Importe pendiente», Obras y Proveedores lo
tratan como sin valorado («—», no «0,00 €»). Con alguna fila con importe distinto de 0, como hoy. (capa: unit)

## D. Aprobar, alta y lo que no cambia (D3: la regla es de F-143; F-133 no la implementa, la fija con tests)

R28. (Enmendado dos veces el 2026-12-15; humano: «eso no puede ser un error. simplemente debe avisar, y registrar sin
llevar la linea a sigrid») CUANDO se aprueba un documento de la directa con filas sin importe o sin cantidad (R7, R33,
R36), sv4 y sv9 deben seguir la regla de F-143: se avisa, no se bloquea y esas filas no viajan a Sigrid. (capa: unit)

R29. CUANDO se aprueba un documento de la directa, sv9 lo da de alta sin vincular y sin las sintéticas a 0 de R33
(`es_linea_a_registrar` excluye el 0) ni las filas de R28, sin código nuevo en F-133 (F-075 R9, F-143). (capa: unit)

R30. Con contrato seleccionado con líneas, sv6 debe producir las mismas filas, total y motivos que antes de F-133,
incluidas las sintéticas de la red de código (R32 la reutiliza sin cambiarla). (capa: unit)

R31. Sin contrato y con importes en todas las líneas, sv6 debe producir la cabecera y las filas de F-075 más las
sintéticas de R32, que no cambian el total (un test de F-075 que fije «sin sintéticas» se reescribe). (capa: unit)

## Fuera de alcance

- Contrato elegido sin líneas (M1 de F-075); IVA por línea (F-128); el rótulo del banner `no_contract`; el proceso
  masivo de D7; cambios en sv5 salvo H1 (R35), en sv9 o en sigrid-api; las reglas de IA3 con contrato (R30).
- Línea con importe y sin cantidad (F-082), sintéticas sin tarifa **con contrato** (F-118), precio del PDF (F-125).
- Sin contrato: las reglas sin disparo leído (S13–S15: M5, aditivos de planta, M7 por umbral o m³ no transportados; P6).
