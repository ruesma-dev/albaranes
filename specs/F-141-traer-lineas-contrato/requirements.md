# F-141 · Un contrato único por contrato de Sigrid, y «Traer líneas contrato» con sus líneas — requisitos

Rigor `critico` (motivo en `design.md`). Servicios: **sv3** (dueño del esquema), **sv4**, **sv5** y **comun**; sv6
y sv9 sin cambios de código (R27, R33, R34). Decisiones: `design.md` §13. Tres fases dentro de esta spec (`design.md` §7).

Origen. Fallo en producción del 2026-12-15: «Incorporar» en «Traer líneas contrato» da HTTP 400 (Grúas Sánchez nº
12781, obra 0726, CTSB26/0844, documento `4a917048-…`). Al leer la primera spec, el humano: «las lineas del contrato son
independientes del albaran»; elige «un contrato único por código, como en Sigrid», «dentro de la misma spec».

## Causa raíz (medida en producción el 2026-12-15, solo lectura; cifras en `design.md` §1)

1. sv3 guarda una **copia** del contrato por albarán: 1.005 cabeceras y 31.046 líneas para 109 contratos y 2.897 líneas.

Glosario: **contrato** = fila de `albaran_contratos_merge` (cabecera única); **línea** = fila de
`albaran_contrato_lines_merge` (una por `ctrpro`); **vínculo** = fila de `albaran_documento_contratos` (documento ↔
contrato); **copia** = cabecera anterior a la migración, con su `document_id`; **contratos del documento** = los
vinculados y, hasta la fase 3, las copias con su `document_id`; **fila** = fila de `albaran_line_valuations`.

## A. Modelo y refresco (sv3) y lectura (comun)

R1. El sistema debe guardar cada contrato de Sigrid una sola vez, con identidad `sigrid_ide` (`ctr.ide`) o, si falta,
(`codigo_contrato`, `cif_proveedor`, `codigo_obra`). Tras la migración lo garantizan dos índices únicos. (capa: integración)

R2. El sistema debe guardar cada línea de contrato una sola vez, con identidad `sigrid_ide` (`ctrpro.ide`), colgando
del contrato al que pertenece. (capa: integración)

R3. CUANDO sv3 enriquece un documento (desde Sigrid o desde la caché), el sistema debe vincularlo a cada contrato de su
proveedor y obra: actualiza el que existe o crea el que falta, nunca otro con la misma identidad. (capa: integración)

R4. CUANDO se reprocesa un documento cuyo PDF de contrato se reutiliza, el sistema debe conservar el `sigrid_ide` de la
cabecera y no crear otro contrato. Es el fallo de sv3 de la spec anterior (D6). (capa: integración)

R5. CUANDO sv3 trae de Sigrid un contrato completo, el sistema debe actualizar en su sitio, sin cambiar su `id`, cada
línea que ya existía (precio, unidad, partida, Uds., Pdte. y descripción) y crear las nuevas. (capa: integración)

R6. DONDE D9 = (a), CUANDO una línea guardada no viene en la respuesta completa de Sigrid de su contrato, el sistema
debe marcarla `baja_en_sigrid_utc` sin borrarla (y quitar la marca si vuelve). Truncada o con error: no marca nada.
(capa: integración)

R7. CUANDO sv3 sirve un contrato desde la caché y el contrato ya existe, el sistema debe solo vincularlo, sin pisarlo
con los datos de la caché. (capa: integración)

R8. CUANDO se borra o se reingresa un documento, el sistema debe borrar sus vínculos, pero no los contratos ni sus
líneas. Hasta la fase 3, una copia solo se borra si ningún otro documento está vinculado a ella. (capa: integración)

R9. MIENTRAS dos réplicas de sv3 enriquecen a la vez documentos con el mismo contrato, el sistema debe dejar un único
contrato. Lo garantizan un cerrojo por contrato y, tras la migración, los índices únicos. (capa: unit)

