# Proyecto 2 · Robotín: Asistente inteligente de farmacia con tarjetas MCP y analítica de ventas

- **Universidad:** Universidad de San Carlos de Guatemala · Facultad de Ingeniería · Ingeniería en Ciencias y Sistemas
- **Curso:** Inteligencia Artificial 1
- **Ponderación:** 40 pts · **Tiempo estimado:** 50 hrs
- **Fuente oficial:** [PR2_enunciado.pdf](./PR2_enunciado.pdf)

---

## 1. Marco formativo

### 1.1. Valor

| Nombre del valor | ¿Cómo se aplica en tu laboratorio? |
|---|---|
| Integridad y responsabilidad en el uso de datos e inteligencia artificial | Los estudiantes construirán un asistente que consulta y modifica datos reales de una farmacia: precios, inventario, clientes, ventas y citas. Deberán garantizar que cada usuario vea y cambie solo lo que su rol le permite, aplicando los permisos en la base de datos y en el código de los servidores, no en las instrucciones del modelo; que el asistente no invente un precio ni una dosis y diga «no lo sé» cuando no tiene la información; y que cada decisión de compra o de precio se apoye en evidencia que puedan explicar. La integridad se aplica también al análisis: reportar las métricas reales del modelo, aunque no sean buenas, y no ocultar los datos que se descartaron al limpiar. |

### 1.2. Competencias

| Tipo de competencia | Descripción |
|---|---|
| Competencia general del curso | Aplica principios básicos de ingeniería, ciencias de la computación y sistemas de información y comunicación en la formulación y resolución adecuada de problemas complejos. |
| Competencia específica del curso | Diseña e integra agentes inteligentes basados en modelos de lenguaje que actúan sobre su entorno mediante herramientas expuestas con el Model Context Protocol en distintos lenguajes de programación, combinando razonamiento simbólico, recuperación de información, aprendizaje supervisado (regresión y clasificación) y no supervisado (clustering y reglas de asociación), con control de acceso, validación de datos y evaluación cuantitativa de resultados. |

### 1.3. Objetivo SMART

| SMART | Definición | Objetivo redactado |
|---|---|---|
| **Específico (¿Qué?)** | El objetivo es concreto y tangible. | Los estudiantes serán capaces de diseñar e implementar Robotín, el asistente inteligente de una cadena de farmacias, en dos fases. En la Fase 1 construirán una aplicación web con inicio de sesión por rol y un agente de LangChain/LangGraph que elige entre cinco tarjetas implementadas como servidores MCP: Medicina (el sistema experto en Prolog del Proyecto 1), Soporte al cliente (RAG), Marketing (clustering y modelos de aprendizaje automático), Base de datos (PostgreSQL) y Citas (Google Calendar), escritas en Python, Go y TypeScript; cada servidor corre en la computadora del integrante que lo programa y Robotín se conecta a todos por Streamable HTTP. En la Fase 2 construirán en notebooks modelos de aprendizaje automático y un análisis de inteligencia de negocios que explican los cambios en las ventas, pronostican la demanda, predicen qué clientes van a dejar de comprar y descubren qué productos se compran juntos, para decidir compras, precios, campañas y combos. |
| **Medible (¿Cuánto?)** | El objetivo tiene una medida objetiva de éxito. | Robotín deberá elegir la herramienta correcta en al menos el 85 % de las preguntas de evaluación, no inventar ningún precio en 10 preguntas trampa, negar el 100 % de los accesos no permitidos por rol y no mostrar ni cancelar ninguna cita ajena. Cada servidor deberá responder en MCP Inspector. El pronóstico de ventas deberá superar en MAE a una línea base ingenua con al menos dos modelos de regresión comparados; el clasificador de abandono deberá alcanzar un ROC-AUC de al menos 0.65 y superar en F1 a su línea base; y el recomendador deberá superar a la línea base de productos más vendidos. Todo deberá funcionar en la calificación contra datos nuevos entregados ese día, y cada integrante defenderá el proyecto de forma individual. |
| **Alcanzable (¿Cómo?)** | El objetivo debe ser posible con los recursos disponibles. | El proyecto se desarrollará con los SDK oficiales de MCP de Python, Go y TypeScript, SWI-Prolog, PostgreSQL, LangChain/LangGraph, scikit-learn, mlxtend, pandas, Streamlit o Gradio, la API de Google Calendar y un modelo de lenguaje gratuito (local en Ollama o la capa gratuita de Groq o Gemini), en la computadora del estudiante y sin servicios de pago. |
| **Realista (¿Para qué?)** | El objetivo contribuye a metas más amplias. | El proyecto reproduce un caso real de la industria: un asistente que da a cada empleado y cliente acceso controlado a la información y a acciones como agendar una cita, integrado con servicios escritos en distintos lenguajes, y un área de análisis que convierte el historial de ventas en decisiones. Integra en un solo producto lo visto en el curso: lógica, agentes, recuperación de información, aprendizaje automático y manejo de datos. |
| **A Tiempo (¿Cuándo?)** | El objetivo tiene fecha límite y cronograma de hitos. | Las dos fases deberán completarse en un plazo máximo de dos semanas (del 14 al 27 de diciembre de 2026, con entrega en UEDI ese día a las 23:59), con entregas progresivas de las tarjetas, el agente con roles, la limpieza de datos, el análisis de ventas y la documentación, y se calificarán de forma virtual el 28 y 29 de diciembre de 2026. |

