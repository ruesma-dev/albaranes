# F-074 · Un albarán de varias páginas es UN albarán — requisitos

Rigor **critico** (decide qué se da de alta en Sigrid: juntar dos albaranes distintos haría perder
uno, y sv1 recibe una clave de API nueva). Servicios: **sv1-email** e **infra**. Prioridad 1.
Informe del spec-author con evidencias, alternativas y preguntas: `progress/spec_F-074.md`.

## Origen (incidencia real, 2026-10-15, obra 0686)

`doc01930920261015121724.pdf`: 2 páginas, un único albarán DISCOIN n.º 2613570. sv1 lo trocea por
páginas y la bandeja enseña dos albaranes con el mismo número, proveedor y fecha (merges
`dfdc8aab…` y `5dea6509…`). El 2026-10-14 pasó lo mismo con `ALBARAN DISCOIN` (2 páginas, enviado
tres veces). El troceo existe a propósito (el escáner junta albaranes distintos en un PDF): falta
reconocer las páginas de **continuación** y juntarlas en un solo documento.

## Definiciones

- **PDF multipágina**: adjunto (directo o interior de un correo adjunto, F-054) que el troceador de
  sv1 reconoce como PDF y tiene N ≥ 2 páginas.
- **Segmentación**: respuesta de la IA para un PDF multipágina, una entrada por página: `pagina`,
  `inicia_albaran` (bool), `numero_albaran` (impreso, o nulo), `indicio` (texto breve) y
  `confianza_pct` (0–100).
- **Grupo**: rango contiguo de páginas `desde–hasta` que se entrega como UN documento.
- **Troceo por páginas**: lo de hoy, un documento por página.
- **Segmentación activa**: `SEGMENTACION_ENABLED` = `true` y `GEMINI_API_KEY` no vacía.

## Quién decide

R1. Qué páginas forman un mismo albarán lo decide la IA leyendo el PDF entero. Ningún código junta
dos páginas por su cuenta: el código solo puede **separar** (R5–R7) o volver al troceo por páginas
(R8–R10).

## Segmentación (sv1)

R2. CUANDO llega un PDF multipágina, la segmentación está activa y N ≤ `SEGMENTACION_MAX_PAGINAS`
(defecto 30), sv1 debe pedir la segmentación a la IA UNA vez por adjunto, mandándole el PDF entero
tal cual (sin trocear ni rasterizar).

R3. CUANDO la segmentación es válida, sv1 debe entregar al intake un documento por grupo, con sus
páginas en el orden del PDF original, en lugar de uno por página.

R4. Los grupos se forman así: la página 1 y cada página con `inicia_albaran = true` empiezan grupo;
una página con `inicia_albaran = false` se une al grupo en curso, salvo R5 y R6.

R5. SI una página con `inicia_albaran = false` trae `confianza_pct` < `SEGMENTACION_CONFIANZA_MIN`
(defecto 80), ENTONCES sv1 debe empezar grupo nuevo en ella (ante la duda, separar: es lo de hoy).

R6. SI una página con `inicia_albaran = false` trae `numero_albaran` y el grupo en curso ya tiene
otro distinto (comparados en mayúsculas y sin caracteres no alfanuméricos: `2.613.570` = `2613570`),
ENTONCES sv1 debe empezar grupo nuevo en ella.

R7. SI un grupo supera `SEGMENTACION_MAX_PAGINAS_GRUPO` (defecto 10, el `PREPROCESO_MAX_PAGINAS`
de sv2: más páginas no llegarían a IA1), ENTONCES sus páginas deben entregarse una a una.

R8. SI la respuesta no trae exactamente una entrada por cada página 1..N (falta, sobra, repetida o
fuera de rango), ENTONCES el adjunto entero debe ir por troceo por páginas, con un WARNING y motivo
`respuesta_invalida`.

R9. SI la llamada a la IA lanza cualquier excepción (red, cuota, respuesta que no valida contra el
esquema), ENTONCES el adjunto debe ir por troceo por páginas, con un WARNING con motivo
`error_ia:<TipoDeExcepcion>` (solo el tipo, nunca el mensaje), y eso no es un fallo del adjunto: el
correo va a `Procesados` si sus páginas se aceptan.

R10. SI N > `SEGMENTACION_MAX_PAGINAS`, ENTONCES troceo por páginas sin llamar a la IA, motivo
`demasiadas_paginas`.

