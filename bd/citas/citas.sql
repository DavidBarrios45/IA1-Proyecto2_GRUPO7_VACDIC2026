-- Proyecto 2 · Robotín · Base de Citas · citas.sql
-- Configura la extensión btree_gist, la restricción de exclusión (sin traslapes),
-- el usuario robotin_citas (sin privilegios de dueño ni superusuario) y Row-Level Security (RLS).
--
-- Uso sin edición manual (toma la contraseña de la variable de entorno ROBOTIN_CITAS_PASSWORD):
--   export ROBOTIN_CITAS_PASSWORD="clave_segura_no_en_git"
--   psql -U postgres -d citas -v ON_ERROR_STOP=1 -f bd/citas/citas.sql
--
-- O pasándola explícitamente como variable psql:
--   psql -U postgres -d citas -v ON_ERROR_STOP=1 -v robotin_citas_password="clave" -f bd/citas/citas.sql

\set ON_ERROR_STOP on
SELECT to_regclass('agenda.cita') IS NOT NULL AS existe_esquema \gset
\if :existe_esquema
\else
  \ir 01_esquema.sql
\endif

SET client_encoding = 'UTF8';

\if :{?robotin_citas_password}
\else
  \getenv robotin_citas_password ROBOTIN_CITAS_PASSWORD
\endif

BEGIN;

-- 1. Extensión requerida para EXCLUDE USING gist con tipos escalares (sucursal_id = int)
CREATE EXTENSION IF NOT EXISTS btree_gist WITH SCHEMA public;

SET search_path = agenda, public;

-- 2. Restricción de exclusión: impide dos citas activas traslapadas en la misma sucursal.
--    Usa rango semiabierto '[)' para permitir citas consecutivas (p. ej. 09:00-09:20 y 09:20-09:40).
ALTER TABLE agenda.cita
  DROP CONSTRAINT IF EXISTS cita_sin_traslape_sucursal;

ALTER TABLE agenda.cita
  ADD CONSTRAINT cita_sin_traslape_sucursal
  EXCLUDE USING gist (
    sucursal_id WITH =,
    tstzrange(inicio, fin, '[)') WITH &&
  )
  WHERE (estado = 'activa');

-- 3. Usuario de aplicación robotin_citas (nunca dueño de tablas ni superusuario)
SELECT set_config('robotin.citas_pass', :'robotin_citas_password', true) AS citas_pass \gset
\unset citas_pass

DO $$
DECLARE
  v_pass text := current_setting('robotin.citas_pass', true);
BEGIN
  IF v_pass IS NULL OR btrim(v_pass) = '' THEN
    RAISE EXCEPTION 'Debe definir ROBOTIN_CITAS_PASSWORD en el entorno o pasar -v robotin_citas_password=... antes de ejecutar citas.sql';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'robotin_citas') THEN
    EXECUTE format(
      'CREATE ROLE robotin_citas WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
      v_pass
    );
  ELSE
    EXECUTE format(
      'ALTER ROLE robotin_citas WITH LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS',
      v_pass
    );
  END IF;
END
$$;

ALTER ROLE robotin_citas SET search_path = agenda, public;
ALTER ROLE robotin_citas SET timezone = 'America/Guatemala';

-- 4. Privilegios mínimos sobre el esquema agenda
REVOKE ALL ON SCHEMA agenda FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA agenda FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA agenda FROM PUBLIC;

GRANT USAGE ON SCHEMA agenda TO robotin_citas;
GRANT SELECT ON agenda.servicio, agenda.horario_atencion TO robotin_citas;
GRANT SELECT, INSERT, UPDATE ON agenda.cita TO robotin_citas;
GRANT USAGE, SELECT ON SEQUENCE agenda.cita_cita_id_seq TO robotin_citas;

