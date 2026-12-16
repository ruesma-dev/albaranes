# F-137 · Obras VAR y de postventa: el código de la obra contenedor va a todas las líneas — requisitos

Rigor **critico** desde la enmienda del 2026-12-11 (motivo en la cabecera de design). Servicios: **sv2-api** (prompt
de IA1), **comun** (búsqueda de la partida de postventa) y **sv6-valoracion-persist** (la aplica). Además, un caso
nuevo en `evals/`. Prioridad 1. Diseño, medida y decisiones: `design.md`.

## Origen y reglas del humano (2026-12-11)

Llegó un albarán de Discoin con «VAR 30» escrito a mano en «Sección/Obra». La regla, literal: la app «debe entender
que es obra de código VAR e imputar a la partida 30 todo. Es como las obras de postventa». Hoy IA1 lee «VAR» como obra
(F-070 la canoniza) y descarta el «30»: las 12 líneas llegan sin `codigo_imputacion` y van a almacén.

Respuestas del humano a la spec v1:
- **D2**: «a y además que tenga guiones para separar código de POSTV del código de la obra. En POSTV2 se indica el
  código POSTV2 y el de la obra, por lo que hay que buscar el código de obra en las partidas (en la descripción). En
  VAR el código final indica el número de partida.»
- **D3**: (b), el código de la obra contenedor manda en **todas** las líneas. **D4**: (a). **D5**: (b).

**IA1 interpreta** el papel y el correo con la regla en su prompt (sin expresiones regulares sobre lo leído); la
**búsqueda en la lista de partidas** de POSTV2 es código en comun que aplica sv6 (D1 revisada = a, decidida el 2026-12-12).

## A. El prompt de IA1 (sv2, `config/prompts.yaml`, `albaran_factura_es.task`)

R1. El task de fase 1 debe tener una sección `## Obras contenedor: VAR y postventa`, entre la viñeta `obra_codigo` y
`## Obras entre las que elegir`. La sección debe decir lo siguiente:
- VAR y POSTV2 son obras válidas aunque no estén en la lista de obras.
- Puede aparecer «VAR» seguido de un número, separado por espacio, guion o punto («VAR 30», «VAR-30», «VAR.30»), en
  la casilla de obra o sección o en la cabecera. Entonces `cabecera.obra_codigo` es `VAR` y el número es la partida.
- De ese número se escribe solo el número («30»), nunca «CD.30» ni «VAR 30».

(capa: unit)

R2. La misma sección debe decir lo siguiente:
- Puede aparecer «POSTV2» o «POSTV» seguido del código de una obra, separado por guion o espacio («POSTV2-0489»,
  «POSTV-489», «POSTV2 0593-B»). También «postventa» o «post-venta» con ese código. Entonces `cabecera.obra_codigo` es
  `POSTV2`.
- El código de la obra reparada va como `codigo_imputacion`, con 4 cifras y el 0 inicial («489» ⇒ «0489»). Si lleva
  letra final, se conserva tal como está en el papel («0593-B», «0593B»).
- Un número de obra sin ninguna mención de postventa es esa obra, no POSTV2.

(capa: unit)

R3. La viñeta `obra_codigo` debe conservar su frase actual, «código de 4 números que empieza por 0». Debe añadir la
excepción de las obras contenedor, remitiendo a la sección de R1. (capa: unit)

R4. (D3 = b) La sección de R1 debe decir que el código de la obra contenedor es el `codigo_imputacion` de **todas** las
líneas y de sus complementos: sustituye al manuscrito de la línea solo en ese campo. La regla solo decide `obra_codigo`
e imputación; las cifras a mano de precio, neto o importe no son precio ni importe (humano 2026-12-15, design §10). (capa: unit)

R5. La sección `## Código de imputación manuscrito` debe conservar todas sus viñetas y añadir una sola frase, que
remita a R4 para las obras contenedor. Siguen en verde, sin tocarlos, `tests/test_f051_prompt_partida.py` y
`test_f064_prompt_ia1_proveedor.py`. (capa: unit)

R6. (D4 = a) El bloque del correo debe decir lo siguiente:
- Si el correo designa una obra contenedor con su código («VAR 30», «POSTV2-0489»), en `lectura_correo.obra_codigos`
  va **solo** `VAR` o `POSTV2`.
- El código que acompaña a la obra va a todas las líneas (R4) solo si el papel no trae una obra contenedor con su
  propio código. Si la trae, manda el del papel.
- La frase «nunca la partida» de F-048 se queda, con esta única excepción escrita junto a ella.

Siguen en verde, sin tocarlos, los tests de `tests/test_f048_r16_prompt_yaml.py`. (capa: unit)

R7. CUANDO sv2 renderiza las instructions de fase 1 y las de los cuatro prompts de fase 2 (`{prompt_fase_1}`), estas
deben contener la sección de R1 entera, sin copia propia en ningún prompt de fase 2. (capa: unit)

## B. La partida de postventa en la lista de la obra (comun)

R8. `clave_obra_reparada(texto)` debe dar la clave de comparación de un código de obra: NFKC, mayúsculas, sin nada
que no sea letra o dígito; 3 o 4 cifras seguidas, como mucho, de una letra; con 3 cifras, `0` delante.

Ejemplos: `489`, `0489`, `0489 ` ⇒ `0489`; `0593-B`, `0593.B`, `593B`, `0593 b` ⇒ `0593B`; `48`, `12345`,
`CI.4.18`, vacío y `None` ⇒ `None`.

