# F-074 · Un albarán de varias páginas es UN albarán — requisitos (v3, 2026-11-26)

Rigor **critico**. Servicios: **sv1-email** e **infra**. Prioridad 1. v1 del 2026-10-15 (aprobada), v2 y v3 del
2026-11-26 (refresco contra `dev`; regla del humano y bloque B): `progress/spec_F-074_v3.md` y `…_refresco.md`.
Numeración de v2 conservada (R1–R26), las nuevas desde R27. El bloque A va primero y se implementa antes.

## Origen y evidencia (solo recuentos y fechas)

- 2026-10-14 y 2026-10-15 (obra 0686): dos PDF de 2 páginas, un albarán cada uno, salieron como 2 cada uno.
- 2026-11-24 (obra 0726) y 2026-11-26 (`doc00342020261126100018.pdf`): albaranes de 4 páginas, 4 documentos con
  el mismo número; dos del 26-11, dados de alta por separado (sv9 escribe en Sigrid en real desde el 20-10).
- Logs del 2026-10-28 al 2026-11-26: 103 PDF multipágina (2 a 16 páginas) dieron 526 documentos.

## Regla de negocio (humano, 2026-11-26, literal) y quién decide

> «para saber si es un solo albarán, tiene que estar o en el mismo email o en el mismo pdf, además el número
> de albarán en páginas diferentes es el mismo y además los productos, importes y/o mediciones son
> diferentes: son diferentes páginas del mismo albarán (siempre misma obra y proveedor)»

- R1. Qué páginas forman un albarán lo propone la IA. Ningún código junta dos páginas por su cuenta: cada
  condición del humano es una regla más para **separar** (R5–R7, R27, R28), o se vuelve al troceo por páginas
  o al bloque A (R8–R10, R34, R35). (capa: unit)

## Definiciones

- **PDF multipágina**: adjunto (directo o interior de un correo adjunto, F-054) que el troceador reconoce como
  PDF, con el MIME real de F-113, y tiene N ≥ 2 páginas.
- **Segmentación**: respuesta de la IA, una entrada por página: `pagina`, `inicia_albaran`, `confianza_pct`
  (0–100) y, opcionales, `numero_albaran`, `indicio`, `lineas` (R27), `proveedor_cif`, `proveedor_nombre`,
  `obra_codigo` y `obra_nombre`.
- **Grupo**: rango contiguo `desde–hasta` entregado como UN documento; **grupo en curso**, el último abierto
  al recorrer las páginas en orden. **Troceo por páginas**: lo de hoy, un documento por página.
- **Bloque A activo**: `SEGMENTACION_ENABLED` = `true` y `GEMINI_API_KEY` no vacía. **Bloque B activo**: bloque
  A activo y `SEGMENTACION_CORREO_ENABLED` = `true` (por defecto `false`).
- **Candidato**: adjunto o documento interior que es PDF o imagen JPEG/PNG (D14). **Unidad de correo** (D13):
  los candidatos directos de un correo, o los documentos de nivel 1 de un mismo correo adjunto.
- **Motivo de corte** de una página que abre grupo: `ia`, `confianza`, `sin_numero`, `numero_distinto`,
  `copia`, `proveedor`, `obra` o `tope_grupo`.

## Bloque A · dentro de un mismo PDF

- R2. CUANDO llega un PDF multipágina, el bloque A está activo y N ≤ `SEGMENTACION_MAX_PAGINAS` (defecto 30),
  sv1 debe pedir la segmentación a la IA UNA vez por adjunto, con el PDF entero tal cual. (capa: unit)
- R3. CUANDO la segmentación es válida, sv1 debe entregar al intake un documento por grupo, con sus páginas en
  el orden del PDF, en lugar de uno por página. (capa: unit)
- R4. La página 1 y cada página con `inicia_albaran = true` abren grupo; una con `false` se une al grupo en
  curso salvo R5, R6, R27 y R28, por ese orden (la primera que se cumple da el motivo de corte). (capa: unit)
