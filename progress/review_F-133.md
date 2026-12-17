<!-- progress/review_F-133.md -->
# progress/review_F-133.md

Revisión completa (pasada 1, principal) · `git diff dev...HEAD`, HEAD `8afdac3d` (merge-base `1517b460`)

## Veredicto: APROBADO

Con una salvedad escrita sobre C1 (sv1 en rojo por el worktree, no por F-133: ver abajo) y hallazgos H1–H3 bajos que
no bloquean. La mutación (T11, RM1–RM7) queda **pendiente: pasada de evidencias**.

**Nivel de rigor:** `critico` (declarado en `features.json`, D8 = a). Exige fase RED, cobertura ≥ 90 % del nivel,
mutación bloqueante con cero supervivientes en la muestra y RM1–RM7, y las MANUAL con su comando.

## C1 · `bash harness/init.sh` (worktree, 2026-12-17, tal cual) ⇒ exit 1, una sola comprobación

| Suite | Resultado |
|---|---|
| raíz | `3751 passed, 46 skipped` (1:31:38), con cobertura |
| sv1 | **KO**: `test_f048_r39_captura.py::test_f048_r38_la_ruta_por_defecto_la_confirma_git` (ver abajo) |
| sv2 · sv3 · sv4 | 631 · 1821 · `2770 passed` (18:14) |
| sv5 · sv6 · sv9 | 161 · 841 · 1241, en verde |
| comun | init la aprobó **por caché**; relanzada sin caché por mí: `1590 passed, 5 skipped` |

**El rojo de sv1 no es de F-133, y lo he demostrado:**
- F-133 no toca sv1, `evals/` ni `.gitignore` (`git diff dev...HEAD` vacío ahí).
- Causa: en el worktree, `evals/inputs` es una **junction** a `..\albaranes\evals\inputs`. `ruta_ignorada_por_git` hace
  `Path.resolve()`, que la sigue, y `git check-ignore` recibe una ruta de otro árbol:
  `fatal: Invalid path 'C:/Users/pgris/PycharmProjects/albaranes/evals/inputs/correos'` (rc 128 ⇒ `False`).
  Reproducido fuera de pytest con el módulo del worktree. Es determinista, no de carga.
- En el checkout principal (dev) el mismo fichero da `20 passed`. Suite de sv1 en el worktree sin ese test:
  `513 passed, 1 deselected`.
- Aviso de `init.sh`: las suites importan `ruesma_comun` del checkout principal. Sin efecto: comun es igual entre
  `1517b460` y `23dacd7a` y el checkout principal no tiene cambios en comun.

Puertas: `PUERTA COBERTURA` 98,1 % (210/214, umbral 90 % del nivel); `PUERTA TAMAÑO` OK; `PUERTA CARRIL` N/A
(crítico); `CAPA E2E` N/A (ningún servicio la declara y todos los requisitos son `(capa: unit)`); `PUERTA RUTAS
SENSIBLES [evals]` **aviso esperado** (sin `progress/evals_F-133.md`: las lanza el líder con permiso del humano;
exigencia `aviso`, ver C4 ter).

## Checkpoints

- [x] C1. Salvedad: sv1 rojo de entorno, demostrado arriba. comun verde sin caché. Existen los ficheros base.
- [x] C2. Una activa (F-133); rama `feature/F-133-sin-contrato-lineas-a-sigrid`; prioridad 1 comprometida por el
  humano (2026-12-14). `current.md`: ver H3.
- [x] C3. Hexagonal: `partida_para_nueva` y `hay_importe_valorado` en dominio puro de sv4; `sinteticas_sin_contrato`
  puro en application de sv6, sin ciclo (importa de `valuation_builder`, nadie lo importa). Primera línea con ruta en
  los 9 ficheros nuevos; sin `print`, TODO ni secretos; sin dependencias nuevas. Trampas: (1) solo tablas merge;
  (2) sin schema; (3) sintéticas en agregados decidido de forma explícita (R27: a 0 no hacen «valorado»; no cambian
  `total_valorado`; S12 en `UD`, S8 en `min`, sin mezclar unidades con la blanca).
- [x] C3 bis / C3 ter: N/A, sin documentos de fuera ni afirmaciones nuevas atribuidas (las de la spec llevan fecha).
- [x] C3 quater. `azure-apps` `9847547`: solo `albaranes.md` §12, commit aparte, SHA en `impl_F-133.md` §1 y §8; el
  contenido casa con la «Frontera» (design §11). Hoy está en `origin/main` (el push no lo hizo ningún agente según
  el informe; lo habrá hecho el humano). No hice pull ni push.
