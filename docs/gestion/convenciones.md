# Convenciones del equipo · Robotín

> Es el contrato compartido del equipo. Cualquier cambio se acuerda en el grupo y entra por PR.
> Los contratos técnicos detallados (JWT, vistas SQL) se publican en `docs/tecnica/` y se enlazan desde aquí.

## 1. Equipo y responsabilidades

| Integrante | Persona | Usuario de GitHub | Rol |
|:-:|---|---|---|
| 1 | Nicole | `@Yuliniclee` | Conocimiento: Medicina, Soporte (RAG), reglas de asociación (M12) |
| 2 | Álvaro | `@AlvaroCeballos` | Datos y Marketing: BD farmacia, servidor de BD, Marketing, abandono (M11) |
| 3 | Enner | `@ennero` | Citas, limpieza de datos (M9) y pipeline parametrizado |
| 4 | David | `@DavidBarrios45` | Capitán: Robotín, repo/CI/red, evaluación (M8), quiebres y pronóstico (M10) |

Todos programan, todos revisan PRs y todos deben poder explicar cualquier parte del sistema en la defensa.

## 2. GitHub

| Elemento | Convención |
|---|---|
| Ramas principales | `main`: estable y entregable, solo recibe el merge final `develop → main`. `develop`: **rama por defecto** e integración diaria. Ambas protegidas, sin push directo |
| Ramas de trabajo | Salen de `develop` y su PR va a `develop`: `feature/<n-issue>-<desc>`, `fix/…`, `docs/…`, `devops/…`, `test/…`. Ejemplo: `feature/25-medicina-tools` |
| Commits | En español, con prefijo y alcance opcional: `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `refactor:`, `chore:`. Ejemplo: `feat(citas): agrega la restricción de exclusión por sucursal` |
| Identidad de commits | Cada integrante commitea con su propia cuenta y con un correo verificado en su GitHub; si no, los commits no se le atribuyen y afecta el informe de participación |
| Etiquetas (15) | `fase-1`, `fase-2`, `robotin`, `medicina`, `soporte`, `marketing`, `base-de-datos`, `citas`, `limpieza`, `bi`, `ml`, `red`, `devops`, `docs`, `bug` |
| Issues | Historia de usuario ("Como … quiero … para …"), criterios de aceptación, responsable, etiqueta de fase y de componente, y milestone. Título con el código de tarea (`T3.5 …`) |
| Tablero | Columnas: `Backlog`, `Por hacer`, `En progreso`, `En revisión`, `Hecho` |
| Pull requests | Uno por issue, con `Closes #N`. Ningún issue se cierra a mano |
| Revisión | 1 aprobación de otro integrante, con comentarios reales, y CI en verde |
| Revisor principal | Nicole → Álvaro · Álvaro → David · Enner → Nicole · David → Enner. Si no responde en 3 h en horario de trabajo, revisa cualquier otro |

### Automatización del tablero

| Evento | Columna |
|---|---|
| Issue nuevo | `Backlog` |
| Se abre un PR que referencia el issue con `Closes #N` | `En revisión` |
| Un revisor pide cambios | `En progreso` |
| Se integra el PR (el issue se cierra solo) | `Hecho` |
| Se reabre un issue | `Por hacer` |

Solo el paso de `Por hacer` a `En progreso` es manual: lo mueve quien empieza la tarea.

## 3. Flujo de trabajo

1. Elegir un issue propio de `Por hacer` (o pedirlo al capitán) y moverlo a `En progreso`.
2. Actualizar y crear la rama: `git switch develop && git pull && git switch -c feature/<n>-<desc>`.
3. Trabajar con commits pequeños y descriptivos.
4. Antes de abrir el PR: traer lo último de `develop`, correr las pruebas locales y revisar que no haya credenciales en el diff.
5. Abrir el PR hacia `develop` con la plantilla completa y `Closes #N`; pedir revisión al revisor principal.
6. Atender los comentarios con nuevos commits. No se fuerza el push sobre una rama en revisión.
7. Con la aprobación y el CI en verde, el autor integra con *squash merge* o *merge commit*, y borra la rama.

## 4. Definición de terminado

Un issue está terminado cuando:

- [ ] Cumple todos sus criterios de aceptación.
- [ ] Tiene pruebas automáticas, o una captura de MCP Inspector si es un servidor o una tool.
- [ ] El CI pasa y otro integrante aprobó el PR.
- [ ] No hay credenciales, ni datos de práctica, IPs, `k` o nombres de modelos fijos en el código.
- [ ] La documentación afectada (README del componente, contratos) está actualizada.

## 5. Estructura del repositorio

```
servidores/
  medicina/      Nicole   Python + Prolog        :8001
  soporte/       Nicole   Go + RAG               :8002
  marketing/     Álvaro   TypeScript             :8003
  base-datos/    Álvaro   Go                     :8004
  citas/         Enner    Python                 :8005
robotin/         David    app/ · config/ · evaluacion/ · tests/
bd/
  farmacia/      Álvaro   scripts del tutor + roles.sql + pruebas/
  citas/         Enner    scripts del tutor + citas.sql + pruebas/
analitica/
  limpieza/      Enner    módulo M9 + pruebas
  notebooks/     cada uno M10 David · M11 Álvaro · M12 Nicole
  pipeline/      Enner    orquestador papermill
  reportes/               salida del pipeline
models/          abandono/ (Álvaro) · reglas/ (Nicole)
datos/           practica/ y soporte/ (material del tutor)
despliegue/      pc-nicole · pc-alvaro · pc-enner · pc-david · red/
scripts/         herramientas de apoyo: generar_token.py (contrato JWT)
docs/            enunciado · gestion · tecnica · usuario · reportes · capturas-inspector · tutor
.github/         workflows/ · ISSUE_TEMPLATE/ · pull_request_template.md · CODEOWNERS
```

