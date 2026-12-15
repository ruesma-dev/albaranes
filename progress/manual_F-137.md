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

## T11 y T12 (2026-12-15, de pago; gemini-4-argon y gpt-6.1-sol)

Pasada completa (59 casos, IA1 e IA2) en `dev` (`0bc12607`) y en la rama (`f7b13248`), más dos repeticiones (solo IA1)
de los 7 casos con fallos críticos distintos entre `dev` y la rama, y 3 repeticiones de T12 sobre los 6 de residuos que
cambiaban de obra. Informes con valores fuera del repo; aquí solo recuentos.

| Caso | Críticos en `dev` (r1/r2/r3) | Críticos en la rama (r1/r2/r3) | Lectura |
|---|---|---|---|
| FER-005 (Discoin) | — (sin fixture en `dev`) | 1/0/0, número de albarán | ruido; obra VAR y `30` en las 12 líneas en las 3 |
| ALQ-001 | 1/1/1 (CIF) | 2/1/2 (CIF + cantidad de una hora manuscrita) | dudoso: cantidad 2/3 en la rama, 0/3 en `dev` |
| FER-004 | 1/1/1 | 0/1/1 | ruido (número de albarán) |
| GEN-003 | 1/1/1 (CIF) | **5/5/5** (CIF + precio e importe en 2 líneas) | **efecto del prompt**: la rama lee como precio lo escrito a mano en la columna NETO; el libro espera precio nulo |
| RES-003 | 0/1/1 | 1/1/1 | ruido (número de albarán) |
| RES-005 | 1/1/1 | 2/1/1 | ruido (CIF 1/3) |
| RES-012 | 1/1/1 | 0/0/1 | ruido (número de albarán) |

T12: ningún caso pasa a VAR ni a POSTV2; FER-005 sale VAR solo en la rama. Los 6 de residuos que difieren en r1 salen
**inestables** con 3 repeticiones (RES-003 y RES-014 en `dev`; RES-017 en la rama; RES-007, RES-012 y RES-016 en las
dos): ruido del modelo, no del prompt.

**Veredicto: T11 no pasa por GEN-003** (crítico nuevo y estable). R19: no se despliega hasta que el humano decida.
T12 pasa. Observación aparte: en la pasada de `dev` el enderezado del preproceso de sv2 falla en casi cada albarán
(`deskew fallo ... sin rotar`); es anterior a F-137.
