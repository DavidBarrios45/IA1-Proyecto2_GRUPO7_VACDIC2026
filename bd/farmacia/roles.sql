-- Proyecto 2 · Robotín · Base de la farmacia · roles.sql
-- Crea los roles de aplicación (sin privilegios de dueño ni superusuario),
-- las vistas restringidas por rol y los permisos estrictos GRANT SELECT / REVOKE.
-- Idempotente y reutilizable sobre cualquier base nueva con el esquema del tutor
-- sin edición manual.
--
-- Variables de entorno o parámetros psql (-v):
--   ROBOTIN_AUTH_PASSWORD          / -v robotin_auth_password=...
--   ROBOTIN_CLIENTE_PASSWORD       / -v robotin_cliente_password=...
--   ROBOTIN_FARMACEUTICO_PASSWORD  / -v robotin_farmaceutico_password=...
--   ROBOTIN_GERENTE_PASSWORD       / -v robotin_gerente_password=...

\set ON_ERROR_STOP on
SET client_encoding = 'UTF8';

SELECT to_regclass('farmacia.usuario_app') IS NOT NULL AS existe_esquema \gset
\if :existe_esquema
\else
  \ir 01_esquema.sql
\endif

\if :{?robotin_auth_password}
\else
  \getenv robotin_auth_password ROBOTIN_AUTH_PASSWORD
\endif
\if :{?robotin_cliente_password}
\else
  \getenv robotin_cliente_password ROBOTIN_CLIENTE_PASSWORD
\endif
\if :{?robotin_farmaceutico_password}
\else
  \getenv robotin_farmaceutico_password ROBOTIN_FARMACEUTICO_PASSWORD
\endif
\if :{?robotin_gerente_password}
\else
  \getenv robotin_gerente_password ROBOTIN_GERENTE_PASSWORD
\endif

BEGIN;

-- 1. Lectura segura de contraseñas en la transacción actual (sin dejar valores en código)
SELECT
  set_config('robotin.auth_pass', :'robotin_auth_password', true) AS _a,
  set_config('robotin.cliente_pass', :'robotin_cliente_password', true) AS _c,
  set_config('robotin.farmaceutico_pass', :'robotin_farmaceutico_password', true) AS _f,
  set_config('robotin.gerente_pass', :'robotin_gerente_password', true) AS _g \gset
\unset _a
\unset _c
\unset _f
\unset _g

DO $$
DECLARE
  v_rol   record;
  v_pass  text;
BEGIN
  FOR v_rol IN
    SELECT * FROM (VALUES
      ('robotin_auth',         'robotin.auth_pass',         'ROBOTIN_AUTH_PASSWORD'),
      ('robotin_cliente',      'robotin.cliente_pass',      'ROBOTIN_CLIENTE_PASSWORD'),
      ('robotin_farmaceutico', 'robotin.farmaceutico_pass', 'ROBOTIN_FARMACEUTICO_PASSWORD'),
      ('robotin_gerente',      'robotin.gerente_pass',      'ROBOTIN_GERENTE_PASSWORD')
    ) AS t(nombre_rol, setting, nombre_env)
  LOOP
    v_pass := current_setting(v_rol.setting, true);
    IF v_pass IS NULL OR btrim(v_pass) = '' THEN
      RAISE EXCEPTION 'Debe definir % en el entorno o pasar el parámetro psql correspondiente antes de ejecutar roles.sql', v_rol.nombre_env;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = v_rol.nombre_rol) THEN
      EXECUTE format(
        'CREATE ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
        v_rol.nombre_rol, v_pass
      );
    ELSE
      EXECUTE format(
        'ALTER ROLE %I WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
        v_rol.nombre_rol, v_pass
      );
    END IF;

    EXECUTE format('ALTER ROLE %I SET search_path = farmacia, public', v_rol.nombre_rol);
    EXECUTE format('ALTER ROLE %I SET default_transaction_read_only = on', v_rol.nombre_rol);
  END LOOP;
