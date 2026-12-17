# F-143 · Una línea sin cantidad o sin importe no bloquea: se avisa y no va a Sigrid — diseño

**Rigor: `critico`** (D1). Disparador 1 de `CHECKPOINTS.md` («registra dinero que se contabiliza»): cambia qué líneas
de un albarán aprobado manda sv9 a Sigrid (`services/albaranes-alta-sigrid/domain/services/validador_alta.py`,
`lineas_a_registrar`) y la puerta que decide si se aprueba (`services/albaranes-front/infrastructure/database/
review_repository.py`, `_exigir_lineas_completas`). Lo que hoy no se aprueba pasará a registrarse sin esas líneas.

**Servicios:** comun, sv4, sv9. Sin DDL, sin mensajes de cola, sin variables nuevas. Despliegue **sv9 ⇒ sv4** (§9).

## 1. Diagnóstico (producción, 2026-12-15, solo lectura: recuentos, estados, motivos e ids)

- **60720** (`41880aae-…`): la valoración está en `ok` y tiene 3 filas.
  - La fila 3 (`4696`, `synthetic_modifier`) tiene Q y no tiene importe; motivos `inherited_from_base_line` y
    `modifier_identified_no_tariff`.
  - El alta está en `no_admitido`, con `lineas_no_validas` y `partida_no_encontrada`, que vienen de sigrid-api.
  - **Hallazgo H1**: el documento se aprobó a las 14:15:08. La valoración vigente es de las **14:15:38, posterior a la
    aprobación**, y el alta es de las 14:15:55. Después lo desaprobaron para corregir la partida, y al volver a aprobar
    saltó F-065 R20.
  - El mismo patrón aparece en `e818ce32-…` (aprobado a las 14:17:40, valoración de las 14:17:53, `registrado`) y en
    `0190284f-…` (2026-11-20, `registrado`). En los tres, una revaloración rehízo las filas de un albarán ya aprobado,
    y sv9 registró sin la sintética nula y sin dejar rastro. Queda fuera de alcance (P1).
- **Sin aprobar**: hay 69 con valoración (64 `ok`, 3 `no_contract`, 2 `manual`). De ellos, 20 tienen alguna fila
  incompleta (19 `ok`, 1 `manual`), y 7 tienen **todas** sus filas visibles incompletas (6 `ok`, 1 `manual`).
- **Las filas incompletas de esos 20**:
  - 20 leídas (`from_albaran`) sin importe, una de ellas también sin Q;
  - 8 sintéticas;
  - 1 manual, sin Q ni importe;
  - ninguna con importe y sin Q.
- **Motivos de las filas con importe nulo** (algunos coinciden en la misma fila): `no_price_available` (20),
  `ia_no_match` (20), `modifier_identified_no_tariff` (8) y `residuos_ler_sin_tarifa_en_contrato` (6).

Guardas inventariadas (`grep`, sin `.venv`), con lo que hace hoy cada una y lo que cambia con F-143:

| Guarda | Dónde | Hoy | F-143 |
|---|---|---|---|
| `_exigir_lineas_completas`, `posiciones` (F-065 R20) | sv4 `review_repository.py`, desde `set_approved` y `update_document_y_transicion` | Bloquea con 1 fila incompleta | Solo si lo están todas (R4, R5) |
| idem, `huerfanas`, `unidad_cambiada`, `sin_descripcion`, `no_cuadran` | ídem | Bloquean | Igual (R6) |
| `esta_valorado` (F-053 R37) | comun `valoracion.py`; sv4 `_valorado_in_session` y listado; sv9 `_motivos_cabecera` | `manual`/`no_contract` con un nulo ⇒ sin valorar | Ignora nulos (R3) |
| `lineas_a_registrar` / `_con_importe` | sv9 `validador_alta.py` | Omite importe nulo o 0; Q nula ⇒ `cantidad_no_valida` | Omite toda incompleta y lo apunta (R13, R14) |
| `sin_lineas` | sv9 `_motivos_lineas` | `no_admitido` | Igual (R16) |
| Botón «Aprobar» del listado | `documents_list.html` | Desactivado si no está valorado | Igual, más la confirmación (R11) |
| Aprobar en bloque | — | No existe (solo el borrado en bloque) | — |

