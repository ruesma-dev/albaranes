# F-133 · Albarán sin contrato: las líneas leídas pasan solas a «Líneas a Sigrid» — requisitos

Rigor: `estandar` en `features.json`; **se propone `critico`** (D8, motivo en la cabecera de `design.md`). Servicios:
**sv3-persistencia** (disparo), **sv6-valoracion-persist** (valoración directa) y **sv4-front** (ficha). `features.json`
solo nombra sv4 y sv6: falta sv3. Sin cambios en comun, sv2, sv5 ni sv9. Diseño y decisiones: `design.md`.

## Origen y regla del humano

Dos albaranes de producción sin contrato (2026-12-09, `70fe966a-…`; 2026-12-14, `25113baf-…`, foto sin importes): la
IA leyó bien las líneas, pero «Líneas a Sigrid» sale vacía y no aparece «Copiar sin casar → Nueva». Pide el humano:
1. sin contrato, las líneas leídas pasan **siempre** a «Líneas a Sigrid», sin acción del revisor;
2. «Copiar sin casar → Nueva» aparece aunque no haya valoración ni ninguna fila;
3. matiz (2026-12-14): «si no hay contrato no valorará, pero que se salte ese paso y haga lo demás».

Glosario: **blanca** = línea leída (`albaran_lines_merge`, solo lectura en la ficha); **fila** = línea a Sigrid
(`albaran_line_valuations`, salmón o granate); **sin contrato** = sin contrato seleccionado en el merge (D6).

**Diagnóstico (leído en el código; la BBDD de producción queda para T0):** tres piezas lo impiden hoy.
- sv3 no publica `q-valoracion` si no hay contrato **y** el albarán no trae importes (F-075 R4): el documento no
  tiene ninguna valoración. Es el caso 2 (`data-trae-importes="0"`, sin fila en `albaran_valuations`).
- sv6, con el sobre `no_contract` sin importes, guarda una cabecera vacía y ninguna fila (F-075 R8).
- sv4 pinta el botón dentro de `{% if valuation %}` y rechaza «Valorar ahora» sin contrato y sin importes (F-075 R10).

«Lo demás» que no depende del contrato ya vive en la valoración directa de F-075 y antes de ella: partida normalizada
(F-076, F-117 y, cuando llegue, F-137), partida de residuos (F-111), almacén (F-051), fila completa (F-078) y lo
editado a mano (F-106). F-133 abre esa rama a los albaranes sin importes; no la reescribe.

## A. sv3 · disparo de la valoración

R1. CUANDO sv3 termina de persistir o de reenriquecer un merge **sin contrato seleccionado** que tiene al menos una
blanca, debe publicar `q-valoracion` con `codigo_contrato` nulo, traiga o no importes el albarán, propagando `force`
tal cual. Sustituye a F-075 R3 y R4. (capa: unit)

R2. SI el merge no tiene contrato seleccionado ni ninguna blanca y `force` es falso, ENTONCES sv3 no debe publicar
(sv5 respondería 400 y sv6 dejaría una valoración `failed`). Con `force`, sigue publicando como hoy (F-115 R7).
(capa: unit)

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
`lines_unmatched` igual al número de líneas, `review_required` y los motivos `valoracion_directa_albaran` y
`at_least_one_line_requires_review`. No debe llevar `no_contract_selected`. (capa: unit)

R10. La partida de cada fila debe ser la del sobre ya normalizado (F-076, F-117): con partida, `new_line_created`;
sin partida, almacén (`almacen_sin_partida`, partida final vacía). El pipeline debe normalizar antes de la valoración
directa y anotar después (`NormalizadorPartidas.anotar`), también sin importes. (capa: unit)

R11. Una línea de residuos sin partida debe recibir la del capítulo de gestión de residuos o ir a revisión, nunca a
almacén (F-111), también sin importes: `AsignadorPartidaResiduos` antes y su `anotar` después. (capa: unit)

R12. Las filas de R6 deben pasar por `completar_registros` (F-078) antes de persistirse. (capa: unit)

R13. La valoración directa sin importes no debe llamar a IA4 ni al `ValuationBuilder`, ni emitir sintéticas.
(capa: unit)

R14. SI el sobre `no_contract` no trae ninguna línea, ENTONCES sv6 debe persistir la cabecera vacía de hoy
(`no_contract_selected`, sin filas). (capa: unit)

R15. MIENTRAS exista una valoración del documento y `force` sea falso, sv6 no debe re-ejecutar ni escribir nada: un
mensaje repetido no pisa lo que el revisor hizo a mano. (capa: unit)

R16. (D4 = a) CUANDO se revalora con `force` y sin contrato un documento con filas tocadas a mano (con
`edicion_manual_json` o `es_fila_manual`), sv6 debe conservarlas como hoy (F-106 R23–R27): la fila manual de una
blanca sustituye a la automática de esa blanca y las demás blancas reciben su fila automática. (capa: unit)

