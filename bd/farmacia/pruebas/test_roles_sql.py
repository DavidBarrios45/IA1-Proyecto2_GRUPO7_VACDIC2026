"""Pruebas automatizadas de roles.sql: roles no privilegiados, vistas y control de acceso."""

from __future__ import annotations

import os

import psycopg
import pytest
from psycopg import errors, sql

ADMIN_DSN = os.environ.get("FARMACIA_ADMIN_DSN")
CLAVES = {
    "robotin_auth": os.environ.get("ROBOTIN_AUTH_PASSWORD"),
    "robotin_cliente": os.environ.get("ROBOTIN_CLIENTE_PASSWORD"),
    "robotin_farmaceutico": os.environ.get("ROBOTIN_FARMACEUTICO_PASSWORD"),
    "robotin_gerente": os.environ.get("ROBOTIN_GERENTE_PASSWORD"),
}

ROLES_ESPERADOS = tuple(CLAVES.keys())

pytestmark = pytest.mark.skipif(
    not ADMIN_DSN or not all(CLAVES.values()),
    reason=(
        "Requiere FARMACIA_ADMIN_DSN y ROBOTIN_{AUTH,CLIENTE,FARMACEUTICO,GERENTE}_PASSWORD "
        "en el entorno."
    ),
)


def _dsn_rol(usuario: str) -> str:
    clave = CLAVES[usuario]
    assert clave is not None
    info = psycopg.conninfo.conninfo_to_dict(ADMIN_DSN)
    info["user"] = usuario
    info["password"] = clave
    return psycopg.conninfo.make_conninfo(**info)


def test_ningun_rol_es_superusuario_ni_dueno() -> None:
    with psycopg.connect(ADMIN_DSN) as conn:
        roles = conn.execute(
            """
            SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolbypassrls, rolinherit
            FROM pg_roles
            WHERE rolname = ANY(%s)
            ORDER BY rolname
            """,
            (list(ROLES_ESPERADOS),),
        ).fetchall()
        assert roles == [
            (nombre, False, False, False, False, False)
            for nombre in sorted(ROLES_ESPERADOS)
        ]

        tablas_propias = conn.execute(
            """
            SELECT tablename, tableowner
            FROM pg_tables
            WHERE schemaname = 'farmacia' AND tableowner = ANY(%s)
            """,
            (list(ROLES_ESPERADOS),),
        ).fetchall()
        assert tablas_propias == []

        vistas_propias = conn.execute(
            """
            SELECT viewname, viewowner
            FROM pg_views
            WHERE schemaname = 'farmacia' AND viewowner = ANY(%s)
            """,
            (list(ROLES_ESPERADOS),),
        ).fetchall()
        assert vistas_propias == []

        esquemas_propios = conn.execute(
            """
            SELECT nspname
            FROM pg_namespace n
            JOIN pg_roles r ON r.oid = n.nspowner
            WHERE n.nspname IN ('farmacia', 'public') AND r.rolname = ANY(%s)
            """,
            (list(ROLES_ESPERADOS),),
        ).fetchall()
        assert esquemas_propios == []


def test_robotin_auth_solo_lee_usuario_app() -> None:
    with psycopg.connect(_dsn_rol("robotin_auth")) as conn:
        with conn.transaction():
            cuentas = conn.execute(
                """
                SELECT usuario_id, usuario, rol, cliente_id, sucursal_id, hash_contrasena
                FROM farmacia.usuario_app
                ORDER BY usuario_id
                """
            ).fetchall()
            assert len(cuentas) >= 1

        for tabla_prohibida in (
            "farmacia.v_catalogo_publico",
            "farmacia.producto",
            "farmacia.venta",
            "farmacia.cliente",
            "farmacia.inventario",
        ):
            with pytest.raises(errors.InsufficientPrivilege):
                with conn.transaction():
                    conn.execute(f"SELECT 1 FROM {tabla_prohibida} LIMIT 1")


def test_robotin_cliente_solo_ve_catalogo_publico_sin_costos_ni_existencias() -> None:
    with psycopg.connect(_dsn_rol("robotin_cliente")) as conn:
        with conn.transaction():
            objetos = conn.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'farmacia'
                ORDER BY table_name
                """
            ).fetchall()
            assert objetos == [("v_catalogo_publico",)]

            columnas = [
                fila[0]
                for fila in conn.execute(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = 'farmacia' AND table_name = 'v_catalogo_publico'
                    ORDER BY ordinal_position
                    """
                ).fetchall()
            ]
            assert "costo" not in columnas
            assert "existencias" not in columnas
            assert "precio_venta" in columnas
            assert "disponible" in columnas
            assert "sucursales_disponibles" in columnas

            catalogo = conn.execute(
                "SELECT producto_id, nombre, precio_venta, disponible FROM farmacia.v_catalogo_publico LIMIT 5"
            ).fetchall()
            assert len(catalogo) >= 1

        for objeto_prohibido in (
            "farmacia.venta",
            "farmacia.detalle_venta",
            "farmacia.producto",
            "farmacia.inventario",
            "farmacia.cliente",
            "farmacia.promocion",
            "farmacia.abastecimiento",
            "farmacia.evento_sucursal",
            "farmacia.reporte_epidemiologico",
            "farmacia.usuario_app",
            "farmacia.v_catalogo_farmaceutico",
            "farmacia.v_inventario_actual",
            "farmacia.v_ventas_detalle",
            "farmacia.v_clientes",
        ):
            with pytest.raises(errors.InsufficientPrivilege):
                with conn.transaction():
                    conn.execute(f"SELECT 1 FROM {objeto_prohibido} LIMIT 1")


