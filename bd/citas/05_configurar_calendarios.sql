-- Asocia los calendarios configurados en el entorno a las sucursales de Citas.
-- Las variables opcionales vacías conservan los calendarios existentes.
\set ON_ERROR_STOP on
\set calendario_1 ''
\set calendario_2 ''
\getenv calendario_1 GOOGLE_CALENDAR_ID_SUCURSAL_1
\getenv calendario_2 GOOGLE_CALENDAR_ID_SUCURSAL_2

BEGIN;

CREATE TEMP TABLE calendarios_configurados (
    sucursal_id integer PRIMARY KEY,
    calendario_google text NOT NULL
) ON COMMIT DROP;

INSERT INTO calendarios_configurados (sucursal_id, calendario_google)
SELECT sucursal_id, calendario
FROM (VALUES
    (1, nullif(btrim(:'calendario_1'), '')),
    (2, nullif(btrim(:'calendario_2'), ''))
) AS configuracion(sucursal_id, calendario)
WHERE calendario IS NOT NULL;

-- Las citas activas necesitan su calendario original para consultar y cancelar
-- los eventos asociados. Una reasignación requiere resolverlas primero.
DO $$
DECLARE
    sucursal integer;
BEGIN
    -- Comparte el bloqueo por sucursal de agendar_cita durante la reasignación.
    FOR sucursal IN
        SELECT sucursal_id FROM pg_temp.calendarios_configurados ORDER BY sucursal_id
    LOOP
        PERFORM pg_advisory_xact_lock(8005, sucursal);
    END LOOP;

    IF EXISTS (
        SELECT 1
        FROM agenda.horario_atencion h
        JOIN pg_temp.calendarios_configurados cfg USING (sucursal_id)
        WHERE h.calendario_google IS DISTINCT FROM cfg.calendario_google
          AND EXISTS (
              SELECT 1
              FROM agenda.cita c
              WHERE c.sucursal_id = h.sucursal_id AND c.estado = 'activa'
          )
    ) THEN
        RAISE EXCEPTION 'No se puede reasignar un calendario con citas activas en la sucursal.';
    END IF;
END
$$;

UPDATE agenda.horario_atencion h
SET calendario_google = cfg.calendario_google
FROM pg_temp.calendarios_configurados cfg
WHERE h.sucursal_id = cfg.sucursal_id
  AND h.calendario_google IS DISTINCT FROM cfg.calendario_google;

COMMIT;

\unset calendario_1
\unset calendario_2