END
$$;

-- 2. Revocación estricta base antes de definir vistas y privilegios mínimos
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON SCHEMA farmacia FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA farmacia FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA farmacia FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA farmacia FROM PUBLIC;

REVOKE ALL ON SCHEMA farmacia FROM robotin_auth, robotin_cliente, robotin_farmaceutico, robotin_gerente;
REVOKE ALL ON ALL TABLES IN SCHEMA farmacia FROM robotin_auth, robotin_cliente, robotin_farmaceutico, robotin_gerente;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA farmacia FROM robotin_auth, robotin_cliente, robotin_farmaceutico, robotin_gerente;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA farmacia FROM robotin_auth, robotin_cliente, robotin_farmaceutico, robotin_gerente;

-- 3. Vistas por rol (se ejecutan con privilegios del dueño de la vista y security_barrier)
DROP VIEW IF EXISTS
  farmacia.v_catalogo_publico,
  farmacia.v_catalogo_farmaceutico,
  farmacia.v_inventario_actual,
  farmacia.v_sucursales,
  farmacia.v_enfermedades,
  farmacia.v_producto_enfermedad,
  farmacia.v_catalogo_gerente,
  farmacia.v_clientes,
  farmacia.v_ventas_detalle,
  farmacia.v_promociones,
  farmacia.v_abastecimiento,
  farmacia.v_eventos_sucursal,
  farmacia.v_reporte_epidemiologico
CASCADE;

-- 3.1 Catálogo público (única vista visible para robotin_cliente):
--     oculta costos, existencias exactas, ventas y clientes.
CREATE VIEW farmacia.v_catalogo_publico
WITH (security_barrier = true) AS
WITH ultimo_inventario AS (
  SELECT DISTINCT ON (i.producto_id, i.sucursal_id)
         i.producto_id,
         i.sucursal_id,
         i.existencias
  FROM farmacia.inventario AS i
  ORDER BY i.producto_id, i.sucursal_id, i.fecha DESC
)
SELECT
  p.producto_id,
  p.nombre,
  p.principio_activo,
  l.nombre AS laboratorio,
  l.tipo AS tipo_laboratorio,
  p.presentacion,
  p.categoria,
  p.precio_venta,
  p.requiere_receta,
  COALESCE(bool_or(s.estado = 'abierta' AND u.existencias > 0), false) AS disponible,
  COALESCE(
    string_agg(s.nombre, ', ' ORDER BY s.sucursal_id)
      FILTER (WHERE s.estado = 'abierta' AND u.existencias > 0),
    ''
  ) AS sucursales_disponibles
FROM farmacia.producto AS p
JOIN farmacia.laboratorio AS l ON l.laboratorio_id = p.laboratorio_id
LEFT JOIN ultimo_inventario AS u ON u.producto_id = p.producto_id
LEFT JOIN farmacia.sucursal AS s ON s.sucursal_id = u.sucursal_id
GROUP BY
  p.producto_id,
  p.nombre,
  p.principio_activo,
  l.nombre,
  l.tipo,
  p.presentacion,
  p.categoria,
  p.precio_venta,
  p.requiere_receta;

COMMENT ON VIEW farmacia.v_catalogo_publico IS
  'Catálogo público para clientes: producto, presentación, precio de venta y disponibilidad (sí/no) por sucursales abiertas, sin costos ni existencias exactas.';
COMMENT ON COLUMN farmacia.v_catalogo_publico.disponible IS 'Indica si hay al menos 1 unidad disponible en alguna sucursal abierta.';
COMMENT ON COLUMN farmacia.v_catalogo_publico.sucursales_disponibles IS 'Lista de sucursales abiertas donde el producto tiene existencias.';

