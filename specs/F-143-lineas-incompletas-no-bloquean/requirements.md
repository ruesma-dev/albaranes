# F-143 · Una línea sin cantidad o sin importe no bloquea: se avisa y no va a Sigrid — requisitos

Rigor **`critico`** (disparador 1, motivo en la cabecera de `design.md`). Servicios: **comun** (reglas), **sv4-front**
(aprobar y avisos) y **sv9-alta-sigrid** (petición y rastro). Sin cambios en sv1, sv2, sv3, sv5 ni sv6. Diseño,
decisiones (D1–D7) y alineación con F-133 y F-118: `design.md`.

## Origen y regla del humano

Producción, 2026-12-15: albarán 60720 de HORMIGONES DEL CORREDOR, obra 0711 (`41880aae-…`). Al «Guardar y aprobar»,
sv4 responde «Error al guardar: Líneas sin cantidad o importe: 3». La fila 3 es la sintética «INCREMENTO POR EXCESO DE
TIEMPO DE DESCARGA»: 10 min, sin tarifa en el contrato, motivo `modifier_identified_no_tariff` e importe nulo. El
proveedor nunca factura ese incremento. Palabras del humano: «eso no puede ser un error. simplemente debe avisar, y
registrar sin llevar la linea a sigrid».

Glosario (la ficha ya numera así, F-065 R20):
- **fila visible**: fila de la valoración con línea de contrato o derivada (las que pinta la ficha).
- **Q**: `cantidad_convertida` si la hay; si no, `cantidad_albaran`.
- **fila incompleta**: fila visible con Q nula o con `importe_calculado` nulo. Un importe **0 no** la hace incompleta.
- **va a Sigrid**: «línea a registrar» de hoy (importe no nulo y ≠ 0, `es_linea_a_registrar`) y no incompleta.

Diagnóstico (BBDD de producción, solo lectura, recuentos e ids; detalle en `design.md` §1):
- El 60720 tiene valoración `ok`: no lo para «sin valorar» (F-053 R37), lo para F-065 R20.
- Hoy hay 20 albaranes sin aprobar con alguna fila incompleta: 19 `ok` y 1 `manual`. De ellos, 7 tienen todas sus filas
  visibles incompletas.
- Esas filas se reparten así: 20 leídas sin importe (una de ellas tampoco tiene Q), 8 sintéticas y 1 manual. Ninguna
  tiene importe sin tener Q.
- sv9 ya omite las de importe nulo: 2 albaranes aprobados se registraron sin su sintética nula, sin dejar rastro.

## A. comun · una sola regla

R1. `ruesma_comun.alta_sigrid.es_linea_incompleta(cantidad_albaran, cantidad_convertida, importe)` debe devolver
`True` si Q es nula o el importe es nulo, y `False` en otro caso; un importe 0 o una Q 0 no la hacen incompleta.
(capa: unit)

R2. `ruesma_comun.alta_sigrid.va_a_sigrid(...)` (mismos argumentos) debe ser `es_linea_a_registrar(importe) and not
es_linea_incompleta(...)`. `es_linea_a_registrar` no cambia. (capa: unit)

R3. `ruesma_comun.valoracion.esta_valorado` con cabecera `manual` o `no_contract` debe devolver `True` si alguna fila
tiene importe no nulo y ≠ 0, aunque otras lo tengan nulo; sin ninguna así, `False`. Con `ok` y con los demás
estados, como hoy. (capa: unit)

## B. sv4 · aprobar no se para por una fila incompleta

R4. CUANDO se aprueba un documento con alguna fila incompleta y alguna fila visible completa, sv4 debe aprobarlo
si ninguna otra guarda lo impide. Vale para «Guardar y aprobar» (PUT) y para «Aprobar» del listado
(`set_approved`). `LineasIncompletasError` ya no lleva esas posiciones. (capa: unit)

R5. SI todas las filas visibles del documento están incompletas (y hay al menos una), ENTONCES sv4 no debe
aprobarlo. Responde 409 en la API, o vuelve a la ficha o al listado, con el aviso «Ninguna línea tiene cantidad e
importe: no hay nada que llevar a Sigrid (líneas 1, 2)». No escribe nada. (D2 = a.) (capa: unit)

R6. Las demás guardas de aprobar no deben cambiar: sin valorar (F-053 R37), huérfanas, unidad cambiada,
sin descripción (F-078 R17), no cuadra (F-106 R16), otro contrato (F-115 R13) y cabecera incompleta (F-108 R11).
Una fila incompleta no cuenta como «sin descripción» ni como «no cuadra», igual que hoy. (capa: unit)

