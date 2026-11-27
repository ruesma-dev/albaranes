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
- **Entorno:** hay una *junction* `.venv` en el worktree que apunta a `../albaranes/.venv`. **Antes de retirar
  el worktree hay que quitarla con `cmd /c rmdir C:\Users\pgris\PycharmProjects\albaranes-F-074\.venv`.**
- **`init.sh`:** lancé la primera pasada (`ARNES_SIN_CACHE=1 bash harness/init.sh`) antes de T1. Llegó con todo
  en `[OK]` hasta compileall y ruff, que solo dio avisos de deuda previa. Paré la suite raíz al 19 %, con 0
  fallos, al pararme en T5: corría sobre un árbol que yo iba cambiando y tardaba más de 20 minutos. Falta el
  verde final, que es T25. La suite de sv1 pasa entera con T1–T4: `335 passed in 23.62s`.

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
