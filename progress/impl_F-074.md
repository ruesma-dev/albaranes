# F-074 · Informe del implementer (bloque A T1–T12, bloque B T14–T22)

Rigor `critico`. Rama `feature/F-074-albaran-varias-paginas` (worktree `../albaranes-F-074`). Solo sv1 e infra.
Comando de todas las fases RED, desde `services/albaranes-email`, con `PYTHONPATH` a la comun del worktree:
`../../.venv/Scripts/python.exe -m pytest tests/<fichero> -q -p no:cacheprovider`.

## Bloque A (T1–T12, APPROVED en `progress/review_F-074.md`)

Resumido para dejar sitio al B. El informe del A completo, con las trazas RED enteras, es este mismo fichero
en el commit `e3f7284`.

**Fase RED del A** (la línea del fallo y el total; trazas completas en `e3f7284`):
- T1 `test_f074_agrupar.py`: `E ModuleNotFoundError: No module named 'domain.models.segmentacion'`, `1 error in 0.95s` → `51 passed`.
- T2 `test_f074_servicio.py`: `E ModuleNotFoundError: No module named 'application.services'`, `1 error in 1.38s` → `12 passed`.
- T3 `test_f074_troceo.py`: `AttributeError: 'PdfPageSplitter' object has no attribute 'split_por_rangos'` (y
  `contar_paginas`, `page_hasta`), `16 failed in 8.44s` → `16 passed`; sv1 `315 passed`.
- T4 `test_f074_pipeline.py`: `TypeError: PollingPipeline.__init__() got an unexpected keyword argument 'segmentacion'`,
  `18 failed, 2 passed in 7.62s` (los 2 describen lo de hoy) → sv1 `335 passed`.
- T5 `test_f074_segmentador_llm.py`: `E ModuleNotFoundError: No module named 'infrastructure.ia'`, `1 error in 2.98s` → `40 passed`.
- T6 `test_f074_cableado.py`: `AttributeError: <module 'main' ...> has no attribute 'GeminiGenAiVisionClient'`,
  `9 failed, 6 errors in 11.29s` → sv1 `390 passed`.
- T7 `test_f074_script.py`: `ImportError: cannot import name 'probar_segmentacion' from 'scripts'`, `1 error in 3.77s` → `19 passed`.

**Lo hecho en el A**: dominio `segmentacion.py` (R1, R4–R8, R13, R19, R27, R28), puerto y `SegmentacionService` (R2,
R8–R10), `split_por_rangos` (R14, R15), pipeline por rangos con `_mime_real` extraído (R3, R11–R13, R16, R17),
`SegmentadorLlm` y prompt YAML (R18–R20), settings y `construir_segmentacion` (R11, R20, R23), script de prueba con
la guarda de `--encolar` (R25, R26), infra `create_sv1.ps1` y `set_segmentacion_sv1.ps1` (R23), regla 29 de
`ARCHITECTURE.md` y `azure-apps` `fa0792b` (R24). Mutación del A: 96 de 100 muertos y 4 equivalentes aceptados
por el humano el 2026-11-27 (`progress/mutacion_F-074.md`, sección del A).

**Desviación D-1 (aprobada el 2026-11-27):** `PyYAML>=6.0` en los dos `requirements.txt` de sv1 (el prompt es YAML).

**T12 (humano y líder, 2026-11-28):** 14 PDF reales, 38 páginas, 37 documentos; `gemini-4-argon` y
`gemini-3.7-flash` dan salidas idénticas; la continuación real «suma y sigue» sale `1-2`; ningún rango junta dos
números distintos; 8 `continuaciones_sin_numero`, todas páginas de condiciones del banco (D11 sigue estricta).
Tabla completa en `e3f7284`. Aviso: los tres `doc0088…` del 24-11 parecen el mismo lote enviado tres veces; F-074
no los junta (D10) y le toca a `ya_en_sigrid`.

## Bloque B (T14–T22)

### Fase RED

#### T14 · `tests/test_f074_b_planificar.py` (antes de `domain/models/unidad_correo.py`)
```
E   ModuleNotFoundError: No module named 'domain.models.unidad_correo'
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.57s
```
Tras el código: `15 passed in 0.14s` (incluye la propiedad R36 sobre 800 unidades generadas).

