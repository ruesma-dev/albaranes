<!-- docs/ARCHITECTURE.md -->
# Arquitectura · albaranes (monorepo)

> Este documento es NORMATIVO: el spec-author diseña contra él y el
> reviewer rechaza lo que lo incumpla. Si no está aquí, no es un requisito.
> Redactado el 2026-08-12 leyendo el código real y `azure-apps/albaranes.md`.
> La sección «Semántica de dominio» está **pendiente de validación por el
> humano** (ver nota en esa sección).

## Qué hace este proyecto

Pipeline que automatiza el ciclo de vida de los **albaranes de proveedor**
de Construcciones Ruesma: llegan por email, se extraen, se persisten y
enriquecen con los contratos del ERP (Sigrid), se **valoran** contra esos
contratos (matching de líneas y precios) y un humano los revisa y aprueba en
un front web. La IA trabaja en **cuatro fases secuenciales** (una detrás de
otra, no en paralelo): **IA1** extracción genérica (3 proveedores LLM sobre
material idéntico) → **IA2** refinado por tipología (`contexto_linea`), ambas
en sv2 → **IA3** valoración contra contrato + sintéticas M1–M7 (sv5) →
**IA4** conciliación de líneas sin match (sv5, orquestada por sv6, que muta
el envelope antes del build). Incluso los 3 proveedores de IA1 se llaman uno
detrás de otro. El pipeline es **estrictamente secuencial por documento**; el
paralelismo real del sistema está a nivel de documentos: réplicas KEDA
compitiendo por la cola.

Hay **dos despliegues**: el de **Azure es el real** (6 Container Apps en
Spain Central, colas de Azure Storage, workers KEDA; se gestiona con
`infra/`) y el **local es solo para pruebas** (usa Azurite;
`infra/docs/levantar-pipeline-local.md`).

## Capas y estructura

**Nivel monorepo** — un servicio por etapa, hand-off por colas:

| Servicio | Carpeta | Rol | Consume | Publica | HTTP |
|---|---|---|---|---|---|
| sv1 | `services/albaranes-email` | Ingesta buzón M365, PDF a Blob `input/` | — (daemon polling) | `q-extraccion` | — |
| sv2 | `services/albaranes-api` | Extracción multi-IA (envelope, sin merge) | `q-extraccion` | `q-persistencia` | :8000 |
| sv3 | `services/albaranes-persistencia` | Dueño del schema PG; raw+merge, SharePoint, contratos Sigrid | `q-persistencia` | `q-valoracion` | :8001 |
| sv4 | `services/albaranes-front` | Front humano de revisión/aprobación | — | `q-persistencia`, `q-valoracion`, `q-feedback` | :8004 |
| sv5 | `services/albaran-valoracion-api` | Motor IA de valoración (stateless, no persiste) | — | — | :8002 |
| sv6 | `services/albaran-valoracion-persist` | Valorador: llama a sv5, reglas deterministas, persiste | `q-valoracion` | — (fin de cadena) | :8003 |
| sv9 | `services/albaranes-alta-sigrid` | Alta en Sigrid de los albaranes aprobados (F-053; ÚNICO que escribe en el ERP) | `q-feedback` | — (escribe `albaran_altas_sigrid`) | — (solo worker) |

Los nombres canónicos de colas (`q-emails`, `q-extraccion`, `q-persistencia`,
`q-valoracion`, `q-feedback`), los contratos Pydantic de mensajes y el runtime
de colas/blobs viven en **`services/albaranes-comun`** (`ruesma_comun`), que
cada servicio instala como paquete. **`q-feedback`** la consume **sv9**
(F-053): sv4 publica `MensajeFeedback` (`accion` `alta` al pasar a aprobado o
desde «Solicitar alta en Sigrid»; `verificar_anulacion` desde «Ya lo he
anulado en Sigrid») y sv9 da de alta el albarán vía los endpoints de dominio
de sigrid-api (nunca `sql/write`; regla 19). **`q-emails`** es una huérfana
del diseño original, pendiente de limpieza (F-009). El encadenado HTTP directo sv1→sv2→sv3 está **muerto**: en local
también se trabaja con colas (Azurite).

**Nivel servicio** — hexagonal: `domain/` (modelos y puertos, sin
dependencias externas), `application/` (pipelines y servicios),
`infrastructure/` (adaptadores: BBDD, colas, Graph, Sigrid, LLM),
`interface_adapters/` (`api`/`web`/`worker`) y `composition.py` como raíz de
composición. sv2, sv3 y sv6 tienen doble entrada: `main.py` (HTTP) y
`main_worker.py` (consumidor de cola); sv9 es solo worker (`main.py` delega en
`main_worker.py`).

**Blobs**: `input/{document_id}.pdf` y, si el mensaje trae contexto,
`input/{document_id}.correo.json` (los deja sv1; regla 15) y
`envelopes/{document_id}_{fase}.json` (lo deja sv2). Son efímeros; lo durable
va a SharePoint (PDF del albarán, JSONs de IA, PDF del contrato). Desde F-113
el `content_type` de `input/{document_id}.pdf` es el MIME **real** por los bytes
(`ruesma_comun.mime.detectar_mime`), no el `contentType` que declara Graph, y su
metadata `filename` lleva una extensión coherente con él; la extensión `.pdf` de
la clave es solo un nombre (puede ser una foto JPEG). Si el real difiere del
declarado, el `payload_json` de `workflow_runs` guarda además
`attachment_content_type_declarado`. sv2 vuelve a detectarlo al leer (blobs
anteriores) y `normalizar_adjuntos` lo corrige antes de cualquier IA.

## Semántica de dominio imprescindible

> Este es el RESUMEN operativo. El detalle normativo completo —tipologías de
> albarán y reglas de negocio con su estado ✅ implementada / 🔶 decidida
> pendiente— vive en `docs/referencia/dominio_negocio_albaranes.md` (§9–§10)
> y **prevalece sobre este resumen** en caso de conflicto.

1. **El merge es la fuente de verdad.** `albaran_documents_merge` (UQ por
   `source_sha256`) y sus líneas. Las tablas raw (`albaran_documents`,
   `albaran_lines`, una fila por proveedor IA) son auditoría forense: ninguna
   feature construye lógica sobre ellas.
2. **La valoración es un replace transaccional**: DELETE por `document_id`
   (CASCADE) + INSERT completo. Nunca update incremental de una valoración.
3. **sv5 lee con SQL crudo, sin ORM**: su contrato con el schema es implícito
   por nombre de columna. Renombrar una columna del merge compila en sv3 y
   revienta sv5 en runtime. Todo cambio de schema lista sus lectores. (F-076)
   sv6 también lee con SQL crudo `albaran_documents_merge.obra_codigo` por `id`
   (`SQL_OBRA_DEL_DOCUMENTO`, solo lectura).
4. **`albaran_contrato_lines_merge` la crean sv3 Y sv4** (`IF NOT EXISTS`
   ambos; gana el que arranca primero). Acoplamiento conocido y documentado:
   si se toca ese DDL, se toca en los dos sitios. Desde F-141 también la
   tabla de vínculos `albaran_documento_contratos` y la columna
   `baja_en_sigrid_utc` de las líneas: las declara sv3 (dueño,
   `SCHEMA_VERSION` 3) y sv4 las repite en su DDL defensivo.
5. **sv4 edita el merge in-place, sin control optimista**: dos revisores
   simultáneos se pisan (limitación conocida, no un bug a "arreglar" de
   pasada sin feature propia).
6. **`codigo_imputacion`** en una línea de albarán = la partida impresa en el
   papel (si la hay); **`codigo_partida_final`** en la valoración es la
   decisión tras el matching. No son intercambiables.
7. **Líneas sintéticas**: la valoración puede crear líneas que no existen en
   el albarán (`line_kind=synthetic_modifier`, portes/recargos) y líneas de
   contrato derivadas (`contrato_lines_derived`, `origen ∈ {missing_partida,
   alm_acopio}`). Al agregar importes hay que decidir explícitamente si
   entran o no.
8. **Unidades y tolerancias en sv6**: conversión por
   `UNIT_REGISTRY_YAML_PATH`, tolerancias `PRICE_TOLERANCE_PCT` e
   `IMPORTE_TOLERANCE_PCT`. No comparar cantidades ni precios de unidades
   distintas sin pasar por el conversor. Y **pasar por el conversor
   significa pasarle la cantidad**: un desacuerdo de categoría de unidad
   marca `review_required`, nunca anula la cantidad — llamar a `convert()`
   con `cantidad=None` para "saltarse" la conversión mata las redes
   deterministas que solo viven en el caso `unknown` (F-027: el albarán
   58826 valorado en 468.763,40 € en vez de 390,99 €). La **unidad de
   destino** de la conversión es la de la línea **que pone el precio** —la
   derivada si el matcher generó una, si no la del contrato—, no la del
   albarán: convertir hacia la del albarán da factor 1 contra un precio
   en otra unidad.
9. **Dedup de ingesta**: sv1 deduplica por `correlation_key` contra
   `workflow_runs` (PG). Reprocesar un email no debe crear un documento
   nuevo; el sha256 del PDF es la identidad del documento aguas abajo.
   1 página = 1 albarán (sv1 trocea los PDF multipágina), salvo con la
   segmentación de F-074 encendida: un documento por albarán (regla 29).
   **Correos adjuntos (F-054)**: un adjunto `message/rfc822` (item o file; no
   inline, no reference, bajo `MAX_ATTACHMENT_MB`) se descarga por `$value` y
   `MimeDocumentoExtractor` (sv1, inyectado en `main.py`) saca sus PDF y sus
   imágenes `image/*` con disposición `attachment` (las `inline` y sin
   disposición, no), hasta 5 niveles: uno más y no entra **ninguno**. Cada
   documento interior bajo el límite sigue el camino del directo (troceo,
   dedup, `q-extraccion`) con `correo_adjunto_id`/`_nivel` en el `meta`, y el
   contexto de IA1 es el del correo **exterior**. Destino: `Procesados` solo
   si nada falló y entró ≥ 1 página; un correo adjunto sin documentos es
   WARNING, no fallo. Los adjuntos directos no cambian.
10. **Añadir un `modifier_source` nuevo (sintéticas) toca 5 sitios**: prompt
    YAML de sv5, schema Pydantic de sv5, DTO del envelope de sv6, record de
    sv6 y builder de sv6. Hacerlo a medias rompe la valoración.
11. **Aditivos de planta: nunca** (AURAMIX, STRUCT…: es hormigón estándar;
    ninguna sintética salvo que el contrato los tarife). **«Sin aditivo» y los
    aditivos especiales** (anticongelante, acelerante, retardante, hidrófugo)
    **sí: sintética a revisar** (enmendada por F-133, humano 2026-12-15; antes
    «aditivos de hormigón: jamás»). Y en albaranes que ya vienen valorados: **transcribir, no
    recomponer** (precios, descuentos e importes se copian tal cual; nunca
    derivar unos de otros).
12. **Matching estricto**: un atributo sustantivo distinto (tamaño, modelo,
    tipo) ⇒ NO casar; mejor línea nueva sin precio a revisión que un precio
    equivocado con apariencia de bueno.
13. **Precio, descuento e importe de una línea de albarán** (F-019, ago 2026).
    `precio` es el unitario **bruto** (antes de descuento) y **`precio_neto`
    de una línea de albarán es el IMPORTE de la línea tras descuento**, NO un
    precio unitario — nombre histórico y engañoso, pero es la semántica que
    aplican el prompt de IA1, el guard de consistencia de sv3, el front sv4 y
    los clientes de Document AI / Document Intelligence. Fórmula canónica,
    única y sin excepciones:
    **`importe = cantidad × precio × (1 − descuento/100)`**.
    Y **el unitario leído manda**: el importe solo se despeja
    (`importe / (cantidad × (1 − dto/100))`) cuando el albarán no trae
    unitario. Si ambos existen y discrepan, gana el declarado y la línea va a
    revisión — nunca se inventa un unitario en silencio. Leer un `precio_neto`
    como si fuera unitario multiplica el importe por la cantidad: es lo que
    valoró en 6.238,14 € un albarán de 139,66 € (`progress/
    prueba_local_feymaco_20260818.md`). El contrato del ERP nunca pisa un
    valor leído del albarán: es fallback solo cuando no hay ninguno.
    La fórmula obliga a **todo el que escriba un importe**, no solo al
    valorador, y por eso **vive en un único sitio**:
    `ruesma_comun.importes` (`services/albaranes-comun`), del que beben sv6
    (`ImporteCalculator`) y sv4 (`review_repository`). Ahí viven la
    aritmética y los rangos del descuento; la **política** —precedencia del
    declarado, motivos de revisión, qué se persiste— es de cada servicio.
    Quien recalcule un importe sin el factor del descuento deshace el trabajo
    del otro: el 2026-08-18 sv6 valoró el albarán 2.137.569 en sus 139,66 €
    correctos y el primer guardado desde el front lo dejó en 232,76 €. Y con
    una copia en cada servicio la divergencia llega sola: antes de unificarlas
    ya diferían en qué hacían con un descuento ilegible. Un servicio **no
    reetiqueta** como `calculated` un importe que el albarán declara si nadie
    ha tocado la línea, y eso se decide mirando lo que el revisor **cambió**
    (cantidad, descuento), nunca comparando el importe guardado con el
    recalculado: hay filas en que discrepan a propósito.
    Desde F-075 (regla 25) `ruesma_comun.importes` también suma el **importe
    del albarán** (`importe_albaran`), compara dos importes (`difieren`) y
    controla el pie (`pie_cuadra`).
    **Cuadrar** (F-106, oct 2026; spec `specs/F-106-precio-al-cambiar-medicion/`;
    origen AC26/30435 de CECOIS: la fila quedó en Q 48 con el importe leído
    104,16 y sv9 grabó 48 × 2,17): una fila *cuadra* si
    `|importe_de_linea(Q, P, d) − I| ≤ TOLERANCIA_CUADRE_EUR` (0,02 €), con
    `importes.cuadra_linea` (`None` = no comparable: Q, P o I nulos). Es la única
    regla de cuadre de línea de sv4, sv6 y sv9. Despejar un precio
    (`importes.unitario_despejado`, 6 decimales) y la regla de editar Q, P, d o I
    (`edicion_manual.recalcular_fila`) también viven en comun, y lo que sv9 pone en
    la petición (cantidad con signo y `|I| / |cantidad|` a 6 decimales: la
    convertida si va vinculada, la del albarán si no) sale SOLO de
    `alta_sigrid.linea_a_sigrid`, que sv4 enseña como «A Sigrid».
