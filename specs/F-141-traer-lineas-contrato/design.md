# F-141 · «Traer líneas contrato» ofrece y crea las líneas del contrato de ESTE albarán — diseño

**Rigor: `critico`.** Disparador 1 de `CHECKPOINTS.md` (dinero que se contabiliza): `add_valuation_lines_from_contrato`,
`set_line_conciliacion` y `add_conciliacion_for_merge_line` de
`services/albaranes-front/infrastructure/database/review_repository.py` crean o reapuntan filas con precio e importe que
se aprueban y sv9 registra en Sigrid. F-065, que las creó, también fue `critico`.

**Servicio: sv4-front.** Sin DDL, sin mensajes, sin variables de entorno, sin versión nueva de comun. Despliegue: solo
sv4 (`.\infra\deploy.ps1 -Only sv4`).

## 1. Diagnóstico con datos (producción, 2026-12-15, solo lectura; sin precios)

| Medida | Resultado |
|---|---|
| Copias de CTSB26/0844 | 8 cabeceras en 6 documentos, 3 líneas cada una (los mismos 3 `sigrid_ide`) |
| Copias en el documento del caso | 3 (ids 1330, 1335 y 1336), todas con `sigrid_ide` de cabecera nulo y PDF reutilizado |
| Línea 42254 (la que mandó el panel) | Cabecera 1281, documento `5facfeef-…`: otra copia del mismo contrato |
| CTSB26/0844 y CTSU24/0410 en el datamart de Sigrid | 3 y 153 líneas de `ctrpro`, todas con partida; CTSU24/0410 tiene 152 claves (partida, descripción, unidad, precio) distintas |
| 7 contratos más, copia de albaranes frente al datamart | Mismo número de líneas y de líneas sin partida en los 7 |
| Códigos de contrato copiados en más de un documento | 75 |
| Documentos con contrato seleccionado y copia propia | 803 de 803 |
| Pares (documento, código) con más de una copia | 100 (121 copias de más); 742 cabeceras con `sigrid_ide` nulo desde septiembre |
| Filas casadas con una línea de la copia de otro documento | 307 de 673 (las casa sv5, §10) |
| Filas creadas por «Traer líneas contrato» que siguen en BBDD | 1, de octubre (revalorar puede haber borrado otras; P3) |

Conclusiones: (1) la tabla local **es** la tabla de detalle de Sigrid (`ctrpro` con `obrparpar`), completa y con
partida y nombre; no hay que cambiar lo que trae sv3. (2) El fallo es de sv4: la lista mezcla las copias de todos los
albaranes y el alta exige la de este. (3) «Origen ✎» y el «+» usan la misma lista y no validan: no fallan, pero casan la
fila con la copia de otro albarán o, con la página vieja, con cualquier línea de cualquier contrato.

## 2. Encaje y límite de servicio

Todo es de la ficha (sv4): qué líneas pinta y qué acepta al crear o reapuntar filas. sv4 ya lee y escribe estas tablas.
No hace falta otro servicio. Las copias de más las crea sv3 y la copia elegida por la IA la decide sv5: los dos quedan
fuera (§10). Las filas nuevas siguen pasando por `_materializar_fila_in_session` (F-078) y llegan a sv9 igual que hoy.

## 3. Ficheros

**A crear**
- `services/albaranes-front/domain/services/lineas_contrato.py`: reglas puras (§4.1).
- `services/albaranes-front/tests/f141_bbdd.py`: escenario SQLite sobre `f065_bbdd.construir()` (§6).
- `services/albaranes-front/tests/test_f141_lineas_contrato.py` y `tests/test_f141_js.py`.

**A modificar**
- `infrastructure/database/review_repository.py` (sv4):
  - `get_document_detail`: las líneas salen de la copia vigente (`_lineas_copia_vigente_in_session`), sin la fusión por
    (partida, descripción, precio, unidad) y con los campos nuevos del payload.
  - `add_valuation_lines_from_contrato`: resuelve con `_resolver_lineas_contrato_in_session` antes de crear nada. Si
    falla alguna línea, lanza `LineasContratoNoResueltas` sin escribir. Docstring: fuera «las ajenas se ignoran».
  - `set_line_conciliacion` (modo `contract_line`) y `add_conciliacion_for_merge_line` (modo `contract_line`):
    resuelven igual (D5). Si no hay resolución, `False` (el 400 que ya tienen).
  - Se borra `_fetch_contrato_lines_for_codigo_in_session` (sin más llamadores) y el comentario «Dedup de opciones».
- `domain/models/review_models.py`: `ContratoLinePayload` gana `descripcion_partida`, `uds`, `pendiente_servir`,
  `linea` y `sigrid_ide` (opcionales). `DocumentDetailPayload` gana `etiqueta_linea(cl) -> str`, que llama a
  `etiqueta_linea_contrato` con `self.partida_mostrada(cl.codigo_partida)`.
