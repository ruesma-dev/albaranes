# F-137 · Comprobaciones manuales

La T10 pedía dejar los recuentos en `progress/evals_F-137.md`, pero `.gitignore` excluye ese nombre (es el informe del runner, con precios). Por eso van aquí, como en `manual_F-110.md`.

Sin precios, importes ni nombres de obra: solo recuentos y códigos.

## T10 · R18: la lista real de POSTV2 por `resolver_partida_postventa` (líder, solo lectura, 2026-12-12)

**Fuente.** Datamart `sigrid_dm`, `postventa.partida_obra_origen` (empresa 1, obra `POSTV2`), por su MCP de solo
lectura. La lista de partidas no se pudo pedir a sigrid-api con `leer_partidas_obra`, porque su clave está en `.env`
y el líder no lo lee. El datamart es copia de Sigrid, así que los códigos son los mismos. Se conservan tal cual, con
el espacio final de una de las hojas. Hoja = partida sin hijas.

**Lista.**
- 252 partidas: 229 hojas y 23 no hojas.
- 90 hojas con código de obra:
  - 85 de 4 cifras;
  - 2 con la letra pegada (`0NNNB`);
  - 3 con guion (`0NNN-B`);
  - 1 de 4 cifras con un espacio final.
- El resto de hojas son CI, CP y las de los capítulos de reparación de solados.

**Script.** Está en el scratchpad de la sesión, fuera del repositorio. Construye la `ListaPartidasObra` con esas hojas
y llama a `resolver_partida_postventa(lista, lectura, None)` con el comun de la rama.

| Lectura | Casos | Resultado |
|---|---|---|
| El cod de cada hoja de obra | 90 | 89 `exacta`, 1 `normalizada` (la del espacio final); las 90 dan su propia hoja |
| Su forma de 3 cifras (sin el 0) | 90 | 90 `normalizada`, cada una a su propia hoja |
| Con letra: la otra grafía (con o sin guion) | 5 | 5 a su propia hoja (3 `exacta`, 2 `normalizada`) |

**R18: VERDE.** Hay 0 fallos y ninguna ambigua entre los códigos de las hojas. Tampoco casa nunca por prefijo:
- `0593` da `0593`;
- `593B` y `593-B` dan `0593B`.

**Sueltos:**
- `0999` da `fuera_de_lista`;
- `CI.4.18` da `exacta`;
- la lectura vacía da `no_aplica`.

**Observación sobre el paso 3 (D7): los números de las descripciones.** Dos hojas citan en su descripción un número
de 3 cifras que no es un código de obra, sino un número de viviendas o de apartamentos. Es el mismo número en las
dos.
- Una lectura con ese número da hoy `ambigua`, y el albarán va a revisión, porque lo citan dos hojas.
- Si solo lo citara una hoja, el paso 3 la aplicaría sin revisión, por D7 (a).
- Hoy ninguna obra reparada de POSTV2 tiene ese código. Queda para que lo valore el humano.
