<!-- progress/mutacion_F-074.md -->
# F-074 · Campañas de mutación

Dos campañas con alcance distinto: la del **bloque B** (T22, lo cambiado desde `e3f7284`) y, debajo y sin
cambios, la del **bloque A** (T11), con sus 4 equivalentes aceptados por el humano el 2026-11-27.

## Bloque B (T22)


Generado por `python -m harness.mutacion --feature F-074 --base e3f7284 --workers 4` el 2026-11-28 17:48.

### Alcance

Origen del diff: **rama** (`e3f7284cf2180c7d00d69074c11eecd4b1d73013` .. `feature/F-074-albaran-varias-paginas`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaranes-email/application/pipelines/polling_pipeline.py` | 488 | 63 |
| `services/albaranes-email/application/services/segmentacion_service.py` | 19 | 2 |
| `services/albaranes-email/config/settings.py` | 3 | 1 |
| `services/albaranes-email/domain/models/unidad_correo.py` | 100 | 42 |
| `services/albaranes-email/infrastructure/document/union_documentos.py` | 91 | 19 |
| `services/albaranes-email/infrastructure/ia/segmentador_llm.py` | 30 | 5 |
| `services/albaranes-email/main.py` | 23 | 5 |
| `services/albaranes-email/scripts/probar_segmentacion.py` | 175 | 69 |
| **Total** | **929** | **206** |

### Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 206 |
| Mutantes evaluados | 100 |
| Muertos | 91 |
| Supervivientes | 9 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 994.1 s |
| SHA de HEAD medido | `5df8f1fc9816f15c08cf5eb58ab2585f7c4bcebf` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_25pa3qs2/wk_0/services/albaranes-email` | 39.0 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_25pa3qs2/wk_1/services/albaranes-email` | 38.5 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_25pa3qs2/wk_2/services/albaranes-email` | 39.2 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-074_25pa3qs2/wk_3/services/albaranes-email` | 38.7 |
| Media por mutante evaluado (s) | 9.9 |
| Timeout efectivo por mutante (s) | 120 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 206 generados → 117 candidatos, uno por línea |
| Muestreo | sí — 100 de 117 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 117 candidatos, acotado a [100, 300] |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 35.6 (100 mutantes) |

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

#### 2. `services/albaranes-email/application/pipelines/polling_pipeline.py:896` [veracidad]

- Original: `if motivo is not None:`
- Mutado:   `if motivo:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. Los seis llamadores de `_por_bloque_a` pasan `None` o un texto no vacío
> (`candidato_fallido`, `union:<Tipo>`, `demasiadas_paginas` o `decision.origen`, que nunca es `""`).
> Decisión: **mutante equivalente**, sin test.

#### 3. `services/albaranes-email/domain/models/unidad_correo.py:94` [booleano]

- Original: `for indice, (inicio, n) in enumerate(zip(inicios, paginas, strict=True)):`
- Mutado:   `for indice, (inicio, n) in enumerate(zip(inicios, paginas, strict=False)):`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. `inicios` se construye en el bucle de justo encima con un elemento por cada uno de
> `paginas`: las dos listas miden siempre lo mismo y `strict` no salta nunca.
> Decisión: **mutante equivalente**, sin test.

#### 4. `services/albaranes-email/infrastructure/document/union_documentos.py:30` [entero]

- Original: `CALIDAD_JPEG = 90`
- Mutado:   `CALIDAD_JPEG = 91`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: **no es un hueco de la spec**: es un parámetro de ajuste. 91 cambia los bytes del JPEG recodificado,
> pero ningún requisito fija la calidad (D12 solo pide Pillow) y R33 (conversión determinista) se cumple con
> 90 y con 91: el test del sha256 repetido pasa con los dos. Un test `== 90` solo repetiría la constante.
> Decisión: **sin test, justificado** (no es equivalente en bytes; sí respecto a la spec). Lo acepta o no el humano.

#### 5. `services/albaranes-email/infrastructure/document/union_documentos.py:37` [entero]

- Original: `_BLANCO = (255, 255, 255)`
- Mutado:   `_BLANCO = (256, 255, 255)`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. Pillow satura el canal a 255: `Image.new('RGB',(2,2),(256,255,255)).tobytes() ==
> Image.new('RGB',(2,2),(255,255,255)).tobytes()` da `True` (comprobado a mano, 2026-11-28).
> Decisión: **mutante equivalente**, sin test.

#### 6. `services/albaranes-email/scripts/probar_segmentacion.py:313` [entero]

- Original: `for numero, ruta in enumerate(rutas, start=1):`
- Mutado:   `for numero, ruta in enumerate(rutas, start=2):`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. En `_probar_correo` sin `--encolar`, el `att_id` del `Candidato` no se escribe en la
> salida ni lo lee `UnionDocumentos` (usa bytes, MIME y nombre); con `--encolar` los ids los pone
> `BuzonDeFicheros`, que sí tiene test.
> Decisión: **mutante equivalente**, sin test.

#### 7. `services/albaranes-email/scripts/probar_segmentacion.py:323` [veracidad]

- Original: `if intake is not None:`
- Mutado:   `if intake:`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. `intake` es `None` o un `_IntakeQueCuenta`, que no define `__bool__` ni `__len__`
> (ni su puerto `OrchestratorClient`): siempre es verdadero.
> Decisión: **mutante equivalente**, sin test.

#### 8. `services/albaranes-email/scripts/probar_segmentacion.py:351` [booleano]

- Original: `for (nombre, _), c in zip(candidatos, unidad, strict=True):`
- Mutado:   `for (nombre, _), c in zip(candidatos, unidad, strict=False):`
- Juicio: MEDIDO

##### Análisis (implementer, 2026-11-28)

> Por qué ningún test lo caza: es **equivalente**. `unidad` es `tuple(replace(c, ...) for _, c in candidatos)`: un elemento por
> candidato, misma longitud siempre.
> Decisión: **mutante equivalente**, sin test.

#### 9. `services/albaranes-email/scripts/probar_segmentacion.py:361` [veracidad]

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
| `services/albaranes-email/application/pipelines/polling_pipeline.py:896` | veracidad | superviviente | 0 |
| `services/albaranes-email/domain/models/unidad_correo.py:94` | booleano | superviviente | 0 |
| `services/albaranes-email/infrastructure/document/union_documentos.py:30` | entero | superviviente | 0 |
| `services/albaranes-email/infrastructure/document/union_documentos.py:37` | entero | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:313` | entero | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:323` | veracidad | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:351` | booleano | superviviente | 0 |
| `services/albaranes-email/scripts/probar_segmentacion.py:361` | veracidad | superviviente | 0 |

### Historial de la campaña (implementer)

Alcance: lo cambiado desde `e3f7284` (fin del bloque A): `--base e3f7284`. El informe y su JSON se escribieron en el
scratchpad (`--salida`) para no tocar el `progress/mutacion_F-074.json` sin seguimiento, y se fusionan aquí. Las dos
pasadas, con `GIT_CONFIG_*` en el entorno del proceso (`status.showUntrackedFiles=no`) para que ese mismo fichero
sin seguimiento no bloquease la campaña paralela; ni se toca ni se commitea.

- **Primera pasada** (HEAD `17298c8`, 1094,9 s): 206 generados, 100 evaluados, 88 muertos, **12 supervivientes**.
  Tres eran huecos reales, reproducidos a mano (C4 bis) con el mutante aplicado en el árbol y revertido:
  - `polling_pipeline.py:678` `if file_bytes is None` → `if not file_bytes`: con un PDF de 0 bytes y dos fotos,
    los mismos envíos y `errores`, pero el WARNING pasaba de `motivo=union:EmptyFileError candidatos=3` a
    `motivo=candidato_fallido candidatos=2`. Test nuevo: un adjunto vacío sí se descargó (R34, no D15).
  - `polling_pipeline.py:811` `paginas_aceptadas=0` → `1` en un documento que no se puede preparar: el correo va a
    `errores` igual, pero el INFO «movido a Errores» contaba una página de más. Se fija la cuenta en el test de R34.
  - `probar_segmentacion.py:127` `[:16]` → `[:17]` en el id del mensaje de `--correo`: se fija su forma.
  Los tres tests nuevos (commit `5df8f1f`) fallan con su mutante aplicado a mano (`1 failed, 41 passed` cada uno)
  y pasan sin él. Los otros 9 son los de esta pasada.
- **Segunda pasada** (este informe, HEAD `5df8f1f`, campaña completa: con `--incremental` la herramienta midió entera, «el delta desde 17298c8… toca producción, borra líneas de tests o no parte de HEAD»):
  206 generados, 100 evaluados, 91 muertos, 9 supervivientes: 8 equivalentes y `CALIDAD_JPEG`, sin test justificado.

### Aceptación del humano

Pendiente del humano: los 8 equivalentes y el de `CALIDAD_JPEG` (sección «Supervivientes» de este bloque).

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
