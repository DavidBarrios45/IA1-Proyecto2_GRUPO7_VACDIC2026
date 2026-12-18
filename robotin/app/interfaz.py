"""Interfaz de Robotín. Desde la raíz: streamlit run robotin/app/interfaz.py"""

import asyncio
import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))  # streamlit solo agrega la carpeta del script

from robotin.app.agente import crear_agente, responder  # noqa: E402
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
    for clave in ("sesion", "tarjetas", "historial", "chat"):
        st.session_state.pop(clave, None)


def chat(sesion: Sesion, tarjetas: list[Tarjeta]) -> None:
    conversacion = st.session_state.setdefault("chat", [])
    for autor, texto in conversacion:
        st.chat_message(autor).write(texto)
    pregunta = st.chat_input("Escribe tu pregunta")
    if not pregunta:
        return
    st.chat_message("user").write(pregunta)
    try:
        principal, respaldo = crear_modelos()
    except ValueError as error:
        st.error(str(error))
        return
    agente = crear_agente(principal, sesion.usuario, tarjetas, respaldo)
    with st.spinner("Robotín está pensando..."):
        respuesta, historial = asyncio.run(
            responder(agente, st.session_state.get("historial", []), pregunta)
        )
    st.session_state["historial"] = historial
    conversacion += [("user", pregunta), ("assistant", respuesta)]
    st.chat_message("assistant").write(respuesta)


def pantalla_principal(sesion: Sesion) -> None:
    if "tarjetas" not in st.session_state:
        with st.spinner("Conectando con las tarjetas..."):
            st.session_state["tarjetas"] = asyncio.run(descubrir(cargar(), sesion))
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
                f"🟢 en línea · {len(tarjeta.tools)} herramientas"
                if tarjeta.en_linea
                else f"🔴 {tarjeta.detalle}"
            )
            st.write(f"- {tarjeta.nombre}: {estado}")
        if st.button("Actualizar estado"):
            del st.session_state["tarjetas"]
            st.rerun()
        if st.button("Cerrar sesión"):
            salir(sesion)
            st.rerun()
    chat(sesion, tarjetas)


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
