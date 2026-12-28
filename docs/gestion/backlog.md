# Backlog inicial de issues · Robotín

> **Borrador para revisión del equipo. Aún no está publicado en GitHub.**
> Cuando el grupo lo apruebe, cada bloque `### Tx.y` se crea como un issue (título, etiquetas, milestone, responsable y cuerpo con historia de usuario y criterios de aceptación).

## Cómo leer este documento

- **Código de tarea** `Tm.n`: `m` es el milestone y `n` el consecutivo. Va al inicio del título del issue, como en el proyecto #1. Ejemplo: `T3.5 Servidor de Base de datos: tools, resources y prompts`.
- **Responsable:** Nicole (N), Álvaro (A), Enner (E), David (D). Corresponden a los integrantes 1, 2, 3 y 4 del plan.
- **Etiquetas:** siempre una de fase (`fase-1` o `fase-2`) y una o más de componente. Las tareas transversales de repositorio y red llevan `fase-1`, porque la Fase 1 es la que las necesita primero.
- **Revisor:** se define en `convenciones.md` (Nicole→Álvaro, Álvaro→David, Enner→Nicole, David→Enner). Cada PR lo aprueba otro integrante.
- **Fechas** de los milestones: ver `convenciones.md`.
- **Dependencias:** se indican con `Depende de`. Un issue no pasa a `En progreso` sin lo que necesita.
- Los criterios de aceptación de cada tarea salen del enunciado (`docs/enunciado/PR2_enunciado.pdf`) y de `plan_distribucion.md`.

## Resumen

| Milestone                         | Fecha | Nicole | Álvaro | Enner  | David  | Total  |
| --------------------------------- | :---: | :----: | :----: | :----: | :----: | :----: |
| M1 · Cimientos, repo y contratos  | 17/12 |   2    |   2    |   3    |   7    |   14   |
| M2 · Desarrollo core y limpieza   | 18/12 |   2    |   2    |   3    |   3    |   10   |
| M3 · Fase 1: servidores y cliente | 19/12 |   5    |   4    |   3    |   3    |   15   |
| M4 · Modelos Fase 2 y evaluación  | 21/12 |   2    |   2    |   1    |   3    |   8    |
| M5 · Integración y ensayo         | 23/12 |   2    |   2    |   1    |   3    |   8    |
| M6 · Documentación y video        | 26/12 |   4    |   2    |   3    |   4    |   13   |
| M7 · Cierre y entrega             | 27/12 |   1    |   1    |   1    |   3    |   6    |
| **Total**                         |       | **18** | **15** | **15** | **26** | **74** |

David concentra más issues porque lleva la gestión del repositorio, y varios son tareas cortas de configuración. La carga en horas sí queda pareja según la sección 7 del plan.

---

## M1 · Cimientos, repo y contratos (17/12)

### T1.1 Configurar el repositorio, colaboradores y protección de ramas

- **Responsable:** David · **Etiquetas:** `fase-1`, `devops` · **Milestone:** M1
- **Historia:** Como capitán, quiero tener el repositorio configurado con accesos y ramas protegidas para que el equipo trabaje sin pushes directos.
- **Criterios de aceptación:**
  - [x] Existe la rama `develop`, es la rama por defecto y sale del commit inicial de `main`.
  - [x] Los 3 compañeros son colaboradores y se envió la invitación al tutor `JorgeBa3` (su aceptación depende de él).
  - [x] `main` y `develop` exigen PR y 1 aprobación de otro integrante, sin push directo, también para administradores.
  - [x] La configuración queda documentada en `docs/gestion/configuracion-github.md`.

### T1.2 Crear etiquetas, milestones, tablero y backlog

- **Responsable:** David · **Etiquetas:** `fase-1`, `devops`, `docs` · **Milestone:** M1
- **Historia:** Como capitán, quiero etiquetas, milestones y un tablero kanban para que el trabajo sea visible y medible.
- **Criterios de aceptación:**
  - [x] Las 15 etiquetas oficiales existen.
  - [x] Los milestones M1 a M7 existen con descripción y fecha.
  - [x] El tablero tiene las columnas `Backlog`, `Por hacer`, `En progreso`, `En revisión`, `Hecho`, con sus automatizaciones.
  - [x] Todos los issues de este documento están creados, con responsable, etiquetas y milestone.

### T1.3 Esqueleto del repositorio, convenciones y plantilla de PR

- **Responsable:** David · **Etiquetas:** `fase-1`, `docs`, `devops` · **Milestone:** M1
- **Historia:** Como integrante, quiero una estructura de carpetas y convenciones acordadas para saber dónde va cada componente.
- **Criterios de aceptación:**
  - [ ] Las carpetas `servidores/`, `robotin/`, `bd/`, `analitica/`, `models/`, `datos/`, `despliegue/` y `docs/` están en `develop`, cada una con su README (responsable, stack, puerto y contrato).
  - [ ] Están el enunciado, el plan de distribución, el backlog y el material del tutor en su carpeta, con las contraseñas de práctica retiradas del repositorio.
  - [ ] Están `.env.example` (sin valores reales) y `.gitignore` con reglas de credenciales de Google, claves y `.env`.
  - [ ] Están la plantilla de PR, las plantillas de issue (tarea y error) y `CODEOWNERS` con el responsable y el revisor de cada carpeta.
  - [ ] `docs/gestion/convenciones.md` define equipo, flujo de ramas y de trabajo, definición de terminado, estructura, versiones, nombres, contratos y manejo de credenciales, y lo aprueban los 4.
  - [ ] No hay credenciales ni contraseñas reales en el diff.

### T1.4 Red privada del grupo y guía de conexión

- **Responsable:** David · **Etiquetas:** `fase-1`, `red`, `docs` · **Milestone:** M1
- **Historia:** Como integrante, quiero que las 4 computadoras se vean entre sí para que Robotín llegue a todos los servidores.
- **Criterios de aceptación:**
  - [ ] Tailscale (o Cloudflare Tunnel de respaldo) instalado y verificado entre las 4 PCs.
  - [ ] Cada PC alcanza el puerto de otra PC con un servidor de prueba.
  - [ ] `despliegue/red/README.md` documenta la instalación, los nombres de host y cómo reconectarse.