- [x] C4. 38 requisitos trazados (tabla), todos en verde. Unit tests sin red; SQLite en memoria solo en los de
  caracterización (patrón de F-106). Dobles: el `_Repo` de sv3 y `_PartidasR38` de sv4 imitan métodos que existen
  (`importes_leidos`; `lista`/`consultar` del puerto). MANUAL: ver H3.
- [x] C4 bis (pasada principal):
  - [x] Fase RED con salida real para los centrales (R1, R6, R18, R22, R24, R27, R32/R33/R36/R37, R35, R38).
    Los de caracterización (R7–R17, R21, R28–R31, R34) están declarados así en `tasks.md`.
  - [x] Cobertura: 98,1 %.
  - [x] «Evidencias» con los cuatro números y la fila «Capa e2e» (N/A, justificada).
  - Mutación, RM1–RM7 y supervivientes: **pendiente: pasada de evidencias** (T11).
- [x] C4 ter. Aviso de evals (3 redes deterministas de sv6), exigencia `aviso`. Motivo: es de pago y la lanza el
  líder con permiso del humano. Las reglas nuevas son deterministas y sin IA, con 60 tests regla a regla.
- [x] C5. T0–T10, T12 y T17–T22 `[x]`, con su commit `F-133 Tn:`. T11 va en la pasada de campaña. T13–T15 son
  MANUAL. Worktree limpio. `features.json` = `in_progress` (pasa a `in_review` con el líder). T16, ver H6.

## Lo revisado con atención especial

- **sv6, directa y sintéticas.** `aplica` = `no_contract` con líneas. Línea sin importe: importe nulo, `none`,
  motivo y nunca 0. Sintéticas: importe 0, precio nulo, `no_match`, derivada `nueva_no_match` y `sintetica_sin_contrato`.
  `alinear_sinteticas` corre tras `AsignadorPartidaResiduos.anotar`, así la S12 nunca queda en almacén (F-111).
  Contenedores sin contrato, o cantidad nula con `residuos_sintetica_sin_cantidad`. La extracción de
  `sinteticas_de_codigo` la comparé línea a línea con el método borrado y es idéntica; `_dto_red_codigo` ya no se
  llama como método en ningún sitio.
  Sonda propia en el scratchpad con `HA-25/F/12/XC2/F/P`, horas cruzando medianoche y carga incompleta: salen S1,
  consistencia, fratasado, fibras, árido 12, acelerante (con «SIN HIDROFUGO» negado), 40 min y 2 m³; total intacto.
  Las filas sin importe o sin cantidad siguen la regla de F-143: avisa, no bloquea y no viajan (R28/R29, tests en
  sv4 y la `va_a_sigrid` de sv9).
- **sv3.** `force or _lineas_leidas_safely(...) > 0` tras `codigo or`: con contrato sin líneas no lee (R3); con
  `force`, tampoco. Ante error, `0` y log (R4). `importe_albaran(...).lineas` cuenta también los `None`.
- **sv4.** `#bulk-copy-btn` fuera de `{% if valuation %}` y dentro de `{% if editable %}`; el «+» de las blancas
  ya se pinta sin valoración, así que el JS de siempre sirve. Sin rastro de `data-trae-importes`,
  `motivoNoValorar` ni `puedeValorar`. `valuate` sin el 409. R27 en el modelo, en `sql_valorado_documento` y en el
  listado. R38 en modo `nueva`: la leída va a `codigo_partida_albaran` y la de la lista a la final y a la derivada.
- **sv5.** `contexto_linea` con `_parse_contexto_linea_json` y `model_dump(exclude_none=True)`, igual que el sobre
  con contrato; el JSON crudo sigue viajando.
- **Lo tocado a mano no se pisa.** R15: sin `force` y con valoración, incluida la cabecera `manual`, no se escribe.
  R16, R17 y R34 están caracterizados contra `_reaplicar` real con SQLite: la manual sustituye a su automática, la
  editada sobrevive a revalorar con contrato y la sintética editada se reaplica sobre su pareja.

## Cobertura requisito → test (todos en verde)

