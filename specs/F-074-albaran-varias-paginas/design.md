# F-074 · Un albarán de varias páginas es UN albarán — diseño

Evidencias, alternativas medidas y preguntas: `progress/spec_F-074.md`. Aquí, solo lo que se construye.

## 1. Dónde se decide y por qué (resumen)

**Antes de extraer, en sv1, con una llamada de IA por PDF multipágina** (la «segmentación»). sv1 ya
trocea; ahora pregunta a la IA dónde empieza cada albarán y trocea por grupos en vez de por páginas.
Aguas abajo nada cambia: un grupo es un documento más, IA1 ya recibe una imagen por página
(`PREPROCESO_MAX_PAGINAS` = 10) y el prompt de IA1 ya dice «si el documento es multipágina, procesa
el documento completo». Descartados (detalle en el informe §3):

- **sv3 junta después** por número + proveedor + adjunto: cada página se extrae aislada (totales
  solo en la última, continuaciones sin cabecera que no se pueden agrupar por número), la página de
  condiciones sigue creando un documento basura, hay carrera entre réplicas KEDA, hay que recomponer
  el PDF en SharePoint y la identidad `source_sha256`, cuesta N × (IA1 + IA2), y la decisión «es el
  mismo albarán» sería una regla determinista sobre campos leídos (contra la regla 14 de
  ARCHITECTURE en espíritu: lo que se lee lo decide la IA).
- **sv2 segmenta** («fase 0»): sv2 no tiene BBDD y su contrato es 1 mensaje = 1 documento; crear N
  documentos hijos le obliga a escribir `workflow_runs` y a republicar en su propia cola.
- **Servicio nuevo** con cola `q-segmentacion`: correcto pero caro (Container App, cola, KEDA) para
  ~10 PDF multipágina al mes (logs de sv1, 30 días). Queda como alternativa en P1.

**Límite de servicio**: decidir qué documentos contiene un adjunto es **ingesta** (sv1), no
extracción: la segmentación no lee ningún dato que se persista (el número que devuelve solo sirve
para separar, R6). sv1 gana una dependencia externa (API de Gemini), que se declara en infra y en
`azure-apps`.

## 2. Ficheros a crear (todos en `services/albaranes-email/`)

- `domain/models/segmentacion.py` — modelos y lógica pura (§4).
- `domain/ports/segmentador_paginas.py` — puerto `SegmentadorPaginas`.
- `application/services/segmentacion_service.py` — `SegmentacionService` (§5).
- `infrastructure/ia/__init__.py` y `infrastructure/ia/segmentador_llm.py` — adaptador (§6).
- `config/prompt_segmentacion.yaml` — `instrucciones` y `texto_usuario` (R18).
- `scripts/probar_segmentacion.py` — medición manual (R25); `print` permitido (script puntual).
- `tests/test_f074_agrupar.py`, `test_f074_troceo.py`, `test_f074_servicio.py`,
  `test_f074_pipeline.py`, `test_f074_segmentador_llm.py`, `test_f074_cableado.py`.
- `infra/set_segmentacion_sv1.ps1` (raíz del monorepo; UTF-8 con BOM y CRLF).

## 3. Ficheros a modificar

- `infrastructure/document/pdf_page_splitter.py` — `PreparedDocument` gana `page_hasta: int | None
  = None` y `segmentacion: str | None = None` (al final, con defecto: nadie más lo construye con
  argumentos posicionales); nuevos `contar_paginas` y `split_por_rangos` (§7). `split` no cambia.
- `application/pipelines/polling_pipeline.py` — `PollingPipeline.__init__` gana `segmentacion:
  SegmentacionService | None = None`; `_procesar_fichero` decide los rangos (§8);
  `_submit_page_to_orchestrator` añade `page_hasta` y `segmentacion` al `meta` solo si
  `prepared.segmentacion` no es `None` (R16, R11, R12). Docstring del módulo: paso «i.» al día.
- `config/settings.py` — `segmentacion_enabled: bool = Field(False, alias="SEGMENTACION_ENABLED")`,
  `gemini_api_key: str | None` (`GEMINI_API_KEY`), `segmentacion_modelo` (`SEGMENTACION_MODELO`,
  `gemini-3.7-flash`), `segmentacion_confianza_min` (80), `segmentacion_max_paginas` (30),
  `segmentacion_max_paginas_grupo` (10), `segmentacion_prompt_path` (por defecto
  `config/prompt_segmentacion.yaml` relativo a la raíz del servicio). Mismo estilo que el fichero.
- `main.py` — función nueva `construir_segmentacion(settings) -> SegmentacionService | None`
  (testeable sin arrancar el bucle): `None` y log INFO `segmentacion=DESACTIVADA (<motivo>)` si no
  está activa; si lo está, `GeminiGenaiClient(api_key, retry_policy=RetryPolicy(max_retries=1))`,
  `SegmentadorLlm` y `SegmentacionService`, con log `segmentacion=ACTIVA modelo=…` (sin la clave).