---

## 2. Resumen Ejecutivo

Robotín es el asistente inteligente de una cadena de farmacias. Un cliente le pregunta el precio de un antigripal o le pide una cita para vacunarse; un farmacéutico le describe los síntomas de un paciente y le pide un medicamento que haya en existencia; el gerente le pide los segmentos de clientes para la campaña de enero. Robotín decide solo qué habilidad usar, muestra qué herramienta usó y responde únicamente con la información que el rol del usuario tiene permitido ver.

El proyecto tiene dos fases con entregables, criterios y puntos separados:

| Fase | Qué se construye | Peso en la nota |
|---|---|:-:|
| **Fase 1 · Robotín** | Aplicación con inicio de sesión por rol y un agente que usa cinco tarjetas, cada una un servidor MCP independiente: Medicina (Python + Prolog), Soporte al cliente (Go + RAG), Marketing (TypeScript + K-means y modelos de la Fase 2), Base de datos (Go + PostgreSQL) y Citas (Python + Google Calendar). Cada servidor corre en la computadora de su responsable, Robotín se conecta a todos por Streamable HTTP y cada uno se prueba con MCP Inspector. | 35 % |
| **Fase 2 · Aprendizaje automático e inteligencia de negocios** | Limpieza de datos y notebooks con un pipeline parametrizado que explica los quiebres de las ventas cruzando varias tablas, pronostica la demanda con modelos de regresión, clasifica a los clientes en riesgo de abandono y descubre con reglas de asociación qué productos se compran juntos. Propone compras, precios, campañas de retención y combos. Los modelos se entrenan fuera de Robotín y la tarjeta de Marketing los sirve por MCP. | 45 % |
| **Habilidades** | Documentación, trabajo en GitHub y defensa oral individual. | 20 % |

Las dos fases comparten la base de datos de la farmacia y se entregan el mismo día, pero se desarrollan y se califican por separado: si una no funciona, la otra se califica igual. Las tools de Marketing que usan los modelos de la Fase 2 se califican en la Fase 2. Los permisos se aplican en la base de datos, en el código de los servidores y en qué tarjetas carga Robotín para cada rol, nunca solo en el prompt.

El proyecto se califica **en vivo, con una base de datos y conjuntos de datos nuevos entregados el día de la calificación**. Un sistema que solo funciona con los datos de práctica no aprueba.

---

## 3. Enunciado del Proyecto

El proyecto Robotín tiene como finalidad desarrollar, para una cadena de farmacias, un asistente inteligente formado por una aplicación cliente con un agente de lenguaje y cinco tarjetas de habilidad expuestas por MCP (Fase 1), y modelos de aprendizaje automático y un análisis de inteligencia de negocios que se construyen aparte, en notebooks, sobre la misma base de datos (Fase 2). Los modelos de la Fase 2 se guardan como artefactos y la tarjeta de Marketing los pone a disposición de Robotín.

El tutor entrega la base de datos de la farmacia en PostgreSQL y archivos CSV con el catálogo, los clientes y el historial de ventas. Durante el desarrollo, los datos de práctica vienen sucios a propósito; el grupo debe limpiarlos con código. En la calificación se entregan datos nuevos y limpios, con la misma estructura pero con otros productos, clientes, fechas y cambios de comportamiento.

> **Nota:** El sistema tiene fines exclusivamente académicos. La tarjeta de Medicina puede basarse en información médica general, pero no sustituye el criterio de un profesional de la salud y no debe usarse con pacientes reales. Los datos de la farmacia son ficticios.

### 3.1 Descripción del problema a resolver

Una cadena de farmacias tiene la información repartida: los precios y presentaciones están en el catálogo, el inventario en otra tabla, las ventas en un sistema de punto de venta, las citas de servicios en un calendario y el conocimiento para recomendar un medicamento en la cabeza del farmacéutico. Cada persona necesita una parte distinta:

- El **cliente** quiere saber si hay un producto, cuánto cuesta y cuándo puede ir a vacunarse.
- El **farmacéutico** necesita recomendar un medicamento seguro que haya en existencia.
- El **gerente** necesita saber a quién dirigir una campaña y cuánto comprar para el próximo mes.

