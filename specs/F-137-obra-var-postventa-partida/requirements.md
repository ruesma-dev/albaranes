# F-137 · Obras VAR y de postventa: el número que acompaña a la obra es la partida de todas las líneas — requisitos

Rigor **estandar**. Servicio que cambia: **sv2-api** (solo el prompt de IA1, `config/prompts.yaml`). Tests de
caracterización en **comun**, **sv3** y **sv2**, sin código de producción nuevo fuera del prompt. Además, un caso
nuevo en el banco de `evals/`. Prioridad 1. Diseño, medida previa y decisiones D1–D5: `design.md`.

## Origen y regla del humano (2026-12-11)

Llegó un albarán de Discoin con «VAR 30» escrito a mano en «Sección/Obra». Regla literal: la app «debe entender que
es obra de código VAR e imputar a la partida 30 todo. Es como las obras de postventa». Hoy IA1 lee «VAR» como obra
(F-070 la canoniza) y descarta el «30»: las 12 líneas llegan sin `codigo_imputacion` y van a almacén.

La interpreta **IA1, con la regla en su prompt**, como F-048 con la obra del correo. No hay expresión regular aparte
(D1). Lo de aguas abajo (sv3, sv6, sv4, sv9) ya resuelve «30» contra las partidas de la obra VAR sin cambios
(design §3): por eso aquí solo hay tests de caracterización.

Las **R1–R7** valen tal como están escritas si el humano elige la (a) en D1–D4. Con otra opción, el líder las ajusta
en el mismo commit en que anota la decisión.

## A. El prompt de IA1 (sv2, `config/prompts.yaml`, `albaran_factura_es.task`)

R1. El task de fase 1 debe tener una sección `## Obras contenedor: VAR y postventa`, entre la viñeta `obra_codigo` y
`## Obras entre las que elegir`. Esa sección debe decir lo siguiente:
- VAR y POSTV2 son códigos de obra válidos aunque no figuren en la lista de obras;
- si la casilla de obra o la cabecera traen «VAR» seguido de un número («VAR 30», «VAR-30», «VAR.30»),
  `cabecera.obra_codigo` es `VAR`;
- ese número es el código de imputación de documento: se escribe solo el número («30»), nunca con capítulo ni con la
  obra («CD.30», «VAR 30»).

(capa: unit)

R2. (D2) La misma sección debe decir lo siguiente:
- si la obra es de postventa con un número de obra, `cabecera.obra_codigo` es `POSTV2`. Se reconoce por «POSTV2»,
  «POSTV», «postventa» o «post-venta» junto al número;
- ese número es el código de imputación de documento, a 4 cifras con el 0 inicial («489» ⇒ «0489») y con su letra
  final si la lleva («0593B»);
- un número de obra sin ninguna mención de postventa es la obra de siempre, no POSTV2.

(capa: unit)

R3. La viñeta `obra_codigo` debe conservar su frase actual, «código de 4 números que empieza por 0», y añadir la
excepción de las obras contenedor, remitiendo a la sección de R1. (capa: unit)

R4. (D3) La sección de R1 debe decir que el número de la obra contenedor se comporta como un **código de documento**
de F-051:
- se aplica a todas las líneas que no tengan código propio;
- una línea con su propio código manuscrito lleva el suyo;
- los complementos sin código llevan el de su base.

(capa: unit)

R5. La sección `## Código de imputación manuscrito` debe conservar todas sus viñetas actuales. Siguen en verde, sin
tocarlos, `tests/test_f051_prompt_partida.py` y las frases de `test_f064_prompt_ia1_proveedor.py`. (capa: unit)

R6. (D4) El bloque del correo debe decir lo siguiente:
- si el correo designa una obra contenedor con número («VAR 30», «postventa 0489»), en `lectura_correo.obra_codigos`
  va **solo** el código de la obra (`VAR`, `POSTV2`), nunca el número;
- el número se usa como código de documento **solo si el papel no trae ninguno**;
- la frase «nunca la partida» de F-048 se queda, con esta única excepción escrita junto a ella.

