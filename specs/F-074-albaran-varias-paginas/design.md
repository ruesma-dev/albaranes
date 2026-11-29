# F-074 · Un albarán de varias páginas es UN albarán — diseño (v3, 2026-11-26)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (decide qué escribe sv9
en Sigrid, en real desde el 2026-10-20: juntar dos albaranes distintos pierde uno) y **3** (secreto nuevo
`gemini-key` en `ca-sv1-intake`). Cambios de v3: `progress/spec_F-074_v3.md`; evidencias: `…_refresco.md` y `spec_F-074.md`.

## 1. Dónde se decide y por qué (resumen)

**En sv1, antes de extraer, con una llamada de IA** (D1): por PDF multipágina (bloque A) o, tras su
interruptor, por unidad de correo (bloque B). Aguas abajo nada cambia: un grupo es un documento más e IA1 ya
procesa «el documento completo». Descartados (`progress/spec_F-074.md` §3): juntar en sv3, segmentar en sv2
y un servicio nuevo con cola. **Regla del humano → código**: «mismo PDF o mismo correo» = bloque A y unidad
del B (D10, D13); «mismo número» = R6 estricta (D11); «productos e importes diferentes» = copia (R27); «misma
obra y proveedor» = R28; todas solo separan (R1). **Límite de servicio**: qué documentos trae un correo es
**ingesta** (sv1); nada de lo leído se persiste. sv1 gana una dependencia externa (Gemini).

## 2. Ficheros a crear (en `services/albaranes-email/` salvo el script de infra)

- A: `domain/models/segmentacion.py` (§4), `domain/ports/segmentador_paginas.py` (`SegmentadorPaginas`),
  `application/services/segmentacion_service.py` (§5), `infrastructure/ia/{__init__,segmentador_llm}.py` (§6),
  `config/prompt_segmentacion.yaml` (`instrucciones`, `texto_usuario`, `texto_usuario_correo`: R18, R29),
  `scripts/probar_segmentacion.py` (estilo de `scripts/medir_f113_octet_stream.py`: `python -m`, `main(argv)`
  testeable, dependencias inyectables), `infra/set_segmentacion_sv1.ps1` (UTF-8 con BOM y CRLF) y
  `tests/test_f074_{agrupar,troceo,servicio,pipeline,segmentador_llm,cableado,script}.py` (`test_f074_rN_…`).
- B: `domain/models/unidad_correo.py` (§9.3), `infrastructure/document/union_documentos.py` (§9.2) y
  `tests/test_f074_b_{planificar,union,pipeline,script}.py`.

## 3. Ficheros a modificar

- `infrastructure/document/pdf_page_splitter.py` — `PreparedDocument` gana `page_hasta` y `segmentacion`
  (`None` por defecto, al final); nuevos `contar_paginas` y `split_por_rangos` (§7). `split` no cambia.
- `application/pipelines/polling_pipeline.py` — `__init__` gana `segmentacion`, `union` (los dos `None` por
  defecto) y `segmentacion_correo: bool = False`. Bloque A en `_ingerir` (§8), B en `_process_message` (§9.1);
  el bloque F-113 se extrae tal cual a `_mime_real(...)`; `_submit_page_to_orchestrator` añade las claves de
  R16 solo si `prepared.segmentacion` no es `None`. Docstring del módulo al día.
- `config/settings.py` — `segmentacion_enabled` (`False`), `gemini_api_key`, `segmentacion_modelo`
  (`gemini-4-argon`, D7), `_confianza_min` (80), `_max_paginas` (30), `_max_paginas_grupo` (10),
  `_prompt_path` y, bloque B, `segmentacion_correo_enabled` (`False`); alias = el nombre en mayúsculas.
- `main.py` — `construir_segmentacion(settings) -> SegmentacionService | None` (testeable): `None` y log
  `segmentacion=DESACTIVADA (<motivo>)`, o el servicio con `SegmentadorLlm` y `GeminiGenAiVisionClient(api_key,
  retry_policy=RetryPolicy(max_retries=1))` y log `segmentacion=ACTIVA modelo=…` (sin la clave). B: log
  `segmentacion_correo=ACTIVA|DESACTIVADA (<motivo>)` (R37) y `UnionDocumentos()` solo si está activo.
