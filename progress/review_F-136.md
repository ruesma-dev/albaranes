<!-- progress/review_F-136.md -->
Revisión completa (pasada 1) de `dev...HEAD` = `3e43d9e2..63b72456`

# F-136 · Review

**Veredicto: APPROVED**

**Nivel de rigor:** `estandar`, declarado en la ficha (`harness/features.json`). Exige fase RED en los
requisitos centrales y cobertura de las líneas cambiadas ≥ umbral. La mutación y la capa e2e son
informativas (`harness/rigor.json`: `informativas = [mutacion, e2e]`). La rama no toca
`harness/rigor.local.json`. `sdd=false`: se revisa contra los criterios R1–R6 de la ficha.

## Lo que he verificado yo

- **`ARNES_SIN_CACHE=1 bash harness/init.sh`** en el worktree, sobre `63b72456`: **exit 0, «ENTORNO LISTO»**. Sin ninguna línea «(caché: …)». Raíz 3741 passed + 46 skipped (36 min), sv1 514, sv2 586, sv3 1608, sv4 2562, sv5 149, sv6 706, **sv9 1220**, comun 1489 (+5 skipped), 0 fallos. Avisos previos que no bloquean: ruff 1532, features `blocked`, `[ADAPTAR]` de F-034/F-035, `ruesma_comun` importado del árbol principal (la rama no toca comun).
- **La SQL nueva** (`sigrid_api_alta_client.py:77-81`):
  - Es `SQL_BUSCAR_ALBARANES` + `AND (CASE WHEN ISNULL(d.fecdoc, 0) <> 0 THEN d.fecdoc ELSE ISNULL(c.fec, 0) END) BETWEEN ? AND ?`.
    La base solo encadena `AND` (sin `OR`), así que añadir otro `AND` no cambia la precedencia.
  - Parámetros posicionales en orden: `entcif`, `entref` normalizado, `synckey`, `AAAA0101`, `AAAA1231`
    (`[cif, numero, referencia_externa, anio*10000+101, anio*10000+1231]`). Lo fija
    `test_f136_r1_cliente_con_fecha_filtra_por_el_anio` sobre el cuerpo real que manda el cliente.
  - Tipos: en `azure-apps/sigrid_tablas.md` (solo lectura), `dca.fecdoc` «Fecha del documento, Entero tipo
    fecha» (tabla `dca`, «Albarán de compra») y `con.fec` «Fecha alta, Entero tipo fecha». Las dos ramas del
    `CASE` son enteros `AAAAMMDD`; el `BETWEEN` entre enteros es correcto y no depende de `/ 10000`.
  - `CASE WHEN` ya se usa en otra consulta de sv9 por `sql/read` (`:94`), y la consulta sigue empezando por
    `SELECT` (prefijos permitidos de sigrid-api).
  - **Semántica ejecutada** en sqlite (script en mi scratchpad, `ISNULL`→`IFNULL`, la constante importada tal
    cual): con 8 filas y año 2026 casan exactamente `fecdoc` 2026, `fecdoc` 0 o NULL con `con.fec` 2026, y los
    bordes 0101 y 1231. No casan: otro año, `fecdoc` 2025 con `con.fec` 2026 (manda `fecdoc`), sin ninguna
    fecha, y la nuestra por `synckey`.
- **Sin fecha válida** (`None`, 0, mes 13, 30 de febrero, no 8 dígitos, `bool`): `anio_natural` da `None` y el
  cliente manda la SQL y los 3 parámetros de siempre (tests parametrizados). En la práctica
  `PeticionAlbaran.fecha_albaran` es siempre un `int` validado (`validador_alta.py:455`).
- **R4 y la doble alta.** `reclamacion._decidir`: `ya_en_sigrid` + `accion=alta` ⇒ `PROCESAR`. Recorrí el
  camino real:
  - `SqlAltaRepository.reclamar` usa el mismo `decidir` bajo el `FOR UPDATE` y `SQL_UPSERT_EN_CURSO` no
    filtra por estado: el doble `RepoFalso.reclamar` hace lo mismo (no esconde una condición del real).
  - Dos mensajes a la vez: el primero deja `en_curso` y el segundo cae en «en_curso sin pasar la Espera»
    ⇒ ignorar. No hay carrera nueva.
  - La petición se rehace (`_peticion_retomada` solo reutiliza la de un `incierto`) y vuelve a pasar por el
    paso 2: **un `ya_en_sigrid` del mismo año vuelve a `ya_en_sigrid`** sin llegar a la previa
    (`test_f136_r4_ya_en_sigrid_del_mismo_anio_vuelve_a_ya_en_sigrid`, operaciones = `["buscar_albaranes"]`).
    Solo llega a registrar si la búsqueda con filtro de año sale vacía, que es exactamente la regla R1/R2.
  - `verificar_anulacion` sobre `ya_en_sigrid` sigue ignorándose; R6 sigue mandando (tests).
  - `ESTADOS_ALTA_REPETIBLES` de comun no cambia (la rama no toca `services/albaranes-comun/`) y un test lo fija.
  - En sv4 solo publica `accion=alta` el paso a aprobado, «Solicitar alta» (solo repetibles) y «Reintentar
    adjunto» (solo `registrado`): no hay ningún barrido que relance `ya_en_sigrid` en bucle.
