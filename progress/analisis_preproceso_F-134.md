<!-- progress/analisis_preproceso_F-134.md -->
# F-134 · Análisis: el preproceso de imágenes borra la impresión pálida

Escrito por el líder el 2026-12-10, a petición del humano («si el preproceso empeora la
imagen hay que arreglarlo ya»). Origen: un correo de Administración sobre los albaranes
de Feymaco, cuyo número sale sin el primer dígito (por ejemplo, «187.820» en vez de
«2.187.820»). Las pruebas se hicieron en local, sobre los PDF de `evals/inputs`, con la
cadena real de `ruesma_comun/imaging/preprocess.py`. No se llamó a ninguna IA.

## 1. Qué hace hoy la cadena

Todo PDF escaneado (unas 1.800 páginas en 30 días en producción) y toda foto pasan por
`_realzar_gris`, en este orden:
1. Elige un canal: el rojo o el gris.
2. Endereza. **Está roto con OpenCV 5**: falla en el 100 % de las páginas de producción;
   es la parte original de F-134.
3. Normaliza la iluminación: divide entre el fondo desenfocado (`_ILUM_SIGMA=25`).
4. **Estira los niveles por percentiles: el 2 % pasa a negro y el 90 % a blanco**
   (`_ESTIRA_LO`, `_ESTIRA_HI`).
5. Aplica nitidez (unsharp) y limita el lado largo a 2400 px.

En producción no hay ninguna `PREPROCESO_*` definida, así que se aplican los valores por
defecto: imagen, iluminación y enderezado encendidos, y denoise apagado.

## 2. El defecto

El paso 4 supone que, «tras la normalización, el fondo queda casi blanco, así que saturar
por encima de p_hi remata el calco residual sin tocar el trazo» (comentario de
`_estirar_niveles`). Con la impresión matricial pálida esa suposición no se cumple:
- el trazo débil queda **más claro que el percentil 90 de la página**;
- el estirado lo convierte en blanco.

Pruebas, recortando la zona de número y fecha:
- **Feymaco (FER-002).** En el original se lee «2.137.569» y «01/06/2026». Tras el
  preproceso actual, el «2.1» casi desaparece y la fecha queda como «01 06 2026».
- **Las evals ya lo reflejaban:**
  - FER-001: la IA leyó la fecha 03-05 en vez de 06-05;
  - RES-005: leyó SS-0001877 en vez de SS-0001977.

  Las dos son impresión pálida.
- **Producción:** de unos 87 albaranes de Feymaco con número legible en la bandeja, unos
  6 tienen el número recortado a 6 cifras, y al menos 3 ya están registrados así en
  Sigrid (obra 0707).

**El preproceso no empeora siempre.** Comparativa en cuatro tipos de documento:

| Documento | Original | Actual | Sin iluminación | CLAHE sobre el canal |
|---|---|---|---|---|
| Matricial muy pálido (Feymaco, FER-002) | se lee | **borra dígitos** | igual que el original | **se lee mejor que el original** |
| Impresión pálida uniforme (Mahorsa, GRA-001) | flojo | **mucho mejor** | flojo | mejor, con ruido de fondo |
| Impresión limpia (HSM, HOR-001 y MOR-001) | bien | bien | bien | bien, algo de ruido |
| Formulario con manuscrito (Salmedina, RES-002) | bien | bien | bien | el manuscrito sale más grueso, con grano |

Conclusión: el realce **ayuda** cuando el trazo es más oscuro que el fondo con margen, y
**destruye información** cuando el trazo es casi del color del fondo. Apagarlo todo no es
la solución.

## 3. Opciones

| Opción | Qué es | Coste | Riesgo |
|---|---|---|---|
| **A** | `PREPROCESO_ILUMINACION=false` en sv2 | Una variable de entorno; sin código | Se pierde la mejora en documentos como Mahorsa |
| **B** | `PREPROCESO_IMAGEN=false` en sv2: la IA recibe el PDF original y lo rasteriza el proveedor | Una variable; sin código | Se pierde todo el realce; depende de cómo rasterice cada proveedor |
| **C** | **Corregir el estirado** para que no queme el trazo débil (detalle abajo) | Código en comun; tests | Hay que medirlo en todas las evals |
| **D** | **Mandar las dos imágenes por página**, la original y la realzada | Código en comun y sv2; tokens ×2 en las páginas escaneadas | Coste por albarán; el prompt tiene que decir cuál es cuál |

Variantes de C, de menor a mayor cambio:
- **C1.** El punto blanco se calcula desde el fondo estimado y no por percentil de la página:
  se satura solo lo que está a menos de X niveles del fondo, con X pequeño (por ejemplo,
  8–10). Así el trazo débil se conserva y se oscurece en vez de pasar a blanco.
