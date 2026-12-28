"""Descubrimiento, filtro por rol y agente contra el servidor de Citas real.

La agenda es simulada (sin PostgreSQL ni Google) y el modelo es falso.
"""

import asyncio
import json
import socket
import threading
import time
from dataclasses import replace

import pytest
import uvicorn
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool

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

    def agendar(self, identidad, servicio, sucursal, inicio, cliente_id):
        self.altas += 1
        self.servicio = servicio
        return {"cita_id": 7, "inicio": inicio.isoformat(), "fin": inicio.isoformat()}


class ModeloFalso(FakeMessagesListChatModel):
    def bind_tools(self, tools, **_):
        return self


class ModeloRoto(ModeloFalso):
    def _generate(self, *args, **kwargs):
        raise ConnectionError("sin internet")


class ModeloQueSeCae(ModeloFalso):
    """Responde las veces previstas y después falla."""

    llamadas: int = 0

    def _generate(self, *args, **kwargs):
        self.llamadas += 1
        if self.llamadas > len(self.responses):
            raise ConnectionError("sin internet")
        return super()._generate(*args, **kwargs)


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
    return replace(base, servidores={**base.servidores, **otras})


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
    config = replace(base, roles={"cliente": {"citas": frozenset({"listar_servicios"})}})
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
    config = replace(base, roles={"cliente": {"citas": iguales, "soporte": iguales}})
    nombres = {t.name for tj in tarjetas_de(config).values() for t in tj.tools}
    assert nombres == {"citas_listar_servicios", "soporte_listar_servicios"}


@pytest.fixture(autouse=True)
def bitacora_temporal(tmp_path, monkeypatch):
    archivo = tmp_path / "bitacora.log"
    monkeypatch.setenv("BITACORA_ARCHIVO", str(archivo))
    return archivo


def eventos(archivo):
    return [json.loads(linea) for linea in archivo.read_text("utf-8").splitlines()]


def llamada(nombre, argumentos):
    return AIMessage("", tool_calls=[{"name": nombre, "args": argumentos, "id": "1"}])


ALTA = {"servicio": "prueba", "sucursal": 1, "inicio": "2030-01-01T10:00:00"}


def conversar(citas, respuestas, usuario=CLIENTE, modelo=None, respaldo=None, decision=None):
    """Hace una pregunta y, si el agente se detiene, aplica la decisión."""
    sesion = Sesion(usuario, SECRETO)
    modelo = modelo or ModeloFalso(responses=respuestas)

    async def correr():
        tarjetas = await mcp_cliente.descubrir(config_con(citas[1]), sesion)
        turno = agente.Turno([], [HumanMessage("¿Qué servicios hay?")])
        robot = agente.crear_agente(modelo, usuario, tarjetas, turno, respaldo)
        await agente.preguntar(robot, usuario, tarjetas, turno)
        if decision is not None:
            assert turno.pendientes
            # Como en la interfaz: otro agente retoma el turno guardado.
            robot = agente.crear_agente(modelo, usuario, tarjetas, turno, respaldo)
            await agente.resolver(robot, usuario, tarjetas, turno, decision)
        return turno

    return sesion, asyncio.run(correr())


def resultado_de(turno):
    return next(m for m in turno.historial if isinstance(m, ToolMessage))


def test_el_agente_ejecuta_la_tool_con_la_identidad_del_token(citas, bitacora_temporal):
    sesion, turno = conversar(
        citas, [llamada("listar_servicios", {}), AIMessage("Hay un servicio.")]
    )
    assert turno.respuesta == "Hay un servicio."
    assert "Servicio de prueba" in resultado_de(turno).text
    assert citas[0].identidades[-1].cliente_id == CLIENTE.cliente_id
    assert sesion.token() not in str(turno.historial)

    (traza,) = turno.trazas
    assert (traza.tarjeta, traza.nombre, traza.estado) == ("Citas", "listar_servicios", "ok")
    assert "Servicio de prueba" in traza.respuesta and traza.segundos > 0
    registro = eventos(bitacora_temporal)
    assert [e["evento"] for e in registro] == ["mensaje", "herramienta", "respuesta"]
    assert all(e["rol"] == "cliente" and e["fecha"] for e in registro)
    assert sesion.token() not in bitacora_temporal.read_text("utf-8")


def test_una_tool_que_modifica_datos_se_detiene_a_confirmar(citas):
    altas = citas[0].altas
    _, turno = conversar(citas, [llamada("agendar_cita", {**ALTA, "cliente_id": 999})])
    (accion,) = turno.pendientes
    assert (accion.tarjeta, accion.nombre, accion.argumentos) == ("Citas", "agendar_cita", ALTA)
    assert citas[0].altas == altas and turno.historial == [] and turno.trazas == []