- `requirements.txt` del servicio **e** `infra/manifests/sv1/requirements.txt` (el de la imagen, `comun[azure]`
  sin `llm`): `google-genai>=1.0` y `PyYAML>=6.0` (A; PyYAML por el prompt, D-1 del humano 2026-11-27) y la
  librería de D12 (B), sueltas para no meter anthropic ni openai.
- `infra/create_sv1.ps1` — secreto `gemini-key=$(KvRef 'GEMINI-API-KEY')`, `GEMINI_API_KEY=secretref:gemini-key`,
  `SEGMENTACION_ENABLED=false` y `SEGMENTACION_CORREO_ENABLED=false`. `infra/README_capps.md`: un párrafo.
- `docs/ARCHITECTURE.md` (regla 9 remite a la nueva **29**, §11; «APIs LLM»: «sv1 (segmentación), sv2 y sv5»)
  y `azure-apps/albaranes.md` (**§16** nueva y fila de sv1 en §14; commit aparte allí, otro para el bloque B).

## 4. Domain · `domain/models/segmentacion.py` (puro, sin E/S)

```python
class LineaResumen(BaseModel):            # extra="forbid"
    cantidad: float | None = None;  importe: float | None = None
class PaginaSegmentada(BaseModel):        # extra="forbid"
    pagina: int = Field(ge=1);  inicia_albaran: bool;  confianza_pct: int = Field(ge=0, le=100)
    numero_albaran: str | None = None;  indicio: str = "";  lineas: list[LineaResumen] = []
    proveedor_cif: str | None = None;  proveedor_nombre: str | None = None
    obra_codigo: str | None = None;  obra_nombre: str | None = None
class SegmentacionPdf(BaseModel):         # extra="forbid"; response_model de la IA
    paginas: list[PaginaSegmentada]
@dataclass(frozen=True)
class Agrupacion:
    rangos: tuple[tuple[int, int], ...]
    cortes: tuple[tuple[int, str], ...]     # (página, motivo) de cada página ≥ 2 que abre grupo
    copias: tuple[tuple[int, int], ...]     # (página, copia_de_pagina)
TOPE_LINEAS = 8
def normalizar(valor: str | None) -> str | None          # mayúsculas, solo [0-9A-Z]; vacío ⇒ None (R6)
def resumen_lineas(p: PaginaSegmentada) -> tuple[tuple[Decimal | None, Decimal | None], ...]   # R27
def agrupar_paginas(seg, *, total_paginas, confianza_min, max_paginas_grupo) -> Agrupacion | None
```

`resumen_lineas`: las `TOPE_LINEAS` primeras de `lineas` con algún valor, `Decimal(str(round(x, 3)))` la
cantidad y a 2 el importe; el esquema no acota la lista (si trae más, se cortan: no es R8).
`agrupar_paginas` devuelve `None` si las páginas no son exactamente {1..N} (R8). Si no, recorre en orden de
`pagina` con el grupo en curso (`numero` = el normalizado de la página que lo abrió; `cif`, `prov`, `obra_cod`,
`obra_nom` = el primero no nulo de sus páginas; sus resúmenes). Para cada página k ≥ 2: si su resumen no es
vacío y está entre los del grupo en curso, anota la copia; abre grupo si `inicia_albaran` (`ia`); si no, la
primera de: `confianza`, `sin_numero` (página o grupo sin número), `numero_distinto`, `copia`, `proveedor`
(CIF con CIF si los dos; si no, nombre con nombre), `obra` (ídem). Si no abre, se une y actualiza los valores
del grupo. Al final, cada grupo con más de `max_paginas_grupo` páginas se parte en páginas sueltas (`tope_grupo`).
La salida cubre 1..N exactamente una vez (R13): test de propiedad sobre muchas entradas generadas.

## 5. Application · `SegmentacionService`