- `requirements.txt` — `google-genai>=1.0` (lo importa `ruesma_comun.llm.gemini_genai_client`; la
  imagen de sv1 instala comun sin el extra `llm`).
- `infra/create_sv1.ps1` — secreto `gemini-key=$(KvRef 'GEMINI-API-KEY')`, `GEMINI_API_KEY=
  secretref:gemini-key` y `SEGMENTACION_ENABLED=false` (se enciende con el script, R23).
- `infra/README_capps.md` — un párrafo: cómo encender/apagar la segmentación.
- `docs/ARCHITECTURE.md` — regla 9: «1 página = 1 albarán» pasa a la regla nueva 22 (§10); tabla
  de servicios: sv1 consume la API de Gemini; «Acceso a datos»: APIs LLM, sv1 también.
- `C:\Users\pgris\PycharmProjects\azure-apps\albaranes.md` — §11 nueva (commit en ese repo).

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

`agrupar_paginas` devuelve `None` si las páginas no son exactamente {1..N} (R8). Si no, recorre en
orden de `pagina` (la IA puede devolverlas desordenadas): la página 1 abre grupo; cada página abre
grupo si `inicia_albaran`, si `confianza_pct < confianza_min` (R5) o si su número normalizado y el
primer número no nulo del grupo en curso existen y difieren (R6). Al final, cada grupo más largo que
`max_paginas_grupo` se convierte en sus páginas sueltas (R7). La salida cubre 1..N exactamente una
vez (R13): es la propiedad que los tests comprueban sobre muchas entradas generadas.

## 5. Application · `SegmentacionService`

```python
@dataclass(frozen=True)
class DecisionSegmentacion:
    rangos: tuple[tuple[int, int], ...]
    origen: str            # "ia" | "por_paginas:respuesta_invalida" | "por_paginas:error_ia:<Tipo>"
                           #      | "por_paginas:demasiadas_paginas"
class SegmentacionService:
    def __init__(self, *, segmentador: SegmentadorPaginas, confianza_min: int,
                 max_paginas: int, max_paginas_grupo: int) -> None
    def decidir(self, *, pdf_bytes: bytes, total_paginas: int) -> DecisionSegmentacion
```

`decidir`: N > `max_paginas` ⇒ por páginas sin llamar (R10). Si no, `segmentador.segmentar(...)`
dentro de `try/except Exception` ⇒ por páginas con `error_ia:<type(exc).__name__>` y WARNING (R9);
`agrupar_paginas` ⇒ `None` ⇒ por páginas `respuesta_invalida` y WARNING (R8); si no, `ia` (R3).
«Por páginas» = `((1, 1), …, (N, N))`. Nunca lanza.

## 6. Infrastructure · `SegmentadorLlm`

```python
class SegmentadorLlm(SegmentadorPaginas):
    def __init__(self, *, cliente: LlmVisionClient, modelo: str, prompt: PromptSegmentacion)
    def segmentar(self, *, pdf_bytes: bytes, total_paginas: int) -> SegmentacionPdf
def cargar_prompt(ruta: Path) -> PromptSegmentacion   # dataclass(instrucciones, texto_usuario)
```

Una llamada `cliente.extract_document(model=modelo, instructions=…, user_text=texto_usuario con
`{total_paginas}` sustituido, attachment=LlmAttachment(kind="pdf", filename="segmentacion.pdf",
mime_type="application/pdf", data=pdf_bytes), response_model=SegmentacionPdf)`. El nombre del
adjunto es fijo: el real podría ser el de un correo adjunto (R17). No captura excepciones (las trata
el servicio). `cargar_prompt` falla al arrancar si faltan las claves (mejor que segmentar sin
instrucciones).

## 7. Troceador · `PdfPageSplitter`

- `contar_paginas(*, filename, mime_type, file_bytes) -> int`: 0 si no es PDF (misma detección que
  `split`); si no, `len(PdfReader(...).pages)`.
- `split_por_rangos(*, filename, file_bytes, rangos, segmentacion) -> list[PreparedDocument]`: un
  `PdfWriter` por rango con `add_page` de cada página en orden (R14, R15); nombre `__page_k_of_N`
  si `desde == hasta`, `__pages_{desde}-{hasta}_of_N` si no; `page_number = desde`, `page_hasta =
  hasta`, `page_count = N`, `was_split = True`, `segmentacion` el origen. Medido el 2026-10-15 con
  pypdf 6.16.1: el mismo rango da el mismo sha256 en dos llamadas (sin `/ID` aleatorio); un test
  lo fija (R15), y otro, que `(k, k)` iguala los bytes de `split` (R14).

## 8. Pipeline · `_procesar_fichero`