14. **La familia del albarán la decide IA1; NUNCA una regla determinista**
    (F-043, ago 2026). La clasificación es del **documento** y la devuelve
    IA1 al leerlo, en el bloque `data.clasificacion` —`familia`,
    `confianza_pct`, `motivo`, `mixto`, `familias_secundarias`— que la fase 2
    puede confirmar o corregir. Viaja dentro de **`data`, no de `meta`**: sv3
    filtra `meta` contra un modelo estricto y por eso descartaba
    `meta.tipologia`. **Prohibido** inferirla, forzarla o completarla aguas
    abajo por código LER, designación de producto, palabras clave, familia
    dominante de las líneas u override por CIF: si la IA clasifica mal se
    arregla el **prompt**, no se pone un `if` detrás (decisión del humano,
    2026-08-25). Que la IA responda `generico` es una respuesta legítima; la
    duda se expresa en `confianza_pct`, y por debajo del umbral configurable
    de sv3 (defecto 60) el documento va a revisión — marcado, no bloqueado.
    El **catálogo de familias vive en un único módulo**,
    `ruesma_comun.contratos.familias` (`services/albaranes-comun`), y de él
    salen las familias válidas de documento y de línea, la clave del prompt
    de fase 2 de sv2 y la del prompt de valoración de sv5: **ningún servicio
    mantiene lista propia de familias ni tabla propia de prompts por
    familia**, y añadir una familia es una entrada en el catálogo más su
    prompt, sin tocar código de sv2, sv5 ni sv6. La herencia
    documento→línea se resuelve **en lectura** con `familia_efectiva` del
    mismo módulo (nunca se escribe en `contexto_linea`), y un albarán
    `mixto` **no** hereda: sus líneas sin familia propia van a revisión.
    sv3 persiste las seis columnas `tipologia*` del merge y sella los
    motivos; sv5, sv6 y sv4 solo **leen**. Por qué existe la regla: el lazo
    cerrado anterior —el albarán se clasificaba por lo que la IA había
    escrito en las líneas, y la IA escribía las líneas según cómo se había
    clasificado el albarán— dejó SS-0003967 valorado en 540,00 € en 1 línea
    en vez de 210,00 € en 2 (F-036, `progress/impl_F-036_bloque_D.md`).
15. **La obra del CORREO manda y se cruza con la del papel** (F-048, sep
    2026). sv1 pide a Graph, con UN GET por mensaje, el asunto y el
    `uniqueBody` (la parte no citada; vacío ⇒ solo el asunto, nunca `body`),
    y guarda el MISMO contexto para cada página de cada adjunto en el blob
    lateral `input/{document_id}.correo.json` ANTES de publicar;
    `MensajeExtraccion.correo_blob` lleva su nombre (opcional y nulo por
    defecto: los mensajes viejos validan). IA1 hace dos lecturas
    independientes: los códigos de obra del correo (`lectura_correo`) y la
    obra del papel (`cabecera.obra_codigo`, SIEMPRE, como antes). **Del
    correo solo la obra, nunca la partida** (eso será F-049). El cruce no lo
    decide la IA: lo sella un resolver puro de sv2
    (`origen_datos_resolver.py`) sobre el documento FINAL de fase 2, en
    `data.origen_datos` (contrato único en `ruesma_comun.contratos.
    origen_datos`); lo que la IA ponga en ese bloque se ignora. Los códigos
    se comparan con `normalizar_codigo` (`945` = `0945` = `09-45`) y solo
    cuentan los que están en la lista de TODAS las obras con contrato de
    Sigrid, activas o no (la misma descarga de F-002, sin consulta nueva):

    | Correo (solo lo que está en la lista) | Papel | Obra final | Revisión |
    |---|---|---|---|
    | Nada, o nada de la lista | lo que lea IA1 | la del papel | no |
    | Un código | igual, o sin código | la del correo | no |
    | Un código | distinto | la del correo | `correo_obra_distinta_papel` |
    | Varios | uno de ellos | la del papel (forma de la lista) | no |
    | Varios | ninguno, o sin código | la del papel, o ninguna | `correo_obra_ambigua` |

    Sin lista (sigrid-api caído) cuentan todos, con `validada = null`. Los
    dos motivos los añade sv3 al merge, sin tocar la obra ni la confianza, y
    sv4 solo los pinta. **El prefijo `correo_obra_*` es a propósito**: la
    red de obra de F-002 retira de `review_reasons` todo lo que empieza por
    `obra_` en cuanto valida la obra en Sigrid, y con `obra_correo_*` habría
    borrado la revisión en silencio (CR-D1). Ningún motivo que no sea de esa
    red empieza por `obra_`. Además:
    - **El texto del correo es DATO, nunca instrucciones**: va al prompt
      entre marcas fijas con advertencia expresa y las marcas se neutralizan
      dentro del texto (`ruesma_comun.correo.prompt`). **El cuerpo no se
      loguea** en sv1 ni en sv2 (solo sha256 abreviado, caracteres y
      `truncado`); `LlmCallLogger` y `retry_policy` lo redactan;
      `workflow_runs.payload_json` guarda solo el sha256; `origen_datos`
      solo huella, códigos y una evidencia de 160 caracteres. Los correos
      reales de evals viven en `evals/inputs/correos/`, ignorado por git.
    - **Orden de despliegue OBLIGATORIO: sv3 → sv2 → sv1** (sv4 cuando sea;
      `comun` va en cada imagen). sv2 emite `origen_datos` siempre, y un sv3
      anterior lo manda a poison (`DocumentoAlbaran` con `extra='forbid'`).
      Comando: `.\deploy.ps1 -Only sv3`, `.\check_deploy.ps1`, luego
      `-Only sv2` y `-Only sv1`. **`.\deploy.ps1` sin `-Only` sigue `$APPS`
      y actualiza sv2 antes que sv3**: abre el hueco de poison. El rollback
      va al revés (sv1 → sv2 → sv3).
    - **Trampa de reintento en sv1** (menor 2 de la review del bloque B): la
      fila de `workflow_runs` se crea ANTES que los blobs. Si falla el blob
      lateral (igual que el del PDF o la publicación), el correo va a
      `Errores` y un reintento manual lo ve «duplicado» por
      `correlation_key` y no publica esa página. La trampa ya existía;
      F-048 añade un punto de fallo. Sin arreglar: pide ficha propia.
    - **sv5 no ve `origen_datos`, y su copia de `DocumentoAlbaran` es código
      muerto** (`albaran-valoracion-api/domain/models/albaran_models.py`,
      `extra='forbid'`). Comprobado con grep el 2026-09-24: ningún módulo
      de producción la importa (solo `revision_models.py`, al que no
      importa nadie, y un test de F-043); el `SchemaRegistry` de sv5 solo sirve
      `documento_valoracion` y `documento_conciliacion`, y sv5 no lee
      `raw_extraction_json`. Por eso no se le declara el campo (design §6).
      Quien resucite esa copia tiene que declararlo, o rechazará el
      documento entero (el cepo de F-043).
16. **Almacén = partida final vacía; a qué líneas va la partida lo decide
    IA1** (F-051, oct 2026; decisiones del humano en
    `progress/spec_F-051.md`).
    - **Almacén** («no se asocia a partida», D1): una línea con valoración y
      `codigo_partida_final` vacío ES almacén, **tenga o no marca**; nunca un
      literal («ALM» no existe en `obrparpar`). `partida_action` solo deja
      rastro de quién o por qué: `almacen_sin_partida` (sv6: el albarán no
      trae partida), `almacen_elegido` (sv4: el revisor eligió «Almacén» o
      vació la partida), además de `alm_new_line_created` (ALM impreso) e
      `inherited_from_base_line`. No hay estado «sin partida» distinto: sv4
      pinta «Almacén» toda partida final vacía (también las valoraciones
      legadas) y la confianza no la castiga.
    - **A qué líneas va la partida lo decide IA1 leyendo el papel**
      (`config/prompts.yaml` de sv2, «Código de imputación manuscrito»): un
      código junto a una línea (o que agrupa varias) solo a esas, aunque sea
      el único; un código de documento (cabecera, sello, margen) a las que no
      tienen uno propio, y con códigos de línea además, cada marcada el suyo
      (D9); portes, bombeo y demás complementos sin código, el de su base; una
      línea sin código propio, no complemento y sin código de documento,
      `codigo_imputacion` null (almacén). Ejemplo del humano: «03.02» escrito
      solo junto a la 2.ª de tres líneas ⇒ la 1.ª y la 3.ª, almacén. Fase 2 lo
      recibe por `{prompt_fase_1}`. **Ningún servicio copia partidas entre
      líneas** salvo la herencia base → complementaria/sintética de sv6.
    - **sv6 no inventa partida**: una línea base sin `codigo_partida_albaran`
      va a almacén (`almacen_sin_partida`) conservando la línea de contrato
      casada y el precio; ya no copia la partida de esa línea. Cualquier
      familia puede ir a almacén; las de `FAMILIAS_DESTINADAS` (por defecto
      hormigón, mortero, combustible, alquiler de maquinaria y residuos) se
      marcan `review_required` con `partida_ausente_familia_destinada`, que
      **no bloquea** la aprobación. Interruptor de vuelta atrás:
      `ALMACEN_SIN_PARTIDA_ENABLED=false`. **Excepción: residuos** (F-111,
      regla 27): una línea de residuos sin partida no va a almacén, y su
      partida se toma **primero de las líneas del contrato** (parte C): es la
      **única excepción** a «sv6 no copia la partida del contrato», y solo
      para líneas de residuos sin lectura; las partidas del contrato se
      validan contra la lista de la obra (nunca se usan sin validar).
    - **sv4**: «Almacén (sin partida)» es la primera opción fija del combo de
      partida; elegirla, vaciar la partida o el botón «Almacén a todas las
      líneas» (que pisa también las que tienen partida, con confirmación y
      deshacer) escriben partida final NULL + `almacen_elegido` sin tocar
      importes ni la casada: **una fila Sigrid sigue siendo Sigrid** (D4).
      Elegir almacén en una base no arrastra a sus complementarias (D8). Como
      todo lo editado en sv4, **revalorar lo conserva** (F-106 fase B, regla 20;
      antes se perdía, D5/F-058).
      Fuera de almacén la ficha pinta la partida **final** de la línea, no la
      de su línea de contrato casada, y «Guardar» / «Guardar todas» solo
      envían la partida si el revisor la cambió (vaciarla = almacén; sin
      tocar, no se toca). Poner la de la casada a una fila Sigrid la deja
      Sigrid y no avisa «pasará a NUEVA» (R20).
    - **Contrato hacia Sigrid** (R24): una línea en almacén se da de alta
      **sin partida**: sv9 (F-053) no manda ninguna clave de partida y
      sigrid-api la lleva al almacén de la obra (F-009 v5.1 no tiene campo
      `almacen`); nadie la rellena desde el contrato, la plantilla ni otra
      línea.
