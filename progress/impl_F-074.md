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

#### T19 · `tests/test_f074_b_pipeline.py` (19 tests nuevos, antes de `_enviar_entregas`)
```
FAILED ...::test_f074_r31_un_tramo_de_imagen_sale_con_sus_bytes_y_el_meta_de_hoy
FAILED ...::test_f074_r31_un_tramo_de_pdf_sale_como_el_bloque_a_con_ese_rango
FAILED ...::test_f074_r32_un_grupo_de_dos_candidatos_es_un_pdf_unido_con_su_meta
FAILED ...::test_f074_r32_el_nombre_unido_sale_del_primer_candidato_y_el_declarado_va_por_candidato
FAILED ...::test_f074_r32_tramos_de_varias_paginas_en_union_adjuntos
FAILED ...::test_f074_r32_un_unido_de_correo_adjunto_lleva_su_id_y_nivel
FAILED ...::test_f074_r32_copia_de_pagina_va_en_la_numeracion_de_la_unidad
FAILED ...::test_f074_r32_copia_de_pagina_en_un_tramo_suelto_tambien_es_de_la_unidad
FAILED ...::test_f074_r34_un_fallo_al_preparar_el_unido_es_un_fallo_del_correo
FAILED ...::test_f074_r38_si_el_intake_rechaza_el_unido_el_correo_va_a_errores
FAILED ...::test_f074_r39_una_linea_por_unidad_con_rangos_candidatos_y_cortes_sin_nombres
FAILED ...::test_f074_r39_la_unidad_de_un_correo_adjunto_se_nombra_por_su_id
FAILED ...::test_f074_r36_propiedad_cada_pagina_de_cada_candidato_sale_una_sola_vez
13 failed, 19 passed in 2.65s
```
(Los fallos típicos: `AssertionError: assert 2 == 1`, una segunda llamada a la IA por el bloque A, y
`assert [None, None] == [None, 1]`, sin `copia_de_pagina`.) Pasaban ya los 13 de T18, R33 y los 5 casos de R34:
el retorno al bloque A existía desde T18. Tras el código: `32 passed in 4.11s`; sv1 `501 passed in 51.55s`.

#### T20 · infra y docs del B (sin fase RED: scripts y documentación)
- `create_sv1.ps1`: `SEGMENTACION_CORREO_ENABLED=false`. `set_segmentacion_sv1.ps1`: `-Correo` enciende A y B, sin él
  el B queda en `false`, `-Apagar` apaga los dos y `-Apagar -Correo` se rechaza. Parser: `errores=0` en los dos.
- Regla 29 de `ARCHITECTURE.md` y `README_capps.md`: párrafo del B. `azure-apps`: `pull --rebase` limpio («up to
  date»), solo `albaranes.md` §16, commit aparte **`5023380`**, sin push.

#### T21 · `tests/test_f074_b_script.py` (9 tests, antes de `--correo`)
```
      8 E       SystemExit: 2
      1 E       TypeError: BuzonDeFicheros.__init__() got an unexpected keyword argument 'un_correo'
      1 9 failed in 5.91s
```
(`SystemExit: 2` es argparse rechazando `--correo`.) Tras el código: `37 passed` con los del script del A; sv1
`510 passed in 19.10s`. `texto_entregas` pasa del pipeline a `segmentacion_service.py` para que el log de R39 y
el script escriban igual (como `texto_rangos` en T7). El resumen se saca a `_Cuentas` y `_escribir_resumen`, con
la misma salida para el modo de siempre (los 19 tests del A pasan sin tocar). `--correo` escribe los nombres de
los ficheros (es un script local, como el de PDF sueltos); el log de sv1 nunca.

#### T22 · cobertura y mutación (la parte MANUAL queda pendiente; T22 sin marcar)
- Cobertura de lo cambiado por F-074 (A+B): `PUERTA COBERTURA: 99.5% de 874 líneas cambiadas cubiertas (870/874,
  umbral 90% (del nivel critico)…)`. Sin cubrir: `raise NotImplementedError` del puerto y el `sys.exit(main())`
  del script (los dos, como en el A) y la rama «sin segmentación de la unidad» de `--correo --encolar`, que cubre
  un test añadido después de la medición (`test_f074_r40_encolar_correo_que_el_pipeline_no_segmenta_lo_dice`).