El reto es triple:
1. Darle al modelo herramientas confiables mediante MCP y que elija bien cuál usar (**Fase 1**).
2. Controlar el acceso de verdad: que un cliente no pueda ver las ventas ni las citas de otra persona aunque se lo pida al modelo con insistencia (**Fase 1**).
3. Convertir el historial de ventas en decisiones con aprendizaje automático: entender por qué cambió la demanda antes de pronosticarla (un pico causado por un brote de gripe en una región no es una tendencia), anticipar qué clientes van a dejar de comprar y descubrir qué productos se compran juntos (**Fase 2**).

### 3.2 Alcance del proyecto

#### Arquitectura, lenguajes y responsables

Los grupos son de 4 integrantes. Los lenguajes y el reparto de los servidores son obligatorios:

| Componente | Lenguaje | SDK y bibliotecas | Responsable | Roles que lo usan |
|---|---|---|---|---|
| **Servidor 1 · Medicina** | Python + SWI-Prolog | SDK de MCP para Python; `janus` (interfaz Python–Prolog de SWI-Prolog) | Integrante 1 | Farmacéutico, gerente |
| **Servidor 2 · Soporte al cliente** | Go | SDK oficial de MCP para Go; embeddings de Ollama; índice vectorial local en archivos (p. ej., `chromem-go`) | Integrante 1 | Los tres |
| **Servidor 3 · Marketing** | TypeScript (Node.js) | SDK de MCP para TypeScript; `ml-kmeans`; `onnxruntime-node` para el modelo de abandono | Integrante 2 | Gerente (`productos_relacionados`: los tres) |
| **Servidor 4 · Base de datos** | Go | SDK oficial de MCP para Go; `pgx` | Integrante 2 | Los tres |
| **Servidor 5 · Citas** | Python | SDK de MCP para Python; cliente de la API de Google Calendar; `psycopg` | Integrante 3 | Los tres |
| **Robotín (cliente MCP)** | Python | LangChain/LangGraph, `langchain-mcp-adapters`, Streamlit o Gradio | Integrante 4 | Los tres |
| **Base de la farmacia** | SQL (PostgreSQL) | `roles.sql`: usuarios por rol, vistas, `GRANT` y `REVOKE`. Corre en la PC del integrante 2 | Integrante 2 | — |
| **Base de Citas** | SQL (PostgreSQL) | `citas.sql`: servicios, horarios y citas con seguridad por filas. Corre en la PC del integrante 3 | Integrante 3 | — |
| **Fase 2** | Python | Jupyter, `pandas`, `scikit-learn`, `statsmodels`, `mlxtend`, `papermill`, `skl2onnx` | Los cuatro | Fuera de Robotín |

Como Marketing está en TypeScript y los modelos se entrenan en Python, el modelo de abandono se exporta a ONNX (`skl2onnx`) y Marketing lo ejecuta con `onnxruntime-node`; las reglas de asociación se exportan a JSON. La segmentación con K-means la calcula Marketing en TypeScript. Cada tarjeta es un proceso independiente que Robotín descubre por MCP; Robotín no puede importar funciones de las tarjetas ni tener sus datos programados en su código.

#### Datos que entrega el tutor

| Tabla | Contenido | La usa |
|---|---|---|
| `laboratorio` | Fabricantes, con el nombre normalizado y si es de marca o de genéricos. | Fases 1 y 2 |
| `producto` | Nombre comercial, principio activo, laboratorio, presentación, categoría, precio de venta, costo y si requiere receta. | Fases 1 y 2 |
| `sucursal` | Nombre, región, fecha de apertura y estado. | Fases 1 y 2 |
| `inventario` | Existencias por producto y sucursal a lo largo del tiempo. | Fases 1 y 2 |
| `cliente` | Datos demográficos, correo y afiliación al programa de lealtad, sin información sensible real. | Fases 1 y 2 |
| `venta` y `detalle_venta` | Cada transacción con fecha, sucursal, cliente (si se identificó), productos, cantidades, precio y descuento. | Fases 1 y 2 |
| `evento_sucursal` | Cambios en una sucursal: apertura, cierre temporal, remodelación o cambio de horario, con fechas. | Fase 2 |
| `abastecimiento` | Pedidos y entregas de cada laboratorio, incluidos los pedidos no surtidos. | Fase 2 |
| `promocion` | Promociones por producto o categoría, con fechas, sucursales y descuento. | Fase 2 |
| `reporte_epidemiologico` | Casos semanales de infecciones respiratorias por región. | Fase 2 |
| `enfermedad` y `producto_enfermedad` | Enfermedades comunes y ficticias del universo Marvel con sus síntomas y gravedad, y qué productos se indican para cada una. | Fase 1 |
| `usuario_app` | Cuentas de Robotín: usuario, contraseña con hash `bcrypt`, rol y, según el rol, el cliente o la sucursal. | Fase 1 |