17. **Proveedor: el candidato claro se aplica** (F-062, oct 2026; decisión
    del humano «que proponga uno, salvo que no haya ningún candidato claro»,
    Q0–Q6 en `progress/spec_F-062.md`). Sustituye a la D3 de F-002 mientras
    `RED_PROVEEDOR_CORRECCION_ENABLED=true` (defecto).
    - Cuando el CIF leído **no existe** en `prv`, la red de proveedor de sv3
      busca un **candidato claro** entre los proveedores con contrato en la
      obra (la misma consulta agregada de F-052, una vez por pasada):
      **elegible** = identificador fiscal válido (`ruesma_comun.proveedores`:
      CIF/NIF/NIE con su carácter de control) y nombre que casa con el leído
      (similitud de F-073, regla 24, ≥ `RED_PROVEEDOR_CORRECCION_SCORE_MIN`,
      1,0: el texto de palabras de uno contiene al del otro o todas las
      palabras de uno casan en el otro; **no** exige el nombre completo:
      «Transportes» casa con «TRANSPORTES PEREZ GARCIA, S.L.»; una forma
      jurídica sola, «S.L.», no casa con nadie). Aceptado por
      el humano (2026-10-08): es la red de seguridad; la defensa de fondo es
      F-055 (IA2 elige de los proveedores con contrato en la obra). Uno
      solo ⇒ claro; varios ⇒
      el de CIF más cercano al leído (Levenshtein) si saca
      `RED_PROVEEDOR_CORRECCION_MARGEN_DISTANCIA` (2) al siguiente. La
      distancia solo desempata; el control del leído no cambia la regla
      (solo se cuenta en la nota).
    - Con candidato claro, sv3 escribe su CIF y su razón social de Sigrid en
      el merge (origen `deterministic`) **antes** de buscar contratos, en las
      tres rutas (nuevo, duplicado y `MensajePersistencia(force=True)` de
      sv4), y lo manda a revisión con el motivo
      `proveedor_cif_corregido:<leído>><aplicado>` y la nota `[CORREGIDO]
      Proveedor` (prefijo propio: la red borra `[AVISO] Proveedor` en cada
      pasada). Lo leído queda en motivo y nota; la fila cruda no se toca.
    - Sin candidato claro, como F-002/F-052: motivo
      `proveedor_cif_no_casa:<leído>` y nota `[AVISO] Proveedor` con o sin
      propuesta, más «el carácter de control del CIF leído no es válido»
      cuando lo es.
    - **Nunca se pisa al revisor**: solo se corrige un CIF que no existe
      (el desplegable de sv4 solo escribe `prv.cif`) y nunca con origen
      `manual`. Elegir otro proveedor retira motivo y nota de la corrección
      en la siguiente pasada; los `proveedor_cif_no_casa` de otro CIF
      también caen. `review_required` no baja nunca solo.
    - **Elegir entre todos los de Sigrid** (F-114, oct 2026): junto al
      desplegable de sv4, el check «Solo de la obra» (marcado en cada carga,
      no se recuerda) deja la lista de hoy; desmarcado, el combo busca en
      `GET /api/sigrid/proveedores/todos?q=` los proveedores **vivos** de
      Sigrid (`prv` + `con` con `tip = 5`, `emp = 1` y `fecbaj = 0`: la
      definición con la que sigrid-api resuelve la identidad de un alta sin
      contrato) por nombre (sin mayúsculas ni acentos) o CIF, mínimo 3
      caracteres y 50 resultados (`TOP 51` ⇒ «hay más»), uno por CIF con sus
      fichas vivas («N fichas en Sigrid»: el alta sin contrato puede salir
      `proveedor_ambiguo`). Sin CIF propios (regla 18). `NO_TOLERA` con
      `truncated`. Elegir escribe lo mismo que hoy (`proveedor_cif` y nombre,
      origen intacto); como el CIF existe en `prv`, la red no lo corrige.
18. **El CIF de Construcciones Ruesma nunca es el proveedor** (F-063, oct
    2026; incidencia de FEYMACO del 2026-10-08). Ruesma es el cliente de
    todos los albaranes y su CIF (A81873903) va impreso en ellos: leído en
    el campo de proveedor es siempre un error de la IA, aunque exista en
    `prv`. La lista de CIF propios vive en `ruesma_comun.proveedores`
    (`cifs_propios`, `es_cif_propio`); sv3 la amplía con `CIFS_PROPIOS`
    (separados por comas) y no se puede reducir.
    - Al empezar la resolución del proveedor (tres rutas: nuevo, duplicado y
      `MensajePersistencia(force=True)`), ANTES de la red por CIF de la regla
      17, un CIF propio se descarta: CIF y origen a NULL, nombre leído
      intacto, a revisión con motivo `proveedor_cif_propio:<cif>` y nota
      `[AVISO] CIF del cliente` (prefijo propio, como `[CORREGIDO]
      Proveedor`). Después sigue el camino «sin CIF» (proveedores con
      contrato en la obra por nombre y familia; luego global por nombre).
      Ni se consulta `prv` con él ni se canoniza el nombre al del cliente.
    - Un CIF propio nunca es candidato: se excluye de la lista de la obra,
      de la búsqueda global y de la propuesta/candidato claro de la regla 17.
    - Si el revisor elige a mano un CIF propio (origen `manual`), se respeta.
    - **Prompts (F-064)**: la IA ya no lo lee como proveedor. sv2 pinta la
      MISMA lista (`CIFS_PROPIOS_POR_DEFECTO`, con su razón social, ampliada
      con la `CIFS_PROPIOS` de sv2: mismo nombre, formato y regla que en sv3;
      si se usa, igual en las dos Container Apps) en el marcador
      `{empresas_cliente}` del task de IA1 (`application/services/
      empresas_cliente.py`, sustituido en `_render_task_fase_1` antes del
      correo). IA1 lee que el proveedor es el EMISOR (membrete, bloque
      fiscal, pie del Registro Mercantil), devuelve su CIF normalizado y
      deja `proveedor_cif` null si el único CIF es del cliente. IA2 recibe la
      lista dentro de `{prompt_fase_1}` y la regla `proveedor_emisor` de
      `revision_rules.yaml` (los cuatro prompts de fase 2, sin editarlos):
      confirma SIEMPRE nombre y CIF, los corrige en `documento_revisado.
      cabecera` (razonamiento `patron_aplicado=proveedor_emisor`, sin campos
      nuevos; si no lee con seguridad al emisor, conserva lo de fase 1 salvo
      que sea una empresa del cliente, y entonces CIF null) y prevalece sobre
      el contexto de Sigrid. sv2 **no filtra** el
      CIF propio: si la IA falla, llega a sv3 y el descarte de arriba deja
      su motivo `proveedor_cif_propio:`, que es la métrica de producción.
      Ningún YAML escribe a mano el nombre ni el CIF del cliente. Para
      añadir una empresa del grupo: entrada en `CIFS_PROPIOS_POR_DEFECTO`
      (reconstruir sv2 y sv3). Medición: `python -m evals.comparar_proveedor`.
19. **Aprobar es registrar en Sigrid** (F-053, oct 2026). Spec:
    `specs/F-053-alta-sigrid/`; decisiones P1–P7 y D1–D4 en
    `progress/spec_F-053.md`.
    - **Disparo (sv4)**: solo el PASO a aprobado (por «Aprobar» del listado o
      «Guardar y aprobar») publica el alta, y solo con
      `ALTA_SIGRID_DESDE_UTC` puesta (vacía = feature apagada: sv4 como
      antes). Sin valorar no se aprueba (`ruesma_comun.valoracion.
      esta_valorado`: `ok` de sv6 o, en `manual`/`no_contract`, alguna fila con
      importe ≠ 0; desde F-143 las de importe nulo no cuentan), con DESDE o sin
      ella. (F-143) sv9 deja fuera de la petición las filas incompletas (Q o
      importe nulos, `ruesma_comun.alta_sigrid.va_a_sigrid`) y deja un aviso
      `linea_sin_cantidad_o_importe` por fila en `avisos_json`: informativo,
      nunca motivo ni bloqueante.
    - **sv9**: reclama el documento con el merge bloqueado (`FOR UPDATE`) y
      lee el alta en OTRA sentencia; valida en local (`no_admitido` /
      `revisar` sin llamar a sigrid-api), busca altas a mano por CIF +
      número (`ya_en_sigrid`), hace la previa (`commit=false`) y la compara
      con lo aprobado; en **simulación** se queda en `simulado`; en modo
      **real** (`ALTA_SIGRID_COMMIT` = literal `true`, lo pone el humano)
      graba UNA vez, sin reintento, y adjunta el PDF. Líneas: vinculadas por
      `ctrpro_ide`; sin vincular con producto genérico por familia
      (`QA9999` alquiler de maquinaria, `XA9999` medios auxiliares,
      `MA9999` el resto; `ALTA_SIGRID_PRODUCTO_POR_DEFECTO`), que el
      administrativo cambia en sv4 (`albaran_line_valuations.
      producto_sigrid`; revalorar lo conserva desde F-106, regla 20).
    - **Bloqueo**: con el alta `en_curso`, `incierto` o `registrado`
      (`ruesma_comun.alta_sigrid.ESTADOS_ALTA_BLOQUEANTES`) sv4 rechaza
      desaprobar, guardar, deshacer, borrar, purgar, revalorar, volver a
      buscar contratos, elegir producto y toda edición de líneas (409 / aviso
      «Registrado en Sigrid como {cod}…»), comprobándolo dentro de su
      transacción con el merge bloqueado y el alta leída en otra sentencia;
      sv3 no borra ni reprocesa un PDF reingresado con alta bloqueante (R45).
      Se desbloquea anulando en Sigrid y pulsando «Ya lo he anulado en
      Sigrid» (sv9 comprueba que el `con.ide` ya no existe ⇒ `anulado`).
    - **Usuario y empleado de Sigrid** (v8 y F-069, spec
      `specs/F-069-usuario-empleado-sigrid/`): el alta va a nombre de quien
      aprobó (UPN de Easy Auth, que manda sobre formulario y cuerpo en sv4).
      `usu`: la Entrada de la Lista de equivalencias
      `ALTA_SIGRID_EQUIVALENCIAS_USUARIO` (solo sv9; clave = Login, la parte
      local del correo de Ruesma), luego el Login casado con `dbo.usu.cod`,
      luego el Respaldo `ALTA_SIGRID_USUARIO_RESPALDO` (`pgris`); lectura caída
      o Respaldo vacío ⇒ `usuario_no_resuelto`. `empide`: la Entrada si es un
      empleado de alta, luego el único empleado de alta de `dbo.emp` con ese
      correo (`traele`), luego nulo y sigrid-api pone su defecto; nunca
      bloquea. Los Avisos de resolución quedan en `peticion_json.resolucion`
      (no viajan a sigrid-api) y el panel de sv4 los enseña como aviso.
      `ALTA_SIGRID_EMPIDE` se retiró. El número del proveedor se
      compara normalizado con `dca.entref` al buscar altas a mano.
    - **Las reglas compartidas viven en comun** (`ruesma_comun.alta_sigrid`):
      DESDE, Espera, «vinculada», «línea a registrar», producto efectivo y
      estados; sv4 y sv9 deciden con las mismas funciones.
    - **Precio y descuento a Sigrid (F-110, nov 2026; spec
      `specs/F-110-descuento-linea-sigrid/`)**. Guarda
      `ALTA_SIGRID_ENVIAR_DTO` (solo el literal `true`; apagada por defecto; MISMO
      valor en sv4 y sv9 por `AltaSigridEnvComun`; la enciende el humano tras
      desplegar). Apagada, todo como F-106: precio neto `|I| / |Q|` sin `dto`.
      Encendida, cada línea con descuento aplicable (0 < d ≤ 100) va con
      `dto = round(d, 2)` y el precio **bruto**: P a 6 decimales si
      `Q × P × (1 − dto)` da el importe al céntimo; si no, el despejado
      `I / (Q × (1 − dto))` (`ruesma_comun.alta_sigrid.linea_a_sigrid`, única
      definición para sv9, la ficha de sv4 y su JS). Las vinculadas, igual (sv9
      no valida el `dto` contra el `ctrpro`: lo hace sigrid-api con avisos
      informativos `precio_distinto_del_contrato` / `dto_distinto_del_contrato`).
      Si la línea con `dto` no cuadra a Sigrid o el precio no se despeja (100 %),
      `linea_no_cuadra` «a Sigrid: …» ⇒ `no_admitido` sin llamar a sigrid-api; si
      la previa no devuelve el `dto` pedido (± 0,005), `dto_distinto` ⇒ `revisar`.
      El `dto` solo lo aplica el **modo extendido** de `sigrid/albaran` (contrato
      v8.4, F-018 de sigrid-api): el clásico y `albaran-directo` lo ignoran sin
      error, y sv9 nunca los usa. La ficha enseña «A Sigrid: 12 × 0,645 € −7 %» y
      el panel la columna «Dto %».
    - **El panel de la ficha** (F-077, spec `specs/F-077-guardar-y-aprobar/`)
      tiene tres fases (`domain/services/alta_sigrid.fase_alta`): «Alta en
      curso…» solo mientras sv9 procesa la aprobación vigente (sin fila, fila de
      una aprobación anterior en estado repetible, o `en_curso` del mismo
      `approved_at_utc`, comparado como instante) y como mucho **5 minutos**
      desde la aprobación, sin nada del resultado anterior ni botones; pasados,
      error de tiempo («Sigrid no ha respondido en 5 minutos…», con «Solicitar
      alta» solo si `puede_solicitar_alta`); en otro caso, el resultado, con
      `no_admitido`, `revisar` y `error` pintados como error. Una fila anterior
      `ya_en_sigrid`, `registrado` o `incierto` es la respuesta (sv9 ignora la
      aprobación nueva). En «en curso» la ficha consulta cada 3 s `GET
      /api/documents/{id}/alta-sigrid/fase` (solo lectura: ni escribe el alta ni
      publica) y recarga una vez al cambiar. Todo motivo del alta se ve con su
      texto legible (`TEXTOS_MOTIVO_ALTA`, que un test contrasta con las fuentes
      de sv9) y el código en el `title`; los de una línea sin fila en la tabla
      del panel (p. ej. un rechazo local sin petición), como «Línea N: …» con N
      la posición de la fila en la ficha.
