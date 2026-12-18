"""Firma del JWT de la sesión (docs/tecnica/contrato-jwt.md).

El token solo viaja en el encabezado Authorization: nunca entra a los mensajes
del modelo, a la bitácora ni a las trazas.
"""

import os
import time
from collections.abc import Mapping

import jwt

from .cuentas import Usuario

MARGEN_RENOVACION = 60  # segundos


class Sesion:
    def __init__(self, usuario: Usuario, secreto: str, minutos: int = 10):
        if len(secreto) < 32:
            raise ValueError("Defina JWT_SECRET con un mínimo de 32 caracteres.")
        if not 5 <= minutos <= 15:
            raise ValueError("JWT_EXPIRA_MINUTOS debe estar entre 5 y 15.")
        self.usuario = usuario
        self._secreto = secreto
        self._minutos = minutos
        self._token = ""
        self._expira = 0
        self._activa = True

    @classmethod
    def desde_entorno(
        cls, usuario: Usuario, entorno: Mapping[str, str] | None = None
    ) -> "Sesion":
        entorno = os.environ if entorno is None else entorno
        texto = (entorno.get("JWT_EXPIRA_MINUTOS") or "10").strip()
        if not texto.isdigit():
            raise ValueError("JWT_EXPIRA_MINUTOS debe ser un número entero.")
        return cls(usuario, entorno.get("JWT_SECRET", ""), int(texto))

    def token(self) -> str:
        """Token vigente; firma uno nuevo cuando al actual le queda poco."""
        if not self._activa:
            raise RuntimeError("La sesión está cerrada.")
        ahora = int(time.time())
        if self._expira - ahora <= MARGEN_RENOVACION:
            self._expira = ahora + self._minutos * 60
            self._token = jwt.encode(
                {
                    "rol": self.usuario.rol,
                    "user_id": str(self.usuario.usuario_id),
                    "cliente_id": self.usuario.cliente_id,
                    "sucursal_id": self.usuario.sucursal_id,
                    "exp": self._expira,
                },
                self._secreto,
                algorithm="HS256",
            )
        return self._token

    def cerrar(self) -> None:
        self._activa = False
        self._token = ""
