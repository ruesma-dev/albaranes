<!-- progress/current.md -->
# Trabajo en curso

**F-137 · `in_review` (2026-12-14): review APROBADO en pasada 3 (`progress/review_F-137.md`, `db88a983`); D8 = (a) aplicada.** Spec v2 aprobada el 2026-12-12 (D1 revisada = a, rigor `critico`, D2 = a ampliada, D3 = b, D4 = a, D5 = b, D7 = a, D8 = a; P1: sí llegan albaranes de postventa; P3 aceptada; P2 abierta). T1–T8 y T2b del implementer (`progress/impl_F-137.md`, mutación en `progress/mutacion_F-137.md`; el mutante `:71` muere por el test de frontera), T10 del líder en verde tras D8 (`progress/manual_F-137.md`), T15: init.sh en verde con PYTHONPATH al comun de la rama. **El humano aceptó por escrito el 2026-12-14** («si»): los 2 equivalentes (`postventa.py:75` y `:124`), las desviaciones de R9 paso 4 y R10 (el spec-author corrige su texto) y la frase de «VARILLA» del prompt. **Pendientes:** T9 y T13 (líder), T11 y T12 (humano, de pago; necesitan crédito en Gemini), T14 (despliegue comun ⇒ sv6 ⇒ sv2); observaciones O1, O2 y O6 al cerrar. No se despliega sin T11/T12 (R19).
**F-143 · `in_progress` (implementer, 2026-12-15).** Spec aprobada (D1–D7 = a, P2 = sí; P1 fuera). Excepción a «una feature activa», autorizada por el humano: en esta rama F-136 figura `blocked` solo para que init.sh admita F-143 (como en la de F-133, `3ff4f080`); en `dev` sigue en `human_review`. **Implementación terminada (2026-12-16)**: T1–T11 y T15 hechas, `done -> progress/impl_F-143.md`. Cobertura 95,8 %. Fallos de init.sh, ninguno de código:
- sv9: KO de entorno del worktree en `f069_t15`, mismo precedente que F-106.
- raíz: un TIMEOUT por carga; lanzado aparte, en verde.

Desviaciones:
- `falta_de_linea` en comun.
- Tests de F-075 R9 de sv4/sv6 adaptados a R3.

Pendiente:
- T12 (mutación en la pasada de campaña).
- T13/T14 (MANUAL).
- `spec_aprobada` en features.json (lo anota el líder).
- Push de `azure-apps` `b21f5ac` (humano).

**Pasada de campaña (2026-12-17)**:
- H1–H3 hechos.
- Mutación: 35 muertos y 2 equivalentes (`progress/mutacion_F-143.md`).
- La mutación destapó un fallo en el listado; se arregló con un SAVEPOINT (`5a3c8f7e`). Los 4 `except` anteriores de `list_documents` tienen el mismo fallo latente: está fuera de alcance.
- init.sh: solo el KO de entorno de sv9; cobertura 99,2 %.
- Aviso de `RUTAS SENSIBLES [evals]` porque H1 tocó un docstring de sv6.

**F-143 · spec escrita (2026-12-15), `spec_ready`, prioridad 0 (fallo en producción, albarán 60720).** Spec en `specs/F-143-lineas-incompletas-no-bloquean/` (rama y worktree `../albaranes-F-143`), informe `progress/spec_F-143.md`. Una fila sin cantidad o sin importe ya no bloquea aprobar: se avisa (ficha, listado, confirmación y `avisos_json` del alta) y sv9 la deja fuera de la petición. Servicios: comun, sv4, sv9; despliegue sv9 ⇒ sv4. **Decisiones abiertas D1–D7** (design §12, todas con (a) recomendada). Las que más pesan: D2 (todas incompletas ⇒ sigue sin aprobarse), D5 (F-118 absorbida sin tocar sv6) y D6 (reabre D3/R28 de F-133, ya aprobada). **P1, hallazgo H1**: en 3 albaranes (60720 incluido) la valoración se rehízo segundos DESPUÉS de aprobar; se propone feature aparte. Worktree con *junctions* `.venv` (raíz y 6 servicios): quitarlas con `cmd /c rmdir` antes de `git worktree remove`.
**F-142 · `in_progress` (2026-12-15), implementada en su rama (T1–T11 hechas; T12 en la pasada de campaña; T0, T13–T16 MANUAL; T17: init.sh en el worktree sale en rojo solo por f059 (carga) y el artefacto f052_t19, con la cobertura rehecha en 95,4 %; detalle en impl §6).** Worktree `../albaranes-F-142` (junctions `.venv` y `services/albaranes-front/.venv`: quitarlas con `cmd /c rmdir` antes de `git worktree remove`). Spec aprobada por el humano el 2026-12-15 con la (a) en D1–D14 (columna «Decidido» y `spec_aprobada` anotadas). En esta rama F-136 pasa a `blocked` para dejar una sola activa (como en F-141). Informe `progress/impl_F-142.md` (desviaciones justificadas en su §3). `azure-apps` `dfac06eb` (§2 y §18) sin push. Para el rebase del líder: comun 0.15.0 (F-137 y F-141 también suben a 0.15.0), regla 30 de ARCHITECTURE.md (F-137 y F-141 también usan la 30) y `contrato_enrichment_service.py` (F-141). Entorno: `test_f052_t19_script_arranca_como_script_desde_otra_carpeta` falla SOLO en el worktree (quita `PYTHONPATH` y carga la comun editable del árbol principal, sin `distancia_edicion`).
- **Review 1 (RECHAZADA, `progress/review_F-142.md`)**: H2 y O6 corregidos (`7bcdf650`, `8f2b1454`); H1 con la opción (a) del humano (2026-12-16): caché(leído) → Sigrid(leído) → caché(alias) → Sigrid(alias) (`8bb49a98`, enmienda `df670e9d`, `azure-apps` `d0a9878` sin push). Lista para la re-review.
- **MANUAL pendientes de F-142 (comandos exactos):**
  - **T14 (humano, despliegue)**, desde la raíz del repo en PowerShell, por este orden: `.\infra\deploy.ps1 -Only sv3`, `.\infra\check_deploy.ps1`, `.\infra\deploy.ps1 -Only sv4`. Después abrir la pestaña «Alias» de sv4 en producción y comprobar que está la semilla `B83814855` ~ `B84200617` (D14: no se da de alta a mano). Verificación: revisiones sanas y el par en la lista.
  - **T15 (líder en solo lectura + humano por la ficha)**: el líder lanza `SELECT m.id, m.numero_albaran, m.obra_codigo, m.proveedor_cif FROM albaran_documents_merge m JOIN proveedor_alias a ON m.proveedor_cif IN (a.cif, a.cif_alias) WHERE m.is_active AND NOT COALESCE(m.approved, false) AND m.contratos_busqueda_resultado = 'ninguno'`; el humano pulsa «Solo volver a buscar» en cada fila. Verificación: la misma SQL devuelve 0 filas (hoy no hay ninguna del par real).
  - **T13 (líder, local con Azurite, `infra/docs/levantar-pipeline-local.md`)**: BBDD local SIN `proveedor_alias`; arrancar sv3 ⇒ en sv4 `/alias` está la semilla `B83814855 ~ B84200617`; «Solo volver a buscar» de un merge local con `B83814855` en la 0711 ⇒ `B84200617`, `CTSU26/0085`, nota `[ALIAS]`; 3 `guardar` locales de otro par ⇒ sale la sugerencia y «Confirmar» la crea; «Editar» y «Quitar»; quitar la semilla, reiniciar sv3 y comprobar que no vuelve.
  - **T16 (líder, solo lectura)**: Log Analytics de sv3, `[contrato-enrichment] ALIAS leido=B83814855 efectivo=B84200617`, y el merge con `proveedor_cif_origen = 'alias'`.
  - **T0 (líder, opcional, solo lectura vía sigrid-api `POST /api/sql/read`, comprobar `truncated`)**: `SELECT p.cif, p.raz, a.cif AS cif_asociado, a.raz AS raz_asociado FROM prv p LEFT JOIN prv a ON a.ide = p.prvasoide WHERE p.cif IN ('B83814855','B84200617')`. No hecha: informativa.

**F-133 · spec escrita (2026-12-14), pendiente de que el líder la pase a `spec_ready` y el humano decida.** Spec en `specs/F-133-sin-contrato-lineas-a-sigrid/` (rama y worktree `../albaranes-F-133`), informe `progress/spec_F-133.md`. Sin contrato, sv3 publica `q-valoracion` siempre que haya líneas leídas, sv6 abre la valoración directa de F-075 a los albaranes sin importes (una fila por línea, importe nulo, a revisión) y sv4 pinta «Copiar sin casar → Nueva» siempre y deja «Valorar ahora» sin contrato y sin importes. **Decisiones abiertas D1–D8** (design §12, todas con (a) recomendada): dónde nace la copia, importe nulo o 0, aprobar y alta, lo tocado a mano, revalorar con contrato, qué es «sin contrato», albaranes ya en la bandeja y rigor (se propone `critico`; `features.json` dice `estandar`). **P1 y T0 pendientes**: no se pudo consultar la BBDD de producción (sin `PG_*` de Azure en la consola); el caso 1 (`70fe966a-…`) no está diagnosticado con datos. `features.json` no nombra sv3 en `servicios` y la spec lo toca.

**F-137 · `spec_ready`, spec v2 APROBADA el 2026-12-12 (D1 revisada = a, rigor `critico`, D2 = a ampliada, D3 = b, D4 = a, D5 = b, D7 = a; P1: sí llegan albaranes de postventa; P3 aceptada; P2 abierta). No pasa a `in_progress` mientras F-134 sea la activa; T11 y T12 (de pago) necesitan crédito en Gemini.** Spec en `specs/F-137-obra-var-postventa-partida/` (rama y worktree `../albaranes-F-137`), informe `progress/spec_F-137.md` (apartado «Enmienda 2026-12-11»). IA1 interpreta «VAR 30» y «POSTV2-0489» y pone el código en TODAS las líneas; la partida de POSTV2 se busca con código en comun (`resolver_partida_postventa`: primero el cod por clave, luego la descripción) y la aplica sv6. **D1 revisada pendiente de confirmar** (añade comun y sv6), rigor subido a `critico`, D7 nueva (partida hallada solo por descripción: sin revisión, recomendado). Hallazgo para el humano: en Sigrid el código de la obra reparada está en el COD de la hoja de POSTV2, no en la descripción. P1–P3 sin contestar. MANUAL: T9–T10 (líder: caso completo de Discoin y prueba con la lista real de POSTV2), T11–T12 (humano, evals de pago), T13 (local), T14 (humano, sv6 y después sv2).

**F-134 · `blocked` (sale de `human_review`; 2026-12-12, decisión del humano): sin crédito en Gemini.** Faltan la pasada c1-2 y repetir los 6 casos RES de c1-1 (`ClientError` por falta de crédito), y después la comparativa T10. Se bloquea para liberar la plaza de feature activa a F-137. Al haber crédito vuelve a `human_review` tal cual (review APROBADO, rama y worktree intactos). Spec en `specs/F-134-preproceso-impresion-palida/`, rama `feature/F-134-deskew-opencv5`, informe `progress/spec_F-134.md`. Pendiente del humano, la tabla D1–D5 de design §10. **D1 es la importante**: medido en local, sin IA, el p90 tras la normalización ya es 255 en toda la página, así que la C1 «literal» (solo bajar el punto blanco) no actúa y empeora el contraste del número de Feymaco de 39 a 27 niveles. El trazo lo aclara el fondo estimado, que sale oscurecido por la tinta y la marca de agua. La recomendación (a) es la «C1 completa»: estimar el fondo sin la tinta (dilatación antes del desenfoque) y sacar de él el punto blanco; medida, sube ese contraste a 78. D2: fusionar en `dev` solo T1 (el arreglo del runner) antes de las pasadas de referencia. D3: tolerancia de los verdes. D4: parar antes de C2. D5: corregir `azure-apps/albaranes.md` §13, que dice `PREPROCESO_DESKEW=false` y no es verdad. **Para el líder**: el slug de la rama (`F-134-deskew-opencv5`) no coincide con la carpeta de la spec, y `harness/tamano.py` busca la spec por el slug de la rama. Mientras no coincidan, la puerta de tamaño no mide esta spec (hoy 131 y 240 líneas, dentro de los topes). Hay que renombrar la rama o la carpeta antes de implementar. Al pasar a `in_progress`, F-136 tiene que haber cerrado o pasar a `blocked` (una activa a la vez). Verificaciones MANUAL: T2 (líder), T9 y T13 (humano, evals de pago, comandos en design §7) y T14 (humano, despliegue de sv2).

