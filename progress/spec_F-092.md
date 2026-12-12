<!-- progress/spec_F-092.md -->
# F-092 · Informe del spec-author

2026-12-12. Rama `feature/F-092-gestion-almacen` (worktree `../albaranes-F-092`), sacada de `dev` `aba64b49`. Spec en
`specs/F-092-gestion-almacen/`: requirements de 126 líneas, design de 247 y tasks de 28 tareas. Estado: `spec_ready`,
prioridad 21, rigor `critico`. No se ha escrito en ningún sistema: solo lecturas de `azure-apps/` y agregados del
datamart `sigrid_dm` (carga del 2026-12-11) por su MCP de solo lectura. Ningún precio ni importe en lo versionado.

## Qué pide el humano (2026-12-12)

«La gestión de almacén consiste en una ventana donde pueda coger las partidas que están en almacén en cada obra y
pueda enviar a partidas de forma sencilla y rápida. Puedo hacer envíos parciales (envío cantidad). Esto hace que se
cambie la partida de imputación mediante albarán de reimputación, creo (compruébalo).»

## Lo comprobado: el albarán de reimputación existe

**Sí: en Ruesma se reimputa con un albarán, y es un albarán de compra normal.** No tiene tipo ni serie propios.

- En el datamart solo hay tres series de documento de entrega: AC (317.176), PROF (3.086) y NTC (278).
- La reimputación se hace a mano con un AC cuya referencia del proveedor empieza por `IMP` (`IMPUT…`, `IMP…`,
  `IMPUTAC…`). Por año, de 2019 a 2026: 238, 220, 313, 329, 381, 445, 379 y **466 (en 40 obras)**.
- De los 466 de 2026: 399 suman importe 0 (negativo en el origen, positivo en el destino), 417 siguen pendientes
  (`PDT`), 422 llevan un solo producto, solo 3 tienen alguna línea vinculada a contrato y ninguno tiene nada
  facturado. 35 van con el proveedor genérico; el resto, con el proveedor del albarán original.
- **Casi todas son de partida a partida.** De almacén (línea negativa sin partida) salen 17 documentos en 2026. En
  2025–2026 son 22, con 36 grupos producto+precio: 20 casan exactos (la misma cantidad en negativo sin partida y en
  positivo con partida) y 6 reparten a varias partidas. Ese patrón es el que automatiza la feature.
- **Lo que hay sin partida:** 9.185 líneas de albarán de 2026 en 57 obras de la empresa 1 (mediana 43 por obra,
  máximo 1.567). 8.580 están en albaranes ya facturados: por eso no sirve cambiar la partida de la línea original.
- **Sigrid tiene módulo de almacén, pero Ruesma no registra salidas en él.** Las 6.018 filas de movimientos de
  almacén medidas en octubre de 2026 son todas entradas de albarán de compra. No hay existencias que duplicar. En
  Ruesma «estar en almacén» es, sin más, que la línea no tiene partida.
- **sigrid-api no tiene hoy con qué hacerlo.** Su alta de albarán admite cantidades negativas, pero solo los tres
  productos genéricos, no copia la cuenta ni la naturaleza de la línea original y no sabe cuánto queda pendiente.

**No comprobado.** Esta sesión no llega a Sigrid (la clave de sigrid-api está en `.env`, que no se lee, y el MCP de
Sigrid no está conectado), así que no he visto `dbo.log`, ni los movimientos de almacén, ni los campos exactos de
cabecera y línea de un `IMPUT` hecho a mano. Lo tiene que medir sigrid-api al diseñar su parte (T12); la consulta de
la ventana se mide en T1, que lanza el humano.

## Qué se propone

- **Ventana «Almacén» en sv4** (`/almacen`): se elige obra y salen las líneas sin partida que tiene Sigrid, con lo
  que queda pendiente de cada una. Se marcan, se pone cantidad (por defecto, todo lo pendiente) y partida, con una
  acción para dar la misma partida a todas las marcadas. Antes de enviar se enseña la previa.
- **El envío lo graba sv9**, el único servicio que escribe en Sigrid: un albarán de reimputación por proveedor, a
  cero, con una línea de salida (sin partida, en negativo) y otra de entrada (en la partida, en positivo) por cada
  movimiento. El albarán original no se toca.
- **El pendiente se calcula leyendo solo Sigrid.** La línea de salida lleva una marca con el identificador de la
  línea original. Si alguien anula el albarán de reimputación en Sigrid, el pendiente vuelve solo.
- **Arranca en simulación**, como el alta: `ALMACEN_ENVIO_COMMIT` lo activa el humano, aparte de la llave del alta.
- **Dos fases.** A: ventana, selección y previa, sin escribir nada; no depende de nadie. B: el envío; necesita un
  endpoint nuevo en sigrid-api, que se propone en `design.md` §6 y se coordina con su sesión.

Servicios: sv4, sv9, sv3 (tabla `almacen_envios`), comun (reglas puras y un `accion` nuevo en el mensaje de
`q-feedback`) e infra (variables). sv1, sv2, sv5 y sv6 no se tocan.

## Decisiones que necesita el humano