```python
@dataclass(frozen=True)
class DecisionSegmentacion:   # rangos, cortes y copias como en Agrupacion (vacíos si no es "ia")
    rangos: tuple;  origen: str;  cortes: tuple = ();  copias: tuple = ()   # origen "ia" | "por_paginas:<m>"
class SegmentacionService:
    def __init__(self, *, segmentador, confianza_min, max_paginas, max_paginas_grupo) -> None
    def decidir(self, *, pdf_bytes: bytes, total_paginas: int,
                ficheros: tuple[FicheroUnidad, ...] | None = None) -> DecisionSegmentacion
```

`decidir`: N > `max_paginas` ⇒ por páginas sin llamar (R10). Si no, `segmentador.segmentar(...)` en `try/except
Exception` ⇒ `error_ia:<type(exc).__name__>` y WARNING (R9); `agrupar_paginas` ⇒ `None` ⇒ `respuesta_invalida`
y WARNING (R8); si no, `ia`. «Por páginas» = `((1, 1), …, (N, N))`. Nunca lanza. `ficheros` (bloque B):
`FicheroUnidad(desde, hasta, tipo)` (`pdf`/`imagen`) va al texto del prompt; sin nombres.

## 6. Infrastructure · `SegmentadorLlm`

`SegmentadorLlm(cliente: LlmVisionClient, modelo, prompt).segmentar(*, pdf_bytes, total_paginas, ficheros=None)
-> SegmentacionPdf`: una llamada `extract_document(model, instructions, user_text, attachment=LlmAttachment(
kind="pdf", filename="segmentacion.pdf", …, data=pdf_bytes), response_model=SegmentacionPdf)`. `user_text` =
`texto_usuario` con `{total_paginas}` o, con `ficheros`, `texto_usuario_correo` con `{ficheros}` («páginas 1-2:
fichero 1 (PDF); página 3: fichero 2 (imagen)»). Nombre fijo: el cliente lo escribe en su log (R17). No captura
excepciones. `cargar_prompt(ruta) -> PromptSegmentacion` falla al arrancar si falta una clave.

## 7. Troceador · `PdfPageSplitter`

- `contar_paginas(*, filename, mime_type, file_bytes) -> int`: 0 si no es PDF (detección de `split`).
- `split_por_rangos(*, filename, file_bytes, rangos, segmentacion, plantilla="pages") -> list[PreparedDocument]`:
  un `PdfWriter` por rango con `add_page` en orden (R14, R15); nombre `__page_k_of_N` si `desde == hasta`,
  `__{plantilla}_{desde}-{hasta}_of_N` si no (relleno `max(3, len(str(N)))`; `"correo"` en el B, R32);
  `page_number = desde`, `page_hasta = hasta`, `page_count = N`, `was_split = True`. Medido el 2026-11-26
  (pypdf 7.0.0): el mismo rango da el mismo sha256 y `(k, k)` iguala a `split`.

## 8. Pipeline A · `_ingerir`

```
(nombre, content_type, extra_meta) = _mime_real(...)    # el bloque F-113 de hoy, extraído tal cual
paginas = splitter.split(...)                           # como hoy (errores: como hoy)
si segmentacion es None o len(paginas) < 2 o no paginas[0].was_split:  → como hoy (R11, R12)
si no: decision = segmentacion.decidir(pdf_bytes=file_bytes, total_paginas=len(paginas))
       paginas  = splitter.split_por_rangos(..., rangos=decision.rangos, segmentacion=decision.origen)
       log INFO "msg=%s att=%s sha=%s segmentacion=%s paginas=%d rangos=%s cortes=%s" (R17)
→ bucle de envío de hoy; `copia_de_pagina` en el meta del documento que abre una página de `copias`
```

Un fallo de `split_por_rangos` es como hoy uno de `split`. Apagada, el `meta` es el de hoy (tests de F-048,
F-054 y F-113 sin tocar). `correlation_key` sigue siendo `email:{msg}:{sha256 del documento}`.

## 9. Bloque B · varios adjuntos del mismo correo

