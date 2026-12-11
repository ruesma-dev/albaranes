# F-134 · Preproceso: impresión pálida (C1), enderezado con OpenCV 5 y runner de evals — diseño

**Rigor: `estandar`.** No se cumple ningún disparador de `critico` (CHECKPOINTS.md, «Niveles de rigor»):
- no calcula ni registra dinero: cambia la imagen que se manda a IA1; la lectura la revisa una persona en sv4 antes
  del alta;
- no escribe en producción ni en lo compartido;
- no toca la seguridad;
- no cambia ningún contrato: ni la API de `ruesma_comun.imaging` ni las `PREPROCESO_*`;
- no cambia ninguna puerta: `evals/runner.py` es la herramienta de medida, no el portero, y la pasada completa no
  cambia.

El riesgo de calidad lo cubre el criterio de evals de requirements §E.

**Servicios:** comun (`preprocess.py`) y sv2-api (solo requisitos de instalación). Además, `evals/`. Sin DDL, sin
mensajes, sin variables nuevas. Despliegue: comun ⇒ sv2 (§9).

## 1. Diagnóstico medido (2026-12-11, `dev` `16252198`, en local, sin IA)

Se midió con la cadena real (`_seleccionar_canal` ⇒ `_normalizar_iluminacion` ⇒ `_estirar_niveles`) sobre la página 1
de los PDF de `evals/inputs/albaranes/`, a 200 dpi. Las cifras son niveles de gris (0–255), no datos de albaranes.
Los scripts de la medida quedaron en el scratchpad de la sesión del spec-author: no se versionan.

**El p90 no es el culpable.** Tras la normalización, el p90 de la página es **255** en FER-001, FER-002, FER-004,
GRA-001 y HOR-017. Entre el 69 % y el 85 % de los píxeles valen exactamente 255. Con el p90 en 255, el estirado de
hoy no satura nada por arriba: la premisa del §2 del análisis («el trazo débil queda más claro que el p90») no se
cumple en la página entera.

**El culpable es el fondo estimado.** `_normalizar_iluminacion` divide entre un desenfoque gaussiano (σ = 25 px) de
la propia página. En la zona del número de FER-002 hay tinta densa y una marca de agua gris ancha. El fondo estimado
sale en 205, con el papel real en 249. Al dividir, el trazo pálido sube hacia el blanco y el papel de alrededor se
satura a 255. Contraste trazo–papel en esa zona, en niveles:

| Variante | Zona izquierda del número (la que se pierde) | Zona derecha |
|---|---|---|
| Original (sin realce) | 59 | 33 |
| `dev` hoy | **39** | 39 |
| C1 literal: punto blanco = mediana − 8 | **27** (peor) | 25 |
| **C1 completa**: fondo sin tinta (§3) y punto blanco del papel | **78** | 51 |
| CLAHE sobre el canal (C2) | 88 | 61 |

- **C1 literal**, solo cambiar el punto blanco: como el papel normalizado ya está en 255, bajar el blanco solo quema
  más. Se descarta (D1 b).
- **C1 completa**: estima el fondo **sin la tinta**, con una dilatación en gris antes del desenfoque. Con eso el
  papel normalizado queda cerca de su nivel real, y entonces sí tiene sentido sacar el punto blanco del papel. Es lo
  que pedía el análisis («el punto blanco sale del fondo estimado»), con el fondo bien estimado.
- En las otras páginas, la mediana del papel sigue en 255 con C1 completa: el papel gris de HOR-017 se sigue aplanando
  y, a la vista, la cantidad de «M³ solicitados» se lee. El p10 baja entre 12 y 35 niveles: se conservan más marcas
  débiles, también el calco residual del reverso, más visible en HOR-017. Es el riesgo que tienen que juzgar las
  evals (§7).

**Enderezado.** En OpenCV 5, `cv2.HoughLinesP` devuelve `(N, 4)`. `lineas[:, 0]` da entonces un vector de N enteros
y el `for x1, y1, x2, y2 in …` lanza «cannot unpack non-iterable numpy.int32 object». El `except` lo registra como
«deskew fallo» y devuelve la página sin girar: pasa en el 100 % de las páginas de producción. El `.venv` de la raíz ya
lleva OpenCV 5.0.0: el test de R11 sale en rojo en local.

