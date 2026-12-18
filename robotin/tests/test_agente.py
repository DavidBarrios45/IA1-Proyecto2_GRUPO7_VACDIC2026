"""Descubrimiento, filtro por rol y agente contra el servidor de Citas real.

La agenda es simulada (sin PostgreSQL ni Google) y el modelo es falso.
"""

import asyncio
import socket
import threading
import time

import pytest
import uvicorn
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, ToolMessage

from robotin.app import agente, mcp_cliente
from robotin.app.configuracion import Configuracion, Servidor, cargar
from robotin.app.cuentas import Usuario
from robotin.app.modelo import crear_modelos
from robotin.app.tokens import Sesion
from servidores.citas.src.servidor import crear_app

SECRETO = "secreto-solo-para-pruebas-0123456789abcdef"
CLIENTE = Usuario(12, "c", "cliente", 15, None)
GERENTE = Usuario(1, "g", "gerente", None, None)


class AgendaSimulada:
    def __init__(self):
        self.identidades, self.altas = [], 0

    def servicios(self, identidad):
        self.identidades.append(identidad)
        return [
            {
                "servicio_id": "prueba",
                "nombre": "Servicio de prueba",
                "duracion_min": 20,
                "plazo_cancelacion_horas": 2,
                "horarios": [],
            }
        ]

    def agendar(self, *_):
        self.altas += 1


class ModeloFalso(FakeMessagesListChatModel):
    def bind_tools(self, tools, **_):
        return self


class ModeloRoto(ModeloFalso):
    def _generate(self, *args, **kwargs):
        raise ConnectionError("sin internet")


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def citas():
    agenda, puerto = AgendaSimulada(), puerto_libre()
    servidor = uvicorn.Server(
        uvicorn.Config(
            crear_app(SECRETO, set(), agenda=agenda),
            host="127.0.0.1",
            port=puerto,
            log_level="warning",
        )
    )
    hilo = threading.Thread(target=servidor.run, daemon=True)
    hilo.start()
    limite = time.time() + 10
    while not servidor.started:
        assert time.time() < limite, "Citas no arrancó"
        time.sleep(0.05)
    yield agenda, f"http://127.0.0.1:{puerto}/mcp"
    servidor.should_exit = True
    hilo.join(timeout=5)


def config_con(url_citas: str, **otras) -> Configuracion:
    base = cargar(entorno={"MCP_CITAS_URL": url_citas})
    return Configuracion(
        {**base.servidores, **otras}, base.roles, base.requiere_confirmacion
    )


def tarjetas_de(config, usuario=CLIENTE):
    tarjetas = asyncio.run(mcp_cliente.descubrir(config, Sesion(usuario, SECRETO)))
    return {t.clave: t for t in tarjetas}


@pytest.mark.parametrize("usuario", [CLIENTE, GERENTE], ids=lambda u: u.rol)
def test_descubre_solo_lo_permitido_al_rol(citas, usuario):
    config = config_con(citas[1])
    tarjeta = tarjetas_de(config, usuario)["citas"]
    assert tarjeta.en_linea
    assert {t.name for t in tarjeta.tools} == set(config.roles[usuario.rol]["citas"])
    assert tarjeta.recursos and tarjeta.prompts
    assert bool(tarjeta.plantillas) == (usuario.rol == "gerente")


def test_roles_yaml_recorta_aunque_el_servidor_ofrezca_mas(citas):
    base = config_con(citas[1])
    config = Configuracion(
        base.servidores,
        {"cliente": {"citas": frozenset({"listar_servicios"})}},
        base.requiere_confirmacion,
    )
    assert [t.name for t in tarjetas_de(config)["citas"].tools] == ["listar_servicios"]


def test_un_servidor_caido_no_detiene_a_los_demas(citas):
    caido = Servidor("soporte", "Soporte", f"http://127.0.0.1:{puerto_libre()}/mcp")
    tarjetas = tarjetas_de(config_con(citas[1], soporte=caido))
    assert not tarjetas["soporte"].en_linea and tarjetas["soporte"].tools == []
    assert tarjetas["marketing"].detalle == "sin URL configurada"
    assert tarjetas["citas"].en_linea