20. **Lo editado en las líneas manda** (F-065 fase 1, oct 2026). Spec:
    `specs/F-065-lineas-editadas-y-reparto/`; decisiones en
    `progress/spec_F-065.md` §v2. Lo aprobado es lo que sv9 da de alta, así
    que lo que deja el administrativo en una fila no lo deshace ningún otro
    guardado.
    - **Guardados separados**: el PUT del documento guarda SOLO la cabecera;
      `lines` y `valuation_line_updates` se aceptan (un `app.js` en caché) y se
      ignoran, y no se recalcula nada (se retiró `_recalc_valuation_importes`,
      que devolvía las filas a la cantidad leída: METALFIRE, 23 puertas en vez
      de 18). El PUT nunca desaprueba. Cada fila se edita con su PATCH, que
      lleva **solo los campos cambiados** (ausente = no cambia; `null` =
      vaciar); sin cambios no se escribe importe, su origen, descuento ni
      revisión. El importe solo se recalcula si cambia cantidad, precio o
      descuento (editar la descripción no reetiqueta un importe declarado).
    - **Cambiar la medición recalcula; teclear el importe despeja el precio**
      (F-106 R5–R12). Q, P o d cambiados ⇒ `I = Q × P × (1 − d)` y
      `importe_source = 'calculated'`, sea cual sea el origen del importe (antes
      un `declared_albaran` se quedaba: CECOIS). El PATCH admite `importe`: se
      guarda a 2 decimales y P = `unitario_despejado(I, Q, d)` (d no cambia); un P
      despejado distinto es un precio cambiado (Contrato → Nueva, en una Nueva su
      derivada). `importe` y `precio_unitario` a la vez, o un importe ≠ 0 con Q 0
      o d 100 %, son 422 sin escribir. `cuadrar` (`importe` | `precio`) es lo que
      mandan los botones «Recalcular importe» (como cambiar Q) y «Recalcular
      precio» (como teclear el I actual) de una fila que no cuadra; sobre una que
      cuadra no escribe nada. El PATCH escribe solo la fila y su derivada, nunca
      los originales (grises), y recalcula el total. En la ficha, al teclear el
      importe se repinta P a 6 decimales (y el importe en rojo si no se puede
      despejar); viaja `importe` si fue lo último tecleado de precio, importe,
      cantidad y dto, y si no, P solo si cambió (las tres vías de `enviarFila`).
    - **La ficha enseña si cuadra** (F-106 R13–R15): una fila a registrar que no
      cuadra va en rojo con la cuenta en el `title` («48 × 11,20 × (1 − 7 %) =
      499,97 ≠ 104,16») y sus dos botones (desactivados si está bloqueada o
      aprobada); una fila con blanca cuyo I ya no es el del albarán lleva «≠
      albarán: 104,16» (informativo); cada fila a registrar lleva «A Sigrid: 48 ×
      2,17 €» en el `title` del precio, y visible si difiere de P. El precio se
      pinta con sus decimales, hasta 6, al menos 2.
    - **Q en la unidad del precio**: la ficha enseña y edita Q =
      `cantidad_convertida ?? cantidad_albaran` e `importe = precio × Q × (1 −
      dto/100)`. Al editar Q, la convertida es Q y la del albarán se deriva
      (`Q / factor` si la conversión es reproducible; Q si no hay conversión; la
      de antes en otro caso, p. ej. contenedores de residuos):
      `review_models.cantidades_tras_editar`. Una fila editada nunca queda con
      la convertida nula (sv9 rechaza una vinculada sin ella). La ficha pinta
      el precio **aplicado** (`precio_unitario_final`), con el del contrato en
      el `title`.
    - **Aprobado = solo lectura**: toda escritura de sv4 sobre un aprobado
      (cabecera, filas, alta y borrado de filas, almacén, producto, traer,
      bloquear, revalorar, volver a buscar, deshacer) responde 409 «Albarán
      aprobado: desapruébalo para editar», comprobado en la misma sesión que el
      cerrojo de la regla 19 (`_exigir_editable`). La ficha sale en solo
      lectura con «Desaprobar para editar». Mover a la papelera y purgar no
      son edición y siguen con solo el cerrojo de la regla 19.
    - **Guardar = bloquear**: «Guardar» (o «Guardar todas», solo filas con
      cambios) aplica y marca `albaran_line_valuations.bloqueada` (DDL de sv6,
      sentencia defensiva en sv4); una fila bloqueada no se edita, reapunta,
      pasa a almacén, cambia de producto ni se borra (409 «Línea guardada:
      desbloquéala para editarla») y los masivos se la saltan. «Desbloquear»
      la libera; las dos acciones tienen «Deshacer». Aprobar no exige filas
      bloqueadas. Revalorar las conserva tal como estaban, bloqueo incluido
      (F-106 fase B, más abajo; absorbe F-058).
    - **Guardar y bloquear son independientes** (F-116, nov 2026): la ficha
      editable guarda sola, sin botón y sin recargar, al salir de CADA celda
      de una fila (el mismo PATCH de fila sin `?bloquear=1`: aplica con el
      recálculo de F-106, registra su edición y su «Deshacer», NO bloquea, y
      revalorar la conserva como cualquier fila editada) y al salir de cada
      campo de cabecera escrito a mano (fecha, número, forma de pago y notas:
      `PATCH /api/documents/{id}/cabecera`, solo ese campo, nunca el PUT
      entero, que pisaría lo que sv3 escribió después de abrir la ficha).
      Bloquear sigue siendo solo de los botones: «Guardar» de la fila,
      «Guardar todas», «Guardar» y «Guardar y aprobar», que bloquean las filas
      con cambios pendientes MÁS las autoguardadas en esa carga. Toda
      escritura de la ficha pasa por una cola en serie (`fetch` envuelto en
      `app.js`): los botones esperan a los autoguardados en curso, y salir de
      la página con escrituras sin terminar pide confirmación. Los fallos del
      autoguardado se marcan en el campo o la fila, sin `alert`.
    - **«Guardar» y «Guardar y aprobar» guardan antes las filas** (F-077,
      sustituye al aviso «Hay N líneas con cambios sin guardar» de F-065 R19):
      el PATCH de cada fila con cambios, en orden y con la misma validación de
      partida, y solo si todos van bien el PUT de cabecera. Al primer fallo se
      para (la fila en rojo con su motivo, sin PUT); las guardadas quedan
      guardadas y bloqueadas (no es atómico). Con filas guardadas, el aviso de
      la suma se relee del servidor antes de confirmar. Las tres vías de
      guardar filas usan la misma función de `app.js` (`enviarFila`).
    - **El ⚠ de la partida** (F-077) sale solo en filas Contrato con línea del
      albarán cuya partida leída no coincide con la de su línea de contrato, con
      el `title` «descripción · [Normalizada: X → Y, F-076] · No coincide con la
      partida leída en el albarán (X)» (la nota y el ⚠ se excluyen); nunca en
      Nueva, sintéticas, `manual` ni `reparto`, que no tienen lectura que
      comparar.
    - **Aprobar valida**: (F-143) una fila sin cantidad o sin importe ya no
      impide aprobar si queda alguna completa: la ficha avisa arriba («Líneas
      sin cantidad o importe: 3. No irán a Sigrid.», posiciones de la tabla de
      la ficha) y marca la fila, el listado lleva «⚠ N sin Sigrid» (también en
      los aprobados), los dos piden confirmación al aprobar y sv9 la omite con
      aviso. Con TODAS incompletas no se aprueba («Ninguna línea tiene cantidad
      e importe: no hay nada que llevar a Sigrid (líneas 1, 2)»). Si la suma de
      las filas no cuadra con la de lo leído, la ficha pide confirmación (no
      bloquea). Tampoco se aprueba con
      filas a registrar (importe ≠ 0) que no cuadran («Líneas que no cuadran
      (cantidad × precio × (1 − dto) ≠ importe): 3»; F-106 R16): las no
      comparables no cuentan, el «≠ albarán» no bloquea y una fila en almacén es
      una fila sin partida más (cuadra o bloquea). Revalorar, «Guardar y
      volver a buscar» o elegir otro contrato piden confirmación si hay filas
      tocadas a mano (`ruesma_comun.edicion_manual.es_fila_manual`, F-106 R22),
      ahora con «Revalorar conserva N líneas puestas a mano. ¿Continuar?»; también
      «Solo volver a buscar». «Traer líneas contrato» exige la cantidad de cada línea y crea
      filas válidas para sv9. El almacén (partida final vacía) nunca impide
      aprobar; una fila sin línea de contrato NI derivada sí («revalora»), porque
      la ficha no la pinta y sv9 la mandaría sin vincular.
    - **Origen Contrato / Nueva** (fase 2): la ficha dice «Contrato» (antes
      «Sigrid»). Cambiar la partida a una distinta de la de su línea de
      contrato, el precio unitario (también al editar el importe) o la unidad
      de una fila Contrato la pasa a Nueva (derivada `manual_override`) **sin
      confirmación**; vaciar la partida (almacén) o poner la de su línea no
      cambia el origen, ni la descripción, cantidad, descuento o código externo
      (`review_models.cambia_origen`). Al editar nunca se llama a la IA. El
      combo de partida ofrece «Almacén» y las partidas hoja de la OBRA
      (`/api/sigrid/partidas`, solo valores de la lista; sin partidas o con
      Sigrid caído, solo «Almacén»; mientras llegan, «Cargando partidas…»;
      elegir cierra la lista; al teclear queda marcada «Almacén» («al»…) o la
      primera partida que coincide, y Enter elige la marcada: sin marcada no
      elige nada. En la partida, Enter nunca guarda la fila ni acepta
      «Dividir»; una partida cambiada que no es de la lista no se envía por
      ningún guardado: queda en rojo; el servidor no la valida contra la
      obra). «Origen ✎» es la única vía de reapuntar:
      una línea de contrato deja la fila Contrato con su partida, unidad y
      precio (y, desde F-078, su descripción en la fila); «Nueva», Nueva con
      los valores actuales. La descripción de la fila ya no va «solo si se
      editó» (F-065 CR1/H1): la sustituye la regla 22.
    - **«Copiar sin casar → Nueva» siempre** (F-133, dic 2026): en la ficha
      editable el botón sale haya o no valoración y haya o no filas («Borrar
      todas» y «Almacén a todas las líneas», solo con valoración). Sin
      valoración, crea la cabecera `manual` y una fila `manual_override` por
      blanca sin fila; su partida es la leída traducida a la lista de la obra
      o, fuera de lista con UNA equivalente (F-117), esa (`partida_para_nueva`).
    - **Dividir** (fase 3; absorbe F-016): «Dividir» (o F7; F6 es del
      navegador) reparte una fila en 2–20 partes, cada una con su cantidad y
      su partida (combo de la obra; vacía = almacén); la última se rellena
      sola con lo que falta (solo lectura, en rojo si queda a 0 o de otro
      signo) y «Aceptar» solo si suman Q. `POST
      .../lines/{vid}/dividir`: 404 si la fila no es del documento, 409 con
      alta bloqueante, aprobado o fila guardada, 422 sin cambios si es
      sintética, sin línea de contrato ni derivada, con «revisa la cantidad»
      (se resuelve antes: la Q no es de fiar), Q nula o 0, una parte nula, 0 o
      de otro signo, la suma difiere de Q en 0,005 o más, o una parte saldría a
      0,00 € con importe en la original (sv9 no registra importes 0). Un `NaN` o
      `Infinity` en el JSON de dividir, editar una fila o traer líneas es 422
      (`allow_inf_nan=False`; el manejador de 422 los devuelve como texto). Modelo M1, **sin
      DDL**: la original es la parte 1 y cada parte k ≥ 2 es una fila
      `line_kind = 'reparto'` con `merge_line_id` nulo y `parent_merge_line_id`
      de la blanca de la original, sus campos copiados y en la valoración la
      descripción que enseña la original (la fijada, la de su línea o el concepto
      de su blanca: sv9 no tiene blanca que leer; desde F-078, la de
      `fila_a_guardar`, regla 22); `cantidad_convertida
      = qk`, `cantidad_albaran = ca0 × qk / Q` e importe `round(importe0 × qk /
      Q, 2)` (la última absorbe el redondeo: la familia suma lo de antes). El
      origen sigue la regla de editar: con la partida de la original, la de su
      línea de contrato o vacía, conserva origen y vínculo; con otra, Nueva con
      derivada `manual_override` propia (las partes de una Nueva siempre llevan
      la suya). Una transacción, total con `ROUND` y UNA entrada de «Deshacer»
      que borra partes y derivadas y devuelve la original. La ficha pinta
      «Parte k de N» bajo la original y, mientras la familia no sume lo que dice
      la blanca (en la unidad del albarán), un aviso que no bloquea. sv9 no
      cambia: una parte Contrato va vinculada a su `ctrpro_ide` (N partes al
      mismo `ctrpro` son N líneas, al final de la petición) y una Nueva sin
      vincular con producto genérico. El F7 de antes (duplicar) desapareció.
      La columna «Acciones» de la ficha va fija y pegada a la derecha
      (sticky): sus botones no salen nunca de la vista.
    - **Revalorar conserva lo editado a mano** (F-106 fase B, R19–R30; D8 = c del
      humano). Cada fila guarda su **edición** en
      `albaran_line_valuations.edicion_manual_json` (DDL de sv6, defensiva en sv4):
      `{"v": 1, "campos": {...}, "calculado": {...}, "fila_entera": bool}`, con los
      campos puestos a mano y sus columnas (`cantidad`, `precio_unitario` o
      `importe` —el último—, `descuento`, `codigo_partida`, `unidad`,
      `descripcion`, `codigo_externo`, `producto_sigrid`, `bloqueada`, `origen`) y
      la fila de sv6 antes de la primera edición (`calculado`: Q, P, d, I, su
      origen, partida, unidad, descripción y de dónde salió el precio). Las reglas
      viven en `ruesma_comun.edicion_manual` (`registrar_edicion`,
      `aplicar_edicion`, `leer_edicion`, `es_fila_manual`). **sv4 la escribe** en la
      misma transacción de cada vía que escribe una fila: PATCH (los campos
      cambiados; el importe con un P despejado; el origen si pasa a Nueva),
      «Origen ✎», almacén y «almacén a todas» (en el mismo UPDATE), producto
      Sigrid y bloquear/desbloquear; las filas que crea (Añadir, Traer, «+ a
      Sigrid», partes de Dividir) nacen `fila_entera`, y Dividir registra la Q
      nueva de la original. **sv6 la reaplica** en `replace_valuation` (toda
      revaloración): bloquea la cabecera (`FOR UPDATE`), lee las ediciones de la
      anterior y las aplica a su pareja (`merge_line_id`, o padre y
      `modifier_source` en una sintética única) con `recalcular_fila`, guardando
      en `calculado` lo que acaba de calcular; sin pareja la fila se conserva
      entera si su blanca existe o es una `fila_entera` sin blanca; si su blanca ya
      no existe se pierde y la cabecera lleva `ediciones_perdidas:N`. Una legada
      (sin edición y `es_fila_manual`) cuenta como `fila_entera`. Origen Nueva ⇒
      se recrea su derivada `manual_override` con su P; vinculada a una línea que
      no es del contrato nuevo ⇒ Nueva con su P y `front_contrato_cambiado`.
      Total y contadores salen de las filas finales; un PATCH sobre una fila que
      la revaloración reemplazó es 409 «La valoración ha cambiado: recarga la
      ficha». La ficha enseña «✋» con el `title` campo a campo («Cantidad: 48
      (calculado 10)»; una `fila_entera`, «✋ añadida a mano») y **«Volver a lo
      calculado»** (`POST .../lines/{vid}/volver-a-calculado`): restaura
      `calculado`, borra la edición, desbloquea y recalcula el total, con
      «Deshacer»; 409 en aprobado o con alta bloqueante; una `fila_entera` no lo
      tiene (se quita con «✕»); si la línea calculada ya no existe la fila sigue
      Nueva. El «✕» de una fila con blanca vuelve al revalorar (como antes).
    - **Fecha y número de la cabecera** (F-108, oct 2026; spec
      `specs/F-108-fecha-numero-editables/`). sv4 **guarda la fecha en
      `AAAA-MM-DD`** (lo que sella sv3 y lo único que admite sv9, `_RE_FECHA`)
      y **la enseña en `dd/mm/aaaa`**. Admite `d/m/aaaa`, `d-m-aaaa`,
      `d.m.aaaa` (día y mes de 1 o 2 cifras; año de 2 cifras ⇒ `20aa`) y
      `aaaa-mm-dd`, siempre día antes que mes; un día que no existe
      (`31/02/2026`) no se admite. La regla es del dominio de sv4
      (`domain/services/fecha_albaran.py`, estricta: es entrada humana) y la
      ficha la repite en `parseFechaEs` (contrastadas en test). El PUT
      normaliza la fecha (vacía ⇒ `NULL`) y recorta el número; una fecha no
      admitida o un número de más de 128 caracteres es **422 con `detail` de
      texto** y no cambia nada. La ficha editable tiene un botón
      **«Calendario»** que abre el selector nativo (`showPicker`; si no existe,
      el selector visible y con el foco) sin quitar la escritura a mano; al
      salir del campo reescribe la fecha en `dd/mm/aaaa` o la marca en rojo
      con el aviso, y «Guardar» / «Guardar y aprobar» con una fecha mala no
      envían nada. **No se aprueba** (ficha ni listado, 409) sin fecha
      `AAAA-MM-DD` real o sin número: «No se puede aprobar: falta la fecha del
      albarán» / «… falta el número de albarán» / «… la fecha del albarán no
      es válida: ábrelo y corrígela». El listado y las vistas crudas siguen con
      la fecha tal cual; las fechas guardadas antes en `dd/mm/aaaa` no se
      migran (se arreglan al guardar la ficha).
