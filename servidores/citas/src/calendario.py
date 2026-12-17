"""Cliente HTTP de Google Calendar sin datos personales en los eventos."""

from datetime import datetime
from pathlib import Path
from typing import Protocol
from urllib.parse import quote

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials
from requests import RequestException

ZONA = "America/Guatemala"


class CalendarioError(Exception):
    """Google no pudo completar una operación."""


class Calendario(Protocol):
    def ocupados(
        self, calendario: str, inicio: datetime, fin: datetime
    ) -> list[tuple[datetime, datetime]]: ...

    def crear(
        self, calendario: str, evento: str, cita: int, inicio: datetime, fin: datetime
    ) -> None: ...

    def borrar(self, calendario: str, evento: str) -> None: ...

    def asistencia(
        self, calendario: str, evento: str, cita: int, asistio: bool
    ) -> None: ...


class GoogleCalendar:
    BASE = "https://www.googleapis.com/calendar/v3"
    SCOPES = (
        "https://www.googleapis.com/auth/calendar.events",
        "https://www.googleapis.com/auth/calendar.events.freebusy",
    )

    def __init__(self, credenciales: Path):
        self.credenciales = Credentials.from_service_account_file(
            credenciales, scopes=self.SCOPES
        )

    def _solicitar(self, metodo, ruta, cuerpo=None):
        try:
            with AuthorizedSession(self.credenciales, refresh_timeout=10) as sesion:
                respuesta = sesion.request(
                    metodo, self.BASE + ruta, json=cuerpo, timeout=(5, 10)
                )
                if metodo == "DELETE" and respuesta.status_code in (404, 410):
                    return None
                respuesta.raise_for_status()
                return respuesta.json() if respuesta.content else None
        except (GoogleAuthError, RequestException, ValueError):
            raise CalendarioError(
                "Google Calendar no respondió correctamente."
            ) from None

    def ocupados(self, calendario, inicio, fin):
        respuesta = self._solicitar(
            "POST",
            "/freeBusy",
            {
                "timeMin": inicio.isoformat(),
                "timeMax": fin.isoformat(),
                "timeZone": ZONA,
                "items": [{"id": calendario}],
            },
        )
        try:
            datos = respuesta["calendars"][calendario]
            if datos.get("errors"):
                raise CalendarioError("El calendario no está disponible.")
            return [
                (
                    datetime.fromisoformat(b["start"]),
                    datetime.fromisoformat(b["end"]),
                )
                for b in datos["busy"]
            ]
        except (TypeError, KeyError, ValueError):
            raise CalendarioError(
                "Google Calendar devolvió disponibilidad inválida."
            ) from None

    @staticmethod
    def _eventos(calendario):
        return f"/calendars/{quote(calendario, safe='')}/events"

    def crear(self, calendario, evento, cita, inicio, fin):
        self._solicitar(
            "POST",
            self._eventos(calendario),
            {
                "id": evento,
                "summary": "Cita de farmacia",
                "visibility": "private",
                "start": {"dateTime": inicio.isoformat(), "timeZone": ZONA},
                "end": {"dateTime": fin.isoformat(), "timeZone": ZONA},
                "extendedProperties": {"private": {"cita_id": str(cita)}},
            },
        )

    def borrar(self, calendario, evento):
        self._solicitar(
            "DELETE", f"{self._eventos(calendario)}/{quote(evento, safe='')}"
        )

    def asistencia(self, calendario, evento, cita, asistio):
        self._solicitar(
            "PATCH",
            f"{self._eventos(calendario)}/{quote(evento, safe='')}",
            {
                "extendedProperties": {
                    "private": {"cita_id": str(cita), "asistio": str(asistio).lower()}
                },
            },
        )
