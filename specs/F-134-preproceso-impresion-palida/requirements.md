# F-134 · El preproceso deja de borrar la impresión pálida y el enderezado vuelve a funcionar con OpenCV 5 — requisitos

Rigor **estandar**. Servicios: **comun** (`ruesma_comun/imaging/preprocess.py`) y **sv2-api** (solo su
`requirements.txt` y el del manifiesto de build). Además, `evals/runner.py`, que no es un servicio. Prioridad 1.
Análisis de origen: `progress/analisis_preproceso_F-134.md`. Diseño, medida previa y decisiones D1–D5: `design.md`.

## Origen y decisión del humano (2026-12-11)

Administración avisa de que los albaranes de Feymaco salen con el número sin el primer dígito. La medida del §6 del
análisis descarta las opciones A (`PREPROCESO_ILUMINACION=false`: arregla Feymaco, pero HOR-017 y GEN-002 leen mal
una cantidad) y B (`PREPROCESO_IMAGEN=false`: empeora Feymaco). Decisión: **C1**, que conserva la normalización de la
iluminación. **C2** queda como plan B solo si C1 no pasa el criterio de aceptación. **D** queda fuera. En la misma
feature se arreglan el enderezado (roto con OpenCV 5) y el runner de evals (`--fases IA1` lanza igualmente la
valoración real).

**Atención (D1).** La medida en local de design §1 muestra que, en la página entera, el p90 tras la normalización ya
es 255. El trazo pálido no lo blanquea el estirado: lo aclara la normalización, porque su fondo estimado sale
oscurecido por la tinta y la marca de agua de alrededor. Por eso los requisitos A describen la **C1 completa**, que
recomienda D1: estimar el fondo sin la tinta y sacar de él el punto blanco.

## Definiciones

- **Realce**: `_realzar_gris(gris, iluminacion=True, denoise=False, deskew=False)`, salvo que el requisito diga otra
  cosa. **Contraste** de un trazo: nivel medio del papel que lo rodea menos nivel medio del trazo, medido igual en
  la entrada y en la salida (design §4).
- **Margen del papel**: `_ESTIRA_MARGEN_FONDO`, constante en niveles de gris (entre 2 y 10; design §3).
- Todas las imágenes de los tests son **sintéticas**, generadas con numpy y semilla fija. Ningún test lee un PDF de
  `evals/inputs/`, que no está versionado.

## A. Impresión pálida: C1 (comun)

R1. El sistema debe estimar el fondo de la página (`_estimar_fondo`) sin que la tinta lo oscurezca: en el papel de
una página con bloques de texto oscuro denso (trazos de hasta 6 px), el fondo estimado a ≤ 15 px del texto no
debe quedar más de 5 niveles por debajo del nivel real del papel. Por encima puede quedar: la dilatación recoge el
grano claro y la mediana de R4 lo compensa. (capa: unit)

R2. CUANDO un trazo pálido (entre 30 y 60 niveles más oscuro que su papel) está en una ventana de papel blanco
rodeada de una zona más oscura y ancha (marca de agua), el realce debe conservar al menos el 75 % del contraste
original del trazo, y el trazo debe quedar a 20 niveles o más por debajo del blanco. (capa: unit)

R3. CUANDO un trazo pálido está aislado en papel blanco, el realce no debe dejarle menos contraste que en la
entrada. (capa: unit)

R4. El estirado debe tomar el punto blanco del nivel del papel, medido como la mediana de la página normalizada,
menos el margen del papel, y no de un percentil fijo de la página. Un calco residual o un grano a ≤ margen del
papel debe salir blanco: nivel medio ≥ 250 y contraste ≤ 3 niveles. (capa: unit)

R5. CUANDO la página es papel plano con texto oscuro, el papel debe salir blanco (mediana 255, percentil 5 ≥ 245) y
el texto oscuro, negro (nivel medio ≤ 40). (capa: unit)

R6. CUANDO el papel es gris y con un degradado de iluminación de al menos 40 niveles de lado a lado (como HOR-017),
y la página trae al menos un 3 % de tinta oscura, el realce debe seguir aplanándolo: percentil 5 del papel ≥ 245 y
tinta ≤ 80. (capa: unit)

R7. SI la página casi no tiene tinta (menos del 1 %), ENTONCES el estirado no debe oscurecer el papel: su mediana
debe seguir ≥ 250. La guarda de rango mínimo baja el punto negro y nunca sube el blanco por encima del papel.
(capa: unit)

R8. SI la tinta ocupa la mayor parte de la página, ENTONCES el punto blanco no debe bajar de 200 y la tinta debe
seguir oscura (nivel medio ≤ 80). (capa: unit)

R9. CUANDO `iluminacion` es False, el realce no debe normalizar ni estirar, igual que hoy:
`PREPROCESO_ILUMINACION=false` sigue siendo la vuelta atrás sin redespliegue. (capa: unit)