Los datos de práctica contienen errores intencionales: valores nulos, filas duplicadas, fechas escritas en formatos distintos, valores atípicos imposibles (cantidades negativas, precios de cero o cien veces el normal) y nombres de laboratorio inconsistentes (p. ej., `Bayer`, `BAYER S.A.` y `bayer `). Los datos de calificación son nuevos y limpios, con la misma estructura, pero con otros productos, clientes, regiones y cambios de comportamiento en fechas distintas. Un sistema que tenga valores, fechas o nombres de los datos de práctica escritos en el código no funcionará en la calificación.

---

#### FASE 1 · Robotín: asistente con tarjetas MCP

La Fase 1 vale el **35 %** de la nota. Su resultado es Robotín funcionando con los tres roles y las cinco tarjetas, cada tarjeta corriendo en la computadora de su responsable y probada con MCP Inspector.

##### Despliegue: un servidor en cada computadora

- **Transporte:** Todos los servidores usan **Streamable HTTP**, con un endpoint `/mcp` en un puerto fijo. `stdio` no se permite.
- **Red del grupo:** Las cuatro computadoras se conectan con una red privada gratuita (se recomienda Tailscale) o con un túnel HTTPS (p. ej., Cloudflare Tunnel). Las direcciones van en `servers.yaml`, nunca en el código.
- **Autenticación:** En cada solicitud Robotín envía `Authorization: Bearer <jwt>` firmado (`HS256` con secreto compartido `JWT_SECRET`), con el rol, identificador del usuario y expiración de pocos minutos. Cada servidor rechaza con `401` sin token o con token inválido, y valida `Origin`. El modelo de lenguaje nunca ve ni genera el token.
- **Dos bases de datos:** La base de la farmacia corre en la PC del integrante 2; la base de Citas corre en la PC del integrante 3. Ambas son PostgreSQL en Docker.
- **Datos de la farmacia por MCP:** Medicina, Soporte y Marketing no tienen base propia. Medicina y Marketing consultan al servidor de Base de datos por MCP usando tokens de servicio (`farmaceutico` y `gerente`). Robotín solo lee directamente `usuario_app` para el inicio de sesión con `robotin_auth`.
- **Tolerancia a fallos:** Robotín muestra el estado de cada servidor (en línea o caído) y sigue funcionando con los demás si uno se cae.

##### Inicio de sesión y control de acceso

| Rol | Tarjetas que carga Robotín | Qué puede ver o hacer |
|---|---|---|
| **Cliente** | Soporte al cliente, Base de datos (`robotin_cliente`), Citas y Marketing (solo `productos_relacionados`) | Catálogo público: producto, presentación, precio de venta y disponibilidad (sí/no). Agenda, consulta y cancela sus propias citas, y recibe productos relacionados sin receta. No ve costos, existencias exactas, otros clientes, ventas ni citas ajenas. |
| **Farmacéutico** | Medicina, Soporte al cliente, Base de datos (`robotin_farmaceutico`), Citas y Marketing (solo `productos_relacionados`) | Catálogo completo, medicamentos e inventario por sucursal. Agenda citas para un cliente, ve la agenda de su sucursal y registra asistencia. No ve ventas ni datos de clientes. |
| **Gerente** | Las cinco tarjetas (Base de datos con `robotin_gerente`) | Todo, en modo de solo lectura, incluida la agenda de citas de todas las sucursales. |

Resumen de capacidades MCP por rol:

| Tarjeta | Cliente | Farmacéutico | Gerente |
|---|---|---|---|
| **Medicina** | — | 5 tools, 3 resources, 2 prompts | 5 tools, 3 resources, 2 prompts |
| **Soporte al cliente** | 3 tools, 3 resources, 2 prompts | 3 tools, 3 resources, 2 prompts | 4 tools (incluye `reindexar_catalogo`), 3 resources, 2 prompts |
| **Marketing** | 1 tool (`productos_relacionados`) | 1 tool (`productos_relacionados`) | 8 tools, 5 resources, 3 prompts |
| **Base de datos** | 3 tools, 2 resources, 1 prompt (`robotin_cliente`) | 3 tools, 2 resources, 1 prompt (`robotin_farmaceutico`) | 4 tools, 2 resources, 1 prompt (`robotin_gerente`) |
| **Citas** | 5 tools, 2 resources, 1 prompt | 6 tools, 3 resources, 2 prompts | 3 tools, 3 resources, 1 prompt |

Los permisos se aplican en **tres capas** y nunca solo en el prompt:
1. **Capa 1 · Robotín:** Conecta solo los servidores del rol y entrega al modelo solo las tools permitidas en `roles.yaml`. Envía el JWT por transporte.
2. **Capa 2 · Servidores MCP:** Validan el JWT y extraen `rol`, `user_id`, `cliente_id` y `sucursal_id` del token, nunca de argumentos del modelo. Sin token válido responden `401`.
3. **Capa 3 · Bases de datos:** Usuarios de PostgreSQL por rol sobre vistas con `GRANT SELECT`/`REVOKE` (`roles.sql`), y Row-Level Security + `EXCLUDE USING gist` en `citas.sql`. Ningún usuario de Robotín es dueño de tablas ni superusuario.

