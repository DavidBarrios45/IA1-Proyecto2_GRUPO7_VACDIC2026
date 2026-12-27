"""La sesión recordada depende del permiso local y de la cuenta vigente."""

from dataclasses import replace

import pytest

from robotin.app import cuentas, recordar

CUENTA = cuentas.Usuario(7, "prueba", "cliente", 2, None)


@pytest.fixture
def permiso(tmp_path, monkeypatch):
    monkeypatch.setenv("BITACORA_ARCHIVO", str(tmp_path / "prueba.log"))
    monkeypatch.setattr(cuentas, "dsn_desde_entorno", lambda: "")
    monkeypatch.setattr(cuentas, "version_actual", lambda *_: (CUENTA, "v1"))
    return recordar.crear(CUENTA, "v1")


def test_restaurar_y_revocar(permiso, tmp_path):
    assert permiso.encode() not in (tmp_path / "sesiones.sqlite3").read_bytes()
    assert recordar.recuperar(permiso) == CUENTA
    assert recordar.recuperar(permiso[:-1]) is None
    clave = recordar.huella(permiso)
    assert recordar.vigente(clave)
    recordar.revocar(clave)
    assert not recordar.vigente(clave)
    assert recordar.recuperar(permiso) is None


def test_caducidad(permiso, monkeypatch):
    futuro = recordar.time.time() + recordar.DURACION + 1
    monkeypatch.setattr(recordar.time, "time", lambda: futuro)
    assert recordar.recuperar(permiso) is None


@pytest.mark.parametrize(
    "datos", [None, (CUENTA, "v2"), (replace(CUENTA, usuario_id=9), "v1")]
)
def test_invalida_si_cambia_la_cuenta(permiso, datos, monkeypatch):
    monkeypatch.setattr(cuentas, "version_actual", lambda *_: datos)
    assert recordar.recuperar(permiso) is None
    assert not recordar.vigente(recordar.huella(permiso))


def test_refresca_rol(permiso, monkeypatch):
    actual = replace(CUENTA, rol="gerente", cliente_id=None)
    monkeypatch.setattr(cuentas, "version_actual", lambda *_: (actual, "v1"))
    assert recordar.recuperar(permiso) == actual
