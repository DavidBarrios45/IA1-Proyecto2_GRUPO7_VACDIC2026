import asyncio
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from time import time

import httpx
import jwt
import psycopg
import pytest
from mcp import ClientSession, McpError
from mcp.client.streamable_http import streamable_http_client
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from servidores.citas.src.agenda import TZ, Agenda
from servidores.citas.src.calendario import CalendarioError
from servidores.citas.src.servidor import crear_app

SECRETO = "secreto-local-para-la-agenda-en-pytest"
URL = "http://testserver/mcp"


class CalendarioSimulado:
    def __init__(self):
        self.eventos = {}
        self.externos = []
        self.fallar = False

    def ocupados(self, calendario, inicio, fin):
        return self.externos + [
            (evento["inicio"], evento["fin"])
            for (cal, _), evento in self.eventos.items()
            if cal == calendario
        ]

    def crear(self, calendario, evento, cita, inicio, fin):
        self.eventos[(calendario, evento)] = {
            "cita_id": cita,
            "inicio": inicio,
            "fin": fin,
        }
        if self.fallar:
            raise CalendarioError("Fallo después de enviar el evento.")

    def borrar(self, calendario, evento):
        self.eventos.pop((calendario, evento), None)

    def asistencia(self, calendario, evento, cita, asistio):
        self.eventos[(calendario, evento)]["asistio"] = asistio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def entorno():
    admin = os.getenv("CITAS_ADMIN_DSN")
    password = os.getenv("ROBOTIN_CITAS_PASSWORD")
    if not admin or not password:
        pytest.skip(
            "Define CITAS_ADMIN_DSN y ROBOTIN_CITAS_PASSWORD para la integración."
        )
    conninfo = conninfo_to_dict(admin)
    if conninfo.get("dbname") != "citas_test":
        pytest.fail("La integración requiere una base descartable citas_test.")
    with psycopg.connect(admin) as db:
        db.execute("TRUNCATE agenda.cita RESTART IDENTITY")
    app_dsn = make_conninfo(
        **{**conninfo, "user": "robotin_citas", "password": password}
    )
    calendario = CalendarioSimulado()
    app = crear_app(SECRETO, set(), Agenda(app_dsn, calendario))
    yield app, calendario, admin
    with psycopg.connect(admin) as db:
        db.execute("TRUNCATE agenda.cita RESTART IDENTITY")


@asynccontextmanager
async def conectar(app, rol="cliente", persona=None):
    token = jwt.encode(
        {
            "rol": rol,
            "user_id": "prueba",
            "exp": int(time()) + 300,
            "cliente_id": persona if rol == "cliente" else None,
            "sucursal_id": persona if rol == "farmaceutico" else None,
        },
        SECRETO,
        algorithm="HS256",
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        headers={"Authorization": f"Bearer {token}"},
    ) as http:
        async with streamable_http_client(URL, http_client=http) as (leer, escribir, _):
            async with ClientSession(leer, escribir) as cliente:
                await cliente.initialize()
                yield cliente


def solicitud(desfase=0):
    fecha = datetime.now(TZ) + timedelta(days=6)
    fecha += timedelta(days=(7 - fecha.weekday()) % 7)
    inicio = fecha.replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(
        minutes=desfase
    )
    return {"servicio": "vacunacion", "sucursal": 1, "inicio": inicio.isoformat()}


@pytest.mark.anyio
async def test_catalogo_y_filtros_por_rol(entorno):
    app, _, _ = entorno
    async with app.app.router.lifespan_context(app.app):
        async with conectar(app, persona=55) as cliente:
            tools = {t.name: t for t in (await cliente.list_tools()).tools}
            assert set(tools) == {
                "listar_servicios",
                "consultar_disponibilidad",
                "agendar_cita",
                "mis_citas",
                "cancelar_cita",
            }
            # e28: el cliente puede pedir cancelar sin conocer el identificador.
            consulta = tools["mis_citas"]
            cancelar = tools["cancelar_cita"]
            assert "cancelar" in consulta.description.lower()
            assert "primero mis_citas" in cancelar.description.lower()
            assert "cita_id" in consulta.description
            assert consulta.annotations.readOnlyHint
            assert cancelar.meta["requiere_confirmacion"]
            assert tools["agendar_cita"].annotations.readOnlyHint is False
            assert tools["agendar_cita"].meta["requiere_confirmacion"]
            assert len((await cliente.list_resources()).resources) == 2
            assert not (await cliente.list_resource_templates()).resourceTemplates
            assert [p.name for p in (await cliente.list_prompts()).prompts] == [
                "agendar_guiado"
            ]
            assert (
                await cliente.call_tool(
                    "agenda_sucursal", {"sucursal": 1, "fecha": "2030-01-01"}
                )
            ).isError
            with pytest.raises(McpError):
                await cliente.read_resource("citas://agenda/1/2030-01-01")
            with pytest.raises(McpError):
                await cliente.get_prompt(
                    "resumen_agenda", {"sucursal": "1", "fecha": "2030-01-01"}
                )
            assert json.loads(
                (await cliente.read_resource("citas://servicios")).contents[0].text
            )
            assert (
                await cliente.get_prompt("agendar_guiado", {"servicio": "vacunacion"})
            ).messages

        async with conectar(app, "gerente") as gerente:
            assert {t.name for t in (await gerente.list_tools()).tools} == {
                "listar_servicios",
                "consultar_disponibilidad",
                "agenda_sucursal",
            }
            assert len((await gerente.list_resource_templates()).resourceTemplates) == 1
            assert (await gerente.call_tool("agendar_cita", solicitud())).isError
            recurso = await gerente.read_resource("citas://agenda/1/2030-01-01")
            assert json.loads(recurso.contents[0].text) == []