| Decisión | Opciones | Recomendado | Por qué |
|---|---|---|---|
| D1 Cómo se reimputa en Sigrid | (a) albarán de reimputación nuevo, a cero, como los `IMPUT` manuales; (b) cambiar la partida de la línea original, partiéndola en los parciales; (c) desglose por partidas de la línea | (a) | Es lo que negocio hace ya 466 veces al año, no toca albaranes facturados (el 93 % de lo que hay sin partida) y deja rastro |
| D2 Qué enseña la ventana | (a) todo lo que Sigrid tiene sin partida en la obra, lo diera de alta la app o no, sin límite de fecha; (b) solo lo que dio de alta la app | (a) | Pediste «las partidas que están en almacén en cada obra»; la verdad está en Sigrid, donde también se edita a mano. Queda una variable por si hay que acotar por fecha |
| D3 Dónde vive | (a) sv4 + sv9 + sv3 + comun; (b) servicio nuevo en este monorepo; (c) proyecto aparte | (a) | No es gestión de existencias: es la partida que el pipeline dejó sin poner. La decisión humana ya es de sv4 y escribir en Sigrid ya es de sv9. Un servicio nuevo duplicaría el cliente, la resolución de usuario y el clasificador |
| D4 Con qué se escribe | (a) endpoint nuevo en sigrid-api, propuesto y coordinado con su sesión; (b) reutilizar el alta de albarán abriendo su lista de productos | (a) | Con (b) la cuenta y la naturaleza saldrían de un mapeo y no de la línea original, y nadie comprobaría el pendiente dentro de la transacción |
| D5 Quién puede enviar | (a) cualquier usuario de sv4, como aprobar; (b) lista cerrada desde el primer día | (a) | Igual que aprobar, que también escribe en Sigrid. La lista existe como variable, vacía |
| D6 Deshacer un envío | (a) anulando en Sigrid el albarán de reimputación; (b) botón «devolver a almacén» en esta feature; (c) pedir borrado a sigrid-api | (a) | La ventana lo refleja sola al releer y sigrid-api no borra. (b) es barato de añadir después si se echa de menos |
| D7 Proveedor y referencia del albarán | (a) un albarán por proveedor de origen, referencia `IMPUT-A<aammdd>-<n>`; (b) uno solo con el proveedor genérico | (a) | Es lo que se hace a mano en nueve de cada diez, y la referencia se distingue de las manuales sin dejar de empezar por `IMPUT` |
| D8 Salidas hechas a mano en Sigrid | (a) se enseñan aparte y no restan; (b) se restan por producto y precio, las más antiguas primero | (a) | Sigrid no guarda de qué línea salió cada una: restarlas sería adivinar. Son 17 documentos en 2026 |
| D9 Entrega | (a) dos features: F-092 = fase A y una nueva para la fase B, cuando el contrato de sigrid-api esté acordado; (b) una sola, `blocked` entre fases | (a) | La fase A da valor sola y no espera a nadie. Con (a), F-092 puede bajar a rigor `estandar` porque no escribe en Sigrid |

## Riesgos

- **Dependencia de sigrid-api.** Sin su endpoint no hay envío. La fase A no depende de nada nuevo.
- **Pendiente desfasado.** Con la caché de 60 s o un cambio a mano en Sigrid, la ventana puede enseñar un pendiente
  viejo. Se relee sin caché al validar, hay un cerrojo por obra y el tope definitivo se le pide a sigrid-api.
- **Rendimiento de la consulta.** La tabla de líneas de albarán pasa del millón de filas y no consta un índice por
  obra. T1 lo mide antes de construir nada.
- **Se mueve código de sv9 que está en real** (la resolución del usuario de Sigrid) a un módulo compartido por los
  dos flujos. Es un traslado sin cambio de comportamiento; los tests actuales tienen que pasar sin tocarlos.
- **Seguimiento de coste.** Antes de la primera real conviene confirmar con quien lo lleva que el coste por partida
  recoge estos albaranes igual que los `IMPUT` manuales (T26).

## Fuera de alcance

Existencias reales, inventario y stock mínimo; traspasos entre obras; reimputar de partida a partida (el grueso de
los `IMPUT` manuales, que sería una feature aparte); devolver de partida a almacén desde la app; casar las salidas
hechas a mano; lo que aún no está dado de alta en Sigrid (se cambia en la ficha, como hoy); proformas.

## Portero: en rojo por dos causas ajenas a la spec

`bash harness/init.sh` en el worktree, 2026-12-12: **2 comprobaciones fallidas**. La puerta de tamaño está en verde
(requirements 126/150, design 247/250) y esta rama no cambia código. No he tocado nada para arreglarlas:

- **Falta el venv de sv4 en el worktree**: `services/albaranes-front/.venv` no existe (`harness/servicios.json` lo
  declara). El worktree solo tiene la *junction* del `.venv` raíz. Hay que poner la de sv4 antes de implementar.
- **Un test del arnés falló en la pasada completa**: `tests/test_f059_ejecucion.py::
  test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (`FileNotFoundError` de `nieto.pid`), con 2.058 en verde y la
  suite parada al primer fallo tras 28 min 52 s. **Repetido solo, pasa** (1 passed, 6,5 s): apunta a carga de la
  máquina, no a esta rama. Al parar en el primer fallo, lo que venía detrás no se ejecutó.

## Siguiente paso

El humano decide D1–D9. Con su OK, T1 (medir la consulta contra Sigrid, la lanza él) y la fase A. En paralelo, pasar
`design.md` §6 a la sesión de sigrid-api para acordar el contrato de la fase B.
