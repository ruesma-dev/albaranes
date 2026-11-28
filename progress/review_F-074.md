<!-- progress/review_F-074.md -->
Revisión incremental desde 7c349ad (bloque B, pasada 2) sobre HEAD `dfceac4`; la pasada 1 del B fue desde e3f7284; el A, aprobado en `9942db7`

# F-074 · Review

## Bloque A (T1–T11): APPROVED en `9942db7`, resumido

Revisión completa de `c4c9f31..9942db7`. Hice el recálculo de mutación (248 mutantes, 100 de 138), el RM5 en `segmentacion.py:163`, el RM7 de la guarda de R26 y la prueba de log con centinela. El humano aceptó los 4 equivalentes en `43950d4` (O-1 cerrada). Entre `9942db7` y `e3f7284` solo cambian `progress/` y `tasks.md`. Las observaciones O-2 a O-6 y la automejora siguen en la versión `b03bd16` de este fichero; la O-6 la retomo abajo (B-O3).

## Bloque B: **APPROVED** en la pasada 2 (`dfceac4`). La pasada 1 (`7c349ad`) fue CHANGES_REQUESTED, con 1 cambio que ya está cerrado

**Rigor:** `critico`, declarado en la ficha. Exige fase RED, cobertura ≥ 90 %, mutación uno por línea con muestra [100, 300] y semilla 20261030, y cero supervivientes salvo justificación que acepte el humano. También RM1–RM7. La rama no toca `harness/rigor.local.json`. La capa e2e es N/A (`CAPA E2E: N/A`).

### Pasada 1 · verificación que he hecho yo (sobre `7c349ad`)

- `ARNES_SIN_CACHE=1 bash harness/init.sh` sobre `7c349ad`. La primera vez salió con exit 1 por un solo test de la raíz, `test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`: es un test de tiempos de F-059 y la máquina estaba cargada con suites de otros proyectos (la raíz tardó 16 min). Solo pasa en 5,9 s. La rama no toca `tests/` de la raíz ni `harness/`. **La repetí una vez: exit 0 y «ENTORNO LISTO».**
  - Suites: raíz 3741 (46 skipped), sv1 512, sv2 586, sv3 1608, sv4 2562, sv5 149, sv6 706, sv9 1187 y comun 1489 (5 skipped), con 0 fallos.
  - `PUERTA COBERTURA` 99,8 % (872/874). Tamaño, rutas sensibles, carril y e2e: OK o N/A.
- **Recálculo puro** (`alcance_de_feature(base=e3f7284, rama=5df8f1f)`, `generar_mutantes` y `seleccionar`): 8 ficheros, **929 líneas**, **206 mutantes**, **117 candidatos** y **100 en la muestra**, igual que el informe fichero a fichero. Los 9 supervivientes están en la muestra con el mismo operador y el mismo texto original→mutado. No reejecuté la campaña porque declara 994,1 s, más del umbral de 60 s: me quedo en el recálculo, RM1–RM7 y RM5.
- **Experimentos sobre el pipeline**, con los dobles de `tests/` y sin tocar el árbol (scripts en mi scratchpad):
  - **R37**: el mismo correo (PDF de 3 páginas, foto, PDF de 1 página y dos correos adjuntos con PDF, PNG y JPEG) sale idéntico en estos casos: B encendido con A apagado (`segmentacion=None`) contra hoy; `union` presente con `segmentacion_correo=False` contra el bloque A. Coinciden nombre, MIME, sha256 y `meta` de cada envío, el destino y las llamadas a la IA (0 sin A).
  - **R36 en los respaldos**: con `ia` (todo junto o mixto), `error_ia` y `respuesta_invalida`, cada página de cada candidato sale exactamente una vez, comprobado por los anchos de página. La propiedad del fichero de tests solo recorre el camino `ia`.
  - **Hueco de R34/R36: un PDF de 0 páginas** (cambio requerido 1). Con un PDF sin páginas (pypdf lo lee, `len(pages) == 0`) y una foto en el mismo correo, el bloque A envía los dos y el correo va a Procesados. Con el B, pasa esto:
    - `_a_candidato` da `paginas=0` y `FicheroUnidad(1, 0)` se construye sin queja.
    - Se gasta **una llamada a la IA**.
    - `planificar_entregas` lanza `ValueError("unidad sin paginas…")` fuera de todo `try` (`polling_pipeline.py:740`).
    - El salvavidas de `run_once` lleva el correo a Errores **sin ingerir nada**, también la foto.
  - **R33**: el PDF unido de una foto JPEG más un PNG RGBA da el mismo sha256 en dos procesos distintos (`751a6733…`), sin `/ID` en el tráiler y con `CreationDate`/`ModDate` = `D:20000101000000Z` en cada página de imagen. Convierten bien los modos RGB, L, CMYK, RGBA, P, LA, 1 e I;16, y el EXIF 6 sale girado (40×30 → 11×14 pt). Lo que falle al decodificar cae en el `try` de R34.
  - **El log** (handler en la raíz, DEBUG): `CENTINELA-F074B` va en el nombre del correo adjunto, en el `indicio` y en los mensajes de las excepciones. Probé 7 caminos: `ia`, mixto, `error_ia`, inválida, unión rota, tope y rechazo del intake. **El centinela y el asunto no aparecen nunca.** Las líneas `unidad=` no llevan nombres de fichero: R39 y el WARNING de R34/R35 llevan ids, recuentos y motivos. Los `name=%r` de los documentos son logs de F-054 que ya estaban.