**F-136 · sv9 desplegado el 2026-12-10 (`r20261210-1654`, sana).** A 2026-12-11 Pilar aún no ha relanzado ninguno de los 30 (sv9 sin mensajes desde el despliegue): punto pendiente.

**F-136 · `blocked` (sale de `human_review`; pausa decidida por el humano el 2026-12-11; vuelve a `human_review` al verificar el relanzamiento de uno de los 30). Antes: `human_review` (2026-12-10, URGENCIA).** Reviewer APROBADO (`progress/review_F-136.md`), init.sh en verde sin caché. Integrada en `dev`. Falta (humano): desplegar SOLO sv9 con `.\infra\deploy.ps1 -Only sv9` (el script enseña antes `ALTA_SIGRID_COMMIT`, que está en true: modo real) y, tras desplegar, relanzar uno de los 30 de Hormigones MAT (0720) con Desaprobar y Aprobar y comprobar en la ficha que pasa de «Ya estaba en Sigrid» a la previa; luego los otros 29. Observaciones del reviewer para F-135: O1 (un albarán de finales de diciembre metido a mano en enero sin `fecdoc` cae en el año siguiente y no se detecta), O3 (`azure-apps/albaranes.md` líneas 463 y 785: «CIF + número del mismo año»), O4 (docstring de sv4 `alta_sigrid.py:113-115`). Worktree `../albaranes-F-136`: antes de retirarlo, quitar las junctions `.venv` y `services/albaranes-front/.venv` con `cmd /c rmdir`. Al cerrar F-136, F-128 vuelve a `human_review`.

**F-128 · `blocked` (2026-12-10) por decisión del humano: en pausa por la urgencia F-136 (una feature activa a la vez). No hay ningún fallo; al cerrar F-136 vuelve a `human_review`.** T19: primera pasada hecha (26 de 26 líneas bien, sin casos de agua, ISP ni IVA impreso); segunda pasada con 7 albaranes de Sigrid preparada (`scratchpad/t19/t19_bajar_sigrid.py`), pendiente de que la lance el humano.

**F-132 · `spec_ready` (spec aprobada por el humano el 2026-12-04 con la (a) en D1–D8).** `specs/F-132-proveedor-por-historial/`, informe `progress/spec_F-132.md`. Cadena sin CIF: contrato en la obra ⇒ albaranes/facturas en la obra ⇒ albaranes/facturas en 2 años (sustituye a `search_proveedores`); la familia no elige contra un nombre leído. Arranca cuando cierre F-128 (una feature activa a la vez). T3 es una medición del humano con su clave.

**F-128 `human_review` (2026-12-05):** reviewer APPROVED también en la pasada de evidencias (`d08274c9`); el humano aceptó los 13 equivalentes. Faltan T19 (líder + humano, local), T20 (humano, despliegue), T28 (acuse de sigrid-api), T29 y T34. Antes: campaña de mutación VÁLIDA relanzada con la máquina libre (`progress/mutacion_F-128.md` del worktree, HEAD `933105ef`): 175 evaluados, 159 muertos, 13 supervivientes equivalentes con demostración versionada (pendiente de la aceptación del humano), 3 indeterminados detectados; T18 y T27 marcadas; init.sh en verde (cobertura 98,0 %). Siguiente: aceptación de equivalentes y pasada de evidencias del reviewer; después T19. **Punto de reanudación (2026-12-04):** **F-128 `in_progress` (vuelta de la review)** (rama `feature/F-128-iva-alta-sigrid`, worktree `../albaranes-F-128`). Bloques A y B implementados (T1–T17, T21–T26, T30–T33); init.sh en verde en el worktree (con `PYTHONPATH` a la comun del worktree), cobertura 97,9 %. Spec enmendada el 2026-12-04: DA12 (b) criterio de caja por historial (T21 en rojo: la ficha acierta 3 de 4), DA14 (b) `I21` con aviso, mayoría estricta, columna `iva_habitual_caja`; T30 en verde (86,5 % al 80 %). Review CHANGES_REQUESTED (`progress/review_F-128.md` del worktree): cambios 1–5 al implementer. Después: re-review ⇒ T18/T27 (mutación) ⇒ T34. MANUAL pendientes: **T19** (líder + humano, ≥ 20 albaranes en local con Azurite según `infra/docs/levantar-pipeline-local.md`); **T20** (humano: evals de sv2 `python -m evals.runner --con-llm --feature F-128` antes de desplegar sv2, y despliegue comun ⇒ sv3 → sv6 → sv2 → sv4 → sv9 con `infra/deploy.ps1 -Only <sv>`; sv9 el último porque lee columnas de sv3 y sv6); **T28** (acuse de sigrid-api a los textos del §6 de `impl_F-128.md`, los coordina el líder); **T29** (humano: `ALTA_SIGRID_ENVIAR_IVA=true` en sv9 y sv4 con `infra/set_alta_sigrid.ps1` tras el aviso de despliegue de F-025 de sigrid-api). `azure-apps` `f0ffc5c` (§17) sin push. **F-074 `done`** (2026-11-30; resumen en `history.md`); seguimiento: el bloque B (varios adjuntos de un correo) aún sin caso real; su worktree `../albaranes-F-074` sigue en disco (lleva el `progress/mutacion_F-074.json` sin seguimiento; antes de retirarlo, quitar las *junctions* `.venv` y `services/albaranes-front/.venv` con `cmd /c rmdir`). **F-130** `pending` (unidad del albarán en la valoración). **F-100** `blocked`: espera a que el humano valide el libro de T26. Pendiente del humano: borradores de Outlook (Vanesa ×2, Óscar); arreglos a mano en Sigrid de AC26/34206 (IVA a 21 %) y AC26/34110 (medición desglosada); Q1 y Q5 de F-128 (solo lectura).

**F-111 · CERRADA (`done`, 2026-11-07).** Resumen en `history.md`. Seguimiento (humano): revalorar los 6 documentos de residuos que faltan (0686 1909 B y 2910 B, 0697 462044, 0459 460978, 0669 29900001672005, 0687 SS-0000168); el líder puede repetir `scripts/medicion_F-111/run.ps1 m1_residuos.py` para verlos. Worktree `../albaranes-F-111` retirado.

**Punto de reanudación (2026-11-11):** F-112, F-117, F-098 y F-076 cerradas y desplegadas; dev y azure-apps subidos (push del humano el 2026-11-11). Siguiente fijo: T13 de F-112 hacia el 2026-11-24. **2026-11-11:** F-077 cerrada; F-100 relanzada (T8, libro IA4). **2026-11-12/13:** arnés 1.10.0 en `dev` (`progress/arnes_1.10.0.md`), push del humano el 2026-11-13 (dev y azure-apps). **F-100 T8**: propuesta rellenada (66 SI, 28 NO, 16 `?`; `progress/explore_F-100_T8.md`), espera la validación del humano (las 16 `?`, «bolsa» por descripción o por código, HOR-004·2); después T9 y fusionar `dev` en la rama (arnés nuevo). Opcional: retirar worktrees viejos (22 en `PycharmProjects`, 28 de mutación de F-047 en `Temp`), siempre quitando antes las *junctions*.
- **`.venv` de la raíz rehecho (2026-11-07)** tras vaciarlo `git worktree remove` (ver memoria «worktree-remove-junctions»): requirements de los servicios + comun[llm,azure,markdown] + pytest, coverage, ruff y **openpyxl** (lo piden los tests de la raíz y no está en ningún requirements). `init.sh` verde. Desde PowerShell, `bash` es el de WSL (no instalado): usar `& "C:\Program Files\Git\bin\bash.exe" harness/init.sh`.
- **F-112** `done` (2026-11-11): desplegada el 2026-11-10 (sv2 `r20261110-1643`), verificada en el log. Resumen en `history.md`. **T13 (líder, solo lectura)**: hacia el **2026-11-24**, la SQL de design §8 sobre lo creado desde `2026-11-10T15:46` (línea base 12 %, 21 de 158), anotada en `progress/impl_F-112.md`; se repite en enero de 2027.
- **F-118** (incremento sin tarifa ⇒ importe 0 y aprobable) y **F-119** (unidad desde el contrato o UD por defecto): `pending`, dadas de alta el 2026-11-06; falta spec.
- **Traiber 0707** (1261029152341 y 1261029123045): pregunta abierta al humano sobre el precio (HA-25 a 96,20 frente al HA-30 a 102,20 de la partida 02.02.04, y si los 11 €/m³ «INCREMENTO SUMINISTRO» son la revisión anual de 2026). Contorno dado: importe 0 en las filas 2 y 4.
- **sigrid-api**: contrato **v8.5** publicado el 2026-11-09 (enmienda 1 de su F-008, `7b7a2e1`): la naturaleza de las líneas sin vincular sale de la ficha del producto; en la empresa 1 `MA9999` pasa a `MA1501` / `CDMA15`. Sin cambios de código en albaranes; documentado en `azure-apps/albaranes.md` §10 y en notas de F-053 (2026-11-09). La vieja `SIGRID_ALBARAN_NATURALEZA_POR_PRODUCTO` se borró de Azure el 2026-11-11 (aviso de sigrid-api; previa sigue en `MA1501` / `0404.CDMA15`; `azure-apps` actualizado, sin push).
- **F-110**: CERRADA (`done`, 2026-12-12). T22 verde en el datamart de Sigrid (`progress/manual_F-110.md` §T22); `00_capps_vars.ps1` ya versiona `"true"`.
- **Limpieza de bloqueadas, comprobaciones en solo lectura del 2026-11-08:** F-064 T12 VERDE (170 merges desde el despliegue, 0 con `proveedor_cif_propio:`). F-104 M3 sigue a la espera (0 altas con `retencion_del_contrato`). F-085: log de sv5 `IA3=openai/gpt-6.1-sol IA4=openai/gpt-6.1-sol`, sin Traceback. F-076 T19 aún NO verde: `medir_f076_partidas` da 3 pendientes «normalizable sin normalizar» y los 11 documentos de T19 siguen sin aprobar. F-098: siguen las 2 líneas `CD.21.02.21` de 3ac58fca; su commit 8fc47ef (T18 hecha) está solo en la rama. Orden acordado por medir: F-076 T19 antes de desplegar F-117; F-117/F-118/F-119 antes de T11 de F-100 o después de T21; IA3/IA4 de F-083 tras F-100 y desde `dev`, no desde su worktree. A revisar por el humano: alta `incierto` bb25c874 (`tiempo_agotado`, 23-10).
- **Chrome del 2026-11-08 (líder, pedido por el humano):** 14 «Valorar ahora» hechos (9 de T19 de F-076 y 5 de residuos de F-111, 10:57–11:00 UTC). `89e463a7`, `bef66bce` y `a848c4cf` no se pudieron: botón deshabilitado (con contrato; por `app.js`, la ficha cree que hay una valoración en curso). Tras revalorar, `medir_f076_partidas` sigue en 3 «normalizable sin normalizar» pendientes: T19 NO verde. **F-098 T20 no se puede hacer como dice la spec:** reelegir la misma partida no envía nada (`partidaParaEnviar` da null si el valor pintado no cambia), así que 901 y 902 de 3ac58fca siguen con `CD.21.02.21` y solo quedaron `bloqueada=TRUE` por el «Guardar» de fila. **Resuelto el mismo día (humano: «inténtalo»):** «Valorar ahora» en 3ac58fca (12:05 UTC) deja las 2 líneas (ids nuevos 1442 y 1443) con final `21.02.21`, siguen bloqueadas. La T20 debe decir «revalorar», no «reelegir». `89e463a7`, `bef66bce` y `a848c4cf` también tienen valoración de hoy (10:58–10:59 UTC, status ok) aunque el botón no se pulsó: causa sin averiguar. Las 3 líneas «normalizable sin normalizar» de T19 son las 3 `CI.04.18` ⇒ `CI.4.18` de `355449d9`: corregidas a mano el 2026-11-08 y medición en 0. El humano descarta la corrección de 10802b4f.
- **Del humano**: corregir 4839 B en Sigrid; push de `azure-apps`.

