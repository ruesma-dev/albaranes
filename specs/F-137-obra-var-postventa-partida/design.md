# F-137 · Obras VAR y de postventa — diseño (v2, enmienda del 2026-12-11)

**Rigor: `critico`** (subido en la enmienda). Disparador 1 de `CHECKPOINTS.md`: la feature **registra dinero que se
contabiliza**. sv6 decide ahora, con código nuevo, la partida final de las líneas de POSTV2
(`codigo_partida_final`), y sv9 da de alta el coste en Sigrid contra esa partida. Es el mismo criterio con el que
F-076 y F-117 (`normalizador_partidas.py`) se declararon `critico`. Las rutas sensibles
(`config/prompts.yaml` y `albaran-valoracion-persist/application/services/**`) exigen `progress/evals_F-137.md`.

**Servicios:** sv2 (prompt), comun (función nueva) y sv6 (la usa). Sin DDL, sin mensajes, sin variables nuevas.
Despliegue: comun ⇒ sv6 ⇒ sv2 (§7).

## 1. Medida previa (2026-12-11, solo lectura)

- **Discoin** (lo midió el líder): obra VAR, 12 líneas, todas sin `codigo_imputacion` en el merge.
- **VAR** (`/api/sigrid/partidas?obra=VAR` de sv4): 125 hojas en CD, CI y CP. En CD están los trabajos numerados;
  el cod `30` es la hoja `CD.30`, con `cod_repetido: false`.
- **POSTV2** (data mart `sigrid_dm`, `postventa.partida_obra_origen`, carga del 2026-12-11; solo cuentas):
  - empresa 1: 229 hojas y 23 capítulos;
  - **90 hojas llevan el código de la obra reparada en su COD**: 84 `0NNN`, 3 `0NNN-B`, 2 `0NNNB` y 1 con un espacio
    al final;
  - **la descripción de esas hojas casi nunca trae el código**: solo 2 de 90 tienen un número de 3–4 cifras y ninguna
    contiene su propio cod. Lo que trae es el nombre de la obra;
  - la misma obra puede tener dos hojas: `0593` y `0593B`, `0613` y `0613-B`;
  - las otras 139 hojas son CI/CP (costes indirectos de la postventa).
- **Líneas de albarán en Sigrid** (data mart):
  - POSTV2: el 95 % va a una hoja con código de obra; 932 albaranes en 2026, de 151 proveedores;
  - VAR: 60 albaranes en 2026;
  - POSTV: ninguno desde 2024;
  - **sv4 no tiene ningún albarán de POSTV2** (P1).

**Consecuencia para la D2 del humano** («buscar el código de obra en las partidas (en la descripción)»): en Sigrid el
código está en el **cod** de la hoja, no en la descripción. La búsqueda mira primero el cod (por clave, con `-B` y
con 3 cifras) y después la descripción, por si alguna hoja nueva lo trae solo ahí (R9). Con los datos de hoy, el
paso de la descripción no encuentra nada que el del cod no haya encontrado antes; T10 lo comprueba con la lista real.

## 2. D1 revisada: dónde vive cada cosa

La interpretación la sigue haciendo **IA1**:
- qué obra es;
- que «VAR 30» y «POSTV2-0489» son obra más código;
- que el código va a todas las líneas (D3 = b).

La **búsqueda en la lista de partidas** de POSTV2 no puede hacerla el prompt: IA1 no tiene la lista (llevarla al
prompt es F-049, pendiente). La regla actual de F-076 no basta: `normalizar_partida` casa `489` con `0489`, pero no
`0593-B` con `0593B`, ni nada por descripción. Por eso va en **comun**, función pura
`resolver_partida_postventa`, y la aplica **sv6** en `NormalizadorPartidas`, que ya tiene la lista de la obra
(`CachePartidasObra`) y ya fija la partida final que leen sv4 y sv9 (F-076).

Las otras opciones de D1 se descartan:
- en **sv3**: no tiene la lista de partidas y escribiría la decisión en `codigo_imputacion`, que es la lectura
  (regla 6);
- en **sv2**: necesita la lista de partidas, que es F-049.

VAR no necesita código nuevo: «30» ya casa exacta en VAR (R15).

## 3. Ficheros

**A crear**
- `services/albaranes-comun/ruesma_comun/sigrid/postventa.py`, con dos funciones:
  - `clave_obra_reparada(texto) -> str | None` (R8);
  - `resolver_partida_postventa(lista: ListaPartidasObra, lectura, alm) -> ResolucionPartida` (R9).

  Son puras; reutilizan `resolver_partida_obra`. El patrón de la descripción es: código de obra entre límites que no
  sean letra ni dígito, 3–4 cifras, letra opcional separada o no por `-`. Se exportan en `ruesma_comun/sigrid/__init__.py`.