R10. El sistema debe resolver «los contratos del documento» y «el contrato del documento con el código X» en un solo
sitio de `ruesma_comun`, que usan sv3, sv4 y sv5. Si hay varios con el mismo código, gana el de mayor `id`. (capa: unit)

R11. MIENTRAS no se haya entregado la fase 3, la resolución de R10 debe leer los vínculos y también las copias con
`document_id`, para funcionar antes, durante y después de la migración. (capa: integración)

## B. La ficha (sv4): «Traer líneas contrato», «Origen ✎» y «+»

R12. CUANDO se pinta la ficha de un documento con contrato seleccionado, el sistema debe ofrecer las líneas del
contrato del documento con ese código (R10) en «Traer líneas contrato», en el selector de «Origen ✎» y en el «+» de
una blanca. Las ofrece todas, una opción por línea y sin fusionar, salvo las marcadas de baja (D9). (capa: integración)

R13. El sistema debe ordenar las líneas según D3. Recomendado: el orden de Sigrid (`linea` = `ctrpro.pos`), con
desempate por `sigrid_ide` y después por `id`, y los nulos al final. (capa: integración)

R14. DONDE D4 = (a), cada opción debe mostrar, separados por « · »: la partida como la pinta la ficha (F-098), la
descripción, el precio con la unidad (`115.00 €/UD`), «Uds. N» y «Pdte. N» si hay cantidad contratada, y el nombre de
la partida. Lo que falta no se pinta, salvo la partida y el precio, que se pintan «—». (capa: unit)

R15. CUANDO el revisor escribe en el filtro del panel o del combo, el sistema debe buscar también en el nombre de la
partida. (capa: unit)

R16. SI el documento no tiene contrato con el código seleccionado, ENTONCES el panel no debe ofrecer líneas y debe
decir «Este albarán no tiene las líneas de su contrato. Pulsa «Guardar y volver a buscar».». (capa: integración)

R17. MIENTRAS el contrato seleccionado no sea del albarán (F-115 R12), el sistema no debe ofrecer líneas. (capa: integración)

R18. CUANDO se incorporan líneas ofrecidas por R12, el sistema debe crear una fila Contrato por línea, casada con ella,
y responder 200, aunque otros albaranes usen el mismo contrato. Es la regresión del caso 12781. (capa: integración)

R19. SI alguna línea pedida no es del contrato del documento con el código seleccionado (de otro contrato, ajena, de
baja, inexistente o borrada por la migración), ENTONCES el sistema debe responder 400 con los ids y «Recarga la ficha
y vuelve a elegirlas», sin crear fila ni «Deshacer» (todo o nada; sustituye a «las ajenas se ignoran» de F-065 R23).
(capa: integración)

R20. DONDE D5 = (a), «Origen ✎» y el «+» de una blanca (modo `contract_line`) deben validar la línea igual que R19. Si
no vale, 400 sin cambios. Lo demás de F-065 R23 y F-078 no cambia (422, 409, `fila_a_guardar` y «Deshacer»). (capa: integración)

## C. La valoración (sv5)

R21. DONDE D12 = (a), CUANDO sv5 carga el contexto de un documento, el sistema debe tomar el contrato del documento con
ese código (R10). Si el documento no tiene ninguno con ese código (caso del override), toma el de mayor `id` de ese
código con el CIF y la obra del documento. (capa: integración)

R22. sv5 no debe pasar a la IA las líneas marcadas de baja (D9). (capa: integración)

## D. Migración de las copias (script MANUAL del humano; `design.md` §6)

R23. El script debe tener los modos `--dry-run` (por defecto; acaba en `ROLLBACK`), `--aplicar` y `--recuentos`, y
imprimir los recuentos de antes y de después (simulados en el `--dry-run`): contratos, líneas, vínculos, filas
casadas, copias por borrar y filas remapeadas. Nunca precios ni importes. (capa: integración)

