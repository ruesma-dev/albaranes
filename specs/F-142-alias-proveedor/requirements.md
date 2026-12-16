# F-142 · Alias de proveedor en la búsqueda del contrato — requisitos

**Petición del humano (2026-12-15, literal):** «vamos a poner un alias a proveedores, sino se encuentra contrato del
proveedor en la obra que busque su alias, y sino el proceso normal pero despues de un paso repetirlo con el alias».

**Caso real (solo lectura, design §1):** en la obra 0711 la IA lee en la cabecera a «HORMIGONES Y ARIDOS CORREDOR,
S.L.» (B83814855), sin contrato en la obra; el contrato CTSU26/0085 está a nombre de la empresa del grupo que factura,
«HORMIGONES DEL CORREDOR, S.L.» (B84200617). Administración cambió el proveedor a mano en 15 albaranes.

Glosario: **leído** = el CIF del merge al empezar la búsqueda (lo leyó la IA o lo puso el revisor); **alias** = otro
CIF de proveedor de Sigrid emparejado con él en la tabla `proveedor_alias`; **CIF efectivo** = el CIF con el que salen
los contratos. Los CIF se comparan normalizados (`ruesma_comun.proveedores.normalizar_cif`). Las decisiones D1–D14 de
design §10 están escritas con su opción recomendada; si el humano elige otra, se enmienda esta spec.

## A. Regla pura en comun (`ruesma_comun.proveedores.alias`)

R1. El sistema debe ofrecer `par_canonico(cif_a, cif_b)`, que devuelve los dos CIF normalizados con el menor primero
(un par es el mismo en cualquier orden, D3). (capa: unit)

R2. El sistema debe ofrecer `validar_par(cif_a, cif_b)`, que devuelve el motivo por el que el par no vale o `None`:
`cif_vacio` (alguno vacío tras normalizar), `cif_iguales` (los dos normalizados son el mismo) o `cif_propio` (alguno es
de Construcciones Ruesma, `es_cif_propio`, regla 18). (capa: unit)

R3. El sistema debe ofrecer `alias_de(cif, pares)`, que devuelve los alias DIRECTOS de `cif` en cualquiera de los dos
lados del par (D3), normalizados, sin repetir, sin el propio `cif` ni CIF propios, ordenados por CIF; nunca alias de
alias. Con `cif` vacío o sin pares, lista vacía. (capa: unit)

## B. Búsqueda del contrato en sv3 (`ContratoEnrichmentService`)

R4. Caracterización (en verde en `dev` ANTES de tocar el servicio): sin puerto de alias, `enrich_merge_document` debe
seguir haciendo lo de hoy: (a) hit de caché ⇒ contrato copiado, seleccionado, nombre canonizado y sello `encontrados`;
(b) fallo de caché ⇒ Sigrid por (CIF, obra), un contrato ⇒ `auto_unico`; (c) cero ⇒ sello `ninguno`, sin selección;
(d) Sigrid lanza ⇒ sello `error`; (e) `force_refetch` no lee la caché; (f) sin CIF u obra ⇒ `sin_datos` y nota
`[ACCION REQUERIDA]`, sin buscar. El merge no cambia de CIF en ningún caso. (capa: unit)

R5. MIENTRAS el leído tenga alias, el sistema debe buscar en este orden y parar en el primer paso que dé contratos:
caché con el leído, Sigrid con el leído, caché con cada alias, Sigrid con cada alias (el leído siempre gana; orden
corregido tras review 1, D4). Con `force_refetch` se saltan los dos pasos de caché. (capa: unit)

R6. CUANDO un paso da contratos con el leído, el sistema no debe consultar ningún alias (ni caché ni Sigrid), y el
resultado debe ser idéntico al de R4. (capa: unit)

R7. CUANDO el contrato sale por un alias (en caché o en Sigrid), el sistema debe tratar esos contratos igual que los
del leído —persistirlos, reutilizar o bajar el PDF, escribir la caché, auto-seleccionar con las reglas de siempre y
garantizar el PDF del seleccionado— usando el CIF efectivo en toda lectura posterior (PDFs de la caché global incluida)
y aplicar el alias al merge (R8) antes de persistir los contratos. (capa: unit)

