# F-092 · Diseño técnico

**Rigor: `critico`.** Disparadores de `CHECKPOINTS.md`: (2) escribe en producción y en lo compartido (Sigrid, vía
sigrid-api; tabla nueva en la BBDD `albaranes`), (1) mueve coste entre partidas con un documento que se contabiliza
y (4) cambia contratos que consumen otros (`MensajeFeedback` de comun; consumo nuevo de sigrid-api). Si D9 = (a), la
fase A sola no escribe en Sigrid y puede bajar a `estandar`.

Servicios: **sv4** (ventana), **sv9** (escritura), **sv3** (DDL), **comun** 0.14.0 → 0.15.0 (o la siguiente libre)
e **infra**. sv1, sv2, sv5 y sv6 no se tocan. Fase A = R1–R15 y R34; fase B = el resto.

## 1. Límite de servicio

Tal como lo ha acotado el humano, esto **no es gestión de existencias**: no hay inventario, ni stock mínimo, ni
traspasos entre obras, ni partes de consumo. Es la **imputación a partida que el pipeline dejó sin hacer** (regla 16
de `docs/ARCHITECTURE.md`: sin partida = almacén), tomada después del alta en vez de antes. Las dos piezas ya tienen
dueño: la decisión humana sobre la partida es de **sv4** (hoy la toma en la ficha, antes de aprobar) y escribir un
albarán en Sigrid es la única responsabilidad de **sv9** («Escribir: SOLO sv9», una réplica, que serializa las
escrituras). Un servicio nuevo duplicaría el cliente de sigrid-api, la resolución de usuario de F-069 y el
clasificador de sv9, y rompería esa regla. Por eso D3 = (a). Lo que SÍ sería otra responsabilidad, y queda fuera
(§11): existencias reales, traspasos entre obras y salidas con documento de almacén (`dma`).

## 2. Qué hace Sigrid hoy (solo lectura, 2026-12-12)

Fuentes: `azure-apps/sigrid_tablas.md`, `sigrid_api.md` §7.6 y §8.6, `sigrid_conocimiento/compras.yaml` y agregados
del datamart `sigrid_dm` (carga del 2026-12-11). Sin precios ni importes.

- **El «albarán de reimputación» existe, y es un albarán de compra normal.** No hay tipo ni serie propios: en
  `compras.albaranes` solo hay AC (317.176), PROF (3.086) y NTC (278). La reimputación se hace a mano con un AC cuya
  referencia del proveedor empieza por `IMP` (`IMPUT…`, `IMP…`, `IMPUTAC…`): 238 en 2019, 220, 313, 329, 381, 445,
  379 y **466 en 2026 (40 obras)**.
- **Forma (2026, 466 documentos):** 399 suman importe 0 (líneas en negativo en el origen y en positivo en el
  destino); 417 siguen en `PDT`; 422 llevan un solo producto; solo 3 tienen alguna línea vinculada a contrato; 0
  tienen algo facturado; 35 van con el proveedor genérico y el resto con el proveedor del albarán original.
- **Casi todas son de partida a partida.** De almacén (línea negativa sin partida) salen 17 documentos en 2026; en
  2025–2026 son 22, con 36 grupos producto+precio, de los que 20 casan exactos (la misma cantidad en negativo sin
  partida y en positivo con partida) y 6 reparten a varias partidas. Es el patrón que automatiza esta feature.
- **Lo que hay sin partida:** 9.185 líneas de albarán de 2026 en 57 obras de la empresa 1 (mediana 43 por obra,
  máximo 1.567). **8.580 están en albaranes ya facturados (`FAC`)** y 325 en `PDT`: cambiar la línea original no
  es viable para la mayoría (§3).
- **Sigrid tiene módulo de almacén (`dma`/`dmapro`, `mov`, `proalm`) pero Ruesma no lo usa para salidas:** las 6.018
  filas de `mov` medidas en octubre de 2026 son todas de albarán de compra (`doctip` 14; regla S-COM-STOCK-EN-MOV), y
  solo para productos con `pro.tipmov` = 1. No hay existencias que duplicar ni en las que apoyarse. El almacén de la
  obra (`dcapro.almide`) lo llevan todas las líneas, con partida o sin ella: «estar en almacén» es `paride` 0.
  `dcapropar` (desglose por partidas) está vacío en los documentos de 2026 medidos.
