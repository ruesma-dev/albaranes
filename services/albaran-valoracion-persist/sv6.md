# albaranes-valuation-persistence-api (Servicio 6 / sv6)

> **Orquestador y persistencia de la valoración** — la pieza que cierra el ciclo.
> Recibe un `document_id`, llama al sv5 (motor IA), aplica un conjunto de
> **reglas deterministas** (revalidación de categoría de unidad, reconciliación
> de precios 1a/1b, matching de partida con creación de líneas derivadas,
> conversión de cantidades, cálculo de importe con descuento) y **persiste**
> el resultado en 3 tablas para que el frontend humano lo consulte.

---

## 1. ¿Qué hace exactamente?

`albaranes-valuation-persistence-api` es el **director de orquesta** del subsistema
de valoración. Su pipeline:

1. Si ya existe valoración para ese `document_id` y no se fuerza → la devuelve
   tal cual con `duplicate=true`.
2. Llama al **sv5** vía HTTP para obtener el envelope IA (matching albarán↔contrato
   + líneas sintéticas).
3. Si el envelope llega con `status="no_contract"` → persiste cabecera vacía
   con `review_required=true` y razón `no_contract_selected`.
4. Si llega `status="ok"` → ejecuta el **`ValuationBuilder`** que aplica reglas
   deterministas en **3 pasadas** (base → complementarias → sintéticas) garantizando
   que cuando una línea hereda algo de su padre, el padre ya está resuelto.
5. **Persiste atómicamente** en 3 tablas (DELETE + INSERT) y devuelve un
   resumen al llamante.

Adicionalmente expone un `GET /v1/valuation/{id}` para que el front pinte la
valoración completa con todo el detalle de scoring, partidas, conversión de
unidades y razones de revisión.

> Es un servicio **stateful por BBDD** (igual que sv3): PostgreSQL es la fuente
> de verdad de las valoraciones.

---

**F-141: la escritura única de la migración.** `albaran_line_valuations` es de
sv6, pero el script MANUAL de sv3 `scripts/unificar_contratos_f141.py` la
escribe UNA vez: remapea `matched_contrato_line_id` de cada fila casada a la
línea conservada con el mismo `ctrpro` (al unificar las copias de los contratos
en `albaran_contratos_merge` / `albaran_contrato_lines_merge` y vincularlas en
`albaran_documento_contratos`), sin tocar ninguna otra columna, y con
respaldo para `--restaurar`. sv6 no cambia de código.

## 2. Lugar dentro del ecosistema (cierre del ciclo)

```
   ┌──────────────────────────┐
   │ sv3 · persister          │   ─ POST /v1/valuation/run-async (fire-and-forget)
   │ sv4 · frontend (humano)  │   ─ POST /v1/valuation/{id}/re-run (síncrono)
   │                          │   ─ GET  /v1/valuation/{id} (lectura)
   └────────────┬─────────────┘
                │
                ▼
   ┌─────────────────────────────────────────────────────────────┐
   │  sv6 · albaranes-valuation-persistence-api                  │  ← ESTE SERVICIO
   │  (FastAPI + BackgroundTasks + SQLAlchemy)                   │
   │                                                             │
   │  ┌───────────────────────────────────────────────────────┐  │
   │  │ Pipeline run_valuation:                               │  │
   │  │   exists?force? → IA(sv5) →                           │  │
   │  │   no_contract? → builder(envelope, line_already_v)    │  │
   │  │     ├─ Pasada 1: líneas base                          │  │
   │  │     ├─ Pasada 2: complementarias declaradas           │  │
   │  │     └─ Pasada 3: sintéticas (M1-M7)                   │  │
   │  │   replace_valuation(header, lines)                    │  │
   │  └───────────────────────────────────────────────────────┘  │
   └────────────┬────────────────────────────────────────┬───────┘
                │ POST /v1/albaranes/value                │ INSERT/REPLACE
                ▼                                          ▼
   ┌─────────────────────────────┐             ┌──────────────────────────────┐
   │ sv5 · valuation-api (IA)    │             │ Postgres (BBDD compartida)   │
   │ (matching + sintéticas)     │             │  ├─ albaran_valuations       │
   └─────────────────────────────┘             │  ├─ albaran_line_valuations  │
                                                │  └─ contrato_lines_derived   │
                                                └──────────────────────────────┘
```

**El sv6 cierra el ciclo iniciado por sv1.** Lo que sale aquí (filas en
`albaran_valuations`) es lo que el frontend humano ve y aprueba/rechaza.

---

## 3. Arquitectura interna (Hexagonal / Clean)

```
albaranes-valuation-persistence-api/
├─ main.py                                                     # uvicorn.run(build_app(settings))
├─ config/
│  ├─ settings.py                                              # Pydantic-settings (sin validators cruzados)
│  ├─ logging_config.py                                        # RotatingFileHandler + consola
│  └─ unit_registry.yaml                                       # ⭐ 7 categorías de unidad + factores
├─ domain/
│  ├─ models/
│  │  ├─ contexto_linea.py                                     # Idéntico al de sv2/sv3/sv5
│  │  ├─ unit_models.py                                        # ConversionResult, UnitInfo
│  │  ├─ valuation_envelope.py                                 # Réplica del schema de salida del sv5
│  │  └─ valuation_records.py                                  # ⭐ LineValuationRecord, ValuationHeaderRecord, DerivedContratoLineRecord
│  └─ ports/
│     ├─ valuation_ia_client.py                                # Puerto cliente sv5
│     ├─ valuation_repository.py                               # initialize/get/replace/read_full
│     └─ unit_registry_port.py                                 # classify/convert
├─ application/
│  ├─ pipelines/
│  │  └─ run_valuation_pipeline.py                             # ⭐ Pipeline POST /run
│  └─ services/
│     ├─ valuation_builder.py                                  # ⭐ ORQUESTA en 3 pasadas (741 LOC)
│     ├─ unit_category_guard.py                                # Revalida categoría declarada por IA
│     ├─ price_reconciler.py                                   # Reconcilia precio 1a vs 1b vs albarán
│     ├─ partida_matcher.py                                    # Match (producto, partida) + ALM + derivadas
│     ├─ unit_converter.py                                     # Conversión via UnitRegistry
│     └─ importe_calculator.py                                 # cantidad × precio × (1 - desc/100)
├─ infrastructure/
│  ├─ database/
│  │  ├─ session_factory.py                                    # Engine simple (la BBDD ya existe — sv3 la creó)
│  │  ├─ orm_valuation_models.py                               # ⭐ 3 tablas + STUBS de tablas sv3 (truco FK sin acoplar)
│  │  └─ sqlalchemy_valuation_repository.py                    # Repo principal con DDL idempotente lazy (660 LOC)
│  ├─ clients/
│  │  └─ http_valuation_ia_client.py                           # Cliente HTTP del sv5 (timeout 300s)
│  └─ units/
│     └─ yaml_unit_registry.py                                 # Carga unit_registry.yaml + classify/convert
└─ interface_adapters/
   └─ api/
      └─ app.py                                                # FastAPI: build_app() + 5 endpoints
```

### Patrones aplicados