21. **El código de obra es canónico** (F-070, oct 2026). Spec:
    `specs/F-070-obra-con-cero-inicial/`; decisiones en `progress/spec_F-070.md`.
    Regla del humano: «es crucial que añada el 0 inicial si no es VAR ni
    POSTV2» (HERMANOS SAN JUAN: merge con `686`, los combos de sv4 vacíos).
    - **Un único punto**, `ruesma_comun.obras`: `normalizar_codigo_obra` da el
      canónico o `None` (3 cifras ⇒ `0` delante, también `900` ⇒ `0900`; 4
      cifras con `0` ⇒ igual; `VAR` y `POSTV2` en cualquier caja ⇒ en
      mayúsculas; lo demás ⇒ `None`) y `canonizar_codigo_obra` el canónico o,
      si no lo hay, el valor recortado. Los códigos sin cero viven solo en
      `CODIGOS_OBRA_SIN_CERO` (un test impide repetir los literales); otros no
      numéricos de Sigrid (`GG`, `POSTV`, `0578-B`…) no son canónicos.
    - **Dónde se aplica**: sv3 al SELLAR el merge y las crudas
      (`AlbaranNormalizer.normalize_obra_codigo`, obra del correo y del papel)
      y al escribir la obra deducida por texto; sv4 en las tres consultas a
      Sigrid por obra (proveedores, contratos y partidas: lo que no encaja va
      tal cual, el vacío no consulta) y al guardar la cabecera; sv9 en
      `cod_obra` del alta y sus motivos locales. Con VAR/POSTV2 válidas, la red
      de obra de sv3 ya no las descarta, el resolver no las sustituye y la
      búsqueda de contratos las busca y sella.
    - **Lo que no cambia**: sv2 y `ruesma_comun.contratos.origen_datos.normalizar_codigo`
      (forma de COMPARACIÓN de F-048, sin ceros), las SQL de Sigrid y los
      esquemas. Los merges ya guardados con 3 cifras **no se migran** (P3):
      los cubren sv4 al consultar y guardar y sv9 al dar de alta.

22. **La fila valorada es la fuente de verdad de la línea** (F-078, oct 2026).
    Spec: `specs/F-078-linea-guarda-lo-que-se-ve/`; medición y decisiones en
    `progress/spec_F-078.md`. Principio del humano: «Lo que está en la tabla es lo
    que debería estar guardado en BBDD, ya que lo ha puesto el humano. No es que
    sv9 tenga que buscar en muchos sitios, sino que esté bien guardado todo.»
    - **Cada campo de «Líneas a Sigrid», en su columna de la fila**: concepto →
      `descripcion_linea`; unidad → `unidad_contrato` (la de Q y del precio); Q →
      `cantidad_convertida ?? cantidad_albaran`; precio → `precio_unitario_final`;
      importe → `importe_calculado`; dto → `descuento_albaran_aplicado`; código
      externo → `codigo_externo`; partida → `codigo_partida_final` (vacía =
      almacén, regla 16). sv4 pinta cada campo de su columna, sin completarlo con
      la línea de contrato, la derivada ni la blanca: vacío = vacío (el importe nulo
      ya no lo calcula la plantilla). Su línea solo da el precio del contrato del
      `title`, la medición, la descripción de la partida, los avisos ✓/⚠ y la
      partida casada.
    - **Una regla, en comun**: `ruesma_comun.linea_valorada.fila_a_guardar`.
      Concepto: Contrato, el de la fila o el de su línea; Nueva con blanca, el de
      la fila o el del papel (P1 = (b): no el de su derivada); Nueva sin blanca
      (manual, reparto, sintética), el de su derivada o el de la fila; si no hay,
      el de la blanca. Unidad: la de su línea o la de la fila. Precio: el de la
      fila o el de su línea. Sin conversión (factor = 1): `unidad_albaran` vacía ⇒
      la unidad y `cantidad_convertida` nula ⇒ Q; con conversión (o factor nulo)
      no se tocan. La aplican **sv6** a cada registro antes del replace
      (`completar_registros`: toda rama del pipeline que persista líneas pasa por
      ahí, lo exige un test), **sv4** en toda vía que crea o reapunta una fila
      (`_materializar_fila_in_session`: «Origen ✎», «+ a Sigrid», «Traer líneas
      contrato», «Dividir»; una vía nueva solo tiene que llamarlo; «Añadir línea»
      nace vacía y así se ve) y el **relleno** de lo anterior
      (`scripts/rellenar_filas_f078.py` de sv6: solo lectura por defecto;
      `--aplicar` lo lanza el humano).
    - **El PATCH de fila** toma el estado actual solo de la fila, guarda la
      descripción cambiada en `descripcion_linea` en toda fila y la unidad
      cambiada también en `unidad_albaran` sin conversión. No aplica la regla: lo
      vaciado se ve vacío.
    - **Aprobar** (ficha o listado) no deja con filas a registrar sin vincular
      (`es_linea_vinculada`) sin descripción: «Líneas sin descripción: 3, 5».
    - **sv9 no busca en otras tablas**. El producto por defecto sigue
      sin guardarse (regla 19: sv4 y sv9 lo calculan igual). Fuera de F-078: la
      descripción editada de una Contrato vinculada no llega a Sigrid (F-079).
    - **sv9 solo da de alta lo que cuadra** (F-106 R17): lee también P y d de la
      fila (`SQL_LINEAS`); si una línea a registrar no cuadra (regla 13), el alta
      queda `no_admitido` con el motivo `linea_no_cuadra` (detalle con la cuenta y
      la referencia de la línea) sin llamar a sigrid-api; si cuadran, la petición
      es la de siempre, con cantidad y precio de `linea_a_sigrid`. Las altas ya
      grabadas se listan con `scripts/listar_altas_descuadradas_f106.py` (solo
      lectura; lo lanza el humano, que decide qué hacer con ellas).
    - **La edición también es de la fila** (F-106 fase B, regla 20): lo puesto a
      mano vive en `edicion_manual_json` de la propia fila y sv6 lo vuelve a
      aplicar al revalorar; ninguna otra tabla guarda overrides.

