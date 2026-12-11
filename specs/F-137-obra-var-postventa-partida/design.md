# F-137 · Obras VAR y de postventa — diseño

**Rigor: `estandar`.** No cumple ningún disparador de `critico` de `CHECKPOINTS.md` («Niveles de rigor»):
- no calcula ni registra dinero: cambia la partida que lee IA1, y una persona la revisa en sv4 antes del alta;
- no escribe en producción ni en lo compartido;
- no toca la seguridad;
- no cambia ningún contrato: ni schema, ni mensajes, ni variables;
- no cambia ninguna puerta.

El riesgo de calidad lo cubren las evals de R11–R13. `config/prompts.yaml` es ruta sensible: hace falta
`progress/evals_F-137.md`.

**Servicios:** sv2 (prompt). Tests de caracterización en comun, sv3 y sv2. Con D1 = (a), **comun no cambia**: el
líder puede quitar `comun` de `servicios` en `features.json` al anotar D1. Sin DDL, sin mensajes, sin variables
nuevas. Despliegue: solo sv2, tras las evals (§7).

## 1. Medida previa (2026-12-11, solo lectura)

- **Albarán de Discoin** (lo midió el líder): obra VAR, 12 líneas, todas sin `codigo_imputacion` en el merge.
- **Obra VAR** (`/api/sigrid/partidas?obra=VAR` de sv4): 125 hojas en los capítulos CD, CI y CP. En CD hay trabajos
  pequeños numerados; el cod `30` es la hoja `CD.30`, con `cod_repetido: false`.
- **Data mart** (`sigrid_dm`, `build_compras` y `build_postventa` del 2026-12-11 a las 03:34 y 04:06 UTC; solo
  cuentas, sin importes):
  - **POSTV2** (empresa 1): 252 partidas.
    - 90 se llaman como la obra reparada: 84 con la forma `0NNN`, 3 `0NNN-B`, 2 `0NNNB` y 1 con un espacio final.
    - El resto son CI/CP (`postventa.partida_obra_origen`).
  - **Líneas de albarán en Sigrid**:
    - POSTV2: 14.813 en total, el 95 % a una partida con nombre de obra. Solo 137 de 3.934 albaranes reparten sus
      líneas en varias partidas. En 2026 hay 932 albaranes, de 151 proveedores, con 15 contratos.
    - VAR: 60 albaranes en 2026, de 28 proveedores, con 5 contratos.
    - POSTV (sin «2»): ningún albarán desde 2024.
  - **En sv4 no hay ningún albarán de POSTV2** (dato del líder). O no llegan al buzón, o llegan y hoy se imputan a la
    obra reparada. Es la pregunta P1 (§9).

## 2. Ficheros

**A modificar**
- `services/albaranes-api/config/prompts.yaml`, `albaran_factura_es.task`. Dos cambios:
  - la viñeta `obra_codigo` (R3) y la sección nueva `## Obras contenedor: VAR y postventa` (R1, R2, R4), justo
    después de esa viñeta y antes de `## Obras entre las que elegir`;
  - en el bloque del correo (R6), una viñeta nueva tras «Del correo SOLO se lee el código de OBRA…».
- `docs/ARCHITECTURE.md`: regla 30 (R14), tras la 29.

**A crear** (tests)
- `services/albaranes-api/tests/test_f137_prompt_obras_contenedor.py`: R1–R7, con el patrón de
  `test_f051_prompt_partida.py`, es decir, texto plano del YAML y un cliente espía para fase 1 y los cuatro de fase 2.
- `services/albaranes-api/tests/test_f137_origen_datos_var.py`: R8, con `sellar_origen_datos` y
  `obras_conocidas` sintéticas.
- `services/albaranes-comun/tests/test_f137_partida_obra_contenedor.py`: R9, con `ListaPartidasObra.desde_filas` y
  filas sintéticas (ide, padide, cod, res inventados). La obra se toma de `CODIGOS_OBRA_SIN_CERO`, sin literal:
  la guarda R5 de F-070 no mira `tests/`, pero así no se repite.
- `services/albaranes-persistencia/tests/test_f137_codigo_imputacion.py`: R10.

**NO se tocan**
- `ruesma_comun/obras/codigo.py`: `CODIGOS_OBRA_SIN_CERO` sigue `{VAR, POSTV2}`, y POSTV no entra.
- `ruesma_comun/sigrid/partidas.py`, `origen_datos_resolver.py`, `origen_datos.py`, `albaran_extraction_service.py`
  y `sigrid_api_obras_client.py`. La lista de obras de IA1 sigue sin VAR/POSTV2; la sección de R1 lo dice.
- `revision_rules.yaml` y los cuatro prompts de fase 2: reciben la regla por `{prompt_fase_1}` (R7).
- `domain/models/albaran_models.py`, sv3, sv4, sv5, sv6, sv9 e infra.

## 3. Aguas abajo: lo que ya funciona y no cambia