- **sigrid-api no expone la reimputación.** `sigrid/albaran` extendido admite cantidades negativas, líneas sin
  vincular y `su_referencia`, pero solo productos de su lista blanca (`MA9999`, `QA9999`, `XA9999`), saca naturaleza,
  cuenta y analítica de un mapeo y no de la línea de origen, y no sabe qué queda pendiente (§6).
- **No verificado** (esta sesión no llega a Sigrid: la clave de sigrid-api vive en `.env`, que no se lee, y el MCP
  de Sigrid no está conectado): `dbo.log`, los `mov` y los campos exactos de `dca`/`dcapro` de un `IMPUT` manual.
  Lo mide sigrid-api en su exploración (§6); aquí, T1.

## 3. Mecanismo y alternativas descartadas

**Elegido (D1 = a): un albarán de reimputación por envío**, igual que los `IMPUT` manuales: por cada movimiento,
una línea de **salida** (`can` −q, `paride` 0) y una de **entrada** (`can` +q, `paride` destino), con el mismo
producto, precio, IVA, naturaleza, cuenta, analítica, almacén y centro que la línea de origen. Total 0. El original
no se toca, así que vale también para los ya facturados. La salida lleva `refent` = `S<ide del origen>`: con eso el
pendiente **se calcula leyendo solo Sigrid**, y anular el albarán de reimputación en Sigrid devuelve el pendiente sin
que la app haga nada (D6).

- (b) `UPDATE` de `dcapro.paride` en la línea original, partiéndola en los parciales: modifica documentos
  contabilizados (93 % ya `FAC`), no deja rastro, exige `sql/write` (prohibido en sv9) y no es lo que hace negocio.
- (c) `dcapropar`: vacío en los documentos de 2026 medidos; no es la práctica de negocio y nada nuestro lo lee.
- Documento de almacén `dma`: no se usa en Ruesma y no cambia la imputación de coste.

## 4. Ficheros

**Crear** (rutas bajo `services/`):
- `albaranes-comun/ruesma_comun/almacen.py` · `albaranes-comun/tests/test_f092_almacen.py`
- sv4 `albaranes-front/`: `domain/models/almacen_models.py`, `domain/ports/almacen_port.py`,
  `application/services/almacen_service.py`, `infrastructure/sigrid/sigrid_almacen_client.py`,
  `infrastructure/database/almacen_envios_repository.py`, `interface_adapters/web/almacen_routes.py`,
  `templates/almacen.html`, `static/almacen.js`, `tests/test_f092_*.py`
- sv9 `albaranes-alta-sigrid/`: `domain/models/reimputacion_models.py`, `domain/ports/envio_repository.py`,
  `application/reimputacion_service.py`, `application/resolucion_usuario.py`,
  `infrastructure/database/sql_envio_repository.py`, `tests/test_f092_*.py`
- `infra/set_almacen.ps1` (las variables de §8 en sv4 y sv9, como `set_alta_sigrid.ps1`)
- `scripts/medicion_F-092/` (T1: lectura de §7.1 contra Sigrid, solo `sql/read`; claves de Key Vault a variables
  del proceso, como `scripts/medicion_F-117/`)

**Modificar:**
- comun: `ruesma_comun/colas/mensajes.py` (`accion` gana `reimputar`), `pyproject.toml` (versión).
- sv3: `infrastructure/database/phase2_ddl.py` (tabla e índice de §7.2), `schema_contribution.py` (la lista).
- sv4: `interface_adapters/web/app.py` (solo componer el servicio y llamar a `registrar_rutas_almacen`),
  `templates/base.html` (enlace), `config/settings.py` (§8), `domain/ports/orchestrator_port.py` e
  `infrastructure/colas/colas_orchestrator_client.py` (`solicitar_reimputacion`), `static/styles.css`.
