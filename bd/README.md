# Bases de datos

| Carpeta | Responsable | Contenido |
|---|---|---|
| `farmacia/` | Nicole | Scripts del tutor (`00`–`03`, `docker-compose.yml`) + `roles.sql` (usuarios por rol, vistas, GRANT/REVOKE) y `pruebas/` de permisos |
| `citas/` | Enner | Scripts del tutor + `citas.sql` (`robotin_citas`, `EXCLUDE USING gist`, RLS) y `pruebas/` |

`roles.sql` y `citas.sql` deben poder aplicarse sobre la base nueva del día de la calificación sin edición manual.
Los scripts `00`–`03` y los `docker-compose.yml` son material del tutor. La contraseña de `postgres` se lee de `POSTGRES_PASSWORD` en un `.env` local de cada carpeta (no se versiona). Los usuarios `robotin_*` y sus contraseñas también salen de variables de entorno, nunca del repositorio.
