"""Paneles de la interfaz: trazas, confirmación, recursos y prompts."""

import asyncio
import logging
from html import escape
from time import perf_counter

import streamlit as st

from .agente import Accion
from .configuracion import Servidor
from .mcp_cliente import PARAMETRO, Tarjeta, completar, leer_recurso, obtener_prompt
from .tokens import Sesion
from .trazas import Traza, anotar

LOGGER = logging.getLogger(__name__)
MAXIMO_VISIBLE = 4000  # caracteres que se muestran o adjuntan de una respuesta
ETIQUETAS = {
    "ok": ":green-badge[:material/check_circle: Completada]",
    "error": ":red-badge[:material/error: Error]",
    "cancelada": ":orange-badge[:material/block: Cancelada]",
}


def recursos_adjuntos(recursos: dict[str, str], *, pendientes: bool = False) -> None:
    """Muestra el texto exacto adjunto, sin interpretar HTML ni Markdown del servidor."""
    if not recursos:
        return
    etiqueta = "Para el próximo mensaje" if pendientes else "Adjuntos"
    clase = "rb-recurso rb-pendiente" if pendientes else "rb-recurso"
    elementos = "".join(
        f'<div class="{clase}">'
        f'<details><summary>{escape(uri)}</summary></details>'
        f'<div class="rb-vista" tabindex="0">{escape(texto)}</div></div>'
        for uri, texto in recursos.items()
    )
    st.html(
        f'<div class="rb-adjuntos"><div class="rb-etiqueta">{etiqueta} · {len(recursos)}</div>'
        f'{elementos}</div>'
    )


def trazas(lista: list[Traza]) -> None:
    if not lista:
        return
    with st.expander(f"Trazas ({len(lista)})"):
        for traza in lista:
            st.markdown(
                f"{ETIQUETAS[traza.estado]} **{traza.tarjeta}** · {traza.tipo} "
                f"`{traza.nombre}` · {traza.segundos:.2f} s"
            )
            st.json(traza.argumentos, expanded=False)
            st.code(traza.respuesta[:MAXIMO_VISIBLE] or "(sin contenido)", language=None)


def confirmacion(acciones: list[Accion]) -> bool | None:
    """True si confirma, False si cancela y None mientras no decide."""
    st.warning(
        "Esta acción modifica datos. Revísala antes de confirmar.",
        icon=":material/warning:",
    )
    for accion in acciones:
        st.markdown(f"**{accion.tarjeta}** · `{accion.nombre}`")
        st.json(accion.argumentos)
    si, no = st.columns(2)
    if si.button(
        "Confirmar", type="primary", key="confirmar", icon=":material/check:"
    ):
        return True
    if no.button("Cancelar", key="cancelar", icon=":material/close:"):
        return False
    return None


def _usar(sesion: Sesion, traza: dict, pedir):
    """Ejecuta una lectura MCP y la traza. Devuelve None si falla."""
    inicio = perf_counter()
    usadas = st.session_state.setdefault("usos", [])
    try:
        resultado = asyncio.run(pedir)
    except Exception as error:
        LOGGER.warning("Falló %s: %s", traza["nombre"], type(error).__name__)
        anotar(
            usadas,
            sesion.usuario,
            Traza(**traza, respuesta=type(error).__name__, estado="error"),
        )
        st.error("No se pudo completar. Revisa los datos o el estado de la tarjeta.")
        return None
    texto = (
        resultado
        if isinstance(resultado, str)
        else "\n".join(m.text for m in resultado)
    )
    anotar(
        usadas,
        sesion.usuario,
        Traza(**traza, respuesta=texto, segundos=perf_counter() - inicio),
    )
    return resultado


def recursos(
    sesion: Sesion, tarjetas: list[Tarjeta], servidores: dict[str, Servidor]
) -> None:
    opciones = {}
    for tarjeta in tarjetas:
        for recurso in tarjeta.recursos:
            opciones[f"{tarjeta.nombre} · {recurso.uri}"] = (tarjeta, str(recurso.uri))
        for plantilla in tarjeta.plantillas:
            opciones[f"{tarjeta.nombre} · {plantilla.uriTemplate}"] = (
                tarjeta,
                plantilla.uriTemplate,
            )
    with st.expander("Recursos"):
        if not opciones:
            st.caption("No hay recursos disponibles.")
            return
        eleccion = st.selectbox("Recurso", list(opciones), key="recurso")
        tarjeta, uri = opciones[eleccion]
        with st.form("form_recurso"):
            valores = {
                nombre: st.text_input(nombre, key=f"recurso_{eleccion}_{nombre}")
                for nombre in PARAMETRO.findall(uri)
            }
            abrir = st.form_submit_button("Abrir")
        if abrir:
            st.session_state.pop("abierto", None)
            if not all(v.strip() for v in valores.values()):
                st.error("Completa todos los campos.")
                return
            final = completar(uri, valores)
            texto = _usar(
                sesion,
                {
                    "tipo": "recurso",
                    "tarjeta": tarjeta.nombre,
                    "nombre": uri,
                    "argumentos": valores,
                },
                leer_recurso(servidores[tarjeta.clave], sesion, final),
            )
            if texto is not None:
                st.session_state["abierto"] = (tarjeta.nombre, final, texto)
        abierto = st.session_state.get("abierto")
        if abierto:
            nombre, final, texto = abierto
            st.caption(f"{nombre} · {final}")
            st.code(texto[:MAXIMO_VISIBLE], language=None)
            if st.button("Adjuntar a la conversación", key="adjuntar"):
                adjuntos = st.session_state.setdefault("adjuntos", {})
                adjuntos[final] = texto[:MAXIMO_VISIBLE]
                st.session_state.pop("abierto")
                st.rerun()


def prompts(
    sesion: Sesion,
    tarjetas: list[Tarjeta],
    servidores: dict[str, Servidor],
    ocupado: bool,
) -> tuple[str, list] | None:
    """Devuelve (título, mensajes) cuando el usuario pide usar un prompt."""
    opciones = {
        f"{tarjeta.nombre} · {prompt.name}": (tarjeta, prompt)
        for tarjeta in tarjetas
        for prompt in tarjeta.prompts
    }
    with st.expander("Prompts"):
        if not opciones:
            st.caption("No hay prompts disponibles.")
            return None
        eleccion = st.selectbox("Prompt", list(opciones), key="prompt")
        tarjeta, prompt = opciones[eleccion]
        if prompt.description:
            st.caption(prompt.description)
        with st.form("form_prompt"):
            valores = {
                a.name: st.text_input(
                    f"{a.name}{' *' if a.required else ''}",
                    key=f"prompt_{eleccion}_{a.name}",
                )
                for a in prompt.arguments or []
            }
            enviar = st.form_submit_button("Usar", disabled=ocupado)
        if not enviar:
            return None
        faltan = [
            a.name
            for a in prompt.arguments or []
            if a.required and not valores[a.name].strip()
        ]
        if faltan:
            st.error(f"Completa: {', '.join(faltan)}.")
            return None
        argumentos = {k: v.strip() for k, v in valores.items() if v.strip()}
        mensajes = _usar(
            sesion,
            {
                "tipo": "prompt",
                "tarjeta": tarjeta.nombre,
                "nombre": prompt.name,
                "argumentos": argumentos,
            },
            obtener_prompt(servidores[tarjeta.clave], sesion, prompt.name, argumentos),
        )
        if mensajes is None:
            return None
        detalle = ", ".join(f"{k}: {v}" for k, v in argumentos.items())
        return f"Prompt `{prompt.name}` · {detalle}", mensajes