- `interface_adapters/web/app.py`: `add_lines_from_contrato_api` captura `LineasContratoNoResueltas` ⇒ 400 con
  `detail` = «Las líneas {ids} no son del contrato de este albarán. Recarga la ficha y vuelve a elegirlas.». El 400
  de «ninguna creada» queda solo para una lista vacía.
- `templates/document_detail.html`: en `#contrato-lines-json`, `label` = `document.etiqueta_linea(cl)` y un campo
  nuevo, `nombrePartida`. La `<option>` del selector oculto de «Origen ✎» (~842) usa la misma etiqueta.
- `static/app.js`: una función de nivel superior `textoBusquedaLinea(cl)` (partida, partida mostrada, nombre de la
  partida y descripción, en minúsculas) para el filtro del panel (R8). El combo ya busca en `label`, que lleva el
  nombre. Texto del panel vacío: el de R5.
- `docs/ARCHITECTURE.md`: en la regla 4, que cada documento guarda su copia y la ficha solo ofrece la vigente. En el
  párrafo de «Traer líneas contrato» de F-065, la resolución de R11–R13.

**NO se tocan**: sv3 (`contrato_enrichment_service.py`, `upsert_contratos`: D6), sv5
(`sqlalchemy_valuation_context_repository.py`: P2), sv6, sv9 y comun. La lista de cabeceras del panel de contrato y su
recuperación por código («Fix jun 2026» de `get_document_detail`). `update_line_conciliacion` (PATCH de campos), «Dividir»,
`_materializar_fila_in_session` y las 307 filas ya casadas con otra copia (R17). Sin DDL.

## 4. Funciones

### 4.1 `domain/services/lineas_contrato.py` (domain, sin dependencias)

```python
@dataclass(frozen=True)
class LineaPedida:            # la línea que manda la ficha, con su cabecera
    id: int
    documento_id: str | None  # document_id de su cabecera
    codigo_contrato: str | None
    sigrid_ide: int | None
    del_albaran: bool         # contrato_es_del_albaran(cabecera, merge)

class LineasContratoNoResueltas(Exception):   # .ids: list[int]; NO hereda de ValueError (ese es el 422)

def resolver_linea_propia(pedida: LineaPedida | None, *, documento_id: str,
                          codigo_seleccionado: str | None,
                          propias_por_ide: dict[int, int]) -> tuple[int | None, str]:
    """(id resuelto o None, motivo para el log)."""

def etiqueta_linea_contrato(linea: ContratoLinePayload, partida_mostrada: str | None) -> str: ...
```

Reglas de `resolver_linea_propia`, en este orden:
1. `pedida` es `None` (no existe) ⇒ `(None, "no existe")`.
2. Si no es `del_albaran`, ⇒ `(None, "contrato de otro proveedor u obra")`.
3. `documento_id` de la pedida igual al del documento ⇒ `(pedida.id, "propia")` (R10; cualquier copia propia).
4. D2 = (a): el código de la pedida es el seleccionado y tiene `sigrid_ide` presente en `propias_por_ide` (las líneas
   de la copia vigente) ⇒ `(propias_por_ide[ide], "copia de otro albarán")` (R11).
5. Si no ⇒ `(None, "sin equivalente en la copia de este albarán")`.

`etiqueta_linea_contrato` (R7): `partida or "—"`, descripción, `"{precio:.2f} €/{unidad}"` (`"—"` sin precio, sin
`/unidad` si no hay unidad), `"Uds. {uds:g}"` y `"Pdte. {pendiente:g}"` solo si `uds` no es nulo ni 0, y
`descripcion_partida`. Unido con « · ». Empieza igual que la etiqueta de hoy («CD.99.01.64 · Material…»): siguen
valiendo los asertos de `test_f098_ficha_partida.py`.

### 4.2 `review_repository.py` (infrastructure)

- `_copia_vigente_in_session(session, document_id, codigo) -> int | None`: `MAX(id)` de las cabeceras del documento
  con ese código.
- `_lineas_copia_vigente_in_session(session, document_id, codigo) -> list[Mapping]`: las líneas de esa cabecera
  (§5). `[]` si no hay código, copia o tabla (tolerancia de hoy).
- `_resolver_lineas_contrato_in_session(session, document_id, ids) -> dict[int, int]`: lee el merge (CIF, obra,
  contrato seleccionado), las pedidas con su cabecera y `propias_por_ide` de la copia vigente; aplica
  `resolver_linea_propia` a cada una; registra cada resolución distinta de «propia» y cada rechazo (R19); si alguna
  queda en `None`, lanza `LineasContratoNoResueltas(ids)`.