- R5. SI la página trae `confianza_pct` < `SEGMENTACION_CONFIANZA_MIN` (defecto 80), ENTONCES abre grupo
  (motivo `confianza`). (capa: unit)
- R6. (D11 estricta) La página solo se une si su `numero_albaran` y el de la página que abrió el grupo en curso
  son legibles y coinciden normalizados (mayúsculas, solo `[0-9A-Z]`: `12.345-a` = `12345A`). SI alguno es nulo,
  ENTONCES abre grupo (motivo `sin_numero`); SI difieren, ENTONCES abre grupo (`numero_distinto`). (capa: unit)
- R27. (copia) El resumen de líneas de una página son sus 8 primeras líneas como pares (cantidad, importe)
  redondeados a 3 y 2 decimales, en el orden impreso y sin pares vacíos. SI el resumen no es vacío y es igual
  al de otra página del grupo en curso, ENTONCES la página abre grupo (motivo `copia`, o `ia` si traía
  `inicia_albaran = true`) y su documento lleva `copia_de_pagina` en el `meta`, con la primera página igual.
  Una página sin líneas nunca es copia. (capa: unit)
- R28. (proveedor y obra) El proveedor del grupo es el primero legible de sus páginas (CIF y nombre por
  separado); igual la obra (código y nombre). Se comparan los CIF si los dos lo traen; si no, los nombres si los
  dos lo traen (normalizados como en R6); igual código y nombre de obra. SI difieren, ENTONCES la página abre
  grupo (motivo `proveedor` u `obra`). Si falta en la página o en el grupo, no se separa por eso. (capa: unit)
- R7. SI un grupo supera `SEGMENTACION_MAX_PAGINAS_GRUPO` (defecto 10, el `PREPROCESO_MAX_PAGINAS` de sv2),
  ENTONCES sus páginas se entregan una a una (motivo `tope_grupo`). (capa: unit)
- R8. SI la respuesta no trae exactamente una entrada por cada página 1..N, ENTONCES el adjunto entero va por
  troceo por páginas, con WARNING y motivo `respuesta_invalida`. (capa: unit)
- R9. SI la llamada a la IA lanza cualquier excepción (red, cuota, esquema), ENTONCES troceo por páginas con
  WARNING `error_ia:<TipoDeExcepcion>` (nunca el mensaje); no es fallo del adjunto. (capa: unit)
- R10. SI N > `SEGMENTACION_MAX_PAGINAS`, ENTONCES troceo por páginas sin llamar a la IA, motivo
  `demasiadas_paginas`. (capa: unit)
- R11. MIENTRAS el bloque A no esté activo (por defecto), sv1 debe trocear exactamente como hoy: mismos bytes,
  nombres, `meta` y `correlation_key`, sin llamar a ninguna IA. (capa: unit)
- R12. Fuera de una unidad del bloque B, un PDF de 1 página, una imagen o cualquier otro adjunto nunca llama a
  la IA y sale igual que hoy, `meta` incluido (MIME de F-113). (capa: unit)
- R13. Ninguna página se pierde ni se repite: los documentos de un adjunto cubren sus N páginas exactamente una
  vez, por cualquier camino. Nada se descarta: con R6 estricta, una página de condiciones generales, reverso o
  en blanco sin número sale como documento propio, igual que hoy. (capa: unit)
- R14. Un grupo de una página `k` sale con los bytes, el nombre (`{stem}__page_{k}_of_{N}{ext}`) y el
  `page_number = k` de hoy; uno de 2 o más, como PDF con esas páginas y nombre
  `{stem}__pages_{desde}-{hasta}_of_{N}{ext}` (relleno de hoy), `page_number = desde`, `total_pages = N`. (capa: unit)
