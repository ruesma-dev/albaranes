<!-- progress/current.md -->
# Trabajo en curso

> El `current.md` de `dev` quedó vacío en el merge de F-141 (`bac36903`). Esta rama parte de ese vacío y deja
> solo la entrada viva; lo anterior está en el historial de git (`git show bac36903^1:progress/current.md`).

**F-133 · `in_progress` (2026-12-17), review principal APROBADA** (`progress/review_F-133.md`). Rama
`feature/F-133-sin-contrato-lineas-a-sigrid`, worktree `../albaranes-F-133`, informe `progress/impl_F-133.md`.

- Hecho: T0–T10, T12, T17–T22 y **T8** (R28/R29 con la regla de F-143, ya en `dev`; merge de `dev` en `23dacd7a`).
  La S12 (incremento por LER) va en **`UD`** con los contenedores como cantidad (humano 2026-12-16, `6bd1c508`).
  H1 de la review hecho (`b60fa7e4`).
- **Evals de pago en curso** (las lanzó el coordinador; mientras duran existe la junction `evals\inputs`, que tumba
  `test_f048_r38` de sv1 en `init.sh`: no tocarla). Resultado ⇒ `progress/evals_F-133.md`.
- Pendiente:
  - **T11 (mutación)**, tras las evals: `python -m harness.mutacion --feature F-133` ⇒ `progress/mutacion_F-133.md`;
    con su análisis, completar «Evidencias» de `impl_F-133.md`.
  - **T13 (MANUAL, líder + humano, local con Azurite)**: `infra/docs/levantar-pipeline-local.md`; un albarán sin
    contrato y sin importes, un hormigón y un residuo sin contrato y una partida `02.14` en una obra con `02.14n`
    (verificación en `tasks.md` T13).
  - **T14 (MANUAL, humano)**: desde `infra/`, uno a uno: `.\deploy.ps1 -Only sv5`, `.\check_deploy.ps1`; luego
    `.\deploy.ps1 -Only sv6`, `-Only sv3` y `-Only sv4`, cada uno con `.\check_deploy.ps1`. Vuelta atrás: las
    imágenes anteriores en orden inverso.
  - **T15 (MANUAL, humano, producción)**: en la ficha de `70fe966a-…` y `25113baf-…`, «Valorar ahora» sin contrato;
    esperado: una fila por blanca en «Líneas a Sigrid». Resultado, aquí.
  - **T16**: `bash harness/init.sh` en verde al cerrar (el último, 2026-12-17, verde: `impl_F-133.md` §7).
  - azure-apps: commit `9847547` local, sin push (`git -C ..\azure-apps pull` y después `push`, lo hace el humano).
