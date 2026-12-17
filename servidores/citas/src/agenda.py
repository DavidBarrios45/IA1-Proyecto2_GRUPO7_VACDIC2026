"""Operaciones de agenda con PostgreSQL como fuente de propiedad de citas."""

import logging
from contextlib import contextmanager
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import psycopg
from psycopg.errors import ExclusionViolation
from psycopg.rows import dict_row

from .autenticacion import Identidad
from .calendario import ZONA, Calendario, CalendarioError

TZ = ZoneInfo(ZONA)
LOGGER = logging.getLogger(__name__)
CAMPOS_CITA = "c.cita_id, c.cliente_id, c.sucursal_id, c.servicio_id, c.inicio, c.fin, c.estado, c.asistio"


class ErrorCita(Exception):
    """Mensaje apto para el usuario."""


def _dia(fecha: date):
    inicio = datetime.combine(fecha, time.min, TZ)
    return inicio, inicio + timedelta(days=1)


def _ahora():
    return datetime.now(UTC).astimezone(TZ)


def _sucursal(identidad, sucursal):
    if identidad.rol == "farmaceutico" and sucursal != identidad.sucursal_id:
        raise ErrorCita("El farmacéutico solo puede operar en su sucursal.")


def _traslapa(inicio, fin, bloques):
    return any(inicio < termina and fin > empieza for empieza, termina in bloques)