- **RM5 (critico), el equivalente elegido por mí: `union_documentos.py:37`** (`_BLANCO` 255→256). Diferencial de `_imagen_a_pdf` entre el original y el mutado sobre 251 imágenes generadas, con transparencia parcial y total en RGBA, LA, P y PA: **0 diferencias**. `Image.new("RGB", …, (256, 255, 255))` da `(255, 255, 255)`. Es equivalente.
- **RM7, la puerta de orden de R29** («todos descargados antes de ingerir ninguno»). En una copia del scratchpad metí la entrega de la unidad `exterior` justo después de descargar cada candidato. `test_f074_r29_todos_los_candidatos_se_descargan_antes_de_ingerir_ninguno` y el de R35 caen: la suite propia de la feature ve el orden descarga→envío.
- **C3 quater.** `azure-apps` `5023380` solo toca `albaranes.md` (+17 −4, §16). Es un commit aparte y no tiene push: `git branch -r --contains 5023380` sale vacío. Coincide con lo implementado.
- **R21 y R22.** `e3f7284..7c349ad` no toca otros servicios, `ruesma_comun` ni `tests/` de la raíz. No hay borrados ni migraciones.
- `git status` del worktree, limpio salvo `progress/mutacion_F-074.json`. No lo he tocado.

### Lectura contra la spec (lo que pidió el líder)

- **D10 y D13 (a).** `_procesar_por_unidades` trabaja por mensaje. Separa la unidad `exterior` de una unidad por correo adjunto (`etiqueta = att.id`). Lo de nivel ≥ 2 y lo que no es candidato va a `_ingerir` en el momento. Lo comprueban `test_f074_r30_nunca_mezcla_…` y `test_f074_r37_lo_que_no_es_candidato_y_el_nivel_2_…`.
- **D14.** `es_mime_candidato` sobre el MIME real deja pasar PDF, JPEG y PNG, nada más. El GIF sale suelto con sus bytes (test de R37) y `UnionDocumentos.tipo` rechaza el resto.
- **D15.** Si falla la descarga de un directo, la unidad queda `incompleta` y todo va por el bloque A con `candidato_fallido`. Un correo adjunto ilegible falla como hoy y no arrastra al exterior. Un adjunto de 0 bytes cuenta como descargado y cae en `union:EmptyFileError`.
- **R31 y R32.** Un tramo sale como el bloque A: `split` para 1 página o `split_por_rangos` del candidato, y `attachment_sha256` es el del original, igual que hoy. Varios tramos salen como `__correo_{d}-{h}_of_{T}.pdf`, con `attachment_sha256` = `page_sha256` y `union_adjuntos` sin nombres (más `content_type_declarado` si F-113 corrigió el tipo). `correo_adjunto_id` y `_nivel` vienen del primer candidato. **F-053**: la `correlation_key` del intake es `email:{msg}:{page_sha256}` y sv3 deduplica por el sha256 del documento, así que la dedup del unido depende de R33, que se cumple.
- **`copia_de_pagina`** va en la numeración 1..T, también en un tramo suelto. Lo cubren los dos tests de R32.
- **R38.** Hay un `_ResultadoAdjunto` por documento y el unido aceptado cuenta 1. R21 de F-054 decide igual.
- **El prompt** (`texto_usuario_correo`) dice qué páginas son de cada fichero sin nombrarlos. Su regla extra (mismo número, proveedor y obra) refuerza R6 y no la sustituye.
- **Infra (R40).** `create_sv1.ps1` deja `SEGMENTACION_CORREO_ENABLED=false`. `-Correo` enciende el B; sin `-Correo` el B queda en `false`. `-Apagar` apaga los dos y `-Apagar -Correo` se rechaza. El script relee la variable y nunca enseña la clave. Pillow está en los dos `requirements.txt`. Lo del parser de PowerShell (0 errores) lo dice el implementer; yo leí los scripts.
- **ARCHITECTURE, regla 29**: el párrafo del B coincide con design §11.

