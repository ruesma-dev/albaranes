# F-142 · Alias de proveedor en la búsqueda del contrato — diseño

**Rigor: `critico`.** Disparador 1 (dinero que se contabiliza): el CIF del merge que escribe sv3
(`contrato_enrichment_service.py`) es el `cif_proveedor` con el que sv9 registra el albarán en Sigrid
(`validador_alta.py:450`) y decide con qué contrato se valora. Disparador 2 (escribe en producción): sv3 reescribe el
proveedor del merge sin intervención humana y se crea una tabla nueva en la BBDD `albaranes`.

**Servicios:** comun (regla pura), sv3-persistencia (búsqueda, tabla, repositorio), sv4-front (alta y baja de alias).
sv9, sv5, sv6, sv2 y sigrid-api no cambian. Despliegue: sv3 → sv4 (§9).

## 1. Diagnóstico con datos (2026-12-15, solo lectura, sin precios)

| Medida | Resultado |
|---|---|
| `41880aae` (60720) y `a58117c9`, `5dc24808`, `e818ce32` (60724/27/30), obra 0711 | La IA leyó en los 4 «HORMIGONES Y ARIDOS CORREDOR S.L.» `B83814855` (fila cruda y `raw_extraction_json`) |
| Búsqueda inicial de `41880aae` (log sv3, 12:45 UTC) | `CACHE MISS obra=0711 cif=B83814855`, Sigrid 0 contratos ⇒ sin contrato |
| Cambio a mano (undo_log, 14:15:02 UTC) | `B83814855` ⇒ `B84200617` («HORMIGONES DEL CORREDOR, S.L.»); sv3 encuentra `CTSU26/0085` y lo auto-selecciona |
| Pares (CIF leído ⇒ CIF del merge con contrato) en todo el histórico | `B83814855 ⇒ B84200617`: **15 albaranes**, 1 obra, todos aprobados. El resto de pares son lecturas erróneas de un CIF (terreno de F-062), no empresas del grupo |
| Datamart (`maestro.proveedores_obra`) | `B83814855` tiene contratos propios en 0502, 0510 y 0624; `B84200617` en 0660 y 0711 |
| Vínculo en Sigrid | `prv.prvasoide` («Proveedor asociado», `sigrid_tablas.md`) existe pero el datamart no lo expone: sin verificar (T0, D2) |
| ALCASUM (`c0f839df`, 2026-23308) | Ferretería, sin relación con el caso; descartado |
| Cambios de proveedor a mano (P1, líder: CIF anterior en `undo_log` frente al CIF del merge) | 5 pares en 19 albaranes: Corredor 15 (0711); MAQUINAS OPEIN `B76274075` ⇒ FERRETERIA Y MAQUINARIA `A28733558` 1 y MONTAJES COMPLUTUM `B86696085` ⇒ la misma 1 (0716); ANFERSA `B18437421` ⇒ `B18487421` 1 y RONDÓN `B41066863` ⇒ `B41068883` 1, CIF mal leídos |

En `41880aae` la selección se perdió después por un «Guardar» de sv4: es F-144, aparte.

## 2. Pasos reales de la búsqueda y dónde entra el alias

Orden de `PersistAlbaranPipeline` (nuevo, duplicado y `reenrich_by_merge_id`): resolución de cabecera
(`HeaderResolverService`: CIF propio F-063, red por CIF F-062, sin CIF por obra+familia y global) → obra → guardas →
**contratos** (`ContratoEnrichmentService.enrich_merge_document`) → disparo de la valoración.

Dentro de `enrich_merge_document`, hoy: retirar la selección ajena (F-115) → validar CIF y obra (`sin_datos`) →
**Paso A** caché (`find_active_contrato(obra, cif, fecha)`, no con `force_refetch`) → **Paso B** Sigrid
(`fetch_contratos(cif, obra)`) → PDFs, `replace_contratos`, caché, auto-selección, PDF garantizado → sello.