- En `add_valuation_lines_from_contrato`, la resolución va tras `_exigir_editable` y antes de crear la cabecera de
  valoración: el rechazo no deja nada (R13). Las filas se crean con la línea resuelta: su id en
  `matched_contrato_line_id` y sus datos (R12). El servicio (`review_service`) no cambia: el snapshot de deshacer se
  toma antes, pero solo se apila si se crearon filas (comprobarlo en el test de R13).

## 5. SQL (sin DDL; SQL portable, también lo ejecutan los tests en SQLite)

```sql
-- copia vigente
SELECT MAX(id) FROM albaran_contratos_merge WHERE document_id = :doc AND codigo_contrato = :cod;
-- líneas de la copia (R3, R4 con D3 = a)
SELECT id, codigo_contrato, codigo_partida, descripcion_partida, descripcion_linea, precio_unitario,
       unidad_medida, codigo_producto, uds, pendiente_servir, linea, sigrid_ide
FROM albaran_contrato_lines_merge WHERE contrato_id = :cid
ORDER BY (linea IS NULL), linea, (sigrid_ide IS NULL), sigrid_ide, id;
-- pedidas con su cabecera
SELECT l.id, l.sigrid_ide, c.document_id, c.codigo_contrato, c.cif_proveedor, c.codigo_obra
FROM albaran_contrato_lines_merge l JOIN albaran_contratos_merge c ON c.id = l.contrato_id
WHERE l.id IN :ids;     -- bindparam expanding, como hoy
```

Con D3 = (b), el `ORDER BY` se queda como hoy (`codigo_partida`, `descripcion_linea`) con `id` de desempate.

## 6. Tests (sin red ni BBDD; SQLite en memoria)

`tests/f141_bbdd.py` parte de `f065_bbdd.construir()` (DOC con la copia 1 y las líneas 501–503) y añade:
- copia 2 de `DOC_AJENO`, mismo contrato, líneas **401–403** con los `sigrid_ide` de 501–503. Ids menores, así que
  hoy salen antes en la consulta y la fusión se queda con ellas: es el caso 12781 y debe dar RED;
- copias 3 y 4 de DOC (cabecera sin `sigrid_ide`, como los reprocesados), con las mismas tres líneas (vigente = 4);
- en la copia 4, una línea 534 idéntica a la 531 en partida, descripción, precio y unidad, con otro `sigrid_ide` (R3);
- copia 5 de DOC con otro código de contrato (R13) y una línea sin `sigrid_ide` en la copia 2 (R13);
- una copia de otro CIF, que no es del albarán (R6, R13 regla 2).

Fase RED obligatoria (fallan con el código de hoy): R1, R2, R3, R5, R9, R11, R12, R13, R15 y R16. De caracterización
(pasan hoy y deben seguir pasando): R6, R10, R14, R17. R4, R7, R8 y R19 son nuevas. R18: la fila creada por R11 da,
con la unión de `SQL_LINEAS` de sv9 (`LEFT JOIN albaran_contrato_lines_merge cl ON cl.id = lv.matched_contrato_line_id`),
el `sigrid_ide` de la línea pedida. Los tests de la ruta (R9, R13) con `TestClient`, como `test_f065_f1_cabecera.py`. Los JS
(R5, R8) con node, como `test_f065_f1_js.py`. Nombres `test_f141_rN_…`.

Tests que pueden cambiar: los que fijan «las ajenas se ignoran» (buscar `ignorad` y `from_contrato` en `tests/`).
Cada cambio se cita con el requisito que lo sustituye (R13).

## 7. Riesgos y alternativas descartadas

- **Página abierta antes del despliegue**: manda ids de la lista vieja. Con D2 = (a) se resuelven. Con (b), 400 con
  «Recarga la ficha».
- **Copia vigente más vieja que la de otro albarán** (precio cambiado en Sigrid después): la fila lleva el precio de la
  copia de este albarán, como la valoración. «Guardar y volver a buscar» la refresca. Leer de Sigrid en vivo (D1 c)
  lo evitaría, pero la fila necesita una línea local para el FK y para sv9: descartado.
- **Unión de todas las copias deduplicada por `sigrid_ide`** (D1 b): mantiene ids ajenos en la ficha y deja el
  problema en «Origen ✎». Descartado.
- **Arreglar solo el alta** (aceptar cualquier copia del código): la fila quedaría casada con la copia de otro
  albarán, y R1 no se cumpliría. Descartado.
- **Rendimiento**: CTSU24/0410 pasa de 152 a 153 opciones, y un documento con 3 copias deja de enseñar 3 veces cada
  línea (hoy la fusión lo tapaba). Sin riesgo.