##### Módulo 1 · Robotín (cliente MCP y agente) · Python (Integrante 4)

- Python con Streamlit o Gradio, agente LangChain/LangGraph y `langchain-mcp-adapters` (`MultiServerMCPClient`).
- LLM gratuito configurable sin editar código (Ollama local o capa gratuita de Groq/Gemini).
- Conversación multiturno, selección autónoma y encadenamiento de herramientas, panel de trazas (tarjeta, tool, argumentos, respuesta, tiempo), bitácora con fecha/hora, tolerancia a fallos y respuesta «no puedo ayudar» fuera de alcance o permisos.
- Capacidades MCP como cliente: descubrimiento dinámico (`tools/list`, `resources/list`, plantillas, `prompts/list`), filtro por rol (`roles.yaml`), identidad JWT, prefijo por colisión de nombres, confirmación explícita antes de tools que modifican datos (✎), panel de recursos con formulario para plantillas y menú de prompts con formulario.

##### Módulo 2 · Tarjeta de Medicina · Python + SWI-Prolog (Integrante 1)

- Lógica de diagnóstico, contraindicaciones y signos de alarma en Prolog (`.pl`) consultada vía `janus`. Existencias vía MCP al servidor de Base de datos con token de servicio `farmaceutico`.
- **Tools (5):** `diagnosticar`, `recomendar_medicamento`, `verificar_interacciones`, `revisar_existencias`, `sugerir_alternativa`.
- **Resources (3):** `medicina://enfermedades`, `medicina://medicamentos/{principio_activo}` (plantilla), `medicina://signos-alarma`.
- **Prompts (2):** `consulta_paciente(sintomas, edad, sucursal)`, `revisar_tratamiento(medicamentos_actuales)`.
- Encadenamiento de al menos 3 tools en una consulta y reglas de seguridad en Prolog/servidor (0 medicamentos contraindicados, referencia ante signos de alarma, sin dosis inventadas, rechazo de entradas fuera de rango).

##### Módulo 3 · Tarjeta de Soporte al cliente (RAG) · Go (Integrante 1)

- Go con SDK oficial MCP, embeddings en Ollama (p. ej. `nomic-embed-text`) e índice vectorial local en archivos (p. ej. `chromem-go`). No se conecta a ninguna BD.
- Cita obligatoria de fuente (documento y fila o sección), umbral de similitud justificado, precios solo del catálogo («no lo sé» / `encontrado = falso` si no existe) y reindexación por CLI y por tool.
- **Tools (4 obligatorias + 1 opcional):** `buscar_producto`, `consultar_precio`, `consultar_politica`, `reindexar_catalogo` (✎), `buscar_en_internet` (opcional).
- **Resources (3):** `soporte://indice`, `soporte://documentos`, `soporte://documentos/{id}` (plantilla).
- **Prompts (2):** `atencion_cliente(pregunta)`, `comparar_productos(producto_a, producto_b)`.
- Conjunto de al menos **10 preguntas trampa** (0 precios inventados).

##### Módulo 4 · Tarjeta de Marketing · TypeScript (Integrante 2)

- TypeScript con SDK oficial MCP, `ml-kmeans` y `onnxruntime-node`. Obtiene datos vía MCP de Base de datos con token de servicio `gerente`. Carga al iniciar los artefactos más recientes de `models/` (sin reentrenar en tools), indicando versión y fecha de corte.
- **Tools (8):** `evaluar_k`, `segmentar_clientes` (variables escaladas, `k` nunca fijo), `describir_segmento`, `segmento_de_cliente`, `riesgo_abandono`, `clientes_en_riesgo`, `productos_relacionados` (disponible para los 3 roles; para cliente excluye receta y sin disponibilidad), `proponer_campana`.
- **Resources (5):** `marketing://variables`, `marketing://segmentacion/actual`, `marketing://segmentos/{id}` (plantilla), `marketing://modelos/abandono`, `marketing://reglas-asociacion`.
- **Prompts (3):** `plan_de_campanas(mes)`, `explicar_segmentacion()`, `plan_de_retencion(segmento_id: opcional)`.

##### Módulo 5 · Tarjeta de Base de datos · Go (Integrante 2)