| Patrón                                                | Dónde                                                            | Por qué                                                                                                |
|-------------------------------------------------------|------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------|
| **Hexagonal / Ports & Adapters**                      | `domain/ports` ↔ `infrastructure/*`                              | 3 puertos: cliente IA, repo, unit registry.                                                            |
| **Pipeline con pasadas ordenadas**                    | `ValuationBuilder.build` (3 pasadas explícitas)                  | Garantiza que cuando una complementaria/sintética hereda partida o descuento, el padre ya está resuelto. |
| **Strategy + Composition**                            | `ValuationBuilder` compone 5 servicios independientes            | Cada servicio es testeable en aislamiento (guard, reconciler, matcher, converter, calculator).         |
| **Repository**                                        | `SqlAlchemyValuationRepository`                                  | DDL idempotente, replace transaccional.                                                                |
| **Composition root**                                  | `build_app(settings)`                                            | Único sitio donde se cablean dependencias.                                                             |
| **Lazy initialization (resuelve race con sv3)**       | `repository.initialize()` perezoso                                | sv6 puede arrancar antes que sv3; las tablas se crean en la **primera** petición real, no al boot.    |
| **Stub-tables FK trick**                              | `orm_valuation_models.py` (3 stubs)                              | Permite FKs reales a tablas del sv3 sin importar su ORM completo (cero acoplamiento de paquetes).      |
| **Replace atómico**                                   | `replace_valuation(header, lines)`                               | DELETE + INSERT en transacción: la valoración es 1:1 con `document_id` y siempre coherente.            |
| **BackgroundTasks (FastAPI native)**                  | `/v1/valuation/run-async`                                         | Sin necesidad de Celery/Redis: el 202 es inmediato y la tarea corre en el mismo proceso.               |
| **DDL idempotente embebido**                          | `_DDL_STATEMENTS` en repo                                         | `CREATE TABLE IF NOT EXISTS` + índices + UQ — el repo es autoarrancable.                               |

---

## 4. Endpoints HTTP

### 4.1 `GET /health`

Devuelve estado completo del wiring. Particularmente útil el campo
`schema_ready` que indica si la inicialización perezosa ya se ha ejecutado.

```json
{
  "ok": true,
  "service": "albaranes-valuation-persistence",
  "version": "1.0.0",
  "valuation_api_base_url": "http://127.0.0.1:8002",
  "unit_registry_yaml_path": "config/unit_registry.yaml",
  "price_tolerance_pct": 2.0,
  "importe_tolerance_pct": 5.0,
  "alm_codigo_partida": "ALM",
  "db_database_url_present": true,
  "schema_ready": true
}
```

### 4.2 `POST /v1/valuation/run` *(síncrono, bloquea)*

Pipeline completo: llama a sv5, aplica reglas, persiste, devuelve resultado.

**Request body:**

```json
{
  "document_id": "8d9a2f66-...-a3e1",
  "codigo_contrato": null,
  "force": false,
  "line_already_valued": false
}
```

| Campo                  | Tipo               | Default | Significado                                                                            |
|------------------------|--------------------|---------|----------------------------------------------------------------------------------------|
| `document_id`          | `string`           | —       | UUID del merge document.                                                                |
| `codigo_contrato`      | `string \| null`   | `null`  | Override del contrato seleccionado (igual que sv5).                                     |
| `force`                | `bool`             | `false` | Si `true`, ignora valoración previa y re-ejecuta. Si `false` y existe → devuelve cache. |
| `line_already_valued`  | `bool`             | `false` | Si `true`, el `PriceReconciler` usa el precio del albarán directamente (caso facturas ya cobradas). |

**Errores:**
- `404` — documento no encontrado (KeyError).
- `400` — error de validación (ValueError).
- `500` — error inesperado (sv5 caído, BBDD, etc.).

**Respuesta `200 OK`:**

```json
{
  "valuation_id": "9f1e3a8c-...",
  "document_id": "8d9a2f66-...-a3e1",
  "status": "ok",
  "total_valorado": 1247.85,
  "total_lines": 7,
  "review_required": true,
  "review_reasons": ["at_least_one_line_requires_review", "lines_without_match:1"],
  "duplicate": false
}
```

### 4.3 `POST /v1/valuation/run-async` *(202, fire-and-forget interno)*

Idéntico al anterior pero **devuelve 202 inmediato** y procesa en
`BackgroundTasks` de FastAPI. Es lo que llama el sv3 al terminar el persist.

**Respuesta `202 Accepted`:**

```json
{
  "accepted": true,
  "document_id": "8d9a2f66-...",
  "codigo_contrato": null,
  "force": false,
  "message": "valoración encolada en background"
}
```

> ⚠ **Limitación importante**: `BackgroundTasks` corre en el **mismo proceso**.
> Si reinicias el container mientras una tarea está en vuelo, **se pierde**.
> Sin durabilidad. Lo dejo en mejoras.

### 4.4 `GET /v1/valuation/{document_id}` *(lectura)*

Devuelve la valoración completa del documento como dict JSON-serializable
con cabecera + líneas + derivadas. El front la consume para pintar la UI
de revisión.

**Respuesta `200 OK`:** estructura aproximada (depende de `read_full_valuation_json`):

```json
{
  "valuation": {
    "id": "9f1e3a8c-...",
    "document_id": "8d9a2f66-...",
    "status": "ok",
    "contrato_codigo": "C-2026-014",
    "provider_ia": "claude",
    "model_name": "claude-sonnet-4-5",
    "total_valorado": 1247.85,
    "total_lines": 7,
    "review_required": true,
    "review_reasons": ["..."],
    "created_at_utc": "2026-05-03T12:34:56Z",
    "updated_at_utc": "2026-05-03T12:34:56Z"
  },
  "lines": [
    {
      "merge_line_id": 4521,
      "line_kind": "from_albaran",
      "rol_linea": "base",
      "matched_contrato_line_id": 1187,
      "precio_unitario_final": 87.5,
      "precio_unitario_source": "both_agreed",
      "precio_unitario_agreement": "match",
      "cantidad_albaran": 7.5,
      "cantidad_convertida": 7.5,
      "factor_conversion": 1.0,
      "importe_calculado": 656.25,
      "importe_source": "calculated",
      "codigo_partida_final": "OBRA-2026-014.04",
      "partida_action": "existing_matched",
      "match_confidence_pct": 96.0,
      "match_method": "exact_concept",
      "review_required": false,
      "review_reasons": [],
      "descuento_albaran_aplicado": null,
      "ia_reasoning": "HM-25 base coincide exactamente..."
    },
    {
      "merge_line_id": null,
      "line_kind": "synthetic_modifier",
      "parent_merge_line_id": 4521,
      "modifier_source": "tiempo_exceso",
      "modifier_reason": "vehículo retrasado 33 min...",
      "descripcion_linea": "INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA",
      "cantidad_albaran": 33,
      "precio_unitario_final": 0.5,
      "importe_calculado": 16.5,
      "codigo_partida_final": "OBRA-2026-014.04",
      "partida_action": "inherited_from_base_line",
      "review_required": false
    }
  ],
  "derived_lines": [/* contrato_lines_derived */]
}
```

### 4.5 `POST /v1/valuation/{document_id}/re-run` *(atajo síncrono)*

Idéntico a `/run` pero con `force=true` y `line_already_valued=false`. Es lo que
llama el front (vía sv3 PATCH con `wait_for_valuation=true`) cuando el revisor
cambia el contrato seleccionado y quiere ver el resultado al instante.

---

## 5. El `ValuationBuilder` (corazón del servicio)

Pieza más compleja del sv6 (~741 LOC). Toma el `ValuationEnvelope` del sv5 y produce
un `(ValuationHeaderRecord, list[LineValuationRecord])` listo para persistir.

### 5.1 Tres pasadas explícitas (orden importa)

