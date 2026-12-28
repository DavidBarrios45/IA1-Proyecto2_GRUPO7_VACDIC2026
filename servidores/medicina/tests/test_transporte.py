import json
from time import time

import httpx
import jwt
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from starlette.testclient import TestClient

from servidores.medicina.src.servidor import crear_app

SECRETO = "secreto-local-de-pruebas-no-operativo"
URL = "http://testserver/mcp"


# pruebas automatizadas con casos de rechazos 401 y 403 de autenticación y autorización.
def token(secreto=SECRETO, algoritmo="HS256", **cambios):
    # Token válido por defecto: farmacéutico (rol permitido en Medicina).
    claims = {
        "rol": "farmaceutico",
        "user_id": "u1",
        "cliente_id": None,
        "sucursal_id": 2,
        "exp": int(time()) + 300,
    }
    return jwt.encode({**claims, **cambios}, secreto, algorithm=algoritmo)


class MotorFalso:
    """Doble del motor de conocimiento para probar las tools por un cliente MCP
    real SIN SWI-Prolog ni janus (así estas pruebas también corren en CI).

    Devuelve datos fijos con la MISMA forma que el motor Prolog real, de modo que
    ejercita el servidor completo (transporte MCP, despacho de tools, validaciones
    y la advertencia de alarma) sin inventar lógica clínica."""

    def consultar(self, consulta):
        return {
            "diagnostico": "dengue",
            "diagnostico_nombre": "Dengue",
            "nivel": "probable",
            "puntaje": 0.8,
            "probabilidades": [{"enfermedad": "dengue", "probabilidad": 0.8}],
            "tratamiento": [{"medicamento": "paracetamol_500", "dosis": "500 mg c/8h"}],
            "descartados": [{"medicamento": "ibuprofeno_400", "motivo": "contraindicacion"}],
            "alarmas": ["sangrado_activo"],
            "requiere_referencia": True,
            "reglas": ["r07", "r15"],
        }

    def verificar(self, consulta):
        return {
            "medicamentos": [
                {"medicamento": m, "seguro": False, "hallazgos": ["contraindicacion"]}
                for m in consulta.get("medicamentos", [])
            ]
        }

    def sugerir(self, consulta):
        return {
            "medicamento": consulta.get("medicamento"),
            "alternativas": [{"medicamento": "paracetamol_500", "principio_activo": "paracetamol"}],
        }

    def enfermedades(self):
        return {"enfermedades": [{"id": "dengue", "nombre": "Dengue"}]}

    def signos_alarma(self):
        return {"signos": ["sangrado_activo"]}

    def medicamentos_por_principio(self, principio):
        return {"principio_activo": principio, "medicamentos": []}

    def termino_inventario(self, medicamento):
        # Reproduce el mapeo id/principio -> principio activo del conocimiento real
        # para los medicamentos que usan estas pruebas (la base nombra el inventario
        # por principio activo, no por el id del catálogo).
        mapa = {
            "paracetamol_500": "paracetamol",
            "paracetamol": "paracetamol",
            "ibuprofeno_400": "ibuprofeno",
            "ibuprofeno": "ibuprofeno",
        }
        principio = mapa.get(medicamento)
        if principio is None:
            return {"encontrado": False, "consulta": medicamento}
        return {
            "encontrado": True,
            "medicamento": medicamento,
            "nombre": principio.capitalize(),
            "principio": principio,
        }


# Registra cada término con que se consultó el inventario, para comprobar que
# revisar_existencias traduce el id del catálogo al principio activo.
_inventario_falso_llamadas: list = []


async def _inventario_falso(medicamento, sucursal_id=None):
    """Cliente de Base de datos simulado para inyectar en las pruebas."""
    _inventario_falso_llamadas.append((medicamento, sucursal_id))
    return {
        "medicamento": medicamento,
        "sucursal_id": sucursal_id,
        "disponible": True,
        "existencias_total": 40,
        "sucursales": [{"sucursal_id": 2, "sucursal": "Centro", "existencias": 40}],
        "num_filas": 1,
    }

