<!-- progress/review_F-074.md -->
Revisión completa (pasada 1), bloque A (T1–T11), `dev` c4c9f31 .. HEAD `9942db7`

# F-074 · Review del bloque A

**Veredicto: APPROVED** (T1–T11). Son pasos MANUAL y siguen pendientes, sin bloquear esta review: T0, y T12 y T13 (Gemini real y Azurite: D9, antes de desplegar). El bloque B (T14–T23), T24 y T25 quedan fuera. **Condición para `done`** (O-1): el humano acepta por escrito los 4 equivalentes.

**Rigor:** `critico`, declarado en la ficha (`harness/features.json`). Las puertas que exige: fase RED, cobertura ≥ 90 % de lo cambiado y mutación uno por línea, muestreada a [100, 300] con la semilla 20261030, con cero supervivientes salvo equivalentes que acepta el humano. También RM1–RM7. La rama no toca `harness/rigor.local.json`. La capa e2e es N/A (`CAPA E2E: N/A`, ningún servicio la declara).

## Verificación que he hecho yo

- `ARNES_SIN_CACHE=1 bash harness/init.sh` sobre `9942db7`: **exit 0, «ENTORNO LISTO»**. Pasaron todas las suites: raíz 3741 (46 skipped), sv1 423, sv2 586, sv3 1608, sv4 2562, sv5 149, sv6 706, sv9 1187 y comun 1489 (5 skipped), con **0 fallos**. El resto de puertas:
  - `PUERTA COBERTURA`: 99,6 % de 491 líneas (489/491, umbral 90 %).
  - Rutas sensibles, carril y capa e2e: N/A.
  - Tamaño: OK.
  - Los servicios importan la `ruesma_comun` del árbol principal, pero la rama no toca comun (`git diff dev...HEAD -- services/albaranes-comun` vacío), así que no cambia nada.
- **Recálculo puro** con `harness.alcance` + `generar_mutantes` + `seleccionar`. Da 10 ficheros y **1039 líneas**, **248 mutantes**, **138 candidatos** (uno por línea), y la muestra sale en **100** con la semilla 20261030. Por fichero, todo coincide con el informe. Los 4 supervivientes están en la muestra, con el mismo operador y el mismo texto. La prueba de control sobre los 2 ficheros sin mutantes, sin la exclusión de alcance, también da 0: son un ABC con un `@abstractmethod` y un docstring de paquete, nada que mutar. El generador no está roto, porque saca 82 mutantes de `segmentacion.py`.
- **La campaña no la he reejecutado.** El informe declara 1851,0 s, más del umbral de 60 s, así que me quedo en el recálculo puro, RM1–RM7 y RM5.
- **RM5, el equivalente elegido por mí: `segmentacion.py:163`.** Hice un diferencial entre el original y el mutado sobre 20.000 entradas generadas. Entre ellas van números que se normalizan a vacío (`""`, `" "`, `"--"`, `".-/"`, `"ñ"`). Resultado: **0 diferencias** en rangos, cortes y copias, y `normalizar` nunca devuelve `""`. Con el mutante aplicado en una copia del scratchpad, `test_f074_agrupar/servicio/pipeline` dan `85 passed`, así que sobrevive y es equivalente.
- **RM7, el orden de la guarda de R26** (está «antes de construir nada»), probado en copias desechables del scratchpad:
  - Bajé la guarda por debajo de `construir_intake`: `test_f074_script.py` da **7 failed**. La suite ve ese colaborador.
  - La bajé solo por debajo de la construcción de `_segmentador_real`: **28 passed**. No es un hueco de R26: construir el cliente de Gemini no envía nada, y la primera llamada a la IA está en el bucle, ya por debajo del intake. Lo único que cambia es el código de salida sin clave y fuera de local (2 en vez de 3), y los dos son ≠ 0, como pide R26. Lo dejo como observación O-4.
- **Log.** Ejecuté un ciclo de pipeline con un handler en la raíz, de DEBUG para arriba. El correo adjunto se llamaba `RV: CENTINELA`, el PDF interior también llevaba el centinela, el `indicio` era `CENTINELA` y probé el camino ia, el de error_ia con el mensaje centinela y el de respuesta inválida.
  - Ni el nombre del correo adjunto ni el `indicio` aparecen en ningún registro.
  - Sí sale el nombre del *documento* en tres líneas que ya existían en `dev` (`name=%r` en `polling_pipeline.py:320/451`). Son de antes de F-074 y quedan fuera de esta feature.
  - sv1 no pasa `call_logger` al cliente de Gemini, así que nada de la respuesta va a disco.