Siguen en verde, sin tocarlos, los tests de `tests/test_f048_r16_prompt_yaml.py`. (capa: unit)

R7. CUANDO sv2 renderiza las instructions de fase 1 y las de los cuatro prompts de fase 2 (`{prompt_fase_1}`), estas
deben contener la sección de R1 entera, sin copia propia en ningún prompt de fase 2. (capa: unit)

## B. Caracterización de lo que no cambia

R8. CUANDO la lectura del correo trae `["VAR"]` y la lista de obras conocidas contiene `VAR`, el resolver de F-048
(`sellar_origen_datos`) debe sellar `correo_unico` con la obra final `VAR`. CUANDO trae `["VAR 30"]`, debe sellar
`correo_fuera_de_lista` y no tocar la obra del papel. Esto deja escrito por qué R6 pide solo el código.
(capa: unit, sv2)

R9. Dada una lista de partidas sintética de una obra contenedor (capítulo `CD` con hojas de cod `30` y `05`, y
capítulos `CI`/`CP`), `resolver_partida_obra` debe dar lo siguiente:
- `30` ⇒ `exacta`, `30`;
- `CD.30` ⇒ `normalizada`, `30`;
- `5` ⇒ `normalizada`, `05`.

Con una lista sintética de postventa (hojas `0489` y `0593B` en `CD`) debe dar lo siguiente:
- `489` ⇒ `normalizada`, `0489`;
- `0489` ⇒ `exacta`.

`mostrar_partida(lista, "30")` debe dar `CD.30`. (capa: unit, comun)

R10. `AlbaranNormalizer.normalize_codigo_imputacion` de sv3 debe dejar `30` ⇒ `30`, `0489` ⇒ `0489`, `0593B` ⇒
`0593B` y `5` ⇒ `05`. (capa: unit, sv3)

## C. Evals (de pago, los lanza el humano)

R11. (D5) El banco debe tener un caso de IA1 nuevo con el albarán de Discoin. Sus valores comparados:
- `obra_codigo` = `VAR` (crítico por el patrón `*obra*`);
- `codigo_imputacion` = `30` en sus 12 líneas (`num_linea` 1–12);
- todo lo demás a `?` (sin precios, importes, cantidades ni descripciones).

CUANDO se corre IA1 sobre ese caso con el prompt de la rama, debe salir:
- sin fallos críticos;
- sin ningún aviso de `codigo_imputacion`.

(capa: integración; MANUAL del humano)

R12. CUANDO se corren IA1 e IA2 sobre el banco entero con la rama, no debe aparecer ningún fallo crítico nuevo
respecto de una pasada de `dev` del mismo día. Y en `evals.comparar_obra`, ningún caso del banco puede pasar a `VAR`
ni a `POSTV2`. (capa: integración; MANUAL del humano)

R13. SI las R11 o R12 no se cumplen, ENTONCES sv2 no se despliega: se ajusta el texto de la sección y se repite.
(capa: integración; MANUAL)

## D. Documentación

R14. `docs/ARCHITECTURE.md` debe tener la regla 30, «Obras contenedor: VAR y postventa». Debe recoger:
- lo que lee IA1 (R1, R2, R4, R6);
- que la resolución a la partida de Sigrid es la de F-076/F-098, sin código nuevo;
- lo que no cambia aguas abajo (design §3).

(capa: unit, revisión del reviewer)

## Fuera de alcance

- Cualquier regla determinista que separe «VAR 30» detrás de IA1 (D1 b/c).
- Las partidas de postventa con letra que se leen sin ella (`593B` frente a `0593-B`): `normalizar_partida` no las
  casa y la línea va a revisión, como hoy (design §5).
- Revalorar o reprocesar los albaranes de VAR ya guardados (se corrigen a mano en sv4).
- Cambiar la lista de obras de IA1 (`filtrar_obras_activas`) para que pinte VAR/POSTV2: lo dice la sección de R1.
