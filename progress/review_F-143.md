# progress/review_F-143.md

Revisión completa (pasada 1, principal) · `git diff dev...HEAD`, HEAD `35f8c4a3`

## Veredicto: APROBADO (pasada principal)

**Nivel de rigor:** `critico` (declarado en features.json; disparador 1, dinero a Sigrid). Exige fase RED, cobertura ≥ 90 %
de lo cambiado y mutación bloqueante (con RM1–RM7). La mutación queda **pendiente: pasada de evidencias** (T12).
Hay hallazgos, todos de severidad baja o informativos (§ Hallazgos). Ninguno bloquea.

## init.sh (`ARNES_SIN_CACHE=1`, worktree, PYTHONPATH a la comun de la rama)

La máquina iba sobresuscrita: la pasada entera murió en sv4 por `fork: Resource temporarily unavailable`, no por un
test. Lo que llegó a correr dentro de init.sh, y lo demás con el mismo comando que usa init.sh, servicio a servicio:

| Bloque | Resultado |
|---|---|
| Estructura, features.json, BACKLOG, rigor.json, compileall | OK. AVISO: falta `spec_aprobada` en F-143 |
| Raíz (bajo coverage, `-x`) | **3751 passed, 46 skipped** (37 min). Esta vez sin TIMEOUT |
| sv1 / sv2 / sv3 (dentro de init.sh) | 514 / 586 / 1608 passed |
| sv4 (venv propio) / sv5 / sv6 | 2617 / 149 / 706 passed |
| comun | 1520 passed, 5 skipped |
| sv9 | 1240 passed, **1 failed**: `test_f069_t15_script_arranca_fuera_de_sv9…` |
| PUERTA COBERTURA (comun, sv9 y sv4 bajo coverage) | **95.8 %** (115/120, umbral 90 % de `critico`): coincide con el informe |
| PUERTA TAMAÑO | OK (requirements 117/150, design 250/250, impl 220/220) |
| ruff | 1540 avisos (1532 en la spec: +8, ver H3). No bloquea |

**Los dos KO que documenta el implementer, reproducidos:**
- `test_f069_t15` de sv9: el subproceso importa `ruesma_comun` de
  `…\albaranes\services\albaranes-comun` (árbol principal, a través de la *junction* del `.venv`), que no tiene
  `falta_de_linea`. Es del entorno del worktree y desaparece con la comun de la rama instalada. Tiene precedente en
  F-106, F-053 y F-062.
- `test_mutacion_prueba_de_verdad::test_C_regresion…`: en esta pasada **pasó** dentro de la raíz completa, y lanzado
  aparte da `1 passed in 4.56s`. El TIMEOUT del implementer fue de carga.

**Condición para el líder:** repetir `bash harness/init.sh` en `dev` tras la fusión, con la comun nueva instalada.

## Checkpoints

- [x] **C1** Entorno: todo verde salvo el KO de entorno descrito, reproducido y ajeno al código.
- [x] **C2** Trazabilidad: R1–R20, cada uno con al menos un test (tabla de abajo). 107 tests F-143 pasan
  (comun 31, sv9 22, sv4 54).
- [x] **C3** Ficheros del design §3–§4 y nada de sv1, sv2, sv3, sv5 ni sv6. Para sv6, mirado: **solo tests**.
  Hexagonal respetada:
  - la regla está en comun (`falta_de_linea`, `es_linea_incompleta`, `va_a_sigrid`);
  - sv4: dominio puro en `review_models`, lectura en el repositorio;
  - sv9: dominio en `validador_alta`, el rastro en `_resultado` de aplicación.
  Desviaciones 1–8 justificadas.
- [x] **C3 bis** Frontera: `azure-apps` `b21f5ac` solo toca `albaranes.md` (+15), en un commit aparte y sin push.
  Sin cambio de contrato con sigrid-api.
- [x] **C3 quater** ARCHITECTURE actualizado en sus 3 puntos.
- [x] **C4** CONVENTIONS:
  - primera línea con la ruta en los 5 tests nuevos;
  - sin prints, `console.log` ni secretos;
  - todo en español.
