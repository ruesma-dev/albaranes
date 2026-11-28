# F-074 · Informe del implementer (bloque A, T1–T11)

Rigor `critico`. Rama `feature/F-074-albaran-varias-paginas` (worktree `../albaranes-F-074`). Solo sv1 e infra.

## Fase RED (trazas reales)

Comando de todas (desde `services/albaranes-email`, con `PYTHONPATH=../albaranes-comun`):
`../../.venv/Scripts/python.exe -m pytest tests/<fichero> -q -p no:cacheprovider`.

### T1 · `tests/test_f074_agrupar.py` (antes de `domain/models/segmentacion.py`)
```
E   ModuleNotFoundError: No module named 'domain.models.segmentacion'
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.95s
```
Tras el código: `51 passed in 2.60s`.

### T2 · `tests/test_f074_servicio.py` (antes del puerto y del servicio)
```
E   ModuleNotFoundError: No module named 'application.services'
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 1.38s
```
Tras el código: `12 passed` (con T1: `63 passed in 3.46s`).

### T3 · `tests/test_f074_troceo.py` (antes de `split_por_rangos`/`contar_paginas`)
```
      6 E       AttributeError: 'PdfPageSplitter' object has no attribute 'split_por_rangos'
      5 E       AttributeError: 'PdfPageSplitter' object has no attribute 'contar_paginas'
      4 E           AttributeError: 'PdfPageSplitter' object has no attribute 'split_por_rangos'
      1 E       AttributeError: 'PreparedDocument' object has no attribute 'page_hasta'
      1 16 failed in 8.44s
```
Tras el código: `16 passed`; suite de sv1 entera `315 passed in 20.44s` (sin tocar ningún test previo).

### T4 · `tests/test_f074_pipeline.py` (antes de tocar `polling_pipeline.py`)
```
     16 E       TypeError: PollingPipeline.__init__() got an unexpected keyword argument 'segmentacion'
      1 E       AttributeError: 'PollingPipeline' object has no attribute '_segmentacion'
      1 E           TypeError: PollingPipeline.__init__() got an unexpected keyword argument 'segmentacion'
      1 18 failed, 2 passed in 7.62s
```
(Los 2 que pasaban en RED: `test_f074_r11_sin_segmentacion_…` y `test_f074_r17_apagada_…`, que describen lo de hoy.)
Tras el código: suite de sv1 `335 passed in 23.62s`; `test_f048_*`, `test_f054_*` y `test_f113_*` sin tocar.

## Desviaciones respecto a la spec

- **D-1 · PyYAML en sv1 (aprobada por el humano el 2026-11-27, opción (a)).** El prompt de R18 es YAML y la
  imagen de sv1 no traía parser: `comun[azure]`, `pypdf`, `psycopg` y `google-genai` no incluyen PyYAML. Se
  añade `PyYAML>=6.0` a `services/albaranes-email/requirements.txt` y a `infra/manifests/sv1/requirements.txt`,
  como en sv2, sv5 y sv6. Va en T5, porque el código que lo usa nace ahí, y T6 comprueba que los dos
  ficheros lo nombran. Corregidos en el mismo commit design §3 y tasks.md (T5 y T6). Me paré en T5 hasta
  tener esta decisión (commit `1756f29`).

## Avisos ya comprobados para tareas siguientes

- **T8, nombre del secreto:** no hay contradicción. `infra/create_capps.ps1:137` (sv2) declara el secreto de
  la Container App `gemini-key=$(KvRef 'GEMINI-API-KEY')` y `GEMINI_API_KEY=secretref:gemini-key`.
  `gemini-key` es el nombre del secreto **en la Container App**, que apunta al secreto existente
  `GEMINI-API-KEY` de Key Vault. T8 usará ese mismo par, sin crear ningún secreto en Key Vault.
- **Entorno:** dos *junctions* al árbol principal en el worktree: `.venv` (raíz) y `services/albaranes-front/.venv`.
  La segunda la creé en T11: sin ella `init.sh` no encontraba el intérprete de sv4 y no corría ninguna suite de
  servicio. **Antes de retirar el worktree, `cmd /c rmdir` de las dos:**
  `C:\Users\pgris\PycharmProjects\albaranes-F-074\.venv` y `...\albaranes-F-074\services\albaranes-front\.venv`.