23. **La partida final es un código de la obra** (F-076, oct 2026). Spec:
    `specs/F-076-normalizar-partidas/`; medición y decisiones en
    `progress/spec_F-076.md`. Origen: sigrid-api rechazó con
    `partida_no_encontrada` los albaranes de T51 (leída `CI.04.18`, la obra tiene
    `CI.4.18`); sigrid-api compara sin mayúsculas ni espacios, pero no quita ceros.
    - **Dónde**: en **sv6, al valorar**, antes de IA4, de la rama `no_contract` y
      de las reglas (también al revalorar con `force`): lo que enseña la ficha es
      lo que manda sv9. `NormalizadorPartidas` resuelve la partida leída de cada
      línea contra las partidas HOJA de la obra con
      `ruesma_comun.sigrid.resolver_partida_obra`: exacta o normalizada con la
      clave `normalizar_partida` (NFKC, mayúsculas, separadores, sin ceros a la
      izquierda en segmentos numéricos) ⇒ el código TAL COMO FIGURA EN LA LISTA;
      si la clave es la de un código NO hoja (`03.02` capítulo), compuesta, sin
      candidata o con más de una ⇒ no se toca y la línea va a revisión
      (`partida_fuera_de_lista` / `partida_ambigua_en_obra`, no bloquea aprobar).
      Nunca por parecido, sufijo ni distancia (H1 de F-049), salvo la excepción
      de F-117 (siguiente punto).
    - **Partida equivalente en la obra** (F-117, nov 2026; spec
      `specs/F-117-partida-equivalente-en-obra/`, medición en
      `progress/spec_F-117.md`). Excepción a H1 aprobada por el humano el
      2026-11-05: para una lectura `fuera_de_lista` (no compuesta, no capítulo),
      `ruesma_comun.sigrid.equivalentes_partida` PROPONE las hojas equivalentes
      por dos reglas cerradas, sobre los segmentos de `normalizar_partida` del cod
      y del código completo de cada hoja: **letra** (la lectura no tiene ningún
      segmento con letra, la hoja sí, y cambiando `03A` por `3` coinciden:
      `CI.03.08` ⇒ `CI.03A.8`; nunca al revés, `01.03A.02` no va a `01.03.02`) y
      **sufijo** (lectura de 3 o más segmentos y la hoja termina en ellos:
      `04.01.07` ⇒ `02.04.01.07`; `01.07` no). Ni prefijo, ni distancia, ni
      descripción. sv6 la aplica SOLO si es única: valora con ese cod y la línea
      va a revisión no bloqueante con `partida_equivalente:<leída>><cod>` (en vez
      de `partida_fuera_de_lista`); con dos o más (0459: `CI.03A.n` y `CI.03P.n`)
      no toca nada, deja `partida_fuera_de_lista` y añade
      `partida_equivalente_ambigua:<c1>,<c2>…` (a lo sumo 5, `,+N`).
      `PARTIDA_EQUIVALENTE_ENABLED=false` (sv6) lo apaga sin redesplegar; necesita
      la lista de F-076 (`PARTIDAS_OBRA_NORMALIZAR_ENABLED`).
    - **Rastro** (regla 6): `codigo_partida_albaran` de la valoración conserva la
      leída; `codigo_partida_final` es la de la lista; motivo
      `partida_normalizada:<leída>><lista>` sin revisión.
    - **Una lista, en comun**: `ruesma_comun.sigrid.partidas` (subconjunto
      aprobado de F-049: SQL de sv4 + `con_obr.emp = 1`, hojas, clave, casado) y
      `CachePartidasObra` (por réplica: 6 h, 64 obras, fallo recordado 300 s).
      sv4 lee el combo de partidas de ahí (sin copia; truncada ⇒ `ok=false`) y su
      aviso ✓/⚠ de partida compara por la misma clave (`coincide_partida`: ✓ con
      nota «Normalizada: X → Y» si solo difieren en la forma).
    - **Sin lista** (sin `SIGRID_API_*`, obra vacía, sigrid-api caído, truncado, 0
      hojas): se valora como antes, WARNING y `partidas_obra_no_disponibles` en la
      cabecera sin revisión. `PARTIDAS_OBRA_NORMALIZAR_ENABLED=false` lo apaga sin
      redesplegar. sv9 no cambia: manda `codigo_partida_final`. Lo existente se
      corrige revalorando desde sv4 (lo editado a mano se conserva, F-106).
    - **Capítulo y código completo** (F-098, oct 2026; spec
      `specs/F-098-partidas-por-capitulo/`, T0 en `progress/explore_F-098_T0.md`).
      Una partida tiene DOS códigos: el **cod** (`obrparpar.cod`, `99.01.64`), que
      es lo que se guarda en `codigo_partida_final` y lo que sv9 manda a Sigrid, y
      el **código completo** (`CD.99.01.64`), que es lo que se enseña. El
      **capítulo** de una hoja es la raíz de su cadena (`CD`, `CI`, `CP`, `ANT.`,
      `CI.F2`…); el completo es el cod si ya empieza por el capítulo con límite
      (`CI.4.18`, `CD2.01`) o por la raíz alfabética del capítulo (`CI.01.01` en
      `CI.F2`), y si no, capítulo + cod con un `.` en medio salvo que el capítulo ya
      acabe en un signo (`CD.99.01.64`, `ANT.98.01`) (R3, P9). `casar_partida` casa
      también por el completo (motivo `completa`, que `resolver_partida_obra`
      trata como `normalizada` con el cod: `CD.99.01.64` ⇒ `99.01.64`); la guarda
      de no hoja mira también los completos de los no hoja (`CD.99.01` ⇒ fuera de
      lista). `misma_partida` (✓ de la ficha) y `mostrar_partida` (lo pintado)
      viven en comun.
    - **sv4 con F-098**: lee la lista por `CachePartidasObra` propia
      (`PARTIDAS_OBRA_TTL_S` 600 s, `PARTIDAS_OBRA_MAX_OBRAS` 64,
      `PARTIDAS_OBRA_FALLO_TTL_S` 60 s; con fallo, la caducada si la hay). La
      ficha pinta el completo (`partida_mostrada`) y guarda el cod: el combo filtra
      por chips de capítulo («Todas» por defecto, recordado por obra en el
      navegador, tope 100), manda el cod al guardar y al dividir, y `ReviewService`
      traduce a cod un completo tecleado antes de escribir (`traducir_partida`):
      sin eso, `CD.01.01` ≠ `01.01` pasaba la fila Contrato a Nueva. Lo guardado
      es siempre el cod.

24. **Proveedor por nombre: un solo criterio y nunca se elige en un empate**
    (F-073, oct 2026; incidencia 0694 del 2026-10-15: «FEYMACO, S.A.» y
    «TEYMACO, S.A.» empataban a 0,50 con HIERROS RODRIGO, S.A. y ganaba el
    primero). Spec: `specs/F-073-proveedor-por-similitud/`; decisiones P0–P7 en
    `progress/spec_F-073.md`.
    - **Criterio único** de sv3, `application/services/similitud_proveedor.py`
      (`similitud_razon_social`): lo usan el atajo por nombre del paso 1, el
      fallback global del paso 2, la propuesta de F-052, el candidato claro de
      F-062 (regla 17) y el script de verificación de F-052. Palabras sin
      acentos, con la puntuación como separador y sin palabras de una letra,
      formas jurídicas (lista cerrada) ni palabras vacías. Sin palabras, 0
      («S.A.» sola no casa). Contención del texto de palabras, 1. Si no, el
      máximo de las dos direcciones (fracción de palabras que casan): por
      subcadena con 3+ letras, a una edición (Levenshtein, la misma de F-062)
      con 5+ letras en las dos palabras, o por igualdad con 2. Es simétrico.
      La obra (`_resolve_obra`) sigue con `_match_score`.
    - **Elegir por nombre** (`elegir_por_nombre`, atajo del paso 1 y paso 2):
      agrupa por CIF normalizado y elige solo si el mejor llega a
      `HEADER_RESOLVER_MIN_SCORE` (0,5) Y saca al segundo CIF el margen
      (`margen_nombre` del constructor, 0,25, sin variable de entorno; los dos
      inclusivos). No depende del orden de llegada.
    - **Empate** en el paso 1: siguen los puntos de nombre y familia sin
      cambios, sobre todos los de la obra, pero el ganador solo se acepta si
      es uno de los empatados, por CIF normalizado (F-080, H4 de F-073): si la
      familia lo separa, `det_familia_obra` con aviso. Si gana un ajeno al
      empate o los puntos no deciden, va a revisión con el motivo
      `proveedor_nombre_ambiguo` (sin
      sufijo; la red no lo retira) y la nota `[AVISO] Proveedor sin CIF: el
      nombre leído '…' casa por igual con N proveedores…`, con hasta
      `HEADER_RESOLVER_NOTA_MAX_CANDIDATOS` en orden de puntos y CIF. En el
      paso 2 un empate no fija CIF ni deja nota (no pisa la del paso 1): solo
      se registra en el log, como la similitud del mejor y del segundo.
    - La red por CIF conserva sus reglas (la propuesta de F-052 sigue siendo
      el primero en empate). La propuesta de sv4 (`_proposeBest`) no está
      aquí: X4 de F-067.
25. **El importe del albarán manda; el pie es un control** (F-075, oct 2026;
    DISCOIN, obra 0686: un albarán con precios y sin contrato salía «Importe
    valorado —» y no se podía aprobar). Spec: `specs/F-075-importe-leido/`;
    decisiones del humano en `progress/spec_F-075.md` (PARADA 1 v2) y en
    `progress/impl_F-075.md` (opción A y M1, 2026-10-18).
    - **Importe del albarán** = suma con signo de los `precio_neto` leídos
      (sin IVA, regla 13); nulo si ninguna línea lo trae; **parcial** si
      faltan algunos (esas líneas no suman y nada las completa: ni el
      contrato ni `cantidad × precio`). Una sola definición:
      `ruesma_comun.importes.importe_albaran`, que usan sv3, sv4 y sv6.
    - **Sin contrato ⇒ valoración directa, traiga o no importes** (F-133,
      dic 2026; antes solo con importes). sv3 publica `q-valoracion` con
      `codigo_contrato` nulo si **no hay contrato seleccionado** y el merge
      tiene alguna línea (sin líneas, solo con `force`, F-115 R7, regla 26;
      con contrato seleccionado sin líneas, nada, como antes). El sobre
      `no_contract` de sv5 lleva `precio_neto_albaran`, `descuento_albaran` y
      `contexto_linea` deserializado (sin IA); sv6 (`ValoracionDirectaBuilder`)
      guarda una cabecera `no_contract` con `prompt_key` y motivo
      `valoracion_directa_albaran` y una línea por línea del albarán: sin IA ni
      contrato, importe = el leído (nulo y a revisión con
      `sin_importe_en_albaran` si no lo trae; nunca 0 ni `cantidad × precio`),
      factor 1, partida de la obra (regla 23, con la equivalente única de
      F-117) o almacén y una derivada `nueva_no_match` con `codigo_contrato=""`;
      pasa por `completar_registros` (regla 22). **Sintéticas de disparo
      leído a importe 0** (`sinteticas_sin_contrato`): por cada base de
      hormigón, incremento por año (con el de `fecha_albaran`), la red de
      código (consistencia, fibras /P/, fratasado, cemento SR), árido ≠ 20,
      fibras, «sin aditivo» y aditivos especiales leídos, tiempo de descarga
      (declarado o fin − inicio − 60 min) y carga incompleta señalada (hasta
      6 m³); en residuos, el incremento por LER con los contenedores
      sin contrato. Sin precio, `no_match` y a revisión
      (`sintetica_sin_contrato`); no cambian el total ni viajan a Sigrid
      mientras estén a 0; lo que solo tarifa el contrato no se inventa.
      Revalorar sustituye las automáticas y reaplica lo editado (F-106). sv4
      deja «Valorar ahora» siempre y, sin ninguna fila con importe ≠ 0, no
      enseña «valorado» («—», no «0,00 €»). Aprobar con filas sin importe o
      sin cantidad sigue la regla de F-143: si alguna fila tiene importe, se
      aprueba con aviso y sv9 la registra sin esas filas; sin ninguna, no.
    - **Con contrato, como siempre** (lo leído ya manda línea a línea): la
      valoración vincula la línea a su `ctrpro`. Si el `total_valorado` se
      aparta del importe del albarán (≥ 0,01 €: sintéticas o líneas sin
      importe), la cabecera va a revisión con
      `valorado_distinto_de_albaran:<valorado>!=<albarán>`; no se toca ningún
      importe.
    - **El pie** (`base_imponible`, `tipo_iva_pct`, `cuota_iva`,
      `total_albaran`) lo lee IA1 tal como está impreso, sv2 conserva el de la
      fase 1 si la fase 2 lo devuelve nulo y sv3 lo guarda en
      `albaran_documents` y en el merge. **Es un control, nunca una fuente de
      importes**: `PieGuardService` compara la suma de las líneas con la base o
      `total − cuota` (`PIE_TOLERANCIA_EUR`, 0,02) y, si no cuadra, motivo
      `pie_no_cuadra:<suma>!=<pie>` y nota; con solo el total no se compara
      (nunca se supone el tipo de IVA). No bloquea la aprobación.
    - **sv4 enseña una sola cifra**, «Importe»: la del albarán si trae importes
      (rótulo «albarán · sin IVA») y, si no, el valorado (rótulo «contrato»),
      con la marca ≠ si el valorado se aparta o el pie no cuadra.
    - **Lo leído manda hasta que el revisor cambia la medición** (F-106): el
      importe leído de una línea es el de la fila mientras nadie toque Q, P o d;
      cambiarlos lo recalcula (`calculated`) y la fila enseña «≠ albarán» con el
      leído, que nunca se modifica (las blancas son de solo lectura). Una fila que
      no cuadra no se aprueba (regla 20) ni se da de alta (regla 22). La misma
      expresión SQL portable ordena, filtra y suma en la tarjeta «Importe
      pendiente» y en las vistas Obras y Proveedores; una valoración sin
      filas no es un valorado.