## 2. Encaje y límite de servicio

La regla vive en **comun** (`ruesma_comun.alta_sigrid`, junto a `es_linea_a_registrar`) para que sv4 (aviso, ficha,
listado) y sv9 (petición) decidan con la misma función (ARCHITECTURE, «las reglas compartidas viven en comun»). sv9
sigue registrando lo que le pasan (memoria «las comprobaciones viven en el origen»): no decide si se aprueba,
solo qué filas caben en la petición, como hoy con el importe 0. Ninguna responsabilidad nueva.

| Paso | Hoy | Con F-143 |
|---|---|---|
| sv4, ficha | Sin marca | Aviso arriba y marca por fila (R8) |
| sv4, «Guardar y aprobar» | Error «Líneas sin cantidad o importe: 3» | Pide confirmación y aprueba (R4, R10); con todas incompletas, error (R5) |
| sv4, listado | Error al aprobar | Marca, confirmación y aprobación con aviso (R11, R12) |
| sv9 | (no llega) | Petición sin la fila 3 y aviso en `avisos_json` (R13, R14) |

## 3. Ficheros a crear

- `services/albaranes-comun/tests/test_f143_comun.py` (R1–R3).
- `services/albaranes-front/tests/test_f143_aprobar.py`:
  - R4–R7, R12, R18–R20;
  - repositorio sobre SQLite con `f065_bbdd`, como `test_f065_f1_aprobar.py`;
  - portal con servicio falso.
- `services/albaranes-front/tests/test_f143_aviso.py` (R8, R9, R11, R17: modelo, API y plantillas).
- `services/albaranes-front/tests/test_f143_js.py` (R10, R11: confirmación, con `tests/dom_falso.js` como
  `test_f077_guardar_y_aprobar_js.py`).
- `services/albaranes-alta-sigrid/tests/test_f143_alta.py`:
  - R13–R16, R18, R19;
  - validador puro y servicio con repositorio y cliente falsos, como `test_f053_validador.py`.

## 4. Ficheros a modificar

**comun**
- `ruesma_comun/alta_sigrid.py`: `es_linea_incompleta`, `va_a_sigrid` (R1, R2).
- `ruesma_comun/valoracion.py`: `esta_valorado`, rama manual (R3). Se actualizan el docstring y la definición.

**sv4** (`services/albaranes-front/`)
- `domain/models/review_models.py`:
  - `LineasIncompletasError` se queda con `posiciones` solo para R5 y su `aviso` cambia de texto en ese caso.
  - Nuevas funciones `aviso_sin_sigrid(posiciones) -> str | None` y `posiciones_sin_sigrid(display_lines) -> list[int]`.
    Esta última usa la numeración de `posiciones_filas_ficha` y `es_linea_incompleta`.
  - Campos calculados `posiciones_sin_sigrid` y `aviso_sin_sigrid` en `DocumentDetailPayload` (R8, R9).
  - Campo `lineas_sin_sigrid: list[int]` en `DocumentListItem` (R11).
  - Texto del aviso `linea_sin_cantidad_o_importe` en `TEXTOS_MOTIVO_ALTA`, en `alta_sigrid_models.py` (R17).
- `infrastructure/database/review_repository.py`:
  - `_exigir_lineas_completas` acumula las incompletas y las completas, y lanza por `posiciones` solo si no hay
    ninguna completa (R4, R5). El resto queda intacto (R6).
  - La consulta de filas del listado (hoy ~770–790) añade `matched_contrato_line_id` y `derived_contrato_line_id`
    para contar solo las visibles (R11).
  - `posiciones_sin_sigrid(document_id)`, de solo lectura, con la misma lógica que la tabla de la ficha (R12).
- `application/services/review_service.py`: `approve_document` añade las posiciones al resultado
  (`ResultadoAprobacion.lineas_sin_sigrid`) (R12).
- `interface_adapters/web/app.py`: `approve_from_list` compone el mensaje de R12.
- `templates/document_detail.html`:
  - el aviso de R8 encima de «Líneas a Sigrid»;
  - la marca de cada fila, con la clase `fila-sin-sigrid`;
  - `data-aviso-sin-sigrid` en `#approve-btn`.
