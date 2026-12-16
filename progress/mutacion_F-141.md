<!-- progress/mutacion_F-141.md -->
# F-141 · Campaña de mutación

Generado por `python -m harness.mutacion --feature F-141 --workers 4` el 2026-12-16 22:48.

## Alcance

Origen del diff: **rama** (`573a3e1a7d888d347251503e187df6ce25196394` .. `feature/F-141-traer-lineas-contrato`).

| Fichero | Líneas en alcance | Mutantes generados |
|---|---|---|
| `services/albaran-valoracion-api/infrastructure/database/sqlalchemy_valuation_context_repository.py` | 74 | 4 |
| `services/albaranes-comun/ruesma_comun/__init__.py` | 1 | 0 — sin mutantes |
| `services/albaranes-comun/ruesma_comun/contratos/__init__.py` | 8 | 0 — sin mutantes |
| `services/albaranes-comun/ruesma_comun/contratos/del_documento.py` | 56 | 6 |
| `services/albaranes-front/domain/models/review_models.py` | 31 | 2 |
| `services/albaranes-front/domain/services/lineas_contrato.py` | 109 | 29 |
| `services/albaranes-front/infrastructure/database/orm_models.py` | 33 | 7 |
| `services/albaranes-front/infrastructure/database/review_repository.py` | 285 | 30 |
| `services/albaranes-front/interface_adapters/web/app.py` | 9 | 1 |
| `services/albaranes-persistencia/application/services/contrato_enrichment_service.py` | 21 | 2 |
| `services/albaranes-persistencia/domain/ports/contrato_merge_repository_port.py` | 12 | 1 |
| `services/albaranes-persistencia/domain/services/unificacion_contratos.py` | 226 | 63 |
| `services/albaranes-persistencia/infrastructure/database/orm_contrato_models.py` | 39 | 7 |
| `services/albaranes-persistencia/infrastructure/database/schema_contribution.py` | 15 | 1 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py` | 378 | 57 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py` | 576 | 89 |
| **Total** | **1873** | **299** |

## Totales

