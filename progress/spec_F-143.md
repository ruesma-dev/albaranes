# F-143 · resumen de la spec para el humano

Spec: `specs/F-143-lineas-incompletas-no-bloquean/` (`requirements.md` R1–R20, `design.md`, `tasks.md` T1–T15).
Rama `feature/F-143-lineas-incompletas-no-bloquean`, worktree `../albaranes-F-143`. Estado `spec_ready`, rigor
`critico`, prioridad 0. Servicios: **comun, sv4-front, sv9-alta-sigrid**. No se tocan sv6, sv3, sv5, sv1 ni sv2.

## El caso y lo que se ha visto en producción

Solo lectura, con recuentos, estados, motivos e ids.

**El 60720** (`41880aae-…`):
- Tiene valoración `ok`. No lo paró «sin valorar»: lo paró F-065 R20 por la fila 3.
- La fila 3 es una sintética con cantidad y sin importe, con el motivo `modifier_identified_no_tariff`.

**Hallazgo H1.** El 60720 se aprobó a las 14:15:08, la valoración se rehízo a las 14:15:38 y el alta salió a las
14:15:55, en `no_admitido` por `partida_no_encontrada` de sigrid-api. Después se desaprobó y, al volver a aprobar,
saltó el error.
- Lo mismo pasó en otros dos albaranes: `e818ce32-…` (hoy) y `0190284f-…` (20 de noviembre).
- En los tres, una revaloración rehízo las filas de un albarán **ya aprobado**.
- Los otros dos se registraron sin su sintética nula. sv9 ya omite las de importe nulo, pero sin dejar rastro.

**Lo que hay hoy en la bandeja** (sin aprobar):
- 20 albaranes tienen alguna fila sin cantidad o sin importe: 19 con valoración `ok` y 1 `manual`.
- 7 de esos 20 tienen **todas** sus filas así.
- Las filas sin datos son 29: 20 leídas del albarán sin importe, 8 sintéticas y 1 manual. Ninguna tiene importe sin
  tener cantidad.

## Qué cambia

- **Una sola regla, en comun**: fila incompleta = sin cantidad (la convertida o, si no hay, la del albarán) o sin
  importe. El importe 0 sigue como hoy: no se manda a Sigrid y no lleva aviso.
- **sv4, al aprobar** («Guardar y aprobar» y «Aprobar» del listado): ya no da error por filas incompletas si queda
  alguna completa. Las demás guardas no cambian: sin descripción, no cuadra, unidad cambiada, huérfanas, otro
  contrato y cabecera.
- **Se avisa en tres sitios.**
  - En la ficha: un aviso arriba, «Líneas sin cantidad o importe: 3. No irán a Sigrid.», y la marca «No va a Sigrid»
    en cada fila. Al aprobar, pide confirmación.
  - En el listado: la marca «⚠ N sin Sigrid», confirmación en «Aprobar» y el mensaje después de aprobar.
  - En el alta de sv9: un aviso `linea_sin_cantidad_o_importe` por cada fila omitida, en `avisos_json`. El panel del
    alta lo enseña y queda aunque después se revalore.
- **sv9** deja esas filas fuera de la petición y registra el albarán con las demás.
- **«Valorado»**: una valoración manual o sin contrato con alguna fila nula pasa a contar como valorada si alguna
  fila tiene importe. El total valorado no cambia.

## Decisiones (design §12), todas con (a) recomendada

| | Decisión | Recomendado |
|---|---|---|
| D1 | Rigor | `critico`: decide qué dinero llega a Sigrid |
| D2 | **Todas las filas incompletas** | **(a) Sigue sin aprobarse**, con «Ninguna línea tiene cantidad e importe: no hay nada que llevar a Sigrid». Aprobar es registrar, y sin ninguna línea no hay qué registrar. Alternativas: (b) aprobar y que sv9 quede `no_admitido` por `sin_lineas`; (c) aprobar y que sv9 lo cierre sin alta, con un estado nuevo |
| D3 | Fila con importe y sin cantidad | (a) También se omite y se avisa, como dice la frase literal. Hoy no hay ningún caso |
| D4 | Cómo se avisa al aprobar | (a) Confirmación más las marcas, como el duplicado de F-135 |
| D5 | **F-118** | **(a) F-143 resuelve su problema** (no bloquea y no viaja) **sin tocar sv6**, y F-118 se cierra como absorbida. Poner 0 en vez de nulo quitaría justo el aviso que pides ahora |
| D6 | **F-133** (D3 y R28, aprobadas ayer) | **(a) F-143 va primero** y F-133 reabre su D3 hacia esta regla: su R28 queda solo para «todas incompletas» y su R29 no cambia |
| D7 | Rastro en sv9 | (a) Aviso en `avisos_json`, que el panel ya pinta |

