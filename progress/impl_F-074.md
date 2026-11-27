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
