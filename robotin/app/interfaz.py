"""Interfaz de Robotín. Desde la raíz: streamlit run robotin/app/interfaz.py"""

import asyncio
import os
import sqlite3
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))  # streamlit solo agrega la carpeta del script

from robotin.app import paneles, recordar, vistas  # noqa: E402
from robotin.app.agente import Turno, crear_agente, preguntar, resolver  # noqa: E402
from robotin.app.bitacora import registrar  # noqa: E402
from robotin.app.configuracion import ErrorConfiguracion, cargar  # noqa: E402
from robotin.app.cuentas import ErrorCuentas, autenticar_con_version, dsn_desde_entorno  # noqa: E402
from robotin.app.mcp_cliente import Tarjeta, descubrir  # noqa: E402
from robotin.app.modelo import crear_modelos  # noqa: E402
from robotin.app.tokens import Sesion  # noqa: E402


def _origen_inseguro() -> bool:
    """True si la app se sirve por HTTP fuera de localhost/127.0.0.1."""
    try:
        headers = st.context.headers
        host = (headers.get("Host") or "").split(":", 1)[0].strip("[]").lower()
        proto = (headers.get("X-Forwarded-Proto") or "").split(",", 1)[0].strip().lower()
    except Exception:
        return False
    if not host or host in {"localhost", "127.0.0.1", "::1"}:
        return False
    return proto != "https"


def pantalla_login() -> None:
    with st.form("login"):
        st.subheader("Iniciar sesión")
        usuario = st.text_input("Usuario")
        contrasena = st.text_input("Contraseña", type="password")
        mantener = st.checkbox(
            "Mantener sesión iniciada durante 7 días",
            value=True,
            help="Desmarca esta opción en equipos compartidos. Requiere HTTPS o localhost.",
        )
        enviar = st.form_submit_button("Ingresar", type="primary", width="stretch")
    if not enviar:
        return
    try:
        datos = autenticar_con_version(dsn_desde_entorno(), usuario.strip(), contrasena)
        if not datos:
            st.error("Usuario o contraseña incorrectos.")
            return
        cuenta, version = datos
        sesion = Sesion.desde_entorno(cuenta)
        sesion.token()
    except (ErrorCuentas, ValueError) as error:
        st.error(str(error))
        return
    if mantener:
        if _origen_inseguro():
            st.session_state["aviso_sesion"] = (
                "La sesión persistente requiere HTTPS o entrar por localhost/127.0.0.1; "
                "al recargar podría cerrarse la sesión."
            )
        try:
            valor = recordar.crear(cuenta, version)
            st.session_state["permiso"] = recordar.huella(valor)
            st.session_state["cookie"] = valor
        except (OSError, sqlite3.Error):
            st.session_state["aviso_sesion"] = (
                "No se pudo guardar la sesión en este equipo."
            )
    st.session_state["sesion"] = sesion
    st.rerun()


