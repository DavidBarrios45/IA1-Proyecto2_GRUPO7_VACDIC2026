"""Cómo llegan los síntomas a Prolog y los nombres al inventario."""

import pytest

pytest.importorskip("mcp", reason="requiere el SDK de MCP")

from servidores.medicina.src.base_datos import ClienteBaseDatos
from servidores.medicina.src.servidor import _consulta, _validar_rango


def test_acepta_sintomas_con_espacios_tildes_y_mayusculas():
    consulta = _consulta(
        ["dolor retroocular", " Congestión nasal ", "mialgias"],
        ["anosmia-ageusia"],
        30, "no especificado", False, None, None, None, None, None,
    )
    assert consulta["presentes"] == ["dolor_retroocular", "congestion_nasal", "mialgias"]
    assert consulta["ausentes"] == ["anosmia_ageusia"]


def test_dolor_de_cuerpo_es_mialgias():
    consulta = _consulta(
        ["fiebre", "Dolor de cuerpo"], None,
        30, "no especificado", False, None, None, None, None, None,
    )
    assert consulta["presentes"] == ["fiebre", "mialgias"]


def test_el_inventario_ignora_tildes_y_la_palabra_de():
    sql = ClienteBaseDatos("secreto-de-prueba", "http://x/mcp")._sql_existencias(
        "sales rehidratacion", 2
    )
    assert "LIKE '%sales%rehidratacion%'" in sql
    assert "translate(lower(principio_activo)" in sql
    assert "'%acido%acetilsalicilico%'" in ClienteBaseDatos(
        "secreto-de-prueba", "http://x/mcp"
    )._sql_existencias("Ácido acetilsalicílico", None)


def test_valida_peso_fuera_de_rango():
    _validar_rango(edad=30, peso=70.5)
    for invalido in (0, -5, 600):
        with pytest.raises(ValueError, match="peso fuera de rango"):
            _validar_rango(peso=invalido)


def test_revisar_existencias_separa_productos_distintos(monkeypatch):
    import asyncio
    from contextlib import asynccontextmanager
    from types import SimpleNamespace

    from servidores.medicina.src import base_datos

    class FakeSession:
        def __init__(self, *_args, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def initialize(self):
            return None

        async def call_tool(self, *_args, **_kwargs):
            return SimpleNamespace(
                isError=False,
                structuredContent={
                    "filas": [
                        {
                            "sucursal_id": 2,
                            "sucursal": "Zona 10",
                            "producto_id": 1,
                            "producto": "Acetaminofén",
                            "presentacion": "tabletas 500 mg",
                            "requiere_receta": False,
                            "existencias": 78,
                        },
                        {
                            "sucursal_id": 2,
                            "sucursal": "Zona 10",
                            "producto_id": 2,
                            "producto": "Antigripal",
                            "presentacion": "sobres x 10",
                            "requiere_receta": False,
                            "existencias": 98,
                        },
                    ],
                    "num_filas": 2,
                },
            )

    @asynccontextmanager
    async def fake_stream(*_args, **_kwargs):
        yield (None, None, None)

    monkeypatch.setattr(base_datos, "streamable_http_client", fake_stream)
    monkeypatch.setattr(base_datos, "ClientSession", FakeSession)
    resultado = asyncio.run(
        ClienteBaseDatos("secreto-de-prueba", "http://x/mcp").revisar_existencias(
            "paracetamol", 2
        )
    )
    assert "existencias_total" not in resultado
    assert "aviso" in resultado
    assert len(resultado["existencias_por_producto"]) == 2
    assert resultado["existencias_por_producto"][0]["existencias"] == 78
    assert resultado["existencias_por_producto"][1]["existencias"] == 98
