# F-074 · Un albarán de varias páginas es UN albarán — diseño (v2, refresco 2026-11-26)

**Rigor: `critico`.** Disparadores de «Niveles de rigor» de `CHECKPOINTS.md`: **2** (decide qué escribe sv9
en Sigrid, en producción y real desde el 2026-10-20: juntar dos albaranes distintos haría perder uno, y hoy
cada página es un alta) y **3** (secreto nuevo `gemini-key` en `ca-sv1-intake`).
Evidencias y medición: `progress/spec_F-074_refresco.md` (v2) y `progress/spec_F-074.md` (v1).

## 1. Dónde se decide y por qué (resumen)

**Antes de extraer, en sv1, con una llamada de IA por PDF multipágina** (la «segmentación», D1 aprobada).
sv1 ya trocea; ahora pregunta a la IA dónde empieza cada albarán y trocea por grupos. Aguas abajo nada
cambia: un grupo es un documento más, IA1 recibe una imagen por página (`PREPROCESO_MAX_PAGINAS` = 10,
defecto del código; no está fijada en Azure) y su prompt ya dice «si el documento es multipágina, procesa el
documento completo». Descartados (detalle en `progress/spec_F-074.md` §3):

- **sv3 junta después**: cada página se extrae aislada, la página de condiciones sigue creando un documento
  basura, carrera entre réplicas KEDA, recomponer el PDF en SharePoint y la identidad `source_sha256`,
  N × (IA1 + IA2), y sería una regla determinista sobre campos leídos (contra la regla 14 en espíritu).
- **sv2 segmenta** («fase 0»): sv2 no tiene BBDD y su contrato es 1 mensaje = 1 documento.
- **Servicio nuevo** con cola `q-segmentacion`: el volumen ha crecido (103 PDF multipágina en 30 días,
  no ~10), pero son 3 o 4 al día: sigue sin justificar Container App, cola y KEDA propios.

**Límite de servicio**: decidir qué documentos contiene un adjunto es **ingesta** (sv1), no extracción: la
segmentación no persiste ningún dato leído (el número solo sirve para separar, R6). sv1 gana una dependencia
externa (API de Gemini), que se declara en infra y en `azure-apps`.

## 2. Ficheros a crear (en `services/albaranes-email/` salvo el script de infra)

- `domain/models/segmentacion.py` — modelos y lógica pura (§4).
- `domain/ports/segmentador_paginas.py` — puerto `SegmentadorPaginas`.
- `application/services/segmentacion_service.py` — `SegmentacionService` (§5).
- `infrastructure/ia/__init__.py` y `infrastructure/ia/segmentador_llm.py` — adaptador (§6).
- `config/prompt_segmentacion.yaml` — `instrucciones` y `texto_usuario` (R18).
- `scripts/probar_segmentacion.py` — medición (R25) y prueba local (R26, §9); mismo estilo que
  `scripts/medir_f113_octet_stream.py` (`python -m`, `main(argv)` testeable, dependencias inyectables).
- `tests/test_f074_agrupar.py`, `test_f074_troceo.py`, `test_f074_servicio.py`, `test_f074_pipeline.py`,
  `test_f074_segmentador_llm.py`, `test_f074_cableado.py`, `test_f074_script.py`; nombres `test_f074_rN_…`.
- `infra/set_segmentacion_sv1.ps1` (raíz del monorepo; UTF-8 con BOM y CRLF).

## 3. Ficheros a modificar

- `infrastructure/document/pdf_page_splitter.py` — `PreparedDocument` gana `page_hasta: int | None = None` y
  `segmentacion: str | None = None` (al final, con defecto); nuevos `contar_paginas` y `split_por_rangos`
  (§7). `split` no cambia.
- `application/pipelines/polling_pipeline.py` — `PollingPipeline.__init__` gana `segmentacion:
  SegmentacionService | None = None`; **`_ingerir`** (el método que trocea, sha256 e intake; en v1 se llamaba
  por error `_procesar_fichero`) decide los rangos **después** del bloque de MIME real de F-113 (§8);
  `_submit_page_to_orchestrator` añade `page_hasta` y `segmentacion` al `meta` solo si
  `prepared.segmentacion` no es `None` (R16, R11, R12). Docstring del módulo: paso «i.» al día.
