# F-132 · Proveedor sin CIF por historial de albaranes y facturas — diseño

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: (1) **dinero**: el CIF que deduce
sv3 decide el proveedor del alta en Sigrid que hace sv9 (`services/albaranes-alta-sigrid/`), que se contabiliza;
(2) **escribe en lo compartido**: `albaran_documents_merge` en `psql-albaranes-rs9k2`.

Solo **sv3-persistencia**. Sin DDL, sin `ruesma_comun`, sin cambios en mensajes ni en lo que sv3 expone.
Despliegue: solo sv3.

## 1. Diagnóstico (código de `dev` `89961b7`)

`application/services/header_resolver_service.py`, `_resolve_proveedor` (l. 376–456):
- Paso 1, `_resolver_por_obra_y_familia` (l. 923–1097): atajo `elegir_por_nombre` entre los de la obra. Si no
  elige, el paso por puntos (`round(4·similitud) + 3·familias comunes − 2`) decide con ≥ 3 y margen 2 **aunque
  se haya leído un nombre que no casa con nadie**: «TENAZA FERRALLA» da 3 puntos de acero a un proveedor de
  similitud 0 y gana. Es el fallo de la 0716.
- Paso 2 (l. 430–456): `search_proveedores` (contratos de la empresa 1, sin fecha, 3.543 filas) y
  `elegir_por_nombre`. Dos fichas de `prv` con la misma razón social empatan a 1,00 y no se elige.
- Tras un empate en el paso 1 el paso 2 corre igual (O1 de F-080).
- Canonización: con CIF fijado, `ContratoEnrichmentService` escribe `prv.raz` del contrato en
  `proveedor_nombre` (`sqlalchemy_albaran_repository.py` l. 1941, `update_merge_proveedor_nombre`). En la 0716
  borró el nombre leído porque el CIF era el de la familia (D6).

Tablas (`azure-apps/sigrid_tablas.md`): `dca` (albarán de compra) y `dcf` (factura de compra) son
«Propiedades de con» (`con.ide = dca.ide`, empresa en `con.emp`), con `entide` (→ `prv.ide`, como `ctr.entide`
hoy), `obride` (→ `obr`) y `fecdoc` («Entero tipo fecha», `AAAAMMDD`: `scripts/extraer_lineas_proveedor_anio.py`
saca el año con `fecdoc / 10000`; T3 lo confirma). Sus líneas `dcapro` y `dcfpro` llevan `docide` y su propio
`obride`.

## 2. La cadena nueva (camino sin CIF)

```
nombre utilizable?  no → paso 1 si hay obra (familia como hoy, R11) y fin
                    sí → paso 1 (obra, contratos)   elige → fin · empate → fin (R11 F-073/F-080)
                         paso 2 (obra, actividad)   elige → fin · empate → revisión (R6) y fin
                         paso 3 (2 años, actividad) elige → fin · empate → revisión (R6) y fin
                         nadie → sin CIF (queda la nota «no deducible» del paso 1, si la hubo)
```

Dentro del paso 1, tras «nadie llega al umbral» con nombre utilizable, ya no se corre el paso por puntos para
elegir (R9): se deja la nota «no deducible» con el top-N por puntos de hoy (la familia ordena, no elige) y se
devuelve `None`. El paso por puntos solo decide tras un empate (F-080, sin cambios) o sin nombre (R11).

## 3. Ficheros a modificar

**`services/albaranes-persistencia/domain/ports/header_resolver_ports.py`** — `ProveedorReverseLookupClient`
gana (docstring del módulo: una línea de F-132):
```python
def fetch_proveedores_con_actividad_en_obra(self, *, codigo_obra: str) -> list[tuple[str | None, str | None]]: ...
def fetch_proveedores_con_actividad(self, *, desde: date) -> list[tuple[str | None, str | None]]: ...
```
`search_proveedores` se queda en el puerto (lo usa `HeaderGroundingService`).

