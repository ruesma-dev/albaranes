# F-141 · «Traer líneas contrato» ofrece y crea las líneas del contrato de ESTE albarán — requisitos

Rigor `critico` (motivo en la cabecera de `design.md`). Servicio: **sv4-front**. Sin cambios en sv3, sv5, sv6, sv9 ni
comun (lo que se ha visto en ellos va a «Fuera de alcance» de `design.md` y a las preguntas). Decisiones: `design.md` §9.

## Origen

Fallo en producción (2026-12-15). En la ficha de sv4 la administrativa abre «Líneas a Sigrid → Traer líneas contrato»,
marca una línea, pone la cantidad y pulsa «Incorporar»: HTTP 400, «Ninguna de las líneas seleccionadas pertenece a un
contrato de este albarán». Caso: Grúas Sánchez nº 12781, obra 0726, contrato CTSB26/0844, documento
`4a917048-ab4a-432b-96e2-acb14e7b98e1`; log de sv4 `línea de contrato 42254 no pertenece al documento …; ignorada`.

Petición del humano: «debería traer líneas de contrato, me refiero a las líneas de la tabla del contrato», con dos
capturas de la ficha «Contrato de compra» de Sigrid y de su exportación a Excel (una línea por producto y partida; la
misma descripción repetida en varias partidas, con o sin cantidad; el Excel añade Partida y Nombre partida).

## Causa raíz (medida en producción el 2026-12-15, solo lectura; detalle en `design.md` §1)

1. Cada albarán guarda **su propia copia** del contrato: cabecera en `albaran_contratos_merge` (con su `document_id`)
   y líneas en `albaran_contrato_lines_merge` (sv3, «opción B»). CTSB26/0844 tiene 8 copias en 6 albaranes.
2. La ficha rellena el panel con `_fetch_contrato_lines_for_codigo_in_session`: las líneas de ese **código** en
   **cualquier** albarán. Después fusiona las iguales en (partida, descripción, precio, unidad) y se queda con la
   primera que devuelve la consulta. En el caso, la 42254, de la copia del documento `5facfeef-…`.
3. `add_valuation_lines_from_contrato` solo admite líneas de una cabecera de ESTE documento: ignora la 42254, crea 0
   filas y el endpoint responde 400. Falla siempre que el contrato esté en más de un albarán (75 códigos hoy).
4. Lo que hay en la tabla **sí es la tabla de detalle de Sigrid**: `ctrpro` completo, con partida y nombre de partida.
   Coincide en número de líneas y de líneas sin partida con el datamart en los 8 contratos comparados (CTSU24/0410:
   153 líneas en Sigrid, 152 claves distintas de las que fusiona la ficha). No falta nada que traer de Sigrid.
5. «Origen ✎» y el «+» de una blanca usan la misma lista y **no comprueban** de qué documento es la línea: hoy no
   dan error, pero casan la fila con la copia de otro albarán.

Glosario: **copia** = una cabecera de `albaran_contratos_merge` con sus líneas; **copia vigente** de un documento =
la de mayor `id` entre las suyas con el código del contrato seleccionado; **línea propia** = línea de una copia del
documento; **fila** = `albaran_line_valuations`.

## A. Qué líneas ofrece la ficha

R1. CUANDO se pinta la ficha de un documento con contrato seleccionado, el sistema debe ofrecer en «Traer líneas
contrato», en el selector de «Origen ✎» y en el «+» de una blanca SOLO líneas de la copia vigente de ese documento,
aunque el mismo contrato esté copiado en otros albaranes. (capa: integración)

R2. MIENTRAS el documento tenga varias copias del contrato seleccionado (reprocesados), el sistema debe ofrecer las
líneas de una sola, la vigente, sin repetir cada línea de Sigrid una vez por copia. (capa: integración)

R3. El sistema debe ofrecer todas las líneas de la copia vigente, una opción por línea, sin fusionar las que coinciden
en partida, descripción, precio y unidad. (capa: integración)

R4. El sistema debe ordenar las líneas según D3 (recomendado: el orden de Sigrid, `linea` = `ctrpro.pos`, desempate
por `sigrid_ide` y después `id`; nulos al final). (capa: integración)

