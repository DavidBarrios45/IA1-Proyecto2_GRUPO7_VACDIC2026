"""Trazas: qué tarjeta y qué capacidad se usó, con qué y cuánto tardó.

Cada traza se muestra en el panel y queda en la bitácora. El resultado solo se
muestra en el panel: puede traer datos que no conviene guardar en disco.
"""

from dataclasses import dataclass, field

from .bitacora import registrar
from .cuentas import Usuario


@dataclass(frozen=True)
class Traza:
    tipo: str  # herramienta, recurso o prompt
    tarjeta: str
    nombre: str
    argumentos: dict = field(default_factory=dict)
    respuesta: str = ""
    segundos: float = 0.0
    estado: str = "ok"  # ok, error o cancelada


def anotar(trazas: list[Traza], usuario: Usuario, traza: Traza) -> None:
    trazas.append(traza)
    datos = {
        "tarjeta": traza.tarjeta,
        "nombre": traza.nombre,
        "argumentos": traza.argumentos,
        "estado": traza.estado,
        "segundos": round(traza.segundos, 3),
    }
    if traza.estado == "error":
        datos["error"] = traza.respuesta[:500]
    registrar(usuario, traza.tipo, **datos)
