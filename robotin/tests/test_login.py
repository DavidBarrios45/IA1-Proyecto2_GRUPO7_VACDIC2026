"""Login contra PostgreSQL real.

Necesita ROBOTIN_TEST_DSN: conexión de administrador a una base DESCARTABLE con
01_esquema.sql y 02_datos_ejemplo.sql cargados. Crea el rol robotin_auth y
cuentas temporales con contraseñas aleatorias.
"""

import os
import secrets
from pathlib import Path

import pytest

psycopg = pytest.importorskip("psycopg")
from psycopg import sql  # noqa: E402
from psycopg.conninfo import conninfo_to_dict  # noqa: E402
from langchain_core.language_models.fake_chat_models import (  # noqa: E402
    FakeMessagesListChatModel,
)
from langchain_core.messages import AIMessage  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

from robotin.app import modelo  # noqa: E402
from robotin.app.cuentas import ErrorCuentas, autenticar, dsn_desde_entorno  # noqa: E402

ADMIN = os.getenv("ROBOTIN_TEST_DSN")
pytestmark = pytest.mark.skipif(not ADMIN, reason="sin ROBOTIN_TEST_DSN")
INTERFAZ = Path(__file__).resolve().parents[1] / "app" / "interfaz.py"


@pytest.fixture(scope="module")
def base():
    clave_auth, clave = secrets.token_hex(16), secrets.token_hex(16)
    usuario = f"prueba_{secrets.token_hex(4)}"
    with psycopg.connect(ADMIN, autocommit=True) as admin:
        existe = admin.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = 'robotin_auth'"
        ).fetchone()
        orden = "ALTER" if existe else "CREATE"
        admin.execute(
            sql.SQL(orden + " ROLE robotin_auth LOGIN PASSWORD {}").format(
                sql.Literal(clave_auth)
            )
        )
        admin.execute("GRANT USAGE ON SCHEMA farmacia TO robotin_auth")
        admin.execute("GRANT SELECT ON farmacia.usuario_app TO robotin_auth")
        admin.execute(
            """INSERT INTO farmacia.usuario_app (usuario, hash_contrasena, rol, cliente_id)
               SELECT %s, public.crypt(%s, public.gen_salt('bf')), 'cliente', min(cliente_id)
               FROM farmacia.cliente""",
            (usuario, clave),
        )
        datos = conninfo_to_dict(ADMIN)
        entorno = {
            "FARMACIA_DB_HOST": datos.get("host", "localhost"),
            "FARMACIA_DB_PORT": str(datos.get("port", 5432)),
            "FARMACIA_DB_NAME": datos["dbname"],
            "ROBOTIN_AUTH_PASSWORD": clave_auth,
        }
        yield entorno, usuario, clave
        admin.execute("DELETE FROM farmacia.usuario_app WHERE usuario = %s", (usuario,))


def test_credenciales_correctas(base):
    entorno, usuario, clave = base
    cuenta = autenticar(dsn_desde_entorno(entorno), usuario, clave)
    assert cuenta.rol == "cliente"
    assert cuenta.cliente_id is not None and cuenta.sucursal_id is None


@pytest.mark.parametrize(
    "usuario_malo, clave_mala",
    [(None, "incorrecta"), ("no_existe", None), ("' OR '1'='1", None), (None, "x" * 200)],
)
def test_credenciales_incorrectas(base, usuario_malo, clave_mala):
    entorno, usuario, clave = base
    dsn = dsn_desde_entorno(entorno)
    assert autenticar(dsn, usuario_malo or usuario, clave_mala or clave) is None


def test_base_caida_no_filtra_la_conexion(base):
    entorno, usuario, clave = base
    dsn = dsn_desde_entorno({**entorno, "FARMACIA_DB_PORT": "1"})
    with pytest.raises(ErrorCuentas) as error:
        autenticar(dsn, usuario, clave)
    assert entorno["ROBOTIN_AUTH_PASSWORD"] not in str(error.value)


def test_pantalla_de_login_y_tarjetas(base, monkeypatch):
    entorno, usuario, clave = base
    for nombre, valor in {
        **entorno,
        "JWT_SECRET": secrets.token_urlsafe(48),
        "LLM_PROVEEDOR": "proveedor-de-prueba",
        # Sin URLs: la prueba no debe conectarse a las PCs del grupo.
        **{
            f"MCP_{s}_URL": ""
            for s in ("MEDICINA", "SOPORTE", "MARKETING", "BASE_DATOS", "CITAS")
        },
    }.items():
        monkeypatch.setenv(nombre, valor)
    app = AppTest.from_file(str(INTERFAZ), default_timeout=30).run()
    app.text_input[0].input(usuario)
    app.text_input[1].input("incorrecta")
    app.button[0].click().run()
    assert app.error[0].value == "Usuario o contraseña incorrectos."

    app.text_input[1].input(clave)
    app.button[0].click().run()
    lateral = " ".join(m.value for m in app.sidebar.markdown)
    assert "cliente" in lateral and "proveedor-de-prueba" in lateral
    assert "Citas" in lateral and "Medicina" not in lateral
    token = app.session_state["sesion"].token()
    assert token not in lateral

    class ModeloFalso(FakeMessagesListChatModel):
        def bind_tools(self, tools, **_):
            return self

    falso = ModeloFalso(responses=[AIMessage("Respuesta de prueba.")])
    monkeypatch.setattr(modelo, "crear_modelos", lambda: (falso, None))
    app.chat_input[0].set_value("Hola").run()
    assert [m.markdown[0].value for m in app.chat_message] == [
        "Hola",
        "Respuesta de prueba.",
    ]
