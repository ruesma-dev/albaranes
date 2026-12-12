# F-092 · Requisitos (EARS)

Petición del humano (2026-12-12): «la gestión de almacén consiste en una ventana donde pueda coger las partidas que
están en almacén en cada obra y pueda enviar a partidas de forma sencilla y rápida. Puedo hacer envíos parciales
(envío cantidad). Esto hace que se cambie la partida de imputación mediante albarán de reimputación».

Servicios: **sv4** (ventana), **sv9** (escritura en Sigrid), **sv3** (DDL), **comun** (contrato y reglas puras) e
**infra** (variables). Dos fases: **A** = ventana, selección y previa, sin escribir nada (R1–R15); **B** = el envío
(R16–R36), que depende del contrato con sigrid-api (`design.md` §6). Medición, mecanismo y decisiones D1–D9:
`design.md` §2, §3 y §12 y `progress/spec_F-092.md`. Los requisitos marcados *(Dn)* dependen de esa decisión.

Notación:
- «línea de almacén» = `dcapro` de un albarán de compra (`con.tip` 14) con `obride` = la obra, `paride` 0 y `can` > 0.
- «salida de la app» = `dcapro` de esa obra con `paride` 0, `can` < 0 y `refent` = `S<ide de la línea de almacén>`,
  de un documento cuyo `dca.synckey` empieza por `RALM-` (un albarán de reimputación creado por esta feature).
- «salida ajena» = `dcapro` de esa obra con `paride` 0 y `can` < 0 que no es salida de la app (devolución o
  reimputación hecha a mano en Sigrid).
- «movimiento» = {línea de almacén, cantidad, partida destino}. «envío» = fila de `almacen_envios`: UN albarán de
  reimputación (una obra, un proveedor) con 1..N movimientos. «envío vivo» = `solicitado`, `en_curso` o `incierto`.
- «pendiente» de una línea de almacén = `can` + Σ `can` de sus salidas de la app − Σ cantidad de sus movimientos en
  envíos vivos.

## A · Lectura del almacén de una obra — sv4

- **R1.** El sistema debe ofrecer `GET /almacen` (enlace «Almacén» en la barra) con un selector de obra alimentado
  por la lista de obras que ya sirve `/api/sigrid/obras`; sin obra elegida no lee Sigrid. (capa: unit)
- **R2.** CUANDO se elige una obra, el sistema debe leer de Sigrid, solo con `POST /api/sql/read` y parámetros `?`,
  las líneas de almacén, las salidas de la app y las salidas ajenas de esa obra (`design.md` §7.1), con política de
  truncado `NO_TOLERA`. (capa: unit)
- **R3.** El sistema debe calcular el pendiente de cada línea de almacén con `ruesma_comun.almacen.pendiente` y
  listar solo las de pendiente > 0 (tolerancia 1e-6), de la más reciente a la más antigua. (capa: unit)
- **R4.** Cada fila listada debe mostrar: fecha y código del albarán, proveedor, referencia del proveedor, producto,
  descripción, unidad, cantidad original, pendiente, precio neto e importe pendiente (pendiente × precio, a
  céntimos). (capa: unit)
- **R5.** Un envío `simulado`, `no_admitido` o `error` no debe restar pendiente, y uno `registrado` debe restar solo
  a través de sus salidas leídas de Sigrid (nunca dos veces). (capa: unit)
- **R6.** Las salidas ajenas deben pintarse en un bloque informativo aparte («Salidas hechas en Sigrid»), no restar
  pendiente a ninguna línea y no ser seleccionables *(D8)*. (capa: unit)
- **R7.** CUANDO el albarán de una línea de almacén lo dio de alta la app (`albaran_altas_sigrid.sigrid_con_ide` =
  su `docide`), la fila debe enlazar a `/documents/{document_id}`. (capa: unit)
- **R8.** SI la lectura de Sigrid falla, agota el tiempo o llega truncada, ENTONCES el sistema debe pintar «No se
  pudo leer el almacén de Sigrid» con la opción de reintentar y ninguna fila (nunca una lista parcial). (capa: unit)
