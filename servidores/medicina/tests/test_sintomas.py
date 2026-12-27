"""Cómo llegan los síntomas a Prolog y los nombres al inventario."""

import pytest

pytest.importorskip("mcp", reason="requiere el SDK de MCP")

from servidores.medicina.src.base_datos import ClienteBaseDatos
from servidores.medicina.src.servidor import _consulta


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