**Runner.** `corrida_completa` llama siempre a `_corrida_valoracion_real` y siempre pide la clave del proveedor de
valoración (`valoracion_por_defecto` y `sv5_valoracion.comprobar_claves`), aunque `fases` sea `["IA1"]`.

## 2. Ficheros a crear

| Ruta | Qué |
|---|---|
| `services/albaranes-comun/tests/test_f134_realce.py` | R1–R10: generadores sintéticos (§4) y tests de C1 |
| `services/albaranes-comun/tests/test_f134_enderezar.py` | R11–R13 |
| `tests/test_f134_requisitos_opencv.py` | R14: lee los tres `requirements.txt` |
| `tests/test_f134_runner_fases.py` | R15–R18 |
| `services/albaranes-comun/tests/test_f134_c2.py` | R19–R20, **solo** si se activa el plan B (D4) |

## 3. Ficheros a modificar

**`services/albaranes-comun/ruesma_comun/imaging/preprocess.py`** (capa: infraestructura de comun; funciones puras
sobre ndarray):
- Constantes nuevas:
  - `_FONDO_DILATA_PX = 21`: lado del elemento cuadrado. A 200 dpi son unos 2,7 mm, más ancho que un trazo de texto
    y más estrecho que una marca de agua.
  - `_ESTIRA_MARGEN_FONDO = 4`: niveles por debajo del papel que aún salen blancos.
  - `_ESTIRA_BLANCO_MIN = 200` (R8) y `_ESTIRA_RANGO_MIN = 60`: el mismo 60 de la guarda de hoy.
  - Salen `_ESTIRA_HI` y `_ESTIRA_MIN_RANGO`. `_ESTIRA_LO = 2.0` se queda.
- `_estimar_fondo(gris) -> ndarray` (nueva): `cv2.dilate` con `cv2.getStructuringElement(cv2.MORPH_RECT,
  (k, k))` y, después, `cv2.GaussianBlur(…, sigmaX=_ILUM_SIGMA)`. La dilatación en gris (máximo local) quita los trazos
  más finos que `k` antes de desenfocar, y el fondo deja de oscurecerse junto a la tinta (R1).
- `_normalizar_iluminacion(gris)`: divide entre `_estimar_fondo(gris)` en lugar de entre el desenfoque directo. Lo
  demás, igual: `cv2.divide(…, scale=255)`, recorte y `uint8`.
- `_estirar_niveles(gris)`, con esta lógica:

      negro = p2
      papel = mediana
      blanco = max(papel − _ESTIRA_MARGEN_FONDO, _ESTIRA_BLANCO_MIN)
      negro = min(negro, blanco − _ESTIRA_RANGO_MIN)
      salida = recorte((g − negro) · 255 / (blanco − negro))

  La guarda **baja el negro, nunca sube el blanco**. Hoy, con `p_hi = max(p_hi, p_lo + 60)`, una página casi en
  blanco acaba con el papel en gris oscuro (R7: medido, el papel sale en 42).
- `_enderezar`: `for x1, y1, x2, y2 in lineas.reshape(-1, 4):`. Vale para `(N, 1, 4)` y para `(N, 4)`. Lo demás no
  cambia: umbrales, ángulo y aviso.
- Docstrings: en el del módulo, el punto «ESTIRADO de niveles por percentiles» pasa a describir C1, con una nota
  «(dic 2026, F-134)» que explique el porqué. Se actualizan también los de `_normalizar_iluminacion` y
  `_estirar_niveles`.
- **Calibración.** El implementer puede mover `_FONDO_DILATA_PX` (entre 15 y 31, impar) y `_ESTIRA_MARGEN_FONDO`
  (entre 2 y 10) **solo** para que pasen R1–R8, y deja anotado el valor y el motivo en `progress/impl_F-134.md`. Los
  umbrales de los tests no se tocan.