**F-116 · CERRADA (`done`, 2026-11-02).** Resumen en `history.md`.

- **Implementer, hecho:** T1–T12 y T15 (un commit por tarea). Informe `progress/impl_F-116.md`, mutación `progress/mutacion_F-116.md`, `azure-apps` `ec9ed4d` local sin push. Pendientes MANUAL: T13 (M1, líder, Chrome y Edge con sv4 local) y T14 (humano despliega sv4 sola; líder M2 de solo lectura).
- **Desviaciones justificadas** (detalle en el informe §3): (1) `test_f098_r21` cuenta lo mismo que el declarado `test_f106_r12` (3 ⇒ 4) y no estaba en la lista de R30; (2) cinco listas de funciones extraídas de tests viejos de JS añaden `_estadoCola`, `encolar` y `filasParaGuardar` (ninguna aserción tocada); (3) el `blur` de las celdas se engancha en `wireAutoguardadoFilas()` (llamada justo después de `wireConciliaEdit()`), no dentro de esta; (4) el autoguardado de cabecera compara con lo último encolado si lo hay (si no, cambiar y volver atrás con la petición en vuelo dejaba guardado el valor intermedio); (5) `filasParaGuardar(filas, conCambios)` recibe las de `filasConCambios`.
- **Entorno del worktree:** suites con `PYTHONPATH=C:\Users\pgris\PycharmProjects\albaranes-F-116\services\albaranes-comun` y `ARNES_SIN_CACHE=1`. *Junction* `.venv` de sv4 creada (a la del árbol principal): quitarla con `cmd /c rmdir` antes de `git worktree remove`.

- **Respuestas leídas en código (design §1):** «bloquear» = `bloqueada = TRUE` + quitar el aviso «revisa la cantidad» + `bloqueada` en la edición; el PATCH de fila sin `?bloquear=1` ya existe, escribe `edicion_manual_json` y su deshacer, y sv6 reaplica toda fila con edición, bloqueada o no ⇒ **un autoguardado sí sobrevive a revalorar** y enseña «✋» al recargar. Campos de cabecera escritos a mano: fecha, número, forma de pago y notas (proveedor/CIF/obra son `readonly` y sus combos ya guardan solos).
- **Decisiones para el humano (design §8), todas con (a) recomendada:** D1 endpoint propio `PATCH /api/documents/{id}/cabecera` (el PUT entero pisaría lo que sv3 escribe después, p. ej. el contrato auto-seleccionado); D2 «Guardar todas»/«Guardar»/«Guardar y aprobar» bloquean también las filas autoguardadas en esta carga (si no, casi nunca bloquearían nada); D3 una cola única en serie para toda escritura de la ficha (envolviendo `fetch`); D4 sin repintar ✋/total hasta recargar; D5 partida no válida ⇒ nada de esa fila; D6 aviso al salir solo con guardados en vuelo; D7 una entrada de «Deshacer» por autoguardado; D8 fallos sin `alert`, con marca.
- **Tests viejos que cambian (R30):** `test_f077_r12_una_sola_peticion_patch_de_fila` y `test_f106_r12_las_tres_vias...` (3 ⇒ 4).

**F-110 · CERRADA (`done`, 2026-12-12).** Resumen en `history.md`. **F-110 · `blocked` (2026-11-02): review APPROVED (`progress/review_F-110.md`), T1/T17/T18/T20 hechas (`progress/manual_F-110.md`), equivalentes 6, 15 y 16 aceptados por el humano; altas en neto se quedan así. Espera T21 (humano): `.\deploy.ps1 -Only sv9,sv4` → `.\check_deploy.ps1` con la guarda apagada; después `ALTA_SIGRID_ENVIAR_DTO = "true"` en `infra/00_capps_vars.ps1` y `.\set_alta_sigrid.ps1`. Luego T22 (líder, solo lectura: primera alta real con dto).**

- **Implementer, hecho (2026-11-01):** T0, T2–T16, T19, T23 (un commit por tarea; último `1b11ab4`). Mutación completa `progress/mutacion_F-110.md` (108 mutantes; 15 supervivientes cubiertos con tests nuevos, 3 equivalentes). init.sh verde. Pendientes MANUAL: T1, T17, T18 (incluye el aviso 2), T20, T21 (humano), T22. Siguiente paso: reviewer.

**F-108 · CERRADA (`done`, 2026-11-01).** Resumen en `history.md`.

- **Implementer (2026-10-31), hecho:** T1–T10 (un commit por tarea). Informe `progress/impl_F-108.md`, mutación `progress/mutacion_F-108.md`. Pendientes MANUAL: M1 (líder, Chrome/Edge con sv4 local), M-D (humano, despliegue de sv4 sola), M2 (líder, solo lectura en producción), M3 (humano, las 2 fechas `dd/mm/aaaa`), T11.
- **Desviaciones justificadas** (detalle en el informe §3): (1) R11 se comprueba lo ÚLTIMO al pasar a aprobado (tras líneas y contrato), para que los avisos de F-065/F-078/F-106/F-115 sigan saliendo igual; (2) los fixtures compartidos `f053_sv4_bbdd` y `f065_bbdd` ganan fecha y número, y 3 tests ajustan su payload (ninguna aserción relajada); (3) tres tests de JS viejos añaden las funciones nuevas a su lista de funciones extraídas; (4) la `<dd>` de solo lectura que cita design §3 es la de las vistas crudas: sigue sin filtro (R23, §4.4).
- **Entorno del worktree:** suites con `PYTHONPATH=C:\Users\pgris\PycharmProjects\albaranes-F-108\services\albaranes-comun` y `ARNES_SIN_CACHE=1`. *Junction* `.venv` de sv4 creada (a la del árbol principal): quitarla con `cmd /c rmdir` antes de `git worktree remove`.

**F-114 · CERRADA (`done`, 2026-10-31).** Check «Solo de la obra» o todos los proveedores de Sigrid. Review APPROVED (pasada 3), T8 en verde, desplegada con el sv4 `r20261031-1506`. Pendiente sin bloqueo: O1 de la review (R10 por el texto del error; propuesta `!currentObra()`).

**F-113 · CERRADA (`done`, 2026-11-01).** Resumen en `history.md`.

**F-106 · CERRADA (`done`, 2026-10-31).** Resumen en `history.md`.

**F-100 · `blocked` (2026-10-28): parte A (T1–T7, banco VAL) con review APPROVED** (`progress/review_F-100.md` en su rama, pasada 1). Espera a F-106 en `dev` para la medición ANTES (T8–T11; T10 y T11 de pago, las lanza el humano). Antes de T11: (O1) que el humano acepte los 6 mutantes equivalentes; (O2) corregir la fila «valoración» de `evals/README.md:257` (mide importe, precio y su fuente, no la cantidad); (O3) fusionar `dev` antes de T11, nunca entre T11 y T21; (O4) decidir si el banco normaliza las partidas como producción (F-076) antes de IA4.

**F-086 · `blocked` (2026-10-25): parte A (código) con review APPROVED (`progress/review_F-086.md`), fusionada en `dev`; espera a F-100 en `dev` (D1 = a) para B y C.** Pendientes, con su comando exacto en design §6: T9/M1 (humano: desplegar sv5 con A sin cambiar variables; puede ir con la T10 de F-085), T10/M2 (humano, de pago: medición de IA3 con `--repeticiones 3`, tras F-100), T11/M3 (veredicto con el criterio de D2 y coste mensual), T12 (`$ANTHROPIC_MODEL_SV5` en `create_capps.ps1`, D5), T13/M4–M5 (variables de sv5 en Azure y verificación en el log; M6 vuelta atrás), T14 (cierre). Antes de `git worktree remove`: quitar la *junction* `.venv` de sv4 con `cmd /c rmdir` — Opus 5.5 en IA3. Spec en `specs/F-086-opus-ia3/`, rama `feature/F-086-opus-ia3`, worktree `../albaranes-F-086`. Rigor `critico`. **PARADA 1 cerrada por el humano el 2026-10-24 («ok a f86»): D1–D6 = (a)** (design §9). Alcance de esta pasada: solo A (T1–T8); B (medición de pago) y C (producción) esperan a F-100 en `dev` (D1): tras APPROVED de A, F-086 queda `blocked`.

- **Implementer (2026-10-25), hecho:** T1–T7 de la parte A (un commit por tarea) y T8 salvo la review: informe `progress/impl_F-086.md`, mutación `progress/mutacion_F-086.md` (4/4 de la herramienta + 24/24 a mano, 0 supervivientes), `azure-apps` `b9b6564` local sin push. Lista para la review de A.
- **Entorno del worktree:** suites con `PYTHONPATH=C:\Users\pgris\PycharmProjects\albaranes-F-086\services\albaranes-comun` (forma Windows; la `/c/...` no surte efecto): sin él, sv5 y comun prueban la comun del árbol principal y `init.sh` sale en rojo (R12). *Junction* `.venv` de sv4 creada para que `init.sh` no dé KO: quitarla con `cmd /c rmdir` antes de `git worktree remove`.
- **Desviaciones justificadas** (detalle en `progress/impl_F-086.md`): (a) una aserción de `test_f085_wiring.py` gana `forzar_herramienta: True` (R3); (b) la fixture de `test_f083_fases.py` carga la herramienta de sv5 y su expectativa de sv5 añade `tool_description` (R13); (c) `infra/README_capps.md` también corregido; (d) *junction*; (e) dos tests intermitentes por `duration_ms` arreglados (`53baed8`). `$ANTHROPIC_MODEL_SV5` queda en la parte C (T12), como dice la spec.

**F-098 · CERRADA (`done`, 2026-11-08). Resumen en `history.md`. Lo de abajo queda como referencia** — selector de partidas por capítulo (como partes) y partida con su código completo. Rama `feature/F-098-partidas-por-capitulo`, worktree `../albaranes-F-098`. Spec en `specs/F-098-partidas-por-capitulo/` (v2; T0 de lectura en `progress/explore_F-098_T0.md`). Servicios: comun, sv4; sv6 y sv9 solo tests; sin DDL ni cambios en sigrid-api.

- **Decidido (design §8):** P1 = a (se guarda el cod, se enseña el completo); P2 = a (`paride` fuera); P3 = a (chip compartido, recordado por obra, «Todas»); P4 = b (las 2 líneas con prefijo de la 0686 se corrigen a mano; R32 retirada); P5 = a (caché 600 s); P6 (capítulo = raíz, sin bajar de nivel; búsqueda en toda la lista; se manda el cod de la lista, nunca la lectura recortada); P7 y P8 fuera; P9 = a (cod con la raíz alfabética de su capítulo ⇒ tal cual: `CI.01.01` en `CI.F2`).
- **Para el humano al revisar la v2 (sin bloquear):** la regla de P9 se ha concretado como «raíz alfabética del capítulo» (`CI.F2` ⇒ `CI`), no como «cualquier cod que empiece por letra»: así no cambia nada en CD/CI/CP y `P4.01.01` de la 0696 sigue pintándose `CD.P4.01.01` (design §7 R-2). Consecuencia aceptada: en la 0692 una lectura `CI.F2.01.01` queda `fuera_de_lista` (design §7 R-3).
- **Despliegue** (humano): comun 0.9.0 ⇒ sv6 → sv4, con la secuencia pendiente de F-076 (T18) hecha antes o a la vez.
- **Implementer (2026-10-25), hecho:** T1–T17 y T19 (un commit por tarea; T12 y T13 juntas en `410b13f`). Informe `progress/impl_F-098.md`, mutación `progress/mutacion_F-098.md` (118 mutantes, 117 muertos, el superviviente matado por un test nuevo), `azure-apps` `ddbe825` local sin push. `init.sh` tal cual en rojo solo por el entorno del worktree (sv4/sv6 importan la comun 0.8.0 del árbol principal); con `PYTHONPATH` a la comun del worktree, verde (cobertura 100 % de 243 líneas). Entorno: suites con `PYTHONPATH` a la comun del worktree (si no, sv4/sv6/sv9 prueban la comun 0.8.0 del árbol principal); *junction* `.venv` de sv4 creada (quitarla con `cmd /c rmdir` antes de `git worktree remove`).
- **Review pasada 1 (REJECTED) atendida (implementer, 2026-10-25):** cambios 1–6 de su §7 (los 5 mutantes de plantilla de su §4 mueren, tabla en `progress/impl_F-098.md` §6) y (a)/(b) de su §8 por decisión del líder (`codigoParaEnviar` sin cods repetidos; «Traer líneas contrato» busca por `partMostrada`). `init.sh` con `PYTHONPATH` y `ARNES_SIN_CACHE=1` en verde sobre `a19b78c`; tal cual, rojo solo por el entorno del worktree. Lista para la pasada 2.
- **Desviaciones justificadas (implementer):** (1) R5 dice «tests de F-076 sin tocarlos», pero la spec cambia lo que tres de ellos fijan literalmente: `test_f076_r4_motivos_declarados` (design §5.1 mete `completa` en `MOTIVOS_PARTIDA`), `test_f076_t4_version_080` (R33: 0.9.0; pasa a «desde 0.8.0», como hizo F-076 con el de F-052) y, en sv4, `test_f076_r15_el_endpoint_sirve_los_items_de_hoy` (R14 añade campos y `capitulos`; ahora compara los tres campos de siempre). Se tocó solo esa aserción en cada uno. (2) Los campos nuevos de `PartidaObra` van con `compare=False`: sin eso, los tests de hojas de F-076 (igualdad con 3 campos) caerían. (3) `PartidasObraPort` de sv4 se crea en T8, no en T9 (lo pide la firma de `ReviewService`). (4) `consultar` sin obra da `(None, False)`. (5) Tests viejos de JS: añaden `codigoParaEnviar` a su lista de funciones sacadas y aceptan la forma nueva de `partidasDeRespuesta`/`opcionesPartida` (design §5.3); ninguna aserción de comportamiento relajada (detalle en `progress/impl_F-098.md` §2).

