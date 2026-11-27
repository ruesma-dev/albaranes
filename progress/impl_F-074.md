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