```
Pasada 1 — líneas BASE
  ├─ line_kind == 'from_albaran'
  ├─ rol_linea ∈ {None, 'base'}
  └─ Matching normal: partida_matcher.match()

Pasada 2 — líneas COMPLEMENTARIAS DECLARADAS
  ├─ line_kind == 'from_albaran'
  ├─ rol_linea != 'base'  (extra_tiempo, transporte, recargo_horario,
  │                         desplazamiento, operario, otro — DECLARADAS por OCR)
  └─ Heredan partida vía contexto_linea.ref_linea_base (line_index)
       → traducido a merge_line_id → record base ya resuelto (Pasada 1)
       → resolve_partida_for_complementaria()

Pasada 3 — líneas SINTÉTICAS
  ├─ line_kind == 'synthetic_modifier'
  ├─ parent_merge_line_id apunta al merge_line_id de la línea base padre
  └─ Heredan: partida + descuento + cantidad + unidad del PARENT_RECORD
       (no del albarán directamente: el albarán de hormigón no suele
        tener unidad_medida y el record ya la resolvió)
       → resolve_partida_for_synthetic()
```

> **El orden no es decorativo**: si procesas una sintética antes de su base,
> heredas un `parent_record=None` y la línea queda sin partida y marcada
> `review_required` con `synthetic_parent_not_in_context`. La pasada-por-tipo
> garantiza la consistencia.

### 5.2 Por línea (5 pasos)

```
1. UnitCategoryGuard.resolve(line, unidad_albaran, unidad_contrato)
     → (categoria, category_match: bool, reasons)
     · Re-clasifica unidades con UnitRegistry para validar lo que dijo IA.
     · Si IA dijo category_match=true pero las categorías son distintas → fuerza false.

2. PriceReconciler.reconcile(precio_1a, precio_1b, albaran_declared, cantidad,
                             importe_albaran, line_already_valued)
     → (final_price, source ∈ {contract_line_match, pdf_inference, both_agreed,
                                albaran_declared, albaran_calculated, none},
        agreement ∈ {match, mismatch, only_1a, only_1b, neither}, reasons)

3. PartidaMatcher (depende de la pasada):
     · Pasada 1 (base):  match(line, codigo_partida_albaran, ..., contrato_lines)
        → existing_matched | new_line_created | alm_new_line_created | no_action
     · Pasada 2/3:        resolve_partida_for_{complementaria|synthetic}(partida_base)
        → inherited_from_base_line

4. UnitConverter.convert(cantidad, unidad_albaran, unidad_destino_conversion)
     → (cantidad_convertida, factor, ambiguous, reasons)
     · SIEMPRE con la cantidad REAL del albarán. `category_match` NO gobierna
       la conversión: gobierna la REVISIÓN (paso 5 de §5.3). Ver F-027.
     · unidad_destino_conversion = la unidad de la línea QUE PONE EL PRECIO:
       `derived_line.unidad_medida` si el matcher generó línea derivada
       (que lleva la unidad del contrato siempre que la IA casara una línea),
       si no `unidad_contrato`.

5. ImporteCalculator.compute(cantidad_convertida, cantidad_albaran,
                             precio_unitario_final, importe_albaran_declarado,
                             descuento_pct)
     → (importe_calculado, source ∈ {calculated, declared_albaran, none},
        descuento_aplicado, reasons)

→ LineValuationRecord(...)
```

### 5.3 `review_required` (heurística por línea)

Una línea `from_albaran` se marca para revisión humana si:

- `not category_match` (las unidades no son comparables).
- `agreement == 'mismatch'`: las fuentes de precio no concuerdan más allá de
  `PRICE_TOLERANCE_PCT`. Dos casos (§6.1): 1a y 1b del contrato discrepan, o
  —desde F-019— el unitario leído del albarán discrepa del que se derivaría
  de su importe. Este segundo es la vía por la que ese desacuerdo llega a
  revisión humana en vez de persistirse en silencio.
- `source == 'none'` (no hay precio de ningún sitio).
- `converted.ambiguous` (conversión de unidad ambigua).
- `importe_source == 'none'` (no se pudo calcular importe).
- `match_method == 'no_match'` (IA no encontró match).
- `match_confidence_pct < 60.0`.
- Línea con `contexto_linea` y `tarifa_pdf_encontrada=False` y precio no viene
  de contrato (modificador sin tarifa identificada).

Una línea `synthetic_modifier` se marca para revisión si:

- `precio_final is None` y `cantidad > 0` → razón `modifier_identified_no_tariff`.
- `parent_merge_line_id is None` → razón `synthetic_without_parent`.
- `parent_albaran is None` (parent no aparece en el contexto) → razón `synthetic_parent_not_in_context`.
- `match_confidence_pct < 60.0`.

A nivel de cabecera, `review_required = any(r.review_required for r in records)`.

---

## 6. Las reglas deterministas (servicios)

### 6.1 `PriceReconciler` — orden de prioridad de precio

**Decisión de negocio del cliente** (jul 2026, refinada por F-019 en ago 2026):
**lo LEÍDO del albarán manda siempre que exista**; el contrato aporta
partida/código/concepto y su precio es solo FALLBACK. Y entre los dos valores
leídos del propio albarán, **manda el UNITARIO**; el importe solo se despeja
cuando no hay unitario.

Los valores leídos se sanean antes de decidir: un **0 leído es una celda
vacía**, no un precio de 0 € (`importe_albaran_cero_ignorado`,
`precio_declarado_cero_ignorado`). Y el importe es *derivable* solo si hay
cantidad ≠ 0 y el descuento no es del 100 %
(`importe_leido_sin_cantidad_no_derivable`, `descuento_100_no_derivable`).

| Prioridad | Caso                                              | source                | agreement  | final_price |
|---|---------------------------------------------------|-----------------------|------------|-------------|
| 1 | Unitario declarado (≠0) + importe derivable que **coincide** | `albaran_declared`   | `neither`  | **declarado** + reason `albaran_unitario_manda_derivado_coincide` |
| 1 | Unitario declarado (≠0) + importe derivable que **discrepa** | `albaran_declared`   | **`mismatch`** | **declarado** + reason `unitario_declarado_vs_derivado_mismatch:<d>!=<x>` |
| 1 | Unitario declarado (≠0), importe ausente o no derivable | `albaran_declared`   | `neither`  | declarado + reason `albaran_unitario_declarado_manda` |
| 2 | Sin unitario declarado, importe derivable          | `albaran_calculated`  | `neither`  | `importe / (cantidad × (1 − dto/100))` — unitario **BRUTO** |
| 3 | Sin valores leídos: 1a y 1b dentro de tolerancia   | `both_agreed`         | `match`    | `mean(1a, 1b)` (atenúa redondeos) |
| 3 | Sin valores leídos: 1a y 1b discrepan              | `contract_line_match` | `mismatch` | **prevalece 1a** + reason |
| 3 | Sin valores leídos: solo 1a                        | `contract_line_match` | `only_1a`  | 1a |
| 3 | Sin valores leídos: solo 1b                        | `pdf_inference`       | `only_1b`  | 1b |
| 3 | Nada                                               | `none`                | `neither`  | `null` |

`line_already_valued=True` ya no es una rama aparte: con la regla de jul 2026
ese es el comportamiento general, así que solo deja su reason de trazabilidad.

> **El derivado es BRUTO, no neto.** La fórmula canónica del importe es
> `cantidad × unitario × (1 − dto/100)`; despejar sin deshacer el descuento
> daría el unitario neto y el descuento se aplicaría dos veces aguas abajo.

> **Regla de oro del fallback**: si la IA encontró línea exacta en la **tabla
> del contrato** (1a), esa manda por encima del PDF (1b). El cliente prefiere
> fiarse de los datos estructurados del ERP.

