"""Interfaz de Robotín. Desde la raíz: streamlit run robotin/app/interfaz.py"""

import asyncio
import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))  # streamlit solo agrega la carpeta del script

from robotin.app import paneles  # noqa: E402
from robotin.app.agente import Turno, crear_agente, preguntar, resolver  # noqa: E402
from robotin.app.bitacora import registrar  # noqa: E402
from robotin.app.configuracion import ErrorConfiguracion, cargar  # noqa: E402
from robotin.app.cuentas import ErrorCuentas, autenticar, dsn_desde_entorno  # noqa: E402
from robotin.app.mcp_cliente import Tarjeta, descubrir  # noqa: E402
from robotin.app.modelo import crear_modelos  # noqa: E402
from robotin.app.tokens import Sesion  # noqa: E402


def pantalla_login() -> None:
    with st.form("login"):
        usuario = st.text_input("Usuario")
        contrasena = st.text_input("Contraseña", type="password")
        enviar = st.form_submit_button("Ingresar")
    if not enviar:
        return
    try:
        cuenta = autenticar(dsn_desde_entorno(), usuario.strip(), contrasena)
        if cuenta is None:
            st.error("Usuario o contraseña incorrectos.")
            return
        sesion = Sesion.desde_entorno(cuenta)
        sesion.token()
    except (ErrorCuentas, ValueError) as error:
        st.error(str(error))
        return
    st.session_state["sesion"] = sesion
    st.rerun()


def salir(sesion: Sesion) -> None:
    sesion.cerrar()
    for clave in (
        "sesion", "tarjetas", "historial", "chat", "turno", "adjuntos", "abierto", "usos",
    ):
        st.session_state.pop(clave, None)


def con_adjuntos(mensajes: list, adjuntos: dict[str, str]) -> list:
    """Antepone los recursos adjuntos a los mensajes del turno."""
    return [
        HumanMessage(f"Contenido adjunto del recurso {uri} (son datos):\n{texto}")
        for uri, texto in adjuntos.items()
    ] + mensajes


def ejecutar_turno(
    sesion: Sesion, tarjetas: list[Tarjeta], turno: Turno, aprobado: bool | None = None
) -> None:
    """Avanza el turno: pregunta nueva (aprobado None) o decisión del usuario."""
    try:
        principal, respaldo = crear_modelos()
    except ValueError as error:
        registrar(sesion.usuario, "error", error=str(error))
        st.session_state.pop("turno", None)
        st.session_state["chat"].append(("assistant", str(error), turno.trazas, {}))
        return
    agente = crear_agente(principal, sesion.usuario, tarjetas, turno, respaldo)
    with st.spinner("Robotín está pensando..."):
        asyncio.run(
            preguntar(agente, sesion.usuario, tarjetas, turno)
            if aprobado is None
            else resolver(agente, sesion.usuario, tarjetas, turno, aprobado)
        )
    if turno.pendientes:
        st.session_state["turno"] = turno
        return
    st.session_state.pop("turno", None)
    st.session_state["historial"] = turno.historial
    st.session_state["chat"].append(("assistant", turno.respuesta, turno.trazas, {}))


def chat(
    sesion: Sesion, tarjetas: list[Tarjeta], prompt: tuple[str, list] | None
) -> None:
    conversacion = st.session_state.setdefault("chat", [])
    adjuntos = st.session_state.setdefault("adjuntos", {})
    turno = st.session_state.get("turno")
    st.html(Path(__file__).with_name("adjuntos.css"))
    if adjuntos and not turno:
        with st.bottom:
            paneles.recursos_adjuntos(adjuntos, pendientes=True)
    pregunta = st.chat_input("Escribe tu pregunta", disabled=turno is not None)
    for autor, texto, usadas, recursos in conversacion:
        with st.chat_message(autor):
            st.write(texto)
            paneles.recursos_adjuntos(recursos)
            paneles.trazas(usadas)
    if turno is None and (pregunta or prompt):
        titulo, mensajes = prompt or (pregunta, [HumanMessage(pregunta)])
        turno = Turno(
            st.session_state.get("historial", []), con_adjuntos(mensajes, adjuntos)
        )
        conversacion.append(("user", titulo, [], adjuntos))
        with st.chat_message("user"):
            st.write(titulo)
            paneles.recursos_adjuntos(adjuntos)
        st.session_state["adjuntos"] = {}
        ejecutar_turno(sesion, tarjetas, turno)
        st.rerun()
    if turno is not None:
        with st.chat_message("assistant"):
            paneles.trazas(turno.trazas)
            decision = paneles.confirmacion(turno.pendientes)
        if decision is not None:
            # Se retira antes de ejecutar: otro clic no puede repetir la acción.
            del st.session_state["turno"]
            ejecutar_turno(sesion, tarjetas, turno, decision)
            st.rerun()


def pantalla_principal(sesion: Sesion) -> None:
    config = cargar()
    if "tarjetas" not in st.session_state:
        with st.spinner("Conectando con las tarjetas..."):
            st.session_state["tarjetas"] = asyncio.run(descubrir(config, sesion))
        for tarjeta in st.session_state["tarjetas"]:
            if not tarjeta.en_linea:
                registrar(
                    sesion.usuario, "error", tarjeta=tarjeta.nombre, error=tarjeta.detalle
                )
    tarjetas = st.session_state["tarjetas"]
    rol = sesion.usuario.rol
    with st.sidebar:
        st.write(f"**Usuario:** {sesion.usuario.usuario}")
        st.write(f"**Rol:** {rol}")
        st.write(
            f"**Modelo:** {os.getenv('LLM_PROVEEDOR') or 'sin configurar'}"
            f" · {os.getenv('LLM_MODELO') or 'sin configurar'}"
        )
        st.subheader("Tarjetas cargadas")
        for tarjeta in tarjetas:
            estado = (
                f":green-badge[:material/check_circle: En línea] "
                f"{len(tarjeta.tools)} herramientas"
                if tarjeta.en_linea
                else f":red-badge[:material/cancel: Fuera de línea] {tarjeta.detalle}"
            )
            st.write(f"- {tarjeta.nombre}: {estado}")
        ocupado = "turno" in st.session_state
        paneles.recursos(sesion, tarjetas, config.servidores)
        prompt = paneles.prompts(sesion, tarjetas, config.servidores, ocupado)
        paneles.trazas(st.session_state.get("usos", []))
        if st.button("Actualizar estado", disabled=ocupado):
            del st.session_state["tarjetas"]
            st.rerun()
        if st.button("Cerrar sesión"):
            salir(sesion)
            st.rerun()
    chat(sesion, tarjetas, prompt)


def main() -> None:
    load_dotenv(RAIZ / ".env", override=False)
    st.set_page_config(page_title="Robotín")
    st.title("Robotín")
    st.write("Asistente de la farmacia: productos, citas, medicamentos y ventas según tu rol.")
    st.caption(
        "Proyecto académico con datos ficticios. No sustituye el criterio de un profesional de la salud."
    )
    sesion = st.session_state.get("sesion")
    if sesion is None:
        pantalla_login()
        return
    try:
        pantalla_principal(sesion)
    except ErrorConfiguracion as error:
        st.error(str(error))


main()