**Hoy (leído en `polling_pipeline.py`)**: solo `_process_message` ve el correo entero: `list_attachments`
(orden de Graph, sin `$orderby`), una pasada que clasifica en `a_procesar` (directos y correos adjuntos, F-054
R20) y UNA petición de contexto (F-048). Luego, adjunto a adjunto: `_process_attachment` descarga y llama a
`_ingerir`; `_process_correo_adjunto` descarga el MIME, extrae (`MimeDocumentoExtractor`: orden de aparición y
`nivel`), filtra por tamaño y llama a `_ingerir` por documento. Nadie tiene a la vez los bytes de dos adjuntos.

### 9.1 `_process_message` en dos fases (solo con el bloque B activo; si no, el código de hoy)

1. **Recoger**, en el orden de hoy: cada directo se descarga y se clasifica con su MIME real (`detectar_mime`,
   sin log); si es candidato (PDF, o JPEG/PNG por D14) va a la unidad `exterior`; si no, `_ingerir` en ese
   momento. Cada correo adjunto se descarga y extrae como hoy; sus documentos candidatos de nivel 1 van a la
   unidad `<att_id>` y los demás a `_ingerir` (D13). Un fallo de descarga o extracción marca la unidad
   incompleta (D15). `Candidato` guarda nombre y MIME **declarados**: el bloque A los recibe así y F-113 se
   aplica una sola vez, en `_ingerir`, como hoy; el envío de §9.4 usa `_mime_real`.
2. **Entregar**, por unidad y en orden: incompleta o con un candidato ⇒ cada candidato por `_ingerir`
   (bloque A, R35, R37). Si no: T = suma de `union.paginas(c)`; T > `max_paginas` ⇒ bloque A (R34);
   `union.pdf_de_unidad(candidatos)` (excepción ⇒ bloque A, motivo `union:<Tipo>`); `segmentacion.decidir(
   pdf_bytes=pdf_unidad, total_paginas=T, ficheros=…)`; origen ≠ `ia` ⇒ bloque A (motivo = el origen); si
   no, `planificar_entregas` y se envía cada `Entrega` (§9.4), con log R39. `_ResultadoAdjunto` por
   candidato (y uno por documento unido), así que R21 de F-054 decide igual (R38).

### 9.2 Infrastructure · `UnionDocumentos` (`infrastructure/document/union_documentos.py`)

- `paginas(c: Candidato) -> int` (PDF ⇒ `len(PdfReader(...).pages)`, imagen ⇒ 1) y `pdf_de_unidad(candidatos)
  -> bytes`: un `PdfWriter` con `add_page` de cada página de PDF y de la de `_imagen_a_pdf` de cada imagen (R33).
- `_imagen_a_pdf(datos) -> bytes` con D12 (a): `ImageOps.exif_transpose` (fotos de móvil), `convert("RGB")` si
  el modo no es RGB/L, `save(format="PDF", resolution=…, creationDate=FIJA, modDate=FIJA)`. **Medido el
  2026-11-26 (Pillow 13.0.0)**: sin fechas fijas, dos conversiones del mismo JPEG dan distinto sha256
  (`CreationDate`); con `time.struct_time` fijos, iguales; el JPEG se recodifica (no va tal cual: D12).

### 9.3 Domain · `domain/models/unidad_correo.py` (puro)

`Candidato` (frozen: `att_id`, `nombre`, `content_type`, `file_bytes`, `sha256`, `paginas`, `extra_meta`),
`Entrega` (frozen: `desde`, `hasta` en 1..T y `tramos: tuple[(índice de candidato, desde local, hasta local)]`)
y `planificar_entregas(paginas: tuple[int, ...], rangos) -> tuple[Entrega, ...]`, que traduce cada rango global
a sus tramos. Test de propiedad: los tramos cubren las páginas de cada candidato una sola vez (R36).

### 9.4 Envío de cada `Entrega` (R31–R33)

