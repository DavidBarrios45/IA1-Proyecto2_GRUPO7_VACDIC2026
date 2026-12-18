"""Conexión a las tarjetas MCP: descubrimiento en vivo y filtro por rol."""

import asyncio
import logging
from collections import Counter
from dataclasses import dataclass, field

import httpx
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.sessions import create_session
from langchain_mcp_adapters.tools import load_mcp_tools

from .configuracion import Configuracion, Servidor
from .tokens import Sesion

LOGGER = logging.getLogger(__name__)
ESPERA_DESCUBRIMIENTO = 8  # segundos por servidor
ESPERA_TOOL = 30
SIN_CONFIRMACION = (
    "No se ejecutó: esta acción modifica datos y Robotín todavía no puede pedir "
    "la confirmación del usuario."
)


class AuthSesion(httpx.Auth):
    """Pone el token vigente en cada solicitud, fuera del alcance del modelo."""

    def __init__(self, sesion: Sesion):
        self._sesion = sesion

    def auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {self._sesion.token()}"
        yield request


@dataclass
class Tarjeta:
    clave: str
    nombre: str
    en_linea: bool = False
    detalle: str = ""
    tools: list[BaseTool] = field(default_factory=list)
    recursos: list = field(default_factory=list)
    plantillas: list = field(default_factory=list)
    prompts: list = field(default_factory=list)


async def _limitar_tiempo(solicitud, siguiente):
    return await asyncio.wait_for(siguiente(solicitud), ESPERA_TOOL)


async def _descubrir(servidor: Servidor, sesion: Sesion, tarjeta: Tarjeta) -> None:
    conexion = {
        "transport": "streamable_http",
        "url": servidor.url,
        "auth": AuthSesion(sesion),
    }
    async with create_session(conexion) as mcp:
        capacidades = (await mcp.initialize()).capabilities
        if capacidades.resources:
            tarjeta.recursos = (await mcp.list_resources()).resources
            tarjeta.plantillas = (
                await mcp.list_resource_templates()
            ).resourceTemplates
        if capacidades.prompts:
            tarjeta.prompts = (await mcp.list_prompts()).prompts
    tarjeta.tools = await load_mcp_tools(
        None,
        connection=conexion,
        server_name=servidor.clave,
        tool_interceptors=[_limitar_tiempo],
    )


async def _tarjeta(servidor: Servidor, sesion: Sesion) -> Tarjeta:
    tarjeta = Tarjeta(servidor.clave, servidor.nombre)
    if not servidor.url:
        tarjeta.detalle = "sin URL configurada"
        return tarjeta
    try:
        await asyncio.wait_for(
            _descubrir(servidor, sesion, tarjeta), ESPERA_DESCUBRIMIENTO
        )
        tarjeta.en_linea = True
    except Exception as error:  # un servidor caído no detiene a los demás
        LOGGER.warning("Tarjeta %s no disponible: %s", servidor.clave, type(error).__name__)
        tarjeta.detalle = "no responde"
        tarjeta.tools, tarjeta.recursos = [], []
        tarjeta.plantillas, tarjeta.prompts = [], []
    return tarjeta


def _bloquear(tool: BaseTool) -> BaseTool:
    async def bloqueada(**_argumentos):
        return SIN_CONFIRMACION

    return tool.model_copy(
        update={"coroutine": bloqueada, "response_format": "content"}
    )


async def descubrir(config: Configuracion, sesion: Sesion) -> list[Tarjeta]:
    """Tarjetas del rol, con solo las tools que roles.yaml permite."""
    rol = sesion.usuario.rol
    tarjetas = list(
        await asyncio.gather(*(_tarjeta(s, sesion) for s in config.tarjetas(rol)))
    )
    for tarjeta in tarjetas:
        tarjeta.tools = [
            _bloquear(tool) if tool.name in config.requiere_confirmacion else tool
            for tool in tarjeta.tools
            if config.permitida(rol, tarjeta.clave, tool.name)
        ]
    repetidos = Counter(tool.name for t in tarjetas for tool in t.tools)
    for tarjeta in tarjetas:
        tarjeta.tools = [
            tool.model_copy(update={"name": f"{tarjeta.clave}_{tool.name}"})
            if repetidos[tool.name] > 1
            else tool
            for tool in tarjeta.tools
        ]
    return tarjetas