- [x] **C4 bis · RED:** trazas reales de T2–T9 en `impl_F-143.md`, con ImportError y AssertionError literales.
- [x] **C4 bis · Cobertura:** 95.8 %, reproducida por mí.
- **C4 bis · Mutación y RM1–RM7:** pendiente: pasada de evidencias. T12 no se ha lanzado.
- **C4 bis · Capa e2e:** N/A, porque `CAPA E2E` es N/A: ningún servicio declara el bloque e2e. La verificación de
  navegador es la MANUAL 1 (T13).
- [x] **C5** tasks.md: T1–T11 y T15 en `[x]`, con commits `F-143 Tn:`. T12 es de campaña, y T13/T14 son MANUAL,
  pendientes y declaradas.

## Lo que pidió el líder, mirado uno por uno

1. **sv9**
   - `lineas_a_registrar` filtra con `va_a_sigrid`, y todo lo demás que va a la petición sale de ahí: `_motivos_lineas`,
     `importes_por_referencia`, `lineas_de_otro_contrato` y las líneas de la petición. Una incompleta no viaja nunca.
   - El aviso va en `_resultado`, que es el **único** constructor de `ResultadoAlta` del servicio. La rama de excepción
     ya pasa por él, y el adjunto conserva los avisos (`a_resultado`).
   - Hay un test por estado: simulado, registrado, `no_admitido` local, error por usuario, retomado y excepción. Otro
     comprueba que no es motivo aunque se declare bloqueante.
   - R19 y el importe 0 sin aviso están cubiertos por `test_f143_r18…`, `r19…` y la caracterización T1.
2. **`esta_valorado` (R3)**
   - Llamadores: sv4 (ficha, listado y `_valorado_in_session`) y sv9 (`_motivos_cabecera`). sv6 no lo llama en
     producción.
   - Los tests adaptados son f053 comun, validador y t21b, F-075 R9 en sv4 y sv6, f075 alta directa y f110 r8. Cada uno
     mantiene el caso «solo nulos ⇒ no valorado» y cambia el parcial a `True`, como manda R3. Es un cambio de regla
     deliberado y aprobado, no una regresión escondida.
   - f110 r8 conserva su intención con Q = 0.
3. **sv4**
   - Con todas las filas incompletas sigue el rechazo, con el texto nuevo (singular y plural) y sin escribir nada
     (`r5_…_no_escribe`).
   - Las demás guardas no cambian: el bucle es el mismo y solo `posiciones` pasa a `[] if completas else incompletas`.
     Hay tests r6 para no cuadra, huérfanas y sin valorar.
   - Escapado: autoescape de Jinja en `data-confirmar` y `title`. El `onsubmit` en línea sigue el patrón del resto del
     listado (papelera, borrado).
   - CSRF: no hay tokens ni CSP en la app, y el formulario es el mismo POST de siempre. Igual que el resto.
   - La marca sale también en los aprobados (P2), con test parametrizado.
   - JS: las filas autoguardadas (F-116) se reenvían al aprobar (`filasParaGuardar`), así que `r.guardadas` relee el
     aviso vigente. No se queda con el pintado.
4. **Numeración:** la crucé por mi cuenta con un script de scratchpad sobre `f065_bbdd`, comparando el detalle real
   (`get_document_detail().posiciones_sin_sigrid`) con el repositorio (`posiciones_sin_sigrid`, la misma de la guarda y
   del listado). Coinciden en los dos casos:
   - huérfana más sintética: `[1, 2]` en los dos;
   - sintética más manual suelta: `[3, 4, 5]` en los dos.

## Cobertura requisito → test

