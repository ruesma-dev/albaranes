# F-074 · Un albarán de varias páginas es UN albarán — requisitos (v2, refresco 2026-11-26)

Rigor **critico**. Servicios: **sv1-email** e **infra**. Prioridad 1. v1 del 2026-10-15 (PARADA 1 aprobada ese
día); v2 contrastada con el código de `dev` del 2026-11-26. Qué cambia de v1 a v2 y las mediciones:
`progress/spec_F-074_refresco.md`. Evidencias, alternativas y preguntas de v1: `progress/spec_F-074.md`.

## Origen y evidencia (solo recuentos y fechas)

- **2026-10-14 y 2026-10-15** (obra 0686): dos PDF de 2 páginas, cada uno un solo albarán, salieron como dos
  albaranes con el mismo número, proveedor y fecha (merges `dfdc8aab…` y `5dea6509…`).
- **2026-11-24** (obra 0726): un albarán de 4 páginas salió como 4 documentos con el mismo número.
- **2026-11-26**: `doc00342020261126100018.pdf` (4 páginas) se troceó en 4 documentos; dos se dieron de alta
  en Sigrid por separado (sv9, estado `registrado`).
- **Logs de producción, 2026-10-28 a 2026-11-26** (retención de 30 días): 103 PDF multipágina distintos
  (de 2 a 16 páginas) dieron **526 documentos**, frente a 105 adjuntos de una página.
- Desde el 2026-10-20 sv9 escribe de verdad en Sigrid: cada página es un alta. Una continuación con el
  mismo número y CIF queda `ya_en_sigrid` (sus líneas no llegan) o, si se lee otro número, es otra alta.

El troceo existe a propósito (el escáner junta albaranes distintos en un PDF): falta reconocer las páginas
de **continuación** y juntarlas en un solo documento.

## Definiciones

- **PDF multipágina**: adjunto (directo o interior de un correo adjunto, F-054) que el troceador de sv1
  reconoce como PDF, con el MIME real de F-113, y tiene N ≥ 2 páginas.
- **Segmentación**: respuesta de la IA para un PDF multipágina, una entrada por página: `pagina`,
  `inicia_albaran` (bool), `numero_albaran` (impreso, o nulo), `indicio` (texto breve) y `confianza_pct` (0–100).
- **Grupo**: rango contiguo de páginas `desde–hasta` que se entrega como UN documento.
- **Troceo por páginas**: lo de hoy, un documento por página.
- **Segmentación activa**: `SEGMENTACION_ENABLED` = `true` y `GEMINI_API_KEY` no vacía.

## Quién decide

R1. Qué páginas forman un mismo albarán lo decide la IA leyendo el PDF entero. Ningún código junta dos
páginas por su cuenta: el código solo puede **separar** (R5–R7) o volver al troceo por páginas (R8–R10).
(capa: unit)

## Segmentación (sv1)

R2. CUANDO llega un PDF multipágina, la segmentación está activa y N ≤ `SEGMENTACION_MAX_PAGINAS` (defecto
30), sv1 debe pedir la segmentación a la IA UNA vez por adjunto, mandándole el PDF entero tal cual (sin
trocear ni rasterizar). (capa: unit)

R3. CUANDO la segmentación es válida, sv1 debe entregar al intake un documento por grupo, con sus páginas en
el orden del PDF original, en lugar de uno por página. (capa: unit)

R4. Los grupos se forman así: la página 1 y cada página con `inicia_albaran = true` empiezan grupo; una
página con `inicia_albaran = false` se une al grupo en curso, salvo R5 y R6. (capa: unit)

R5. SI una página con `inicia_albaran = false` trae `confianza_pct` < `SEGMENTACION_CONFIANZA_MIN` (defecto
80), ENTONCES sv1 debe empezar grupo nuevo en ella (ante la duda, separar: es lo de hoy). (capa: unit)

R6. SI una página con `inicia_albaran = false` trae `numero_albaran` y el grupo en curso ya tiene otro
distinto (comparados en mayúsculas y sin caracteres no alfanuméricos: `12.345-a` = `12345A`), ENTONCES
sv1 debe empezar grupo nuevo en ella. (capa: unit)

R7. SI un grupo supera `SEGMENTACION_MAX_PAGINAS_GRUPO` (defecto 10, el `PREPROCESO_MAX_PAGINAS` de sv2,
comprobado el 2026-11-26: más páginas escaneadas no llegarían a IA1), ENTONCES sus páginas deben
entregarse una a una. (capa: unit)

R8. SI la respuesta no trae exactamente una entrada por cada página 1..N (falta, sobra, repetida o fuera de
rango), ENTONCES el adjunto entero debe ir por troceo por páginas, con un WARNING y motivo
`respuesta_invalida`. (capa: unit)

R9. SI la llamada a la IA lanza cualquier excepción (red, cuota, respuesta que no valida contra el esquema),
ENTONCES el adjunto debe ir por troceo por páginas, con un WARNING con motivo `error_ia:<TipoDeExcepcion>`
(solo el tipo, nunca el mensaje), y eso no es un fallo del adjunto: el correo va a `Procesados` si sus
páginas se aceptan. (capa: unit)

R10. SI N > `SEGMENTACION_MAX_PAGINAS`, ENTONCES troceo por páginas sin llamar a la IA, motivo
`demasiadas_paginas`. (capa: unit)

R11. MIENTRAS la segmentación no esté activa (por defecto no lo está), sv1 debe trocear exactamente como hoy:
mismos bytes, nombres, `meta` y `correlation_key`, sin llamar a ninguna IA. (capa: unit)

