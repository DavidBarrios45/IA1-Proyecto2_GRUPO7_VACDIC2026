"""Interfaz de Robotín. Desde la raíz: streamlit run robotin/app/interfaz.py"""

import os
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))  # streamlit solo agrega la carpeta del script

from robotin.app.configuracion import ErrorConfiguracion, cargar  # noqa: E402
from robotin.app.cuentas import ErrorCuentas, autenticar, dsn_desde_entorno  # noqa: E402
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


def pantalla_principal(sesion: Sesion) -> None:
    config = cargar()
    rol = sesion.usuario.rol
    with st.sidebar:
        st.write(f"**Usuario:** {sesion.usuario.usuario}")
        st.write(f"**Rol:** {rol}")
        st.write(
            f"**Modelo:** {os.getenv('LLM_PROVEEDOR') or 'sin configurar'}"
            f" · {os.getenv('LLM_MODELO') or 'sin configurar'}"
        )
        st.subheader("Tarjetas cargadas")
        for tarjeta in config.tarjetas(rol):
            estado = "" if tarjeta.url else " (sin URL configurada)"
            st.write(f"- {tarjeta.nombre}{estado}")
        if st.button("Cerrar sesión"):
            sesion.cerrar()
            del st.session_state["sesion"]
            st.rerun()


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