## 8. Frontera

¿Cruza la frontera del proyecto? **No.** Ni endpoint nuevo (la ruta `POST …/lines/from-contrato` no cambia de forma;
solo su 400), ni tablas, ni variables, ni recursos compartidos. Las tablas son de la BBDD `albaranes`, de este proyecto.
`azure-apps/albaranes.md` §3 no describe qué líneas ofrece la ficha: no se toca. Si D6 = (b), tampoco cambia nada
expuesto.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 De dónde salen las líneas que ofrece la ficha | (a) la copia vigente de ESTE documento; (b) todas las copias del código en cualquier albarán, sin repetir `sigrid_ide`; (c) leídas en vivo de sigrid-api al abrir el panel | (a) | |
| D2 Una línea pedida de la copia de otro albarán | (a) se casa con la del mismo `sigrid_ide` de la copia vigente; (b) se rechaza (400, «Recarga la ficha») | (a) | |
| D3 Orden de las líneas | (a) el de Sigrid (`ctrpro.pos`); (b) partida y descripción, como hoy | (a) | |
| D4 Qué enseña cada línea | (a) partida, descripción, precio/unidad, Uds., Pdte. y nombre de partida; (b) solo añadir unidad y nombre de partida; (c) como hoy | (a) | |
| D5 «Origen ✎» y el «+» de una blanca | (a) misma lista y misma resolución que «Traer»; (b) solo la lista nueva, sin validar | (a) | |
| D6 Las copias de más que crea sv3 en cada reprocesado (§10) | (a) feature aparte de sv3 (F-142): arreglo y decidir si se limpian las 742; (b) el arreglo de sv3 dentro de F-141 (añade sv3 al despliegue) y la limpieza aparte | (a) | |

## 10. Fuera de alcance (hallazgos para el humano)

- **sv3 duplica la copia en cada reprocesado** (D6). En `contrato_enrichment_service.py`, la rama que reutiliza el PDF ya
  subido (~l. 338) reconstruye el `ContratoEnrichmentResult` sin `sigrid_ide`. Con `sigrid_ide` nulo,
  `_upsert_contrato_cabecera` va al INSERT legacy y no hace UPSERT: una cabecera y sus líneas nuevas cada vez. Ese
  mismo DTO va a `contratos_cache` (paso C); lo que hace allí lo medirá F-142. El arreglo es una línea
  (`dataclasses.replace(contrato, …)`). Limpiar lo ya creado escribe en producción y toca FK con `ON DELETE SET NULL`
  desde las filas. Va aparte.
- **sv5 casa con la copia de otro albarán**: `_SQL_CONTRATO_HEADER` busca la cabecera por código, `ORDER BY id DESC`,
  sin filtrar por documento (307 de 673 filas casadas). No rompe el alta (sv9 lee `sigrid_ide`, que es el mismo), pero
  es la misma incoherencia. P2.
- Leer en vivo de Sigrid; refrescar «Pdte.»; regla de aprobar para filas sin precio (P1).

## 11. Verificación MANUAL (tareas T9–T11)

- **Local (líder, antes de desplegar)**: sv4 con la BBDD local (`infra/docs/levantar-pipeline-local.md`). Dos documentos con
  el mismo contrato (reprocesar uno dos veces): el panel enseña una sola vez cada línea y «Incorporar» da 200.
  En Chrome con la ficha.
- **Despliegue (humano)**: `.\infra\deploy.ps1 -Only sv4`.
- **Producción (líder, solo lectura)**: antes del «Incorporar» de la administrativa, los ids de `#contrato-lines-json`
  del documento `4a917048-…` son 44076–44078 (copia 1336). Después, las filas nuevas tienen
  `matched_contrato_line_id` en esa copia (`scratchpad/f141/f141.py`, ampliado).

## 12. Preguntas para el humano

- **P1.** Las líneas de Sigrid sin precio (en CTSU24/0410, las de «CANON MEDIOAMBIENTAL / GESTIÓN DE RESÍDUOS») se
  ofrecen (R3). La fila nace sin importe y no se aprueba hasta ponerle precio (F-065 R21). ¿Vale así, o deben quedar
  fuera del panel o nacer con importe 0, como el incremento sin tarifa (F-118)? Propuesta: así, sin tocar la regla.
- **P2.** sv5 casa el 46 % de las filas con la copia de otro albarán (§10). ¿Abrimos una feature para medir si eso
  cambia algún precio o partida?
- **P3.** En BBDD solo queda una fila creada con «Traer líneas contrato» (octubre). ¿La administrativa lo usaba y
  fallaba siempre, o lo usa poco? Sirve para saber si hay más albaranes que revisar tras el despliegue.