- **`init.sh`:** lancé la primera pasada (`ARNES_SIN_CACHE=1 bash harness/init.sh`) antes de T1. Llegó con todo
  en `[OK]` hasta compileall y ruff, que solo dio avisos de deuda previa. Paré la suite raíz al 19 %, con 0
  fallos, al pararme en T5: corría sobre un árbol que yo iba cambiando y tardaba más de 20 minutos. Falta el
  verde final: ver «Evidencias». La suite de sv1 pasa entera con T1–T4: `335 passed in 23.62s`.

### T5 · `tests/test_f074_segmentador_llm.py` (antes de `infrastructure/ia/` y del YAML)
```
E   ModuleNotFoundError: No module named 'infrastructure.ia'
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 2.98s
```
Tras el código: `40 passed in 3.04s`. En la primera pasada en verde falló `«Página k de N»`, que estaba partida
en dos líneas del YAML: se juntó en una sola. Desviación D-1 (PyYAML) en este commit.

### T6 · `tests/test_f074_cableado.py` (antes de settings, `construir_segmentacion` y `google-genai`)
```
      6 E       AttributeError: <module 'main' ...> has no attribute 'GeminiGenAiVisionClient'
      4 E       Failed: DID NOT RAISE ValueError
      2 E                   AttributeError: 'Settings' object has no attribute 'segmentacion_enabled'
      1 E       AttributeError: <module 'main' ...> has no attribute 'construir_segmentacion'
      1 E       AssertionError: assert 'google-genai>=1.0' in ['', 'pydantic-settings>=2.2', 'pypdf>=4.2', 'psycopg[binary]>=3.1', 'pyyaml>=6.0']
      1 9 failed, 6 errors in 11.29s
```
Tras el código: suite de sv1 `390 passed in 20.06s`. Un único cambio en un test previo:
`test_f054_cableado.py` añade `segmentacion_enabled=False` a su doble de `Settings`, porque `main()` ahora lee
ese campo. Lo que el test comprueba no cambia.

### T7 · `tests/test_f074_script.py` (antes de `scripts/probar_segmentacion.py`)
```
E   ImportError: cannot import name 'probar_segmentacion' from 'scripts' (...\services\albaranes-email\scripts\__init__.py)
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 3.77s
```
Tras el código: `19 passed`; suite de sv1 `409 passed in 27.28s`. Las funciones `texto_rangos` y `texto_cortes`
pasan del pipeline a `segmentacion_service.py` para que el log de R17 y el script escriban igual. La guarda
de R26 comprueba además `BLOBS_CONNECTION_STRING`, porque `construir_almacen_desde_entorno` la prefiere a la
de colas.

### T8 · infra (sin fase RED: no es código con tests)
- `create_sv1.ps1`: secreto `gemini-key=$(KvRef 'GEMINI-API-KEY')`, el mismo par que sv2 en `create_capps.ps1:137`;
  además `GEMINI_API_KEY=secretref:gemini-key` y `SEGMENTACION_ENABLED=false`.
- `set_segmentacion_sv1.ps1`, nuevo, en UTF-8 con BOM y CRLF. Pone el secreto en la app, `SEGMENTACION_ENABLED=true`
  y `SEGMENTACION_MODELO` (`-Modelo`, defecto `gemini-4-argon`); `-Apagar` la apaga. Relee la app y enseña los
  valores; de la clave solo dice a qué secreto apunta. Un párrafo nuevo en `README_capps.md`.
- Comprobación del parser de PowerShell: `set_segmentacion_sv1.ps1 errores=0` y `create_sv1.ps1 errores=0`.
- En tasks.md, T8 dice ahora que `gemini-key` es el secreto **de la app** y apunta al de Key Vault. Es una
  aclaración, no una desviación.
- No tocado: `-Apagar` solo apaga el bloque A; el apagado del bloque B es de T20.

### T9 · `docs/ARCHITECTURE.md` (sin fase RED: documentación)
- Regla 29, nueva: el texto de design §11 sin la frase del bloque B, más los ficheros, el nombre de los grupos,
  las claves del `meta` y el script.
- La regla 9 remite a la 29.
- En «APIs LLM», sv1 aparece como usuario de Gemini, con la misma clave de Key Vault que sv2 y sv5.