R11. MIENTRAS la segmentación no esté activa (por defecto no lo está), sv1 debe trocear exactamente
como hoy: mismos bytes, nombres, `meta` y `correlation_key`, sin llamar a ninguna IA.

R12. Un PDF de 1 página, una imagen o cualquier otro adjunto nunca llama a la IA y sale igual que
hoy, `meta` incluido, esté o no activa la segmentación.

R13. Ninguna página se pierde ni se repite: los documentos que salen de un adjunto cubren sus N
páginas exactamente una vez, por cualquier camino (IA, R5–R7, R8–R10). Las páginas de anexo,
condiciones generales o en blanco van en el grupo que diga la IA; nunca se descartan.

## El documento entregado

R14. Un grupo de una página `k` sale con los bytes, el nombre (`{stem}__page_{k}_of_{N}{ext}`) y el
`page_number = k` de hoy. Un grupo de dos o más páginas sale como un PDF con esas páginas, nombre
`{stem}__pages_{desde}-{hasta}_of_{N}{ext}` (mismo relleno de dígitos que hoy), `page_number =
desde` y `total_pages = N`.

R15. Los bytes de un grupo dependen solo del PDF de entrada y del rango: trocear dos veces el mismo
PDF con los mismos rangos da el mismo sha256, y el rango `k–k` da los mismos bytes que el troceo
por páginas de hoy. De eso depende que un reenvío del mismo PDF siga detectándose como duplicado
(`correlation_key` de sv1, `source_sha256` de sv3).

R16. CUANDO la segmentación esté activa y el adjunto sea un PDF multipágina, el `meta` de cada
documento debe añadir exactamente dos claves: `page_hasta` (entero) y `segmentacion` (`ia` o
`por_paginas:<motivo>`); el resto del `meta` como hoy, con `page_sha256` = sha256 del documento
entregado.

R17. Por cada PDF multipágina, sv1 debe escribir una línea INFO con el id del mensaje, el id del
adjunto, N, el origen y los rangos (`1-2,3,4-6`). Nunca el nombre de un correo adjunto (F-054 R25)
ni el `indicio` de la IA.

## La IA de segmentación

R18. El prompt vive versionado en `services/albaranes-email/config/prompt_segmentacion.yaml` y dice:
es continuación una página con «Página k de N» (k > 1), «suma anterior» / «suma y sigue», la tabla
de líneas que sigue sin cabecera nueva o el mismo número de albarán; los totales pueden estar solo
en la última; las condiciones generales, el reverso o una página en blanco van con el albarán al que
acompañan; una página con número distinto, o la COPIA de una página ya vista («duplicado»,
«ejemplar para…»), empieza albarán; ante la duda, `inicia_albaran = true`.

R19. La respuesta se valida con un modelo Pydantic estricto (`extra='forbid'`, `pagina` ≥ 1,
`confianza_pct` entre 0 y 100); si no valida, es R9.

R20. El modelo es configuración (`SEGMENTACION_MODELO`, defecto `gemini-3.7-flash`, el de IA1) y la
llamada usa el puerto `LlmVisionClient` y el cliente Gemini de `ruesma_comun.llm` (con su política
de reintentos); ni `domain` ni `application` importan un SDK de IA.

## Lo que no cambia

R21. sv2, sv3, sv4, sv5, sv6, sv9 y `ruesma_comun` no cambian: un grupo es un documento más
(1 mensaje = 1 documento) y IA1 ya lee PDF de varias páginas (una imagen por página).

R22. No hay backfill: ningún documento ya creado se toca, borra ni junta.

## Infra y documentación

R23. `infra/create_sv1.ps1` y un script nuevo `infra/set_segmentacion_sv1.ps1` (lo ejecuta solo el
humano) dan a `ca-sv1-intake` el secreto `gemini-key` (referencia a `GEMINI-API-KEY` de Key Vault
por la identidad gestionada) y las variables `SEGMENTACION_*`; el script relee y enseña los valores.

R24. `docs/ARCHITECTURE.md` (regla 9 y tabla de servicios) y `azure-apps/albaranes.md` dicen que
sv1 agrupa por albarán con IA y consume la API de Gemini, en el mismo trabajo.

R25. `services/albaranes-email/scripts/probar_segmentacion.py` recibe rutas de PDF locales y escribe
por cada una la segmentación de la IA y los rangos finales, sin colas, blobs ni BBDD (medición
manual del humano).