def salir(sesion: Sesion) -> None:
    clave = st.session_state.pop("permiso", None)
    if clave:
        try:
            recordar.revocar(clave)
        except (OSError, sqlite3.Error):
            st.session_state["aviso_sesion"] = (
                "No se pudo revocar el acceso en el servidor."
            )
        st.session_state["cookie"] = ""
    sesion.cerrar()
    for clave in (
        "sesion",
        "tarjetas",
        "historial",
        "chat",
        "turno",
        "adjuntos",
        "abierto",
        "usos",
        "pregunta",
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


def sugerencias(tarjetas: list[Tarjeta]) -> None:
    disponibles = {nombre for t in tarjetas for nombre in t.originales.values()}
    ejemplos = {
        "listar_servicios": "¿Qué servicios ofrecen?",
        "consultar_politica": "¿Cuáles son los horarios de atención?",
        "mis_citas": "¿Qué citas tengo programadas?",
        "listar_vistas": "¿Qué datos puedo consultar?",
    }
    with st.container(key="sugerencias", gap=None):
        for nombre, texto in ejemplos.items():
            if nombre in disponibles and st.button(
                texto, key=f"ejemplo_{nombre}", width="stretch"
            ):
                st.session_state["pregunta"] = texto


def chat(
    sesion: Sesion, tarjetas: list[Tarjeta], prompt: tuple[str, list] | None
) -> None:
    conversacion = st.session_state.setdefault("chat", [])
    adjuntos = st.session_state.setdefault("adjuntos", {})
    turno = st.session_state.get("turno")
    st.html(vistas.cabecera(bool(conversacion)))
    if not conversacion:
        st.html('<div class="rb-welcome">¿En qué puedo ayudarte hoy?</div>')
        if not adjuntos and not st.session_state.get("pregunta"):
            sugerencias(tarjetas)
    if adjuntos and not turno:
        with st.bottom:
            paneles.recursos_adjuntos(adjuntos, pendientes=True)
    caidas = [t.nombre for t in tarjetas if not t.en_linea]
    if caidas:  # a la vista aunque la respuesta del modelo no lo diga
        with st.bottom:
            st.info(
                f"No disponible en este momento: {', '.join(caidas)}. "
                "Lo demás sigue funcionando."
            )
    pregunta = st.chat_input(
        "Escribe tu pregunta", key="pregunta", disabled=turno is not None
    )
    with st.bottom:
        aviso()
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
                    sesion.usuario,
                    "error",
                    tarjeta=tarjeta.nombre,
                    error=tarjeta.detalle,
                )
    tarjetas = st.session_state["tarjetas"]
    rol = sesion.usuario.rol
    with st.sidebar:
        st.markdown(
            vistas.perfil(
                sesion.usuario.usuario,
                rol,
                os.getenv("LLM_PROVEEDOR") or "sin configurar",
                os.getenv("LLM_MODELO") or "sin configurar",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="rb-label">Tarjetas cargadas</div>'
            + "".join(vistas.estado_tarjeta(t) for t in tarjetas),
            unsafe_allow_html=True,
        )
        ocupado = "turno" in st.session_state
        paneles.recursos(sesion, tarjetas, config.servidores)
        prompt = paneles.prompts(sesion, tarjetas, config.servidores, ocupado)
        paneles.trazas(st.session_state.get("usos", []))
        if st.button("Actualizar estado", disabled=ocupado, width="stretch"):
            st.session_state.pop("abierto", None)
            del st.session_state["tarjetas"]
            st.rerun()
        if st.button("Cerrar sesión", type="tertiary", width="stretch"):
            salir(sesion)
            st.rerun()
    chat(sesion, tarjetas, prompt)


def aviso() -> None:
    st.html(
        '<div class="rb-note">Proyecto académico con datos ficticios. '
        "No sustituye el criterio de un profesional de la salud.</div>"
    )


def restaurar() -> None:
    # st.context.cookies corresponde al inicio de la conexión, incluso después de salir.
    if not st.session_state.get("cookie_leida"):
        st.session_state["cookie_leida"] = True
        valor = st.context.cookies.get(recordar.COOKIE)
        if isinstance(valor, str) and valor and "sesion" not in st.session_state:
            cuenta = recordar.recuperar(valor)
            if cuenta:
                st.session_state["sesion"] = Sesion.desde_entorno(cuenta)
                st.session_state["permiso"] = recordar.huella(valor)
            else:
                st.session_state["cookie"] = ""
    elif "permiso" in st.session_state and not recordar.vigente(
        st.session_state["permiso"]
    ):
        salir(st.session_state["sesion"])


def main() -> None:
    load_dotenv(RAIZ / ".env", override=False)
    st.set_page_config(page_title="Robotín")
    st.html(Path(__file__).with_name("robotin.css"))
    try:
        restaurar()
    except (ErrorCuentas, ValueError, OSError, sqlite3.Error):
        if "sesion" in st.session_state:
            salir(st.session_state["sesion"])
        st.warning("No se pudo validar el acceso guardado. Inicia sesión de nuevo.")
    if "cookie" in st.session_state:
        # Solo se inserta el valor hexadecimal generado aquí o la cadena vacía.
        valor = st.session_state.pop("cookie")
        edad = recordar.DURACION if valor else 0
        st.html(
            f'<script>document.cookie="{recordar.COOKIE}={valor}; Path=/; '
            f'Max-Age={edad}; Secure; SameSite=Strict";</script>',
            unsafe_allow_javascript=True,
        )
    if "aviso_sesion" in st.session_state:
        st.warning(st.session_state.pop("aviso_sesion"))
    sesion = st.session_state.get("sesion")
    if sesion is None:
        with st.container(key="acceso"):
            st.html(vistas.cabecera(False))
            pantalla_login()
            aviso()
        return
    try:
        pantalla_principal(sesion)
    except ErrorConfiguracion as error:
        st.error(str(error))


main()