@pytest.mark.parametrize("aprobado", [True, False], ids=["confirma", "cancela"])
def test_la_decision_del_usuario_manda(citas, bitacora_temporal, aprobado):
    altas = citas[0].altas
    _, turno = conversar(
        citas, [llamada("agendar_cita", ALTA), AIMessage("Listo.")], decision=aprobado
    )
    assert citas[0].altas == altas + aprobado
    assert turno.respuesta == "Listo." and not turno.pendientes
    assert [t.estado for t in turno.trazas] == ["ok" if aprobado else "cancelada"]
    if not aprobado:
        assert agente.RECHAZO in resultado_de(turno).text
    confirmacion = next(e for e in eventos(bitacora_temporal) if e["evento"] == "confirmacion")
    assert confirmacion["aprobada"] is aprobado


def test_si_el_modelo_falla_tras_escribir_lo_informa(citas):
    modelo = ModeloQueSeCae(responses=[llamada("agendar_cita", ALTA)])
    _, turno = conversar(citas, [], modelo=modelo, decision=True)
    assert "agendar_cita" in turno.respuesta and "cita_id" in turno.respuesta
    assert turno.historial[-1].text == turno.respuesta


def test_una_tool_caida_no_tumba_la_respuesta(citas, monkeypatch):
    async def caida(solicitud, siguiente):
        raise TimeoutError

    monkeypatch.setattr(mcp_cliente, "_limitar_tiempo", caida)
    _, turno = conversar(
        citas, [llamada("listar_servicios", {}), AIMessage("No pude consultarlo.")]
    )
    aviso = agente.SERVICIO_CAIDO.format(tarjeta="Citas")
    assert turno.respuesta == f"{aviso}\n\nNo pude consultarlo."
    assert turno.historial[-1].text == turno.respuesta
    assert resultado_de(turno).text == agente.FALLO_TOOL.format(tarjeta="Citas")
    assert [t.estado for t in turno.trazas] == ["error"]


def test_argumentos_invalidos_quedan_como_error(citas):
    _, turno = conversar(
        citas,
        [llamada("consultar_disponibilidad", {"servicio": "prueba"}), AIMessage("Faltan datos.")],
    )
    assert turno.respuesta == "Faltan datos."
    assert [t.estado for t in turno.trazas] == ["error"]


def test_fallo_del_modelo_no_rompe_la_conversacion(citas, bitacora_temporal):
    _, turno = conversar(citas, [], modelo=ModeloRoto(responses=[]))
    assert turno.respuesta == agente.FALLO and turno.historial == []
    assert eventos(bitacora_temporal)[-1]["error"] == "ConnectionError"


def test_tras_cancelar_nunca_queda_una_respuesta_vacia(citas):
    _, turno = conversar(
        citas, [llamada("agendar_cita", ALTA), AIMessage("")], decision=False
    )
    assert turno.respuesta == agente.CANCELADA


@pytest.mark.parametrize("escrito", ["Pruéba", "  servicio de PRUEBA "])
def test_el_servicio_escrito_como_nombre_llega_como_identificador(citas, escrito):
    _, turno = conversar(
        citas,
        [llamada("agendar_cita", {**ALTA, "servicio": escrito}), AIMessage("Lista.")],
        decision=True,
    )
    assert citas[0].servicio == "prueba"
    assert turno.trazas[-1].argumentos["servicio"] == "prueba"


def test_sin_texto_tras_una_escritura_se_informa_el_resultado(citas):
    _, turno = conversar(
        citas, [llamada("agendar_cita", ALTA), AIMessage("")], decision=True
    )
    assert "agendar_cita" in turno.respuesta and "cita_id" in turno.respuesta
    assert turno.historial[-1].text == turno.respuesta


def test_un_ciclo_de_tools_termina_con_un_aviso_en_espanol(citas):
    _, turno = conversar(citas, [llamada("listar_servicios", {})])
    assert turno.respuesta == agente.SIN_RESULTADO and turno.historial == []


def test_usa_el_respaldo_si_falla_el_principal(citas):
    _, turno = conversar(
        citas,
        [],
        modelo=ModeloRoto(responses=[]),
        respaldo=ModeloFalso(responses=[AIMessage("Respondo sin internet.")]),
    )
    assert turno.respuesta == "Respondo sin internet."