### Checkpoints (bloque B)

**C1** [x] `init.sh` exit 0 en la repetición. El fallo de la primera pasada es de tiempos y no tiene que ver con la feature (arriba). [x] Ficheros base presentes.
**C2** [x] Una sola feature activa (F-074, `in_review` en `dev`, `d89e735`). [x] La rama es `feature/F-074-…`. [x] `current.md` lleva el B. N/A: `history.md`, porque no se cierra nada.
**C3**
- [x] Hexagonal: `unidad_correo.py` es dominio puro y Pillow solo entra en `infrastructure/document`. El pipeline importa `UnionDocumentos` de infrastructure igual que ya importaba `PdfPageSplitter`, así que sigue el patrón de sv1 (B-O4).
- [x] Primera línea con la ruta en los 6 ficheros nuevos.
- [x] Sin prints de debug: los del script son su salida.
- [x] Sin secretos.
- [x] Todo en español.

**C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** N/A: no registra conversaciones.
**C3 quater** [x] Solo `albaranes.md`. [x] Commit aparte `5023380`. [x] Sin push. [x] Coincide con la Frontera.
**C4**
- [x] **R34 y R36 «por cualquier camino»**: en la pasada 1 estaba en `[ ]`, por el PDF de 0 páginas; se cierra en la pasada 2.
- [x] El resto de R29–R40 tiene su test (tabla de abajo).
- [x] Sin red ni BBDD.
- [x] Dobles contra el original: `SegmentadorDoble` hereda del ABC con `ficheros`. `UnionQueFalla` y `UnionRota` heredan de `UnionDocumentos`.
- [x] Verificación MANUAL de T22 y T23: pendientes y con su comando en `impl_F-074.md`. No bloquean esta review, pero sí `done`.

**C4 bis**
- [x] Fase RED con salida real de T14–T19 y T21. El aviso de proceso de T18 (RED medida con `git stash`) está declarado; la traza es real.
- [x] Cobertura `[OK]` 99,8 % (872/874).
- [x] Mutación: totales recalculados (arriba). Sin «⚠ CAMPAÑA NO VÁLIDA» y con «Sin veredicto (base rota)» = 0. La línea base corrió en los 4 workers (38,5–39,2 s).
- [x] RM1: midió `5df8f1f`. Hasta HEAD solo cambian `progress/`, `current.md` y un test nuevo de `test_f074_b_script.py`. El alcance de producción es el mismo.
- [x] RM2: media de pared 9,9 s (994/100) y 35,6 s por mutante con la suite entera, contra 39 s de línea base. Con `-x` y un 91 % de muertos, que quede por debajo es lo esperable: no hay salto de orden de magnitud.
- [x] RM3: repasé los 91 muertos y ninguno es equivalente. Los dos dudosos son observables: `frozen=False` (un test fija la inmutabilidad) y `FECHA_FIJA` febrero (un test fija `D:20000101…`).
- [x] RM5: hecho en `union_documentos.py:37` (arriba).
- [x] RM6: no se quita ninguna guarda. El `NotImplementedError` de T5 es el hueco que rellena T17, y el `if apuntador.ultima is not None` se mueve a `_Cuentas.sumar` (`probar_segmentacion.py:295`).
- [x] RM7: hecho (arriba).
- [x] Los 9 análisis están escritos y ninguno queda en `PENDIENTE`. Los 8 equivalentes los he leído contra el código y lo son: `:174` lo pisa `replace` en la línea siguiente; `:896` porque ningún motivo es `""`; los dos `strict` porque las listas tienen el mismo largo por construcción; `if intake` e `if not decision` porque son objetos sin `__bool__`; `start=2` porque el `att_id` local no se escribe. **`CALIDAD_JPEG = 90`** es aceptable sin requisito: es un parámetro de ajuste, D12 no fija calidad, R33 se cumple con cualquier valor y un test `== 90` repetiría la constante. Su verificación natural es la MANUAL de T22, con fotos reales. **Falta la aceptación escrita del humano de los 9** (B-O1).
- [x] «Evidencias» con los cuatro números y la capa e2e N/A.

