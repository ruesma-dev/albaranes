# F-133 · Albarán sin contrato: las líneas leídas pasan solas a «Líneas a Sigrid» — requisitos

Rigor `critico` (D8 = a). Servicios: **sv3-persistencia** (disparo), **sv6-valoracion-persist** (valoración directa) y
**sv4-front** (ficha). Sin cambios en comun, sv2, sv5 ni sv9. Diseño y decisiones: `design.md`. **Enmienda 2026-12-15**
(humano, tras el bloqueo de T8): aviso de R28 y sintéticas (D9–D12); cambian R9, R12, R13, R17, R27–R31; nuevos R32–R34.

## Origen y regla del humano

Casos sin contrato: `70fe966a-…` (2026-12-09) y `25113baf-…` (2026-12-14, foto sin importes). Pide el humano: (1)
las líneas leídas pasan **siempre** a «Líneas a Sigrid», sin acción del revisor; (2) «Copiar sin casar → Nueva» sale
aunque no haya valoración ni filas; (3) «si no hay contrato no valorará, pero que se salte ese paso y haga lo demás»;
(4) (2026-12-15) «que también genere las líneas sintéticas que toquen (por ejemplo en el caso de hormigones)».

Glosario: **blanca** = línea leída (`albaran_lines_merge`); **fila** = línea a Sigrid (`albaran_line_valuations`);
**sin contrato** = sin contrato seleccionado en el merge (D6).

**Diagnóstico** (T0 lo confirmó): sv3 no publica `q-valoracion` sin contrato ni importes (F-075 R4), sv6 guarda una
cabecera vacía (F-075 R8) y sv4 esconde el botón y rechaza «Valorar ahora» (F-075 R10). «Lo demás» (F-076, F-117, F-137,
F-111, F-051, F-078, F-106) ya vive en la valoración directa de F-075 o antes: F-133 la abre a los albaranes sin importes.

## A. sv3 · disparo de la valoración

R1. CUANDO sv3 termina de persistir o de reenriquecer un merge **sin contrato seleccionado** que tiene al menos una
blanca, debe publicar `q-valoracion` con `codigo_contrato` nulo, traiga o no importes el albarán, propagando `force`
tal cual. Sustituye a F-075 R3 y R4. (capa: unit)

R2. SI el merge no tiene contrato seleccionado ni ninguna blanca y `force` es falso, ENTONCES sv3 no debe publicar
(sv5 respondería 400). Con `force`, sigue publicando como hoy (F-115 R7). (capa: unit)

R3. SI el merge tiene contrato seleccionado sin líneas de contrato, ENTONCES sv3 no debe publicar ni leer las blancas,
con o sin `force` (M1 de F-075, sin cambio). (capa: unit)

R4. SI la lectura de las blancas falla y `force` es falso, ENTONCES sv3 no debe publicar, debe registrar el error y no
debe romper la persistencia. (capa: unit)

R5. MIENTRAS el merge tenga contrato seleccionado con líneas, sv3 debe publicar su código como hoy, sin leer las
blancas. (capa: unit)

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

R10. La partida de cada fila debe ser la del sobre ya normalizado (F-076, F-117): con partida, `new_line_created`;
sin partida, almacén (`almacen_sin_partida`, partida final vacía). El pipeline debe normalizar antes de la valoración
directa y anotar después (`NormalizadorPartidas.anotar`), también sin importes. (capa: unit)

R11. Una línea de residuos sin partida debe recibir la del capítulo de gestión de residuos o ir a revisión, nunca a
almacén (F-111), también sin importes: `AsignadorPartidaResiduos` antes y su `anotar` después. (capa: unit)

R12. Las filas de R6 y R32 deben pasar por `completar_registros` (F-078) antes de persistirse. (capa: unit)

R13. La valoración directa no debe llamar a IA4 ni a `ValuationBuilder.build`: solo emite las de R32. (capa: unit)

R14. SI el sobre `no_contract` no trae ninguna línea, ENTONCES sv6 debe persistir la cabecera vacía de hoy
(`no_contract_selected`, sin filas). (capa: unit)

R15. MIENTRAS exista una valoración del documento y `force` sea falso, sv6 no debe re-ejecutar ni escribir nada: un
mensaje repetido no pisa lo que el revisor hizo a mano. (capa: unit)

R16. (D4 = a) CUANDO se revalora con `force` y sin contrato, sv6 debe conservar las filas tocadas a mano como hoy
(F-106 R23–R27): la manual de una blanca sustituye a su automática y las demás blancas reciben la suya. (capa: unit)