Con F-142 (R5, corregido tras review 1): **A(leído) → B(leído) → A(alias₁…ₙ) → B(alias₁…ₙ)**; el leído siempre gana. El alias no entra en la resolución de cabecera:
allí solo se elige un CIF cuando falta o no existe en `prv`, y en el caso real el leído existe (D8).

## 3. Ficheros

**A crear**
- `services/albaranes-comun/ruesma_comun/proveedores/alias.py`: `par_canonico`, `validar_par`, `alias_de` (R1–R3).
- `services/albaranes-persistencia/domain/ports/proveedor_alias_port.py`: `ProveedorAliasPort` (Protocol).
- `services/albaranes-persistencia/infrastructure/database/sqlalchemy_proveedor_alias_repository.py` (R19).
- `services/albaranes-front/infrastructure/database/proveedor_alias_repository.py`: SQL `text()` sobre la tabla, sin ORM
  (sv4 no la crea; como `albaran_altas_sigrid`).
- `services/albaranes-front/application/services/proveedor_alias_service.py`: validación, Sigrid y sugerencias.
- `services/albaranes-front/templates/alias.html`: la pestaña (§6).
- Tests: comun `tests/test_f142_alias.py`; sv3 `tests/test_f142_caracterizacion.py`, `tests/test_f142_alias_busqueda.py`,
  `tests/test_f142_repositorio.py`; sv4 `tests/test_f142_alias_pagina.py`.

**A modificar**
- `ruesma_comun/proveedores/__init__.py` (exporta), `ruesma_comun/proveedores/identificador.py` (recibe
  `distancia_edicion`, R27) y `pyproject.toml` de comun (versión menor siguiente). sv3
  `application/services/similitud_proveedor.py`: `from ruesma_comun.proveedores import distancia_edicion` (reexporta).
- sv3 `application/services/contrato_enrichment_service.py` (§5), `domain/ports/contrato_merge_repository_port.py`
  (`aplicar_alias_proveedor`), `domain/models/header_resolution_models.py` (`MOTIVO_PROVEEDOR_ALIAS =
  "proveedor_alias:"`, `NOTA_PROVEEDOR_ALIAS_PREFIJO = "[ALIAS] Proveedor"`, `NOTA_ALIAS_AMBIGUO_PREFIJO = "[AVISO]
  Alias"`), `infrastructure/database/sqlalchemy_albaran_repository.py` (`aplicar_alias_proveedor`;
  `depurar_motivos_proveedor` reconoce `proveedor_alias:`), `infrastructure/database/phase2_ddl.py` (DDL y semilla, R18, §7),
  `infrastructure/database/schema_contribution.py` (docstring: tabla nueva), `interface_adapters/composition.py` y
  `interface_adapters/api/app.py` (inyección, R17).
- sv4 `interface_adapters/web/app.py` (3 rutas, §6), `templates/base.html` (entrada «Alias» del menú),
  `config/settings.py` (`ALIAS_SUGERENCIA_MIN`, entero ≥ 2, defecto 3).
- `docs/ARCHITECTURE.md`: regla 30 nueva (alias de proveedor) y `albaran_documents_merge.proveedor_cif_origen` admite
  `alias`. `azure-apps/albaranes.md`: §2 (mapa) y §18 nueva (§8).

**NO se tocan:** `header_resolver_service.py` (lo reescribe F-132), `contrato_refetch_service.py` (llama al servicio y
hereda el alias), `persist_albaran_pipeline.py` (lo toca F-133), `ruesma_comun/contratos/pertenencia.py` (con D1 = a el
CIF del merge ya es el del contrato), sv9, `domain/services/confianza.py` de sv4 (un origen desconocido puntúa como
fiable, §7), el combo de proveedor de la ficha (`document_detail.html`, D7), `review_repository.py` de sv4.

## 4. El proveedor del albarán cuando el contrato sale por el alias (D1)

