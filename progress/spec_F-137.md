<!-- progress/spec_F-137.md -->
# F-137 · Informe del spec-author

2026-12-11. Rama `feature/F-137-obra-var-postventa-partida`, worktree `../albaranes-F-137`. Spec en
`specs/F-137-obra-var-postventa-partida/`:
- requirements: 123 líneas, R1–R14;
- design: 170 líneas;
- tasks: 11 tareas.

`python -m harness.tamano --feature F-137` dice que está dentro de los topes. Estado: `spec_ready`.

No se ha llamado a ninguna IA ni se ha escrito en Azure. Las lecturas fueron estas:
- el código;
- `azure-apps` (`albaranes.md`, `sigrid_api.md`, `datamart_seg_anual.md`);
- el data mart `sigrid_dm` por el MCP, solo con cuentas agregadas, sin importes ni nombres. Es la carga del
  2026-12-11.

## La propuesta en una línea

Solo cambia el **prompt de IA1** (sv2): una sección «Obras contenedor: VAR y postventa». En ella, el número que acompaña
a la obra es un **código de documento** de F-051. Para VAR va tal cual («30»); para POSTV2, a 4 cifras con el 0
(«0489»). Todo lo de aguas abajo ya lo resuelve sin cambios, y la spec solo añade tests de caracterización:
- sv3 normaliza;
- sv6 casa con la lista de la obra (F-076: `30` exacta, `CD.30` y `5` normalizadas);
- sv4 pinta `CD.30` (F-098);
- sv9 manda `30` y `cod_obra` VAR.

## Hallazgos que el líder debe conocer

1. **La lista de obras de IA1 no contiene VAR ni POSTV2**: `filtrar_obras_activas` deja solo códigos de 4 dígitos. La
   sección nueva le dice a IA1 que son válidas igualmente. Para el correo no importa: el resolver valida contra TODAS
   las obras, y ahí sí están.
2. **Correo**: si IA1 metiera «VAR 30» en `obra_codigos`, el resolver lo normaliza a `VAR30` y lo descarta
   (`correo_fuera_de_lista`). Por eso R6 pide solo `VAR`, y R8 lo deja fijado en un test.
3. **Postventa, según el data mart**:
   - POSTV2 tiene 90 partidas con el nombre de la obra reparada (`0NNN`, 5 con `-B`/`B`) y 162 de CI/CP;
   - el 95 % de sus 14.813 líneas de albarán en Sigrid van a una partida con nombre de obra;
   - en 2026 hay 932 albaranes de POSTV2 en Sigrid y **ninguno en sv4**. O no llegan al buzón, o llegan y hoy se
     imputan a la obra reparada (pregunta P1);
   - POSTV (sin «2») no se usa desde 2024: se queda fuera de `CODIGOS_OBRA_SIN_CERO`.
4. **F-049 (pendiente)** excluye VAR y POSTV de las listas de obras en su §9 de `azure-apps/albaranes.md`, lo que
   choca con F-070. La regla 30 de ARCHITECTURE lo anota para quien retome F-049. Ahora no se toca `azure-apps`
   (design §8: no cruza la frontera).
5. **`comun` no cambia** con D1 = (a). El líder puede quitarlo de `servicios` al anotar D1.

## Decisiones abiertas para el humano (design §9)

- **D1**, dónde vive la regla. Recomendado: (a), solo el prompt de IA1, sin regex.
- **D2**, postventa. Recomendado: (a), cualquier mención de postventa con número de obra ⇒ POSTV2 y partida a 4
  cifras. Depende de P1 y P2.
- **D3**, línea con su propio código. Recomendado: (a), manda el de la línea, como en F-051 D9.
- **D4**, «VAR 30» en el correo. Recomendado: (a), la obra por F-048 y el número como código de documento solo si el
  papel no trae ninguno. Es la única excepción a «del correo, nunca la partida».
- **D5**, caso de eval. Recomendado: (a), solo obra y `codigo_imputacion` comparados, el resto `?`, y 0 avisos de
  `codigo_imputacion` en el caso.

Preguntas:
- **P1**: ¿llegan al buzón albaranes de postventa?
- **P2**: ¿cómo se escribe la postventa en el papel y en el correo? ¿La partida es siempre la obra reparada?
- **P3**: un albarán de postventa a CI/CP, ¿trae el código a mano?

## Para el líder