R17. (D5 = a) Una fila automática de R6 no debe contar como puesta a mano (`es_fila_manual` falso, sin edición).
CUANDO se revalora con `force` y con contrato, sv6 debe sustituirla por la valoración contra el contrato y conservar
solo las tocadas a mano. (capa: unit)

## C. sv4 · ficha

R18. MIENTRAS la ficha sea editable, debe pintar el botón `#bulk-copy-btn` «Copiar sin casar → Nueva», haya o no
valoración y haya o no filas. En la ficha de solo lectura no se pinta. (capa: unit)

R19. «Borrar todas» y «Almacén a todas las líneas» deben seguir pintándose solo con valoración. (capa: unit)

R20. CUANDO se pulsa «Copiar sin casar → Nueva» en una ficha sin valoración, el JS debe pedir confirmación con el
número de blancas sin fila y enviar, por cada una, `POST …/lines/by-merge/{id}/conciliacion` con `{"mode":"nueva"}`;
después recarga. Sin blancas pendientes, el aviso de hoy. (capa: unit)

R21. CUANDO `add_conciliacion_for_merge_line` recibe `mode='nueva'` para un documento sin valoración, debe crear la
cabecera `manual` y la fila con su derivada `manual_override` (comportamiento de hoy, que R18 hace alcanzable).
(capa: unit)

R22. CUANDO se pide `POST /api/documents/{id}/valuate` de un documento sin contrato seleccionado y con blancas, sv4
debe publicar la revaloración sin contrato, traiga o no importes. Ya no responde 409 «Elige un contrato antes de
valorar». Sustituye a F-075 R10. (capa: unit)

R23. SI el documento no tiene blancas, está aprobado o tiene un alta bloqueante, ENTONCES `valuate` debe responder
como hoy (`ok: false` sin publicar, y 409 en los otros dos). (capa: unit)

R24. «Valorar ahora» debe estar activo con o sin contrato y con o sin importes: `app.js` deja de consultar
`data-trae-importes` para activarlo o para avisar, y el botón deja de llevar ese atributo. (capa: unit)

R25. CUANDO el revisor elige «Sin contrato» en el combo, el aviso debe ser siempre: «Contrato eliminado. Sin contrato
no se valora: pulsa «Valorar ahora» para pasar las líneas del albarán a «Líneas a Sigrid».» (capa: unit)

R26. El texto bajo «Valorar ahora» debe decir siempre: «Genera la valoración contra el contrato seleccionado arriba;
sin contrato, pasa las líneas del albarán a «Líneas a Sigrid» sin valorarlas.» (capa: unit)

R27. MIENTRAS ninguna fila de la valoración tenga importe, la cifra «Valorado» de la ficha no se pinta y la columna
«Importe» de la bandeja, su orden, su filtro y las sumas de «Importe pendiente», Obras y Proveedores tratan el
documento como sin valorado («—», no «0,00 €»). Con al menos una fila con importe, como hoy. (capa: unit)

## D. Aprobar y alta (D3 = a: sin código nuevo, se fija con tests)

R28. MIENTRAS alguna fila de R7 siga sin cantidad o sin importe, el documento no está «valorado» y aprobar se rechaza
con «Líneas sin cantidad o importe: …» (F-065, F-053 R37), en la ficha y en el listado. (capa: unit)

R29. CUANDO el revisor completa el precio o el importe de todas las filas (PATCH de F-106), el documento está
valorado y se aprueba; sv9 lo da de alta sin vincular, sin cambio de código (F-075 R9). (capa: unit)

## E. Lo que no cambia

R30. Con contrato seleccionado con líneas, sv6 debe producir las mismas filas, total y motivos que antes de F-133.
(capa: unit)

R31. Sin contrato y con importes en todas las líneas, sv6 debe producir la misma cabecera y las mismas filas que
F-075 (sus tests R5–R7, R9 y R12 siguen verdes sin tocarlos). (capa: unit)

## Fuera de alcance

- Contrato seleccionado sin líneas de contrato (M1 de F-075): sigue sin valorarse. Si T0 muestra que el caso 1 es
  este, se para y se vuelve al humano.
- IVA por línea: en `dev` no hay nada de F-128 (`blocked`, en su rama). Las filas de F-133 son filas corrientes y
  F-128 las cubrirá con su regla por línea; aquí no se toca.
- Línea con importe y sin cantidad (F-082), sintéticas sin tarifa (F-118), precio del PDF del contrato (F-125).
- El rótulo «Albarán valorado · Contrato aplicado: —» del banner de una valoración `no_contract` (ya pasa con F-075).
- Proceso masivo sobre los albaranes que ya están en la bandeja (D7) y cualquier cambio en sv9 o en sigrid-api.