def test_prefija_los_nombres_repetidos(citas):
    base = config_con(citas[1], soporte=Servidor("soporte", "Copia", citas[1]))
    iguales = frozenset({"listar_servicios"})
    config = Configuracion(
        base.servidores,
        {"cliente": {"citas": iguales, "soporte": iguales}},
        base.requiere_confirmacion,
    )
    nombres = {t.name for tj in tarjetas_de(config).values() for t in tj.tools}
    assert nombres == {"citas_listar_servicios", "soporte_listar_servicios"}


def conversar(citas, respuestas, usuario=CLIENTE, modelo=None, respaldo=None):
    sesion = Sesion(usuario, SECRETO)

    async def correr():
        tarjetas = await mcp_cliente.descubrir(config_con(citas[1]), sesion)
        robot = agente.crear_agente(
            modelo or ModeloFalso(responses=respuestas), usuario, tarjetas, respaldo
        )
        return await agente.responder(robot, [], "¿Qué servicios hay?")

    return sesion, asyncio.run(correr())


def llamada(nombre, argumentos):
    return AIMessage("", tool_calls=[{"name": nombre, "args": argumentos, "id": "1"}])


def test_el_agente_ejecuta_la_tool_con_la_identidad_del_token(citas):
    sesion, (respuesta, historial) = conversar(
        citas, [llamada("listar_servicios", {}), AIMessage("Hay un servicio.")]
    )
    assert respuesta == "Hay un servicio."
    resultado = next(m for m in historial if isinstance(m, ToolMessage))
    assert "Servicio de prueba" in resultado.text
    assert citas[0].identidades[-1].cliente_id == CLIENTE.cliente_id
    assert sesion.token() not in str(historial)


def test_no_modifica_datos_sin_confirmacion(citas):
    argumentos = {"servicio": "prueba", "sucursal": 1, "inicio": "2030-01-01T10:00:00"}
    _, (_, historial) = conversar(
        citas, [llamada("agendar_cita", argumentos), AIMessage("No se agendó.")]
    )
    resultado = next(m for m in historial if isinstance(m, ToolMessage))
    assert resultado.text == mcp_cliente.SIN_CONFIRMACION
    assert citas[0].altas == 0


def test_fallo_del_modelo_no_rompe_la_conversacion(citas):
    _, (respuesta, historial) = conversar(citas, [], modelo=ModeloRoto(responses=[]))
    assert respuesta == agente.FALLO and historial == []


def test_usa_el_respaldo_si_falla_el_principal(citas):
    _, (respuesta, _) = conversar(
        citas,
        [],
        modelo=ModeloRoto(responses=[]),
        respaldo=ModeloFalso(responses=[AIMessage("Respondo sin internet.")]),
    )
    assert respuesta == "Respondo sin internet."


def test_el_modelo_sale_de_la_configuracion():
    principal, respaldo = crear_modelos(
        {"LLM_PROVEEDOR": "ollama", "LLM_MODELO": "modelo-a"}
    )
    assert principal.model == "modelo-a" and respaldo is None
    principal, respaldo = crear_modelos(
        {
            "LLM_PROVEEDOR": "groq",
            "LLM_MODELO": "modelo-b",
            "GROQ_API_KEY": "clave-falsa",
            "LLM_RESPALDO_MODELO": "modelo-c",
        }
    )
    assert principal.model_name == "modelo-b" and respaldo.model == "modelo-c"
    principal, _ = crear_modelos(
        {
            "LLM_PROVEEDOR": "openrouter",
            "LLM_MODELO": "modelo-d:free",
            "OPENROUTER_API_KEY": "clave-falsa",
        }
    )
    assert principal.model_name == "modelo-d:free"


@pytest.mark.parametrize(
    "entorno",
    [
        {"LLM_PROVEEDOR": "otro", "LLM_MODELO": "m"},
        {"LLM_PROVEEDOR": "groq", "LLM_MODELO": "m"},
        {"LLM_PROVEEDOR": "ollama"},
        {
            "LLM_PROVEEDOR": "openrouter",
            "LLM_MODELO": "modelo-de-pago",
            "OPENROUTER_API_KEY": "clave-falsa",
        },
    ],
)
def test_rechaza_configuracion_incompleta(entorno):
    with pytest.raises(ValueError):
        crear_modelos(entorno)