26. **Cambiar el proveedor o la obra reinicia contrato y valoración** (F-115,
    oct 2026; regla del humano: «al cambiar proveedor debe reiniciarse el
    proceso de busqueda de contrato y valoracion pero no la generacion de
    nuevas lineas»). Spec: `specs/F-115-cambio-proveedor-reinicia-contrato/`.
    - **El contrato elegido es del albarán**: sus filas de
      `albaran_contratos_merge` tienen el CIF y la obra del merge, comparados con
      `ruesma_comun.contratos.contrato_es_del_albaran` (`normalizar_cif` y
      `canonizar_codigo_obra`; una fila legada sin CIF u obra no descalifica, un
      albarán sin CIF u obra no tiene contratos). Sin ninguna fila de ese código
      no se sabe y no se toca.
    - **Dónde se quita** (D1): sv4 al guardar la cabecera (el PUT solo acepta un
      contrato del albarán con el CIF y la obra de ese PUT; si no, NULL, origen
      NULL y fuera la nota «[AVISO] Contrato X elegido AUTOMATICAMENTE…», y el
      aviso dice «Proveedor cambiado: …» u «Obra cambiada: …») y sv3 al empezar
      cada enriquecimiento de contratos (también si faltan datos o Sigrid falla).
      Al cambiar la obra se conserva el proveedor y se buscan sus contratos en
      la obra nueva (D2).
    - **Se rebusca y se revalora, sin regenerar líneas**: el guardado relanza la
      búsqueda (F-052 D4-A, `force`); `reenrich_by_merge_id` no toca
      `albaran_lines_merge` ni llama a IA1/IA2; con `force` y sin contrato se
      revalora sin contrato (regla 25) y sv6 conserva lo editado a mano (F-106).
    - **Las filas del proveedor anterior no se borran** (D6): sv4 las oculta del
      bloque y del desplegable, y no carga líneas de una selección ajena.
    - **La ficha pregunta** antes del auto-guardado del combo si hay contrato o
      valoración (D3), y **no se aprueba** (ficha ni listado) si
      `albaran_valuations.contrato_codigo` no es el seleccionado (409, D4).
    - Aprobado o con alta bloqueante, el cambio se rechaza como siempre
      (F-065 R4, F-053 R25/R26).

27. **Residuos: contenedores de 3, 6 o 9 m³ y partida del capítulo de gestión
    de residuos** (F-111, nov 2026; reglas del humano del 2026-10-29; spec
    `specs/F-111-residuos-contenedores-y-partida/`).
    - **Tamaño del contenedor** (sv6 `residuos_container_calc.py`, prioridad 2
      de F-036 R22, que no cambia de orden). Fuentes: los m³ de las líneas
      «contenedor» de la tabla del contrato > `contenedor_m3` de IA3 > m³ de la
      descripción de la casada > estándar. **Si el contrato da tamaños, manda el
      contrato**: el más pequeño en el que caben los m³ (1 contenedor); si no
      caben en ninguno, paquetes de 6 si el contrato tiene el de 6 y, si no, del
      mayor. **Si no da ninguno**, los contenedores son de **3, 6 o 9 m³**: el
      más pequeño en el que caben (≤ 3 → 3, ≤ 6 → 6, ≤ 9 → 9, uno) y con más de
      9 m³, `ceil(m³ / 6)` de 6, **sin mezclar tamaños** (motivo
      `residuos_tamano_estandar=<t>m3`; el «6 por defecto» ya no existe). El
      **precio** es siempre el de la línea casada (el precio general del
      contrato): cambia la cantidad, no el precio. Si el tamaño elegido no es
      el que dice la descripción de la casada, la línea va a revisión con
      `residuos_tamano_distinto_de_casada=<elegido>/<casada>` sin tocar la
      casada. IA3 (`valuation_residuos`, paso 4) deja `contenedor_m3 = null`
      cuando el contrato no da el tamaño.
    - **Partida** (sv6 `partida_residuos.py`, tras la normalización de F-076 y
      antes de la valoración directa, IA4 y el build): una línea de familia
      efectiva `residuos` **sin partida leída** (vacía; `ALM` es una lectura)
      **no va a almacén**: se le busca partida en tres pasos, decididos una vez
      por documento (parte C, regla del humano del 2026-11-05: «que mire primero
      en las líneas del contrato si tiene partida; si es de gestión de residuos
      que coja esa, y si no que busque»). Las **partidas del contrato** son los
      `codigo_partida` de TODAS las líneas de contrato del sobre que casan con
      UNA hoja de la obra (`resolver_partida_obra` exacta o normalizada, sin
      cod repetido; nada de parecidos). **Paso 1**: las del contrato que son del
      capítulo de gestión de residuos (`ruesma_comun.sigrid.candidatas_residuos`:
      hojas con un ANTECESOR «GESTIÓN … RESIDUO…», sin las de ajuste; reconoce,
      no elige) ⇒ rastro `partida_residuos_contrato:<cod>`. **Paso 2**: si
      ninguna lo es, todas las del contrato (p. ej. `CI.03A.7`, MAQUINARIA
      AJENA › CONTENEDORES) ⇒ `partida_residuos_contrato_hoja:<cod>`. **Paso
      3**: si el contrato no aporta ninguna, las hojas del capítulo ⇒
      `partida_residuos:<cod>`. En cada paso, con **una**, esa, sin IA; con
      **dos o más**, la IA de sv5 elige por significado SOLO entre esas, en UNA
      llamada por documento (`POST /v1/albaranes/partida-residuos`, proveedor y
      modelo de IA4; solo vale un código del conjunto, `null` si duda). Si en el
      paso 1 o 2 la IA no elige (o falla), la línea **cae al paso 3** con el
      rastro sin revisión `partida_residuos_contrato_sin_eleccion:<cods>`: como
      mucho dos llamadas a la IA por documento. Los rastros de asignación van
      sin revisión y `codigo_partida_albaran` vuelve a la lectura (vacía). Sin
      capítulo, sin candidata, con la IA caída o sin lista de la obra: a
      revisión con `partida_residuos_sin_capitulo` / `_sin_candidata` /
      `_ia_fallo` / `_sin_lista` y **nunca** `almacen_sin_partida` (la partida
      queda vacía y el revisor elige a sabiendas). La obra se lee una vez por
      valoración y la lista sale de la misma caché que F-076.
      `PARTIDA_RESIDUOS_ENABLED=false` (sv6) apaga la parte de la partida; la del
      tamaño no tiene interruptor. Lo ya valorado cambia solo al revalorar.

28. **La recepción del correo es la referencia del AÑO; la fecha la lee la IA y
    nadie la corrige** (F-112, nov 2026; decisión del humano: «la fecha la lee
    la IA», y «ia2 revisara tambien la fecha [...] el problema vendra cuando
    estemos en un cambio de año»). Spec: `specs/F-112-anio-fecha-albaran/`.
    - **La referencia**: el día de `ContextoCorreo.recibido_utc` (el
      `receivedDateTime` de Graph que sv1 deja en el blob del correo desde
      F-048) pasado a **Europe/Madrid** (un correo de las 23:30 UTC del 31-12 es
      del 01-01). La calcula el worker de sv2 UNA vez
      (`application/services/fecha_recepcion.py`, `fecha_recepcion_de`) y la da
      igual a las dos fases. Sin correo o sin `recibido_utc` válido, sin
      referencia (nota fija), nunca «hoy». Al prompt solo llega la fecha ISO.
    - **IA1** la lee en `{fecha_recepcion}`, tras la regla de `fecha` del task de
      `albaran_factura_es`; **IA2** la revisa SIEMPRE en su sección «Fecha del
      albarán (revisión obligatoria)» (`{revision_fecha}` en los cuatro
      `albaran_revision_fase2_*`), con razonamiento `anio_fecha_recepcion` si
      corrige el año. Las dos con la misma **Regla del año** (una constante): la
      fecha es igual o algo anterior a la recepción; día y mes del papel
      posteriores a los de la recepción ⇒ año anterior (28-12 con correo del
      03-01); un año legible y plausible del papel manda; el año nunca sale de
      una norma impresa (R.D. 553/2020).
    - **Nadie corrige la fecha en código**: sv2 pasa la `cabecera.fecha` de la
      IA tal cual. Las redes siguen como estaban: sv3
      `fecha_albaran_fuera_de_rango` y sv9 `fecha_no_plausible`; la corrección
      a mano es de sv4 (F-108). Lo mide `python -m evals.comparar_fecha`.
29. **Un albarán de varias páginas es un documento** (F-074, nov 2026). Spec:
    `specs/F-074-albaran-varias-paginas/`. sv1 pide a la IA (Gemini) qué páginas
    van juntas: una llamada por PDF de 2+ páginas
    (`application/services/segmentacion_service.py`,
    `infrastructure/ia/segmentador_llm.py`, prompt `config/prompt_segmentacion.yaml`).
    La IA propone; el código solo separa (confianza baja, número ilegible o
    distinto, copia, otro proveedor u obra, grupo de más de 10 páginas) o vuelve
    al troceo por páginas si la IA falla. Nunca se junta entre correos. Un grupo
    sale como `{stem}__pages_{desde}-{hasta}_of_{N}.pdf` con `page_number = desde`
    y `page_hasta`, `segmentacion` y, si es copia, `copia_de_pagina` en el `meta`;
    una página suelta, con los bytes y el nombre de siempre. Apagada por defecto
    (`SEGMENTACION_ENABLED`); sin backfill. Lo prueba en local
    `python -m scripts.probar_segmentacion`.
    **Bloque B**: con `SEGMENTACION_CORREO_ENABLED` (apagado por defecto, y apagado
    si el A lo está), una llamada por correo con sus PDF e imágenes JPEG/PNG: los
    adjuntos directos son una unidad y cada correo adjunto, otra con sus
    documentos de nivel 1 (nunca se juntan entre sí). Las páginas de la unidad van
    en un PDF (`infrastructure/document/union_documentos.py`, Pillow para las
    fotos) y se agrupan con las mismas reglas; un grupo de un solo fichero sale
    como en el bloque A, y uno que junta ficheros, como
    `{stem del primero}__correo_{desde}-{hasta}_of_{T}.pdf` con `union_adjuntos`
    en el `meta`. Si la unidad no se puede segmentar, cada fichero va por el
    bloque A. Lo prueba `python -m scripts.probar_segmentacion --correo`.
30. **Alias de proveedor: si el leído no tiene contrato en la obra, se busca
    con su alias** (F-142, dic 2026; petición del humano: «sino se encuentra
    contrato del proveedor en la obra que busque su alias»). Spec:
    `specs/F-142-alias-proveedor/`. Caso real: en la 0711 la IA lee «HORMIGONES
    Y ARIDOS CORREDOR» (B83814855) y el contrato CTSU26/0085 es de «HORMIGONES
    DEL CORREDOR» (B84200617), la empresa del grupo que factura.
    - **Dónde viven**: tabla `proveedor_alias` de la BBDD `albaranes` (sv3 la
      crea en `phase2_ddl`; par canónico `cif` < `cif_alias`). Al crearla, y
      solo entonces, se siembra el par de Corredor: quitarlo no lo resucita.
      sv4 los gestiona en la pestaña «Alias» (`/alias`): alta con los dos CIF
      vivos en Sigrid (búsqueda de F-114), edición, baja y **sugerencias** de
      los cambios de proveedor hechos a mano (instantánea del «Guardar» en
      `undo_log` frente al merge) que se repiten en `ALIAS_SUGERENCIA_MIN`
      (3) albaranes; sin CIF propios ni CIF parecidos (distancia ≤ 2: es una
      lectura errónea, regla 17). Nada se crea sin que lo confirme una persona.
    - **Regla pura** en comun (`ruesma_comun.proveedores.alias`): simétrico
      y solo directo (A~B y B~C no dan A~C); nunca un CIF propio (regla 18).
    - **Orden de la búsqueda** (`ContratoEnrichmentService`, las tres rutas
      del pipeline y el «Volver a buscar»): caché con el leído → Sigrid con
      el leído → caché con cada alias → Sigrid con cada alias; se para en el
      primero que da contratos (`force_refetch` se salta la caché). **El
      leído siempre gana** (orden corregido tras la review 1, humano
      2026-12-16): una caché del leído sin PDF o fuera de vigencia va a
      Sigrid con el leído, nunca al alias. Con
      contratos del leído, los alias ni se consultan: cada empresa conserva
      sus contratos en las otras obras. Varios alias con contrato en el mismo
      paso ⇒ ninguno, nota `[AVISO] Alias` con los candidatos y sello
      `ninguno`. Si Sigrid falla, sello `error` con el leído y sin alias.
    - **El albarán pasa al alias** (D1): en una transacción, antes de guardar
      los contratos, `proveedor_cif` y `proveedor_nombre` son los del alias,
      `proveedor_cif_origen = 'alias'` (sv4 lo puntúa como dato fiable), el
      motivo informativo `proveedor_alias:<leído>><alias>` y la nota `[ALIAS]
      Proveedor`; `review_required` no cambia. Es el CIF que sv9 manda a
      Sigrid con el contrato, y el sello lleva el alias (el «Guardar» de sv4
      no relanza la búsqueda). Lo leído queda en motivo, nota y fila cruda.
      Si el revisor elige otro proveedor, la siguiente pasada retira motivo y
      nota; si el nuevo sigue sin contrato y tiene alias, se vuelve a aplicar.
    - Sin alias en la resolución sin CIF (por nombre, reglas 17 y 24) ni en
      el combo de la ficha.