> **`agreement="mismatch"` ya no significa solo «1a y 1b discrepan»** (F-019,
> decisión D3). Significa, literalmente, «las fuentes de precio no
> concuerdan», y desde ago 2026 aparece también en líneas con
> `source="albaran_declared"`: el unitario leído y el derivado del importe se
> contradicen. En ambos casos el efecto es el mismo —la línea va a revisión
> humana por la vía de `review_required` (§5.3)— y en ambos el precio elegido
> es el más fiable, no la media de dos cosas que no cuadran.

### 6.2 `PartidaMatcher` — qué partida queda

Maneja 5 situaciones:

| `partida_action`                | Cuándo                                                                                                  | Crea derivada                  |
|---------------------------------|---------------------------------------------------------------------------------------------------------|--------------------------------|
| `alm_new_line_created`          | `codigo_partida_albaran == "ALM"` (configurable).                                                       | Sí, `partida=None`, origen `alm_acopio` |
| `existing_matched`              | Existe línea contrato con `(codigo_producto, codigo_partida_albaran)`.                                  | No                             |
| `new_line_created`              | IA casó pero la línea de contrato tiene partida distinta → derivada con la partida del albarán.         | Sí, origen `missing_partida`   |
| `inherited_from_base_line`      | Línea complementaria o sintética: hereda la partida del padre (Pasadas 2/3).                            | No                             |
| `no_action`                     | Sin matching IA y sin partida albarán.                                                                  | No                             |

> Las **líneas derivadas** se persisten en `contrato_lines_derived` y se referencian
> desde `albaran_line_valuations.derived_contrato_line_id`.

### 6.3 `UnitConverter` — cantidades a la unidad que pone el precio

- Si no hay cantidad → `(null, null, ambiguous=False, ['no_quantity_in_albaran'])`.
  Esta guarda es la PRIMERA a propósito y solo debe dispararse cuando la
  cantidad falta de verdad (ver más abajo).
- Si no hay unidad de contrato → factor 1, asume misma unidad, reason `no_contract_unit_assumed_same`.
- Si no hay unidad de albarán → **red de plausibilidad de toneladas** (abajo);
  si no aplica, factor 1, reason `no_albaran_unit_assumed_same`.
- Si las unidades son convertibles (misma categoría) → conversión por `UnitRegistry`.
- Si las categorías no casan → `cantidad_convertida=None`, reason `unit_category_mismatch_in_conversion`.

#### Red de plausibilidad de toneladas (jul 2026)

Existe desde julio de 2026 y esta documentación **no la recogía**. Aplica solo
cuando el albarán NO trae unidad y el contrato tarifa en toneladas (`TN`, `T`,
`TM`, `TON`…), y tiene dos niveles:

| Cantidad leída | Qué hace | `factor` | Motivo |
|---|---|---|---|
| `>= 1000` | la reinterpreta como KG: `cantidad / 1000` | `0,001` | `cantidad_sin_unidad_reinterpretada_kg_a_tn` |
| `[100, 1000)` | **no la toca**, solo avisa | `1,0` | `cantidad_tn_implausible_revisar` |

Los dos casos ponen `ambiguous=True`, que aguas abajo fuerza
`review_required`: ninguna cantidad reinterpretada llega muda al revisor. El
argumento del umbral: un camión lleva 25-30 TN, así que ningún albarán real
trae `>= 1000 TN`. Ambos umbrales son parámetros del constructor
(`tn_umbral_convertir`, `tn_umbral_avisar`): ajustarlos no exige tocar código.

#### Los cuatro estados que el revisor debe poder distinguir (F-027)

| Estado | Motivo | `cantidad_convertida` | `factor_conversion` |
|---|---|---|---|
| Se convirtió aplicando la red de plausibilidad | `cantidad_sin_unidad_reinterpretada_kg_a_tn` | cantidad / 1000 | `0,001` |
| Magnitud sospechosa pero no se tocó | `cantidad_tn_implausible_revisar` | cantidad | `1,0` |
| No se pudo convertir (categorías incompatibles) | `unit_category_mismatch_in_conversion` + `importe_using_albaran_quantity_fallback` | `null` | `null` |
| La cantidad falta de verdad | `no_quantity_in_albaran` | `null` | `null` |

> **Por qué esta red estuvo MUERTA entre jul y ago 2026.** El
> `ValuationBuilder` llamaba al conversor con `cantidad=None` a propósito
> cuando `UnitCategoryGuard` devolvía `category_match=False` — y ese es
> exactamente el caso en que la red aplica (albarán sin unidad ⇒ categoría
> `unknown` ⇒ desacuerdo con el `mass` del contrato). La guarda de
> `cantidad is None` salía antes de llegar a ella. Coste medido: el albarán
> **58826** de MAHORSA (30.380 kg sin literal de unidad, contrato en TN) se
> valoró en **468.763,40 €** frente a los 390,99 € del administrativo, y el
> **58878** en **462.282,80 €** frente a 385,59 €. El fallo económico no
> estaba en el conversor: estaba en quién lo llamaba. Corregido por F-027;
> el warning `[unit-converter] … reinterpretada como KG` es su traza de
> operación, y su ausencia en los logs es la señal de que la red no se está
> ejecutando.

### 6.4 `ImporteCalculator` — fórmula con descuento

```
calc_bruto    = cantidad_efectiva × precio_unitario_final
descuento_apl = 0 si None o fuera de [0,100], si no el valor
calc          = round(calc_bruto × (1 - descuento_apl/100), 2)
```

Tolerancia con `importe_albaran_declarado` (configurable, default 5%):
- Coincide → se usa el **declarado** (más fiel al documento fuente).
- No coincide → **también se usa el declarado**, con reason
  `declared_vs_calculated_mismatch:<declarado>!=<calculado>` para revisión.
  Es la regla de jul 2026 —lo leído en el albarán no se pisa— y era lo único
  que impedía que un precio de contrato tipo PA generase importes
  disparatados. *(Este párrafo decía «se usa el calculado» desde jul 2026:
  describía el comportamiento anterior al cambio. Corregido en F-019.)*

Un **importe declarado igual a 0** se trata como AUSENTE (celda vacía), con
reason `importe_declarado_cero_ignorado`. Un `descuento_pct` fuera de [0,100]
no se aplica y deja `descuento_fuera_de_rango_ignorado:<valor>`.

> **`importe_albaran_declarado` es el importe efectivo que entrega sv5**: el
> `precio_neto` leído de la línea si existe (que YA es el importe tras
> descuento) y, si no, `cantidad × precio × (1 − dto/100)`. Ver §6.1 y la
> regla 13 de `docs/ARCHITECTURE.md`.

Casos especiales:
- `cantidad = 0` → importe = 0 (hay cantidad efectiva y precio: el cálculo
  se hace y da 0).
- `cantidad > 0` y `precio = null` → sin declarado, importe `null` (Forma C:
  modificador no tarifado) con reason `no_calc_possible_and_no_declared`; con
  declarado, se usa el declarado (`no_calc_possible_using_declared`).
- `cantidad = null` → lo mismo: `null` si no hay declarado, declarado si lo
  hay. La cantidad efectiva cae primero a `cantidad_albaran` cuando no hay
  `cantidad_convertida` (reason `importe_using_albaran_quantity_fallback`).

### 6.5 `UnitCategoryGuard` — re-validación de la IA