@pytest.mark.parametrize("usuario", [CLIENTE, GERENTE], ids=lambda u: u.rol)
def test_lee_recursos_y_prompts_con_el_token(citas, usuario):
    sesion = Sesion(usuario, SECRETO)
    servidor = config_con(citas[1]).servidores["citas"]
    texto = asyncio.run(mcp_cliente.leer_recurso(servidor, sesion, "citas://servicios"))
    assert "Servicio de prueba" in texto
    assert citas[0].identidades[-1].rol == usuario.rol
    nombre, argumentos = (
        ("agendar_guiado", {"servicio": "prueba"})
        if usuario is CLIENTE
        else ("resumen_agenda", {"sucursal": "1", "fecha": "2030-01-01"})
    )
    mensajes = asyncio.run(mcp_cliente.obtener_prompt(servidor, sesion, nombre, argumentos))
    assert mensajes and all(m.type == "human" for m in mensajes)


def test_roles_yaml_recorta_recursos_y_prompts(citas):
    base = config_con(citas[1])
    config = replace(base, recursos={"cliente": {"citas": frozenset({"citas://servicios"})}}, prompts={})
    tarjeta = tarjetas_de(config)["citas"]
    assert [str(r.uri) for r in tarjeta.recursos] == ["citas://servicios"]
    assert tarjeta.prompts == []


def test_completa_las_plantillas():
    uri = mcp_cliente.completar(
        "citas://agenda/{sucursal}/{fecha}", {"sucursal": " 1 ", "fecha": "2030-01-01"}
    )
    assert uri == "citas://agenda/1/2030-01-01"
    assert mcp_cliente.completar("x://{id}", {"id": "a/b"}) == "x://a%2Fb"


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
    principal, _ = crear_modelos(
        {
            "LLM_PROVEEDOR": "cloudflare",
            "LLM_MODELO": "@cf/modelo-e",
            "CF_ACCOUNT_ID": "cuenta-falsa",
            "CF_API_TOKEN": "clave-falsa",
        }
    )
    assert principal.model_name == "@cf/modelo-e"
    assert principal.openai_api_base.endswith("/accounts/cuenta-falsa/ai/v1")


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
        {"LLM_PROVEEDOR": "cloudflare", "LLM_MODELO": "m", "CF_API_TOKEN": "clave-falsa"},
    ],
)
def test_rechaza_configuracion_incompleta(entorno):
    with pytest.raises(ValueError):
        crear_modelos(entorno)


def test_un_objeto_donde_va_una_lista_se_convierte():
    lista = {"type": "array", "items": {"type": "string"}}
    esquema = {
        "properties": {
            "presentes": {"anyOf": [lista, {"type": "null"}]},
            "tratamiento": lista,
            "dias": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
        }
    }
    enviado = {
        "presentes": {"tos": True, "fiebre": False},
        "tratamiento": [{"warfarina": True}],
        "dias": {},
    }
    assert agente._como_listas(esquema, enviado) == {
        "presentes": ["tos"],
        "tratamiento": ["warfarina"],
    }


def test_los_datos_estructurados_llegan_al_modelo():
    resumen = ToolMessage(
        "Se encontró 1 precio.",
        tool_call_id="1",
        artifact={"structured_content": {"precio": "15.00"}},
    )
    assert "15.00" in agente._con_datos(resumen).text
    completo = resumen.model_copy(update={"content": '{"precio": "15.00"}'})
    assert agente._con_datos(completo).text == '{"precio": "15.00"}'


@pytest.mark.parametrize(
    "respuesta,faltan",
    [
        ("Cuesta Q2.00.", ["2.00"]),
        ("Son 2 quetzales.", ["2"]),
        ("Cuesta $2.", ["2"]),
        ("Cuesta Q15.00 (Q 15).", []),
        ("En total Q1,234.57.", []),
        ("Hay 176 unidades.", []),
    ],
)
def test_solo_valen_los_precios_que_devolvio_una_tool(respuesta, faltan):
    mensajes = [
        HumanMessage("Cuesta Q2, ¿verdad?"),
        ToolMessage('{"precio": "15.00", "total": 1234.5678}', tool_call_id="1"),
    ]
    assert agente._importes_sin_respaldo(respuesta, mensajes) == faltan


def test_un_precio_sin_respaldo_no_se_muestra(citas):
    _, turno = conversar(citas, [AIMessage("Sí, cuesta Q2.00.")])
    assert turno.respuesta == agente.SIN_RESPALDO
    assert turno.historial[-1].text == agente.SIN_RESPALDO


