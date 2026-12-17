# F-141 · Revisión del reviewer

Revisión de evidencias desde 3bba5454 · HEAD `d91f2cf4` · `git diff 3bba5454..HEAD` (4 commits).

## Pasada de evidencias · Veredicto: APROBADO (con una condición para `done`, abajo)

**Historial.** Pasada 1: RECHAZADO, H1–H6. Pasada 2 (`8653c5ed`, commit `3bba5454`): APROBADO en la
pasada principal, con H1–H6 cerrados y comprobados por reproducción (ver el historial git de este fichero).

**Nivel de rigor:** `critico`. Exige mutación (uno por línea, el 60 % de los candidatos dentro de [100, 300],
semilla `20261030`) y cero supervivientes sin justificar; la e2e es informativa.

### El delta

En `services/` el delta **solo toca tests**: `git diff --stat 1e848949..HEAD -- services` lista únicamente
`tests/`. Ni una línea de producción cambió desde el SHA medido. El resto es papeleo: el informe, el inventario de
F-039, la numeración de `design.md` §6 (O2, cerrado) y el informe de mutación.

- **O1, cerrado.** `tests/f141_bbdd.py` aplica la receta de SQLAlchemy para un DDL transaccional en SQLite
  (`isolation_level=None` y `BEGIN` explícito), y `test_f141_o1_dry_run_no_deja_respaldo` comprueba que tras el
  dry-run `--recuentos` dice «ninguna tabla f141_respaldo_*» y que `--aplicar` funciona después.

### `init.sh` (`PYTHONPATH=…/albaranes-comun ARNES_SIN_CACHE=1 bash harness/init.sh`)

**EXIT=0, todo en verde y sin caché**, sin rojos de tiempo esta vez: raíz 3751 passed (46 skipped), sv1 514, sv2 586,
sv3 1709, sv4 2611, sv5 155, sv6 706, sv9 1219, comun 1497. COBERTURA [OK] 96,3 % (651/676); TAMAÑO [OK]; CAPA E2E N/A.

### Campaña de mutación (`progress/mutacion_F-141.md`, 4 workers)

- **Recálculo independiente** (`harness.alcance` + `generar_mutantes` + `seleccionar`, cálculo puro;
  `scratchpad/f141/recalculo.py`):
  - 16 ficheros, 1873 líneas en alcance y **299 mutantes**, con el mismo reparto por fichero que el informe;
  - **204 candidatos** uno por línea, tope ceil(0,6 × 204) = **123**, semilla `20261030`, nivel `critico`;
  - **123 elegidos**: coincide en todo.
- **Muestreo de supervivientes:** los nº 13, 28, 30 y 32 salen en mi muestra, con el mismo operador y texto.
- **Ficheros sin mutantes:** los dos `__init__.py` de comun, uno con la cadena de versión y otro con imports.
  - Prueba de control: `generar_mutantes` sin exclusión de alcance da 0 en los dos y 6 en `del_documento.py`, así
    que el generador funciona y el cero es legítimo.
  - Sus declaraciones están completas, sin `PENDIENTE`.
- **Campaña no reejecutada:** el informe declara 96,5 min (5791,7 s), por encima de 60 s. Basta el recálculo puro
  más RM1–RM7.
- **Validez:** sin «⚠ CAMPAÑA NO VÁLIDA»; «Sin veredicto (base rota)» = 0; línea base medida por servicio y
  worker; 0 timeouts y 0 indeterminados. El JSON (sin versionar, `progress/mutacion_F-141.json`) da `fiable: true`,
  SHA `1e848949…`, y 85 muertos y 38 supervivientes, igual que el informe.
- **Coste por mutante:** 5791,7 × 4 / 123 = **188 s**, muy por encima de 1 s y del orden de las líneas base
  (57–397 s).

### RM1–RM7

- **RM1** [x]: SHA medido `1e8489494591…`. Desde él solo han cambiado tests y papeleo (ver «El delta»), así que el
  alcance medido es el revisado.
- **RM2** [x]: 123 × 47,1 = 5793 s ≈ 5791,7 s. Con 4 workers, media × W = 188 s frente a líneas base de 57–397 s:
  coherente, sin saltos de orden de magnitud.
- **RM3** [x]: no he visto ningún equivalente muerto. He mirado en el JSON los muertos de tipo `String(n)`,
  `nullable`, `frozen` y `sys.path`. Los dos `nullable` muertos de `orm_contrato_models.py` (las líneas 140 y 185)
  cambian el esquema de forma observable: `test_f141_ddl` ya afirmaba en `1e848949`
  `columnas["vinculado_at_utc"]["nullable"] is False`, y un `NOT NULL` en `baja_en_sigrid_utc` rompe los INSERT
  sin baja.
- **RM4:** no ha hecho falta. Ningún veredicto concreto me dejaba dudas.
- **RM5** [x]: hay un solo equivalente, el nº 28 (`sys.path.insert(0 → 1)` en `unificar_contratos_f141.py:48`).
  Lo reproduje en una copia del scratchpad (`scratchpad/f141/rm5/`, original y mutado):
  - con `PYTHONPATH` = sv4 (que también tiene `domain`) + comun, los dos cargan
    `domain.services.unificacion_contratos` desde la copia de sv3, y `--help` termina con código 0 en los dos;
  - `scripts/` no contiene `domain`, `infrastructure` ni `application`. Es **equivalente**.