```
si IA dijo category_match=false → respetar
si albaran y contrato son misma categoría conocida → ok
si una es 'unknown' y la otra no → partial_unknown, category_match=false
si ambas son 'unknown' → ok pero reason both_units_unknown
si ambas conocidas y distintas → fuerza category_match=false con reason hard_mismatch
```

Esto es **crítico**: si la IA equivoca la categoría (p. ej. "ml = mililitros"
cuando el contrato dice "ml = metro lineal"), el guard lo detecta y la línea
va a revisión.

### 6.6 `UnitRegistry` (YAML) — 7 categorías

```yaml
categories:
  mass:    base: kg     # kg, t (×1000), g (×0.001), tn, tonelada, ...
  volume:  base: m3     # m3, l (×0.001), dm3, cm3, cl
  length:  base: m      # m, ml (=metro lineal), cm, mm, km
  area:    base: m2     # m2, cm2, ha
  count:   base: ud     # ud, pza, caja, palet, ...
  time:    base: h      # h, min, dia, jornada
  lump_sum: base: pa    # solo se convierte consigo misma
```

> **Conflicto explícito documentado** en el YAML: `ml` por defecto es
> *metro lineal* (length) porque en construcción es lo abrumadoramente
> mayoritario. Si en algún proyecto futuro recibes `ml` como mililitros,
> hay que moverlo manualmente a `volume`.

---

## 7. Modelo de datos (PostgreSQL)

### 7.1 Tablas creadas por sv6

#### `albaran_valuations` (cabecera, 1:1 con merge document)

```
id                       VARCHAR(36) PK              -- UUID
document_id              VARCHAR(36) UQ NOT NULL     -- FK → albaran_documents_merge.id (CASCADE)
contrato_codigo          VARCHAR(64)
status                   VARCHAR(32) NOT NULL        -- pending|running|ok|failed|no_contract|partial
provider_ia              VARCHAR(32)                 -- claude|gemini|openai
model_name               VARCHAR(100)
prompt_key               VARCHAR(100)
total_valorado           DOUBLE PRECISION DEFAULT 0
total_lines              INTEGER DEFAULT 0
lines_matched_exact      INTEGER DEFAULT 0
lines_matched_semantic   INTEGER DEFAULT 0
lines_matched_price_only INTEGER DEFAULT 0
lines_unmatched          INTEGER DEFAULT 0
review_required          BOOLEAN DEFAULT FALSE
review_reasons_json      TEXT
raw_ia_envelope_json     TEXT          -- envelope completo del sv5 (puede ser MUY grande)
created_at_utc           VARCHAR(64) NOT NULL
updated_at_utc           VARCHAR(64)
```

#### `albaran_line_valuations` (líneas valoradas)

| Campo                              | Notas                                                                                       |
|------------------------------------|---------------------------------------------------------------------------------------------|
| `id`                               | INT autoincrement                                                                           |
| `valuation_id`                     | FK → albaran_valuations.id (CASCADE)                                                        |
| `merge_line_id`                    | FK → albaran_lines_merge.id (NULL para sintéticas — sub-tanda 2D)                            |
| `matched_contrato_line_id`         | FK → albaran_contrato_lines_merge.id (puede ser NULL)                                       |
| `derived_contrato_line_id`         | FK → contrato_lines_derived.id si la línea generó derivada                                  |
| `precio_unitario_*`                | `_contrato_db`, `_pdf_inferido`, `_final` + `_source` + `_agreement`                        |
| `unidad_*`                         | `_albaran`, `_contrato`, `_categoria` + `_category_match`                                   |
| `cantidad_*`                       | `_albaran`, `_convertida`, `_factor_conversion`                                             |
| `importe_*`                        | `_calculado`, `_albaran_declarado`, `_source`                                               |
| `codigo_partida_*`                 | `_albaran`, `_final`, `partida_action`                                                       |
| `match_confidence_pct/method`      | de la IA                                                                                     |
| `review_required` / `_reasons_json`| auditoría                                                                                    |
| `ia_reasoning`                     | `razon_corta` del LLM                                                                        |
| `rol_linea`                        | base, extra_tiempo, …  (sub-tanda 2C)                                                       |
| `ref_linea_base_merge_id`          | merge_id de la base (complementarias)                                                       |
| `tarifa_pdf_encontrada`            | bool                                                                                         |
| `line_kind`                        | from_albaran \| synthetic_modifier  (sub-tanda 2D)                                          |
| `parent_merge_line_id`             | merge_id del padre (sintéticas)                                                              |
| `modifier_source/_reason/descripcion_linea` | sintéticas                                                                          |
| `descuento_albaran_aplicado`       | el % que se aplicó (auditoría — tanda descuento abr 2026)                                   |
| `bloqueada`                        | fila guardada en sv4 (F-065)                                                                 |
| `edicion_manual_json`              | TEXT NULL (F-106 R19, `schema_contribution.py`): lo editado a mano en sv4 (`campos`, `calculado`, `fila_entera`); la escribe sv4 y sv6 solo al reaplicar |

#### `contrato_lines_derived` (líneas de contrato creadas por valoración)

Para cuando el albarán requiere una partida que no existe en el contrato:
guardamos la línea derivada con `origen ∈ {missing_partida, alm_acopio}` y
asignamos su id a la valoración correspondiente.

### 7.2 STUBS de tablas del sv3 (truco brillante)

En `orm_valuation_models.py`:

```python
albaran_documents_merge_stub = Table(
    "albaran_documents_merge",
    Base.metadata,
    Column("id", String(36), primary_key=True),
)
albaran_lines_merge_stub = Table(...)
albaran_contrato_lines_merge_stub = Table(...)
```

Estos stubs **NO** se crean en `create_all()` (se pasa `tables=[...]` con solo
las nuevas), pero permiten que SQLAlchemy resuelva los `ForeignKey(...)` de
las tablas nuevas **sin importar el ORM completo del sv3**. Es **cero
acoplamiento de paquetes Python** con FKs reales en BBDD.

### 7.3 Inicialización perezosa

`build_app(settings)` **NO** llama a `repository.initialize()`. La razón está
documentada en el código:

> *"sv6 puede arrancar antes que sv3 cree sus tablas merge. Forzar la
> creación en el arranque provocaría error inmediato. Inicialización perezosa:
> cada método público del repo llama a `self.initialize()`, que es idempotente
> y solo ejecuta la DDL una vez por proceso. Cuando llegue la primera petición
> de valoración (`run-async` desde sv3, o `re-run` desde el front), el sv3 ya
> habrá creado sus tablas y nosotros crearemos las nuestras sobre ellas."*

Esto se ve en `/health` con el flag `schema_ready`:
- `false` → todavía no llegó ninguna petición real, las tablas pueden no existir.
- `true` → DDL ya ejecutado al menos una vez (idempotente).

---

## 8. Configuración (variables de entorno)