**`services/albaranes-persistencia/application/services/header_resolver_service.py`** (application):
- Constante `_ANIOS_ACTIVIDAD = 2` y función pura `_restar_anios(hoy: date, anios: int) -> date` (29-feb ⇒ 28-feb).
- Constructor: `hoy: Callable[[], date] = date.today` (R15). Sin variable de entorno.
- Clase pequeña `_RastroPaso1` (`__slots__ = ("empate",)`, `empate = False`) y parámetro opcional
  `rastro: _RastroPaso1 | None = None` en `_resolver_por_obra_y_familia`. La firma y el retorno `(cif, origen)` no
  cambian: unos 25 asserts de F-052/F-073/F-080 comparan esa tupla (alternativa descartada en §6).
- `_resolver_por_obra_y_familia`, tras el atajo sin elección:
  - `eleccion.empatados` ⇒ `rastro.empate = True` y el bloque de F-080 tal cual.
  - si no, `palabras_razon_social(proveedor_nombre)` no vacío ⇒ log
    `"%s proveedor NO deducido por familia+obra: se leyó el nombre %r y nadie llega al umbral; la familia no elige
    contra un nombre leído (F-132) obra=%s"`, la nota «no deducible» de hoy (mismo texto, top-N por puntos) y
    `return None, "deterministic"`.
  - si no (sin nombre utilizable), el paso por puntos de hoy, intacto.
- `_resolve_proveedor`, bloque tras el paso 1 (sustituye l. 430–456):
  ```python
  if rastro.empate or not palabras_razon_social(proveedor_nombre):
      return None, "deterministic"
  if obra_codigo_efectiva:
      cif, empate = self._elegir_en_lista(..., cargar=lambda: cliente.fetch_proveedores_con_actividad_en_obra(
          codigo_obra=obra_codigo_efectiva), donde=f"con actividad en la obra {obra}",
          ambito=f"con albaranes o facturas en la obra {obra}")
      if cif or empate: return cif, "deterministic"
  desde = _restar_anios(self._hoy(), _ANIOS_ACTIVIDAD)
  cif, _ = self._elegir_en_lista(..., cargar=lambda: cliente.fetch_proveedores_con_actividad(desde=desde),
      donde=f"con actividad desde {desde.isoformat()}",
      ambito=f"con albaranes o facturas desde el {desde:%d/%m/%Y}")
  return cif, "deterministic"
  ```
- Método nuevo `_elegir_en_lista(self, *, proveedor_nombre, cargar, donde, ambito, merge_document_id) ->
  tuple[str | None, bool]`: `cargar()` en `try` (cualquier `Exception`, incluida `SigridRespuestaTruncada` y
  `AttributeError` de un doble viejo: `logger.exception` con `donde` y `(None, False)`); filtra `_no_es_propio`;
  `elegir_por_nombre`; `_log_eleccion(eleccion, donde=donde)`. Elegido ⇒ `_remove_nota_proveedor_safely` y
  `(cif, False)`. Empate ⇒ `_marcar_revision_safely(motivo=MOTIVO_PROVEEDOR_NOMBRE_AMBIGUO,
  nota=self._nota_empate_lista(eleccion, proveedor_nombre, ambito))` y `(None, True)`. Nadie ⇒ `(None, False)`.
- `_nota_empate_lista`: el texto de R6, `eleccion.empatados[: nota_max_candidatos]` (ya vienen en orden
  `(-similitud, cif)`), `"CIF — nombre"` separados por `"; "`, nombre `'?'` si falta.
- Docstring de la clase: pasos 1–3 nuevos y «la familia nunca elige contra un nombre leído (F-132)».