R17. (D5 = a) Las filas automáticas de R6 y R32 no deben contar como puestas a mano (`es_fila_manual` falso). CUANDO
se revalora con `force` y con contrato, sv6 debe sustituirlas por la valoración contra el contrato. (capa: unit)

R32. (Enmienda 2026-12-15; D9 = a, D10 = a; reglas en design §2 bis) CUANDO sv6 construye la valoración directa, por
cada blanca de familia efectiva `hormigon` debe emitir, traiga o no importes, las sintéticas de la red de código que
dispare su descripción leída (consistencia F/L/S, fratasado /F/, fibras /P/, cemento SR), con la regla de siempre y
sin tarifa. Ninguna otra: ni la M1 (año), ni las que solo emite IA3, ni el incremento por LER (P3). (capa: unit)

R33. (D11) Cada sintética de R32 debe quedar con `importe_calculado` 0 (no nulo, como F-118), `importe_source=
'calculated'`, precio nulo, `no_match`, derivada `nueva_no_match` con `codigo_contrato=""` y a revisión con el motivo
`sintetica_sin_contrato`; hereda de su blanca cantidad, unidad, partida final (o almacén) y descuento. (capa: unit)

R34. CUANDO se revalora con `force`, una sintética de R32 sin tocar debe sustituirse como cualquier fila automática
(R17) y una editada debe reaplicarse sobre su pareja (misma blanca y `modifier_source`, F-106). (capa: unit)

## C. sv4 · ficha

R18. MIENTRAS la ficha sea editable, debe pintar el botón `#bulk-copy-btn` «Copiar sin casar → Nueva», haya o no
valoración y haya o no filas. En la ficha de solo lectura no se pinta. (capa: unit)

R19. «Borrar todas» y «Almacén a todas las líneas» deben seguir pintándose solo con valoración. (capa: unit)

R20. CUANDO se pulsa «Copiar sin casar → Nueva» en una ficha sin valoración, el JS debe pedir confirmación con el
número de blancas sin fila y enviar, por cada una, `POST …/lines/by-merge/{id}/conciliacion` con `{"mode":"nueva"}`;
después recarga. Sin blancas pendientes, el aviso de hoy. (capa: unit)

R21. CUANDO `add_conciliacion_for_merge_line` recibe `mode='nueva'` sin valoración, debe crear la cabecera `manual` y
la fila con derivada `manual_override` (lo de hoy, que R18 hace alcanzable). (capa: unit)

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

## D. Aprobar y alta (D3 = a: sin código nuevo, se fija con tests)

R28. (Enmendado 2026-12-15, humano: opción a del bloqueo de T8) MIENTRAS alguna fila de R7 siga sin importe, el
documento no está valorado (`esta_valorado`) y aprobar debe rechazarse con el aviso de hoy «No se puede aprobar un
albarán sin valorar» (F-053 R37), en la ficha y en el listado, sin cambiar nada en la BBDD. (capa: unit)

R29. CUANDO el revisor completa el precio o el importe de todas las filas de R7 (PATCH de F-106), el documento está
valorado y se aprueba aunque tenga sintéticas de R33 a 0, que no lo impiden; sv9 lo da de alta sin vincular y sin
ellas (`es_linea_a_registrar` excluye el 0), sin cambio de código (F-075 R9). (capa: unit)

## E. Lo que no cambia

R30. Con contrato seleccionado con líneas, sv6 debe producir las mismas filas, total y motivos que antes de F-133,
incluidas las sintéticas de la red de código (R32 la reutiliza sin cambiarla). (capa: unit)

R31. Sin contrato y con importes en todas las líneas, sv6 debe producir la misma cabecera y las mismas filas que
F-075 más las sintéticas de R32, que no cambian el total (sus tests R5–R7, R9 y R12 siguen verdes; si alguno fija
«sin sintéticas» con un hormigón que las dispara, se reescribe citando R32). (capa: unit)

## Fuera de alcance

- Contrato elegido sin líneas (M1 de F-075); IVA por línea (F-128); el rótulo del banner `no_contract`; el proceso
  masivo de D7; cualquier cambio en sv5, sv9 o sigrid-api.
- Línea con importe y sin cantidad (F-082), sintéticas sin tarifa **con contrato** (F-118), precio del PDF (F-125).
- Sin contrato: la M1, las sintéticas que solo emite IA3 (M3, M5–M7, «sin aditivo», aditivos especiales, fibras por
  observaciones), el incremento por LER y los contenedores de residuos (design §2 bis, P3–P5).