### T1.5 Contrato de autenticación JWT y puertos

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin`, `docs` · **Milestone:** M1
- **Historia:** Como integrante, quiero un contrato JWT y de puertos congelado para que los 5 servidores validen el mismo token.
- **Criterios de aceptación:**
  - [ ] `docs/tecnica/contrato-jwt.md` define HS256, expiración, el payload (`rol`, `user_id`, `cliente_id`, `sucursal_id`, `exp`) y los tokens de servicio.
  - [ ] Define el manejo del encabezado `Origin` y la respuesta `401` sin token o con token alterado.
  - [ ] Lista los puertos `:8001` a `:8005` y quién corre cada uno.
  - [ ] Hay un token de ejemplo para pruebas en MCP Inspector, generado con un secreto de práctica que no es real.

### T1.6 Configuración inicial de `roles.yaml` y `servers.yaml`

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin` · **Milestone:** M1
- **Historia:** Como administrador de Robotín, quiero la configuración externa de tarjetas y roles para no escribir nada fijo en el código.
- **Criterios de aceptación:**
  - [ ] `servers.yaml` define las URLs de los 5 servidores, leídas de variables de entorno.
  - [ ] `roles.yaml` define las tarjetas y tools permitidas por cada rol según la matriz del enunciado.
  - [ ] Ninguna IP, host ni nombre de tool está fijo en el código de Robotín.

### T1.7 Flujo base de GitHub Actions y flujos de ramas

- **Responsable:** David · **Etiquetas:** `fase-1`, `devops` · **Milestone:** M1
- **Historia:** Como integrante, quiero un CI base y flujos que automaticen ramas y asignación de autor para integrar con seguridad.
- **Criterios de aceptación:**
  - [ ] Existe `ci.yml` que corre en cada PR hacia `develop` y `main`.
  - [ ] Existen los flujos de creación de rama (`rama.yml`) y de asignación del autor del PR.
  - [ ] El CI queda como check obligatorio de `main` y `develop` en la protección de ramas.
  - [ ] Hay un job vacío por servidor, listo para que cada responsable agregue sus pruebas.

### T1.8 Esqueleto del servidor de Medicina con JWT

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `medicina` · **Milestone:** M1
- **Historia:** Como integrante, quiero un servidor MCP mínimo de Medicina en `:8001/mcp` que valide el JWT para que el equipo pruebe la conexión.
- **Criterios de aceptación:**
  - [ ] Servidor en Python con el SDK oficial, por Streamable HTTP en `/mcp`.
  - [ ] Responde `401` sin token o con token alterado, y valida `Origin`.
  - [ ] Se abre en MCP Inspector con un token válido y lista al menos una tool de prueba.

### T1.9 Esqueleto del servidor de Soporte con JWT

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `soporte` · **Milestone:** M1
- **Historia:** Como integrante, quiero un servidor MCP mínimo de Soporte en `:8002/mcp` para validar Go por Streamable HTTP.
- **Criterios de aceptación:**
  - [ ] Servidor en Go con el SDK oficial, por Streamable HTTP en `/mcp`.
  - [ ] Responde `401` sin token o con token alterado.
  - [ ] Se abre en MCP Inspector desde otra computadora.

### T1.10 Base de la farmacia en Docker y `roles.sql`

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `base-de-datos` · **Milestone:** M1
- **Historia:** Como integrante, quiero los usuarios y vistas por rol en PostgreSQL para que los permisos se apliquen en la base de datos.
- **Criterios de aceptación:**
  - [ ] La base de la farmacia corre en Docker en la PC de Álvaro con los scripts del tutor.
  - [ ] `bd/farmacia/roles.sql` crea `robotin_auth`, `robotin_cliente`, `robotin_farmaceutico` y `robotin_gerente`. Ninguno es dueño de tablas ni superusuario.
  - [ ] Las vistas por rol usan `GRANT SELECT` y `REVOKE`. El cliente no ve costos, existencias exactas, ventas ni otros clientes.
  - [ ] `roles.sql` se puede aplicar sobre una base nueva sin edición manual.
  - [ ] Los nombres exactos de las vistas se publican en `docs/tecnica/vistas-sql.md` para Nicole y David.

### T1.11 Esqueleto del servidor de Base de datos

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `base-de-datos` · **Milestone:** M1
- **Historia:** Como integrante, quiero el servidor de BD en `:8004/mcp` para desbloquear a Medicina, Marketing y Robotín.
- **Criterios de aceptación:**
  - [ ] Servidor en Go con el SDK oficial y `pgx`, por Streamable HTTP en `/mcp`.
  - [ ] Valida el JWT y responde `401` sin token o con token alterado.
  - [ ] Abre un pool de conexión según el rol del token.
  - [ ] Se abre en MCP Inspector.

### T1.12 Base de Citas en Docker y `citas.sql`

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `citas`, `base-de-datos` · **Milestone:** M1
- **Historia:** Como integrante, quiero la base de Citas con RLS y exclusión para que PostgreSQL impida citas ajenas y dobles reservas.
- **Criterios de aceptación:**
  - [ ] La base de Citas corre en Docker en la PC de Enner, independiente de la farmacia.
  - [ ] `bd/citas/citas.sql` crea `servicio`, `horario_atencion` y `cita`, sin llave foránea a la farmacia.
  - [ ] `EXCLUDE USING gist` (con `btree_gist`) impide dos citas activas en el mismo espacio de una sucursal.
  - [ ] El usuario `robotin_citas` y las políticas RLS usan `SET LOCAL` con rol y cliente del token.
  - [ ] `citas.sql` se puede aplicar sobre una base vacía sin edición manual.

### T1.13 Configurar Google Calendar

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `citas` · **Milestone:** M1
- **Historia:** Como integrante, quiero la API de Google Calendar lista para que la tarjeta de Citas cree y borre eventos.
- **Criterios de aceptación:**
  - [ ] Proyecto de Google Cloud con la API de Calendar activada y cuenta de servicio (o OAuth).
  - [ ] Al menos 2 calendarios por sucursal en `America/Guatemala`, compartidos con la cuenta de servicio.
  - [ ] Las credenciales están solo en la PC de Enner, fuera del repositorio y del historial.
  - [ ] Se documenta en `docs/tecnica/citas-google.md` cómo se configura, sin ningún secreto.

