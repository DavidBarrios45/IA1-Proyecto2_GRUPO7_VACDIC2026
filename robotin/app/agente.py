"""Agente de Robotín: elige las tools y conversa en varios turnos."""

import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ModelFallbackMiddleware,
)
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage

from .cuentas import Usuario
from .mcp_cliente import Tarjeta

LOGGER = logging.getLogger(__name__)
MAXIMO_LLAMADAS = 8  # por pregunta, para cortar ciclos
FALLO = (
    "No pude responder: el modelo de lenguaje o una herramienta no está disponible. "
    "Intenta de nuevo."
)


def instrucciones(usuario: Usuario, tarjetas: list[Tarjeta]) -> str:
    """Guían las respuestas. La seguridad no depende de este texto."""
    hoy = datetime.now(ZoneInfo("America/Guatemala"))
    texto = [
        "Eres Robotín, el asistente de una cadena de farmacias. Responde en español.",
        f"Fecha y hora en Guatemala: {hoy:%Y-%m-%d %H:%M}. "
        f"Mañana es {hoy + timedelta(days=1):%Y-%m-%d}.",
        f"El usuario tiene el rol {usuario.rol}.",
        "Usa las herramientas para obtener cualquier dato y responde solo con lo que devuelvan.",
        "Nunca inventes precios, dosis, existencias ni horarios.",
        "Cuando una herramienta pida un identificador, usa el que devolvió otra herramienta, no el nombre.",
        "Si la pregunta está fuera de tu alcance o de los permisos del rol, di que no puedes ayudar.",
    ]
    if usuario.sucursal_id:
        texto.append(f"Trabaja en la sucursal con identificador {usuario.sucursal_id}.")
    caidas = [t.nombre for t in tarjetas if not t.en_linea]
    if caidas:
        texto.append(f"Servicios no disponibles ahora: {', '.join(caidas)}.")
    return "\n".join(texto)


def crear_agente(
    modelo: BaseChatModel,
    usuario: Usuario,
    tarjetas: list[Tarjeta],
    respaldo: BaseChatModel | None = None,
):
    middleware = [ModelCallLimitMiddleware(run_limit=MAXIMO_LLAMADAS)]
    if respaldo is not None:
        middleware.append(ModelFallbackMiddleware(respaldo))
    return create_agent(
        modelo,
        [tool for tarjeta in tarjetas for tool in tarjeta.tools],
        system_prompt=instrucciones(usuario, tarjetas),
        middleware=middleware,
    )


async def responder(
    agente, historial: list[BaseMessage], pregunta: str
) -> tuple[str, list[BaseMessage]]:
    """Devuelve la respuesta y el historial actualizado. Si falla, no lo cambia."""
    try:
        estado = await agente.ainvoke(
            {"messages": [*historial, HumanMessage(pregunta)]}
        )
    except Exception as error:
        LOGGER.warning("Falló la respuesta del agente: %s", type(error).__name__)
        return FALLO, historial
    mensajes = estado["messages"]
    return mensajes[-1].text, mensajes