- Mutación del B (`--base e3f7284 --workers 4`): cuatro pasadas, detalle en `progress/mutacion_F-074.md`, «Bloque
  B». Cuatro huecos reales cerrados con test (`5df8f1f`, `40e7981`); la última (HEAD `40e7981`, incremental): **93
  muertos, 7 supervivientes, todos equivalentes**, que piden la aceptación del humano como los del A. La campaña
  paralela, con `status.showUntrackedFiles=no` en el entorno del proceso (`GIT_CONFIG_*`), porque el
  `progress/mutacion_F-074.json` sin seguimiento la bloqueaba; informe y JSON a `--salida` en el scratchpad.

#### Corrección de la review del B, cambio 1 (`b6d590f`): un PDF de 0 páginas (R34, R36)
`test_f074_r34_un_pdf_sin_paginas_lleva_la_unidad_al_bloque_a_sin_llamar_a_la_ia` (PDF de `PdfWriter()` vacío y una
foto; compara envíos y destino con el bloque A solo), antes del arreglo, con `-k sin_paginas`:
```
E       AssertionError: assert [(b'%PDF-1.4\...o='imagen')))] == []
E         Left contains one more item: (b'%PDF-1.4\n…', 1, (FicheroUnidad(desde=1, hasta=0, tipo='pdf'), FicheroUnidad(desde=1, hasta=1, tipo='imagen')))
1 failed, 33 deselected in 2.14s
```
(la llamada a la IA con un `FicheroUnidad(1, 0)`). Arreglo en `_entregar_unidad`: si algún candidato tiene
`paginas < 1`, la unidad va por `_por_bloque_a` con `motivo=union:sin_paginas`, antes del tope, del PDF unido y de
la IA. Tras él: `1 passed`; sv1 `513 passed in 21.11s`. La 3.ª pasada sacó el tope exacto (`>` → `>=`): test en
`40e7981`, que con el mutante aplicado a mano da `assert 0 == 1`. sv1 final: `514 passed in 14.45s`.

## Ficheros del bloque B
- Nuevos: `domain/models/unidad_correo.py`, `infrastructure/document/union_documentos.py`, tests
  `test_f074_b_planificar.py`, `test_f074_b_union.py`, `test_f074_b_pipeline.py`, `test_f074_b_script.py`.
- Cambiados (sv1): `application/pipelines/polling_pipeline.py`, `application/services/segmentacion_service.py`
  (`ORIGEN_IA_CORREO`, `max_paginas`, `texto_entregas`), `config/settings.py`, `config/prompt_segmentacion.yaml`,
  `infrastructure/ia/segmentador_llm.py`, `main.py`, `scripts/probar_segmentacion.py`, `requirements.txt` y
  tests `test_f074_cableado.py`, `test_f074_segmentador_llm.py`, `test_f074_script.py`, `test_f054_cableado.py`.
- Infra y docs: `infra/manifests/sv1/requirements.txt`, `infra/create_sv1.ps1`, `infra/set_segmentacion_sv1.ps1`,
  `infra/README_capps.md`, `docs/ARCHITECTURE.md`. `azure-apps/albaranes.md` (commit `5023380`).

## Decisiones y desviaciones del B
- Sin desviaciones de la spec. Decisiones de detalle: `copia_de_pagina` va siempre en la numeración 1..T de la
  unidad (también en un tramo suelto); motivo `candidato_fallido` para D15; `Entrega.une_candidatos`; `Pillow>=10.0`
  (D12) a 200 ppp y calidad 90 con fechas fijas; `texto_usuario_correo` obligatoria en el YAML; sin `-Correo`,
  `set_segmentacion_sv1.ps1` deja el B en `false`; un adjunto de 0 bytes cuenta como descargado (falla al unir).