- **T8 y el secreto.** `create_sv1.ps1:27` y `set_segmentacion_sv1.ps1:35-37` usan `gemini-key=$(KvRef 'GEMINI-API-KEY')`. Es el mismo par que tiene sv2 en `create_capps.ps1:137/148`.
  - No se crea ningún secreto en Key Vault.
  - El script relee `secretRef` y nunca el valor. Las salidas de `az` van a `Out-Null`.
  - Pasé el parser de PowerShell a los dos scripts: 0 errores. `set_segmentacion_sv1.ps1` está en UTF-8 con BOM y CRLF.
- **PyYAML (D-1).** Está en `services/albaranes-email/requirements.txt` y en `infra/manifests/sv1/requirements.txt`, y lo comprueba `test_f074_r23_…`. La imagen lleva `config/` (`build_images.ps1:187` no lo excluye) y `google-genai`, que es lo que necesitan los `import` de `main.py` aunque la segmentación vaya apagada.
- **C3 quater.** `azure-apps` `fa0792b` solo toca `albaranes.md` (+37 −1, §16 y la fila de §14). Es un commit aparte y está sin push (`main` va 8 por delante de `origin`). Coincide con la «Frontera» de design §15.
- Mis experimentos fueron solo en el scratchpad. `git status` del worktree: limpio, salvo el `progress/mutacion_F-074.json` que ya estaba (O-5).

## Lectura contra la spec (los puntos que pidió el líder)

- **R1, solo separa.** `agrupar_paginas` (`segmentacion.py:188-231`) solo une una página con `inicia_albaran=false` que pasa todas las reglas. Cada regla devuelve un motivo de corte, nunca uno de unión. La propiedad `test_f074_r1_propiedad_…` lo comprueba sobre 600 entradas.
- **R6 estricta y el orden de las reglas.** `_motivo_de_corte` (`:153-179`) sigue el orden `ia` → `confianza` → `sin_numero` (página o grupo sin número) → `numero_distinto` → `copia` → `proveedor` → `obra`. El número que compara es el de la página que abrió el grupo (`_abrir`, `:183`). Lo cubre `test_f074_r4_orden_de_las_reglas_da_el_primer_motivo`.
- **R27, la copia.**
  - El resumen se calcula sobre las 8 primeras líneas con algún valor, redondeadas a 3 y 2 decimales, y un 0,0 cuenta.
  - Se compara solo con el grupo en curso.
  - Una página copia se anota aunque la corte un motivo anterior, y lleva `copia_de_pagina` = la primera igual (`polling_pipeline.py:579/679`).
- **R28, proveedor y obra.** Para cada uno vale el primer valor legible. Compara CIF con CIF si los dos lo traen y, si no, nombre con nombre, y que falte uno no separa (`_difieren`, `:143-150`).
- **R13, ninguna página se pierde ni se repite.**
  - Los rangos salen de `agrupar_paginas`, que pasa la propiedad de cubrir 1..N, o de `por_paginas`.
  - `split_por_rangos` rechaza los rangos que se salen de 1..N y construye todos los documentos antes de enviar ninguno. Si falla, el adjunto entero va a Errores (`test_f074_r13_fallo_…`).
  - En el pipeline, `test_f074_r13_los_documentos_cubren_…` lo prueba por los anchos de página.
- **R8–R10, el respaldo.** `decidir` nunca lanza (`segmentacion_service.py:75-105`). Las salidas de respaldo son N > 30 sin llamar a la IA, una excepción (solo se registra el tipo, probado con un centinela en el mensaje) y una respuesta que no cubre 1..N. En el pipeline, los bytes y los nombres salen iguales a los de `split` (`test_f074_r9_…`).
- **R11 y R12, apagada.** Con `segmentacion=None`, o con menos de 2 páginas, o si no es PDF, se sigue el camino de hoy y el `meta` no lleva claves nuevas (`:676`). Las suites de F-048, F-054 y F-113 no se tocan. El único test previo que cambia es `test_f054_cableado.py:49`, y solo añade un campo a su doble de `Settings`.
- **R15.** `test_f074_r15_k_k_da_exactamente_lo_mismo_que_split` y `…_bytes_deterministas_por_rango`.
- **R21 y R22.** El diff contra `dev` solo toca `services/albaranes-email`, `infra`, `docs`, `specs` y `progress`, más `BACKLOG.md` y `features.json` (commits del líder). No hay borrados, renombrados ni migraciones.
- **Datos reales.** El código, los tests y el prompt solo llevan datos sintéticos (`B0000000x`, `CENTINELA-F074`). En `progress/spec_F-074.md:34-36` (spec-author, 2026-10-15) aparecen un proveedor y dos CIF reales, pero sin precios ni importes. Ese dato ya está en `dev` (`features.json`, `ARCHITECTURE.md:905`). Lo dejo como observación O-3.

## Checkpoints

