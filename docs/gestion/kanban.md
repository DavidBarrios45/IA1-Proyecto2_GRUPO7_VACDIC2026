# Evolución del tablero kanban por milestone

**Proyecto:** Robotín, asistente de una cadena de farmacias · **Grupo 7** · Laboratorio de Inteligencia Artificial 1 · Escuela de Vacaciones Diciembre 2026

Este documento registra los milestones del proyecto al cerrarlos, con su descripción, los issues completados y las capturas que lo respaldan.

**Tablero:** [Kanban del proyecto](https://github.com/users/DavidBarrios45/projects/2) · **Milestones:** [en GitHub](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/milestones?state=closed)

## Organización del tablero

| Columna     | Significado                                               |
| :---------- | :-------------------------------------------------------- |
| Backlog     | Trabajo registrado que aún no se ha programado            |
| Por hacer   | Trabajo programado que no ha iniciado                     |
| En progreso | Trabajo que se está realizando                            |
| En revisión | Trabajo con pull request abierto, en espera de aprobación |
| Hecho       | Trabajo terminado e integrado                             |

## Milestones

| Milestone                                                              | Fecha límite | Fecha de cierre | Issues | Estado  |
| :--------------------------------------------------------------------- | :----------: | :-------------: | :----: | :------ |
| [M1 - Cimientos, repo y contratos](#m1---cimientos-repo-y-contratos)   |   17-12-26   |    18-12-26     |   14   | Cerrado |
| [M2 - Desarrollo core y limpieza](#m2---desarrollo-core-y-limpieza)    |   18-12-26   |    20-12-26     |   10   | Cerrado |
| [M3 - Fase 1: servidores y cliente](#m3---fase-1-servidores-y-cliente) |   19-12-26   |    23-12-26     |   15   | Cerrado |
| [M4 - Modelos Fase 2 y evaluación](#m4---modelos-fase-2-y-evaluación)  |   21-12-26   |    23-12-26     |   8    | Cerrado |
| [M5 - Integración y ensayo](#m5---integración-y-ensayo)                |   23-12-26   |    26-12-26     |   9    | Cerrado |
| [M6 - Documentación y video](#m6---documentación-y-video)              |   26-12-26   |    26-12-26     |   13   | Cerrado |
| [M7 - Cierre y entrega](#m7---cierre-y-entrega)                        |   27-12-26   |    26-12-26     |   6    | Cerrado |

---

## M1 - Cimientos, repo y contratos

**Fecha límite:** 17-12-26 · **Cierre:** 18-12-26 · **Estado:** cerrado · **Avance:** 100 % (14 issues y sus pull requests)

### Descripción

Preparación de la base del proyecto: repositorio, backlog, tablero, convenciones, contrato JWT, red del grupo, `roles.sql`, `citas.sql` y esqueletos de los cinco servidores.

### Issues completados

|                                       Issue                                        | Tarea                                                               | Responsable   |
| :--------------------------------------------------------------------------------: | :------------------------------------------------------------------ | :------------ |
|  [#1](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/1)  | T1.1 Configurar el repositorio, colaboradores y protección de ramas | David Barrios |
|  [#2](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/2)  | T1.2 Crear etiquetas, milestones, tablero y backlog                 | David Barrios |
|  [#3](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/3)  | T1.3 Esqueleto del repositorio, convenciones y plantilla de PR      | David Barrios |
|  [#4](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/4)  | T1.4 Red privada del grupo y guía de conexión                       | David Barrios |
|  [#5](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/5)  | T1.5 Contrato de autenticación JWT y puertos                        | David Barrios |
|  [#6](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/6)  | T1.6 Configuración inicial de `roles.yaml` y `servers.yaml`         | David Barrios |
|  [#7](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/7)  | T1.7 Flujo base de GitHub Actions y flujos de ramas                 | David Barrios |
|  [#8](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/8)  | T1.8 Esqueleto del servidor de Medicina con JWT                     | Nicole        |
|  [#9](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/9)  | T1.9 Esqueleto del servidor de Soporte con JWT                      | Nicole        |
| [#10](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/10) | T1.10 Base de la farmacia en Docker y `roles.sql`                   | Álvaro        |
| [#11](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/11) | T1.11 Esqueleto del servidor de Base de datos                       | Álvaro        |
| [#12](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/12) | T1.12 Base de Citas en Docker y `citas.sql`                         | Enner         |
| [#13](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/13) | T1.13 Configurar Google Calendar                                    | Enner         |
| [#14](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/14) | T1.14 Esqueleto del servidor de Citas                               | Enner         |

### Milestone

![Issues de M1](kanban/M1_milestone.png)
---

## M2 - Desarrollo core y limpieza

**Fecha límite:** 18-12-26 · **Cierre:** 20-12-26 · **Estado:** cerrado · **Avance:** 100 % (10 issues y sus pull requests)

### Descripción

Lógica de Medicina y Marketing, indexación RAG, pruebas de permisos, módulo de limpieza con sus pruebas, contrato de parámetros del pipeline y primera versión de Robotín.

### Issues completados

|                                       Issue                                        | Tarea                                                             | Responsable   |
| :--------------------------------------------------------------------------------: | :---------------------------------------------------------------- | :------------ |
| [#15](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/15) | T2.1 Adaptar la base de conocimiento de Prolog a la farmacia      | Nicole        |
| [#16](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/16) | T2.2 Indexación RAG del catálogo y las políticas                  | Nicole        |
| [#17](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/17) | T2.3 Marketing: variables por cliente y K-means                   | Álvaro        |
| [#18](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/18) | T2.4 Pruebas de permisos de la BD en CI                           | Álvaro        |
| [#19](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/19) | T2.5 Módulo de limpieza de datos                                  | Enner         |
| [#20](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/20) | T2.6 Pruebas y reporte antes/después de la limpieza               | Enner         |
| [#21](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/21) | T2.7 Contrato de parámetros del pipeline (`papermill`)            | Enner         |
| [#22](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/22) | T2.8 Robotín: inicio de sesión y firma del JWT                    | David Barrios |
| [#23](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/23) | T2.9 Robotín: agente, descubrimiento dinámico y filtro por rol    | David Barrios |
| [#24](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/24) | T2.10 Robotín: trazas, recursos, prompts, confirmación y bitácora | David Barrios |

### Milestone

![Milestone de M2](kanban/M2_milestone.png)
---

## M3 - Fase 1: servidores y cliente

**Fecha límite:** 19-12-26 · **Cierre:** 23-12-26 · **Estado:** cerrado · **Avance:** 100 % (15 issues y sus pull requests)

### Descripción

Los cinco servidores MCP con sus tools, resources, prompts y pruebas, sus contenedores, el CI maestro y Robotín conectado a todos por Streamable HTTP.

### Issues completados

|                                       Issue                                        | Tarea                                                         | Responsable   |
| :--------------------------------------------------------------------------------: | :------------------------------------------------------------ | :------------ |
| [#25](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/25) | T3.1 Medicina: tools, resources y prompts                     | Nicole        |
| [#26](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/26) | T3.2 Medicina: reglas de seguridad y conexión a Base de datos | Nicole        |
| [#27](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/27) | T3.3 Medicina: pruebas con cliente MCP real                   | Nicole        |
| [#28](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/28) | T3.4 Soporte: tools, resources y prompts                      | Nicole        |
| [#29](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/29) | T3.5 Soporte: pruebas con cliente MCP real                    | Nicole        |
| [#30](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/30) | T3.6 Servidor de Base de datos: tools, resources y prompt     | Álvaro        |
| [#31](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/31) | T3.7 Servidor de Base de datos: pruebas con cliente MCP real  | Álvaro        |
| [#32](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/32) | T3.8 Marketing: tools, resources y prompts                    | Álvaro        |
| [#33](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/33) | T3.9 Marketing: pruebas con cliente MCP real                  | Álvaro        |
| [#34](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/34) | T3.10 Citas: tools, resources y prompts                       | Enner         |
| [#35](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/35) | T3.11 Citas: pruebas con calendario simulado                  | Enner         |
| [#36](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/36) | T3.12 Dockerfiles y Compose de las PCs de servidores          | Enner         |
| [#37](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/37) | T3.13 Robotín conectado a los 5 servidores                    | David Barrios |
| [#38](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/38) | T3.14 Robotín: Dockerfile, Compose y `.env.example` global    | David Barrios |
| [#39](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/39) | T3.15 CI maestro con pruebas de los 5 servidores              | David Barrios |

### Milestone

![Milestone de M3](kanban/M3_milestone.png)

---

## M4 - Modelos Fase 2 y evaluación

**Fecha límite:** 21-12-26 · **Cierre:** 23-12-26 · **Estado:** cerrado · **Avance:** 100 % (8 issues y sus pull requests)

### Descripción

Reglas de asociación, clasificador de abandono, quiebres explicados y pronóstico, su integración en Marketing, el pipeline maestro y la evaluación del agente.

### Issues completados

|                                       Issue                                        | Tarea                                                       | Responsable   |
| :--------------------------------------------------------------------------------: | :---------------------------------------------------------- | :------------ |
| [#40](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/40) | T4.1 Módulo 12: reglas de asociación                        | Nicole        |
| [#41](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/41) | T4.2 Diez preguntas trampa de Soporte                       | Nicole        |
| [#42](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/42) | T4.3 Módulo 11: clasificador de abandono                    | Álvaro        |
| [#43](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/43) | T4.4 Integrar los modelos de abandono y reglas en Marketing | Álvaro        |
| [#44](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/44) | T4.5 Pipeline maestro parametrizado                         | Enner         |
| [#45](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/45) | T4.6 Módulo 10: quiebres explicados                         | David Barrios |
| [#46](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/46) | T4.7 Módulo 10: pronóstico y decisiones                     | David Barrios |
| [#47](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/47) | T4.8 Módulo 8: evaluación del agente                        | David Barrios |

### Milestone

![Milestone de M4](kanban/M4_milestone.png)

---

## M5 - Integración y ensayo

**Fecha límite:** 23-12-26 · **Cierre:** 26-12-26 · **Estado:** cerrado · **Avance:** 7 de 9 issues completados · **Pendientes:** #54, #55

### Descripción

Integración de los módulos al pipeline, ajuste del enrutamiento, ensayo con base de datos alterna y ensayo en las cuatro computadoras.

### Issues del milestone

|                                        Issue                                         | Tarea                                                           | Responsable   |
| :----------------------------------------------------------------------------------: | :-------------------------------------------------------------- | :------------ |
|  [#48](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/48)  | T5.1 Ajustar enrutamiento y descripciones de Medicina y Soporte | Nicole        |
|  [#49](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/49)  | T5.2 Integrar el módulo 12 al pipeline                          | Nicole        |
|  [#50](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/50)  | T5.3 Verificar los modelos reales en Marketing                  | Álvaro        |
|  [#51](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/51)  | T5.4 Integrar el módulo 11 al pipeline                          | Álvaro        |
|  [#52](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/52)  | T5.5 Pipeline completo en menos de 20 minutos                   | Enner         |
|  [#53](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/53)  | T5.6 Integrar el módulo 10 al pipeline                          | David Barrios |
|  [#54](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/54)  | T5.7 Ensayo completo con base de datos alterna                  | David Barrios |
|  [#55](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/55)  | T5.8 Ensayo distribuido en las 4 PCs, con caída de un servidor  | David Barrios |
| [#160](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/160) | Corregir la cancelación de la próxima cita sin ID (e28)         | Enner         |

### Milestone

![Milestone de M5](kanban/M5_milestone.png)

---

## M6 - Documentación y video

**Fecha límite:** 26-12-26 · **Cierre:** 26-12-26 · **Estado:** cerrado · **Avance:** 12 de 13 issues completados · **Pendientes:** #68

### Descripción

Capturas de MCP Inspector, manual de usuario, documentación técnica, reportes, video, informe de participación y verificación del CI.

### Issues del milestone

|                                       Issue                                        | Tarea                                                       | Responsable   |
| :--------------------------------------------------------------------------------: | :---------------------------------------------------------- | :------------ |
| [#56](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/56) | T6.1 Capturas de MCP Inspector de Medicina y Soporte        | Nicole        |
| [#57](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/57) | T6.2 Manual de usuario                                      | Nicole        |
| [#58](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/58) | T6.3 Video demostrativo                                     | Nicole        |
| [#59](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/59) | T6.4 Reporte del módulo 12                                  | Nicole        |
| [#60](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/60) | T6.5 Capturas de MCP Inspector de Marketing y Base de datos | Álvaro        |
| [#61](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/61) | T6.6 Reporte del módulo 11 e insumos técnicos de Álvaro     | Álvaro        |
| [#62](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/62) | T6.7 Capturas de MCP Inspector de Citas                     | Enner         |
| [#63](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/63) | T6.8 Reporte de limpieza                                    | Enner         |
| [#64](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/64) | T6.9 Documentación técnica consolidada                      | Enner         |
| [#65](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/65) | T6.10 Diagrama de secuencia y reportes del módulo 10        | David Barrios |
| [#66](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/66) | T6.11 Reporte de evaluación del agente                      | David Barrios |
| [#67](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/67) | T6.12 Informe de distribución del trabajo grupal            | David Barrios |
| [#68](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/68) | T6.13 Verificación final del CI y del historial             | David Barrios |

Los pull requests de #57, #58, #60 y #61, asignados a Nicole y Álvaro, los elaboró Enner.

### Milestone

![Milestone de M6](kanban/M6_milestone.png)

---

## M7 - Cierre y entrega

**Fecha límite:** 27-12-26 · **Cierre:** 26-12-26 · **Estado:** cerrado · **Avance:** 3 de 6 issues completados · **Pendientes:** #69, #73, #74

### Descripción

Release a `main`, simulacro de defensa, entrega individual en UEDI y cierre del tablero.

### Issues del milestone

|                                       Issue                                        | Tarea                                                   | Responsable   |
| :--------------------------------------------------------------------------------: | :------------------------------------------------------ | :------------ |
| [#69](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/69) | T7.1 Release `develop` → `main` y etiqueta              | David Barrios |
| [#70](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/70) | T7.2 Simulacro de defensa y entrega individual · Nicole | Nicole        |
| [#71](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/71) | T7.3 Simulacro de defensa y entrega individual · Álvaro | Álvaro        |
| [#72](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/72) | T7.4 Simulacro de defensa y entrega individual · Enner  | Enner         |
| [#73](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/73) | T7.5 Simulacro de defensa y entrega individual · David  | David Barrios |
| [#74](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/74) | T7.6 Verificación de la entrega y cierre del tablero    | David Barrios |

El pull request de #70 y #71, asignados a Nicole y Álvaro, lo elaboró Enner.

---

## Estado final

### Tablero

![Tablero final](kanban/tablero_final.png)
