# ruesma_comun/contratos/__init__.py
"""Contratos compartidos por los servicios del pipeline de albaranes.

Se reexportan aqui los modelos para que los servicios importen de UN solo
sitio (`from ruesma_comun.contratos import ClasificacionAlbaran`) y no de la
ruta interna de cada modulo.
"""
from ruesma_comun.contratos.clasificacion import ClasificacionAlbaran
from ruesma_comun.contratos.contexto_linea import ContextoLinea
from ruesma_comun.contratos.del_documento import (
    SQL_IDS_CONTRATOS_DEL_DOCUMENTO,
    contrato_del_documento,
    ids_contratos_del_documento,
)
from ruesma_comun.contratos.origen_datos import (
    MOTIVO_REVISION_OBRA_CORREO_AMBIGUA,
    MOTIVO_REVISION_OBRA_CORREO_DISTINTA,
    MOTIVOS_REVISION_ORIGEN,
    OrigenCampo,
    OrigenDatos,
    normalizar_codigo,
)
from ruesma_comun.contratos.pertenencia import contrato_es_del_albaran

__all__ = [
    "MOTIVOS_REVISION_ORIGEN",
    "MOTIVO_REVISION_OBRA_CORREO_AMBIGUA",
    "MOTIVO_REVISION_OBRA_CORREO_DISTINTA",
    "SQL_IDS_CONTRATOS_DEL_DOCUMENTO",
    "ClasificacionAlbaran",
    "ContextoLinea",
    "OrigenCampo",
    "OrigenDatos",
    "contrato_del_documento",
    "contrato_es_del_albaran",
    "ids_contratos_del_documento",
    "normalizar_codigo",
]
