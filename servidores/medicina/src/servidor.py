"""Punto de entrada ASGI del servidor MCP de Medicina.

expone el servidor por Streamable HTTP en mcp detrás de la autenticación JWT. La lógica de diagnóstico en Prolog se implementa en el servidor.
"""

import os

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from .autenticacion import Autenticacion


def crear_app(secreto: str, origenes: set[str]):
    mcp = FastMCP(
        "Medicina",
        stateless_http=True,
        json_response=True,
        # El middleware de Autenticacion ya comprueba Origin para la red privada.
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=False
        ),
    )

    @mcp.tool()
    def estado_medicina() -> str:
        """Verifica que el servidor de Medicina responde a una conexión autenticada."""
        return "Medicina disponible"

    return Autenticacion(mcp.streamable_http_app(), secreto, origenes)


def desde_entorno():
    origenes = {
        origen.strip() for origen in os.getenv("ORIGINS_PERMITIDOS", "").split(",")
    }
    return crear_app(os.environ.get("JWT_SECRET", ""), origenes - {""})
