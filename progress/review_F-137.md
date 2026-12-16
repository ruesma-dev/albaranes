<!-- progress/review_F-137.md -->
Revisión incremental desde db88a983 (pasada 4). Delta `db88a983..4d42cb9f` (12 commits). Pasadas 1 (completa), 2 y 3
(incrementales): APPROVED con condiciones; su detalle, en el historial de este fichero (`db88a983`).

# F-137 · Review: obras VAR y de postventa

- **Veredicto: APPROVED** (el código y el prompt; `done` y despliegue siguen condicionados, ver «Condiciones»).
- **Nivel de rigor:** `critico`, declarado en `features.json`: fase RED, cobertura ≥ 90 % de lo cambiado, mutación con
  cero supervivientes salvo justificación aceptada por el humano, RM1–RM7. Capa e2e: N/A (sin bloque e2e).
- **Producción en el delta: solo `services/albaranes-api/config/prompts.yaml`**, un único bloque (la viñeta R4 de
  «Obras contenedor» reescrita + una viñeta de acotación). El resto: 2 tests, el fixture nuevo FER-005 (T9), el
  `sha256_libro` de los 60 fixtures de IA1 (una línea cada uno, comprobado), spec (texto de R9 paso 4, R10, D1),
  `progress/`, `features.json`, `BACKLOG.md`. `rigor.local.json`: no se toca.

## C1 — Arnés y suites en verde
- [x] `ARNES_SIN_CACHE=1 bash harness/init.sh` entero, sin caché, en el worktree con `PYTHONPATH` al comun de la rama:
  **EXIT 1 solo por `tests/test_f059_ejecucion.py::test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`**
  (`FileNotFoundError` de `nieto.pid`: el proceso nieto no llegó a escribir su pid antes del timeout, máquina
  cargada; test del arnés, fuera del delta). Con `-x`, la raíz se cortó en `2058 passed`. Lanzado aparte: el fichero,
  `98 passed`; **la raíz entera sin `-x`, `3751 passed, 46 skipped`, 0 failed**. Servicios sin caché, todos en verde:
  sv1 514, sv2 631, sv3 1621, sv4 2562, sv5 149, sv6 731, sv9 1219, comun 1593 (5 skipped).
- [x] Fase RED de T11c **reproducida**: copia de sv2 en mi scratchpad, `test_f137_prompt_obras_contenedor.py` con el
  prompt de `db88a983` y con el de `9a9b9ba8` (T11b) da `8 failed, 19 passed` (lo mismo que dice §10 del informe);
  con el de `4d42cb9f`, `27 passed`.

## C2 — Estado coherente
- [x] Una sola feature activa. En la rama F-137 figura `in_progress` (`fe5cf02f`); el paso a `in_review` lo hace el
  líder. Árbol limpio al empezar y al terminar.

## C3 — Arquitectura y convenciones
- [x] Sin Python de producción. Tests con primera línea de ruta, sin prints ni secretos; FER-005 sin credenciales.

## Punto 1 del líder — la viñeta nueva acota sin contradecir: CUMPLIDO
- [x] El diff del prompt es **un solo bloque** (líneas 98–104): nada más del prompt cambia. Frente a `dev` siguen siendo
  las 36 líneas añadidas por F-137.
- [x] La viñeta R4 nueva limita la sustitución al campo `codigo_imputacion` («en ese campo sustituye al código
  manuscrito que traiga una línea») y la de acotación lo dice expresamente: «solo decide `cabecera.obra_codigo` y
  `codigo_imputacion`». No contradice «Código de imputación manuscrito»: esa sección sigue intacta (R5, f051 en verde)
  y su última viñeta remite a la de contenedores como excepción, que es justo D3 = b. R4 sigue cumplido en sustancia:
  todas las líneas y sus complementos llevan el código de la obra contenedor, también las que traen uno a mano.
- [x] FER-005 (Discoin, VAR) sale **VERDE 0/0** en el banco sobre `4d42cb9f`: la redacción nueva no rompe R16.
- Observación O7: la frase «las cifras escritas a mano en las columnas de precio, neto o importe no son precio ni
  importe del albarán» está en la sección de contenedores pero su texto no se limita a ellos. Es coherente con la
  decisión vigente del humano (F-140: «un precio manuscrito no es precio del albarán»), y en el banco no cambia ni un
  campo de precio o importe fuera de GEN-003 (diff por campo de FALLO/AVISO de IA1, rama frente a dev). Si F-140
  decide leerlos, esta frase es la que hay que tocar.

