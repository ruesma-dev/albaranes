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
- **Hallazgo aparte**: el 60720 (`41880aae`) se quedó sin contrato por otro motivo. David guardó la ficha a las
  14:15:08 UTC con el formulario cargado antes de que sv3 auto-seleccionara CTSU26/0085, y ese guardado dejó la
  selección en NULL (lo dice el undo_log). El albarán quedó aprobado sin contrato y el alta de sv9 está en `no_admitido`
  por `partida_no_encontrada`. Esto **no es de F-142**: es una carrera de la ficha de sv4 y pide feature propia.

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

- P1: ¿hay más proveedores que facturen con la cabecera de otra empresa del grupo? Si los hay, dar de alta esos alias
  el mismo día del despliegue (T14).
- P2: ¿lo mantiene administración en Sigrid («Proveedor asociado»)? Lo condiciona D2; se responde con T0.

## Riesgos

- Si el revisor vuelve a poner el proveedor leído, la siguiente búsqueda vuelve a aplicar el alias. Remedio: quitar el
  alias en «Proveedores».
- Un alias mal dado de alta lleva el albarán a otro proveedor con contrato. Quedan la nota, el motivo y la aprobación
  humana antes del alta.
- **Ramas en paralelo**:
  - F-133 toca `persist_albaran_pipeline.py`, que F-142 no toca, así que no hay solape.
  - La spec de F-141 en su rama llama «F-142» a otra cosa: en su D6 deja a «F-142» el arreglo de las copias de
    contrato de sv3. **El líder debe renombrarla.**
  - Si la F-141 rehecha toca `contrato_enrichment_service.py`, la segunda que se fusione rebasa. F-142 limita su diff
    a los pasos A/B y a `cif_efectivo`.

## Fuera de alcance

- La carrera de la ficha que dejó sin contrato el 60720.
- El alias en la resolución sin CIF.
- Marcar los alias en el combo de la ficha.
- Leer `prvasoide` de Sigrid, salvo que D2 cambie.

## Tareas MANUAL y orden de despliegue

- **T0** (líder, solo lectura): leer `prvasoide` en Sigrid vía sigrid-api.
- **T13** (líder, en local con Azurite): probar el alias de principio a fin.
- **T14** (humano): desplegar sv3, comprobar con `check_deploy.ps1`, desplegar sv4 y luego dar de alta en producción
  el alias B83814855 ~ B84200617. El orden es comun dentro de cada imagen ⇒ sv3 ⇒ sv4.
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