**`services/albaranes-persistencia/infrastructure/sigrid/sigrid_api_contrato_client.py`** (infrastructure):
- Constantes SQL (texto a confirmar por T3; parámetros solo `?`):
  ```sql
  -- _SQL_PROVEEDORES_ACTIVIDAD_OBRA (1 parámetro: código de obra)
  WITH obra AS (SELECT obr.ide FROM obr JOIN con ON con.ide = obr.ide WHERE con.cod = ?),
  ent AS (
      SELECT d.entide FROM dca d JOIN con c ON c.ide = d.ide WHERE c.emp = 1 AND d.obride IN (SELECT ide FROM obra)
      UNION SELECT d.entide FROM dcapro l JOIN dca d ON d.ide = l.docide JOIN con c ON c.ide = d.ide
            WHERE c.emp = 1 AND l.obride IN (SELECT ide FROM obra)
      UNION SELECT d.entide FROM dcf d JOIN con c ON c.ide = d.ide WHERE c.emp = 1 AND d.obride IN (SELECT ide FROM obra)
      UNION SELECT d.entide FROM dcfpro l JOIN dcf d ON d.ide = l.docide JOIN con c ON c.ide = d.ide
            WHERE c.emp = 1 AND l.obride IN (SELECT ide FROM obra))
  SELECT DISTINCT prv.cif AS cif, prv.raz AS nombre FROM ent JOIN prv ON prv.ide = ent.entide
  WHERE prv.cif IS NOT NULL ORDER BY prv.cif, prv.raz
  -- _SQL_PROVEEDORES_ACTIVIDAD_DESDE (2 parámetros: desde AAAAMMDD, dos veces)
  WITH ent AS (
      SELECT d.entide FROM dca d JOIN con c ON c.ide = d.ide WHERE c.emp = 1 AND d.fecdoc >= ?
      UNION SELECT d.entide FROM dcf d JOIN con c ON c.ide = d.ide WHERE c.emp = 1 AND d.fecdoc >= ?)
  SELECT DISTINCT prv.cif AS cif, prv.raz AS nombre FROM ent JOIN prv ON prv.ide = ent.entide
  WHERE prv.cif IS NOT NULL ORDER BY prv.cif, prv.raz
  ```
- `fetch_proveedores_con_actividad_en_obra(*, codigo_obra)` y `fetch_proveedores_con_actividad(*, desde)`: las
  dos con `_post_sql_read_paginado` (`pagina=PAGINA_MAXIMA`, `NO_TOLERA`, etiquetas
  `proveedores_actividad_obra_<obra>` y `proveedores_actividad_desde_<aaaammdd>`), salida `(cif, nombre)` como
  `search_proveedores` (filas sin CIF fuera). Obra vacía ⇒ `[]` sin petición.
- Caché del paso 3 (R16), en el propio cliente (es un detalle del adaptador): constructor gana
  `actividad_ttl_s: float = 21600.0` y `reloj: Callable[[], float] = time.monotonic`; estado
  `_actividad: tuple[date, float, list] | None` protegido por un `threading.Lock` (la API sirve en hilos). Acierto
  si misma `desde` y `reloj() − t < ttl`; si no, consulta y guarda. Fallo con lista guardada (aunque sea de otra
  `desde`) ⇒ `logger.warning` con su `desde` y su edad, y la devuelve; sin lista ⇒ relanza. `ttl = 0` ⇒ nunca
  guarda. Devuelve siempre una copia.

**`services/albaranes-persistencia/config/settings.py`** — `sigrid_proveedores_actividad_ttl_s: float =
Field(21600.0, alias="SIGRID_PROVEEDORES_ACTIVIDAD_TTL_S")`, junto a `sigrid_api_timeout_s`, con el estilo de
hoy.

**`interface_adapters/composition.py`** (l. ~104) y **`interface_adapters/api/app.py`** (l. ~160): pasan
`actividad_ttl_s=settings.sigrid_proveedores_actividad_ttl_s` al `SigridApiContratoClient`. El comentario de
`app.py` l. 171 deja de citar `search_proveedores`.

**Documentación:** `docs/ARCHITECTURE.md` regla 24 (cadena, familia, empate en pasos 2–3) y el bloque «Sigrid
(ERP)» de acceso a datos (sv3 lee `dca`/`dcapro`/`dcf`/`dcfpro`, caché); `services/albaranes-persistencia/sv3.md`
§7.4 (fila de la variable); `azure-apps/albaranes.md` §8 (viñeta: qué lee sv3, `NO_TOLERA`, caché, medición de
T3), en commit aparte en `azure-apps` según `CLAUDE.md`.

## 4. Ficheros a crear

- `services/albaranes-persistencia/tests/test_f132_cliente_actividad.py`: R13–R16 con `httpx.MockTransport` (patrón
  `test_f052_paginacion_cliente.py`): SQL con las cuatro tablas, parámetros, etiqueta, `max_rows`, truncado ⇒
  `SigridRespuestaTruncada`, caché (acierto, TTL vencido, otra `desde`, fallo con y sin lista, TTL 0) con reloj
  falso.