- `config/settings.py` — `segmentacion_enabled: bool = Field(False, alias="SEGMENTACION_ENABLED")`,
  `gemini_api_key: str | None` (`GEMINI_API_KEY`), `segmentacion_modelo` (`SEGMENTACION_MODELO`, defecto D7),
  `segmentacion_confianza_min` (80), `segmentacion_max_paginas` (30), `segmentacion_max_paginas_grupo` (10),
  `segmentacion_prompt_path` (defecto `config/prompt_segmentacion.yaml` relativo a la raíz del servicio).
- `main.py` — función nueva `construir_segmentacion(settings) -> SegmentacionService | None` (testeable sin
  arrancar el bucle): `None` y log INFO `segmentacion=DESACTIVADA (<motivo>)` si no está activa; si lo está,
  `GeminiGenAiVisionClient(api_key, retry_policy=RetryPolicy(max_retries=1))` (sin `call_logger`),
  `SegmentadorLlm` y `SegmentacionService`, con log `segmentacion=ACTIVA modelo=…` (sin la clave).
- `requirements.txt` del servicio (entorno local) **y `infra/manifests/sv1/requirements.txt`** (el que usa la
  imagen: `build_images.ps1` construye con `infra/manifests/sv1/`, que instala `comun[azure]` sin el extra
  `llm`) — `google-genai>=1.0`. Sin esto la imagen arranca y `import google.genai` falla al encender.
  Se elige la dependencia suelta y no `comun[azure,llm]` para no meter anthropic ni openai en sv1.
- `infra/create_sv1.ps1` — secreto `gemini-key=$(KvRef 'GEMINI-API-KEY')`, `GEMINI_API_KEY=
  secretref:gemini-key` y `SEGMENTACION_ENABLED=false` (se enciende con el script, R23).
- `infra/README_capps.md` — un párrafo: cómo encender/apagar la segmentación.
- `docs/ARCHITECTURE.md` — regla 9: «1 página = 1 albarán» remite a la regla nueva **29** (§10; la 22 ya es
  de F-078); «Acceso a datos · APIs LLM»: «sv2 y sv5» pasa a «sv1 (segmentación), sv2 y sv5».
- `C:\Users\pgris\PycharmProjects\azure-apps\albaranes.md` — **§16** nueva (la 11 ya es de F-076) y una
  fila de sv1 en la tabla de §14 (modelos por fase); commit aparte en ese repositorio.

## 4. Domain · `domain/models/segmentacion.py` (puro, sin E/S)

```python
class PaginaSegmentada(BaseModel):        # model_config = ConfigDict(extra="forbid")
    pagina: int = Field(ge=1)
    inicia_albaran: bool
    numero_albaran: str | None = None
    indicio: str = ""
    confianza_pct: int = Field(ge=0, le=100)

class SegmentacionPdf(BaseModel):         # extra="forbid"; es el response_model de la IA
    paginas: list[PaginaSegmentada]

def normalizar_numero(valor: str | None) -> str | None
    # mayúsculas, solo [0-9A-Z]; vacío ⇒ None (R6)

def agrupar_paginas(seg: SegmentacionPdf, *, total_paginas: int, confianza_min: int,
                    max_paginas_grupo: int) -> tuple[tuple[int, int], ...] | None
```

`agrupar_paginas` devuelve `None` si las páginas no son exactamente {1..N} (R8). Si no, recorre en orden de
`pagina` (la IA puede devolverlas desordenadas): la página 1 abre grupo; cada página abre grupo si
`inicia_albaran`, si `confianza_pct < confianza_min` (R5) o si su número normalizado y el primer número no
nulo del grupo en curso existen y difieren (R6). Al final, cada grupo más largo que `max_paginas_grupo` se
convierte en sus páginas sueltas (R7). La salida cubre 1..N exactamente una vez (R13): es la propiedad que
los tests comprueban sobre muchas entradas generadas.

## 5. Application · `SegmentacionService`