- **R9.** El sistema debe guardar la lectura por obra en una caché por réplica de `ALMACEN_CACHE_S` segundos
  (defecto 60) e invalidarla al crear un envío de esa obra y al ver cambiar de estado uno suyo. (capa: unit)
- **R10.** DONDE `ALMACEN_DESDE` (fecha `AAAA-MM-DD`) tenga valor, la lectura debe limitarse a los documentos con
  `con.fec` ≥ esa fecha; vacía (defecto), toda la obra *(D2)*. (capa: unit)
- **R11.** La ventana debe filtrar en cliente por texto (proveedor, descripción, código de albarán) y mostrar el
  número de líneas y el importe pendiente de lo filtrado y de lo seleccionado. (capa: unit)

## B · Selección y previa — sv4

- **R12.** Cada fila debe ofrecer una casilla, la cantidad a enviar (por defecto el pendiente entero) y la partida
  destino (el selector de partidas hoja de la obra de F-098), y la ventana una acción «partida para las
  seleccionadas» que la pone en todas las marcadas. (capa: unit)
- **R13.** El sistema debe validar los movimientos en servidor con `ruesma_comun.almacen.validar_movimientos`, contra
  una lectura SIN caché: la línea existe y es de la obra, 0 < cantidad ≤ pendiente, la partida es una hoja de la
  lista de la obra y hay entre 1 y `ALMACEN_MAX_MOVIMIENTOS` (defecto 100). (capa: unit)
- **R14.** SI algún movimiento no es válido, ENTONCES el sistema debe responder 422 con TODOS los fallos
  (`{indice, dcapro_ide, codigo, mensaje}`) y no crear ni publicar nada. (capa: unit)
- **R15.** CUANDO se pide la previa (`POST /api/almacen/previa`), el sistema debe devolver, sin escribir nada, los
  envíos que se crearían: uno por proveedor de origen *(D7)*, cada uno con sus movimientos y la cantidad e importe
  que recibe cada partida destino. (capa: unit)

## C · Envío — sv4 (fase B)

- **R16.** MIENTRAS `ALMACEN_ENVIO_ENABLED` no sea `true` (defecto), la ventana no debe pintar «Enviar» y
  `POST /api/almacen/envios` debe responder 409 sin escribir. (capa: unit)
- **R17.** CUANDO se confirma el envío, el sistema debe revalidar (R13) e insertar en UNA transacción, bajo un
  cerrojo consultivo por obra (solo en PostgreSQL), un envío por proveedor en `solicitado`, con `lote_id` común, sus
  movimientos y `solicitado_por` = el usuario de la cabecera de Easy Auth (regla R49 de F-053). (capa: unit)
- **R18.** Tras confirmar la transacción, el sistema debe publicar en `q-feedback` un `MensajeFeedback` por envío con
  `accion="reimputar"` y `document_id` = `envio_id`. (capa: unit)
- **R19.** SI la publicación falla, ENTONCES el envío debe quedar `solicitado` y la ventana ofrecer «Reintentar», que
  vuelve a publicar el mismo `envio_id` sin crear otro envío. (capa: unit)
- **R20.** SI dos confirmaciones concurrentes piden la misma línea, ENTONCES la segunda debe ver la cantidad de la
  primera como envío vivo y fallar con `cantidad_supera_pendiente` cuando no quepa. (capa: unit)
- **R21.** La ventana debe listar los envíos de la obra (estado, quién, cuándo, código del albarán de Sigrid y
  motivos) y refrescarlos por sondeo de `GET /api/almacen/envios?obra=` mientras haya alguno vivo. (capa: unit)
- **R22.** DONDE `ALMACEN_USUARIOS` (lista de UPN) no esté vacía, solo esos usuarios deben poder pedir la previa y
  enviar (403 al resto); vacía (defecto), cualquier usuario autenticado *(D5)*. (capa: unit)

## D · Reimputación en Sigrid — sv9 (fase B)

- **R23.** CUANDO sv9 recibe un mensaje con `accion="reimputar"`, debe reclamar el envío con la fila bloqueada
  (`FOR UPDATE`): `solicitado` pasa a `en_curso`; `incierto`, pasada la espera de incierto, se retoma con la MISMA
  petición guardada; en cualquier otro estado, o sin fila, el mensaje se confirma sin hacer nada. (capa: unit)