- `services/albaranes-persistencia/tests/test_f132_cadena_proveedor.py`: R1–R12, R15, R17–R19 con dobles en
  memoria (cliente con las tres listas y contador de llamadas por método; repo `_RepoConLineas` de
  `test_f073_eleccion`, sin tocarlo). Nombres y CIF ficticios. Incluye el caso 0716 (R18) y su control.
- `services/albaranes-persistencia/scripts/medir_f132_actividad.py`: R21. Lee `SIGRID_API_*` como `config/settings.py`,
  construye `SigridApiContratoClient` con el `SIGRID_API_TIMEOUT_S` de producción (o `--timeout`) y, para cada
  `--obra`, mide (`time.perf_counter`) la lista del paso 1, la del paso 2 y la variante **solo cabecera** del paso 2
  (SQL propia del script, para D4); después la del paso 3 (una vez, y otra para ver la caché) y `MAX(fecdoc)` de
  `dca` y `dcf` (formato). Con `--nombre`, imprime por paso: elegido (CIF), empate (CIF de los empatados) o nadie.
  Solo consola; no imprime listas enteras ni escribe ficheros. Una prueba de humo con cliente falso en
  `test_f132_cliente_actividad.py`.

## 5. Ficheros que NO se tocan

`similitud_proveedor.py`, `familia_detector.py`, `_red_proveedor_por_cif`, `_candidato_claro`,
`_descartar_cif_propio`, `_resolve_obra`, `_nota_empate_nombre`, constantes de puntos;
`header_grounding_service.py`, `search_proveedores`, `fetch_proveedores_por_obra`;
`contrato_enrichment_service.py`, `contrato_refetch_service.py` y `update_merge_proveedor_nombre` (D6);
`domain/models/header_resolution_models.py` (el motivo ya existe); sv4 (lee el origen y el motivo, que no
cambian), sv9, `ruesma_comun`, `infra/` (la variable nueva tiene defecto en código).

## 6. Riesgos y decisiones de diseño

- **Tiempo del paso 3.** Recorre las cabeceras de 2 años de `dca` y `dcf`. Si T3 mide > 20 s (el
  `SIGRID_API_TIMEOUT_S` es 30 s y el balanceador corta a 230 s), **PARAR** y volver a proponer. Con caché es una
  consulta cada 6 h por proceso (API y worker de sv3).
- **Carga en sigrid-api.** El paso 2 es una consulta por albarán sin CIF con nombre que no casa en el paso 1; T3
  mide su tiempo en las obras grandes. Si pasa de 5 s, se propone cachearla también (D5 b).
- **Retorno de `_resolver_por_obra_y_familia`.** Alternativa descartada: devolver una terna `(cif, origen,
  empate)`; obliga a reescribir unos 25 asserts de F-052/F-073/F-080 sin cambio de comportamiento. El `rastro`
  opcional deja esos tests intactos y no guarda estado en el servicio (compartido entre hilos en la API).
- **Más revisión, menos error.** Los albaranes con nombre leído que hoy deducía la familia sin parecido de nombre
  pasan a paso 2–3 o se quedan sin CIF con la nota de hoy. Es el efecto buscado: un CIF equivocado con su contrato
  es peor que un hueco visible.
- **Fichas sin `fecbaj`.** El paso 3 no filtra bajas: actividad en 2 años ya implica ficha en uso. T3 lo observa.
- **Mutantes previsibles**: el corte por empate (`return` ⇒ seguir), la guarda de nombre utilizable, el filtro de
  propios en los pasos 2–3, `>=`/`<` del TTL, el 29 de febrero, el orden de los pasos. Los matan R1, R5, R9,
  R12, R15 y R16.
- **Origen `deterministic`** para los pasos 2 y 3, como el global de hoy (sv4 lo puntúa igual): sin columna ni
  valor nuevo (`proveedor_cif_origen` es `VARCHAR(24)`).

## 7. Tests existentes que cambian (lista cerrada, R20)

