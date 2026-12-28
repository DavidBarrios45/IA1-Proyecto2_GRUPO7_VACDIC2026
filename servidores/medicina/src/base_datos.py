"""Cliente MCP de Medicina hacia el servidor de Base de datos (:8004).

Firma un token de SERVICIO 
con el secreto JWT compartido, se conecta por Streamable HTTP al endpoint /mcp
de Base de datos y llama a la tool `consultar` con un SELECT sobre la vista
`farmacia.v_inventario_actual`.

El token de servicio lleva rol 'farmaceutico', user_id 'svc:medicina' y
servicio 'medicina'; Base de datos lo reconoce y lo mapea al usuario de
PostgreSQL con permisos de solo lectura del farmacéutico. El modelo nunca ve
este token: lo emite y lo usa el servidor.
"""

import os
import unicodedata
from time import time
from typing import Any, Optional

import httpx
import jwt
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

# Vista pública del contrato de Base de datos (docs/tecnica/vistas-sql.md).
VISTA_INVENTARIO = "farmacia.v_inventario_actual"


def _escapar(texto: str) -> str:
    """Escapa comillas simples para incrustar un literal en SQL de forma segura."""
    return texto.replace("'", "''")


def _patron(texto: str) -> str:
    """Patrón LIKE sin tildes ni «de»: 'sales rehidratacion' encuentra
    'sales de rehidratación'."""
    plano = unicodedata.normalize("NFKD", texto.lower())
    plano = "".join(c for c in plano if not unicodedata.combining(c))
    palabras = [p for p in plano.split() if p != "de"] or [plano]
    return "%" + "%".join(_escapar(p) for p in palabras) + "%"


def _sin_tildes(columna: str) -> str:
    return f"translate(lower({columna}), 'áéíóúü', 'aeiouu')"


class ClienteBaseDatos:
    """Cliente MCP hacia el servidor de Base de datos con token de servicio."""

    def __init__(self, secreto: str, url: str, timeout: float = 10.0):
        if not secreto:
            raise ValueError(
                "ClienteBaseDatos necesita el secreto JWT compartido (JWT_SECRET)."
            )
        self._secreto = secreto
        self._url = url
        self._timeout = timeout

    def _token_servicio(self) -> str:
        """Firma el token de servicio que Base de datos espera de Medicina.

        Claves obligatorias del contrato: rol, user_id, servicio, cliente_id y
        sucursal_id (estas dos últimas nulas porque es un servicio, no un cliente).
        """
        claims = {
            "rol": "farmaceutico",
            "user_id": "svc:medicina",
            "servicio": "medicina",
            "cliente_id": None,
            "sucursal_id": None,
            "exp": int(time()) + 300,
        }
        return jwt.encode(claims, self._secreto, algorithm="HS256")

    def _sql_existencias(self, medicamento: str, sucursal_id: Optional[int]) -> str:
        """Construye el SELECT de inventario. El nombre del medicamento se escapa;
        sucursal_id ya viene validado como entero, así que no hay inyección."""
        patron = _patron(medicamento)
        sql = (
            "SELECT producto_id, producto, principio_activo, laboratorio, "
            "presentacion, requiere_receta, sucursal_id, sucursal, "
            "estado_sucursal, fecha_inventario, existencias "
            f"FROM {VISTA_INVENTARIO} "
            f"WHERE ({_sin_tildes('producto')} LIKE '{patron}' "
            f"OR {_sin_tildes('principio_activo')} LIKE '{patron}')"
        )
        if sucursal_id is not None:
            sql += f" AND sucursal_id = {int(sucursal_id)}"
        sql += " ORDER BY existencias DESC, sucursal_id"
        return sql

    @staticmethod
    def _leer_resultado(respuesta: Any) -> dict:
        """Extrae el ResultadoConsulta de la respuesta MCP de Base de datos.

        El SDK de Go publica la salida estructurada; si no viniera, se cae al
        JSON del primer contenido de texto."""
        datos = getattr(respuesta, "structuredContent", None)
        if isinstance(datos, dict) and datos:
            return datos
        import json

        return json.loads(respuesta.content[0].text)

    async def revisar_existencias(
        self, medicamento: str, sucursal_id: Optional[int] = None
    ) -> dict:
        """Consulta el inventario de un medicamento en Base de datos por MCP.

        Devuelve un resumen: si está disponible, el total de existencias y el
        detalle por sucursal. No decide precios ni permisos: eso lo aplica la base.
        """
        sql = self._sql_existencias(medicamento, sucursal_id)
        headers = {"Authorization": f"Bearer {self._token_servicio()}"}
        async with httpx.AsyncClient(headers=headers, timeout=self._timeout) as http:
            async with streamable_http_client(self._url, http_client=http) as (
                leer,
                escribir,
                _,
            ):
                async with ClientSession(leer, escribir) as sesion:
                    await sesion.initialize()
                    respuesta = await sesion.call_tool(
                        "consultar", {"sql": sql, "limite": 100}
                    )

        if getattr(respuesta, "isError", False):
            texto = respuesta.content[0].text if respuesta.content else "desconocido"
            return {
                "medicamento": medicamento,
                "sucursal_id": sucursal_id,
                "disponible": None,
                "mensaje": f"Base de datos rechazó la consulta: {texto}",
            }

        resultado = self._leer_resultado(respuesta)
        filas = resultado.get("filas") or []
        sucursales = [
            {
                "sucursal_id": fila.get("sucursal_id"),
                "sucursal": fila.get("sucursal"),
                "producto_id": fila.get("producto_id"),
                "producto": fila.get("producto"),
                "presentacion": fila.get("presentacion"),
                "requiere_receta": fila.get("requiere_receta"),
                "existencias": fila.get("existencias"),
            }
            for fila in filas
        ]
        por_producto: dict[tuple, dict] = {}
        for fila in filas:
            clave = (fila.get("producto_id"), fila.get("producto"), fila.get("presentacion"))
            item = por_producto.setdefault(
                clave,
                {
                    "producto_id": fila.get("producto_id"),
                    "producto": fila.get("producto"),
                    "presentacion": fila.get("presentacion"),
                    "existencias": 0,
                },
            )
            item["existencias"] += int(fila.get("existencias") or 0)
        resumen_productos = list(por_producto.values())
        total = sum(int(fila.get("existencias") or 0) for fila in filas)
        salida = {
            "medicamento": medicamento,
            "sucursal_id": sucursal_id,
            "disponible": total > 0,
            "existencias_por_producto": resumen_productos,
            "sucursales": sucursales,
            "num_filas": resultado.get("num_filas", len(filas)),
        }
        if len(resumen_productos) > 1:
            salida["aviso"] = (
                "Coinciden varios productos distintos: reporta cada uno por separado "
                "y no sumes sus existencias en una sola cifra."
            )
        else:
            salida["existencias_total"] = total
        return salida


def desde_entorno(secreto: str) -> ClienteBaseDatos:
    """Crea el cliente usando BD_URL del entorno (por defecto :8004)."""
    url = os.getenv("BD_URL", "http://localhost:8004/mcp")
    return ClienteBaseDatos(secreto, url)