- sv9: `domain/ports/sigrid_alta_port.py` e `infrastructure/sigrid/sigrid_api_alta_client.py` (octava operación,
  `reimputar_almacen`), `interface_adapters/worker/alta_worker.py` (`reimputar` ⇒ `ReimputacionService`),
  `interface_adapters/composition.py`, `config/settings.py`, `main_worker.py` (traza de arranque y visibilidad),
  `application/alta_sigrid_service.py` (solo delegar la resolución de usuario en `resolucion_usuario.py`).
- `docs/ARCHITECTURE.md` (regla nueva de dominio y «Escribir: SOLO sv9» con la segunda operación),
  `infra/00_capps_vars.ps1`, `infra/docs/levantar-pipeline-local.md`.

**NO se tocan:** `review_service.py`, `review_repository.py`, `document_detail.html` y `app.js` de sv4 (la ventana
vive en módulos propios); `validador_alta.py`, `comparador_previa.py`, `reclamacion.py` y el flujo `_flujo` de sv9;
`albaran_altas_sigrid`; sv5, sv6; la regla 16 (qué va a almacén al valorar no cambia).

## 5. Clases y funciones

**comun · `ruesma_comun/almacen.py`** (domain, puro):
- `PREFIJO_REFERENCIA = "RALM-"`, `ESTADOS_ENVIO`, `ESTADOS_VIVOS`, `referencia_salida(ide: int) -> str`.
- `pendiente(can: float, salidas: Iterable[float], vivos: Iterable[float]) -> float`.
- `validar_movimientos(movimientos, lineas: Mapping[int, LineaAlmacenBase], hojas: Collection[str], maximo: int)
  -> list[FalloMovimiento]` (códigos: `linea_no_encontrada`, `cantidad_no_valida`, `cantidad_supera_pendiente`,
  `partida_no_valida`, `demasiados_movimientos`, `sin_movimientos`).
- `agrupar_por_proveedor(movimientos, lineas) -> list[GrupoEnvio]` (clave: CIF normalizado del albarán de origen).

**sv4:**
- `domain/models/almacen_models.py`: `LineaAlmacen`, `SalidaAjena`, `MovimientoPedido`, `PreviaEnvio`,
  `EnvioResumen`, `VistaAlmacen` (Pydantic v2).
- `domain/ports/almacen_port.py`: `LectorAlmacenPort.leer(obra, desde) -> LecturaAlmacen` (lanza
  `AlmacenNoLeido`) y `EnviosRepositoryPort` (`vivos_por_linea`, `crear_lote`, `listar`, `obtener`).
- `application/services/almacen_service.py` · `AlmacenService`: `vista(obra)`, `previa(obra, movimientos)`,
  `enviar(obra, movimientos, usuario) -> list[str]`, `reintentar(envio_id)`, `envios(obra)`; lleva la caché (R9) y
  el permiso (R22). Las hojas de la obra salen del `PartidasObraPort` que ya existe.
- `infrastructure/sigrid/sigrid_almacen_client.py` · `SigridAlmacenClient(LectorAlmacenPort)`: la consulta de §7.1
  con `ruesma_comun.sigrid.comprobar_truncado` (`NO_TOLERA`), reintentos con tenacity.
- `infrastructure/database/almacen_envios_repository.py`: `crear_lote` toma
  `pg_advisory_xact_lock(hashtext('almacen:' || obra))` (solo con dialecto PostgreSQL; los tests van sobre SQLite
  y prueban la carrera con la sesión doble de `test_f053_t19_cerrojo.py`), relee los vivos, valida e inserta.
- `interface_adapters/web/almacen_routes.py` · `registrar_rutas_almacen(app, *, servicio, templates, settings,
  usuario_de)`: `GET /almacen`, `GET /api/almacen/lineas`, `POST /api/almacen/previa`, `POST /api/almacen/envios`,
  `GET /api/almacen/envios`, `POST /api/almacen/envios/{envio_id}/reintentar`.

