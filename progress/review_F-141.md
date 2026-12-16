# F-141 · Revisión del reviewer

Revisión incremental desde c7316bc2 (pasada 2) · HEAD `8653c5ed` · `git diff c7316bc2..HEAD` (10 commits).

## Pasada 2 · Veredicto: APROBADO (pasada principal)

Pasada 1 (HEAD `94600356`, RECHAZADO), en resumen: el código de la fase 1 estaba bien; el script perdía en silencio
los vínculos de la fase 1 a una copia no canónica (H1, ALTA), bloqueaba la tabla de vínculos antes de crearla (H2),
sus tests corrían sin claves ajenas (H3), los huérfanos perdían su contrato (H4), faltaban tests de los controles
(H5) y el papeleo estaba desfasado (H6). H7–H10, observaciones.

**Nivel de rigor:** `critico` (declarado): RED, cobertura ≥ 90 % y mutación exigida (pasada de evidencias); e2e
informativa.

### `init.sh` (`PYTHONPATH=…/albaranes-comun ARNES_SIN_CACHE=1 bash harness/init.sh`)

- **EXIT=1**, con un único `[KO]`: la raíz. Falló el test exento
  `tests/test_f059_ejecucion.py::test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (`FileNotFoundError …
  nieto.pid` con la máquina cargada), tras 2058 passed. **Lanzado aparte pasa** (1 passed, 8 s): es un fallo por
  tiempo, no de F-141.
- **La raíz entera sin ese test** (`pytest tests --deselect …`, sin `-x`): 3749 passed, 46 skipped y **1 failed**,
  en 66 min. El que falló es otro test del mismo fichero,
  `test_f059_r7_el_arranque_va_antes_y_se_para_al_terminar[…30-2-TIMEOUT]`, con la misma causa (`nieto.pid` no
  existe bajo carga). **Lanzado aparte pasa** (3 passed). F-141 no toca `harness/` ni F-059: es un fallo por
  tiempo, ajeno.
- **Servicios sin caché, todos en verde:** sv1 514, sv2 586, sv3 1685, sv4 2602, sv5 154, sv6 706, más 1219 y
  1496 (5 skipped).
- **Puertas:** `COBERTURA [OK] 92,9 %` (628/676, umbral 90 %); `TAMAÑO [OK]`; `CARRIL`, `RUTAS SENSIBLES` y
  `CAPA E2E`, N/A.

### Hallazgos de la pasada 1, comprobados

- **H1 · cerrado** (`64f164ff`):
  - `planificar` reapunta a la canónica todo vínculo existente a una copia que se borra.
  - El respaldo guarda `albaran_documento_contratos` entera, más los vínculos nuevos aparte.
  - `--restaurar` borra los nuevos que no estaban y repone los que cayeron por CASCADE.
  - Control (5): los vínculos de antes, reapuntados, más los nuevos; ni uno de más ni uno de menos.
  - Mi reproducción (`scratchpad/f141/vinculo_perdido.py`) contra el código nuevo: `COMMIT` con `dA → 2`, `dB → 2`
    y **`dX → 2`**.
  - Mi prueba `scratchpad/f141/pasada2b.py`: tras `--aplicar`, `dA`, `dB`, `dO` (huérfano) y `dX` → 2; la segunda
    pasada dice «Nada que unificar»; `--restaurar` deja la BBDD **idéntica** a la de antes (contratos,
    `document_id`, vínculos con `dX → 1`, y documentos).
- **H2 · cerrado** (`2f5f26f5`, `f1de86a5`): `lock_timeout` → DDL → `LOCK`, con un test que fija el orden. El
  timeout de 10 s también cubre el DDL en PostgreSQL.
- **H3 · cerrado** (`162448a5`): `PRAGMA foreign_keys=ON` en cada conexión de `tests/f141_bbdd.py`, y
  `matched_contrato_line_id` con `ON DELETE SET NULL`. Los 57 tests de sv3 siguen en verde con las cascadas activas.
- **H4 · cerrado** (`cba1eb03` y `0f9086de`; `98acd07a`, humano 2026-12-16). Lo que pidió el líder:
  - **Solo escribe vínculos** [x]: los huérfanos entran únicamente en `plan.vinculos`. Mi prueba lo confirma:
    documentos y contratos, sin tocar.
  - **Dentro de la transacción** [x]: mismo plan y misma conexión; el dry-run acaba en ROLLBACK sin cambios de
    datos.
  - **Idempotente** [x]: un huérfano enlazado deja de serlo. Los no enlazables se cuentan y listan en cada pasada,
    pero no impiden que el plan salga vacío.
  - **`--restaurar` lo deshace** [x]: en mi prueba quitó `dO → 2`.
  - **Control (6)** [x]: quedan sin su contrato exactamente los no vinculables. El huérfano de otro proveedor
    (`dZ`) no se enlaza: se lista como «sin canónico», con documento y código y sin importes.
  - **Ficha de sv4** [x]: `test_f141_h4_el_huerfano_enlazado_por_la_migracion_ve_su_contrato` y
    `test_f115_r12_contrato_compartido_sin_vinculo_ni_copia_ya_no_se_ve`, antes y después del enlace.
  - **Enmienda de la spec** [x]: R25, R29 (controles 5 y 6) y `design.md` §6, dentro de los topes (149/150 y
    250/250).
- **H5 · cerrado** (`55b813a6`): un test parametrizado para (2), (3) y (4), que comprueba ABORTADO, ROLLBACK y la
  BBDD intacta. Los controles van ahora **antes** de los índices únicos: el (4) aborta con su nombre y no con un
  `IntegrityError`.
- **H6 · cerrado** (`3e58445e`): `current.md`, sin el párrafo de `spec_ready` y con T17–T21 y T24 con su orden
  exacta y `--host`; `--host` también en T20 y T24 de `tasks.md`.
- **H7, H9 y H10:** observaciones, sin cambios, como se acordó.
- **H8:** sin cambiar. Con H1, un vínculo del fallback local a una copia no canónica se reapunta al migrar, así
  que deja de ser una vía de pérdida.

### Observaciones nuevas (BAJA, no bloquean)

- **O1 · El `--dry-run` sobre SQLite deja las tablas `f141_respaldo_*`.**
  - Comprobado: tras el dry-run, `--recuentos` las lista y el `--aplicar` siguiente aborta con «ya hay tablas
    f141_respaldo_*».
  - Causa: pysqlite no abre transacción con un `CREATE TABLE` (solo con DML), así que el DDL se confirma solo.
  - En PostgreSQL el DDL es transaccional y el ROLLBACK lo deshace: no afecta a producción.
  - Ningún test puede probar que el dry-run no deja respaldo. **En T17**, tras el `--dry-run`, comprobar que
    `--recuentos` dice «ninguna tabla f141_respaldo_*».
- **O2 · `design.md` §6 numera los pasos 0, 2, 3…:** falta el 1 (se fundió con el 0). Cosmético.
- **O3 · La ventana T18–T20 sigue siendo la de H7:** con H1 y H4 resueltos, la migración la cierra sin pérdidas.

### Checkpoints (pasada 2)

- C1 [x]: el único rojo es el test exento, por tiempo, y pasa aparte; la raíz sin él da el resultado de arriba.
  Los ficheros base existen.
- C2 [x]: `current.md` limpio; una sola feature activa en la rama (F-136 en `blocked`, que **el líder revierte al
  integrar**).
- C3 [x]: el delta no cambia la arquitectura. `unificacion_contratos` sigue puro (importa comun, una librería).
  Primera línea con la ruta, sin `print` de depuración, sin secretos.
- C3 bis y C3 ter: N/A, con el mismo motivo que en la pasada 1.
- C3 quater [x]: el delta no cambia nada del ecosistema (`azure-apps` `4080d73` sigue valiendo).
- C4 [x]: trazabilidad de R1–R33, y 18 tests nuevos (`test_f141_h1/h2/h4/h5_*`) para lo nuevo de R25 y R29. Las
  MANUAL están en `current.md`; SQLite, con claves ajenas.
- C4 bis:
  - nivel [x];
  - RED [x]: trazas por hallazgo en «Corrección tras review 1» (H1: 4 de 5 en rojo; H4: 8 de 10; H5: el
    `IntegrityError`);
  - cobertura [x], 92,9 %;
  - «Evidencias» [x], salvo la fila de mutación;
  - **mutación, RM1–RM7 y supervivientes: pendientes de la pasada de evidencias** (T16). RM7 sobre R19 (validar
    antes de escribir): las escrituras de sv4 hacen un único commit al final, así que bajar la guarda cae dentro de
    la misma transacción. Lo mira la pasada de evidencias;
  - capa e2e: N/A.
- C5 [x]: un commit por hallazgo; T9–T12 en uno (desviación 6, aceptada).

### Cambios requeridos

Ninguno. Lo siguiente es la pasada de campaña (T16: `python -m harness.mutacion --feature F-141`, con cero
supervivientes sin justificar) y después la pasada de evidencias.
