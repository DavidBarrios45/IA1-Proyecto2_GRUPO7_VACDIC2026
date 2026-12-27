# Registro de reuniones de seguimiento

**Proyecto:** Robotín, asistente de una cadena de farmacias · **Grupo 7** · Laboratorio de Inteligencia Artificial 1 · Escuela de Vacaciones Diciembre 2026

Este documento registra las reuniones de seguimiento del equipo y complementa el [informe de participación](informe_participacion.md). Cada reunión incluye su propósito, el avance y el plan de cada integrante, los acuerdos y la captura de la sesión. El avance de cada periodo se toma de los issues y pull requests de GitHub.

## Integrantes

| Código | Integrante                  | Usuario de GitHub | Componentes a cargo                                                |
| :----: | :-------------------------- | :---------------- | :----------------------------------------------------------------- |
|   I1   | Yulianne Nicole López Elias | @Yuliniclee       | Medicina, Soporte al cliente, reglas de asociación, manual y video |
|   I2   | Álvaro Ceballos             | @AlvaroCeballos   | Base de datos, Marketing y clasificador de abandono                |
|   I3   | Enner Mendizabal            | @ennero           | Citas, limpieza de datos, pipeline y documentación técnica         |
|   I4   | David Barrios (capitán)     | @DavidBarrios45   | Robotín, repositorio y CI, red, evaluación, quiebres y pronóstico  |

## Índice de reuniones

