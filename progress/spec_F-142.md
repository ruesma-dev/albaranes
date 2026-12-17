# F-142 · Alias de proveedor — resumen de la spec para el humano

Spec: `specs/F-142-alias-proveedor/` (rama `feature/F-142-alias-proveedor`, worktree `../albaranes-F-142`).
Rigor `critico` (disparadores 1 y 2: el CIF que sv3 pone en el merge es el que sv9 registra en Sigrid, y sv3 lo
reescribe solo). Servicios: comun, sv3, sv4. Tamaño: requirements 121/150, design 196/250.

## El caso real (comprobado en solo lectura el 2026-12-15)

- ALCASUM (`c0f839df`) no es el caso: es ferretería y no tiene relación con el correo de David.
- El caso es el de HORMIGONES DEL CORREDOR en la obra 0711. En los albaranes 60720, 60724, 60727 y 60730 la IA leyó
  en la cabecera **«HORMIGONES Y ARIDOS CORREDOR, S.L.» (B83814855)**. Es la «otra empresa del grupo» y existe en
  Sigrid como proveedor 3347. No tiene contrato en la 0711, así que sv3 no encontró nada. El contrato CTSU26/0085 es de
  **«HORMIGONES DEL CORREDOR, S.L.» (B84200617)**, que es quien factura.
- En todo el histórico, administración cambió a mano B83814855 ⇒ B84200617 en **15 albaranes**, todos de la 0711 y
  todos ya aprobados. Ningún otro par de CIF es de empresas del grupo: los demás son errores de lectura del CIF, que ya
  corrige F-062.
- En el datamart, B83814855 tiene contratos propios en 0502, 0510 y 0624, y B84200617 en 0660 y 0711. Por eso el alias
  debe ir siempre **después** del proveedor leído.
- Sigrid tiene un campo `prv.prvasoide` («Proveedor asociado»), pero el datamart no lo expone. Sin comprobar (T0).
- El 60720 (`41880aae`) se quedó sin contrato por otro motivo (un «Guardar» de sv4): es **F-144**, aparte.

## Qué cambia

1. **comun** (`ruesma_comun.proveedores.alias`): la regla pura del par (orden canónico, validación y alias directos).
2. **sv3**: tabla `proveedor_alias` (DDL idempotente). En `ContratoEnrichmentService`, la búsqueda pasa a este orden:
   caché con el leído → caché con el alias → Sigrid con el leído → Sigrid con el alias. Si el contrato sale por el
   alias, el merge pasa al CIF y al nombre de ese proveedor, con origen `alias`, el motivo
   `proveedor_alias:<leído>><alias>` y la nota `[ALIAS] Proveedor`. Desde ahí sigue igual que siempre: PDFs, caché,
   auto-selección y valoración.
3. **sv4**: la página «Proveedores» gana la sección «Alias de proveedor», para dar de alta y quitar pares. Al dar de
   alta, comprueba en Sigrid que los dos CIF existen y siguen vivos.
4. sv9, sigrid-api, sv5, sv6 y la ficha no cambian.

## Decisiones (design §10; la recomendada va entre paréntesis)

- **D1 (a)**: el albarán pasa al proveedor del contrato. Es la decisión clave. sv9 manda el CIF del merge y sigrid-api
  busca el contrato por código, obra y `ctr.entcif`. Si se conservara el proveedor leído, el alta saldría
  `contrato_no_encontrado` y F-115 quitaría el contrato por ser de otro proveedor.
- **D2 (a)**: los alias se guardan en una tabla de la BBDD `albaranes` y se editan en sv4. Si T0 muestra que
  `prv.prvasoide` ya está relleno en Sigrid y alguien lo mantiene, conviene reconsiderar la opción (c), que es leer
  ese campo.
- **D3 (a)**: el alias es simétrico (vale en los dos sentidos) y solo directo (no se encadenan alias).
- **D4 (a)**: el alias vale para todas las obras. Al buscar siempre antes con el proveedor leído, cada empresa
  conserva sus propios contratos.