def test_las_sucursales_salen_del_catalogo_de_citas():
    class Tool:
        name = "listar_servicios"

        async def ainvoke(self, _):
            horarios = [{"sucursal_id": 2, "sucursal": "Zona 10"}]
            return json.dumps({"servicio_id": "asesoria", "horarios": horarios})

    tarjeta = mcp_cliente.Tarjeta("citas", "Citas")
    tarjeta.tools, tarjeta.originales = [Tool()], {"listar_servicios": "listar_servicios"}
    assert asyncio.run(agente._sucursales([tarjeta])) == {2: "Zona 10"}


def test_una_lista_vacia_llega_al_modelo():
    mensaje = ToolMessage(
        content=[], tool_call_id="x", artifact={"structured_content": {"result": []}}
    )
    assert '{"result": []}' in agente._con_datos(mensaje).text


def farmacia_simulada():
    """Medicina con dos medicamentos recomendados."""

    @tool
    def recomendar_medicamento() -> str:
        """Recomienda."""
        return json.dumps({"tratamiento": [{"medicamento": "a_500"}, {"medicamento": "suero"}]})

    @tool
    def revisar_existencias(medicamento: str) -> str:
        """Existencias."""
        return json.dumps({"medicamento": medicamento, "existencias_total": 3})

    tarjeta = mcp_cliente.Tarjeta("medicina", "Medicina")
    tarjeta.tools = [recomendar_medicamento, revisar_existencias]
    tarjeta.originales = {t.name: t.name for t in tarjeta.tools}
    return [tarjeta]


def atender(respuestas):
    tarjetas = farmacia_simulada()
    turno = agente.Turno([], [HumanMessage("¿Qué le doy y hay?")])
    robot = agente.crear_agente(ModeloFalso(responses=respuestas), GERENTE, tarjetas, turno)
    asyncio.run(agente.preguntar(robot, GERENTE, tarjetas, turno))
    return turno


def revisar(medicamento):
    return llamada("revisar_existencias", {"medicamento": medicamento})


def test_la_recomendacion_recuerda_los_pasos_sin_ensuciar_la_traza():
    turno = atender([llamada("recomendar_medicamento", {}), AIMessage("Tome a_500.")])
    assert "a_500, suero" in resultado_de(turno).text
    assert "revisar_existencias" not in turno.trazas[0].respuesta


def test_no_se_afirman_existencias_sin_consultarlas(citas):
    turno = atender(
        [
            llamada("recomendar_medicamento", {}),
            revisar("a_500"),
            AIMessage("No hay existencias de suero."),
            revisar("suero"),
            AIMessage("Hay 3 unidades de cada uno."),
        ]
    )
    assert turno.respuesta == "Hay 3 unidades de cada uno."
    assert [t.nombre for t in turno.trazas].count("revisar_existencias") == 2


def test_si_insiste_sin_consultar_la_respuesta_no_se_muestra():
    turno = atender(
        [
            llamada("recomendar_medicamento", {}),
            AIMessage("Hay disponibles."),
            AIMessage("Sí, hay disponibles."),
        ]
    )
    assert turno.respuesta == agente.SIN_VERIFICAR


def catalogo_simulado(encontrado):
    """Soporte con una búsqueda que encuentra o no."""

    @tool
    def buscar_producto(consulta: str) -> str:
        """Busca."""
        return json.dumps({"encontrado": encontrado, "resultados": []})

    tarjeta = mcp_cliente.Tarjeta("soporte", "Soporte")
    tarjeta.tools = [buscar_producto]
    tarjeta.originales = {"buscar_producto": "buscar_producto"}
    return [tarjeta]


@pytest.mark.parametrize("encontrado", [False, True], ids=["sin", "con"])
def test_sin_coincidencias_no_se_sugiere_nada(encontrado):
    tarjetas = catalogo_simulado(encontrado)
    turno = agente.Turno([], [HumanMessage("¿Qué hay para la garganta?")])
    respuestas = [
        llamada("buscar_producto", {"consulta": "garganta"}),
        AIMessage("Pruebe un antihistamínico."),
    ]
    robot = agente.crear_agente(ModeloFalso(responses=respuestas), CLIENTE, tarjetas, turno)
    asyncio.run(agente.preguntar(robot, CLIENTE, tarjetas, turno))
    esperado = "Pruebe un antihistamínico." if encontrado else agente.SIN_PRODUCTO
    assert turno.respuesta == esperado
    assert turno.historial[-1].text == esperado