| Métrica | Valor |
|---|---|
| Mutantes generados | 299 |
| Mutantes evaluados | 123 |
| Muertos | 85 |
| Supervivientes | 38 (todos medidos: sin mapa no se poda) |
| Timeouts | 0 |
| Indeterminados | 0 |
| Timeouts repasados en serie | 0: ningún mutante agotó el reloj |
| Sin veredicto (base rota) | 0 |
| Tiempo total | 5791.7 s |
| SHA de HEAD medido | `1e8489494591a5d545100cae3574aa1f37878357` |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_0/services/albaran-valoracion-api` | 57.3 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_0/services/albaranes-comun` | 191.0 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_0/services/albaranes-front` | 397.0 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_0/services/albaranes-persistencia` | 79.8 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_1/services/albaran-valoracion-api` | 57.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_1/services/albaranes-comun` | 162.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_1/services/albaranes-front` | 392.0 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_1/services/albaranes-persistencia` | 80.7 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_2/services/albaranes-comun` | 169.2 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_2/services/albaranes-front` | 381.1 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_2/services/albaranes-persistencia` | 73.5 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_3/services/albaranes-comun` | 177.4 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_3/services/albaranes-front` | 385.0 |
| Línea base (s) — `C:/Users/pgris/AppData/Local/Temp/mutacion_F-141_cznbfsg1/wk_3/services/albaranes-persistencia` | 77.2 |
| Media por mutante evaluado (s) | 47.1 |
| Timeout efectivo por mutante (s) | 795 — derivado de la línea base × 2.0 |
| Suelo configurado (s) | 120 |
| Workers | 4 |
| Un mutante por línea | sí — 299 generados → 204 candidatos, uno por línea |
| Muestreo | sí — 123 de 204 candidatos, semilla `20261030`, nivel `critico`; tope: 60 % de 204 candidatos, acotado a [100, 300] |
| Selección de tests | desactivada (por defecto): todo con la suite entera, como la 1.9.0 |
| SHA del mapa | n/d |
| Medición del mapa (s) | n/d |
| Tests en la suite | n/d |
| Tamaño medio del subconjunto | n/d |
| Revalidados con la suite entera | n/d |
| Subconjuntos descartados | n/d |
| Podados (sin ejecutar) | n/d |
| Tiempo ahorrado por la poda (s) — derivado: podados × línea base | n/d |
| Media por mutante juzgado con la suite entera (s) | 135.1 (123 mutantes) |

## Cómo se juzgó

- Cada mutante con la **suite entera**, como en la 1.9.0: la selección de tests está apagada por defecto (en la suite del propio arnés costó más de lo que ahorró). Se enciende con `--con-seleccion` en la orden o con `mutacion.seleccion_de_tests: true` en `harness/rigor.local.json`; la orden manda sobre la clave.


## Cierre del implementer (pasada de campaña, 2026-12-17)

- **38 supervivientes, 0 timeouts.** Cada uno se reprodujo a mano antes de tocar nada
  (`scratchpad/mutar.py`: el mutante en el árbol, la suite ENTERA de su servicio sin el test nuevo, y
  restaurado): los 38 sobreviven de verdad (sv3 1686, sv4 2602, sv5 154 y comun 1496 passed).
- **37 muertos con tests nuevos**, sin tocar código de producción (RM6: no se quitó ninguna guarda):
  `services/albaranes-persistencia/tests/test_f141_mutacion.py` (23 tests), `services/albaranes-front/tests/test_f141_mutacion.py`
  (9), uno en `albaran-valoracion-api/tests/test_f141_contexto.py` y uno en
  `albaranes-comun/tests/test_f141_del_documento.py`. Con cada mutante aplicado, su test nuevo sale
  con código 1 (cifras en cada análisis).
- **1 equivalente** (el 28, `sys.path.insert(0 → 1)`), con demostración ejecutable. En nivel
  `critico` necesita la **aceptación escrita del humano**.
- No se relanzó la campaña con `--incremental`: la reproducción a mano ya corrió cada superviviente
  contra la suite entera y contra su test nuevo.

## Supervivientes

Cada superviviente es una línea que ningún test comprueba de verdad, o una mutación equivalente. Distinguirlo es trabajo del implementer: ningún análisis puede quedarse sin completar al cerrar la feature.

### 1. `services/albaran-valoracion-api/infrastructure/database/sqlalchemy_valuation_context_repository.py:326` [veracidad]

- Original: `if contrato_id is None:`
- Mutado:   `if not contrato_id:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los ids solo valen `None` (no hay) o un entero; el mutante trata el 0 como «no hay». Ningún test usaba un contrato con id 0. En sv5 caería al respaldo por CIF y obra y elegiría otro contrato.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`154 passed, 1 deselected in 26.38s`); con el test nuevo, código 1 (`1 failed in 3.95s`).
> Decisión: **Muerto con test nuevo** (`services/albaran-valoracion-api/tests/test_f141_contexto.py`): `test_f141_r21_el_contrato_del_documento_con_id_0_no_cae_al_respaldo`.

### 2. `services/albaranes-comun/ruesma_comun/contratos/del_documento.py:56` [veracidad]

- Original: `return None if valor is None else int(valor)`
- Mutado:   `return None if not valor else int(valor)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los ids solo valen `None` (no hay) o un entero; el mutante trata el 0 como «no hay». Ningún test usaba un contrato con id 0. En comun, `contrato_del_documento` devolvería `None` con el contrato 0.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1496 passed, 5 skipped, 1 deselected in 126.36s`); con el test nuevo, código 1 (`1 failed in 2.19s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-comun/tests/test_f141_del_documento.py`): `test_f141_r10_un_contrato_con_id_0_tambien_es_del_documento`.

### 3. `services/albaranes-front/domain/models/review_models.py:1754` [booleano]

