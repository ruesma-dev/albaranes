<!-- progress/spec_F-134.md -->
# F-134 · Informe del spec-author

2026-12-11. Rama `feature/F-134-deskew-opencv5`, sacada de `dev` `16252198`. Spec en
`specs/F-134-preproceso-impresion-palida/`: requirements de 131 líneas, design de 240 y tasks de 15 tareas.
Estado: `spec_ready`. No se ha llamado a ninguna IA ni a Azure. Las medidas se hicieron en local sobre los PDF de
`evals/inputs/`, y sus scripts quedaron en el scratchpad de la sesión, fuera del repositorio.

## Qué cubre

- **A, impresión pálida (C1)**: R1–R10, en comun. Tests sintéticos: el trazo pálido sobrevive, y el calco y el papel
  quedan blancos. Se conservan la normalización, la API pública y las `PREPROCESO_*`.
- **B, enderezado con OpenCV 5**: R11–R14. `lineas.reshape(-1, 4)`, un test con página inclinada ±2° que mide el
  ángulo residual, y el tope `<6` en **tres** `requirements.txt`. El que llega a la imagen es
  `infra/manifests/sv2/requirements.txt`: `build_images.ps1` lo copia encima del del servicio.
- **C, runner**: R15–R18. Con `--fases IA1` no se lanza la valoración ni se pide la clave de valoración.
- **D, plan B C2**: R19–R20 y T11–T13, solo con D4 y el OK del humano.
- **E, criterio de aceptación**: lo mide el humano. Dos pasadas de referencia en `dev` y dos de la rama, el mismo día.
  - E1: Feymaco, número y fecha bien en las dos pasadas de la rama.
  - E2: ninguna cantidad, precio o importe que la referencia lea bien en sus dos pasadas puede salir mal en la rama.
    Si falla en una sola pasada, desempata una tercera, solo con esos casos.
  - E3: la media de verdes de la rama no puede bajar de la media de la referencia.

  Con el mismo código, la diferencia entre las dos pasadas de referencia es la medida del ruido.

## Hallazgo que cambia lo aprobado (D1)

El análisis atribuía el borrado al estirado («el trazo débil queda más claro que el p90»). Medido sobre la página
entera tras la normalización, el p90 es 255 en FER-001, FER-002, FER-004, GRA-001 y HOR-017, así que el estirado no
satura nada. El culpable es el **fondo estimado**: el desenfoque de σ = 25 lo oscurecen la tinta densa y la marca de
agua (205 frente a un papel de 249 en la zona del número de FER-002). Al dividir, el trazo pálido sube hacia el blanco.

Contraste trazo–papel en la zona que se pierde, en niveles de gris:

| Variante | Contraste |
|---|---|
| Original | 59 |
| `dev` hoy | 39 |
| C1 literal (solo el punto blanco) | **27**, peor que hoy |
| C1 completa (fondo estimado sin tinta y punto blanco desde el papel) | **78** |
| CLAHE (C2) | 88 |

Con C1 completa, el papel gris de HOR-017 se sigue aplanando. A cambio, se conservan más marcas débiles, también el
calco: es lo que tienen que juzgar las evals.

## Decisiones abiertas para el humano (design §10)

- **D1**: qué es C1. Recomendado: (a) C1 completa.
- **D2**: fusionar en `dev` solo T1 (el arreglo del runner) antes de las pasadas de referencia. Si no, la referencia
  lanzaría la valoración.
- **D3**: tolerancia de E3. Recomendado: (a) literal.
- **D4**: si C1 no pasa, PARAR antes de C2.
- **D5**: corregir `azure-apps/albaranes.md` §13. Dice que `PREPROCESO_DESKEW` se despliega a `false`, y el análisis
  comprobó que en producción no hay ninguna `PREPROCESO_*`.

## Para el líder

- **Desajuste de nombres.** `harness/tamano.py` deduce la carpeta de la spec del slug de la rama
  (`F-134-deskew-opencv5`), que no coincide con `F-134-preproceso-impresion-palida`. Mientras siga así, la puerta de
  tamaño no mide esta spec. Es la única feature con el desajuste. He respetado los dos nombres que se me dieron.
  Antes de implementar, hay que renombrar la rama (y su `branch` en `features.json`) o la carpeta.
- **Despliegue.** `ruesma_comun.imaging` solo lo usa sv2: `partes` tiene su propio conversor. Despliegue: comun ⇒
  sv2, con `.\infra\deploy.ps1 -Only sv2`, después de las evals.
- **Observación fuera de alcance.** `ruesma_comun/imaging/**` no es ruta sensible de evals. Darlo de alta cambia una
  puerta, así que sería otra feature con rigor `critico`.
- **Latente, cubierto por R7.** Una página casi en blanco con papel ruidoso sale hoy con el papel en gris oscuro
  (mediana entre 42 y 63), por la guarda `p_hi = max(p_hi, p_lo + 60)`.