| Paso | Qué hace hoy con obra `VAR` y `codigo_imputacion` = `30` | ¿Cambia? |
|---|---|---|
| sv2, resolver F-048 | Sella la obra; no mira la partida | No (R8 lo fija) |
| sv3 | `normalize_codigo_imputacion("30")` = `30`; `"5"` = `05`. Canoniza la obra a `VAR` (F-070); la red de obra y la búsqueda de contratos la aceptan | No (R10) |
| sv6 | `normalizador_partidas`: `resolver_partida_obra` contra la lista de la obra VAR (`CachePartidasObra`, que canoniza `VAR`). `30` exacta ⇒ partida final `30`. Fuera de lista o ambigua ⇒ como hoy (F-117, revisión). No es almacén: la línea trae partida | No (R9) |
| sv5 (IA3/IA4) | Casa con el contrato de VAR si lo hay (5 en 2026); sin contrato, como cualquier albarán sin contrato | No |
| sv4 | Pinta `CD.30` (`mostrar_partida`, F-098); el combo ofrece las 125 hojas de VAR | No |
| sv9 | Manda `partida` = `codigo_partida_final` (`30`), `cod_obra` = `VAR` (F-070). `30` no está repetido en VAR, así que sigrid-api no da `partida_ambigua` | No |

En POSTV2 es la misma cadena: `0489` exacta, y `489` normalizada a `0489`.

**«Sin partida es almacén»** no cambia: si IA1 no aplica el número, las líneas van a almacén como hoy y el revisor
las corrige en sv4 («Almacén a todas» o el combo).

## 4. Texto de la sección (borrador para el implementer)

El implementer lo pega con este sentido. Los tests de R1–R6 fijan las frases clave, no la redacción entera.

```
## Obras contenedor: VAR y postventa
- VAR y POSTV2 son obras válidas aunque no estén en la lista de obras de abajo.
- Si en la casilla de obra, sección o cabecera pone «VAR» seguido de un número («VAR 30», «VAR-30», «VAR.30»),
  la obra es VAR: cabecera.obra_codigo = "VAR". El número es el código de imputación de documento: escribe solo
  el número («30»), nunca «CD.30» ni «VAR 30».
- Si es una obra de postventa con su número de obra («POSTV2 0489», «POSTV 489», «postventa 489»,
  «post-venta 0593B»), la obra es POSTV2: cabecera.obra_codigo = "POSTV2". El número de obra es el código de
  imputación de documento, con 4 cifras y el 0 inicial («489» ⇒ «0489»), conservando la letra final si la tiene.
  Un número de obra sin ninguna mención de postventa es esa obra, no POSTV2.
- Ese código de documento sigue las reglas de «Código de imputación manuscrito»: va a todas las líneas sin código
  propio; una línea con su propio código manuscrito lleva el suyo; portes y complementos, el de su base.
```

En el bloque del correo, R6 dice lo mismo para «VAR 30» y «postventa 0489», con esta precedencia:
- en `obra_codigos`, solo `VAR` o `POSTV2`;
- el número, como código de documento solo si el papel no trae ninguno.

## 5. Riesgos

- **Falsos positivos de VAR**: «VAR» en la descripción de una línea («VARILLA», «varios»). Se mitiga así:
  - la regla solo mira la casilla de obra o sección y la cabecera;
  - R12 pide que ningún caso del banco pase a VAR/POSTV2 en `comparar_obra`.
- **Postventa sin mención de postventa** (solo «0489»): no se distingue de la obra 0489 y queda como hoy. Si P1 dice
  que llegan así, lo resuelve el correo (D4) o una feature aparte.
- **Partidas de POSTV2 con letra** (`0593-B`): una lectura `0593B` casa por `normalizar_partida`, pero `593B` no. Va a
  revisión (fuera de lista), sin inventar nada. Son 5 de 90 partidas.
- **IA1 escribe «VAR 30» en `codigo_imputacion`**: sv3 lo deja en `VAR30`, sv6 lo da fuera de lista y la línea va a
  revisión. R1 prohíbe la forma y R11 lo mide.
- **IA2 lo deshace**: no tiene ninguna regla de obra ni de imputación activa (`revision_rules.yaml` solo tiene
  `importe_minimo`, `unidad_medida_camion` y `proveedor_emisor`). R12 corre también IA2.
- **F-049 (pendiente)**: su §9 de `azure-apps/albaranes.md` dice «quedan fuera … `POSTV`, `VAR`». Es anterior a
  F-070. Quien retome F-049 debe conservar VAR y POSTV2 (F-070 y F-137). Lo anota la regla 30.

## 6. Evals (R11–R13; comandos de pago, los lanza el humano)

**Caso nuevo (D5 a).** El líder:
- deja el PDF en `evals/inputs/albaranes/<caso_id>.pdf`, ignorado por git. `caso_id` es el siguiente libre del
  prefijo de su familia;
- añade en `IA1_extraccion.xlsx` la cabecera con `obra_codigo` = `VAR` y el resto `?`, y 12 líneas con `num_linea`
  1–12, `codigo_imputacion` = `30` y el resto `?`;
