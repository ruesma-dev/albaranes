<!-- progress/history.md -->
# Histórico del arnés

Registro append-only. El líder mueve aquí el resumen de cada feature terminada.

---


## F-110 · Descuento por línea en el alta en Sigrid (cerrada 2026-12-12)

Rigor `critico`, sv9 y sv4 (más comun, infra y `azure-apps`). Las líneas con descuento van a Sigrid con el precio bruto, el `dto` y el importe neto, tras la guarda `ALTA_SIGRID_ENVIAR_DTO`. Review APPROVED el 2026-11-02; desplegada el 2026-11-08 (sv9 y sv4 `r20261108-1033`) con la guarda encendida por el humano. T22 verde el 2026-12-12 en el datamart de Sigrid: desde el encendido, 137 de 564 altas de la app con bruto > neto (las 86 de FEYMACO); antes, 0 de 11 de FEYMACO; las líneas suman el neto en el 100 %. Al cerrar, `infra/00_capps_vars.ps1` versiona `"true"` junto con su test (`chore/f-110-cierre`). Las 16 altas grabadas en neto antes del encendido se quedan así (D5). Detalle en `progress/manual_F-110.md` §T22.

## F-074 · Un albarán de varias páginas es UN albarán (cerrada 2026-11-30)

Rigor `critico`, solo sv1 (más infra y `azure-apps`). La IA (Gemini `gemini-4-argon`) propone dónde empieza cada albarán de un PDF multipágina y el código solo separa (confianza < 80, sin número, número distinto, copia, proveedor u obra distintos, grupo > 10 páginas); bloque B: varios adjuntos de un mismo correo (fotos o PDF) se unen en un PDF y pasan por lo mismo. Interruptores `SEGMENTACION_ENABLED` y `SEGMENTACION_CORREO_ENABLED`. Reviews APPROVED de A y de B (B con un ciclo CHANGES_REQUESTED: PDF de 0 páginas). Mutación: A 96/100 y B 93/100, con 4 y 7 equivalentes aceptados por el humano. T12 (PDF reales, dos modelos), T22 (correo simulado) y T13/T23 (pipeline local) en verde. Desplegada el 2026-11-29 (sv1 `r20261129-1406`, A y B encendidos); verificada el 2026-11-30 con un PDF de 2 páginas juntado y un lote de 10 albaranes separado. Seguimiento: el bloque B sin caso real. Lecciones: el `.venv` local de un servicio puede ir por detrás de su manifest (sv2 sin `tzdata`); tras reiniciar Windows, WinNAT puede reservar 7941–8040 (`net stop/start winnat`).

## F-077 · «Guardar y aprobar» guarda antes las filas, «Alta en curso…», tooltip del ⚠ y motivos de línea (cerrada 2026-11-11)

Rigor `estandar`, solo sv4. Review APPROVED (pasada 2), desplegada desde el sv4 `r20261018-1741`. T14 (líder en Chrome): puntos 1–3 VERDE (18-10); punto 5 aceptado con el uso real (19 aprobaciones con filas guardadas). Punto 4 (partida `zzzz`): el aviso de la spec no puede salir, porque el combo de partida devuelve el valor anterior al salir de la casilla (F-065 O6); repetido el 2026-11-11 con toda escritura bloqueada en la página: ninguna fila enviada, solo el PUT de aprobación (bloqueado). Dado por bueno por el humano el 2026-11-11: una partida no válida nunca se guarda, aunque el texto escrito se pierde sin aviso. Lección: antes de fijar una verificación manual de UI, comprobar que el componente deja llegar al estado que se quiere observar.

## F-112 · Año del albarán mal leído: la IA lee la fecha con la del correo como referencia (cerrada 2026-11-11)

Rigor `estandar`, solo sv2. IA1 recibe el día de recepción del correo (Europe/Madrid) como referencia y los cuatro prompts de fase 2 revisan siempre la fecha con la Regla del año (`patron_aplicado = anio_fecha_recepcion`); una fecha antigua impresa de verdad se respeta. Review APPROVED, cobertura del diff 99,8 %. T10 `comparar_fecha` VERDE con los modelos de producción (`gemini-4-argon`, `gpt-6.1-sol`): juego A con mayoría exacta tras IA2 en 14 de 15 casos de año (base 7), C2–C7 OK. FEC-015 (Anfersa 1788248802) confirmado por el humano como 2026-10-02. **Evals con LLM (T11): ROJO aceptado por el humano** (2026-11-10, «ok a 2»): IA2 VERDE; IA1, IA3, IA4 y E2E ya rojos antes de F-112, y los 4 fallos de fecha de IA1 son de día o mes, no de año (3 ya fallaban el 19-10). Lección: en local hay que fijar `GEMINI_MODEL`/`OPENAI_MODEL`; con el defecto `gemini-2.5-flash`, google-genai 3.0 devuelve 400 en todas las llamadas (con `gemini-4-argon` funciona). Desplegada el 2026-11-10 (sv2 `r20261110-1643`); verificado en el log. Pendiente T13 (solo lectura): SQL de design §8 hacia el 2026-11-24 y otra vez en enero de 2027.

## F-117 · Partida equivalente en la obra (cerrada 2026-11-09)

Rigor `critico`, comun 0.14.0 y sv6. Cuando la partida leída no existe en la obra, sv6 propone la equivalente única por dos reglas deterministas (letra pegada en la hoja de la obra, `CI.03.08` ⇒ `CI.03A.8`; sufijo de 3 o más segmentos, `04.01.07` ⇒ `02.04.01.07`) y la manda a revisión no bloqueante (`partida_equivalente:`); con varias candidatas, revisión sin IA. Interruptor `PARTIDA_EQUIVALENTE_ENABLED` (defecto `true`). D1–D9 = (a). Review APPROVED (pasada 2), mutación 32/32. Desplegada el 2026-11-09 (sv6 `r20261109-0739`). Medición tras el despliegue (solo lectura): las mismas 6 líneas de la spec (0719), todas ya aprobadas con la partida que pondría la app, 0 falsos positivos; D7 sin nada que revalorar. Sin observar todavía una lectura nueva resuelta en producción. **Evals con LLM: renuncia del humano** (2026-11-09, «cierra todo ya»): los fixtures no traen la lista de partidas de la obra y `evals/procesos/sv6_build.py` no aplica la normalización, así que la pasada no observa F-117, y la base ya salía ROJO (06-10 y 19-10).

## F-098 · Selector de partidas por capítulo y partida con su código completo (cerrada 2026-11-08)

Rigor `critico`, comun, sv4, y tests en sv6 y sv9. Chips por capítulo; la partida se guarda con su cod y se enseña completa. Review APPROVED (pasada 2). T18 en producción solo mirando (28-10). T20: reelegir la misma partida no envía nada, porque el valor pintado no cambia; las 2 líneas de la 0686 (3ac58fca) se corrigieron con «Valorar ahora» y quedaron con final `21.02.21` (comprobado en BBDD). No probado en producción: «Dividir» y un alta real con esas líneas.

## F-076 · La partida se normaliza contra las de la obra (cerrada 2026-11-08)

Rigor `critico`, sv6, sv4 y comun. sv6 fija el código exacto de Sigrid cuando la equivalencia es segura. Review APPROVED (pasada 2). T19 el 2026-11-08: 11 documentos revalorados y 3 líneas de `355449d9` corregidas a mano a `CI.4.18`; `medir_f076_partidas` da 0 «normalizable sin normalizar» en pendientes (10 en aprobados, que sv9 ignora) y 11 fuera de lista. No se cotejaron una a una las 6 sin candidata de `progress/spec_F-076.md` §2.2.

## F-085 · Modelos de producción por fase (cerrada 2026-11-08, sin T11)

Rigor `critico`, sv2 y sv5. IA1 `gemini-4-argon`; IA2, IA3 e IA4 `gpt-6.1-sol`, con `infra/create_capps.ps1` al día y sv2 con las credenciales de sigrid-api. Review APPROVED (pasada 2, `progress/review_F-085.md`). Comprobado en producción el 2026-11-08 (solo lectura): variables de sv2 y sv5 y log de sv5 `r20261107-1023` con esos modelos, sin Traceback. La medición de pago (T11) pasa a F-083 por decisión del humano; por tanto el veredicto de design §6 sigue sin darse. Opus 5.5 en IA3: F-086.

## F-064 · IA1 e IA2 ignoran al cliente y la IA2 confirma el proveedor (cerrada 2026-11-08)

Solo sv2 y evals, rigor `critico`. Los prompts dicen que el proveedor es el emisor y que las empresas del cliente (`CIFS_PROPIOS`, Construcciones Ruesma) se ignoran; la IA2 confirma el proveedor. Review APPROVED (`progress/review_F-064.md`, O1). T9: comparador sin CIF del cliente (0/0). T10: IA1 152 (≤ 154), IA2 2 (≤ 4). T12: vigilancia en producción desde el 2026-10-18, medida el 2026-11-08: 170 merges nuevos, 0 con `proveedor_cif_propio:`. Queda abierta, sin bloquear, la propuesta de añadir el albarán real de F-063 al banco. Detalle en `progress/impl_F-064.md`.

## F-116 · Guardado automático de la ficha al salir de cada campo, sin bloquear (cerrada 2026-11-02)

Solo sv4. Cabecera (fecha, número, forma de pago, notas) por un `PATCH /api/documents/{id}/cabecera` parcial; cada fila editable se guarda al salir de una celda con el PATCH de siempre sin `?bloquear=1` (recálculo de F-106, «✋», sin bloquear). Los botones Guardar / Guardar todas / Guardar y aprobar siguen bloqueando, ahora también las filas autoguardadas, y esperan a una Cola en serie que envuelve `fetch`. Fallos sin `alert`, aviso al salir con escrituras en curso, una entrada de deshacer por autoguardado. Review APPROVED (pasada 1, `progress/review_F-116.md`; O1–O3 sin bloqueo). M1 en Chrome (líder, `progress/impl_F-116.md` §8); desplegado el 2026-11-02, sv4 `r20261102-1328`; M2 en producción en solo lectura (líder). Pendiente menor: con la fecha en rojo el `title` sigue diciendo «Guardado automáticamente».

## F-108 · Fecha y número de albarán editables con calendario (cerrada 2026-11-01)