## Punto 2 — los empeoramientos de IA1: ruido, con una salvedad de método
Diff por campo de IA1 entre `progress/evals_F-137.md` (rama, 2026-12-16) y `evals_F-137-dev.md` (dev, 2026-12-15):
- **RES-003** (`numero_albaran`, un dígito): **ruido demostrado**. `dev` da el mismo fallo, con el mismo valor, en
  r2 y r3 del 15-12 (0/1/1, `manual_F-137.md`).
- **RES-013** (`fecha`, mes leído distinto): campo de cabecera que F-137 no menciona; el `numero_albaran` falla igual
  en dev. Sin mecanismo que lo una al cambio.
- **FER-002** (`fecha` nula): igual, sin mecanismo. Pero es la única de las tres sin repetición que muestre el mismo
  fallo en dev, y FER-001 (mismo proveedor) también sale con fecha nula en la rama, donde dev leía una fecha
  (equivocada). La lectura de fechas de Feymaco es inestable en dev (FER-001 falla la fecha en dev), así que lo más
  probable es ruido; **no puedo descartarlo sin repetir**.
- Ningún cambio en `obra_codigo`, precio ni importe. `codigo_imputacion`: un aviso nuevo (GEN-008, un dígito) y uno
  que desaparece (MOR-002): ruido de lectura de manuscrito, ninguno a VAR/POSTV2.
- **Cuenta exacta:** los «38 frente a 38» no comparan los mismos casos. La rama suma 38 **sin** GEN-003 (ERROR) y
  **con** FER-005 (0); dev suma 38 **con** GEN-003 (1). Sobre los 60 casos comunes, con GEN-003 = 1 de la repetición:
  **39 frente a 38** (+3 en FER-002, RES-003, RES-013; −2 en FER-001, FER-004).
- **Método de R17:** pide pasadas «del mismo día»; dev es del 15-12 (02:04Z) y la rama del 16-12 (19:45Z).

## Punto 3 — el ERROR de GEN-003: no viene de una salida mal formada
- [x] `evals/procesos/errores.py::describir_error` da «sin detalle» solo cuando la excepción no es de pydantic, ni
  `JSONDecodeError`, ni HTTP. Una respuesta mal formada del modelo no llega como `AttributeError`: el cliente de
  Gemini de comun (`_parse_response`) comprueba el tipo de `parsed`, `text` y `candidates` con `isinstance` y acaba en
  `ValidationError`, `JSONDecodeError` («JSON inválido en línea…») o `ValueError`; `sanear_para_modelo` y los
  validadores de `lectura_correo.py` también filtran por tipo. El `AttributeError` tiene que venir de fuera de ese
  camino (lo más probable, el SDK `google-genai` 3.0.0 al construir la respuesta), y el prompt no lo gobierna.
- [x] **Transitorio:** de las 5 pasadas de GEN-003 con `dcdbab9d`, solo esa falla; la repetición sale normal (1
  crítico, el CIF, igual que dev y que las 3 de T11c). Sin traza guardada no se puede ir más lejos (ver Automejora).

## Punto 4 — rutas sensibles
- [x] `progress/evals_F-137.md` existe, es de `4d42cb9f` (HEAD), modo completo, fases IA1–E2E, y git lo ignora
  (`.gitignore:46`).
- [ ] **`init.sh` no lo acepta:** sigue `[AVISO] PUERTA RUTAS SENSIBLES [evals]` (prompts.yaml y
  normalizador_partidas.py), «Sin cumplir: VEREDICTO: VERDE». El informe dice `VEREDICTO: ROJO`, igual que el de dev
  (`evals_F-137-dev.md:311`): el banco da críticos también en dev, así que la puerta, tal como está, no se puede
  cumplir. Es `aviso`, no bloquea; lo que decide es la comparación de R17 (condición 1). No lo cuento contra la
  feature; ver Automejora.

## C4 bis — Mutación (punto 5): la campaña sigue valiendo
- [x] RM1: de `ea4e0365` (SHA medido) a HEAD el único fichero de producción cambiado es `prompts.yaml`. Recalculé el
  alcance con `harness.alcance.alcance_de_feature("F-137")`: 6 ficheros `.py`, 187 líneas, sin el YAML (el mutador
  solo muta Python). Ningún fichero del alcance cambia desde `ea4e0365`. No hay que repetir la campaña.
- [x] La documentación de la condición 1 de la pasada 3 está hecha (`463993e5`): `:71` figura como **muerto por el
  test de frontera** en `mutacion_F-137.md`, en «Evidencias» y en el docstring; RM3 ya no lo lee como equivalente.
- [x] Los equivalentes `:75` y `:124` constan aceptados por escrito por el humano (2026-12-14, `6c6b003f`). RM5 y RM6
  sin cambio desde la pasada 3. RM7: N/A (sin colaboradores en el delta).