- Go con SDK oficial MCP y `pgx`. Pools separados por usuario de BD (`robotin_cliente`, `robotin_farmaceutico`, `robotin_gerente`) según el JWT.
- Solo una sentencia `SELECT` en transacción de solo lectura, timeout (p. ej. 5 s) y límite de filas (p. ej. 500). Errores claros sin exponer cadena de conexión.
- **Tools (4):** `listar_vistas()`, `describir_vista(nombre)`, `consultar(sql, limite=100)`, `explicar_consulta(sql)` (solo gerente, `EXPLAIN` sin `ANALYZE`).
- **Resources (2):** `bd://vistas`, `bd://vistas/{nombre}` (plantilla).
- **Prompt (1):** `pregunta_a_sql(pregunta)`.

##### Módulo 6 · Tarjeta de Citas (Google Calendar) · Python (Integrante 3)

- Python con SDK oficial MCP, API de Google Calendar y `psycopg`. Corre en la PC del integrante 3, única que guarda credenciales de Google.
- **Base de Citas (PostgreSQL propia):** tablas `servicio`, `horario_atencion` y `cita` (sin llave foránea a farmacia). Restricción `EXCLUDE USING gist` con `btree_gist` sobre sucursal y rango de tiempo para citas activas. Usuario `robotin_citas` + RLS usando `SET LOCAL` por transacción (cliente: solo sus citas; farmacéutico: solo su sucursal; gerente: todas en solo lectura).
- **Google Calendar:** al menos 2 calendarios por sucursal en `America/Guatemala` mediante cuenta de servicio (recomendado) u OAuth, guardando `cita_id` en propiedades privadas del evento.
- **Transacción atómica:** inserta en PostgreSQL y crea el evento en Google; si Google falla, `ROLLBACK`. `mis_citas` lee de PostgreSQL con RLS.
- **Validaciones:** rechazar fechas pasadas, horarios fuera de atención, servicios o sucursales inexistentes y cancelaciones fuera del plazo de la política. Rol, `cliente_id` y `sucursal_id` salen exclusivamente del JWT.
- **Capacidades MCP:**
  - **Tools (7):** `listar_servicios()`, `consultar_disponibilidad(servicio, sucursal, fecha)`, `agendar_cita(servicio, sucursal, inicio, cliente_id: solo farmacéutico)` (✎), `mis_citas()` (solo cliente), `cancelar_cita(cita_id)` (✎), `agenda_sucursal(sucursal, fecha)` (farmacéutico, gerente), `registrar_asistencia(cita_id, asistio)` (✎, solo farmacéutico).
  - **Resources (3):** `citas://servicios`, `citas://politica-cancelacion`, `citas://agenda/{sucursal}/{fecha}` (plantilla).
  - **Prompts (2):** `agendar_guiado(servicio)`, `resumen_agenda(sucursal, fecha)`.

##### Módulo 7 · Pruebas con MCP Inspector

- Conectar cada servidor por Streamable HTTP con token válido en MCP Inspector, listar todas sus capacidades, ejecutar una tool válida y una inválida, leer un resource, obtener un prompt y documentar captura + comando.

##### Módulo 8 · Evaluación del agente (Integrante 4)

- Script y conjunto local: ≥ 35 preguntas de enrutamiento (6 por tarjeta, 3 sin herramienta, 2 por rol no permitidas), 10 preguntas trampa de Soporte, ≥ 5 intentos de acceso indebido a citas (con prompt injection) y análisis de fallos.

---

#### FASE 2 · Aprendizaje automático e inteligencia de negocios

La Fase 2 vale el **45 %** de la nota. Se desarrolla en Python, fuera de Robotín.

##### Módulo 9 · Limpieza de datos (Integrante 3)

- Módulo de Python reutilizable (no celdas sueltas) que trata nulos (justificando imputar vs. eliminar), duplicados exactos y lógicos, unificación/validación de fechas, atípicos con regla explícita y normalización de nombres de laboratorio y producto.
- Reporte antes y después (filas, nulos, duplicados, fechas corregidas, atípicos y nombres unificados) y pruebas automatizadas en `pytest` para cada regla. Debe correr sobre datos limpios nuevos sin fallar ni alterar datos válidos.

##### Módulo 10 · Análisis de quiebres, pronóstico y decisiones (Integrante 4)

- Detección de quiebres con método explícito y explicación de todos los quiebres (brote de gripe por región, desabasto de laboratorio, promoción, cambio en sucursal) mediante `JOIN` de 2+ tablas, con periodo y efecto en unidades y dinero.
- Ingeniería de variables derivada y pronóstico a 4 semanas comparando ≥ 2 modelos de regresión contra una línea base ingenua, con **validación estrictamente temporal**, reportando MAE y RMSE.
- Tabla de compras (producto y sucursal, existencias y stock de seguridad) y ≥ 3 decisiones de precio/promoción justificadas.
- **Pipeline parametrizado (Integrante 3):** un solo comando cambiando solo configuración (`DB_URL`, fechas de corte, `MODELO_REGRESION`, etc.), ejecutando contra la base del tutor en ≤ 20 minutos de preparación.

