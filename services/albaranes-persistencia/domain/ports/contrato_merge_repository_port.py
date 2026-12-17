# domain/ports/contrato_merge_repository_port.py
from __future__ import annotations

from typing import Protocol

from domain.models.contrato_models import ContratoEnrichmentResult


class ContratoMergeRepository(Protocol):
    """Puerto mínimo que necesitan los servicios de
    enrichment/refetch de contratos.

    ``SqlAlchemyAlbaranRepository`` lo cumple por duck-typing al exponer
    estos métodos. Cubre dos casos de uso:

      A) Enrichment automático (pipeline): se ejecuta cuando llega un
         albarán nuevo y lee CIF + obra del envelope.
      B) Refetch manual (portal): se ejecuta cuando el revisor cambia
         CIF u obra y pulsa "Volver a buscar".

    Ambos casos comparten primitiva: ``upsert_contratos`` (un contrato por
    contrato de Sigrid y un vínculo por documento, F-141; idempotente). La auto-selección post-refetch usa
    ``set_selected_contrato`` y se consulta el resultado con
    ``get_selected_contrato_codigo``.
    """

    def get_merge_cif_and_obra(
        self,
        *,
        document_id: str,
    ) -> tuple[str | None, str | None]:
        """Devuelve (proveedor_cif, obra_codigo) del merge, o (None, None)."""
        ...

    def aplicar_alias_proveedor(
        self,
        *,
        document_id: str,
        cif: str,
        nombre: str,
        motivo: str,
        nota: str,
    ) -> None:
        """(F-142 · R8) Pasa el merge al alias en UNA transaccion: CIF y
        razon social de Sigrid, origen ``alias``, motivos de proveedor
        caducados fuera, ``motivo`` sin duplicar y la nota ``[ALIAS]
        Proveedor`` sustituyendo a la anterior. No toca ``review_required``
        ni la fila cruda. Lanza ``KeyError`` si el documento no existe.
        """
        ...

    def get_existing_pdf_paths(
        self,
        *,
        document_id: str,
    ) -> dict[str, tuple[int | None, str | None, str | None]]:
        """Mapa ``codigo_contrato → (gra_rep_ide, relative_path, web_url)``.

        Usado para evitar re-subir el mismo PDF si la versión no ha
        cambiado. Si el documento no tiene contratos devuelve ``{}``.
        """
        ...

    def upsert_contratos(
        self,
        *,
        document_id: str,
        contratos: list[ContratoEnrichmentResult],
        desde_cache: bool = False,
    ) -> None:
        """(F-141) Guarda cada contrato UNA sola vez y vincula el documento.

        Identidad: ``sigrid_ide`` o, sin él, (código, CIF, obra). Si el
        contrato existe se actualiza en su sitio (con ``desde_cache`` solo se
        vincula, R7); si no, se crea sin ``document_id``. Las líneas se
        actualizan por (``contrato_id``, ``sigrid_ide``) sin cambiar su id y,
        con la respuesta completa de Sigrid (``desde_cache=False``), las que
        no vienen se marcan ``baja_en_sigrid_utc``. NUNCA se borra nada.

        Persiste ``gra_rep_ide`` pero NO los paths de SharePoint —
        esos se actualizan después vía ``update_contrato_pdf_paths``.
        """
        ...

    def replace_contratos(
        self,
        *,
        document_id: str,
        contratos: list[ContratoEnrichmentResult],
    ) -> None:
        """Alias DEPRECADO de :meth:`upsert_contratos`.

        Se mantiene en el port por compatibilidad con código antiguo
        que aún lo invoque. La implementación debe delegar en
        ``upsert_contratos`` (eso es lo que hace el repo concreto).
        """
        ...

    def update_contrato_pdf_paths(
        self,
        *,
        document_id: str,
        codigo_contrato: str,
        relative_path: str | None,
        web_url: str | None,
    ) -> None:
        """Actualiza los paths del PDF del contrato del documento con ese
        código (F-141: el contrato es único, se actualiza por su id)."""
        ...

    def set_selected_contrato(
        self,
        *,
        document_id: str,
        codigo_contrato: str | None,
    ) -> None:
        """Fija selected_contrato_codigo en el merge. None = deseleccionar."""
        ...

    def get_selected_contrato_codigo(
        self,
        *,
        document_id: str,
    ) -> str | None:
        """Devuelve el código del contrato actualmente seleccionado.

        ``None`` si no hay selección (ej. el albarán tiene 0 ó >1
        contratos y aún no se ha elegido manualmente). Levanta ``KeyError``
        si el documento no existe en ``albaran_documents_merge``.
        """
        ...

    def get_pertenencia_seleccion(
        self,
        *,
        document_id: str,
    ) -> tuple[str | None, list[tuple[str | None, str | None]]]:
        """(F-115 R2) El contrato seleccionado y los ``(cif_proveedor,
        codigo_obra)`` de sus filas en ``albaran_contratos_merge``: las del
        documento; si no hay ninguna, las de ese código en cualquier
        documento (como el detalle de sv4). Sin selección (o sin documento)
        ⇒ ``(None, [])``; selección sin ninguna fila ⇒ ``(codigo, [])``.
        """
        ...

    def clear_selected_contrato(
        self,
        *,
        document_id: str,
    ) -> None:
        """(F-115 R2) Pone a NULL ``selected_contrato_codigo`` y
        ``selected_contrato_origen`` del merge."""
        ...

    def update_merge_proveedor_nombre(
        self,
        *,
        document_id: str,
        nombre_proveedor: str,
    ) -> bool:
        """Sobrescribe ``proveedor_nombre`` de la cabecera con la razón
        social canónica de Sigrid (``prv.raz``) obtenida al resolver el
        contrato por CIF. Devuelve True si cambió el valor, False si fue
        no-op (nombre vacío o idéntico). Levanta ``KeyError`` si el
        documento no existe.
        """
        ...

    def sellar_busqueda_contratos(
        self,
        *,
        document_id: str,
        cif: str | None,
        obra: str | None,
        resultado: str,
    ) -> None:
        """Sella el rastro de la última búsqueda de contratos (F-052 · R20,
        R21): CIF y obra normalizados con los que se buscó, ``resultado``
        (uno de ``RESULTADOS_BUSQUEDA_CONTRATOS``) y la fecha UTC, que pone
        la implementación. Lo lee sv4 para decir si lo que ve está buscado.
        Levanta ``ValueError`` con un resultado desconocido.
        """
        ...