- R15. Los bytes de un grupo dependen solo del PDF y del rango: el mismo rango da el mismo sha256 y `k–k` los
  bytes del troceo de hoy (pypdf 7.0.0, 2026-11-26). De eso depende la dedup de un reenvío (`correlation_key`,
  `source_sha256` de sv3, conservación por alta de F-053 R45). (capa: unit)
- R16. CUANDO el adjunto pasa por la segmentación (bloque A o B), el `meta` añade `page_hasta` y `segmentacion`
  (`ia`, `ia_correo` o `por_paginas:<motivo>`) y, si aplica, `copia_de_pagina` (R27) y `union_adjuntos` (R32);
  el resto como hoy (F-054, F-113), con `page_sha256` = sha256 del documento entregado. (capa: unit)
- R17. Por cada PDF multipágina, una línea INFO con el id del mensaje y del adjunto, los 8 primeros caracteres
  del sha256 del PDF, N, el origen, los rangos (`1-2,3,4-6`) y los cortes (`3:sin_numero,4:copia`). Nunca el
  nombre de un correo adjunto (F-054 R25), el `indicio` ni valores leídos. (capa: unit)
- R18. El prompt (`services/albaranes-email/config/prompt_segmentacion.yaml`) dice: es continuación la página
  con «Página k de N» (k > 1), «suma anterior» / «suma y sigue» o la tabla que sigue sin cabecera nueva; los
  totales pueden ir solo en la última; el número se transcribe en TODAS las páginas donde esté impreso, y nulo
  si no; condiciones, reverso o página en blanco son `inicia_albaran = false` si acompañan a un albarán (el
  código las separa si no traen número: R6, R13); otro número, proveedor u obra, o la COPIA de otra página
  («duplicado», «ejemplar para…», mismas líneas) empieza albarán; ante la duda, `true`. (capa: unit)
- R19. La respuesta se valida con modelos Pydantic estrictos (`extra='forbid'`, `pagina` ≥ 1, `confianza_pct`
  entre 0 y 100); si no valida, es R9. (capa: unit)
- R20. El modelo es configuración (`SEGMENTACION_MODELO`, defecto `gemini-4-argon`, D7); la llamada usa
  `LlmVisionClient` y `GeminiGenAiVisionClient` de `ruesma_comun.llm`, sin SDK en `domain`/`application`. (capa: unit)
- R21. sv2, sv3, sv4, sv5, sv6, sv9 y `ruesma_comun` no cambian: un grupo es un documento más. (capa: integración)
- R22. No hay backfill: ningún documento ya creado se toca, borra ni junta. (capa: unit)
- R23. `infra/create_sv1.ps1` y el script nuevo `infra/set_segmentacion_sv1.ps1` (solo el humano) dan a
  `ca-sv1-intake` el secreto `gemini-key` (Key Vault `GEMINI-API-KEY`) y las variables `SEGMENTACION_*`; el
  script relee y enseña los valores, nunca la clave. La imagen de sv1 instala `google-genai`. (capa: unit)
- R24. `docs/ARCHITECTURE.md` (regla 9, regla 29 y «APIs LLM») y `azure-apps/albaranes.md` (§16) dicen que
  sv1 agrupa por albarán con IA y consume Gemini, en el mismo trabajo (bloque B: su párrafo). (capa: unit)
- R25. `python -m scripts.probar_segmentacion <PDF…>` (en `services/albaranes-email`) escribe por PDF la
  respuesta de la IA, los rangos y los cortes, y al final cuenta: páginas `inicia_albaran = false` sin número,
  cortes por motivo y copias. Sin colas, blobs ni BBDD. (capa: unit)
- R26. CON `--encolar`, el script pasa cada PDF por `PollingPipeline` con un buzón de ficheros y el intake de
  colas; SI `COLAS_CONNECTION_STRING` no es Azurite, hay `COLAS_ACCOUNT_URL` o `BLOBS_ACCOUNT_URL`, o `PG_HOST`
  no es local, ENTONCES no envía nada y sale con código ≠ 0 (D9). (capa: unit)