**`services/albaranes-api/requirements.txt`**, **`infra/manifests/sv2/requirements.txt`** y
**`evals/requirements.txt`**: `opencv-python-headless>=4.9,<6`, con un comentario de una línea con el porqué (F-134).
`infra/build_images.ps1` copia el del **manifiesto** sobre el del servicio al construir: sin tocar ese, el tope no
llegaría a la imagen.

**`evals/runner.py`**, en `corrida_completa`:
- `con_valoracion = fases is None or bool(set(FASES_VALORACION) & set(fases))`.
- Sin valoración, no se llama a `valoracion_por_defecto` y el proveedor de valoración no entra en
  `comprobar_claves`; solo entran los de IA1 e IA2 invocados (R16).
- Sin valoración, no se llama a `_corrida_valoracion_real` y se devuelve `[fase_ia1, fase_ia2]` (R15).
- Con valoración, exactamente como hoy (R17). `ejecutar` ya filtra por nombre las fases del informe: no cambia.

**`evals/README.md`**: una línea junto a la de `--fases IA3,IA4,E2E`: «Con `--fases IA1` (o `IA1,IA2`), sv5 y sv6 no se
invocan ni se piden sus claves (F-134)».

## 4. Tests sintéticos (sin red, sin BBDD, sin PDF)

- Páginas de 1000 × 800 px, `numpy.random.default_rng(semilla fija)`, papel de 248 con ruido gaussiano de σ = 3.
  Llevan un bloque de **texto oscuro** (líneas de 5 px cada 12 px, 50 % de cobertura, nivel 60) para que el p2 caiga
  en la tinta, como en una página real.
- **Trazo matricial pálido**: puntos de 2 × 2 px cada 4 px formando dígitos, a 30–60 niveles bajo el papel. **Calco**:
  igual, a ≤ margen del papel.
- **Contraste**: nivel medio del papel en un anillo alrededor del trazo menos nivel medio del trazo. El anillo es la
  dilatación de la máscara con 5–7 px, sin la máscara y sin la zona oscura. Se mide igual en la entrada y en la
  salida.
- **R2, la ventana**: una zona de nivel 150 de 450 × 350 px, con una ventana de papel de 180 × 60 px y el trazo
  dentro. **Medido**: `dev` conserva el 46 % del contraste (RED) y C1 completa, el 81 %.
- **R1**: se mide `_estimar_fondo` directamente en el papel a ≤ 15 px del bloque de texto. **Medido**: el desenfoque
  de hoy queda 12 niveles por debajo del papel (mínimo 16; RED) y C1 completa queda por encima.
- **R7**: papel con ruido de σ = 5 (con σ = 3 no se reproduce) y una sola raya de tinta. **Medido**: `dev` deja la
  mediana del papel en 42–63 (RED) y C1 completa, en 255.
- **R3–R8**: medidos con C1 completa en el scratchpad, todos en verde. R1, R2 y R7 salen en rojo con `dev`. R3, R4,
  R5, R6 y R8 ya pasan con `dev`: son de no regresión y no tienen fase RED.
- **R11**: página de 1600 × 1200 px con 12 líneas negras de 3 px casi de lado a lado, girada ±2° con `cv2.warpAffine`
  (borde 255). El ángulo de la salida se mide con el mismo `HoughLinesP` (y `reshape(-1, 4)`).
- **R12**: `monkeypatch` de `cv2.HoughLinesP` por un envoltorio del real que devuelve `.reshape(-1, 1, 4)`.
- **R13**: página recta y página con 3 líneas: `np.array_equal` con la entrada, y `caplog` sin «deskew fallo».
- **R15–R18**: dobles como los de `tests/test_f084_runner.py` (fixture `subprocesos`): sv5 y sv6 sustituidos por
  funciones que fallan si se las llama, y sv2 por un falso que devuelve una IA1 mínima. Hay referencias de cómo se
  falsea sv2 en `tests/test_f083_fases.py` y `tests/test_f048_evals_fallos_aislados.py`. Para R16: `GEMINI_API_KEY`
  definida, `OPENAI_API_KEY` borrada. Los auxiliares de `test_f084_runner.py` se importan o se copian en pequeño; ese
  fichero no se modifica.

## 5. Ficheros que NO se tocan