sv9 manda `cif_proveedor = normalizar_cif(merge.proveedor_cif)` y `cod_contrato` (`validador_alta.py:450`).
sigrid-api localiza el contrato por `con.tip 44 + cod + obra + entcif` y, si no casa, responde `contrato_no_encontrado`
⇒ `no_admitido` (`sigrid-api/specs/F-009-alta-albaran-compra/contrato_albaranes.md` §4, línea 466); con contrato, la
identidad (`ent*`) del albarán en Sigrid sale del contrato (`azure-apps/sigrid_api.md`, F-015). Además
`contrato_es_del_albaran` (F-115) compara el CIF del contrato con el del merge en sv3 (retira la selección como ajena)
y en sv4 (la ficha no lista el contrato; el PUT la quita). Conservar el leído (D1 = b) rompe las tres cosas; cambiar
el proveedor al del contrato (D1 = a) las deja como están, y es lo que dice administración: «facturan a HORMIGONES
DEL CORREDOR». Lo leído queda en el motivo, la nota y la fila cruda.

## 5. Clases y funciones

**comun · `ruesma_comun/proveedores/alias.py`** (domain, puro)
- `par_canonico(cif_a: str | None, cif_b: str | None) -> tuple[str, str]` (normaliza; menor primero).
- `validar_par(cif_a, cif_b, *, cifs_propios: frozenset[str] | None = None) -> str | None` (R2).
- `alias_de(cif: str | None, pares: Iterable[tuple[str, str]], *, cifs_propios=None) -> list[str]` (R3).

**sv3 · `ProveedorAliasPort`** (domain/ports): `alias_de(cif: str) -> list[str]`.
**sv3 · `SqlAlchemyProveedorAliasRepository`** (infrastructure): `SELECT cif, cif_alias FROM proveedor_alias WHERE
cif = :c OR cif_alias = :c` con `:c` normalizado; devuelve `ruesma_comun.proveedores.alias.alias_de(c, filas)`.

**sv3 · `ContratoEnrichmentService`** (application). Constructor: `alias: ProveedorAliasPort | None = None`.
- `_cifs_alias(doc, cif_leido) -> list[str]`: `[]` sin puerto; excepción ⇒ `logger.exception` y `[]` (R12).
- `_leer_cache(doc, obra, cif) -> ContratoEnrichmentResult | None`: lo que hoy hace `_try_cache_hit` hasta decidir el
  hit (fecha, `find_active_contrato`, hit sin PDF ⇒ miss), **sin** escribir. `_try_cache_hit` pasa a ser
  `_leer_cache` + `replace_contratos` (misma conducta, R4).
- `_resolver_paso(paso, cifs_alias, consulta) -> tuple[str | None, resultado, list[str]]`: aplica `consulta` a cada
  alias y devuelve `(cif_efectivo, resultado, candidatos)`; con más de un alias con resultado, `cif_efectivo` = None y
  `candidatos` llenos (R11). Una excepción de Sigrid se propaga (R13).
- `enrich_merge_document`: paso A con el leído; si miss, paso B con el leído; si vacío, `cifs_alias =
  self._cifs_alias(...)`, `_resolver_paso("cache", ...)` y luego `_resolver_paso("sigrid", ...)`. Ambigüedad ⇒
  `_avisar_alias_ambiguo` + sello `ninguno` + `return 0`. Con alias ⇒ `_aplicar_alias_safely(doc, leido, efectivo,
  obra, nombre)` ANTES de `replace_contratos`, y desde ahí todas las variables que hoy usan `cif_clean`
  (`get_pdf_paths_for_codigos`, sello, logs) usan `cif_efectivo` (R7, R9). Sin alias aplicado, ni una línea de
  conducta distinta (R4, R6).
- `_aplicar_alias_safely`: llama a `repository.aplicar_alias_proveedor(document_id, cif=efectivo, nombre=...,
  motivo=f"proveedor_alias:{leido}>{efectivo}", nota=...)`; si falla, `logger.exception` y la búsqueda sigue como si
  el alias no hubiera dado nada (sello `ninguno` con el leído, sin contratos) para no dejar contratos de otro CIF en
  un merge que no cambió. Log `WARNING [contrato-enrichment] ALIAS leido=… efectivo=… paso=cache|sigrid obra=… doc=…`.