- Tests:
  - `albaranes-comun/tests/test_f137_postventa.py` (R8–R10, R15 de comun; la obra con `es_obra_postventa`, sin
    literal);
  - `albaran-valoracion-persist/tests/test_f137_normalizador_postventa.py` (R11–R13);
  - `albaranes-persistencia/tests/test_f137_codigo_imputacion.py` (R15 de sv3);
  - `albaranes-api/tests/test_f137_origen_datos_var.py` (R14);
  - `albaranes-api/tests/test_f137_prompt_obras_contenedor.py` (R1–R7, con el patrón de `test_f051_prompt_partida.py`).

**A modificar**
- `ruesma_comun/obras/codigo.py` y `obras/__init__.py`:
  - `OBRA_POSTVENTA` y `OBRA_VARIOS`, con `CODIGOS_OBRA_SIN_CERO = frozenset({OBRA_VARIOS, OBRA_POSTVENTA})`. El
    conjunto no cambia y el test de F-070 sigue igual;
  - `es_obra_postventa(codigo) -> bool`, que hace `canonizar_codigo_obra(codigo) == OBRA_POSTVENTA`.

  Los literales siguen viviendo solo ahí (F-070 R5). La versión de comun sube según su convención.
- `albaran-valoracion-persist/application/services/normalizador_partidas.py`: en `normalizar`, si
  `es_obra_postventa(obra)`, se usa `resolver_partida_postventa` en vez de `resolver_partida_obra`. Lo demás, igual:
  copia del sobre, F-117 sobre `fuera_de_lista` y `anotar` con los mismos motivos.
- `albaranes-api/config/prompts.yaml` (`albaran_factura_es.task`):
  - la viñeta `obra_codigo` (R3);
  - la sección nueva (R1, R2, R4), entre esa viñeta y `## Obras entre las que elegir`;
  - una frase en `## Código de imputación manuscrito` (R5);
  - una viñeta en el bloque del correo (R6).
- `docs/ARCHITECTURE.md`: la regla 30 (R20), tras la 29.

**NO se tocan**
- `ruesma_comun/sigrid/partidas.py`: `resolver_partida_obra` y `equivalentes_partida` quedan como están.
- `origen_datos.py` y `origen_datos_resolver.py`: R14 solo los caracteriza.
- `albaran_extraction_service.py`, `sigrid_api_obras_client.py` (la lista de obras sigue sin VAR/POSTV2),
  `revision_rules.yaml` y los prompts de fase 2, que reciben la regla por `{prompt_fase_1}`.
- El schema de sv2, sv3, sv4, sv5 e infra.
- sv9 no se toca: manda `codigo_partida_final` tal cual.

## 4. Aguas abajo

| Paso | VAR (`30`) | POSTV2 (`0489`, `593-B`) | ¿Cambia? |
|---|---|---|---|
| sv2, resolver F-048 | Sella la obra VAR | Sella la obra POSTV2 | No (R14) |
| sv3 | `30` ⇒ `30`; obra `VAR` (F-070) | `0489` ⇒ `0489`; `593-B` ⇒ `593.B` | No (R15) |
| sv6 | `resolver_partida_obra`: exacta `30` | `resolver_partida_postventa`: `0489`; `593.B` ⇒ `0593B` por clave | **Sí, solo POSTV2** (R11) |
| sv5 (IA3/IA4) | Contrato si lo hay | Igual | No |
| sv4 | Pinta `CD.30` (F-098) | Pinta el código completo de la hoja | No |
| sv9 | `partida` = `30`, obra `VAR` | `partida` = cod de la hoja | No |

«Sin partida es almacén» no cambia. Si IA1 no pone el código, las líneas van a almacén como hoy. Si lo pone y no se
encuentra, van a revisión (`partida_fuera_de_lista`), nunca a almacén.

## 5. Texto de la sección (borrador para el implementer)