**sv9:**
- `domain/models/reimputacion_models.py`: `EstadoEnvio`, `MovimientoEnvio`, `Envio`, `PeticionReimputacion`
  (`a_dict`/`desde_dict`), `ResultadoEnvio`.
- `domain/ports/envio_repository.py` · `EnvioRepository`: `reclamar(envio_id, *, ahora, espera, modo)`, `guardar`.
- `application/resolucion_usuario.py`: los actuales `_resolver_usuario` y `_resolver_empleado` de
  `AltaSigridService`, movidos **sin cambiar comportamiento**; los usan los dos servicios.
- `application/reimputacion_service.py` · `ReimputacionService.procesar(envio_id) -> ResultadoProceso`: reclamar →
  usuario → petición → previa → comprobación de R27 → (`simulado` | grabación única) → guardar. Clasifica con
  `domain/services/clasificador.py` (misma tabla: 400 con código, 400 sin código, 5xx).

## 6. Contrato que se pide a sigrid-api (dependencia de la fase B)

albaranes **propone**; el detalle y la escritura son de la sesión de sigrid-api, en una feature suya, y el contrato
acordado vivirá en su repositorio (como `contrato_albaranes.md` de F-009). Nombre orientativo:
`POST /api/sigrid/albaran-reimputacion`, dry-run por defecto, con llave de escritura propia.

- **Petición:** `database`, `cod_obra`, `referencia_externa` (prefijo `RALM-`; a `dca.synckey`; idempotencia como
  en F-009), `su_referencia` (a `dca.entref`), `usu`, `empide?`, `commit?` y `movimientos[1..N]` =
  `{dcapro_ide, cantidad (> 0), partida}`.
- **Lo que se pide que valide, dentro de la transacción:** el origen es una `dcapro` de un `tip` 14 de esa obra con
  `paride` 0 y `can` > 0; todos los orígenes son del mismo proveedor; `cantidad` ≤ `can` + Σ salidas previas
  (`refent` = `S<ide>`); la partida es una hoja de la obra.
- **Lo que se pide que escriba:** un `con` 14 + `dca` (identidad del proveedor del albarán de origen, total 0, sin
  retención) y, por movimiento, las dos `dcapro` de §3 copiando del origen todo salvo `can`, `paride` y `refent`
  (`S<ide>` la salida, `E<ide>` la entrada); `mov` y `log` como los deja la UI en un `IMPUT` manual; nada en
  `ctrprodes`, `ctrpro` ni `ctr`.
- **Respuesta:** como F-009 (`estado` `previsto` | `creado` | `idempotente`, `con_ide`, `cod`, `totales`, `lineas`,
  `avisos`) y 400 con código. Códigos orientativos: `origen_no_encontrado`, `origen_no_es_almacen`,
  `proveedores_distintos`, `cantidad_supera_pendiente`, `partida_no_encontrada`, `referencia_en_conflicto`.
- **Garantía que importa:** el tope de pendiente lo hace cumplir sigrid-api bajo su cerrojo; lo de sv4 (R13, R20)
  es ayuda al usuario, no la última defensa.

## 7. SQL

### 7.1. Lectura de Sigrid (sv4, `sql/read`; consumo nuevo)

Orientativa: columnas de `azure-apps/sigrid_tablas.md`; T1 la mide y fija la forma final. La obra se resuelve a
`ide` como en `SQL_PARTIDAS_POR_OBRA`. Devuelve entradas y salidas; el neto se hace en Python (R3).

```sql
SELECT dp.ide, dp.docide, c.cod, c.fec, c.est, d.entcif, d.entres, d.entref, d.synckey,
       dp.pos, pc.cod AS producto, dp.res, dp.unimed, dp.can, dp.pre, dp.refent
FROM dbo.dcapro dp
JOIN dbo.con c  ON c.ide = dp.docide AND c.tip = 14 AND c.cod LIKE 'AC%'
JOIN dbo.dca d  ON d.ide = dp.docide
LEFT JOIN dbo.con pc ON pc.ide = dp.proide
WHERE dp.obride = ? AND dp.paride = 0 AND dp.can <> 0 AND c.fec >= ?
ORDER BY c.fec DESC, dp.ide DESC
```