R5. SI el documento no tiene ninguna copia propia del contrato seleccionado, ENTONCES el sistema no debe ofrecer
líneas de otros documentos, y el panel debe decir «Este albarán no tiene las líneas de su contrato. Pulsa «Guardar y
volver a buscar».». (capa: integración)

R6. MIENTRAS el contrato seleccionado no sea del albarán (F-115 R12), el sistema no debe ofrecer líneas (sin cambio).
(capa: integración)

## B. Cómo se ve cada línea (D4)

R7. DONDE D4 = (a), cada opción debe mostrar, en este orden y separados por « · »: la partida como la pinta la ficha
(F-098), la descripción, el precio con la unidad (`115.00 €/UD`), «Uds. N» y «Pdte. N» si hay cantidad contratada, y
el nombre de la partida. Lo que falta no se pinta, salvo partida y precio, que se pintan «—». (capa: unit)

R8. CUANDO el revisor escribe en el filtro del panel o del combo, el sistema debe buscar también en el nombre de la
partida. (capa: unit)

## C. Incorporar («Traer líneas contrato»)

R9. CUANDO se incorporan líneas ofrecidas por la ficha (R1) de un contrato copiado en varios albaranes, el sistema debe
crear una fila Contrato por línea y responder 200. Es la regresión del caso 12781. (capa: integración)

R10. CUANDO se pide una línea propia, el sistema debe casar la fila con ella, como hoy (F-065 R23). (capa: integración)

R11. DONDE D2 = (a), SI se pide una línea de otro documento con el código del contrato seleccionado y con
`sigrid_ide`, ENTONCES el sistema debe casar la fila con la línea del mismo `sigrid_ide` de la copia vigente de este
documento. (capa: integración)

R12. La fila creada por R11 debe llevar la partida, la descripción, la unidad y el precio de la línea propia
(los de la copia vigente), no los de la pedida. (capa: integración)

R13. SI alguna línea pedida no se resuelve a una línea propia (de otro contrato o de un contrato que no es del
albarán, sin `sigrid_ide`, sin equivalente en la copia vigente o inexistente), ENTONCES el sistema debe responder 400
con los ids rechazados y «Recarga la ficha y vuelve a elegirlas», y no crear NINGUNA fila ni entrada de «Deshacer»
(todo o nada). Sustituye a «las ajenas se ignoran» de F-065 R23. (capa: integración)

R14. Lo demás de F-065 R23 y F-078 no cambia: cantidad obligatoria y distinta de 0 (422), alta bloqueante, aprobado o
fila guardada (409), fila completa con `fila_a_guardar` y una entrada de «Deshacer». (capa: integración)

## D. «Origen ✎» y el «+» de una blanca (D5)

R15. DONDE D5 = (a), CUANDO «Origen ✎» reapunta una fila a una línea de contrato, el sistema debe resolverla como en
R10–R12; SI no se resuelve (R13), ENTONCES 400 sin cambios. (capa: integración)

R16. DONDE D5 = (a), CUANDO el «+» de una blanca la casa con una línea de contrato (by-merge), el sistema debe
resolverla igual; SI no se resuelve, ENTONCES 400 sin crear la fila. (capa: integración)

## E. Lo que no cambia

R17. El sistema no debe reescribir el `matched_contrato_line_id` de filas que ya existen, aunque apunten a la copia de
otro documento (307 de 673 filas casadas hoy, las casa sv5). (capa: integración)

R18. Para una fila creada por R11, la consulta de sv9 (`SQL_LINEAS`) debe dar el mismo `ctrpro_ide` que tenía la
línea pedida. (capa: integración)

R19. CUANDO se resuelve una línea a otra o se rechaza, el sistema debe dejar un log con el documento, la línea pedida y
la resuelta o el motivo, sin precios. (capa: unit)

## F. Verificación fuera de los tests

R20. Antes de desplegar, el caso de varios albaranes con el mismo contrato debe probarse en local (sv4 con Azurite y
la BBDD local) y, tras desplegar sv4, en producción con el documento del caso, en solo lectura salvo el «Incorporar»
que haga la administrativa. (capa: integración; MANUAL, `tasks.md` T9–T11)