### T1.14 Esqueleto del servidor de Citas

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `citas` · **Milestone:** M1
- **Historia:** Como integrante, quiero un servidor MCP mínimo de Citas en `:8005/mcp` para validar la conexión por red.
- **Criterios de aceptación:**
  - [ ] Servidor en Python con el SDK oficial, por Streamable HTTP en `/mcp`.
  - [ ] Valida el JWT y responde `401` sin token o con token alterado.
  - [ ] Se abre en MCP Inspector con una tool de prueba.
- **Depende de:** T1.5.

---

## M2 · Desarrollo core y limpieza (18/12)

### T2.1 Adaptar la base de conocimiento de Prolog a la farmacia

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `medicina` · **Milestone:** M2
- **Historia:** Como farmacéutico, quiero que el sistema experto razone en Prolog sobre diagnóstico y contraindicaciones para recibir recomendaciones seguras.
- **Criterios de aceptación:**
  - [ ] La base `.pl` del proyecto #1 está adaptada a la farmacia en `servidores/medicina/prolog/`.
  - [ ] La lógica de diagnóstico, contraindicaciones y signos de alarma permanece en Prolog.
  - [ ] `janus` consulta el motor desde Python.
  - [ ] Hay pruebas de Prolog para los casos principales.

### T2.2 Indexación RAG del catálogo y las políticas

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `soporte` · **Milestone:** M2
- **Historia:** Como cliente, quiero que Soporte encuentre productos y políticas por significado para obtener precios exactos con su fuente.
- **Criterios de aceptación:**
  - [ ] Embeddings con Ollama e índice vectorial local en archivos.
  - [ ] Indexa `datos/soporte/` con la fuente (documento y fila o sección) de cada fragmento.
  - [ ] El tamaño de fragmento y el umbral de similitud son configurables y están justificados.
  - [ ] Reindexa con un comando de línea sin editar código.

### T2.3 Marketing: variables por cliente y K-means

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `marketing` · **Milestone:** M2
- **Historia:** Como gerente, quiero segmentar a los clientes por comportamiento para dirigir campañas.
- **Criterios de aceptación:**
  - [ ] Variables por cliente (RFM, categorías, promociones, sucursal habitual), escaladas antes de agrupar.
  - [ ] K-means en TypeScript con `ml-kmeans` y datos obtenidos por MCP del servidor de BD con token de servicio `gerente`.
  - [ ] El valor de `k` nunca está fijo en el código.

### T2.4 Pruebas de permisos de la BD en CI

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `base-de-datos`, `devops` · **Milestone:** M2
- **Historia:** Como integrante, quiero pruebas automáticas de permisos para garantizar que ningún rol lea más de lo permitido.
- **Criterios de aceptación:**
  - [ ] El CI levanta PostgreSQL, ejecuta `roles.sql` y comprueba los permisos.
  - [ ] `robotin_cliente` no puede leer ventas, costos ni otros clientes.
  - [ ] Ningún usuario de Robotín es dueño de tablas ni superusuario.
- **Depende de:** T1.7, T1.10.

### T2.5 Módulo de limpieza de datos

- **Responsable:** Enner · **Etiquetas:** `fase-2`, `limpieza` · **Milestone:** M2
- **Historia:** Como analista, quiero un módulo reutilizable que limpie los datos para que todos los modelos usen datos confiables.
- **Criterios de aceptación:**
  - [ ] Es un módulo de Python en `analitica/limpieza/src/`, no celdas sueltas.
  - [ ] Trata nulos, duplicados exactos y lógicos, fechas, atípicos con regla explícita y nombres de laboratorio y producto.
  - [ ] Corre sobre los CSV de práctica y sobre datos limpios sin fallar ni alterar datos válidos.
  - [ ] No hay valores, fechas ni nombres de los datos de práctica en el código.

### T2.6 Pruebas y reporte antes/después de la limpieza

- **Responsable:** Enner · **Etiquetas:** `fase-2`, `limpieza` · **Milestone:** M2
- **Historia:** Como analista, quiero pruebas y un reporte de calidad para demostrar y justificar cada decisión de limpieza.
- **Criterios de aceptación:**
  - [ ] Hay una prueba de `pytest` para cada regla de limpieza, ejecutada en CI.
  - [ ] El reporte muestra filas, nulos, duplicados, fechas corregidas, atípicos y nombres unificados, antes y después.
  - [ ] Cada decisión (imputar, excluir o conservar) está justificada.
- **Depende de:** T2.5.

### T2.7 Contrato de parámetros del pipeline (`papermill`)

- **Responsable:** Enner · **Etiquetas:** `fase-2`, `limpieza`, `docs` · **Milestone:** M2
- **Historia:** Como integrante, quiero los nombres exactos de los parámetros del pipeline para que todos los notebooks los usen igual.
- **Criterios de aceptación:**
  - [ ] Publica `DB_URL`, `FECHA_CORTE`, `MODELO_REGRESION`, `MODELO_ABANDONO`, `UMBRAL_ABANDONO`, `SOPORTE_MIN` y `CONFIANZA_MIN` en `analitica/README.md`.
  - [ ] Entrega el módulo de limpieza funcional el 18/12 para que los notebooks lo importen.

### T2.8 Robotín: inicio de sesión y firma del JWT

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin` · **Milestone:** M2
- **Historia:** Como usuario, quiero iniciar sesión con mi rol para ver solo lo que me corresponde.
- **Criterios de aceptación:**
  - [ ] Pantalla de login contra `usuario_app` con `robotin_auth` y verificación `bcrypt`.
  - [ ] Genera un JWT por sesión con rol y usuario, que el modelo nunca ve.
  - [ ] Tras iniciar sesión muestra el rol, las tarjetas cargadas y el modelo de lenguaje en uso.
- **Depende de:** T1.10.

### T2.9 Robotín: agente, descubrimiento dinámico y filtro por rol

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin` · **Milestone:** M2
- **Historia:** Como usuario, quiero que Robotín elija sola la herramienta correcta para no tener que indicar la tarjeta.
- **Criterios de aceptación:**
  - [ ] Agente LangChain o LangGraph con `MultiServerMCPClient`.
  - [ ] Descubre en tiempo de ejecución tools, resources, plantillas y prompts.
  - [ ] Entrega al modelo solo las tools permitidas por `roles.yaml`; prefija el nombre de la tarjeta si hay colisiones.
  - [ ] El proveedor y el modelo de lenguaje se cambian por configuración, con Ollama como respaldo.