- Texto de la nota: `[ALIAS] Proveedor: leído {leído} ({nombre leído}) → {alias} ({razón social}). No tiene contrato
  en la obra {obra}; el contrato está a nombre de su alias. Si no es así, elige otro proveedor o quita el alias en
  «Proveedores».`

**sv3 · `SqlAlchemyAlbaranRepository.aplicar_alias_proveedor`** (infrastructure): como `aplicar_correccion_proveedor`
(F-062) pero con origen `alias` y sin tocar `review_required` (R8); nota con `NOTA_PROVEEDOR_ALIAS_PREFIJO`.
`depurar_motivos_proveedor`: `proveedor_alias:` se trata como `proveedor_cif_corregido:` (CIF tras el último `>`) y su
retirada devuelve además la marca para quitar la nota `[ALIAS] Proveedor` (R15). `retirar_motivos_proveedor` quita
las dos notas según lo retirado.

**sv4 · `ProveedorAliasService`** (application): `listar() -> list[ParAlias] | AvisoTabla`, `crear(cif_a, cif_b,
creado_por) -> str` (mensaje), `editar(viejo: tuple[str, str], cif_a, cif_b, creado_por) -> str` (R28),
`quitar(cif, cif_alias) -> str`. Para cada CIF usa
`sigrid_lookup_client.buscar_proveedores(texto=cif)` y exige un elemento con ese CIF normalizado (R21, R22). Tabla
inexistente: el repositorio captura `ProgrammingError`/`OperationalError` de esa tabla y devuelve el aviso (R24).
`sugerencias(n_min) -> list[Sugerencia]` (R25, R26), solo lectura: el repositorio lee `SELECT u.document_id,
u.payload, m.proveedor_cif, m.proveedor_nombre, m.obra_codigo FROM undo_log u JOIN albaran_documents_merge m ON m.id =
u.document_id WHERE u.action = 'guardar' AND m.is_active` (la consulta de P1 del líder, `scratchpad\f142\p1.py`); el
servicio saca `proveedor_cif`/`proveedor_nombre` de la instantánea `restore` del payload, agrupa (anterior ⇒ actual,
normalizados y distintos) por albaranes distintos, y filtra: ≥ `n_min`, sin alias existente en ningún orden, sin CIF
propio, `distancia_edicion` > 2. Orden: más albaranes primero. Sin `undo_log` (tabla aún no creada), lista vacía.

## 6. sv4: pestaña «Alias»

- `base.html`: `<a href="/alias">Alias</a>` tras «Proveedores» (D11).
- `GET /alias` (contexto: `alias`, `sugerencias`, `aviso_alias`, `message`), `POST /alias/crear` (form `cif`,
  `cif_alias`; lo usan el alta y el botón «Confirmar» de cada sugerencia, con los dos CIF ocultos) y `POST
  /alias/editar` (form `cif_viejo`, `cif_alias_viejo`, `cif`, `cif_alias`) y `POST /alias/quitar` (form `cif`,
  `cif_alias`) ⇒ 303 a `/alias?message=…`. Sin JavaScript nuevo: «Editar» abre en la fila un formulario con los dos
  CIF (un `<details>`).
- `templates/alias.html` (extiende `base.html`): una línea de explicación («Si el proveedor leído no tiene contrato en
  la obra, se busca en su alias y, si sale, el albarán pasa al alias»), tabla de alias con «Editar» y «Quitar»
  (confirmación nativa), formulario de alta y «Sugerencias» (leído ⇒ final, nombres, nº de albaranes, obras, «Confirmar»; el texto
  dice que nada se crea sin confirmar).

## 7. SQL

Esquema de sv3 (dueño), BBDD `albaranes`, en `_PHASE2_DDL` tras `albaran_altas_sigrid` (este repositorio no usa
ficheros `NN_nombre.sql`, `docs/CONVENTIONS.md`):

```sql
CREATE TABLE IF NOT EXISTS proveedor_alias (
  cif VARCHAR(64) NOT NULL, cif_alias VARCHAR(64) NOT NULL,
  nombre VARCHAR(255), nombre_alias VARCHAR(255),
  creado_por VARCHAR(255), creado_at_utc VARCHAR(64) NOT NULL,
  PRIMARY KEY (cif, cif_alias), CHECK (cif <> cif_alias))
```