- `templates/documents_list.html`: la marca de R11 y el `onsubmit` con `confirm` del formulario «Aprobar».
- `static/app.js`:
  - `avisoSumaVigente` pasa a `avisosAprobarVigentes`, que devuelve `{suma, sinSigrid}` o `null`;
  - `guardarCabecera(true)` une los dos avisos en un solo `confirm` (R10);
  - al editar una fila, el aviso de arriba no se repinta: se relee al aprobar.
- `templates/_alta_sigrid.html`: nada si `avisos_sigrid` ya pinta texto y línea (se comprueba en T8). Si no, se
  añade el pintado.

**sv9** (`services/albaranes-alta-sigrid/`)
- `domain/services/validador_alta.py`:
  - `_con_importe` pasa a `va_a_sigrid`;
  - nueva `lineas_sin_datos(datos) -> list[tuple[LineaAlta, str]]`, con la fila y lo que le falta;
  - nueva `avisos_lineas_sin_datos(datos) -> tuple[dict, ...]` (R13, R14).
- `application/alta_sigrid_service.py`: `_flujo` calcula los avisos tras `leer_datos` y los guarda en `paso`;
  `_resultado` los antepone a `avisos` en todo resultado (R14). No pasan por `comparar` ni por `_bloqueantes`.

**Documentación**: `docs/ARCHITECTURE.md` (definición de «valorado» ~431, «Aprobar valida» ~596, valoración directa
~927) y `azure-apps/albaranes.md` (§11).

**Tests que hoy fijan lo que cambia** (se adaptan en la misma tarea que el cambio, con la traza RED):
- `test_f065_f1_aprobar.py`: r20 con una sola fila incompleta. Pasan a describir R5, todas incompletas.
- `test_f053_comun.py:70,73`: `manual` con un nulo y valor ⇒ `True`; `no_contract` solo con nulos ⇒ `False`.
- `test_f053_validador.py:140`: `sin_vincular` con Q nula sale de `cantidad_no_valida` y pasa a R13. La de Q 0 sigue
  dando `cantidad_no_valida`.
- `test_f053_t21b_valorado.py` y los r20 de `test_f078_aprobar.py` y `test_f106_aprobar.py`, si alguno usa una fila
  nula para provocar el error.

## 5. Ficheros que NO se tocan

- **sv6**: no se cambia qué escribe (ni 0 en vez de nulo: D5) ni su estado `ok`/`partial`.
- **sv3 y sv5**: tampoco se tocan.
- `ruesma_comun.alta_sigrid.es_linea_a_registrar` y `linea_a_sigrid`.
- `cuadra_linea` y la regla de F-106.
- `_exigir_valoracion_del_contrato_vigente` y `_exigir_cabecera_completa`.
- `orden_filas_ficha`.
- `comparar`, `clasificar` y el cliente de sigrid-api de sv9.
- `services/albaranes-persistencia/scripts/medir_admisibilidad_f053.py` (copia histórica, no se usa).
- La rama y la spec de F-133 (§8).

## 6. Funciones nuevas (firma y capa)

| Función | Capa | Responsabilidad |
|---|---|---|
| `es_linea_incompleta(cantidad_albaran, cantidad_convertida, importe) -> bool` | comun (dominio puro) | R1 |
| `va_a_sigrid(cantidad_albaran, cantidad_convertida, importe) -> bool` | comun | R2 |
| `aviso_sin_sigrid(posiciones: list[int]) -> str \| None` | sv4 domain | Texto de R8, R12 |
| `posiciones_sin_sigrid(display_lines) -> list[int]` | sv4 domain | Posiciones de la tabla de la ficha |
| `ReviewRepository.posiciones_sin_sigrid(document_id) -> list[int]` | sv4 infrastructure | R12, solo lectura |
| `lineas_sin_datos(datos) -> list[tuple[LineaAlta, str]]` | sv9 domain | R13 |
| `avisos_lineas_sin_datos(datos) -> tuple[dict, ...]` | sv9 domain | R14 |