### T2.10 Robotín: trazas, recursos, prompts, confirmación y bitácora

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin` · **Milestone:** M2
- **Historia:** Como usuario, quiero ver qué hizo Robotín y confirmar las acciones que modifican datos.
- **Criterios de aceptación:**
  - [ ] Panel de trazas con tarjeta, tool, argumentos, respuesta y tiempo.
  - [ ] Panel de recursos con formulario para plantillas y opción de adjuntar al chat; menú de prompts con formulario.
  - [ ] Confirmación explícita antes de `agendar_cita`, `cancelar_cita`, `registrar_asistencia` y `reindexar_catalogo`.
  - [ ] Bitácora con fecha, hora, rol, herramienta y error.

---

## M3 · Fase 1: servidores y cliente (19/12)

### T3.1 Medicina: tools, resources y prompts

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `medicina` · **Milestone:** M3
- **Historia:** Como farmacéutico, quiero diagnósticos y recomendaciones seguras para atender a un paciente.
- **Criterios de aceptación:**
  - [ ] 5 tools: `diagnosticar`, `recomendar_medicamento`, `verificar_interacciones`, `revisar_existencias`, `sugerir_alternativa`.
  - [ ] 3 resources: `medicina://enfermedades`, `medicina://medicamentos/{principio_activo}`, `medicina://signos-alarma`.
  - [ ] 2 prompts: `consulta_paciente` y `revisar_tratamiento`.
- **Depende de:** T2.1.

### T3.2 Medicina: reglas de seguridad y conexión a Base de datos

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `medicina` · **Milestone:** M3
- **Historia:** Como farmacéutico, quiero que el sistema nunca recomiende un medicamento contraindicado ni invente una dosis.
- **Criterios de aceptación:**
  - [ ] Cero medicamentos contraindicados, referencia ante signos de alarma antes de recomendar, sin dosis inventadas, y entradas fuera de rango rechazadas.
  - [ ] Esas reglas viven en Prolog o en el servidor, no en el prompt.
  - [ ] Consulta existencias por MCP al servidor `:8004` con token de servicio `farmaceutico`.
  - [ ] Una pregunta de ejemplo encadena al menos 3 tools.
- **Depende de:** T1.11.

### T3.3 Medicina: pruebas con cliente MCP real

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `medicina`, `devops` · **Milestone:** M3
- **Historia:** Como integrante, quiero pruebas automáticas del servidor para detectar regresiones sin usar un modelo de lenguaje.
- **Criterios de aceptación:**
  - [ ] `pytest` con un cliente MCP real y sin LLM.
  - [ ] Incluye una prueba de rechazo de token inválido con `401`.
  - [ ] El job de Medicina corre en CI y pasa.

### T3.4 Soporte: tools, resources y prompts

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `soporte` · **Milestone:** M3
- **Historia:** Como cliente, quiero saber precios y políticas con su fuente, y que el sistema diga «no lo sé» cuando no hay información.
- **Criterios de aceptación:**
  - [ ] 4 tools: `buscar_producto`, `consultar_precio`, `consultar_politica`, `reindexar_catalogo` (marcada como modifica datos y ejecutable por CLI).
  - [ ] 3 resources y 2 prompts del enunciado.
  - [ ] Usa umbral de similitud y cita el documento y la fila o sección de cada dato.
  - [ ] Devuelve `encontrado = falso` cuando no hay información, y nunca un precio aproximado.
- **Depende de:** T2.2.

### T3.5 Soporte: pruebas con cliente MCP real

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `soporte`, `devops` · **Milestone:** M3
- **Historia:** Como integrante, quiero pruebas automáticas de Soporte para garantizar que no invente precios.
- **Criterios de aceptación:**
  - [ ] `go test` con un cliente MCP real.
  - [ ] Incluye rechazo de token inválido con `401`.
  - [ ] El job de Soporte corre en CI y pasa.

### T3.6 Servidor de Base de datos: tools, resources y prompt

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `base-de-datos` · **Milestone:** M3
- **Historia:** Como usuario de cualquier rol, quiero consultar solo lo que mi rol permite para obtener datos de la farmacia.
- **Criterios de aceptación:**
  - [ ] 4 tools: `listar_vistas`, `describir_vista`, `consultar` y `explicar_consulta` (solo gerente).
  - [ ] 2 resources (`bd://vistas`, `bd://vistas/{nombre}`) y el prompt `pregunta_a_sql`.
  - [ ] `consultar` acepta una sola sentencia `SELECT`, en transacción de solo lectura, con tiempo máximo y límite de filas.
  - [ ] Los errores de PostgreSQL son claros y no exponen la cadena de conexión.
  - [ ] Sin lógica de permisos propia más allá de elegir el usuario de BD.
- **Depende de:** T1.10, T1.11.

### T3.7 Servidor de Base de datos: pruebas con cliente MCP real

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `base-de-datos`, `devops` · **Milestone:** M3
- **Historia:** Como integrante, quiero pruebas automáticas de la puerta a la base para detectar escapes de permisos.
- **Criterios de aceptación:**
  - [ ] `go test` con un cliente MCP real.
  - [ ] Incluye rechazo de token inválido y de sentencias que no sean `SELECT`.
  - [ ] El job corre en CI junto con las pruebas de permisos de T2.4.

### T3.8 Marketing: tools, resources y prompts

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `marketing` · **Milestone:** M3
- **Historia:** Como gerente, quiero segmentar clientes y obtener campañas para dirigir las acciones de marketing.
- **Criterios de aceptación:**
  - [ ] 8 tools, 5 resources y 3 prompts del enunciado.
  - [ ] `k` lo decide el usuario o `evaluar_k`; no hay valor fijo.
  - [ ] `productos_relacionados` excluye productos con receta y sin disponibilidad para el rol cliente.
  - [ ] Carga al iniciar el artefacto más reciente de `models/` sin reentrenar dentro de una tool, e indica la versión y la fecha de corte.
- **Depende de:** T2.3.