| Req | Test(s) |
|---|---|
| R1–R5 | sv3 `test_f133_disparo.py::test_f133_r1_*` … `r5_*` (12) + f075/f115 reescritos |
| R6–R9, R13, R14 | sv6 `test_f133_directa_sin_importes.py::test_f133_r6_*`, `r7_*`, `r8_*`, `r9_*`, `r13_*`, `r14_*` |
| R10, R11, R12, R15, R30, R31 | idem `test_f133_pipeline_r10_*` … `r31_*`; `test_f133_sinteticas.py::test_f133_pipeline_r10_partida_de_la_obra_0214_a_0214n`, `r11_*`, `r31_*` |
| R16, R17, R34 | sv6 `test_f133_reaplicar.py::test_f133_r16_*`, `r17_*` (3), `r34_*` (2) |
| R18, R19, R26, R24 | sv4 `test_f133_ficha.py::test_f133_r18_*` (5), `r19_*`, `r26_*`, `r24_*`; `test_f133_js.py::test_f133_r24_*` (3) |
| R20, R25 | sv4 `test_f133_js.py::test_f133_r20_*` (2), `r25_*` (2) |
| R21, R22, R23 | `test_f133_ficha.py::test_f133_r21_*`, `r22_*` (3), `r23_*` (2) |
| R27 | `test_f133_ficha.py::test_f133_r27_*` (7: modelo, ficha, SQL, bandeja, Obras/Proveedores) |
| R28, R29 | `test_f133_ficha.py::test_f133_r28_*` (4), `r29_*` (2) |
| R32, R33, R36 | sv6 `test_f133_sinteticas.py::test_f133_r32_r33_*`, `r33_*` (5), `r36_*` (4); `test_f133_sinteticas_sin_contrato.py` (S1–S12, S13–S15 nunca) |
| R35 | sv5 `test_f133_sobre_no_contract.py::test_f133_r35_*` (6) |
| R37 | `test_f133_sinteticas_sin_contrato.py::test_f133_s1_*` (4, sección «S1 · R37») |
| R38 | `test_f133_ficha.py::test_f133_r38_*` (4: pura, con lista, sin lista, sin partida) |

## Hallazgos (no bloquean)

- **H1 (bajo).** Hay tests reescritos cuyo nombre dice lo contrario de lo que comprueban.
  - `test_f075_valoracion_directa.py::test_f075_r8_sin_ningun_importe_no_aplica` afirma `aplica(...) is True`.
  - `test_f075_pipeline_r8_no_contract_sin_importes_persiste_la_cabecera_vacia`.
  - sv3: `test_f075_disparo.py::test_f075_r4_sin_importes_no_publica` y
    `test_f115_disparo_force.py::test_f115_r7_sin_force_sin_importes_sigue_el_skip_de_f075`.
  - Propuesta: renombrarlos citando F-133, como se hizo en F-143 (H2). Solo cambia el nombre.
- **H2 (bajo).** `review_repository.py:3125`: `partida_de` se llama dentro de la transacción.
  - En ese momento ya se ha bloqueado el merge (`_exigir_editable`) e insertado la cabecera.
  - Abre otra sesión (`get_merge_cif_and_obra`) y, con la caché fría, llama a sigrid-api.
  - Lo prescribe el design (§4) y el puerto nunca lanza, pero en frío el bloqueo del merge dura lo que tarde la
    llamada.
  - Mejora futura: resolver la lista antes de abrir la sesión.
- **H3 (bajo, para el líder).** `progress/current.md` está desactualizado en F-133.
  - La primera entrada dice «Pendiente T8» y «la S12 hereda la unidad de su blanca». Lo segundo contradice la
    decisión del 2026-12-16 (`UD`) y el código.
  - Las MANUAL T13–T15 tienen su comando exacto en `impl_F-133.md` §8 y en `tasks.md`, pero no en `current.md` (C4).
  - La rama reintroduce 641 líneas que `dev` vació en `bac36903`; ya lo avisó el implementer.
  - Arreglarlo al cerrar.
- **H4 (info).** `normalizar_texto` convierte «Nº» en «NO». En la misma frase, eso anula S5 y S7: «ALBARÁN Nº 12 CON
  FIBRA» no da S5. Está dentro del riesgo aceptado (design §10, a 0); que entre en las evals.
- **H5 (info).** Los mensajes de la red de código siguen diciendo «IA3 no lo emitió» y «el contrato no lo tarifa»
  también sin contrato (R30 la reutiliza sin cambiarla). Es cosmético.
- **H6 (info).** T16 sigue `[ ]` aunque el §7 del informe trae `init.sh` en verde. Se marca al cerrar.
- **H7 (info).** R34 con contrato y una sintética editada no tiene test propio; lo cubre la regla genérica de F-106
  (`test_f106_reaplicar.py`).

## Automejora (propuesta, no aplicada)

`test_f048_r38_la_ruta_por_defecto_la_confirma_git` (sv1) falla en todo worktree con junction en `evals/inputs`,
que es la forma habitual de montar los worktrees aquí. Propuesta para un chore: que `ruta_ignorada_por_git` no
resuelva junctions (`absolute()` en vez de `resolve()`), o que el test se salte si `evals/inputs` es un enlace. Así
`init.sh` en un worktree no sale rojo por el entorno. Fuera de F-133.

## Siguiente

Pasada de campaña (T11) con `python -m harness.mutacion --feature F-133` y después pasada de evidencias. Las evals
de pago y T13–T15 son del líder y del humano.
