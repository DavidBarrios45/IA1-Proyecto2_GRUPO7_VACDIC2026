"""Permisos persistentes del navegador. Independientes del JWT de las tarjetas."""

import hashlib
import re
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager

from . import bitacora, cuentas

DURACION = 7 * 24 * 60 * 60
COOKIE = "__Host-robotin"


@contextmanager
def _base():
    ruta = bitacora.ruta().with_name("sesiones.sqlite3")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(ruta)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS sesiones (
            huella TEXT PRIMARY KEY, usuario TEXT, id INTEGER, version TEXT, vence INTEGER
        )""")
        db.execute("DELETE FROM sesiones WHERE vence <= ?", (int(time.time()),))
        yield db


def huella(valor: str) -> str:
    return hashlib.sha256(valor.encode()).hexdigest()


def crear(cuenta: cuentas.Usuario, version: str) -> str:
    valor = secrets.token_hex(32)
    with _base() as db:
        db.execute(
            "INSERT INTO sesiones VALUES (?, ?, ?, ?, ?)",
            (
                huella(valor),
                cuenta.usuario,
                cuenta.usuario_id,
                version,
                int(time.time()) + DURACION,
            ),
        )
    return valor


def recuperar(valor: str) -> cuentas.Usuario | None:
    if not re.fullmatch("[0-9a-f]{64}", valor):
        return None
    with _base() as db:
        fila = db.execute(
            "SELECT usuario, id, version FROM sesiones WHERE huella = ?",
            (huella(valor),),
        ).fetchone()
    if not fila:
        return None
    usuario, identificador, version = fila
    datos = cuentas.version_actual(cuentas.dsn_desde_entorno(), usuario)
    if (
        datos
        and datos[0].usuario_id == identificador
        and secrets.compare_digest(datos[1], version)
    ):
        return datos[0]
    revocar(huella(valor))
    return None


def revocar(clave: str) -> None:
    with _base() as db:
        db.execute("DELETE FROM sesiones WHERE huella = ?", (clave,))


def vigente(clave: str) -> bool:
    with _base() as db:
        return (
            db.execute("SELECT 1 FROM sesiones WHERE huella = ?", (clave,)).fetchone()
            is not None
        )