R24. El script debe hacerlo todo en una sola transacción, con las tablas bloqueadas para escritura. Si algún recuento
de control no cuadra (R29), aborta con `ROLLBACK` y dice cuál. (capa: integración)

R25. El script debe vincular cada documento con copias (con o sin `sigrid_ide`) al contrato canónico de su identidad
(R1): el de `sigrid_ide`, el `fetched_at_utc` más reciente y el mayor `id`, por ese orden; sin `sigrid_ide` en
ninguna copia, el más reciente de la identidad (código, CIF, obra). Y (H4: enlazar huérfanos, humano 2026-12-16) cada
documento con `selected_contrato_codigo` sin contrato de ese código (ni copia ni vínculo), al canónico de su código +
CIF + obra; sin canónico o con varios, no lo vincula: lo cuenta y lo lista, sin importes. (capa: unit)

R26. Para cada `sigrid_ide` de línea, el script debe conservar la versión de `fetched_at_utc` más reciente (en empate,
la de mayor `id`), colgarla del contrato canónico y borrar las demás versiones. (capa: unit)

R27. El script debe remapear el `matched_contrato_line_id` de cada fila a la línea conservada con el mismo
`sigrid_ide`, sin tocar ninguna otra columna de la fila. (capa: integración)

R28. El script debe dejar a NULL el `document_id` de los contratos, borrar las copias que se queden sin vínculos ni
líneas y crear los índices únicos de R1 y R2. (capa: integración)

R29. El script debe abortar si falla un recuento de control: (1) tantas filas casadas antes como después, ninguna en
NULL; (2) cada fila apunta antes y después a una línea con el mismo `sigrid_ide`; (3) cada documento con copias tiene
después un vínculo por identidad; (4) ningún `sigrid_ide` repetido; (5) cada vínculo de antes sigue, a la canónica
(H1); (6) solo quedan sin su contrato los huérfanos que no se pueden vincular (H4). (capa: integración)

R30. El script debe ser idempotente: una segunda pasada no cambia nada y lo dice. (capa: integración)

## E. Trazabilidad (D10) e invariantes de sv6 y sv9

R31. DONDE D10 = (a), CUANDO cambia en Sigrid el precio de una línea, el sistema no debe cambiar las filas que ya la
usan. Su precio, importe, unidad, partida y descripción son los guardados en la fila (`precio_unitario_contrato_db`,
`precio_unitario_final`, `importe_calculado`…) y solo cambian si se revalora o se reapunta la fila. (capa: integración)

R32. DONDE D10 = (a), MIENTRAS el precio actual de la línea difiera del `precio_unitario_contrato_db` de la fila, la
ficha debe enseñar en esa fila «El contrato ha cambiado desde la valoración: precio de contrato entonces X, ahora Y».
(capa: integración)

R33. La consulta `SQL_LINEAS` de sv9 debe dar, para cada documento, los mismos `ctrpro_ide` y `contrato_linea` antes y
después de la migración, y antes y después de un refresco de sv3. (capa: integración)

R34. sv6 debe seguir guardando la valoración sin cambios de código: `matched_contrato_line_id` es el id de una línea
conservada y `contrato_lines_derived` no apunta a líneas de contrato. (capa: integración)

## F. Limpieza (fase 3) y verificación fuera de los tests

R35. En la fase 3, la resolución de R10 debe leer solo los vínculos, y sv3 y sv4 deben dejar de leer, escribir y borrar
por `albaran_contratos_merge.document_id`. La columna se queda, nula y obsoleta. (capa: integración)

R36. Antes de desplegar, la migración debe probarse en local sobre una copia de la BBDD, con el `--dry-run` y el
`--aplicar`, y el caso 12781 en sv4. Tras cada fase se comprueba en producción en solo lectura, salvo el «Incorporar»
de la administrativa. (capa: integración; MANUAL, `tasks.md` T17–T21, T23, T24)