```python
@dataclass(frozen=True)
class DecisionSegmentacion:
    rangos: tuple[tuple[int, int], ...]
    origen: str   # "ia" | "por_paginas:respuesta_invalida" | "por_paginas:error_ia:<Tipo>"
                  #      | "por_paginas:demasiadas_paginas"
class SegmentacionService:
    def __init__(self, *, segmentador: SegmentadorPaginas, confianza_min: int,
                 max_paginas: int, max_paginas_grupo: int) -> None
    def decidir(self, *, pdf_bytes: bytes, total_paginas: int) -> DecisionSegmentacion
```

`decidir`: N > `max_paginas` ⇒ por páginas sin llamar (R10). Si no, `segmentador.segmentar(...)` dentro de
`try/except Exception` ⇒ por páginas con `error_ia:<type(exc).__name__>` y WARNING (R9); `agrupar_paginas` ⇒
`None` ⇒ por páginas `respuesta_invalida` y WARNING (R8); si no, `ia` (R3). «Por páginas» = `((1, 1), …,
(N, N))`. Nunca lanza.

## 6. Infrastructure · `SegmentadorLlm`

```python
class SegmentadorLlm(SegmentadorPaginas):
    def __init__(self, *, cliente: LlmVisionClient, modelo: str, prompt: PromptSegmentacion)
    def segmentar(self, *, pdf_bytes: bytes, total_paginas: int) -> SegmentacionPdf
def cargar_prompt(ruta: Path) -> PromptSegmentacion   # dataclass(instrucciones, texto_usuario)
```

Una llamada `cliente.extract_document(model=modelo, instructions=…, user_text=texto_usuario con
`{total_paginas}` sustituido, attachment=LlmAttachment(kind="pdf", filename="segmentacion.pdf",
mime_type="application/pdf", data=pdf_bytes), response_model=SegmentacionPdf)`. El nombre del adjunto es
fijo: el cliente de Gemini lo escribe en su log y el real podría ser el de un correo adjunto (R17). No
captura excepciones (las trata el servicio). `cargar_prompt` falla al arrancar si faltan las claves.

## 7. Troceador · `PdfPageSplitter`

- `contar_paginas(*, filename, mime_type, file_bytes) -> int`: 0 si no es PDF (misma detección que `split`);
  si no, `len(PdfReader(...).pages)`.
- `split_por_rangos(*, filename, file_bytes, rangos, segmentacion) -> list[PreparedDocument]`: un `PdfWriter`
  por rango con `add_page` de cada página en orden (R14, R15); nombre `__page_k_of_N` si `desde == hasta`,
  `__pages_{desde}-{hasta}_of_N` si no (relleno `max(3, len(str(N)))`, como `split`); `page_number = desde`,
  `page_hasta = hasta`, `page_count = N`, `was_split = True`, `segmentacion` el origen. Medido el 2026-11-26
  con pypdf 7.0.0 sobre un PDF de 2 páginas del banco: el mismo rango da el mismo sha256 en dos llamadas y
  `(k, k)` iguala los bytes de `split`. Dos tests lo fijan (R15, R14): `pypdf>=4.2` no está acotado.

## 8. Pipeline · `_ingerir`

```
(bloque F-113: MIME real y nombre coherente; extra_meta con attachment_content_type_declarado si cambia)
attachment_sha256 = sha256(file_bytes)
paginas = splitter.split(...)                           # como hoy (errores: como hoy)
si segmentacion es None o len(paginas) < 2 o no paginas[0].was_split:  → como hoy (R11, R12)
si no:
    decision = segmentacion.decidir(pdf_bytes=file_bytes, total_paginas=len(paginas))
    paginas  = splitter.split_por_rangos(..., rangos=decision.rangos, segmentacion=decision.origen)
    log INFO "msg=%s att=%s sha=%s segmentacion=%s paginas=%d rangos=%s" (R17; sha = attachment_sha256[:8])
→ bucle de envío de hoy, una llamada al intake por documento
```

