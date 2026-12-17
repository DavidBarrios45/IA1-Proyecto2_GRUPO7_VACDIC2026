"""Autenticación HTTP de Citas según el contrato JWT de Robotín."""

from dataclasses import dataclass

import jwt
from starlette.datastructures import Headers
from starlette.responses import JSONResponse


@dataclass(frozen=True)
class Identidad:
    rol: str
    user_id: str
    cliente_id: int | None
    sucursal_id: int | None


def validar_identidad(claims: dict) -> Identidad:
    rol, user_id = claims["rol"], claims["user_id"]
    cliente_id, sucursal_id = claims["cliente_id"], claims["sucursal_id"]
    servicio = claims.get("servicio")
    if (
        not isinstance(user_id, str)
        or not user_id.strip()
        or type(claims["exp"]) is not int
    ):
        raise jwt.InvalidTokenError
    for identificador in (cliente_id, sucursal_id):
        if identificador is not None and (
            type(identificador) is not int or not 1 <= identificador <= 2147483647
        ):
            raise jwt.InvalidTokenError
    if "servicio" in claims:
        if (
            (servicio, rol, user_id)
            not in (
                ("medicina", "farmaceutico", "svc:medicina"),
                ("marketing", "gerente", "svc:marketing"),
            )
            or cliente_id is not None
            or sucursal_id is not None
        ):
            raise jwt.InvalidTokenError
    elif (rol, cliente_id is not None, sucursal_id is not None) not in (
        ("cliente", True, False),
        ("farmaceutico", False, True),
        ("gerente", False, False),
    ):
        raise jwt.InvalidTokenError
    return Identidad(rol, user_id, cliente_id, sucursal_id)


class Autenticacion:
    def __init__(self, app, secreto: str, origenes: set[str]):
        if len(secreto) < 32:
            raise ValueError("Defina JWT_SECRET con un mínimo de 32 caracteres.")
        self.app = app
        self.secreto = secreto
        self.origenes = origenes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        origen = headers.get("origin")
        if origen is not None and origen not in self.origenes:
            await self.error(scope, receive, send, 403, "origen_no_permitido")
            return
        esquema, _, token = headers.get("authorization", "").partition(" ")
        if esquema.lower() != "bearer" or not token.strip():
            await self.error(scope, receive, send, 401, "token_ausente")
            return
        try:
            claims = jwt.decode(
                token.strip(),
                self.secreto,
                algorithms=["HS256"],
                leeway=30,
                options={"require": ["exp", "rol", "user_id"]},
            )
            # PyJWT trata null como ausente en require. El contrato exige ambos campos.
            identidad = validar_identidad(claims)
        except jwt.ExpiredSignatureError:
            await self.error(scope, receive, send, 401, "token_expirado")
            return
        except (jwt.InvalidTokenError, KeyError, TypeError, ValueError, OverflowError):
            await self.error(scope, receive, send, 401, "token_invalido")
            return
        if "servicio" in claims:
            await self.error(scope, receive, send, 403, "rol_no_permitido")
            return

        scope.setdefault("state", {})["identidad"] = identidad
        await self.app(scope, receive, send)

    @staticmethod
    async def error(scope, receive, send, status: int, codigo: str):
        headers = (
            {"WWW-Authenticate": 'Bearer realm="robotin"'} if status == 401 else None
        )
        detalle = (
            "Autenticación requerida o inválida."
            if status == 401
            else "Acceso no permitido."
        )
        await JSONResponse(
            {"error": codigo, "detalle": detalle},
            status_code=status,
            headers=headers,
        )(scope, receive, send)
