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

## BLOQUEO en T5 (2026-11-27): el prompt YAML necesita PyYAML y la spec no lo añade

- R18, design §2 y T5 piden `config/prompt_segmentacion.yaml` y `cargar_prompt(ruta)`.
- La imagen de sv1 **no tiene parser de YAML**: `infra/manifests/sv1/requirements.txt` trae `pydantic-settings`,
  `pypdf` y `psycopg`; el Dockerfile instala `comun[azure]`, cuyas dependencias no incluyen PyYAML;
  `google-genai` tampoco lo trae. Ningún módulo de sv1 importa `yaml` hoy. En el `.venv` local sí está
  (lo trae `pymupdf`, de sv2), así que los tests pasarían en local y sv1 fallaría en Azure al cargar el prompt.
- Design §3 y T6 solo añaden `google-genai>=1.0` a los dos `requirements.txt`, y la regla del implementer
  prohíbe añadir dependencias que la spec no indique. Es una contradicción entre la spec y el código: paro en
  T5 sin escribir nada de esa tarea.
- **Opciones para el líder o el humano:**
  - **(a) Recomendada.** Añadir `PyYAML>=6.0` en T6 a `services/albaranes-email/requirements.txt` y
    `infra/manifests/sv1/requirements.txt`, igual que sv2, sv5 y sv6. El test de cableado de T6 lo
    comprobaría, y T6 se corrige en tasks.md.
  - **(b)** Prompt sin dependencia nueva: `config/prompt_segmentacion.json` (con `json` de la biblioteca
    estándar), cambiando el nombre de R18, design §2 y T5.
- Lo hecho hasta aquí (T1–T4) no depende de esta decisión.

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