- `services/albaranes-api/application/pipelines/extract_albaran_pipeline.py`: las `PREPROCESO_*` y sus defectos no
  cambian (R10).
- En `preprocess.py`: `_seleccionar_canal`, la nitidez, el tope de 2400 px, `_pagina_escaneada`, `_a_jpeg`,
  `_apilar_jpegs` y la API pública.
- `evals/fixtures/**` y `evals/ground_truth/**`: FER-004 ya está. `harness/rutas_sensibles.json` (§8).
- `tests/test_f084_runner.py` y `services/albaranes-api/tests/test_f113_build_attachments.py`: este último compara
  con la salida real del preproceso calculada en el propio test, así que sigue valiendo.
- La copia suelta `PycharmProjects/albaranes-comun` y el proyecto `partes`, que tiene su propio conversor (§9).

## 6. Plan B: C2 (solo con D4 y el OK del humano tras fallar el criterio)

- **Dónde**: `_realzar_gris`, con una función nueva `_tiene_trazo_debil(gris_normalizado) -> bool`.
- **Detección**: fracción de píxeles entre «tinta» (≤ p2 + 40) y «papel» (≥ blanco − margen). Por encima de un umbral
  (`_C2_FRACCION_DEBIL`), la página tiene trazo débil. El umbral se calibra con las páginas sintéticas de R2 (con
  trazo débil) y de R5 (sin él), y se mide en la página FER-002 en local, sin IA.
- **Qué hace**: en esas páginas, `cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(canal)` **en lugar de**
  normalización más estirado. Sigue la nitidez y el tope de tamaño. En julio el CLAHE se quitó porque iba *después*
  de la normalización; aquí va **en su lugar**.
- **Riesgo**: grano en el manuscrito, que el análisis vio en RES-002. Se vuelve a medir con el mismo criterio de §7.

## 7. Medida de aceptación (MANUAL, la lanza el humano; requirements §E)

En PowerShell, en la raíz, sin ninguna `PREPROCESO_*` en la consola. `$S` es una carpeta fuera del repositorio: los
informes del runner llevan valores y no se versionan.

    $env:IA_PRIMERA_FASE = "gemini"; $env:GEMINI_MODEL = "gemini-4-argon"; $S = "<carpeta fuera del repo>"
    git switch dev      # referencia: dev SIN F-134, el mismo día
    python -m evals.runner --con-llm --fases IA1 --feature F-134-ref1 --informes $S
    python -m evals.runner --con-llm --fases IA1 --feature F-134-ref2 --informes $S
    git switch feature/F-134-deskew-opencv5   # o el worktree, con PYTHONPATH a SU comun (forma Windows)
    python -m evals.runner --con-llm --fases IA1 --feature F-134-c1-1 --informes $S
    python -m evals.runner --con-llm --fases IA1 --feature F-134-c1-2 --informes $S
    # solo si E2 lo pide:  ... --casos <id>,<id> --feature F-134-c1-3 --informes $S

- **La referencia se ejecuta en `dev`, no en la rama.** Las pasadas de referencia necesitan T1 (el arreglo del runner)
  para no lanzar la valoración. Si `dev` aún no lo lleva, se acotan con `--casos` o se acepta el gasto extra. La
  alternativa es fusionar antes T1 en `dev` (D2).
- **Coste**: unas 58 llamadas a Gemini por pasada; cuatro pasadas, unas 232, más el desempate.
- **Comparativa**: el líder escribe `progress/evals_F-134_comparativa.md` **sin valores**, como
  `progress/evals_F-128_comparativa.md`. Lleva:
  - los verdes de R1, R2, V1 y V2;
  - E1 caso a caso, con acierta o falla;
  - E2 como lista de (caso_id, línea, campo) que cambian, sin valores;
  - el ruido R1 frente a R2;
  - el veredicto.
- **Worktree**: si la rama vive en `../albaranes-F-134`, `$env:PYTHONPATH =
  "C:\Users\pgris\PycharmProjects\albaranes-F-134\services\albaranes-comun"`. El subproceso de sv2 hereda el entorno;
  sin esa variable, la variante mediría la comun del árbol principal.