- **Un tramo**: como el bloque A con ese rango local (imagen o PDF de 1 página ⇒ sus bytes, nombre y
  `page_number` de hoy; PDF ⇒ `split_por_rangos` del candidato): mismos bytes, misma dedup; `ia_correo`.
- **Varios tramos**: `split_por_rangos(pdf_unidad, [(desde, hasta)], plantilla="correo")` con el stem del
  primer candidato y N = T. `attachment_sha256` = sha256 del unido (no hay un original), `union_adjuntos` =
  `[{"att_id", "sha256", "paginas": "a-b"}]` (+ `content_type_declarado` si F-113 lo corrigió), y
  `correo_adjunto_id`/`_nivel` si la unidad es un correo adjunto. `copia_de_pagina` en numeración 1..T.

## 10. SQL y script

**SQL**: ninguno. `page_number`/`page_count` son `desde` y N (o T); las claves nuevas van a `payload_json` y
sv3 solo traduce las de `_MAPEO_DOCUMENTO`. **Script** (R25): por página `inicia_albaran`, `confianza_pct`, si
trae número, nº de líneas y si trae proveedor/obra (nunca `indicio` ni valores); al final
`continuaciones_sin_numero=K`, cortes por motivo y copias. `--correo` (R40): los ficheros son una unidad.
`--encolar` (R26): `BuzonDeFicheros` (un mensaje por fichero, o uno con todos si `--correo`), el intake como
en `main.py` y `PollingPipeline.run_once`; la guarda va antes de construir nada.

## 11. Regla nueva de ARCHITECTURE (29) — texto a incorporar (R24)

«**Un albarán de varias páginas es un documento** (F-074). sv1 pide a la IA (Gemini) qué páginas van juntas:
una llamada por PDF de 2+ páginas y, con `SEGMENTACION_CORREO_ENABLED`, una por correo con sus PDF e imágenes.
La IA propone; el código solo separa (confianza baja, número ilegible o distinto, copia, otro proveedor u obra,
grupo de más de 10 páginas) o vuelve al troceo por páginas si la IA falla. Nunca se junta entre correos.
Apagada por defecto (`SEGMENTACION_ENABLED`); sin backfill.» La regla 9 remite a la 29.

## 12. Ficheros que NO se tocan

- `ruesma_comun` entero (no hay que reconstruir otros servicios); sv2, sv3 (`workflow_context_adapter.py`,
  dedup por `source_sha256`, F-053 R45), sv4 (enseña el PDF en un `iframe`), sv5, sv6 y sv9; `evals/`.
- En sv1: `intake_cola_adapter.py`, `MimeDocumentoExtractor` (D13 (a) no lo necesita) y `mail_client.py`.

## 13. Despliegue (solo el humano)

Antes, las pruebas locales (T13, T23; D9). Solo sv1: `.\deploy.ps1 -Only sv1` (sale apagada, R11) y
`.\check_deploy.ps1`; `.\set_segmentacion_sv1.ps1` (`secret set` con la referencia de Key Vault que la
identidad común ya lee, `--set-env-vars GEMINI_API_KEY=secretref:gemini-key SEGMENTACION_ENABLED=true
SEGMENTACION_MODELO=…` y relectura; `-Apagar` apaga los dos bloques); el B, según D16, con `-Correo`.

## 14. Riesgos

- **Juntar dos albaranes distintos** (el error caro: el segundo no llega a Sigrid). Defensas: R5, R6 estricta,
  R7, R27, R28 y «ante la duda, empieza albarán». Separar de más es lo de hoy.
- **R6 estricta** deja sueltas las continuaciones sin número (condiciones, reverso, en blanco, o un número que
  la IA no lee): documentos de más, como hoy. R25 lo cuenta para decidir si se afloja.
- **Bloque B**: más llamadas (todo correo con 2+ candidatos); imágenes recodificadas (D12); fotos fuera de orden
  se unen en ese orden (IA1 lee el documento entero); el correo entero en memoria (`MAX_ATTACHMENT_MB` por adjunto).
- **Reenvío segmentado distinto** (antes y después de encender): cambian los sha256 y sv3 no ve el duplicado;
  lo para sv9 por CIF + número (`ya_en_sigrid`, F-053 R14). Sin backfill (R22).
