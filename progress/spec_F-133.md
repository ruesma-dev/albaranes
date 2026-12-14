<!-- progress/spec_F-133.md -->
# F-133 · informe del spec-author (2026-12-14)

Spec en `specs/F-133-sin-contrato-lineas-a-sigrid/` (`requirements.md` 149/150, `design.md` 224/250, `tasks.md` 17
tareas). `python -m harness.tamano --feature F-133`: dentro de los topes. Rama
`feature/F-133-sin-contrato-lineas-a-sigrid`, worktree `../albaranes-F-133`. No se tocó código ni `features.json`.

## 1. Diagnóstico (leído en el código; lo que dijo el líder, verificado)

Hay **tres** piezas, no dos. La tercera (sv3) no estaba en el encargo y es la que explica el caso 2:

1. **sv3 no publica.** `persist_albaran_pipeline.py`, `_trigger_valuation_safely` (603–689): sin contrato
   seleccionado solo publica `q-valoracion` si el albarán trae importes o viene con `force` (F-075 R4, F-115 R7). Un
   albarán nuevo sin contrato y sin importes **no tiene fila en `albaran_valuations`**. Por eso en el caso 2 no hay
   botón: la plantilla lo pinta dentro de `{% if valuation %}`.
2. **sv6, confirmado.** `run_valuation_pipeline.py` 260–300 y `valoracion_directa.py` 66–73: `aplica` exige algún
   importe leído; sin ninguno, cabecera vacía `no_contract_selected`. A esa rama solo se llega hoy con `force`.
   `ValoracionDirectaBuilder._linea` **ya sabe** construir una línea sin importe (importe nulo, revisión
   `sin_importe_en_albaran`): lo hace en los albaranes parciales de F-075. El cambio en sv6 es la condición de `aplica`.
3. **sv4, confirmado y ampliado.** El botón va dentro de `{% if valuation %}` (`document_detail.html` 621). Además
   «Valorar ahora» sin contrato exige importes: 409 en `app.py` (1427–1438) y tres funciones en `app.js` (1454–1473).
   El JS del botón y su endpoint (`add_conciliacion_for_merge_line`) **ya funcionan sin valoración**: el endpoint
   crea la cabecera `manual`. La parte 2 de la petición es un cambio de plantilla.

«Lo demás que no depende del contrato» ya está antes de la rama `no_contract` o dentro de la valoración directa:
normalización de partida (F-076, F-117; F-137 vive en el mismo `NormalizadorPartidas`), partida de residuos (F-111),
almacén (F-051), `completar_registros` (F-078) y reaplicar lo editado (F-106). Tabla en design §2.

**IVA por línea (F-128):** en `dev` no hay nada (ni código ni spec; todo está en su rama, `blocked`). F-133 no lo
toca. Las filas que crea son filas corrientes de `albaran_line_valuations`, así que F-128 las cubrirá sin trabajo extra.

**No pude consultar la BBDD de producción.** La consola no tenía las `PG_*` de Azure y los MCP de datos disponibles
apuntan a `sigrid_dm`, no a la base `albaranes`. No busqué credenciales por otra vía. Queda como T0 (solo lectura) con
las dos consultas escritas en design §9; devuelven recuentos y códigos, ningún importe. Consecuencia: el caso 1
(`70fe966a-…`) **no está diagnosticado con datos**. Si T0 muestra que tenía un contrato elegido sin líneas (M1 de
F-075), F-133 no lo arregla y hay que volver al humano (P1).

## 2. Decisiones que necesita el humano (tabla completa en design §12)