| Variable                         | Default                | Descripción                                                                  |
|----------------------------------|------------------------|------------------------------------------------------------------------------|
| `PG_HOST`                        | `localhost`            |                                                                              |
| `PG_PORT`                        | `5432`                 |                                                                              |
| `PG_DB`                          | `albaranes`            | Compartida con sv3/sv5. **sv6 escribe** (a diferencia de sv5 que solo lee).  |
| `PG_USER`                        | *obl.*                 |                                                                              |
| `PG_PASSWORD`                    | *obl.*                 |                                                                              |
| `VALUATION_API_BASE_URL`         | `http://127.0.0.1:8002`| URL del sv5.                                                                 |
| `VALUATION_API_TIMEOUT_S`        | `300.0`                | Timeout HTTP al sv5 (Claude + PDF puede tardar 60-120 s).                    |
| `UNIT_REGISTRY_YAML_PATH`        | `config/unit_registry.yaml` | Ruta al YAML de unidades.                                              |
| `PRICE_TOLERANCE_PCT`            | `2.0`                  | Tolerancia % entre precio 1a y 1b para considerarlos `match`.                |
| `IMPORTE_TOLERANCE_PCT`          | `5.0`                  | Tolerancia % entre importe declarado y calculado.                            |
| `ALM_CODIGO_PARTIDA`             | `ALM`                  | Código literal del albarán para "almacén/acopio".                            |
| `ALMACEN_SIN_PARTIDA_ENABLED`    | `true`                 | F-051: línea base sin partida ⇒ almacén (`almacen_sin_partida`); `false` = como antes. |
| `FAMILIAS_DESTINADAS`            | `hormigon,mortero,combustible,alquiler_maquinaria,residuos` | F-051: CSV; su línea en almacén va a revisión no bloqueante. Vacío = ninguna. |
| `SIGRID_API_BASE_URL`            | —                      | F-076: sigrid-api (solo `POST /api/sql/read`). Sin URL, clave o base ⇒ se valora sin normalizar. |
| `SIGRID_API_FUNCTION_KEY`        | —                      | F-076: secreto `sigrid-key` (Key Vault `SIGRID-API-FUNCTION-KEY`). Nunca en el log. |
| `SIGRID_API_DATABASE`            | —                      | F-076: base de Sigrid (la misma que sv3, sv4 y sv9).                          |
| `SIGRID_API_TIMEOUT_S`           | `30.0`                 | F-076: timeout de cada lectura (3 intentos con tenacity ante 5xx/timeout/conexión). |
| `PARTIDAS_OBRA_NORMALIZAR_ENABLED` | `true`               | F-076: `false` = interruptor de vuelta atrás sin redesplegar (ni consulta ni cambia). |
| `PARTIDAS_OBRA_TTL_S`            | `21600`                | F-076: vida de la lista de una obra en la caché de la réplica.               |
| `PARTIDAS_OBRA_MAX_OBRAS`        | `64`                   | F-076: obras en memoria (sale la menos usada).                               |
| `PARTIDAS_OBRA_FALLO_TTL_S`      | `300`                  | F-076: cuánto se recuerda un fallo de sigrid-api antes de reconsultar.        |
| `PARTIDA_RESIDUOS_ENABLED`       | `true`                 | F-111: residuos sin partida ⇒ partida del capítulo de gestión de residuos (nunca almacén); `false` = como antes. |
| `PARTIDA_EQUIVALENTE_ENABLED`    | `true`                 | F-117: partida fuera de la obra con UNA equivalente (letra o sufijo) ⇒ esa hoja, a revisión con `partida_equivalente:`; `false` = como antes. |
| `API_HOST`                       | `127.0.0.1`            |                                                                              |
| `API_PORT`                       | `8003`                 | (sv2: 8000, sv3: 8001, sv5: 8002, sv6: 8003)                                 |
| `LOG_LEVEL`                      | `INFO`                 |                                                                              |
| `LOG_DIR`                        | `logs`                 |                                                                              |
| `SERVICE_VERSION`                | `1.0.0`                |                                                                              |

> **No tiene `GRAPH_KEY`** ni configuración de SharePoint: sv6 no toca SharePoint.

> **No tiene flags de proveedor LLM**: sv6 no llama a LLMs directamente, lo
> hace sv5. Por eso el envelope que recibe ya viene digerido.

### Ejemplo `.env`

```dotenv
PG_HOST=localhost
PG_PORT=5432
PG_DB=albaranes
PG_USER=albaranes_app
PG_PASSWORD=********

VALUATION_API_BASE_URL=http://127.0.0.1:8002
VALUATION_API_TIMEOUT_S=300

UNIT_REGISTRY_YAML_PATH=config/unit_registry.yaml
PRICE_TOLERANCE_PCT=2.0
IMPORTE_TOLERANCE_PCT=5.0
ALM_CODIGO_PARTIDA=ALM

API_HOST=0.0.0.0
API_PORT=8003
LOG_LEVEL=INFO
LOG_DIR=logs
SERVICE_VERSION=1.0.0
```

---

## 9. Flujo detallado del pipeline `/run`

```
1. POST /v1/valuation/run {document_id, codigo_contrato?, force, line_already_valued}

2. RunValuationPipeline.run(request):

   a) existing = repository.get_by_document_id(document_id)
      if existing and not force:
          return RunValuationResult(duplicate=True, ...existing)

   b) envelope = ia_client.value(document_id, codigo_contrato)
        └─ POST sv5 /v1/albaranes/value (timeout 300 s)
        └─ ValuationEnvelope.model_validate(response.json())

   c) if envelope.status == "no_contract":
          empty_header = ValuationHeaderRecord(status='no_contract', review_required=True,
                                                review_reasons=['no_contract_selected'],
                                                raw_ia_envelope_json=envelope.model_dump_json())
          persisted = repository.replace_valuation(empty_header, lines=[])
          return RunValuationResult(...)

   d) header, lines = builder.build(envelope, line_already_valued)
        └─ Pasada 1: bases (rol None|base) → match() → record
        └─ Pasada 2: complementarias (rol != base) → resolve_partida_for_complementaria → record
        └─ Pasada 3: sintéticas → resolve_partida_for_synthetic → record (heredando de parent_record)
        └─ _build_header(envelope, records) con totales y match_counts

   e) header_with_envelope = header con raw_ia_envelope_json adjunto
   f) persisted = repository.replace_valuation(header_with_envelope, lines)
        ├─ initialize() perezoso
        ├─ DELETE FROM albaran_valuations WHERE document_id = :doc_id (CASCADE limpia las lines)
        ├─ INSERT INTO albaran_valuations
        ├─ INSERT INTO albaran_line_valuations × N
        ├─ INSERT INTO contrato_lines_derived × M (las que generó partida_matcher)
        └─ commit

   g) return RunValuationResult(valuation_id, total_valorado, ..., duplicate=False)
```

### 9 bis. F-076 · la partida se normaliza contra las de la obra

Spec: `specs/F-076-normalizar-partidas/` (regla 23 de `docs/ARCHITECTURE.md`).
Entre (b) y (c): si `PARTIDAS_OBRA_NORMALIZAR_ENABLED` y alguna línea trae
partida leída (ni vacía ni `ALM`), `NormalizadorPartidas` lee `obra_codigo` del
merge (`obra_del_documento`, solo lectura), pide la lista de partidas HOJA de la
obra a `CachePartidasObra` (comun, sobre `SigridApiLector`) y resuelve cada
lectura con `resolver_partida_obra`. Con `exacta`/`normalizada` IA4 y las reglas
trabajan con el código de la lista (`CI.04.18` ⇒ `CI.4.18`: casa con su línea de
contrato, la derivada y las sintéticas lo heredan); el sobre normalizado es una
copia y es el que se persiste en `raw_ia_envelope_json`. Tras `completar_registros`,
`anotar` deja `partida_normalizada:<leída>><lista>` (sin revisión) y devuelve la
leída a `codigo_partida_albaran`; `partida_fuera_de_lista` /
`partida_ambigua_en_obra` mandan la línea y la cabecera a revisión (no bloquea
aprobar). Sin lista (sin configuración, obra vacía, fallo, truncado, 0 hojas) o
con cualquier excepción: WARNING y `partidas_obra_no_disponibles` en la cabecera,
sin revisión; se valora como siempre. Infra: `infra/set_partidas_sv6.ps1`.