| Fecha                 | Horario  | Tema principal                                    | Asistencia |
| :-------------------- | :------- | :------------------------------------------------ | :--------: |
| [16-12-26](#16-12-26) | 21:00 pm | Repositorio, tablero y contratos (M1)             |  Completo  |
| [17-12-26](#17-12-26) | 21:00 pm | Cimientos y primeros componentes (M1 y M2)        |  Completo  |
| [18-12-26](#18-12-26) | 21:00 pm | Desarrollo central (M2)                           |  Completo  |
| [19-12-26](#19-12-26) | 21:00 pm | Servidores MCP (M3)                               |  Completo  |
| [21-12-26](#21-12-26) | 21:00 pm | Modelos de la fase 2 (M3 y M4)                    |  Completo  |
| [22-12-26](#22-12-26) | 21:00 pm | Integración de modelos (M4)                       |  Completo  |
| [23-12-26](#23-12-26) | 21:00 pm | Cierre de fase 1 y modelos, integración (M3 a M6) |  Completo  |
| [26-12-26](#26-12-26) | 21:00 pm | Documentación y entrega (M5 a M7)                 |  Completo  |

---

## 16-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M1 - Cimientos, repo y contratos

### Descripción

Primera reunión de seguimiento, centrada en preparar la base del proyecto: repositorio, protección de ramas, etiquetas, milestones, tablero y backlog, convenciones y el contrato de autenticación con los puertos de cada servidor.

### Participación por integrante

#### I1 · Nicole

- **Avance:** arranque del proyecto; aún sin issues cerrados.
- **Plan:** esqueletos de los servidores de Medicina y Soporte (#8 y #9).

#### I2 · Álvaro

- **Avance:** arranque del proyecto; aún sin issues cerrados.
- **Plan:** base de la farmacia en Docker con `roles.sql` y esqueleto del servidor de Base de datos (#10 y #11).

#### I3 · Enner

- **Avance:** revisó y aprobó los primeros pull requests del repositorio (#76 y #77).
- **Plan:** base de Citas, Google Calendar y esqueleto del servidor de Citas (#12 a #14).

#### I4 · David

- **Avance:** configuró el repositorio y la protección de ramas, creó etiquetas, milestones, tablero y backlog, publicó las convenciones y definió el contrato JWT y los puertos (#1, #2, #3 y #5).
- **Plan:** red privada del grupo, configuración de roles y servidores, CI y comienzo de Robotín (#4, #6, #7, #22 y #23).

### Acuerdos

- Trabajar cada issue en su rama y llevarlo a `develop` con un pull request aprobado por otro integrante.
- Autenticar con JWT HS256 y usar los puertos 8001 a 8005 (#5).
- Conectar todo por Streamable HTTP, sin stdio.

### Captura de la reunión

![Reunión del 16-12-26](reuniones/reunion_16-12.webp)

---

## 17-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M1 - Cimientos, repo y contratos

### Descripción

Reunión de cierre de los cimientos. Se revisaron la red privada, la configuración de roles y servidores, el CI, los esqueletos de los cinco servidores y las bases de datos, junto con los primeros trabajos de limpieza, Citas y Robotín.

### Participación por integrante

#### I1 · Nicole

- **Avance:** terminó los esqueletos de Medicina y Soporte con JWT (#8 y #9) y aprobó los PR #116 y #117.
- **Plan:** base de conocimiento de Prolog adaptada a la farmacia e indexación RAG (#15 y #16).

#### I2 · Álvaro

- **Avance:** terminó la base de la farmacia con `roles.sql` y el esqueleto del servidor de Base de datos (#10 y #11); aprobó los PR #112 y #118.
- **Plan:** variables por cliente con K-means y pruebas de permisos en CI (#17 y #18).

#### I3 · Enner

- **Avance:** terminó la base de Citas, Google Calendar y el esqueleto del servidor (#12 a #14), el módulo de limpieza con sus pruebas y reporte (#19, #20 y #63), el contrato de parámetros del pipeline (#21), las capacidades, pruebas y capturas de Citas (#34, #35 y #62).
- **Plan:** imágenes y Compose de las computadoras de servidores y pipeline maestro (#36 y #44).

#### I4 · David

- **Avance:** terminó la red privada, la configuración de roles y servidores, el CI, el inicio de sesión de Robotín y el agente con descubrimiento y filtro por rol (#4, #6, #7, #22 y #23).
- **Plan:** trazas, recursos, confirmaciones y bitácora de Robotín, y su Dockerfile (#24 y #38).

### Acuerdos

- Intercambiar las asignaciones de Álvaro y Nicole (PR #93).
- Continuar con M2 (desarrollo central y limpieza), que vence el 18/12.

### Captura de la reunión

![Reunión del 17-12-26](reuniones/reunion_17-12.webp)

---

## 18-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M2 - Desarrollo core y limpieza

### Descripción

Reunión dedicada al desarrollo central: base de conocimiento, indexación del catálogo y las políticas, segmentación de clientes, pruebas de permisos y la primera versión completa de Robotín.

### Participación por integrante

#### I1 · Nicole

- **Avance:** adaptó la base de conocimiento de Prolog a la farmacia y construyó la indexación RAG (#15 y #16); aprobó los PR #119 y #120.
- **Plan:** capacidades, reglas de seguridad y pruebas de Medicina y Soporte (#25 a #29).

#### I2 · Álvaro

- **Avance:** terminó la segmentación de clientes con K-means y las pruebas de permisos (#17 y #18); aprobó el PR #126.
- **Plan:** capacidades y pruebas del servidor de Base de datos y capacidades de Marketing (#30 a #32).

#### I3 · Enner

- **Avance:** preparó el Compose de las computadoras de Nicole y Álvaro (PR #119) y consolidó los contratos de arquitectura y Citas (PR #120); aprobó los PR #122, #123 y #125.
- **Plan:** completar los Dockerfiles y Compose de los servidores (#36).

#### I4 · David

- **Avance:** terminó las trazas, recursos, prompts, confirmación y bitácora de Robotín y su contenedor con `.env.example` (#24 y #38); aprobó los PR #121 y #124.
- **Plan:** CI de los cinco servidores y módulo de quiebres y pronóstico (#39, #45 y #46).

### Acuerdos

- Continuar con M3 (servidores y cliente), que vence el 19/12.

### Captura de la reunión

![Reunión del 18-12-26](reuniones/reunion_18-12.webp)

---

## 19-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M3 - Fase 1: servidores y cliente

### Descripción

Reunión sobre los servidores MCP: capacidades, seguridad y pruebas de Medicina, Soporte, Base de datos y Marketing.

### Participación por integrante

#### I1 · Nicole

- **Avance:** terminó las tools, resources y prompts de Medicina y Soporte, las reglas de seguridad y las pruebas de Medicina (#25 a #28); aprobó los PR #129, #131 y #132.
- **Plan:** pruebas de Soporte, reglas de asociación y preguntas trampa (#29, #40 y #41).

#### I2 · Álvaro

- **Avance:** terminó las capacidades y pruebas del servidor de Base de datos y las capacidades de Marketing (#30 a #32); aprobó los PR #127, #128, #130 y #133.
- **Plan:** pruebas de Marketing y clasificador de abandono (#33 y #42).

#### I3 · Enner

- **Avance:** sin pull requests integrados en este periodo.
- **Plan:** Dockerfiles y Compose de los servidores (#36).

#### I4 · David

- **Avance:** sin pull requests integrados en este periodo.
- **Plan:** CI maestro y módulo de quiebres y pronóstico (#39, #45 y #46).

### Acuerdos

- Cerrar las capacidades de los cinco servidores antes de conectar Robotín a todos.

### Captura de la reunión

![Reunión del 19-12-26](reuniones/reunion_19-12.webp)

---

## 21-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M4 - Modelos Fase 2 y evaluación

### Descripción

Reunión sobre los modelos de la fase 2 y el cierre de pendientes de los servidores: reglas de asociación, abandono, quiebres, pronóstico y CI.

### Participación por integrante

#### I1 · Nicole

- **Avance:** terminó las pruebas de Soporte, las reglas de asociación y las diez preguntas trampa (#29, #40 y #41); aprobó el PR #135.
- **Plan:** ajuste de enrutamiento y descripciones, e integración de las reglas al pipeline (#48 y #49).

#### I2 · Álvaro

- **Avance:** terminó las pruebas de Marketing y el clasificador de abandono (#33 y #42); aprobó los PR #134, #138 y #139.
- **Plan:** integrar los modelos en Marketing y en el pipeline (#43, #50 y #51).

#### I3 · Enner

- **Avance:** terminó los Dockerfiles y Compose (#36), integró los módulos disponibles al pipeline, documentó el catálogo MCP y midió tiempos (PR #141 a #143); aprobó los PR #136 y #137.
- **Plan:** cierre del pipeline maestro y de sus tiempos (#44 y #52).

#### I4 · David

- **Avance:** terminó el CI maestro y el módulo de quiebres y pronóstico (#39, #45 y #46); aprobó los PR #140 a #144.
- **Plan:** Robotín conectado a los cinco servidores y evaluación del agente (#37 y #47).

### Acuerdos

- Continuar con M4 (modelos y evaluación), que vence el 21/12.

### Captura de la reunión

![Reunión del 21-12-26](reuniones/reunion_21-12.webp)

---

## 22-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M4 - Modelos Fase 2 y evaluación

### Descripción

Reunión sobre la integración de los modelos reales en Marketing y las primeras pruebas de Robotín contra los servidores, con el conjunto de evaluación del agente.

### Participación por integrante

#### I1 · Nicole

- **Avance:** corrigió la consulta de existencias para aceptar identificadores del catálogo (PR #155) y aprobó el PR #145.
- **Plan:** descripciones, reglas en el pipeline, capturas de MCP Inspector y reporte del módulo 12 (#48, #49, #56 y #59).

#### I2 · Álvaro

- **Avance:** integró los modelos de abandono y reglas en Marketing, los verificó y sumó el módulo 11 al pipeline (#43, #50 y #51).
- **Plan:** ajustar las descripciones del servidor de Base de datos.

#### I3 · Enner

- **Avance:** revisó y aprobó los PR #152 a #154.
- **Plan:** cierre del pipeline maestro y de sus tiempos (#44 y #52).

#### I4 · David

- **Avance:** corrigió respuestas y agendado de Robotín, creó el conjunto y script de evaluación y la primera versión del informe de participación (PR #152 a #154); aprobó los PR #146, #147 y #155.
- **Plan:** Robotín con los cinco servidores, evaluación, integración del módulo 10 y reportes (#37, #47, #53, #65 y #66).

### Acuerdos

- Evaluar Robotín contra los servidores reales antes de cerrar M4.

### Captura de la reunión

![Reunión del 22-12-26](reuniones/reunion_22-12.webp)

---

## 23-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M3 a M6

### Descripción

Reunión de cierre de los servidores, el cliente y los modelos (M3 y M4), con avances de integración y documentación: evaluación del agente, pipeline completo, capturas de MCP Inspector y reportes.

### Participación por integrante

#### I1 · Nicole

- **Avance:** ajustó descripciones, integró las reglas de asociación al pipeline, tomó las capturas de Medicina y Soporte y redactó el reporte del módulo 12 (#48, #49, #56 y #59); aprobó el PR #164.
- **Plan:** manual de usuario, video y entrega individual (#57, #58 y #70).

#### I2 · Álvaro

- **Avance:** aclaró las descripciones de las tools de Base de datos (PR #164); aprobó los PR #166 y #169.
- **Plan:** capturas de Marketing y Base de datos, reporte del módulo 11 y entrega individual (#60, #61 y #71).

#### I3 · Enner

- **Avance:** terminó el pipeline maestro, su ejecución en menos de 20 minutos y la cancelación de la próxima cita (#44, #52 y #160); aprobó los PR #156 a #159, #162, #163, #165 y #167 a #169.
- **Plan:** documentación técnica consolidada y entrega individual (#64 y #72).

#### I4 · David

- **Avance:** conectó Robotín a los cinco servidores, completó la evaluación del agente, integró el módulo 10 al pipeline y publicó sus reportes (#37, #47, #53, #65 y #66); aprobó los PR #148 a #151 y #161.
- **Plan:** ensayo con base alterna, ensayo distribuido e informe de participación (#54, #55 y #67).

### Acuerdos

- Cerrar M3 y M4 y pasar a los ensayos y la documentación.

### Captura de la reunión

![Reunión del 23-12-26](reuniones/reunion_23-12.webp)

---

## 26-12-26

**Horario:** 21:00 pm · **Asistencia:** Completo · **Milestone:** M5 a M7

### Descripción

Reunión de cierre: manual de usuario, video, documentación técnica, reportes, informe de participación, ensayos y preparación de la versión final.

### Participación por integrante

#### I1 · Nicole

- **Avance:** sin pull requests propios en este periodo. Sus issues de manual, video y entrega (#57, #58 y #70) se cerraron con pull requests elaborados por Enner.
- **Plan:** entrega individual en UEDI.

#### I2 · Álvaro

- **Avance:** sin pull requests propios en este periodo. Sus issues de capturas, reporte y entrega (#60, #61 y #71) se cerraron con pull requests elaborados por Enner.
- **Plan:** entrega individual en UEDI.

#### I3 · Enner

- **Avance:** terminó la documentación técnica y su entrega (#64 y #72) y elaboró el manual, el video, las capturas, el reporte de abandono y el registro de entregas (PR #174 a #179); aprobó los PR #170 a #173 y #180.
- **Plan:** entrega individual en UEDI.

#### I4 · David

- **Avance:** actualizó la evaluación oficial, agregó las pruebas del módulo 10 al CI, documentó el ensayo con base alterna y cerró el informe de participación (PR #170 a #173 y #180); aprobó los PR #174 a #179.
- **Plan:** ensayos pendientes, verificación final, release a `main` y cierre del tablero (#54, #55, #68, #69, #73 y #74).

### Acuerdos

- Cerrar los issues pendientes y publicar la versión final en `main` antes de la entrega del 27/12.
- Cada integrante entrega el proyecto de forma individual en UEDI.

### Captura de la reunión

![Reunión del 26-12-26](reuniones/reunion_26-12.webp)