# Pruebas parametrizadas para verificar que los tokens inválidos o ausentes son rechazados con el código de error correspondiente.
@pytest.mark.parametrize(
    ("jwt_token", "codigo"),
    [
        (None, "token_ausente"),
        ("mal.form.ado", "token_invalido"),
        (token(secreto="otro-secreto-local-de-pruebas-uuid"), "token_invalido"),
        (token(secreto="", algoritmo="none"), "token_invalido"),
        (token(exp=1), "token_expirado"),
        (token(sucursal_id=None), "token_invalido"),
        (token(rol="gerente", sucursal_id=2), "token_invalido"),
    ],
)
def test_rechaza_token(jwt_token, codigo):
    with TestClient(crear_app(SECRETO, set())) as cliente:
        headers = {"Authorization": f"Bearer {jwt_token}"} if jwt_token else {}
        respuesta = cliente.post(URL, headers=headers)
    assert respuesta.status_code == 401
    assert respuesta.json()["error"] == codigo
    assert respuesta.headers["WWW-Authenticate"] == 'Bearer realm="robotin"'


def test_rechaza_rol_no_permitido():
    with TestClient(crear_app(SECRETO, set())) as cliente:
        # El rol cliente no puede usar Medicina.
        tk_cliente = token(rol="cliente", cliente_id=1, sucursal_id=None)
        cli = cliente.post(URL, headers={"Authorization": f"Bearer {tk_cliente}"})
        assert cli.status_code == 403
        assert cli.json()["error"] == "rol_no_permitido"
        # Un token de servicio tampoco: Medicina los emite hacia Base de datos, no los recibe.
        tk_servicio = token(
            rol="farmaceutico",
            user_id="svc:medicina",
            sucursal_id=None,
            servicio="medicina",
        )
        svc = cliente.post(URL, headers={"Authorization": f"Bearer {tk_servicio}"})
        assert svc.status_code == 403
        assert svc.json()["error"] == "rol_no_permitido"


def test_firma_alterada_y_origen():
    encabezado, cuerpo, firma = token().split(".")
    alterado = f"{encabezado}.{cuerpo}.{'A' if firma[0] != 'A' else 'B'}{firma[1:]}"
    with TestClient(crear_app(SECRETO, {"https://inspector.local"})) as cliente:
        assert (
            cliente.post(
                URL, headers={"Authorization": f"Bearer {alterado}"}
            ).status_code
            == 401
        )
        assert (
            cliente.post(URL, headers={"Origin": "https://otro.local"}).status_code
            == 403
        )
        assert (
            cliente.post(URL, headers={"Origin": "https://inspector.local"}).status_code
            == 401
        )

# Prueba de integración: un cliente MCP autenticado se conecta por Streamable HTTP
# y descubre las 5 tools, los 3 resources y los 2 prompts del enunciado (módulo 3).
# Descubrir las capacidades no invoca el motor, así que no necesita janus.
@pytest.mark.anyio
async def test_streamable_http_lista_capacidades(anyio_backend):
    app = crear_app(SECRETO, set())
    async with app.app.router.lifespan_context(app.app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transporte,
            headers={"Authorization": f"Bearer {token()}"},
        ) as http:
            async with streamable_http_client(URL, http_client=http) as (
                leer,
                escribir,
                _,
            ):
                async with ClientSession(leer, escribir) as cliente:
                    await cliente.initialize()

                    tools = await cliente.list_tools()
                    assert {t.name for t in tools.tools} == {
                        "diagnosticar",
                        "recomendar_medicamento",
                        "verificar_interacciones",
                        "sugerir_alternativa",
                        "revisar_existencias",
                    }

                    prompts = await cliente.list_prompts()
                    assert {p.name for p in prompts.prompts} == {
                        "consulta_paciente",
                        "revisar_tratamiento",
                    }

                    recursos = await cliente.list_resources()
                    plantillas = await cliente.list_resource_templates()
                    uris = {str(r.uri) for r in recursos.resources}
                    uris |= {t.uriTemplate for t in plantillas.resourceTemplates}
                    assert "medicina://enfermedades" in uris
                    assert "medicina://signos-alarma" in uris
                    assert "medicina://medicamentos/{principio_activo}" in uris