(capa: unit, comun)

R9. `resolver_partida_postventa(lista, lectura, alm)` debe devolver una `ResolucionPartida`, en este orden:
1. Si `resolver_partida_obra` da `exacta` o `normalizada`, eso.
2. Si no, las hojas cuyo **cod** tiene la misma `clave_obra_reparada` que la lectura: con una, `normalizada` con su
   cod; con dos o más, `ambigua`.
3. Si no hay ninguna, las hojas cuya **descripción** contiene un código de obra con esa clave, con límite de palabra
   a cada lado; solo cuenta la forma de Sigrid, `0NNN` y letra opcional, pegada o tras guion («131 viviendas» no; D8).
   Cuenta su `descripcion`, no la agregada. Con una, `normalizada` con su cod (D7); con dos o más, `ambigua`.
4. Si no, lo que dio el paso 1, `fuera_de_lista` o `ambigua`: una lectura que F-076 ve ambigua sigue `ambigua`,
   no pasa a `fuera_de_lista` y F-117 no le cambia la partida (corrección de texto del 2026-12-14, design §10).

Nunca casa por prefijo: `0593` no casa con `0593B`, ni al revés. La lectura vacía o la de almacén dan `no_aplica`.
(capa: unit, comun)

R10. Con una lista sintética de POSTV2, R9 debe dar los resultados de abajo. La lista tiene las hojas `0489`, `0593`,
`0593B` y `0613-B`, una hoja de cod `PV.01` cuya descripción cita `0711`, y hojas CI/CP.
`489` ⇒ `0489`; `0593` ⇒ `0593`; `593-B` ⇒ `0593B`; `0613B` ⇒ `0613-B`; `711` ⇒ `PV.01`; `0999` ⇒
`fuera_de_lista`; y con dos hojas de cod distinto y la misma clave `0489` (`0489` y `0489 `, el caso medido en
Sigrid), `489` ⇒ `ambigua`. (capa: unit, comun)

## C. sv6 aplica la búsqueda (normalizador de F-076)

R11. CUANDO la obra del documento, canonizada, es POSTV2, `NormalizadorPartidas.normalizar` debe resolver cada
lectura con `resolver_partida_postventa`. En cualquier otra obra, VAR incluida, debe seguir con
`resolver_partida_obra`, como hoy. (capa: unit, sv6)

R12. El rastro y la revisión son los de F-076 y F-117, sin motivos nuevos:
- `normalizada` ⇒ `partida_normalizada:<leída>><cod>`, sin revisión;
- `ambigua` ⇒ `partida_ambigua_en_obra`, a revisión;
- `fuera_de_lista` ⇒ primero las equivalentes de F-117 y, si no hay, `partida_fuera_de_lista`, a revisión.

Una línea nunca va a almacén por esta búsqueda. (capa: unit, sv6)

R13. SI la lista de POSTV2 no está disponible, ENTONCES sv6 debe valorar como hoy: `partidas_obra_no_disponibles` y
sin normalizar (F-076 R11). (capa: unit, sv6)

## D. Caracterización de lo que no cambia

R14. El resolver de F-048 debe sellar `correo_unico` y obra `VAR` con `["VAR"]` en `obra_codigos` y `VAR` en las
obras conocidas, y `correo_fuera_de_lista` con `["VAR 30"]`, sin tocar la obra del papel.

(capa: unit, sv2)

R15. Con una lista sintética de VAR (hoja `30` en CD), `resolver_partida_obra` debe dar `exacta` para `30` y
`normalizada` (`30`) para `CD.30`, y `mostrar_partida` debe dar `CD.30`.
`normalize_codigo_imputacion` de sv3 debe dejar `30` ⇒ `30`, `0489` ⇒ `0489` y `0593-B` ⇒ `0593.B` (que sv6 casa por
el paso 2 de R9).

(capa: unit, comun y sv3)

## E. Evals y verificación manual (las de pago, las lanza el humano)

R16. (D5 = b) El banco debe tener un caso de IA1 completo con el albarán de Discoin, como los demás (design §6). Al
correrlo con la rama debe salir sin fallos críticos (obra `VAR`, cantidades, precios e importes) y sin avisos de
`codigo_imputacion` (`30` en las 12 líneas). (capa: integración; MANUAL)

R17. Con IA1 e IA2 sobre el banco entero, la rama no debe dar ningún fallo crítico nuevo frente a `dev`, comparando
pasadas del mismo día. En `evals.comparar_obra`, ningún caso puede pasar a VAR ni a POSTV2. (capa: integración;
MANUAL)

R18. Con la lista real de POSTV2 (solo lectura), `resolver_partida_postventa` debe dar su propia hoja en dos casos:
para el cod de cada hoja cuyo cod es un código de obra, y para la forma de 3 cifras de ese cod. Si sale alguna
ambigua, se lista en el informe. (capa: integración; MANUAL del líder)

R19. SI R16, R17 o R18 fallan, ENTONCES no se despliega. (capa: integración; MANUAL)

## F. Documentación

R20. `docs/ARCHITECTURE.md` debe tener la regla 30, «Obras contenedor: VAR y postventa». Debe recoger R1–R6, R9 y
R11, y lo que no cambia (design §3). (capa: unit, revisión del reviewer)

## Fuera de alcance

Revalorar los albaranes de VAR ya guardados; POSTV (sin «2», sin uso desde 2024); pintar VAR/POSTV2 en la lista de
obras de IA1 (lo dice la sección de R1).