- **D5 (a)**: si hay varios alias con contrato en la obra, no se aplica ninguno y queda una nota con los candidatos.
- **D6 (a)**: el motivo y la nota son informativos y no obligan a revisar. Lo aprueba una persona igualmente.
- **D7 (a)**: el combo «Elegir proveedor» de la ficha no cambia.
- **D8 (a)**: sin alias en la resolución sin CIF (por nombre), porque la reescribe F-132.
- **D9 (a)**: el origen del CIF queda como `alias`, que cuenta como dato fiable en la confianza.
- **D10 (a)**: lo ya recibido se reprocesa a mano con «Solo volver a buscar».

## Preguntas para el humano

- P1: ¿hay más proveedores que facturen con la cabecera de otra empresa del grupo? (Contestada en la enmienda.)
- P2: ¿lo mantiene administración en Sigrid («Proveedor asociado»)? Lo condiciona D2; se responde con T0.

## Riesgos

- Si el revisor vuelve a poner el proveedor leído, la siguiente búsqueda vuelve a aplicar el alias. Remedio: quitar el
  alias en «Proveedores».
- Un alias mal dado de alta lleva el albarán a otro proveedor con contrato. Quedan la nota, el motivo y la aprobación
  humana antes del alta.
- **Ramas en paralelo**:
  - F-133 toca `persist_albaran_pipeline.py`, que F-142 no toca, así que no hay solape.
  - Si la F-141 rehecha toca `contrato_enrichment_service.py`, la segunda que se fusione rebasa. F-142 limita su diff
    a los pasos A/B y a `cif_efectivo`.

## Fuera de alcance

- La carrera de la ficha que dejó sin contrato el 60720 (F-144).
- El alias en la resolución sin CIF.
- Marcar los alias en el combo de la ficha.
- Leer `prvasoide` de Sigrid, salvo que D2 cambie.

## Tareas MANUAL y orden de despliegue

- **T0** (líder, solo lectura; opcional desde la enmienda): leer `prvasoide` en Sigrid vía sigrid-api.
- **T13** (líder, en local con Azurite): probar el alias de principio a fin.
- **T14** (humano): desplegar sv3, comprobar con `check_deploy.ps1`, desplegar sv4 y comprobar en la pestaña «Alias»
  que está la semilla B83814855 ~ B84200617 (enmienda: no se da de alta a mano). El orden es comun dentro de cada
  imagen ⇒ sv3 ⇒ sv4.
- **T15** (humano; escribe en producción a través de la ficha): reprocesar con «Solo volver a buscar» los albaranes
  sin contrato cuyo CIF tenga alias. Hoy son 0 del par real.
- **T16** (líder, solo lectura): comprobar en el log el primer caso real tras el despliegue.
- `azure-apps/albaranes.md` (T11): §2 y una §18 nueva, en commit aparte. El push lo hace el humano.

## Rastro de las lecturas

Los scripts de solo lectura están en el scratchpad de la sesión (`f142/f142*.py`, con `cx.read_only = True`). Solo
se leyeron cabeceras, recuentos e ids: ningún importe. La consulta de Log Analytics se filtró por el `document_id`.

## init.sh en el worktree (2026-12-15)

Comando: `PYTHONPATH=…\albaranes-F-142\services\albaranes-comun bash harness/init.sh`. Resultado: **rojo, por un solo
test que falla de forma intermitente y no tiene que ver con esta spec**: `tests/test_f059_ejecucion.py::
test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo` (no apareció `nieto.pid`; los tests de la raíz tardaron 25 min con la
máquina cargada por otros agentes). Relanzado solo, `tests/test_f059_ejecucion.py` da **98 passed**. Todos los
servicios en verde (comun 1489 passed) y las puertas OK (tamaño 121/150 y 196/250). La rama solo cambia documentación.
Junctions creadas: `.venv` y `services/albaranes-front/.venv`, que apuntan a las del árbol principal.

## Enmienda (2026-12-15): respuestas del humano a P1 y P2