R7. (Regresión 60720.) Escenario con datos sintéticos: valoración `ok` con tres filas, y la tercera es sintética, con
importe nulo y `modifier_identified_no_tariff`. Entonces «Guardar y aprobar» debe aprobar, devolver 200 y pedir el
alta. «Aprobar» del listado, también. (capa: unit)

## C. sv4 · el aviso, que no se pierda

R8. MIENTRAS el documento tenga filas incompletas, la ficha debe enseñar, aprobado o no, un aviso encima de «Líneas a
Sigrid»: «Líneas sin cantidad o importe: 3. No irán a Sigrid.». Las posiciones son las de la tabla. Cada fila
incompleta lleva la marca «No va a Sigrid», y su `title` dice qué le falta: cantidad, importe o las dos. (capa: unit)

R9. El detalle del documento (`GET /api/documents/{id}`) debe llevar `posiciones_sin_sigrid` (lista, vacía si no hay)
y `aviso_sin_sigrid` (el texto de R8, o `null`). (capa: unit)

R10. CUANDO el revisor pulsa «Guardar y aprobar», la ficha debe hacer esto, en este orden:
- guardar antes las filas con cambios (F-077);
- leer el aviso vigente de R9 (como el de la suma, F-065 R21);
- si hay aviso, pedir confirmación con «… ¿Aprobar igualmente?», tras el aviso de la suma si también lo hay.
Si el revisor cancela, no aprueba. (D4 = a.) (capa: unit)

R11. En el listado, cada documento con filas incompletas debe llevar la marca «⚠ N sin Sigrid», aprobado o no. Su
`title` es el aviso de R8. Su botón «Aprobar» pide confirmación con ese aviso. (capa: unit)

R12. CUANDO se aprueba desde el listado un documento con filas incompletas, el mensaje de vuelta debe ser
«Documento aprobado. Líneas sin cantidad o importe: 3. No irán a Sigrid.». Si además hay aviso del alta (F-053 R4),
va detrás. (capa: unit)

## D. sv9 · registrar sin esas filas

R13. sv9 no debe mandar a sigrid-api ninguna fila incompleta: `lineas_a_registrar` usa `va_a_sigrid`. Una fila con
importe ≠ 0 y Q nula deja de dar `cantidad_no_valida` y se omite. Hay un caso que no cambia: una vinculada con Q del
albarán y sin convertida no es incompleta y sigue dando `cantidad_sin_convertir`. (capa: unit)

R14. CUANDO sv9 omite filas incompletas, debe guardar en `avisos_json` del alta un aviso por fila:
`{"codigo": "linea_sin_cantidad_o_importe", "referencia_linea": …, "mensaje": "sin importe" | "sin cantidad" | "sin
cantidad ni importe"}`.
- Va en todo resultado que guarde tras leer los datos, retomado o no, junto a los de sigrid-api.
- Nunca es motivo, no cambia el estado y no entra en `ALTA_SIGRID_AVISOS_BLOQUEANTES`.
(D7 = a.) (capa: unit)

R15. Con cabecera `manual` o `no_contract` y alguna fila nula, sv9 ya no debe dar `no_valorado` si R3 la da por
valorada. (capa: unit)

R16. SI no queda ninguna fila que vaya a Sigrid, ENTONCES sv9 debe dar `sin_lineas` ⇒ `no_admitido`, como hoy.
(capa: unit)

R17. El panel del alta de sv4 debe enseñar el aviso `linea_sin_cantidad_o_importe` con el texto «Sin cantidad o
importe: no se llevó a Sigrid» y su línea, como los avisos de F-104. (capa: unit)

## E. Lo que no cambia

R18. Una fila con importe 0 debe seguir como hoy: completa, fuera de la petición y sin marca ni aviso nuevos.
(capa: unit)

R19. Para un documento sin filas incompletas debe seguir todo igual que hoy:
- sv9 construye la misma petición, con los mismos motivos y avisos;
- aprobar da los mismos avisos y errores;
- la ficha y el listado no llevan ninguna marca nueva.
(capa: unit)

R20. El total valorado (`albaran_valuations.total_valorado`) y la suma de filas de la ficha (`suma_filas`) deben
salir iguales que hoy con filas incompletas: F-143 no toca su cálculo. Tampoco cambia la regla «—» sin ninguna fila
con importe (F-133 R27). (capa: unit)
