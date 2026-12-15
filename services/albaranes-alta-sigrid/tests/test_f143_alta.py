# tests/test_f143_alta.py
"""F-143 · sv9: registrar sin las filas incompletas y dejarlo apuntado.

- Caracterización (T1): lo que hace HOY sv9 con el 60720 (omite la sintética
  de importe nulo sin rastro), con Q nula e importe (``cantidad_no_valida``) y
  con un documento completo (base de R19).
- R13: ``lineas_a_registrar`` usa ``va_a_sigrid``.
- R14: un aviso ``linea_sin_cantidad_o_importe`` por fila omitida en todo
  resultado guardado tras leer los datos.
- R15: ``manual``/``no_contract`` con alguna fila nula ya no es ``no_valorado``.
- R16: sin ninguna fila que vaya, ``sin_lineas``.
- R18: importe 0, como hoy. R19: documento completo, igual que hoy.

Puro y con dobles (``f053_fakes``): sin red ni BBDD.
"""
from __future__ import annotations

from application.alta_sigrid_service import AltaSigridService
from domain.models.alta_models import AccionAlta, EstadoAlta, ModoAlta, Motivo, PeticionAlbaran
from domain.services.validador_alta import validar_y_construir
from tests.f053_datos import CONFIG, HOY, USU, datos, sin_vincular, vinculada
from tests.f053_fakes import AHORA, DESDE, ESPERA, PdfFalso, RepoFalso, SigridFalso, previa_ok

#: El 60720 con datos sintéticos: dos filas valoradas y la sintética del
#: incremento por descarga, con Q y sin importe (sin tarifa en el contrato).
SINTETICA_SIN_TARIFA = vinculada(
    3, merge_line_id=None, line_index=None, importe_calculado=None,
    descripcion_linea="INCREMENTO POR EXCESO DE TIEMPO DE DESCARGA",
)
D_60720 = datos(vinculada(1), vinculada(2), SINTETICA_SIN_TARIFA)
#: Documento completo: la base de R19.
D_COMPLETO = datos(vinculada(1), sin_vincular(2, codigo_partida_final=None))


def _validar(d):
    return validar_y_construir(d, CONFIG, HOY, USU)


def _servicio(repo, sigrid, modo=ModoAlta.SIMULACION):
    return AltaSigridService(
        repo=repo, sigrid=sigrid, pdf=PdfFalso(), config=CONFIG, usuario_respaldo=USU,
        modo=modo, desde=DESDE, espera=ESPERA, tolerancia_eur=0.05,
        avisos_bloqueantes=frozenset({"producto_sin_historico"}), reloj=lambda: AHORA,
    )


def _procesar(d, modo=ModoAlta.SIMULACION):
    peticion = _validar(d)
    sigrid = SigridFalso(
        previa=previa_ok(peticion) if isinstance(peticion, PeticionAlbaran) else None,
    )
    repo = RepoFalso()
    doc = repo.anadir(d)
    _servicio(repo, sigrid, modo).procesar(doc, AccionAlta.ALTA)
    return repo.ultimo(doc), sigrid


# ------------------------------------------------------------------ #
# T1 · caracterización (lo de hoy, antes de F-143)
# ------------------------------------------------------------------ #
def test_f143_caracterizacion_60720_hoy_omite_la_sintetica_sin_rastro():
    resultado, _ = _procesar(D_60720)
    assert resultado.estado is EstadoAlta.SIMULADO
    assert [l["referencia_linea"] for l in resultado.peticion["lineas"]] == ["1", "2"]
    assert resultado.avisos == ()


def test_f143_caracterizacion_q_nula_con_importe_hoy_da_cantidad_no_valida():
    d = datos(vinculada(1), sin_vincular(2, cantidad_albaran=None))
    assert _validar(d) == [Motivo("cantidad_no_valida", "", "2")]


def test_f143_caracterizacion_documento_completo():
    peticion = _validar(D_COMPLETO)
    assert isinstance(peticion, PeticionAlbaran)
    assert [l.referencia_linea for l in peticion.lineas] == ["1", "2"]
    resultado, _ = _procesar(D_COMPLETO)
    assert resultado.estado is EstadoAlta.SIMULADO
    assert resultado.avisos == ()
    assert resultado.motivos == ()
