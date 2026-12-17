<!-- progress/comparar_obra_F-048.md -->
# F-048 · Comparador de obra dev/rama

Generado por `python -m evals.comparar_obra`. **Sin valores**: solo recuentos y caso_id.
Los códigos de obra están en `evals/salidas/comparar_obra/2026-12-15-055431`, que git ignora.

- Fecha: 2026-12-15T04:54:31Z · rama `f7b13248` · dev `0bc12607`
- IA1 (solo fase 1, sin correo): proveedor `gemini`, modelo `gemini-4-argon`
- Variantes: dev, rama · repeticiones: 1 · casos: 59
- Lista de obras activas: 280 obras, una sola consulta a sigrid-api
- Estable = el mismo `obra_codigo` en todas las repeticiones (el nombre no cuenta). Con 1 repetición la estabilidad no se mide.

## Recuentos

| Categoría | Nº | Qué significa |
|---|---|---|
| difiere | 7 | dev y rama estables consigo mismas y DISTINTAS entre sí: señal del prompt |
| inestable | 0 | alguna variante cambia de obra entre repeticiones: ruido del LLM |
| identico | 52 | dev y rama estables y con la misma obra |
| con_errores | 0 | alguna repetición falló o no hay albarán: no se puede juzgar |

## Casos por categoría

- **difiere**: FER-005, RES-003, RES-007, RES-012, RES-014, RES-016, RES-017
- **inestable**: (ninguno)
- **identico**: ALQ-001, COM-001, FER-001, FER-002, FER-003, FER-004, GEN-001, GEN-002, GEN-003, GEN-004, GEN-005, GEN-006, GEN-007, GEN-008, GEN-009, GEN-010, GRA-001, GRA-002, HOR-001, HOR-002, HOR-003, HOR-004, HOR-005, HOR-006, HOR-007, HOR-008, HOR-009, HOR-010, HOR-011, HOR-012, HOR-013, HOR-014, HOR-015, HOR-016, HOR-017, MOR-001, MOR-002, MOR-003, MOR-004, RES-001, RES-002, RES-004, RES-005, RES-006, RES-008, RES-009, RES-010, RES-011, RES-013, RES-015, RES-018, RES-019
- **con_errores**: (ninguno)