- **T6 es tuya**: el caso de Discoin en el banco. El fixture lleva solo `VAR`, `30` y `?`, sin datos del albarán. La
  entrada de `mapa_casos.json` lleva CIF y número, como las demás; si el humano no la quiere, se omite.
- **De pago, las lanza el humano**: T7 (runner IA1 e IA2, `dev` y rama el mismo día) y T8 (`comparar_obra`, que no
  convierta ninguna obra del banco en VAR o POSTV2). **No se despliega sv2 sin ellas** (R13).
- **T9**: prueba en local con Azurite antes de producción.
- **T10**: solo sv2.

## Enmienda 2026-12-11

Respuestas del humano: D2 = (a) ampliada (guiones; en POSTV2 la partida se busca en las partidas de la obra; en
VAR el número final es la partida), D3 = (b), D4 = (a), D5 = (b). D1 y P1–P3 sin contestar. Spec v2: requirements
149 líneas (R1–R20), design 196 y tasks con 15 tareas. `python -m harness.tamano --feature F-137` en verde. Sigue en
`spec_ready`.

Qué cambia:

- **D1 cambia (revisada, «pendiente de confirmar» en la tabla).** La interpretación la sigue haciendo IA1. La
  **búsqueda de la partida de POSTV2** no la puede hacer el prompt: IA1 no tiene la lista de partidas, y llevársela
  es F-049. La normalización actual tampoco basta, porque no casa `0593-B` con `0593B` ni busca en la descripción.
  Recomendada (a):
  - función pura en comun, `ruesma_comun/sigrid/postventa.py`, con `clave_obra_reparada` y
    `resolver_partida_postventa`;
  - aplicada por **sv6** en el normalizador de F-076, que ya tiene la lista de la obra y fija la partida final que
    leen sv4 y sv9.

  Descartadas: sv3 (sin lista, y escribiría la decisión en la lectura, regla 6) y sv2 (es F-049). VAR no necesita
  código: «30» ya casa exacta.
- **Rigor subido a `critico`** en `features.json`, y servicios con `sv6-valoracion-persist`. Disparador 1:
  - la partida final de POSTV2 la decide ahora código nuevo de sv6;
  - sv9 da de alta el coste contra ella;
  - es el criterio con el que se declararon F-076 y F-117 sobre el mismo fichero.

  Lleva mutación exigida (T8). Si el líder o el humano no lo ven así, se baja a `estandar` en el mismo commit en que
  se confirme D1.
- **Hallazgo sobre «buscar en la descripción»** (data mart, carga del 2026-12-11, solo cuentas):
  - en POSTV2 el código de la obra reparada está en el **COD** de la hoja en las 90 que lo tienen (`0NNN`, `0NNN-B`,
    `0NNNB`);
  - en la descripción casi nunca: 2 de 90 tienen un número y ninguna su propio cod. La descripción es el nombre de la
    obra;
  - por eso la búsqueda (R9) mira primero el cod, por clave (4 cifras, letra con o sin guion, nunca por prefijo:
    `0593` ≠ `0593B`), y después la descripción, con la misma clave y límite de palabra;
  - no encontrada ⇒ revisión (`partida_fuera_de_lista`, más las equivalentes de F-117), nunca almacén. En varias ⇒
    `partida_ambigua_en_obra`, a revisión.

  Conviene que el líder se lo cuente al humano: lo que pidió («en la descripción») se cumple, pero quien encuentra es
  el cod.
- **D3 = (b)**: R4 dice que el código de la obra contenedor va a TODAS las líneas, manuscritas y complementos
  incluidos. R5 añade una frase a la sección de F-051, sin quitarle nada.
- **D4 = (a)** con D3 = (b): el código del correo va a todas las líneas salvo que el papel traiga una obra contenedor
  con su propio código (R6).
- **D5 = (b)**: caso completo, con la cabecera y las 12 líneas (cantidad, unidad, precio, descuentos, importe,
  descripción e imputación `30`). Opcionalmente, `partida_final` = `30` en `RESULTADO_FINAL` (design §6). El fixture
  lo rellena el líder (T9).
- **Nueva D7** (pendiente): una partida de POSTV2 hallada solo por la descripción. Recomendada (a): se aplica sin
  revisión, con el rastro `partida_normalizada`.
- **Nueva T10** (líder, solo lectura): pasar la lista real de POSTV2 por `resolver_partida_postventa` (R18) antes de
  desplegar.
- **Despliegue**: comun ⇒ sv6 ⇒ sv2 (T14).