### 9 ter. F-111 · residuos: contenedores 3/6/9 y partida del capítulo de residuos

Spec: `specs/F-111-residuos-contenedores-y-partida/` (regla 27 de
`docs/ARCHITECTURE.md`). **Tamaño** (`residuos_container_calc.py`): con tamaños en
el contrato, el más pequeño en el que caben los m³; sin tamaños, 3, 6 o 9 m³ y
con más de 9, paquetes de 6; precio el de la casada; tamaño distinto del de la
casada ⇒ revisión (`residuos_tamano_distinto_de_casada`). **Partida**
(`partida_residuos.py`): tras 9 bis, una línea de residuos sin partida leída
recibe la hoja del capítulo de gestión de residuos de su obra (1 candidata: esa;
2 o más: `POST sv5 /v1/albaranes/partida-residuos`, una llamada por documento,
cliente `http_partida_residuos_client.py` con 3 intentos); sin capítulo, sin
candidata, sin IA o sin lista ⇒ revisión y nunca almacén (el builder pasa
`sin_almacen` al `PartidaMatcher`). La obra se lee una vez y la caché de partidas
es la misma de 9 bis. Interruptor: `PARTIDA_RESIDUOS_ENABLED`.

---

## 10. Cómo se invoca este servicio

### 10.1 Quién lo llama hoy

| Llamante                     | Endpoint                                       | Uso                                                                |
|------------------------------|------------------------------------------------|--------------------------------------------------------------------|
| **sv3** (persister)          | `POST /v1/valuation/run-async`                  | Tras cada persist con contrato seleccionado: fire-and-forget.       |
| **sv4** (frontend humano)    | `POST /v1/valuation/{id}/re-run`                | Revisor pulsa "Valorar" / cambia contrato → bloqueante con resultado. |
| **sv4** (frontend humano)    | `GET /v1/valuation/{id}`                        | Pintar la pantalla de revisión.                                     |
| Operador/script              | `POST /v1/valuation/run` con `force=true`       | Re-valoraciones masivas tras cambio de prompt o YAML de unidades.   |

### 10.2 Curl de prueba

```bash
# Disparar valoración síncrona
curl -X POST http://127.0.0.1:8003/v1/valuation/run \
  -H "Content-Type: application/json" \
  -d '{"document_id": "8d9a2f66-...", "force": false, "line_already_valued": false}'

# Leer valoración persistida
curl http://127.0.0.1:8003/v1/valuation/8d9a2f66-...

# Re-valorar tras cambio de contrato
curl -X POST "http://127.0.0.1:8003/v1/valuation/8d9a2f66-.../re-run?codigo_contrato=C-2026-014"
```

