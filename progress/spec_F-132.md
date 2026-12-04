<!-- progress/spec_F-132.md -->
# F-132 · Spec: proveedor sin CIF por historial de albaranes y facturas

Spec en `specs/F-132-proveedor-por-historial/` (requirements 122 líneas, design 220, tasks 14; puerta de tamaño
en verde). Rama prevista `feature/F-132-proveedor-por-historial`. Rigor `critico` (dinero: el CIF decide el alta de
sv9; escritura en `albaran_documents_merge`). Servicio único: **sv3** (resolver de cabecera, puerto y cliente de
sigrid-api). Sin DDL, sin comun, sin mensajes. Cruza la frontera: sv3 lee por `sql/read` `dca`, `dcapro`, `dcf`,
`dcfpro` y `obr` ⇒ `azure-apps/albaranes.md` §8 (T10, commit aparte).

## Propuesta en una frase

Sin CIF y con nombre leído: nombre entre los de contrato en la obra (como hoy), luego entre los que tienen albaranes
o facturas en la obra, luego entre los que los tienen en los últimos 2 años (sustituye a `search_proveedores`), con
`elegir_por_nombre` de F-073 en los tres; un empate corta la cadena; la familia ya no elige cuando se leyó un nombre
que no casa (solo tras un empate por nombre, F-080, o sin nombre).

## Lo que se ha comprobado en código (dev `89961b7`, sin red)

- El fallo de la 0716 está en `_resolver_por_obra_y_familia`: tras «nadie llega al umbral» el paso por puntos elige
  con 3 puntos de una sola familia aunque el nombre leído no se parezca (el test
  `test_f080_r10_sin_empate_porque_nadie_llega_el_ajeno_sigue_pudiendo_ganar` fija hoy ese comportamiento: cambia).
- `dca`/`dcf` son «Propiedades de con» con `entide` (→ `prv.ide`), `obride` y `fecdoc` entero `AAAAMMDD`
  (lo usa `scripts/extraer_lineas_proveedor_anio.py`); sus líneas `dcapro`/`dcfpro` llevan otro `obride`.
- `search_proveedores` lo usa también `HeaderGroundingService` (IA2): no se toca.
- Canonización: `update_merge_proveedor_nombre` la llama `ContratoEnrichmentService` cuando el CIF tiene contratos;
  con la familia fuera de ese caso, la causa desaparece (D6 = sin cambios).

## Medición pendiente (T3, la ejecuta el humano con su clave)

`scripts/medir_f132_actividad.py` (lo escribe el implementer en T2): tiempo, filas y `truncated` de los pasos 2 y 3,
variante solo cabecera (D4), caché y la cadena con el nombre de la 0716. Puerta: paso 3 < 20 s, paso 2 < 5 s,
`fecdoc` `AAAAMMDD` y la 0716 resuelta por el paso 3 a la ficha activa; si no, PARAR y volver a proponer. El
resolver no se toca hasta T3 en verde. Caso del datamart (2026-12-04) usado solo como aceptación, sin datos en
ficheros versionados: R18 con fixtures ficticios.

## Preguntas para la PARADA 1 (tabla en design §10; recomendada la (a) en todas)

- **D1 · Familia** (la recomendación del líder): solo desempata entre empatados por nombre (F-080) y actúa sin nombre
  utilizable; con nombre que no casa, deja la nota «no deducible» y sigue a los pasos 2–3. (b) ni sin nombre;
  (c) también con nombre tras fallar 2 y 3.
- **D2 · Un empate corta la cadena** en cualquier paso (cierra O1 de F-080: hoy, tras empatar en el paso 1, el
  global puede elegir). (b) seguir como hoy.
- **D3 · Empate en los pasos 2–3** ⇒ revisión `proveedor_nombre_ambiguo` con nota de los empatados y su ámbito. (b)
  solo log, como el global de hoy. Con (a) cambian 2 tests de F-073 R14.
- **D4 · Obra del paso 2**: cabecera o línea; (b) solo cabecera si T3 da las mismas filas y es mucho más rápida.
- **D5 · Caché**: solo la lista de 2 años, 6 h por proceso (`SIGRID_PROVEEDORES_ACTIVIDAD_TTL_S`), la anterior si
  falla. (b) también el paso 2; (c) sin caché.
- **D6 · Canonización**: sin cambios. (b) no canonizar con origen `det_familia_obra`.
- **D7 · «Nombre leído»** = al menos una palabra significativa (`palabras_razon_social`). (b) texto no vacío.
- **D8 · Ventana**: 2 años desde hoy (cacheable). (b) desde la fecha del albarán.

## Fuera de alcance

Corregir los 5 merges de la 0716 (revisor en sv4). La red por CIF leído inexistente (F-002/F-052/F-062): su propuesta
sigue mirando solo los contratos de la obra; si el humano quiere el historial ahí, otra ficha. El grounding de IA2.

## Riesgos

Tiempo del paso 3 sobre 2 años de cabeceras (puerta en T3). Una consulta por albarán sin CIF en el paso 2. Más
documentos sin CIF a revisión donde hoy la familia acertaba por casualidad (efecto buscado). Conflicto textual
trivial con F-128 en `docs/ARCHITECTURE.md` y `azure-apps/albaranes.md`.