### 7.2. DDL en la BBDD `albaranes` (dueño: sv3, inline en `phase2_ddl.py`, idempotente)

`CREATE TABLE IF NOT EXISTS almacen_envios`: `envio_id VARCHAR(36) PRIMARY KEY`, `lote_id VARCHAR(36) NOT NULL`,
`obra_codigo VARCHAR(24) NOT NULL`, `proveedor_cif VARCHAR(24)`, `proveedor_nombre VARCHAR(128)`,
`estado VARCHAR(24) NOT NULL`, `modo VARCHAR(12)`, `movimientos_json TEXT NOT NULL`, `solicitado_por VARCHAR(255)`,
`sigrid_con_ide INTEGER`, `sigrid_cod VARCHAR(24)`, `motivos_json TEXT`, `avisos_json TEXT`, `peticion_json TEXT`,
`respuesta_json TEXT`, `historial_json TEXT`, `intentos INTEGER NOT NULL DEFAULT 0`,
`ultimo_intento_at_utc VARCHAR(64)`, `creado_at_utc VARCHAR(64) NOT NULL`, `actualizado_at_utc VARCHAR(64)`.
`CREATE INDEX IF NOT EXISTS ix_almacen_envios_obra_estado ON almacen_envios (obra_codigo, estado)`. Sin FK al
merge. `movimientos_json` = lista de `{dcapro_ide, albaran_cod, descripcion, unidad, cantidad, partida}`.

## 8. Configuración

| Variable | Servicio | Defecto | Qué hace |
|---|---|---|---|
| `ALMACEN_ENVIO_ENABLED` | sv4 | `false` | Pinta «Enviar» y abre `POST /api/almacen/envios` (R16) |
| `ALMACEN_ENVIO_COMMIT` | sv9 | `false` | Graba de verdad; la activa el humano, aparte de `ALTA_SIGRID_COMMIT` (R28) |
| `ALMACEN_DESDE` | sv4 | vacía | Fecha mínima de los documentos leídos (R10) |
| `ALMACEN_CACHE_S` | sv4 | `60` | Vida de la caché por obra (R9) |
| `ALMACEN_MAX_MOVIMIENTOS` | sv4 | `100` | Tope de movimientos por confirmación (R13) |
| `ALMACEN_USUARIOS` | sv4 | vacía | Lista de UPN autorizados; vacía = todos (R22) |

En local `ALMACEN_ENVIO_COMMIT` no se pone nunca (como `ALTA_SIGRID_COMMIT`). Despliegue de la fase B: comun ⇒ sv3
(tabla) ⇒ sv9 ⇒ sv4, y `ALMACEN_ENVIO_ENABLED` al final (un sv9 antiguo manda `reimputar` a *poison*).

## 9. Riesgos

- **Dependencia externa**: sin el endpoint de sigrid-api no hay fase B. La fase A no depende de nada nuevo.
- **Pendiente desfasado**: la caché de 60 s y un albarán editado a mano en Sigrid pueden enseñar un pendiente
  viejo. Mitiga: lectura sin caché al validar (R13), cerrojo por obra (R17) y el tope dentro de sigrid-api (§6).
- **Rendimiento de §7.1**: `dcapro` supera el millón de filas y el diccionario no declara índice por `obride`. T1
  lo mide; si no baja de unos segundos, se entra por `dca.obride` (cabecera) y se filtra la línea, o se usa D2 = (b).
- **Mover la resolución de usuario** (`resolucion_usuario.py`) toca código en real de sv9: es un traslado sin
  cambio de comportamiento, cubierto por los tests de F-053 v8 y F-069 sin modificarlos (R32).
- **Seguimiento de coste**: los albaranes de reimputación de la app aparecerán en el datamart como un AC más, con
  referencia `IMPUT…` como los manuales. Antes de la primera real conviene confirmar con quien lleva el seguimiento
  que el coste por partida los recoge igual (T26).