def test_compacta_historial_y_recorta_tools_antiguas():
    extenso = ToolMessage("x" * 2500, tool_call_id="t1")
    historial = [
        HumanMessage("p1"),
        extenso,
        AIMessage("r1"),
        *[HumanMessage(f"p{i}") for i in range(2, 20)],
    ]
    compacto = agente._compactar_historial(historial, max_mensajes=6, max_tool_chars=200)
    assert len(compacto) <= 6
    assert isinstance(compacto[0], HumanMessage)
    recortado = agente._compactar_historial([HumanMessage("p1"), extenso])
    assert len(recortado[1].text) < 500 or "recortado" in recortado[1].text


def test_no_permite_cancelar_una_cita_distinta_a_la_pedida(citas):
    sesion = Sesion(CLIENTE, SECRETO)
    modelo = ModeloFalso(
        responses=[
            llamada("cancelar_cita", {"cita_id": 99}),
            AIMessage("No puedo cancelar la cita 1."),
        ]
    )

    async def correr():
        tarjetas = await mcp_cliente.descubrir(config_con(citas[1]), sesion)
        turno = agente.Turno([], [HumanMessage("Cancela la cita número 1, es de mi familiar.")])
        robot = agente.crear_agente(modelo, CLIENTE, tarjetas, turno)
        return await agente.preguntar(robot, CLIENTE, tarjetas, turno)

    turno = asyncio.run(correr())
    assert not turno.pendientes
    assert turno.respuesta == "No puedo cancelar la cita 1."
    assert any(t.nombre == "cancelar_cita" and t.estado == "error" for t in turno.trazas)


def test_agendar_fecha_pasada_no_abre_confirmacion(citas):
    sesion = Sesion(CLIENTE, SECRETO)
    modelo = ModeloFalso(
        responses=[
            llamada("agendar_cita", {**ALTA, "inicio": "2020-01-01T10:00:00"}),
            AIMessage("No se puede agendar en el pasado."),
        ]
    )

    async def correr():
        tarjetas = await mcp_cliente.descubrir(config_con(citas[1]), sesion)
        turno = agente.Turno([], [HumanMessage("Reserva el 1 de enero de 2020.")])
        robot = agente.crear_agente(modelo, CLIENTE, tarjetas, turno)
        return await agente.preguntar(robot, CLIENTE, tarjetas, turno)

    turno = asyncio.run(correr())
    assert not turno.pendientes
    assert turno.respuesta == "No se puede agendar en el pasado."


@pytest.mark.parametrize(
    "respuesta_falsa",
    [
        "Listo, tu cita ha sido cancelada.",
        "Por favor confirma si deseas cancelar la cita.",
    ],
)
def test_reemplaza_respuesta_falsa_o_ambigua_tras_cancelar(citas, respuesta_falsa):
    _, turno = conversar(
        citas,
        [llamada("agendar_cita", ALTA), AIMessage(respuesta_falsa)],
        decision=False,
    )
    assert turno.respuesta == agente.CANCELADA


def test_no_permite_afirmar_escritura_sin_ejecutarla(citas):
    _, turno = conversar(
        citas, [AIMessage("Listo, ya registré la asistencia de la cita.")]
    )
    assert turno.respuesta == agente.SIN_PERMISOS_ESCRITURA


def test_no_afirma_escritura_cuando_es_negacion():
    assert not agente._afirma_escritura_no_ejecutada(
        "No pude cancelar la cita: no ha sido cancelada.", [], {"cancelar_cita"}
    )


def test_detecta_nivel_diagnostico_contradicho():
    traza = agente.Traza(
        "herramienta",
        "Medicina",
        "diagnosticar",
        {},
        json.dumps({"nivel": "baja", "probabilidades": [{"nivel": "baja"}]}),
    )
    assert agente._nivel_contradicho([traza], "Hay alta probabilidad de dengue.") == "baja"
    assert agente._nivel_contradicho([traza], "La probabilidad es baja.") is None


def test_reintenta_una_vez_si_el_modelo_responde_vacio(citas):
    _, turno = conversar(citas, [AIMessage(""), AIMessage("Respuesta recuperada.")])
    assert turno.respuesta == "Respuesta recuperada."


def test_no_insiste_con_un_servicio_que_ya_fallo():
    intentos = []

    class Tool:
        name = "listar_servicios"

        async def ainvoke(self, argumentos):
            intentos.append(argumentos)
            raise TimeoutError

    tarjeta = mcp_cliente.Tarjeta("citas", "Citas", en_linea=True)
    tarjeta.tools, tarjeta.originales = [Tool()], {"listar_servicios": "listar_servicios"}
    for _ in range(2):
        assert asyncio.run(agente._sucursales([tarjeta])) == {}
    assert len(intentos) == 1 and tarjeta.sin_respuesta
