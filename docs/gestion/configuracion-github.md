# Configuración de GitHub

Registro de cómo quedó configurado el repositorio al cierre de M1: accesos, protección de ramas, etiquetas, milestones y tablero. Sirve como evidencia de la gestión del trabajo y como guía si hay que reproducirlo.

- **Repositorio:** `DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026` (privado)
- **Tablero:** [Robotín - Kanban](https://github.com/users/DavidBarrios45/projects/2)

## Accesos

| Persona | Usuario de GitHub | Acceso |
|---|---|---|
| David (capitán) | `DavidBarrios45` | Propietario |
| Álvaro | `AlvaroCeballos` | Colaborador (escritura) |
| Nicole | `Yuliniclee` | Colaborador (escritura) |
| Enner | `ennero` | Colaborador (escritura) |
| Tutor | `JorgeBa3` | Invitación enviada con permiso de escritura. La aceptación depende del tutor |

## Ramas y protección

`develop` es la rama por defecto: allí se integra el trabajo diario y, como es la rama por defecto, `Closes #N` cierra los issues al integrar. `main` solo recibe el merge final `develop → main`.

Reglas activas en **`main` y `develop`**:

| Regla | Valor |
|---|---|
| PR obligatorio, sin push directo | Sí |
| Aprobaciones requeridas | 1, de un integrante distinto del autor |
| Descartar aprobaciones al llegar commits nuevos | Sí |
| Comentarios resueltos antes de integrar | Sí |
| Push forzado | Prohibido |
| Borrado de la rama | Prohibido |
| Aplica a administradores | Sí |
| Check de CI obligatorio | Se activa con T1.7, cuando exista el primer workflow |

Las ramas de trabajo (`feature/`, `fix/`, `docs/`, `devops/`, `test/`) **se conservan** después de integrarse, para mostrar el historial del trabajo del equipo.

Comprobación: un push directo a `develop` es rechazado por GitHub con el mensaje *Changes must be made through a pull request*.

## Etiquetas

Las 15 oficiales: `fase-1`, `fase-2` (fase) y `robotin`, `medicina`, `soporte`, `marketing`, `base-de-datos`, `citas`, `limpieza`, `bi`, `ml`, `red`, `devops`, `docs`, `bug` (componente o tipo). Cada issue lleva una de fase y una o más de componente.

## Milestones

| Milestone | Fecha límite |
|---|:-:|
| M1 - Cimientos, repo y contratos | 17/12/2026 |
| M2 - Desarrollo core y limpieza | 18/12/2026 |
| M3 - Fase 1: servidores y cliente | 19/12/2026 |
| M4 - Modelos Fase 2 y evaluación | 21/12/2026 |
| M5 - Integración y ensayo | 23/12/2026 |
| M6 - Documentación y video | 26/12/2026 |
| M7 - Cierre y entrega | 27/12/2026 |

## Backlog

Los 74 issues del backlog (`docs/gestion/backlog.md`) están creados con su responsable, etiquetas, milestone y criterios de aceptación. Numeración: `#1` a `#74` corresponde a `T1.1` a `T7.6` en el mismo orden.

## Tablero kanban

Columnas: `Backlog`, `Por hacer`, `En progreso`, `En revisión`, `Hecho`.

Automatizaciones activas del tablero:

| Evento | Resultado |
|---|---|
| Se agrega un item al tablero | `Backlog` |
| Se abre un PR que referencia el issue con `Closes #N` | `En revisión` |
| Un revisor pide cambios en el PR | `En progreso` |
| Se integra el PR | `Hecho` |
| Se cierra un issue o PR | `Hecho` |
| Se reabre un item | `Por hacer` |
| El estado pasa a `Hecho` | Se cierra el issue |

Solo el paso de `Por hacer` a `En progreso` es manual: lo mueve quien empieza la tarea.