Un fallo de `split_por_rangos` se trata como hoy un fallo de `split` (adjunto KO, log de error). El `meta`
lleva `page_hasta` y `segmentacion` solo si `prepared.segmentacion` no es `None` (R16): apagada, el dict es
idéntico al de hoy (tests de F-048/F-054/F-113). `correlation_key` no cambia de forma:
`email:{msg}:{sha256 del documento}`. Los PDF interiores de un correo adjunto (F-054) pasan por `_ingerir`.

## 9. SQL y script

**SQL**: ninguno. `page_number`/`page_count` del merge siguen siendo `desde` y N; las claves nuevas del
`meta` van a `workflow_runs.payload_json`, y sv3 solo traduce las de `_MAPEO_DOCUMENTO` de
`workflow_context_adapter.py`: no hay DDL ni contrato de mensajes nuevo.

**Script** `scripts/probar_segmentacion.py`: sin opciones, R25 (construye el servicio con
`construir_segmentacion` o un segmentador inyectado; escribe origen, rangos y, por página, `inicia_albaran`,
`numero_albaran` y `confianza_pct`, nunca el `indicio`). Con `--encolar` (R26, D9): `BuzonDeFicheros`
(`MailboxClient`; cada PDF, un mensaje no leído; mover = no hacer nada) + `IntakeColaClient` construido como
en `main.py`, y `PollingPipeline.run_once`. La guarda va antes de construir nada.

## 10. Regla nueva de ARCHITECTURE (29) — texto a incorporar (R24)

«**Un albarán de varias páginas es un documento** (F-074). sv1 pide a la IA (Gemini, una llamada por PDF de
2+ páginas) dónde empieza cada albarán y entrega un documento por grupo de páginas; la IA decide qué se
junta, el código solo separa (confianza baja, número distinto, grupo de más de 10 páginas) o vuelve al
troceo por páginas si la IA falla. Anexos y condiciones van con su albarán. Apagada por defecto
(`SEGMENTACION_ENABLED`); sin backfill.» La regla 9 deja de decir «1 página = 1 albarán» y remite a la 29.

## 11. Ficheros que NO se tocan

- `ruesma_comun` entero (ni `llm`, ni `mime`, ni `colas/mensajes.py`, ni `workflows`): no hay que
  reconstruir sv2/sv3/sv5/sv6/sv9.
- sv2 (`config/prompts.yaml`, pipeline, preproceso), sv3 (`workflow_context_adapter.py`, dedup por
  `source_sha256`, conservación por alta de F-053 R45), sv4 (la ficha enseña `source_filename` como texto y
  el PDF en un `iframe`: un grupo se ve entero), sv5, sv6, sv9 (adjunta el PDF con nombre por `document_id`).
- `infrastructure/colas/intake_cola_adapter.py`, `MimeDocumentoExtractor` (F-054) y el bloque de F-113 de
  `_ingerir`: no cambian.
- `evals/`: el runner ya manda a sv2 los PDF enteros; la segmentación se mide con el script.

## 12. Despliegue (solo el humano)

Antes, la prueba local (T13, D9). Solo sv1 (comun no cambia). 1) `.\deploy.ps1 -Only sv1` (sale apagada:
R11), `.\check_deploy.ps1`. 2) `.\set_segmentacion_sv1.ps1`: `az containerapp secret set` con la referencia
de Key Vault, `az containerapp update --set-env-vars GEMINI_API_KEY=secretref:gemini-key
SEGMENTACION_ENABLED=true SEGMENTACION_MODELO=…` y relectura. Apagarla: el mismo script con `-Apagar`. La
identidad gestionada común ya lee `GEMINI-API-KEY` (sv2 la usa hoy como `gemini-key`); el script lo
comprueba leyendo el estado del secreto tras el `secret set`.

## 13. Riesgos

- **La IA junta dos albaranes distintos** (el error caro: el segundo no llegaría a Sigrid). Defensas: R5, R6,
  R7, prompt «ante la duda, empieza albarán». El error contrario (separar de más) es lo de hoy.
- **Reenvío segmentado distinto**: los sha256 cambian y sv3 no lo ve como duplicado; lo para la búsqueda
  de sv9 por CIF + número (`ya_en_sigrid`, F-053 R14) al dar de alta. Un PDF procesado antes de F-074 y
  reenviado después crea el documento agrupado nuevo (R22); si alguna de sus páginas ya tiene alta, sv9 lo
  deja `ya_en_sigrid` y las líneas que faltaran se añaden a mano.