`mensaje`: «sin importe» si la Q está y falta el importe; «sin cantidad» si falta la Q y el importe está; «sin
cantidad ni importe» si faltan los dos. La `referencia_linea` es la de `LineaAlta`, la misma que usan los motivos. No
se usa la posición de la ficha, que sv9 no conoce.

## 7. SQL

Ninguno: sin DDL ni columnas. `avisos_json` (sv9) ya existe y ya guarda avisos informativos (F-104). Solo cambia el
`SELECT` del listado de sv4 (dos columnas más de `albaran_line_valuations`).

## 8. Alineación con F-133 y F-118

**F-133** (`spec_ready`, aprobada el 2026-12-14). Su D3 = (a) decía: «no se aprueba hasta que cada fila tenga cantidad
e importe». Sobre ella se escribieron dos requisitos:
- **R28**: rechazo con «Líneas sin cantidad o importe» mientras quede alguna fila incompleta;
- **R29**: con todas completas se aprueba y sv9 da de alta sin vincular.

La decisión del humano del 2026-12-15 es **la opción (b) que F-133 descartó** («dejar aprobar con filas sin importe y
que sv9 las omita»). F-143 la toma de forma general, con aviso.

Encaje propuesto (D6 = a):
- **F-143 va primero**: es un fallo en producción, con prioridad 0.
- **F-133 R28** se reescribe con la regla de F-143. Si todas las filas están incompletas, sigue el rechazo (F-143 R5;
  el caso 2 de F-133, sin contrato ni importes, queda igual). Si solo lo están algunas, el albarán se aprueba con aviso
  y sv9 las omite (F-143 R4, R13, R14).
- **F-133 R29** no cambia.
- **F-133 D2** (la fila sin importe queda nula, no a 0) sigue valiendo y **encaja mejor**. Su motivo era que «a 0 sv9
  las omitiría sin avisar»; con F-143, la nula se omite **avisando**.
- El cambio de F-133 lo hace su propio flujo, no esta rama. El líder anota la reapertura de su D3 y su implementer
  adapta los tests R28 al rebasar sobre `dev`.

**F-118** (`pending`, sin spec, 2026-11-06). Pide que la sintética sin tarifa vaya a 0, no a nulo, para que no
bloquee ni viaje a Sigrid. Con F-143 la nula ya no bloquea y tampoco viaja. Recomendación (D5 = a): F-143 absorbe el
problema de F-118 y sv6 no se toca. Dos razones:
- con 0, la fila sería indistinguible de una valorada a cero y **no tendría el aviso** que el humano pide hoy;
- la LER sin tarifa (F-036 R17), «para que el revisor ponga el importe», necesita justo ese aviso.

Si tras desplegar molesta el aviso de las sintéticas que el proveedor nunca factura, se retoma F-118 solo para eso.

## 9. Despliegue y riesgos

Orden: **sv9 ⇒ sv4**. Las dos imágenes se reconstruyen con el comun nuevo. sv9 primero, porque acepta más de lo que
manda el sv4 de hoy y ya avisa. Si sv4 fuera primero y sv9 aún no estuviera:
- una manual con nulos daría `no_valorado`;
- una fila con importe y sin Q daría `cantidad_no_valida`.

Sin migración ni script, y los 20 pendientes de hoy quedan aprobables al desplegar sv4.

Riesgos:
- **Material real que no llega a Sigrid.** Son las 20 filas leídas sin importe: el coste no se imputa si nadie lee el
  aviso. Lo mitigan la confirmación (R10, R11), las marcas en la ficha y el listado (R8, R11) y el aviso en el alta
  (R14, R17).
- **H1 (revaloración tras aprobar)**: puede meter filas incompletas en un aprobado. Con F-143, sv9 al menos lo apunta
  (R14). El arreglo es aparte (P1).
- **Cambio de `esta_valorado`**: alcanza a sv4 (listado, ficha) y a sv9. Lo cubren R3, R15 y R19.

Alternativas descartadas:
- quitar la guarda solo para `synthetic_modifier`: el humano habla de toda línea;
- dar de alta en Sigrid a precio 0: crea líneas falsas en el ERP;
- registrar la cabecera sin líneas: sigrid-api exige líneas y cambiaría su contrato.

## 10. Verificación manual (humano)

