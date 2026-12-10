# infrastructure/sigrid/sigrid_api_alta_client.py
"""Cliente HTTP de sigrid-api para sv9 (F-053; contrato F-009 v8.2, ``13fd99d``).

Solo tres rutas (R33): ``POST /api/sql/read`` (altas a mano, anulación, el
login de ``dbo.usu`` (v8) y, F-069, el empleado de ``dbo.emp``),
``POST /api/sigrid/albaran`` en modo extendido (previa y grabación) y
``POST /api/sigrid/concepto-grafico`` (adjunto). Nunca la escritura genérica de
SQL, ni el modo clásico, ni el alta directa.

Reintentos (R24) con tenacity y espera exponencial ante fallos transitorios
(5xx, tiempo agotado, conexión) en lecturas, previa y adjunto. La GRABACIÓN
(``commit=true``) va una sola vez, sin reintento, con un cliente de 240 s de
timeout (> 230 s del balanceador de sigrid-api): si no hay respuesta, el alta
queda ``incierto`` y se retoma tras la Espera con la misma petición.

Sin secretos en el log (R35): ni la clave (cabecera ``x-functions-key``), ni
el PDF, ni los cuerpos de las respuestas; solo ruta, estado HTTP y códigos.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
from typing import Any

import httpx
from ruesma_comun.sigrid import PoliticaTruncado, comprobar_truncado
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from domain.models.alta_models import (
    AlbaranSigrid,
    EmpleadoSigrid,
    ErrorAlta,
    PeticionAlbaran,
    RespuestaAlta,
    ResultadoAdjunto,
    TipoFallo,
)
from domain.ports.sigrid_alta_port import SigridAltaPort
from domain.services.validador_alta import (
    SEPARADORES_REFERENCIA,
    anio_natural,
    normalizar_referencia,
)

logger = logging.getLogger(__name__)

_LOG = "[sv9-alta][sigrid-api]"

RUTA_SQL_READ = "/api/sql/read"
RUTA_ALBARAN = "/api/sigrid/albaran"
RUTA_CONCEPTO_GRAFICO = "/api/sigrid/concepto-grafico"

#: R14: albaranes de compra con el mismo CIF y número del proveedor y otra
#: referencia externa (altas a mano). Design §6. v8 (U6): ``entref`` se teclea
#: a mano en formato libre; se compara normalizado (mayúsculas, sin los
#: ``SEPARADORES_REFERENCIA``) con el número normalizado igual en Python.
_ENTREF_NORMALIZADO = "d.entref"
for _separador in SEPARADORES_REFERENCIA:
    _ENTREF_NORMALIZADO = f"REPLACE({_ENTREF_NORMALIZADO}, '{_separador}', '')"
SQL_BUSCAR_ALBARANES = (
    "SELECT c.ide, c.cod, c.fec FROM dbo.con c JOIN dbo.dca d ON d.ide = c.ide "
    f"WHERE c.tip = 14 AND d.entcif = ? AND UPPER({_ENTREF_NORMALIZADO}) = ? "
    "AND ISNULL(d.synckey, '') <> ?"
)
#: F-136 R1: la misma búsqueda, limitada al AÑO NATURAL de ``fecha_albaran``.
#: La fecha del albarán de Sigrid es ``dca.fecdoc`` y, si es 0 o nula,
#: ``con.fec`` (enteros ``AAAAMMDD``; en Sigrid 0 = sin fecha). Un albarán de
#: Sigrid sin ninguna de las dos no cae en ningún año: no casa. Parámetros
#: extra: ``AAAA0101`` y ``AAAA1231``.
SQL_BUSCAR_ALBARANES_MISMO_ANIO = (
    SQL_BUSCAR_ALBARANES
    + " AND (CASE WHEN ISNULL(d.fecdoc, 0) <> 0 THEN d.fecdoc ELSE ISNULL(c.fec, 0) END)"
    " BETWEEN ? AND ?"
)
#: R28: ¿sigue en Sigrid el albarán de compra?
SQL_EXISTE_CONCEPTO = "SELECT ide FROM dbo.con WHERE ide = ? AND tip = 14"
#: R47 (v8): el login de Sigrid; la MISMA consulta con la que valida sigrid-api
#: (``usuario_no_valido``). Se manda el ``cod`` que devuelve, no el pedido.
SQL_BUSCAR_USUARIO = "SELECT TOP (1) cod FROM dbo.usu WHERE cod = ?"
#: F-069 R9: ¿es el ``empide`` de una Entrada de la Lista un empleado de alta?
SQL_EMPLEADO_DE_ALTA = "SELECT TOP (1) ide FROM dbo.emp WHERE ide = ? AND ISNULL(fecbaj, 0) = 0"
#: F-069 R10 (design §7): los Empleados del correo, los de alta primero. ``traele``
#: es ``text``: sin ``CAST`` no se compara. Con ``TOP (3)`` basta para distinguir
#: uno, varios («3 o más») o solo de baja. El parámetro va recortado y en minúsculas.
SQL_EMPLEADOS_POR_CORREO = (
    "SELECT TOP (3) ide, ISNULL(fecbaj, 0) AS fecbaj FROM dbo.emp WHERE "
    "LOWER(LTRIM(RTRIM(CAST(traele AS varchar(512))))) = ? ORDER BY CASE WHEN "
    "ISNULL(fecbaj, 0) = 0 THEN 0 ELSE 1 END, ide"
)

#: Timeout de la grabación: por encima del corte de 230 s del balanceador.
TIMEOUT_GRABACION_S = 240.0
#: Reintentos (R24) de lecturas, previa y adjunto: intentos y espera
#: exponencial (``base * 2**(n-1)``, con tope). ``main_worker`` los usa para
#: calcular la visibilidad de la cola.
INTENTOS_POR_DEFECTO = 3
ESPERA_BASE_S = 1.0
ESPERA_MAX_S = 30.0
#: ``contip`` de un albarán de compra y clase de gráfico «sin clase».
CONTIP_ALBARAN_COMPRA = 14
GRATIPIDE_SIN_CLASE = 0
MAX_RES = 48
MAX_NOM = 255
MAX_FILAS_BUSQUEDA = 50
#: ``max_rows`` de las lecturas de ``dbo.emp`` (F-069): sigrid-api solo marca
#: ``truncated`` si hay MÁS filas que ``max_rows`` y los ``TOP`` ya las acotan.
MAX_FILAS_EMPLEADOS_CORREO = 3
MAX_FILAS_EMPLEADO_LISTA = 2


class _Transitorio(Exception):
    """5xx: se reintenta (salvo en la grabación)."""

    def __init__(self, respuesta: httpx.Response) -> None:
        super().__init__(f"HTTP {respuesta.status_code}")
        self.respuesta = respuesta


class SigridLecturaError(RuntimeError):
    """Una lectura (``sql/read``) que no se pudo hacer."""


_EXCEPCIONES_TRANSITORIAS = (_Transitorio, httpx.TimeoutException, httpx.TransportError)


class SigridApiAltaClient(SigridAltaPort):
    def __init__(
        self,
        *,
        base_url: str,
        function_key: str,
        database: str,
        timeout_s: float = 60.0,
        timeout_grabacion_s: float = TIMEOUT_GRABACION_S,
        intentos: int = INTENTOS_POR_DEFECTO,
        espera_base_s: float = ESPERA_BASE_S,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not base_url:
            raise ValueError("SigridApiAltaClient requiere base_url")
        if not function_key:
            raise ValueError("SigridApiAltaClient requiere la clave de sigrid-api")
        if not database:
            raise ValueError("SigridApiAltaClient requiere database")
        self._base_url = base_url.rstrip("/")
        self._clave = function_key
        self._database = database
        self._timeout = float(timeout_s)
        self._timeout_grabacion = float(timeout_grabacion_s)
        self._intentos = max(1, int(intentos))
        self._espera_base = float(espera_base_s)
        self._transport = transport
        logger.info(
            "%s base_url=%s database=%s timeout=%ss grabacion=%ss intentos=%s",
            _LOG, self._base_url, database, self._timeout, self._timeout_grabacion,
            self._intentos,
        )

    def __repr__(self) -> str:  # sin la clave
        return f"SigridApiAltaClient(base_url={self._base_url!r}, database={self._database!r})"

    # ------------------------------------------------------------------ #
    # HTTP
    # ------------------------------------------------------------------ #
    def _post(self, ruta: str, cuerpo: dict[str, Any], timeout: float) -> httpx.Response:
        cabeceras = {"x-functions-key": self._clave, "Content-Type": "application/json"}
        with httpx.Client(timeout=timeout, transport=self._transport) as cliente:
            respuesta = cliente.post(f"{self._base_url}{ruta}", json=cuerpo, headers=cabeceras)
        logger.info("%s POST %s -> %s", _LOG, ruta, respuesta.status_code)
        return respuesta

    def _post_con_reintentos(self, ruta: str, cuerpo: dict[str, Any]) -> httpx.Response:
        """POST con reintentos ante 5xx, tiempo agotado y conexión (R24).

        Agotados, relanza la última excepción transitoria."""

        def intento() -> httpx.Response:
            respuesta = self._post(ruta, cuerpo, self._timeout)
            if respuesta.status_code >= 500:
                raise _Transitorio(respuesta)
            return respuesta

        reintentos = Retrying(
            stop=stop_after_attempt(self._intentos),
            wait=wait_exponential(multiplier=self._espera_base, max=ESPERA_MAX_S),
            retry=retry_if_exception_type(_EXCEPCIONES_TRANSITORIAS),
            before_sleep=lambda estado: logger.warning(
                "%s %s intento %s fallido (%s); reintento", _LOG, ruta,
                estado.attempt_number, type(estado.outcome.exception()).__name__,
            ),
            reraise=True,
        )
        return reintentos(intento)

    # ------------------------------------------------------------------ #
    # sql/read
    # ------------------------------------------------------------------ #
    def _leer(self, sql: str, parametros: list[Any], etiqueta: str, max_filas: int) -> list[dict]:
        cuerpo = {
            "database": self._database, "sql": sql, "parameters": parametros,
            "timeout_seconds": int(self._timeout), "max_rows": max_filas,
        }
        try:
            respuesta = self._post_con_reintentos(RUTA_SQL_READ, cuerpo)
        except _EXCEPCIONES_TRANSITORIAS as exc:
            raise SigridLecturaError(f"sql/read [{etiqueta}] sin respuesta: {exc!r}") from exc
        if respuesta.status_code != 200:
            raise SigridLecturaError(f"sql/read [{etiqueta}] HTTP {respuesta.status_code}")
        datos = _json_o_none(respuesta)
        if not isinstance(datos, dict) or datos.get("ok") is not True:
            raise SigridLecturaError(f"sql/read [{etiqueta}] respuesta no válida")
        comprobar_truncado(datos, politica=PoliticaTruncado.NO_TOLERA, etiqueta=etiqueta,
                           logger=logger)
        columnas = [str(c).lower() for c in datos.get("columns") or []]
        return [dict(zip(columnas, fila, strict=False)) for fila in datos.get("rows") or []]

    def buscar_albaranes(
        self, cif: str, referencia: str, referencia_externa: str,
        fecha_albaran: int | None = None,
    ) -> list[AlbaranSigrid]:
        numero = normalizar_referencia(referencia)
        if not numero:
            # Solo separadores: casaría con cualquier ``entref`` vacío.
            return []
        sql: str = SQL_BUSCAR_ALBARANES
        parametros: list[Any] = [cif, numero, referencia_externa]
        anio = anio_natural(fecha_albaran)
        if anio is not None:
            # F-136 R1: solo el mismo año natural; sin fecha válida, como antes.
            sql = SQL_BUSCAR_ALBARANES_MISMO_ANIO
            parametros += [anio * 10000 + 101, anio * 10000 + 1231]
        filas = self._leer(sql, parametros, "f053-altas-a-mano", MAX_FILAS_BUSQUEDA)
        return [
            AlbaranSigrid(
                ide=int(f["ide"]), cod=str(f.get("cod") or ""),
                fec=None if f.get("fec") is None else int(f["fec"]),
            )
            for f in filas
        ]

    def existe_concepto(self, ide: int) -> bool:
        return bool(self._leer(SQL_EXISTE_CONCEPTO, [int(ide)], "f053-anulacion", 2))

    def buscar_usuario(self, cod: str) -> str | None:
        filas = self._leer(SQL_BUSCAR_USUARIO, [cod], "f053-usuario", 2)
        encontrado = str(filas[0].get("cod") or "").strip() if filas else ""
        return encontrado or None

    def buscar_empleados_por_correo(self, correo: str) -> list[EmpleadoSigrid]:
        # El correo solo viaja como parámetro: nunca al log (F-069 R18).
        filas = self._leer(
            SQL_EMPLEADOS_POR_CORREO, [(correo or "").strip().lower()],
            "f069-empleado-correo", MAX_FILAS_EMPLEADOS_CORREO,
        )
        return empleados_de_filas(filas)

    def empleado_de_alta(self, ide: int) -> bool:
        return bool(self._leer(
            SQL_EMPLEADO_DE_ALTA, [int(ide)], "f069-empleado-lista", MAX_FILAS_EMPLEADO_LISTA,
        ))

    # ------------------------------------------------------------------ #
    # sigrid/albaran
    # ------------------------------------------------------------------ #
    def alta_albaran(self, peticion: PeticionAlbaran, commit: bool) -> RespuestaAlta | ErrorAlta:
        cuerpo = {"database": self._database, **peticion.a_dict(), "commit": bool(commit)}
        try:
            if commit:
                # Grabación: UNA vez, sin reintento (R20, R24).
                respuesta = self._post(RUTA_ALBARAN, cuerpo, self._timeout_grabacion)
            else:
                respuesta = self._post_con_reintentos(RUTA_ALBARAN, cuerpo)
        except _Transitorio as exc:
            respuesta = exc.respuesta
        except httpx.TimeoutException:
            return ErrorAlta(tipo=TipoFallo.TIEMPO_AGOTADO, mensaje="tiempo agotado")
        except httpx.TransportError as exc:
            return ErrorAlta(tipo=TipoFallo.CONEXION, mensaje=type(exc).__name__)
        resultado = _respuesta_alta(respuesta)
        if isinstance(resultado, ErrorAlta):
            logger.info("%s sigrid/albaran commit=%s fallo=%s codigo=%s", _LOG, commit,
                        resultado.tipo.value, resultado.codigo)
        else:
            logger.info("%s sigrid/albaran commit=%s estado=%s cod=%s", _LOG, commit,
                        resultado.estado, resultado.cod)
        return resultado

    # ------------------------------------------------------------------ #
    # concepto-grafico
    # ------------------------------------------------------------------ #
    def adjuntar_pdf(
        self, con_ide: int, nombre: str, contenido: bytes, *, usu: str,
    ) -> ResultadoAdjunto:
        cuerpo = {
            "database": self._database,
            "conide": int(con_ide),
            "contip": CONTIP_ALBARAN_COMPRA,
            "gratipide": GRATIPIDE_SIN_CLASE,
            "res": nombre[:MAX_RES],
            "nom": nombre[:MAX_NOM],
            "usu": usu,
            "contenido_base64": base64.b64encode(contenido).decode("ascii"),
            "sha256": hashlib.sha256(contenido).hexdigest(),
            "commit": True,
        }
        try:
            respuesta = self._post_con_reintentos(RUTA_CONCEPTO_GRAFICO, cuerpo)
        except _Transitorio as exc:
            return ResultadoAdjunto(False, codigo=f"http_{exc.respuesta.status_code}")
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            return ResultadoAdjunto(False, codigo=type(exc).__name__)
        datos = _json_o_none(respuesta)
        datos = datos if isinstance(datos, dict) else {}
        if respuesta.status_code != 200:
            detalles = datos.get("details") if isinstance(datos.get("details"), dict) else {}
            return ResultadoAdjunto(
                False, codigo=detalles.get("codigo") or f"http_{respuesta.status_code}",
                mensaje=str(datos.get("error") or "")[:200],
            )
        colgado = datos.get("ok") is True and bool(datos.get("committed") or datos.get("idempotente"))
        grafico = datos.get("grafico") if isinstance(datos.get("grafico"), dict) else {}
        # El ``gra`` de NEGOCIO (el que ``rcg`` enlaza con el ``con``): ``GraficoPreview``
        # no trae ``ide``, sino ``ide_documental`` e ``ide_negocio``, y en la respuesta
        # idempotente solo viene el de negocio (sigrid-api ``13fd99d``).
        gra_ide = grafico.get("ide_negocio")
        logger.info("%s concepto-grafico colgado=%s", _LOG, colgado)
        return ResultadoAdjunto(
            colgado, gra_ide=None if gra_ide is None else int(gra_ide),
            codigo=None if colgado else "no_escrito",
        )


# ---------------------------------------------------------------------- #
# Traducción de respuestas
# ---------------------------------------------------------------------- #
def _json_o_none(respuesta: httpx.Response) -> Any:
    try:
        return respuesta.json()
    except (json.JSONDecodeError, ValueError):
        return None


def _respuesta_alta(respuesta: httpx.Response) -> RespuestaAlta | ErrorAlta:
    status = respuesta.status_code
    datos = _json_o_none(respuesta)
    if status == 200:
        if not isinstance(datos, dict) or datos.get("ok") is not True:
            return ErrorAlta(tipo=TipoFallo.RESPUESTA_INVALIDA, status=200,
                             mensaje="200 sin JSON válido u ok=false")
        return RespuestaAlta.desde_cuerpo(datos)
    if status >= 500:
        return ErrorAlta(tipo=TipoFallo.SERVIDOR, status=status, mensaje=f"HTTP {status}")
    datos = datos if isinstance(datos, dict) else {}
    if status == 400:
        detalles = datos.get("details") if isinstance(datos.get("details"), dict) else {}
        lineas = detalles.get("lineas") if isinstance(detalles.get("lineas"), list) else []
        return ErrorAlta(
            tipo=TipoFallo.RECHAZO, status=400,
            codigo=detalles.get("codigo") or None,
            lineas=tuple(l for l in lineas if isinstance(l, dict)),
            mensaje=str(datos.get("error") or "")[:500],
        )
    tipo = TipoFallo.AUTORIZACION if status in (401, 403) else TipoFallo.CLIENTE
    return ErrorAlta(tipo=tipo, status=status, mensaje=f"HTTP {status}")


def empleados_de_filas(filas: list[dict]) -> list[EmpleadoSigrid]:
    """Filas de :data:`SQL_EMPLEADOS_POR_CORREO` (columnas en minúsculas) a
    empleados: de alta si ``fecbaj`` es 0 o nulo. La usa también el script de
    medición de F-069 (R25), para medir lo mismo que hará sv9."""
    return [
        EmpleadoSigrid(ide=int(f["ide"]), de_alta=int(f.get("fecbaj") or 0) == 0)
        for f in filas
    ]


def construir_desde_settings(settings: Any, *, transport: httpx.BaseTransport | None = None,
                             ) -> SigridApiAltaClient:
    """El cliente con la configuración de sv9 (``config.settings.Settings``)."""
    return SigridApiAltaClient(
        base_url=settings.sigrid_api_base_url,
        function_key=settings.sigrid_api_function_key,
        database=settings.sigrid_api_database,
        timeout_s=settings.sigrid_api_timeout_s,
        transport=transport,
    )
