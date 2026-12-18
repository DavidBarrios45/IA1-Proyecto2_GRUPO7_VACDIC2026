"""Autenticación HTTP de Medicina solo atiende a los roles
``farmaceutico`` y ``gerente``  El rol ``cliente`` y los
tokens de servicio se rechazan con ``403 rol_no_permitido`` antes de llegar al MCP.
"""

from dataclasses import dataclass

import jwt
from starlette.datastructures import Headers
from starlette.responses import JSONResponse

# Roles que pueden abrir una sesión contra el servidor de Medicina.
ROLES_PERMITIDOS = frozenset({"farmaceutico", "gerente"})


@dataclass(frozen=True)
class Identidad:
    rol: str
    user_id: str
    cliente_id: int | None
    sucursal_id: int | None

    """Crea una Identidad a partir de los claims del token."""

def validar_identidad(claims: dict) -> Identidad:
    """Comprueba que los claims son coherentes con el rol y devuelve una Identidad."""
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

# Clase que implementa la autenticación HTTP.
class Autenticacion:
    def __init__(self, app, secreto: str, origenes: set[str]):
        # Validación de la longitud del secreto para asegurar seguridad en la firma de JWT.
        if len(secreto) < 32:
            raise ValueError("Defina JWT_SECRET con un mínimo de 32 caracteres.")
        self.app = app
        self.secreto = secreto
        self.origenes = origenes

    # Implementación del protocolo ASGI para interceptar las peticiones HTTP y validar la autenticación.
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Validación del origen de la petición y del token JWT en la cabecera Authorization.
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
        # Medicina no atiende a clientes ni recibe tokens de servicio (solo los emite).
        if "servicio" in claims or identidad.rol not in ROLES_PERMITIDOS:
            await self.error(scope, receive, send, 403, "rol_no_permitido")
            return

        scope.setdefault("state", {})["identidad"] = identidad
        await self.app(scope, receive, send)

    # Implementación de la respuesta de error en formato JSON para las peticiones HTTP no autorizadas o prohibidas.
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