# Prueba de extremo a extremo de las 5 tools con el motor Prolog real (requiere
# SWI-Prolog y janus; se salta si no están, igual que las pruebas del motor).
@pytest.mark.anyio
async def test_tools_medicina_extremo_a_extremo(anyio_backend):
    pytest.importorskip("janus_swi", reason="janus_swi requiere SWI-Prolog y un compilador de C++")

    # FastMCP devuelve el dict de la tool como JSON en el primer contenido de texto.
    def datos(respuesta):
        return json.loads(respuesta.content[0].text)

    app = crear_app(SECRETO, set())
    async with app.app.router.lifespan_context(app.app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transporte,
            headers={"Authorization": f"Bearer {token()}"},
        ) as http:
            async with streamable_http_client(URL, http_client=http) as (leer, escribir, _):
                async with ClientSession(leer, escribir) as cliente:
                    await cliente.initialize()

                    # diagnosticar: la influenza confirmada es el diagnóstico más probable.
                    dx = await cliente.call_tool("diagnosticar", {
                        "presentes": [
                            "fiebre", "escalofrios", "mialgias", "cefalea", "fatiga", "tos",
                            "rinorrea_acuosa", "odinofagia", "prueba_influenza_positiva",
                            "prueba_covid_negativa", "prueba_estreptococo_negativa",
                        ],
                        "ausentes": ["dolor_retroocular", "exantema", "exudado_amigdalino", "anosmia_ageusia"],
                        "candidatas": ["dengue", "influenza", "covid19", "faringitis_bacteriana"],
                        "edad": 15,
                    })
                    assert datos(dx)["diagnostico"] == "influenza"

                    # recomendar: con dengue no descartable, el ibuprofeno jamás se recomienda.
                    rec = await cliente.call_tool("recomendar_medicamento", {
                        "presentes": ["fiebre", "mialgias", "dolor_retroocular"],
                        "candidatas": ["dengue", "influenza"],
                        "edad": 30,
                    })
                    ids = [m["medicamento"] for m in datos(rec)["tratamiento"]]
                    assert "ibuprofeno_400" not in ids

                    # verificar_interacciones: el ibuprofeno en embarazo no es seguro.
                    ver = await cliente.call_tool("verificar_interacciones", {
                        "medicamentos": ["ibuprofeno_400"],
                        "embarazo": True,
                    })
                    med = datos(ver)["medicamentos"][0]
                    assert med["seguro"] is False

                    # sugerir_alternativa: ante dengue, la alternativa segura al ibuprofeno es el paracetamol.
                    sug = await cliente.call_tool("sugerir_alternativa", {
                        "medicamento": "ibuprofeno_400",
                        "presentes": ["fiebre", "mialgias", "dolor_retroocular"],
                        "candidatas": ["dengue", "influenza"],
                    })
                    alternativas = [a["medicamento"] for a in datos(sug)["alternativas"]]
                    assert "paracetamol_500" in alternativas

                    # revisar_existencias: sin la conexión a Base de datos (#26), informa el estado.
                    exi = await cliente.call_tool("revisar_existencias", {"medicamento": "paracetamol_500"})
                    assert datos(exi)["disponible"] is None


# Prueba de la regla de seguridad "rechazar entradas fuera de rango": no necesita
# janus, porque la validación vive en el servidor y corta antes de llamar al motor.
@pytest.mark.anyio
async def test_rechaza_entradas_fuera_de_rango(anyio_backend):
    app = crear_app(SECRETO, set())
    async with app.app.router.lifespan_context(app.app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transporte,
            headers={"Authorization": f"Bearer {token()}"},
        ) as http:
            async with streamable_http_client(URL, http_client=http) as (leer, escribir, _):
                async with ClientSession(leer, escribir) as cliente:
                    await cliente.initialize()

                    # edad fuera de rango: la tool devuelve error, no un diagnóstico.
                    mala_edad = await cliente.call_tool("diagnosticar", {"edad": 999})
                    assert mala_edad.isError is True

                    # medicamento vacío en revisar_existencias: también se rechaza.
                    vacio = await cliente.call_tool("revisar_existencias", {"medicamento": "  "})
                    assert vacio.isError is True