R8. CUANDO se aplica un alias, el sistema debe escribir en UNA transacción: `proveedor_cif` = alias,
`proveedor_nombre` = la razón social de Sigrid de sus contratos, `proveedor_cif_origen` = `alias` (D9), los motivos de
proveedor caducados fuera, el motivo `proveedor_alias:<leído>><alias>` sin duplicar y la nota `[ALIAS] Proveedor`
(leído, alias y obra) sustituyendo a la anterior del mismo prefijo; `review_required` no cambia (D6) y la fila cruda no
se toca. (capa: integración)

R9. CUANDO se aplica un alias, el sello de la búsqueda debe llevar el CIF efectivo, la obra y `encontrados`, de modo que
el «Guardar» de sv4 (`buscar_si_cambia`) no vea un CIF cambiado y no relance la búsqueda. (capa: unit)

R10. Caso real con datos sintéticos: merge con leído `B10000001` («ARIDOS DEL GRUPO, S.L.»), obra `0999`, sin
contratos; alias `B20000002` («HORMIGONES QUE FACTURA, S.L.») con un contrato `CTSU99/0001` en la obra. Tras
`enrich_merge_document` (con y sin `force_refetch`), el merge queda con `B20000002`, su nombre de Sigrid, origen
`alias`, `CTSU99/0001` seleccionado (`auto_unico`), sello (`B20000002`, `0999`, `encontrados`), el motivo
`proveedor_alias:B10000001>B20000002` y la nota `[ALIAS] Proveedor`. (capa: integración)

R11. SI en el mismo paso más de un alias da contratos, ENTONCES el sistema no debe aplicar ninguno (D5): merge sin
tocar, sin contratos nuevos, sello `ninguno` con el leído y nota `[AVISO] Alias` con los CIF candidatos, que sustituye a
la anterior; un paso posterior no se intenta. (capa: unit)

R12. SI leer los alias falla, ENTONCES el sistema debe registrarlo (`logger.exception`) y buscar solo con el leído,
como en R4. (capa: unit)

R13. SI Sigrid falla con el leído o con un alias, ENTONCES el sistema debe sellar `error` con el leído y no aplicar
ningún alias, como hoy. (capa: unit)

R14. CUANDO la búsqueda se repite con el merge ya en el alias, el sistema debe encontrar los contratos en el primer
paso (el alias es ahora el leído) y no debe añadir otro motivo ni otra nota: idempotente. (capa: unit)

R15. CUANDO el CIF del merge deja de ser el aplicado (el revisor elige otro proveedor), la depuración de motivos de
proveedor (`depurar_motivos_proveedor`) debe retirar `proveedor_alias:` y, con él, la nota `[ALIAS] Proveedor`; si el
nuevo CIF sigue sin contrato y tiene alias, la búsqueda siguiente vuelve a aplicarlo. (capa: unit)

R16. El alias debe aplicarse en las tres rutas que buscan contratos: documento nuevo, duplicado y
`MensajePersistencia(force=True)` de sv4 (`reenrich_by_merge_id`); y `ContratoRefetchService.refetch`. (capa: unit)

R17. La composición (`interface_adapters/composition.py` y `interface_adapters/api/app.py`) debe inyectar el puerto de
alias en `ContratoEnrichmentService`; sin él (mocks y tests anteriores) el servicio se comporta como en R4. (capa: unit)

## C. Tabla `proveedor_alias` (sv3, dueño del esquema)

R18. El sistema debe crear la tabla `proveedor_alias` con DDL idempotente en `_PHASE2_DDL`: `cif` y `cif_alias`
VARCHAR(64) NOT NULL, `nombre` y `nombre_alias` VARCHAR(255), `creado_por` VARCHAR(255), `creado_at_utc` VARCHAR(64)
NOT NULL, PRIMARY KEY (`cif`, `cif_alias`) y CHECK (`cif` <> `cif_alias`). Aplicarlo dos veces no falla. CUANDO la
tabla no existía antes de ese arranque, el sistema debe insertar en la misma transacción la semilla `B83814855` ~
`B84200617` (par canónico, nombres de Sigrid, `creado_por` = `semilla F-142`, D14); con la tabla ya creada no inserta
nada, de modo que quitar el alias no lo resucita en el siguiente arranque. (capa: integración)