- Original: `contrato_cambiado: bool = False`
- Mutado:   `contrato_cambiado: bool = True`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Todos los tests construían la conciliación pasando `contrato_cambiado`; ninguno miraba el valor por defecto (sin datos, no se avisa: R32).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 299.84s`); con el test nuevo, código 1 (`1 failed, 8 passed in 2.61s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_r32_sin_datos_la_fila_no_avisa_de_contrato_cambiado`.

### 4. `services/albaranes-front/domain/services/lineas_contrato.py:38` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Nadie intentaba modificar una `Pedida`; la inmutabilidad es parte del contrato del valor (se usa como dato de validación de R19).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 319.68s`); con el test nuevo, código 1 (`1 failed, 8 passed in 2.76s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_r19_la_linea_pedida_es_inmutable`.

### 5. `services/albaranes-front/domain/services/lineas_contrato.py:75` [veracidad]

- Original: `return "" if valor is None else str(valor).strip()`
- Mutado:   `return "" if not valor else str(valor).strip()`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `_texto` solo recibía cadenas o `None`; con un 0 el mutante lo pinta vacío.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 441.10s`); con el test nuevo, código 1 (`1 failed, 8 passed in 2.28s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_r14_un_valor_0_se_pinta_como_texto`.

### 6. `services/albaranes-front/infrastructure/database/orm_models.py:160` [booleano]

- Original: `nullable=True,`
- Mutado:   `nullable=False,`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: En SQLite el ORM de sv4 solo crea la tabla en los tests, y ninguno insertaba un contrato sin `document_id` por el ORM (el modo local los crea así).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 289.78s`); con el test nuevo, código 1 (`5 failed, 4 passed in 2.85s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_orm_de_sv4_igual_que_el_ddl_de_sv3 y test_f141_r1_local_sin_ninguno_de_su_identidad_crea_el_contrato_sin_documento`.

### 7. `services/albaranes-front/infrastructure/database/orm_models.py:218` [entero]

- Original: `baja_en_sigrid_utc: Mapped[str | None] = mapped_column(String(64))`
- Mutado:   `baja_en_sigrid_utc: Mapped[str | None] = mapped_column(String(65))`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: SQLite ignora la longitud de `VARCHAR`; ningún test comparaba el tipo con el DDL de sv3 (`baja_en_sigrid_utc VARCHAR(64)`, design §2).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 268.86s`); con el test nuevo, código 1 (`1 failed, 8 passed in 2.05s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_orm_de_sv4_igual_que_el_ddl_de_sv3`.

### 8. `services/albaranes-front/infrastructure/database/review_repository.py:1196` [veracidad]

- Original: `if _contrato_sel is None`
- Mutado:   `if not _contrato_sel`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los ids solo valen `None` (no hay) o un entero; el mutante trata el 0 como «no hay». Ningún test usaba un contrato con id 0. En la ficha, el contrato 0 del documento no ofrecería líneas (R12).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 253.62s`); con el test nuevo, código 1 (`1 failed, 8 passed in 2.15s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_r12_el_contrato_del_documento_con_id_0_ofrece_sus_lineas`.

### 9. `services/albaranes-front/infrastructure/database/review_repository.py:4428` [veracidad]

- Original: `if existente is not None:`
- Mutado:   `if existente:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los ids solo valen `None` (no hay) o un entero; el mutante trata el 0 como «no hay». Ningún test usaba un contrato con id 0. En el modo local, el contrato 0 de la identidad no se vincularía: se crearía otro.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 337.03s`); con el test nuevo, código 1 (`1 failed, 8 passed in 2.11s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_r1_local_vincula_el_de_su_identidad_aunque_su_id_sea_0`.

### 10. `services/albaranes-front/infrastructure/database/review_repository.py:4516` [comparacion]

- Original: `return None if encontrado is None else int(encontrado)`
- Mutado:   `return None if encontrado is not None else int(encontrado)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: El camino por identidad (contrato sin `sigrid_ide`) del modo local no lo recorría ningún test: con el mutante, encontrado ⇒ `None` (duplica) y no encontrado ⇒ `int(None)`.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 638.41s`); con el test nuevo, código 1 (`3 failed, 6 passed in 7.40s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_r1_local_sin_sigrid_ide_vincula_el_de_su_identidad y test_f141_r1_local_sin_ninguno_de_su_identidad_crea_el_contrato_sin_documento`.

### 11. `services/albaranes-front/infrastructure/database/review_repository.py:5805` [ternario]

- Original: `).all() if _ids_doc else []`
- Mutado:   `).all() if not _ids_doc else []`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Con el mutante, el documento con contratos cae al respaldo por código; los tests tenían un solo contrato con PDF por código, así que el respaldo daba el mismo.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`2602 passed in 666.82s`); con el test nuevo, código 1 (`1 failed, 8 passed in 5.65s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-front/tests/test_f141_mutacion.py`): `test_f141_r10_el_pdf_es_el_del_contrato_del_documento`.

