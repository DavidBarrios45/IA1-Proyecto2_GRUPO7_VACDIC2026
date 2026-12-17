from time import time

import httpx
import jwt
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from starlette.testclient import TestClient

from servidores.citas.src.servidor import crear_app

SECRETO = "secreto-local-de-pruebas-no-operativo"
URL = "http://testserver/mcp"


def token(secreto=SECRETO, algoritmo="HS256", **cambios):
    claims = {
        "rol": "cliente",
        "user_id": "u1",
        "cliente_id": 1,
        "sucursal_id": None,
        "exp": int(time()) + 300,
    }
    return jwt.encode({**claims, **cambios}, secreto, algorithm=algoritmo)


@pytest.mark.parametrize(
    ("jwt_token", "codigo"),
    [
        (None, "token_ausente"),
        ("mal.form.ado", "token_invalido"),
        (token(secreto="otro-secreto-local-de-pruebas-uuid"), "token_invalido"),
        (token(secreto="", algoritmo="none"), "token_invalido"),
        (token(exp=1), "token_expirado"),
        (token(cliente_id=None), "token_invalido"),
        (token(rol="farmaceutico", cliente_id=None), "token_invalido"),
    ],
)
def test_rechaza_token(jwt_token, codigo):
    with TestClient(crear_app(SECRETO, set())) as cliente:
        headers = {"Authorization": f"Bearer {jwt_token}"} if jwt_token else {}
        respuesta = cliente.post(URL, headers=headers)
    assert respuesta.status_code == 401
    assert respuesta.json()["error"] == codigo
    assert respuesta.headers["WWW-Authenticate"] == 'Bearer realm="robotin"'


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


@pytest.mark.anyio
async def test_streamable_http_con_cliente_mcp(anyio_backend):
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
                    herramientas = await cliente.list_tools()
                    assert [tool.name for tool in herramientas.tools] == [
                        "estado_citas"
                    ]
                    respuesta = await cliente.call_tool("estado_citas")
                    assert respuesta.content[0].text == "Citas disponible"


@pytest.fixture
def anyio_backend():
    return "asyncio"
