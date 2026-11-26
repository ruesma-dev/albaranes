<!-- progress/spec_F-074_v3.md -->
# F-074 · spec v3 (spec-author, 2026-11-26)

Spec v3 en `specs/F-074-albaran-varias-paginas/` (requirements 147/150, design 249/250, tasks T0–T25 con una
tarea por línea). Parte de la v2 (`cbe3b40`, informe `progress/spec_F-074_refresco.md`) y de las decisiones del
humano del 2026-11-26. Sin código: solo spec y este informe.

# Resumen de la spec · F-074 Un albarán de varias páginas es UN albarán

**Qué se hace:** sv1 pide a la IA (Gemini) qué páginas forman cada albarán y entrega un documento por grupo
en vez de uno por página. **Bloque A** (primero): dentro de un mismo PDF. **Bloque B** (después, tras
`SEGMENTACION_CORREO_ENABLED`, apagado): varios PDF e imágenes del mismo correo, una llamada por correo. La IA
propone; el código solo separa: confianza baja, número ilegible o distinto (estricto), copia (mismas líneas),
otro proveedor u otra obra, grupo de más de 10 páginas; si la IA falla, troceo por páginas o bloque A.

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1–D5 (P1–P5) | lo de v1 | (a) | (a) · humano 2026-10-15 |
| D6 · Adjuntos sueltos de un albarán | (a) feature aparte; (b) dentro de F-074 | (a) | (b) bloque B dentro de F-074 · humano 2026-11-26 |
| D7 · Modelo | (a) `gemini-4-argon`, midiendo también `gemini-3.7-flash`; (b) `gemini-3.7-flash` | (a) | (a) · humano 2026-11-26 |
| D8 · Verificación en producción | (a) primeros PDF multipágina reales; (b) reenviar el del 15-10 | (a) | (a) · humano 2026-11-26 |
| D9 · Prueba local | (a) Azurite y PG local con `--encolar`; (b) solo el script | (a) | (a) · humano 2026-11-26 |
| D10 · Ámbito de una unión | (a) mismo PDF o mismo correo, nunca entre correos; (b) solo PDF; (c) también entre correos | (a) | (a) · humano 2026-11-26 |
| D11 · Continuación sin número | (a) estricta: separa; (b) se une si la IA lo dice | (a) | (a) · humano 2026-11-26 |
| D12 · Imagen a página PDF (B) | (a) Pillow ≥ 10 con fechas fijas (recodifica el JPEG); (b) img2pdf (JPEG tal cual; trae pikepdf); (c) sin imágenes, solo PDF | (a) | |
| D13 · «Mismo correo» con correos adjuntos | (a) directos del exterior entre sí; cada correo adjunto, sus documentos de nivel 1 entre sí; nunca exterior con interior; nivel ≥ 2, solos; (b) exterior y nivel 1 de sus correos adjuntos juntos; (c) además cada correo anidado (toca el extractor de F-054) | (a) | |
| D14 · Imágenes que entran | (a) JPEG y PNG (HEIC, WebP, GIF, TIFF salen solas, como hoy); (b) también HEIC (`pillow-heif`) | (a) | |
| D15 · Un candidato falla al descargar o extraer | (a) ese falla como hoy y el resto va por el bloque A; (b) el resto forma la unidad | (a) | |
| D16 · Cuándo se enciende el B | (a) tras ver el A en producción y las cifras de T22; (b) a la vez | (a) | |

**¿Cruza la frontera del proyecto?** Sí: sv1 consume la API de Gemini con el secreto existente
`GEMINI-API-KEY` de Key Vault (lo usan sv2 y sv5), variables nuevas en `ca-sv1-intake` y claves nuevas en
`workflow_runs.payload_json`. Ningún endpoint, tabla, cola ni recurso compartido cambia. Se actualiza
`azure-apps/albaranes.md` (§16 nueva y fila de sv1 en §14), en commit aparte (T10 y T20).
**Riesgos:** juntar dos albaranes distintos (el segundo no llega a Sigrid); defensas: las reglas de separar y
«ante la duda, empieza albarán». R6 estricta deja sueltas las continuaciones sin número (condiciones, reverso,
en blanco): es lo de hoy, y R25 lo cuenta. Bloque B: más llamadas a Gemini (todo correo con 2+ adjuntos), las
imágenes se recodifican al unirse, y fotos fuera de orden quedan unidas en ese orden. Argon dobla precio el
2026-12-01 y comparte cuota con IA1.
**Fuera de alcance:** backfill de lo ya creado (D4); juntar entre correos distintos (D10); HEIC y demás
imágenes en el B (D14 (a)); documentos de nivel ≥ 2 de un correo adjunto (D13 (a)); tocar IA1, sv2, sv3, sv9 o
`ruesma_comun`.
**Nivel de rigor:** `critico` (disparadores 2, decide qué escribe sv9 en Sigrid en real, y 3, secreto nuevo
en `ca-sv1-intake`).

Esto sustituye a la PARADA 1: tu OK aprueba la spec y el plan.

## Qué cambia desde la v2