**C4 ter** N/A: `rutas_sensibles.json` no declara rutas de sv1 (automejora del A).
**C5** [x] T14–T21 `[x]`, con un commit `F-074 Tn:` por tarea. T22 queda `[ ]` por su parte MANUAL, y está bien así. [x] Sin temporales nuevos.

### Cobertura del bloque B: requisito → test (`services/albaranes-email/tests/`)

| R | Test |
|---|---|
| R29 | `test_f074_b_pipeline::test_f074_r29_*` (3); `test_f074_segmentador_llm::*ficheros*`; `test_f074_b_union` |
| R30, R36 | `test_f074_b_planificar` (propiedad, 800 unidades); `test_f074_b_pipeline::test_f074_r30_*`, `test_f074_r36_propiedad_*` |
| R31, R32 | `test_f074_b_pipeline::test_f074_r31_*` (2), `test_f074_r32_*` (6) |
| R33 | `test_f074_b_union` (sha256 a 1,1 s, fechas); `test_f074_b_pipeline::test_f074_r33_*` |
| R34, R35 | `test_f074_b_pipeline::test_f074_r34_*` (5 casos + preparación), `test_f074_r35_*` (3) |
| R37 | `test_f074_b_pipeline::test_f074_r37_*`; `test_f074_cableado` (T16, 7) |
| R38, R39 | `test_f074_b_pipeline::test_f074_r38_*` (3), `test_f074_r39_*` (2) |
| R40 | `test_f074_b_script` (10); lectura de `create_sv1.ps1`, `set_segmentacion_sv1.ps1` y los requirements |
| R24 (B) | lectura: ARCHITECTURE regla 29; `azure-apps` `5023380` |

### Cambio requerido en la pasada 1 (cerrado en la pasada 2)

1. **`_entregar_unidad`**: un PDF de 0 páginas tenía que llevar la unidad al bloque A antes de llamar a la IA, y hacía falta su test.

### Pasada 2 · incremental desde `7c349ad` hasta `dfceac4`: **APPROVED**

- **El delta.** `b6d590f`, `40e7981`, `044d548`, `c0baf8d`, `2a493fe` y `dfceac4`. En producción solo entran 4 líneas (`polling_pipeline.py:721-724`); lo demás son 2 tests, `progress/` y `tasks.md`. No hay firmas nuevas, ficheros movidos ni más alcance que esas líneas.
- `ARNES_SIN_CACHE=1 bash harness/init.sh` sobre `dfceac4`: **exit 0, «ENTORNO LISTO»** a la primera. Suites: raíz 3741, sv1 514, sv2 586, sv3 1608, sv4 2562, sv5 149, sv6 706, sv9 1187 y comun 1489, con 0 fallos. `PUERTA COBERTURA` 99,8 % (874/876).
- **El cambio 1 está cerrado.** `if any(c.paginas < 1 …)` va justo después de `_a_candidato`, antes del tope, de `FicheroUnidad`, del PDF unido y de la IA, con `motivo=union:sin_paginas`. Repetí mi experimento de la pasada 1 con un PDF vacío y una foto: con el B salen `['vacio.pdf', 'foto.jpg']`, Procesados y **0 llamadas a la IA**, lo mismo que con el bloque A. R36 en los respaldos y R37 siguen dando lo mismo.
- **Las dos fases RED son reales**, y las reproduje en una copia desechable del scratchpad:
  - Quitando el arreglo, `test_f074_r34_un_pdf_sin_paginas_…` da `1 failed`. La traza de `impl_F-074.md` es la llamada a la IA con `FicheroUnidad(1, 0)`.
  - Con el mutante `total >= max_paginas` (`:726`), `test_f074_r34_una_unidad_justo_en_el_tope_…` da `1 failed`.
  - Sin cambios, los 35 de `test_f074_b_pipeline.py` pasan.
  - El test nuevo compara nombres, bytes y `meta` con el bloque A solo, más el destino.
- **Mutación, la 4.ª pasada, incremental sobre `40e7981`.**
  - El recálculo sale igual que el informe: 933 líneas, 209 mutantes, 118 candidatos y 100 en la muestra.
  - Los 7 supervivientes están en la muestra con su mismo texto. Las líneas nuevas `:721` (`< 2`) y `:726` también están, y salen muertas.
  - La fila «Modo» cuadra: 82 reutilizados, 8 reevaluados y 10 de control suman 100, y ningún muerto de control resucita.
  - El SHA medido es `40e7981`. Después solo cambian `progress/` y `tasks.md`, así que RM1 se cumple.
  - RM2: la media es 31,7 s por mutante con la suite entera, contra 37,4 s de línea base. Es coherente.
  - No reejecuté la campaña: la entera de la 3.ª pasada declara 874 s, más del umbral de 60 s.