- **Latencia y cuota**: sv1 es síncrono; segundos por llamada, acotados por `max_retries=1` (sin timeout en el
  cliente de comun). Cuota de IA1; Argon dobla precio el 2026-12-01. Un 429 ⇒ troceo o bloque A (R9, R34).

## 15. Frontera

¿Cruza la frontera del proyecto? **Sí.** sv1 consume la API de Gemini con el secreto `GEMINI-API-KEY` de Key
Vault (ya existe; lo usan sv2 y sv5) y variables nuevas en `ca-sv1-intake`; `payload_json` gana claves. Ningún
endpoint, tabla, cola ni recurso compartido cambia. Documento: `azure-apps/albaranes.md` §16 y §14 (T10, T21).

## 16. Decisiones

D1–D6 son P1–P6 de v1 (`progress/spec_F-074.md`, «PARADA 1 · APROBADA»; texto completo en la v2, `cbe3b40`).
D6, D10 y D11 las reabre o decide el humano el 2026-11-26; D12–D16 son nuevas del bloque B.

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1–D5 (P1–P5) · sv1 con IA antes de extraer; umbrales 80/10/30; IA1 sin tocar; sin backfill; apagada por defecto | (a) lo de v1; (b) otra cosa | (a) | (a) · humano 2026-10-15 |
| D6 · Adjuntos sueltos de un albarán (P6) | (a) feature aparte; (b) dentro de F-074 | (a) | (b) bloque B dentro de F-074 · humano 2026-11-26 (era (a) el 2026-10-15) |
| D7 · Modelo por defecto | (a) `gemini-4-argon` (IA1 de hoy) y medir también `gemini-3.7-flash`; (b) `gemini-3.7-flash` | (a) | (a) · humano 2026-11-26 |
| D8 · Verificación en producción | (a) con los primeros PDF multipágina reales; reenvío solo de uno sin altas; (b) reenviar el del 15-10 | (a) | (a) · humano 2026-11-26 |
| D9 · Prueba local antes de desplegar | (a) `--encolar` con Azurite y PG local y bandeja de sv4 local; (b) solo el script sin colas | (a) | (a) · humano 2026-11-26 |
| D10 · Ámbito de una unión | (a) mismo PDF o mismo correo, nunca entre correos; (b) solo mismo PDF; (c) también entre correos | (a) | (a) · humano 2026-11-26 |
| D11 · Continuación sin número legible | (a) estricta: abre grupo (R6); (b) se une si la IA lo dice | (a) | (a) · humano 2026-11-26 (se revisa con las cifras de R25) |
| D12 · Imagen a página PDF (B) | (a) Pillow ≥ 10 con fechas fijas (recodifica el JPEG; medido 13.0.0); (b) img2pdf (JPEG tal cual; trae Pillow y pikepdf); (c) sin imágenes: en B solo se unen PDF | (a) | (a) · humano 2026-11-27 |
| D13 · «Mismo correo» con correos adjuntos (F-054) | (a) los directos del exterior entre sí; cada correo adjunto, sus documentos de nivel 1 entre sí; nunca exterior con interior; nivel ≥ 2, solos; (b) exterior y nivel 1 de sus correos adjuntos, una unidad; (c) además cada correo anidado (toca el extractor de F-054) | (a) | (a) · humano 2026-11-27 |
| D14 · Imágenes que entran en una unidad | (a) JPEG y PNG; HEIC, WebP, GIF y TIFF salen solas como hoy; (b) también HEIC (`pillow-heif`) | (a) | (a) · humano 2026-11-27 |
| D15 · Un candidato falla al descargar o extraer | (a) ese falla como hoy y los demás van por el bloque A; (b) los demás forman la unidad | (a) | (a) · humano 2026-11-27 |
| D16 · Cuándo se enciende el bloque B | (a) tras ver el A en producción (D8) y las cifras de T22; (b) a la vez que el A | (a) | (a) · humano 2026-11-27 |
