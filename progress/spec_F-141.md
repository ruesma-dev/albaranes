# F-141 · spec escrita (2026-12-15) — resumen para el humano

Spec: `specs/F-141-traer-lineas-contrato/` (rama `feature/F-141-traer-lineas-contrato`, worktree `../albaranes-F-141`).
Estado `spec_ready`, rigor `critico` (crea filas con importe que sv9 registra en Sigrid), prioridad 0, solo **sv4**.

## Qué pasa hoy (medido en producción, solo lectura)

- Cada albarán guarda **su propia copia** del contrato. CTSB26/0844 está copiado 8 veces en 6 albaranes. El del caso
  (`4a917048-…`) tiene 3 copias de 3 líneas.
- La ficha rellena «Traer líneas contrato» con las líneas de ese **código** en **cualquier** albarán. Fusiona las
  iguales y se queda con la primera: en el caso, la 42254, de la copia del albarán `5facfeef-…`.
- Al «Incorporar», sv4 solo admite líneas de la copia de **este** albarán ⇒ 0 filas ⇒ 400. Falla en cuanto el contrato
  está en dos albaranes (75 contratos hoy).
- **Lo que guardamos sí es la tabla de detalle de Sigrid**, completa, con partida y nombre de partida. Comparado con
  el datamart: CTSU24/0410 tiene 153 líneas, y los otros 7 contratos coinciden línea a línea en número. No falta nada
  que traer de Sigrid. La ficha solo enseña partida, descripción y precio, y fusiona las que coinciden.
- «Origen ✎» y el «+» usan la misma lista y no comprueban nada: no fallan, pero casan la fila con la copia de otro
  albarán.

## Qué cambia

1. La ficha ofrece **solo las líneas de la copia de este albarán** (la última traída de Sigrid, si hay varias),
   **todas**, sin fusionar, en el orden de Sigrid.
2. Cada línea se ve como en Sigrid y su Excel: partida, descripción, precio/unidad, Uds., Pdte. y nombre de partida.
   El filtro busca también por nombre de partida.
3. «Incorporar» funciona siempre: una línea de la copia de otro albarán se casa con la misma línea (mismo `ctrpro`)
   de este. Si alguna no se puede resolver, 400 con «Recarga la ficha» y no se crea ninguna fila (todo o nada).
4. «Origen ✎» y el «+» de una blanca hacen lo mismo.
5. Tests de regresión con el caso de varios albaranes con el mismo contrato, y con varias copias en el mismo albarán.

## Decisiones (design §9). Recomendada la (a) en todas

| | Decisión | Recomendado |
|---|---|---|
| D1 | De dónde salen las líneas | (a) la copia de este albarán (no todas las copias; no leer en vivo de Sigrid) |
| D2 | Línea pedida de la copia de otro albarán | (a) casarla con la misma línea de la copia de este (frente a rechazarla) |
| D3 | Orden | (a) el de Sigrid (frente a partida y descripción, como hoy) |
| D4 | Qué enseña cada línea | (a) partida, descripción, precio/unidad, Uds., Pdte. y nombre de partida |
| D5 | «Origen ✎» y el «+» | (a) misma lista y misma resolución |
| D6 | Las copias de más que crea sv3 | (a) feature aparte de sv3 (F-142); (b) meter el arreglo de sv3 aquí |

## Preguntas

- **P1.** Las líneas de Sigrid sin precio (p. ej. «CANON MEDIOAMBIENTAL…») se ofrecen. La fila nace sin importe y no
  se aprueba hasta ponerle precio. ¿Vale, o fuera del panel, o con importe 0 como F-118?
- **P2.** sv5 casa 307 de 673 filas con la copia de otro albarán: elige la copia más reciente del código, de cualquier
  albarán. El alta no se rompe (el `ctrpro` es el mismo). ¿Abrimos una feature para medir si cambia algún precio?
- **P3.** En BBDD solo queda una fila creada con «Traer líneas contrato», de octubre. ¿Lo usaba la administrativa y le
  fallaba, o lo usa poco?

## Riesgos

- Una ficha abierta antes del despliegue manda ids viejos: con D2 = (a) se resuelven solos.
- La copia de este albarán puede tener un precio más viejo que la de otro si cambió en Sigrid. Es el mismo que usa su
  valoración. «Guardar y volver a buscar» la refresca.

## Fuera de alcance

- **sv3 duplica la copia en cada reprocesado** (causa encontrada). La rama que reutiliza el PDF de
  `contrato_enrichment_service.py` (~l. 338) pierde el `sigrid_ide`, y la cabecera se inserta de nuevo en vez de
  actualizarse. Hay 742 cabeceras así desde septiembre y 100 pares albarán-contrato con copias de más. El arreglo es una
  línea; limpiar lo creado escribe en producción. Propuesta: F-142 (D6).
- sv5 (P2), leer en vivo de Sigrid y refrescar «Pdte.».

## Verificación MANUAL

T9 (líder, local con Azurite), T10 (humano: `.\infra\deploy.ps1 -Only sv4` y `.\infra\check_deploy.ps1`), T11 (líder,
producción en solo lectura: tras desplegar, la ficha del caso ofrece 44076–44078, de la copia 1336, y la fila creada
cuelga de esa copia).

## Notas para el líder

- Lecturas hechas: BBDD `albaranes` con `scratchpad/f141/f141*.ps1` (patrón de `bloq.ps1`, `read_only`, solo
  recuentos e ids) y datamart con `bbdd-ruesma-azure` (recuentos). No se escribió nada ni se copiaron las capturas.
- `priority` 0, para que quede por delante de F-136 y F-128 (las dos tienen 1).
- Worktree: *junctions* `.venv` y `services/albaranes-front/.venv` hacia las del árbol principal. Quítalas con
  `cmd /c rmdir` antes de `git worktree remove`.
- `init.sh` en verde en el worktree (con `PYTHONPATH` a la comun del worktree); puerta de tamaño: 112/150 y 223/250.