**P1** («mira en la bbdd cuántas veces se ha cambiado de proveedor; si es repetido podemos meterlo como alias»). Lo
midió el líder en solo lectura (`scratchpad\f142\p1.py`): compara el CIF anterior que guarda el `undo_log` con el CIF
actual del merge. Salen 5 pares en 19 albaranes:
- Corredor `B83814855` ⇒ `B84200617`: 15 albaranes (0711). Es el único que se repite.
- MAQUINAS OPEIN `B76274075` ⇒ FERRETERIA Y MAQUINARIA `A28733558`: 1 (0716).
- MONTAJES COMPLUTUM `B86696085` ⇒ la misma FERRETERIA: 1 (0716).
- ANFERSA `B18437421` ⇒ `B18487421` (1, 0678) y RONDÓN `B41066863` ⇒ `B41068883` (1, 0692): son **CIF mal leídos**,
  no alias. Quedan fuera de alcance (son terreno de F-062) y la sugerencia los excluye.

Criterio del humano: si el cambio se repite, es candidato a alias. Lo que entra en la spec:
- **Sugerencia de alias** (R25, R26). sv4 cuenta los pares de la misma forma que la medición del líder y sugiere los que
  llegan a N albaranes distintos. Excluye los que ya son alias, los CIF propios y los CIF parecidos (distancia ≤ 2).
  **Nunca crea un alias sola**: lo confirma una persona.
  - **D12**: N = 3, configurable con `ALIAS_SUGERENCIA_MIN`. Hoy solo sugiere Corredor.
  - **D13**: los errores de lectura del CIF no se sugieren.
  - R27: `distancia_edicion` pasa de sv3 a comun, para no copiarla en sv4.
- **Alta inicial del alias Corredor, D14 (a)**, decidida por el humano: «este que tenemos ya identificado lo rellenamos
  ya». Entra como **semilla** al crear la tabla en sv3 (design §7). Para no chocar con la idempotencia, la semilla solo
  se inserta si la tabla no existía en ese arranque: así, si alguien quita el alias, no vuelve. No hay alta a mano: T14
  solo comprueba que está.

**P2** («hacer pestaña para gestionar alias»).
- **D11 (a)**: entrada propia del menú, «Alias» (`/alias`), detrás de «Proveedores». Gestión completa, como pidió el
  humano: listado, añadir, **editar** (R28), quitar y las sugerencias con «Confirmar». Ya no se toca
  `proveedores_list.html`.
- Se descarta (b), una sección dentro de «Proveedores»: esa página es un resumen de lectura por CIF y el humano pidió
  una pestaña.

**Otros cambios de la enmienda:**
- Lo del «Guardar» que dejó a NULL el contrato del 60720 va a **F-144**: retirado de F-142.
- La colisión de número con la D6 de F-141 ya no aplica (la F-141 rehecha retiró su D6): retirada.
- Tamaño: requirements 143/150, design 216/250.
- **Spec aprobada por el humano (2026-12-15) con la (a) en D1–D14.** En D14 la (a) es la semilla que eligió él (la
  versión anterior de la tabla ponía el alta a mano como (a)). El umbral de las sugerencias es el recomendado: N = 3.
  Falta que el líder rellene la columna «Decidido» y `spec_aprobada`.
- P2 queda contestada con la pestaña: los alias viven en la aplicación (D2 = a, a falta de que el líder lo anote como
  decidido). T0 (leer `prv.prvasoide` en Sigrid) pasa a ser una lectura informativa y opcional: ya no bloquea D2.

**init.sh tras la enmienda.** Rojo por el mismo test de la raíz:
`tests/test_f059_ejecucion.py::test_f059_r9_timeout_mata_el_arbol_y_no_es_rojo`.
- Es sensible a la carga de la máquina: el proceso nieto tiene 3 s para escribir `nieto.pid`.
- Con la máquina cargada por otras sesiones, la suite de la raíz tardó 33 min (1 failed, 2058 passed).
- Relanzado solo, ahora también falla (61 s para un test). En la primera pasada de hoy, solo, dio 98 passed.
- Los ocho servicios en verde y todas las puertas OK (tamaño 143/150 y 216/250).
- La rama no cambia código: solo spec, progress, `features.json` y `BACKLOG.md`.
- Hay que relanzarlo con la máquina libre antes de dar `init.sh` por verde.
