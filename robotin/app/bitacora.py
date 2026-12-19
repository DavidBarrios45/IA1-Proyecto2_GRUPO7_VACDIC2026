"""Bitácora de Robotín: una línea JSON por evento, con fecha y hora de Guatemala.

Nunca recibe contraseñas ni tokens. El archivo (*.log) no se versiona.
"""

import json
import logging
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .cuentas import Usuario

LOGGER = logging.getLogger(__name__)
PREDETERMINADA = Path(__file__).resolve().parents[2] / "logs" / "bitacora.log"


def ruta() -> Path:
    return Path(os.getenv("BITACORA_ARCHIVO") or PREDETERMINADA)


def registrar(usuario: Usuario, evento: str, **datos) -> None:
    """Un fallo al escribir no interrumpe la conversación."""
    linea = {
        "fecha": datetime.now(ZoneInfo("America/Guatemala")).isoformat(
            timespec="seconds"
        ),
        "usuario_id": usuario.usuario_id,
        "rol": usuario.rol,
        "evento": evento,
        **datos,
    }
    try:
        archivo = ruta()
        archivo.parent.mkdir(parents=True, exist_ok=True)
        with archivo.open("a", encoding="utf-8") as salida:
            salida.write(json.dumps(linea, ensure_ascii=False, default=str) + "\n")
    except OSError as error:
        LOGGER.warning("No se pudo escribir la bitácora: %s", type(error).__name__)