- **RM6** [x]: no se quitó ninguna guarda. Las 37 muertes vienen de tests nuevos, sin tocar producción.
- **RM7** [x], mutación de orden aplicada a mano en una copia de sv4 (`scratchpad/f141/rm7_mutar.py`). R19
  pide validar antes de escribir, y la puerta solo precede a un colaborador: la BBDD, en una transacción.
  - La mutación baja la puerta en `add_valuation_lines_from_contrato` por debajo de las escrituras y del
    `commit`: escribe las líneas válidas, confirma y lanza el rechazo después.
  - Con ella, `tests/test_f141_lineas_contrato.py` sale **3 failed, 32 passed**: caen los 3 casos de
    `test_f141_r19_una_linea_que_no_vale_rechaza_todas` (`filas(motor) == antes`).
  - Los tests de la propia feature ven ese orden. No hay colaborador externo (ERP, cola).

### Supervivientes (38): 37 muertos con tests nuevos y 1 equivalente

Los 38 traen análisis completo: por qué sobrevivía, su reproducción a mano con la suite entera sin el test nuevo
(en verde) y con el test nuevo (código 1), y su decisión. Los tests nuevos prueban **conducta**:

- **Script de migración:**
  - el control (3) exige vínculo también con un `document_id` vacío;
  - los controles (2) y (5) limitan su lista a 20 ids (el mensaje del ABORTADO);
  - sobre lo ya unificado, solo `--aplicar` confirma los índices (el dry-run hace ROLLBACK, comprobado en
    `sqlite_master`);
  - `--restaurar` sin respaldo aborta con código 1;
  - `main` sin variables de entorno no conecta (código 2);
  - los valores por defecto del motor (5432, `albaranes`, `require`);
  - el `--help`;
  - el arranque como orden desde la raíz.

  Los controles de R29, el respaldo, `--restaurar` y los huérfanos (H1, H4, H5) ya los cubrían los tests de la
  pasada 2. Del script se evaluaron 45 mutantes: 33 muertos y 12 supervivientes (los nº 27–38, resueltos arriba).
- **Comprobado por mí** en una copia de sv3 (`scratchpad/f141/kill/`):
  - sin mutar, `test_f141_mutacion.py` da 23 passed;
  - el nº 30 lo mata `…control_3…` (1 failed);
  - el nº 32 lo mata `…solo_aplicar_confirma_los_indices` (1 failed);
  - el nº 13 lo mata `…un_solo_cambio_basta…` (2 failed);
  - restaurado, vuelve a dar 23 passed.
- **Plan puro:**
  - `vacio` con un solo cambio (nº 13 y 14);
  - otro CIF es otra identidad (nº 15);
  - inmutabilidad de `Cabecera`, `Linea` y `Huerfano`.
- **sv3:** el resumen del log de `upsert_contratos` (contadores); los ids 0 como contrato válido; el aviso de rutas
  con su columna; el DDL de PostgreSQL de la tabla de vínculos (`String(64)`, `NOT NULL`).
- **sv4:**
  - R32 sin datos no avisa;
  - `Pedida` es inmutable;
  - R14 pinta el 0;
  - el ORM de sv4 es igual al DDL de sv3;
  - el contrato 0 ofrece sus líneas;
  - el fallback local, por identidad o creando el contrato sin documento;
  - el PDF es el del contrato del documento.

  sv5 y comun: el contrato 0 no cae al respaldo y cuenta como del documento.
- **Nota (BAJA, no bloquea):** 7 de las 37 muertes son por ids iguales a 0, que en PostgreSQL (`SERIAL` desde 1)
  nunca existen. Son tests de la semántica `is None`, correctos, pero de poco valor; no hacía falta matarlos así.

### Checkpoints de C4 bis (los de esta pasada)

- Mutación [x]: informe de la herramienta, con los totales verificados por recálculo.
- Supervivientes reproducidos a mano [x]: los reprodujo el implementer y yo comprobé 3 muertes.
- Muertos comprobados [x]: campaña de más de 60 s, recálculo puro, y dicho aquí.
- Coste por mutante [x]: 188 s.
- Sin cabecera de campaña no válida [x].
- RM1, RM2, RM5 y RM6 [x].
- Análisis completos [x].
- Sin podados [x]: la selección de tests estaba apagada.
- «Evidencias» del implementer, con los workers [x].
- Capa e2e: N/A (`CAPA E2E: N/A`).
- **Supervivientes en `critico`:** queda un equivalente con su demostración y verificado por mí (RM5).
  **Condición:** la **aceptación escrita del humano** del nº 28 tiene que constar en `progress/` antes de pasar
  F-141 a `done` (CHECKPOINTS C4 bis: «justificación escrita aceptada por el humano»). El reviewer no puede darla
  por él.

### Para el líder

1. Conseguir y anotar la aceptación del humano del mutante 28 (equivalente).
2. Al integrar, devolver F-136 de `blocked` a `human_review`.
3. Decidir si `progress/mutacion_F-141.json` (sin versionar) entra en el commit o se borra.
4. Quedan las MANUAL T17–T21 y T24 (`progress/current.md`) y la fase 3 (T22, T23, T26, T27).