**F-104 · `blocked` (2026-10-24): review APPROVED (pasada 2), fusionada en `dev` (`3ae37eb`) y DESPLEGADA por el humano: sv9 `r20261024-1838` (escala a cero, despierta con `q-feedback`), sv4 `r20261024-1841` (una revisión activa, 100 %, arranque limpio). M1 en verde (sv9 sin `ALTA_SIGRID_AVISOS_BLOQUEANTES`: defecto `producto_sin_historico`). F-015 de sigrid-api desplegada el 24-10. M2 en verde el 28-10 (recuentos en `progress/impl_F-104.md`); T8 y T9 hechas, review pasada 4 APPROVED y fusionadas en `dev` el 28-10 (`f9dcaa6`); desplegadas con el sv9 `r20261108-1033` (imagen comprobada en Azure el 2026-11-11). M3 (panel de un alta con retención) cuando pase la primera** — sv9 y sv4 entienden los códigos del contrato v8.3 de sigrid-api (`871cc0c`). Spec en `specs/F-104-codigos-contrato-v83/` (rama `feature/F-104-codigos-contrato-v83`, worktree `../albaranes-F-104`, *junction* `.venv` de sv4: quitarla con `cmd /c rmdir` antes de `git worktree remove`). **PARADA 1 cerrada por el humano el 2026-10-24 («sí, apruebo 104»): D1 = opción 1, D2 = opción 1** (anotado en `design.md` §8).

- **Alcance de esta pasada: T1–T7.** M1, M-D, M2 y T8–T9 dependen del despliegue de la F-015 de sigrid-api: M1/M2 las hace el líder, el despliegue el humano. Tras APPROVED de T1–T7, F-104 queda `blocked` («espera al despliegue de F-015 de sigrid-api») hasta M2 en verde y T8.
- **T1–T7 hechas (implementer, 2026-10-24)**, `init.sh` en verde; review APPROVED en la pasada 2 (`progress/review_F-104.md`). Informe `progress/impl_F-104.md`, mutación `progress/mutacion_F-104.md`, `azure-apps` `8f6f243` local sin push.
- **T8 y T9 hechas (implementer, 2026-10-27/28)** en la rama, commits locales: `proveedor_sin_albaran_previo` fuera de `CODIGOS_CABECERA` (va a `error`, H25), texto de sv4 intacto, `sv9.md` y `azure-apps` `ac1f414` (sin push). Mutación de `clasificador.py` entero: 13/13 muertos, 0 supervivientes (`progress/mutacion_F-104.md` § T8). `dev` (`7af0762`) fusionado sin conflictos. `bash harness/init.sh` tal cual en el worktree: verde, exit 0 (sv9 1027, sv4 1933 passed). Lista para la review de T8–T9; F-104 sigue `blocked` en `features.json`.
- **Despliegue**: sv9 y sv4, desde `infra/`: `Set-DeployTag; .\deploy.ps1 -Only sv9,sv4`, antes o a la vez que la F-015 de sigrid-api; lo lanza el humano. M1 (antes) y M2/M3 (después de F-015) son de solo lectura, del líder.


**F-084 · CERRADA (`done`, 2026-10-23).** El banco de evals valora de verdad. Review APROBADA en la pasada 3; línea base de R28 del 23,5 % aceptada por el humano (D5). Resumen en `history.md`; detalle en `progress/impl_F-084.md`, `progress/impl_F-084_T14.md` y `progress/review_F-084.md`. Pendiente anotado: afirmar `rol_linea` en las 28 líneas sintéticas `?` del libro IA3 (tarea de datos del banco).

**F-092 · `spec_ready`, spec aprobada (2026-12-12): gestión de almacén, fase A.** El humano aprobó la spec el 2026-12-12 con D1–D9 en (a) («Decidido» en `design.md` §12). Por D9 (a): F-092 = fase A (T1–T11 y T27: ventana `/almacen` en sv4, selección, cantidad y previa; no escribe en Sigrid), rigor `estandar`, servicios sv4, comun e infra; la fase B (envío y albarán de reimputación por sv9, R16–R36 y T12–T26) pasa a **F-139** (`pending`, rigor `critico`), que arranca con el contrato de sigrid-api acordado (`design.md` §6) y F-092 cerrada. Spec en `specs/F-092-gestion-almacen/` (rama `feature/F-092-gestion-almacen`, worktree `../albaranes-F-092`, *junctions* `.venv` y `services/albaranes-front/.venv`: quitarlas con `cmd /c rmdir` antes de `git worktree remove`); informe en `progress/spec_F-092.md`. **No pasa a `in_progress` mientras F-134 sea la feature activa.** Siguiente: T1 (medir la consulta de la ventana contra Sigrid, la lanza el humano) y pasar `design.md` §6 a la sesión de sigrid-api.

**F-085 · CERRADA (`done`, 2026-11-08), sin T11: la medición de pago pasa a F-083 por decisión del humano. T10 de hecho: sv5 `r20261107-1023`, log `IA3=openai/gpt-6.1-sol IA4=openai/gpt-6.1-sol`, sin Traceback. Resumen en `history.md`. Lo de abajo queda como referencia** · T6, T7 y T12 FUERA → F-086 — — modelos de producción por fase. Spec en `specs/F-085-modelos-produccion/` (corregida por O3 de la review de F-083). Rama `feature/F-085-modelos-produccion`, worktree `../albaranes-F-085` (*junction* `.venv` de sv4: quitarla con `cmd /c rmdir` antes de `git worktree remove`), `dev` (`17ccef7`) fusionado. Rigor `critico`. Informe: `progress/impl_F-085.md`; mutación: `progress/mutacion_F-085.md`; `azure-apps` `0416ce3` sin push.

- **Punto de partida:** el paso 1 que el humano aplicó a mano el 2026-10-20 (sv2 `ca-sv2-extraccion--0000004`: `GEMINI_MODEL=gemini-4-argon`, `OPENAI_MODEL=gpt-6.1-sol`; sv5 `ca-sv5-valuation--0000005`: secreto `openai-key` → KV `OPENAI-API-KEY`, `ENABLE_OPENAI=true`, `IA3_PROVIDER=openai`, `IA4_PROVIDER=openai`, `OPENAI_MODEL=gpt-6.1-sol`). `infra/create_capps.ps1` lo deja igual. IA3/IA4 **provisionales** hasta medir con el banco de F-084 (R24).
- **Ampliación del líder (2026-10-21, T2b):** sv2 con las credenciales de sigrid-api en `create_capps.ps1` (secreto `sigrid-key` → KV `SIGRID-API-FUNCTION-KEY`, `SIGRID_API_BASE_URL`, `SIGRID_API_FUNCTION_KEY`, `SIGRID_API_DATABASE`): sv2 arrancaba sin ellas e IA1 recibía `obras_activas=NO DISPONIBLE`. **M-S HECHA**: aplicado por el humano el 2026-10-21 (`ca-sv2-extraccion--0000006`), verificado en el log («Obras activas CABLEADAS», 277 obras); `azure-apps` `81164ab`.
- **D4 (O1 de `progress/review_F-083.md`), hecho aquí:** `evals/precios_modelos.json` con referencias IA1 `gemini-4-argon` e IA2–IA4 `gpt-6.1-sol` (los de antes, candidatos de vuelta atrás); el test R3 de F-083 lee `IA3_PROVIDER`/`IA4_PROVIDER` de sv5; los tests del comparador fijan sus propias referencias. Consecuencia para las MANUAL T13–T15 de F-083: la referencia que añade el comparador ya es la de producción (O1 resuelto).
- **Desviaciones (justificadas en el informe):** los tests de `build_app` importan `app.py` con un sustituto de `fastapi` (el `.venv` de la raíz no lo trae); `forzar_herramienta` de la línea de wiring es la constante `FORZAR_HERRAMIENTA_CLAUDE = True` hasta F-086.

#### F-085 · MANUAL del humano, comandos para PowerShell

Todo desde `C:\Users\pgris\PycharmProjects\albaranes\infra`. Lo marcado **[ESCRIBE EN PRODUCCIÓN · humano]** necesita el sí expreso del humano; ningún agente lo lanza. Si un paso no da su VERDE, para ahí.

```powershell
cd C:\Users\pgris\PycharmProjects\albaranes\infra
. .\00_vars.ps1
. .\00_capps_vars.ps1
```

**T0 · M0, solo lectura** (el paso 1 coincide con `create_capps.ps1`, R7):

```powershell
az containerapp show -n ca-sv2-extraccion -g $RG --query "properties.template.containers[0].env[?ends_with(name,'_MODEL') || starts_with(name,'IA_') || starts_with(name,'SIGRID_') || name=='WORKER_CON_FASE2'].{n:name,v:value,s:secretRef}" -o table
az containerapp show -n ca-sv5-valuation -g $RG --query "properties.template.containers[0].env[?ends_with(name,'_MODEL') || starts_with(name,'IA') || starts_with(name,'ENABLE_') || name=='OPENAI_API_KEY'].{n:name,v:value,s:secretRef}" -o table
az containerapp show -n ca-sv5-valuation -g $RG --query "properties.configuration.secrets[].name" -o tsv
az containerapp revision list -n ca-sv5-valuation -g $RG --query "[?properties.active].name" -o tsv
```

VERDE: sv2 `GEMINI_MODEL=gemini-4-argon`, `OPENAI_MODEL=gpt-6.1-sol`; sv5 `ENABLE_OPENAI=true`, `IA3_PROVIDER=openai`, `IA4_PROVIDER=openai`, `OPENAI_MODEL=gpt-6.1-sol`, `OPENAI_API_KEY` con `s=openai-key`, y `openai-key` en los secretos. Pegar la salida y la revisión activa en `progress/impl_F-085.md` (T0).

**M-S · sigrid-api en sv2 (ampliación) — HECHA el 2026-10-21** (rev. `--0000006`, «Obras activas CABLEADAS», 277 obras). Comandos que se usaron, como referencia:

```powershell
az containerapp secret set -n ca-sv2-extraccion -g $RG --secrets "sigrid-key=keyvaultref:$KV_URI/secrets/SIGRID-API-FUNCTION-KEY,identityref:$MI_ID"
az containerapp update -n ca-sv2-extraccion -g $RG --set-env-vars "SIGRID_API_BASE_URL=$SIGRID_BASE_URL" SIGRID_API_FUNCTION_KEY=secretref:sigrid-key "SIGRID_API_DATABASE=$SIGRID_DB"
az containerapp logs show -n ca-sv2-extraccion -g $RG --tail 300 | Select-String "Obras activas|faltan credenciales"
```

VERDE: «Obras activas CABLEADAS» y ningún «faltan credenciales SIGRID_API_*» en la revisión nueva (sv2 escala a cero: puede hacer falta un albarán para ver el log). Vuelta atrás: `--remove-env-vars SIGRID_API_BASE_URL SIGRID_API_FUNCTION_KEY SIGRID_API_DATABASE`.