- `test_f080_r10_sin_empate_porque_nadie_llega_el_ajeno_sigue_pudiendo_ganar` (leído «ZZZZ», gana ARIDOS por
  familia): pasa a `(None, "deterministic")` con la nota «no deducible». Es el fallo de la 0716. Se renombra
  `test_f080_r10_…_con_nombre_leido_no_se_deduce_f132`.
- Con D3 = (a): `test_f073_r14_paso2_en_empate_no_elige_ni_deja_nota_ni_motivo` y
  `test_f073_r14_la_nota_del_paso1_sobrevive_al_empate_global` pasan a revisión con la nota de R6 (paso 3).
- Solo de doble (`search_proveedores` ⇒ `fetch_proveedores_con_actividad`, mismas expectativas): los
  `test_f073_r9_paso2_*`, `test_f073_r12_paso2_*`, `test_f073_r14_paso2_*` restantes (incluido el de 3.543),
  `test_f063_r9_candidato_paso2_*`, `test_f052_r6_familia_error_xml_degrada_al_fallback_global_por_nombre` y los de
  `test_f002_red_proveedor.py` que lleguen al camino sin CIF.
- Cualquier otro cambio de expectativa que salga en la fase RED de T5 es una desviación: se para y se reporta.

## 8. Frontera

**¿Cruza la frontera del proyecto? Sí.** sv3 empieza a leer de Sigrid, por `sigrid-api` `POST /api/sql/read` y
solo lectura, las tablas `dca`, `dcapro`, `dcf`, `dcfpro` y `obr` (hoy solo `ctr`, `ctrpro`, `con`, `prv`, `pro`,
`obrparpar` y documentos). No cambia ningún endpoint, mensaje ni tabla propia. Se actualiza
`azure-apps/albaranes.md` §8 (dueño: este proyecto). `azure-apps/sigrid_api.md` no se toca (es de sigrid-api): el
contrato de `sql/read` no cambia.

## 9. Coordinación

F-128 (`in_progress`, worktree `../albaranes-F-128`, sv9/sv4) puede tocar `docs/ARCHITECTURE.md` y
`azure-apps/albaranes.md` en otras secciones: conflicto textual posible y trivial. No toca sv3.

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · Cuándo puede elegir la familia | (a) solo tras un empate por nombre en el paso 1 (F-080) y cuando no se leyó nombre utilizable; (b) solo tras un empate: sin nombre, a revisión con candidatos; (c) también con nombre, pero tras fallar los pasos 2 y 3 | (a) || (a) · humano 2026-12-04 |
| D2 · Un empate corta la cadena | (a) sí, en cualquier paso (cierra O1 de F-080); (b) no: el empate del paso 1 deja seguir a los pasos 2–3, como hoy el global | (a) || (a) · humano 2026-12-04 |
| D3 · Empate en los pasos 2 o 3 | (a) revisión con `proveedor_nombre_ambiguo` y la nota de R6 (sustituye a la «no deducible»); (b) solo log, como el global de hoy | (a) || (a) · humano 2026-12-04 |
| D4 · Obra en el paso 2 | (a) `obride` de cabecera o de línea (R13); (b) solo cabecera, más barato. T3 compara las dos | (a), salvo que T3 dé las mismas filas y (b) sea mucho más rápida || (a) · humano 2026-12-04 |
| D5 · Caché | (a) solo la lista del paso 3, 6 h por proceso, la anterior si falla; (b) también el paso 2 por obra; (c) sin caché | (a) || (a) · humano 2026-12-04 |
| D6 · Canonización del nombre | (a) sin cambios: con D1 la familia ya no elige contra un nombre leído, y el literal sigue en las tablas raw; (b) no canonizar si el origen es `det_familia_obra` | (a) || (a) · humano 2026-12-04 |
| D7 · «Nombre leído» | (a) con al menos una palabra significativa (`palabras_razon_social`); (b) texto no vacío («S.A.» bloquearía la familia) | (a) || (a) · humano 2026-12-04 |
| D8 · Ventana de 2 años | (a) desde hoy (cacheable); (b) desde la fecha del albarán (una consulta por albarán) | (a) || (a) · humano 2026-12-04 |
