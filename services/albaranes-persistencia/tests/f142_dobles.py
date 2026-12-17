# tests/f142_dobles.py
"""F-142 · dobles en memoria de la búsqueda del contrato (sv3).

Lo comparten la caracterización (``test_f142_caracterizacion.py``, R4) y la
búsqueda con alias (``test_f142_alias_busqueda.py``, R5–R17). Registran en
``llamadas`` el ORDEN de lo que se consulta (caché y Sigrid, con el CIF), que
es lo que fijan R5 y R6. Sin red ni BBDD.
"""
from __future__ import annotations

from domain.models.contrato_models import ContratoEnrichmentResult

DOC = "doc-f142"
OBRA = "0999"
LEIDO = "B10000001"
NOMBRE_LEIDO = "ARIDOS DEL GRUPO, S.L."
ALIAS = "B20000002"
NOMBRE_ALIAS = "HORMIGONES QUE FACTURA, S.L."
OTRO_ALIAS = "B30000003"


def contrato(codigo: str, cif: str, obra: str = OBRA, *, nombre_proveedor: str | None = None,
             pdf: str | None = "contratos/c.pdf", gra: int | None = None) -> ContratoEnrichmentResult:
    """Un contrato de Sigrid (o de la caché) con lo mínimo."""
    return ContratoEnrichmentResult(
        codigo_contrato=codigo, nombre_contrato=f"Contrato {codigo}", fecha_alta_contrato=None,
        fecha_contrato=None, vigencia_desde=None, vigencia_hasta=None, importe_total=None,
        cif_proveedor=cif, nombre_proveedor=nombre_proveedor or f"PROVEEDOR {cif}",
        codigo_obra=obra, nombre_obra=None, gra_rep_ide=gra,
        pdf_sharepoint_relative_path=pdf,
    )


class RepoMem:
    """Merge en memoria con todo lo que usa ``enrich_merge_document``."""

    def __init__(self, *, cif: str | None = LEIDO, obra: str | None = OBRA,
                 nombre: str = NOMBRE_LEIDO, fecha: str = "2026-12-01",
                 falla_aplicar_alias: bool = False) -> None:
        self.cif, self.obra, self.nombre, self.fecha = cif, obra, nombre, fecha
        self.origen = "ia"
        self.seleccion: str | None = None
        self.origen_seleccion: str | None = None
        self.notas: str | None = None
        self.motivos: list[str] = []
        self.contratos: list[ContratoEnrichmentResult] = []
        self.sellos: list[tuple[str | None, str | None, str]] = []
        self.alias_aplicados: list[dict] = []
        self.falla_aplicar_alias = falla_aplicar_alias
        self.eventos: list[str] = []
        #: (F-141 R7) ``desde_cache`` de cada ``upsert_contratos``: la caché
        #: solo vincula (True); la respuesta completa de Sigrid marca bajas.
        self.desde_cache: list[bool] = []

    # --- lectura --------------------------------------------------- #
    def get_merge_cif_and_obra(self, *, document_id):
        return self.cif, self.obra

    def get_merge_fecha(self, *, document_id):
        return self.fecha

    def get_existing_pdf_paths(self, *, document_id):
        return {}

    def get_selected_contrato_codigo(self, *, document_id):
        return self.seleccion

    def get_merge_lines_for_scoring(self, *, document_id):
        return []

    # --- escritura ------------------------------------------------- #
    def append_review_note(self, *, document_id, nota):
        if nota not in (self.notas or ""):
            self.notas = f"{self.notas}\n{nota}" if self.notas else nota

    def remove_review_note_prefix(self, *, document_id, prefijo):
        if not self.notas:
            return
        lineas = [ln for ln in self.notas.splitlines() if not ln.strip().startswith(prefijo)]
        self.notas = "\n".join(lineas).strip() or None

    def upsert_contratos(self, *, document_id, contratos, desde_cache=False):
        # (F-141) Sustituye a ``replace_contratos``: vincula el documento a un
        # contrato único (lo crea si falta); en memoria basta con apuntarlo.
        self.eventos.append("upsert_contratos")
        self.desde_cache.append(desde_cache)
        self.contratos.extend(contratos)

    def set_selected_contrato(self, *, document_id, codigo_contrato, origen=None):
        self.seleccion = codigo_contrato
        if origen is not None:
            self.origen_seleccion = origen

    def update_merge_proveedor_nombre(self, *, document_id, nombre_proveedor):
        self.nombre = nombre_proveedor
        return True

    def sellar_busqueda_contratos(self, *, document_id, cif, obra, resultado):
        self.sellos.append((cif, obra, resultado))

    def aplicar_alias_proveedor(self, *, document_id, cif, nombre, motivo, nota):
        self.eventos.append("aplicar_alias")
        if self.falla_aplicar_alias:
            raise RuntimeError("BBDD caída aplicando el alias")
        self.alias_aplicados.append({"cif": cif, "nombre": nombre, "motivo": motivo, "nota": nota})
        self.cif, self.nombre, self.origen = cif, nombre, "alias"
        if motivo not in self.motivos:
            self.motivos.append(motivo)
        lineas = [ln for ln in (self.notas or "").splitlines() if not ln.startswith("[ALIAS] Proveedor")]
        lineas.append(nota)
        self.notas = "\n".join(lineas).strip()