- **Latencia**: sv1 es síncrono; unos segundos por PDF multipágina (3 o 4 al día). El cliente de comun no
  expone timeout: lo acotan los reintentos (`max_retries=1`). Cambiarlo es comun.
- **Cuota y precio de Gemini** (con D7 = Argon): la clave y la cuota son las de IA1. Suma ~100 llamadas al
  mes y quita llamadas de IA1/IA2 (menos documentos). Argon dobla su precio el 2026-12-01
  (`azure-apps/albaranes.md` §14). Un 429 tras el reintento ⇒ troceo por páginas (R9).
- **Copias idénticas en el mismo PDF** siguen saliendo como dos documentos (como hoy, R18).
- **Fotos sueltas** de las páginas de un mismo albarán (varios adjuntos) quedan fuera (D6).

## 14. Frontera

¿Cruza la frontera del proyecto? **Sí.** sv1 consume un servicio externo nuevo para él (API de Gemini) con
el secreto de Key Vault `GEMINI-API-KEY` (ya existente, compartido con sv2 y sv5) y variables de entorno
nuevas en `ca-sv1-intake`; el `payload_json` de `workflow_runs` gana dos claves. No cambia ningún endpoint,
tabla, cola ni recurso compartido de Azure (ni `psql-albaranes-rs9k2` a nivel de servidor).
Documento del ecosistema: `azure-apps/albaranes.md` §16 y fila de sv1 en §14 (T10).

## 15. Decisiones

D1–D6 son las preguntas P1–P6 de v1, decididas el 2026-10-15 (`progress/spec_F-074.md`, «PARADA 1 ·
APROBADA»); se copian para que la tabla esté completa. D7–D9 son nuevas o reabren parte de una de ellas.

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 · Dónde se decide (P1) | (a) sv1 con IA antes de extraer; (b) servicio nuevo con cola; (c) juntar en sv3 | (a) | (a) · humano 2026-10-15 |
| D2 · Redes que solo separan (P2) | (a) confianza < 80, número distinto, grupo > 10, PDF > 30; (b) otros umbrales | (a) | (a) · humano 2026-10-15 |
| D3 · Prompt de IA1 (P3) | (a) no se toca en F-074; (b) reglas multipágina en IA1 | (a) | (a) · recomendación aplicada 2026-10-15 |
| D4 · Lo ya creado (P4) | (a) sin backfill; (b) juntar lo existente | (a) | (a) · humano 2026-10-15 |
| D5 · Encendido (P5) | (a) apagada por defecto y `set_segmentacion_sv1.ps1` tras desplegar; (b) encendida al desplegar | (a) | (a) · recomendación aplicada 2026-10-15 (el modelo se reabre en D7) |
| D6 · Fotos sueltas (P6) | (a) feature aparte; (b) dentro de F-074 | (a) | (a) · humano 2026-10-15 |
| D7 · Modelo por defecto (reabre el de P5: `gemini-3.7-flash` era «el de IA1», que es `gemini-4-argon` desde el 2026-10-20, F-085) | (a) `gemini-4-argon`, el IA1 de producción de hoy, probado con `google-genai` 3.0; (b) `gemini-3.7-flash`, lo aprobado: más barato, pero ya no lo usa ninguna fase | (a), y en T12 medir también (b) | |
| D8 · Verificación en producción (reabre «reenviar el correo del 15-10 y papelera a mano» de P4: sv9 escribe de verdad desde el 2026-10-20 y esas páginas pueden tener alta) | (a) T14 sobre los primeros PDF multipágina reales tras encender; reenvío solo de un PDF sin altas; papelera a mano solo de documentos sin alta; (b) lo aprobado: reenviar el del 15-10 | (a) | |
| D9 · Prueba local antes de desplegar (regla del humano del 2026-11-13, posterior a v1) | (a) `probar_segmentacion.py --encolar` con Azurite y PG local, y la bandeja de sv4 local enseña un documento por grupo; (b) solo el script sin colas (T12) y luego producción | (a) | |