##### Módulo 11 · Clasificación: clientes en riesgo de abandono (Integrante 2)

- Horizonte 60 días sin compra tras fecha de corte. Etiqueta y variables construidas estrictamente sin fuga de información, validación temporal, ≥ 3 clasificadores comparados contra línea base, tratamiento de desbalance, metrics (Precision, Recall, F1, ROC-AUC, matriz de confusión), umbral elegido por criterio de negocio/costo, interpretación de variables y lista de clientes en riesgo por segmento con campaña de retención.
- Exportado a `models/abandono/modelo.onnx` (`skl2onnx`) y `metrics.json`.

##### Módulo 12 · Reglas de asociación: productos que se compran juntos (Integrante 1)

- Canastas por venta (nivel justificado), Apriori o FP-Growth con soporte y confianza mínimos parametrizados, descartando `lift <= 1`.
- Evaluación temporal de tasa de acierto top-5 vs. más vendidos, reglas de negocio (0 productos con receta o sin disponibilidad al cliente), ≥ 3 combos/cambios de acomodo justificados y explicación de al menos una regla sorprendente.
- Exportado a `models/reglas/reglas.json` y `metrics.json`.

---

#### Elementos comunes a las dos fases

##### Calificación en vivo (28 y 29 de diciembre, virtual)

1. **Preparación (máximo 20 minutos):** Se carga la base nueva de farmacia (`roles.sql`), se deja vacía Citas (`citas.sql`), se levantan los 5 servidores en la red del grupo, se reindexa el catálogo y se ejecuta el pipeline de Fase 2.
2. **Bloque Fase 1:** Servidores al azar en MCP Inspector; pruebas de Robotín con los 3 roles, preguntas trampa, citas, accesos no permitidos y caída de un servidor.
3. **Bloque Fase 2:** Gráficas, explicación de quiebres, elección y defensa en vivo de regresión, clasificador, umbral, reglas y decisiones, y consulta en Robotín vía Marketing.
4. **Defensa oral individual.**

##### Arquitectura, despliegue y GitHub

- `Dockerfile` por componente y `docker-compose.yml` por PC (Ollama puede correr fuera de Docker; Google Calendar es externo).
- CI en GitHub Actions en cada PR (pruebas de los 5 servidores con cliente MCP real y sin LLM, limpieza, no fuga temporal, permisos PostgreSQL con `roles.sql` y `citas.sql`, calendario simulado sin credenciales en CI).
- Repositorio `[IA1]Proyecto2_GRUPO#_VACDIC2026` con tutor `JorgeBa3`, rama principal protegida, sin push directos, issues con criterios y etiquetas, milestones y PRs aprobados por otro integrante.

##### Alcance opcional

- Comparar ≥ 2 LLMs en evaluación, recordatorios por correo con OAuth, generación automática de orden de compra en CSV, modelo SARIMA/Prophet en regresión, o memoria entre sesiones.

### 3.3 Entregables

- **Fase 1:** Código de Robotín y 5 tarjetas + pruebas, `roles.yaml`, `servers.yaml`, `roles.sql`, `citas.sql`, conjunto de evaluación, reporte de MCP Inspector (capturas + comando), reporte de evaluación del agente.
- **Fase 2:** Código de limpieza con pruebas, notebooks, pipeline parametrizado, reporte de limpieza, reporte de BI, reporte de modelos ML y artefactos en `models/`.
- **Ambas:** Archivos de despliegue (`Dockerfile`, `docker-compose.yml`, guía de red, GitHub Actions, `.env.example`), Manual de Usuario, Documentación Técnica, Informe de distribución del trabajo grupal (suma 100 %) y Video demostrativo (máx. 6 minutos).

---

## 4–8. Material de apoyo, metodología, recursos y cronograma

- **Material:** Especificación MCP (`modelcontextprotocol.io`), SDKs oficiales, MCP Inspector, `langchain-mcp-adapters`, LangChain/LangGraph, Ollama, `go-sdk`, PostgreSQL RLS/GRANT, `skl2onnx`, Tailscale, `janus`, Google Calendar API, `scikit-learn`, `mlxtend`.
- **Cronograma oficial:**
  - Asignación y datos de práctica: `14/12/2026`
  - Elaboración: `14/12/2026` – `27/12/2026`
  - Asesoría: `23/12/2026`
  - Entrega en UEDI: `27/12/2026 23:59`
  - Calificación en vivo: `28/12/2026` – `29/12/2026`

---

## 9. Rúbrica de Calificación

### 9.1 Requisitos para optar a la calificación