**P2/P5 en sv2 (opcional, sin efecto en el comportamiento) — [ESCRIBE EN PRODUCCIÓN · humano]:**

```powershell
az containerapp update -n ca-sv2-extraccion -g $RG --remove-env-vars WORKER_CON_FASE2
az containerapp update -n ca-sv2-extraccion -g $RG --set-env-vars IA_SEGUNDA_FASE=openai
```

**T10 · M4, desplegar solo sv5 — [ESCRIBE EN PRODUCCIÓN · humano].** Tras APPROVED, fusión en `dev` e `init.sh` en verde en el árbol principal; **antes, T0 en verde** (con R8/R9, sv5 no arranca con una combinación incoherente).

```powershell
az containerapp show -n ca-sv5-valuation -g $RG --query "properties.template.containers[0].image" -o tsv
Set-DeployTag
.\deploy.ps1 -Only sv5
.\check_deploy.ps1 -ConModelos
az containerapp logs show -n ca-sv5-valuation -g $RG --tail 300 | Select-String "wiring|proveedor=|IA4 proveedor|HTTPException|Traceback"
```

VERDE: sv5 en el tag nuevo y `[svc5][wiring] IA3=openai/gpt-6.1-sol IA4=openai/gpt-6.1-sol forzar_herramienta=True`, sin WARNING de «IA3 llamará a TODOS», sin `Traceback`. Vuelta atrás: `az containerapp update -n ca-sv5-valuation -g $RG --image <la imagen apuntada>`. Después, M1 de design §5 (Log Analytics: modelos servidos y volumen de 30 días).

**T11 · M2, medición (cuesta dinero; humano):** con F-083 T13–T15, comandos en design §5 M2 y en el bloque de F-083 de abajo. IA1 e IA2 ya; IA3 e IA4 solo con F-084 `done`. Veredicto de design §6 por fase (consolidar o M3) y coste mensual con Argon a 4/20, anotados aquí.

**F-083 · `blocked` (2026-10-21): review APPROVED (pasada 2), fusionada en `dev`; espera las MANUAL T13–T15 del humano (pago). O6 de la review (campo de uso opcional ausente = 0 sin `uso_incompleto`) ACEPTADO por el humano el 2026-10-21. Antes: PARADA 1 resuelta el 2026-10-19 (tanda 1 de 8 modelos, P5 = (a)); T1–T12 y T16 hechas, review pasada 1 CHANGES_REQUESTED solo documental (aplicada); pendientes T13–T15 del humano, que antes debe decidir O1 y O2** — comparar modelos de IA por fase (IA1–IA4) con acierto y coste por albarán. Spec en `specs/F-083-comparar-modelos/`; inventario de modelos con precio, fuente y fecha en `progress/spec_F-083.md`. Rama `feature/F-083-comparar-modelos`, worktree `../albaranes-F-083` (creado desde `dev` `7facc86`; *junction* `.venv` de sv4 puesta: quitarla con `cmd /c rmdir` antes de `git worktree remove`). Rigor `critico`. Toca `evals/` y, solo con P5 = (a), un parámetro opcional del cliente de Claude en comun; ningún servicio cambia en producción.

Estado del implementer (2026-10-21): **T1–T12 y T16 hechas** (un commit por tarea); fase RED, decisiones, riesgos y evidencias en `progress/impl_F-083.md`. `bash harness/init.sh` en verde en el worktree (cobertura de lo cambiado 99,4 %). **T16, mutación VÁLIDA**: la campaña completa del reviewer sobre `96a59a3`, 3 workers, **366 mutantes, 366 muertos, 0 supervivientes**, 0 timeouts, 21.907 s (`progress/mutacion_F-083.md`, con su fila en el inventario de F-039). Las dos campañas anteriores del implementer quedaron «NO VÁLIDA» por la base de cierre con la máquina cargada (`progress/impl_F-083_mutacion.md`). Desviaciones (justificadas en el informe): T9 y T10 antes que T8; `procesar` y `lanzar` viven en `medidor.py`, compartidos por los dos subprocesos. T13–T15 son MANUAL del humano, comandos abajo.

#### F-083 · MANUAL T13–T15 (humano), comandos para PowerShell

**Cuesta dinero: solo el humano.** Todo en el worktree, sobre la rama (trae la comun con `forzar_herramienta`). `--estimar` no pide claves ni llama a nada: hacerlo siempre antes. Las claves se piden con `Read-Host -AsSecureString` y se borran al final. Nada escribe en producción: solo llamadas a las API de los tres proveedores.

Preparación de la consola (una vez):

```powershell
cd C:\Users\pgris\PycharmProjects\albaranes-F-083
if (-not (Test-Path .\evals\inputs)) { Copy-Item -Recurse C:\Users\pgris\PycharmProjects\albaranes\evals\inputs .\evals\inputs }
$env:PYTHONPATH = "C:\Users\pgris\PycharmProjects\albaranes-F-083\services\albaranes-comun"
$py = "C:\Users\pgris\PycharmProjects\albaranes\.venv\Scripts\python.exe"
$m = "gemini-3.7-flash,gemini-4-argon,claude-opus-5-5,gpt-5.4,gpt-5.5,gpt-6.1-sol,gpt-6-luna,gpt-5.6-luna"
$s = Read-Host "ANTHROPIC_API_KEY" -AsSecureString
$env:ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
$s = Read-Host "GEMINI_API_KEY" -AsSecureString
$env:GEMINI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
$s = Read-Host "OPENAI_API_KEY" -AsSecureString
$env:OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
```

**Antes de T13, lo decide el humano (review de F-083, `progress/review_F-083.md`):**

- **O1 · Producción ya no usa las referencias de la tabla.** Según el líder, desde el 20-10 producción usa `gemini-4-argon` en IA1 y `gpt-6.1-sol` en IA2–IA4. La tabla sigue a `infra/create_capps.ps1` (IA1 `gemini-3.7-flash`, IA2 `gpt-5.4`, IA3/IA4 `claude-opus-4-8`), así que R3 pasa hoy, pero T13–T15 compararían contra modelos retirados y prepararían IA2 con 3.7-flash e IA4 con Opus 4.8. **Recomendación: F-085 antes de pagar T13**; después, quien se fusione segunda ajusta `referencias` y `papel` de la tabla y hace que R3 lea el proveedor de sv5 (`IA3_PROVIDER`/`IA4_PROVIDER`).
- **O2 · No pagar IA3 ni IA4 hasta F-084.** El banco de IA3/IA4 no discrimina (52 de los 59 casos de INPUTS sin líneas de contrato, R-1 del informe): con los mismos fallos en todos los modelos, R33 podría decir «cambiar» al más barato sin que el banco lo sostenga.

**T13 · humo** (≈ 2–4 USD). Dice qué modelos fallan por formato (PDF en las Luna, `max_tokens` con pensamiento, Opus 5.5 con `tool_choice` auto), qué modelo sirve Google a `gemini-3.7-flash` y deja tokens medidos para la estimación siguiente.

```powershell
& $py -m evals.comparar_modelos --fase IA1 --modelos $m --casos GEN-001,HOR-001 --estimar
& $py -m evals.comparar_modelos --fase IA1 --modelos $m --casos GEN-001,HOR-001
& $py -m evals.comparar_modelos --fase IA3 --modelos $m --casos GEN-001 --estimar
& $py -m evals.comparar_modelos --fase IA3 --modelos $m --casos GEN-001
```

VERDE: dos secciones nuevas en `progress/comparar_modelos_F-083.md`, con la columna «Modelo servido» y «Parada» rellenas, y sus líneas `GASTO:`. Si un modelo sale con todo `ERROR`, el líder lo revisa y decide si pasa a `excluido` en la tabla.

**T14 · tanda 1**: las cuatro fases, una invocación por fase, siempre `--estimar` antes. Estimación sin medir (×1,5, 2026-10-20): IA1 ≈ 37 USD, IA2 ≈ 8, IA3 ≈ 64, IA4 ≈ 9 (≈ 118 en total). Tras el humo bajan: usan los tokens medidos. **IA3 necesita `--tope-usd 70`** (con 60 para antes de gastar, código 2).

```powershell
& $py -m evals.comparar_modelos --fase IA1 --modelos $m --estimar
& $py -m evals.comparar_modelos --fase IA1 --modelos $m --tope-usd 60
& $py -m evals.comparar_modelos --fase IA2 --modelos $m --estimar
& $py -m evals.comparar_modelos --fase IA2 --modelos $m
& $py -m evals.comparar_modelos --fase IA3 --modelos $m --estimar
& $py -m evals.comparar_modelos --fase IA3 --modelos $m --tope-usd 70
& $py -m evals.comparar_modelos --fase IA4 --modelos $m --estimar
& $py -m evals.comparar_modelos --fase IA4 --modelos $m
```

**IA3 e IA4, no hasta F-084 (O2)**: 52 de los 59 casos de INPUTS no traen líneas de contrato y hoy esas dos fases apenas miden el modelo (R-1 de `progress/impl_F-083.md`). Lo mismo vale para el humo de IA3 de T13.

VERDE: una sección por fase con su recomendación (marcada «provisional (1 repetición)») y la suma de `GASTO:` dentro de los 200 USD de P3.

**T15 · finalistas**: por fase, la referencia y los dos primeros de la banda de T14, con 3 repeticiones. Ejemplo para IA1 (cambiar `<a>,<b>` por los de la banda):

```powershell
& $py -m evals.comparar_modelos --fase IA1 --modelos <a>,<b> --repeticiones 3 --estimar
& $py -m evals.comparar_modelos --fase IA1 --modelos <a>,<b> --repeticiones 3 --tope-usd 60
```

VERDE: recomendación sin marca de provisional por fase; es la base de la feature que cambie el modelo de producción.

Al terminar, siempre:

```powershell
Remove-Item env:ANTHROPIC_API_KEY, env:GEMINI_API_KEY, env:OPENAI_API_KEY, env:PYTHONPATH
Remove-Variable s, py, m
```

Códigos de salida: 0 hecho, 1 ningún candidato dio resultado, 2 parada antes de gastar, 3 cortado por `--tope-usd` (el informe se escribe con lo hecho). Tras cada corrida, versionar `progress/comparar_modelos_F-083.md` (no lleva valores); `evals/salidas/` no se versiona.

Hallazgos que el humano debe conocer:
- `gemini-3.7-flash` (IA1 en producción según `infra/create_capps.ps1`; ver O1) está descontinuado y Google lo redirige a `gemini-3.8-flash` (página oficial del modelo, 2026-10-12). Renombrarlo en `infra/` queda fuera.
- La línea base de F-075 (IA1 141, IA2 2, IA3/IA4/E2E 408/27/537) probablemente se midió con los defectos del runner (`gemini-2.5-flash`, `gpt-5`, e IA3/IA4 con gemini), no con los modelos de producción: el informe no registra el modelo.
- El cliente de Claude fuerza la herramienta, y `claude-opus-5-5`, `claude-sonnet-5-5` y `claude-fable-5-1` lo rechazan con 400.
- «Luna» es la gama Luna de OpenAI: existen `gpt-6-luna` y `gpt-5.6-luna`. No existe `gpt-6.1-luna`.

Las llamadas de pago son T13–T15, MANUAL del humano, con los comandos de design §8. Ningún agente gasta.

**F-080 · CERRADA (`done`, 2026-10-20).** Desplegada en sv3 (`r20261019-1114`); validación: su suite (36 tests) y el log de sv3 del Bloque E del plan de pruebas. Resumen en `history.md`.

**F-075 · CERRADA (`done`, 2026-10-21).** Desplegada (sv5 → sv6 → sv3 → sv4 → sv2, r20261019); B1–B4 en verde el 2026-10-20 (dfdc8aab: valoración directa y alta `simulado`). El pie (B5) se observará en el próximo albarán que lo traiga. Resumen en `history.md`.

**F-073 · CERRADA (`done`, 2026-10-21).** Desplegada en sv3 (r20261019-0952, y con F-080 en r20261019-1114); paso 0 en verde el 2026-10-20 (54b82479, dedf011a, 53337da7 → FEYMACO, CTSU24/0466). El log del próximo albarán sin CIF se observa sin bloquear. Resumen en `history.md`.

**F-077 · CERRADA (`done`, 2026-11-11).** Resumen en `history.md`; T14 en `progress/impl_F-077.md` §6.

