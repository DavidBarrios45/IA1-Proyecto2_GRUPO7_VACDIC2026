"""La matriz de roles.yaml debe coincidir con la del enunciado."""

import shutil

import pytest

from robotin.app.configuracion import CARPETA, ErrorConfiguracion, cargar

# Cantidad de tools por rol y tarjeta, según las tablas del enunciado
# (sin la búsqueda en internet, que es opcional y no se implementa).
ESPERADO = {
    "cliente": {"soporte": 3, "marketing": 1, "base_datos": 3, "citas": 5},
    "farmaceutico": {
        "medicina": 5,
        "soporte": 3,
        "marketing": 1,
        "base_datos": 3,
        "citas": 6,
    },
    "gerente": {
        "medicina": 5,
        "soporte": 4,
        "marketing": 8,
        "base_datos": 4,
        "citas": 3,
    },
}
ENTORNO = {
    f"MCP_{clave}_URL": f"http://{clave.lower()}.prueba/mcp"
    for clave in ("MEDICINA", "SOPORTE", "MARKETING", "BASE_DATOS", "CITAS")
}


@pytest.fixture
def config():
    return cargar(entorno=ENTORNO)


def test_tarjetas_y_cantidad_de_tools_por_rol(config):
    obtenido = {
        rol: {tarjeta: len(tools) for tarjeta, tools in tarjetas.items()}
        for rol, tarjetas in config.roles.items()
    }
    assert obtenido == ESPERADO


def test_urls_desde_el_entorno(config):
    assert config.servidores["citas"].url == "http://citas.prueba/mcp"
    assert all(servidor.url for servidor in config.servidores.values())


def test_servidor_sin_variable_no_detiene_la_carga():
    config = cargar(entorno={**ENTORNO, "MCP_CITAS_URL": " "})
    assert config.servidores["citas"].url is None
    assert config.servidores["soporte"].url


def test_el_cliente_no_recibe_tools_ajenas(config):
    assert "medicina" not in [s.clave for s in config.tarjetas("cliente")]
    assert not config.permitida("cliente", "marketing", "riesgo_abandono")
    assert not config.permitida("cliente", "base_datos", "explicar_consulta")
    assert not config.permitida("cliente", "citas", "agenda_sucursal")
    assert config.tarjetas("desconocido") == []


def test_toda_tool_a_confirmar_existe_en_algun_rol(config):
    todas = {
        tool
        for tarjetas in config.roles.values()
        for tools in tarjetas.values()
        for tool in tools
    }
    assert config.requiere_confirmacion <= todas


def test_rechaza_una_tarjeta_sin_servidor(tmp_path):
    shutil.copy(CARPETA / "servers.yaml", tmp_path)
    (tmp_path / "roles.yaml").write_text(
        "requiere_confirmacion: []\nroles:\n  cliente:\n    otra: [algo]\n",
        encoding="utf-8",
    )
    with pytest.raises(ErrorConfiguracion, match="otra"):
        cargar(tmp_path, ENTORNO)