- **El doble de tests.** `SigridFalso.buscar_albaranes` acepta `fecha_albaran=None` con la misma firma que el
  puerto y el cliente (únicas tres definiciones del árbol). Filtra por `fec // 10000`, una simplificación del
  `CASE` que solo usan los tests de servicio. La SQL real la cubren aparte los tests del cliente (texto exacto y
  parámetros con `httpx.MockTransport`) y mi prueba en sqlite. El doble no oculta nada del flujo; lo único que
  ningún test unitario puede ver es el SQL Server real (ver O1).
- **Junctions.** `.venv` y `services/albaranes-front/.venv` del worktree son `<JUNCTION>` al árbol principal,
  ignoradas por `.gitignore` (`git status --ignored` = `!!`), fuera de `git ls-files` y de ningún commit de la
  rama. Al retirar el worktree, quitarlas antes con `cmd /c rmdir`.
- **R5.** `git diff --stat dev...HEAD`: solo `services/albaranes-alta-sigrid/` (8 ficheros + `sv9.md`) y
  `progress/impl_F-136.md`. `dev` no ha tocado `services/` desde el punto de rama `3e43d9e2`.

## Checkpoints

**C1** [x] `init.sh` sin caché, exit 0 (arriba). [x] Ficheros base presentes.

**C2** [x] Una sola feature activa (F-136; F-128 pasó a `blocked`). [x] Se cogió por urgencia, comprometida por
el humano (prioridad 1). [x] Rama `feature/F-136-hotfix-duplicado-mismo-anio`. [x] `current.md` abre con F-136
(arrastra historial de sesiones previas, preexistente en `dev`, no lo toca esta rama). N/A `history.md`: no se
cierra nada todavía.

**C3** [x] Hexagonal: `anio_natural` es dominio puro; el SQL vive en `infrastructure/`; el servicio solo pasa la
fecha al puerto. [x] Primera línea con ruta en los ficheros nuevos. [x] Sin `print`, TODO, secretos ni
dependencias nuevas; CIF de tests inventados. [x] Las tres trampas: no toca merge/raw, schema ni importes.

**C3 bis** N/A: no toca `docs/referencia/`. **C3 ter** N/A: no atribuye afirmaciones a personas.

**C3 quater** N/A: sin spec; sv9 sigue consumiendo `POST /api/sql/read` sobre las mismas tablas `con`/`dca`, sin
endpoint, tabla, variable ni base nuevos. Ver O3 sobre una frase de `azure-apps/albaranes.md`.

**C4** [x] Cada criterio tiene test trazable (tabla abajo) y pasa. [x] Sin red ni BBDD (`MockTransport` y dobles).
[x] MANUAL: en `current.md` consta el relanzamiento de los 30 con Desaprobar y Aprobar tras desplegar sv9, y en
`impl_F-136.md` la comprobación en la ficha (ver O2). [x] Dobles contra el original: firma del doble = puerto =
cliente; `test_f053_modelos` fija los abstractos del puerto; este repositorio no tiene puerta automática de dobles, así que lo crucé yo con `inspect` entre `SigridAltaPort`, `SigridApiAltaClient` y `SigridFalso`: los mismos parámetros en los 7 métodos (solo faltan anotaciones en el doble), y del doble solo sobran `commits`/`operaciones`, ayudantes de test que la producción no invoca.

**C4 bis**
- [x] Nivel `estandar` declarado.
- [x] Fase RED: salida real pegada para T1 (9 failed: SQL, kwarg desconocido, fecha no pasada, R2 y R3) y T2
  (7 failed: `IGNORAR is PROCESAR`, punta a punta). Los que pasaban en RED son las guardas de «lo que no cambia».
