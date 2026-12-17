# tests/test_f137_prompt_obras_contenedor.py
"""F-137 T6 · IA1 interpreta las obras contenedor: VAR y postventa (R1–R7).

Regla del humano (2026-12-11): «VAR 30» en la casilla de obra es la obra VAR e
imputar a la partida 30 todo, «como las obras de postventa»; en postventa,
«POSTV2-0489» es la obra POSTV2 y el código de la obra reparada. Lo interpreta
IA1 con su prompt (D1 revisada = a), así que aquí se comprueba lo único que se
puede comprobar sin LLM: que el texto real de ``config/prompts.yaml``
(``albaran_factura_es.task``) lo dice y que llega a las instructions de fase 1
y de los cuatro prompts de fase 2 por ``{prompt_fase_1}``, sin copia propia
(R7). Que la IA acierte con ese texto lo miden las evals (R16, R17).

Sin red ni LLM: el cliente de visión es un doble que captura las instructions
(patrón de ``test_f051_prompt_partida.py``). Los textos se comparan con los
espacios colapsados: el YAML es un escalar plegado.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from application.services.albaran_extraction_service import (
    AlbaranExtractionService,
    ProviderClientSpec,
)
from application.services.schema_registry import SchemaRegistry
from domain.models.albaran_models import DocumentoAlbaran
from infrastructure.prompts.revision_rules_repository import RevisionRulesRepository
from infrastructure.prompts.yaml_prompt_repository import YamlPromptRepository
from ruesma_comun.contratos import familias as cat

RAIZ = Path(__file__).resolve().parents[1]
PROMPTS_REALES = RAIZ / "config" / "prompts.yaml"
REGLAS_REALES = RAIZ / "config" / "revision_rules.yaml"
CLAVE_FASE_1 = "albaran_factura_es"

SECCION = "## Obras contenedor: VAR y postventa"
SIGUIENTE = "## Obras entre las que elegir"
IMPUTACION = "## Código de imputación manuscrito"

#: R1 · VAR.
FRASES_R1 = (
    "VAR y POSTV2 son obras válidas aunque no estén en la lista de obras",
    (
        "«VAR» seguido de un número, separado por espacio, guion o punto "
        "(«VAR 30», «VAR-30», «VAR.30»), en la casilla de obra o sección o en la cabecera"
    ),
    'Entonces cabecera.obra_codigo es "VAR" y el número es la partida',
    "escribe solo el número («30»), nunca «CD.30» ni «VAR 30»",
)
#: R2 · postventa.
FRASES_R2 = (
    (
        "«POSTV2» o «POSTV» seguido del código de una obra, separado por guion o espacio "
        "(«POSTV2-0489», «POSTV-489», «POSTV2 0593-B»)"
    ),
    "«postventa» o «post-venta» con ese código",
    'Entonces cabecera.obra_codigo es "POSTV2"',
    (
        "el código de la obra reparada es el codigo_imputacion, con 4 cifras y el 0 inicial "
        "(«489» ⇒ «0489»)"
    ),
    "si lleva letra final, consérvala tal como está en el papel («0593-B», «0593B»)",
    "Un número de obra sin ninguna mención de postventa es esa obra, no POSTV2.",
)
#: R4 · D3 = b: el código de la obra contenedor manda en todas las líneas.
#: T11c: el código manuscrito de una línea solo se sustituye en codigo_imputacion.
FRASE_R4 = (
    "En una obra contenedor su código es el codigo_imputacion de TODAS las líneas del "
    "albarán y de sus complementos: en ese campo sustituye al código manuscrito que traiga "
    "una línea."
)
#: Acotación (T11/T11c, decisión del humano 2026-12-15): la regla de R4 solo decide la obra y
#: la imputación; las cifras a mano de precio, neto o importe no son del albarán (GEN-003).
FRASE_ACOTA_R4 = (
    "Esta regla solo decide cabecera.obra_codigo y codigo_imputacion. Las cifras escritas a "
    "mano en las columnas de precio, neto o importe no son precio ni importe del albarán: "
    "esos campos se rellenan con las reglas generales de este prompt."
)
#: Redacciones anteriores de R4 que empujaban a IA1 a leer lo manuscrito de la línea (T11c).
FRASES_R4_RETIRADAS = (
    "también a las que traen un código manuscrito propio",
    "manda sobre cualquier otro código",
    "no cambia cómo se leen el precio, el importe, la cantidad ni los descuentos",
)
#: R3 · la frase de siempre y la excepción.
FRASE_OBRA_DE_SIEMPRE = "obra_codigo: código de 4 números que empieza por 0."
FRASE_R3 = "Excepción: las obras contenedor VAR y POSTV2 (ver «Obras contenedor: VAR y postventa»)."
#: R5 · la única frase nueva de la sección de imputación.
FRASE_R5 = (
    "En una obra contenedor (VAR o POSTV2) manda «Obras contenedor: VAR y postventa»: su "
    "código va a todas las líneas."
)
#: R6 · el correo.
FRASE_NUNCA_LA_PARTIDA = (
    "Del correo SOLO se lee el código de OBRA. NUNCA la partida ni el código de "
    "imputación: esos salen solo del papel."
)
FRASE_R6 = (
    "Única excepción: si el correo designa una obra contenedor con su código («VAR 30», "
    "«POSTV2-0489»), en lectura_correo.obra_codigos va SOLO VAR o POSTV2, y ese código va "
    "a todas las líneas como codigo_imputacion solo si el papel no trae una obra "
    "contenedor con su propio código; si la trae, manda el del papel."
)
FRASES_SECCION = (*FRASES_R1, *FRASES_R2, FRASE_R4, FRASE_ACOTA_R4)


def _plano(texto: str) -> str:
    return re.sub(r"\s+", " ", texto)


def _prompts() -> dict:
    return yaml.safe_load(PROMPTS_REALES.read_text(encoding="utf-8"))


def _task() -> str:
    return _plano(_prompts()[CLAVE_FASE_1]["task"])


def _seccion(texto: str) -> str:
    inicio = texto.index(SECCION)
    return texto[inicio:texto.index(SIGUIENTE, inicio)]


def _seccion_imputacion() -> str:
    task = _task()
    inicio = task.index(IMPUTACION)
    return task[inicio:task.index("## Clasificación del albarán", inicio)]


def _bloque_correo() -> str:
    task = _task()
    inicio = task.index("## Correo con el que llegó el albarán")
    return task[inicio:task.index("## Pie del albarán", inicio)]


class ClienteEspia:
    """Doble de ``LlmVisionClient``: guarda las instructions recibidas."""

    def __init__(self) -> None:
        self.instructions: str | None = None

    def extract_document(self, *, model, instructions, user_text, attachments, response_model):
        self.instructions = instructions
        return DocumentoAlbaran(cabecera={}, lineas=[])


def _servicio(cliente: ClienteEspia) -> AlbaranExtractionService:
    return AlbaranExtractionService(
        providers=[ProviderClientSpec(provider="gemini", model_name="fake-model", client=cliente)],
        prompt_repo=YamlPromptRepository(yaml_path=PROMPTS_REALES),
        schema_registry=SchemaRegistry(),
        revision_rules_repo=RevisionRulesRepository(yaml_path=REGLAS_REALES),
        prompt_key_phase_1=CLAVE_FASE_1,
        obras_activas_provider=None,
    )


def _instructions_fase_1() -> str:
    cliente = ClienteEspia()
    _servicio(cliente).extract_phase_1(attachments=[], provider="gemini", prompt_key=CLAVE_FASE_1)
    return _plano(cliente.instructions or "")


def _claves_fase2() -> tuple[str, ...]:
    claves = {"albaran_revision_fase2_es"}
    for id_familia in cat.familias_documento():
        clave = cat.prompt_fase2_de(id_familia)
        if clave:
            claves.add(clave)
    return tuple(sorted(claves))


def _instructions_fase_2(clave: str) -> str:
    cliente = ClienteEspia()
    _servicio(cliente).review_phase_2(
        attachments=[], provider="gemini", prompt_key=clave,
        phase_1_json={"cabecera": {}, "lineas": []}, sigrid_context=None,
    )
    return _plano(cliente.instructions or "")


# ------------------------------------------------------------------ #
# R1 · la sección, en su sitio, y VAR
# ------------------------------------------------------------------ #
def test_f137_r1_la_seccion_esta_una_vez_entre_obra_codigo_y_la_lista_de_obras():
    task = _task()
    assert task.count(SECCION) == 1
    assert task.index(FRASE_OBRA_DE_SIEMPRE) < task.index(SECCION) < task.index(SIGUIENTE)
    # Justo antes de la lista de obras: entre la sección y ella no hay otra.
    assert "## " not in _seccion(task)[len(SECCION):]


@pytest.mark.parametrize("frase", FRASES_R1)
def test_f137_r1_var_es_obra_y_su_numero_la_partida(frase):
    assert frase in _seccion(_task())


# ------------------------------------------------------------------ #
# R2 · postventa
# ------------------------------------------------------------------ #
@pytest.mark.parametrize("frase", FRASES_R2)
def test_f137_r2_postventa_es_obra_y_la_obra_reparada_su_codigo(frase):
    assert frase in _seccion(_task())


# ------------------------------------------------------------------ #
# R3 · la viñeta obra_codigo conserva su frase y remite a la sección
# ------------------------------------------------------------------ #
def test_f137_r3_vineta_obra_codigo_conserva_su_frase_y_anade_la_excepcion():
    task = _task()
    vineta = task[task.index(FRASE_OBRA_DE_SIEMPRE):task.index(SECCION)]
    assert FRASE_R3 in vineta
    assert "Si tiene puntos SIEMPRE es un codigo de imputacion." in vineta


# ------------------------------------------------------------------ #
# R4 · D3 = b: el código de la obra contenedor, a todas las líneas
# ------------------------------------------------------------------ #
def test_f137_r4_el_codigo_de_la_obra_contenedor_va_a_todas_las_lineas():
    assert FRASE_R4 in _seccion(_task())


def test_f137_r4_la_regla_se_acota_a_obra_e_imputacion_justo_tras_su_vineta():
    """T11 · GEN-003: R4 no debe arrastrar la lectura de precio, importe, cantidad ni descuentos."""
    seccion = _seccion(_task())
    assert seccion.count(FRASE_ACOTA_R4) == 1
    fin_r4 = seccion.index(FRASE_R4) + len(FRASE_R4)
    assert seccion[fin_r4:seccion.index(FRASE_ACOTA_R4)].strip() in ("", "-")
    # Sin regla nueva que valore precios manuscritos (eso es F-140).
    assert "precio manuscrito" not in seccion and "precios manuscritos" not in seccion


def test_f137_t11c_r4_ya_no_arrastra_lo_manuscrito_de_la_linea():
    """T11c · GEN-003: fuera las frases que extendían R4 a todo lo manuscrito de la línea."""
    task = _task()
    for frase in FRASES_R4_RETIRADAS:
        assert frase not in task, frase


# ------------------------------------------------------------------ #
# R5 · la sección de imputación gana UNA frase y conserva el resto
# ------------------------------------------------------------------ #
def test_f137_r5_imputacion_remite_a_la_seccion_con_una_sola_frase():
    seccion = _seccion_imputacion()
    assert FRASE_R5 in seccion
    assert seccion.count("obra contenedor") == 1
    assert "VAR" not in seccion.replace(FRASE_R5, "")


# ------------------------------------------------------------------ #
# R6 · D4 = a: la obra contenedor en el correo
# ------------------------------------------------------------------ #
def test_f137_r6_correo_nunca_la_partida_con_su_unica_excepcion_al_lado():
    bloque = _bloque_correo()
    assert FRASE_NUNCA_LA_PARTIDA in bloque
    assert FRASE_R6 in bloque
    fin = bloque.index(FRASE_NUNCA_LA_PARTIDA) + len(FRASE_NUNCA_LA_PARTIDA)
    assert bloque[fin:bloque.index(FRASE_R6)].strip() == "-"
    assert bloque.count("excepción") == 1


# ------------------------------------------------------------------ #
# R7 · fase 1 y fase 2 reciben la sección entera, sin copia propia
# ------------------------------------------------------------------ #
def test_f137_r7_fase_1_entrega_la_seccion_entera():
    instructions = _instructions_fase_1()
    assert _seccion(_task()) in instructions
    for frase in (*FRASES_SECCION, FRASE_R3, FRASE_R5, FRASE_R6):
        assert frase in instructions


def test_f137_r7_hay_cuatro_prompts_de_fase_2():
    assert len(_claves_fase2()) == 4


@pytest.mark.parametrize("clave", _claves_fase2())
def test_f137_r7_fase_2_recibe_la_seccion_una_sola_vez(clave):
    instructions = _instructions_fase_2(clave)
    assert instructions.count(_seccion(_task())) == 1
    for frase in FRASES_SECCION:
        assert instructions.count(frase) == 1, (clave, frase[:40])


@pytest.mark.parametrize("clave", _claves_fase2())
def test_f137_r7_fase_2_no_lleva_copia_propia(clave):
    task = _plano(_prompts()[clave]["task"])
    assert "{prompt_fase_1}" in task
    assert SECCION not in task
    for frase in FRASES_SECCION:
        assert frase not in task
