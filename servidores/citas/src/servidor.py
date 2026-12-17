"""Punto de entrada ASGI del servidor MCP de Citas."""

import os

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from .autenticacion import Autenticacion


def crear_app(secreto: str, origenes: set[str]):
    mcp = FastMCP(
        "Citas",
        stateless_http=True,
        json_response=True,
        # El middleware de Robotín comprueba Origin para admitir la red privada.
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=False
        ),
    )

    @mcp.tool()
    def estado_citas() -> str:
        """Verifica que el servidor de Citas responde a una conexión autenticada."""
        return "Citas disponible"

    return Autenticacion(mcp.streamable_http_app(), secreto, origenes)


def desde_entorno():
    origenes = {
        origen.strip() for origen in os.getenv("ORIGINS_PERMITIDOS", "").split(",")
    }
    return crear_app(os.environ.get("JWT_SECRET", ""), origenes - {""})