- **R24.** sv9 debe resolver `usu` y `empide` de `solicitado_por` con la misma resolución del alta (F-053 v8 y
  F-069); SI no hay usuario, ENTONCES el envío queda en `error` con `usuario_no_resuelto`. (capa: unit)
- **R25.** sv9 debe construir la petición del contrato de `design.md` §6 con `referencia_externa` =
  `RALM-<envio_id>`, `su_referencia` según *(D7)* y un movimiento por fila; nunca manda producto, precio, IVA ni
  proveedor: los copia sigrid-api de la línea de origen. (capa: unit)
- **R26.** sv9 debe pedir siempre la previa (`commit=false`) antes de grabar: un 400 con código deja el envío en
  `no_admitido` con un motivo por movimiento; un 400 sin código o de validación, en `error`. (capa: unit)
- **R27.** SI la previa no devuelve un documento de total 0 (± 0,01) con exactamente dos líneas por movimiento,
  ENTONCES sv9 debe dejar el envío en `error` con `previa_no_cuadra` y no grabar. (capa: unit)
- **R28.** MIENTRAS `ALMACEN_ENVIO_COMMIT` no sea `true` (defecto), sv9 debe dejar el envío en `simulado` tras una
  previa correcta y no grabar nunca. (capa: unit)
- **R29.** DONDE `ALMACEN_ENVIO_COMMIT` sea `true`, sv9 debe grabar UNA vez, sin reintento: `creado` o `idempotente`
  ⇒ `registrado` con `sigrid_con_ide` y `sigrid_cod`; un 5xx, un tiempo agotado o un fallo de conexión ⇒
  `incierto`. (capa: unit)
- **R30.** sv9 debe ser el único que escribe el resultado de un envío (estado, petición, respuesta sin `cabecera`
  ni `filas`, motivos, avisos, historial, intentos), y sus trazas no deben llevar precios ni importes. (capa: unit)
- **R31.** sv9 no debe usar para reimputar `sql/write`, el alta de albarán (`sigrid/albaran`) ni
  `concepto-grafico`. (capa: unit)
- **R32.** Los mensajes con `accion` `alta` y `verificar_anulacion` deben seguir procesándose exactamente igual
  (los tests de F-053, F-069, F-104, F-106, F-110 y F-136 pasan sin tocarlos). (capa: unit)

## E · Contrato compartido y esquema — comun y sv3 (fase B, salvo R34)

- **R33.** `MensajeFeedback.accion` debe admitir `reimputar`; un mensaje sin `accion` o con las dos de antes debe
  serializar y leerse como hoy. (capa: unit)
- **R34.** `ruesma_comun/almacen.py` debe ofrecer, puras y sin E/S, `pendiente`, `validar_movimientos`,
  `agrupar_por_proveedor`, `referencia_salida(ide)` (`S<ide>`) y las constantes del contrato (prefijo `RALM-`,
  estados del envío). (capa: unit)
- **R35.** sv3 debe crear al arrancar, de forma idempotente, la tabla `almacen_envios` y su índice (`design.md`
  §7.2); sv4 inserta envíos, sv9 escribe su resultado y nadie más la escribe. (capa: unit)
- **R36.** SI `ALMACEN_ENVIO_COMMIT` o `ALMACEN_ENVIO_ENABLED` traen un valor que no es booleano, o
  `ALMACEN_MAX_MOVIMIENTOS` uno fuera de 1..500, ENTONCES el servicio no debe arrancar y debe decir qué variable
  falla. (capa: unit)

## Verificación manual (humano; no la cubren los tests)

- **M1.** La consulta de §7.1 contra Sigrid real, en solo lectura, en tres obras: filas, tiempo y `truncated`
  (`tasks.md` T1).
- **M2.** Con sigrid-api desplegada: una previa real (`commit=false`) y la primera reimputación real, revisada en la
  UI de Sigrid frente a un `IMPUT` hecho a mano (`tasks.md` T25 y T26).