- **Los 7 supervivientes son equivalentes. Ninguno es un hueco real.**
  - `:174` y `probar_segmentacion.py:321`: los pisa `replace(…, paginas=union.paginas(…))` y `paginas()` no los lee.
  - `unidad_correo.py:94` (`strict`): las dos listas tienen el mismo largo por construcción.
  - `probar_segmentacion.py:323` y `:361`: son objetos sin `__bool__`.
  - `:334` (`top=2`): `BuzonDeFicheros.list_unread_with_attachments` no lee `top`, como comprobé en `:140`.
  - `segmentador_llm.py:88` (`not ficheros`): solo cambia con `ficheros=()`. El pipeline y el script cortan antes de llegar con menos de 2 candidatos, y el bloque A pasa `None`.
- **T22 MANUAL, en verde** (`impl_F-074.md`). La continuación real C1 salió `1-2[c1+c2]`, tanto como PDF como en fotos, y el control salió separado. Las «fotos» son JPEG renderizados a 150 ppp: no hay fotos de móvil desde el 13-11 (B-O6).
- **Checkpoints de la pasada 2**: C1 [x]; C4 [x], porque el `[ ]` de la pasada 1 queda cerrado; C4 bis [x]: RED, recálculo, RM1, RM2, RM3 (los 93 muertos incluyen los dos nuevos, que no son equivalentes) y RM6, que no quita ninguna guarda. C5 [x]: T22 `[x]`, T23 sigue MANUAL y pendiente.

### Observaciones (no bloquean)

- **B-O1 · Aceptación del humano (critico): faltan TRES, no dos.** `mutacion_F-074.md` dice que el n.º 4, `probar_segmentacion.py:321` (`paginas=1→2`), es «el `:313` de la 2.ª pasada, desplazado». **No es así.** El script no cambia entre `5df8f1f` y `40e7981`, y `:313` (`enumerate(start=1→2)`) es otro mutante, en otra línea. Antes de `done`, el humano tiene que aceptar `segmentador_llm.py:88`, `probar_segmentacion.py:321` y `:334`. Hay que corregir también la línea del informe y la de `impl_F-074.md:186`.
- **B-O2 · El envío no es «todo o nada» por unidad.** `_enviar_entregas` prepara y envía documento a documento. Si falla la preparación del segundo, el primero ya ha entrado y el correo va a Errores. Lo prueba `test_f074_r34_un_fallo_al_preparar_…`. En el bloque A, `split_por_rangos` construye todo antes de enviar. El caso es casi imposible, porque el PDF de la unidad ya se ha leído. Si se quiere la misma garantía, basta preparar todas las `Entrega` antes del primer envío.
- **B-O3 · Defensa de R36 (es la O-6 del A).** `planificar_entregas` ya rechaza rangos que no parten 1..T. Con el cambio 1, ningún `ValueError` del dominio llega al salvavidas.
- **B-O6 · `CALIDAD_JPEG` y fotos reales.** La T22 se hizo con JPEG renderizados desde un PDF, no con fotos de móvil. La calidad 90 y el EXIF real se comprueban de verdad en T23 o en el arranque del B (D16), con la primera foto real.
- **B-O4 · Hexagonal.** `UnionDocumentos` entra en `application` como clase concreta, igual que `PdfPageSplitter`. No es nuevo de F-074. Un puerto en `domain/ports` sería lo limpio si se refactoriza sv1.
- **B-O5 · Determinismo y versiones.** R33 se cumple con la versión instalada (Pillow 13.0.0 y pypdf 7.0.0). `Pillow>=10.0` sin techo puede cambiar los bytes al subir la imagen. Es lo mismo que ya pasa con pypdf en R15, y lo para `ya_en_sigrid` (design §14).

### Automejora (propuesta para el humano, no aplicada)

- En `reviewer.md` o en C4 bis: cuando una feature crítica tiene una propiedad «por cualquier camino» (R13, R36), pedir que el test de propiedad recorra también los caminos de respaldo, o que el reviewer los pruebe con **entradas límite** (0 páginas, 0 bytes, tope exacto). El hueco del cambio 1 no lo ve la campaña de mutación: no hay línea que mutar, falta una rama.
