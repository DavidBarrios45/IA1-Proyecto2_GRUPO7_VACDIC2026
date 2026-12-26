# Informe de distribución del trabajo grupal y porcentaje de participación

**Universidad de San Carlos de Guatemala · Facultad de Ingeniería · Ingeniería en Ciencias y Sistemas**
**Laboratorio de Inteligencia Artificial 1 · Escuela de Vacaciones de Diciembre 2026**

| Dato | Detalle |
| :--- | :--- |
| Proyecto | Proyecto 2 · Robotín: asistente inteligente de farmacia |
| Grupo | 7 |
| Repositorio | `IA1-Proyecto2_GRUPO7_VACDIC2026` |
| Tutor | @JorgeBa3 |
| Elaborado por | David Barrios, capitán |
| Issue asociado | [#67](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/67) (T6.12) |

> **Estado del documento.** Este informe recoge el trabajo del equipo hasta el 26 de diciembre de 2026. Se actualizará al cierre de la entrega.

---
## 1. Propósito

Este informe cumple con el entregable «Informe de distribución del trabajo grupal» del enunciado. Presenta a los integrantes del Grupo 7, sus responsabilidades y el porcentaje de participación de cada uno. La suma de los porcentajes es 100 %. Se respalda con evidencia verificable del repositorio: issues, pull requests, revisiones y commits.
## 2. Integrantes y roles

| Código | Integrante | Usuario de GitHub | Rol |
| :----: | :--------- | :---------------- | :-- |
| I1 | Yulianne Nicole López Elias | @Yuliniclee | Conocimiento |
| I2 | Álvaro Ceballos | @AlvaroCeballos | Datos y marketing |
| I3 | Enner Mendizabal | @ennero | Citas y pipeline |
| I4 | David Barrios | @DavidBarrios45 | Capitán y cliente |
Los componentes y lenguajes se repartieron según el enunciado. Todos programan y revisan pull requests de sus compañeros, y deben poder explicar cualquier parte del sistema.

### Resumen del aporte de cada integrante

- **I1 · Yulianne Nicole López Elias.** Desarrolló la tarjeta de Medicina (Python y Prolog) y la de Soporte al cliente (Go con recuperación sobre el catálogo), con sus pruebas y las preguntas trampa. Desarrolló las reglas de asociación (módulo 12).
- **I2 · Álvaro Ceballos.** Construyó la base de la farmacia con sus permisos por rol, el servidor de Base de datos en Go y el servidor de Marketing en TypeScript. Desarrolló el clasificador de abandono (módulo 11), lo integró al pipeline y sirvió los modelos desde Marketing.
- **I3 · Enner Mendizabal.** Construyó la base de Citas con seguridad por filas, la integración con Google Calendar y el servidor de Citas. Desarrolló la limpieza de datos (módulo 9), el contrato del pipeline y los Dockerfiles de los servidores, y redactó el reporte de limpieza.
- **I4 · David Barrios.** Configuró el repositorio, el tablero, el backlog, la red del grupo, el contrato de autenticación y la integración continua. Desarrolló Robotín (cliente MCP y agente), su despliegue y el análisis de quiebres y pronóstico (módulo 10). Coordina la integración y este informe.
## 3. Criterio de distribución

El reparto se definió en el [plan de distribución](plan_distribucion.md), que estima para cada integrante entre 35 y 47 horas (de 24 % a 26 % del total). Cada uno recibió servidores o cliente en la Fase 1, un módulo en la Fase 2 y tareas transversales. Por ese reparto, y porque los cuatro tienen issues, pull requests propios y revisiones a compañeros, la participación se reconoce en partes iguales.

Las cifras de la sección 6 muestran diferencias por tipo de actividad: unos tienen más commits o pull requests y otros más revisiones o tareas de coordinación. Ninguna por sí sola refleja el esfuerzo.
## 4. Porcentaje de participación

| Código | Integrante | Rol | Participación |
| :----: | :--------- | :-- | :-----------: |
| I1 | Yulianne Nicole López Elias | Conocimiento | **25 %** |
| I2 | Álvaro Ceballos | Datos y marketing | **25 %** |
| I3 | Enner Mendizabal | Citas y pipeline | **25 %** |
| I4 | David Barrios | Capitán y cliente | **25 %** |
| | **Total** | | **100 %** |
## 5. Actividades realizadas por integrante

Estado al 26 de diciembre de 2026.
### 5.1 I1 · Yulianne Nicole López Elias, conocimiento

| Issue | Actividad | Estado |
| :---: | :-------- | :----: |
| [#8](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/8) | Esqueleto del servidor de Medicina con JWT | Cerrado |
| [#9](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/9) | Esqueleto del servidor de Soporte con JWT | Cerrado |
| [#15](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/15) | Adaptar la base de conocimiento de Prolog a la farmacia | Cerrado |
| [#16](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/16) | Indexación RAG del catálogo y las políticas | Cerrado |
| [#25](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/25) | Medicina: tools, resources y prompts | Cerrado |
| [#26](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/26) | Medicina: reglas de seguridad y conexión a Base de datos | Cerrado |
| [#27](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/27) | Medicina: pruebas con cliente MCP real | Cerrado |
| [#28](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/28) | Soporte: tools, resources y prompts | Cerrado |
| [#29](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/29) | Soporte: pruebas con cliente MCP real | Cerrado |
| [#40](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/40) | Módulo 12: reglas de asociación | Cerrado |
| [#41](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/41) | Diez preguntas trampa de Soporte | Cerrado |
| [#48](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/48) | Ajustar enrutamiento y descripciones de Medicina y Soporte | Cerrado |
| [#49](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/49) | Integrar el módulo 12 al pipeline | Cerrado |
| [#56](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/56) | Capturas de MCP Inspector de Medicina y Soporte | Cerrado |
| [#57](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/57) | Manual de usuario | Pendiente |
| [#58](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/58) | Video demostrativo | Pendiente |
| [#59](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/59) | Reporte del módulo 12 | Cerrado |
| [#70](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/70) | Simulacro de defensa y entrega individual · Nicole | Pendiente |

#### Descripción del trabajo cerrado

- **#8, #15 y #25 a #27 · Medicina.** Base de conocimiento de Prolog adaptada a la farmacia, tools, recursos, prompts, reglas de seguridad, conexión con Base de datos y pruebas.
- **#9, #16, #28 y #29 · Soporte.** Indexación del catálogo y las políticas, tools, recursos, prompts y pruebas.
- **#40 y #41 · Reglas y evaluación.** Reglas de asociación (módulo 12) y diez preguntas trampa de Soporte.
- **#48, #49, #56 y #59 · Integración y documentación.** Ajuste de descripciones de Medicina y Soporte, módulo 12 en el pipeline, capturas de MCP Inspector y reporte de las reglas.
### 5.2 I2 · Álvaro Ceballos, datos y marketing

| Issue | Actividad | Estado |
| :---: | :-------- | :----: |
| [#10](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/10) | Base de la farmacia en Docker y `roles.sql` | Cerrado |
| [#11](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/11) | Esqueleto del servidor de Base de datos | Cerrado |
| [#17](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/17) | Marketing: variables por cliente y K-means | Cerrado |
| [#18](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/18) | Pruebas de permisos de la BD en CI | Cerrado |
| [#30](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/30) | Servidor de Base de datos: tools, resources y prompt | Cerrado |
| [#31](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/31) | Servidor de Base de datos: pruebas con cliente MCP real | Cerrado |
| [#32](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/32) | Marketing: tools, resources y prompts | Cerrado |
| [#33](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/33) | Marketing: pruebas con cliente MCP real | Cerrado |
| [#42](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/42) | Módulo 11: clasificador de abandono | Cerrado |
| [#43](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/43) | Integrar los modelos de abandono y reglas en Marketing | Cerrado |
| [#50](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/50) | Verificar los modelos reales en Marketing | Cerrado |
| [#51](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/51) | Integrar el módulo 11 al pipeline | Cerrado |
| [#60](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/60) | Capturas de MCP Inspector de Marketing y Base de datos | Pendiente |
| [#61](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/61) | Reporte del módulo 11 e insumos técnicos de Álvaro | Pendiente |
| [#71](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/71) | Simulacro de defensa y entrega individual | Pendiente |

#### Descripción del trabajo cerrado

- **#10 y #18 · Base de la farmacia.** PostgreSQL en Docker, `roles.sql` y pruebas de permisos en CI.
- **#11, #30 y #31 · Servidor de Base de datos.** Tools, recursos y prompt de solo lectura, con pruebas por cliente MCP.
- **#17, #32 y #33 · Servidor de Marketing.** Variables por cliente, K-means, tools, recursos y prompts, con sus pruebas.
- **#42, #43, #50 y #51 · Abandono y modelos.** Clasificador de abandono, integración de los modelos en Marketing, verificación con modelos reales e integración al pipeline.
### 5.3 I3 · Enner Mendizabal, citas y pipeline

| Issue | Actividad | Estado |
| :---: | :-------- | :----: |
| [#12](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/12) | Base de Citas en Docker y `citas.sql` | Cerrado |
| [#13](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/13) | Configurar Google Calendar | Cerrado |
| [#14](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/14) | Esqueleto del servidor de Citas | Cerrado |
| [#19](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/19) | Módulo de limpieza de datos | Cerrado |
| [#20](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/20) | Pruebas y reporte antes/después de la limpieza | Cerrado |
| [#21](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/21) | Contrato de parámetros del pipeline (`papermill`) | Cerrado |
| [#34](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/34) | Citas: tools, resources y prompts | Cerrado |
| [#35](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/35) | Citas: pruebas con calendario simulado | Cerrado |
| [#36](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/36) | Dockerfiles y Compose de las PCs de servidores | Cerrado |
| [#44](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/44) | Pipeline maestro parametrizado | Cerrado |
| [#52](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/52) | Pipeline completo en menos de 20 minutos | Cerrado |
| [#62](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/62) | Capturas de MCP Inspector de Citas | Cerrado |
| [#63](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/63) | Reporte de limpieza | Cerrado |
| [#64](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/64) | Documentación técnica consolidada | Pendiente |
| [#72](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/72) | Simulacro de defensa y entrega individual | Pendiente |
| [#160](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/160) | Corregir la cancelación de la próxima cita sin ID (e28) | Cerrado |

#### Descripción del trabajo cerrado

- **#12 a #14, #34 y #35 · Citas.** Base de Citas, Google Calendar, servidor con sus tools, recursos y prompts, y pruebas con calendario simulado.
- **#19 a #21 y #63 · Limpieza.** Módulo de limpieza, pruebas, reporte antes y después, y contrato de parámetros del pipeline.
- **#36 y #62 · Despliegue y MCP Inspector.** Dockerfiles y Compose de las computadoras de los servidores, y capturas de Citas en MCP Inspector.
- **#44, #52 y #160 · Pipeline y correcciones.** Pipeline maestro parametrizado, ejecución dentro del tiempo límite y corrección de la cancelación de la próxima cita.
### 5.4 I4 · David Barrios, capitán y cliente

| Issue | Actividad | Estado |
| :---: | :-------- | :----: |
| [#1](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/1) | Configurar el repositorio, colaboradores y protección de ramas | Cerrado |
| [#2](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/2) | Crear etiquetas, milestones, tablero y backlog | Cerrado |
| [#3](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/3) | Esqueleto del repositorio, convenciones y plantilla de PR | Cerrado |
| [#4](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/4) | Red privada del grupo y guía de conexión | Cerrado |
| [#5](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/5) | Contrato de autenticación JWT y puertos | Cerrado |
| [#6](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/6) | Configuración inicial de `roles.yaml` y `servers.yaml` | Cerrado |
| [#7](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/7) | Flujo base de GitHub Actions y flujos de ramas | Cerrado |
| [#22](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/22) | Robotín: inicio de sesión y firma del JWT | Cerrado |
| [#23](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/23) | Robotín: agente, descubrimiento dinámico y filtro por rol | Cerrado |
| [#24](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/24) | Robotín: trazas, recursos, prompts, confirmación y bitácora | Cerrado |
| [#37](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/37) | Robotín conectado a los 5 servidores | Cerrado |
| [#38](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/38) | Robotín: Dockerfile, Compose y `.env.example` global | Cerrado |
| [#39](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/39) | CI maestro con pruebas de los 5 servidores | Cerrado |
| [#45](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/45) | Módulo 10: quiebres explicados | Cerrado |
| [#46](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/46) | Módulo 10: pronóstico y decisiones | Cerrado |
| [#47](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/47) | Módulo 8: evaluación del agente | Cerrado |
| [#53](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/53) | Integrar el módulo 10 al pipeline | Cerrado |
| [#54](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/54) | Ensayo completo con base de datos alterna | Pendiente |
| [#55](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/55) | Ensayo distribuido en las 4 PCs, con caída de un servidor | Pendiente |
| [#65](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/65) | Diagrama de secuencia y reportes del módulo 10 | Cerrado |
| [#66](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/66) | Reporte de evaluación del agente | Cerrado |
| [#67](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/67) | Informe de distribución del trabajo grupal | Pendiente |
| [#68](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/68) | Verificación final del CI y del historial | Pendiente |
| [#69](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/69) | Release `develop` → `main` y etiqueta | Pendiente |
| [#73](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/73) | Simulacro de defensa y entrega individual | Pendiente |
| [#74](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/74) | Verificación de la entrega y cierre del tablero | Pendiente |

#### Descripción del trabajo cerrado

- **#1 a #3 · Repositorio y gestión.** Repositorio con ramas protegidas, etiquetas, milestones, tablero, backlog, convenciones y plantilla de pull request.
- **#4 a #6 · Red y contratos.** Guía de la red privada, contrato del token JWT y puertos, y configuración inicial de `roles.yaml` y `servers.yaml`.
- **#7, #38 y #39 · Integración continua y despliegue.** Flujos de GitHub Actions para los cinco servidores, y Dockerfile, Compose y `.env.example` de Robotín.
- **#22 a #24 · Robotín.** Inicio de sesión, firma del token, agente, descubrimiento de capacidades, filtro por rol, trazas, recursos, prompts, confirmación y bitácora.
- **#45 y #46 · Módulo 10.** Detección y explicación de quiebres, pronóstico con validación temporal y decisiones de compra y precio.
- **#37, #47, #53, #65 y #66 · Integración, evaluación y reportes.** Robotín conectado a los cinco servidores, evaluación del agente, módulo 10 en el pipeline, diagrama de secuencia y reportes.
## 6. Evidencias

| Evidencia | Ubicación |
| :-------- | :-------- |
| Issues, responsables y milestones | [Issues del repositorio](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues?q=is%3Aissue) |
| Pull requests y revisiones | [Pull requests](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pulls?q=is%3Apr) |
| Commits por autor | [Historial de `develop`](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/commits/develop) |
| Tablero | [Proyecto del grupo](https://github.com/users/DavidBarrios45/projects/2) |
| Reparto de tareas y calendario | [`plan_distribucion.md`](plan_distribucion.md) |
### Resumen de evidencias por integrante

| Integrante | Issues asignados | Issues cerrados | Pull requests integrados (autor) | Pull requests de otros aprobados | Commits en `develop` |
| :--------- | :---: | :---: | :---: | :---: | :---: |
| I1 · Yulianne Nicole López Elias | 18 (24 %) | 15 (25 %) | 16 (20 %) | 10 (12 %) | 53 (30 %) |
| I2 · Álvaro Ceballos | 15 (20 %) | 12 (20 %) | 13 (16 %) | 12 (15 %) | 26 (15 %) |
| I3 · Enner Mendizabal | 16 (21 %) | 14 (23 %) | 28 (34 %) | 28 (34 %) | 50 (28 %) |
| I4 · David Barrios | 26 (35 %) | 19 (32 %) | 25 (30 %) | 32 (39 %) | 47 (27 %) |
| **Total** | 75 | 60 | 82 | 82 | 176 |
Los commits no incluyen los de integración (merge).

- **I1 · Yulianne Nicole López Elias.** Autoría: [#112](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/112), [#118](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/118), [#122](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/122), [#126](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/126), [#127](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/127), [#128](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/128), [#130](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/130), [#133](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/133), [#134](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/134), [#138](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/138), [#139](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/139), [#155](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/155), [#166](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/166), [#167](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/167), [#168](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/168), [#169](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/169). Aprobaciones: [#116](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/116), [#117](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/117), [#119](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/119), [#120](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/120), [#129](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/129), [#131](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/131), [#132](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/132), [#135](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/135), [#145](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/145), [#164](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/164).
- **I2 · Álvaro Ceballos.** Autoría: [#116](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/116), [#117](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/117), [#121](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/121), [#124](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/124), [#129](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/129), [#131](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/131), [#132](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/132), [#135](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/135), [#144](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/144), [#145](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/145), [#146](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/146), [#147](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/147), [#164](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/164). Aprobaciones: [#112](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/112), [#118](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/118), [#126](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/126), [#127](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/127), [#128](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/128), [#130](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/130), [#133](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/133), [#134](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/134), [#138](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/138), [#139](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/139), [#166](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/166), [#169](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/169).
- **I3 · Enner Mendizabal.** Autoría: [#78](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/78), [#79](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/79), [#94](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/94), [#95](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/95), [#96](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/96), [#97](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/97), [#98](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/98), [#99](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/99), [#100](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/100), [#101](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/101), [#102](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/102), [#103](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/103), [#104](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/104), [#105](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/105), [#106](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/106), [#107](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/107), [#114](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/114), [#119](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/119), [#120](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/120), [#140](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/140), [#141](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/141), [#142](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/142), [#143](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/143), [#148](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/148), [#149](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/149), [#150](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/150), [#151](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/151), [#161](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/161). Aprobaciones: [#76](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/76), [#77](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/77), [#93](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/93), [#108](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/108), [#109](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/109), [#110](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/110), [#111](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/111), [#113](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/113), [#115](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/115), [#122](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/122), [#123](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/123), [#125](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/125), [#136](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/136), [#137](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/137), [#152](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/152), [#153](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/153), [#154](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/154), [#156](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/156), [#157](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/157), [#158](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/158), [#159](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/159), [#162](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/162), [#163](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/163), [#165](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/165), [#167](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/167), [#168](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/168), [#169](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/169), [#170](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/170).
- **I4 · David Barrios.** Autoría: [#75](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/75), [#76](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/76), [#77](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/77), [#93](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/93), [#108](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/108), [#109](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/109), [#110](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/110), [#111](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/111), [#113](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/113), [#115](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/115), [#123](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/123), [#125](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/125), [#136](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/136), [#137](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/137), [#152](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/152), [#153](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/153), [#154](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/154), [#156](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/156), [#157](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/157), [#158](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/158), [#159](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/159), [#162](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/162), [#163](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/163), [#165](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/165), [#170](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/170). Aprobaciones: [#78](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/78), [#79](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/79), [#94](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/94), [#95](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/95), [#96](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/96), [#97](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/97), [#98](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/98), [#99](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/99), [#100](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/100), [#101](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/101), [#102](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/102), [#103](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/103), [#104](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/104), [#105](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/105), [#106](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/106), [#107](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/107), [#114](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/114), [#121](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/121), [#124](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/124), [#140](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/140), [#141](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/141), [#142](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/142), [#143](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/143), [#144](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/144), [#146](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/146), [#147](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/147), [#148](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/148), [#149](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/149), [#150](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/150), [#151](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/151), [#155](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/155), [#161](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/pull/161).
Datos tomados de GitHub el 26 de diciembre de 2026.
## 7. Observaciones finales

- Al 26 de diciembre hay 60 de 75 issues cerrados. Los pendientes corresponden sobre todo a documentación, ensayos y cierre.
- El trabajo se integró en `develop` mediante pull requests aprobados por un integrante distinto del autor, con GitHub Actions. La excepción es el #75, el esqueleto inicial del repositorio, que Enner integró sin una aprobación registrada.
- Cada servidor MCP se ejecuta en la computadora de su responsable y Robotín se conecta a ellos por la red privada del grupo.
## 8. Declaración del capitán

Como capitán del Grupo 7, declaro que la distribución de actividades y los porcentajes de este informe corresponden al trabajo realizado por los cuatro integrantes y que pueden verificarse en las evidencias de la sección 6.

**David Barrios** · Capitán, Grupo 7 · 26 de diciembre de 2026
