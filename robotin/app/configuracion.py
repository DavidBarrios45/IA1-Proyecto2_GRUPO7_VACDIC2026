"""Carga de servers.yaml y roles.yaml."""

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import yaml

CARPETA = Path(__file__).resolve().parents[1] / "config"
VARIABLE = re.compile(r"\$\{(\w+)\}")


class ErrorConfiguracion(Exception):
    """La configuración está incompleta o es incoherente."""


@dataclass(frozen=True)
class Servidor:
    clave: str
    nombre: str
    url: str | None  # None: falta su variable de entorno


@dataclass(frozen=True)
class Configuracion:
    servidores: dict[str, Servidor]
    roles: dict[str, dict[str, frozenset[str]]]
    requiere_confirmacion: frozenset[str]

    def tarjetas(self, rol: str) -> list[Servidor]:
        """Servidores a los que Robotín se conecta con este rol."""
        return [self.servidores[clave] for clave in self.roles.get(rol, {})]

    def permitida(self, rol: str, tarjeta: str, tool: str) -> bool:
        return tool in self.roles.get(rol, {}).get(tarjeta, ())


def _url(plantilla: str, entorno: Mapping[str, str]) -> str | None:
    faltan = [v for v in VARIABLE.findall(plantilla) if not entorno.get(v, "").strip()]
    if faltan:
        return None
    return VARIABLE.sub(lambda m: entorno[m[1]].strip(), plantilla)


def _leer(ruta: Path) -> dict:
    try:
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ErrorConfiguracion(f"No se pudo leer {ruta.name}.") from error
    if not isinstance(datos, dict):
        raise ErrorConfiguracion(f"{ruta.name} está vacío o mal formado.")
    return datos


def cargar(
    carpeta: Path = CARPETA, entorno: Mapping[str, str] | None = None
) -> Configuracion:
    """Un servidor sin URL no detiene la carga: Robotín lo muestra como caído."""
    entorno = os.environ if entorno is None else entorno
    servers, roles = _leer(carpeta / "servers.yaml"), _leer(carpeta / "roles.yaml")
    try:
        servidores = {
            clave: Servidor(clave, datos["nombre"], _url(datos["url"], entorno))
            for clave, datos in servers["servidores"].items()
        }
        permisos = {
            rol: {tarjeta: frozenset(tools) for tarjeta, tools in tarjetas.items()}
            for rol, tarjetas in roles["roles"].items()
        }
        confirmar = frozenset(roles["requiere_confirmacion"])
    except (KeyError, TypeError, AttributeError) as error:
        raise ErrorConfiguracion("Falta un campo o tiene un tipo inválido.") from error
    for rol, tarjetas in permisos.items():
        desconocidas = set(tarjetas) - set(servidores)
        if desconocidas:
            raise ErrorConfiguracion(
                f"El rol {rol} usa tarjetas sin servidor: {', '.join(sorted(desconocidas))}."
            )
    return Configuracion(servidores, permisos, confirmar)
