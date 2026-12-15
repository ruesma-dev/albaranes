# F-141 · Revisión del reviewer (pasada principal)

Revisión completa (pasada 1) · rama `feature/F-141-traer-lineas-contrato`, HEAD `94600356`, `git diff dev...HEAD`.

**Veredicto: RECHAZADO (CHANGES_REQUESTED).** El código de la fase 1 (sv3, sv4, sv5 y comun) está bien.
El script de migración puede **perder vínculos de documentos sin avisar** (H1, reproducido). Sus controles
no lo ven, `--restaurar` no lo arregla y los tests no lo cazan porque SQLite corre sin claves foráneas (H3).

**Nivel de rigor:** `critico`, declarado en `features.json` (disparadores 1 y 2 de `design.md`). Exige fase RED,
cobertura ≥ 90 % de las líneas cambiadas y mutación exigida (uno por línea, el 60 % de los candidatos, entre 100 y 300),
con cero supervivientes sin justificar. La e2e es informativa.

## `init.sh`

`PYTHONPATH=…/albaranes-comun ARNES_SIN_CACHE=1 bash harness/init.sh`: **[KO]**. La suite raíz paró con `-x` tras
4 h 36 min (el líder la midió en 47 min: la máquina estaba muy cargada): 1 failed, 3373 passed y 41 skipped.
El fallo fue `tests/test_init_sh_estados.py::test_f042_r5_features_json_viejo_es_valido_sin_avisos_nuevos[python]`
por `TimeoutExpired` (60 s) de `bash seccion.sh`. **Lanzado aparte pasa** (3 passed y 1 skipped, en 98 s). Es un
fallo por tiempo del portero, no de F-141, aunque no es el test exento que nombró el líder. Como init para en ese
rojo, las suites de los servicios y las puertas (cobertura, tamaño) **no corrieron en mi pasada**. He ejecutado
aparte los `test_f141_*` de comun (7), sv3 (57), sv5 (5) y sv4 (38), todos en verde. La cobertura del 91,9 % la
tomo del informe del implementer, sin verla yo. **Para aprobar, la próxima pasada necesita un init entero en verde.**

## Hallazgos

**H1 · ALTA · El script borra en silencio los vínculos previos a una copia que no es la canónica.**
`planificar` (`domain/services/unificacion_contratos.py:123-130`) solo crea vínculos para las cabeceras que tienen
`document_id`. Los `vinculos_existentes` solo le sirven para no repetir ninguno, así que nunca los reapunta.
`_aplicar_plan` (`unificar_contratos_f141.py:255`) borra las copias. En PostgreSQL, el `ON DELETE CASCADE` de
`albaran_documento_contratos.contrato_id` se lleva con ellas los vínculos que la fase 1 ya había creado hacia
esas copias. El control (3) (`:278`) solo revisa los documentos que tienen copias. El respaldo
(`RESPALDO_VINCULOS`, `:223`) solo guarda los vínculos nuevos, así que `--restaurar` tampoco los repone.
Reproducido en SQLite con `PRAGMA foreign_keys=ON` (copia 1 de `dA`, copia 2 de `dB` canónica, vínculo de la fase 1
`dX → 1`): «Controles de R29: OK», `COMMIT`, y quedan `dA → 2` y `dB → 2`, **sin `dX`**. En producción habrá
vínculos de la fase 1 (la migración va al menos un día después de T18) y pueden apuntar a una copia no canónica
por tres vías: el resolvedor compara la identidad literal y el plan la normaliza; réplicas viejas durante el
despliegue escalonado; el fallback local de sv4 (H8). El documento se queda sin contrato (R16; sv5 cae al override).

**H2 · MEDIA · El script bloquea la tabla de vínculos antes de crearla.** `unificar()` llama a `_bloquear` (`:303`)
antes que a `_ddl` (`:304`), y el `LOCK TABLE` (`:177-180`) incluye `albaran_documento_contratos`. En una BBDD que
aún no tiene esa tabla, PostgreSQL da «relation … does not exist» y hace ROLLBACK. Es el caso de T17: la copia
local se saca antes de T18 y el informe no pide arrancar sv3 antes. Así, `_ddl` no cumple su función. No hay
riesgo para los datos (ROLLBACK), pero T17 fallará tal como está escrita.

**H3 · MEDIA · Los tests del script no ejercitan las cascadas de PostgreSQL.** `tests/f141_bbdd.py:motor()` crea el
SQLite sin `PRAGMA foreign_keys=ON`. Ni el CASCADE de los vínculos (H1) ni el `SET NULL` de
`matched_contrato_line_id` al borrar líneas se prueban. Precisamente el control (1) de R29 existe para eso.

