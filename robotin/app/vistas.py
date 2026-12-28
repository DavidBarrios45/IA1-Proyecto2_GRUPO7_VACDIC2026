"""Fragmentos de presentación. Los valores de MCP siempre se muestran como texto."""

import json
from base64 import b64encode
from html import escape
from pathlib import Path

from .trazas import Traza

ICONO = b64encode(Path(__file__).with_name("robotin.svg").read_bytes()).decode()
ESTADOS = {"ok": "Completada", "error": "Error", "cancelada": "Cancelada"}


def bloque(texto: str) -> str:
    return f'<pre class="rb-code" tabindex="0">{escape(texto)}</pre>'


def campos(datos: dict) -> str:
    filas = []
    for clave, valor in datos.items():
        if not isinstance(valor, str):
            valor = json.dumps(valor, ensure_ascii=False, indent=2)
        filas.append(f"<dt>{escape(clave)}</dt><dd>{escape(valor)}</dd>")
    return '<dl class="rb-fields">' + "".join(filas) + "</dl>"


def visor(texto: str) -> str:
    """Resumen navegable y original íntegro, incluso para JSON extenso."""
    if not texto:
        return "<small>Sin contenido</small>"
    try:
        datos = json.loads(texto)
    except (ValueError, RecursionError):
        return bloque(texto)
    registros = datos if isinstance(datos, list) else [datos]
    if not registros or not all(isinstance(r, dict) and r for r in registros):
        return bloque(texto)
    total = len(registros)
    partes = []
    for i, registro in enumerate(registros[:30], 1):
        titulo = next(
            (
                registro[k]
                for k in ("nombre", "name", "id", "titulo")
                if isinstance(registro.get(k), (str, int))
            ),
            f"Registro {i}",
        )
        partes.append(
            f'<details class="rb-record"{" open" if i == 1 else ""}>'
            f"<summary>{escape(str(titulo))}</summary>{campos(registro)}</details>"
        )
    cuenta = f"{total} registro" + ("s" if total != 1 else "")
    if total > 30:
        cuenta = f"Primeros 30 de {cuenta}"
    return (
        f'<small>JSON · {cuenta}</small><div class="rb-scroll">{"".join(partes)}</div>'
        f"<details><summary>JSON original</summary>{bloque(texto)}</details>"
    )


def detalle(traza: Traza, numero: int) -> str:
    estado = ESTADOS[traza.estado]
    tiempo = (
        f"{traza.segundos * 1000:.0f} ms"
        if traza.segundos < 1
        else f"{traza.segundos:.2f} s"
    )
    argumentos = (
        campos(traza.argumentos)
        if traza.argumentos
        else "<small>Sin argumentos</small>"
    )
    return (
        f'<details class="rb-trace"><summary>'
        f'<span class="rb-status {traza.estado}">{estado}</span> · {tiempo}'
        f"<b>{numero:02} · {escape(traza.tarjeta)}</b>"
        f"<small>{escape(traza.tipo)} · {escape(traza.nombre)}</small></summary>"
        f"<strong>Argumentos</strong>{argumentos}"
        f"<strong>Respuesta</strong>{visor(traza.respuesta)}</details>"
    )


def cabecera(compacta: bool) -> str:
    return f"""
    <div class="rb-hero {"compacta" if compacta else ""}">
      <img src="data:image/svg+xml;base64,{ICONO}" width="94" alt="">
      <div><h1>Robotín</h1><p>Asistente de farmacia</p></div>
    </div>"""


def perfil(usuario: str, rol: str, proveedor: str, modelo: str) -> str:
    return (
        f'<div class="rb-profile"><span>{escape(usuario[:1].upper())}</span>'
        f"<div><b>{escape(usuario)}</b><small>Rol · {escape(rol)}</small></div></div>"
        f'<div class="rb-model">Modelo · {escape(proveedor)}<b>{escape(modelo)}</b></div>'
    )


def estado_tarjeta(tarjeta) -> str:
    cantidad = len(tarjeta.tools)
    if tarjeta.en_linea:
        clase, estado = "ok", "En línea"
        detalle = "1 herramienta" if cantidad == 1 else f"{cantidad} herramientas"
    else:
        clase, estado, detalle = "error", "Sin conexión", tarjeta.detalle
    return (
        f'<div class="rb-service"><b>{escape(tarjeta.nombre)}</b>'
        f'<span class="rb-status {clase}">{estado}</span>'
        f"<small>{escape(detalle)}</small></div>"
    )