# Ejemplo que ENCADENA 3 tools (criterio del enunciado): diagnosticar ->
# recomendar_medicamento -> revisar_existencias. Las dos primeras usan el motor
# Prolog (requieren janus); la tercera usa un cliente de Base de datos simulado
# e inyectado, para no depender del servidor :8004 en las pruebas.
@pytest.mark.anyio
async def test_encadena_tres_tools(anyio_backend):
    pytest.importorskip("janus_swi", reason="janus_swi requiere SWI-Prolog y un compilador de C++")

    def datos(respuesta):
        return json.loads(respuesta.content[0].text)

    # Cliente de Base de datos simulado: responde como lo haría :8004 por MCP.
    async def inventario_falso(medicamento, sucursal_id=None):
        return {
            "medicamento": medicamento,
            "sucursal_id": sucursal_id,
            "disponible": True,
            "existencias_total": 40,
            "sucursales": [
                {"sucursal_id": 2, "sucursal": "Centro", "existencias": 40}
            ],
            "num_filas": 1,
        }

    app = crear_app(SECRETO, set(), revisar_inventario=inventario_falso)
    async with app.app.router.lifespan_context(app.app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transporte,
            headers={"Authorization": f"Bearer {token()}"},
        ) as http:
            async with streamable_http_client(URL, http_client=http) as (leer, escribir, _):
                async with ClientSession(leer, escribir) as cliente:
                    await cliente.initialize()

                    caso = {
                        "presentes": ["fiebre", "mialgias", "dolor_retroocular"],
                        "candidatas": ["dengue", "influenza"],
                        "edad": 30,
                    }

                    # 1) diagnosticar
                    dx = await cliente.call_tool("diagnosticar", caso)
                    assert datos(dx)["diagnostico"] == "dengue"

                    # 2) recomendar_medicamento: nunca el ibuprofeno (contraindicado en dengue).
                    rec = await cliente.call_tool("recomendar_medicamento", caso)
                    tratamiento = datos(rec)["tratamiento"]
                    ids = [m["medicamento"] for m in tratamiento]
                    assert "ibuprofeno_400" not in ids
                    assert tratamiento, "debe haber al menos un medicamento seguro"

                    # 3) revisar_existencias del primer medicamento recomendado.
                    exi = await cliente.call_tool(
                        "revisar_existencias",
                        {"medicamento": ids[0], "sucursal_id": 2},
                    )
                    assert datos(exi)["disponible"] is True
                    assert datos(exi)["existencias_total"] == 40


# Prueba de las 5 tools por un cliente MCP REAL con el motor inyectado (MotorFalso)
# y un cliente de Base de datos simulado. No necesita janus, así que corre en CI y
# ejercita el servidor completo: transporte MCP, despacho de tools, validaciones y
# la advertencia de alarma. 
@pytest.mark.anyio
async def test_tools_por_cliente_mcp_con_motor_inyectado(anyio_backend):
    def datos(respuesta):
        return json.loads(respuesta.content[0].text)

    app = crear_app(
        SECRETO, set(), revisar_inventario=_inventario_falso, motor=MotorFalso()
    )
    async with app.app.router.lifespan_context(app.app):
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transporte,
            headers={"Authorization": f"Bearer {token()}"},
        ) as http:
            async with streamable_http_client(URL, http_client=http) as (leer, escribir, _):
                async with ClientSession(leer, escribir) as cliente:
                    await cliente.initialize()

                    dx = await cliente.call_tool("diagnosticar", {"presentes": ["fiebre"]})
                    assert datos(dx)["diagnostico"] == "dengue"

                    # recomendar: ante alarma, trae advertencia y nunca el contraindicado.
                    rec = datos(await cliente.call_tool("recomendar_medicamento", {"presentes": ["fiebre"]}))
                    assert "advertencia" in rec
                    assert "ibuprofeno_400" in [m["medicamento"] for m in rec["descartados"]]
                    assert "paracetamol_500" in [m["medicamento"] for m in rec["tratamiento"]]

                    ver = datos(await cliente.call_tool("verificar_interacciones", {"medicamentos": ["ibuprofeno_400"]}))
                    assert ver["medicamentos"][0]["seguro"] is False

                    sug = datos(await cliente.call_tool("sugerir_alternativa", {"medicamento": "ibuprofeno_400"}))
                    assert "paracetamol_500" in [a["medicamento"] for a in sug["alternativas"]]

                    exi = datos(await cliente.call_tool("revisar_existencias", {"medicamento": "paracetamol_500", "sucursal_id": 2}))
                    assert exi["disponible"] is True
                    assert exi["existencias_total"] == 40
                    # Acepta el id del catálogo y consulta la Base de datos por el
                    # principio activo (así los ids de recomendar_medicamento y
                    # sugerir_alternativa sí encuentran existencias).
                    assert exi["medicamento"] == "paracetamol_500"
                    assert exi["termino_busqueda"] == "paracetamol"
                    assert _inventario_falso_llamadas[-1] == ("paracetamol", 2)

                    # Un resource también responde con el motor inyectado.
                    enf = await cliente.read_resource("medicina://enfermedades")
                    assert "Dengue" in enf.contents[0].text


@pytest.fixture
def anyio_backend():
    return "asyncio"