R12. Un PDF de 1 página, una imagen o cualquier otro adjunto nunca llama a la IA y sale igual que hoy, `meta`
incluido (con la corrección de MIME de F-113), esté o no activa la segmentación. (capa: unit)

R13. Ninguna página se pierde ni se repite: los documentos que salen de un adjunto cubren sus N páginas
exactamente una vez, por cualquier camino (IA, R5–R7, R8–R10). Las páginas de anexo, condiciones generales o
en blanco van en el grupo que diga la IA; nunca se descartan. (capa: unit)

## El documento entregado

R14. Un grupo de una página `k` sale con los bytes, el nombre (`{stem}__page_{k}_of_{N}{ext}`) y el
`page_number = k` de hoy. Un grupo de dos o más páginas sale como un PDF con esas páginas, nombre
`{stem}__pages_{desde}-{hasta}_of_{N}{ext}` (mismo relleno de dígitos que hoy), `page_number = desde` y
`total_pages = N`. (capa: unit)

R15. Los bytes de un grupo dependen solo del PDF de entrada y del rango: trocear dos veces el mismo PDF con
los mismos rangos da el mismo sha256, y el rango `k–k` da los mismos bytes que el troceo por páginas de hoy
(medido con pypdf 7.0.0 el 2026-11-26). De eso depende la dedup de un reenvío (`correlation_key` de sv1,
`source_sha256` de sv3 y la conservación por alta de F-053 R45). (capa: unit)

R16. CUANDO la segmentación esté activa y el adjunto sea un PDF multipágina, el `meta` de cada documento debe
añadir exactamente dos claves: `page_hasta` (entero) y `segmentacion` (`ia` o `por_paginas:<motivo>`); el
resto del `meta` como hoy (F-054, F-113), con `page_sha256` = sha256 del documento entregado. (capa: unit)

R17. Por cada PDF multipágina, sv1 debe escribir una línea INFO con el id del mensaje, el id del adjunto, los
8 primeros caracteres del sha256 del PDF (distingue los PDF interiores de un mismo correo adjunto), N, el
origen y los rangos (`1-2,3,4-6`). Nunca el nombre de un correo adjunto (F-054 R25) ni el `indicio`. (capa: unit)

## La IA de segmentación

R18. El prompt vive versionado en `services/albaranes-email/config/prompt_segmentacion.yaml` y dice: es
continuación una página con «Página k de N» (k > 1), «suma anterior» / «suma y sigue», la tabla de líneas que
sigue sin cabecera nueva o el mismo número de albarán; los totales pueden estar solo en la última; las
condiciones generales, el reverso o una página en blanco van con el albarán al que acompañan; una página con
número distinto, o la COPIA de una página ya vista («duplicado», «ejemplar para…»), empieza albarán; ante la
duda, `inicia_albaran = true`. (capa: unit)

R19. La respuesta se valida con un modelo Pydantic estricto (`extra='forbid'`, `pagina` ≥ 1, `confianza_pct`
entre 0 y 100); si no valida, es R9. (capa: unit)

R20. El modelo es configuración (`SEGMENTACION_MODELO`; defecto según D7, recomendado `gemini-4-argon`, el de
IA1 en producción el 2026-11-26) y la llamada usa el puerto `LlmVisionClient` y `GeminiGenAiVisionClient` de
`ruesma_comun.llm` (con su política de reintentos); ni `domain` ni `application` importan un SDK de IA. (capa: unit)

## Lo que no cambia

R21. sv2, sv3, sv4, sv5, sv6, sv9 y `ruesma_comun` no cambian: un grupo es un documento más (1 mensaje = 1
documento), IA1 e IA2 ya reciben una imagen por página y sv9 adjunta en Sigrid el PDF entero del documento
(nombre por `document_id`). (capa: integración)

R22. No hay backfill: ningún documento ya creado se toca, borra ni junta. (capa: unit)

## Infra, documentación y medición

R23. `infra/create_sv1.ps1` y un script nuevo `infra/set_segmentacion_sv1.ps1` (lo ejecuta solo el humano)
dan a `ca-sv1-intake` el secreto `gemini-key` (referencia a `GEMINI-API-KEY` de Key Vault por la identidad
gestionada) y las variables `SEGMENTACION_*`; el script relee y enseña los valores, nunca la clave. La imagen
de sv1 (`infra/manifests/sv1/requirements.txt`) instala `google-genai`. (capa: unit)

R24. `docs/ARCHITECTURE.md` (regla 9, regla nueva 29 y «APIs LLM») y `azure-apps/albaranes.md` (§16 nueva)
dicen que sv1 agrupa por albarán con IA y consume la API de Gemini, en el mismo trabajo. (capa: unit)

R25. `python -m scripts.probar_segmentacion <PDF…>` (en `services/albaranes-email`) escribe por cada PDF local
la segmentación de la IA y los rangos finales, sin colas, blobs ni BBDD (medición manual). (capa: unit)

R26. (D9) CON `--encolar`, el mismo script debe pasar cada PDF por el camino real de sv1 (`PollingPipeline`
con un buzón de ficheros y el intake de colas) y SI `COLAS_CONNECTION_STRING` no es Azurite, hay
`COLAS_ACCOUNT_URL` o `BLOBS_ACCOUNT_URL`, o `PG_HOST` no es local, ENTONCES no debe enviar nada y salir con
código ≠ 0. (capa: unit)