class Cliente:
    """Sigrid: contratos por CIF (y la obra del doble). Registra el orden."""

    def __init__(self, contratos=(), *, error_con: set[str] | None = None,
                 llamadas: list | None = None) -> None:
        self.contratos = list(contratos)
        self.error_con = set(error_con or ())
        self.llamadas = llamadas if llamadas is not None else []

    def fetch_contratos(self, *, cif_proveedor, codigo_obra_normalizado):
        self.llamadas.append(("sigrid", cif_proveedor))
        if cif_proveedor in self.error_con:
            raise RuntimeError(f"sigrid-api caído con {cif_proveedor}")
        return [
            c for c in self.contratos
            if c.cif_proveedor == cif_proveedor and c.codigo_obra == codigo_obra_normalizado
        ]


class Cache:
    """Caché global de contratos: un hit por (obra, CIF). Registra el orden."""

    def __init__(self, hits: dict[tuple[str, str], ContratoEnrichmentResult] | None = None,
                 *, llamadas: list | None = None) -> None:
        self.hits = dict(hits or {})
        self.llamadas = llamadas if llamadas is not None else []
        self.upserts: list[ContratoEnrichmentResult] = []
        self.pdf_paths_pedidos: list[str] = []

    def find_active_contrato(self, *, codigo_obra, cif_proveedor, fecha_albaran_yyyymmdd):
        self.llamadas.append(("cache", cif_proveedor))
        return self.hits.get((codigo_obra, cif_proveedor))

    def get_pdf_paths_for_codigos(self, *, codigo_obra, cif_proveedor, codigos):
        self.pdf_paths_pedidos.append(cif_proveedor)
        return {}

    def upsert_contratos(self, *, contratos):
        """Como la caché real: lo escrito sirve de hit a la siguiente."""
        self.upserts.extend(contratos)
        for c in contratos:
            self.hits[(c.codigo_obra, c.cif_proveedor)] = c


class Alias:
    """Puerto de alias: pares fijos o un fallo."""

    def __init__(self, alias: dict[str, list[str]] | None = None, *, error: bool = False) -> None:
        self.alias = dict(alias or {})
        self.error = error
        self.consultas: list[str] = []

    def alias_de(self, cif):
        self.consultas.append(cif)
        if self.error:
            raise RuntimeError("tabla proveedor_alias ilegible")
        return list(self.alias.get(cif, []))


def servicio(repo, cliente, *, cache=None, alias=None, pdf_storage=None):
    from application.services.contrato_enrichment_service import ContratoEnrichmentService

    kwargs = {"client": cliente, "repository": repo, "cache": cache, "pdf_storage": pdf_storage}
    if alias is not None:
        kwargs["alias"] = alias
    return ContratoEnrichmentService(**kwargs)
