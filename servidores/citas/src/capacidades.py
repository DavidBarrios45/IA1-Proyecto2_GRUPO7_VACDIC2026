"""Catálogo MCP de Citas y autorización de cada capacidad."""

import json
from datetime import date, datetime
from typing import Annotated

from anyio.to_thread import run_sync
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ResourceError, ToolError
from mcp.types import ToolAnnotations
from pydantic import Field
from typing_extensions import TypedDict

from .agenda import Agenda
from .autenticacion import Identidad

Cliente = "cliente"
Farmaceutico = "farmaceutico"
Gerente = "gerente"
TODOS = frozenset({Cliente, Farmaceutico, Gerente})
OPERADORES = frozenset({Cliente, Farmaceutico})
PERSONAL = frozenset({Farmaceutico, Gerente})
TOOLS = {
    "listar_servicios": TODOS,
    "consultar_disponibilidad": TODOS,
    "agendar_cita": OPERADORES,
    "mis_citas": {Cliente},
    "cancelar_cita": OPERADORES,
    "agenda_sucursal": PERSONAL,
    "registrar_asistencia": {Farmaceutico},
}
PROMPTS = {"agendar_guiado": OPERADORES, "resumen_agenda": PERSONAL}
RECURSOS = {
    "citas://servicios": TODOS,
    "citas://politica-cancelacion": TODOS,
    "citas://agenda/{sucursal}/{fecha}": PERSONAL,
}

Sucursal = Annotated[int, Field(gt=0, le=2147483647)]
CitaId = Annotated[int, Field(gt=0, le=9223372036854775807)]


class Horario(TypedDict):
    sucursal_id: int
    sucursal: str
    dia_semana: int
    desde: str
    hasta: str


class Servicio(TypedDict):
    servicio_id: str
    nombre: str
    duracion_min: int
    plazo_cancelacion_horas: int
    horarios: list[Horario]


class Cita(TypedDict):
    cita_id: int
    cliente_id: int
    sucursal_id: int
    servicio_id: str
    inicio: datetime
    fin: datetime
    estado: str
    asistio: bool | None


class Alta(TypedDict):
    cita_id: int
    inicio: str
    fin: str


class Cancelacion(TypedDict):
    cita_id: int
    estado: str


class Asistencia(TypedDict):
    cita_id: int
    asistio: bool


class CitasMCP(FastMCP):
    @property
    def identidad(self) -> Identidad:
        return self.get_context().request_context.request.state.identidad

    async def list_tools(self):
        return [
            tool
            for tool in await super().list_tools()
            if self.identidad.rol in TOOLS[tool.name]
        ]

    async def call_tool(self, name, arguments):
        rol = self.identidad.rol
        if rol not in TOOLS.get(name, ()):
            raise ToolError("Herramienta no disponible para este rol.")
        if name == "agendar_cita" and rol == Cliente:
            arguments = dict(arguments)
            arguments.pop("cliente_id", None)
        return await super().call_tool(name, arguments)

    async def list_resources(self):
        return [
            recurso
            for recurso in await super().list_resources()
            if self.identidad.rol in RECURSOS[str(recurso.uri)]
        ]

    async def list_resource_templates(self):
        return [
            plantilla
            for plantilla in await super().list_resource_templates()
            if self.identidad.rol in RECURSOS[str(plantilla.uriTemplate)]
        ]

    async def read_resource(self, uri):
        clave = str(uri)
        if clave.startswith("citas://agenda/"):
            clave = "citas://agenda/{sucursal}/{fecha}"
        if self.identidad.rol not in RECURSOS.get(clave, ()):
            raise ResourceError("Recurso no disponible para este rol.")
        return await super().read_resource(uri)

    async def list_prompts(self):
        return [
            prompt
            for prompt in await super().list_prompts()
            if self.identidad.rol in PROMPTS[prompt.name]
        ]

    async def get_prompt(self, name, arguments=None):
        if self.identidad.rol not in PROMPTS.get(name, ()):
            raise ValueError("Prompt no disponible para este rol.")
        return await super().get_prompt(name, arguments)