Solo sv4. La fecha se ve `dd/mm/aaaa`, se guarda `AAAA-MM-DD` y admite varios formatos al escribirla; botón «Calendario»; fecha imposible ⇒ rojo, aviso y no se guarda; no se aprueba sin fecha ni número (R11). Review APPROVED (pasada 1, `progress/review_F-108.md`). M1 en Chrome (líder); desplegado el 2026-11-01, sv4 `r20261101-0929`; M2 en producción en solo lectura (líder); Edge y M3 confirmados por el humano. Petición nueva del humano al cerrar: que fecha y número se guarden solos, sin pulsar Guardar (feature aparte).

## F-113 · El MIME real del adjunto manda sobre el que declara Graph (cerrada 2026-11-01)

Las fotos de WhatsApp llegaban como `application/octet-stream` y OpenAI las rechazaba. `ruesma_comun.mime` (comun 0.9.1) detecta el tipo por el contenido y corrige nombre y MIME en sv1 y sv2. Review APPROVED (pasada 1, `progress/review_F-113.md`; O3 y O4 sin bloqueo). T9 (30-10): 6 documentos atascados, todos del 2026-10-30, se recuperan a mano. Desplegado el 2026-10-31: sv1 `r20261031-0052`, sv2 `r20261031-0054`. T11 (2026-11-01, solo lectura): 0 casos nuevos; siguen solo los 6 del 30-10. Pendiente del humano: recuperar esos 6 y publicar `azure-apps` `cff9063`.

## F-115 · Cambiar el proveedor reinicia contrato y valoración, no las líneas (cerrada 2026-10-31)

Una sola regla en comun 0.11.0: el contrato seleccionado tiene que ser del CIF y de la obra del albarán. Se aplica al guardar en sv4, al empezar el enriquecimiento en sv3 y en la ficha; si no cuadra, se retira, se rebusca y se revalora sin regenerar líneas. Al cambiar la obra se conserva el proveedor y cambia el contrato (D2). sv4 pide confirmación antes de cambiar el proveedor y no deja aprobar con una valoración de otro contrato. T0 (producción, solo lectura): 0 casos. Review APPROVED (pasada 1, `progress/review_F-115.md`; O1–O3 sin bloqueo); T13 en Chrome por el líder; desplegado el 2026-10-31: sv3 `r20261031-2046`, sv4 `r20261031-2049`, logs limpios. Pendiente del humano: publicar `azure-apps` `7c6081b`.

## F-106 · Editar una línea recalcula el importe o el precio (cerrada 2026-10-31)

Rigor `critico`. Cantidad, precio o descuento recalculan el importe; el importe despeja el precio; lo editado a mano se conserva al revalorar, al cambiar de obra y al volver a buscar contrato («✋», «Volver a lo calculado»); una fila que no cuadra sale en rojo, no se aprueba y sv9 no la da de alta (`linea_no_cuadra`). comun 0.10.0. Review APPROVED (pasada 2, `progress/review_F-106.md`); mutación de 325 mutantes con 5 equivalentes aceptados por el humano el 31-10 (`progress/mutacion_F-106.md`); T22 en Chrome con el pipeline local en verde y T23 del humano (`progress/pruebas_F-106_T22.md`: 3 altas antiguas descuadradas, se corrigen a mano en Sigrid). Desplegada el 31-10: sv6 `r20261031-1500`, sv9 `r20261031-1503`, sv4 `r20261031-1506`. Detalle en `progress/impl_F-106.md`.

## F-103 · El alta no hereda la facturación de la plantilla (cerrada 2026-10-28, sin código)

Rigor `critico`, cerrada sin código. La causa (la cabecera del alta se clonaba del último albarán del proveedor y
arrastraba facturación y fechas) la quitó sigrid-api en el origen con su F-015 (cabecera por lista blanca, desplegada
el 2026-10-24 18:21:18 UTC, `60db955`). El humano decidió el 24-10 no limpiar las altas ya escritas y el 28-10 («todo
a») dejar fuera el detector y que sv9 mande campos de cabecera explícitos. Verificación en solo lectura del líder
(`progress/verif_F-103.md`): 17 altas escritas desde F-015 sin `idefac`, `fecent`, `feclim`, `cocide` ni `dcarec`;
las cinco con `fecfac` las facturaron usuarios a mano después del alta (`dbo.log`, `ope` 5/30). Review APROBADA en la
pasada 2 (`progress/review_F-103.md`). La spec v1 (rama `feature/F-103-alta-sin-facturacion-heredada`, `563d264`) no
se fusiona; su Bloque C lo absorbió F-104.

## F-069 · Usuario y empleado de Sigrid de quien aprueba (cerrada 2026-10-26)

Rama `feature/F-069-usuario-empleado-sigrid`, rigor `critico`, sv9, sv4 e infra. El alta en Sigrid lleva el `usu` y el
`empide` de quien aprueba: Lista de equivalencias → parte local del correo contra `dbo.usu.cod` / `dbo.emp.traele` →
Respaldo, y `empide` nulo si no se encuentra. Review APROBADA en la pasada 2; superviviente equivalente y E5 (las 65
altas antiguas con 2425207 se dejan así) aceptados por el humano el 2026-10-24. T16: desplegada el 2026-10-24 (sv9
`r20261024-0845`, sv4 `r20261024-0848`, Lista vacía). T17 (líder, solo lectura, 2026-10-26): AC26/30675, 30676 y 30770,
aprobadas por odomingo, llevan `dca.empide` 1363636, el de su correo; el panel de alta de 30675 enseña «Usuario de
Sigrid: odomingo · Empleado de Sigrid: 1363636» y los avisos de Sigrid. Pendiente fuera de la feature: push de
`azure-apps` `3119ae3` (lo decide el humano).

## F-084 · El banco de evals valora de verdad (cerrada 2026-10-23)

Rama `feature/F-084-banco-valoracion`, rigor `critico`, solo `evals` (ningún servicio cambia). IA3/IA4 del banco
producen líneas valoradas con las líneas de contrato reales de Sigrid (T12/T13: 18 contratos, 3159 líneas, versionadas
en `evals/fixtures/inputs/` por decisión del humano del 2026-10-23) y el documento del contrato cuando existe (R33).
Tolerancia de 0,05 € en importes y precios (R37). D5: la partida no se mide en IA3 (R38) y E2E recibe la de IA1 (R39).
Línea base con LLM (T14, `gpt-6.1-sol`): IA3 212 fallos, IA4 27, E2E 312; R28 = 23,5 % sin las 28 sintéticas `?`,
aceptado por el humano como línea base en lugar del 20 %. Review APROBADA en la pasada 3. Siguientes: F-100 (IA4 casa
todas las líneas) y la tarea de datos de `rol_linea` en las 28 sintéticas.

## F-075 · El importe del albarán manda (cerrada 2026-10-21)

Rama `feature/F-075-importe-leido`, rigor `critico`, comun, sv2, sv3, sv5, sv6 y sv4. Sin contrato y con importes
leídos, sv6 valora directo con los importes del albarán (`valoracion_directa_albaran`), se aprueba y sv9 da el alta
sin vincular; con contrato, lo leído ya mandaba (F-019) y se añade `valorado_distinto_de_albaran`; IA1 lee el pie
(base, tipo, cuota, total) y `pie_no_cuadra` va a revisión; sv4 enseña una columna «Importe» (albarán · sin IVA o
valorado). Review APROBADA en la pasada 2; T17 (evals con LLM) en verde; T18 desplegado por el humano el 2026-10-19.
Pruebas en la app (2026-10-20): bandeja e importes en la ficha, y en `dfdc8aab` (DISCOIN, sin contrato) valoración
directa 183,74 € y alta `simulado` sin motivos, con previa local aceptada por Sigrid. O3 pasó a F-082.

## F-073 · Proveedor por nombre con similitud y sin elegir en empates (cerrada 2026-10-21)

Rama `feature/F-073-proveedor-por-similitud`, rigor `critico`, solo sv3. Un único criterio de proveedor por nombre
(similitud de razón social: TEYMACO casa con FEYMACO); en un empate no se elige y la cabecera va a revisión con
`proveedor_nombre_ambiguo` (incidencia del 0694). Review APROBADA (pasada 1); H3 → ampliación de F-059, H4 → F-080.
Desplegada en sv3; paso 0 en verde el 2026-10-20 (los tres merges del 0694 con FEYMACO y CTSU24/0466; observación: el
origen del proveedor queda `deterministic` tras re-buscar, no `manual`).

## F-080 · Proveedor en sv3: tras un empate por nombre, la familia solo elige entre los empatados (cerrada 2026-10-20)

Rama `feature/F-080-empate-solo-entre-empatados`, rigor `critico`, solo sv3 (`header_resolver_service.py`), sin DDL
ni comun. Nace del H4 de la review de F-073: tras un empate por nombre, los puntos por familia podían elegir a un
proveedor ajeno al empate con similitud 0. **Arreglo** (P1 = (b) del humano): la carrera por puntos de hoy, pero el
ganador tiene que ser uno de los empatados; si la familia no separa a ninguno, la cabecera va a revisión con
`proveedor_nombre_ambiguo`. 36 tests, cobertura de lo cambiado 100 %, mutación 5/5 muertos. Review APROBADA en la
pasada 1. Desplegada por el humano en sv3 (`r20261019-1114`, 2026-10-19).

## F-078 · La línea valorada guarda lo que se ve (cerrada 2026-10-20)

Rama `feature/F-078-linea-guarda-lo-que-se-ve`, rigor `critico`, comun, sv6 y sv4. Nace del `no_admitido` con
`falta_descripcion` de `86c13097` (16-10): la ficha pintaba descripciones sacadas de `contrato_lines_derived` que no
estaban guardadas. **Arreglo**: cada fila de `albaran_line_valuations` guarda descripción, unidad y cantidad de la
ficha; la ficha pinta solo la fila; sv9 no cambia. Review APROBADA en la pasada 2. MANUAL T12–T14 en verde
(2026-10-18): relleno `--aplicar` de 94 filas con relectura a 0 y «Solicitar alta» en `86c13097` → `simulado`
(`COMMIT=false`). Desplegada con F-076/F-077 en sv6 (`r20261019-0949`) y sv4 (`r20261019-0955`).

## F-072 · Arnés: la caché de suites de init.sh tiene en cuenta las dependencias (cerrada 2026-10-16)