### T10 · `azure-apps/albaranes.md` (documento del ecosistema)
- Antes de editar, `git pull --rebase` en `main`: «Current branch main is up to date». Sin conflicto.
- Cambios: §16 nueva y la fila de sv1 en la tabla de §14, más la línea del pie. Solo se tocó `albaranes.md`.
- Commit aparte en `azure-apps`: **`fa0792b`**. **Sin push**: lo hace el humano, con `pull` primero y después `push`.

### T11 · cobertura y campaña de mutación (`critico`)
- **Primera pasada** (HEAD `acb4254`): 249 generados, 100 evaluados, 82 muertos, **18 supervivientes**. Los 18 se
  reprodujeron a mano (C4 bis): con cada mutante aplicado, `test_f074_*.py` y `test_f054_cableado.py` daban `176 passed`.
- **14 eran huecos reales.** Los cierran los tests de `73a627c` (+14 tests; sv1 `409 → 423`):
  - `frozen` de `DecisionSegmentacion` y de `PromptSegmentacion`.
  - El umbral de confianza admite 0 y 100.
  - **Un `importe` 0,0 cuenta en el resumen de R27.** Es el único hueco de dominio: con el mutante, una página
    con importe 0 dejaba de compararse como copia.
  - El script: código de salida 3, id `probar-<sha[:16]>`, tope por adjunto, `--help` y carga del `.env`.
  - `_segmentador_real` y `_intake_local`, probados con espías. Para poder sustituirlos, sus imports suben al
    módulo, se quitan los tres `pragma: no cover` y `_MAX_ADJUNTO` sale del defecto de `Settings`.
- **Segunda pasada** (HEAD `73a627c`, completa con `--workers 4`, porque `--incremental` midió entero al cambiar
  producción): 248 generados, 100 evaluados, **96 muertos, 4 supervivientes**, 0 timeouts tras el repaso, 1851,0 s.
  - Los 4 son **equivalentes**, cada uno con su análisis en `progress/mutacion_F-074.md`: `polling_pipeline.py:541`
    y `:676`, `segmentacion.py:163` y `probar_segmentacion.py:329`.
  - Los dos ficheros sin mutantes (el puerto ABC y `infrastructure/ia/__init__.py`) llevan su declaración.
  - Fila nueva en `progress/inventario_mutacion_F-039.md` (`749ef71`): la exige `test_f039_r2`.
- **R21/R22:** `git diff dev...HEAD` solo nombra `services/albaranes-email`, `infra`, `docs`, `specs` y `progress`.
  `BACKLOG.md` y `harness/features.json` son de los commits del líder (`de6cace`, `baca3e7`). No borra ni renombra nada.

## Ficheros tocados (`git diff de6cace..HEAD`, 31 ficheros)
- **sv1, producción.** Nuevos:
  - `domain/models/segmentacion.py` y `domain/ports/segmentador_paginas.py`.
  - `application/services/segmentacion_service.py`.
  - `infrastructure/ia/` (`__init__.py`, `segmentador_llm.py`).
  - `config/prompt_segmentacion.yaml` y `scripts/probar_segmentacion.py`.
- **sv1, producción.** Modificados: `polling_pipeline.py`, `pdf_page_splitter.py`, `settings.py`, `main.py` y
  `requirements.txt`.
- **sv1, tests:** siete `tests/test_f074_*.py` y una línea en `test_f054_cableado.py`.
- **infra:** `create_sv1.ps1`, `set_segmentacion_sv1.ps1` (nuevo), `README_capps.md` y `manifests/sv1/requirements.txt`.
- **docs, specs, progress:** `docs/ARCHITECTURE.md`, design §3 y tasks.md (D-1, T1–T11 `[x]`), este informe,
  `mutacion_F-074.md`, el inventario y `current.md`.
- **Fuera del monorepo:** `azure-apps/albaranes.md`, en el commit `fa0792b` (local, sin push).

## Fuera del alcance y pendiente
- **No hecho, por encargo:** bloque B (T14–T23), T0 (SQL de solo lectura), T24 (despliegue) y T25.
- **MANUAL pendiente:**
  - **T12:** `probar_segmentacion.py` con PDF reales y Gemini real (clave en el `.env` de sv1).
  - **T13:** `--encolar` contra Azurite y PG local.
- **Del humano:**
  - `pull` y `push` de `azure-apps` (`fa0792b`).
  - Push de la rama.
  - Quitar las dos *junctions* antes de retirar el worktree.
- La segmentación queda **apagada por defecto** (`SEGMENTACION_ENABLED=false`, también en `create_sv1.ps1`).
  Sin encenderla, sv1 trocea como hoy.