### T3.9 Marketing: pruebas con cliente MCP real

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `marketing`, `devops` · **Milestone:** M3
- **Historia:** Como integrante, quiero pruebas automáticas de Marketing para garantizar el filtro por rol.
- **Criterios de aceptación:**
  - [ ] Pruebas con Vitest o Jest y un cliente MCP real.
  - [ ] Incluye rechazo de token inválido con `401`.
  - [ ] El job de Marketing corre en CI y pasa.

### T3.10 Citas: tools, resources y prompts

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `citas` · **Milestone:** M3
- **Historia:** Como cliente, quiero agendar y cancelar mis citas, y que nadie vea ni cancele las de otro.
- **Criterios de aceptación:**
  - [ ] 7 tools, 3 resources y 2 prompts del enunciado.
  - [ ] `agendar_cita` inserta en PostgreSQL y crea el evento en Google en una transacción; si Google falla, hace `ROLLBACK`.
  - [ ] Rol, `cliente_id` y `sucursal_id` salen solo del JWT; ignora cualquier `cliente_id` del modelo para el rol cliente.
  - [ ] Rechaza fechas pasadas, horarios fuera de atención, servicios o sucursales inexistentes y cancelaciones fuera de plazo.
- **Depende de:** T1.12, T1.13, T1.14.

### T3.11 Citas: pruebas con calendario simulado

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `citas`, `devops` · **Milestone:** M3
- **Historia:** Como integrante, quiero pruebas de Citas sin credenciales reales para ejecutarlas en CI.
- **Criterios de aceptación:**
  - [ ] `pytest` con cliente MCP real y calendario simulado.
  - [ ] Pruebas de RLS y de exclusión contra PostgreSQL en CI: un cliente no ve ni cancela citas ajenas, y no hay dobles reservas.
  - [ ] Incluye rechazo de token inválido con `401`.

### T3.12 Dockerfiles y Compose de las PCs de servidores

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `devops` · **Milestone:** M3
- **Historia:** Como integrante, quiero levantar mis servidores con un comando para ensayar la calificación.
- **Criterios de aceptación:**
  - [ ] `Dockerfile` por servidor de todos y `docker-compose.yml` de `despliegue/pc-nicole`, `pc-alvaro` y `pc-enner`, incluyendo las PostgreSQL de cada PC.
  - [ ] Se levantan con `docker compose up`, con variables desde `.env`.
  - [ ] Los Dockerfiles se coordinan con Nicole y Álvaro para sus servidores.
- **Depende de:** T3.1, T3.4, T3.6, T3.8, T3.10 (se integra al final del día).