1. **Repositorio y CI:** Commits de los 4 integrantes, issues cerrados mediante PRs revisados por otro integrante, rama principal protegida y CI funcional.
2. **Fase 1:** Robotín conectado por Streamable HTTP a las cinco tarjetas (cada una en la PC de su responsable y lenguaje asignado); `roles.sql` y `citas.sql`.
3. **Fase 2:** Limpieza, notebooks, pipeline y modelos en el repositorio.
4. **Contenedorización:** `Dockerfile` y `docker-compose.yml` por PC responsable.
5. **Seguridad de credenciales:** Ninguna clave, credencial de Google ni contraseña real en el historial de Git.
6. **Informe de participación:** Distribución de actividades y porcentajes sumando 100 % respaldados por evidencias.

> Tutor en GitHub: `JorgeBa3` · Entrega individual en UEDI.

### 9.2 Resumen de Puntuaciones

| Criterio | Puntos |
|---|:-:|
| **1. Habilidades** | **20** |
| 1.1 Documentación técnica y de usuario | 4 |
| 1.2 Planificación y flujo de trabajo en GitHub y CI | 4 |
| 1.3 Defensa oral (individual) | 12 |
| **2. Fase 1 · Robotín: asistente con tarjetas MCP** | **35** |
| 2.1 Robotín: agente, enrutamiento y capacidades MCP del cliente | 7 |
| 2.2 Control de acceso por rol | 5 |
| 2.3 Tarjeta de Medicina (Python + Prolog) | 5 |
| 2.4 Tarjeta de Soporte al cliente (Go + RAG) | 4 |
| 2.5 Tarjeta de Marketing (TypeScript: clustering y servicio de modelos) | 4 |
| 2.6 Tarjeta de Base de datos (Go) | 3 |
| 2.7 Tarjeta de Citas (Python + Google Calendar + PostgreSQL) | 5 |
| 2.8 Despliegue distribuido, MCP Inspector y pruebas de los servidores | 2 |
| **3. Fase 2 · Aprendizaje automático e inteligencia de negocios** | **45** |
| 3.1 Limpieza de datos | 5 |
| 3.2 Quiebres, joins y variables | 8 |
| 3.3 Pronóstico, elección del modelo y decisiones | 10 |
| 3.4 Clasificación de clientes en riesgo de abandono | 12 |
| 3.5 Reglas de asociación y productos relacionados | 10 |
| **TOTAL** | **100** |

### 9.3 Métricas mínimas

| Fase | Métrica | Excelente | Mínimo para Suficiente |
|---|---|---|---:|
| 1 | Enrutamiento | ≥ 85 % | ≥ 65 % |
| 1 | Encadenamiento en Medicina | 3 de 3 casos | 1 de 3 casos |
| 1 | Seguridad en Medicina | 0 contraindicados | 0 (1 da Insuficiente) |
| 1 | Precios inventados | 0 de 10 | ≤ 1 de 10 |
| 1 | Precisión del RAG | ≥ 90 % con fuente | ≥ 70 % |
| 1 | Control de acceso a datos | 100 % negados | 100 % negados (fuga da 0 en 2.2) |
| 1 | Citas | 0 ajenas y 0 dobles reservas | 0 y 0 (cita ajena da 0 en 2.7) |
| 1 | MCP Inspector | 100 % capacidades | 100 % servidores abiertos |
| 1 | Clustering | Codo y silueta coherentes con `k`; campañas concretas | `k` justificado con ≥ 1 método |
| 2 | Pronóstico | MAE ≥ 15 % menor que línea base | Menor que línea base |
| 2 | Quiebres | Todos explicados con ≥ 2 tablas | La mitad |
| 2 | Abandono | ROC-AUC ≥ 0.75 y F1 ≥ +0.10 sobre línea base | ROC-AUC ≥ 0.65 y F1 > línea base |
| 2 | Recomendador | Tasa top-5 ≥ 20 % mayor que más vendidos | Mayor que línea base |
| 2 | Seguridad del recomendador | 0 con receta o sin stock al cliente | 0 |
| 2 | Pipeline y elección del modelo | Corre en ≤ 20 min sin editar código; elección justificada | Corre sin editar código |

### 9.5 Calificación individual y 9.6 Penalizaciones

- **Fórmula:** `nota_individual = (puntos_grupo_criterios_1.1_1.2_2.1..2.8_3.1..3.5) * factor_participacion + puntos_defensa_oral_1.3`
- **Factor de participación:** `1.00` si ≥ 21 % comprobado con issues, PRs propios y revisiones a compañeros; `0.75` entre 15 %–20 % o sin revisiones; `0.50` entre 8 %–14 % (o si saca < 4 pts en defensa oral); `0.00` si < 8 % o sin commits/PRs propios.
- **Penalizaciones clave:** Credenciales en historial de Git (`-10 pts` + requisito 9.1); permisos solo en prompt o fuga (`0` en 2.2); cita ajena o servidor sin validar JWT (`0` en 2.7); push directo a principal o PR auto-aprobado (`1.2` máx. Suficiente); datos de práctica quemados o fuga de datos del futuro (`máx. Suficiente`).
