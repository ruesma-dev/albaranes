<!-- progress/mutacion_F-074.md -->
# F-074 · Campañas de mutación

Dos campañas con alcance distinto: la del **bloque B** (T22, lo cambiado desde `e3f7284`) y, debajo y sin
cambios, la del **bloque A** (T11), con sus 4 equivalentes aceptados por el humano el 2026-11-27.

## Bloque B (T22)


Generado por `python -m harness.mutacion --feature F-074 --base e3f7284 --workers 4` el 2026-11-28 20:15.

### Alcance

Origen del diff: **rama** (`e3f7284cf2180c7d00d69074c11eecd4b1d73013` .. `feature/F-074-albaran-varias-paginas`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaranes-email/application/pipelines/polling_pipeline.py` | 492 | 66 |
| `services/albaranes-email/application/services/segmentacion_service.py` | 19 | 2 |
| `services/albaranes-email/config/settings.py` | 3 | 1 |
| `services/albaranes-email/domain/models/unidad_correo.py` | 100 | 42 |
| `services/albaranes-email/infrastructure/document/union_documentos.py` | 91 | 19 |
| `services/albaranes-email/infrastructure/ia/segmentador_llm.py` | 30 | 5 |
| `services/albaranes-email/main.py` | 23 | 5 |
| `services/albaranes-email/scripts/probar_segmentacion.py` | 175 | 69 |
| **Total** | **933** | **209** |

### Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 209 |
| Mutantes evaluados | 18 (+ 82 veredictos reutilizados) |
| Muertos | 93 |
| Supervivientes | 7 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 249.4 s |
| SHA de HEAD medido | `40e7981746643cd567865eb0dd89b0c9e8216370` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_tn87j0t1/wk_0/services/albaranes-email` | 37.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_tn87j0t1/wk_1/services/albaranes-email` | 37.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_tn87j0t1/wk_2/services/albaranes-email` | 37.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_tn87j0t1/wk_3/services/albaranes-email` | 37.5 |
| Media por mutante evaluado (s) | 13.9 |
| Timeout efectivo por mutante (s) | 120 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 209 generados → 118 candidatos, uno por línea |
| Muestreo | sí — 100 de 118 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 118 candidatos, acotado a [100, 300] |
| Modo | incremental desde `b6d590fd648dd0e72139309c1b5895e28d60ba05` — 82 reutilizados, 8 reevaluados, 10 de control |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 31.7 (18 mutantes) |

### Cómo se juzgó

- Cada mutante con la **suite entera**, como en la 1.9.0: la selección de tests está apagada por defecto (en la suite del propio arnés costó más de lo que ahorró). Se enciende con `--con-seleccion` en la orden o con `mutacion.seleccion_de_tests: true` en `harness/rigor.local.json`; la orden manda sobre la clave.


### Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

#### 1. `services/albaranes-email/application/pipelines/polling_pipeline.py:174` [entero]

- Original: `paginas=1,`
- Mutado:   `paginas=2,`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. Es el valor provisional del `Candidato` en `_a_candidato`: la línea siguiente lo pisa
> con `replace(base, paginas=union.paginas(base))`, y `UnionDocumentos.paginas` no lo lee (cuenta las
> páginas del PDF o da 1 si es imagen).
> Decisión: **mutante equivalente**, sin test.

#### 2. `services/albaranes-email/domain/models/unidad_correo.py:94` [booleano]

- Original: `for indice, (inicio, n) in enumerate(zip(inicios, paginas, strict=True)):`
- Mutado:   `for indice, (inicio, n) in enumerate(zip(inicios, paginas, strict=False)):`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. `inicios` se construye en el bucle de justo encima con un elemento por cada uno de
> `paginas`: las dos listas miden siempre lo mismo y `strict` no salta nunca.
> Decisión: **mutante equivalente**, sin test.

#### 3. `services/albaranes-email/infrastructure/ia/segmentador_llm.py:88` [veracidad]

- Original: `if ficheros is None:`
- Mutado:   `if not ficheros:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente** para todos sus llamadores. Solo cambia con `ficheros=()`, y nadie lo pasa: el bloque A
> pasa `None`; el pipeline y el script, la tupla de una unidad, que tiene 2 o más ficheros (con menos no hay
> unidad: `_entregar_unidad` y `_probar_correo` lo cortan antes).
> Decisión: **mutante equivalente**, sin test.

#### 4. `services/albaranes-email/scripts/probar_segmentacion.py:321` [entero]

- Original: `sha256=hashlib.sha256(datos).hexdigest(), paginas=1,`
- Mutado:   `sha256=hashlib.sha256(datos).hexdigest(), paginas=2,`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. Es el valor provisional del `Candidato` en `_probar_correo`: más abajo,
> `unidad = tuple(replace(c, paginas=union.paginas(c)) …)` lo sustituye, y `UnionDocumentos.paginas` no lo lee.
> Decisión: **mutante equivalente**, sin test.

#### 5. `services/albaranes-email/scripts/probar_segmentacion.py:323` [veracidad]

- Original: `if intake is not None:`
- Mutado:   `if intake:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. `intake` es `None` o un `_IntakeQueCuenta`, que no define `__bool__` ni `__len__`
> (ni su puerto `OrchestratorClient`): siempre es verdadero.
> Decisión: **mutante equivalente**, sin test.

#### 6. `services/albaranes-email/scripts/probar_segmentacion.py:334` [entero]

- Original: `errors_folder_id="probar-errores", top=1, max_attachment_bytes=_MAX_ADJUNTO,`
- Mutado:   `errors_folder_id="probar-errores", top=2, max_attachment_bytes=_MAX_ADJUNTO,`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. `BuzonDeFicheros.list_unread_with_attachments` no lee `top`: devuelve sus mensajes, y con
> `--correo` hay uno solo. `top=1` o `top=2` da lo mismo.
> Decisión: **mutante equivalente**, sin test.

#### 7. `services/albaranes-email/scripts/probar_segmentacion.py:361` [veracidad]

- Original: `if decision is None:`
- Mutado:   `if not decision:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. `decision` es `None` o un `DecisionSegmentacion` (dataclass sin `__bool__` ni
> `__len__`), que siempre es verdadero.
> Decisión: **mutante equivalente**, sin test.

### No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaranes-email/application/pipelines/polling_pipeline.py:174` | entero | superviviente | 0 |
| `services/albaranes-email/domain/models/unidad_correo.py:94` | booleano | superviviente | 0 |
| `services/albaranes-email/infrastructure/ia/segmentador_llm.py:88` | veracidad | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:321` | entero | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:323` | veracidad | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:334` | entero | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:361` | veracidad | superviviente | 0 |

### Historial de la campaña (implementer)

Alcance: lo cambiado desde `e3f7284` (fin del bloque A), `--base e3f7284 --workers 4`. Informe y JSON a `--salida` en
el scratchpad para no tocar `progress/mutacion_F-074.json` (sin seguimiento), y fusionados aquí. Para que ese mismo
fichero no bloquease la campaña paralela, `GIT_CONFIG_*` en el entorno del proceso (`status.showUntrackedFiles=no`).

- **1.ª pasada** (HEAD `17298c8`, 1094,9 s): 206 generados, 100 evaluados, 88 muertos, **12 supervivientes**. Tres
  huecos reales, reproducidos a mano (C4 bis) con el mutante aplicado y revertido, y cerrados en `5df8f1f`:
  `polling_pipeline.py:678` (un adjunto de 0 bytes es un PDF ilegible, `union:EmptyFileError`, no una descarga
  fallida), `:811` (`paginas_aceptadas` del documento que no se prepara) y `probar_segmentacion.py:127` (forma del id
  de `--correo`). Cada test nuevo da `1 failed, 41 passed` con su mutante y pasa sin él.
- **2.ª pasada** (HEAD `5df8f1f`, 994,1 s, completa): 91 muertos, 9 supervivientes (8 equivalentes y `CALIDAD_JPEG`).
- **Review del B, cambio 1** (`b6d590f`): un PDF de 0 páginas lleva la unidad al bloque A con `union:sin_paginas`.
- **3.ª pasada** (HEAD `b6d590f`, 874,3 s, completa porque cambió producción): 209 generados, 118 candidatos (la
  muestra cambia con el alcance), 100 evaluados, 92 muertos, 8 supervivientes. Uno era hueco real:
  `polling_pipeline.py:726` `total > max_paginas` → `>=`. Test del tope exacto en `40e7981`, que falla con el
  mutante aplicado a mano (`assert 0 == 1`, sin llamada de la unidad) y pasa sin él. La línea nueva de 0 páginas
  (`:721`, `< 1` → `< 2`) salió muerta.
- **4.ª pasada** (este informe, HEAD `40e7981`, incremental, 249,4 s): reevalúa los 8 y 10 muertos de control;
  93 muertos y **7 supervivientes, todos equivalentes**. Ninguno de los muertos de control resucitó.
- En la muestra de la 3.ª y la 4.ª ya no salen cinco equivalentes de la 2.ª (`polling_pipeline.py:896`,
  `union_documentos.py:30` y `:37`, `probar_segmentacion.py:313` y `:351`); su análisis está en el commit `8fe8c48`.

### Aceptación del humano

El humano aceptó por escrito el 2026-11-28 («acepto mutantes») los supervivientes de la 2.ª pasada. De los 7 de esta pasada, cuatro son esos mismos (1, 2, 5 y 7): **aceptados**. Los nuevos 3 (`segmentador_llm.py:88`), 4 (`probar_segmentacion.py:321`, distinto del `:313` de la 2.ª: el script no cambió entre `5df8f1f` y `40e7981`; corrección de la review, pasada 2) y 6 (`probar_segmentacion.py:334`): **aceptados** por el humano el 2026-11-28 («ok» a la petición de aceptar los tres).

## Bloque A (T11)


Generado por `python -m harness.mutacion --feature F-074 --workers 4` el 2026-11-27 11:58.

### Alcance

Origen del diff: **rama** (`c4c9f313a19f74eaa19809798505f5113b235fd6` .. `feature/F-074-albaran-varias-paginas`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaranes-email/application/pipelines/polling_pipeline.py` | 127 | 15 |
| `services/albaranes-email/application/services/segmentacion_service.py` | 105 | 10 |
| `services/albaranes-email/config/settings.py` | 15 | 9 |
| `services/albaranes-email/domain/models/segmentacion.py` | 231 | 82 |
| `services/albaranes-email/domain/ports/segmentador_paginas.py` | 24 | 0 — sin mutantes |
| `services/albaranes-email/infrastructure/document/pdf_page_splitter.py` | 75 | 25 |
| `services/albaranes-email/infrastructure/ia/__init__.py` | 2 | 0 — sin mutantes |
| `services/albaranes-email/infrastructure/ia/segmentador_llm.py` | 82 | 10 |
| `services/albaranes-email/main.py` | 43 | 3 |
| `services/albaranes-email/scripts/probar_segmentacion.py` | 335 | 94 |
| **Total** | **1039** | **248** |

### Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 248 |
| Mutantes evaluados | 100 |
| Muertos | 96 |
| Supervivientes | 4 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 1 — 1 con veredicto tras el repaso, 0 en timeout todavía |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 1851.0 s |
| SHA de HEAD medido | `73a627cd51fa5d0621f1a209e2d75231883471fc` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_ot8r5nfi/wk_0/services/albaranes-email` | 54.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_ot8r5nfi/wk_1/services/albaranes-email` | 56.6 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_ot8r5nfi/wk_2/services/albaranes-email` | 56.7 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_ot8r5nfi/wk_3/services/albaranes-email` | 57.3 |
| Media por mutante evaluado (s) | 18.5 |
| Timeout efectivo por mutante (s) | 120 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 248 generados → 138 candidatos, uno por línea |
| Muestreo | sí — 100 de 138 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 138 candidatos, acotado a [100, 300] |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 59.6 (101 mutantes) |

### Cómo se juzgó

- Cada mutante con la **suite entera**, como en la 1.9.0: la selección de tests está apagada por defecto (en la suite del propio arnés costó más de lo que ahorró). Se enciende con `--con-seleccion` en la orden o con `mutacion.seleccion_de_tests: true` en `harness/rigor.local.json`; la orden manda sobre la clave.


### Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

#### 1. `services/albaranes-email/application/pipelines/polling_pipeline.py:541` [entero]

- Original: `and prepared_pages[0].was_split`
- Mutado:   `and prepared_pages[1].was_split`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-27)

> Por qué ningún test lo caza: es **equivalente**. Solo se evalúa con `len(prepared_pages) >= 2`, y
> `PdfPageSplitter.split` devuelve más de un documento únicamente por la rama que trocea (línea 157), donde
> todos llevan `was_split=True`; las ramas que no trocean (líneas 118 y 132) devuelven un solo documento con
> `was_split=False`. Mirar el `[0]` o el `[1]` da siempre el mismo valor.
> Decisión: **mutante equivalente**, sin test. Reproducido a mano en la primera pasada (`176 passed`).

#### 2. `services/albaranes-email/application/pipelines/polling_pipeline.py:676` [veracidad]

- Original: `if prepared.segmentacion is not None:`
- Mutado:   `if prepared.segmentacion:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-27)

> Por qué ningún test lo caza: es **equivalente**. `prepared.segmentacion` es `None` (troceo de hoy) o el
> `origen` de la decisión, que es `"ia"` o `"por_paginas:<motivo>"` (`segmentacion_service.py`, líneas 19 y
> 50): nunca una cadena vacía. `is not None` y la veracidad separan los mismos casos.
> Decisión: **mutante equivalente**, sin test. Reproducido a mano en la primera pasada (`176 passed`).

#### 3. `services/albaranes-email/domain/models/segmentacion.py:163` [veracidad]

- Original: `if numero is None or grupo.numero is None:`
- Mutado:   `if numero is None or not grupo.numero:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-27)

> Por qué ningún test lo caza: es **equivalente**. `grupo.numero` solo se asigna en `_abrir`, con `normalizar(...)`
> (línea 183; `absorber` no lo toca), que devuelve `limpio or None` (línea 91): nunca `""`. `is None` y `not` separan
> los mismos casos.
> Decisión: **mutante equivalente**, sin test. Reproducido a mano en la primera pasada (`176 passed`).

#### 4. `services/albaranes-email/scripts/probar_segmentacion.py:329` [veracidad]

- Original: `if intake is not None:`
- Mutado:   `if intake:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-27)

