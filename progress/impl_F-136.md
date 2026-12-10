# F-136 · Informe del implementer (`estandar`, sin spec)

Parche urgente de sv9 (`services/albaranes-alta-sigrid`). Rama
`feature/F-136-hotfix-duplicado-mismo-anio`, worktree `albaranes-F-136`.
Commits: `4c151ffc` (T1, R1–R3), `db5debba` (T2, R4), `1f574de1` (T3, sv9.md).

## Hecho

- **R1–R3.** La búsqueda de «alta a mano» (R14 de F-053) solo casa albaranes de
  Sigrid del **mismo año natural** que `fecha_albaran` de la petición. Fecha de
  Sigrid = `dca.fecdoc`; si es 0 o nula, `con.fec` (enteros `AAAAMMDD`, 0 = sin
  fecha; `dca.fecdoc` comprobado en `azure-apps/sigrid_tablas.md`). Nueva
  `SQL_BUSCAR_ALBARANES_MISMO_ANIO` = la SQL de siempre +
  `AND (CASE WHEN ISNULL(d.fecdoc, 0) <> 0 THEN d.fecdoc ELSE ISNULL(c.fec, 0) END) BETWEEN ? AND ?`
  con parámetros posicionales `AAAA0101` y `AAAA1231`. Sin `fecha_albaran`
  válida (falta, 0, mes/día imposibles, no 8 dígitos), la SQL y los parámetros de
  siempre. Uno de otro año ya no corta (sigue a la previa); uno del mismo año
  sigue en `ya_en_sigrid`.
- **R4.** `reclamacion.py`: `ya_en_sigrid` ante `accion="alta"` ⇒ `procesar`
  (antes `ignorar`, R7). Resto de reglas y `ESTADOS_ALTA_REPETIBLES` de comun
  intactos (lo fija un test). `verificar_anulacion` sobre `ya_en_sigrid` sigue
  ignorándose y R6 (no aprobado, papelera, DESDE vacía) sigue mandando.
- **R5.** Solo sv9: ni sv4 ni `albaranes-comun` cambian (`git diff dev --stat`
  solo toca `services/albaranes-alta-sigrid/` y este informe).

## Ficheros

- `domain/services/validador_alta.py`: `anio_natural(fecha)` (año o `None`).
- `infrastructure/sigrid/sigrid_api_alta_client.py`: nueva constante SQL y
  `buscar_albaranes(..., fecha_albaran=None)` elige SQL y parámetros.
- `domain/ports/sigrid_alta_port.py`: firma y docstring del puerto.
- `application/alta_sigrid_service.py`: paso 2 pasa `fecha_albaran=peticion.fecha_albaran`.
- `domain/services/reclamacion.py`: R4 y docstring.
- `tests/f053_fakes.py`: `SigridFalso.buscar_albaranes` acepta la fecha, la
  registra en `fechas_buscadas` y filtra `encontrados` por año usando `fec`
  (sin `fec`, no descarta). La tupla de `llamadas` no cambia.
- `tests/test_f136_mismo_anio.py` (nuevo, R1–R3), `tests/test_f136_reprocesar.py`
  (nuevo, R4), `tests/test_f053_servicio_entrada.py` (R7 de `ya_en_sigrid`
  pasa a `procesar`; sale del parametrizado «se confirma sin cambiar nada»).
- `sv9.md`: sección «Altas a mano» con el filtro de año y el reproceso.

## Decisiones

- El año se calcula en el cliente con un helper puro de dominio; el servicio solo
  pasa la fecha de la petición. Rango `BETWEEN AAAA0101 AND AAAA1231` en vez de
  `/ 10000`: no depende del tipo exacto de la columna.
- Un albarán de Sigrid sin `fecdoc` ni `fec` (los dos 0/nulos) no cae en ningún
  año: con filtro, **no casa**. Coherente con «solo cuenta el mismo año».
- `AlbaranSigrid.fec` sigue siendo `con.fec` (no se cambia el `SELECT`).

## Comprobaciones de punta a punta (R4)

