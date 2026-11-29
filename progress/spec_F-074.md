<!-- progress/spec_F-074.md -->
# F-074 · informe del spec-author (2026-10-15)

Spec: `specs/F-074-albaran-varias-paginas/` (requirements 25 R, design, tasks T0–T14). Rama
`feature/F-074-albaran-varias-paginas` desde `dev` (`28c9997`), worktree
`C:\Users\pgris\PycharmProjects\albaranes-F-074`. F-074 estaba libre en `dev` y en las ramas de
F-064, F-071, F-072 y F-073 (F-075 aún no tiene rama). Alta en `harness/features.json` como
`spec_ready`, prioridad 1, rigor `critico`, servicios `sv1-email` e `infra`; `BACKLOG.md` regenerado.

## 1. Cómo se trocea hoy (código leído)

- **sv1** `PollingPipeline._procesar_fichero` → `PdfPageSplitter.split` (pypdf): un PDF de N páginas
  ⇒ N documentos `{stem}__page_k_of_N.pdf`; cada uno va al intake (`IntakeColaClient`: fila en
  `workflow_runs` con `correlation_key = email:{msg}:{sha256 de la página}`, blob `input/`,
  `q-extraccion`). «sv7» en los logs (`page=1/2 → sv7`) es el nombre viejo del puerto del
  orquestador: hoy es el intake por colas, sv7 ya no existe. Los PDF interiores de un correo adjunto
  (F-054) pasan por el mismo método.
- **sv2** ya sabe leer PDF de varias páginas: rasteriza una imagen por página (hasta
  `PREPROCESO_MAX_PAGINAS` = 10) y el prompt de IA1 dice «si el documento es multipágina, procesa
  el documento completo». Nadie le manda hoy un PDF de producción con más de una página.
- **sv3** identifica el documento por `source_sha256` (bytes de la página) y guarda `page_number`,
  `page_count` y `source_attachment_sha256` (PDF entero) en el merge; un reenvío del mismo PDF da
  las mismas páginas y se detecta como duplicado (visto en los logs: «ALBARAN DISCOIN», página 2,
  `Documento duplicado detectado` el 14-10 a las 11:35 y 11:39). No hay deduplicación por número.

## 2. Evidencias medidas (solo lectura)

- **Logs de producción** (Log Analytics `log-albaranes-dev`, retención desde el 17-09): 33 correos
  procesados por sv1; **12 traen un PDF multipágina** (6 de 2 páginas, 3 de 3, 2 de 6, 1 de 23).
  Adjuntos multipágina vistos por sv2: 9 distintos (`doc0193…121724` 2 pág., `ALBARAN DISCOIN` 2,
  `doc00357620261013150959` 6, `4662_001` 3, `0678 - Albaranes` 3, `doc01929220261014154341` 3,
  `doc00266120261007140233` 2, `20261007121454` 2, `2025-07a 0681 MACOTRAN - FR25-06023` 23).
- **Incidencia**: las dos páginas del 15-10 se extrajeron por separado (sv2 12:20 y 12:21), sv3 creó
  `dfdc8aab…` y `5dea6509…`, los dos DISCOIN B85441798, obra 0686, fecha 2026-10-09, sin contrato.
- **Banco de evals** (`evals/inputs/albaranes/`, 54 PDF + 13 PNG): **8 PDF de 2 páginas**
  (HOR-005…011 y MOR-003, todos B04685541); en los 8 la página 2 es «CONDICIONES DE VENTA
  GENERALES». Ninguno es una continuación con líneas. El runner los manda enteros a sv2, por eso no
  se nota en evals; en producción sv1 haría de la página 2 un documento aparte.
- **Determinismo de pypdf** (6.16.1, HOR-005): el mismo rango troceado dos veces da el mismo sha256.
- **Pendiente (T0, humano)**: cuántos de los PDF multipágina eran un solo albarán. Sin credenciales
  de la BBDD de Azure no lo puedo medir; consulta en el Anexo A.

## 3. Dónde se decide la unión (respuesta al líder)

**Recomendación: antes de extraer, en sv1, con una llamada de IA por PDF multipágina.** La IA
decide por página «empieza albarán / continúa»; el código solo separa. Motivos:

1. **Calidad**: IA1 lee el albarán entero de una vez (cabecera en la 1, totales en la última,
   «suma anterior» en contexto). Juntar después obliga a extraer páginas aisladas.
2. **Anexos**: la página de condiciones (8 casos del banco) se une a su albarán en vez de crear un
   documento basura. Juntando después por número + proveedor no se uniría: no trae número.
3. **Nada cambia aguas abajo**: sv2–sv9 y comun intactos; solo se despliega sv1. Juntar en sv3 exige
   cerrojos entre réplicas KEDA, recomponer el PDF en SharePoint (sv9 lo adjunta al alta), cambiar
   la identidad `source_sha256` y revalorar al llegar cada página.
4. **Coste**: 1 llamada barata (Gemini flash, PDF nativo) por PDF multipágina (~10 al mes) frente a
   N × (IA1 + IA2).
5. **Qué es clasificación**: la regla de la casa (ARCHITECTURE 14, memoria «la clasificación la
   decide la IA») habla de la familia, pero su espíritu vale aquí: «¿esta página sigue a la
   anterior?» es una lectura del papel, así que la decide la IA. Agrupar en sv3 por número +
   proveedor sería una regla determinista sobre campos leídos. Lo único determinista de F-074 son
   las redes que **separan** (R5–R7), que devuelven al comportamiento de hoy.