R19. El repositorio de alias de sv3 debe leer los pares en los que el CIF dado está en cualquiera de las dos columnas y
devolver `alias_de` sobre ellos (R3). (capa: integración)

## D. Pestaña «Alias» en sv4 (enmienda 2026-12-15, P2: entrada propia del menú, D11)

R20. El menú de sv4 (`base.html`) debe tener la entrada «Alias», tras «Proveedores», que abre `/alias`: lista de pares
(CIF y nombre de los dos, `creado_por`, fecha) con «Editar» y «Quitar», formulario de alta con dos CIF y la lista de
sugerencias (R25). Sin pares, «No hay alias». (capa: integración)

R21. CUANDO se envía el alta (o se confirma una sugerencia) con dos CIF que pasan `validar_par` y existen VIVOS en
Sigrid (la búsqueda de F-114 devuelve un elemento con ese CIF normalizado), el sistema debe guardar el par canónico (R1)
con las razones sociales de Sigrid, `creado_por` = usuario de Easy Auth (`_reviewer_from_request`) y la fecha UTC, y
volver a `/alias` con «Alias guardado». (capa: integración)

R22. SI `validar_par` da motivo, un CIF no está vivo en Sigrid, Sigrid falla, o el par ya existe en cualquier orden,
ENTONCES el sistema no debe guardar nada y debe volver a `/alias` con el motivo en claro. (capa: integración)

R23. CUANDO se pulsa «Quitar» en un par, el sistema debe borrarlo y volver con «Alias quitado»; los albaranes ya
resueltos por ese alias no se tocan. (capa: integración)

R28. CUANDO se edita un par (dos CIF nuevos para un par existente), el sistema debe validar los nuevos como en R21–R22
y, si valen, sustituir el par en UNA transacción (borrar el viejo e insertar el canónico nuevo con `creado_por` y fecha
de quien edita); si no valen o el viejo ya no existe, nada cambia y vuelve con el motivo. (capa: integración)

R24. SI la tabla `proveedor_alias` no existe todavía (sv4 desplegado antes que sv3), ENTONCES `/alias` debe pintarse
con el aviso «La tabla de alias aún no existe» (sin sugerencias ni alta) y el alta debe responder ese aviso sin 500.
(capa: integración)

R25. La pestaña debe sugerir los pares (CIF anterior ⇒ CIF actual) de los cambios de proveedor hechos a mano: el CIF
anterior sale de la instantánea del merge en las entradas `guardar` de `undo_log` y el actual del merge activo;
cuenta albaranes distintos por par y sugiere los que llegan a `ALIAS_SUGERENCIA_MIN` (defecto 3, D12), con nombres,
número de albaranes y obras. Excluye los pares que ya son alias (en cualquier orden), los de un CIF propio y los de
CIF PARECIDOS (`distancia_edicion` ≤ 2: lectura errónea del CIF, no empresa del grupo, D13). (capa: integración)

R26. El sistema nunca debe crear un alias solo: pintar sugerencias no escribe en `proveedor_alias`; solo lo hace el
POST de una persona (R21). (capa: integración)

R27. `distancia_edicion(a, b)` debe vivir en `ruesma_comun.proveedores` (se mueve desde sv3
`application/services/similitud_proveedor.py`, que la reexporta con el mismo nombre y conducta: sus tests no cambian).
(capa: unit)

## E. Fuera de este cambio (para que nadie lo pruebe aquí)

- sv9 y sigrid-api no cambian: el alta manda el `proveedor_cif` del merge (ya el alias) con `cod_contrato`, y
  sigrid-api localiza el contrato por (código, obra, `ctr.entcif`) (design §4).
- La resolución de proveedor sin CIF (F-055/F-132), la red de F-062 y el combo «Elegir proveedor» de la ficha no
  cambian (D7, D8).
- Los CIF mal leídos (B18437421 ⇒ B18487421, B41066863 ⇒ B41068883) son errores de lectura, no alias; R25 los excluye.
- El «Guardar» de sv4 que dejó a NULL el contrato del 60720 es F-144 (aparte).
