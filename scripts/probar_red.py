"""Comprueba que las computadoras del grupo se alcancen por la red privada.

En la PC que expone puertos:   python scripts/probar_red.py escuchar 8001 8002
Desde otra PC:                 python scripts/probar_red.py comprobar nombre-pc:8001 nombre-pc:8002

Solo usa la biblioteca estándar. "escuchar" no reemplaza a los servidores MCP:
responde un texto fijo y debe detenerse (Ctrl+C) antes de levantarlos.
"""

import argparse
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RESPUESTA = b"robotin-red OK\n"


class Prueba(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(RESPUESTA)))
        self.end_headers()
        self.wfile.write(RESPUESTA)


def abrir(host: str, puertos: list[int]) -> list[ThreadingHTTPServer]:
    servidores = []
    for puerto in puertos:
        servidor = ThreadingHTTPServer((host, puerto), Prueba)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        servidores.append(servidor)
    return servidores


def alcanza(destino: str, espera: float = 5) -> bool:
    """Intenta una conexión TCP a 'host:puerto' (sirve también para PostgreSQL)."""
    host, _, puerto = destino.rpartition(":")
    if not host or not puerto.isdigit():
        raise ValueError(f"Destino inválido: {destino}. Use host:puerto.")
    try:
        with socket.create_connection((host, int(puerto)), timeout=espera):
            return True
    except OSError:
        return False


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modos = parser.add_subparsers(dest="modo", required=True)
    escuchar = modos.add_parser("escuchar", help="abre puertos de prueba")
    escuchar.add_argument("puertos", type=int, nargs="+")
    escuchar.add_argument("--host", default="0.0.0.0", help="interfaz a usar")
    comprobar = modos.add_parser("comprobar", help="prueba destinos host:puerto")
    comprobar.add_argument("destinos", nargs="+")
    args = parser.parse_args(argumentos)

    if args.modo == "escuchar":
        try:
            abrir(args.host, args.puertos)
        except OSError as error:
            print(f"No se pudo abrir un puerto: {error}", file=sys.stderr)
            return 1
        print(f"Escuchando en {args.puertos}. Ctrl+C para detener.", flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            return 0

    fallos = 0
    for destino in args.destinos:
        try:
            correcto = alcanza(destino)
        except ValueError as error:
            parser.error(str(error))
        fallos += not correcto
        print(f"{'OK   ' if correcto else 'FALLA'} {destino}")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
