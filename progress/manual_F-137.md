# F-137 · Comprobaciones manuales

La T10 pedía dejar los recuentos en `progress/evals_F-137.md`, pero `.gitignore` excluye ese nombre (es el informe del runner, con precios). Por eso van aquí, como en `manual_F-110.md`.

Sin precios, importes ni nombres de obra: solo recuentos y códigos.

## T10 · R18: la lista real de POSTV2 por `resolver_partida_postventa` (líder, solo lectura, 2026-12-12)

**Fuente.** Datamart `sigrid_dm`, `postventa.partida_obra_origen` (empresa 1, obra `POSTV2`), por su MCP de solo
lectura. La lista de partidas no se pudo pedir a sigrid-api con `leer_partidas_obra`, porque su clave está en `.env`
y el líder no lo lee. El datamart es copia de Sigrid, así que los códigos son los mismos. Se conservan tal cual, con
el espacio final de una de las hojas. Hoja = partida sin hijas.

**Lista.**
- 252 partidas: 229 hojas y 23 no hojas.
- 90 hojas con código de obra:
  - 85 de 4 cifras;
  - 2 con la letra pegada (`0NNNB`);
  - 3 con guion (`0NNN-B`);
  - 1 de 4 cifras con un espacio final.
- El resto de hojas son CI, CP y las de los capítulos de reparación de solados.

**Script.** Está en el scratchpad de la sesión, fuera del repositorio. Construye la `ListaPartidasObra` con esas hojas
y llama a `resolver_partida_postventa(lista, lectura, None)` con el comun de la rama.

| Lectura | Casos | Resultado |
|---|---|---|
| El cod de cada hoja de obra | 90 | 89 `exacta`, 1 `normalizada` (la del espacio final); las 90 dan su propia hoja |
| Su forma de 3 cifras (sin el 0) | 90 | 90 `normalizada`, cada una a su propia hoja |
| Con letra: la otra grafía (con o sin guion) | 5 | 5 a su propia hoja (3 `exacta`, 2 `normalizada`) |

**R18: VERDE.** Hay 0 fallos y ninguna ambigua entre los códigos de las hojas. Tampoco casa nunca por prefijo:
- `0593` da `0593`;
- `593B` y `593-B` dan `0593B`.

**Sueltos:**
- `0999` da `fuera_de_lista`;
- `CI.4.18` da `exacta`;
- la lectura vacía da `no_aplica`.

**Observación sobre el paso 3 (D7) y su corrección (D8 = a, 2026-12-13).** Dos hojas citan en su descripción un
número de 3 cifras que no es un código de obra, sino un número de viviendas o de apartamentos. Con la primera pasada
(2026-12-12), una lectura con ese número daba `ambigua`. Con D8 (en la descripción solo cuenta `0NNN`), la segunda
pasada sobre el HEAD `b763a7c6` da `fuera_de_lista` para ese número, y repite intactas las tres filas de la tabla
(90 + 90 + 5, 0 fallos) y los sueltos.

## T9 (R16): caso FER-005 de Discoin en el banco (2026-12-14, líder)

- PDF bajado de sv4 producción (solo lectura, con el OK del humano) a `evals/inputs/albaranes/FER-005.pdf` del árbol
  principal (no versionado). Coincide con lo medido: «VAR 30» manuscrito en Sección/Obra, 12 líneas, el total impreso
  cuadra con la suma de los importes.
- `IA1_extraccion.xlsx`, pestaña Ferreteria (copia previa en `ground_truth/copias/`): cabecera con `obra_codigo` = `VAR`,
  `obra_nombre` = `?`, `forma_pago` vacía (no impresa); 12 líneas con `codigo_imputacion` = `30`, `unidad` = `?`
  (no impresa), sin descuentos. Las 2 filas con artículo «*» e importe 0 (dirección y teléfono de entrega) no son líneas.
- `python -m evals.conversor --ground-truth <árbol principal>` en la rama: el barrido de C3 bis no aborta. Solo se
  versiona IA1 (`FER-005.json` nuevo; las demás, `sha256_libro`). El conversor reescribía también 61 fixtures de IA4
  porque `IA4_conciliacion.xlsx` del árbol principal (editado el 2026-11-13) no coincide con lo versionado: deshecho,
  no es de F-137.
- `cargar_fixtures(evals/fixtures, "IA1")`: 61 casos, FER-005 con 12 líneas, todas `30`, obra `VAR`. El runner
  determinista no evalúa IA1 (solo IA3, IA4 y E2E); la evaluación de IA1 es T11, de pago.