**Semilla (D14, decisión del humano: «este que tenemos ya identificado lo rellenamos ya»).** `apply_phase2_ddl`
comprueba antes con `sqlalchemy.inspect(engine).has_table("proveedor_alias")` (portable a SQLite) si la tabla existe;
si no existía, tras el `CREATE` inserta en la misma transacción `SEMILLA_PROVEEDOR_ALIAS` = `[("B83814855",
"HORMIGONES Y ARIDOS CORREDOR, S.L.", "B84200617", "HORMIGONES DEL CORREDOR, S.L.")]` (constante del módulo, par
canónico, `creado_por` = `semilla F-142`). Con la tabla ya creada no inserta nada: quitar el alias no lo resucita.
No choca con `docs/CONVENTIONS.md`: el DDL sigue idempotente y son dos CIF de proveedor (dato público de Sigrid, no
un secreto). La alternativa `INSERT … ON CONFLICT DO NOTHING` en cada arranque se descarta: volvería tras quitarlo.

Lectores: sv3 (repositorio de alias) y sv4 (listar, alta, edición, baja). sv5 y sv6 no la leen. Valor nuevo `alias` en
`albaran_documents_merge.proveedor_cif_origen` (VARCHAR(24)): sv4 `confianza.py` lo puntúa como `ia`/`manual`
(pleno; D9); `header_resolver_service._descartar_cif_propio` y `_aplicar_candidato_claro` solo miran `manual`.

## 8. Frontera

**¿Cruza la frontera del proyecto? Sí, poco.** Tabla nueva `proveedor_alias` en la BBDD `albaranes` (propia del
proyecto; el servidor `psql-albaranes-rs9k2` es compartido pero no se toca a nivel de servidor) y un valor nuevo de
`proveedor_cif_origen`. sigrid-api recibe las mismas consultas de siempre con otro CIF y el alta no cambia de forma.
Documento del ecosistema: `C:\Users\pgris\PycharmProjects\azure-apps\albaranes.md` (§2 mapa de tablas y §18 nueva:
alias, orden de búsqueda, qué proveedor va a Sigrid), commit aparte en `azure-apps`, push del humano.

## 9. Riesgos, alternativas y despliegue

- **Riesgo de pelea con el revisor**: sv4 no marca `manual` al elegir proveedor (el origen queda `ia`), así que si el
  revisor vuelve a poner el leído, la siguiente búsqueda vuelve a aplicar el alias. Remedio: quitar el alias. Aceptado
  por la petición («si no se encuentra contrato del proveedor…»).
- **Alias mal dado de alta** ⇒ el albarán pasa a otro proveedor con contrato: queda la nota `[ALIAS]`, el motivo y la
  aprobación humana de siempre antes del alta.
- **Descartado**: buscar con todos los CIF a la vez (unión de contratos de varios proveedores en un merge); alias en la
  resolución de cabecera (D8); conservar el leído (D1 = b, §4).
- **Conflictos con ramas en paralelo**: F-133 (`feature/F-133-sin-contrato-lineas-a-sigrid`) toca
  `persist_albaran_pipeline.py` y sv4/sv6, no este servicio: sin solape; con alias, el disparo ve un contrato donde
  antes no lo había, que es lo que F-133 ya trata. F-141 (`feature/F-141-traer-lineas-contrato`) usa
  `contrato_es_del_albaran` en sv4 (válido con D1 = a). Si la F-141 rehecha toca `contrato_enrichment_service.py`, la
  que se fusione segunda rebasa; F-142 limita su diff a los pasos A/B, `_leer_cache` y `cif_clean` ⇒ `cif_efectivo`.