**F-076 · CERRADA (`done`, 2026-11-08). Resumen en `history.md`. Lo de abajo queda como referencia** — rama `feature/F-076-normalizar-partidas`
(worktree `../albaranes-F-076`), `dev` fusionado (F-078 incluida). T1–T17 y T5b hechas; T18–T20 son MANUAL del humano
(abajo). Informe: `progress/impl_F-076.md`; mutación: `progress/mutacion_F-076.md`. `azure-apps` `8a6f63c` (sin
push). *Junction* `.venv` de sv4 en el worktree (quitarla con `cmd /c rmdir` antes de `git worktree remove`).

#### F-076 · MANUAL del humano (T18–T20), comandos para PowerShell

Cuándo: tras el APPROVED del reviewer, la fusión de `feature/F-076-normalizar-partidas` en `dev` y `init.sh` en
verde en el árbol principal.

**Secuencia combinada F-078 + F-076 (úsala mientras las MANUAL T12–T14 de F-078 sigan pendientes).** El despliegue
de sv6 y sv4 de F-076 lleva también F-078 (está en `dev`), así que va todo en este orden, en UNA consola de
PowerShell 5.1 (cada paso con su `cd`; sin `&&`). Si un paso no da su VERDE, para ahí.

> **Conexión a producción (corregido el 2026-10-17).** El `.env` de sv6 apunta a `localhost` (la BBDD local): los
> scripts `rellenar_filas_f078` y `medir_f076_partidas` leen la de Azure solo si la consola lleva las `PG_*` de Azure,
> que mandan sobre el `.env` (pydantic-settings). La contraseña sale de Key Vault a la variable, nunca a un fichero, y
> se borra al terminar. Pega estas dos funciones al abrir la consola y llama a `Usar-PgAzure` antes de cada script
> (los pasos ya lo hacen) y a `Quitar-PgAzure` al acabar. Sin ellas, el script lee (y con `--aplicar`, escribiría) la
> BBDD local: así salió la primera T12 del 17-10 (46 filas, ids 973–1052).

```powershell
function Usar-PgAzure {
  $env:PG_HOST = "psql-albaranes-rs9k2.postgres.database.azure.com"
  $env:PG_USER = "ruesmaadmin"
  $env:PGSSLMODE = "require"
  $env:PG_PASSWORD = az keyvault secret show --vault-name kv-albaranes-rs9k2 --name PG-PASSWORD --query value -o tsv
}
function Quitar-PgAzure { Remove-Item env:PG_HOST, env:PG_USER, env:PG_PASSWORD, env:PGSSLMODE -ErrorAction SilentlyContinue }
```

```powershell
# 1. sv6 local: tenacity (F-076) y lectura de F-078 T12 (solo lectura, BBDD de Azure)
cd C:\Users\pgris\PycharmProjects\albaranes\services\albaran-valoracion-persist
.\.venv\Scripts\python.exe -m pip install "tenacity>=8.2"
Usar-PgAzure
.\.venv\Scripts\python.exe -m scripts.rellenar_filas_f078
Quitar-PgAzure
#    VERDE: ids entre 362 y 545 (Azure) y cuadra con la medición del líder del 17-10 (102 filas revisadas, 94 que
#    cambiarían: 91 descripcion_linea, 27 unidad_albaran, 21 cantidad_convertida, 385 y 386 dentro; 0
#    unidad_contrato, 0 precio). Frente a spec §3 (93/7/6), lo de más son vinculadas a las que se pone la unidad del
#    contrato y sin vincular con la convertida = cantidad (factor 1): no cambia lo que manda sv9. Ids ≥ 900 ⇒ local.

# 2. variables de F-076 en sv6 y despliegue de sv6
cd C:\Users\pgris\PycharmProjects\albaranes\infra
. .\00_vars.ps1
. .\00_capps_vars.ps1
.\set_partidas_sv6.ps1
.\deploy.ps1 -Only sv6
#    VERDE: set_partidas_sv6.ps1 dice OK en las 8 variables y en «secreto sigrid-key» y termina en «Ajustes de
#    F-076 aplicados a ca-sv6-valorador»; deploy.ps1 termina sin error.

# 3. relleno de F-078 con --aplicar (autorización expresa del humano) y su relectura
cd C:\Users\pgris\PycharmProjects\albaranes\services\albaran-valoracion-persist
Usar-PgAzure
.\.venv\Scripts\python.exe -m scripts.rellenar_filas_f078 --aplicar
.\.venv\Scripts\python.exe -m scripts.rellenar_filas_f078
Quitar-PgAzure
#    VERDE: la primera acaba en «Escritas N filas. Releído: 0 pendientes.» (si no, ROLLBACK y código 2);
#    la segunda, en «Filas que cambiarían: 0».

# 4. despliegue de sv4 y comprobación
cd C:\Users\pgris\PycharmProjects\albaranes\infra
.\deploy.ps1 -Only sv4
.\check_deploy.ps1
#    VERDE: check_deploy con sv6 y sv4 en el tag nuevo.
#    Si F-077 ya está en dev, este sv4 la lleva: su T14 (bloque «F-077 · MANUAL T14») va justo después, y su
#    punto 1 (86c13097 en no_admitido, solo lectura) siempre antes del paso 6.

# 5. relectura de F-078 tras sv4 (cierra la ventana entre el relleno y sv4)
cd C:\Users\pgris\PycharmProjects\albaranes\services\albaran-valoracion-persist
Usar-PgAzure
.\.venv\Scripts\python.exe -m scripts.rellenar_filas_f078
Quitar-PgAzure
#    VERDE: «Filas que cambiarían: 0». Si da más: repite el paso 3 (misma autorización) y este.
```

6. **F-078 T14** (con F-077 desplegada, después de su punto 1 de T14): «Solicitar alta en Sigrid» en `86c13097-98f8-4e4b-91af-6a378c28d9cf` desde la ficha y, en solo
   lectura, `SET default_transaction_read_only = on; SELECT estado, historial_json FROM albaran_altas_sigrid WHERE
   document_id = '86c13097-98f8-4e4b-91af-6a378c28d9cf';`. VERDE: ya no termina en `no_admitido` con
   `falta_descripcion` (con `ALTA_SIGRID_COMMIT=false`, `simulado`). Comprobación en la ficha, la del bloque de F-078.
7. **F-076 T19** (abajo, tal cual) y, tras la primera revaloración, la comprobación del log de T18 (abajo). VERDE: los
   de cada uno.

Con eso cierran F-078 (T12–T14) y F-076 (T18–T19); queda T20.

**T18 · si F-078 ya está cerrada: variables de sv6 → sv6 → sv4** (misma consola; con F-078 pendiente, usa la
secuencia combinada de arriba en su lugar):

```powershell
cd C:\Users\pgris\PycharmProjects\albaranes\infra
. .\00_vars.ps1
. .\00_capps_vars.ps1
.\set_partidas_sv6.ps1
.\deploy.ps1 -Only sv6
.\deploy.ps1 -Only sv4
.\check_deploy.ps1
```

VERDE si `set_partidas_sv6.ps1` dice `OK` en las 8 variables (7 valores + `SIGRID_API_FUNCTION_KEY` con
`secretref:'sigrid-key'`) y en `secreto sigrid-key`, y termina en «Ajustes de F-076 aplicados a ca-sv6-valorador»;
`check_deploy.ps1` con sv6 y sv4 en el tag nuevo. Tras la primera valoración (T19), el log de sv6 no debe decir
`partidas_obra_no_disponibles`:

```powershell
az containerapp logs show -n ca-sv6-valorador -g $RG --tail 300 | Select-String "partidas-obra|partidas_obra_no_disponibles"
```

Debe salir `[partidas-obra] obra=… hojas=… segundos=…` y ninguna línea con `partidas_obra_no_disponibles`. Vuelta
atrás sin redesplegar: `az containerapp update -n ca-sv6-valorador -g $RG --set-env-vars PARTIDAS_OBRA_NORMALIZAR_ENABLED=false`.

**T19 · revalorar los pendientes y medir (solo lectura).** *Antes, el paso 0 de F-073 (`54b82479` y los otros dos merges con «Elegir proveedor» → FEYMACO).* En la ficha de sv4 de cada uno, «Valorar ahora»:
`2792cf3b`, `53337da7`, `54b82479`, `dedf011a` (0694); `41ab0dc1` (0711); `09643c2b`, `89e463a7`, `bef66bce`,
`f96c6dbe` (0720); `ca609aee` (0723); `25c5d647` (0724). **`355449d9` NO se revalora** (6 filas guardadas: se
perderían, F-058): su partida se corrige a mano en la ficha (`CI.04.18` ⇒ `CI.4.18`, `CI.03A.02` ⇒ `CI.03A.2`).
Después, la medición (sv6 del árbol principal; PostgreSQL de **Azure** con `Usar-PgAzure` —el `.env` de sv6 apunta a
local—, en solo lectura; las tres `SIGRID_API_*` se toman del `.env` de sv3 SOLO para esta consola, sin imprimirlas):

```powershell
cd C:\Users\pgris\PycharmProjects\albaranes\services\albaran-valoracion-persist
.\.venv\Scripts\python.exe -m pip install "tenacity>=8.2"
Get-Content ..\albaranes-persistencia\.env | Where-Object { $_ -match '^(SIGRID_API_(BASE_URL|FUNCTION_KEY|DATABASE))=(.*)$' } | ForEach-Object { Set-Item -Path "env:$($Matches[1])" -Value $Matches[3].Trim('"') }
Usar-PgAzure
.\.venv\Scripts\python.exe -m scripts.medir_f076_partidas
Quitar-PgAzure
Remove-Item env:SIGRID_API_BASE_URL, env:SIGRID_API_FUNCTION_KEY, env:SIGRID_API_DATABASE
```

VERDE si «normalizable sin normalizar» da **0** en pendientes y las 6 sin candidata de `progress/spec_F-076.md`
§2.2 cuentan en «fuera de lista» con el motivo `partida_fuera_de_lista` (pendientes). Los aprobados antes de DESDE
(12 líneas `CI.4.18`) pueden seguir en «normalizable sin normalizar / aprobado»: sv9 los ignora (R6 de F-053).

**T20**: `bash harness/init.sh` en verde en el árbol principal tras T18–T19; con eso, F-076 `done`.

> **Notas para quien fusione después de F-076:**
> - **F-077** (mismas líneas de `review_repository.py`, `review_models.py` y `document_detail.html`): el
>   `agree_partida` de F-077 ya no es literal: lo da `coincide_partida` (clave de comun) en los dos sitios. El `title`
>   de la casilla de partida debe quedar «descripción ⏎ [nota F-076] ⏎ [aviso F-077]»: la descripción de la partida;
>   si ✓ normalizada, «Normalizada: X → Y» (F-076, `_nota_normalizada`); si ⚠, el aviso de F-077 («No coincide con
>   la partida leída en el albarán (X)»). Las dos notas no coinciden nunca (✓ y ⚠ se excluyen). Hoy F-076 une
>   descripción y nota con « · » (design §5.4); quien fusione F-077 compone el `_title_partida` de la plantilla con
>   el separador que elija para los tres y ajusta R22 de F-077 («el cálculo de `agree_partida` no cambia» ya no es
>   cierto).
> - **F-075**: su `ValoracionDirectaBuilder` recibe ya el sobre normalizado (el pipeline rebinda `envelope` antes de
>   la rama `no_contract`); debe llamar a `NormalizadorPartidas.anotar(header, lines, normalizacion)` tras
>   `completar_registros` (F-078) en su rama.
> - **F-049**: `ruesma_comun/sigrid/partidas.py` (add/add): se queda el suyo conservando `resolver_partida_obra`,
>   `CachePartidasObra`, la guarda de no hoja y `leer_partidas_obra` con F-070; comun pasa a 0.9.0; sv4 ya hace su R11.

**F-078 · CERRADA (`done`, 2026-10-20).** Desplegada en sv6 (`r20261019-0949`) y sv4 (`r20261019-0955`); MANUAL T12–T14 en verde el 2026-10-18. Resumen en `history.md`.

**F-064 · CERRADA (`done`, 2026-11-08).** T12 en verde: 170 merges nuevos desde el despliegue de sv2, 0 con `proveedor_cif_propio:`. Resumen en `history.md`. Sin hacer (decisión abierta, no bloquea): añadir el albarán real de F-063 al banco del comparador. Worktree `../albaranes-F-064` sin retirar (*junction* `serviceslbaranes-front\.venv`: quitarla con `cmd /c rmdir` antes de `git worktree remove`).

