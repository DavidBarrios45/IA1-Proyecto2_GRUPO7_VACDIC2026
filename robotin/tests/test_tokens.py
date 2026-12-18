"""El token de sesión cumple el contrato que validan los servidores."""

import importlib.util
from pathlib import Path

import pytest

from robotin.app import tokens
from robotin.app.cuentas import Usuario

SECRETO = "secreto-solo-para-pruebas-0123456789abcdef"
RUTA = Path(__file__).resolve().parents[2] / "scripts" / "generar_token.py"
spec = importlib.util.spec_from_file_location("generar_token", RUTA)
contrato = importlib.util.module_from_spec(spec)
spec.loader.exec_module(contrato)

CUENTAS = [
    Usuario(12, "c", "cliente", 15, None),
    Usuario(3, "f", "farmaceutico", None, 2),
    Usuario(1, "g", "gerente", None, None),
]


@pytest.mark.parametrize("cuenta", CUENTAS, ids=lambda c: c.rol)
def test_claims_segun_el_rol(cuenta):
    claims = contrato.verificar(tokens.Sesion(cuenta, SECRETO).token(), SECRETO)
    assert claims["user_id"] == str(cuenta.usuario_id)
    assert (claims["rol"], claims["cliente_id"], claims["sucursal_id"]) == (
        cuenta.rol,
        cuenta.cliente_id,
        cuenta.sucursal_id,
    )
    assert "servicio" not in claims


def test_renueva_solo_cerca_del_vencimiento(monkeypatch):
    reloj = [1_000_000]
    monkeypatch.setattr(tokens.time, "time", lambda: reloj[0])
    sesion = tokens.Sesion(CUENTAS[0], SECRETO, minutos=5)
    primero = sesion.token()
    reloj[0] += 200
    assert sesion.token() == primero
    reloj[0] += 50
    assert sesion.token() != primero


def test_sesion_cerrada_no_firma():
    sesion = tokens.Sesion(CUENTAS[0], SECRETO)
    sesion.cerrar()
    with pytest.raises(RuntimeError):
        sesion.token()


@pytest.mark.parametrize(
    "entorno",
    [
        {"JWT_SECRET": "corto"},
        {"JWT_SECRET": SECRETO, "JWT_EXPIRA_MINUTOS": "60"},
        {"JWT_SECRET": SECRETO, "JWT_EXPIRA_MINUTOS": "diez"},
    ],
)
def test_rechaza_configuracion_insegura(entorno):
    with pytest.raises(ValueError):
        tokens.Sesion.desde_entorno(CUENTAS[0], entorno)


def test_la_sesion_no_expone_secreto_ni_token():
    sesion = tokens.Sesion(CUENTAS[0], SECRETO)
    token = sesion.token()
    assert SECRETO not in repr(sesion) and token not in repr(sesion)