## Pendiente
- **T22 MANUAL** (humano o líder; gasta una llamada a Gemini por correo). PowerShell, con fotos de un mismo
  albarán en `$fotos` y PDF de albaranes distintos en `$pdfs` (rutas locales, fuera del repo):
```powershell
$wt = "C:\Users\pgris\PycharmProjects\albaranes-F-074"; $py = "C:\Users\pgris\PycharmProjects\albaranes\.venv\Scripts\python.exe"
$s = Read-Host -AsSecureString "GEMINI_API_KEY"; $b = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($s)
try {
    $env:GEMINI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto($b)
    $env:PYTHONPATH = "$wt\services\albaranes-comun"; $env:PYTHONIOENCODING = "utf-8"
    Push-Location "$wt\services\albaranes-email"
    & $py -m scripts.probar_segmentacion --correo @fotos | Out-File -Encoding utf8 "$env:TEMP\f074_t22_fotos.txt"
    & $py -m scripts.probar_segmentacion --correo @pdfs  | Out-File -Encoding utf8 "$env:TEMP\f074_t22_pdfs.txt"
} finally {
    Pop-Location; [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($b)
    Remove-Item Env:GEMINI_API_KEY -ErrorAction SilentlyContinue; Remove-Variable s, b -ErrorAction SilentlyContinue
    Write-Host "Clave borrada de la consola."
}
```
  Se espera: las fotos, `rangos=1-N[c1+…+cN]`; los PDF distintos, nunca dos ficheros en un rango con números
  distintos. La salida escribe nombres de fichero (local), nunca valores leídos.
- T23 (`--encolar --correo` sobre Azurite) y T24 (despliegue y `-Correo`): no tocados, como se pidió.
- Push del humano: la rama `feature/F-074-albaran-varias-paginas` y, en `azure-apps`, `5023380` (`fa0792b` ya
  está en `origin`); antes, `git -C C:\Users\pgris\PycharmProjects\azure-apps pull`.
- Aceptación del humano de los 7 supervivientes equivalentes del B (`progress/mutacion_F-074.md`).
- Antes de `git worktree remove`: quitar las junctions `.venv` y `services/albaranes-front/.venv` con `cmd /c rmdir`.

## Evidencias (bloque B)
| Evidencia | Valor medido |
|---|---|
| Tests sv1 | 514 passed |
| Cobertura de líneas cambiadas | 99.8 % (874/876) en `init.sh`, umbral 90 % `critico` |
| Mutación del B | 209 generados, 100 en la muestra, 93 muertos, 7 supervivientes equivalentes (0 timeouts) |
| Tiempo de la suite sv1 | 14.45 s sin cobertura; 56.09 s con cobertura; ~66 s de línea base en la campaña |
| Capa e2e | N/A: sv1 no tiene interfaz; la prueba de extremo a extremo es la MANUAL T23 |

## Salida de `ARNES_SIN_CACHE=1 bash harness/init.sh` (2026-11-28, HEAD `044d548`)
Verde, `ENTORNO LISTO`: raíz y 8 suites en verde; `PUERTA COBERTURA: 99.8% de 876 líneas cambiadas cubiertas
(874/876, umbral 90%…)`; `PUERTA TAMAÑO … impl 217/220`; `PUERTA CARRIL: N/A`; `CAPA E2E: N/A`. Después, solo esto.

## T22 MANUAL · resultado (humano y líder, 2026-11-28)
Lanzada por el humano con `gemini-4-argon`, cuatro correos simulados por el líder con un caso real de continuación (C1 de T12: sus 2 páginas como 2 PDF o como 2 JPEG renderizados a 150 ppp) y uno de control (2 albaranes distintos de un mismo lote, como 2 PDF o 2 JPEG). Desde el 13-11 no hay fotos reales en `input/`.
- Fotos de C1: `1-2[c1+c2]`, un documento. PDF de C1: `1-2[c1+c2]`, un documento.
- Fotos de control: `1[c1],2[c2]`. PDF de control: `1[c1],2[c2]`. Corte `ia` en los dos.
- Sin copias ni continuaciones sin número. Ningún rango junta dos números distintos. La parte manual de T22 queda en verde.