Rama `feature/F-072-cache-con-dependencias`, rigor `critico`, arnés (`harness/cache_suites.py`, `init.sh` §7 bis,
`servicios.json`). **Problema**: la caché por servicio solo miraba la carpeta del servicio; un cambio en la comun no
invalidaba sv1–sv9. **Arreglo**: la clave de cada suite incluye sus dependencias declaradas (`depende_de`, `importa`,
`entradas_no_versionadas`), el intérprete y la huella del `.env` por metadatos; `[AVISO]` sin caché si un módulo viene
de fuera del repo; `ARNES_SIN_CACHE=1` para forzar. Review APROBADA en la pasada 2 (equivalentes 3 y 5 aceptados por el
humano). Porte a `arnes-base` 1.7.16 (commits locales `78a67aa` y `8f72cdc`, sin push). MANUAL T16 del humano en verde
(2026-10-16): en `dev`, sv1–sv9 y comun desde caché; con un comentario en la comun, los ocho vuelven a ejecutar su suite.


## F-053 · Alta en Sigrid de los albaranes aprobados (cerrada 2026-10-16)

Rama `feature/F-053-alta-sigrid`, rigor `critico`, servicio nuevo **sv9** (`ca-sv9-alta-sigrid`, consume `q-feedback`)
más sv4 (panel «Alta en Sigrid», bloqueo de lo registrado), sv6, sv3 y comun. Al aprobar, sv9 da de alta el albarán
en Sigrid vía sigrid-api (previa y commit, idempotente por `referencia_externa`), cuelga el PDF y guarda el
resultado en `albaran_altas_sigrid`; lo registrado queda bloqueado en la app. v8: `usu` = login de quien aprueba o
respaldo `pgris`. Fases 1, 2 y v8 APROBADAS. Pruebas: T26–T27c en local (agente, por delegación); T51 y T29 en Azure
por el humano: primera grabación real `AC26/29714` correcta e idempotencia en verde (2026-10-16). T0 y T28
descartadas por el humano. Hallazgos que abren features: partida con cero a la izquierda (F-076), líneas cuya
descripción no estaba guardada (F-078), ficha desfasada tras aprobar y motivos invisibles (F-077), aviso de
descripción en líneas vinculadas (F-079). **Escritura apagada** (`COMMIT=false`) hasta desplegar F-078, F-076 y F-077.


## F-070 · La obra siempre con el 0 inicial, salvo VAR y POSTV2 (cerrada 2026-10-15)