- **Salidas ajenas** no casadas (D8): una línea reimputada a mano seguirá apareciendo con su pendiente entero. Son
  pocas (17 documentos en 2026) y se enseñan al lado.

## 10. Frontera

**¿Cruza la frontera del proyecto? Sí.**
- **Consumo nuevo de sigrid-api, lectura** (fase A): la consulta de §7.1 por `sql/read` desde sv4. Se actualiza
  `azure-apps/albaranes.md` (lo que consumimos); la tabla de consumidores de `sigrid_api.md` es de sigrid-api: se
  le propone.
- **Endpoint nuevo en sigrid-api, escritura** (fase B): no es nuestro; se propone y se coordina con su sesión
  (§6, D4). `azure-apps/albaranes.md` §10 gana el consumo cuando exista.
- **Tabla nueva `almacen_envios`** en la BBDD `albaranes` del PostgreSQL compartido: es de este proyecto y no toca
  nada a nivel de servidor. Va a `azure-apps/albaranes.md`.
- **Variables de §8** y el `accion` nuevo de `MensajeFeedback` (cola `q-feedback`, interna): `albaranes.md`, en
  commit aparte en `azure-apps` (protocolo de `CLAUDE.md`).

## 11. Fuera de alcance

Existencias reales, inventario y stock mínimo; traspasos entre obras; reimputar de partida a partida (el grueso de
los `IMPUT` manuales: feature aparte); devolver de partida a almacén desde la app (D6); casar las salidas hechas a
mano (D8); lo que aún no está dado de alta en Sigrid (se cambia en la ficha, como hoy); proformas; borrar o editar
albaranes en Sigrid.

## 12. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Cómo se reimputa en Sigrid | (a) albarán de reimputación nuevo, a cero, como los `IMPUT` manuales; (b) cambiar la partida de la línea original, partiéndola en los parciales; (c) desglose `dcapropar` | (a) || (a), humano 2026-12-12 |
| D2 Qué enseña la ventana | (a) todo lo que Sigrid tiene sin partida en la obra, lo diera de alta la app o no, sin límite de fecha (`ALMACEN_DESDE` vacía); (b) solo lo que dio de alta la app | (a) || (a), humano 2026-12-12 |
| D3 Dónde vive | (a) sv4 (ventana) + sv9 (escritura) + sv3 (tabla) + comun; (b) servicio nuevo en este monorepo; (c) proyecto aparte | (a) || (a), humano 2026-12-12 |
| D4 Con qué se escribe | (a) endpoint de dominio nuevo en sigrid-api, propuesto y coordinado con su sesión (§6); (b) reutilizar `sigrid/albaran` abriendo su lista blanca de productos | (a) || (a), humano 2026-12-12 |
| D5 Quién puede enviar | (a) cualquier usuario de sv4, como aprobar (lista `ALMACEN_USUARIOS` vacía); (b) lista cerrada desde el primer día | (a) || (a), humano 2026-12-12 |
| D6 Deshacer un envío | (a) anulando en Sigrid el albarán de reimputación: la ventana lo refleja sola; (b) botón «devolver a almacén» (albarán inverso) en esta feature; (c) pedir borrado a sigrid-api | (a) || (a), humano 2026-12-12 |
| D7 Proveedor y referencia del albarán | (a) un albarán por proveedor de origen, referencia `IMPUT-A<aammdd>-<n>`; (b) uno solo con el proveedor genérico | (a) || (a), humano 2026-12-12 |
| D8 Salidas hechas a mano en Sigrid | (a) se enseñan aparte y no restan; (b) se restan por producto y precio, las más antiguas primero | (a) || (a), humano 2026-12-12 |
| D9 Entrega | (a) dos features: F-092 = fase A (ventana y previa, sin escribir) y una nueva para la fase B, que arranca con el contrato de sigrid-api acordado; (b) una sola, `blocked` entre fases | (a) || (a), humano 2026-12-12 |