- **MANUAL 1** (lo hace el líder en el navegador): pipeline local con Azurite según
  `infra/docs/levantar-pipeline-local.md`, sv9 en modo simulación y BBDD local.
  - Se toma un albarán local con valoración `ok` y se pone a NULL el importe de una de sus filas con un `UPDATE` en
    la BBDD **local**.
  - La ficha enseña el aviso y la marca. «Guardar y aprobar» pide confirmación y aprueba.
  - El alta `simulado` sale sin esa fila y con el aviso en el panel.
- **MANUAL 2**, tras desplegar: lectura de producción con el patrón `bloq.ps1`, que recuenta los aprobados con filas
  incompletas y los avisos `linea_sin_cantidad_o_importe` en `avisos_json`.

## 11. Frontera

**¿Cruza la frontera del proyecto? Sí, en documentación; no en contrato.**
- No cambia ningún endpoint, mensaje ni variable.
- La petición a sigrid-api sigue en el mismo formato: solo deja de llevar las filas incompletas, como ya pasa con las
  de importe 0.
- Sí cambian dos cosas que describe `azure-apps/albaranes.md`: la definición de «valorada» (§ valoración sin
  contrato, ~línea 622) y el contenido de `avisos_json` de `albaran_altas_sigrid`, que suma el aviso nuevo
  `linea_sin_cantidad_o_importe`, informativo y fuera de `ALTA_SIGRID_AVISOS_BLOQUEANTES`.
- Se actualiza **ese documento y solo ese**, en un commit aparte en `azure-apps` tras `git pull --rebase` (T11). El
  push lo hace el humano.

## 12. Decisiones

| Decisión | Opciones | Recomendado | Decidido |
|---|---|---|---|
| D1 Rigor | (a) `critico`, disparador 1 (cabecera); (b) `estandar` | (a) | |
| D2 Todas las filas incompletas | (a) no se aprueba, con aviso «Ninguna línea tiene cantidad e importe…» (R5); (b) se aprueba y sv9 queda `no_admitido` por `sin_lineas` (como hoy un albarán todo a 0); (c) se aprueba y sv9 lo cierra sin alta, con un estado nuevo | (a): aprobar es registrar, y sin ninguna línea no hay qué; deja intacto F-133 en su caso 2 (sin contrato ni importes) | |
| D3 Fila con importe y sin cantidad | (a) también se omite y se avisa (literal: «sin importe o cantidad»); (b) sigue bloqueando, porque lleva dinero | (a): hoy hay 0 casos en producción y la regla queda única | |
| D4 Cómo se avisa al aprobar | (a) confirmación (ficha y listado) más las marcas; (b) solo las marcas, sin confirmación | (a): mismo estilo que el duplicado de F-135 («aviso con confirmar, nunca impide») | |
| D5 F-118 | (a) F-143 absorbe su problema (no bloquea, no viaja) sin tocar sv6, y F-118 se cierra como absorbida; (b) absorberla entera: sv6 escribe 0 en las sintéticas sin tarifa; (c) F-118 sigue `pending` | (a), §8 | |
| D6 F-133 (D3, R28) | (a) F-143 primero; F-133 reabre su D3 hacia la regla de F-143 (R28 solo con todas incompletas); (b) excluir de F-143 las filas de valoraciones `no_contract`, de modo que F-133 D3 quede tal cual | (a): una sola regla; la frase del humano es general | |
| D7 Rastro en sv9 | (a) aviso `linea_sin_cantidad_o_importe` en `avisos_json`, que el panel ya pinta; (b) clave nueva en `peticion_json`; (c) sin rastro en sv9 (solo ficha y listado) | (a): sobrevive a la revaloración tras aprobar (H1) | |

**Preguntas:**
- **P1.** H1: una revaloración reescribe las filas de un albarán ya aprobado, en los 3 casos del 2026-11-20 y del
  2026-12-15. ¿Se abre una feature aparte para estudiarla y cerrarla? Recomendado: sí, con lectura de Log Analytics
  para ver quién publicó `q-valoracion`.
- **P2.** ¿La marca «⚠ N sin Sigrid» del listado sale también en los aprobados? Recomendado: sí, porque es el rastro
  que queda.
