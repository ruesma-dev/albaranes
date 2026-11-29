<!-- progress/spec_F-074_refresco.md -->
# F-074 · refresco de la spec contra `dev` (spec-author, 2026-11-26)

Spec v2 en `specs/F-074-albaran-varias-paginas/` (requirements 143/150, design 240/250, tasks T0–T15; la
puerta de tamaño, en verde). Informe de v1 y PARADA 1 aprobada el 2026-10-15: `progress/spec_F-074.md`.
**Superada por la v3 del mismo día** (D7–D9 decididas, regla del humano, bloque B): `progress/spec_F-074_v3.md`.

## 0. Merge de `dev`

`git merge dev` (sin rebase ni push) en el worktree: conflicto solo en `BACKLOG.md`, `harness/features.json` y
`progress/current.md`, los tres de contabilidad del arnés. Resuelto con la versión de `dev` (la ficha de
F-074 ya vive en `dev`, `spec_ready`, prioridad 1; `BACKLOG.md` es generado; el bloque de F-074 que la rama
añadía a `current.md` era el del 2026-10-15, ya recogido en `progress/spec_F-074.md`). Commit `e900124`.
Ningún fichero de código ni de spec en conflicto. Si el líder prefería parar ante cualquier conflicto, basta
con `git reset --hard 5270e01` en la rama: no hay nada más encima.

## 1. Qué sigue valiendo (comprobado en el código de hoy)

- `PdfPageSplitter.split` y `PreparedDocument` sin cambios desde la spec; nombres `__page_k_of_N` con relleno
  `max(3, len(str(N)))`.
- `correlation_key = email:{msg}:{page_sha256}` (`intake_cola_adapter.py`); sv3 deduplica por `source_sha256`
  y traduce del `meta` solo `_MAPEO_DOCUMENTO` (`page_number`, `total_pages` ⇒ `page_count`, ...): las claves
  nuevas no rompen nada y no hay DDL.
- `LlmVisionClient.extract_document(model, instructions, user_text, attachment, attachments,
  response_model)` igual; el cliente Gemini manda un PDF como `Part.from_bytes` y sigue sin exponer timeout.
- `PREPROCESO_MAX_PAGINAS` = **10** (defecto en `extract_albaran_pipeline.py` y en `imaging/preprocess.py`;
  la variable no está fijada en `ca-sv2-extraccion`, leído en Azure en solo lectura). IA1 e IA2 reciben todas
  las imágenes por página. El prompt de IA1 sigue diciendo «si el documento es multipágina, procesa el
  documento completo».
- F-054: los PDF interiores pasan por el mismo método; `att_id` es el del correo adjunto.
- Nadie fuera de sv1 interpreta `__page_` ni `page_number`: sv4 enseña `source_filename` como texto y el PDF
  en un `iframe`; sv9 adjunta el PDF en Sigrid con nombre por `document_id`; sv5/sv6 trabajan por documento.
  La «división» de sv4 (F-065) es de líneas, no de documentos.
- Determinismo de pypdf: medido hoy con **pypdf 7.0.0** (el `.venv` raíz) sobre un PDF de 2 páginas del banco:
  mismo rango ⇒ mismo sha256, y `(1,1)`/`(2,2)` iguales a `split`.

## 2. Qué ha cambiado y cómo queda en v2

| Hallazgo | En v1 | En v2 |
|---|---|---|
| El método que trocea es `_ingerir` | `_procesar_fichero` (no existía ni el 15-10) | `_ingerir`, después del bloque F-113 |
| F-113 corrige MIME y nombre antes del troceo | no existía | la segmentación usa el MIME real; tests de F-113 sin tocar |
| Cliente Gemini | `GeminiGenaiClient` | `GeminiGenAiVisionClient` (nombre real) |
| Modelo | `gemini-3.7-flash`, «el de IA1» | IA1 es `gemini-4-argon` desde el 2026-10-20 (F-085; leído en Azure hoy) ⇒ **D7** |
| La imagen de sv1 sale de `infra/manifests/sv1/` (`comun[azure]`, sin `llm`) | solo `requirements.txt` del servicio | `google-genai` también en `infra/manifests/sv1/requirements.txt` (sin esto, `import google.genai` falla) |
| Regla de ARCHITECTURE | 22 (hoy es de F-078) | **29** |
| Sección de `azure-apps/albaranes.md` | §11 (hoy es de F-076) | **§16** y fila de sv1 en §14 |
| Prueba local antes de producción (regla del humano del 2026-11-13) | no había | R26, T13 y **D9** |
| sv9 escribe de verdad desde el 2026-10-20 | sv9 en simulación | rigor con disparador 2 explícito; T14 según **D8** |
| Log de R17 | id del adjunto | + `sha=` de 8 caracteres (varios PDF interiores comparten id de correo adjunto) |
| Formato de SPECS.md | sin `(capa: …)`, sin «Frontera», sin tabla | capas en cada R, §14 Frontera, §15 Decisiones |
| T12 | `..\..\evals\inputs\…` (no existe en el worktree: `evals/inputs/` no se versiona) | ruta del árbol principal y `python -m scripts.probar_segmentacion` |
| Valores de albaranes en la spec | proveedor y número del caso del 15-10 | quitados (solo recuentos, fechas, obra y merges) |