- **Despliegue (humano)**: comun va en cada imagen. `.\infra\deploy.ps1 -Only sv3`, `.\infra\check_deploy.ps1`, luego
  `-Only sv4`. sv3 primero: crea la tabla con la semilla (R24 cubre el orden inverso). Vuelta atrás: sv4 y luego sv3 a la imagen
  anterior; la tabla se queda (nadie la lee).

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Proveedor del albarán cuando el contrato sale por el alias | (a) pasa al del contrato (alias): sv9 lo manda a Sigrid; lo leído queda en motivo, nota y fila cruda; (b) se conserva el leído y solo se usa el contrato (sigrid-api daría `contrato_no_encontrado` y F-115 retiraría el contrato: habría que cambiar comun, sv4 y sv9) | (a) || (a), humano 2026-12-15 |
| D2 Dónde viven los alias | (a) tabla `proveedor_alias` en la BBDD `albaranes`, alta y baja en «Proveedores» de sv4; (b) fichero versionado en sv3 (un despliegue por alias); (c) `prv.prvasoide` de Sigrid vía sigrid-api, lo mantiene administración en Sigrid (sin verificar: T0) | (a); el humano pidió la pestaña (P2, enmienda) || (a), humano 2026-12-15 |
| D3 Simetría | (a) simétrico y solo alias directos (A~B vale en los dos sentidos; A~B y B~C no dan A~C); (b) dirigido leído ⇒ alias | (a) || (a), humano 2026-12-15 |
| D4 Ámbito | (a) global, protegido por «primero el leído» (`B83814855` conserva sus contratos de 0502/0510/0624); (b) por obra | (a) || (a), humano 2026-12-15; orden corregido tras review 1 (humano 2026-12-16, opción a) |
| D5 Varios alias con contrato en el mismo paso | (a) no se aplica ninguno; nota con candidatos; decide el revisor; (b) el primero por CIF | (a) || (a), humano 2026-12-15 |
| D6 Revisión al aplicar el alias | (a) motivo y nota informativos, sin subir `review_required` (el alias lo dio de alta una persona); (b) a revisión, como F-062 | (a) || (a), humano 2026-12-15 |
| D7 Combo «Elegir proveedor» de la ficha | (a) sin cambios: el proveedor con contrato ya sale con «Solo de la obra»; (b) marcar alias en la lista | (a) || (a), humano 2026-12-15 |
| D8 Alias en la resolución sin CIF (por nombre, F-055/F-132) | (a) fuera: solo con CIF leído; (b) dentro | (a) || (a), humano 2026-12-15 |
| D9 Origen del CIF aplicado | (a) `alias` (sv4 lo puntúa pleno, sin tocar sv4); (b) `deterministic` (factor 0,6 en la confianza) | (a) || (a), humano 2026-12-15 |
| D10 Reproceso de lo ya recibido | (a) MANUAL: lista de solo lectura (T15) y «Solo volver a buscar» en sv4 por el humano; (b) script de reproceso masivo | (a) || (a), humano 2026-12-15 |
| D11 Dónde va la pestaña (P2) | (a) entrada propia del menú, «Alias» (`/alias`); (b) sección dentro de «Proveedores» | (a): el humano pidió una pestaña, y «Proveedores» es un resumen de lectura por CIF || (a), humano 2026-12-15 |
| D12 N de la sugerencia (P1) | (a) 3 albaranes distintos, configurable con `ALIAS_SUGERENCIA_MIN`; (b) 2 (hoy da lo mismo; más ruido cuando haya más cambios a mano); (c) 5 | (a): hoy solo sugiere Corredor (15) || (a), humano 2026-12-15 |
| D13 Errores de lectura del CIF en las sugerencias | (a) fuera: CIF con `distancia_edicion` ≤ 2 no se sugieren (ANFERSA y RONDÓN); (b) se sugieren y decide el humano | (a): son terreno de F-062, no empresas del grupo || (a), humano 2026-12-15 |
| D14 Alta inicial del alias Corredor (`B83814855` ~ `B84200617`) | (a) semilla en la creación de la tabla de sv3, solo cuando la tabla no existía (§7; pedida por el humano en la enmienda); (b) MANUAL del humano en la pestaña tras desplegar (saldría como sugerencia, 15 ≥ 3) | (a) || (a), humano 2026-12-15 |