-- 3.2 Catálogo farmacéutico (sin costo financiero)
CREATE VIEW farmacia.v_catalogo_farmaceutico
WITH (security_barrier = true) AS
SELECT
  p.producto_id,
  p.nombre,
  p.principio_activo,
  l.laboratorio_id,
  l.nombre AS laboratorio,
  l.tipo AS tipo_laboratorio,
  p.presentacion,
  p.categoria,
  p.precio_venta,
  p.requiere_receta
FROM farmacia.producto AS p
JOIN farmacia.laboratorio AS l ON l.laboratorio_id = p.laboratorio_id;

COMMENT ON VIEW farmacia.v_catalogo_farmaceutico IS
  'Catálogo completo de productos y laboratorios para uso farmacéutico, sin columna de costo.';

-- 3.3 Inventario actual por producto y sucursal (foto semanal más reciente)
CREATE VIEW farmacia.v_inventario_actual
WITH (security_barrier = true) AS
WITH ultimo_inventario AS (
  SELECT DISTINCT ON (i.producto_id, i.sucursal_id)
         i.producto_id,
         i.sucursal_id,
         i.fecha,
         i.existencias
  FROM farmacia.inventario AS i
  ORDER BY i.producto_id, i.sucursal_id, i.fecha DESC
)
SELECT
  p.producto_id,
  p.nombre AS producto,
  p.principio_activo,
  l.nombre AS laboratorio,
  l.tipo AS tipo_laboratorio,
  p.presentacion,
  p.categoria,
  p.precio_venta,
  p.requiere_receta,
  s.sucursal_id,
  s.nombre AS sucursal,
  s.region,
  s.estado AS estado_sucursal,
  u.fecha AS fecha_inventario,
  u.existencias
FROM ultimo_inventario AS u
JOIN farmacia.producto AS p ON p.producto_id = u.producto_id
JOIN farmacia.laboratorio AS l ON l.laboratorio_id = p.laboratorio_id
JOIN farmacia.sucursal AS s ON s.sucursal_id = u.sucursal_id;

COMMENT ON VIEW farmacia.v_inventario_actual IS
  'Existencias más recientes por producto y sucursal para consulta de inventario y alternativas terapéuticas.';

-- 3.4 Sucursales, enfermedades e indicaciones clínicas
CREATE VIEW farmacia.v_sucursales
WITH (security_barrier = true) AS
SELECT
  sucursal_id,
  nombre,
  region,
  fecha_apertura,
  estado
FROM farmacia.sucursal;

COMMENT ON VIEW farmacia.v_sucursales IS
  'Listado de sucursales de la cadena de farmacias con región, fecha de apertura y estado operativo.';

CREATE VIEW farmacia.v_enfermedades
WITH (security_barrier = true) AS
SELECT
  enfermedad_id,
  nombre,
  origen,
  sintomas,
  gravedad
FROM farmacia.enfermedad;

COMMENT ON VIEW farmacia.v_enfermedades IS
  'Catálogo clínico de enfermedades con origen, síntomas y gravedad.';

CREATE VIEW farmacia.v_producto_enfermedad
WITH (security_barrier = true) AS
SELECT
  pe.producto_id,
  p.nombre AS producto,
  p.principio_activo,
  p.presentacion,
  p.requiere_receta,
  pe.enfermedad_id,
  e.nombre AS enfermedad,
  e.origen,
  e.sintomas,
  e.gravedad
FROM farmacia.producto_enfermedad AS pe
JOIN farmacia.producto AS p ON p.producto_id = pe.producto_id
JOIN farmacia.enfermedad AS e ON e.enfermedad_id = pe.enfermedad_id;

COMMENT ON VIEW farmacia.v_producto_enfermedad IS
  'Relación de productos indicados para cada enfermedad registrada en la farmacia.';