| R | Test(s) |
|---|---|
| R1, R2 | `test_f143_comun::r1_es_linea_incompleta`, `r1_falta_de_linea`, `r2_va_a_sigrid`, `r2_es_linea_a_registrar_no_cambia` |
| R3 | `test_f143_comun::r3_esta_valorado_ignora_los_nulos`, más f053 y F-075 adaptados |
| R4 | `test_f143_aprobar::r4_aprobar_del_listado…`, `r4_guardar_y_aprobar…` |
| R5 | `r5_…_todas_incompletas_no_aprueba`, `r5_…_no_escribe`, `r5_…singular`, `r5_sin_filas_visibles…`, `r5_el_portal…` |
| R6 | `r6_la_incompleta_no_cuenta…`, `r6_no_cuadra…`, `r6_las_huerfanas…`, `r6_sin_valorar…` |
| R7 | `r7_60720_aprobar_del_listado…`, `r7_60720_guardar_y_aprobar…` (servicio con repo real; portal con servicio falso, desviación 4) |
| R8, R9 | `test_f143_aviso::r8_*`, `r8_r9_el_detalle…`, `r9_*` |
| R10 | `test_f143_js::r10_*` (8, con node) |
| R11, R12 | `test_f143_aviso::r11_*`, `r12_*` |
| R13 | `test_f143_alta::r13_*` (6) |
| R14 | `test_f143_alta::r14_*` (9) |
| R15, R16 | `r15_manual_con_una_fila_nula…`, `r15_no_contract_solo_con_nulas…`, `r16_todas_incompletas_da_sin_lineas` |
| R17 | `test_f143_aviso::r17_el_panel_tiene_el_texto_del_aviso` |
| R18 | `test_f143_alta::r18_importe_cero…`, `test_f143_aviso::r8_lo_que_falta…[0.0]`, comun r1 |
| R19 | `test_f143_alta::r19_*`, `test_f143_aviso::r19_*` (ficha y listado), `test_f143_js::r19_solo_la_suma_como_hoy` |
| R20 | `test_f143_aviso::r20_suma_filas_y_total_valorado_no_cambian` |

## Hallazgos (ninguno bloquea)

1. **H1 · baja.** El docstring de sv6 (`services/albaran-valoracion-persist/application/services/valoracion_directa.py`,
   líneas 12 y 18–20) sigue diciendo «`esta_valorado` y sv9 no cambian» y «el documento no se aprueba hasta
   completarla (F-053 R37)». Con R3 eso ya es falso. Hay que corregirlo: es solo texto y no toca la regla «sv6 sin
   código».
2. **H2 · baja.** Dos tests de F-075 tienen un nombre que ya contradice lo que comprueban:
   - `test_f075_ficha.py::test_f075_r9_valoracion_directa_parcial_no_se_aprueba` (ahora usa «todas nulas»);
   - `test_f075_valoracion_directa.py::test_f075_pipeline_no_contract_parcial_no_queda_valorada` (ahora afirma
     `True`).
   Hay que renombrarlos.
3. **H3 · baja.** ruff pasa de 1532 a 1540 avisos (+8, por ejemplo el orden de imports en `test_f143_js.py:17`). Es
   deuda que no bloquea. Se arregla con `ruff --fix` sobre los ficheros de la rama.
4. **H4 · informativo, para el humano.** Un albarán con una fila incompleta y las demás con importe 0 **se aprueba**:
   el 0 cuenta como completa (R1, R5 literal). sv9 lo deja en `no_admitido` por `sin_lineas`, como hoy uno todo a 0. El
   texto de D2 («aprobar es registrar») no cubre este caso mixto. Hoy no consta ninguno en producción.
5. **H5 · informativo.** El aviso de sv9 y el panel numeran con `referencia_linea`; la ficha y el listado, con la
   posición de la tabla. Es así por diseño (design §6), pero el número de línea del panel puede no coincidir con el de
   la ficha.

H1–H3 se pueden resolver en esta rama antes de la pasada de evidencias o quedar anotados para después. No cambian el
veredicto.

## Para el líder (al integrar)

- Anotar `spec_aprobada` (2026-12-15) en F-143.
- **F-136 está en `blocked` solo en esta rama**: al fusionar, conservar el `human_review` de `dev`.
- Repetir `init.sh` en `dev` tras la fusión.
- Pendiente:
  - **T12, la campaña de mutación `critico`**, y después la pasada de evidencias del reviewer (RM1–RM7; RM7 no aplica,
    porque el requisito central no es un orden);
  - T13 (MANUAL 1, local con Azurite) y T14 (tras desplegar sv9 ⇒ sv4);
  - el push de `azure-apps` `b21f5ac`, que hace el humano.