**F-072 · CERRADA (`done`, 2026-10-16).** MANUAL T16 en verde. Resumen en `history.md`.

**Siguiente (orden del humano, 2026-10-18):** F-075 → F-071 → F-074 (la última, decisión del humano). Mientras, los
despliegues pendientes de F-078, F-076, F-077 y F-073. Después: F-080, F-079, F-081, F-058, F-059, F-049. Specs de F-076, F-077 y F-078 APROBADAS en sus ramas. Escritura en Sigrid apagada (`COMMIT=false`)
hasta desplegar F-078, F-076 y F-077.

> **Nota para quien fusione después de F-078:**
> - **F-075**: su `ValoracionDirectaBuilder` persiste por otra rama del pipeline de sv6; debe llamar a
>   `completar_registros` antes de cada `replace_valuation` con líneas (lo exige
>   `test_f078_pipeline_todo_replace_valuation_con_lineas_va_tras_completar_registros`).
> - **F-077**: su R11 (validación del PUT de «Guardar y aprobar») incluye ahora la R17 de F-078 («Líneas sin
>   descripción: …»), y la fila 13 de `tests/f065_bbdd.py` lleva `descripcion_linea = 'PORTES'`.
> - **Conflictos de texto**: F-076 en `run_valuation_pipeline.py` (sv6); F-075 y F-077 en `review_repository.py`, y
>   F-077 también en `document_detail.html` (sv4). Sin interacción de reglas (`progress/spec_F-078.md` §5).

**F-070 · CERRADA (`done`, 2026-10-15).** Desplegada en sv3, sv4 y sv9 (r20261015-0947) y verificada en pantalla por el
humano (T13). Los merges antiguos con obra de 3 cifras los corrigió el humano a mano en la BBDD. Resumen en `history.md`.

**F-053 · CERRADA (`done`, 2026-10-16).** Alta en Sigrid de lo aprobado (sv9). Código APROBADO (v8, pasada 2) y en
`dev` con `init.sh` en verde; T51 y T29 hechas por el humano en Azure: primera grabación real `AC26/29714` (A27239,
obra 0678) correcta en Sigrid e idempotencia en verde. **sv9 vuelve a SIMULACIÓN** (`ALTA_SIGRID_COMMIT=false`,
revisión `--0000003`) por orden del humano hasta que estén desplegadas F-078, F-076 y F-077; reabrir solo con su
autorización. Resumen en `history.md`.

**F-065 · CERRADA (`done`, 2026-10-13)**: fases 1, 2, 3 y 3 bis (pasadas 1–5) APROBADAS, en `dev` (`53515de`) con
`init.sh` en verde (raíz 1083, sv4 1287) y sv4 desplegado (`r20261013-1836`). MANUAL T19, T27 y T35 hechas por el
humano (T19 punto 6, obra sin partidas, solo con tests). Resumen en `progress/history.md`. Lo aplazado: **F-068**
(F7 con el foco fuera de la fila abre el diálogo de Edge; O8/O9 de la review). Guía de uso para los administrativos:
borrador en el Outlook del humano (2026-10-13). Siguiente: F-053 (usuario del alta = correo de quien usa la app,
respaldo el del humano; T0b/T0c autorizadas; O1 = botón de reintento; 10 equivalentes aceptados) y revisar con el
humano F-066, F-067, F-058, F-059 y X4.

**F-063 · `done` (2026-10-08)**, fusionada en `dev` con `init.sh` en verde. Pendiente del humano: desplegar solo sv3; en los merges `b1d3e179` y `401d9c00`, «Elegir proveedor» FEYMACO a mano. Comandos de la MANUAL T8 en `progress/impl_F-063.md` §7.

**F-062 · `done` (2026-10-08)**, fusionada en `dev` (`d052106`) con `init.sh` en verde. Pendiente del humano: despliegue de solo sv3 y vigilancia T12 (comandos abajo).

> Podado el 2026-10-01 al cerrar F-052 (C2 de `progress/review_F-052.md`). El `current.md` anterior, íntegro, está
> en `progress/historico/current_2026-10-01_cierre_F-052.md`; el resumen de F-052, en `progress/history.md`.
> Aquí solo queda lo vivo. Lo que manda sobre el estado de cada feature es `harness/features.json`.

### F-062 · MANUAL del humano (comandos exactos, PowerShell)

**T0b (opcional, recomendable antes de desplegar) · Anexo A.1 de `progress/spec_F-062.md`, SOLO LECTURA.** El
script del líder `diag_f062.py` abre la sesión con `default_transaction_read_only=on`, comprueba que
`SHOW transaction_read_only` da `on` antes de consultar (si no, aborta), no imprime credenciales ni precios y
lanza A.1, A.2 y A.3 seguidas. Con el venv de sv3 del árbol principal (trae `psycopg`) y el mismo `.env` con los
`PG_*` de la BBDD `albaranes` de Azure que usaste para `diag_proveedor.py` (6.1–6.3):
```powershell
& "C:\Users\pgris\PycharmProjects\albaranes\services\albaranes-persistencia\.venv\Scripts\python.exe" "C:\Users\pgris\AppData\Local\Temp\claude\C--Users-pgris-PycharmProjects-albaranes\f36c80f5-0cba-463e-95e9-161d51e3f583\scratchpad\diag_f062.py" "<ruta del .env con los PG_* de Azure>"
```
Si el scratchpad ya no existe, el SQL íntegro está en el Anexo de `progress/spec_F-062.md`. Criterio: en
`==== A.1`, ningún `otro_proveedor` en un documento que la regla de R3–R4 habría dado por candidato claro (eso
sería una corrección equivocada). Anotar el resultado en `progress/spec_F-062.md` §2; si sale alguno, volver a
la spec antes de desplegar.

**T12 (tras fusionar en `dev` y con `init.sh` en verde en el árbol principal) · desplegar SOLO sv3:**
```powershell
cd C:\Users\pgris\PycharmProjects\albaranes\infra
. .\00_vars.ps1
.\deploy.ps1 -Only sv3
.\check_deploy.ps1
```
Criterio: `check_deploy.ps1` muestra sv3 con la revisión y el tag recién construidos, réplicas arriba, y el resto
de apps sin cambios. Después, **unos días de vigilancia con la consulta A.3** (solo lectura, mismo script y mismo
comando que T0b: su bloque `==== A.3 correcciones F-062` lista cada merge activo con `proveedor_cif_corregido`).
Revisar en sv4 cada documento listado: CIF aplicado = proveedor real y `contratos_busqueda_resultado` =
`encontrados`. Un caso mal aplicado ⇒ `RED_PROVEEDOR_CORRECCION_ENABLED=false` en la Container App de sv3 (la
decide y la aplica el humano) y volver a la spec. No bloquea el `done`.

**F-051 · CERRADA (`done`, 2026-10-09): T22–T24 hechas por el humano (`progress/impl_F-051.md` §6 bis).** Antes: `blocked` (2026-10-06) y FUSIONADA en `dev`. Implementación APROBADA por el reviewer (pasada 2) e `init.sh`
en verde. **T21 hecha** (evals con LLM, 2026-10-06 11:07 UTC, informe local `progress/evals_F-051.md`): frente a F-048,
IA3 417→397 fallos, E2E 545→522, partida final 102→85; IA1 e IA4 iguales; los 4 casos que empeoran son variación del
modelo o recuento (GEN-005, RES-009, MOR-004). **Bloqueo:** T22, T23 y T24 (pruebas manuales en local y navegador)
aplazadas por decisión del humano «hasta que terminemos la escritura» (F-053); se fusiona en `dev` para que F-053 use
la regla de almacén. Pasa a `done` cuando el humano haga T22–T24. No desplegar sv6/sv4/sv2 con F-051 hasta entonces
salvo decisión expresa del humano.

**F-051 · implementación (histórico: `in_progress` del 2026-10-05 al 2026-10-06)** en la rama `feature/F-051-almacen-por-linea`
(worktree `../albaranes-F-051`, con `dev` fusionado el 2026-10-05, que trae F-054): almacén por línea, spec v4
aprobada por el humano en la PARADA 1 («si», 2026-10-05). Informe de spec en `progress/spec_F-051.md` §v4; el del
implementer, en `progress/impl_F-051.md` (la tarea en curso, en «F-051 · estado de la implementación», abajo).
**Todas las decisiones cerradas por el humano, sin preguntas abiertas.** D1 rehecha: «en el visor cuando una línea
no tenga partida que sea almacén» ⇒ almacén = partida final vacía, tenga o no marca (`partida_action` solo
trazabilidad); desaparece el estado «sin partida»; vaciar la partida en sv4 = elegir almacén (sin derivada, la fila
Sigrid sigue Sigrid); la confianza ya no resta por partida vacía. D2: cualquier familia; revisión no bloqueante en
destinadas. D3, D4, D5 (se pierde al revalorar ⇒ **F-058**) y D7 (**F-007 a `pending`**) confirmadas.
**Para otras ramas (no tocadas desde aquí)**: F-053 debe dar de alta como almacén toda partida final vacía
(desaparece `linea_sin_partida`); F-049 bloque C (T31): «Sin partida → almacén» = partida final vacía sin mirar la
marca (cierra su O4). Ambas cosas en `specs/F-051-almacen-por-linea/design.md`, «Contrato con F-053 y con F-049».
**Fichas nuevas en esta rama** (`pending`): **F-058** revalorar no pierde partidas ni almacén a mano (p2, `critico`),
**F-059** etiquetas legibles de motivos de revisión en sv4 (p3, `estandar`), **F-060** tipología de líneas
acopiables (p2, `critico`; decidir junto con la nueva spec de F-007 o fusionarlas).

### F-051 · estado de la implementación

- **T1–T20 y T25 hechas** (2026-10-05); informe en `progress/impl_F-051.md`. **T21–T24 son del humano**
  (evals con LLM y MANUAL; comandos en el informe, §6).
- **Review pasada 1: CHANGES_REQUESTED** (`progress/review_F-051.md`). **Pasada 2 hecha** (2026-10-05), informe en
  `progress/impl_F-051_pasada2.md`: H1 (el banco de evals compone sv6 con almacén y familias destinadas + test que
  recorre todos los puntos de composición), H2 (guardar solo envía la partida si cambió), H3 (test de R12 que
  ejecuta el JS con node), H4 (`azure-apps/albaranes.md`, commit en azure-apps), H5 (dictamen: R20 vale en
  cualquier fila Sigrid), H6 (quitar la junction con `cmd /c rmdir`, nunca `Remove-Item`), O2 (el aviso «pasará a
  NUEVA» no salta con la partida de la casada) y la **decisión del humano**: fuera de almacén el input pinta la
  partida FINAL. Falta la review de la pasada 2.
- **Para el humano**: ¿los ✓/⚠ de partida deben comparar con la final pintada o con la de la casada (hoy, la de la
  casada)? O1 se queda como está (decisión del humano).
- **T21 (previa) hecha** (2026-10-05, opción a del humano): RES-001…007 esperan almacén (`null`) en la línea 1, y
  (2.ª tanda, decisión del humano) las 12 líneas con el literal `ALMACEN`/`almacen` también. Libros
  `IA3_valoracion.xlsx` y `RESULTADO_FINAL.xlsx` del árbol principal ya corregidos (copia previa
  `*.20261005-1759.xlsx`) y fixtures regenerados desde ellos: sincronizados. Evals deterministas: 1025 → 972
  entradas FALLO/AVISO, ninguna nueva. Detalle y comandos de T21/T23: `progress/impl_F-051_t21_previa.md`.
- Entorno del worktree: *junction* `services/albaranes-front/.venv` → venv de sv4 del árbol principal (ignorada
  por git). Se quita con `cmd /c rmdir services\albaranes-front\.venv` ANTES de `git worktree remove`.

**F-054 · CERRADA (`done`, 2026-10-02)**, review de cierre APROBADA: sv1 ingiere los PDF **e imágenes** de correos
adjuntos (`message/rfc822`). Fusionada en `dev` (`639afbb`). Pendiente del humano: despliegue de sv1 y la
verificación MANUAL T12 (sección «F-054 · lo que queda» al final). Resumen en `progress/history.md`.