-- 3.5 Vistas gerenciales (solo gerente)
CREATE VIEW farmacia.v_catalogo_gerente
WITH (security_barrier = true) AS
SELECT
  p.producto_id,
  p.nombre,
  p.principio_activo,
  l.laboratorio_id,
  l.nombre AS laboratorio,
  l.tipo AS tipo_laboratorio,
  p.presentacion,
  p.categoria,
  p.precio_venta,
  p.costo,
  (p.precio_venta - p.costo) AS margen_unitario,
  p.requiere_receta
FROM farmacia.producto AS p
JOIN farmacia.laboratorio AS l ON l.laboratorio_id = p.laboratorio_id;

COMMENT ON VIEW farmacia.v_catalogo_gerente IS
  'Catálogo gerencial con precio de venta, costo y margen unitario por producto.';

CREATE VIEW farmacia.v_clientes
WITH (security_barrier = true) AS
SELECT
  cliente_id,
  nombre,
  genero,
  fecha_nacimiento,
  correo,
  municipio,
  afiliado_lealtad,
  fecha_registro
FROM farmacia.cliente;

COMMENT ON VIEW farmacia.v_clientes IS
  'Directorio demográfico y de lealtad de clientes registrados (solo gerente).';

CREATE VIEW farmacia.v_ventas_detalle
WITH (security_barrier = true) AS
SELECT
  v.venta_id,
  v.fecha,
  v.sucursal_id,
  s.nombre AS sucursal,
  s.region,
  v.cliente_id,
  c.nombre AS cliente,
  c.afiliado_lealtad,
  v.total,
  dv.detalle_id,
  dv.producto_id,
  p.nombre AS producto,
  p.principio_activo,
  p.categoria,
  l.nombre AS laboratorio,
  dv.cantidad,
  dv.precio_unitario,
  p.costo AS costo_unitario,
  dv.descuento,
  ROUND(dv.cantidad * dv.precio_unitario * (1 - dv.descuento / 100.0), 2) AS subtotal_linea
FROM farmacia.venta AS v
JOIN farmacia.sucursal AS s ON s.sucursal_id = v.sucursal_id
LEFT JOIN farmacia.cliente AS c ON c.cliente_id = v.cliente_id
JOIN farmacia.detalle_venta AS dv ON dv.venta_id = v.venta_id
JOIN farmacia.producto AS p ON p.producto_id = dv.producto_id
JOIN farmacia.laboratorio AS l ON l.laboratorio_id = p.laboratorio_id;

COMMENT ON VIEW farmacia.v_ventas_detalle IS
  'Detalle completo de transacciones de venta cruzado con producto, laboratorio, sucursal y cliente (solo gerente).';

CREATE VIEW farmacia.v_promociones
WITH (security_barrier = true) AS
SELECT
  pr.promocion_id,
  pr.nombre,
  pr.producto_id,
  p.nombre AS producto,
  pr.categoria,
  pr.sucursal_id,
  s.nombre AS sucursal,
  pr.fecha_inicio,
  pr.fecha_fin,
  pr.descuento_pct
FROM farmacia.promocion AS pr
LEFT JOIN farmacia.producto AS p ON p.producto_id = pr.producto_id
LEFT JOIN farmacia.sucursal AS s ON s.sucursal_id = pr.sucursal_id;

COMMENT ON VIEW farmacia.v_promociones IS
  'Promociones vigentes e históricas por producto o categoría y sucursal (solo gerente).';

CREATE VIEW farmacia.v_abastecimiento
WITH (security_barrier = true) AS
SELECT
  a.abastecimiento_id,
  a.laboratorio_id,
  l.nombre AS laboratorio,
  a.producto_id,
  p.nombre AS producto,
  a.sucursal_id,
  s.nombre AS sucursal,
  a.fecha_pedido,
  a.fecha_entrega,
  a.cantidad_pedida,
  a.cantidad_entregada,
  a.estado
