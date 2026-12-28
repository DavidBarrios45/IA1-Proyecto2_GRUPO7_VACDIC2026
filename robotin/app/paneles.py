"""Paneles de la interfaz: trazas, confirmación, recursos y prompts."""

import asyncio
import logging
from html import escape
from time import perf_counter

import streamlit as st

from . import vistas
from .agente import Accion
from .configuracion import Servidor
from .mcp_cliente import PARAMETRO, Tarjeta, completar, leer_recurso, obtener_prompt
from .tokens import Sesion
from .trazas import Traza, anotar

LOGGER = logging.getLogger(__name__)
MAXIMO_ADJUNTO = 4000


def _quitar(uri: str) -> None:
    st.session_state["adjuntos"].pop(uri, None)


def recursos_adjuntos(recursos: dict[str, str], *, pendientes: bool = False) -> None:
    if not recursos:
        return
    etiqueta = "Para el próximo mensaje" if pendientes else "Adjuntos"
    with st.container(key="pendientes" if pendientes else None, gap="xxsmall"):
        st.html(f'<div class="rb-label">{etiqueta} · {len(recursos)}</div>')
        for uri, texto in recursos.items():
            with st.container(horizontal=True, wrap=False, gap="xsmall"):
                st.html(
                    f'<details class="rb-file"><summary>{escape(uri)}</summary>'
                    f"{vistas.visor(texto)}</details>",
                    width="stretch",
                )
                if pendientes:
                    st.button(
                        "Quitar",
                        key=f"quitar_{uri}",
                        help=f"Quitar {uri}",
                        on_click=_quitar,
                        args=(uri,),
                    )


def trazas(lista: list[Traza]) -> None:
    if not lista:
        return
    with st.expander(f"Trazas ({len(lista)})"):
        st.html(
            '<div class="rb-view">'
            + "".join(vistas.detalle(traza, i) for i, traza in enumerate(lista, 1))
            + "</div>"
        )


def confirmacion(acciones: list[Accion]) -> bool | None:
    """True si confirma, False si cancela y None mientras no decide."""
    st.warning(
        "Esta acción modifica datos. Revísala antes de confirmar.",
        icon=":material/warning:",
    )
    for accion in acciones:
        st.markdown(f"**{accion.tarjeta}** · `{accion.nombre}`")
        st.html(vistas.campos(accion.argumentos))
    si, no = st.columns(2)
    if si.button("Confirmar", type="primary", key="confirmar", icon=":material/check:"):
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
            Traza(
                **traza,
                respuesta=type(error).__name__,
                estado="error",
                segundos=perf_counter() - inicio,
            ),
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


def _cerrar_vista() -> None:
    st.session_state.pop("abierto", None)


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
        eleccion = st.selectbox(
            "Recurso", list(opciones), key="recurso", on_change=_cerrar_vista
        )
        tarjeta, uri = opciones[eleccion]
        with st.form("form_recurso", border=False):
            valores = {
                nombre: st.text_input(nombre, key=f"recurso_{eleccion}_{nombre}")
                for nombre in PARAMETRO.findall(uri)
            }
            abrir = st.form_submit_button("Abrir", width="stretch")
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
            st.html(
                f'<div class="rb-view"><strong>{escape(nombre)}</strong>'
                f"<small>{escape(final)}</small>{vistas.visor(texto)}</div>"
            )
            if len(texto) > MAXIMO_ADJUNTO:
                st.caption(f"Se adjuntarán los primeros {MAXIMO_ADJUNTO} caracteres.")
            if st.button(
                "Adjuntar a la conversación",
                key="adjuntar",
                type="primary",
                width="stretch",
                disabled="turno" in st.session_state,
            ):
                adjuntos = st.session_state.setdefault("adjuntos", {})
                adjuntos[final] = texto[:MAXIMO_ADJUNTO]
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
        with st.form("form_prompt", border=False):
            valores = {
                a.name: st.text_input(
                    f"{a.name}{' *' if a.required else ''}",
                    key=f"prompt_{eleccion}_{a.name}",
                )
                for a in prompt.arguments or []
            }
            enviar = st.form_submit_button("Usar", disabled=ocupado, width="stretch")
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
