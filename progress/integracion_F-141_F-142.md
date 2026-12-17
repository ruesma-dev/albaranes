<!-- progress/integracion_F-141_F-142.md -->
# Integración F-141 + F-142 en `dev` · informe del implementer

Rama `chore/integracion-F-141-F-142` desde `dev` (`bac36903`), worktree `../albaranes-integ-141-142`.
Fecha: 2026-12-17.

## El choque

En `dev`, la suite de sv3 daba `26 failed, 1778 passed`: 22 en `test_f142_alias_busqueda.py` y 4 en
`test_f142_caracterizacion.py` (r4a, r4b, r4c, r4e). El doble `RepoMem` de F-142 (`tests/f142_dobles.py`) solo
implementaba `replace_contratos`, y el servicio, desde F-141, persiste con
`upsert_contratos(document_id=…, contratos=…, desde_cache=…)` (`AttributeError: 'RepoMem' object has no attribute
'upsert_contratos'`, 34 veces en el log).

## Qué se cambió (solo tests)

- `tests/f142_dobles.py`: `RepoMem.replace_contratos` pasa a `upsert_contratos(*, document_id, contratos,
  desde_cache=False)`. Misma conducta en memoria (apunta el evento y los contratos) y, además, guarda
  `desde_cache` en `repo.desde_cache`.
- `tests/test_f142_alias_busqueda.py`: el evento esperado pasa de `"replace_contratos"` a `"upsert_contratos"`
  en los dos tests de R7. Los dos tests que sustituían `replace_contratos` para hacerlo fallar sustituyen ahora
  `upsert_contratos`, con la misma conducta. Ninguna aserción se ha aflojado. Se añaden estas, que fijan la
  semántica de F-141 en la ruta del alias:
  - por Sigrid con el alias, `desde_cache == [False]`: la respuesta completa marca bajas (F-141 R6);
  - por la caché con el alias, `desde_cache == [True]`: la caché solo vincula (F-141 R7);
  - si falla la copia de la caché, la llamada que falla es la de `desde_cache=True`, y la de Sigrid con el
    alias que viene después es `[False]`.
- `tests/test_f142_caracterizacion.py` (r4a): el acierto de la caché con el leído persiste con
  `desde_cache == [True]`.

Ningún test comprobaba algo que F-141 cambie a propósito: en F-142 el doble no distinguía entre pisar y
vincular, así que no hubo que reinterpretar ninguna aserción.

## Repaso de la resolución del merge (`contrato_enrichment_service.py`)

Sin fallos de conducta en producción:

- **El alias se aplica antes de persistir**, en las dos rutas. Por Sigrid, con `_aplicar_alias_safely` antes
  del `upsert_contratos(desde_cache=False)` del paso 6; si falla, sella `ninguno` y no persiste nada. Por la
  caché, con `_aplicar_alias_safely` antes de `_copiar_cache_al_merge`.
- **Vínculo**: `_copiar_cache_al_merge` llama a `upsert_contratos(…, desde_cache=True)`. Si el contrato ya
  existe, solo lo vincula; si no, lo crea con lo cacheado (F-141 R7). El paso 6 vincula también los contratos
  de Sigrid (F-141 R3).
- **Bajas**: solo con la respuesta completa de Sigrid (`desde_cache=False`), también si viene por el alias. Las
  líneas que no vienen se marcan del contrato del alias, que es el contrato de esa identidad (CIF del alias).
- Si falla la copia desde la caché, el merge ya está en el alias y se busca en Sigrid con él, que persiste con
  `desde_cache=False`. Es coherente con F-141.

## Verificación (resultado real)

| Suite | Resultado |
|---|---|
| sv3 `test_f142_alias_busqueda.py` + `test_f142_caracterizacion.py` | 53 passed |
| sv3 entera (`services/albaranes-persistencia`) | **1804 passed** (2 min 51 s) |
| sv5 entera (`services/albaran-valoracion-api`) | **155 passed** (3 min 11 s) |
| sv4 entera (`services/albaranes-front`, su `.venv`) | **2732 passed**, 1 warning (19 min 59 s) |

Todas con `PYTHONPATH` a la comun del worktree. No se ha lanzado `init.sh` entero: el líder pidió sv3, sv4 y
sv5.

Sin merge a `dev`, sin push y sin producción. Al retirar el worktree, quitar antes las uniones `.venv` (raíz y
`services/albaranes-front`) con `cmd /c rmdir`.