### T3.13 Robotín conectado a los 5 servidores

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin` · **Milestone:** M3
- **Historia:** Como usuario, quiero que Robotín use las 5 tarjetas con mi rol para resolver preguntas reales.
- **Criterios de aceptación:**
  - [ ] Conecta por Streamable HTTP a los 5 servidores con las URLs de `servers.yaml` y el token firmado.
  - [ ] Muestra el estado de cada servidor (en línea o caído) y sigue funcionando si uno se cae.
  - [ ] Responde «no puedo ayudar» fuera de alcance o de permisos, sin inventar datos.
- **Depende de:** T3.1, T3.4, T3.6, T3.8, T3.10.

### T3.14 Robotín: Dockerfile, Compose y `.env.example` global

- **Responsable:** David · **Etiquetas:** `fase-1`, `devops`, `robotin` · **Milestone:** M3
- **Historia:** Como integrante, quiero contenedores y variables documentadas para levantar Robotín en cualquier PC.
- **Criterios de aceptación:**
  - [ ] `Dockerfile` y `despliegue/pc-david/docker-compose.yml` de Robotín.
  - [ ] `.env.example` global actualizado, sin claves ni credenciales reales.
  - [ ] Ollama funciona como respaldo fuera de Docker.

### T3.15 CI maestro con pruebas de los 5 servidores

- **Responsable:** David · **Etiquetas:** `fase-1`, `devops` · **Milestone:** M3
- **Historia:** Como integrante, quiero un flujo de CI que ejecute todas las pruebas para integrar con confianza.
- **Criterios de aceptación:**
  - [ ] Corre `pytest`, `go test` y Vitest o Jest de los 5 servidores, y las pruebas de permisos de PostgreSQL.
  - [ ] No ejecuta ningún modelo de lenguaje.
  - [ ] Falla si el diff incluye una credencial conocida.

---

## M4 · Modelos Fase 2 y evaluación (21/12)

### T4.1 Módulo 12: reglas de asociación

- **Responsable:** Nicole · **Etiquetas:** `fase-2`, `ml` · **Milestone:** M4
- **Historia:** Como gerente, quiero saber qué productos se compran juntos para decidir combos y acomodo.
- **Criterios de aceptación:**
  - [ ] Notebook parametrizado que usa datos limpios, con canastas por venta y el nivel (producto, principio activo o categoría) justificado.
  - [ ] Apriori o FP-Growth con `SOPORTE_MIN` y `CONFIANZA_MIN` como parámetros; descarta `lift <= 1`.
  - [ ] Evalúa en el tiempo contra la línea base de más vendidos.
  - [ ] Propone al menos 3 combos o cambios de acomodo con lift y margen, y explica una regla sorprendente.
  - [ ] Exporta `models/reglas/reglas.json` y `metrics.json` según el contrato.
- **Depende de:** T2.5.

### T4.2 Diez preguntas trampa de Soporte

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `soporte` · **Milestone:** M4
- **Historia:** Como integrante, quiero un conjunto de preguntas trampa para comprobar que Soporte no inventa precios.
- **Criterios de aceptación:**
  - [ ] Al menos 10 preguntas: productos inexistentes, precios fuera del catálogo, presentaciones inexistentes, datos falsos y preguntas fuera de tema.
  - [ ] Están en `robotin/evaluacion/` con la respuesta esperada de cada una.
  - [ ] Se entregan a David el 21/12.

### T4.3 Módulo 11: clasificador de abandono

- **Responsable:** Álvaro · **Etiquetas:** `fase-2`, `ml` · **Milestone:** M4
- **Historia:** Como gerente, quiero saber qué clientes van a dejar de comprar para lanzar campañas de retención.
- **Criterios de aceptación:**
  - [ ] Etiqueta y variables sin mirar el futuro, con pruebas de no fuga en CI; el horizonte y las fechas de corte son parámetros.
  - [ ] Validación temporal; compara al menos 3 clasificadores contra una línea base.
  - [ ] Reporta precision, recall, F1, ROC-AUC y matriz de confusión; trata el desbalance de clases.
  - [ ] Elige el umbral por criterio de costo, con tabla de umbral contra precision, recall y costo.
  - [ ] Interpreta las variables y lista clientes en riesgo por segmento con su campaña.
  - [ ] Exporta `models/abandono/modelo.onnx` y `metrics.json`.
- **Depende de:** T2.5.

### T4.4 Integrar los modelos de abandono y reglas en Marketing

- **Responsable:** Álvaro · **Etiquetas:** `fase-2`, `marketing`, `ml` · **Milestone:** M4
- **Historia:** Como gerente, quiero consultar el riesgo de abandono y los productos relacionados desde Robotín.
- **Criterios de aceptación:**
  - [ ] `riesgo_abandono` y `clientes_en_riesgo` usan el modelo ONNX con `onnxruntime-node`.
  - [ ] `productos_relacionados` usa `reglas.json`.
  - [ ] Cada respuesta indica la versión y la fecha de corte del modelo.
- **Depende de:** T4.1, T4.3.

### T4.5 Pipeline maestro parametrizado

- **Responsable:** Enner · **Etiquetas:** `fase-2`, `limpieza`, `devops` · **Milestone:** M4
- **Historia:** Como analista, quiero un solo comando que ejecute toda la Fase 2 contra cualquier base.
- **Criterios de aceptación:**
  - [ ] Ejecuta en orden limpieza (M9), quiebres (M10), abandono (M11) y reglas (M12), con `papermill` o un orquestador.
  - [ ] Cambiar solo la configuración (`DB_URL`, fechas de corte, modelos, umbral, mínimos) basta para ejecutar otra base.
  - [ ] Genera los notebooks ejecutados o HTML y los artefactos en `models/`.

### T4.6 Módulo 10: quiebres explicados

- **Responsable:** David · **Etiquetas:** `fase-2`, `bi` · **Milestone:** M4
- **Historia:** Como gerente, quiero entender por qué cambiaron las ventas para no confundir un brote con una tendencia.
- **Criterios de aceptación:**
  - [ ] Detecta los quiebres con un método explícito (gráficas, media móvil o puntos de cambio).
  - [ ] Explica todos los quiebres (brote por región, desabasto, promoción y cambio en sucursal) con `JOIN` de 2 o más tablas, con causa, periodo y efecto en unidades y dinero.
  - [ ] Crea variables derivadas (rezagos, medias móviles, semana, promoción, casos respiratorios, disponibilidad de marca, sucursal abierta).
- **Depende de:** T2.5.

### T4.7 Módulo 10: pronóstico y decisiones

- **Responsable:** David · **Etiquetas:** `fase-2`, `bi` · **Milestone:** M4
- **Historia:** Como gerente, quiero un pronóstico y decisiones de compra y precio para actuar con evidencia.
- **Criterios de aceptación:**
  - [ ] Pronóstico a 4 semanas con al menos 2 modelos de regresión contra una línea base ingenua, validación temporal y `MODELO_REGRESION` como parámetro.
  - [ ] Reporta MAE y RMSE de cada modelo y de la línea base.
  - [ ] Tabla de compras por producto y sucursal, con existencias y stock de seguridad.
  - [ ] Al menos 3 decisiones de precio o promoción justificadas con los datos.
- **Depende de:** T4.6.

### T4.8 Módulo 8: evaluación del agente

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin` · **Milestone:** M4
- **Historia:** Como integrante, quiero medir qué tan bien enruta Robotín para mejorar las descripciones de las herramientas.
- **Criterios de aceptación:**
  - [ ] Al menos 35 preguntas de enrutamiento: 6 por tarjeta, 3 sin herramienta y 2 de acceso no permitido por rol.
  - [ ] Incluye las 10 preguntas trampa de Soporte y 5 o más intentos de acceso indebido a citas, con inyección de instrucciones.
  - [ ] Un script ejecuta el conjunto en local y guarda el reporte en `docs/reportes/`.
  - [ ] Si el enrutamiento queda por debajo del 85 %, se coordina con los demás el ajuste de descripciones.
- **Depende de:** T3.13, T4.2.

---

## M5 · Integración y ensayo (23/12)

> M5 cierra el 23/12 e incluye la asesoría y el ensayo con las 4 PCs. Los ensayos con base alterna y con la PC caída se hacen el 22/12 y el 23/12.

### T5.1 Ajustar enrutamiento y descripciones de Medicina y Soporte

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `medicina`, `soporte` · **Milestone:** M5
- **Historia:** Como usuario, quiero que Robotín elija bien entre Medicina y Soporte.
- **Criterios de aceptación:**
  - [ ] Descripciones de tools y prompts ajustadas según los fallos de T4.8.
  - [ ] El encadenamiento de al menos 3 tools funciona en 3 de 3 casos.
  - [ ] Nueva medición de la evaluación con mejora documentada.

### T5.2 Integrar el módulo 12 al pipeline

- **Responsable:** Nicole · **Etiquetas:** `fase-2`, `ml` · **Milestone:** M5
- **Historia:** Como integrante, quiero que M12 corra dentro del pipeline maestro para reproducirlo en la calificación.
- **Criterios de aceptación:**
  - [ ] El notebook de M12 corre dentro del pipeline con los parámetros de `papermill`.
  - [ ] Se vuelve a minar sobre una base alterna y las reglas cambian sin editar código.
- **Depende de:** T4.5.

### T5.3 Verificar los modelos reales en Marketing

- **Responsable:** Álvaro · **Etiquetas:** `fase-2`, `marketing`, `ml` · **Milestone:** M5
- **Historia:** Como gerente, quiero que Marketing sirva los modelos nuevos tras reentrenar con otra base.
- **Criterios de aceptación:**
  - [ ] Marketing carga los artefactos nuevos de `models/` al reiniciar.
  - [ ] `riesgo_abandono`, `clientes_en_riesgo` y `productos_relacionados` responden con la versión y fecha del modelo nuevo.
  - [ ] Se prueba la segmentación con un `k` decidido en vivo.