class Agenda:
    def __init__(self, dsn: str, calendario: Calendario):
        self.dsn = dsn
        self.calendario = calendario

    @contextmanager
    def transaccion(self, identidad: Identidad):
        try:
            with psycopg.connect(
                self.dsn, row_factory=dict_row, connect_timeout=5
            ) as conexion:
                conexion.execute(
                    "SELECT set_config('app.rol', %s, true), "
                    "set_config('app.cliente_id', %s, true), set_config('app.sucursal_id', %s, true), "
                    "set_config('statement_timeout', '15000', true), set_config('TimeZone', %s, true)",
                    (
                        identidad.rol,
                        str(identidad.cliente_id or ""),
                        str(identidad.sucursal_id or ""),
                        ZONA,
                    ),
                )
                yield conexion
        except ExclusionViolation:
            raise ErrorCita("El horario ya está ocupado.") from None
        except CalendarioError:
            raise ErrorCita("Google Calendar no pudo completar la operación.") from None
        except psycopg.Error:
            LOGGER.warning("Falló una operación de PostgreSQL en Citas.")
            raise ErrorCita("No se pudo completar la operación de Citas.") from None

    def servicios(self, identidad):
        with self.transaccion(identidad) as db:
            return db.execute(
                """
                SELECT s.servicio_id, s.nombre, s.duracion_min, s.plazo_cancelacion_horas,
                       COALESCE(jsonb_agg(jsonb_build_object(
                         'sucursal_id', h.sucursal_id, 'sucursal', h.sucursal_nombre,
                         'dia_semana', h.dia_semana, 'desde', h.hora_inicio, 'hasta', h.hora_fin
                       ) ORDER BY h.sucursal_id, h.dia_semana, h.hora_inicio)
                       FILTER (WHERE h.sucursal_id IS NOT NULL), '[]') AS horarios
                FROM agenda.servicio s LEFT JOIN agenda.horario_atencion h
                  ON h.servicio_id = s.servicio_id AND (%s::int IS NULL OR h.sucursal_id = %s)
                GROUP BY s.servicio_id ORDER BY s.servicio_id
                """,
                (identidad.sucursal_id, identidad.sucursal_id),
            ).fetchall()

    @staticmethod
    def _horarios(db, servicio, sucursal, fecha):
        servicio_datos = db.execute(
            "SELECT duracion_min FROM agenda.servicio WHERE servicio_id = %s",
            (servicio,),
        ).fetchone()
        if servicio_datos is None:
            raise ErrorCita("Servicio inexistente.")
        ventanas = db.execute(
            """SELECT dia_semana, hora_inicio, hora_fin, calendario_google
               FROM agenda.horario_atencion WHERE servicio_id = %s AND sucursal_id = %s
               ORDER BY hora_inicio""",
            (servicio, sucursal),
        ).fetchall()
        if not ventanas:
            raise ErrorCita("El servicio no se ofrece en esa sucursal.")
        return timedelta(minutes=servicio_datos["duracion_min"]), [
            (
                datetime.combine(fecha, h["hora_inicio"], TZ),
                datetime.combine(fecha, h["hora_fin"], TZ),
                h["calendario_google"],
            )
            for h in ventanas
            if h["dia_semana"] == fecha.isoweekday()
        ]

    @staticmethod
    def _ocupados_db(db, sucursal, desde, hasta):
        return [
            (fila["inicio"], fila["fin"])
            for fila in db.execute(
                "SELECT inicio, fin FROM agenda.bloques_ocupados(%s, %s, %s)",
                (sucursal, desde, hasta),
            )
        ]

    def disponibilidad(self, identidad, servicio, sucursal, fecha):
        _sucursal(identidad, sucursal)
        ahora = _ahora()
        if fecha < ahora.date():
            raise ErrorCita("La fecha debe ser hoy o posterior.")
        desde, hasta = _dia(fecha)
        with self.transaccion(identidad) as db:
            duracion, ventanas = self._horarios(db, servicio, sucursal, fecha)
            ocupados_db = self._ocupados_db(db, sucursal, desde, hasta)
            calendarios = {calendario for _, _, calendario in ventanas}
            ocupados_google = {
                calendario: self.calendario.ocupados(calendario, desde, hasta)
                for calendario in calendarios
            }
            espacios = set()
            for inicio, fin, calendario in ventanas:
                bloques = ocupados_db + ocupados_google[calendario]
                while inicio + duracion <= fin:
                    if inicio > ahora and not _traslapa(
                        inicio, inicio + duracion, bloques
                    ):
                        espacios.add(inicio)
                    inicio += duracion
            return [inicio.isoformat() for inicio in sorted(espacios)]

    def agendar(self, identidad, servicio, sucursal, inicio, cliente_id):
        _sucursal(identidad, sucursal)
        cliente = identidad.cliente_id if identidad.rol == "cliente" else cliente_id
        if cliente is None or not 1 <= cliente <= 2147483647:
            raise ErrorCita("Indique un identificador de cliente válido.")
        inicio = inicio.astimezone(TZ) if inicio.tzinfo else inicio.replace(tzinfo=TZ)
        if inicio <= _ahora():
            raise ErrorCita("El inicio de la cita debe estar en el futuro.")

        nuevo_evento = None
        try:
            with self.transaccion(identidad) as db:
                db.execute("SELECT pg_advisory_xact_lock(8005, %s)", (sucursal,))
                if inicio <= _ahora():
                    raise ErrorCita("El inicio de la cita debe estar en el futuro.")
                duracion, ventanas = self._horarios(
                    db, servicio, sucursal, inicio.date()
                )
                fin = inicio + duracion
                calendario = next(
                    (cal for a, b, cal in ventanas if a <= inicio and fin <= b), None
                )
                if calendario is None:
                    raise ErrorCita("El intervalo queda fuera del horario de atención.")
                ocupados = self._ocupados_db(db, sucursal, inicio, fin)
                if _traslapa(inicio, fin, ocupados) or _traslapa(
                    inicio,
                    fin,
                    self.calendario.ocupados(calendario, inicio, fin),
                ):
                    raise ErrorCita("El horario ya está ocupado.")

                evento = uuid4().hex
                cita = db.execute(
                    """INSERT INTO agenda.cita
                       (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por, google_event_id)
                       VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING cita_id""",
                    (cliente, sucursal, servicio, inicio, fin, identidad.rol, evento),
                ).fetchone()["cita_id"]
                nuevo_evento = (calendario, evento)
                self.calendario.crear(calendario, evento, cita, inicio, fin)
            return {
                "cita_id": cita,
                "inicio": inicio.isoformat(),
                "fin": fin.isoformat(),
            }
        except ErrorCita:
            if nuevo_evento:
                self._compensar_alta(identidad, cita, *nuevo_evento)
            raise

    def _compensar_alta(self, identidad, cita, calendario, evento):
        # Un fallo al confirmar la transacción puede ser ambiguo. Lee antes de borrar.
        try:
            with self.transaccion(identidad) as db:
                existe = db.execute(
                    "SELECT 1 FROM agenda.cita WHERE cita_id = %s", (cita,)
                ).fetchone()
            if not existe:
                self.calendario.borrar(calendario, evento)
        except (CalendarioError, ErrorCita):
            LOGGER.error("Revisar conciliación de Calendar para cita %s.", cita)

    def mis_citas(self, identidad):
        with self.transaccion(identidad) as db:
            return db.execute(
                f"SELECT {CAMPOS_CITA} FROM agenda.cita c WHERE c.estado = 'activa' AND c.inicio > now() ORDER BY c.inicio",
            ).fetchall()

    def agenda_sucursal(self, identidad, sucursal, fecha):
        _sucursal(identidad, sucursal)
        with self.transaccion(identidad) as db:
            existe = db.execute(
                "SELECT 1 FROM agenda.horario_atencion WHERE sucursal_id = %s LIMIT 1",
                (sucursal,),
            )
            if existe.fetchone() is None:
                raise ErrorCita("Sucursal inexistente.")
            return db.execute(
                f"""SELECT {CAMPOS_CITA} FROM agenda.cita c
                    WHERE c.sucursal_id = %s AND c.inicio >= %s AND c.inicio < %s ORDER BY c.inicio""",
                (sucursal, *_dia(fecha)),
            ).fetchall()

    @staticmethod
    def _cita_para_editar(db, cita_id):
        cita = db.execute(
            """SELECT c.inicio, c.fin, c.servicio_id, c.sucursal_id, c.google_event_id,
                      s.plazo_cancelacion_horas
               FROM agenda.cita c JOIN agenda.servicio s USING (servicio_id)
               WHERE c.cita_id = %s AND c.estado = 'activa' FOR UPDATE OF c""",
            (cita_id,),
        ).fetchone()
        if not cita:
            raise ErrorCita("Cita activa no disponible.")
        return cita

    def _calendario_de_cita(self, db, cita):
        _, ventanas = self._horarios(
            db, cita["servicio_id"], cita["sucursal_id"], cita["inicio"].date()
        )
        calendario = next(
            (
                cal
                for desde, hasta, cal in ventanas
                if desde <= cita["inicio"] and cita["fin"] <= hasta
            ),
            None,
        )
        if not calendario or not cita["google_event_id"]:
            raise ErrorCita("La cita no tiene un evento de calendario disponible.")
        return calendario

    def cancelar(self, identidad, cita_id):
        with self.transaccion(identidad) as db:
            cita = self._cita_para_editar(db, cita_id)
            ahora = _ahora()
            if cita["inicio"] <= ahora or cita["inicio"] - ahora < timedelta(
                hours=cita["plazo_cancelacion_horas"]
            ):
                raise ErrorCita("La cita está fuera del plazo de cancelación.")
            calendario = self._calendario_de_cita(db, cita)
            db.execute(
                "UPDATE agenda.cita SET estado = 'cancelada' WHERE cita_id = %s",
                (cita_id,),
            )
            self.calendario.borrar(calendario, cita["google_event_id"])
        return {"cita_id": cita_id, "estado": "cancelada"}

    def registrar_asistencia(self, identidad, cita_id, asistio):
        with self.transaccion(identidad) as db:
            cita = self._cita_para_editar(db, cita_id)
            calendario = self._calendario_de_cita(db, cita)
            db.execute(
                "UPDATE agenda.cita SET asistio = %s WHERE cita_id = %s",
                (asistio, cita_id),
            )
            self.calendario.asistencia(
                calendario, cita["google_event_id"], cita_id, asistio
            )
        return {"cita_id": cita_id, "asistio": asistio}