| Tema | v2 | v3 |
|---|---|---|
| Organización | un solo bloque | **bloque A** (mismo PDF, R1–R28, T1–T13) y **bloque B** (mismo correo, R29–R40, T14–T23); numeración de v2 conservada |
| Regla del humano | no estaba | cita literal en requirements; cada condición, una regla para separar (R1) |
| Número (R6) | separa solo si los dos números existen y difieren | **estricta** (D11): sin número en la página o en el grupo ⇒ separa (`sin_numero`) |
| R18 / R13 | «condiciones, reverso o blanco van con su albarán» | ya no se cumple: salen sueltas si no traen número (como hoy); el prompt pide el número en TODAS las páginas |
| Copia | solo en el prompt; «copias idénticas salen como dos» era un riesgo | **R27**: resumen de 8 pares (cantidad, importe); igual a otra página del grupo ⇒ separa; `meta.copia_de_pagina` |
| Proveedor y obra | no | **R28**: CIF (o nombre) y código (o nombre) de obra; distintos ⇒ separa; si falta, no |
| Respuesta de la IA | 5 campos | + `lineas`, `proveedor_cif`, `proveedor_nombre`, `obra_codigo`, `obra_nombre` |
| Motivos de corte | no | `ia`, `confianza`, `sin_numero`, `numero_distinto`, `copia`, `proveedor`, `obra`, `tope_grupo`; en el log (R17, R39) |
| Script (R25) | respuesta y rangos | + `continuaciones_sin_numero`, cortes por motivo y copias (para revisar D11); `--correo` (R40) |
| D6 | fuera (feature aparte) | **bloque B dentro de F-074** (R29–R40), tras `SEGMENTACION_CORREO_ENABLED` |
| `meta` (R16) | exactamente dos claves | `page_hasta`, `segmentacion` (+ `ia_correo`) y, si aplica, `copia_de_pagina` y `union_adjuntos` |
| Pipeline | F-113 dentro de `_ingerir` | extraído tal cual a `_mime_real`; `_process_message` en dos fases solo con el B activo |
| Dependencias | `google-genai` | + la de D12 (Pillow) para el B |
| Decisiones | D7–D9 abiertas | D7–D11 decididas; D6 actualizada; **D12–D16 nuevas sin decidir** |
| Despliegue | T14 | T24; el B se enciende aparte (`-Correo`, D16) |

## Bloque B: lo leído en el código de sv1 (2026-11-26, rama en `cbe3b40`)

- `PollingPipeline._process_message` es el único sitio que ve el correo entero: `list_attachments` (orden de
  Graph; `mail_client.py` no pide `$orderby`), una pasada que separa directos y correos adjuntos (F-054 R20) y
  una petición de contexto (F-048). Después procesa adjunto a adjunto: descarga y `_ingerir` (F-113, sha256,
  troceo, intake). Nunca hay dos adjuntos en memoria a la vez: el B lo cambia con una fase «recoger».
- `MimeDocumentoExtractor` devuelve los documentos interiores en orden de aparición con su `nivel`, pero no
  dice de qué correo anidado sale cada uno: por eso D13 (a) se queda en el nivel 1 (todos del mismo correo
  adjunto) y no toca el extractor.
- `IntakeColaClient` sube siempre a `input/{document_id}.pdf` con el MIME que le pasan; `correlation_key` =
  `email:{msg}:{page_sha256}`; sv3 deduplica por `source_sha256` (sha256 de los bytes recibidos) y guarda
  `attachment_sha256` como `source_attachment_sha256` (solo informativo): para un unido, `attachment_sha256` =
  su propio sha256 y la procedencia va en `union_adjuntos`.
- Imagen: `infra/manifests/sv1/requirements.txt` solo trae `pydantic-settings`, `pypdf` y `psycopg`; pypdf no
  convierte imágenes en páginas ⇒ hace falta una librería (D12). sv2 usa PyMuPDF, que no se propone para sv1
  (pesa y no aporta sobre Pillow para esto).

## Medición de hoy (Pillow, scratchpad; nada versionado)

Con Pillow 13.0.0 y pypdf 7.0.0 del `.venv` raíz, sobre una imagen sintética de 800×1100:
- `Image.save(format="PDF")` del mismo JPEG dos veces, separadas 1,2 s: **sha256 distinto** (escribe
  `CreationDate`). Con `creationDate`/`modDate` fijos (`time.struct_time`; un `datetime` lanza `TypeError`):
  **iguales**. PNG: igual dentro del mismo segundo.
- El JPEG **no** se incrusta tal cual: Pillow lo recodifica (148 495 B de JPEG ⇒ 135 292 B de PDF). Si se quiere
  sin pérdida, es D12 (b).
- Unir dos de esas páginas con `PdfWriter.add_page` dos veces: mismo sha256 (R33 alcanzable).

## Para el líder

- D12–D16 deben decidirse antes de T14; el bloque A (T1–T13) no depende de ellas.
- `progress/current.md` actualizado (entrada F-074). No he tocado `features.json` ni `BACKLOG.md`.
