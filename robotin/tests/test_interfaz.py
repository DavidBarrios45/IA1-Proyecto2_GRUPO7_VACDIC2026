"""La interfaz completa contra el servidor de Citas con agenda simulada."""

import json
import secrets
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage
from streamlit.testing.v1 import AppTest

from robotin.app import modelo
from robotin.app.tokens import Sesion
from robotin.tests.test_agente import (  # noqa: F401 (citas es una fixture)
    ALTA,
    CLIENTE,
    SECRETO,
    ModeloFalso,
    citas,
    llamada,
)

INTERFAZ = Path(__file__).resolve().parents[1] / "app" / "interfaz.py"


@pytest.fixture
def app(citas, tmp_path, monkeypatch):
    bitacora = tmp_path / "bitacora.log"
    # Las variables vacías impiden que un .env local conecte con las PCs del grupo.
    entorno = {
        f"MCP_{s}_URL": "" for s in ("MEDICINA", "SOPORTE", "MARKETING", "BASE_DATOS")
    }
    entorno |= {
        "MCP_CITAS_URL": citas[1],
        "LLM_PROVEEDOR": "prueba",
        "LLM_MODELO": "prueba",
        "BITACORA_ARCHIVO": str(bitacora),
        "JWT_SECRET": secrets.token_urlsafe(48),
    }
    for nombre, valor in entorno.items():
        monkeypatch.setenv(nombre, valor)
    prueba = AppTest.from_file(str(INTERFAZ), default_timeout=30)
    prueba.session_state["sesion"] = Sesion(CLIENTE, SECRETO)
    prueba.bitacora = bitacora
    return prueba


def responde(monkeypatch, *respuestas):
    falso = ModeloFalso(responses=list(respuestas))
    monkeypatch.setattr(modelo, "crear_modelos", lambda: (falso, None))


def boton(app, texto):
    return next(b for b in app.button if b.label == texto)


def test_muestra_los_servicios_caidos(app, monkeypatch):
    responde(monkeypatch, AIMessage("Hola."))
    app.run()
    aviso = app.info[0].value
    assert "Soporte al cliente" in aviso and "Citas" not in aviso


@pytest.mark.parametrize("decision", ["Confirmar", "Cancelar"])
def test_pide_confirmacion_antes_de_agendar(app, citas, monkeypatch, decision):
    responde(monkeypatch, llamada("agendar_cita", ALTA), AIMessage("Listo."))
    altas = citas[0].altas
    app.run()
    app.chat_input[0].set_value("Agenda una cita").run()
    assert citas[0].altas == altas
    assert app.warning and app.chat_input[0].disabled

    boton(app, decision).click().run()
    assert not app.exception
    assert citas[0].altas == altas + (decision == "Confirmar")
    assert not app.warning and not app.chat_input[0].disabled
    assert [m.markdown[0].value for m in app.chat_message] == [
        "Agenda una cita",
        "Listo.",
    ]
    assert any(e.label == "Trazas (1)" for e in app.expander)


def test_abre_un_recurso_y_lo_adjunta(app, monkeypatch):
    responde(monkeypatch, AIMessage("Ya lo vi."))
    app.run()
    app.selectbox(key="recurso").select("Citas · citas://servicios").run()
    boton(app, "Abrir").click().run()
    assert any("Servicio de prueba" in c.value for c in app.sidebar.html)
    boton(app, "Adjuntar a la conversación").click().run()
    pendiente = " ".join(h.value for h in app.html)
    assert "Para el próximo mensaje" in pendiente
    assert "citas://servicios" in pendiente and "Servicio de prueba" in pendiente
    app.chat_input[0].set_value("Resume el adjunto").run()
    assert not app.exception
    enviado = app.session_state["historial"]
    assert (
        "Servicio de prueba" in enviado[0].text
        and enviado[1].text == "Resume el adjunto"
    )
    assert app.session_state["adjuntos"] == {}
    assert not any("Para el próximo mensaje" in h.value for h in app.html)
    assert "Servicio de prueba" in " ".join(h.value for h in app.chat_message[0].html)
    assert app.chat_message[0].markdown[0].value == "Resume el adjunto"


def test_adjuntos_multiples_se_muestran_como_texto(app):
    app.session_state["adjuntos"] = {
        "citas://servicios": "Primero",
        "soporte://<b>": "<script>alert(1)</script> & datos",
    }
    app.run()
    vista = " ".join(h.value for h in app.html)
    assert vista.count("<summary>") == 2
    assert "Primero" in vista and "soporte://&lt;b&gt;" in vista
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; datos" in vista


def test_usa_un_prompt_del_servidor(app, monkeypatch):
    responde(monkeypatch, AIMessage("¿En qué sucursal?"))
    app.run()
    app.selectbox(key="prompt").select("Citas · agendar_guiado").run()
    boton(app, "Usar").click().run()
    assert app.error[0].value == "Completa: servicio."
    app.text_input(key="prompt_Citas · agendar_guiado_servicio").input("prueba")
    boton(app, "Usar").click().run()
    assert not app.exception
    assert app.chat_message[-1].markdown[0].value == "¿En qué sucursal?"
    registro = [json.loads(x) for x in app.bitacora.read_text("utf-8").splitlines()]
    # Las tarjetas sin URL quedan registradas como error al conectar.
    eventos = [e["evento"] for e in registro if e["evento"] != "error"]
    assert eventos == ["prompt", "mensaje", "respuesta"]


def test_quitar_solo_un_adjunto(app, monkeypatch):
    responde(monkeypatch, AIMessage("Listo."))
    app.session_state["adjuntos"] = {"a://1": "Retirado", "b://2": "Conservado"}
    app.run()
    app.button(key="quitar_a://1").click().run()
    assert app.session_state["adjuntos"] == {"b://2": "Conservado"}
    app.chat_input[0].set_value("Resume").run()
    assert not app.exception
    assert "Conservado" in app.session_state["historial"][0].text
    assert all("Retirado" not in m.text for m in app.session_state["historial"])
    assert all(b.label != "Quitar" for b in app.button)


def test_visor_de_traza():
    from robotin.app.trazas import Traza
    from robotin.app.vistas import detalle

    traza = Traza(
        "recurso", "Citas", "servicios", {"id": "<b>"}, '[{"nombre":"<script>"}]', 0.037
    )
    vista = detalle(traza, 1)
    assert "37 ms" in vista and "JSON original" in vista
    assert "&lt;b&gt;" in vista and "&lt;script&gt;" in vista
    assert "<script>" not in vista
