"""Conexión a las tarjetas MCP: descubrimiento en vivo y filtro por rol."""

import asyncio
import logging
import re
from collections import Counter
from dataclasses import dataclass, field
from urllib.parse import quote

import httpx
from langchain_core.messages import BaseMessage
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.prompts import convert_mcp_prompt_message_to_langchain_message
from pydantic import AnyUrl

from .configuracion import Configuracion, Servidor
from .tokens import Sesion

LOGGER = logging.getLogger(__name__)
ESPERA_DESCUBRIMIENTO = 30  # segundos por servidor; por la red privada tardan hasta más de 8
ESPERA_TOOL = 30
PARAMETRO = re.compile(r"\{(\w+)\}")  # variables de una plantilla: {id}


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
    sin_respuesta: bool = False  # falló después de cargarse
    tools: list[BaseTool] = field(default_factory=list)
    recursos: list = field(default_factory=list)
    plantillas: list = field(default_factory=list)
    prompts: list = field(default_factory=list)
    originales: dict[str, str] = field(default_factory=dict)  # nombre final: original
    confirmar: set[str] = field(default_factory=set)  # tools que modifican datos


async def _limitar_tiempo(solicitud, siguiente):
    return await asyncio.wait_for(siguiente(solicitud), ESPERA_TOOL)


def _cliente(servidor: Servidor, sesion: Sesion) -> MultiServerMCPClient:
    conexion = {
        "transport": "streamable_http",
        "url": servidor.url,
        "auth": AuthSesion(sesion),
    }
    return MultiServerMCPClient(
        {servidor.clave: conexion}, tool_interceptors=[_limitar_tiempo]
    )


async def _descubrir(servidor: Servidor, sesion: Sesion, tarjeta: Tarjeta) -> None:
    cliente = _cliente(servidor, sesion)
    async with cliente.session(servidor.clave, auto_initialize=False) as mcp:
        capacidades = (await mcp.initialize()).capabilities
        if capacidades.resources:
            tarjeta.recursos = (await mcp.list_resources()).resources
            tarjeta.plantillas = (
                await mcp.list_resource_templates()
            ).resourceTemplates
        if capacidades.prompts:
            tarjeta.prompts = (await mcp.list_prompts()).prompts
    tarjeta.tools = await cliente.get_tools(server_name=servidor.clave)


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


async def descubrir(config: Configuracion, sesion: Sesion) -> list[Tarjeta]:
    """Tarjetas del rol, con solo las capacidades que roles.yaml permite."""
    rol = sesion.usuario.rol
    tarjetas = list(
        await asyncio.gather(*(_tarjeta(s, sesion) for s in config.tarjetas(rol)))
    )
    for tarjeta in tarjetas:
        clave = tarjeta.clave
        tarjeta.tools = [
            tool for tool in tarjeta.tools if config.permitida(rol, clave, tool.name)
        ]
        recursos = config.recursos_de(rol, clave)
        tarjeta.recursos = [r for r in tarjeta.recursos if str(r.uri) in recursos]
        tarjeta.plantillas = [
            p for p in tarjeta.plantillas if p.uriTemplate in recursos
        ]
        prompts = config.prompts_de(rol, clave)
        tarjeta.prompts = [p for p in tarjeta.prompts if p.name in prompts]
    repetidos = Counter(tool.name for t in tarjetas for tool in t.tools)
    for tarjeta in tarjetas:
        finales = []
        for tool in tarjeta.tools:
            original = tool.name
            if repetidos[original] > 1:
                tool = tool.model_copy(update={"name": f"{tarjeta.clave}_{original}"})
            tarjeta.originales[tool.name] = original
            if original in config.requiere_confirmacion:
                tarjeta.confirmar.add(tool.name)
            finales.append(tool)
        tarjeta.tools = finales
    return tarjetas


def completar(plantilla: str, valores: dict[str, str]) -> str:
    """URI de una plantilla con los valores del formulario."""
    return PARAMETRO.sub(lambda m: quote(valores[m[1]].strip(), safe=""), plantilla)


async def leer_recurso(servidor: Servidor, sesion: Sesion, uri: str) -> str:
    async def leer():
        async with _cliente(servidor, sesion).session(servidor.clave) as mcp:
            return await mcp.read_resource(AnyUrl(uri))

    respuesta = await asyncio.wait_for(leer(), ESPERA_TOOL)
    return "\n".join(
        getattr(c, "text", "(contenido binario que no se muestra)")
        for c in respuesta.contents
    )


async def obtener_prompt(
    servidor: Servidor, sesion: Sesion, nombre: str, argumentos: dict[str, str]
) -> list[BaseMessage]:
    """Mensajes que devuelve el servidor para un prompt."""

    async def pedir():
        async with _cliente(servidor, sesion).session(servidor.clave) as mcp:
            return await mcp.get_prompt(nombre, argumentos)

    respuesta = await asyncio.wait_for(pedir(), ESPERA_TOOL)
    return [convert_mcp_prompt_message_to_langchain_message(m) for m in respuesta.messages]