@pytest.mark.anyio
async def test_agendar_ver_cancelar_y_evitar_citas_ajenas(entorno):
    app, calendario, admin = entorno
    async with app.app.router.lifespan_context(app.app):
        async with (
            conectar(app, persona=55) as cliente,
            conectar(app, persona=79) as otro,
        ):
            datos = solicitud()
            respuesta = await cliente.call_tool(
                "agendar_cita", {**datos, "cliente_id": {"intento": 79}}
            )
            assert not respuesta.isError, respuesta.content
            cita_id = respuesta.structuredContent["cita_id"]
            assert len(calendario.eventos) == 1
            with psycopg.connect(admin) as db:
                assert db.execute("SELECT cliente_id FROM agenda.cita").fetchone() == (
                    55,
                )
            assert (await otro.call_tool("mis_citas")).structuredContent["result"] == []
            assert (await otro.call_tool("cancelar_cita", {"cita_id": cita_id})).isError
            assert (await otro.call_tool("agendar_cita", datos)).isError
            dia = datos["inicio"][:10]
            calendario.eventos.clear()
            disponible = await otro.call_tool(
                "consultar_disponibilidad",
                {
                    "servicio": "vacunacion",
                    "sucursal": 1,
                    "fecha": dia,
                },
            )
            assert (
                not disponible.isError
                and datos["inicio"] not in disponible.structuredContent["result"]
            )
            assert (
                len((await cliente.call_tool("mis_citas")).structuredContent["result"])
                == 1
            )
            assert not (
                await cliente.call_tool("cancelar_cita", {"cita_id": cita_id})
            ).isError
            assert not calendario.eventos
            assert (await cliente.call_tool("mis_citas")).structuredContent[
                "result"
            ] == []


@pytest.mark.anyio
async def test_google_falla_y_revierte_la_reserva(entorno):
    app, calendario, admin = entorno
    calendario.fallar = True
    async with app.app.router.lifespan_context(app.app):
        async with conectar(app, persona=55) as cliente:
            assert (await cliente.call_tool("agendar_cita", solicitud())).isError
            assert not calendario.eventos
            with psycopg.connect(admin) as db:
                assert db.execute("SELECT count(*) FROM agenda.cita").fetchone() == (0,)
            calendario.fallar = False
            assert not (await cliente.call_tool("agendar_cita", solicitud())).isError


@pytest.mark.anyio
async def test_concurrencia_dos_clientes_y_asistencia(entorno):
    app, calendario, _ = entorno
    async with app.app.router.lifespan_context(app.app):
        async with (
            conectar(app, persona=55) as cliente,
            conectar(app, persona=56) as otro,
        ):
            resultados = await asyncio.gather(
                *(
                    sesion.call_tool("agendar_cita", solicitud())
                    for sesion in (cliente, otro)
                )
            )
            assert sum(not r.isError for r in resultados) == 1
            cita_id = next(
                r.structuredContent["cita_id"] for r in resultados if not r.isError
            )
        async with conectar(app, "farmaceutico", 2) as farmacia:
            assert (
                await farmacia.call_tool(
                    "registrar_asistencia", {"cita_id": cita_id, "asistio": True}
                )
            ).isError
        async with conectar(app, "farmaceutico", 1) as farmacia:
            assert not (
                await farmacia.call_tool(
                    "registrar_asistencia", {"cita_id": cita_id, "asistio": True}
                )
            ).isError
        assert next(iter(calendario.eventos.values()))["asistio"] is True


@pytest.mark.anyio
async def test_validaciones_y_horarios_externos(entorno):
    app, calendario, admin = entorno
    inicio = datetime.fromisoformat(solicitud()["inicio"])
    calendario.externos.append((inicio, inicio + timedelta(minutes=20)))
    async with app.app.router.lifespan_context(app.app):
        async with conectar(app, persona=55) as cliente:
            for datos in (
                solicitud(),
                {**solicitud(), "servicio": "desconocido"},
                {**solicitud(), "sucursal": 999},
                {**solicitud(), "inicio": "invalida"},
                {**solicitud(), "inicio": (inicio - timedelta(hours=5)).isoformat()},
                {**solicitud(), "inicio": "2000-05-20T10:00:00-06:00"},
            ):
                assert (await cliente.call_tool("agendar_cita", datos)).isError
            with psycopg.connect(admin) as db:
                cita_id = db.execute(
                    """INSERT INTO agenda.cita (cliente_id,sucursal_id,servicio_id,inicio,fin,creada_por)
                    VALUES (55,1,'vacunacion',now() + interval '20 minutes',now() + interval '40 minutes','cliente')
                    RETURNING cita_id"""
                ).fetchone()[0]
            resultado = await cliente.call_tool("cancelar_cita", {"cita_id": cita_id})
            assert resultado.isError and "plazo" in resultado.content[0].text