```
paginas = splitter.split(...)                           # como hoy (errores: como hoy)
si segmentacion es None o len(paginas) < 2 o no paginas[0].was_split:  → como hoy (R11, R12)
si no:
    decision = segmentacion.decidir(pdf_bytes=file_bytes, total_paginas=len(paginas))
    paginas  = splitter.split_por_rangos(..., rangos=decision.rangos, segmentacion=decision.origen)
    log INFO "msg=%s att=%s segmentacion=%s paginas=%d rangos=%s" (R17)
→ bucle de envío de hoy, una llamada al intake por documento
```

`att_id` en el log es el id de Graph del adjunto o del correo adjunto, ya disponible en el método.
Un fallo de `split_por_rangos` se trata como hoy un fallo de `split` (adjunto KO, log de error).
El `meta` de cada documento lleva `page_hasta` y `segmentacion` solo si `prepared.segmentacion` no
es `None` (R16): con la segmentación apagada, el dict es idéntico al de hoy (tests de F-048/F-054).
`correlation_key` no cambia de forma: `email:{msg}:{sha256 del documento}`.

## 9. SQL

Ninguno. `page_number`/`page_count` del merge siguen siendo `desde` y N; las claves nuevas del
`meta` van a `workflow_runs.payload_json`, y sv3 solo traduce las que conoce
(`workflow_context_adapter._MAPEO_DOCUMENTO`): no hay DDL ni contrato de mensajes nuevo.

## 10. Regla nueva de ARCHITECTURE (22) — texto a incorporar (R24)

«**Un albarán de varias páginas es un documento** (F-074). sv1 pide a la IA (Gemini, una llamada
por PDF de 2+ páginas) dónde empieza cada albarán y entrega un documento por grupo de páginas; la
IA decide qué se junta, el código solo separa (confianza baja, número distinto, grupo de más de 10
páginas) o vuelve al troceo por páginas si la IA falla. Anexos y condiciones van con su albarán.
Apagada por defecto (`SEGMENTACION_ENABLED`); sin backfill.» La regla 9 deja de decir «1 página =
1 albarán» y remite a la 22.

## 11. Ficheros que NO se tocan

- `ruesma_comun` entero (ni `llm`, ni `colas/mensajes.py`, ni `workflows`): no hay que reconstruir
  sv2/sv3/sv5/sv6.
- sv2 (`config/prompts.yaml`, pipeline, preproceso), sv3 (`workflow_context_adapter.py`, pipeline
  de persistencia, dedup por `source_sha256`), sv4, sv5, sv6, sv9.
- `infrastructure/colas/intake_cola_adapter.py`: ya trata cualquier documento; la dedup sigue
  siendo por `correlation_key`.
- `MimeDocumentoExtractor` (F-054): sus PDF interiores pasan por `_procesar_fichero` y heredan la
  segmentación sin cambios.
- `evals/`: el runner ya manda a sv2 los PDF enteros; la segmentación se mide con el script (R25).

## 12. Despliegue (solo el humano)

Solo sv1 (comun no cambia). 1) `.\deploy.ps1 -Only sv1` (sale apagada: R11), `.\check_deploy.ps1`.
2) `.\set_segmentacion_sv1.ps1`: `az containerapp secret set` con la referencia de Key Vault,
`az containerapp update --set-env-vars GEMINI_API_KEY=secretref:gemini-key SEGMENTACION_ENABLED=true
SEGMENTACION_MODELO=…` y relectura. Apagarla: el mismo script con `-Apagar`
(`SEGMENTACION_ENABLED=false`). Se asume que la identidad gestionada común ya lee `GEMINI-API-KEY`
(la usan sv2 y sv5); el script lo comprueba leyendo el estado del secreto tras el `secret set`.

## 13. Riesgos y decisiones

- **La IA junta dos albaranes distintos** (el error caro: uno no llegaría a Sigrid). Defensas:
  R5 (confianza), R6 (número distinto), R7 (tope), prompt «ante la duda, empieza albarán». El error
  contrario (separar de más) es lo de hoy: visible en la bandeja.
- **No determinismo**: si un reenvío del mismo PDF se segmenta distinto, los sha256 cambian y no se
  detecta como duplicado en sv3; lo para el `ya_en_sigrid` de sv9 (CIF + número) al dar de alta.
  Un PDF ya procesado antes de F-074 y reenviado después crea el documento agrupado nuevo (R22).
- **Latencia**: sv1 es síncrono; una llamada de unos segundos por PDF multipágina. El cliente de
  comun no expone timeout: el plazo lo acotan los reintentos (`max_retries=1`). Cambiarlo es comun.
- **Copias idénticas en el mismo PDF** siguen saliendo como dos documentos (como hoy, R18).
- **Fotos sueltas** de las páginas de un mismo albarán (varios adjuntos) quedan fuera.