#### T15 · `tests/test_f074_b_union.py` (antes de `infrastructure/document/union_documentos.py`)
```
E   ImportError: cannot import name 'union_documentos' from 'infrastructure.document' (unknown location)
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.49s
```
Tras el código y `Pillow>=10.0` en los dos `requirements.txt`: `18 passed in 3.78s`. El sha256 se compara en dos
llamadas separadas 1,1 s, sobre la unidad entera y sobre `_imagen_a_pdf` sola (la unión con pypdf no copia el
diccionario de fechas, así que solo el segundo test caza unas fechas variables).

#### T16 · `tests/test_f074_cableado.py` (7 tests nuevos, antes de `construir_union` y del setting)
```
      3 E           AttributeError: module 'main' has no attribute 'construir_union'
      2 E       AttributeError: <module 'main' ...> has no attribute 'construir_union'
      1 E       AttributeError: 'PollingPipeline' object has no attribute '_union'
      1 E                   AttributeError: 'Settings' object has no attribute 'segmentacion_correo_enabled'. Did you mean: 'segmentacion_enabled'?
      1 7 failed, 17 passed in 10.21s
```
Tras el código: suite de sv1 `463 passed in 22.66s`. `PollingPipeline` acepta ya `union` y `segmentacion_correo`
(sin usarlos hasta T18) para que `main` no quede roto entre tareas. Dos dobles de `Settings` ganan
`segmentacion_correo_enabled=False` porque `main()` lo lee: `test_f054_cableado.py` (una línea, como en T6) y el
de `test_f074_r11_main_pasa_la_segmentacion_al_pipeline`. Lo que comprueban no cambia.

#### T17 · `tests/test_f074_segmentador_llm.py` (antes de `texto_ficheros` y `texto_usuario_correo`)
```
E   ImportError: cannot import name 'texto_ficheros' from 'infrastructure.ia.segmentador_llm' (...\segmentador_llm.py)
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 6.78s
```
Tras el código: suite de sv1 `469 passed in 36.45s`. `texto_usuario_correo` es clave obligatoria del YAML (con
`{ficheros}`; el arranque falla sin ella, como las otras dos). Sale el test que esperaba `NotImplementedError` y
dos fixtures de prompt mínimo ganan la clave nueva (`test_f074_segmentador_llm.py` y `test_f074_script.py`).

#### T18 · `tests/test_f074_b_pipeline.py` (13 tests; RED medida con el pipeline de antes de T18 en `git stash`)
```
FAILED tests/test_f074_b_pipeline.py::test_f074_r29_una_sola_llamada_por_unidad_con_las_paginas_en_orden_y_sus_ficheros
FAILED tests/test_f074_b_pipeline.py::test_f074_r29_todos_los_candidatos_se_descargan_antes_de_ingerir_ninguno
FAILED tests/test_f074_b_pipeline.py::test_f074_r29_el_candidato_se_reconoce_por_su_mime_real
FAILED tests/test_f074_b_pipeline.py::test_f074_r30_nunca_mezcla_el_exterior_con_un_correo_adjunto_ni_dos_correos_adjuntos
FAILED tests/test_f074_b_pipeline.py::test_f074_r37_lo_que_no_es_candidato_y_el_nivel_2_van_solos_por_el_bloque_a
FAILED tests/test_f074_b_pipeline.py::test_f074_r35_si_falla_la_descarga_de_un_candidato_los_demas_van_por_el_bloque_a
FAILED tests/test_f074_b_pipeline.py::test_f074_r35_un_correo_adjunto_ilegible_falla_como_hoy_y_el_exterior_sigue
7 failed, 6 passed in 1.66s
```
Los 6 que pasaban describen el bloque A (B apagado o unidad de un candidato) y R38. Tras el código: sv1
`482 passed`. Aviso de proceso: en T18 escribí el código antes que el fichero de tests; para que la traza RED
sea real, la medí con los cambios de producción de T18 guardados en `git stash`. `_process_attachment` y
`_process_correo_adjunto` se parten (descarga y extracción a `_descargar_directo` y `_documentos_del_correo_adjunto`)
sin cambiar sus logs ni su resultado; los tests de F-048, F-054 y F-113 pasan sin tocar. En esta tarea una unidad
con decisión `ia` aún se entrega candidato a candidato por el bloque A: el envío por `Entrega` es T19.