### 12. `services/albaranes-persistencia/domain/services/unificacion_contratos.py:40` [booleano]

- Original: `@dataclass(frozen=True)`
- Mutado:   `@dataclass(frozen=False)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Nadie intentaba modificar una `Cabecera` del plan.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 40.35s`); con el test nuevo, código 1 (`1 failed, 22 passed in 8.10s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_los_datos_del_plan_son_inmutables (Cabecera, Linea, Huerfano)`.

### 13. `services/albaranes-persistencia/domain/services/unificacion_contratos.py:95` [logico]

- Original: `or self.cabeceras_sin_documento or self.remapeo`
- Mutado:   `or self.cabeceras_sin_documento and self.remapeo`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los planes de los tests nunca tenían solo `cabeceras_sin_documento` o solo `remapeo`: siempre venían con otros cambios que ya hacían el plan no vacío.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 39.10s`); con el test nuevo, código 1 (`2 failed, 21 passed in 7.09s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r30_un_solo_cambio_basta_para_que_el_plan_no_este_vacio`.

### 14. `services/albaranes-persistencia/domain/services/unificacion_contratos.py:96` [logico]

- Original: `or self.lineas_a_borrar or self.lineas_a_mover)`
- Mutado:   `or self.lineas_a_borrar and self.lineas_a_mover)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 13, con `lineas_a_borrar` y `lineas_a_mover`.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 42.15s`); con el test nuevo, código 1 (`2 failed, 21 passed in 7.83s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r30_un_solo_cambio_basta_para_que_el_plan_no_este_vacio`.

### 15. `services/albaranes-persistencia/domain/services/unificacion_contratos.py:102` [logico]

- Original: `(c.cif_proveedor or "").strip().upper(),`
- Mutado:   `(c.cif_proveedor and "").strip().upper(),`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los tests de identidad variaban código u obra, o el CIF solo en mayúsculas y espacios; ninguno tenía dos CIF distintos con el mismo código y obra (con el mutante, un solo grupo).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 38.55s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.91s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r25_mismo_codigo_y_obra_con_otro_cif_es_otro_contrato`.

### 16. `services/albaranes-persistencia/infrastructure/database/orm_contrato_models.py:176` [entero]