def test_robotin_farmaceutico_ve_inventario_sin_ventas_ni_clientes() -> None:
    with psycopg.connect(_dsn_rol("robotin_farmaceutico")) as conn:
        with conn.transaction():
            objetos = [
                fila[0]
                for fila in conn.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'farmacia'
                    ORDER BY table_name
                    """
                ).fetchall()
            ]
            assert objetos == [
                "v_catalogo_farmaceutico",
                "v_catalogo_publico",
                "v_enfermedades",
                "v_inventario_actual",
                "v_producto_enfermedad",
                "v_sucursales",
            ]

            cols_farm = [
                fila[0]
                for fila in conn.execute(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = 'farmacia' AND table_name = 'v_catalogo_farmaceutico'
                    """
                ).fetchall()
            ]
            assert "costo" not in cols_farm

            inv = conn.execute(
                "SELECT producto, sucursal, existencias FROM farmacia.v_inventario_actual LIMIT 5"
            ).fetchall()
            assert len(inv) >= 1

        for objeto_prohibido in (
            "farmacia.venta",
            "farmacia.detalle_venta",
            "farmacia.cliente",
            "farmacia.producto",
            "farmacia.inventario",
            "farmacia.usuario_app",
            "farmacia.v_catalogo_gerente",
            "farmacia.v_ventas_detalle",
            "farmacia.v_clientes",
        ):
            with pytest.raises(errors.InsufficientPrivilege):
                with conn.transaction():
                    conn.execute(f"SELECT 1 FROM {objeto_prohibido} LIMIT 1")


def test_robotin_gerente_solo_lectura_y_sin_acceso_a_usuario_app() -> None:
    with psycopg.connect(_dsn_rol("robotin_gerente")) as conn:
        with conn.transaction():
            total_ventas = conn.execute("SELECT count(*) FROM farmacia.venta").fetchone()[0]
            assert total_ventas >= 1

            margen = conn.execute(
                "SELECT producto_id, costo, margen_unitario FROM farmacia.v_catalogo_gerente LIMIT 3"
            ).fetchall()
            assert len(margen) >= 1

        with pytest.raises(errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute("SELECT 1 FROM farmacia.usuario_app LIMIT 1")


@pytest.mark.parametrize(
    ("usuario", "sentencia"),
    [
        ("robotin_auth", "DELETE FROM farmacia.usuario_app WHERE usuario_id = 1"),
        ("robotin_cliente", "DELETE FROM farmacia.venta WHERE venta_id = 1"),
        ("robotin_farmaceutico", "UPDATE farmacia.inventario SET existencias = 0 WHERE inventario_id = 1"),
        ("robotin_gerente", "DELETE FROM farmacia.venta WHERE venta_id = 1"),
        ("robotin_gerente", "INSERT INTO farmacia.sucursal (nombre, region, fecha_apertura) VALUES ('X', 'Y', '2026-01-01')"),
    ],
    ids=[
        "auth_delete_usuario_app",
        "cliente_delete_venta",
        "farmaceutico_update_inventario",
        "gerente_delete_venta",
        "gerente_insert_sucursal",
    ],
)
def test_ningun_rol_puede_escribir_ni_siquiera_cambiando_modo_transaccion(
    usuario: str, sentencia: str
) -> None:
    with psycopg.connect(_dsn_rol(usuario)) as conn:
        # 1) Por defecto la sesión es de solo lectura
        with pytest.raises((errors.ReadOnlySqlTransaction, errors.InsufficientPrivilege)):
            with conn.transaction():
                conn.execute(sentencia)

        # 2) Incluso si se intenta activar READ WRITE, los GRANT/REVOKE bloquean la escritura
        with pytest.raises(errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute("SET LOCAL transaction_read_only = off")
                conn.execute(sentencia)

        # 3) Ningún rol puede crear objetos en public ni en farmacia
        with pytest.raises((errors.ReadOnlySqlTransaction, errors.InsufficientPrivilege)):
            with conn.transaction():
                conn.execute(sql.SQL("CREATE TABLE public.tabla_intrusa (id int)"))