- [x] Cobertura: `PUERTA COBERTURA: 100.0% de 51 líneas` (51/51, umbral 90 %), en esta ejecución.

## C5 — Cierre
- [x] Commits `F-137 T9/T11/T11b/T11c/T12:` del delta.
- [ ] → condición 2 (documentación): `tasks.md` no tiene T11b ni T11c (como O6 con T2b), y la spec no recoge la
  acotación: `requirements.md` R4 y el borrador de `design.md` §5 conservan «manda sobre cualquier otro código», la
  frase que `test_f137_t11c_r4_ya_no_arrastra_lo_manuscrito_de_la_linea` prohíbe ahora en el prompt. §10 del
  informe dice «Spec … sin tocar»; para la imputación vale, pero la acotación de precios es conducta nueva escrita.

## Cobertura requisito → test (cambios de la pasada 4 en negrita)
| Req. | Test(s) |
|---|---|
| R1–R7 | `albaranes-api/tests/test_f137_prompt_obras_contenedor.py` (**R4 nueva, `…_se_acota_a_obra_e_imputacion_…`, `test_f137_t11c_…`**) |
| R8–R10 | `albaranes-comun/tests/test_f137_postventa.py`, `test_f137_t8_equivalentes.py` |
| R11–R13 | `albaran-valoracion-persist/tests/test_f137_normalizador_postventa.py` |
| R14, R15 | `test_f137_origen_datos_var.py`, `test_f137_postventa.py::test_f137_r15_*`, `test_f137_codigo_imputacion.py` |
| R16 | **MANUAL T9 hecha (FER-005); VERDE 0/0 en el banco sobre `4d42cb9f`** |
| R17 | MANUAL T11/T12: ver condición 1 |
| R18 | MANUAL T10, en verde (`manual_F-137.md`) |
| R19, R20 | Condición de despliegue; regla 30 de `ARCHITECTURE.md` |

## Condiciones antes de `done` y del despliegue (R19)
1. **R17 (decide el humano).** (a) FER-002 y RES-013: 2 repeticiones solo de IA1 sobre `4d42cb9f` (4 llamadas), con
   el mismo criterio que las del 15-12; si la fecha nula de FER-002 se repite y en dev no, es efecto del prompt.
   (b) Las pasadas no son del mismo día: o se acepta por escrito o se repite dev. (c) **T12 se midió con el prompt
   anterior** (`f7b13248`, antes de T11b): en el banco de IA1 `obra_codigo` solo se compara en FER-005
   (`@@NO_COMPARAR@@` en los otros 60), así que la pasada de hoy **no** comprueba que ningún caso pase a VAR/POSTV2.
   Las viñetas de detección no cambiaron, así que el riesgo es bajo: repetir `evals.comparar_obra` sobre `4d42cb9f` o
   aceptarlo por escrito.
2. **Documentación:** T11b y T11c en `tasks.md`; nota en `design.md` §10 con la redacción final de R4 y la
   acotación (decisión del humano del 2026-12-15, enlazada a F-140); R4 de `requirements.md` alineada con esa
   redacción.
3. Siguen: T13 en local, T14 (despliegue comun ⇒ sv6 ⇒ sv2), observaciones O1, O2, O6 y O7 al cerrar.

Cerradas desde la pasada 3: condición 1 (`:71` reclasificado, `463993e5`), 2 (equivalentes aceptados, `6c6b003f`),
3 (desviaciones de R9 paso 4 y R10 aceptadas y texto corregido, `1c942c85`) y T9 (`f7b13248`).

## Automejora (propuestas, no aplicadas)
- `evals/procesos/errores.py`: para una excepción sin forma conocida, añadir el módulo y la línea del marco más
  interno (`traceback.extract_tb(error.__traceback__)[-1]`), que no llevan valores del albarán. Con eso, el ERROR de
  GEN-003 se habría podido situar sin otra llamada de pago. Vale para cualquier proyecto con el runner: `arnes-base`
  no lo lleva (es de `evals/`), se queda aquí.
- `reviewer.md` (vale para `arnes-base`): cuando el delta cambia un prompt después de una medición MANUAL de pago,
  comprobar qué mediciones se hicieron con el prompt anterior (aquí, T12) y qué campos compara de verdad el banco.
- `harness/rutas_sensibles.json` (específico de este repo): la verificación `evals` exige `VEREDICTO: VERDE`
  absoluto y el banco es ROJO también en dev. Propuesta: «sin críticos nuevos frente a una pasada de dev del mismo
  día», que es lo que piden las specs (R17 aquí).
- Pasada 3: la propuesta sobre RM5/RM3 sigue pendiente del humano.