- **C2.** Antes del estirado, si la página tiene mucho trazo débil (histograma entre
  «tinta» y «fondo»), se usa **CLAHE** sobre el canal en vez de iluminación + estirado. Es la
  variante que mejor recuperó Feymaco. En julio se quitó el CLAHE porque metía ruido
  *tras* la normalización; aquí iría **en lugar** de ella y solo en esas páginas.
- **C3.** Una gamma oscurecedora tras el estirado, con el blanco en el percentil 99. En la
  prueba no bastó para Feymaco: **se descarta**.

## 4. Cómo se decide: medir, no mirar

La decisión se toma con las **evals de IA1** (`python -m evals.runner --con-llm --fases IA1`,
con los modelos de producción). El runner pasa el entorno a sv2, así que A y B se miden
**hoy, sin código**:

| Pasada | Variables | Necesita código |
|---|---|---|
| Referencia | ninguna (como producción) | no |
| A | `PREPROCESO_ILUMINACION=false` | no |
| B | `PREPROCESO_IMAGEN=false` | no |
| C1 o C2 | — | sí (F-134) |
| D | — | sí (F-134) |

Métricas: verdes de IA1 y fallos de cabecera (número, fecha y CIF) y de líneas (cantidad y
precio), caso a caso frente a la referencia, como la comparativa pareada de F-128. Antes
de las pasadas con código conviene **añadir a las evals 2 o 3 albaranes de Feymaco con el
número recortado** y su número correcto (está en Sigrid), para que el defecto quede
medido.

Regla de decisión propuesta:
- Gana la opción con más verdes, sin perder ningún caso que la referencia tuviera en verde
  por cabecera o cantidades.
- Si A o B gana a la referencia, **se aplica ya por variable de entorno** (despliegue de
  configuración, sin código) mientras F-134 hace C o D.

## 5. Recomendación del líder

1. **Hoy:** pasadas Referencia, A y B (3 × IA1, unas 57 llamadas a Gemini cada una).
   Si A o B mejora sin regresiones, se cambia la variable en `ca-sv2-extraccion` (lo hace el
   humano).
2. **F-134:**
   - arreglar el enderezado (`lineas.reshape(-1, 4)` y tope `opencv<6`);
   - implementar **C1** y, si no basta, **C2**;
   - medir con evals frente a la mejor de A y B;
   - añadir los casos de Feymaco a las evals.

   **D** queda como último recurso, por el coste.
3. **Aparte, Administración:** corregir a mano en Sigrid los albaranes de Feymaco
   registrados con el número recortado.

## 6. Medida de A y B (2026-12-10, pasadas del humano)

IA1 con Gemini (`gemini-4-argon`), 58 casos (con FER-004), código de `dev` del
2026-12-10. Referencia: la pasada de IA1 del 2026-12-08 (57 casos, sin FER-004),
que lleva el preproceso actual. Informes en el scratchpad del líder, no versionados.

| | Referencia | A (`PREPROCESO_ILUMINACION=false`) | B (`PREPROCESO_IMAGEN=false`) |
|---|---|---|---|
| Verdes | 27 de 57 | 29 de 58 | 29 de 58 |
| Fallos de número | 12 | 11 | 11 |
| Fallos de fecha | 3 | 1 | 3 |
| Feymaco (FER-001 a FER-004) | 1 verde de 3 | **4 verdes de 4** | 1 verde de 4 |
| Fallos de cantidad | 0 | **2** (HOR-017: 3 ⇒ 8; GEN-002: 22 ⇒ 29) | 0 |

- **A** arregla Feymaco: FER-004 lee 2.187.820 y aciertan también las fechas de
  FER-001 y FER-002. A cambio, **lee mal dos cantidades**. En HOR-017 se ve por
  qué: sin normalizar, la página queda gris y con poco contraste, y el «3» de
  «M³ solicitados» se lee «8». Una cantidad mal leída cuesta más que un número
  de albarán.
- **B** empeora Feymaco: falla las fechas de FER-001 y FER-002 y los números de
  FER-002 y FER-003. Se descarta.
- Los números de RES-010 a RES-019 fallan igual en las tres pasadas: la IA lee
  el número largo con prefijo. No es cosa del preproceso.
- Con una sola pasada por opción el ruido es grande, pero el patrón coincide con
  lo que se ve en las imágenes: la normalización ayuda en papel gris y daña el
  trazo débil.

**Decisión propuesta: no cambiar ninguna variable en producción.** Ir a **C1**
en F-134, que conserva la normalización y saca el punto blanco del fondo para
que el trazo débil no pase a blanco. Criterio de aceptación: Feymaco como en A,
sin perder las cantidades de la referencia.

**Fallo del runner que se vio aquí:** con `--fases IA1`, `evals/runner.py` lanza
igualmente la valoración con IA real (`_corrida_valoracion_real`, sin mirar
`fases`). Eso alarga cada pasada en más de una hora y gasta llamadas que esta
prueba no necesita. Se arregla dentro de F-134, con su test.