```
## Obras contenedor: VAR y postventa
- VAR y POSTV2 son obras válidas aunque no estén en la lista de obras de abajo.
- «VAR» seguido de un número, separado por espacio, guion o punto («VAR 30», «VAR-30», «VAR.30»), en la casilla de
  obra, sección o cabecera: la obra es VAR (cabecera.obra_codigo = "VAR") y el número es la partida. Escribe solo el
  número («30»), nunca «CD.30» ni «VAR 30».
- «POSTV2» o «POSTV» seguido del código de una obra, separado por guion o espacio («POSTV2-0489», «POSTV-489»,
  «POSTV2 0593-B»), o «postventa» con ese código: la obra es POSTV2 (cabecera.obra_codigo = "POSTV2") y el código de
  la obra reparada es el codigo_imputacion, con 4 cifras y el 0 inicial («489» ⇒ «0489») y la letra final como esté
  escrita. Un número de obra sin mención de postventa es esa obra, no POSTV2.
- En una obra contenedor su código es el codigo_imputacion de TODAS las líneas y de sus complementos: en ese campo
  sustituye al código manuscrito que traiga una línea. (Redacción final de T11c en §10.)
```

El bloque del correo dice lo mismo para el correo (R6): en `obra_codigos` solo `VAR`/`POSTV2`, y el código del correo
solo si el papel no trae una obra contenedor con el suyo.

## 6. Evals (R16–R19; las de pago las lanza el humano)

**Caso de Discoin, completo (D5 = b).** El líder:
- pone el PDF en `evals/inputs/albaranes/<caso_id>.pdf` (`caso_id`: el siguiente libre del prefijo de su familia);
- en `IA1_extraccion.xlsx`, como los demás, rellena:
  - la cabecera: `proveedor_cif`, `proveedor_nombre`, `numero_albaran`, `fecha`, `obra_codigo` = `VAR`, y
    `forma_pago` y el pie si están impresos;
  - las 12 líneas: `num_linea`, `descripcion_esperada`, `cantidad`, `unidad`, `precio_unitario`, `descuentos`,
    `importe` y `codigo_imputacion` = `30`;
- si quiere vigilar también la partida valorada, rellena en `RESULTADO_FINAL.xlsx` `partida_final` = `30` en las 12
  líneas (crítico);
- ejecuta `python -m evals.conversor` y mira el resultado del barrido de F-011.

Comandos, con `GEMINI_MODEL`/`OPENAI_MODEL` de producción:
- en `dev` y en la rama, el mismo día: `python -m evals.runner --con-llm --fases IA1,IA2 --feature F-137` (R16, R17);
- `python -m evals.comparar_obra --casos <todos> --variante ambas --repeticiones 1 --resumen
  progress/comparar_obra_F-137.md` (R17).

**R18, solo lectura**: un script en el scratchpad pide la lista de POSTV2 por `leer_partidas_obra` (sigrid-api, las
credenciales en la consola) y pasa cada cod de código de obra, y su forma de 3 cifras, por
`resolver_partida_postventa`.

POSTV2 no tiene caso en el banco porque no hay ningún albarán real; lo cubren R10 y R18.

## 7. Despliegue (humano)

1. Prueba en local con Azurite: el PDF de Discoin, y en sv4 obra VAR y `CD.30` en las 12 líneas.
2. `.\infra\deploy.ps1 -Only sv6`, `.\check_deploy.ps1` y después `-Only sv2`.

sv6 va primero porque es inocuo sin lecturas de POSTV2. sv3, sv4 y sv9 llevan comun pero no usan la función nueva.
Vuelta atrás: las imágenes anteriores, en orden inverso.

## 8. Riesgos

- **Falsos positivos de VAR o postventa**: «VAR» en una descripción («VARILLA»). La regla mira solo la casilla de
  obra o sección y la cabecera; R17 lo mide en todo el banco.
- **D3 = b pisa códigos de línea buenos**: en VAR, una línea con `CI.01.02` manuscrito pasa a `30`. Es la regla del
  humano, y el revisor la cambia en sv4.
- **Descripción que cita otra obra** («repaso como en 0489»): con dos hojas, `ambigua`, a revisión. Con una sola,
  normalizada sin revisión: es la D7.
- **Números que no son obra en la descripción** («131 VIV.»): con D8 = (a) no cuentan; solo la forma `0NNN`
  (T10, 2026-12-12: dos hojas reales citan el mismo recuento de viviendas).
- **IA1 escribe «VAR 30» o «POSTV2-0489» en `codigo_imputacion`**: sv3 lo deja como `VAR30` o `POSTV2.0489`, y
  `clave_obra_reparada` da `None`. Va a revisión (fuera de lista). R1 y R2 lo prohíben y R16 lo mide.
- **F-049 (pendiente)**: su §9 de `azure-apps/albaranes.md` excluye VAR y POSTV. Quien la retome debe conservarlas
  (F-070, F-137). Lo anota la regla 30.

## 9. Frontera

**¿Cruza la frontera del proyecto? No.** No cambian endpoints, tablas, columnas, variables ni mensajes. sv9 llama a
`sigrid/albaran` con los mismos campos. `azure-apps/albaranes.md` no se toca. La contradicción con su §9 (F-049) se
anota en la regla 30 para quien retome F-049.