## Bloque B · varios adjuntos del mismo correo (tras su interruptor)

- R29. DONDE el bloque B está activo, CUANDO una unidad tiene 2 o más candidatos, sv1 debe tenerlos todos
  descargados antes de ingerir ninguno de ellos y pedir UNA segmentación por unidad: un PDF con las páginas de sus
  candidatos en orden (Graph para los directos, aparición para los interiores), numeradas 1..T, diciendo en el
  texto qué páginas son de qué fichero. (capa: unit)
- R30. Los grupos se forman con las reglas del bloque A (R4–R7, R27, R28) sobre las páginas 1..T; nunca se
  junta entre unidades ni entre correos distintos (D10). (capa: unit)
- R31. Un grupo con todas sus páginas en un mismo candidato sale como lo sacaría el bloque A con ese rango
  (bytes, nombre, `page_number` y `total_pages` del candidato; una imagen o un PDF de 1 página, sus bytes de
  hoy), con `segmentacion = ia_correo`. (capa: unit)
- R32. Un grupo con páginas de 2 o más candidatos sale como UN PDF con ellas en orden (las de PDF copiadas como
  en R14, cada imagen una página: D12), nombre `{stem del primer candidato}__correo_{desde}-{hasta}_of_{T}.pdf`,
  `page_number = desde`, `page_hasta = hasta`, `total_pages = T`, MIME `application/pdf`, `attachment_sha256` =
  `page_sha256` y `union_adjuntos` (por candidato: `att_id`, sha256 de sus bytes y páginas locales `1-2`; nunca
  nombres). `copia_de_pagina` usa la numeración 1..T. (capa: unit)
- R33. Los bytes de un documento unido dependen solo de los candidatos, su orden y el rango: la misma unidad da
  el mismo sha256 dos veces (la conversión de imagen no lleva fechas ni ids variables). (capa: unit)
- R34. SI la unidad tiene T > `SEGMENTACION_MAX_PAGINAS`, la segmentación no sale `ia` (R8, R9) o falla
  construir el PDF de la unidad, ENTONCES cada candidato va por el bloque A (su propia llamada si es PDF
  multipágina), con WARNING `segmentacion_correo=bloque_a motivo=<motivo>`. (capa: unit)
- R35. (D15) SI falla la descarga o la extracción de algún candidato de la unidad, ENTONCES ese falla como hoy
  y los demás van por el bloque A, sin unión parcial. (capa: unit)
- R36. Ninguna página se pierde ni se repite: los documentos de una unidad cubren las páginas de todos sus
  candidatos exactamente una vez, por cualquier camino (R13). (capa: unit)
- R37. MIENTRAS el bloque B no esté activo, o la unidad tenga un solo candidato, sv1 hace exactamente lo del
  bloque A. Lo que no es candidato (HEIC, WebP, otro tipo) y los documentos interiores de nivel ≥ 2 nunca entran
  en una unidad. CON `SEGMENTACION_CORREO_ENABLED` y el bloque A apagado, log INFO de B desactivado. (capa: unit)
- R38. No cambian el destino del correo (Procesados/Errores, F-054 R21) ni el contexto (F-048, una petición por
  correo); un documento unido aceptado cuenta como una página aceptada. (capa: unit)
- R39. Por unidad, una línea INFO con el id del mensaje, la unidad (`exterior` o el id del correo adjunto), T,
  origen, rangos con sus candidatos (`1-2[c1],3-5[c2+c3]`) y cortes; nunca nombres ni valores leídos. (capa: unit)
- R40. `create_sv1.ps1` fija `SEGMENTACION_CORREO_ENABLED=false`; `set_segmentacion_sv1.ps1 -Correo` lo
  enciende; la librería de D12 va en los dos `requirements.txt`; `probar_segmentacion --correo <ficheros…>`
  trata los ficheros como un correo (con `--encolar`, un mensaje con varios adjuntos). (capa: unit)
