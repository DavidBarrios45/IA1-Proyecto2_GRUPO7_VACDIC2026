"""Carga de servers.yaml y roles.yaml."""

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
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
    recursos: dict[str, dict[str, frozenset[str]]] = field(default_factory=dict)
    prompts: dict[str, dict[str, frozenset[str]]] = field(default_factory=dict)

    def tarjetas(self, rol: str) -> list[Servidor]:
        """Servidores a los que Robotín se conecta con este rol."""
        return [self.servidores[clave] for clave in self.roles.get(rol, {})]

    def permitida(self, rol: str, tarjeta: str, tool: str) -> bool:
        return tool in self.roles.get(rol, {}).get(tarjeta, ())

    def recursos_de(self, rol: str, tarjeta: str) -> frozenset[str]:
        """URIs y plantillas permitidas. Lo que no está en la lista se oculta."""
        return self.recursos.get(rol, {}).get(tarjeta, frozenset())

    def prompts_de(self, rol: str, tarjeta: str) -> frozenset[str]:
        return self.prompts.get(rol, {}).get(tarjeta, frozenset())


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


def _permisos(seccion: Mapping) -> dict[str, dict[str, frozenset[str]]]:
    return {
        rol: {tarjeta: frozenset(nombres) for tarjeta, nombres in tarjetas.items()}
        for rol, tarjetas in seccion.items()
    }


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
        permisos = _permisos(roles["roles"])
        recursos = _permisos(roles.get("recursos", {}))
        prompts = _permisos(roles.get("prompts", {}))
        confirmar = frozenset(roles["requiere_confirmacion"])
    except (KeyError, TypeError, AttributeError) as error:
        raise ErrorConfiguracion("Falta un campo o tiene un tipo inválido.") from error
    for rol, tarjetas in permisos.items():
        desconocidas = set(tarjetas) - set(servidores)
        if desconocidas:
            raise ErrorConfiguracion(
                f"El rol {rol} usa tarjetas sin servidor: {', '.join(sorted(desconocidas))}."
            )
    for seccion in (recursos, prompts):
        for rol, tarjetas in seccion.items():
            ajenas = set(tarjetas) - set(permisos.get(rol, {}))
            if ajenas:
                raise ErrorConfiguracion(
                    f"El rol {rol} tiene capacidades de tarjetas que no carga: "
                    f"{', '.join(sorted(ajenas))}."
                )
    return Configuracion(servidores, permisos, confirmar, recursos, prompts)