-- 5. Seguridad por filas (Row-Level Security) en agenda.cita
--    Cada transacción del servidor fija con SET LOCAL: app.rol, app.cliente_id y app.sucursal_id.
ALTER TABLE agenda.cita ENABLE ROW LEVEL SECURITY;
ALTER TABLE agenda.cita FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS cita_cliente_select ON agenda.cita;
DROP POLICY IF EXISTS cita_cliente_insert ON agenda.cita;
DROP POLICY IF EXISTS cita_cliente_update ON agenda.cita;
DROP POLICY IF EXISTS cita_farmaceutico_select ON agenda.cita;
DROP POLICY IF EXISTS cita_farmaceutico_insert ON agenda.cita;
DROP POLICY IF EXISTS cita_farmaceutico_update ON agenda.cita;
DROP POLICY IF EXISTS cita_gerente_select ON agenda.cita;

-- Rol cliente: solo lee, inserta y cancela/actualiza sus propias citas
CREATE POLICY cita_cliente_select ON agenda.cita
  FOR SELECT
  TO robotin_citas
  USING (
    current_setting('app.rol', true) = 'cliente'
    AND cliente_id::text = current_setting('app.cliente_id', true)
  );

CREATE POLICY cita_cliente_insert ON agenda.cita
  FOR INSERT
  TO robotin_citas
  WITH CHECK (
    current_setting('app.rol', true) = 'cliente'
    AND cliente_id::text = current_setting('app.cliente_id', true)
    AND creada_por = 'cliente'
  );

CREATE POLICY cita_cliente_update ON agenda.cita
  FOR UPDATE
  TO robotin_citas
  USING (
    current_setting('app.rol', true) = 'cliente'
    AND cliente_id::text = current_setting('app.cliente_id', true)
  )
  WITH CHECK (
    current_setting('app.rol', true) = 'cliente'
    AND cliente_id::text = current_setting('app.cliente_id', true)
  );

-- Rol farmacéutico: lee, agenda y actualiza citas únicamente de su sucursal
CREATE POLICY cita_farmaceutico_select ON agenda.cita
  FOR SELECT
  TO robotin_citas
  USING (
    current_setting('app.rol', true) = 'farmaceutico'
    AND sucursal_id::text = current_setting('app.sucursal_id', true)
  );

CREATE POLICY cita_farmaceutico_insert ON agenda.cita
  FOR INSERT
  TO robotin_citas
  WITH CHECK (
    current_setting('app.rol', true) = 'farmaceutico'
    AND sucursal_id::text = current_setting('app.sucursal_id', true)
    AND creada_por = 'farmaceutico'
  );

CREATE POLICY cita_farmaceutico_update ON agenda.cita
  FOR UPDATE
  TO robotin_citas
  USING (
    current_setting('app.rol', true) = 'farmaceutico'
    AND sucursal_id::text = current_setting('app.sucursal_id', true)
  )
  WITH CHECK (
    current_setting('app.rol', true) = 'farmaceutico'
    AND sucursal_id::text = current_setting('app.sucursal_id', true)
  );

-- Rol gerente: solo lectura sobre todas las sucursales (sin políticas de escritura)
CREATE POLICY cita_gerente_select ON agenda.cita
  FOR SELECT
  TO robotin_citas
  USING (
    current_setting('app.rol', true) = 'gerente'
  );

-- Vista acotada de disponibilidad: expone intervalos ocupados sin datos de las citas.
CREATE OR REPLACE FUNCTION agenda.bloques_ocupados(
  sucursal integer, desde timestamptz, hasta timestamptz
) RETURNS TABLE (inicio timestamptz, fin timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog
AS $$
  SELECT c.inicio, c.fin
  FROM agenda.cita AS c
  WHERE c.sucursal_id = sucursal
    AND c.estado = 'activa'
    AND c.inicio < hasta AND c.fin > desde
    AND (
      current_setting('app.rol', true) IN ('cliente', 'gerente')
      OR (current_setting('app.rol', true) = 'farmaceutico'
          AND current_setting('app.sucursal_id', true) = sucursal::text)
    );
$$;
REVOKE ALL ON FUNCTION agenda.bloques_ocupados(integer, timestamptz, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION agenda.bloques_ocupados(integer, timestamptz, timestamptz) TO robotin_citas;

COMMIT;