## 10. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 (revisada) Dónde vive cada cosa | (a) IA1 interpreta (prompt) y la búsqueda de la partida de POSTV2 es código en comun, aplicado por sv6 (§2); (b) búsqueda en sv3 al persistir; (c) solo prompt, con la normalización actual (no resuelve `-B` ni descripción); (d) lista de partidas en el prompt de sv2 (F-049) | (a) | (a), humano 2026-12-12, con rigor `critico` (añade comun y sv6) |
| D2 Postventa | (a) mención de postventa + código de obra ⇒ POSTV2, partida = la obra a 4 cifras; (b) solo «POSTV2»/«POSTV» escrito; (c) fuera de F-137 | (a) | (a) ampliada: guion o espacio entre POSTV/POSTV2 y la obra («POSTV2-0489», «POSTV-489»); en POSTV2 la partida se busca en la lista de partidas de la obra (cod y descripción, R9); en VAR el número final es la partida |
| D3 Línea con código propio | (a) manda el de la línea; (b) manda el de la obra contenedor en todas; (c) el de la línea, a revisión | (a) | (b) |
| D4 Obra contenedor en el CORREO | (a) obra por F-048 y el código a las líneas si el papel no trae el suyo; (b) solo la obra; (c) fuera | (a) | (a) |
| D5 Caso de eval | (a) solo obra e imputación; (b) caso completo como los demás; (c) (a) + criticidad por caso | (a) | (b) |
| D7 Partida de POSTV2 hallada solo por la descripción | (a) se aplica sin revisión, con el rastro `partida_normalizada`; (b) se aplica y va a revisión | (a): coincidencia exacta y única de clave, y hoy no ocurre (§1) | (a), humano 2026-12-12 |
| D8 Qué cuenta como código de obra en la descripción (paso 3 de R9; sale de T10 y de la review) | (a) solo `0NNN` con letra opcional, como lo escribe Sigrid; (b) lo hallado por la descripción va a revisión; (c) 3 o 4 cifras, como hasta ahora | (a): T10 mostró que los únicos números de 3 cifras de las descripciones reales son recuentos de viviendas | (a), humano 2026-12-13 |

**Preguntas:**
- **P1.** ¿Llegan albaranes de postventa al buzón? En Sigrid hay 932 en 2026; en sv4, ninguno. **Contestada (2026-12-12): sí llegan.** Hoy se imputan a mano (VAR y POSTV2 ya se eligen en la ficha, F-070); el primero real que llegue se añade al banco como segundo caso.
- **P2.** ¿La partida de POSTV2 es siempre la de la obra reparada? En el 95 % de las líneas de Sigrid, sí.
- **P3.** Un albarán de postventa que va a CI/CP: con D3 = b, el código de obra manda igualmente. **Aceptada (2026-12-12).**

**R4, redacción final (T11b/T11c, 2026-12-15/16).** Decisión del humano del 2026-12-15: un precio manuscrito NO es
precio del albarán (valorarlo queda para F-140). GEN-003 mostró que «también a las que traen un código manuscrito
propio… manda sobre cualquier otro» llevaba a IA1 a leer las cifras a mano de PRECIO/NETO. El prompt dice ahora:
«En una obra contenedor su código es el codigo_imputacion de TODAS las líneas del albarán y de sus complementos: en ese
campo sustituye al código manuscrito que traiga una línea.» y «Esta regla solo decide cabecera.obra_codigo y
codigo_imputacion. Las cifras escritas a mano en las columnas de precio, neto o importe no son precio ni importe del
albarán: esos campos se rellenan con las reglas generales de este prompt.» D3 = b no cambia para la imputación.

**Correcciones de texto** (aceptadas por escrito por el humano el 2026-12-14; sin cambio de comportamiento, el
código ya hacía esto; motivo en la review pasada 1, puntos 1 y 2):
- **R9, paso 4**: decía «si no, `fuera_de_lista`»; ahora devuelve lo del paso 1, que puede ser `ambigua` (encaja con
  §3, «lo demás, igual»). Tests: `test_f137_r9_lectura_sin_clave_no_busca_y_conserva_f076` y `…_con_clave_y_sin_hoja_…`.
- **R10**: «dos hojas `0489`» no podía darse (con cods iguales F-076 ya da `normalizada`); ahora son dos hojas de cod
  distinto con la clave `0489` (`0489` y `0489 `). Test: `test_f137_r10_dos_hojas_con_la_misma_clave_es_ambigua`.