Rama `feature/F-070-obra-con-cero-inicial`, rigor `critico`, comun + sv3 + sv4 + sv9. **Problema**: HERMANOS SAN JUAN con
obra `686` en el merge; sv4 consultaba Sigrid con `686` y el combo de partidas solo daba «Almacén». **Arreglo**: regla
única en `ruesma_comun.obras` (`CODIGOS_OBRA_SIN_CERO`, `canonizar_codigo_obra`); sv3 sella la obra canónica, sv4 la
usa en las tres consultas y al guardar la cabecera, sv9 en el alta. VAR y POSTV2 pasan a ser obras válidas. Review
APROBADA en la pasada 2 (CR1: campaña a mano sin tests textuales; #17 equivalente aceptado por el humano). Desplegada
el 2026-10-15 (sv6, sv3, sv9, sv4 r20261015-0947, lanzado por el líder a petición del humano); verificada en pantalla.
Los merges antiguos con 3 cifras los corrigió el humano a mano en la BBDD. Fuera: filtro por empresa del combo de
partidas (VAR, POSTV2, 0711 mezclan la empresa 28), sin ficha todavía.


## F-054 · sv1 ingiere los PDF e imágenes de correos adjuntos encadenados (cerrada 2026-10-02)

Rama `feature/F-054-correo-adjunto-encadenado`, rigor `estandar`, solo sv1 (`services/albaranes-email`) + un párrafo
en la regla 9 de `docs/ARCHITECTURE.md`. **Problema** (petición del humano, 2026-09-30): albaranes que llegan como
**correo adjunto** (`message/rfc822`, a veces anidado) con el PDF dentro. sv1 los descartaba: si era el único
adjunto, el correo iba a `Errores` («sin adjuntos elegibles»); junto a un PDF directo, el interior **se perdía en
silencio** y el correo iba a `Procesados`; un `.eml` como `fileAttachment` viajaba opaco a sv2. Modelo: F-020 de
`partes` (rama `dev`), con la lógica traída y adaptada, sin importar nada.

**Qué se hizo**: clasificación en una pasada (correo adjunto = `message/rfc822` sin mayúsculas, item/file/sin
`@odata.type`, no inline, no reference, bajo `MAX_ATTACHMENT_MB`; uno descartado no cae a la regla de directos; los
directos, sin cambios); `$value` con el cliente Graph de siempre; `MimeDocumentoExtractor` (puerto en `domain/ports`,
stdlib `email`, recursión propia con nivel) saca PDF (tipo o `.pdf`) e imágenes `image/*` con disposición
`attachment`; tope de 5 niveles, todo o nada; cada documento interior bajo el límite sigue el camino del directo
(troceo, intake, `correlation_key = email:{exterior}:{sha página}`) con `correo_adjunto_id` y `correo_adjunto_nivel`
en el `meta`; `Procesados` sii nada falló y entró ≥ 1 página aceptada; logs sin `name` de Graph ni nada del
interior. `main.py` inyecta el extractor (argumento obligatorio). Sin SQL, infra, colas ni contrato de blob;
`azure-apps/albaranes.md` no cambia.

**Decisiones del humano**: **DH1** (09-30) extractor en sv1, no en `ruesma_comun`; **DH2** (09-30) directos sin
cambios, 5 niveles todo o nada; **DH3** (09-30) el contexto de IA1 (F-048) es el del correo **exterior**, cabeceras
del interior fuera; **DH4** (09-30) fuera hilo/`conversationId`, enlaces SharePoint/OneDrive, `.msg` y reproceso
automático de `Errores`; **DH5** (10-02) «si no tiene pdf pero tiene imagenes validas, tambien vale».
**Decisiones de diseño** (aceptadas por el humano el 10-02): **DA1** `$value` y no `$expand`; **DA2** tope constante
de 5, todo o nada; **DA3** un `fileAttachment` `.eml` también se abre; **DA4 v2** correo adjunto sin PDF ni imagen
válida junto a otras páginas aceptadas ⇒ `Procesados` con WARNING (solo él ⇒ `Errores`); **DA5** traza en el `meta`,
no en la cola; **DA6** no se loguea el `name` de Graph del correo adjunto (lleva el asunto del interior); **DA7** las
páginas duplicadas cuentan como aceptadas; **DA8** imagen válida = `image/*` con disposición `attachment` (el «no
inline» de Graph en MIME), sin filtro de tipo de imagen.

**Verificación**: review de cierre APPROVED (`progress/historico/review_F-054.md`): `init.sh` exit 0, raíz 1067
passed, sv1 **205 passed** (107 nuevos de F-054; los 98 de F-048 sin tocar aserciones), **cobertura 100 %** de 184
líneas cambiadas. Fase RED con traza para R1, R7, R9, R15, R21 y R25; R3/R16 (no regresión de directos) escritos
en verde contra el pipeline sin modificar. Campaña muestreada (20 de 77, semilla `20260820`): **19 muertos, 1
equivalente** (`split("/", 1)` vs `split("/", 2)`); la primera pasada dio 2 huecos reales más, cerrados con tests.
El reviewer reinyectó 4 mutantes a mano (RM4) con el resultado esperado.

**Pendiente del humano** (en `current.md`): merge a `dev`, `.\deploy.ps1 -Only sv1` + `.\check_deploy.ps1` y la
**T12 MANUAL** (devolver los correos de `Errores` con correo adjunto, uno primero, como no leídos). No bloquea el
`done`.

**Observaciones que quedan como historia**: **O1** · unos bytes basura no vacíos en un correo adjunto se leen como
`text/plain` y salen por R22 (WARNING), no por R11 (ERROR); el destino es el mismo. **O2** · `Content-Type: image/`
sin subtipo daría `documento_<n>.` sin extensión (cosmético). **Riesgos aceptados** (design §9): sin tamaño mínimo
de imagen (un logo adjuntado como `attachment` gasta una extracción de IA); una imagen sin `Content-Disposition` se
ignora. **Hallazgo aparte**: `services/albaranes-email/infrastructure/graph/token_provider.py` es copia literal del
de `ruesma_comun` (ficha propia pendiente de abrir).

Informes: `progress/spec_F-054.md`, `progress/explore_F-054_encadenados.md`, `progress/historico/impl_F-054.md`,
`progress/historico/review_F-054.md`, `progress/mutacion_F-054.md`.

## F-052 · Proveedores de la obra truncados y contrato sin re-búsqueda en sv4 (cerrada 2026-10-01)

Rama `feature/F-052-proveedores-truncados`, rigor `critico`, servicios sv3 y sv4 (+ `ruesma_comun` 0.7.0).
**Problema** (SS-0026122 de SALMEDINA, caso RES-007, obra 0691): `fetch_contratos_resumen_por_obra` de sv3 traía una
fila por LÍNEA de contrato sin orden ni `DISTINCT`, con el `max_rows=1000` del cliente y `truncated` ignorado: 2.083
filas de 81 proveedores, sv3 veía 1.000 al azar y el bueno (B82899550) entraba o no según la ejecución. 74 obras
afectadas, en dos caminos del resolver (propuesta por nombre si el CIF leído no existe; obra + familia sin CIF, que
podía elegir OTRO proveedor). Y sv4 no rebuscaba el contrato al cambiar el CIF u obra, y pintaba «no se encontró
contrato para CIF X» con el CIF actual aunque se buscó con el anterior. El 1.000 era del cliente, no de sigrid-api.

**Qué se hizo, por bloque** (spec v2, rehecha tras `explore_F-052_grano.md`: el problema era el grano):
- **A (T1–T6, comun + sv3)**: `ruesma_comun.sigrid.lectura` (`PoliticaTruncado`, `SigridRespuestaTruncada`,
  `comprobar_truncado`, `leer_paginado`); doble `MockTransport` de sigrid-api; `_post_sql_read` con política por
  consulta; `header_and_lines` y `search_proveedores` (3.543 proveedores, ya cortada a 1.000) paginadas; resumen de
  obra con UNA consulta agregada (`WITH` + `FOR XML PATH`, una fila por proveedor, ≤ 163), `NO_TOLERA`.
- **B (T7–T10, sv3)**: nota de revisión que distingue «no se pudo consultar» de «nadie casa»; obra + familia
  degrada con WARNING; rastro de búsqueda en 4 columnas `contratos_busqueda_*` (DDL idempotente) sellado en las 5
  salidas de `enrich_merge_document`, best-effort.
- **C (T11–T13 bis, T15, T17, sv4)**: el bloque de contrato dice con qué CIF y obra se buscó y marca el desfase
  (`estado_busqueda`, 5 estados); «Guardar» relanza la búsqueda si cambian CIF u obra (D4-A); fallback local sella
  el rastro; `sigrid_lookup_client` con `comprobar_truncado`.
- **D (T14, T14 bis, T16, T18)**: script de verificación de solo lectura; página de 499.999 y `max_rows` ≤ 500.000;
  `azure-apps/albaranes.md` (`141f9aa`, orden sv3 → sv4 obligatorio); `docs/ARCHITECTURE.md` «Acceso a datos».

**Decisiones del humano**: D1–D7 de la spec v2 (2026-09-30): D1 consulta agregada sin paginar; D2 cada servicio su
SQL, solo `lectura.py` compartido; D3 paginar solo `header_and_lines` y `search_proveedores`; D4 = B + A (D4-A:
«Guardar» rebusca si cambian CIF u obra); D5 sin backfill (saneamiento manual en T23); D6 clientes colindantes a
ficha aparte (registrada al cerrar como F-057); D7 efecto en los dos sentidos, aceptado sin medir el saldo.
**O-C1**: sin rastro, el primer «Guardar» busca una vez. **CR-C1**: normalizador de obra único en
`ruesma_comun.obras` (sv3 y sv4). **T14 bis** (2026-10-01): sigrid-api admite `MAX_ALLOWED_ROWS=500000`, así que
página de 499.999 y tope de 500.000. `ruesma_comun` sube a **0.7.0**. **Mutación**: 2 supervivientes ACEPTADOS
(«1, ok»): `scripts/verificar_f052_proveedores_obra.py:48` equivalente y `obras/codigo.py:39` falso superviviente.

**Verificación**: reviews A–D aprobadas y review de cierre APPROVED (`init.sh` exit 0, raíz 1067 passed, cobertura
98,2 %); campaña T19 220 mutantes / 218 muertos / 2 aceptados (`progress/mutacion_F-052.md`). MANUAL del humano
(2026-10-01): **T20** (R29) 5/5 con 81 filas, `truncated=false`, B82899550 dentro con score 1,00, máx. 5,47 s,
CTSU24/0402 con 5 líneas en 1 petición; **T21** (R30) 0691 81 filas (2.083 por líneas) y 0696 163 (5.558), 0
diferencias de familias y 0 CIF de más o de menos; **T22** (R31) doc 77a0c01f en local: sin rastro el primer
«Guardar» buscó, CIF leído B82805550 inexistente → propuesta B82899550 (1,00), cambio + «Guardar» → CTSU24/0402 y
recarga sola. T23 (saneamiento) queda tras desplegar, en `current.md`.

**Observaciones que quedan como historia** (review de cierre):
- **O-B2 · decisión del implementer, compartida por el reviewer, nunca aceptada por escrito por el humano**:
  extensiones de R21: `replace_contratos` falla tras consulta correcta → rastro `error`; `enabled=False` → sin sello.
- **O-B1 · límite conocido**: si `get_merge_cif_and_obra` lanza (BBDD caída), se queda el rastro anterior.
- **O-C5**: 8 scripts `diagnose_*`/`trace_*` de sv3 conservan su copia del normalizador de obra (no son runtime).
- **O-D1**: el `timeout_s` de httpx es por operación, no un plazo total. **O-D2**: el 500.000 consta «leído el
  2026-09-30» y `sigrid_api.md` §4.1 dice 2026-08-18. **O-D3**: `azure-apps` §8 cita «sv7 → sv3» (sv7 ya no
  existe). **O-D4**: R29 imprime filas y contrato, no los compara solo (lo contrasta el humano). Cosméticas.
- **O-F1**: la fila «`init.sh` final» de «Evidencias» de `impl_F-052.md` dice 97,5 %; el vigente es 98,2 %.
- **O-F2**: `sv3.md` §6.3 y `sv4.md` §9.1 no citan `contratos_busqueda_*`; la fuente vigente es `azure-apps` §3.

Informes: `progress/spec_F-052.md`, `progress/impl_F-052.md`, `progress/impl_F-052_T19_supervivientes.md`,
`progress/review_F-052*.md`. Lo vivo tras el cierre (merge, despliegue sv3 → sv4, T23, fichas F-056 y F-057), en
`progress/current.md`.

## F-048 · El texto del correo como contexto de IA1 (cerrada 2026-09-29)

Rama `feature/F-048-correo-contexto-ia1`. sv1 lee asunto y `uniqueBody` (solo GET) y lo guarda en el blob
lateral `input/{id}.correo.json` (`MensajeExtraccion.correo_blob`); sv2 lo pasa a IA1 y a IA2 como DATO, IA1 lee la
obra del correo y la del papel por separado y un resolver puro cruza con la tabla de D5 (todas las obras con
contrato, normalización D9): manda el correo si es obra de la lista; a revisión solo discrepancia
(`correo_obra_distinta_papel`) y correo ambiguo (`correo_obra_ambigua`, prefijo elegido para que la red de obra de
F-002 no los borre); sv3 lo persiste en `raw_extraction_json`; sv4 pinta el aviso. El cuerpo no llega a ningún log
(tres fugas cerradas: logger de IA, respuesta de OpenAI, `retry_policy`). Partida del correo: fuera de alcance.
Verificado: reviews por bloques A–F aprobadas; dos campañas de mutación (410 mutantes, 0 sin justificar; 3
equivalentes y 6 de `GestoRevisor` aceptados por el humano); cobertura 98,3 %; T40 aceptada por el humano con la
pasada `completa` sin correo y el comparador de obra (la rama deduce bien la obra donde `dev` daba null); T36–T39
verificadas por el humano con correos reales al buzón de dev y sv1 local. De paso: runner de evals con fallos
aislados (`ERROR` nunca deja VERDE), `evals/comparar_obra.py`, y solo `evals/inyeccion.py` traída de F-047 (su
cableado pendiente está anotado en la spec de F-047). Informes: `progress/impl_F-048*.md`,
`progress/review_F-048_*.md`, `progress/analisis_evals_F-048.md`.

## F-001 — Test de estructura del monorepo (done, 2026-08-13)

- Rama `feature/F-001-test-estructura` (pendiente de merge a `dev` por el
  humano). Commits `8dd31e1` (test) y `564df13` (informes).
- Entregable: `tests/test_estructura_monorepo.py` — 4 tests trazables
  (R1–R4) que validan `harness/servicios.json` contra el árbol real; R5 es
  el propio portero (exit 0, justificado por escrito).
- Verificado: 4 passed en 0,02 s; portero completo en verde; fase RED con
  dos árboles rotos y trazas reales; mutación 0 mutantes (alcance vacío:
  `tests/` excluido por diseño), verificado de forma independiente por el
  reviewer con prueba de control (14 mutantes generables ignorando la
  exclusión). Review: APPROVED sin cambios (`progress/review_F-001.md`).
- Hallazgos que dejó (pendientes, fuera de su alcance): (1) `init.sh` corre
  la suite de `comun` dos veces (~100 s de peaje) porque la sección 7 lanza
  pytest sin acotar ruta — arreglo `testpaths`/argumento, a propagar a
  arnes-base; (2) `coverage` y `ruff` sin instalar en el venv raíz —
  instalarlos antes de la primera feature que toque producción; (3) dos
  automejoras de protocolo propuestas por el reviewer en su informe (fase
  RED para features-que-son-tests, control del cero en mutación).

## F-002 — Tanda 1: Identificación de obra y proveedor (done, 2026-08-14)

- Rama `feature/F-002-obra-proveedor`. **Primera feature sobre servicios
  reales (sv2 y sv3)**, con la regla dura del humano: SIN DESPLIEGUE hasta
  probar en local. Review: **APPROVED** (`progress/review_F-002.md`).
- Entregado: bloque determinista de obras activas en el prompt de IA1
  (consulta a sigrid-api con filtro provisional 4 dígitos y >0450
  configurable, cap 300) con secret pendiente-de-despliegue; redes
  deterministas en sv3 (obra inexistente → sin obra + revisión;
  canonicalización de proveedor por CIF conservando el literal en raw;
  propuesta por similitud con scorer de razón social; guard de año) y fix
  del gap de `email_received_datetime` en modo colas (R12). Sin DDL, sin
  tocar ruesma_comun.
- Evidencias: portero en verde; cobertura del diff 82,1 % (umbral 80);
  mutación paralela 108 mutantes / 13 supervivientes analizados; puerta de
  rutas sensibles APLICÓ por primera vez (prompts.yaml de sv2) en modo
  aviso con NO_EVALUABLE documentado (libros de evals vacíos).
- Desviación destacada (aceptada por el reviewer): scorer propio
  `_score_razon_social` porque el `_match_score` que fijaba el design
  puntuaba 0,33 el propio caso de referencia HORPRESOL — el design se
  contradecía; los caminos previos del resolver quedan intactos.
- Pendiente del humano: 5 verificaciones MANUAL en el pipeline LOCAL
  (guion en `progress/impl_F-002.md` §T12) y, tras validar, autorización
  expresa para desplegar (secret de sv2 + azure-apps/albaranes.md en ese
  mismo trabajo). Hallazgo lateral: el .gitignore de sv2 ignora *.example
  y su .env.example actualizado no entra en git.

## F-012 — Campaña de mutación en paralelo (done, 2026-08-14)

- Rama `feature/F-012-mutacion-paralela` (T1–T8, un intento inicial perdido
  por infraestructura sin tocar nada). Review: **APPROVED a la primera**
  (`progress/review_F-012.md`).
- Entregado: coordinador paralelo en `harness/mutacion` — reparto
  round-robin determinista, workers sobre `git worktree` desechables con
  limpieza y restauración garantizadas por worker, fusión de informes
  idéntica al formato en serie, `--workers` con default
  `min(max(1, núcleos−2), 16)`. Portado a `arnes-base` (commit `0436314`,
  md5 idéntico).
- Criterio de éxito cumplido y medido: muestreo con semilla (60 mutantes)
  con **totales idénticos** serie vs paralelo (37 muertos / 23
  supervivientes / 0 timeouts) y **6.491 s vs 743 s: 8,7×**.
- T7 usó la propia herramienta sobre sí misma: 4 pasadas, de 24
  supervivientes a 6 (cerrando 18 huecos de test reales); los 6 finales
  analizados (5 equivalentes demostrables, 1 aceptado). Cobertura de líneas
  cambiadas: 95,8 %. 242 tests en verde.
- Desviaciones de T5 (documentadas y aceptadas por el reviewer): `--rama ""`
  para el alcance por commit de merge, `--timeout 300` aplicado a ambos
  lados, informes temporales fuera de `progress/`.

## F-011 — Evals de IA con ground truth y puerta en el arnés (done, 2026-08-13)

- Rama `feature/F-011-evals-ia`, 16 commits (T1–T14 + lint + correcciones del
  review). Review: CHANGES_REQUESTED (una ruta ausente en la declaración y
  sin test que fijara el conjunto) → corregido → **APPROVED**
  (`progress/review_F-011.md`, con re-verificación).
- Entregado: `evals/` (conversor xlsx→fixtures con barrido de sensibles,
  comparador por criticidad crítico/laxo, runner determinista y con LLM,
  informes en progress/), puerta genérica de rutas sensibles
  (`harness/rutas_sensibles.py` + declaración de 14 rutas + sección 7 ter de
  init.sh + C4 ter en CHECKPOINTS) y propagación del mecanismo a arnes-base
  (1.4.0, módulo idéntico, verificado por el reviewer).
- Evidencias: 170+ tests trazables R1–R26 en verde; cobertura 88,8% de 1.254
  líneas cambiadas (umbral 80); mutación 305 mutantes / 133 supervivientes,
  todos analizados y recalculados de forma independiente; runner en
  NO_EVALUABLE (exit 2) por libros vacíos, que es lo esperado.
- Decisiones de dominio abiertas para el humano (documentadas en
  `progress/impl_F-011.md`, desviaciones 1 y 2): (1) sv6 no descarta las
  sintéticas prohibidas — les deja precio null y las manda a revisión; si el
  humano quiere descarte real, es feature de sv6; (2) obra/proveedor/CIF/
  fecha/nº de albarán no son observables por el eval extremo-a-extremo (los
  cubre el libro IA1) y el informe los lista como no observables.
- Deuda señalada: hueco `lineas_no_casadas` de sv5 (consecuencia de negocio,
  en el análisis de supervivientes); `ValorEsperado.desde_json` es código
  muerto (borrar o testar); automejoras 6.1/6.2 del review para arnes-base
  (cobertura sin medición ≠ 0%, y rutas mínimas en la declaración).

## F-019 — Importe de línea: manda el unitario leído (done, 2026-08-18)

- Rama `feature/F-019-importe-unitario-manda`, 12 commits (T1–T11 + round
  trip). Review: CHANGES_REQUESTED (R18 sin ningún test automático) →
  corregido → **APPROVED** en segunda pasada
  (`progress/review_F-019.md`, que conserva los dos veredictos).
- Origen: la prueba local del humano del 18-08 con los dos albaranes de
  Feymaco del lote `alvaro_17082026` (`progress/prueba_local_feymaco_
  20260818.md`). La lectura de IA1 era exacta, pero el importe valorado salía
  multiplicado por la cantidad: 139,66 € reales → 6.238,14 €, y 19,41 € →
  970,50 €.
- Causa: el SELECT de sv5 (`sqlalchemy_valuation_context_repository.py`)
  calculaba `importe_albaran = cantidad × precio_neto` creyendo que
  `precio_neto` era un unitario neto, cuando el prompt de IA1 lo define como
  el IMPORTE de la línea. sv6 (`price_reconciler.py`) agravaba el efecto
  dando prioridad al importe sobre el unitario leído.
- Entregado: 2 cambios reales de producción (el `cantidad *` sale del sitio
  equivocado en sv5; la precedencia de sv6 pasa a «manda el unitario leído,
  el importe solo se despeja si faltan campos») y 57 tests nuevos. La
  protección contra partidas alzadas (cinta 18,84 € / PA 8.000 €) se conserva
  con test de regresión propio. sv2 no se tocó.
- Evidencias: 248 tests en la raíz + 11 en sv5 + 40 en sv6, todos en verde;
  cobertura 100 % de las 5 líneas cambiadas (umbral 80, nivel `critico`);
  mutación 4 generados / 4 muertos / 0 supervivientes. Fase RED con la salida
  real del fallo pegada en `progress/impl_F-019.md`.
- Efecto lateral saneado: ese importe inflado viajaba también al prompt de
  IA3, así que el LLM de valoración estaba viendo importes × cantidad.
- Puerta de rutas sensibles en AVISO (no bloquea): la pasada de evals
  declarada no se pudo ejecutar porque `evals/ground_truth/` sigue sin casos.
- PENDIENTE del humano: las 4 verificaciones MANUAL de T10 (reprocesar en
  local 2.137.569 → 139,66 € y 2.139.643 → 19,41 €, sin
  `unitario_declarado_vs_derivado_mismatch`, y un albarán de hormigón sin
  precios impresos que siga valorándose por contrato); decidir qué histórico
  se revalora (R20, sin script de backfill); y **reconciliar F-003 antes de
  arrancarla**: su R4 manda conservar el cálculo que F-019 acaba de corregir.

### F-019 — round trips 2 y 3 (cierre definitivo, 2026-08-18)

El cierre anterior era prematuro: la prueba local del humano demostró que el
criterio de aceptación (139,66 €) NO se cumplía. Dos round trips más:

- **Round trip 2**: la causa no estaba en sv5 ni en sv6, sino en **sv4**.
  `review_repository::_recalc_valuation_importes` recalculaba
  `cantidad × precio` **sin descuento** y pisaba en BBDD el importe y el total
  que sv6 había escrito bien. La pinza que lo demostró: el 2.137.569 tenía
  `updated_at_utc` seis minutos posterior a su creación (cuando el humano lo
  abrió en el portal) y quedaba en 232,76 €, mientras el 2.139.643 —mismo
  código, 22 s después, nunca abierto en el front— conservaba sus 19,41 €.
  La fórmula estaba escrita CUATRO veces en ese fichero. sv4 pasó de 0 a 44
  tests.
- **Round trip 3** (tres cambios exigidos por el reviewer): (1) el guardián de
  R24 decidía por el RESULTADO, así que pisaba justo las filas que sv6 protege
  a propósito (`declared_vs_calculated_mismatch`); ahora decide por las
  ENTRADAS. (2) La fórmula pura se movió a **`ruesma_comun/importes.py`**
  (regla dura de CLAUDE.md: nada de lógica copiada entre servicios), dejando
  la política en cada servicio; al unificarlas se descubrió que **las dos
  copias YA divergían**: un descuento ilegible reventaba sv6 con `ValueError`.
  (3) El cableado `payload → descuento` quedó cubierto por test.
- Evidencias finales: cobertura **93,1 %** (81/87, umbral 80); mutación 31
  generados / 28 muertos / 3 supervivientes verificados equivalentes; suites
  sv4 59, comun 49, sv6 53, todas ejecutadas en serie. **APPROVED en cuarta
  pasada** (`progress/review_F-019.md` conserva los cuatro veredictos).
- Lección para el arnés: el criterio «139,66 €» vivía solo en el guion MANUAL;
  ningún test comprobaba el AGREGADO ni el valor PERSISTIDO. Por ahí se coló.

## F-027 — Error de ×1000: la red KG→TN era código muerto (done, 2026-08-19)

- Rama `feature/F-027-conversion-kg-tn-muerta`, 11 commits (T1–T11).
  **APPROVED a la primera** (`progress/review_F-027.md`), rigor `critico`.
- Origen: la revisión del resto del lote alvaro_17082026
  (`progress/revision_resto_lote_20260818.md`, hallazgo H-1). El albarán 58826
  de MAHORSA se valoró en **468.763,40 €** (30.380 kg sin unidad impresa
  contra un contrato en TN a 15,43 €/TN) y el 58878 en 462.282,80 €.
- Causa: existía una red de plausibilidad de toneladas para exactamente ese
  caso, pero **nunca se ejecutaba**. Con las categorías de unidad sin casar, el
  builder llamaba al conversor con `cantidad=None` a propósito y el conversor
  salía por su guarda antes de llegar a la red.
- Entregado: un solo cambio de producción en `valuation_builder.py` — convertir
  SIEMPRE con la cantidad real y usar `category_match=False` solo para marcar
  revisión; y la unidad de destino pasa a ser la de la línea que pone el precio
  (`derived_line.unidad_medida`), no la del albarán.
- **La segunda mitad del ×1000**, descubierta al redactar la spec: con línea
  derivada, la conversión iba hacia la unidad del albarán (KG→KG, factor 1) y
  daba los mismos 468.763 € **sin que la IA fallara en nada**, y sin marcar
  revisión. Ese camino se habría activado al implementar F-024. Cerrado antes
  de abrirse.
- Números: 58826 pasa de 468.763,40 € a **468,76 €** (30,38 TN, factor 0,001).
  Los importes ya verificados NO se mueven: 224964 → 475,60 €, 225137 →
  980,10 €, 1167 → 871,20 €, Feymaco 2.137.569 → 139,66 € y 2.139.643 → 19,41 €.
- Los 468,76 € no son los 390,99 € del administrativo: la diferencia es el
  precio (15,43 en vez de 12,87), que es **F-031** y queda fuera a propósito.
- Riesgos asumidos y FIJADOS POR TEST (no en prosa): D2, se convierte también
  cuando la IA declara desacuerdo de unidades, marcando revisión; D3, el umbral
  de 1000 podría reinterpretar un albarán legítimo, que queda siempre marcado.
- PENDIENTE del humano: las verificaciones MANUAL de T10 y decidir qué
  histórico se revalora (R26/D5: sin script de backfill, se sanea desde sv4).

### F-034 — el mutador muta `is` / `is not` (cerrada 2026-08-20)

- **Por qué importaba**: `x is None` es LA guarda de ausencia en Python y el
  mutador no la conocía. Los dos defectos más caros del proyecto vivían en una
  guarda `is` —el `cantidad is None` que mataba la red KG→TN de F-027
  (468.763 €) y el `importe_albaran_declarado is not None` de F-019—, así que
  sus campañas de mutación se midieron ciegas justo en el punto que más
  importaba, declarando «0 supervivientes».
- **Entregado**: `ast.Is`/`ast.IsNot` en `COMPARACIONES`, delimitación por
  palabra entera para los operadores alfabéticos (`is` cabe dentro de
  «análisis»), y la puerta de evals condicionada a lo **versionado**: el
  `evals/ground_truth/` que la feature daba por inexistente **sí existe**, con
  seis `.xlsx`, pero `.gitignore` los excluye.
- **Tres pasadas de review, y las dos primeras acertaron.** La 1ª rechazó por un
  error del LÍDER: propagar el arnés 1.6.0 dentro de la rama de la feature
  después de medir las puertas (56 líneas declaradas, 1.057 reales). Se resolvió
  revirtiendo. **Regla que queda**: la propagación del arnés va en rama `chore/`
  y después del merge.
- La 2ª demostró que **la campaña de mutación mentía**: 18/1/0 en 111 s frente a
  9/8/2 al reejecutar. Dos mutantes declarados muertos eran semánticamente
  idénticos al original —imposibles de matar—, y de los 8 supervivientes
  **cuatro eran huecos reales** en el delimitador de palabra. Se cerraron con
  tests. Sin esa insistencia la feature habría cerrado con cuatro agujeros.
- **Causa probable de los falsos muertos**: bytecode rancio (CPython reutiliza
  el `.pyc` entre mutantes consecutivos). Lo arregla el arnés 1.6.0.
- **Coste**: ~600k tokens en dos implementers y tres reviewers. De ahí sale
  F-038, y las seis reglas de protocolo que la acompañan.

### Arnés 1.6.0 y 1.6.1 (2026-08-19 y 20)

- **1.6.0** — la campaña de mutación deja de poder mentir: línea base
  obligatoria, veredicto no binario (`BASE_ROTA`), restauración a prueba de
  muerte con centinela en disco, e `init.sh` que reconoce una campaña en curso.
  Más el porte de `is`/`is not` de F-034. Montar su prueba de verdad destapó
  dos defectos más: el aborto no nombraba nada cuando la suite muere en la
  RECOLECCIÓN, y el **bytecode rancio**. Evidencia medida sobre un repositorio de
  juguete: control 5/2/3, ANTES (paralelo) 5/5/0 declarándose fiable, DESPUÉS
  aborta nombrando el test culpable.
- **1.6.1** — el instalador ya no puede pisar estado del proyecto (F-035).
- Propagado a `albaranes`; los otros cuatro proyectos siguen atrás a propósito.

### F-035 — el instalador del arnes no pisa el estado del proyecto (cerrada 2026-08-20)

- **Origen**: el 19-ago, actualizando `albaranes` de 1.5.0 a 1.5.2, el propio
  instalador piso `harness/features.json` (34 features -> 1),
  `docs/ARCHITECTURE.md` (183 -> 37 lineas) y `current.md` e `history.md`.
  Se recupero entero porque nada estaba commiteado. El defecto no era del humano
  que pulso de mas: era que el instalador no distinguia entre ficheros DEL ARNES
  y ficheros DE ESTADO del proyecto.
- **Entregado** en `arnes-base` 1.6.2: `politica_ficheros.json` con tres
  categorias y aborto si algo queda sin clasificar, backup previo con manifiesto,
  precondiciones con `-IgnorarPrecondiciones`, normalizacion de finales de linea
  y una suite propia de 65 comprobaciones.
- **Lo que cerro la feature** no fue el verde de la suite: en la primera pasada,
  un mutante que anulaba el atajo del arnes puro **sobrevivia a las 47
  comprobaciones enteras**, porque todos los casos que lo tocaban usaban
  `-Forzar`. El reviewer volvio a aplicarlo en la segunda pasada y lo vio morir.
- **Hallazgo lateral que vale la pena recordar**: la verificacion MANUAL con
  `-SoloDiff` —que no escribe nada— destapo que `albaranes` tenia 12 tests de
  `test_mutacion_operadores.py` y `arnes-base` solo 9. Faltaban justo los que
  cierran los cuatro huecos de F-034. El instalador encontro una divergencia que
  se le habia pasado a todos.
- **Prueba de que funciona**: al lanzarlo contra este repositorio, los cuatro
  `[PROTEGIDO]` que aparecen son exactamente los cuatro ficheros que el
  incidente destruyo. Y 11 diffs que antes se enseñaban uno a uno resultaron ser
  solo finales de linea: ese ruido era lo que entrenaba a pulsar «Todos».

### F-038 — bajar el coste en tokens del ciclo SDD (cerrada 2026-08-20)

APPROVED en **dos** pasadas, la segunda ya incremental. Nació de una medición:
los subagentes de una sola sesión gastaron ~712.000 tokens y `progress/`
acumulaba 12.250 líneas. Cada línea de spec se paga tres veces —la escribe el
spec-author, la lee el implementer, la relee el reviewer—.

Lo que entregó, por orden de importancia real:

- **T0, el cimiento**: `ejecutor_para` acota la suite de la raíz a `tests`. Sin
  esto, cualquier fichero de `harness/` se juzgaba con `python -m pytest` SIN
  ruta, que moría en la recolección y se leía como `exit 1` = MUERTO. Las
  campañas sobre el propio arnés eran **falsos verdes**; desde la 1.6.0 abortaban
  en vez de mentir, pero no se podían ejecutar. Afecta a F-011 y F-012.
- **Muestreo por nivel de rigor**: `estandar` = 20 mutantes con semilla
  `20260820`, `critico` sin tope; `nivel_por_defecto` baja de `critico` a
  `estandar` (las 38 fichas ya declaran rigor, así que no cambió ninguna).
- **El informe de mutación imprime SHA de HEAD, línea base y media por mutante**.
  Ésa es la pieza que de verdad ahorra: convierte RM1 y RM2 de juicio en dato.
  En las dos pasadas de esta feature el reviewer **no reejecutó la campaña**.
- **Puerta de tamaño** (`harness/tamano.py` + sección 7 quater de `init.sh`),
  que mide **solo la feature en curso**: las 12 specs viejas quedan amnistiadas
  por construcción, sin lista de excepciones que mantener.
- Umbral de reejecución de 5 min a 60 s, revisión incremental por defecto, y las
  seis reglas RM1–RM6 repartidas entre `reviewer.md` y C4 bis.

**Topes recalibrados el mismo día**, antes de cerrar: `120/200/150/100` →
`150/250/220/140`. La mediana histórica del repositorio es ~484 líneas (impl) y
~475 (review); los originales recortaban un ~70 % y tanto el implementer como el
reviewer entregaron **clavados en el límite** (150/150 y 100/100), que es la
señal de que el tope estaba mandando sobre el contenido. Los nuevos recortan un
~55 %.

**Lección que dejó T17**: el flaky que se creyó ajeno era propio. T5 añadió al
informe la fila de reloj `Media por mutante evaluado (s)` y el test de paridad
serie/paralelo no extendió su filtro. Como la campaña corre con `-x`, **un fallo
intermitente de cualquier test se lee como MUERTO** — de ahí el falso muerto de
`mutacion.py:1781`. Una campaña de mutación no vale más que la suite que la juzga.

Altas relacionadas: **F-039** (prioridad 2; hereda verificar la campaña paralela
y remedir las campañas medidas con la invocación rota).

### F-039 — estabilizar la suite y medir la maquinaria de mutación de HOY (cerrada 2026-08-21)

CHANGES_REQUESTED en la primera pasada, **APPROVED en la segunda**. Nació de dos
hallazgos de F-038 y de una deuda vieja: campañas medidas con la invocación rota.

**La decisión que la definió fue del humano**: no remedir el árbol de agosto de
F-012. `harness/mutacion.py` había crecido +1.346 líneas desde entonces, así que
repetir aquella campaña habría sido arqueología —los huecos que encontrase
podrían ya no existir, y los de hoy no aparecerían—. Se midió **la maquinaria tal
como es hoy**: 2.742 líneas, 417 mutantes generados, 20 muestreados por el nivel
`estandar`, **13 muertos y 7 supervivientes**. Seis huecos de test reales y un
equivalente justificado. Los siete están en el código que corre.

Entregado además: `FILAS_DE_RELOJ` + `lineas_comparables()`, con una guarda que
**hace fallar el test si alguien añade una fila de reloj sin declararla** —para
que el flake de F-038 T5 no pueda repetirse—; el flag `--ficheros` con
`alcance_de_ficheros()`; el inventario de las 13 campañas con su portero; y las
cabeceras de invalidez de `mutacion_F-011.md` y `mutacion_F-012.md`.

**El CR que más enseña**: la guarda de alcance vacío existía pero **era
inalcanzable desde el CLI**. `--ficheros ","` terminaba en exit 0 escribiendo un
informe de **0 mutantes**: una campaña que no mide nada, reportada como éxito. Es
la misma familia de falso verde que arregló F-038 (T0), entrando por una puerta
recién abierta. Lección: cada camino nuevo hacia el motor de mutación necesita su
propia guarda de «esto no ha medido nada», porque el modo de fallo silencioso de
una campaña es siempre el mismo — decir que todo fue bien sin haber juzgado nada.

**Y una lección de máquina**: dos pasadas de la campaña se invalidaron solas
porque otra sesión estaba corriendo campañas de `datamart-seg-anual` en el mismo
equipo (~15 pytest simultáneos). La suite nunca estuvo roja —`409 passed`—, pero
pasó de 51 s a 149 s y dejó de caber en el timeout de 120 s. Se resolvió esperando
y con `--timeout 400`, **sin tocar `rigor.json`**: el problema era la máquina, no
la configuración.

Verificación final: `init.sh` exit 0, **420 passed**, cobertura **100 %** (32/32).

### F-040 — la campaña de mutación se dimensiona sola y deja de mentir (cerrada 2026-08-21)

**APPROVED en primera pasada.** Cinco bloques en una sola feature, a petición del
humano, porque eran el mismo tema y los mismos ficheros. La suite pasó de 420 a
**530 tests**, cobertura **100 %** de lo cambiado.

- **D1 · el timeout sale de lo medido.** `max(suelo, ceil(peor_base × 2))`, con la
  línea base recibiendo `suelo × 5` aparte. Antes era un fijo de 120 s, y la
  medición de campo lo tumbaba: la suite tarda ~51 s en reposo, 97,5 s con un
  worker y **119,3–121,6 s con tres**. Con tres workers una de las tres bases ya
  superaba el timeout.
- **D2 · el default de workers.** `min(max(1, (núcleos−2)//2), 4)`, antes tope 16.
  En una máquina de 22 núcleos daba **16 workers**, con los que ninguna línea base
  cabría: `--feature X` sin `--workers` no podía dar nada válido. La fórmula vieja
  suponía que el cuello de botella era la CPU, cuando **cada worker arranca una
  suite completa**.
- **D3 · una base que expira no es una base rota.** El mensaje mandaba a «arreglar
  la suite» cuando la suite estaba impecable y solo se había quedado sin tiempo.
  Mintió al humano en la primera ejecución real del paralelo.
- **D4 · cero mutantes deja de salir en verde**, con la guarda **en el embudo**
  (`main`) y no puerta a puerta: era la tercera vez que el mismo fallo entraba por
  una vía nueva.
- **D5 · nueve huecos de test** cerrados, incluidos los dos supervivientes de
  `rigor.py` que destapó la verificación del paralelo.

**El quinto defecto, y por qué no entró.** El implementer encontró que la campaña
**etiqueta mal algún mutante, y no siempre el mismo**: midió los mismos 20 dos
veces —paralela y serie— y cada modo declaró superviviente a uno distinto que la
suite **sí caza**. Siguió la regla del design y no lo metió. El reviewer reprodujo
**las dos** discrepancias sobre copia y verificó la causa en el código:
`ResultadoSuite.verde` cuenta `PYTEST_SIN_TESTS = 5` como verde, y el ejecutor
devuelve SUPERVIVIENTE tanto para el 0 como para el 5 sin distinguirlos; el
informe no guarda el código de salida, así que la campaña no puede demostrar de
qué habla.

Dictamen sobre si la campaña servía para cerrar: **sí**, por dos razones que
conviene recordar. El **sesgo del fallo es el seguro** —solo produce falsos
supervivientes, trabajo de más, nunca falsos muertos que dejen pasar un agujero—,
y **16 de los 20 mutantes murieron en ambos modos** de forma independiente.
Mientras el defecto viva, ninguna campaña de una sola pasada vale como evidencia
sin contraste.

Es la misma familia que F-038 T0 y que D4, **un piso más abajo**: D4 guarda el
embudo («cero mutantes generados») y el caso «un mutante cuya suite ejecutó cero
tests» sigue sin guarda.

## Arnés · actualización de 1.6.1 a 1.7.2 (2026-08-21)

Cierra el desfase que `progress/current.md` llevaba tres features denunciando:
el sello decía 1.6.1 mientras el código de F-038, F-039 y F-040 (o sea, las
versiones 1.7.0, 1.7.1 y 1.7.2, nacidas aquí) ya estaba dentro.

**Aplicado a mano, no con el instalador**, por decisión del humano. `-SoloDiff`
ofrecía 11 ficheros «nuevos» de los que **diez son tests que este repositorio ya
tiene con nombre `test_f038_*`, `test_f039_*` y `test_f040_*`** —mismo número de
casos, 2 a 4 líneas de diferencia—: aceptarlos habría duplicado ~190 tests. Se
conservan los nombres con trazabilidad al requisito.

Lo que faltaba de verdad, y entra:

- **`harness/mutacion.py` (1.6.3, el arreglo que valía el viaje):**
  `env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}` en el subproceso de la
  suite. Sin él, el `.pyc` compilado desde el código MUTADO sobrevive a la
  restauración del `.py` —CPython valida la caché por (tamaño, mtime) y la
  restauración deja los dos iguales— y la campaña mide contra un árbol
  envenenado. Origen: review de F-010 en `postventa-incidencias`.
- **`tests/test_mutacion_sin_bytecode.py`** (nuevo, único test genuinamente
  nuevo). Vigila las dos mitades: la variable y que se herede `os.environ` —sin
  lo segundo el subproceso pierde `PATH` y `VIRTUAL_ENV`, y todos los mutantes
  «mueren» por fallo de importación—. Fase RED comprobada: `KeyError: 'env'`.
- **`CHECKPOINTS.md` C4 bis:** el punto del **coste por mutante**
  (`Tiempo total × workers ÷ mutantes`; por debajo de un segundo la campaña es
  sospechosa por construcción), el rechazo por cabecera «⚠ CAMPAÑA NO VÁLIDA» o
  fila «Sin veredicto (base rota)» ≠ 0, los **workers** como quinto número de
  «Evidencias», y la corrección de RM2: `mutantes × media` **es** el «Tiempo
  total» por construcción, así que comparar esos dos no descubre nada; lo que se
  compara con la línea base es `media × W`.
- **`.claude/agents/reviewer.md`:** rechazo sin más análisis ante una campaña
  que se declara no válida, y sospecha del cero de supervivientes sin línea base.
- **`harness/init.sh`:** las puertas de cobertura y de tamaño imprimen su N/A
  **con motivo** cuando no hay intérprete de Python, en vez de callar. Un tramo
  mudo convierte en checkbox no marcable lo que `CHECKPOINTS.md` promete.
- **`harness/rutas_sensibles.ejemplo.json`:** una exigencia que arranca en
  `aviso` debe declarar por escrito qué la sube a `bloqueo`, y esa condición
  tiene que apoyarse en algo **versionado** (aquí se condicionó a unos `.xlsx`
  que `.gitignore` excluye).
- **`CLAUDE.md`** (dónde vive `sigrid_tablas.md`) y **`docs/referencia/README.md`**
  (documento común a varios repositorios = una sola copia en `azure-apps/` y un
  puntero aquí).
- **Sello:** `harness/VERSION` a 1.7.2 y `harness/ARNES_VERSION.md` reescrito,
  con la nota de por qué se selló a mano y los avisos de la 1.6.3 y la 1.7.2.

Descartado del diff por ser despersonalización del arnés (cambia «F-038» por
«una versión posterior» y «este repositorio» por «el repositorio donde se
calibraron»): `harness/rigor.json`, `specs/SPECS.md`, `harness/alcance.py`,
comentarios de `mutacion.py` e `init.sh`. Y por regresión: la versión del arnés
de `tests/test_mutacion_operadores.py` **borra** dos aserciones sobre la puerta
de evals que aquí sí valen, y `.claude/settings.json` perdería la adaptación
del monorepo (PostToolUse acotado a `tests/`).

Verificado: `bash harness/init.sh` en verde, **531 passed** (eran 530; +1 el del
bytecode). Rama `arnes/1.7.2`.

**Hallazgo al aplicar la regla nueva a los informes ya escritos:**
`progress/mutacion_F-002.md` declara 108 mutantes evaluados en 54,8 s en serie
→ **0,51 s por mutante**, por debajo del segundo. Con esa vara su campaña es
sospechosa por construcción y su evidencia de mutación no vale hasta relanzarla
con la caché limpia. El resto de informes salen coherentes (F-012 20,2 s;
F-034 55,9 s; F-038 36,4 s; F-039 37,1 s; F-040 16,8 × 4 workers = 67 s).

---

## Sesión del 25-26 de agosto de 2026 · F-036 implementada y F-043 abierta

Sesión larga y en cadena: se podó `progress/`, se implementó F-036 entera en
cuatro bloques con sus dos ciclos de review, y de sus hallazgos nació F-043.

### Poda de `progress/` (2026-08-25)

`progress/` tenía 53 ficheros y 1,2 MB. Se archivaron en `progress/historico/`
los **29** informes `impl_`, `review_` y `evals_` de las 11 features cerradas
(**639 KB**). Nada se borró: `git mv`.

**Las campañas de mutación NO se archivan**, y el intento de hacerlo dejó la
lección: F-039 había creado ocho tests que las vigilan **por ruta fija** —el
inventario exige una fila por informe en disco y los avisos de invalidez tienen
que seguir donde están—, más un noveno (R25) que compara `git diff --name-only`,
donde un `git mv` sale como fichero tocado. Se midió antes de commitear y se
revirtió esa parte. El porqué vive en `progress/historico/README.md`.

Se selló además `mutacion_F-002.md` como **EN CUARENTENA** en su primera
pantalla: la advertencia vivía solo en `current.md` y quien abriera el fichero se
creía sus números. `mutacion_F-011.md` ya venía sellado por F-039.

**Lo que se aprendió sobre el coste**: nada de `progress/` se carga solo. Lo que
se paga en cada sesión es `current.md` (~3,3k tokens por agente que lo lea); un
informe grande cuesta 26k **solo cuando alguien lo abre**. El riesgo real no era
el token, era un informe invalidado que alguien pudiera creerse.

### F-036 · los cuatro bloques

Se implementó con **cinco agentes en serie** (A, B, C, D y un ciclo de
corrección), nunca uno solo con las 25 tareas. Sin un cuelgue.

- **Bloque A** (sv4, D1) — aprobado a la primera. sv4 dejó de destruir la
  cantidad valorada al guardar. El arreglo **mejora** el guardián de F-019:
  sacar `cantidad_convertida` de `sin_cambios` era justo lo que impedía que la
  rama «esta fila no se toca» entrara nunca en una línea de residuos.
- **Bloque B** — catálogo LER a `ruesma_comun`, scorer del merger de sv3 (las dos
  caras: puntuar los nueve campos **y** completar el ganador), y el volumen
  mandando sobre la resta al contar contenedores.
- **Bloque C** (sv6, D3) — sintéticas por LER, guarda anti-incremento, predicado
  del matcher.
- **Bloque D** — escenario de aceptación de SALMEDINA, entorno de sv4 e
  `init.sh`. Volvió **`blocked`**, y con razón (ver abajo).

### Los hallazgos que valieron la sesión

1. **El diseño se equivocaba en R19.** Decía que la sintética ya heredaba el nº
   de contenedores y que «solo exige test»; el test demostró que heredaba los
   **m³ crudos**, y SS-0000589 habría salido a 426 € en vez de 171.
2. **El mismo defecto volvió por otra rama.** La corrección de R19 solo actuaba
   si el padre tenía `cantidad_convertida`; por el camino `residuos_sin_volumen_m3`
   la sintética seguía multiplicando por seis (**306 €** de incremento fantasma,
   total 1026). Lo cazó el reviewer **ejecutando el builder real**, no leyendo el
   código. Hoy en residuos **no hay fallback**: si no se sabe el nº de
   contenedores, la línea sale sin cantidad, con razón propia y en revisión.
3. **`ModifierContractMatcher` no está cableado en producción.** T19/R20 quedó
   bien hecho y probado pero no cambia ninguna valoración. Cablearlo es F-004.
4. **Una fecha se leía como código LER**: `"INCREMENTO TARIFA DESDE 01-01-25"` →
   `010125`. Corregido en `es_linea_incremento_ler` (CR-3) y, cuando el reviewer
   vio que el mismo defecto seguía vivo en `claves_dedupe`, también allí (CR-13).
5. **`texto_contiene_ler` busca «ler» como subcadena**, así que `TORNILLERIA` o
   `ALQUILER` dan contexto de residuos a un 6-dígitos del catálogo. Heredado de
   sv2 desde julio. Se llevó al humano y de ahí salió la decisión de fondo.

### La decisión de diseño del humano (2026-08-25) y F-043

Ante ese hallazgo, el humano no eligió ninguna de las opciones ofrecidas y
cambió el fondo: **«es SIEMPRE la IA la responsable de clasificar tras entender
el problema. No puede ser determinista. Los residuos no se deben clasificar solo
porque contengan LER, es una regla de mierda»**. Y después: **«vamos a
preguntarle a la IA1 que, además de leer la info que necesitamos, clasifique el
albarán; siempre debe clasificar, aunque sea en genérico»**, con el catálogo de
posibilidades y su definición en el prompt.

Consecuencias inmediatas: **T11 revertida entera**, y alta de **F-043 con
prioridad 1**. Al medir la reversión apareció lo que dejó F-036 `blocked`: toda
la maquinaria de residuos de sv6 exige `tipo_familia`, que no llega al merge
—los cinco campos narrativos no se fusionan por diseño (R12)—. **Sin el campo
540,00 €, con él 210,00 €.** Y el dato que ordena todo: **sv2 ya resuelve la
tipología en fase 1 y no la persiste en ningún campo que sv5 o sv6 lean**. No
falta información: se tira por el camino.

### Cierre de la sesión

F-036 `blocked` con 53 commits en su rama; F-043 en `spec_ready` con spec
aprobada, seis dudas resueltas y plan de implementación aprobado, en una rama
que sale de la de F-036 para no abrir dos frentes sobre los mismos ficheros.
Nada subido.


## 2026-09-14 · F-043 y F-036 cerradas

**F-043 (clasificación por IA1) y F-036 (residuos: contenedores e incrementos
por LER) quedan en `done`.** F-036 estaba bloqueada esperando a F-043 desde el
2026-08-26; se cierran juntas y **su merge va junto**: los tests que matan 96
supervivientes del código de F-036 viven en la rama de F-043, así que F-036 no
puede mergearse sola.

### Lo que entrega F-043, medido de punta a punta contra el pipeline real

IA1 clasifica el albarán leyendo el catálogo de familias, enruta el prompt de
fase 2, IA2 confirma, sv3 persiste documento y líneas, sv5 elige el prompt de
valoración y sv6 abre sus puertas de familia. **SS-0003967 pasó de 540,00 € (y
720,00 € con las puertas cerradas) a 210,00 € en 2 líneas**, que es el ground
truth del administrativo. `tipologia_resolver` ya no existe.

### Las cuatro verificaciones

- **T28** · campaña completa: 347 mutantes, 181 muertos, **163 supervivientes
  analizados, 0 sin justificar**. 60 justificados en bloque (scripts de
  diagnóstico ajenos, autorizado por el humano el 2026-09-10); el resto matados
  con tests nuevos, casi todos de F-036, que nunca había pasado una campaña.
- **T31** · verde: 210,00 € en 2 líneas por la vía nueva.
- **T32** · verde: el revisor ve familia, confianza y motivo en la ficha.
- **T30** · ejecutada con LLM real (Opus 4.8 y Gemini Flash 3.7), `MODO:
  completa`, las cinco fases, **VEREDICTO: ROJO**.

### Por qué se cierra con las evals en ROJO (decisión del humano, 2026-09-14)

De los **103 fallos**, **42 son de papeleo** (`caso_id`, `fichero_albaran`,
`comentario`): ruido conocido, se quita pasando los observables a IA1 e IA2
como ya hacen IA3 e IA4. **La clasificación —lo que F-043 entrega— no falla en
ningún caso**: familia correcta en los 7 albaranes con los dos proveedores, y
IA2 sin un solo fallo real.

Los fallos reales son **ajenos a esta feature** y coinciden uno a uno con la
revisión manual del humano: cantidad 6 leída como 8120, números de albarán con
dígitos cambiados (`SS-0000589`→`SS-0080589`, `SS-0026122`→`SS-0028122`), razón
social abreviada, e **IA3 que no casa la línea con el contrato** (`no_match`)
donde se esperan 120 €. Todos ellos son materia de **F-045**.

### Tres defectos que solo aparecieron al probar en real

Ningún test los vio, y los tres eran el mismo patrón —cada pieza probada por
separado, nadie recorriendo el camino entero—:

1. La rama de **documento duplicado** del pipeline no llamaba a `save()`, la
   única escritura de las seis columnas de clasificación.
2. Ese mismo reproceso **perdía el `contexto_linea`** de la línea, y sin
   `codigo_ler` la red de sintéticas no tenía con qué trabajar.
3. **PyMuPDF escribe en stdout**, el canal por el que los subprocesos de evals
   devuelven su JSON: `--con-llm` era imposible. sv2, sv5 y sv6 lo tenían.

### Salvedades que quedan escritas

- La review final de F-043 fue `CHANGES_REQUESTED` con sus 4 bloqueantes
  **aplicados**; el humano dio por bueno el cierre sin un tercer pase de
  reviewer (2026-08-27). F-036 sí tiene `APROBADO` explícito.
- **T24 de F-036** (los 7 albaranes contra la BBDD real, solo lectura) sigue
  **pendiente del humano**.
- `SS-0801977` es una **mala lectura**: el papel dice `SS-0001977`. Corregido en
  el banco de evals; la BBDD local conserva el número viejo.
- Deuda anotada y no tocada: en la rama de duplicado **no se recalculan** los
  motivos de revisión por confianza baja ni por albarán mixto; y cuando
  `calcular_contenedores_residuos` no puede contar, el builder **cae a la
  cantidad cruda** y la valora (los 720,00 €), aunque va a revisión.

## F-062 · sv3 aplica el proveedor propuesto antes de buscar contratos (done, 2026-10-08)

- Síntoma: CIF mal leído por la IA (dígito de control inválido) ⇒ la red de F-002/F-052 proponía el bueno solo en una nota y la búsqueda de
  contratos fallaba. Casos reales: 19407 y 19394 (HORMIGONES MAT, 0720) y 1790636816 (ARIDOS ANFERSA, 0678).
- Hecho: validación del dígito de control en `ruesma_comun.proveedores`; con candidato claro (contrato en la obra, CIF válido, nombre
  que casa según F-052, desempate por cercanía del CIF) sv3 aplica CIF y razón social antes de buscar contratos, con nota
  `[CORREGIDO] Proveedor` y a revisión; interruptor `RED_PROVEEDOR_CORRECCION_ENABLED`.
- Decisión del humano (H1 = B): la comparación de F-052 se mantiene; F-062 es defensa; el arreglo de fondo es F-055.
- Review APROBADA (pasada 2); mutación 104/104; `init.sh` en verde en `dev` tras fusionar (`d052106`).
- Pendiente del humano: desplegar solo sv3 y vigilar con la consulta A.3 (T12); T0b opcional. Notas bajas B1, B2, B4 en el backlog.

## F-063 · El CIF de Construcciones Ruesma nunca es el proveedor (done, 2026-10-08, urgente)

- Incidencia: la IA leyó el CIF del cliente (A81873903) en un albarán de FEYMACO (obra 0694); sv3 lo canonizó a Construcciones Ruesma y no
  encontró contrato. Arreglo: lista `CIFS_PROPIOS` (A81873903 de serie) en comun; sv3 descarta el CIF propio antes de la canonización y
  de la red de proveedor en las tres rutas, deja nota `[AVISO] CIF del cliente` y resuelve por nombre en la obra; el revisor manda.
- Review APROBADA; mutación 14/14; `init.sh` en verde en `dev` (`92ff1e1`). Despliegue: solo sv3.


## F-051 · Almacén por línea (done, 2026-10-09)
- Línea sin partida = almacén (partida final vacía) en sv6 y sv4, elegible siempre en el combo y «Almacén a todas» con deshacer;
  interruptor `ALMACEN_SIN_PARTIDA_ENABLED` en sv6. Review APROBADA (pasada 2); mutación 57/57; evals T21 mejoran IA3 y partida final.
- T22–T24 manuales hechas por el humano en local (`progress/impl_F-051.md` §6 bis). Despliegue: sv6 → sv4 → sv2.

## F-065 · Lo editado en las líneas manda, partida de la obra y dividir (done, 2026-10-13)
- Origen: correo de METALFIRE (CTSU25/0359): las ediciones de líneas se perdían al guardar o aprobar (18 ⇒ 23 unidades).
- Fase 1: el PUT de cabecera no toca líneas; PATCH solo de lo cambiado con cantidades coherentes; guardar = bloquear
  (`bloqueada`, DDL en sv6); aprobado = solo lectura con «Desaprobar para editar»; aprobar sin cantidad/importe se rechaza.
- Fase 2: «Sigrid» pasa a «Contrato»; cambiar partida, precio o unidad ⇒ Nueva (sin IA); combo con «Almacén» y las
  partidas hoja de la obra; «Origen ✎» única vía de reapuntar.
- Fase 3 y 3 bis: «Dividir» (F7 o botón) en 2–20 partes `line_kind='reparto'`, última parte automática, deshacer
  entero; Enter en la partida nunca guarda; partida fuera de la lista no se envía; columna «Acciones» fija.
- Decisiones del humano: sin X4; aprobar con todo en almacén; F7 en vez de F6. Reviews APROBADAS en todas las fases;
  mutación a mano en cada pasada (fase 3 bis: 44, 57, 15, 38 y 19 mutantes, 0 supervivientes).
- Desplegado: sv6 `r20261011-0025`, sv4 `r20261013-1836`. Aplazado a F-068 (F7 y Edge, O8, O9).

## F-111 · Residuos: contenedores de 3/6/9 m³ y partida de gestión de residuos en vez de almacén (done, 2026-11-07)
- Parte A: sin tamaño en el contrato, el contenedor más pequeño de 3, 6 o 9 m³ que cabe; por encima de 9, ceil(m³/6) de 6.
- Parte B: línea de residuos sin partida ⇒ capítulo de gestión de residuos de la obra (una candidata sin IA; varias, IA en
  sv5 `POST /v1/albaranes/partida-residuos`); nunca almacén. Interruptor `PARTIDA_RESIDUOS_ENABLED`. comun 0.13.0.
- Parte C (2026-11-06): antes del capítulo, las partidas del contrato (1: del capítulo; 2: cualquier hoja de la obra, D1=b);
  si la IA no elige, cae al capítulo con `partida_residuos_contrato_sin_eleccion` (sin revisión). Excepción a F-051
  escrita en ARCHITECTURE. Prompt de sv5: solo la frase de candidatas (D-C1=a).
- Reviews APPROVED (A/B y C); mutación sin supervivientes (3 equivalentes aceptados en A/B). Desplegado sv5 y sv6
  `r20261103-1633` (A/B) y `r20261107-1023` (C).
- T13: 0686 1350 B revalorado ⇒ `partida_residuos_contrato:32.01`, `residuos_contenedores=1 (m3=8 / contenedor=9 m3)`.
  El humano lo da por bueno y cierra; quedan 6 documentos por revalorar como seguimiento (listados en `current.md`).