**H4 · MEDIA · Los documentos sin copia propia ni vínculo pierden su contrato en la ficha, y la migración no los
recupera.** Al quitar el «Fix jun 2026» (decidido en la spec), un documento de la época de la cabecera compartida
deja de ver su contrato: tiene `selected_contrato_codigo`, pero su `document_id` lo pisó otro albarán.
`detalle.contratos` sale vacío y aparece R16. R25 solo vincula a los documentos que tienen copias. El cambio de
`test_f115_r12_contrato_compartido_del_mismo_proveedor_se_sigue_viendo` (desviación 4) inserta un vínculo y
deja sin cubrir justo este caso. Nadie ha medido cuántos documentos hay así (`design.md` §1 no lo cuenta).

**H5 · BAJA · Solo el control (1) de R29 tiene un test que lo haga fallar.** El (2), el (3) y el (4) no, y la
campaña de `critico` los dejaría como supervivientes.

**H6 · BAJA · El papeleo no cuadra con el estado de la feature.**
- `progress/current.md` conserva el párrafo «F-141 · `spec_ready`, spec REHECHA… Pendiente de que decida D3–D5…»,
  que contradice `in_progress` (C2).
- Las verificaciones MANUAL no están en `current.md` con su comando exacto (C4); solo constan en `impl_F-141.md`.
- La orden de T20 en `tasks.md` no lleva `--host`, y el script la rechaza con el código 2.

Observaciones (BAJA, no bloquean):
- **H7 · matiz 11, confirmado: transitorio y coherente.** Antes de migrar, si la copia propia de D tiene un `id`
  mayor que la que elige el resolvedor, «Guardar y volver a buscar» actualiza la otra copia y comun (`MAX(id)`)
  sigue leyendo la de D: D no ve líneas nuevas ni bajas hasta la migración. sv4 y sv5 leen con la misma función
  y las copias no difieren en precio. Conviene poco tiempo entre T18 y T20.
- **H8 · desviación 7:** el fallback local elige con `MAX(id)`, no con el orden de sv3, y puede vincular a una copia
  no canónica (una vía de H1). Solo afecta a local; «solo vincular» es correcto.
- **H9 ·** `contrato_del_documento` no filtra por CIF ni obra: con dos contratos del mismo código y el ajeno con
  mayor `id`, R17/R19 ocultan o rechazan las líneas válidas. Es raro (códigos repetidos anteriores a 2025) y
  cumple R10.
- **H10 · preexistente:** al borrar o reingresar, las copias se borran aunque filas de OTROS documentos apunten a
  sus líneas (sv5 viejo valoraba con la copia de cualquiera), y esas filas quedan en `SET NULL`. `dev` es peor;
  el riesgo dura hasta la migración.

## Respuestas a lo que pidió el líder

1. **Script**: transacción única [x]; controles de R29 con ROLLBACK [x], incompletos (H1, H5); respaldo y
   `--restaurar` [x], salvo los vínculos previos (H1); `--dry-run` sin escrituras [x] (DDL transaccional en PG);
   idempotencia [x]; filas casadas solo reapuntadas, precio e importe intactos [x]; sin servidor ni secretos [x]
   (barrido del diff: ni IPs, ni cadenas de conexión, ni claves); excepción de sv6 en `sv6.md` [x].
2. **Compatibilidad**: comun lee vínculos ∪ copias, antes y después [x]; sv5 y sv4 viejos buscan por código
   (`design.md` §7); volver atrás tras migrar exige `--restaurar` (documentado). Matiz 11: H7.
3. **Desviaciones**: la 4, correcta salvo f115 r12, que esconde H4; la 6, desvío de proceso sin regresión; la 7,
   correcta en producción (solo local), con H8.
4. **sv5**: R21 [x] (respaldo con `contrato_es_del_albaran`) y R22 [x] (`baja_en_sigrid_utc IS NULL`), con RED.
5. **F-136 → `blocked`**: solo en esta rama [x] (en `dev`, `human_review`). **El líder la devuelve al integrar.**

## Checkpoints

- C1 [ ] `ARNES_SIN_CACHE=1 init.sh` en rojo por un timeout ajeno a F-141 (pasa aparte), pero no he visto un
  exit 0. Los ficheros base existen [x].