def registrar_capacidades(mcp: CitasMCP, agenda: Agenda):
    lectura = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
    disponibilidad = ToolAnnotations(readOnlyHint=True, openWorldHint=True)
    alta = ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=False,
        idempotentHint=False,
        openWorldHint=True,
    )
    escritura = ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=True,
    )

    @mcp.tool(structured_output=True, annotations=lectura)
    async def listar_servicios() -> list[Servicio]:
        """Lista los servicios, su duración y las sucursales y horarios donde se ofrecen."""
        return await run_sync(agenda.servicios, mcp.identidad)

    @mcp.tool(structured_output=True, annotations=disponibilidad)
    async def consultar_disponibilidad(
        servicio: str, sucursal: Sucursal, fecha: date
    ) -> list[str]:
        """Busca espacios libres para un servicio y sucursal, en una fecha local AAAA-MM-DD."""
        return await run_sync(
            agenda.disponibilidad, mcp.identidad, servicio, sucursal, fecha
        )

    @mcp.tool(
        structured_output=True, annotations=alta, meta={"requiere_confirmacion": True}
    )
    async def agendar_cita(
        servicio: str,
        sucursal: Sucursal,
        inicio: datetime,
        cliente_id: int | None = None,
    ) -> Alta:
        """Reserva un horario futuro tras confirmar con el usuario. Inicio ISO en America/Guatemala si no se indica zona. Solo el farmacéutico indica el cliente_id."""
        return await run_sync(
            agenda.agendar, mcp.identidad, servicio, sucursal, inicio, cliente_id
        )

    @mcp.tool(structured_output=True, annotations=lectura)
    async def mis_citas() -> list[Cita]:
        """Si el cliente quiere cancelar su próxima cita, llama primero a esta herramienta sin argumentos. Devuelve sus citas activas futuras en orden cronológico. Usa el cita_id de la primera para cancelar_cita. Si la lista está vacía, informa que no hay próximas citas y detente."""
        return await run_sync(agenda.mis_citas, mcp.identidad)

    @mcp.tool(
        structured_output=True,
        annotations=escritura,
        meta={"requiere_confirmacion": True},
    )
    async def cancelar_cita(cita_id: CitaId) -> Cancelacion:
        """Cancela una cita dentro del plazo del servicio. Si el cliente no indica el cita_id, consulta primero mis_citas. Si hay varias y no está claro cuál cancelar, pide que elija. Nunca inventes el ID. Robotín pide confirmación en pantalla antes de ejecutar la cancelación."""
        return await run_sync(agenda.cancelar, mcp.identidad, cita_id)

    @mcp.tool(structured_output=True, annotations=lectura)
    async def agenda_sucursal(sucursal: Sucursal, fecha: date) -> list[Cita]:
        """Consulta la agenda de una sucursal en una fecha local AAAA-MM-DD. Solo para personal autorizado."""
        return await run_sync(agenda.agenda_sucursal, mcp.identidad, sucursal, fecha)

    @mcp.tool(
        structured_output=True,
        annotations=escritura,
        meta={"requiere_confirmacion": True},
    )
    async def registrar_asistencia(cita_id: CitaId, asistio: bool) -> Asistencia:
        """Registra asistencia o inasistencia de una cita de la sucursal. Pide confirmación antes de llamarla."""
        return await run_sync(
            agenda.registrar_asistencia, mcp.identidad, cita_id, asistio
        )

    @mcp.resource("citas://servicios", mime_type="application/json")
    async def servicios() -> str:
        """Catálogo de servicios, duración, sucursales y horarios de atención."""
        datos = await run_sync(agenda.servicios, mcp.identidad)
        return json.dumps(datos, ensure_ascii=False)

    @mcp.resource("citas://politica-cancelacion", mime_type="application/json")
    async def politica_cancelacion() -> str:
        """Condiciones y anticipación exigida por servicio para cancelar o reprogramar."""
        datos = await run_sync(agenda.servicios, mcp.identidad)
        return json.dumps(
            {
                "condiciones": "Confirma con el usuario. Para reprogramar, cancela dentro del plazo y reserva otro espacio.",
                "plazos_horas": {
                    servicio["servicio_id"]: servicio["plazo_cancelacion_horas"]
                    for servicio in datos
                },
            },
            ensure_ascii=False,
        )

    @mcp.resource("citas://agenda/{sucursal}/{fecha}", mime_type="application/json")
    async def agenda_del_dia(sucursal: Sucursal, fecha: date) -> str:
        """Agenda de una sucursal para una fecha local AAAA-MM-DD."""
        datos = await run_sync(agenda.agenda_sucursal, mcp.identidad, sucursal, fecha)
        return json.dumps(
            datos, default=lambda valor: valor.isoformat(), ensure_ascii=False
        )

    @mcp.prompt()
    def agendar_guiado(servicio: str) -> str:
        """Guía al usuario desde la selección del servicio hasta la confirmación de la cita."""
        return (
            f"Guía la reserva del servicio {servicio!r}. Pide sucursal y fecha si faltan. "
            "Si actúa un farmacéutico, pide el identificador del cliente. "
            "Usa consultar_disponibilidad y propone horarios en hora de Guatemala. "
            "Solicita confirmación explícita del horario antes de llamar agendar_cita."
        )

    @mcp.prompt()
    def resumen_agenda(sucursal: int, fecha: str) -> str:
        """Prepara un resumen de citas, disponibilidad y asistencia de una sucursal."""
        return (
            f"Consulta la agenda de la sucursal {sucursal} en {fecha!r}. Resume "
            "citas, estados y asistencia. Consulta disponibilidad para los servicios pertinentes."
        )