### 10.3 Arranque local

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env       # rellenar PG_*, VALUATION_API_BASE_URL, ...
python main.py               # uvicorn en API_HOST:API_PORT (8003)
```

> **Importante**: el servicio asume que la BBDD ya existe (sv3 la crea). Si
> arrancas sv6 con BBDD vacía, las primeras peticiones fallarán con FK errors
> hasta que sv3 cree sus tablas merge. Es el escenario soportado por la
> inicialización perezosa, **pero no debes esperar respuestas correctas hasta
> que sv3 esté operativo**.

### 10.4 Decisión de despliegue Azure

Igual que sv3 — **Azure Container App** con:
- `minReplicas=1` para evitar cold start.
- `maxReplicas` 2-3 (el cuello de botella real es sv5 + Postgres).
- Ingress **interno** (lo llaman sv3 y sv4 dentro del spoke).
- Identidad gestionada para Key Vault (`PG_PASSWORD`).
- Health check apuntando a `/health` con `schema_ready=true` como condición de
  *readiness* (opcional pero recomendable).

> **No** Azure Functions: las tareas en `BackgroundTasks` requieren proceso
> persistente. Si pasaras a Functions habría que cambiar a Durable Functions o
> Azure Service Bus + Functions Trigger.

---

## 11. Inputs / Outputs del servicio

### Inputs

| Origen                | Naturaleza                              | Detalle                                                                  |
|-----------------------|------------------------------------------|--------------------------------------------------------------------------|
| HTTP                  | `POST /run` / `/run-async` / `/re-run`   | JSON con `document_id`, `codigo_contrato?`, `force`, `line_already_valued` |
| HTTP                  | `GET /valuation/{id}`                    | Lectura simple                                                            |
| `.env`                | Configuración estática                   | BBDD + URL sv5 + tolerancias + ALM literal                                |
| sv5 (HTTP)            | `ValuationEnvelope`                      | Envelope IA con `data.lineas` + `context.lineas_albaran/contrato`         |
| sigrid-api (HTTP)     | `POST /api/sql/read` (F-076)             | Partidas de la obra (`obrparpar`, empresa 1); solo lectura, con caché     |
| PostgreSQL (sv3)      | `SELECT obra_codigo` del merge (F-076)    | Obra del documento para pedir su lista de partidas                       |
| `unit_registry.yaml`  | Configuración estática                   | Categorías + factores cargados al arrancar                                |

### Outputs

| Destino     | Naturaleza                                   | Detalle                                                                   |
|-------------|----------------------------------------------|---------------------------------------------------------------------------|
| HTTP        | `application/json`                           | `RunValuationResult` o JSON completo de valoración                        |
| PostgreSQL  | INSERT en 3 tablas + DELETE previo            | `albaran_valuations`, `albaran_line_valuations`, `contrato_lines_derived` |
| Filesystem  | Logs rotados                                  | `logs/<fichero>.log`                                                      |

> **No toca SharePoint**, **no toca Microsoft Graph**, **no llama a LLMs** directamente.

---

## 12. Decisiones técnicas relevantes

1. **Tres pasadas explícitas en el builder**, no en una sola. Garantiza que las
   complementarias y sintéticas tengan acceso al record YA RESUELTO de su padre
   (con su partida, su descuento, su unidad, su cantidad). En una sola pasada
   habría dependencia de orden de aparición en el array, que es frágil.
2. **Replace transaccional** (`replace_valuation` = DELETE + INSERT). No upsert
   incremental. La valoración es 1:1 con `document_id` y siempre coherente.
   Coste: si una valoración tiene 200 líneas y solo cambia una, se reinsertan
   las 200. Aceptable para volúmenes razonables.
   **Desde F-106 (fase B) conserva lo editado a mano**: antes de borrar bloquea
   la cabecera (`SELECT … FOR UPDATE`), lee las filas con edición de la anterior
   (y las legadas de `es_fila_manual`, que cuentan como `fila_entera`) y las
   reaplica a las nuevas con `ruesma_comun.edicion_manual.aplicar_edicion`:
   pareja por `merge_line_id` (o padre + `modifier_source` en una sintética
   única), la fila entera si no hay pareja y su blanca existe, perdida (motivo
   `ediciones_perdidas:N` en la cabecera) si su blanca ya no está. Origen Nueva
   ⇒ derivada `manual_override` nueva con su P; vinculada a una línea que no es
   del contrato nuevo ⇒ Nueva con `front_contrato_cambiado`. Total y
   `total_lines` salen de las filas finales; `codigo_externo` (columna de sv4)
   se reescribe con un UPDATE tolerante. Regla 20 de `docs/ARCHITECTURE.md`.
3. **STUBS de tablas del sv3** para FKs sin acoplar paquetes (§7.2). Es la
   solución limpia al problema "cómo tener FK reales sin importar `from sv3.orm import ...`".
4. **Inicialización perezosa de DDL** para resolver el race con sv3 al arrancar
   en orden indeterminado. `repository.is_initialized` lo expone en `/health`.
5. **Sub-tandas 2C / 2D / "tanda descuento"** todas documentadas en código
   con comentarios extensos. Se ve un proyecto que ha evolucionado por etapas
   bien controladas: cada tanda añade una capacidad sin romper las anteriores
   (las líneas con descuento `None` se comportan como antes).
6. **`raw_ia_envelope_json` se persiste en `albaran_valuations`** para auditoría:
   permite reconstruir la valoración completa sin volver a llamar a sv5. Coste:
   puede ser MUY grande (varios MB con `debug` del LLM). Lo dejo como mejora.
7. **`PriceReconciler` con regla del cliente**: si IA encontró línea exacta en
   tabla del contrato (1a), esa manda incluso por encima del PDF (1b). El PDF
   es desambiguador, no fuente primaria.
8. **`UnitCategoryGuard` re-clasifica con el registro determinista** y puede
   forzar `category_match=false` aunque la IA haya dicho `true`. Defensa en
   profundidad contra alucinaciones.
9. **`ImporteCalculator` aplica descuento solo en (0, 100]**. Saneamiento
   defensivo: 0, None, <0 o >100 → ignorado con reason `descuento_fuera_de_rango_ignorado`.
10. **`BackgroundTasks` de FastAPI** en lugar de Celery/Redis: deliberado por
    simplicidad. Asume que las pérdidas por reinicio son raras y aceptables;
    el front siempre puede pulsar "Valorar" (re-run) para recuperar.

---

## 13. Limitaciones conocidas y mejoras propuestas

| #  | Limitación                                                                                         | Mejora propuesta                                                                                  |
|----|----------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------|
| 1  | `BackgroundTasks` se pierde con el reinicio del proceso                                            | Pasar a outbox + worker (Celery con Redis, o Service Bus + Functions trigger).                    |
| 2  | Sin auth en endpoints                                                                              | API key header o Easy Auth (Entra ID) en Container App.                                           |
| 3  | Sin retry interno: si sv5 falla, propaga al cliente                                                | Retry exponencial con backoff dentro de `HttpValuationIaClient` (mismo patrón que `RetryPolicy` del sv2/sv5). |
| 4  | `replace_valuation` borra y reinserta (no diff incremental)                                        | Diff-based: solo INSERT/UPDATE/DELETE filas que cambien. Solo merece la pena si hay >100 líneas/doc en producción. |
| 5  | STUBS de tablas son frágiles: si sv3 cambia el tipo de PK, las FK divergen sin warning             | Añadir test de integración que verifique que los tipos de PK coinciden entre microservicios.      |
| 6  | El `ValuationBuilder` es muy grande (741 LOC) y concentra mucha lógica                             | Extraer las 3 pasadas a clases separadas (`BasePassBuilder`, `ComplementariaPassBuilder`, `SyntheticPassBuilder`). |
| 7  | `unit_registry.yaml` es estático (cambio requiere redeploy)                                        | Hot-reload con `watchdog`, o cargarlo desde Azure App Configuration.                              |
| 8  | `raw_ia_envelope_json` en TEXT puede pesar varios MB                                               | Migrar a JSONB con compresión, o externalizarlo a SharePoint/Blob (igual que sv3 hace con los IA artifacts). |
| 9  | Sin caché del envelope IA: re-ejecutar con `force=true` re-llama a Claude (caro en tokens)         | Cache opcional con TTL: si el envelope aún es válido (mismo contrato seleccionado), reusar.       |
| 10 | El conflicto `ml = mililitros vs metro_lineal` se resuelve por defecto a length sin mecanismo de override por proyecto | Variable `ML_DEFAULT_CATEGORY=length` configurable, o tabla por-cliente.            |
| 11 | El `document_id` en URLs no se valida como UUID antes de SQL                                       | Validador Pydantic en el path parameter (`Annotated[str, Path(regex=...)]`) para 400 temprano.    |
| 12 | El `read_full_valuation_json` no tiene paginación                                                  | Si una valoración llega a 500+ líneas (raro pero posible), responder en chunks.                   |

---

## 14. Frontera del microservicio

A diferencia del sv3 (donde sí veía sobrecarga de responsabilidades), **sv6 está
muy bien delimitado** dentro de su rol. Su responsabilidad es muy clara:
"dado un envelope IA, aplica las reglas del cliente y persiste". No hace OCR, no
escribe en Sigrid (desde F-076 solo LEE de sigrid-api las partidas de la obra),
no toca SharePoint, no descarga PDFs. Cinco servicios pequeños y
desacoplados (`UnitCategoryGuard`, `PriceReconciler`, `PartidaMatcher`,
`UnitConverter`, `ImporteCalculator`) compuestos por el `ValuationBuilder`.

La única pieza que crece demasiado en LOC es el propio `ValuationBuilder`. Es la
"parte difícil" del servicio (§13.6 propone descomponerla). En el resto, la
separación es ejemplar.

> **Único acoplamiento real con sv3**: la BBDD compartida y los STUBS de tablas
> en `orm_valuation_models.py`. El acoplamiento de schema está mitigado por la
> técnica de stubs (sin imports cruzados) pero no eliminado.

---

## 15. Resumen de un vistazo

| Característica         | Valor                                                                                |
|------------------------|--------------------------------------------------------------------------------------|
| Tipo                   | API HTTP (FastAPI + uvicorn + BackgroundTasks)                                       |
| Lenguaje               | Python 3.12                                                                          |
| Entradas               | 4 endpoints: `/run` (sync), `/run-async` (202), `/re-run/{id}` (atajo), `/valuation/{id}` (lectura) |
| Salida                 | `RunValuationResult` o JSON completo de valoración                                   |
| Persistencia propia    | PostgreSQL — 3 tablas nuevas + STUBS de 3 del sv3                                    |
| Storage                | Ninguno (no SharePoint, no blob)                                                     |
| LLMs                   | Ninguno (solo via sv5)                                                               |
| Concurrencia           | uvicorn workers + `BackgroundTasks` (mismo proceso)                                  |
| Despliegue objetivo    | Azure Container App (minReplicas=1, ingress interno)                                 |
| Punto de entrada       | `python main.py`                                                                     |
| Dependencias clave     | `fastapi`, `uvicorn`, `sqlalchemy`, `psycopg`, `httpx`, `pydantic-settings`, `PyYAML`|
| Servicios upstream     | sv3 (run-async) · sv4 (re-run, GET) · operadores (run con force=true)               |
| Servicios downstream   | sv5 (IA) · PostgreSQL · sigrid-api (solo `sql/read`, F-076)                          |
| Cierra el ciclo del ecosistema | **Sí** — la fila ganadora en `albaran_valuations` es el output final de los 6 servicios |

> **F-075 (oct 2026)** · Rama `no_contract` con importes leídos ⇒ **valoración
> directa** (`application/services/valoracion_directa.py`): cabecera `no_contract`,
> `prompt_key`/motivo `valoracion_directa_albaran`, una línea por línea del albarán
> con el importe leído, factor 1, partida impresa o almacén y derivada
> `nueva_no_match` (`codigo_contrato=""`), sin IA ni sintéticas; pasa por
> `completar_registros` y `NormalizadorPartidas.anotar`. Con contrato, motivo
> `valorado_distinto_de_albaran:<valorado>!=<albarán>` si el total se aparta del
> importe leído. Regla 25 de `docs/ARCHITECTURE.md`.

---

*Documento generado a partir del análisis del código del paquete `sv6.zip` aportado.*
