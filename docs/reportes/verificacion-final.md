# Verificación final de la entrega (27/12/2026)

## CI

| Rama | Commit | Resultado |
|---|---|---|
| `develop` | `7b058c8` | verde |
| `main` | `2eea42f` | verde |

## Release

- PR #203 (`develop` → `main`), aprobado e integrado por `ennero`.
- Etiqueta `v1.0.0` sobre `2eea42f`.

## Credenciales

Se revisaron todos los commits de todas las ramas, antes del release.

- No hay archivos `.env`, credenciales de Google ni llaves privadas; solo `.env.example`.
- Búsqueda de claves de Google, GitHub, Cloudflare y de modelos, llaves privadas, JWT y URL con contraseña: las coincidencias son ejemplos de la documentación, la base desechable del CI y un dato de prueba del revisor de secretos.
- Los secretos del `.env` local del capitán no aparecen en ningún commit. No se compararon los `.env` de las otras PC.
- `bd/farmacia/03_verificar.sql` comprueba las contraseñas de las cuentas de demostración de los datos de ejemplo. No son credenciales de los despliegues.
- `scripts/revisar_secretos.py` sobre la diferencia completa entre el commit inicial y `develop`: sin credenciales conocidas.

## `.env.example`

Incluye las variables necesarias para configurar el sistema, sin valores reales. Las que no aparecen las asigna el pipeline o tienen valor por defecto.

## Issues

#53 y #66 se cerraron con un comentario de evidencia, sin un PR vinculado. El resto de los issues cerrados tiene al menos un PR vinculado.
