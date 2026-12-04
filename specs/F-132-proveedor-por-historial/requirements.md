# F-132 · Proveedor sin CIF: nombre en la obra, luego en el historial de albaranes y facturas — requisitos

Rigor **critico** (asigna el proveedor de albaranes de producción; disparadores en `design.md`). Servicio:
**sv3-persistencia** (resolver de cabecera y cliente de sigrid-api; sin comun, sin DDL, sin mensajes).
Prioridad 2. Diseño, medición y decisiones abiertas D1–D8: `design.md`. Informe: `progress/spec_F-132.md`.

## Origen

Incidencia 0716 (2026-12-03): 5 albaranes de FEIMACO sin CIF en el papel. FEIMACO no tiene contrato en la obra:
el atajo por nombre del paso 1 no casa con nadie (similitud 0,00) y en 2 de ellos decide la **familia**
(`det_familia_obra`) con una sola palabra clave, eligiendo a un proveedor de la obra cuyo nombre no se parece en
nada; después la canonización por CIF escribe su razón social encima de la leída. En los otros 3, el paso 2
global (proveedores con algún contrato, sin fecha) empata a 1,00 entre dos fichas de `prv` con la misma razón
social. Medido en el datamart (solo lectura, 2026-12-04): solo una ficha tiene albaranes y facturas en los
últimos 2 años, y ninguna en la 0716.

**Decisión del humano (2026-12-04), que esta spec no cambia:** sin CIF válido, nombre en este orden: (1) con
contrato en la obra (como hoy); (2) con albaranes o facturas en la obra; (3) con albaranes o facturas en los
últimos 2 años, que sustituye al global de hoy. Mismo umbral y margen de F-073; en empate no se elige. La
familia nunca elige contra una razón social leída.

## Definiciones

- **Camino sin CIF**: el de `_resolve_proveedor` cuando no hay CIF leído o se descartó por propio (F-063). La
  red por CIF (F-002, F-052, F-062) no es de esta feature.
- **Nombre utilizable**: `palabras_razon_social(nombre)` no vacío (D7). «S.A.» sola no lo es.
- **Elegir por nombre**: `elegir_por_nombre` con `umbral = min_score` (0,5) y `margen = margen_nombre` (0,25).
  **Empate**: `EleccionPorNombre.empatados` no vacío. **Nadie**: ni elegido ni empatados.
- **Paso 1**: proveedores con contrato en la obra efectiva (`fetch_contratos_resumen_por_obra`, como hoy).
- **Paso 2**: proveedores con albarán (`dca`/`dcapro`) o factura (`dcf`/`dcfpro`) de compra de la empresa 1
  imputados a la obra efectiva, en cabecera o en línea (D4), sin límite de fecha.
- **Paso 3**: proveedores con albarán o factura de compra de la empresa 1 con `fecdoc ≥ desde`, siendo
  `desde` = hoy menos 2 años (D8).

## Requisitos

### La cadena

R1. CUANDO el camino sin CIF tiene nombre utilizable, el sistema debe probar los pasos 1, 2 y 3 en ese orden,
quedarse con el primero que elige y no consultar los siguientes. (capa: unit)

R2. CUANDO el paso 2 o el 3 elige, el sistema debe devolver su CIF con origen `deterministic` y retirar el aviso
de proveedor (prefijo `[AVISO] Proveedor`), como el paso 2 de hoy. (capa: unit)

R3. SI no hay obra efectiva, ENTONCES el sistema debe saltar los pasos 1 y 2 y probar solo el 3. CUANDO
`HEADER_RESOLVER_FAMILIA_ENABLED` es `false`, debe saltar el paso 1, como hoy. (capa: unit)

R4. SI la lista de un paso falla (excepción, `ok=false`, `SigridRespuestaTruncada`) o el adaptador no tiene el
método, ENTONCES el sistema debe registrarlo en el log, no elegir con esa lista y seguir con el paso siguiente.
(capa: unit)

R5. CUANDO un paso acaba en empate, el sistema no debe elegir y no debe probar los pasos siguientes (D2). En el
paso 1 el empate sigue como hoy (F-073 R10–R11, F-080). (capa: unit)

R6. CUANDO el paso 2 o el 3 acaba en empate, el sistema debe marcar la cabecera a revisión con el motivo
`proveedor_nombre_ambiguo` y la nota `[AVISO] Proveedor sin CIF: el nombre leído '<leído>' casa por igual con N
proveedores <ámbito>: <CIF — nombre; …>. Elige el proveedor arriba y pulsa "Guardar y volver a buscar".`, con
`<ámbito>` = `con albaranes o facturas en la obra <obra>` (paso 2) o `con albaranes o facturas desde el
<dd/mm/aaaa>` (paso 3), hasta `nota_max_candidatos` empatados en el orden de `empatados` (D3). (capa: unit)