**C1** [x] `init.sh` exit 0 (arriba). [x] Ficheros base del arnés presentes.
**C2**
- [x] Una sola feature activa (F-074, `in_review` en `dev`, `5aca0aa`).
- [x] El orden de prioridad se respeta (P1).
- [x] La rama es `feature/F-074-…`.
- [x] `current.md` lleva la sesión de F-074. Su frase «falta el verde final» se ha quedado vieja: ver O-2.
- N/A: «toda `done` en `history.md`». No se cierra nada aquí.

**C3**
- [x] Hexagonal: el dominio es puro (pydantic, como el de sv5) y el puerto vive en `domain/ports`. El SDK solo entra en `infrastructure/ia` y en `main.py` (lo comprueba `test_f074_r20_domain_y_application_…`). Nada copiado entre servicios y `ruesma_comun` sin tocar.
- [x] La primera línea de cada fichero nuevo lleva su ruta.
- [x] Sin prints de debug: los del script son su salida de consola. Sin secretos.
- [x] Las reglas de ARCHITECTURE se respetan. La regla 29 nueva y la 9 remiten la una a la otra, y «APIs LLM» incluye sv1. El texto coincide con design §11, sin la frase del bloque B.

**C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** N/A: no registra conversaciones; la decisión D-1 lleva fecha y origen.
**C3 quater** [x] Solo `albaranes.md`. [x] Commit aparte `fa0792b`, con el SHA en el informe. [x] Sin push. [x] Coincide con la Frontera.
**C4**
- [x] Cada requisito tiene su test (tabla de abajo). R21, R22 y R24 se verifican por lectura y diff, que es lo que fija la spec aprobada (T9–T11), como en F-108, F-112 y F-115.
- [x] Sin red ni BBDD: la IA, el buzón y el intake son dobles.
- [x] Las verificaciones MANUAL T12 y T13 están en `current.md`. Su comando exacto vive en `tasks.md` T12/T13.
- [x] Dobles comparados con el original, cruzando a mano los ficheros, porque `init.sh` no trae la comprobación automática:
  - Los `Segmentador*` heredan del ABC `SegmentadorPaginas` con su misma firma.
  - `ClienteDoble` hereda de `LlmVisionClient`.
  - Los espías de Gemini copian `(api_key, *, retry_policy, call_logger)`.
  - Lo que llama producción existe en el original: `model`, `instructions`, `user_text`, `attachment` y `response_model`.

**C4 bis**
- [x] `rigor` declarado.
- [x] Fase RED con la salida real de T1–T7 (`impl_F-074.md` §«Fase RED»). T8–T10 no son código.
- [x] Cobertura `[OK]` 99,6 % (umbral 90 %).
- [x] Mutación: totales verificados (arriba). Sin «⚠ CAMPAÑA NO VÁLIDA» y con «Sin veredicto (base rota)» = 0. La línea base corrió en los 4 workers (54–57 s).
- [x] Muertos comprobados: la campaña tardó más de 60 s, así que hice recálculo puro y RM1–RM7.
- [x] RM1: el SHA medido es `73a627c`. Desde entonces solo cambian `progress/` y `tasks.md`: el alcance es el de HEAD.
- [x] RM2: media 18,5 s de pared (1851/100). Por mutante con la suite entera, 59,6 s con 4 workers. Línea base, ~55 s. Que no baje con `-x` se explica porque los tests que matan, los `test_f074_*`, corren al final por orden alfabético. No hay salto de orden de magnitud.
- [x] RM3: repasé los 96 muertos y ninguno es equivalente. Ejemplos: `future=False` en SQLAlchemy 2 lanza excepción; el `and` de `segmentador_llm.py:44` lanza `AttributeError`.
- [x] RM5: hecho en `segmentacion.py:163`, arriba.
- [x] RM6: N/A justificado. `acb4254..73a627c` no quita ninguna guarda: solo sube imports, quita `pragma` y deriva `_MAX_ADJUNTO` de Settings.
- [x] RM7: hecho, arriba.
- [x] Los análisis de los supervivientes están completos, ninguno en `PENDIENTE`. La aceptación escrita del humano queda pendiente: O-1.
- N/A: campaña manual y podados (no hay ninguno).
- [x] «Evidencias» con los cuatro números y los 4 workers.
- [x] Capa e2e: N/A por `CAPA E2E: N/A`.

**C4 ter** N/A: `harness/rutas_sensibles.json` no declara rutas de sv1 (ver Automejora).
**C5**
- [x] T1–T11 marcadas `[x]`, con un commit `F-074 Tn:` por tarea.
- [x] Sin temporales sospechosos, salvo O-5.
- [x] `features.json`: en `dev`, `in_review`, como lleva el líder en sus ramas `chore/`.

## Cobertura: requisito → test (todos en `services/albaranes-email/tests/`)