## 8. Riesgos y decisiones de diseño

- **Calco más visible.** C1 conserva lo que esté a más del margen por debajo del papel, y eso incluye el calco
  fuerte del reverso de los carbónicos. Esa fue la razón del estirado de julio. Las evals lo juzgan: E2 y E3 cubren
  los carbónicos del banco (Móstoles y Special Concrete).
- **La mediana como nivel del papel** supone que el papel ocupa más de la mitad de la página. Si no, la guarda
  `_ESTIRA_BLANCO_MIN` evita quemar la tinta (R8).
- **Coste de CPU**: una dilatación separable por página, unos milisegundos con 2400 px. sv2 manda como mucho 10
  páginas.
- **Alternativas descartadas**: C1 literal (§1); C3, gamma (análisis); D, imagen doble (fuera de alcance, el coste);
  subir `_ILUM_SIGMA` (empeora el aplanado de sombras, que es para lo que está la normalización).
- **Observación, fuera de alcance**: `ruesma_comun/imaging/**` no está en `harness/rutas_sensibles.json`, así que un
  cambio del preproceso no pide evals a la puerta. Darlo de alta cambia una puerta, lo que sería otra feature con rigor
  `critico`. Se propone al humano en el resumen.
- **Vuelta atrás**: la imagen anterior de sv2. Sin redesplegar, `PREPROCESO_ILUMINACION=false` (R9) es la opción A,
  que ya se midió: pierde cantidades.

## 9. Frontera y despliegue

**¿Cruza la frontera del proyecto? No.** No cambia ningún endpoint, tabla, cola, mensaje ni variable de entorno, ni
lo que se pide a otros servicios. `ruesma_comun.imaging` solo lo importa sv2:
- se buscaron todos los usos de `imaging` en `services/`, `tests/` y `evals/`: solo aparecen el pipeline de sv2, su
  test y los evals;
- `partes` tiene su propio conversor (`extract_parte_pipeline._preparar_para_ia`) y no importa esta comun.

Ningún otro servicio necesita redesplegarse: los demás llevan la comun en su imagen y no usan `imaging`. **Despliegue
(humano)**: evals de §7 en verde y después `.\infra\deploy.ps1 -Only sv2`, que empaqueta la comun del árbol. Antes de
desplegar, el líder revisa qué más trae la comun de `dev` desde el último despliegue de sv2.

**`azure-apps/albaranes.md` (D5).** El §13 dice que «en sv2, `PREPROCESO_DESKEW` se despliega a `false`». No es
verdad: el análisis comprobó que en producción no hay ninguna `PREPROCESO_*` y que el enderezado se intentaba en todas
las páginas. Con D5 (a), el implementer corrige esa frase y añade una viñeta de F-134: el preproceso estima el fondo
sin la tinta, el enderezado funciona con OpenCV 5 y no hay variables nuevas. Va en un commit aparte en `azure-apps`,
con `git pull --rebase` antes y sin push.

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Qué es C1 | (a) C1 completa: fondo estimado sin tinta (dilatación antes del desenfoque) y punto blanco desde el nivel del papel, §3; (b) C1 literal: solo el punto blanco desde el fondo, medido peor que hoy (contraste 39 ⇒ 27), §1; (c) saltar a C2 | (a) | |
| D2 Referencia de las evals sin valoración | (a) fusionar en `dev` solo T1 (el arreglo del runner) antes de las pasadas de referencia; (b) referencia con el runner de hoy, acotada con `--casos` o pagando la valoración | (a) | |
| D3 Tolerancia de E3 (verdes) | (a) media de V1 y V2 ≥ media de R1 y R2, literal; (b) media de V ≥ la peor de R1 y R2, dentro del ruido medido | (a) | |
| D4 Si C1 no pasa E1–E3 | (a) PARAR e informar; C2 (§6, T11–T13) solo con el OK del humano; (b) el implementer pasa a C2 sin parar | (a) | |
| D5 `azure-apps/albaranes.md` §13 | (a) corregir la frase desfasada de `PREPROCESO_DESKEW` y añadir la viñeta de F-134, en commit aparte; (b) no tocarlo | (a) | |