## Evidencias
| Evidencia | Valor real |
|---|---|
| Tests de sv1 | `423 passed in 50.33s` (`pytest tests -q`, con `PYTHONPATH` a la comun de la rama) |
| Suite raíz (`init.sh`) | 1.ª pasada: `1 failed, 1184 passed, 7 skipped in 2626.58s`. El fallo era `test_f039_r2`: faltaba la fila del inventario (`749ef71`) y ahora pasa (`9 passed`). 2.ª pasada: ver la última fila |
| Cobertura de líneas cambiadas | `PUERTA COBERTURA: 99.6% de 491 líneas cambiadas cubiertas (489/491, umbral 90% (del nivel critico))`. Medida a mano, como hace `init.sh`: `coverage run` de la suite de sv1 (`423 passed in 151.38s`) y después `python -m harness.cobertura --base <merge-base> --config harness/rigor.json`. En la 1.ª pasada de `init.sh` dio 0/515, porque no corrió ninguna suite de servicio (faltaba la *junction* de sv4) |
| Mutación | 248 generados, 100 evaluados (muestreo `critico`, semilla `20261030`), **96 muertos, 4 supervivientes equivalentes**, 0 timeouts, 1851,0 s |
| Capa e2e | `CAPA E2E: N/A (ningún servicio declara el bloque e2e)` |
| `bash harness/init.sh` | **SIN VERDE FINAL.** 1.ª pasada en `[KO]` por tres causas, ya resueltas: la fila del inventario, el venv de sv4 en el worktree y, en consecuencia, la cobertura a 0. La 2.ª pasada, con todo lo de F-074 ya commiteado, se cayó a los 18 min con `772 passed, 1 skipped, 1 error`. El error: `test_f019_r30_…`, cuyo `git init` en un directorio temporal acabó con el código 3221225794 (`0xC0000142`, Windows no pudo arrancar el proceso). La máquina tenía en marcha a la vez suites de otros siete proyectos. Después Claude Code mató el `init.sh` por falta de memoria y no lo he relanzado por mi cuenta. **Falta relanzarlo con la máquina descargada** |

## T12 · resultado (humano y líder, 2026-11-28)

Ejecutada por el humano: clave por `Read-Host`, una pasada con `gemini-4-argon` y otra con `gemini-3.7-flash`. El líder reconstruyó los PDF reales uniendo, con pypdf, las páginas que sv1 guardó en `input/` (solo lectura). Los PDF de octubre del Anexo B ya no están en `input/`, que guarda desde el 13-11; el de la 0726 del 24-11 no aparece como PDF, así que se sustituye por otro caso real de continuación. Los **dos modelos dan una salida idéntica** página a página.

| Caso | Págs. | Rangos | Cortes | Comprobado a ojo por el líder |
|---|---|---|---|---|
| 8 del banco (HOR-005…011, MOR-003) | 2 | `1,2` | `2:sin_numero` | página 2 = condiciones sin número: D11 (a), igual que hoy |
| `doc00342020261126100018` | 4 | `1,2,3,4` | `ia` ×3 | 4 albaranes de 3 proveedores: correcto |
| `doc0088{60,62,63}2026112411…` | 4 | `1,2,3,4` | `ia` ×3 | (el 860) 4 números distintos, mismo proveedor: correcto |
| continuación real C1 (2 págs., «suma y sigue», «pág. 1/2-2/2») | 2 | **`1-2`** | — | un albarán: correcto |
| `doc02185620261120075111` (control) | 4 | `1,2,3,4` | `ia` ×3 | 4 albaranes de 4 proveedores: correcto |

Totales: 14 PDF, 38 páginas, 37 documentos. `continuaciones_sin_numero` = 8, todas del banco; 0 copias; ningún rango junta dos números distintos.

- **D7:** se queda `gemini-4-argon`, el decidido. `gemini-3.7-flash` empata en este banco, así que es una alternativa más barata si el precio pesa tras el 1-12.
- **D11:** las 8 continuaciones sin número son páginas de condiciones, que no aportan líneas. No hay motivo para aflojar la regla.
- **Aviso:** los tres `doc0088…` del 24-11 tienen el mismo número de líneas por página. Parecen el mismo lote enviado tres veces, que F-074 no junta (D10). Si es un duplicado, le toca a `ya_en_sigrid` en el alta.