- [x] Cobertura: `PUERTA COBERTURA: 100.0% de 20 líneas cambiadas cubiertas (20/20, umbral 80%)`.
- N/A por nivel: totales de mutación, reejecución, coste por mutante, RM1, RM2, RM5, RM6, campaña manual y
  análisis de supervivientes. En `estandar` la mutación es informativa y la lanza el líder tras este APPROVED.
  Hoy no hay `progress/mutacion_F-136.md`: queda como observación, no bloquea.
- [x] «Evidencias» con tests, cobertura, mutación («no lanzada: la lanza el líder») y tiempos, más la capa e2e.
- N/A capa e2e: `CAPA E2E: N/A` en `init.sh`; sin UI ni cambio en sv4.

**C4 ter** N/A: `PUERTA RUTAS SENSIBLES [evals]: N/A` (no toca prompts, schemas de IA ni clientes LLM).

**C5** N/A `tasks.md` (`sdd=false`); los commits llevan `F-136 Tn: …`, uno por tarea. [x] Sin ficheros
temporales en la rama. [x] `features.json` dice `in_progress`: el líder la pasa a `in_review`/`human_review`.

## Cobertura de criterios

| Criterio | Tests |
|---|---|
| R1 | `test_f136_r1_anio_natural_*`, `test_f136_r1_sql_con_filtro_de_anio_exacta`, `test_f136_r1_cliente_con_fecha_filtra_por_el_anio`, `test_f136_r1_cliente_sin_fecha_valida_busca_como_antes[None/0/20261399]`, `…_sin_argumento_de_fecha_…`, `test_f136_r1_el_servicio_pasa_la_fecha_del_albaran` |
| R2 | `test_f136_r2_mismo_numero_de_otro_anio_sigue_a_la_previa[simulacion/real]` |
| R3 | `test_f136_r3_mismo_numero_del_mismo_anio_sigue_en_ya_en_sigrid` |
| R4 | `test_f136_r4_*` (decidir con 4 Esperas, comun intacto, R6, verificar anulación, punta a punta de otro año y del mismo año), `test_f053_r7_decidir_ya_en_sigrid_se_procesa_desde_f136` |
| R5 | `git diff --stat`; `test_f136_r4_ya_en_sigrid_sigue_sin_ser_repetible_en_comun` |
| R6 | suites sin red ni BBDD; `init.sh` en verde |

## Cambios requeridos

Ninguno.

## Observaciones (no bloquean)

- **O1 · Riesgo de doble alta en el cambio de año, inherente a R1.** `con.fec` es la fecha de **alta** en Sigrid,
  no la del albarán (`sigrid_tablas.md`; `azure-apps/sigrid_conocimiento/modelo.yaml`: «`con.fec` es el día del
  alta», y en facturas difiere de `fecdoc` en dos de cada tres). Un albarán de finales de diciembre metido a mano
  en enero **sin `fecdoc`** cae en el año siguiente: la búsqueda no lo ve y sv9 lo registraría otra vez. Pasa
  igual con un `fecdoc` mal tecleado. Es lo que pide R1 (decisión del humano), y estamos a 10 de diciembre:
  conviene que el humano lo sepa antes de relanzar los 30, y que F-135 (aviso con «confirmar») lo cubra. Una
  lectura que lo dimensiona, si el humano la quiere: cuántos `dca` de `tip` 14 tienen `fecdoc` = 0.
- **O2 · MANUAL.** Al pasar a `human_review`, que `current.md` lleve el comando exacto del despliegue
  (`.\infra\deploy.ps1 -Only sv9`, que lo lanza el humano; el script enseña antes `ALTA_SIGRID_COMMIT`) y la comprobación de uno de los 30 en la ficha, como en
  `impl_F-136.md`. No se probó contra el SQL Server real: lo primero que lo hará es ese relanzamiento.
- **O3 · `azure-apps/albaranes.md`** (líneas 463 y 785) describe la búsqueda «por CIF + número». Con F-136 es
  «CIF + número del mismo año». No cambia el contrato, pero la próxima feature que toque ese documento (F-135)
  debería ajustarlo.
- **O4 · Docstring de sv4 desfasado.** `albaranes-front/domain/services/alta_sigrid.py:113-115` dice que sv9
  ignora la aprobación nueva de un `ya_en_sigrid` (F-053 R7). Ya no es cierto. Efecto: tras reaprobar, la ficha
  enseña el «Ya estaba en Sigrid» viejo hasta que sv9 reclama la fila (entonces `approved_at_utc` es el nuevo y
  la fase pasa a «en curso»). R5 prohíbe tocar sv4 aquí; apuntarlo para F-135.
