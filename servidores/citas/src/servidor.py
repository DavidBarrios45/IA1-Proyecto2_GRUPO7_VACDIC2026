"""Punto de entrada ASGI del servidor MCP de Citas."""

import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from psycopg.conninfo import make_conninfo

from .agenda import Agenda
from .autenticacion import Autenticacion
from .calendario import GoogleCalendar
from .capacidades import CitasMCP, registrar_capacidades


def crear_app(secreto: str, origenes: set[str], agenda: Agenda | None = None):
    tipo_servidor = FastMCP if agenda is None else CitasMCP
    mcp = tipo_servidor(
        "Citas",
        stateless_http=True,
        json_response=True,
        # El middleware de Robotín comprueba Origin para admitir la red privada.
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=False
        ),
    )

    if agenda is None:

        @mcp.tool()
        def estado_citas() -> str:
            """Verifica que el servidor de Citas responde a una conexión autenticada."""
            return "Citas disponible"
    else:
        registrar_capacidades(mcp, agenda)

    return Autenticacion(mcp.streamable_http_app(), secreto, origenes)


def desde_entorno():
    origenes = {
        origen.strip() for origen in os.getenv("ORIGINS_PERMITIDOS", "").split(",")
    }
    dsn = make_conninfo(
        host=os.getenv("CITAS_DB_HOST", "127.0.0.1"),
        port=os.getenv("CITAS_DB_PORT", "5434"),
        dbname=os.getenv("CITAS_DB_NAME", "citas"),
        user="robotin_citas",
        password=os.environ["ROBOTIN_CITAS_PASSWORD"],
    )
    calendario = GoogleCalendar(Path(os.environ["GOOGLE_CREDENTIALS_FILE"]))
    return crear_app(
        os.environ.get("JWT_SECRET", ""), origenes - {""}, Agenda(dsn, calendario)
    )