- ejecuta `python -m evals.conversor`.

El fixture solo lleva `caso_id`, fichero, `num_linea`, `VAR`, `30` y los centinelas `?`: ni precios, ni importes, ni
descripciones. La entrada de `mapa_casos.json` lleva CIF y número como las demás (F-011 D1). Si el humano no la
quiere, se deja fuera del mapa: el runner no la necesita.

Los comandos:
- **Referencia y rama, el mismo día.** Con `GEMINI_MODEL`/`OPENAI_MODEL` fijados a los de producción (memoria
  «evals locales»), en `dev` y en la rama:
  `python -m evals.runner --con-llm --fases IA1,IA2 --feature F-137`
  - R11: el caso nuevo sin críticos y con 0 avisos de `codigo_imputacion`.
  - R12: ningún crítico nuevo en la rama.
- **Obra.** `python -m evals.comparar_obra --casos <todos> --variante ambas --repeticiones 1 --resumen
  progress/comparar_obra_F-137.md`. Ninguno pasa a VAR/POSTV2, y el caso nuevo sale VAR en la rama.
- La pasada completa de `harness/rutas_sensibles.json` es `aviso`. Se documenta en `progress/evals_F-137.md` con las
  dos pasadas de arriba.

## 7. Despliegue (humano)

Primero en local con Azurite (memoria «probar en local antes de producción»): el PDF de Discoin por el pipeline
local. En sv4 hay que ver obra VAR, `CD.30` en las 12 líneas y la partida final `30` tras valorar. Después,
`.\infra\deploy.ps1 -Only sv2` y `.\check_deploy.ps1`. Solo sv2: el prompt viaja en su imagen. Vuelta atrás: la
imagen anterior de sv2.

## 8. Frontera

**¿Cruza la frontera del proyecto? No.** No cambia ningún endpoint, tabla, columna, variable ni mensaje. sv9 sigue
llamando a `sigrid/albaran` con los mismos campos, ahora con más líneas con partida en VAR y POSTV2.
`azure-apps/albaranes.md` no cambia. Sobre su §9 (F-049, pendiente) solo hay una nota en el riesgo F-049 de §5, para
quien retome F-049; no se toca ahora.

## 9. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Dónde vive la regla | (a) solo en el prompt de IA1, texto literal en `prompts.yaml`; (b) prompt con un marcador `{obras_contenedor}` generado desde `ruesma_comun.obras` (una fuente, como F-064); (c) (a) más una red determinista en sv2 que parta «VAR nn» de `obra_codigo` | (a): criterio del humano (la IA interpreta); (b) solo compensa si hay más obras contenedor; (c) es la regex que el humano no quiere | |
| D2 Postventa | (a) cualquier mención de postventa («POSTV2», «POSTV», «postventa», «post-venta») + número ⇒ POSTV2 y partida = número a 4 cifras con 0 (letra conservada); (b) solo con «POSTV2»/«POSTV» escrito; (c) postventa fuera de F-137, solo VAR | (a), pendiente de P1–P2 | |
| D3 Línea con código propio además del de la obra | (a) manda el de la línea (código de documento de F-051, D9); sv6 lo valida contra la obra y lo de fuera de lista va a revisión; (b) manda el de la obra en todas las líneas («imputar a la partida 30 todo»); (c) manda el de la línea y la línea va siempre a revisión | (a) | |
| D4 «VAR 30» o «postventa 0489» en el CORREO | (a) la obra sale por F-048 (`obra_codigos` = `VAR`) y el número va como código de documento solo si el papel no trae ninguno (única excepción a «del correo, nunca la partida»); (b) del correo solo la obra, y las líneas sin código del papel van a almacén; (c) correo fuera de F-137 | (a) | |
| D5 Caso de eval | (a) solo `obra_codigo` y `codigo_imputacion` comparados, el resto `?`; `codigo_imputacion` sigue laxo y se exigen 0 avisos en el caso; (b) caso completo como los demás (cantidades, descripciones); (c) (a) + criticidad por caso en `evals/` (código nuevo) | (a) | |

**Preguntas para el humano** (no bloquean la (a) de D1, D3, D4 y D5; sí afinan D2):
- **P1.** ¿Llegan al buzón albaranes de postventa? En Sigrid hay 932 de POSTV2 en 2026 y en sv4 ninguno. Si llegan,
  hoy irían a la obra reparada.
- **P2.** ¿Cómo se escribe la postventa en el papel y en el correo? (`POSTV2 0489`, «Postventa 489», `PV 489`, solo
  `0489`…). Y la partida, ¿es siempre la obra reparada (4 cifras, a veces `-B`)? El data mart dice que sí en el 95 %
  de las líneas.
- **P3.** Un albarán de postventa que va a CI/CP de POSTV2 (162 partidas): ¿llega con el código CI/CP manuscrito
  (D3 a lo cubre) o sin código?
