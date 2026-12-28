"""Inicio de sesión contra usuario_app con el usuario de BD robotin_auth."""

import hashlib
import os
from collections.abc import Mapping
from dataclasses import dataclass

import bcrypt
import psycopg
from psycopg.conninfo import make_conninfo

# Se compara contra este hash cuando la cuenta no existe, para que la respuesta
# no delate qué usuarios hay. Costo 6, el que usa gen_salt('bf') de pgcrypto.
HASH_SEÑUELO = bcrypt.hashpw(os.urandom(32).hex().encode(), bcrypt.gensalt(rounds=6))


class ErrorCuentas(Exception):
    """No se pudo consultar la base. El mensaje es apto para el usuario."""


@dataclass(frozen=True)
class Usuario:
    usuario_id: int
    usuario: str
    rol: str
    cliente_id: int | None
    sucursal_id: int | None


def dsn_desde_entorno(entorno: Mapping[str, str] | None = None) -> str:
    entorno = os.environ if entorno is None else entorno
    clave = entorno.get("ROBOTIN_AUTH_PASSWORD", "")
    if not clave:
        raise ErrorCuentas("Falta configurar ROBOTIN_AUTH_PASSWORD.")
    return make_conninfo(
        host=entorno.get("FARMACIA_DB_HOST") or "localhost",
        port=entorno.get("FARMACIA_DB_PORT") or "5433",
        dbname=entorno.get("FARMACIA_DB_NAME") or "farmacia",
        user="robotin_auth",
        password=clave,
    )


def _coincide(contrasena: str, hash_guardado: bytes) -> bool:
    try:
        # bcrypt solo usa los primeros 72 bytes, igual que pgcrypto.
        return bcrypt.checkpw(contrasena.encode("utf-8")[:72], hash_guardado)
    except ValueError:
        return False


def _fila(dsn: str, usuario: str) -> tuple | None:
    try:
        with psycopg.connect(dsn, connect_timeout=5) as conexion:
            conexion.read_only = True
            return conexion.execute(
                """SELECT usuario_id, usuario, rol, cliente_id, sucursal_id, hash_contrasena
                   FROM farmacia.usuario_app WHERE usuario = %s""",
                (usuario,),
            ).fetchone()
    except psycopg.Error:
        raise ErrorCuentas("No se pudo conectar con la base de cuentas.") from None


def autenticar_con_version(
    dsn: str, usuario: str, contrasena: str
) -> tuple[Usuario, str] | None:
    """Solo para el servidor. La versión vincula el permiso de recordar a esta cuenta."""
    fila = _fila(dsn, usuario)
    hash_guardado = fila[5].encode() if fila else HASH_SEÑUELO
    if not _coincide(contrasena, hash_guardado):
        return None
    if fila is None:
        return None
    return Usuario(*fila[:5]), hashlib.sha256(hash_guardado).hexdigest()


def autenticar(dsn: str, usuario: str, contrasena: str) -> Usuario | None:
    datos = autenticar_con_version(dsn, usuario, contrasena)
    return datos[0] if datos else None


def version_actual(dsn: str, usuario: str) -> tuple[Usuario, str] | None:
    fila = _fila(dsn, usuario)
    if not fila:
        return None
    return Usuario(*fila[:5]), hashlib.sha256(fila[5].encode()).hexdigest()