FROM farmacia.abastecimiento AS a
JOIN farmacia.laboratorio AS l ON l.laboratorio_id = a.laboratorio_id
JOIN farmacia.producto AS p ON p.producto_id = a.producto_id
JOIN farmacia.sucursal AS s ON s.sucursal_id = a.sucursal_id;

COMMENT ON VIEW farmacia.v_abastecimiento IS
  'Pedidos y entregas de cada laboratorio por producto y sucursal, incluidos no surtidos (solo gerente).';

CREATE VIEW farmacia.v_eventos_sucursal
WITH (security_barrier = true) AS
SELECT
  e.evento_id,
  e.sucursal_id,
  s.nombre AS sucursal,
  s.region,
  e.tipo,
  e.fecha_inicio,
  e.fecha_fin,
  e.descripcion
FROM farmacia.evento_sucursal AS e
JOIN farmacia.sucursal AS s ON s.sucursal_id = e.sucursal_id;

COMMENT ON VIEW farmacia.v_eventos_sucursal IS
  'Eventos operativos de sucursales: aperturas, cierres temporales, remodelaciones y cambios de horario (solo gerente).';

CREATE VIEW farmacia.v_reporte_epidemiologico
WITH (security_barrier = true) AS
SELECT
  reporte_id,
  region,
  semana_inicio,
  casos_ira
FROM farmacia.reporte_epidemiologico;

COMMENT ON VIEW farmacia.v_reporte_epidemiologico IS
  'Casos semanales de infecciones respiratorias agudas por región (solo gerente).';

-- 4. Privilegios por rol (solo lectura estricta)
GRANT USAGE ON SCHEMA farmacia TO robotin_auth, robotin_cliente, robotin_farmaceutico, robotin_gerente;

-- 4.1 robotin_auth: únicamente columnas necesarias de usuario_app para verificar login bcrypt
GRANT SELECT (usuario_id, usuario, rol, cliente_id, sucursal_id, hash_contrasena)
  ON farmacia.usuario_app TO robotin_auth;

-- 4.2 robotin_cliente: únicamente la vista del catálogo público
GRANT SELECT ON farmacia.v_catalogo_publico TO robotin_cliente;

-- 4.3 robotin_farmaceutico: catálogo, inventario actual, sucursales y conocimiento clínico (sin ventas ni clientes)
GRANT SELECT ON
  farmacia.v_catalogo_publico,
  farmacia.v_catalogo_farmaceutico,
  farmacia.v_inventario_actual,
  farmacia.v_sucursales,
  farmacia.v_enfermedades,
  farmacia.v_producto_enfermedad
TO robotin_farmaceutico;

-- 4.4 robotin_gerente: solo lectura total del negocio (vistas + tablas de negocio), nunca usuario_app
GRANT SELECT ON
  farmacia.v_catalogo_publico,
  farmacia.v_catalogo_farmaceutico,
  farmacia.v_inventario_actual,
  farmacia.v_sucursales,
  farmacia.v_enfermedades,
  farmacia.v_producto_enfermedad,
  farmacia.v_catalogo_gerente,
  farmacia.v_clientes,
  farmacia.v_ventas_detalle,
  farmacia.v_promociones,
  farmacia.v_abastecimiento,
  farmacia.v_eventos_sucursal,
  farmacia.v_reporte_epidemiologico,
  farmacia.laboratorio,
  farmacia.producto,
  farmacia.sucursal,
  farmacia.inventario,
  farmacia.cliente,
  farmacia.venta,
  farmacia.detalle_venta,
  farmacia.evento_sucursal,
  farmacia.abastecimiento,
  farmacia.promocion,
  farmacia.reporte_epidemiologico,
  farmacia.enfermedad,
  farmacia.producto_enfermedad
TO robotin_gerente;

-- Salvaguarda explícita: ningún rol de consulta puede leer hashes de usuario_app
REVOKE ALL ON farmacia.usuario_app FROM PUBLIC, robotin_cliente, robotin_farmaceutico, robotin_gerente;

COMMIT;
