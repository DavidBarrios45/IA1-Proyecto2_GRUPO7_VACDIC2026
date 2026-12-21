#!/usr/bin/env python3
"""Falla si las líneas agregadas de un diff incluyen una credencial conocida.

Lee un diff unificado por la entrada estándar. Informa archivo, línea y tipo,
nunca el valor. Uso local, antes de un commit:

    git diff --cached --unified=0 | python scripts/revisar_secretos.py
"""

import argparse
import base64
import hashlib
import hmac
import re
import sys
from pathlib import PurePosixPath

PATRONES = {
    "clave de OpenRouter u OpenAI": r"(?<![\w-])sk-(?:or-v1-|proj-)?[A-Za-z0-9_-]{32,}",
    "clave de Groq": r"(?<![\w-])gsk_[A-Za-z0-9]{20,}",
    "clave de API de Google": r"(?<![\w-])AIza[0-9A-Za-z_-]{35}",
    "secreto OAuth de Google": r"GOCSPX-[A-Za-z0-9_-]{20,}",
    "token de GitHub": r"(?<![\w-])(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{40,})",
    "clave de acceso de AWS": r"(?<![\w-])AKIA[0-9A-Z]{16}(?![\w-])",
    "clave de Tailscale": r"(?<![\w-])tskey-[A-Za-z0-9-]{20,}",
    "llave privada": r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----",
    "token JWT": r"eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{20,}",
}
PATRONES = {nombre: re.compile(patron) for nombre, patron in PATRONES.items()}
# Público, de docs/tecnica/contrato-jwt.md (sección 9): sus tokens de ejemplo no
# son credenciales. Cualquier otro JWT sí se reporta.
SECRETO_DE_PRACTICA = b"secreto-de-practica-NO-ES-REAL-0123456789"

# Solo en archivos .env: una variable sensible con un valor que no es de relleno.
VARIABLE = re.compile(
    r"^\s*(?:export\s+)?\w*(?:PASSWORD|SECRET|API_KEY|TOKEN)\s*=\s*(.*)$"
)
RELLENO = ("cambiar", "<", "${", "local-test")
BLOQUE = re.compile(r"^@@ -\S+ \+(\d+)")


def es_env(ruta: str) -> bool:
    nombre = PurePosixPath(ruta).name
    return nombre == ".env" or nombre.startswith(".env.") or nombre.endswith(".env")


def es_env_real(ruta: str) -> bool:
    return es_env(ruta) and not ruta.endswith(".example")


def es_de_practica(valor: str) -> bool:
    firmado, _, firma = valor.rpartition(".")
    if not firmado.startswith("eyJ"):
        return False
    digest = hmac.new(SECRETO_DE_PRACTICA, firmado.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode() == firma


def revisar_linea(ruta: str, texto: str) -> list[str]:
    hallados = [
        nombre
        for nombre, patron in PATRONES.items()
        if any(not es_de_practica(h[0]) for h in patron.finditer(texto))
    ]
    if es_env(ruta) and (variable := VARIABLE.match(texto)):
        valor = variable[1].split(" #")[0].strip().strip("\"'")
        if valor and not valor.lower().startswith(RELLENO):
            hallados.append("contraseña o secreto en un archivo .env")
    return hallados


def revisar(diff: str, prefijo: str = "b/") -> list[tuple[str, int, str]]:
    """Devuelve (archivo, línea, tipo) por cada hallazgo en las líneas agregadas."""
    hallazgos, ruta, numero = [], None, None
    for linea in diff.splitlines():
        if linea.startswith("diff --git "):
            ruta, numero = None, None
        elif numero is None and linea.startswith("+++ "):
            ruta = linea[4:].split("\t")[0].strip('"').removeprefix(prefijo)
            if ruta == "/dev/null":
                ruta = None
            elif es_env_real(ruta):
                hallazgos.append((ruta, 1, "archivo .env versionado"))
        elif bloque := BLOQUE.match(linea):
            numero = int(bloque[1])
        elif ruta and numero is not None and linea.startswith("+"):
            hallazgos += [(ruta, numero, t) for t in revisar_linea(ruta, linea[1:])]
            numero += 1
        elif numero is not None and linea.startswith(" "):
            numero += 1
    return hallazgos


def main() -> int:
    opciones = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    opciones.add_argument("--prefijo", default="b/", help="prefijo de las rutas nuevas")
    prefijo = opciones.parse_args().prefijo
    diff = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    hallazgos = revisar(diff, prefijo)
    for ruta, linea, tipo in hallazgos:
        print(f"::error file={ruta},line={linea}::Posible {tipo}")
    if hallazgos:
        print(f"Se encontraron {len(hallazgos)} posibles credenciales.")
        return 1
    print("Sin credenciales conocidas en las líneas agregadas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