| | Recomendado | Por qué |
|---|---|---|
| D1 dónde nace la copia | (a) sv6, abriendo la valoración directa de F-075; sv3 publica siempre | sv6 es el dueño de las tablas y ya tiene la rama. En sv4 las filas saldrían como «puestas a mano» y un contrato elegido después no las sustituiría |
| D2 precio e importe sin importe leído | (a) importe nulo, fila a revisión | F-118 es para líneas que inventa la app. Estas son material real: a 0, en un albarán mixto sv9 las omitiría sin avisar |
| D3 aprobar y alta | (a) sin cambio: no se aprueba hasta completar cada fila; sv9 intacto | Las otras opciones cambian F-053 y sv9 |
| D4 lo tocado a mano | (a) lo de hoy (sin `force` no se re-ejecuta; con `force`, F-106) | Sin código nuevo; una fila borrada reaparece al revalorar, como con contrato |
| D5 revalorar con contrato | (a) las filas automáticas se sustituyen, las editadas se conservan | Es lo que hace `_reaplicar` con una derivada `nueva_no_match` sin edición |
| D6 qué es «sin contrato» | (a) sin contrato seleccionado, haya o no candidatos | Criterio de F-075 R3 |
| D7 albaranes ya en la bandeja | (a) sin proceso masivo: «Valorar ahora» o el botón | Un republicado masivo escribe en colas de producción; decidirlo con el recuento de T0 |
| D8 rigor | (a) `critico`, disparador 1 | Mismo fichero y mecanismo que F-075. Dudoso: el cálculo de la fila no cambia, solo la puerta |

Preguntas: **P1** (caso 1, arriba) y **P2**: R27 hace que una valoración sin ninguna fila con importe enseñe «—» y no
«0,00 €» en ficha y bandeja. Hace falta para que los albaranes de F-133 no salgan como «valorados a 0», pero alcanza
también a valoraciones con contrato en ese estado.

## 3. Lo que el líder tiene que saber

- **`features.json` no nombra sv3** en `servicios` y la spec lo toca. Falta añadirlo; yo no lo edité.
- **Sustituye requisitos de F-075**: R3 y R4 (sv3), R8 (sv6) y R10 (sv4). Sus tests se reescriben citando el requisito
  nuevo (lista en design §4). La regla 25 de `docs/ARCHITECTURE.md` cambia (T10).
- **Frontera: sí, solo documental.** `azure-apps/albaranes.md` §12 describe cuándo publica sv3 sin contrato; deja de
  ser cierto. Commit aparte en `azure-apps` (T12). Sin endpoints, tablas, variables ni mensajes nuevos.
- **Despliegue sv6 ⇒ sv3 ⇒ sv4**, al revés de lo habitual. Con sv3 antes, el sv6 viejo dejaría cabeceras vacías que
  no se rehacen sin `force`.
- **Sin e2e**: ningún servicio declara el bloque `e2e`; todos los requisitos son `(capa: unit)`.
- **Atribución del commit**: lo firmé con el modelo que realmente lo escribió (`Claude Fable 5.2`), como manda la
  configuración de la sesión, y no con la línea `Claude Opus 5.5` del encargo.

## 4. Observaciones fuera de alcance

- **O1.** El banner de la ficha dirá «Albarán valorado · Contrato aplicado: —» en estos albaranes. Ya pasa con las
  valoraciones directas de F-075. No se incluye; es un retoque de plantilla si el humano lo quiere.
- **O2.** «Copiar sin casar → Nueva» calcula el importe como `cantidad × precio` y no normaliza la partida; la
  valoración directa usa el importe leído y sí la normaliza. Dos caminos, dos resultados para la misma blanca.
- **O3.** Con contrato seleccionado sin líneas de contrato, sv3 no publica nunca, ni con `force`: ese albarán no se
  puede valorar ni pasar a filas salvo con el botón. No es F-133.

## T0 · diagnóstico en producción (2026-12-14, solo lectura, lanzado por el humano)

| Documento | Contrato elegido | Candidatos | Aprobado | Blancas (con importe) | Valoración | Filas |
|---|---|---|---|---|---|---|
| caso 1, `70fe966a-…` | ninguno | 0 | sí | 1 (0) | `manual`, sin contrato | 1 |
| caso 2, `25113baf-…` | ninguno | 0 | no | 1 (0) | no existe | 0 |

- **Caso 2:** sin contrato y sin fila en `albaran_valuations` ⇒ sv3 no publicó `q-valoracion`. Es lo que arregla R1.
- **Caso 1 (P1, cerrada):** ni el documento ni su valoración tienen contrato, y no hay candidatos ⇒ no es M1; sigue
  dentro del alcance. Matiz: la foto es posterior al arreglo a mano (valoración `manual` con 1 fila, ya aprobado), así
  que el estado original no se ve; no hay rastro de que tuviera contrato.
- **D7:** 23 albaranes afectados (sin contrato elegido, sin aprobar, con líneas leídas y sin filas). La consulta no
  separa los que tienen candidatos por elegir.