| R | Test |
|---|---|
| R1 | `test_f074_agrupar::test_f074_r1_propiedad_nunca_une_lo_que_debe_separarse` |
| R2 | `test_f074_servicio::test_f074_r2_una_llamada_con_el_pdf_entero_y_n` (+5) |
| R3 | `test_f074_pipeline::test_f074_r3_*` (directo, interior de un correo adjunto, octet-stream) |
| R4 | `test_f074_agrupar::test_f074_r4_*` (4) |
| R5, R6 | `test_f074_agrupar::test_f074_r5_*`, `test_f074_r6_*` |
| R7, R8 | `test_f074_agrupar::test_f074_r7_*`, `test_f074_r8_*`; `test_f074_pipeline::test_f074_r8_*` |
| R9, R10 | `test_f074_servicio::test_f074_r9_*`, `test_f074_r10_*`; `test_f074_pipeline::test_f074_r9_*`; `test_f074_segmentador_llm::test_f074_r9_*` |
| R11, R12 | `test_f074_pipeline::test_f074_r11_*`, `test_f074_r12_*`; `test_f074_cableado::test_f074_r11_*` |
| R13 | `test_f074_agrupar::test_f074_r13_propiedad_…`; `test_f074_pipeline::test_f074_r13_*`; `test_f074_troceo::test_f074_r13_*` |
| R14, R15 | `test_f074_troceo::test_f074_r14_*`, `test_f074_r15_*` |
| R16, R17 | `test_f074_pipeline::test_f074_r16_*`, `test_f074_r17_*` (3) |
| R18–R20 | `test_f074_segmentador_llm::test_f074_r18_*`, `r19_*`, `r20_*`; `test_f074_agrupar::test_f074_r19_*`; `test_f074_cableado::test_f074_r20_*` |
| R21, R22 | revisión del diff (arriba) |
| R23 | `test_f074_cableado::test_f074_r23_*`; lectura de los scripts y parser de PowerShell = 0 |
| R24 | lectura: ARCHITECTURE reglas 9 y 29 y «APIs LLM»; `azure-apps` `fa0792b` |
| R25, R26 | `test_f074_script::test_f074_r25_*` (10), `test_f074_r26_*` (8) |
| R27, R28 | `test_f074_agrupar::test_f074_r27_*` (8), `test_f074_r28_*` (6); `test_f074_pipeline::test_f074_r27_*` |

## Cambios requeridos

Ninguno.

## Observaciones (no bloquean el bloque A)

1. **O-1 · Aceptación del humano (critico).** Los 4 equivalentes de `progress/mutacion_F-074.md` (`polling_pipeline.py:541` y `:676`, `segmentacion.py:163`, `probar_segmentacion.py:329`) los he leído contra el código y son equivalentes de verdad. El de `:163` lo he demostrado con el diferencial. Aun así, en `critico` los tiene que aceptar el humano por escrito: el líder se lo pide y lo anota antes de `done`.
2. **O-2 · `progress/current.md:4`.** Dice «Falta el verde final de `init.sh`», pero ya está, tanto en la pasada del líder como en la mía. Conviene actualizarlo y copiar ahí los comandos de T12 y T13.
3. **O-3 · Datos de proveedor reales** en `progress/spec_F-074.md:34-36`: el nombre y los CIF `B85441798` y `B04685541`. No hay precios ni importes. El dato ya estaba en `dev`. Si el humano quiere el papeleo de la rama sin ellos, se redacta antes de fusionar.
4. **O-4 · RM7, matiz de R26.** Sin clave y fuera de local, el script sale con 3 porque la guarda va primero. Ningún test fija ese orden frente a `_segmentador_real`. Si se quiere fijar, basta un test de `--encolar` con entorno remoto, sin `segmentador` inyectado y sin `GEMINI_API_KEY`, que espere el código 3.
5. **O-5 · `progress/mutacion_F-074.json`** está sin trackear. Es el estado de la campaña incremental del arnés: o se versiona o se ignora, pero que lo decida el líder para todas las features.
6. **O-6 · Defensa en profundidad de R13 (opcional).** `split_por_rangos` (`pdf_page_splitter.py:69`) comprueba los límites pero no que los rangos sean contiguos y cubran 1..N. Hoy lo garantiza el dominio, con su propiedad. Comprobarlo también ahí costaría una línea.

## Automejora (propuesta para el humano, no aplicada)

- Añadir a `harness/rutas_sensibles.json` `services/albaranes-email/config/prompt_segmentacion.yaml` y `services/albaranes-email/domain/models/segmentacion.py`. Son un prompt YAML y un schema que rellena la IA, la misma clase de ruta que ya protege el fichero, y hoy C4 ter no los ve. Su verificación natural es T12 (`probar_segmentacion` con PDF reales), no `evals.runner`.