Descartadas: **sv2 «fase 0»** (sv2 no tiene BBDD y es 1 mensaje = 1 documento; tendría que crear
documentos hijos en `workflow_runs` y republicar en su propia cola) y **servicio nuevo** con cola
`q-segmentacion` (limpio pero caro para el volumen; ver P1).

## 4. Decisiones del spec (sin preguntar)

- Respuesta de la IA por página (`inicia_albaran`, número, indicio, confianza), no por grupos: los
  rangos los arma una función pura y no hay rangos solapados que validar.
- Fallos de la IA o respuesta inválida ⇒ troceo por páginas (lo de hoy) con WARNING; el correo no
  va a `Errores` por eso.
- Nombre `__pages_desde-hasta_of_N`, `page_number = desde`: sin DDL ni cambio en sv3 (nadie parsea
  el nombre; comprobado con grep).
- Las claves nuevas del `meta` solo aparecen con la segmentación activa y un PDF multipágina: los
  tests de F-048/F-054 que comparan el `meta` entero siguen igual.
- Copias idénticas dentro del mismo PDF («ejemplar para…»): albaranes separados, como hoy.

## 5. Preguntas para el humano (PARADA 1)

- **P1 · Dónde.** sv1 con IA (recomendado) / servicio nuevo de segmentación con cola propia /
  juntar después en sv3 (desaconsejado, §3). Con sv1, sv1 recibe la clave de Gemini.
- **P2 · Redes que separan.** Continuación con confianza < 80 ⇒ separa; número distinto ⇒ separa;
  más de 10 páginas ⇒ página a página. Solo separan, nunca juntan. ¿De acuerdo con los tres y con
  los umbrales (80 / 10 / 30 páginas máximo por PDF)? Recomendado: sí.
- **P3 · Prompt de IA1 (sv2).** ¿Añadir reglas multipágina («suma y sigue» no es línea, totales en la
  última)? Recomendado: **no en F-074**; mirar en la T13 las líneas del DISCOIN agrupado en la
  bandeja y abrir ficha si IA1 se equivoca. Tocarlo obliga a pasar evals y redesplegar sv2.
- **P4 · Lo ya creado.** Recomendado: **sin backfill**. Los dos merges del 15-10 (y los DISCOIN del
  14-10, si siguen pendientes): tras desplegar, reenviar el correo (T13) y mover los viejos a la
  papelera a mano.
- **P5 · Encendido.** Apagada por defecto en código y en `create_sv1.ps1`; se enciende con
  `set_segmentacion_sv1.ps1` tras desplegar. Modelo `gemini-3.7-flash` (el de IA1). ¿De acuerdo?
- **P6 · Fotos sueltas.** Varias fotos de las páginas de un mismo albarán en un correo (adjuntos
  distintos) quedan fuera. ¿Ficha aparte o no hace falta?

## 6. Riesgos

El caro es que la IA junte dos albaranes distintos (uno no llegaría a Sigrid): redes R5–R7 y prompt
«ante la duda, empieza albarán». Un reenvío segmentado distinto no se detectaría como duplicado en
sv3 (sí en el alta, `ya_en_sigrid`). sv1 espera a la IA unos segundos por PDF multipágina. Detalle en
design §13.

## Anexo A · consulta de la T0 (SOLO LECTURA, sesión `default_transaction_read_only=on`)

```sql
SELECT m.source_attachment_sha256, m.page_count,
       COUNT(*) AS documentos,
       COUNT(DISTINCT upper(regexp_replace(coalesce(m.numero_albaran, ''), '[^0-9A-Za-z]', '', 'g'))) AS numeros,
       string_agg(m.page_number || ':' || coalesce(m.numero_albaran, '-') || ':' || coalesce(m.proveedor_cif, '-')
                  || CASE WHEN m.is_active THEN '' ELSE ':papelera' END, ' | ' ORDER BY m.page_number) AS paginas,
       max(m.created_at_utc) AS ultimo
FROM albaran_documents_merge m
WHERE m.page_count > 1 AND m.created_at_utc > now() - interval '60 days'
GROUP BY m.source_attachment_sha256, m.page_count
ORDER BY ultimo DESC;
```

Lectura: `numeros = 1` con varias páginas ⇒ un albarán troceado (el fallo); `numeros = documentos`
⇒ varios albaranes (el troceo correcto); páginas con `-` ⇒ anexo o continuación sin número.

## Anexo B · resultado esperado de la T12

Los 8 del banco ⇒ `1-2` (la 2 es la de condiciones). `doc01930920261015121724.pdf` y
`ALBARAN DISCOIN.pdf` ⇒ `1-2`. `doc00357620261013150959.pdf` (6 páginas) y los de 3 páginas: lo que
diga la bandeja (un grupo por número de albarán distinto). Un rango que junte dos números distintos
es un fallo del prompt: se corrige el prompt, no se añade un `if`.

## PARADA 1 · APROBADA (humano, 2026-10-15)

- P1: sv1 con IA, antes de leer (recomendado).
- P2: redes que solo separan, con los umbrales propuestos (80 / 10 / 30).
- P4: sin backfill; tras desplegar, reenviar el correo y papelera a mano.
- P6: fotos sueltas de un mismo albarán, feature aparte después.
- P3 y P5 sin respuesta explícita: se aplica la recomendación (prompt de IA1 sin tocar en F-074; segmentación
  apagada por defecto y encendida con `set_segmentacion_sv1.ps1` tras desplegar, modelo `gemini-3.7-flash`).
- Implementación cuando F-072 deje de estar `in_progress` (una sola en curso).