- Original: `String(64),`
- Mutado:   `String(65),`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: SQLite ignora la longitud; nadie comparaba la DDL de PostgreSQL de la tabla de vínculos con la de design §2.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 78.89s`); con el test nuevo, código 1 (`1 failed, 22 passed in 8.92s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_ddl_postgresql_de_la_tabla_de_vinculos`.

### 17. `services/albaranes-persistencia/infrastructure/database/orm_contrato_models.py:183` [booleano]

- Original: `nullable=False,`
- Mutado:   `nullable=True,`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `contrato_id` está en la clave primaria: en PostgreSQL el `NOT NULL` lo impone igual la PK, así que el comportamiento no cambia; pero la DDL emitida sí (sin `NOT NULL`), y la DDL es el contrato de sv3 con sv4 y el script.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 51.41s`); con el test nuevo, código 1 (`1 failed, 22 passed in 11.74s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_ddl_postgresql_de_la_tabla_de_vinculos`.

### 18. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1285` [veracidad]

- Original: `if contrato_id is None:`
- Mutado:   `if not contrato_id:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los ids solo valen `None` (no hay) o un entero; el mutante trata el 0 como «no hay». Ningún test usaba un contrato con id 0. `has_selected_contrato_with_lines` diría que no hay contrato.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 52.64s`); con el test nuevo, código 1 (`1 failed, 22 passed in 12.85s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r10_el_contrato_del_documento_con_id_0_cuenta`.

### 19. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1373` [entero]

- Original: `creados = actualizados = solo_vinculo = fallidos = 0`
- Mutado:   `creados = actualizados = solo_vinculo = fallidos = 1`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los contadores de `upsert_contratos` solo van al log de resumen, y ningún test lo leía.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 63.26s`); con el test nuevo, código 1 (`1 failed, 22 passed in 9.59s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_upsert_contratos_resume_en_el_log_lo_que_hizo`.

### 20. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1406` [entero]

- Original: `solo_vinculo += 1`
- Mutado:   `solo_vinculo += 2`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 19 (`solo_vinculo`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 35.38s`); con el test nuevo, código 1 (`1 failed, 22 passed in 10.13s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_upsert_contratos_resume_en_el_log_lo_que_hizo`.

### 21. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1416` [veracidad]

- Original: `if line_ide is None:`
- Mutado:   `if not line_ide:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Ninguna línea de los tests tenía `sigrid_ide` 0: el mutante la saltaría como si no tuviera identidad (R5 solo salta `None`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 33.93s`); con el test nuevo, código 1 (`1 failed, 22 passed in 6.53s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_upsert_contratos_resume_en_el_log_lo_que_hizo`.

### 22. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1431` [entero]

- Original: `lineas_fallidas += 1`
- Mutado:   `lineas_fallidas += 2`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 19 (`lineas_fallidas`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 32.89s`); con el test nuevo, código 1 (`1 failed, 22 passed in 5.88s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_upsert_contratos_resume_en_el_log_lo_que_hizo`.

### 23. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1439` [aritmetico]

- Original: `lineas_ok += 1`
- Mutado:   `lineas_ok -= 1`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 19 (`lineas_ok`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 35.02s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.55s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_upsert_contratos_resume_en_el_log_lo_que_hizo`.

### 24. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1441` [aritmetico]

- Original: `lineas_baja += self._marcar_bajas(`
- Mutado:   `lineas_baja -= self._marcar_bajas(`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 19 (`lineas_de_baja`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 35.29s`); con el test nuevo, código 1 (`1 failed, 22 passed in 8.10s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_upsert_contratos_resume_en_el_log_lo_que_hizo`.

### 25. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1692` [veracidad]

- Original: `if contrato_id is None:`
- Mutado:   `if not contrato_id:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los ids solo valen `None` (no hay) o un entero; el mutante trata el 0 como «no hay». Ningún test usaba un contrato con id 0. Las rutas del PDF no se guardarían en el contrato 0.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 35.63s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.35s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r10_el_contrato_del_documento_con_id_0_cuenta`.

### 26. `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1696` [entero]

- Original: `document_id, codigo_contrato, columnas[0],`
- Mutado:   `document_id, codigo_contrato, columnas[1],`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Solo cambia el aviso del log (la columna que no se guarda); nadie lo leía.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 32.99s`); con el test nuevo, código 1 (`1 failed, 22 passed in 6.52s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_rutas_sin_contrato_del_documento_avisan_con_la_columna`.

### 27. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:46` [comparacion]

- Original: `if __package__ in (None, ""):`
- Mutado:   `if __package__ not in (None, ""):`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los tests importan el script como módulo (`scripts.…`), así que nunca pasaban por el arranque como fichero, que es como lo lanzan T17 y T20.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 36.36s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.17s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_el_script_se_lanza_como_orden_desde_la_raiz`.

### 28. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:48` [entero]

- Original: `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`
- Mutado:   `sys.path.insert(1, str(Path(__file__).resolve().parents[1]))`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: es **equivalente**. Al lanzar el script como fichero, `sys.path[0]` es
> `scripts/`, y en esa carpeta no hay ningún `domain`, `infrastructure` ni nada que tape a sv3
> (`ls scripts/`: solo `__init__.py` y scripts `diagnose_*`, `extraer_*`, `medir_*`, `trace_*`,
> `verificar_*`). Insertar la raíz de sv3 en la posición 0 o en la 1 la deja igualmente delante de
> todo el `PYTHONPATH` y del `site-packages`, que es lo único que podría traer otro `domain`.
> Demostración ejecutable: `python scratchpad/demo_28.py` lanza el script como orden desde fuera del
> repo con `PYTHONPATH` = sv4 (que tiene su propio paquete `domain`) + comun, original y mutado:
> los dos salen con código 0 y cargan `domain` de `services/albaranes-persistencia/domain`.
> ```
> original: --help código 0; domain = …\services\albaranes-persistencia\domain
> mutado: --help código 0; domain = …\services\albaranes-persistencia\domain
> ```
> Reproducido a mano también con la suite: sv3 entera en verde (1686 passed) y
> `tests/test_f141_mutacion.py` en verde (23 passed, incluido el arranque como fichero).
> Decisión: **mutante equivalente**; necesita la aceptación escrita del humano (nivel `critico`).

### 29. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:317` [entero]

- Original: `raise ControlFallido(f"(2) filas con otro ctrpro: {otro_ctrpro[:20]}")`
- Mutado:   `raise ControlFallido(f"(2) filas con otro ctrpro: {otro_ctrpro[:21]}")`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: El mensaje del control (2) solo se probaba con menos de 20 filas.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 40.22s`); con el test nuevo, código 1 (`1 failed, 22 passed in 8.07s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r29_el_control_2_lista_como_mucho_20_filas`.

### 30. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:320` [veracidad]

- Original: `if c.document_id is not None} - vinculos)`
- Mutado:   `if c.document_id} - vinculos)`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Los `document_id` de los tests nunca eran cadena vacía; el control (3) exige vínculo a todo `document_id` no nulo.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 38.77s`); con el test nuevo, código 1 (`1 failed, 22 passed in 6.79s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r29_el_control_3_mira_todo_document_id_no_nulo`.

### 31. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:336` [entero]

- Original: `f"perdidos: {perdidos[:20]}")`
- Mutado:   `f"perdidos: {perdidos[:21]}")`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 29, en el control (5).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 35.41s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.33s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r29_el_control_5_lista_como_mucho_20_vinculos`.

### 32. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:386` [negacion]

- Original: `if aplicar:`
- Mutado:   `if not aplicar:`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: La rama del plan vacío solo se probaba con `--aplicar` sobre lo ya unificado y con los índices ya creados: confirmar o deshacer daba lo mismo.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 38.23s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.26s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_r30_sobre_lo_unificado_solo_aplicar_confirma_los_indices`.

### 33. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:460` [entero]

- Original: `return 1`
- Mutado:   `return 2`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Nadie lanzaba `--restaurar` sin respaldo.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 37.09s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.24s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_restaurar_sin_respaldo_aborta_con_codigo_1`.

### 34. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:529` [logico]

- Original: `host=os.environ["PG_HOST"], port=int(os.environ.get("PG_PORT") or 5432),`
- Mutado:   `host=os.environ["PG_HOST"], port=int(os.environ.get("PG_PORT") and 5432),`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: `_motor_desde_entorno` no se probaba (los tests pasan su propio motor).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 35.31s`); con el test nuevo, código 1 (`1 failed, 22 passed in 7.64s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_motor_desde_entorno_con_los_valores_por_defecto`.

### 35. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:530` [logico]

- Original: `database=os.environ.get("PG_DB") or "albaranes",`
- Mutado:   `database=os.environ.get("PG_DB") and "albaranes",`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 34 (`PG_DB`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 38.81s`); con el test nuevo, código 1 (`1 failed, 22 passed in 8.42s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_motor_desde_entorno_con_los_valores_por_defecto`.

### 36. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:531` [logico]

- Original: `query={"sslmode": os.environ.get("PG_SSLMODE") or "require"},`
- Mutado:   `query={"sslmode": os.environ.get("PG_SSLMODE") and "require"},`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Igual que el 34 (`PG_SSLMODE`, que por defecto es `require`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 40.23s`); con el test nuevo, código 1 (`1 failed, 22 passed in 9.11s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_motor_desde_entorno_con_los_valores_por_defecto`.

### 37. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:538` [entero]

- Original: `parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])`
- Mutado:   `parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Nadie miraba la ayuda (`--help`).
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 56.98s`); con el test nuevo, código 1 (`1 failed, 22 passed in 12.18s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_main_help_describe_el_script`.

### 38. `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:557` [entero]

- Original: `return 2`
- Mutado:   `return 3`
- Juicio: MEDIDO

#### Análisis

> Por qué ningún test lo caza: Nadie lanzaba el script sin las variables `PG_*`.
> Reproducido a mano (`scratchpad/mutar.py`, mutante aplicado en el árbol y restaurado): la suite entera del servicio sin el test nuevo sigue en verde (`1686 passed in 50.53s`); con el test nuevo, código 1 (`1 failed, 22 passed in 11.56s`).
> Decisión: **Muerto con test nuevo** (`services/albaranes-persistencia/tests/test_f141_mutacion.py`): `test_f141_main_sin_variables_de_entorno_no_conecta`.

## No muertos: código de salida

| Fichero:línea | Operador | Veredicto | Código |
|---|---|---|---|
| `services/albaran-valoracion-api/infrastructure/database/sqlalchemy_valuation_context_repository.py:326` | veracidad | superviviente | 0 |
| `services/albaranes-comun/ruesma_comun/contratos/del_documento.py:56` | veracidad | superviviente | 0 |
| `services/albaranes-front/domain/models/review_models.py:1754` | booleano | superviviente | 0 |
| `services/albaranes-front/domain/services/lineas_contrato.py:38` | booleano | superviviente | 0 |
| `services/albaranes-front/domain/services/lineas_contrato.py:75` | veracidad | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/orm_models.py:160` | booleano | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/orm_models.py:218` | entero | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/review_repository.py:1196` | veracidad | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/review_repository.py:4428` | veracidad | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/review_repository.py:4516` | comparacion | superviviente | 0 |
| `services/albaranes-front/infrastructure/database/review_repository.py:5805` | ternario | superviviente | 0 |
| `services/albaranes-persistencia/domain/services/unificacion_contratos.py:40` | booleano | superviviente | 0 |
| `services/albaranes-persistencia/domain/services/unificacion_contratos.py:95` | logico | superviviente | 0 |
| `services/albaranes-persistencia/domain/services/unificacion_contratos.py:96` | logico | superviviente | 0 |
| `services/albaranes-persistencia/domain/services/unificacion_contratos.py:102` | logico | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/orm_contrato_models.py:176` | entero | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/orm_contrato_models.py:183` | booleano | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1285` | veracidad | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1373` | entero | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1406` | entero | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1416` | veracidad | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1431` | entero | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1439` | aritmetico | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1441` | aritmetico | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1692` | veracidad | superviviente | 0 |
| `services/albaranes-persistencia/infrastructure/database/sqlalchemy_albaran_repository.py:1696` | entero | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:46` | comparacion | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:48` | entero | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:317` | entero | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:320` | veracidad | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:336` | entero | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:386` | negacion | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:460` | entero | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:529` | logico | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:530` | logico | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:531` | logico | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:538` | entero | superviviente | 0 |
| `services/albaranes-persistencia/scripts/unificar_contratos_f141.py:557` | entero | superviviente | 0 |

## Ficheros sin mutantes

Cada uno tiene líneas en alcance y el generador no ha sacado de ellas ni un mutante: la campaña no las ha juzgado. Declara por qué no hay nada que mutar (solo declaraciones, cadenas, imports) o qué test de la fase RED cubre el cambio. El reviewer hace la prueba de control (`generar_mutantes` sin exclusión de alcance) y ninguna declaración puede quedarse en `PENDIENTE` al cerrar la feature.

### `services/albaranes-comun/ruesma_comun/__init__.py` — 1 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: la única línea en alcance es la cadena de versión (`__version__ = "0.15.0"`), sin operadores. La cubre `tests/test_f117_equivalentes_partida.py` de comun (exige versión `>= (0, 14, 0)`) y el import de los consumidores.

### `services/albaranes-comun/ruesma_comun/contratos/__init__.py` — 8 líneas en alcance, 0 mutantes

#### Declaración

> Por qué no hay nada que mutar, o qué test lo cubre: solo imports y `__all__` (las exportaciones de `del_documento`). Lo cubre `test_f141_r10_se_exporta_desde_ruesma_comun_contratos` (comun, fase RED de T1).