- C2 [ ] por H6: `current.md` tiene un párrafo obsoleto. Una sola activa en la rama [x] (con F-136 en `blocked`);
  la rama es la correcta [x].
- C3 [x] Hexagonal: `lineas_contrato` y `unificacion_contratos`, en domain, sin E/S; el script, en `scripts/`. Ruta
  en la primera línea de los 13 ficheros nuevos; sin `print` de depuración (el script imprime a propósito, por
  `escribir`); sin dependencias nuevas. Trampa (2): sv4 y sv3 llevan los dos el DDL de la tabla de vínculos y de
  `baja_en_sigrid_utc`, y sv5 filtra las bajas.
- C3 bis N/A (no toca `docs/referencia/`). C3 ter N/A (las decisiones atribuidas están en la spec, con fecha, y
  no las he revisado de nuevo).
- C3 quater [x] `azure-apps` `4080d73`: solo `albaranes.md`, commit aparte, sin push (`main` va 10 por delante de
  `origin`), y coincide con `design.md` §12.
- C4 [ ] Hay trazabilidad R1–R33 (96 tests `test_f141_*`): R13 con R12, R29 con R24/R27, y R34 caracterizado con
  `test_f078_relleno` y `test_f106_reaplicar` (sv6), como pide `design.md` §10. R35 y R36 son de la fase 3 y
  MANUAL: N/A en esta entrega. El `[ ]` es por H3/H5 (tests del script que no ven las cascadas) y por H6 (MANUAL
  fuera de `current.md`). Unit tests sin red ni BBDD [x]. Los dobles de sv3 se adaptaron a la firma nueva [x].
- C4 bis: nivel [x]. RED [x] (trazas reales de R3, R4, R6, R7, R8, R12, R16, R18–R22 y R32). Cobertura: el
  informe dice `[OK]` 91,9 %, pero no la he visto en mi init (ver arriba): se comprueba en la próxima pasada. «Evidencias» [x], salvo la fila de mutación. **Mutación, RM1–RM7 y supervivientes: pendiente de la pasada
  de evidencias** (T16 sin lanzar, por diseño del flujo). Capa e2e: N/A (`CAPA E2E: N/A`, ningún servicio la
  declara).
- C5 [x] T1–T15 y T25 en `[x]`, con un commit `F-141 Tn:` cada una, salvo T9–T12 (desviación 6).

## Cambios requeridos

1. **(H1)** En `planificar`, reapuntar al canónico todo vínculo existente cuyo `contrato_id` se vaya a borrar
   (añadir `(doc, canónica)` a `plan.vinculos`). En el script, respaldar `albaran_documento_contratos` entera antes
   del paso 4 y que `--restaurar` la reponga. Añadir el control (5) de R29: «todo documento con vínculo antes
   tiene después vínculo a la canónica de cada contrato que tenía». Añadir un test con un vínculo de la fase 1 a
   una copia que no es la canónica.
2. **(H3)** Activar `PRAGMA foreign_keys=ON` en `services/albaranes-persistencia/tests/f141_bbdd.py:motor()`, o en
   el motor de `test_f141_unificacion.py`, para que los tests vean el CASCADE y el `SET NULL` de PostgreSQL.
3. **(H2)** En `unificar()` y en `restaurar()`, ejecutar el DDL de `_ddl` antes de `_bloquear`, o bloquear solo
   las tablas que existen. Opcionalmente, que la orden de T17 diga cómo se obtiene la copia.
4. **(H4)** `--dry-run` y `--recuentos` deben contar «documentos con `selected_contrato_codigo` sin contrato del
   documento con ese código», sin precios. Consultar al humano si la migración también vincula a esos documentos
   (por código, CIF y obra, con el canónico de su identidad) o si se acepta que pierdan la lista de contratos
   hasta que se vuelva a buscar.
5. **(H5)** Un test que haga fallar cada uno de los controles (2), (3) y (4) de R29, y que acabe en ROLLBACK sin
   cambios.
6. **(H6)** Borrar el párrafo obsoleto de F-141 en `progress/current.md` y listar allí las verificaciones MANUAL
   (T17–T21, T24) con su orden exacta, `--host` incluido. Alinear la T20 de `tasks.md` con el `--host`.


## Propuesta de automejora (no aplicada)

`CHECKPOINTS.md` C4 (monorepo): «un test sobre SQLite que dependa de CASCADE/`SET NULL` activa
`PRAGMA foreign_keys=ON`»; sin él, SQLite da en verde lo que PostgreSQL rompe (H1).