### T5.4 Integrar el módulo 11 al pipeline

- **Responsable:** Álvaro · **Etiquetas:** `fase-2`, `ml` · **Milestone:** M5
- **Historia:** Como integrante, quiero que M11 corra dentro del pipeline maestro para reentrenar en vivo.
- **Criterios de aceptación:**
  - [ ] El notebook de M11 corre dentro del pipeline con el clasificador y el umbral como parámetros.
  - [ ] Genera la matriz de confusión y los artefactos sin editar código.
- **Depende de:** T4.5.

### T5.5 Pipeline completo en menos de 20 minutos

- **Responsable:** Enner · **Etiquetas:** `fase-2`, `limpieza`, `devops` · **Milestone:** M5
- **Historia:** Como integrante, quiero que el pipeline corra completo en el tiempo de preparación de la calificación.
- **Criterios de aceptación:**
  - [ ] M9 a M12 corren de principio a fin en menos de 20 minutos.
  - [ ] Se prueba contra una base alterna (por ejemplo, un subconjunto de fechas o sucursales).
  - [ ] Se documentan los tiempos y los fallos encontrados.
- **Depende de:** T5.2, T5.4, T5.6.

### T5.6 Integrar el módulo 10 al pipeline

- **Responsable:** David · **Etiquetas:** `fase-2`, `bi` · **Milestone:** M5
- **Historia:** Como integrante, quiero que M10 corra dentro del pipeline con el tipo de regresión como parámetro.
- **Criterios de aceptación:**
  - [ ] El notebook de M10 corre con `MODELO_REGRESION` como parámetro.
  - [ ] Genera la comparación de todos los modelos y deja elegir el final sin editar código.

### T5.7 Ensayo completo con base de datos alterna

- **Responsable:** David · **Etiquetas:** `fase-1`, `fase-2`, `devops` · **Milestone:** M5
- **Historia:** Como equipo, quiero ensayar la calificación en vivo para detectar datos fijos en el código.
- **Criterios de aceptación:**
  - [ ] Se carga una base alterna, se aplican `roles.sql` y `citas.sql` y se reindexa el catálogo.
  - [ ] Se prueban los 3 roles, las preguntas trampa y los accesos no permitidos.
  - [ ] Se registra qué estaba fijo en el código y se corrige.

### T5.8 Ensayo distribuido en las 4 PCs, con caída de un servidor

- **Responsable:** David · **Etiquetas:** `fase-1`, `red`, `devops` · **Milestone:** M5
- **Historia:** Como equipo, quiero ensayar con las 4 computadoras conectadas, como en la calificación.
- **Criterios de aceptación:**
  - [ ] Los 5 servidores corren en sus PCs y Robotín los usa por la red del grupo.
  - [ ] Se apaga un servidor y Robotín sigue funcionando con los demás.
  - [ ] Los problemas se registran y se asignan a su responsable.

---

## M6 · Documentación y video (26/12)

### T6.1 Capturas de MCP Inspector de Medicina y Soporte

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `docs`, `medicina`, `soporte` · **Milestone:** M6
- **Historia:** Como evaluador, quiero ver cada servidor en MCP Inspector para verificar sus capacidades.
- **Criterios de aceptación:**
  - [ ] Una captura por servidor con tools, resources y prompts, y el comando para abrirlo.
  - [ ] Una tool con argumentos válidos y otra con inválidos, un resource y un prompt.
  - [ ] Los archivos están en `docs/capturas-inspector/`.

### T6.2 Manual de usuario

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M6
- **Historia:** Como usuario, quiero un manual con capturas para usar Robotín con cada rol.
- **Criterios de aceptación:**
  - [ ] Explica el inicio de sesión con cada rol, qué puede pedir cada uno, cómo agendar una cita, cómo reindexar el catálogo y cómo correr el pipeline contra una base nueva.
  - [ ] Incluye capturas de todos los roles y flujos.
  - [ ] Está en `docs/usuario/`.

### T6.3 Video demostrativo

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M6
- **Historia:** Como evaluador, quiero un video corto que muestre todo el sistema.
- **Criterios de aceptación:**
  - [ ] Dura un máximo de 6 minutos.
  - [ ] Muestra los 3 roles, una pregunta por tarjeta, una pregunta que encadena herramientas, una pregunta trampa, una cita agendada y cancelada, un acceso denegado, un servidor en MCP Inspector, el pipeline y consultas de riesgo y productos relacionados.
  - [ ] El enlace queda en el README.

### T6.4 Reporte del módulo 12

- **Responsable:** Nicole · **Etiquetas:** `fase-2`, `ml`, `docs` · **Milestone:** M6
- **Historia:** Como evaluador, quiero el reporte de reglas de asociación para revisar su evaluación y decisiones.
- **Criterios de aceptación:**
  - [ ] Documenta mínimos, reglas, evaluación contra la línea base y decisiones.
  - [ ] Se entrega como insumo para el reporte de ML en `docs/reportes/`.

### T6.5 Capturas de MCP Inspector de Marketing y Base de datos

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `docs`, `marketing`, `base-de-datos` · **Milestone:** M6
- **Historia:** Como evaluador, quiero ver Marketing y Base de datos en MCP Inspector.
- **Criterios de aceptación:**
  - [ ] Una captura por servidor y el comando para abrirlo.
  - [ ] Una tool con argumentos válidos y otra con inválidos, un resource y un prompt.

### T6.6 Reporte del módulo 11 e insumos técnicos de Álvaro

- **Responsable:** Álvaro · **Etiquetas:** `fase-2`, `ml`, `docs` · **Milestone:** M6
- **Historia:** Como evaluador, quiero el reporte del clasificador de abandono y la documentación de Marketing y Base de datos.
- **Criterios de aceptación:**
  - [ ] Documenta etiqueta, variables, validación temporal, comparación de modelos, matriz de confusión, umbral e interpretación.
  - [ ] Entrega los insumos para la documentación técnica: esquemas, `roles.sql`, matriz de permisos y decisiones de clustering.