> Por qué ningún test lo caza: es **equivalente**. `intake` es `None` sin `--encolar` o un
> `_IntakeQueCuenta` (línea 275), clase sin `__bool__` ni `__len__`: siempre verdadero. Los tests con y sin
> `--encolar` comprueban que la línea `encolados=` sale solo en el primer caso, y siguen pasando con el mutante.
> Decisión: **mutante equivalente**, sin test. Reproducido a mano en la primera pasada (`176 passed`).

### No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaranes-email/application/pipelines/polling_pipeline.py:541` | entero | superviviente | 0 |
| `services/albaranes-email/application/pipelines/polling_pipeline.py:676` | veracidad | superviviente | 0 |
| `services/albaranes-email/domain/models/segmentacion.py:163` | veracidad | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:329` | veracidad | superviviente | 0 |

### Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

#### `services/albaranes-email/domain/ports/segmentador_paginas.py` — 24 líneas en alcance, 0 mutantes

##### Declaración (implementer, 2026-11-27)

> Por qué no hay nada que mutar: es un puerto abstracto (ABC) con una sola firma `@abstractmethod`, su
> docstring e imports; no hay expresiones, comparaciones ni constantes. Lo ejercitan todos los tests de
> `test_f074_servicio.py` a través de `SegmentadorDoble`, que lo implementa.

#### `services/albaranes-email/infrastructure/ia/__init__.py` — 2 líneas en alcance, 0 mutantes

##### Declaración (implementer, 2026-11-27)

> Por qué no hay nada que mutar: son el comentario con la ruta y el docstring del paquete; ni una expresión.


### Historial de la campaña (implementer)

- **Primera pasada** (HEAD `acb4254`, 1358,6 s): 249 generados, 100 evaluados, 82 muertos, **18 supervivientes**.
  Los 18 se reprodujeron a mano (C4 bis): con cada mutante aplicado en el árbol, `tests/test_f074_*.py` y
  `test_f054_cableado.py` daban `176 passed`. Cuatro eran equivalentes; son los mismos 4 que siguen en esta
  pasada (`polling_pipeline.py:541` y `:676`, `segmentacion.py:163`, `probar_segmentacion.py:330`, ahora `:329`).
  Los otros 14 eran huecos reales. Commit `73a627c` añade los tests que los cierran:
  - `frozen=True` de `DecisionSegmentacion` y de `PromptSegmentacion`: el test espera `FrozenInstanceError`.
  - `ge=0` del umbral de confianza: se admiten los extremos 0 y 100.
  - Un `importe` 0,0 es un valor y entra en el resumen de R27: era el único hueco de dominio.
  - El script (`_RAIZ_SV1`, `_MAX_ADJUNTO` derivado de `Settings`, `CODIGO_NO_LOCAL`, el id `probar-<sha[:16]>`,
    `--help`, la carga del `.env` sin entorno, `_segmentador_real` y `_intake_local` con espías): sus imports
    pasan al módulo para poder sustituirlos y se quitan los tres `pragma: no cover`.
- **Segunda pasada** (este informe, HEAD `73a627c`): 248 generados, 100 evaluados, 96 muertos, 4 supervivientes
  equivalentes. El único timeout (`probar_segmentacion.py:117`, `if not self._entregados`) es un buzón que no se
  vacía nunca: el repaso en serie le dio veredicto y queda contado entre los muertos.

### Aceptación del humano (2026-11-27)

El humano acepta por escrito los 4 mutantes equivalentes de este informe (`polling_pipeline.py:541` y `:676`, `segmentacion.py:163`, `probar_segmentacion.py:329`): «Acepto equivalencias». Cierra la O-1 de `progress/review_F-074.md`.
