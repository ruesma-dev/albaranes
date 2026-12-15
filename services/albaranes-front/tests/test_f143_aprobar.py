# tests/test_f143_aprobar.py
"""F-143 · sv4: aprobar no se para por una fila incompleta.

- Caracterización (T1): lo que hace HOY sv4 con el 60720 (rechaza con
  «Líneas sin cantidad o importe: 3»).
- R4–R7: se aprueba si queda alguna fila visible completa; con todas
  incompletas, no; las demás guardas, igual; regresión del 60720.
- R12: el mensaje de «Aprobar» del listado. R18–R20: lo que no cambia.

Repositorio real sobre SQLite (``f065_bbdd``: el albarán de METALFIRE con sus
filas 11, 12 y 13) y portal con un servicio falso. Sin red ni BBDD real.
"""
from __future__ import annotations

import pytest
from f053_sv4_bbdd import foto
from f065_bbdd import DOC, construir, documento, ejecutar, linea, repositorio
from sqlalchemy.orm import Session


def _motor_60720():
    """El 60720 con datos sintéticos: valoración ``ok`` con tres filas
    visibles; la tercera, sintética del incremento por descarga, con Q y sin
    importe (``modifier_identified_no_tariff``). La blanca 703 se queda sin
    fila (no se pinta ni numera)."""
    motor = construir()
    ejecutar(motor, "DELETE FROM albaran_line_valuations WHERE id = 13")
    with Session(motor) as s:
        linea(s, id=14, merge_line_id=None, parent_merge_line_id=702,
              line_kind="synthetic_modifier", matched_contrato_line_id=502,
              cantidad_albaran=10.0, cantidad_convertida=10.0, importe_calculado=None,
              precio_unitario_final=None, codigo_partida_final="01.02",
              descripcion_linea="INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA",
              review_reasons_json='["inherited_from_base_line", '
                                  '"modifier_identified_no_tariff"]')
        s.commit()
    return motor


# =================================================================== #
# T1 · caracterización (lo de hoy, antes de F-143)
# =================================================================== #
def test_f143_caracterizacion_60720_hoy_no_se_aprueba():
    from domain.models.review_models import LineasIncompletasError

    motor = _motor_60720()
    antes = foto(motor)

    with pytest.raises(LineasIncompletasError) as error:
        repositorio(motor).set_approved(document_id=DOC, approved=True, approved_by="ana")

    assert error.value.aviso == "Líneas sin cantidad o importe: 3"
    assert foto(motor) == antes
    assert documento(motor)["approved"] in (0, False)