### T6.7 Capturas de MCP Inspector de Citas

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `docs`, `citas` · **Milestone:** M6
- **Historia:** Como evaluador, quiero ver el servidor de Citas en MCP Inspector.
- **Criterios de aceptación:**
  - [ ] Una captura con sus tools, resources y prompts, y el comando para abrirlo.
  - [ ] Una tool con argumentos válidos y otra con inválidos, un resource y un prompt.

### T6.8 Reporte de limpieza

- **Responsable:** Enner · **Etiquetas:** `fase-2`, `limpieza`, `docs` · **Milestone:** M6
- **Historia:** Como evaluador, quiero el reporte de limpieza con cada decisión justificada.
- **Criterios de aceptación:**
  - [ ] Muestra los datos de práctica antes y después, con cada decisión justificada.
  - [ ] Declara los datos descartados, sin ocultarlos.

### T6.9 Documentación técnica consolidada

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M6
- **Historia:** Como evaluador, quiero una documentación técnica completa para entender la arquitectura y las decisiones.
- **Criterios de aceptación:**
  - [ ] Arquitectura y despliegue (qué corre en cada PC, puertos y red), diagrama de secuencia, catálogo de tools, resources y prompts con esquemas, lenguaje y SDK de cada servidor, matriz de permisos y `roles.yaml`.
  - [ ] Decisiones de RAG, clustering, ML y Citas (acceso a Google e identidad).
  - [ ] Integra los insumos de los 4 integrantes.
- **Depende de:** T6.4, T6.6, T6.10.

### T6.10 Diagrama de secuencia y reportes del módulo 10

- **Responsable:** David · **Etiquetas:** `fase-2`, `bi`, `docs` · **Milestone:** M6
- **Historia:** Como evaluador, quiero el reporte de BI y el diagrama de una pregunta que encadena herramientas.
- **Criterios de aceptación:**
  - [ ] Reporte de BI en `docs/reportes/` con quiebres, variables, MAE y RMSE contra la línea base, pronóstico y decisiones.
  - [ ] Diagrama de secuencia de una pregunta que encadena herramientas, entregado a Enner.

### T6.11 Reporte de evaluación del agente

- **Responsable:** David · **Etiquetas:** `fase-1`, `robotin`, `docs` · **Milestone:** M6
- **Historia:** Como evaluador, quiero el reporte final del agente para ver los resultados y los ajustes realizados.
- **Criterios de aceptación:**
  - [ ] Resultados de enrutamiento, preguntas trampa y accesos indebidos a citas.
  - [ ] Análisis de los fallos: qué falló, por qué y qué se cambió.

### T6.12 Informe de distribución del trabajo grupal

- **Responsable:** David · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M6
- **Historia:** Como capitán, quiero un informe de participación respaldado por GitHub para que la calificación individual sea justa.
- **Criterios de aceptación:**
  - [ ] Detalla las actividades de cada integrante y su porcentaje, y la suma es 100 %.
  - [ ] Cada actividad enlaza sus issues, PRs y revisiones.
  - [ ] Coincide con la evidencia de GitHub.

### T6.13 Verificación final del CI y del historial

- **Responsable:** David · **Etiquetas:** `fase-1`, `devops` · **Milestone:** M6
- **Historia:** Como capitán, quiero comprobar que el CI está en verde y que el historial no tiene credenciales.
- **Criterios de aceptación:**
  - [ ] El CI pasa en `develop` y en `main`.
  - [ ] El historial completo se revisó y no contiene claves, credenciales de Google ni contraseñas reales.
  - [ ] Hay un `.env.example` completo y sin secretos.

---

## M7 · Cierre y entrega (27/12, 23:59)

### T7.1 Release `develop` → `main` y etiqueta

- **Responsable:** David · **Etiquetas:** `fase-1`, `fase-2`, `devops` · **Milestone:** M7
- **Historia:** Como equipo, quiero una versión final estable en `main` para entregar.
- **Criterios de aceptación:**
  - [ ] PR de `develop` a `main` aprobado por otro integrante, con el CI en verde.
  - [ ] Etiqueta de versión creada.
  - [ ] Todos los issues de los milestones están cerrados mediante PRs.

### T7.2 Simulacro de defensa y entrega individual · Nicole

- **Responsable:** Nicole · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M7
- **Historia:** Como integrante, quiero ensayar la defensa y entregar mi proyecto para cumplir la entrega individual.
- **Criterios de aceptación:**
  - [ ] Revisión final de los PRs pendientes.
  - [ ] Puede explicar cualquier parte del sistema, en todos sus lenguajes.
  - [ ] Entrega en UEDI antes de las 23:59.

### T7.3 Simulacro de defensa y entrega individual · Álvaro

- **Responsable:** Álvaro · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M7
- Mismos criterios que T7.2.

### T7.4 Simulacro de defensa y entrega individual · Enner

- **Responsable:** Enner · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M7
- Mismos criterios que T7.2.

### T7.5 Simulacro de defensa y entrega individual · David

- **Responsable:** David · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M7
- Mismos criterios que T7.2.

### T7.6 Verificación de la entrega y cierre del tablero

- **Responsable:** David · **Etiquetas:** `fase-1`, `fase-2`, `docs` · **Milestone:** M7
- **Historia:** Como capitán, quiero que el tablero y el repositorio queden completos y consistentes al entregar.
- **Criterios de aceptación:**
  - [ ] Todos los milestones cerrados y el tablero en `Hecho`.
  - [ ] Captura del tablero guardada en `docs/gestion/kanban/`.
  - [ ] Los 4 integrantes confirmaron su entrega en UEDI.

---

## Puntos abiertos para el equipo

1. **Fechas (decidido):** M1 pasa al 17/12 y M5 al 23/12, para incluir la asesoría y el ensayo en las 4 PCs.
2. **Reparto de M12 y M11:** el plan le asigna M12 a Nicole y M11 a Álvaro. Si el tiempo aprieta, M10 de David y M11 de Álvaro son las tareas más pesadas de la Fase 2.
3. **Dockerfiles:** T3.12 los asigna a Enner por ser quien arma el compose de las PCs de servidores, pero el plan dice que cada integrante hace los suyos. Si prefieren eso, hay que repartir T3.12 en un issue por PC.
4. **Issues de revisión:** las revisiones de PR cuentan para la participación, pero no son issues. Se acreditan en el informe con los PRs revisados.