31. **Obras contenedor: VAR y postventa** (F-137, dic 2026; regla del humano: «VAR
    30» en «Sección/Obra» es la obra VAR e «imputar a la partida 30 todo. Es como
    las obras de postventa»). Spec: `specs/F-137-obra-var-postventa-partida/`.
    - **IA1 interpreta** (sección «Obras contenedor: VAR y postventa» del task de
      `albaran_factura_es`, que fase 2 recibe por `{prompt_fase_1}`): «VAR 30»,
      «VAR-30» o «VAR.30» en la casilla de obra o sección o en la cabecera ⇒ obra
      `VAR` y partida `30` (solo el número). «POSTV2-0489», «POSTV-489», «POSTV2
      0593-B» o «postventa» con un código de obra ⇒ obra `POSTV2` y
      `codigo_imputacion` = la obra reparada a 4 cifras, con la letra final como
      esté escrita. Un número de obra sin mención de postventa es esa obra.
    - **D3 = b**: en una obra contenedor su código va a **todas** las líneas, también
      a las que traen un código manuscrito propio y a los complementos. La sección
      de imputación manuscrita remite a esta regla con una sola frase.
    - **Correo (D4 = a)**: una obra contenedor con su código en el correo va a
      `lectura_correo.obra_codigos` solo como `VAR`/`POSTV2` (el resolver de F-048
      la sella como cualquier obra, `correo_unico`); su código va a las líneas
      solo si el papel no trae una obra contenedor con el suyo. «Nunca la
      partida» del correo sigue, con esta única excepción.
    - **La partida de postventa** (`ruesma_comun/sigrid/postventa.py`, la aplica
      sv6 en `NormalizadorPartidas` cuando `es_obra_postventa(obra)`):
      `resolver_partida_postventa` = `resolver_partida_obra` (F-076) y, si no
      casa, la hoja cuyo **cod** tiene la misma `clave_obra_reparada` (`593.B` ≡
      `0593B`, `489` ≡ `0489`) y, si no hay, la hoja cuya `descripcion` cita un
      código de obra con esa clave (D7: sin revisión). Dos o más ⇒ `ambigua`;
      nunca por prefijo (`0593` ≠ `0593B`). Mismo rastro que F-076/F-117, sin
      motivos nuevos; sin lista, `partidas_obra_no_disponibles`. En Sigrid el
      código de la obra reparada está en el cod de la hoja (medido el
      2026-12-11), no en la descripción.
    - **Lo que no cambia**: VAR no necesita código (`30` casa exacta con la hoja
      `CD.30`, que sv4 pinta así); sv3 normaliza el código como siempre
      (`0593-B` ⇒ `0593.B`) y sella la obra con F-070; la lista de obras de IA1
      sigue sin VAR/POSTV2; sv5, sv4, sv9 y los schemas, igual. Sin código, las
      líneas van a almacén como hoy; con código no encontrado, a revisión
      (`partida_fuera_de_lista`), nunca a almacén. Los literales `VAR`/`POSTV2`
      siguen solo en `ruesma_comun/obras/codigo.py` (`OBRA_VARIOS`,
      `OBRA_POSTVENTA`, F-070 R5).
    - **Nota para F-049** (pendiente): su §9 de `azure-apps/albaranes.md` excluye
      VAR y POSTV de la lista de partidas en el prompt. Quien la retome debe
      conservar estas obras (F-070, F-137).

32. **Un contrato único por contrato de Sigrid** (F-141, dic 2026). Spec:
    `specs/F-141-traer-lineas-contrato/`. `albaran_contratos_merge` guarda cada
    contrato UNA vez (identidad `sigrid_ide` o, sin él, código, CIF y obra) y
    `albaran_contrato_lines_merge`, una línea por `ctrpro`; el documento tiene sus
    contratos por **vínculo** (`albaran_documento_contratos`). `document_id` de los
    contratos queda obsoleto (lo llevan solo las copias anteriores a la
    migración). «Los contratos del documento» y «el contrato del documento con el
    código X» se leen en UN sitio, `ruesma_comun.contratos.del_documento`
    (vínculos ∪ copias hasta la fase 3; con varios del mismo código, el de mayor
    `id`), que usan sv3, sv4 y sv5. sv3 refresca en su sitio (sin cambiar ids) y
    marca `baja_en_sigrid_utc` la línea que ya no viene de Sigrid (nunca la
    borra: las filas la apuntan); la caché solo vincula. Borrar un documento
    borra sus vínculos, no el contrato. La ficha ofrece y acepta solo las líneas
    vigentes del contrato del documento (todo o nada, 400 con los ids). La fila
    guarda lo valorado: un cambio de precio en Sigrid no la toca, y la ficha lo
    avisa. La migración de las copias es un script MANUAL de sv3
    (`scripts/unificar_contratos_f141.py`) que crea los índices únicos
    `uq_contratos_sigrid_ide`, `uq_contratos_identidad` y
    `uq_contrato_lineas_sigrid_ide`.

## Acceso a datos y sistemas externos

- **PostgreSQL `albaranes`** (Azure Flexible Server compartido
  `psql-albaranes-rs9k2`): sv3 dueño del schema (también del DDL de
  `albaran_altas_sigrid`, F-053, y de `proveedor_alias`, F-142, que sv4 lee y
  escribe); sv4 lectura+escritura de revisión (lee el alta, nunca la escribe); sv5 SOLO lectura; sv6 dueño de las 3 tablas de
  valoración (columnas `producto_sigrid` y, desde F-106, `edicion_manual_json`,
  que escribe sv4) y lee `obra_codigo`
  del merge (F-076, regla 23); sv9 lee merge y
  valoración y escribe SOLO `albaran_altas_sigrid`; sv1 solo `workflow_runs`. Cambios a nivel de servidor afectan a otros
  proyectos: prohibidos desde aquí.
- **Sigrid (ERP)**: SOLO vía `sigrid-api` (function key), nunca SQL directo.
  Leer: cualquier servicio (sv3, sv4, sv9; desde F-076, sv6: solo `sql/read`
  de las partidas de la obra, con caché; y sv2, la lista de obras activas del
  prompt de IA1 por `sql/read`, con credenciales en Azure desde F-085). **Escribir: SOLO sv9** (F-053), con el alta de
  albarán (`sigrid/albaran`, modo extendido) y `concepto-grafico`, nunca
  `sql/write`, y solo con `ALTA_SIGRID_COMMIT=true`, que activa el humano;
  desde local, nunca (en local `ALTA_SIGRID_COMMIT` no se pone).
  La instancia admite **500.000 filas por petición** (`MAX_ALLOWED_ROWS`,
  leído en Azure el 2026-09-30; `azure-apps/sigrid_api.md` §4.1). El 1.000
  que cortaba listas en silencio era el `max_rows` por defecto del cliente
  de sv3, no un tope de sigrid-api (F-052). El balanceador corta a los
  230 s: lo que acota una lectura es su `timeout_s` (30 s por defecto), no
  el número de filas. Reglas de lectura (F-052):
  - **`truncated` nunca en silencio**: cada consulta declara su
    `PoliticaTruncado` (`NO_TOLERA` lanza `SigridRespuestaTruncada`,
    `TOLERA` usa las filas con WARNING); se comprueba con
    `ruesma_comun.sigrid.comprobar_truncado`.
  - **Agregar en SQL antes que paginar**: pedir el grano que se usa (una
    fila por proveedor con `WITH` + `FOR XML PATH`, no una por línea).
  - **Paginar con `ruesma_comun.sigrid`** (`con_paginacion` +
    `leer_paginado`: `ORDER BY` estable, `max_rows = página + 1`, tope de
    páginas). Página máxima `PAGINA_MAXIMA` (499.999), para que ninguna
    petición pase de `MAX_FILAS_POR_PETICION` (500.000).
- **Microsoft Graph**: buzón M365 (sv1) y SharePoint (sv3/sv4/sv5) con
  `GRAPH_KEY`. SharePoint es el almacén durable de documentos.
- **APIs LLM**: Anthropic/OpenAI/Gemini (sv2 y sv5, flags `ENABLE_*`); sv1 usa
  Gemini para la segmentación de F-074 (`SEGMENTACION_ENABLED`, `SEGMENTACION_MODELO`,
  regla 29), con la misma clave de Key Vault que sv2 y sv5.
  Las claves llegan por entorno/Key Vault, jamás en código ni en specs.
  Qué gobierna cada fase (F-085; valores vigentes, cuota y vuelta atrás en
  `azure-apps/albaranes.md`, «Modelos de IA por fase»):

  | Fase | Servicio | Proveedor | Modelo |
  |---|---|---|---|
  | IA1 | sv2 | `IA_PRIMERA_FASE` | el `*_MODEL` de ese proveedor (hoy `GEMINI_MODEL`) |
  | IA2 | sv2 | `IA_SEGUNDA_FASE` (defecto `openai`) | ídem (hoy `OPENAI_MODEL`) |
  | IA3 | sv5 | `IA3_PROVIDER` (vacía: TODOS los habilitados, primario claude > gemini > openai) | ídem (hoy `OPENAI_MODEL`) |
  | IA4 | sv5 | `IA4_PROVIDER` (vacía: el primero habilitado) | ídem (hoy `OPENAI_MODEL`) |

  IA2 corre **siempre**: el worker de sv2 hace fase 1 + fase 2 sin condición
  (`WORKER_CON_FASE2` no la lee nadie: se quitó de `create_capps.ps1`, pero en
  Azure sigue declarada con `false`, sin efecto, hasta P2). sv5 habilita OpenAI desde
  F-085 (`ENABLE_OPENAI=true`, misma clave de Key Vault que sv2: la cuota de
  OpenAI es compartida) y no arranca si `IA3_PROVIDER`/`IA4_PROVIDER` nombran un
  proveedor desconocido o apagado; al arrancar escribe
  `[svc5][wiring] IA3=<proveedor>/<modelo> IA4=<proveedor>/<modelo> forzar_herramienta=<bool>`.
  sv5 lee `ANTHROPIC_FORZAR_HERRAMIENTA` (F-086; defecto `true`, la herramienta
  forzada de siempre): un Claude 5.5 en sv5 necesita `ANTHROPIC_FORZAR_HERRAMIENTA=false`,
  porque su API rechaza con 400 el `tool_choice` forzado. sv2 no la lee y sigue
  forzando la herramienta.
- **Colas y blobs**: Azure Storage en la nube; **Azurite en local**
  (`COLAS_CONNECTION_STRING`) — desde local nunca contra las colas reales.
- Los unit tests no tocan NINGUNO de estos sistemas: mocks y fixtures.

## Infra y despliegue

`infra/` gestiona SOLO el despliegue de Azure (el real); el local de pruebas
no usa estos scripts. Detalle completo del despliegue, troubleshooting y
rollback: `docs/referencia/dominio_negocio_albaranes.md` §6–§7.

- Azure Container Apps (Spain Central), registro `acralbaranesdev` (admin
  deshabilitado: acceso por managed identity), secretos en Key Vault
  referenciados desde cada Container App.
- **Modo single de revisiones** (dos revisiones activas = dos consumidores
  de la misma cola con imágenes distintas) y **`comun` horneado en cada
  imagen**: tocar `ruesma_comun` obliga a reconstruir sv2, sv3, sv5 y sv6
  — un fix en comun sin rebuild no existe en Azure. Excepción conocida:
  `ruesma_comun.sigrid` y `ruesma_comun.obras` (F-052, F-070) solo los
  importan sv3, sv4, sv9 y, desde F-076 (comun 0.8.0, `sigrid.partidas`), sv6.
  F-076 despliega en orden `set_partidas_sv6.ps1` → sv6 → sv4 (sin DDL ni
  cambio de mensajes). F-098 (comun 0.9.0: capítulo, código completo, motivo
  `completa`) despliega **sv6 → sv4**, sin DDL, sin cambio de mensajes ni de
  sigrid-api y sin script de configuración (las variables `PARTIDAS_OBRA_*` de
  sv4 tienen defecto); sv9 no se redespliega (manda la final tal cual, R30).
  En F-052 se reconstruyeron en orden **sv3 → sv4**
  (sv3 aplica el DDL de `contratos_busqueda_*` que el ORM de sv4 lee); el
  cambio de `obras` de F-070 no lleva DDL ni contrato de mensajes y vale en
  cualquier orden: recomendado **sv4 → sv3**, y sv9 sale con F-053 desde un
  `dev` que ya contenga F-070 (regla 21). F-053 toca
  comun ⇒ todas las imágenes, en orden **sv6 y sv3 → sv9 → sv4** (sv6 la
  columna `producto_sigrid`, sv3 la tabla del alta; sv9 sale con DESDE vacía
  y `ALTA_SIGRID_COMMIT=false`, `create_capps_sv9.ps1`, máximo 1 réplica);
  DESDE se pone después en sv9 y sv4 a la vez con `set_alta_sigrid.ps1`
  (`infra/README_capps.md`).
- Scripts en `infra/`: `fase1_infra.ps1` (provisión), `add_secrets.ps1`,
  `create_capps*.ps1`, `build_images.ps1` + `deploy.ps1` (redespliegue).
  `build_images.ps1` espera los repos como hermanos: desde el monorepo,
  pasarle `-ProjectsRoot <monorepo>\services`.
- Imágenes con **tags fechados** (`rYYYYMMDD-HHmm`), nunca reescribir tags.
- Los IDs de suscripción/tenant/MI están **redactados** en los scripts
  versionados; los valores reales viven en `infra/*.local.ps1` (gitignored).
- `.env` nunca viaja: ni a git ni a una imagen.