Cada integrante crea y mantiene las carpetas que le corresponden. Tocar la carpeta de otro requiere avisarle.

## 6. Versiones y entorno

| Elemento | Acuerdo |
|---|---|
| Python | 3.11 (mínimo 3.10) |
| Go | 1.23 o superior |
| Node.js | 20 o superior |
| SWI-Prolog | 9.x con `janus` (la misma versión en local, Docker y CI) |
| PostgreSQL | 16 en Docker |
| Transporte MCP | Streamable HTTP en `/mcp`, puerto fijo por servidor. **Prohibido `stdio`** |
| Puertos | Medicina 8001 · Soporte 8002 · Marketing 8003 · Base de datos 8004 · Citas 8005 |
| Zona horaria | `America/Guatemala` en Citas y Google Calendar |
| Codificación | UTF-8 en todos los archivos (`.pl` con `:- encoding(utf8).`) |
| Modelo de lenguaje | Configurable por variables de entorno; Ollama local como respaldo |
| Docker | Un `Dockerfile` por componente y un `docker-compose.yml` por PC en `despliegue/pc-<nombre>/` |

## 7. Convenciones de código y de nombres

- **Capacidades MCP:** los nombres de tools, resources y prompts son **exactamente** los del enunciado (`snake_case` sin tildes, URIs como `medicina://enfermedades`). No se renombran sin avisar al grupo, porque `roles.yaml` y la evaluación del agente dependen de ellos.
- **Descripciones de tools:** claras y específicas, en español, indicando cuándo usarla y cuándo no. De ellas depende el enrutamiento del agente.
- **Tools que modifican datos** (`agendar_cita`, `cancelar_cita`, `registrar_asistencia`, `reindexar_catalogo`): se marcan como tales en la definición para que Robotín pida confirmación.
- **Errores:** mensajes claros en español, sin exponer cadenas de conexión, rutas internas ni credenciales.
- **Identificadores en código:** Python `snake_case`; Go según `gofmt`; TypeScript `camelCase` y `PascalCase` en tipos. Variables de entorno en `MAYUSCULAS_CON_GUION_BAJO`.
- **Pruebas:** `pytest` (Python), `go test` (Go) y Vitest o Jest (TypeScript), siempre con un cliente MCP real y sin modelo de lenguaje. Todo servidor incluye una prueba de rechazo de token inválido (`401`).
- **Formato (propuesta):** `ruff` para Python, `gofmt` para Go y `prettier` para TypeScript. Se acuerda el 17/12 y se agrega al CI.

## 8. Contratos compartidos

| Contrato | Dónde se define | Responsable |
|---|---|---|
| JWT (HS256, payload, tokens de servicio) | `docs/tecnica/contrato-jwt.md` | David |
| Vistas SQL por rol | `docs/tecnica/vistas-sql.md` y `bd/farmacia/roles.sql` | Álvaro |
| Artefactos de modelos | `models/README.md` | Álvaro (abandono) y Nicole (reglas) |
| Parámetros del pipeline | `analitica/README.md` | Enner |
| Matriz de permisos y `roles.yaml` | `robotin/config/` | David |

**Seguridad en 3 capas** (nunca solo en el prompt): (1) Robotín carga solo las tarjetas y tools del rol; (2) cada servidor valida el JWT y toma de él el rol y la identidad, y responde `401` si falta o está alterado; (3) PostgreSQL aplica los permisos (`roles.sql`, RLS y `EXCLUDE` en `citas.sql`).

**Cero datos fijos:** ningún producto, fecha de quiebre, `k`, modelo, dirección IP ni nombre de los datos de práctica puede estar escrito en el código. La calificación usa datos nuevos.

## 9. Credenciales

- Ninguna clave de API, secreto JWT, contraseña real ni credencial de Google entra al repositorio ni a su historial (penalización de 10 puntos y requisito eliminatorio).
- Se usa un `.env` local, ignorado por Git, copiado de `.env.example`, que solo contiene nombres de variables o valores de ejemplo.
- Los archivos de credenciales de Google viven fuera del repositorio.
- Si una credencial se sube por error: avisar al grupo, **rotarla** y pedir al capitán que limpie el historial. Borrar el archivo en un commit nuevo no basta.

## 10. Hitos

| # | Nombre | Fecha |
|:-:|---|:-:|
| M1 | Cimientos, repo y contratos | 17/12 |
| M2 | Desarrollo core y limpieza | 18/12 |
| M3 | Fase 1: servidores y cliente | 19/12 |
| M4 | Modelos Fase 2 y evaluación | 21/12 |
| M5 | Integración y ensayo con base alterna | 23/12 |
| M6 | Documentación y video | 26/12 |
| M7 | Cierre y entrega UEDI (23:59) | 27/12 |

## 11. Aviso académico

Sistema con fines exclusivamente académicos. Los datos de la farmacia son ficticios y la tarjeta de Medicina no sustituye el criterio de un profesional de la salud. Debe mostrarse en Robotín y en el manual de usuario.