R7. CUANDO ningún paso elige ni empata, el sistema no debe fijar CIF; la nota «no deducible» del paso 1, si la
hubo, se queda. (capa: unit)

R8. El sistema debe registrar en el log cada paso con `_log_eleccion` (mejor, segunda, margen o empatados),
nombrando el ámbito: `dentro de la obra <obra>`, `con actividad en la obra <obra>` o `con actividad desde
<aaaa-mm-dd>`. (capa: unit)

### La familia

R9. MIENTRAS el nombre es utilizable, la deducción por familia no debe elegir a ningún proveedor salvo tras un
empate por nombre en el paso 1: si nadie llega al umbral, no hay `det_familia_obra`; queda la nota «no deducible
con seguridad. Candidatos con contrato en la obra …» de hoy, sin motivo, y la cadena sigue al paso 2 (D1).
(capa: unit)

R10. Tras un empate por nombre en el paso 1, la familia debe decidir como hoy (F-080: el ganador por puntos solo
vale si es uno de los empatados). (capa: unit)

R11. SI el nombre no es utilizable, ENTONCES el paso por puntos de hoy (familia, mínimo 3, margen 2,
`det_familia_obra` con aviso) debe seguir sin cambios y los pasos 2 y 3 no deben ejecutarse (D1). (capa: unit)

### Las listas de Sigrid

R12. Un CIF propio (F-063) nunca debe ser candidato en los pasos 2 y 3. (capa: unit)

R13. El adaptador debe leer el paso 2 con una sola SQL por `POST /api/sql/read`, solo lectura, con la obra por
parámetro, filtro `con.emp = 1` del documento, `prv.cif IS NOT NULL`, una fila por `(cif, raz)`, `ORDER BY`
estable, paginada y `PoliticaTruncado.NO_TOLERA`. (capa: unit)

R14. El adaptador debe leer el paso 3 igual que R13, con `desde` como entero `AAAAMMDD` por parámetro contra
`dca.fecdoc` y `dcf.fecdoc`. (capa: unit)

R15. El sistema debe calcular `desde` restando 2 años a la fecha de hoy (29 de febrero ⇒ 28 de febrero), con el
reloj inyectable en el constructor. (capa: unit)

R16. El adaptador debe reutilizar la lista del paso 3 mientras no pase `SIGRID_PROVEEDORES_ACTIVIDAD_TTL_S`
(defecto 21600 s) y `desde` no cambie; con TTL 0, sin caché. SI la consulta falla y hay una lista anterior,
ENTONCES debe usarla con un WARNING; SI no la hay, ENTONCES debe lanzar la excepción (D5). (capa: unit)

R17. El resolver no debe llamar a `search_proveedores`; `search_proveedores` y `HeaderGroundingService` no
cambian. (capa: unit)

### Aceptación y lo que no cambia

R18. Caso 0716 (fixtures ficticios, sin datos de albaranes): nombre leído sin contrato en la obra, líneas con una
palabra de familia que casa con un proveedor de la obra, dos fichas con la misma razón social, solo una con
actividad en 2 años y ninguna en la obra ⇒ elige la activa por el paso 3, origen `deterministic`, sin
`det_familia_obra` ni nota de familia. Control: con las dos fichas en la lista del paso 3 hay empate. (capa: unit)

R19. La red por CIF, el descarte del CIF propio, `_resolve_obra`, `similitud_proveedor.py`, las constantes de
puntos, la nota de R11 de F-073 y la canonización del nombre (D6) no deben cambiar. (capa: unit)

R20. Los tests existentes deben seguir en verde. Solo pueden cambiar las expectativas de la lista cerrada de
`design.md` §7; los dobles que hoy dan la lista global por `search_proveedores` pasan a darla por el método del
paso 3 sin cambiar lo que esperan. (capa: unit)

R21. El script `scripts/medir_f132_actividad.py` debe medir, solo con `POST /api/sql/read`, tiempo, filas y
`truncated` de las listas de los pasos 2 y 3 (y la variante solo cabecera del paso 2), y, con `--nombre`, qué
elegiría cada paso; sin escribir ficheros. (capa: integración)

R22. `docs/ARCHITECTURE.md` (regla 24 y acceso a Sigrid), `services/albaranes-persistencia/sv3.md` (variable
nueva) y `azure-apps/albaranes.md` §8 (tablas nuevas que lee sv3) deben describir la cadena, la regla de la
familia, la caché y el consumo. (capa: unit, la contrasta el reviewer)