- **sv9, fila reutilizada.** `SqlAltaRepository.reclamar` usa el mismo `decidir`
  y `SQL_UPSERT_EN_CURSO` (`ON CONFLICT ... DO UPDATE`: `en_curso`, intentos + 1,
  historial con entrada nueva); `guardar` sobrescribe `sigrid_con_ide`,
  `sigrid_cod`, motivos, petición y respuesta. La petición se rehace (solo un
  `incierto` reutiliza la guardada, `_peticion_retomada`), con el `approved_by`
  de la nueva aprobación. Tests con dobles: `ya_en_sigrid` de 2024 ⇒ `en_curso`
  (intentos 1→2) ⇒ `simulado` / `registrado`, sin el motivo `alta_a_mano`
  viejo; `ya_en_sigrid` con uno del mismo año ⇒ vuelve a `ya_en_sigrid` con el
  albarán nuevo.
- **sv4 publica a `q-feedback` al reaprobar (leído, sin cambiar).**
  `review_repository.set_approved`: desaprobar llama a `_exigir_desbloqueado`,
  que solo rechaza `ESTADOS_ALTA_BLOQUEANTES` = `en_curso`, `incierto`,
  `registrado` ⇒ `ya_en_sigrid` deja desaprobar (y pone `approved_at_utc` a
  nulo). Aprobar devuelve `paso_a_aprobado=True` (no estaba aprobado) y pone
  `approved_at_utc` = ahora (≥ DESDE, R6 pasa). `review_service._pedir_alta_si_toca`
  con `paso_a_aprobado` publica `notify_document_approved` ⇒
  `MensajeFeedback(accion="alta")` en `q-feedback`. **Sí publica**: Desaprobar +
  Aprobar relanza.

## Fase RED

T1 (R1–R3). Sobre el commit base `3e43d9e2` en un worktree temporal (ya
retirado), con los tests nuevos, el doble nuevo y `anio_natural`, y solo la
constante SQL como stub (`"pendiente"`):

```
PYTHONPATH=<svc>:<comun> python -m pytest tests/test_f136_mismo_anio.py -q --tb=line -p no:cacheprovider
E   AssertionError: assert 'pendiente' == 'SELECT c.ide...TWEEN ? AND ?'
E   TypeError: SigridApiAltaClient.buscar_albaranes() got an unexpected keyword argument 'fecha_albaran'
E   assert [None] == [20261003]
E   AssertionError: assert <EstadoAlta.YA_EN_SIGRID: 'ya_en_sigrid'> is <EstadoAlta.SIMULADO: 'simulado'>
E   AssertionError: assert <EstadoAlta.YA_EN_SIGRID: 'ya_en_sigrid'> is <EstadoAlta.REGISTRADO: 'registrado'>
E   AssertionError: assert (8800001 == 8800002)
FAILED tests/test_f136_mismo_anio.py::test_f136_r1_sql_con_filtro_de_anio_exacta
FAILED tests/test_f136_mismo_anio.py::test_f136_r1_cliente_con_fecha_filtra_por_el_anio
FAILED tests/test_f136_mismo_anio.py::test_f136_r1_cliente_sin_fecha_valida_busca_como_antes[None]
FAILED tests/test_f136_mismo_anio.py::test_f136_r1_cliente_sin_fecha_valida_busca_como_antes[0]
FAILED tests/test_f136_mismo_anio.py::test_f136_r1_cliente_sin_fecha_valida_busca_como_antes[20261399]
FAILED tests/test_f136_mismo_anio.py::test_f136_r1_el_servicio_pasa_la_fecha_del_albaran
FAILED tests/test_f136_mismo_anio.py::test_f136_r2_mismo_numero_de_otro_anio_sigue_a_la_previa[simulacion]
FAILED tests/test_f136_mismo_anio.py::test_f136_r2_mismo_numero_de_otro_anio_sigue_a_la_previa[real]
FAILED tests/test_f136_mismo_anio.py::test_f136_r3_mismo_numero_del_mismo_anio_sigue_en_ya_en_sigrid
9 failed, 15 passed in 2.03s
```

(Antes, en el worktree, el primer intento falló en la recolección:
`ImportError: cannot import name 'anio_natural' from 'domain.services.validador_alta'`.)

T2 (R4), en el worktree antes de tocar `reclamacion.py`:

```
PYTHONPATH=<svc>:<comun> python -m pytest tests/test_f136_reprocesar.py -q --tb=line -p no:cacheprovider
test_f136_reprocesar.py:81: AssertionError: assert <Decision.IGNORAR: 'ignorar'> is <Decision.PROCESAR: 'procesar'>
test_f136_reprocesar.py:118: KeyError: '3f2b9c1e-0000-4000-8000-000000000002'
test_f136_reprocesar.py:138: AssertionError: assert None is <EstadoAlta.YA_EN_SIGRID: 'ya_en_sigrid'>
FAILED ...::test_f136_r4_decidir_ya_en_sigrid_se_procesa[0]
FAILED ...::test_f136_r4_decidir_ya_en_sigrid_se_procesa[5]
FAILED ...::test_f136_r4_decidir_ya_en_sigrid_se_procesa[600]
FAILED ...::test_f136_r4_decidir_ya_en_sigrid_se_procesa[None]
FAILED ...::test_f136_r4_ya_en_sigrid_de_otro_anio_se_reprocesa_hasta_la_previa[simulacion]
FAILED ...::test_f136_r4_ya_en_sigrid_de_otro_anio_se_reprocesa_hasta_la_previa[real]
FAILED ...::test_f136_r4_ya_en_sigrid_del_mismo_anio_vuelve_a_ya_en_sigrid
7 failed, 3 passed in 1.15s
```

Los 3 que pasaban en RED son las guardas de «lo que no cambia» (comun, R6,
verificar anulación). Tras el cambio, la suite de sv9: **1220 passed in 37.62s**.

## Tests por criterio

- R1: `test_f136_r1_*` (año válido/ilegible, SQL exacta, parámetros con y sin
  fecha, el servicio pasa la fecha).
- R2: `test_f136_r2_mismo_numero_de_otro_anio_sigue_a_la_previa[simulacion|real]`.
- R3: `test_f136_r3_mismo_numero_del_mismo_anio_sigue_en_ya_en_sigrid`.
- R4: `tests/test_f136_reprocesar.py` (decidir + servicio de punta a punta) y
  `test_f053_r7_decidir_ya_en_sigrid_se_procesa_desde_f136`.
- R5: sin cambios fuera de sv9; `ya_en_sigrid` fuera de `ESTADOS_ALTA_REPETIBLES`.

## Salida de `init.sh`

`bash harness/init.sh` desde el worktree (2026-12-10): **ENTORNO LISTO**, 0 KO.

- Raíz: 3741 passed, 46 skipped (26 min 56 s). Por servicio: sv1 514, sv2 586,
  sv3 1608, sv4 2562, sv5 149, sv6 706, **sv9 1220**, comun 1489 (+5 skipped),
  todos en verde.
- `PUERTA COBERTURA: 100.0% de 20 líneas cambiadas cubiertas (20/20, umbral 80%)`.
- `PUERTA CARRIL: N/A (nivel estandar)` · `PUERTA TAMAÑO` dentro de topes ·
  `CAPA E2E: N/A`.
- Avisos previos (no bloquean): ruff 1532, features `blocked`, marcas
  `[ADAPTAR]` de F-034/F-035, y que los servicios importan `ruesma_comun` del
  árbol principal (comun no cambia en F-136).
- Primera pasada en KO solo por entorno: el worktree no tenía
  `services/albaranes-front/.venv` (venv declarado de sv4 en
  `harness/servicios.json`), y sin esa suite la cobertura salía 0/20. Se creó
  una **junction** a la del árbol principal, como la `.venv` raíz. **Al retirar
  el worktree, quitar antes las dos junctions** (`.venv` y
  `services/albaranes-front/.venv`): `git worktree remove` las sigue y vacía el
  venv original.

## Evidencias

| Evidencia | Valor |
|---|---|
| Tests de sv9 | 1220 passed (37,6 s suelto; 117 s dentro de init.sh) |
| Tests del monorepo | raíz 3741 passed + 46 skipped; resto de servicios en verde |
| Tests nuevos | 24 (`test_f136_mismo_anio.py`) + 10 (`test_f136_reprocesar.py`) |
| Cobertura de líneas cambiadas | 100 % (20/20), `PUERTA COBERTURA` |
| Mutación | no lanzada: la lanza el líder en la pasada de campaña tras el APPROVED |
| Capa e2e | N/A (sin UI ni cambio en sv4) |

## Pendiente / fuera

- Fuera (F-135): la obra en la búsqueda y el aviso con «confirmar» en sv4.
- No se ha probado contra el SQL Server real (regla: sin sigrid-api desde aquí).
  Verificación MANUAL tras desplegar sv9: relanzar uno de los 30 (Desaprobar +
  Aprobar) y comprobar en la ficha que pasa de «Ya estaba en Sigrid» a la previa.
- Documento del ecosistema: no aplica (sv9 no cambia lo que expone ni consume;
  misma ruta `sql/read`).