## LO PRIMERO AL ABRIR LA PRÓXIMA SESIÓN

- **F-053 `in_progress`**, fases 1 y 2 implementadas (bloque de arriba, `progress/impl_F-053_fase2.md`). Es la única
  `in_progress`. Siguiente: review de la fase 2; luego fusionar en `dev` e `init.sh` en el árbol principal.
- **F-051 · CERRADA (`done`, 2026-10-09)** tras T22–T24. Despliegue (lo pide el humano): sv6 → sv4 → sv2, junto con F-053.
- **F-054 · CERRADA (`done`, 2026-10-02)** y fusionada en `dev`. Pendiente del humano: `.\deploy.ps1 -Only sv1` +
  `.\check_deploy.ps1` desde `infra/` y la **T12 MANUAL** (procedimiento al final). La T12 no bloquea el `done`.
- **F-052 · CERRADA (`done`, 2026-10-01)**, fusionada en `dev` y desplegada (sección de abajo).
- **F-055** (IA2 elige el proveedor entre los de la obra): `pending`, prioridad 1. Depende de F-052.
- **Fichas nuevas del cierre de F-052** (`pending`, prioridad 2): **F-056** re-búsqueda doble en sv4 y **F-057**
  truncado sin comprobar en los clientes colindantes de sv4 y sv3.
- Crédito de OpenAI: resuelto. Los 3 albaranes del 2026-09-30 se procesaron hacia las 14:07 (nada en poison).

F-051 (con F-058, F-059, F-060 y el cambio de F-007) está en `dev`. F-053 y F-061 (familia `medios_auxiliares`, de
la P1 de F-053) están registradas en la rama de F-053.

## F-052 · cerrada, fusionada y desplegada (2026-10-01)

- Merge a `dev` por el humano (`a7a53ef`, subido a `origin/dev`). Despliegue del humano: sv3 `r20261001-1654`
  (DDL `contratos_busqueda_*` OK en producción, comprobado en Log Analytics) → sv4 `r20261001-1657` (100 % del
  tráfico; la revisión vieja seguía activa: `fix_revisiones.ps1 -Only sv4`).
- **T23 cerrada por el humano (2026-10-01)**: «hemos estado probando, no hace migrar nada de albaranes antiguos.
  da t23 por cerrada». Sin saneamiento de históricos (D5): si aparece alguno, se corrige a mano en sv4 con «Solo
  volver a buscar» o cambiando el CIF y guardando. Comando y SELECT de sospechosos, por si se necesitan: T23 en
  `specs/F-052-proveedores-truncados/tasks.md` y `progress/spec_F-052.md` §Anexo.

### 3. Observaciones de la review de cierre que siguen vivas

- **Re-búsqueda doble en sv4 → ficha F-056** (O-C2 + mejora menor de T22 + O-C8). La mejora de T22, tal como la
  anotó el humano: un «Guardar» pulsado mientras la ficha está en «Buscando…» relanza otra búsqueda, porque el
  rastro aún tiene el CIF/obra de antes. Inocuo (sv3 y sv6 reemplazan), pero es trabajo doble. Arreglo barato:
  mientras busca, sv4 no relanza si CIF y obra son los mismos con los que lanzó la búsqueda en curso. O-C2: el
  autoguardado del combo (obra y luego proveedor) publica dos re-búsquedas. O-C8: «Solo volver a buscar» con CIF y
  obra vacíos publica un mensaje que sv3 descarta sin sellar.
- **Truncado sin comprobar en los clientes colindantes → ficha F-057** (O-C4 + D6, que decía «ficha aparte» y no
  existía): `header_and_lines` de sv4 (`max_rows=1000`, sin `comprobar_truncado`) y `SigridApiObraClient` de sv3.
- **O-B2 · enseñar al humano** (nunca la aceptó por escrito): extensiones de R21, `replace_contratos` fallido →
  rastro `error`; `enabled=False` → sin sello. Consta en `history.md` como decisión.
- **El «1.000» ajeno, para el humano (otros dueños)**: `PycharmProjects/CLAUDE.md` dice que sigrid-api sirve «como
  máximo 1.000 filas por petición» y otros documentos de `azure-apps` lo repiten. El 1.000 era el `max_rows` del
  cliente; sigrid-api admite 500.000 (`docs/ARCHITECTURE.md` «Acceso a datos»).

### 4. PENDIENTE · portar a `arnes-base` (regla de propagación)

`harness/mutacion.py` cuenta a veces como VIVO un mutante muerto. 3 casos en F-052, sin causa encontrada: en
paralelo (4 workers, `07f89cf`) `sigrid_api_contrato_client.py:1081` y `verificar_f052_proveedores_obra.py:331`;
en serie (`dcca978`) `ruesma_comun/obras/codigo.py:39`. Los tres mueren reevaluados aislados con
`ejecutar_campania` en un worktree limpio (mismo intérprete y comando, `.pyc` purgado). Siempre en la dirección
conservadora. Abrir feature de arnés para reproducir y corregir, y portarla a `arnes-base`. Relacionada: F-041.

Propuesta de automejora de la review de cierre (no aplicada): que `init.sh` avise si `current.md` cita como vivo
(`in_progress`/`blocked`) un ID que `features.json` tiene `done`. Genérica: si se aplica, va también a `arnes-base`.

## Arrastre heredado (anterior a F-052; sin verificar desde su fecha)

Resumido del `current.md` anterior; el detalle, en el archivo de `historico/`. Antes de actuar, comprobar que sigue
vigente.

- **F-047** (`spec_ready`, aparcada el 2026-09-24): al retomarla, cablear `anadir_opcion_sin_correo` en el CLI del
  ciclo, pasar `correo=correos.cargar_correo(caso_id)` desde `ciclo.py` y traer
  `tests/test_f047_r5_seleccion_contrato.py`; nota al final de `specs/F-047-evals-ciclo-completo/tasks.md`. Faltan
  además los 130 supervivientes de `progress/mutacion_F-047.md`, T24–T26 y limpiar 28 worktrees huérfanos.
- **F-048**: confirmar que su despliegue (sv3 → sv2 → sv1 → sv4) está hecho; si no, va junto con el de F-052.
- **Pendientes del humano** (2026-09-24 y anteriores): meter un albarán por producción; decidir si se versionan los
  libros de `evals/ground_truth/`; MANUAL arrastradas de F-002 (liberan el merge de F-003), F-019 y F-027;
  reconciliar F-003 y F-004 antes de arrancarlas; histórico mal valorado en BBDD (sin backfill, se sanea
  revalorando desde sv4); actualizar los otros proyectos al arnés vigente; `mutacion_F-011.md` invalidada y
  `mutacion_F-002.md` en cuarentena (en `historico/`); un PDF versionado que incumple la norma
  (`services/albaranes-api/worker_input/0695 - Albaranes 2026.03.09-13-16.pdf`).
- **Mejoras del arnés propuestas y no aplicadas** (genéricas, irían a `arnes-base`): la caché de `init.sh` no se
  invalida cuando cambia `comun`; `PUERTA RUTAS SENSIBLES` sale `N/A` con la ficha en `blocked`; `CHECKPOINTS.md`
  no contempla la review por bloques; falso verde de `harness.cobertura --feature`; `harness.mutacion` no muta
  `in`/`not in`; avisar cuando el alcance de una feature arrastra el de otra.
- **Deudas menores**: RM2 solo dispara a 10×; marcas `[ADAPTAR]` en las specs de F-034 y F-035; ~1166 avisos de
  `ruff`; sv1-email e `infra` sin tests.

## Notas operativas (valen para cualquier sesión)

- **Los `impl_`, `review_` y `evals_` de features cerradas viven en `progress/historico/`**. Las **campañas de
  mutación NO se archivan**: F-039 las vigila por ruta fija y moverlas pone 8 tests en rojo. El porqué, en
  `progress/historico/README.md`.
- **Nada en paralelo**: dos suites a la vez tumban el proceso en Windows (`0xC0000142`). Y **una campaña de
  mutación muta el árbol principal**: mientras corra, no lanzar `init.sh` ni tests.
- **Un agente con demasiado contexto se cuelga en bucle.** Lanzar uno **nuevo y acotado** —diciéndole exactamente
  qué leer— lo resuelve y sale más barato. Un agente que se cuelga no pierde el trabajo commiteado: commit por tarea.
- **No ensuciar el árbol mientras un agente trabaja**: C5 exige árbol limpio, y tus cambios pueden colarse en el
  commit de otro.
- **Los agentes no deben usar scripts que reescriban ficheros versionados**; copias en el scratchpad.
- **Cuidado con las rutas de Windows en heredocs de Python**: `\U` de `C:\Users` se interpreta como escape unicode.
- **La máquina es compartida y se nota**: otra sesión corriendo triplica los tiempos y puede invalidar una campaña.
- **Un comando de verificación guardado en `progress/` puede caducar**: guarda también de qué depende.
- **El humano ejecuta él mismo** los `push`, los merges y las verificaciones MANUAL. Dale el comando listo para
  **PowerShell**, con `git -C <ruta>`, sin `&&` (su PowerShell 5.1 da error de parser) y con el criterio de verde.

## F-054 · lo que queda (cerrada el 2026-10-02)

- Informes archivados: `progress/historico/impl_F-054.md` y `progress/historico/review_F-054.md`; la campaña
  sigue en `progress/mutacion_F-054.md` (19/20 muertos, 1 equivalente). Resumen y decisiones en `history.md`.
- Al humano: merge de `feature/F-054-correo-adjunto-encadenado` a `dev`; luego, desde `infra/`,
  `.\deploy.ps1 -Only sv1` y `.\check_deploy.ps1`; después la T12 de abajo.
- Log de R23 nuevo en sv1: `sin adjuntos elegibles: ni directos ni correos adjuntos (total=N) → Errores` (sigue
  conteniendo «sin adjuntos elegibles», el texto que busca la T12 en los logs viejos).
- Al leer los logs de la T12 (O1 de la review): unos bytes basura no vacíos en un correo adjunto se leen como
  `text/plain` y salen como WARNING «sin ningun documento interior valido», no como ERROR «ilegible»; el
  destino es el mismo.

### PENDIENTE DEL HUMANO · verificación MANUAL de F-054 (T12, tras merge a `dev` y despliegue de sv1)

No bloquea el `done`. Procedimiento (design §10 y `tasks.md` T12):

1. Desde `infra/`: `.\deploy.ps1 -Only sv1` y `.\check_deploy.ps1`.
2. En Outlook, carpeta `Errores` del buzón de albaranes: localizar los correos cuyo único adjunto es un correo
   (icono de sobre; en los logs viejos de sv1: «sin adjuntos elegibles»).
3. Mover **uno** a la carpeta origen y **marcarlo como no leído** (el filtro de sv1 es `isRead eq false`).
4. Esperar un ciclo de polling y comprobar en los logs de la Container App de sv1: la línea INFO
   `att=<id> documentos interiores: N PDF y M imagen(es)`, el `intake encolado` de cada página y
   `movido a Procesados`; y el albarán en el front (sv4).
5. Si cuadra, repetir con el resto por tandas pequeñas.
6. Los mixtos que están en `Procesados` con el interior perdido **no** se mueven en bloque (re-ingerirían los
   PDF directos con otra `correlation_key`): uno a uno, si el humano lo decide.
7. Anotar aquí el resultado.

## F-115 · implementer (2026-10-31)

- Hechas T1–T10 (un commit por tarea). T0 la hizo el líder (0 y 0 %). Siguen T11–T12 (JS), T14 (mutación), T15 (docs), T17.
- Desviaciones (detalle en `progress/impl_F-115.md`): (a) `test_f106_t2_version_0100` pasa a «≥ 0.10.0» (comun 0.11.0), como hicieron F-098 y F-113; (b) R13 obliga a datos coherentes en los fixtures `f053_sv4_bbdd` y `f065_bbdd` (el merge tiene seleccionado el contrato de su valoración) y a que 6 llamadas de «guardar y aprobar» de tests anteriores manden la cabecera (`CABECERA`: CIF, obra y contrato) como hace la ficha; ninguna aserción cambia; (c) aviso de R11 con variante «Obra cambiada…» (R15: el proveedor se conserva).
- Entorno: *junction* `.venv` de sv4 en el worktree (quitarla con `cmd /c rmdir` antes de `git worktree remove`); suites con `PYTHONPATH` a la comun del worktree.