## Preguntas

- **P1 (H1).** ¿Abrimos una feature aparte para ver por qué se revalora un albarán ya aprobado? Se miraría quién
  publicó `q-valoracion`, con Log Analytics. Recomendado: sí.
- **P2.** ¿La marca «⚠ N sin Sigrid» del listado sale también en los aprobados? Recomendado: sí, porque es el rastro
  que queda.

## Riesgos

- **Material real que no llega a Sigrid.** Son las filas leídas sin importe, también las de F-133 sin contrato: el
  coste no se imputa si nadie lee el aviso. Lo mitigan la confirmación, las marcas y el aviso del alta.
- **El cambio de `esta_valorado` llega a sv4 y a sv9.** Lo cubren tests de que nada cambia para los albaranes
  completos (R19) y de caracterización de lo de hoy (T1).
- **Conflicto de fusión con las ramas de F-133, F-141 y F-142.** Puede saltar en `harness/features.json`,
  `BACKLOG.md` y `progress/current.md`. Lo resuelve el líder.

## Fuera de alcance

- Que una revaloración reescriba un albarán aprobado (H1, P1).
- Que sv6 escriba 0 en vez de nulo (F-118, D5).
- Volver a revisar las demás guardas de aprobar.
- Aprobar en bloque: no existe.

## Despliegue

Orden **sv9 ⇒ sv4**: las dos imágenes se reconstruyen con el comun nuevo, sin DDL, sin variables y sin script.
- Si sv4 saliera antes, una valoración manual con nulos se quedaría en `no_valorado` en sv9.
- Al desplegar sv4, los 20 de hoy quedan aprobables. Los 7 que tienen todas las filas incompletas, no, con D2 = a.

Verificaciones manuales:
- **T13**: el líder lo prueba en local con Azurite.
- **T14**: tú, tras desplegar, con una lectura de producción (patrón `bloq.ps1`).

`azure-apps/albaranes.md` se actualiza en un commit aparte (T11). El push es tuyo.

## Alineación con F-133 y F-118

- **F-133**:
  - su D3 = (a), «no se aprueba hasta que cada fila tenga cantidad e importe», es justo lo que hoy has descartado;
  - su opción (b), «dejar aprobar y que sv9 las omita», es F-143;
  - con D6 = a, su R28 se reescribe a «todas incompletas ⇒ no se aprueba» (F-143 R5) y su R29 no cambia;
  - su D2 (nulo, no 0) encaja mejor que antes: la nula ahora se omite **avisando**;
  - no se ha tocado su rama.
- **F-118**: queda resuelta por F-143 en lo que pedía (D5 = a). Si las sintéticas que el proveedor nunca factura dan
  avisos molestos, se retoma solo para que sv6 las ponga a 0.

## Entorno

- **Worktree**: tiene *junctions* `.venv` a las del árbol principal, en la raíz, `albaran-valoracion-api`,
  `albaran-valoracion-persist`, `albaranes-api`, `albaranes-email`, `albaranes-front` y `albaranes-persistencia`.
  Hay que quitarlas con `cmd /c rmdir` antes de `git worktree remove`.
- **Puerta de tamaño**: `python -m harness.tamano --feature F-143` da requirements 117/150 y design 250/250.
- **init.sh** (`PYTHONPATH=…\albaranes-F-143\services\albaranes-comun bash harness/init.sh`, sobre el commit `d44a071a`):
  **verde, exit 0**. Raíz: 3751 passed, 46 skipped. Todos los servicios en verde (sv4: 2562, sv9: 1489, comun: 1219).
  Cobertura N/A (sin código), tamaño dentro de los topes, ruff con 1532 avisos de deuda previa.
