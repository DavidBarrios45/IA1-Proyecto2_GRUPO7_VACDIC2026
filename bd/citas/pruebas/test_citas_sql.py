"""Pruebas automatizadas de citas.sql: permisos, RLS y restricción EXCLUDE USING gist."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import psycopg
import pytest
from psycopg import errors

ADMIN_DSN = os.environ.get("CITAS_ADMIN_DSN")
CITAS_PASSWORD = os.environ.get("ROBOTIN_CITAS_PASSWORD")

pytestmark = pytest.mark.skipif(
    not ADMIN_DSN or not CITAS_PASSWORD,
    reason="Requiere CITAS_ADMIN_DSN y ROBOTIN_CITAS_PASSWORD en el entorno.",
)


def _citas_dsn() -> str:
    """Construye el DSN del usuario robotin_citas a partir del DSN de administración."""
    info = psycopg.conninfo.conninfo_to_dict(ADMIN_DSN)
    info["user"] = "robotin_citas"
    info["password"] = CITAS_PASSWORD
    return psycopg.conninfo.make_conninfo(**info)


@pytest.fixture(autouse=True)
def limpiar_citas():
    """Deja limpia la tabla agenda.cita antes y después de cada prueba."""
    with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
        if conn.info.dbname != "citas_test":
            pytest.fail("Las pruebas requieren una base descartable llamada citas_test.")
        conn.execute("TRUNCATE agenda.cita RESTART IDENTITY")
    yield
    with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
        conn.execute("TRUNCATE agenda.cita RESTART IDENTITY")


def _rango_futuro(horas_desde_ahora: int = 24, duracion_min: int = 20) -> tuple[datetime, datetime]:
    inicio = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(
        hours=horas_desde_ahora
    )
    return inicio, inicio + timedelta(minutes=duracion_min)


def test_robotin_citas_no_es_superusuario_ni_dueno() -> None:
    with psycopg.connect(ADMIN_DSN) as conn:
        rol = conn.execute(
            """
            SELECT rolsuper, rolcreaterole, rolcreatedb, rolbypassrls
            FROM pg_roles
            WHERE rolname = 'robotin_citas'
            """
        ).fetchone()
        assert rol == (False, False, False, False)

        duenos = conn.execute(
            """
            SELECT tablename, tableowner
            FROM pg_tables
            WHERE schemaname = 'agenda' AND tableowner = 'robotin_citas'
            """
        ).fetchall()
        assert duenos == []

        rls = conn.execute(
            """
            SELECT relrowsecurity, relforcerowsecurity
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'agenda' AND c.relname = 'cita'
            """
        ).fetchone()
        assert rls == (True, True)

        modificables = conn.execute(
            """
            SELECT column_name
            FROM information_schema.column_privileges
            WHERE grantee = 'robotin_citas' AND table_schema = 'agenda'
              AND table_name = 'cita' AND privilege_type = 'UPDATE'
            ORDER BY column_name
            """
        ).fetchall()
        assert modificables == [("asistio",), ("estado",)]



def test_rls_cliente_solo_ve_inserta_y_cancela_sus_propias_citas() -> None:
    inicio_1, fin_1 = _rango_futuro(24)
    inicio_2, fin_2 = _rango_futuro(26)

    # Cliente 15 agenda su cita
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '15'")
            cid_15 = conn.execute(
                """
                INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                VALUES (15, 1, 'vacunacion', %s, %s, 'cliente')
                RETURNING cita_id
                """,
                (inicio_1, fin_1),
            ).fetchone()[0]

            # Intento de insertar cita a nombre de otro cliente debe fallar por RLS
            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute("SAVEPOINT sp_rls")
                try:
                    conn.execute(
                        """
                        INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                        VALUES (27, 1, 'vacunacion', %s, %s, 'cliente')
                        """,
                        (inicio_2, fin_2),
                    )
                except Exception:
                    conn.execute("ROLLBACK TO SAVEPOINT sp_rls")
                    raise

    # Cliente 27 agenda su cita
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '27'")
            cid_27 = conn.execute(
                """
                INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                VALUES (27, 1, 'presion', %s, %s, 'cliente')
                RETURNING cita_id
                """,
                (inicio_2, fin_2),
            ).fetchone()[0]

    # Cliente 15 solo ve su cita y no puede cancelar la del cliente 27
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '15'")
            filas = conn.execute("SELECT cita_id FROM agenda.cita ORDER BY cita_id").fetchall()
            assert filas == [(cid_15,)]

            actualizadas = conn.execute(
                "UPDATE agenda.cita SET estado = 'cancelada' WHERE cita_id = %s",
                (cid_27,),
            ).rowcount
            assert actualizadas == 0

            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute("DELETE FROM agenda.cita WHERE cita_id = %s", (cid_15,))


def test_rls_farmaceutico_solo_sucursal_y_gerente_solo_lectura() -> None:
    inicio_1, fin_1 = _rango_futuro(30)
    inicio_2, fin_2 = _rango_futuro(32)

    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'farmaceutico'")
            conn.execute("SET LOCAL app.sucursal_id = '1'")
            conn.execute(
                """
                INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                VALUES (15, 1, 'vacunacion', %s, %s, 'farmaceutico')
                """,
                (inicio_1, fin_1),
            )
            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute("SAVEPOINT sp_suc")
                try:
                    conn.execute(
                        """
                        INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                        VALUES (15, 2, 'presion', %s, %s, 'farmaceutico')
                        """,
                        (inicio_2, fin_2),
                    )
                except Exception:
                    conn.execute("ROLLBACK TO SAVEPOINT sp_suc")
                    raise

    # Farmacéutico sucursal 2 no ve citas de sucursal 1
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'farmaceutico'")
            conn.execute("SET LOCAL app.sucursal_id = '2'")
            assert conn.execute("SELECT cita_id FROM agenda.cita").fetchall() == []

    # Gerente ve todas las citas, pero no puede insertar ni actualizar
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'gerente'")
            assert len(conn.execute("SELECT cita_id FROM agenda.cita").fetchall()) == 1
            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute("SAVEPOINT sp_ger")
                try:
                    conn.execute(
                        """
                        INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                        VALUES (27, 2, 'presion', %s, %s, 'farmaceutico')
                        """,
                        (inicio_2, fin_2),
                    )
                except Exception:
                    conn.execute("ROLLBACK TO SAVEPOINT sp_ger")
                    raise


def test_rls_sin_contexto_no_devuelve_filas() -> None:
    inicio_1, fin_1 = _rango_futuro(36)
    with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
        conn.execute(
            """
            INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
            VALUES (15, 1, 'vacunacion', %s, %s, 'cliente')
            """,
            (inicio_1, fin_1),
        )

    with psycopg.connect(_citas_dsn()) as conn:
        assert conn.execute("SELECT cita_id FROM agenda.cita").fetchall() == []


def test_exclude_using_gist_impide_doble_reserva_activa() -> None:
    inicio, fin = _rango_futuro(40, duracion_min=30)
    inicio_traslape = inicio + timedelta(minutes=15)
    fin_traslape = inicio_traslape + timedelta(minutes=20)

    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '15'")
            cita_id = conn.execute(
                """
                INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                VALUES (15, 1, 'asesoria', %s, %s, 'cliente')
                RETURNING cita_id
                """,
                (inicio, fin),
            ).fetchone()[0]

    # Otro cliente intenta reservar horario traslapado en la misma sucursal -> ExclusionViolation
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '27'")
            with pytest.raises(errors.ExclusionViolation):
                conn.execute(
                    """
                    INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                    VALUES (27, 1, 'presion', %s, %s, 'cliente')
                    """,
                    (inicio_traslape, fin_traslape),
                )

    # Mismo horario en OTRA sucursal sí está permitido
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '27'")
            conn.execute(
                """
                INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                VALUES (27, 2, 'presion', %s, %s, 'cliente')
                """,
                (inicio_traslape, fin_traslape),
            )

    # Cita contigua exacta (inicio == fin de la anterior) sí está permitido
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '27'")
            conn.execute(
                """
                INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                VALUES (27, 1, 'presion', %s, %s, 'cliente')
                """,
                (fin, fin + timedelta(minutes=10)),
            )

    # Si se cancela la cita original, el espacio vuelve a quedar disponible
    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '15'")
            conn.execute("UPDATE agenda.cita SET estado = 'cancelada' WHERE cita_id = %s", (cita_id,))

    with psycopg.connect(_citas_dsn()) as conn:
        with conn.transaction():
            conn.execute("SET LOCAL app.rol = 'cliente'")
            conn.execute("SET LOCAL app.cliente_id = '27'")
            conn.execute(
                """
                INSERT INTO agenda.cita (cliente_id, sucursal_id, servicio_id, inicio, fin, creada_por)
                VALUES (27, 1, 'asesoria', %s, %s, 'cliente')
                """,
                (inicio, fin),
            )
