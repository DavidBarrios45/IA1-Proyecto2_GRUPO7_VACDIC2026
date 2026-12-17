# Base de datos de Citas

Se ejecuta en la PC del integrante 3 con PostgreSQL 16, independiente de la farmacia. El esquema del tutor conserva los identificadores de cliente y sucursal sin referenciar tablas de la farmacia.

## Levantar PostgreSQL

Crea `bd/citas/.env` con `POSTGRES_PASSWORD` y `ROBOTIN_CITAS_PASSWORD` distintos, generados localmente. Desde la raíz:

```bash
docker compose -f bd/citas/docker-compose.yml up -d --wait
docker compose -f bd/citas/docker-compose.yml logs citas
```

El volumen nuevo carga el esquema, los datos de ejemplo y `citas.sql` automáticamente. La conexión local usa `127.0.0.1:5434`. Para un volumen que ya existía, aplica las políticas sin reinicializar los datos:

```bash
docker compose -f bd/citas/docker-compose.yml exec -T citas \
  psql -U postgres -d citas -f /docker-entrypoint-initdb.d/04_citas.sql
```

En otra instalación, ejecuta `psql -d citas -f bd/citas/citas.sql` como administrador con `ROBOTIN_CITAS_PASSWORD` en el entorno. En una base vacía, el script incluye el esquema del tutor. Los datos de ejemplo son opcionales.

## Permisos y concurrencia

`robotin_citas` usa variables locales de transacción `app.rol`, `app.cliente_id` y `app.sucursal_id`. El servidor las fija desde el JWT verificado con `SET LOCAL` o su equivalente parametrizado `set_config(..., true)`. El cliente accede a sus filas, el farmacéutico a las de su sucursal y el gerente tiene solo lectura. `btree_gist` impide rangos activos traslapados en una sucursal y admite citas consecutivas mediante intervalos `[inicio, fin)`.

## Pruebas

Usa una instancia de pruebas con una base descartable llamada `citas_test`. Carga `citas.sql` y luego `02_datos_ejemplo.sql` allí. Define `CITAS_ADMIN_DSN` y `ROBOTIN_CITAS_PASSWORD` en el entorno y ejecuta:

```bash
python -m pip install pytest 'psycopg[binary]>=3.2,<4'
python -m pytest bd/citas/pruebas
```