Nada choca con lo aprobado salvo lo que va a D7 y D8 (abajo). Lo demás de v1 se conserva tal cual
(R1–R19, R22, umbrales 80/10/30, nombres `__pages_…`, `page_number = desde`, apagada por defecto, sin backfill).

## 3. Mediciones de hoy (solo lectura)

- **Log Analytics** `log-albaranes-dev` (retención 30 días: 2026-10-28 a 2026-11-26; no llega al 15-10), por
  `fuente-doc-blob` de sv2: **103 PDF multipágina** distintos ⇒ **526 documentos**; 105 adjuntos de una página.
  Por N: 24 de 2 páginas, 18 de 3, 22 de 4, 10 de 5, 8 de 6, 5 de 7, 6 de 8, 1 de 9, 3 de 10, 3 de 11, 3 de 12
  y 1 de 16. En sv1, 112 de 211 correos traen algún PDF multipágina (en v1 eran 12 de 33). Máximo 16 páginas:
  el tope de 30 (R10) no se toca; 7 PDF superan las 10 páginas (R7 aplica si la IA los junta todos).
- **2026-11-24**: tres PDF de 4 páginas, cada uno troceado en 4 documentos. Cuál es el de la obra 0726 no sale
  del log (sv2 no escribe la obra en claro).
- **2026-11-26**: `doc00342020261126100018.pdf` ⇒ 4 documentos (IA1 y IA2 una vez por página); sv9 dio de
  alta dos de ellos por separado (`registrado`, 11:40 y 11:46 UTC).
- **Mismo número, proveedor y fecha**: el log no lleva el número ni el proveedor; solo se mide en la BBDD
  (T0, Anexo A de `progress/spec_F-074.md`, ahora desde el 2026-10-15). Pendiente del humano.
- **Azure** (solo lectura): `ca-sv2-extraccion` con `GEMINI_MODEL=gemini-4-argon` y secreto `gemini-key`;
  `ca-sv1-intake` (`sv1:r20261031-0052`) sin secretos ni variables de IA.

## 4. Decisiones para el humano (design §15; «Decidido» vacío)

- **D7 · modelo por defecto.** Reabre el modelo de P5. Recomendado (a) `gemini-4-argon` (el IA1 de hoy,
  probado con `google-genai` 3.0), y medir también `gemini-3.7-flash` en T12. Ojo: Argon dobla precio el
  2026-12-01 y comparte cuota con IA1 (~100 llamadas más al mes, y menos documentos para IA1/IA2).
- **D8 · verificación en producción.** Reabre «reenviar el correo del 15-10 y papelera a mano» de P4: con
  sv9 en real, esas páginas pueden tener alta (y sv4 no deja tocar un documento con alta). Recomendado (a):
  verificar con los primeros PDF multipágina reales tras encender; reenvío solo de un PDF sin altas.
- **D9 · prueba local.** Nueva por la regla del 2026-11-13. Recomendado (a) `--encolar` sobre Azurite y PG
  local, y mirar la bandeja de sv4 local (T13).

## 5. Fuera de F-074 (para que el líder lo valore)

Los documentos ya creados por páginas con alta en Sigrid (como los dos del 26-11) siguen así: sin backfill
(D4). Si una continuación quedó `ya_en_sigrid`, sus líneas no están en Sigrid; repasarlo es trabajo manual o
una ficha aparte.