R10. Las tres funciones públicas (`preparar_adjuntos_para_ia`, `preparar_para_ia`, `preparar_imagen_para_ia`)
deben conservar su firma y sus valores por defecto. sv2 no cambia ninguna `PREPROCESO_*` ni su defecto. (capa: unit)

## B. Enderezado con OpenCV 5 (comun y sv2)

R11. CUANDO una página trae al menos 5 líneas casi horizontales inclinadas un ángulo entre 0,4° y 7° (se prueban
+2° y −2°), `_enderezar` debe girarla de modo que el ángulo mediano de sus líneas, medido de nuevo sobre la salida,
quede por debajo de 0,4°, sin registrar el aviso «deskew fallo». (capa: unit)

R12. La lectura de lo que devuelve `cv2.HoughLinesP` debe aceptar las dos formas: `(N, 1, 4)` de OpenCV 4 y
`(N, 4)` de OpenCV 5. (capa: unit)

R13. CUANDO la página está recta, o trae menos de 5 líneas, `_enderezar` debe devolverla sin cambios y sin aviso de
fallo. (capa: unit)

R14. Los tres `requirements.txt` que instalan OpenCV para este código (`services/albaranes-api/`,
`infra/manifests/sv2/`, con el que se construye la imagen, y `evals/`) deben declarar
`opencv-python-headless>=4.9,<6`. (capa: unit)

## C. Runner de evals

R15. CUANDO las fases pedidas no incluyen IA3, IA4 ni E2E (por ejemplo, `--fases IA1`), el runner no debe invocar
la valoración real: ni sv5, ni el build de sv6. Además, devuelve solo las fases de sv2. (capa: unit)

R16. CUANDO las fases pedidas no incluyen IA3, IA4 ni E2E, el runner no debe exigir la clave del proveedor de
valoración. Solo exige las de los proveedores de IA1 e IA2 que va a invocar. (capa: unit)

R17. CUANDO las fases pedidas incluyen IA3, IA4 o E2E, o no se piden fases (pasada completa), el runner debe
comportarse igual que hoy: los tests de F-084 R19 y R20 siguen pasando sin cambios. (capa: unit)

R18. CUANDO se ejecuta por la línea de órdenes con `--con-llm --fases IA1`, el informe debe traer `FASES: IA1` y
sv5 no debe recibir ningún trabajo. (capa: unit)

## D. Plan B: C2 (solo si C1 no pasa el criterio y el humano lo pide, D4)

R19. DONDE C2 esté activa, CUANDO una página tenga trazo débil (criterio de detección de design §6), el sistema
debe aplicar CLAHE sobre el canal en lugar de normalización más estirado, solo en esa página. (capa: unit)

R20. DONDE C2 esté activa, una página sin trazo débil debe seguir el camino de C1 sin ningún cambio: misma salida,
píxel a píxel. (capa: unit)

## E. Criterio de aceptación (MANUAL, lo ejecuta el humano; no es un requisito EARS ni lleva test)

Evals de IA1 con Gemini `gemini-4-argon`, el mismo día y en el mismo entorno, sin ninguna `PREPROCESO_*` definida
(como en producción). Se hacen dos pasadas de referencia con el código de `dev` sin F-134 (R1, R2) y dos con la rama
(V1, V2). Los comandos y el formato de la comparativa están en design §7. C1 se acepta si cumple **las tres**
condiciones:

- **E1. Feymaco.** FER-001, FER-002, FER-003 y FER-004 aciertan el número y la fecha en V1 **y** en V2.
- **E2. Sin regresiones en las líneas.** Ningún campo `cantidad`, `precio_unitario` o `importe` que esté bien en
  R1 **y** en R2 puede salir mal en la rama. Si sale mal en una sola de las dos pasadas de la rama, desempata una
  tercera (V3) solo con esos casos (`--casos`): si V3 acierta, es ruido; si falla, es regresión. Si sale mal en V1
  y en V2, es regresión sin desempate.
- **E3. Verdes.** La media de verdes de IA1 de V1 y V2 debe ser ≥ que la de R1 y R2 (tolerancia: D3).

**Ruido.** La comparativa de R1 con R2 (casos que cambian de veredicto y campos que cambian de acierto con el mismo
código) es la medida del ruido. Se anota junto al veredicto y no cambia los umbrales de E1–E3.

Si C1 falla E1, E2 o E3: PARAR, informe al humano y C2 solo con su OK (D4).

## Fuera de alcance

- Los números largos con prefijo de RES-010 a RES-019, que fallan igual en todas las pasadas.
- La copia suelta `PycharmProjects/albaranes-comun`, anterior al monorepo y sin git.
- Corregir en Sigrid los albaranes de Feymaco registrados con el número recortado: lo hace Administración.
- La opción D (mandar la imagen original y la realzada) y la C3 (gamma), descartada en el análisis.
- Dar de alta `ruesma_comun/imaging/**` como ruta sensible de evals: cambiaría una puerta (design §8, observación).
