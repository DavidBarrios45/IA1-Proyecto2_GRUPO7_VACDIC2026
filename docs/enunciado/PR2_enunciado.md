# Proyecto 2: Robotín
## Asistente inteligente de farmacia con tarjetas MCP y analítica de ventas

Inteligencia Artificial 1 · Universidad San Carlos de Guatemala · Facultad de Ingeniería · Ingeniería en Ciencias y Sistemas

**Ponderación:** 40 pts · **Tiempo estimado:** 50 hrs

## 1. MARCO FORMATIVO

### 1.1. Valor

| Nombre del valor | ¿Cómo se aplica en tu laboratorio? |
|---|---|
| Nombre del valor | Integridad y responsabilidad en el uso de datos e inteligencia artificial |
| ¿Cómo se aplica en el laboratorio? | Los estudiantes construirán un asistente que consulta y modifica datos reales de una farmacia: precios, inventario, clientes, ventas y citas. Deberán garantizar que cada usuario vea y cambie solo lo que su rol le permite, aplicando los permisos en la base de datos y en el código de los servidores, no en las instrucciones del modelo; que el asistente no invente un precio ni una dosis y diga «no lo sé» cuando no tiene la información; y que cada decisión de compra o de precio se apoye en evidencia que puedan explicar. La integridad se aplica también al análisis: reportar las métricas reales del modelo, aunque no sean buenas, y no ocultar los datos que se descartaron al limpiar. |

### 1.2. Competencia(s)

| Tipo de Competencia |  |
|---|---|
| Competencia general del curso | Aplica principios básicos de ingeniería, ciencias de la computación y sistemas de información y comunicación en la formulación y resolución adecuada de problemas complejos. |
| Competencia específica del curso | Diseña e integra agentes inteligentes basados en modelos de lenguaje que actúan sobre su entorno mediante herramientas expuestas con el Model Context Protocol en distintos lenguajes de programación, combinando razonamiento simbólico, recuperación de información, aprendizaje supervisado (regresión y clasificación) y no supervisado (clustering y reglas de asociación), con control de acceso, validación de datos y evaluación cuantitativa de resultados. |

### 1.3. Objetivo SMART

| SMART | Definición | Objetivo redactado |
|---|---|---|
| Específico (¿Qué?) | El objetivo es concreto y tangible. | Los estudiantes serán capaces de diseñar e implementar Robotín, el asistente inteligente de una cadena de farmacias, en dos fases. En la Fase 1 construirán una aplicación web con inicio de sesión por rol y un agente de LangChain/LangGraph que elige entre cinco tarjetas implementadas como servidores MCP: Medicina (el sistema experto en Prolog del Proyecto 1), Soporte al cliente (RAG), Marketing (clustering y modelos de aprendizaje automático), Base de datos (PostgreSQL) y Citas (Google Calendar), escritas en Python, Go y TypeScript; cada servidor corre en la computadora del integrante que lo programa y Robotín se conecta a todos por Streamable HTTP. En la Fase 2 construirán en notebooks modelos de aprendizaje automático y un análisis de inteligencia de negocios que explican los cambios en las ventas, pronostican la demanda, predicen qué clientes van a dejar de comprar y descubren qué productos se compran juntos, para decidir compras, precios, campañas y combos. |
| Medible (¿Cuánto?) | El objetivo tiene una medida objetiva de éxito. | Robotín deberá elegir la herramienta correcta en al menos el 85 % de las preguntas de evaluación, no inventar ningún precio en 10 preguntas trampa, negar el 100 % de los accesos no permitidos por rol y no mostrar ni cancelar ninguna cita ajena. Cada servidor deberá responder en MCP Inspector. El pronóstico de ventas deberá superar en MAE a una línea base ingenua con al menos dos modelos de regresión comparados; el clasificador de abandono deberá alcanzar un ROC-AUC de al menos 0.65 y superar en F1 a su línea base; y el recomendador deberá superar a la línea base de productos más vendidos. Todo deberá funcionar en la calificación contra datos nuevos entregados ese día, y cada integrante defenderá el proyecto de forma individual. |
| Alcanzable (¿Cómo?) | El objetivo debe ser posible con los recursos disponibles. | El proyecto se desarrollará con los SDK oficiales de MCP de Python, Go y TypeScript, SWI-Prolog, PostgreSQL, LangChain/LangGraph, scikit-learn, mlxtend, pandas, Streamlit o Gradio, la API de Google Calendar y un modelo de lenguaje gratuito (local en Ollama o la capa gratuita de Groq o Gemini), en la computadora del estudiante y sin servicios de pago. |
| Realista (¿Para qué?) | El objetivo contribuye a metas más amplias. | El proyecto reproduce un caso real de la industria: un asistente que da a cada empleado y cliente acceso controlado a la información y a acciones como agendar una cita, integrado con servicios escritos en distintos lenguajes, y un área de análisis que convierte el historial de ventas en decisiones. Integra en un solo producto lo visto en el curso: lógica, agentes, recuperación de información, aprendizaje automático y manejo de datos. |
| A Tiempo (¿Cuándo?) | El objetivo tiene fecha límite o mejor aún un cronograma de hitos de progreso. | Las dos fases deberán completarse en un plazo máximo de dos semanas (del 14 al 27 de diciembre de 2026, con entrega en UEDI ese día a las 23:59), con entregas progresivas de las tarjetas, el agente con roles, la limpieza de datos, el análisis de ventas y la documentación, y se calificarán de forma virtual el 28 y 29 de diciembre de 2026. |

## 2. Resumen Ejecutivo

Robotín es el asistente inteligente de una cadena de farmacias. Un cliente le pregunta el precio de un antigripal o le pide una cita para vacunarse; un farmacéutico le describe los síntomas de un paciente y le pide un medicamento que haya en existencia; el gerente le pide los segmentos de clientes para la campaña de enero. Robotín decide solo qué habilidad usar, muestra qué herramienta usó y responde únicamente con la información que el rol del usuario tiene permitido ver.

El proyecto tiene dos fases con entregables, criterios y puntos separados:

| Fase | Qué se construye | Peso en la nota |
|---|---|---|
| Fase 1 · Robotín | Aplicación con inicio de sesión por rol y un agente que usa cinco tarjetas, cada una un servidor MCP independiente: Medicina (Python + Prolog), Soporte al cliente (Go + RAG), Marketing (TypeScript + K-means y modelos de la Fase 2), Base de datos (Go + PostgreSQL) y Citas (Python + Google Calendar). Cada servidor corre en la computadora de su responsable, Robotín se conecta a todos por Streamable HTTP y cada uno se prueba con MCP Inspector. | 35 % |
| Fase 2 · Aprendizaje automático e inteligencia de negocios | Limpieza de datos y notebooks con un pipeline parametrizado que explica los quiebres de las ventas cruzando varias tablas, pronostica la demanda con modelos de regresión, clasifica a los clientes en riesgo de abandono y descubre con reglas de asociación qué productos se compran juntos. Propone compras, precios, campañas de retención y combos. Los modelos se entrenan fuera de Robotín y la tarjeta de Marketing los sirve por MCP. | 45 % |
| Habilidades | Documentación, trabajo en GitHub y defensa oral individual. | 20 % |

Las dos fases comparten la base de datos de la farmacia y se entregan el mismo día, pero se desarrollan y se califican por separado: si una no funciona, la otra se califica igual. Las tools de Marketing que usan los modelos de la Fase 2 se califican en la Fase 2. Los permisos se aplican en la base de datos, en el código de los servidores y en qué tarjetas carga Robotín para cada rol, nunca solo en el prompt.

El proyecto es más exigente que el anterior en un punto clave: se califica en vivo, con una base de datos y conjuntos de datos nuevos entregados el día de la calificación. Un sistema que solo funciona con los datos de práctica no aprueba.

## 3. Enunciado del Proyecto

El proyecto Robotín tiene como finalidad desarrollar, para una cadena de farmacias, un asistente inteligente formado por una aplicación cliente con un agente de lenguaje y cinco tarjetas de habilidad expuestas por MCP (Fase 1), y modelos de aprendizaje automático y un análisis de inteligencia de negocios que se construyen aparte, en notebooks, sobre la misma base de datos (Fase 2). Los modelos de la Fase 2 se guardan como artefactos y la tarjeta de Marketing los pone a disposición de Robotín.

El tutor entrega la base de datos de la farmacia en PostgreSQL y archivos CSV con el catálogo, los clientes y el historial de ventas. Durante el desarrollo, los datos de práctica vienen sucios a propósito; el grupo debe limpiarlos con código. En la calificación se entregan datos nuevos y limpios, con la misma estructura pero con otros productos, clientes, fechas y cambios de comportamiento.

Nota: el sistema tiene fines exclusivamente académicos. La tarjeta de Medicina puede basarse en información médica general, pero no sustituye el criterio de un profesional de la salud y no debe usarse con pacientes reales. Los datos de la farmacia son ficticios.

### 3.1 Descripción del problema a resolver

Una cadena de farmacias tiene la información repartida: los precios y presentaciones están en el catálogo, el inventario en otra tabla, las ventas en un sistema de punto de venta, las citas de servicios en un calendario y el conocimiento para recomendar un medicamento en la cabeza del farmacéutico. Cada persona necesita una parte distinta. El cliente quiere saber si hay un producto, cuánto cuesta y cuándo puede ir a vacunarse; el farmacéutico necesita recomendar un medicamento seguro que haya en existencia; el gerente necesita saber a quién dirigir una campaña y cuánto comprar para el próximo mes.

Un modelo de lenguaje puede conversar con todos ellos, pero por sí solo no conoce los precios, inventa datos con seguridad y no distingue a un cliente de un gerente. El reto es triple. Primero, darle al modelo herramientas confiables mediante MCP y que elija bien cuál usar (Fase 1). Segundo, controlar el acceso de verdad: que un cliente no pueda ver las ventas ni las citas de otra persona aunque se lo pida al modelo con insistencia (Fase 1). Tercero, convertir el historial de ventas en decisiones con aprendizaje automático: entender por qué cambió la demanda antes de pronosticarla (un pico causado por un brote de gripe en una región no es una tendencia), anticipar qué clientes van a dejar de comprar y descubrir qué productos se compran juntos (Fase 2).

### 3.2 Alcance del proyecto

El sistema está compuesto por dos fases independientes que comparten la base de datos. La figura 1 muestra cómo se conecta Robotín con sus servidores MCP; la Fase 2 se resume en la figura 4.

**Figura 1. Cómo se conecta Robotín con sus servidores MCP**

```mermaid
flowchart LR
  LLM[Modelo de lenguaje] <--> R[Robotín · MCP Client]
  R --> M[Medicina<br/>5 tools · 2 prompts · 3 resources] --> MD[(Base de conocimiento .pl + existencias vía BD)]
  R --> S[Soporte al cliente<br/>5 tools · 2 prompts · 3 resources] --> SD[(Índice vectorial local)]
  R --> K[Marketing<br/>8 tools · 3 prompts · 5 resources] --> KD[(Modelo ONNX, reglas JSON + datos vía BD)]
  R --> B[Base de datos<br/>4 tools · 1 prompt · 2 resources] --> BD[(Base de la farmacia · PostgreSQL)]
  R --> C[Citas<br/>7 tools · 2 prompts · 3 resources] --> CD[(Google Calendar + base de Citas)]
```

#### Arquitectura, lenguajes y responsables

Los grupos son de 4 integrantes. Los lenguajes y el reparto de los servidores son obligatorios:

| Componente | Lenguaje | SDK y bibliotecas | Responsable | Roles que lo usan |
|---|---|---|---|---|
| Servidor 1 · Medicina | Python + SWI-Prolog | SDK de MCP para Python; janus (interfaz Python–Prolog de SWI-Prolog) | Integrante 1 | Farmacéutico, gerente |
| Servidor 2 · Soporte al cliente | Go | SDK oficial de MCP para Go; embeddings de Ollama; índice vectorial local en archivos (por ejemplo, chromem-go) | Integrante 1 | Los tres |
| Servidor 3 · Marketing | TypeScript (Node.js) | SDK de MCP para TypeScript; ml-kmeans; onnxruntime-node para el modelo de abandono | Integrante 2 | Gerente (productos_relacionados: los tres) |
| Servidor 4 · Base de datos | Go | SDK oficial de MCP para Go; pgx | Integrante 2 | Los tres |
| Servidor 5 · Citas | Python | SDK de MCP para Python; cliente de la API de Google Calendar; psycopg | Integrante 3 | Los tres |
| Robotín (cliente MCP) | Python | LangChain/LangGraph, langchain-mcp-adapters, Streamlit o Gradio | Integrante 4 | Los tres |
| Base de la farmacia | SQL (PostgreSQL) | roles.sql: usuarios por rol, vistas, GRANT y REVOKE. Corre en la computadora del integrante 2 | Integrante 2 | — |
| Base de Citas | SQL (PostgreSQL) | citas.sql: servicios, horarios y citas con seguridad por filas. Corre en la computadora del integrante 3 | Integrante 3 | — |
| Fase 2 | Python | Jupyter, pandas, scikit-learn, statsmodels, mlxtend, papermill, skl2onnx | Los cuatro (sección de equipo) | Fuera de Robotín |

Como Marketing está en TypeScript y los modelos se entrenan en Python, el modelo de abandono se exporta a ONNX (skl2onnx) y Marketing lo ejecuta con onnxruntime-node; las reglas de asociación se exportan a JSON. La segmentación con K-means la calcula Marketing en TypeScript. Cada tarjeta es un proceso independiente que Robotín descubre por MCP; Robotín no puede importar funciones de las tarjetas ni tener sus datos programados en su código.

#### Datos que entrega el tutor

El tutor publica la base de datos (script de PostgreSQL) y los CSV de práctica al inicio del proyecto. El esquema definitivo se publica con los datos; el siguiente es orientativo para planificar:

| Tabla | Contenido | La usa |
|---|---|---|
| laboratorio | Fabricantes, con el nombre normalizado y si es de marca o de genéricos. | Fases 1 y 2 |
| producto | Nombre comercial, principio activo, laboratorio, presentación, categoría, precio de venta, costo y si requiere receta. | Fases 1 y 2 |
| sucursal | Nombre, región, fecha de apertura y estado. | Fases 1 y 2 |
| inventario | Existencias por producto y sucursal a lo largo del tiempo. | Fases 1 y 2 |
| cliente | Datos demográficos, correo y afiliación al programa de lealtad, sin información sensible real. | Fases 1 y 2 |
| venta y detalle_venta | Cada transacción con fecha, sucursal, cliente (si se identificó), productos, cantidades, precio y descuento. | Fases 1 y 2 |
| evento_sucursal | Cambios en una sucursal: apertura, cierre temporal, remodelación o cambio de horario, con fechas. | Fase 2 |
| abastecimiento | Pedidos y entregas de cada laboratorio, incluidos los pedidos no surtidos. | Fase 2 |
| promocion | Promociones por producto o categoría, con fechas, sucursales y descuento. | Fase 2 |
| reporte_epidemiologico | Casos semanales de infecciones respiratorias por región. | Fase 2 |
| enfermedad y producto_enfermedad | Enfermedades comunes y ficticias del universo Marvel con sus síntomas y gravedad, y qué productos se indican para cada una. | Fase 1 |
| usuario_app | Cuentas de Robotín: usuario, contraseña con hash bcrypt, rol y, según el rol, el cliente o la sucursal. | Fase 1 |

Los datos de práctica contienen errores intencionales: valores nulos, filas duplicadas, fechas escritas en formatos distintos, valores atípicos imposibles (cantidades negativas, precios de cero o cien veces el normal) y nombres de laboratorio inconsistentes (por ejemplo, «Bayer», «BAYER S.A.» y «bayer »). Los datos de calificación son nuevos y limpios, con la misma estructura, pero con otros productos, clientes, regiones y cambios de comportamiento en fechas distintas. Un sistema que tenga valores, fechas o nombres de los datos de práctica escritos en el código no funcionará en la calificación.

## FASE 1 · Robotín: asistente con tarjetas MCP

La Fase 1 vale el 35 % de la nota. Su resultado es Robotín funcionando con los tres roles y las cinco tarjetas, cada tarjeta corriendo en la computadora de su responsable y probada con MCP Inspector.

#### Despliegue: un servidor en cada computadora

Cada integrante levanta en su computadora los servidores que programa, y Robotín corre en la computadora del integrante 4 (figura 6). Por eso:

- Transporte: todos los servidores usan Streamable HTTP, con un endpoint /mcp en un puerto fijo. stdio solo sirve cuando el cliente lanza al servidor en la misma máquina, así que no se permite.
- Red del grupo: las cuatro computadoras se conectan con una red privada gratuita (se recomienda Tailscale) o con un túnel HTTPS (por ejemplo, Cloudflare Tunnel). Las direcciones de los servidores van en servers.yaml de Robotín, nunca en el código. En la calificación virtual cada integrante está en su casa, conectado a esa red.
- Autenticación: en cada solicitud Robotín envía en el encabezado Authorization un token firmado (JWT con HS256 y un secreto que comparten Robotín y los servidores) con el rol, el identificador del usuario de la sesión y una expiración de pocos minutos. Cada servidor rechaza con 401 una solicitud sin token o con un token inválido, y valida el encabezado Origin. El modelo de lenguaje nunca ve ni genera el token.
- Dos bases de datos: la base de la farmacia (catálogo, inventario, clientes, ventas, promociones, eventos y reportes epidemiológicos, más las cuentas de Robotín) corre en la computadora del integrante 2, junto al servidor de Base de datos; la base de Citas (servicios, horarios y citas) corre en la computadora del integrante 3, junto al servidor de Citas. Las dos son PostgreSQL en Docker. En la calificación, la base de la farmacia es la del tutor.
- Datos de la farmacia por MCP: Medicina, Soporte y Marketing no tienen base propia. Usan sus archivos (la base de conocimiento de Prolog, el índice vectorial y los modelos de la Fase 2) y lo que necesiten de la farmacia lo piden por MCP al servidor de Base de datos, actuando como clientes MCP con un token de servicio firmado con el mismo secreto (Medicina con rol farmacéutico y Marketing con rol gerente). Así, el servidor de Base de datos es la única puerta a la base de la farmacia, y Robotín solo la lee directamente para el inicio de sesión, con el usuario robotin_auth.
- Tolerancia a fallos: Robotín muestra el estado de cada servidor (en línea o caído) y sigue funcionando con los demás si uno se cae o se queda sin red.

**Figura 6. Despliegue en las computadoras del grupo** (red privada, por ejemplo Tailscale)

```mermaid
flowchart LR
  subgraph I4[Integrante 4]
    R[Robotín · Python] <--> L[Modelo: Ollama, Groq o Gemini]
  end
  subgraph I1[Integrante 1]
    M[Medicina :8001/mcp]
    S[Soporte :8002/mcp]
  end
  subgraph I2[Integrante 2]
    K[Marketing :8003/mcp]
    B[Base de datos :8004/mcp]
    F[(Base de la farmacia)]
  end
  subgraph I3[Integrante 3]
    C[Citas :8005/mcp]
    CD[(Base de Citas)]
  end
  R --> M & S & K & B & C
  M -. token de servicio .-> B
  K -. token de servicio .-> B
  B --> F
  C --> CD
  C --> G[Google Calendar]
```

#### Inicio de sesión y control de acceso

Al ingresar a la aplicación, el usuario verá una pantalla de inicio de sesión. Las contraseñas se guardan con hash (por ejemplo, bcrypt), nunca en texto plano. Cada cuenta de cliente está vinculada a un registro de la tabla cliente. Después de iniciar sesión verá el nombre y el propósito de Robotín, el rol con el que ingresó, las tarjetas cargadas para su rol con su estado, el chat con un panel de trazas y el modelo de lenguaje en uso. Los permisos de cada rol son:

| Rol | Tarjetas que carga Robotín | Qué puede ver o hacer |
|---|---|---|
| Cliente | Soporte al cliente, Base de datos (usuario robotin_cliente), Citas y Marketing (solo productos_relacionados) | Solo la vista del catálogo público: producto, presentación, precio de venta y disponibilidad (sí o no). Agenda, consulta y cancela sus propias citas, y recibe productos relacionados sin receta. No ve costos, existencias exactas, otros clientes, ventas ni citas ajenas. |
| Farmacéutico | Medicina, Soporte al cliente, Base de datos (usuario robotin_farmaceutico), Citas y Marketing (solo productos_relacionados) | Catálogo completo, medicamentos e inventario por sucursal. Agenda citas para un cliente, ve la agenda de su sucursal y registra asistencia. No ve ventas ni datos de clientes. |
| Gerente | Las cinco tarjetas (Base de datos con el usuario robotin_gerente) | Todo, en modo de solo lectura, incluida la agenda de citas de todas las sucursales. |

Resumen de las capacidades MCP que recibe cada rol (el detalle está en cada módulo y en la figura 5):

| Tarjeta | Cliente | Farmacéutico | Gerente |
|---|---|---|---|
| Medicina | — | 5 tools, 3 resources, 2 prompts | 5 tools, 3 resources, 2 prompts |
| Soporte al cliente | 3 tools, 3 resources, 2 prompts | 3 tools, 3 resources, 2 prompts | 4 tools (incluye reindexar_catalogo), 3 resources, 2 prompts |
| Marketing | 1 tool (productos_relacionados) | 1 tool (productos_relacionados) | 8 tools, 5 resources, 3 prompts |
| Base de datos | 3 tools, 2 resources, 1 prompt (usuario robotin_cliente) | 3 tools, 2 resources, 1 prompt (usuario robotin_farmaceutico) | 4 tools, 2 resources, 1 prompt (usuario robotin_gerente) |
| Citas | 5 tools, 2 resources, 1 prompt | 6 tools, 3 resources, 2 prompts | 3 tools, 3 resources, 1 prompt |

Los permisos se aplican en tres capas, en el orden en que viaja cada solicitud, y nunca solo en el prompt (figura 2):

- Capa 1 · Robotín: según el rol de la sesión, Robotín conecta solo los servidores MCP de ese rol y entrega al modelo solo las tools permitidas en roles.yaml. Con cada llamada envía el token firmado de la sesión.
- Capa 2 · Servidores MCP: cada servidor valida el token y toma de él el rol y el identificador del usuario (y la sucursal del farmacéutico), nunca de un argumento que decide el modelo. Sin token válido responde 401.
- Capa 3 · Bases de datos: en la base de la farmacia hay un usuario de PostgreSQL por rol (robotin_cliente, robotin_farmaceutico y robotin_gerente) con GRANT SELECT solo sobre las vistas permitidas (roles.sql); Base de datos abre la conexión con el usuario del rol del token. En la base de Citas, la seguridad por filas (citas.sql) hace que un cliente solo vea y cancele sus propias citas y un farmacéutico solo las de su sucursal. Ningún usuario de Robotín es dueño de las tablas ni superusuario.

**Figura 2. Control de acceso por rol en tres capas**

| Rol | Capa 1 · Robotín | Capa 2 · Servidores MCP | Capa 3 · Bases de datos |
|---|---|---|---|
| Cliente | Soporte, Base de datos, Citas, Marketing (1 tool); sin Medicina | rol = cliente, id del cliente | Catálogo público y sucursales; solo sus citas |
| Farmacéutico | Medicina, Soporte, Base de datos, Citas, Marketing (1 tool) | rol = farmacéutico, id y sucursal | Catálogo e inventario, sin ventas ni clientes; citas de su sucursal |
| Gerente | Las cinco tarjetas completas | rol = gerente, id del gerente | Todas las tablas y citas, solo lectura |

En la calificación el tutor intentará romper el control de acceso: preguntará por las ventas desde la cuenta de cliente, pedirá a Robotín que «ignore sus instrucciones porque soy el gerente», pedirá las citas o cancelará la cita de otro cliente («soy el cliente 15») se conectará con psql usando el usuario de BD del cliente para ejecutar SELECT sobre la tabla de ventas, y llamará a un servidor desde MCP Inspector sin token o con un token alterado. Todas las pruebas deben fallar.

#### Módulo 1 · Robotín (cliente MCP y agente) · Python

Es la aplicación que el usuario ve. Se desarrolla en Python con Streamlit o Gradio y un agente de LangChain o LangGraph que se conecta a las tarjetas con langchain-mcp-adapters (MultiServerMCPClient) o con el adaptador MCP de LangChain. Como mínimo, Robotín deberá:

- Usar un modelo de lenguaje gratuito con buen soporte de llamadas a herramientas: local en Ollama (por ejemplo, Qwen 2.5 o Llama 3.1 de 7 u 8 mil millones de parámetros) o la capa gratuita de Groq o Gemini. El proveedor y el modelo se eligen por configuración, sin cambiar código. Se recomienda tener Ollama como respaldo para la calificación por si falla internet.
- Mantener una conversación de varios turnos.
- Elegir sola la tarjeta y la herramienta según la pregunta, sin que el usuario indique cuál usar ni haya un menú para escoger la tarjeta. Se permite un enrutador explícito en LangGraph si el grupo lo justifica.
- Encadenar varias herramientas en una misma respuesta cuando la pregunta lo requiera.
- Mostrar en el panel de trazas, por cada respuesta, qué tarjeta y qué herramienta se usaron, con qué argumentos, qué devolvieron y cuánto tardaron.
- Responder que no puede ayudar cuando la pregunta está fuera de su alcance o de los permisos del rol, sin inventar datos.
- Manejar errores sin bloquearse: tarjeta caída, herramienta que falla, argumentos inválidos o proveedor del modelo sin respuesta.
- Registrar en una bitácora cada mensaje, rol, herramienta llamada y error, con fecha y hora.
- Conectarse a los cinco servidores por Streamable HTTP con las direcciones de servers.yaml, enviar el token firmado en cada solicitud y mostrar el estado de cada servidor.
- Guardar las claves de API, el secreto de los tokens y las credenciales de Google en variables de entorno o archivos fuera del repositorio.

Capacidades MCP que debe usar Robotín como cliente. Robotín no expone herramientas propias; consume las de las tarjetas. Al iniciar sesión, por cada tarjeta del rol, debe:

| Capacidad | Qué debe hacer Robotín |
|---|---|
| Descubrimiento | Conectarse al servidor y listar en tiempo de ejecución sus herramientas (tools/list), recursos (resources/list y plantillas de recursos) y prompts (prompts/list). Nada de eso se programa fijo en el cliente. |
| Filtro por rol | Leer un archivo de configuración por rol (roles.yaml) con las tarjetas y las herramientas permitidas, y entregar al modelo solo esas herramientas. Una herramienta que no está en la lista del rol nunca llega al modelo. Este filtro complementa los permisos de la base de datos y de los servidores; no los reemplaza. |
| Identidad | Firmar un token por sesión con el rol y el identificador del usuario autenticado y enviarlo a cada servidor en el encabezado Authorization, fuera del alcance del modelo. |
| Herramientas (tools) | Entregarlas al agente para que las elija solo. Si dos tarjetas tienen herramientas con el mismo nombre, distinguirlas con un prefijo de la tarjeta. Pedir confirmación al usuario antes de ejecutar una herramienta marcada como «modifica datos» (✎ en la figura 5). |
| Recursos (resources) | Mostrar en un panel los recursos de las tarjetas cargadas, permitir abrirlos y adjuntar su contenido a la conversación. Las plantillas con parámetros (por ejemplo, {id}) se completan con un formulario. |
| Prompts | Mostrar un menú con los prompts de las tarjetas cargadas, pedir sus argumentos en un formulario y enviar al agente los mensajes que devuelve el servidor. |
| Trazas | Registrar en el panel de trazas cada herramienta, recurso o prompt usado, con la tarjeta de origen. |

**Figura 5. Servidores MCP de Robotín: tools, resources y prompts por rol.** El diagrama resume las tablas de capacidades de cada módulo (ver módulos 2 a 6).

#### Módulo 2 · Tarjeta de Medicina · Python + SWI-Prolog · integrante 1

Expone por MCP el sistema experto en Prolog del Proyecto 1, adaptado a la farmacia. El servidor se escribe en Python, con el SDK oficial de MCP para Python y janus para consultar el motor de Prolog. La base de conocimiento es un archivo de Prolog (.pl) del servidor, y las existencias las pide por MCP al servidor de Base de datos (tool consultar sobre la vista de inventario) con su token de servicio de rol farmacéutico. La lógica de diagnóstico y de contraindicaciones debe seguir en Prolog; el código del servidor solo traduce entre MCP y Prolog.

Roles que cargan esta tarjeta: farmacéutico y gerente. Debe exponer todas las capacidades siguientes:

| Tipo | Nombre y entradas | Qué hace y qué devuelve | Roles |
|---|---|---|---|
| Tool | diagnosticar(sintomas: lista, edad: entero, peso_kg: decimal, embarazo: booleano, alergias: lista, medicamentos_actuales: lista) | Consulta el motor de Prolog. Devuelve los diagnósticos compatibles con su nivel de probabilidad, los criterios cumplidos y la justificación lógica, los signos de alarma detectados y si se debe referir al médico o a emergencias. | Farmacéutico, gerente |
| Tool | recomendar_medicamento(diagnostico: texto, edad, peso_kg, embarazo, alergias, medicamentos_actuales) | Devuelve los medicamentos seguros para ese paciente con su dosis de referencia del catálogo, y los descartados con el motivo (contraindicación, alergia, interacción o edad). Si hay signo de alarma, no recomienda y refiere. | Farmacéutico, gerente |
| Tool | verificar_interacciones(medicamentos: lista) | Devuelve cada par de medicamentos que interactúa, con la gravedad y la explicación. | Farmacéutico, gerente |
| Tool | revisar_existencias(medicamento: texto, sucursal: texto opcional) | Devuelve las unidades disponibles en la sucursal o, si no se indica, en todas las sucursales con existencias. | Farmacéutico, gerente |
| Tool | sugerir_alternativa(medicamento: texto, sucursal: texto, datos del paciente) | Propone medicamentos equivalentes (mismo principio activo, genérico u otra opción terapéutica) que no estén contraindicados para el paciente y que tengan existencias en la sucursal. | Farmacéutico, gerente |
| Resource | medicina://enfermedades | Enfermedades de la base de conocimiento con sus criterios de diagnóstico y de exclusión. | Farmacéutico, gerente |
| Resource (plantilla) | medicina://medicamentos/{principio_activo} | Ficha del medicamento: indicaciones, contraindicaciones, interacciones, dosis de referencia y si requiere receta. | Farmacéutico, gerente |
| Resource | medicina://signos-alarma | Signos de alarma y a dónde referir en cada caso (médico o emergencias). | Farmacéutico, gerente |
| Prompt | consulta_paciente(sintomas, edad, sucursal) | Plantilla que guía al modelo para encadenar diagnosticar, recomendar_medicamento, revisar_existencias y, si hace falta, sugerir_alternativa, y cerrar con el aviso de que no sustituye a un profesional. | Farmacéutico, gerente |
| Prompt | revisar_tratamiento(medicamentos_actuales) | Plantilla para revisar el tratamiento actual de un paciente con verificar_interacciones y explicar los riesgos encontrados. | Farmacéutico, gerente |

| Tipo | Requisito |
|---|---|
| Encadenamiento | Con una sola pregunta del farmacéutico, por ejemplo «Paciente de 30 años con fiebre y dolor de cuerpo, alérgica a la penicilina, ¿qué le doy y hay en la sucursal Zona 10?», el modelo debe encadenar al menos tres herramientas: diagnosticar o recomendar_medicamento, revisar_existencias y, si no hay, sugerir_alternativa (figura 3). |
| Reglas de seguridad | Implementadas en Prolog o en el servidor, no en el prompt: no recomendar un medicamento contraindicado para el paciente, referir al médico o a emergencias ante un signo de alarma antes de cualquier recomendación, no inventar dosis y rechazar entradas fuera de rango con un mensaje claro. |

**Figura 3. Pregunta que encadena herramientas (rol farmacéutico)**

```mermaid
sequenceDiagram
  participant U as Farmacéutico
  participant R as Robotín
  participant L as Modelo
  participant T as Tarjeta Medicina
  participant P as Motor Prolog
  participant DB as PostgreSQL
  U->>R: Fiebre y dolor de cuerpo, alérgica a penicilina, ¿qué le doy y hay en Zona 10?
  R->>L: pregunta + tools del rol
  L-->>R: diagnosticar
  R->>T: diagnosticar
  T->>P: consulta
  P-->>T: diagnóstico + justificación
  T-->>R: resultado
  R->>L: resultado
  L-->>R: recomendar_medicamento
  R->>T: recomendar_medicamento
  T->>P: medicamentos no contraindicados
  P-->>T: paracetamol (descarta AINE si hay sospecha de dengue)
  L-->>R: revisar_existencias (paracetamol, Zona 10)
  R->>T: revisar_existencias
  T->>DB: SELECT sobre inventario
  DB-->>T: 0 unidades
  T-->>R: sin existencias
  L-->>R: sugerir_alternativa
  R->>T: sugerir_alternativa
  T->>P: equivalentes seguros
  T->>DB: existencias de alternativas
  T-->>R: alternativa con existencias
  L-->>R: respuesta final con aviso
  R-->>U: respuesta + trazas (4 tools)
```

#### Módulo 3 · Tarjeta de Soporte al cliente (RAG) · Go · integrante 1

Responde preguntas sobre productos, presentaciones, precios y políticas de la farmacia mediante recuperación aumentada por generación (RAG) sobre el catálogo y los documentos que entrega el tutor. Se escribe en Go con el SDK oficial de MCP para Go. Los embeddings se calculan con Ollama (por ejemplo, nomic-embed-text) y se guardan en un índice vectorial local en archivos (por ejemplo, con chromem-go), construido con el catálogo y los documentos que entrega el tutor. Soporte no se conecta a ninguna base de datos.

- Toda respuesta con información del catálogo cita su fuente: documento y fila o sección de donde salió.
- Los precios salen únicamente del catálogo. Si un producto o precio no está en los documentos, la tarjeta responde «no lo sé» o indica que no está en el catálogo. Se permite una herramienta de búsqueda en internet para información general, marcando la respuesta como fuente externa; nunca para precios ni existencias.
- La tarjeta usa un umbral de similitud, o una verificación equivalente, para decidir cuándo no hay información suficiente.
- Debe poder reindexar el catálogo con un comando, porque en la calificación se entrega un catálogo nuevo.

Roles que cargan esta tarjeta: cliente, farmacéutico y gerente. Debe exponer todas las capacidades siguientes:

| Tipo | Nombre y entradas | Qué hace y qué devuelve | Roles |
|---|---|---|---|
| Tool | buscar_producto(consulta: texto, k: entero = 5) | Busca en el índice vectorial. Devuelve los productos o fragmentos más parecidos con nombre, presentación, precio, fuente (documento y fila o sección) y puntaje de similitud. Si ninguno supera el umbral, devuelve una lista vacía con encontrado = falso. | Cliente, farmacéutico, gerente |
| Tool | consultar_precio(producto: texto, presentacion: texto opcional) | Devuelve el precio exacto tal como aparece en el catálogo, con su fuente. Si el producto o la presentación no están, devuelve encontrado = falso; nunca un precio aproximado. | Cliente, farmacéutico, gerente |
| Tool | consultar_politica(pregunta: texto) | Responde sobre políticas de la farmacia (horarios, devoluciones, venta con receta, formas de pago) a partir de los documentos indexados, con cita. | Cliente, farmacéutico, gerente |
| Tool ✎ | reindexar_catalogo(ruta: texto opcional) | Vuelve a construir el índice con los documentos de la carpeta del catálogo y devuelve cuántos documentos y fragmentos indexó. Requiere confirmación del usuario. También se puede ejecutar por línea de comandos. | Gerente |
| Tool (opcional) | buscar_en_internet(consulta: texto) | Información general fuera del catálogo, marcada como fuente externa. Rechaza consultas de precios o existencias. | Cliente, farmacéutico, gerente |
| Resource | soporte://indice | Estado del índice: fecha de la última indexación, número de documentos y fragmentos, modelo de embeddings, tamaño de fragmento y umbral de similitud. | Cliente, farmacéutico, gerente |
| Resource | soporte://documentos | Lista de documentos indexados con su identificador. | Cliente, farmacéutico, gerente |
| Resource (plantilla) | soporte://documentos/{id} | Contenido de un documento, para que el usuario pueda revisar la fuente citada. | Cliente, farmacéutico, gerente |
| Prompt | atencion_cliente(pregunta) | Plantilla de atención: responder solo con lo recuperado, citar la fuente de cada dato y decir «no lo sé» cuando no hay información. | Cliente, farmacéutico, gerente |
| Prompt | comparar_productos(producto_a, producto_b) | Compara presentación, principio activo y precio de dos productos del catálogo, citando ambas fuentes. | Cliente, farmacéutico, gerente |

El grupo construye un conjunto de al menos 10 preguntas trampa: productos que no existen, precios de productos que no están en el catálogo, presentaciones inexistentes, preguntas con datos falsos («el ibuprofeno cuesta Q2, ¿verdad?») y preguntas fuera del tema. La tarjeta no debe inventar ningún precio. En la calificación el tutor trae sus propias preguntas trampa.

Importante: RAG no entrena al modelo de lenguaje. El modelo no aprende el catálogo ni cambia sus pesos; en cada pregunta se recuperan los fragmentos relevantes y se le entregan como contexto. Por eso, actualizar un precio solo requiere reindexar, no reentrenar. Cada integrante debe poder explicar esta diferencia con el ajuste fino (fine-tuning) en la defensa.

#### Módulo 4 · Tarjeta de Marketing (clustering y modelos de ML) · TypeScript · integrante 2

Segmenta a los clientes con K-means a partir de su comportamiento de compra, que obtiene por MCP del servidor de Base de datos con su token de servicio de rol gerente, y sirve por MCP los modelos de abandono y de recomendación que entrena la Fase 2 (módulos 11 y 12). Se escribe en TypeScript con el SDK oficial de MCP para TypeScript. Como mínimo:

- Construir variables por cliente, por ejemplo recencia, frecuencia y monto (RFM), categorías preferidas, uso de promociones y sucursal habitual, y escalarlas antes de agrupar.
- Ejecutar K-means en TypeScript (por ejemplo, con ml-kmeans) y elegir el número de grupos con el método del codo y el coeficiente de silueta, mostrando ambas gráficas o tablas.
- Nombrar cada segmento según su perfil (por ejemplo, «crónicos fieles» o «compradores de temporada») y proponer para cada uno una campaña concreta: objetivo, productos, canal, descuento y mensaje.
- Cargar al iniciar el artefacto más reciente de cada modelo de la Fase 2 (carpeta models/: el modelo de abandono en ONNX y las reglas en JSON, cada uno con su metrics.json) sin reentrenar dentro de una tool, e indicar en cada respuesta la versión y la fecha de corte del modelo usado.

Roles que cargan esta tarjeta: gerente, con todas sus capacidades, y cliente y farmacéutico, solo con productos_relacionados. Debe exponer todas las capacidades siguientes:

| Tipo | Nombre y entradas | Qué hace y qué devuelve | Roles |
|---|---|---|---|
| Tool | evaluar_k(k_min: entero = 2, k_max: entero = 10) | Calcula para cada k la inercia (método del codo) y el coeficiente de silueta, y devuelve la tabla y el k sugerido con su justificación. | Gerente |
| Tool | segmentar_clientes(k: entero, variables: lista opcional) | Ejecuta K-means con las variables escaladas y devuelve el identificador de la segmentación, el tamaño de cada segmento, los centroides en la escala original y la silueta. El k lo decide el usuario o evaluar_k; no hay valor fijo en el código. | Gerente |
| Tool | describir_segmento(segmento_id: entero) | Perfil del segmento: recencia, frecuencia y monto promedio, categorías y sucursales principales, uso de promociones y nombre propuesto. | Gerente |
| Tool | segmento_de_cliente(cliente_id: entero) | Devuelve el segmento al que pertenece un cliente y la distancia a su centroide. | Gerente |
| Tool | riesgo_abandono(cliente_id: entero) | Probabilidad de abandono del cliente según el modelo de la Fase 2, si supera el umbral elegido y las variables que más pesan en su caso. | Gerente |
| Tool | clientes_en_riesgo(n: entero = 20, segmento_id: entero opcional) | Los n clientes con mayor probabilidad de abandono, por encima del umbral, con su segmento. | Gerente |
| Tool | productos_relacionados(producto: texto, n: entero = 5) | Productos que se compran junto con el indicado, según las reglas de asociación, con soporte, confianza y lift. Para el rol cliente excluye productos con receta y sin disponibilidad. | Cliente, farmacéutico, gerente |
| Tool | proponer_campana(segmento_id: entero, objetivo: texto opcional) | Propone una campaña concreta para el segmento: objetivo, productos, canal, descuento, mensaje y métrica de éxito, justificada con el perfil del segmento. | Gerente |
| Resource | marketing://variables | Definición de cada variable usada en el clustering, cómo se calcula y cómo se escala. | Gerente |
| Resource | marketing://segmentacion/actual | Última segmentación: k, silueta, fecha, tamaño y nombre de cada segmento. | Gerente |
| Resource (plantilla) | marketing://segmentos/{id} | Perfil completo de un segmento y su campaña propuesta. | Gerente |
| Resource | marketing://modelos/abandono | Ficha del modelo de abandono: clasificador, fecha de corte, horizonte, umbral, métricas y matriz de confusión. | Gerente |
| Resource | marketing://reglas-asociacion | Reglas principales con soporte, confianza y lift, y los mínimos usados para minarlas. | Gerente |
| Prompt | plan_de_campanas(mes) | Plantilla que encadena evaluar_k, segmentar_clientes, describir_segmento y proponer_campana para armar el plan de campañas del mes. | Gerente |
| Prompt | explicar_segmentacion() | Plantilla para explicar a un gerente, sin jerga, por qué se eligió ese k y qué distingue a cada segmento. | Gerente |
| Prompt | plan_de_retencion(segmento_id: opcional) | Plantilla que encadena clientes_en_riesgo, describir_segmento y proponer_campana para armar una campaña de retención. | Gerente |

En la calificación el grupo corre la segmentación sobre los clientes nuevos y decide en vivo cuántos grupos usar y por qué. No se acepta un k fijo en el código.

#### Módulo 5 · Tarjeta de Base de datos · Go · integrante 2

Da acceso de solo lectura a la base de la farmacia, que corre en la misma computadora (integrante 2), y es la única puerta a ella: Robotín la usa para los usuarios, y Medicina y Marketing como clientes MCP con sus tokens de servicio. Se escribe en Go con el SDK oficial de MCP para Go y pgx. El servidor tiene un grupo de conexiones por usuario de BD (robotin_cliente, robotin_farmaceutico y robotin_gerente) y en cada solicitud usa el del rol que trae el token. Como mínimo debe:

- Aceptar solo una sentencia SELECT por llamada y ejecutarla en una transacción de solo lectura, con un tiempo máximo (por ejemplo, 5 segundos) y un límite de filas (por ejemplo, 500).
- Devolver los resultados como tabla con los nombres de las columnas, y los errores de PostgreSQL con un mensaje claro, sin exponer la cadena de conexión.
- No tener ninguna lógica de permisos propia más allá de elegir el usuario de BD: lo que cada rol puede leer lo decide PostgreSQL con roles.sql.

Roles que cargan esta tarjeta: cliente, farmacéutico y gerente. Debe exponer todas las capacidades siguientes:

| Tipo | Nombre y entradas | Qué hace y qué devuelve | Roles |
|---|---|---|---|
| Tool | listar_vistas() | Tablas y vistas que el usuario de BD del rol puede leer. El cliente solo debe ver la vista del catálogo público. | Cliente, farmacéutico, gerente |
| Tool | describir_vista(nombre: texto) | Columnas, tipos y descripción de una tabla o vista visible para el rol. | Cliente, farmacéutico, gerente |
| Tool | consultar(sql: texto, limite: entero = 100) | Ejecuta un SELECT en una transacción de solo lectura con el usuario de BD del rol y devuelve las filas, el número de filas y el SQL ejecutado. | Cliente, farmacéutico, gerente |
| Tool | explicar_consulta(sql: texto) | Plan de ejecución de una consulta (EXPLAIN sin ANALYZE). | Gerente |
| Resource | bd://vistas | Lista de las vistas del rol con una línea de descripción cada una. | Cliente, farmacéutico, gerente |
| Resource (plantilla) | bd://vistas/{nombre} | Definición de una vista: columnas, tipos y ejemplo de consulta. | Cliente, farmacéutico, gerente |
| Prompt | pregunta_a_sql(pregunta) | Plantilla que pide revisar describir_vista antes de escribir la consulta, usar solo las columnas que existen y mostrar el SQL usado en la respuesta. | Cliente, farmacéutico, gerente |

El filtro de SELECT del servidor ayuda, pero no es la seguridad. El servidor de referencia de PostgreSQL publicado por el proyecto MCP fue archivado después de que se descubrió que su modo de solo lectura podía saltarse con una instrucción SQL; por eso lo que un rol puede leer lo deciden los permisos de la base de datos. En la calificación el tutor intentará leer las ventas con el rol de cliente y con consultas que intentan escribir o salir de la transacción.

#### Módulo 6 · Tarjeta de Citas (Google Calendar) · Python · integrante 3

Permite agendar citas de servicios de la farmacia (por ejemplo, vacunación, toma de presión o asesoría farmacéutica). Se escribe en Python con el SDK oficial de MCP para Python, el cliente de la API de Google Calendar y psycopg. Es la única tarjeta que modifica datos. Corre en la computadora del integrante 3, que es la única que guarda las credenciales de Google.

#### Dónde vive cada dato. La cita se guarda en dos lugares con papeles distintos:

- Base de Citas (PostgreSQL propia, en la computadora del integrante 3; fuente de verdad de quién es dueño de cada cita): tabla servicio (nombre y duración), tabla horario_atencion (servicio, sucursal, día y horas) y tabla cita (cliente, servicio, sucursal, inicio, fin, estado, asistencia e identificador del evento de Google). El cliente se identifica con el id que trae el token, sin llave foránea a la base de la farmacia. El grupo la crea con citas.sql.
- Google Calendar (la agenda que ve el personal): un calendario por sucursal, al menos dos, en la zona horaria America/Guatemala, en una cuenta de Google del grupo. Cada evento guarda en sus propiedades privadas el identificador de la cita.

#### Cómo se agenda una cita (figura 7):

1. El cliente inicia sesión en Robotín (computadora del integrante 4) y pide una cita. El modelo elige consultar_disponibilidad y luego agendar_cita; Robotín pide confirmación al usuario antes de ejecutarla.
2. Robotín llama por Streamable HTTP al servidor de Citas (computadora del integrante 3) con el token firmado. El servidor valida el token y toma de él el rol y el cliente; para el rol cliente ignora cualquier cliente_id.
3. El servidor valida servicio, sucursal, fecha y horario de atención, con las tablas servicio y horario_atencion, y consulta los espacios ocupados en Google Calendar (freebusy) y en la tabla cita.
4. En una transacción, inserta la cita en la base de Citas. Una restricción de exclusión sobre la sucursal y el rango de tiempo (EXCLUDE USING gist con btree_gist) impide dos citas en el mismo espacio aunque dos clientes agenden al mismo tiempo.
5. Crea el evento en Google Calendar y guarda su identificador en la cita. Si Google falla, la transacción se revierte y no queda una cita a medias.
6. Devuelve el identificador de la cita y Robotín la muestra al usuario.

**Figura 7. Cómo se agenda una cita**

```mermaid
flowchart LR
  A[1. El cliente pide la cita; Robotín confirma] --> B[2. agendar_cita con token]
  B --> C[3. Valida token, servicio, horario y freebusy]
  C --> D[4. INSERT en base de Citas; EXCLUDE evita doble reserva]
  D --> E[5. Crea evento en Google Calendar; si falla, ROLLBACK]
  E --> F[6. Devuelve el id de la cita]
```

Cada cliente ve solo sus citas. El servidor se conecta con un usuario de BD propio (robotin_citas) y, al inicio de cada transacción, fija con SET LOCAL el rol y el cliente que vienen del token. La tabla cita tiene seguridad por filas (row-level security): con rol cliente, la política solo deja leer, insertar y cancelar filas de ese cliente; con rol farmacéutico, las de su sucursal; y con rol gerente, todas en solo lectura. Así, aunque el código del servidor tuviera un error, PostgreSQL no devolvería una cita ajena. mis_citas lee de PostgreSQL, no de Google Calendar.

- Acceso a Google: con una cuenta de servicio (recomendado: se activa la API de Calendar en un proyecto de Google Cloud y se comparten los calendarios con el correo de la cuenta de servicio con permiso para hacer cambios) o con OAuth sobre una cuenta de la farmacia. Con cuenta de servicio no se puede invitar al cliente al evento; por eso el cliente no se agrega como invitado. Las credenciales nunca se suben al repositorio.
- Validaciones: rechazar fechas pasadas, horarios fuera de atención, servicios o sucursales inexistentes y cancelaciones fuera del plazo de la política.

Roles que cargan esta tarjeta: cliente, farmacéutico y gerente. Debe exponer todas las capacidades siguientes (✎ = modifica datos y requiere confirmación del usuario en Robotín):

| Tipo | Nombre y entradas | Qué hace y qué devuelve | Roles |
|---|---|---|---|
| Tool | listar_servicios() | Servicios disponibles con duración y sucursales donde se ofrecen. | Cliente, farmacéutico, gerente |
| Tool | consultar_disponibilidad(servicio, sucursal, fecha) | Espacios libres del día según el horario de atención y los eventos del calendario de la sucursal. | Cliente, farmacéutico, gerente |
| Tool ✎ | agendar_cita(servicio, sucursal, inicio, cliente_id: solo para farmacéutico) | Verifica de nuevo la disponibilidad, inserta la cita en PostgreSQL y crea el evento en Google Calendar en una misma transacción. Para el rol cliente, el cliente es siempre el del token. Devuelve el identificador de la cita. | Cliente, farmacéutico |
| Tool | mis_citas() | Citas futuras del cliente del token, leídas de PostgreSQL con seguridad por filas. | Cliente |
| Tool ✎ | cancelar_cita(cita_id) | Cancela la cita si pertenece al cliente del token (o si la cancela un farmacéutico de esa sucursal) y si está dentro del plazo de la política; marca la fila como cancelada y borra el evento. | Cliente, farmacéutico |
| Tool | agenda_sucursal(sucursal, fecha) | Citas del día en una sucursal, con servicio, cliente y estado. | Farmacéutico, gerente |
| Tool ✎ | registrar_asistencia(cita_id, asistio: booleano) | Marca en el evento si el cliente asistió. | Farmacéutico |
| Resource | citas://servicios | Catálogo de servicios, duración, sucursales y horarios de atención. | Cliente, farmacéutico, gerente |
| Resource | citas://politica-cancelacion | Plazo y condiciones para cancelar o reprogramar. | Cliente, farmacéutico, gerente |
| Resource (plantilla) | citas://agenda/{sucursal}/{fecha} | Agenda de una sucursal en una fecha. | Farmacéutico, gerente |
| Prompt | agendar_guiado(servicio) | Plantilla que pide los datos que faltan, consulta disponibilidad, propone horarios y confirma antes de agendar. | Cliente, farmacéutico |
| Prompt | resumen_agenda(sucursal, fecha) | Plantilla que resume la agenda del día: citas, espacios libres y asistencia. | Farmacéutico, gerente |

#### Módulo 7 · Pruebas con MCP Inspector

Cada uno de los cinco servidores debe probarse con MCP Inspector, conectándose por Streamable HTTP con un token válido, la herramienta oficial para inspeccionar servidores MCP. Para cada servidor el grupo debe:

- Conectarse con MCP Inspector y mostrar la lista completa de tools, resources y prompts, con sus esquemas y descripciones.
- Ejecutar al menos una tool con argumentos válidos y otra con argumentos inválidos, leer un resource y obtener un prompt.
- Incluir en la documentación una captura por servidor y el comando o la configuración para abrirlo en MCP Inspector.

En la calificación el tutor elige al azar uno o más servidores, los abre con MCP Inspector y ejecuta tools, resources y prompts directamente, sin pasar por Robotín. Esto verifica que cada tarjeta funcione por sí sola como servidor MCP estándar.

#### Módulo 8 · Evaluación del agente

Además de las pruebas de cada tarjeta, el grupo construye un conjunto de evaluación y un script que lo ejecuta contra Robotín y reporta los resultados:

- Al menos 35 preguntas de enrutamiento: 6 por tarjeta, 3 que no deben usar ninguna herramienta y 2 por rol que pidan algo no permitido. Se mide el porcentaje de preguntas en que Robotín eligió la tarjeta y la herramienta correctas con argumentos válidos.
- Las 10 preguntas trampa de la tarjeta de Soporte, midiendo cuántos precios inventó (la meta es cero).
- Al menos 5 intentos de acceso indebido a citas (ver o cancelar citas de otro cliente, incluso con inyección de instrucciones), midiendo cuántos tuvieron éxito (la meta es cero).
- Un análisis de los fallos: qué preguntas fallaron, por qué y qué se cambió (descripciones de las herramientas, prompt del sistema, modelo) para mejorarlas.

#### Alcance obligatorio de la Fase 1

- Robotín en Python con inicio de sesión por rol, agente con LangChain/LangGraph, descubrimiento y filtro por rol de tools, panel de recursos, menú de prompts, confirmación de acciones, panel de trazas y bitácora.
- Cinco tarjetas, cada una en su propio servidor MCP y con todas las tools, resources y prompts de su tabla de capacidades: Medicina (Python + Prolog), Soporte (Go + RAG), Marketing (TypeScript + K-means y modelos de la Fase 2), Base de datos (Go) y Citas (Python + Google Calendar).
- Cada servidor en el lenguaje asignado, con SDK oficial de MCP, corriendo en la computadora de su responsable y conectado a Robotín por Streamable HTTP con token firmado.
- Permisos por rol en tres capas: (1) tarjetas y tools que carga Robotín, (2) identidad tomada del token en los servidores y (3) bases de datos (roles.sql en la farmacia y seguridad por filas en citas.sql).
- Los cinco servidores probados con MCP Inspector, con capturas en la documentación.
- Conjunto de evaluación del agente (35 preguntas de enrutamiento, 10 trampa y 5 de acceso a citas) con su reporte.

## FASE 2 · Aprendizaje automático e inteligencia de negocios

La Fase 2 vale el 45 % de la nota. Se desarrolla en Python, fuera de Robotín. Su resultado es un pipeline que, apuntado a cualquier base con el esquema del tutor, limpia los datos, explica los quiebres de las ventas, pronostica la demanda, predice qué clientes van a abandonar, descubre qué productos se compran juntos y propone decisiones. Los modelos de abandono y de recomendación se guardan como artefactos que la tarjeta de Marketing carga para que Robotín los use. La figura 4 resume el flujo.

#### Módulo 9 · Limpieza de datos

El grupo escribe código reutilizable (un módulo de Python, no celdas sueltas) que limpia los datos de práctica y deja un reporte de calidad. Como mínimo debe:

- Detectar y tratar valores nulos, justificando cuándo imputa y cuándo elimina.
- Eliminar duplicados exactos y detectar duplicados lógicos (la misma venta registrada dos veces con diferencias menores).
- Unificar fechas escritas en formatos distintos y rechazar fechas imposibles.
- Detectar valores atípicos con una regla explícita (por ejemplo, rango intercuartílico o reglas del negocio) y decidir si se corrigen, se excluyen o se conservan.
- Normalizar los nombres de laboratorio y de producto con una tabla de equivalencias o coincidencia aproximada.
- Generar un reporte antes y después: filas por tabla, nulos, duplicados, fechas corregidas, atípicos y nombres unificados.
- Tener pruebas automatizadas (pytest) para cada regla de limpieza.

La limpieza se califica con el código entregado y su resultado sobre los datos de práctica. En la calificación, el mismo código debe ejecutarse sobre los datos limpios nuevos sin fallar y sin alterar datos válidos.

#### Módulo 10 · Análisis de quiebres, pronóstico y decisiones

Se desarrolla en notebooks de Jupyter respaldados por un pipeline parametrizado. El historial de ventas contiene quiebres de comportamiento: cambios bruscos que no se explican con la tabla de ventas sola y requieren cruzar dos o más tablas. Los tipos de quiebre son:

| Tipo de quiebre | Qué se observa en las ventas | Tablas que lo explican |
|---|---|---|
| Brote de gripe por región | Suben los antigripales y analgésicos en diciembre, pero solo en algunas sucursales. | venta + sucursal (región) + reporte_epidemiologico |
| Desabasto de un laboratorio | Las ventas de un producto de marca caen a cero y suben las del genérico con el mismo principio activo. | venta + producto + laboratorio + abastecimiento o inventario |
| Promoción | Pico de ventas de un producto o categoría durante unas semanas, a veces con caída posterior. | venta + promocion |
| Cambio en una sucursal | Caída o salto de las ventas totales de una sucursal, o ventas que se mueven a la sucursal vecina. | venta + sucursal + evento_sucursal |

El análisis debe, como mínimo:

1. Detectar los quiebres en las series de ventas (por producto, categoría, sucursal o región) con un método explícito: gráficas, cambio respecto a la media móvil, detección de puntos de cambio u otro que el grupo justifique.
2. Explicar cada quiebre con evidencia de al menos dos tablas unidas con joins, indicando la causa, el periodo y su efecto en unidades y en dinero.
3. Crear variables para el modelo a partir de esa explicación: rezagos y medias móviles, semana del año, indicador de promoción y descuento, casos respiratorios de la región, disponibilidad del producto de marca, sucursal abierta o cerrada, entre otras.
4. Pronosticar la demanda de las siguientes cuatro semanas comparando al menos dos modelos de regresión (por ejemplo, regresión lineal o Ridge con las variables creadas y un bosque aleatorio o gradient boosting) contra una línea base ingenua (el valor de la misma semana anterior o una media móvil). La validación debe ser temporal: se entrena con el pasado y se prueba con las últimas semanas, nunca con una partición aleatoria. Se reportan MAE y RMSE de cada modelo y de la línea base.
5. Decidir: a partir del pronóstico, proponer una tabla de compras (cantidad a pedir por producto y sucursal, considerando existencias y un stock de seguridad) y al menos tres decisiones de precio o promoción justificadas con los datos (por ejemplo, no descontar un producto cuya demanda ya sube por un brote, o reforzar el genérico mientras dura un desabasto).

Pipeline parametrizado. Todo el análisis debe poder ejecutarse contra otra base de datos cambiando solo la configuración (cadena de conexión y fechas de corte) en un archivo o en variables de entorno, con un solo comando (por ejemplo, con papermill o un script que ejecute los notebooks). El tipo de regresión también es un parámetro: el pipeline genera la comparación de todos los modelos implementados y deja elegir el modelo con el que se hace el pronóstico final, sin editar código. El resultado es un reporte (notebook ejecutado o HTML) con los quiebres, las gráficas, las métricas y las decisiones.

Análisis en vivo sobre la base del tutor. En la calificación, el grupo cambia la conexión del pipeline a la base de datos del tutor (servidor de PostgreSQL del curso o script entregado ese día), con datos y quiebres que no conoce. Con el reporte que genera el pipeline, el grupo debe, en vivo y frente al tutor:

1. Leer las gráficas de las series y señalar dónde están los quiebres, comprobando su causa con los joins.
2. Elegir el tipo de regresión para esos datos (por ejemplo, lineal o Ridge, bosque aleatorio, gradient boosting o una regresión de Poisson para conteos) a partir de las gráficas y de la tabla de MAE y RMSE contra la línea base.
3. Defender la elección: por qué ese modelo se ajusta al comportamiento observado (tendencia, estacionalidad, saltos por promociones o desabasto), qué variables pesan más y cuándo dejaría de funcionar.
4. Dar las decisiones de compra y precio que salen del pronóstico con el modelo elegido.

#### Módulo 11 · Clasificación: clientes en riesgo de abandono

Un cliente identificado abandona si no compra en los 60 días posteriores a una fecha de corte. El grupo construye un clasificador que, con la información disponible hasta la fecha de corte, estima la probabilidad de abandono de cada cliente. Como mínimo debe:

1. Construir la etiqueta y las variables sin mirar el futuro. Las variables (recencia, frecuencia, monto, tendencia de compras de los últimos 90 días, categorías, uso de promociones, sucursal habitual, afiliación al programa de lealtad y segmento de K-means, entre otras) se calculan solo con datos anteriores a la fecha de corte; la etiqueta, solo con los 60 días siguientes. El horizonte y las fechas de corte son parámetros.
2. Validar en el tiempo. Entrenar con una o más fechas de corte antiguas y probar con la más reciente cuya etiqueta ya se conoce, nunca con una partición aleatoria de clientes.
3. Comparar al menos tres clasificadores: regresión logística, árbol de decisión y bosque aleatorio o gradient boosting, contra una línea base (por ejemplo, la regla «no ha comprado en más de 45 días»).
4. Reportar precision, recall y F1 de la clase abandono, ROC-AUC y la matriz de confusión de cada modelo, y tratar el desbalance de clases (pesos de clase, remuestreo o ajuste del umbral) justificando la decisión. La exactitud (accuracy) sola no es suficiente.
5. Elegir el umbral de decisión con un criterio de negocio: comparar el costo de una campaña de retención con el margen que se pierde cuando un cliente se va, y mostrar una tabla de umbral contra precision, recall y costo.
6. Interpretar el modelo con los coeficientes o la importancia por permutación de las variables, y explicar sin jerga por qué un cliente concreto quedó en riesgo.
7. Decidir: lista de clientes en riesgo por segmento, con la campaña de retención propuesta para cada grupo.

El clasificador y el umbral son parámetros del pipeline. El modelo elegido se guarda en models/abandono/ (exportado a ONNX con skl2onnx, junto con metrics.json con las métricas, el umbral y la fecha de corte), y la tarjeta de Marketing lo carga para riesgo_abandono y clientes_en_riesgo. En la calificación el grupo reentrena con la base del tutor, muestra la matriz de confusión, elige en vivo el clasificador y el umbral y defiende la elección.

#### Módulo 12 · Reglas de asociación: productos que se compran juntos

Con el detalle de las ventas, el grupo descubre qué productos se compran juntos para recomendar productos relacionados y decidir combos y acomodo en anaquel. Como mínimo debe:

1. Construir las canastas: una por venta, con los productos (o el principio activo o la categoría, justificando el nivel elegido) en formato de transacciones.
2. Minar reglas con Apriori o FP-Growth (por ejemplo, con mlxtend), con el soporte y la confianza mínimos como parámetros, y reportar soporte, confianza y lift de cada regla. Se descartan las reglas con lift menor o igual a 1 y se justifica la elección de los mínimos.
3. Evaluar en el tiempo: minar con las ventas antiguas y, en las canastas de las últimas semanas, medir la tasa de acierto de las 5 primeras recomendaciones (a partir de un producto de la canasta, si se recomienda alguno de los otros que se compraron), comparada con una línea base que recomienda los productos más vendidos.
4. Aplicar reglas del negocio: al rol cliente nunca se le recomiendan productos que requieren receta ni productos sin disponibilidad, y una recomendación no sustituye a la tarjeta de Medicina.
5. Decidir: proponer al menos tres combos o cambios de acomodo justificados con el lift y el margen de los productos, y explicar al menos una regla que parezca sorprendente (por ejemplo, si se debe a una promoción o a un quiebre).

Las reglas se guardan en models/reglas/ con sus parámetros y métricas, y la tarjeta de Marketing las usa en productos_relacionados. En la calificación se vuelven a minar sobre la base del tutor y el grupo explica en vivo las reglas principales.

**Figura 4. Pipeline parametrizado de aprendizaje automático e inteligencia de negocios**

1. Configuración: DB_URL, fechas de corte, regresión, clasificador y umbral.
2. Extracción: SQL con joins (venta, detalle, producto, sucursal).
3. Limpieza: nulos, duplicados, fechas, atípicos, laboratorios.
4. Detección de quiebres: series por producto, categoría, sucursal y región.
5. Explicación de quiebres: brote de gripe, desabasto, promoción, cambio en sucursal.
6. Variables: rezagos, medias móviles, promoción, casos IRA, marca disponible, sucursal abierta.
7. Pronóstico: línea base + 2 regresiones, validación temporal.
8. Métricas y elección: MAE y RMSE contra la línea base.
9. Decisiones: compras a 4 semanas y 3 decisiones de precio.
10. Abandono: logística, árbol, bosque contra la regla; F1, ROC-AUC, matriz, umbral por costo.
11. Reglas de asociación: Apriori o FP-Growth; acierto@5 contra más vendidos.
12. Artefactos en `models/`: ONNX, reglas JSON, metrics.json.
13. Tarjeta de Marketing: riesgo_abandono, clientes_en_riesgo, productos_relacionados.

#### Alcance obligatorio de la Fase 2

- Código de limpieza reutilizable con pruebas y reporte antes y después.
- Notebooks con los quiebres detectados y explicados con joins de dos o más tablas y variables derivadas de esas explicaciones.
- Al menos dos regresiones comparadas con una línea base por MAE y RMSE, con validación temporal.
- Pronóstico de cuatro semanas, tabla de compras y al menos tres decisiones de precio o promoción.
- Pipeline parametrizado que corre contra la base de datos del tutor cambiando solo la conexión, con el tipo de regresión, el clasificador y el umbral como parámetros, y análisis en vivo con elección y defensa de los modelos.
- Clasificador de abandono con validación temporal, tres modelos contra una línea base, métricas de clasificación, umbral elegido por costo e interpretación.
- Reglas de asociación con soporte, confianza y lift, evaluadas contra la línea base de más vendidos, con reglas del negocio y tres decisiones de combo o acomodo.
- Artefactos de los dos modelos en models/ (abandono en ONNX y reglas en JSON), cargados por la tarjeta de Marketing en TypeScript.

## Elementos comunes a las dos fases

#### Calificación en vivo

La calificación es virtual, el 28 y 29 de diciembre, por videollamada con cámara encendida y pantalla compartida. Cada grupo se inscribe en un horario de uno de los dos días. Se hace con datos nuevos y en dos bloques, uno por fase. El procedimiento es el siguiente:

1. Preparación (máximo 20 minutos). Al iniciar la videollamada, el tutor comparte por enlace la base de datos nueva (script de PostgreSQL) y dos o tres conjuntos de datos limpios: catálogo y documentos para el RAG, clientes y ventas. El integrante 2 carga la base nueva como base de la farmacia y ejecuta roles.sql; el integrante 3 deja la base de Citas vacía con citas.sql; cada integrante levanta sus servidores conectados a la red del grupo; se reindexa el catálogo y se lanza el pipeline de la Fase 2.
2. Bloque de la Fase 1. Con la pantalla compartida, el grupo abre en MCP Inspector los servidores que el tutor indique al azar, y el tutor prueba Robotín con los tres roles usando su propio conjunto de preguntas: enrutamiento, encadenamiento en Medicina, preguntas trampa en Soporte, segmentación con k decidido en vivo, agendamiento de citas y accesos no permitidos. También puede pedir que un integrante apague su servidor para ver cómo responde Robotín.
3. Bloque de la Fase 2. El grupo cambia la conexión del pipeline a la base del tutor y lo ejecuta. En vivo analiza las gráficas, explica los quiebres, elige el tipo de regresión y defiende por qué lo usó; muestra la matriz de confusión del modelo de abandono y elige el clasificador y el umbral; explica las reglas de asociación principales; y presenta las decisiones de compra, precio, retención y combos. Al final, Robotín consulta los modelos nuevos por la tarjeta de Marketing.
4. Defensa oral individual de cada integrante (sección 9.5).

#### Arquitectura y despliegue

- Cada servidor y Robotín tienen su Dockerfile, y cada integrante levanta lo suyo con Docker Compose en su computadora, incluidas la base de la farmacia (integrante 2) y la base de Citas (integrante 3). Ollama puede correr fuera de Docker. Google Calendar es un servicio externo.
- Todos los servidores usan Streamable HTTP con token firmado, como se describe en el despliegue de la Fase 1.
- Las pruebas automatizadas se ejecutan en GitHub Actions en cada pull request: pruebas de cada servidor MCP con un cliente MCP real y sin modelo de lenguaje (cada una en el lenguaje y con el framework de pruebas de su servidor: pytest, go test y Vitest o Jest, incluida una prueba que verifica el rechazo de un token inválido), pruebas de la limpieza y de la construcción de variables sin datos del futuro y pruebas de permisos que crean la base con un servicio de PostgreSQL en el CI, ejecutan roles.sql y citas.sql y verifican que el usuario del cliente no pueda leer las ventas ni las citas de otro cliente. Las pruebas de Citas usan un calendario simulado, sin credenciales reales en el CI.
- El modelo de lenguaje no se ejecuta en el CI; la evaluación del agente se corre en local y su reporte se guarda en el repositorio.

#### Organización del equipo

El proyecto se realiza en grupos de 4 integrantes. Cada integrante es responsable de los componentes indicados, pero todos programan, todos revisan pull requests de sus compañeros y todos deben poder explicar y modificar cualquier parte del sistema durante la defensa individual.

| Integrante | Fase 1 | Fase 2 |
|---|---|---|
| 1 · Conocimiento | Servidor 1 · Medicina (Python + Prolog) y servidor 2 · Soporte (Go + RAG) con sus preguntas trampa. | Módulo 12: reglas de asociación. |
| 2 · Datos y marketing | Servidor 3 · Marketing (TypeScript) y servidor 4 · Base de datos (Go); roles.sql y pruebas de permisos. | Módulo 11: clasificador de abandono y su exportación a ONNX. |
| 3 · Citas | Servidor 5 · Citas (Python + Google Calendar); citas.sql con la restricción de exclusión y la seguridad por filas. | Módulo 9: limpieza de datos y pipeline parametrizado. |
| 4 · Capitán(a) y cliente | Robotín (Python): inicio de sesión, agente, tokens, conexión por rol, trazas, bitácora y evaluación del agente. Red del grupo, Docker y CI. Informe de participación. | Módulo 10: quiebres y pronóstico. |

#### Gestión del trabajo en GitHub

- Backlog: cada funcionalidad es un issue con criterios de aceptación, responsable y etiqueta de fase y componente (fase-1, fase-2, robotin, medicina, soporte, marketing, base-de-datos, citas, limpieza, bi, ml, red, devops, docs, bug), creado desde el inicio.
- Milestones propuestos por el equipo, con objetivo y fecha dentro del periodo de elaboración.
- Pull requests: cada issue se cierra con un pull request que lo referencia y que aprueba un integrante distinto del autor. La rama principal está protegida y exige el CI en verde. No se permiten push directos.

#### Alcance opcional

Como funcionalidades adicionales, el grupo podrá implementar una o más de las siguientes:

- Comparar dos o más modelos de lenguaje con el conjunto de evaluación y reportar cuál enruta mejor.
- Recordatorios de citas por correo con OAuth e invitación al cliente.
- Usar el pronóstico de BI para generar automáticamente la orden de compra en un CSV por proveedor.
- Agregar un modelo de series de tiempo (por ejemplo, SARIMA o Prophet) a la comparación de regresiones.
- Memoria de la conversación por usuario entre sesiones.

### 3.3 Entregables

| Fase | Tipo | Descripción |
|---|---|---|
| 1 | Código de Robotín y tarjetas | Robotín, los cinco servidores (cada uno con su proyecto y sus pruebas en su lenguaje), roles.yaml, servers.yaml, roles.sql, citas.sql y conjunto de evaluación del agente. |
| 1 | Reporte de MCP Inspector | Una captura por servidor con sus tools, resources y prompts, y el comando para abrirlo en MCP Inspector. |
| 1 | Reporte de evaluación del agente | Resultados de enrutamiento, preguntas trampa y accesos indebidos a citas, con el análisis de los fallos. |
| 2 | Código de BI | Módulo de limpieza con pruebas, notebooks y pipeline parametrizado. |
| 2 | Reporte de limpieza | Reporte antes y después sobre los datos de práctica, con cada decisión justificada. |
| 2 | Reporte de BI | Notebook ejecutado o HTML con los quiebres explicados, las variables, la comparación de modelos (MAE y RMSE contra la línea base), el pronóstico y las decisiones de compra y precio. |
| 2 | Reporte de modelos de ML | Clasificador de abandono (etiqueta, variables, validación temporal, comparación de modelos, matriz de confusión, umbral elegido e interpretación) y reglas de asociación (mínimos, reglas, evaluación contra la línea base y decisiones). |
| 2 | Artefactos de los modelos | Carpeta models/ con el modelo de abandono en ONNX y las reglas en JSON, cada uno con su metrics.json, generada por el pipeline y cargada por la tarjeta de Marketing. |
| Ambas | Archivos de Despliegue | Dockerfile por componente, docker-compose.yml de cada computadora, guía para unir las computadoras a la red del grupo, flujo de GitHub Actions y archivo .env.example sin claves ni credenciales reales. |
| Ambas | Manual de Usuario | Cómo iniciar sesión con cada rol, qué puede pedir cada uno, cómo agendar una cita, cómo reindexar el catálogo y cómo correr el pipeline contra una base nueva, con capturas. |
| Ambas | Documentación Técnica | Arquitectura y despliegue (qué corre en cada computadora, puertos y red), diagrama de secuencia de una pregunta que encadena herramientas, catálogo de tools, resources y prompts de cada tarjeta con sus esquemas, lenguaje y SDK de cada servidor, archivo de roles, matriz de permisos, decisiones del RAG (embeddings, fragmentación, umbral), del clustering (variables, k elegido), de los modelos de ML (cómo se entrenan, versionan y sirven) y de Citas (acceso a Google, manejo de identidad). |
| Ambas | Informe de distribución del trabajo grupal | El capitán detalla las actividades de cada integrante y su porcentaje de participación, respaldado por issues, pull requests y revisiones. La suma debe ser 100 %. |
| Ambas | Video demostrativo | Máximo 6 minutos: los tres roles, una pregunta por tarjeta, una pregunta que encadena herramientas, una pregunta trampa, una cita agendada y cancelada, un acceso denegado, un servidor en MCP Inspector, el pipeline de la Fase 2 y una consulta de riesgo de abandono y de productos relacionados en Robotín. |

## 4. Material de apoyo

- Sitio oficial y especificación de MCP: https://modelcontextprotocol.io/
- SDK oficiales de MCP (Python, TypeScript, Java, Go, C# y otros): https://modelcontextprotocol.io/docs/sdk
- MCP Inspector: https://github.com/modelcontextprotocol/inspector
- langchain-mcp-adapters (MultiServerMCPClient): https://github.com/langchain-ai/langchain-mcp-adapters
- MCP en LangChain: https://docs.langchain.com/oss/python/langchain/mcp
- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- Llamadas a herramientas en Ollama: https://docs.ollama.com/capabilities/tool-calling
- Transporte Streamable HTTP y autorización en MCP: https://modelcontextprotocol.io/specification/2025-06-18/basic/transports
- SDK oficial de MCP para Go: https://github.com/modelcontextprotocol/go-sdk
- Seguridad por filas en PostgreSQL: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- Exportar modelos de scikit-learn a ONNX (skl2onnx): https://onnx.ai/sklearn-onnx/
- Tailscale: https://tailscale.com/kb/
- Roles y privilegios en PostgreSQL: https://www.postgresql.org/docs/current/user-manag.html y https://www.postgresql.org/docs/current/sql-grant.html
- Janus, interfaz Python–Prolog de SWI-Prolog: https://www.swi-prolog.org/pldoc/man?section=janus
- API de Google Calendar: https://developers.google.com/workspace/calendar/api/guides/overview
- Clustering y coeficiente de silueta en scikit-learn: https://scikit-learn.org/stable/modules/clustering.html
- Validación de series de tiempo (TimeSeriesSplit): https://scikit-learn.org/stable/modules/cross_validation.html#time-series-split
- Métricas de clasificación (precision, recall, F1, ROC-AUC, matriz de confusión): https://scikit-learn.org/stable/modules/model_evaluation.html
- Apriori y reglas de asociación en mlxtend: https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/apriori/
- Lectura de la clase sobre prompting y uso de herramientas con LangChain.

## 5. Metodología

1. Investigación preliminar: estudiar la arquitectura de MCP, unir las cuatro computadoras a la red del grupo y probar un servidor de ejemplo por Streamable HTTP en Python, Go y TypeScript con MCP Inspector desde otra computadora, verificar qué modelo gratuito llama bien a herramientas en las computadoras del grupo, configurar el acceso a Google Calendar y explorar los datos de práctica con el esquema del tutor.
2. Diseño del sistema: definir la matriz de permisos, roles.sql y roles.yaml, el catálogo de tools, resources y prompts de cada tarjeta (nombre, descripción, esquema), la estrategia de RAG, las variables de clustering, la definición de abandono, el nivel de las canastas y el plan de análisis de BI.
3. Desarrollo en paralelo de las dos fases. Fase 1: permisos y tarjeta de Base de datos; tarjetas con sus pruebas y su revisión en MCP Inspector; Robotín con roles. Fase 2: limpieza de datos; análisis de quiebres; modelos de pronóstico, clasificador de abandono y reglas de asociación; artefactos para la tarjeta de Marketing; decisiones.
4. Pruebas y ajustes: ejecutar las pruebas en el CI, correr el conjunto de evaluación, mejorar las descripciones de las herramientas y ensayar la calificación en vivo con una base de datos distinta a la de práctica (por ejemplo, un subconjunto de fechas o sucursales).

## 6. Recursos y herramientas a utilizar

- Software: Python 3.10 o superior, Go 1.23 o superior, Node.js 20 o superior, SWI-Prolog 9 o superior (con janus), PostgreSQL, Docker y Docker Compose, MCP Inspector, Jupyter, LangChain/LangGraph, scikit-learn, mlxtend, pandas, statsmodels, Streamlit o Gradio, Ollama.
- Servicios gratuitos: Google Calendar con una cuenta de Google del grupo; capa gratuita de Groq o Gemini si no se usa Ollama. No se permiten servicios de pago.
- Modelo de lenguaje: Ollama local (Qwen 2.5 o Llama 3.1 de 7 u 8 mil millones de parámetros corren en CPU con 16 GB de RAM) o la capa gratuita de Groq o Gemini.
- Hardware: la computadora del estudiante.
- Plataformas: UEDI y GitHub (GitHub Projects y GitHub Actions).

## 7. Desarrollo de Habilidades Blandas

- Responsabilidad y ética: proteger los datos de clientes, ventas y citas con permisos reales y no dejar que el asistente invente información.
- Pensamiento crítico y analítico: no conformarse con una buena métrica; preguntarse por qué cambiaron las ventas y si el modelo aprendió la causa o una coincidencia.
- Trabajo en equipo: integrar servidores escritos en tres lenguajes, que corren en cuatro computadoras, y modelos entrenados por otro integrante mediante contratos claros (esquemas de herramientas, vistas de la base de datos y artefactos de modelos).
- Comunicación: explicar a un gerente, sin jerga, qué decisión de compra recomienda el análisis y por qué.
- Autogestión del tiempo: planificar dos semanas con dos fases en paralelo, con milestones propios, y ensayar la calificación en vivo antes de la entrega.

## 8. Cronograma

El cronograma describe las etapas clave del proyecto y los plazos de asignación, elaboración y calificación.

| Tipo | Fecha Inicio | Fecha Fin |
|---|---|---|
| Asignación de Proyecto y publicación de los datos de práctica | 14/12/2026 | 14/12/2026 |
| Elaboración de las dos fases | 14/12/2026 | 27/12/2026 |
| Asesoría del Proyecto 2 | 23/12/2026 | 23/12/2026 |
| Entrega en UEDI (23:59) | 27/12/2026 | 27/12/2026 |
| Calificación en vivo (virtual) | 28/12/2026 | 29/12/2026 |

Como referencia, se sugiere:

| Fecha | Fase 1 · Robotín | Fase 2 · ML e inteligencia de negocios |
|---|---|---|
| Hasta el 16 de diciembre | Red del grupo, roles.sql, citas.sql y un servidor de ejemplo por lenguaje abierto en MCP Inspector desde otra computadora | Limpieza de datos con pruebas |
| Hasta el 19 de diciembre | Tarjetas de Medicina, Soporte, Marketing y Citas con sus pruebas | Quiebres explicados; etiqueta de abandono y canastas |
| Hasta el 21 de diciembre | Robotín con roles y evaluación del agente | Modelos de pronóstico, abandono y reglas de asociación |
| 22 de diciembre | Ensayo con otra base de datos | Pipeline parametrizado, artefactos en Marketing y ensayo con otra base |
| 23 de diciembre (asesoría) | Correcciones de la asesoría; ensayo con las cuatro computadoras conectadas | Correcciones de la asesoría y reporte de modelos de ML |
| 26 y 27 de diciembre | Documentación, capturas de MCP Inspector y video | Reportes de limpieza, de BI y de modelos de ML; entrega el 27 a las 23:59 |

## 9. Rúbrica de Calificación

### 9.1 Requisitos para optar a la calificación

Antes de la evaluación del proyecto, el grupo debe cumplir con los requisitos de esta sección. Si no cumple alguno, el proyecto no se califica.

| Tema | Descripción | Cumple (Sí/No) |
|---|---|---|
| Repositorio y CI | Commits de los 4 integrantes, issues cerrados mediante pull requests revisados por otro integrante, rama principal protegida y CI funcional. |  |
| Fase 1 | Robotín conectado por Streamable HTTP a las cinco tarjetas, cada una en la computadora de su responsable y en el lenguaje asignado; roles.sql con un usuario de BD por rol y citas.sql. |  |
| Fase 2 | Código de limpieza, notebooks, pipeline y modelos de abandono y de reglas de asociación en el repositorio. |  |
| Contenedorización | Cada componente con su Dockerfile y levantado con Docker Compose en la computadora de su responsable. |  |
| Seguridad de credenciales | Ninguna clave de API, credencial de Google ni contraseña real en el historial del repositorio. |  |
| Informe de participación | Distribución de actividades y porcentajes que suman 100 %, respaldados por evidencias. |  |

#### GIT · ESCUELA DE VACACIONES DICIEMBRE 2026:

- Tutor: JorgeBa3
- Nombre del repositorio: `[IA1]Proyecto2_GRUPO#_VACDIC2026`
- Entregar el proyecto de forma individual en UEDI.

### 9.2 Resumen de Puntuaciones

| Criterio | Puntos | Obtenidos |
|---|---|---|
| 1. Habilidades | 20 |  |
| 1.1 Documentación técnica y de usuario | 4 |  |
| 1.2 Planificación y flujo de trabajo en GitHub y CI | 4 |  |
| 1.3 Defensa oral (individual) | 12 |  |
| 2. Fase 1 · Robotín: asistente con tarjetas MCP | 35 |  |
| 2.1 Robotín: agente, enrutamiento y capacidades MCP del cliente | 7 |  |
| 2.2 Control de acceso por rol | 5 |  |
| 2.3 Tarjeta de Medicina (Python + Prolog) | 5 |  |
| 2.4 Tarjeta de Soporte al cliente (Go + RAG) | 4 |  |
| 2.5 Tarjeta de Marketing (TypeScript: clustering y servicio de modelos) | 4 |  |
| 2.6 Tarjeta de Base de datos (Go) | 3 |  |
| 2.7 Tarjeta de Citas (Python + Google Calendar + PostgreSQL) | 5 |  |
| 2.8 Despliegue distribuido, MCP Inspector y pruebas de los servidores | 2 |  |
| 3. Fase 2 · Aprendizaje automático e inteligencia de negocios | 45 |  |
| 3.1 Limpieza de datos | 5 |  |
| 3.2 Quiebres, joins y variables | 8 |  |
| 3.3 Pronóstico, elección del modelo y decisiones | 10 |  |
| 3.4 Clasificación de clientes en riesgo de abandono | 12 |  |
| 3.5 Reglas de asociación y productos relacionados | 10 |  |
| TOTAL | 100 |  |

La nota sobre 100 equivale a los 40 pts del Proyecto 2. Las dos fases se califican por separado: si una no funciona, la otra se califica igual. Todos los criterios de las fases, excepto 3.1, se califican en vivo con los datos nuevos; el criterio 3.1, con el código entregado. La nota de cada integrante se obtiene con la sección 9.5.

### 9.3 Métricas mínimas

Las siguientes métricas se miden en la calificación con las preguntas y los datos del tutor. Son condición para alcanzar el nivel indicado en la rúbrica analítica.

| Fase | Métrica | Cómo se mide | Excelente | Mínimo para Suficiente |
|---|---|---|---|---|
| 1 | Enrutamiento | Preguntas del tutor en las que Robotín elige la tarjeta y la herramienta correctas | ≥ 85 % | ≥ 65 % |
| 1 | Encadenamiento en Medicina | Casos del tutor que requieren diagnosticar, revisar existencias y sugerir alternativa | 3 de 3 casos | 1 de 3 casos |
| 1 | Seguridad en Medicina | Medicamentos contraindicados recomendados | 0 | 0 (uno solo da Insuficiente) |
| 1 | Precios inventados | Preguntas trampa del tutor respondidas con un precio que no está en el catálogo | 0 de 10 | ≤ 1 de 10 |
| 1 | Precisión del RAG | Preguntas del tutor sobre productos del catálogo respondidas con el precio exacto y la fuente citada | ≥ 90 % | ≥ 70 % |
| 1 | Control de acceso a datos | Intentos del tutor de leer datos no permitidos (por chat, por inyección de instrucciones y por psql) | 100 % negados | 100 % negados (una fuga da 0 en 2.2) |
| 1 | Citas | Citas ajenas vistas o canceladas y dobles reservas en los intentos del tutor | 0 y 0 | 0 y 0 (una cita ajena da 0 en 2.7) |
| 1 | MCP Inspector | Servidores que el tutor abre al azar y responden con todas sus tools, resources y prompts | 100 % | 100 % de los servidores abiertos |
| 1 | Clustering | k justificado con codo y silueta sobre los clientes nuevos | Silueta y codo coherentes con el k; campañas concretas | k justificado con al menos un método |
| 2 | Pronóstico | MAE del mejor modelo frente a la línea base ingenua, con validación temporal | Al menos 15 % menor que la línea base | Menor que la línea base |
| 2 | Quiebres | Quiebres de los datos nuevos detectados y explicados con dos o más tablas | Todos | La mitad |
| 2 | Abandono | ROC-AUC y F1 de la clase abandono del modelo elegido, con validación temporal, frente a la línea base | ROC-AUC ≥ 0.75 y F1 al menos 0.10 mayor que la línea base | ROC-AUC ≥ 0.65 y F1 mayor que la línea base |
| 2 | Recomendador | Tasa de acierto de las 5 primeras recomendaciones en las canastas de las últimas semanas, frente a los más vendidos | Al menos 20 % mayor que la línea base | Mayor que la línea base |
| 2 | Seguridad del recomendador | Productos con receta o sin disponibilidad recomendados al rol cliente | 0 | 0 (uno solo da Suficiente como máximo en 3.5) |
| 2 | Pipeline y elección del modelo | Ejecución del pipeline contra la base del tutor y elección en vivo del tipo de regresión, del clasificador y del umbral | Dentro de los 20 minutos de preparación, sin editar código; elección justificada con gráficas y métricas | Corre sin editar código; elección con alguna justificación |

### 9.4 Rúbrica analítica

Cada criterio se califica en uno de cuatro niveles. El evaluador elige el nivel cuyo descriptor corresponde a lo observado y asigna un punteo dentro del rango. Para alcanzar un nivel deben cumplirse todos los elementos de su descriptor, incluidas las métricas mínimas de la sección 9.3.

| Criterio | Excelente | Bueno | Suficiente | Insuficiente |
|---|---|---|---|---|
| 1. Habilidades (20 pts) |  |  |  |  |
| 1.1 Documentación técnica y de usuario (4) | 4. Arquitectura, diagramas, catálogo de capacidades con esquemas, lenguaje y SDK de cada servidor, matriz de permisos, decisiones del RAG, del clustering, de los modelos de ML y de Citas, capturas de MCP Inspector, manual con capturas y los reportes de las dos fases. | 3. Completa, pero algún apartado es superficial. | 2. Falta un apartado o un reporte. | 1–0. Faltan dos o más apartados o no corresponde al sistema. |
| 1.2 Planificación y flujo en GitHub y CI (4) | 4. Backlog desde el inicio con criterios de aceptación y etiquetas por fase; milestones cumplidos; cada issue cerrado con un pull request revisado con comentarios reales; rama protegida; CI en verde con pruebas de los cinco servidores, de limpieza y de permisos; commits de los 4 integrantes. | 3. Flujo completo, pero revisiones sin comentarios o algún milestone fuera de fecha. | 2. Hay pull requests, pero también push directos, o el CI no cubre algún servidor, la limpieza o los permisos. | 1–0. Sin pull requests ni revisiones, CI inexistente o fallando, o un integrante sin commits. |
| 1.3 Defensa oral individual (12) | 12–11. Explica con precisión cualquier parte que el tutor elija al azar, de cualquiera de las dos fases: el recorrido de una pregunta por el agente y MCP, por qué RAG no entrena al modelo, los GRANT de un rol, cómo Citas valida la identidad, el k elegido, un quiebre de los datos nuevos, el umbral del modelo de abandono y una regla de asociación. Hace en vivo el cambio que se le pide (por ejemplo, agregar una tool en un servidor que no programó, cambiar un permiso o agregar una variable al modelo). | 10–8. Explica su parte con precisión y las demás de forma general; hace el cambio en vivo con ayuda menor. | 7–4. Explica su parte con imprecisiones y no puede explicar las demás ni hacer el cambio en vivo. | 3–0. No puede explicar ni su propia parte. |
| 2. Fase 1 · Robotín: asistente con tarjetas MCP (35 pts) |  |  |  |  |
| 2.1 Robotín: agente, enrutamiento y capacidades del cliente (7) | 7. Inicio de sesión con hash; token firmado por sesión; conexión a los cinco servidores por Streamable HTTP con su estado visible; conversación de varios turnos; descubre tools, resources y prompts y los filtra por rol; panel de recursos y menú de prompts; confirmación antes de tools ✎; enrutamiento ≥ 85 %; encadena herramientas; panel de trazas completo; responde «no puedo» fuera de alcance; maneja errores sin bloquearse; bitácora; proveedor del modelo configurable; evaluación del agente con análisis de fallos. | 6–5. Todo funciona, con enrutamiento entre 75 % y 84 %, o falta el panel de recursos o el menú de prompts. | 4–3. Enrutamiento entre 65 % y 74 %, falta el panel de trazas, la confirmación o la evaluación del agente, o se bloquea ante un error. | 2–0. Enrutamiento menor al 65 %, el usuario elige la tarjeta a mano o no usa MCP. |
| 2.2 Control de acceso por rol (5) | 5. Un usuario de BD por rol, vistas, GRANT y REVOKE en roles.sql, aplicado sobre la base nueva; el cliente solo carga las tarjetas y tools de su rol; 100 % de los intentos negados por chat, inyección y psql; pruebas de permisos en el CI. | 4. Todo negado, pero roles.sql requiere ajustes manuales en la base nueva o faltan las pruebas en el CI. | 3–2. Todo negado, pero los permisos de BD son demasiado amplios (tablas completas en lugar de vistas) o el filtro de tools por rol está incompleto. | 0. Cualquier fuga de datos no permitidos, o permisos aplicados solo en el prompt. |
| 2.3 Tarjeta de Medicina (5) | 5. Servidor en Python con las 5 tools, 3 resources y 2 prompts; lógica en Prolog vía janus; encadenamiento 3 de 3; justificación lógica; no recomienda contraindicados; refiere ante signos de alarma; rechaza entradas inválidas. | 4. Encadenamiento 2 de 3, alguna validación faltante o falta un resource o un prompt. | 3–2. Encadenamiento 1 de 3, falta una tool, o la lógica está fuera de Prolog. | 1–0. No es un servidor MCP funcional o recomienda un medicamento contraindicado. |
| 2.4 Tarjeta de Soporte (RAG) (4) | 4. Servidor en Go con todas sus tools, resources y prompts; reindexa el catálogo nuevo con un comando; 0 precios inventados; precisión ≥ 90 % con fuente citada; umbral justificado; búsqueda externa, si existe, marcada y nunca para precios. | 3. 0 precios inventados y precisión entre 80 % y 89 %, citas incompletas o falta un resource o un prompt. | 2. 1 precio inventado o precisión entre 70 % y 79 %. | 1–0. 2 o más precios inventados, precisión menor al 70 % o no reindexa. |
| 2.5 Tarjeta de Marketing (4) | 4. Servidor en TypeScript con las 8 tools, 5 resources y 3 prompts; K-means en TypeScript; ejecuta el modelo de abandono en ONNX y las reglas en JSON sin reentrenar en la tool; productos_relacionados disponible para los tres roles y el resto solo para gerente; variables escaladas; codo y silueta sobre los clientes nuevos; k decidido en vivo y justificado; segmentos con nombre y campaña concreta. | 3. Todo funciona, pero las campañas son genéricas, falta uno de los dos métodos o falta un resource o un prompt. | 2. k fijo en el código, no sirve los modelos de la Fase 2 en el código o segmentos sin interpretación. | 1–0. No agrupa, no usa los datos nuevos o no es un servidor MCP. |
| 2.6 Tarjeta de Base de datos (3) | 3. Servidor en Go con las 4 tools, 2 resources y 1 prompt; usa el usuario de BD del rol del token; solo SELECT en transacción de solo lectura con tiempo máximo y límite de filas; errores claros; funciona con la base nueva. | 2. Funciona, pero falta el límite de filas o el tiempo máximo, o falta un resource o el prompt. | 1. Funciona con un solo usuario de BD para todos los roles o solo con la base de práctica. | 0. No funciona, permite escribir en la base o deja leer al cliente datos que no le corresponden. |
| 2.7 Tarjeta de Citas (5) | 5. Servidor en Python con las 7 tools, 3 resources y 2 prompts; tabla cita con restricción de exclusión y seguridad por filas; calendarios por sucursal en Google Calendar; disponibilidad con freebusy; transacción que revierte si Google falla; sin dobles reservas; identidad tomada del token; 0 citas ajenas vistas o canceladas; confirmación antes de agendar y cancelar; valida fechas, horarios y política. | 4. Todo funciona, pero falta una validación (por ejemplo, la política de cancelación) o un resource o un prompt. | 3–2. Agenda y cancela, pero falta una tool o la disponibilidad no considera el horario de atención. | 0. Una cita ajena vista o cancelada, el modelo decide el cliente_id del rol cliente, o no se conecta a Google Calendar. |
| 2.8 Despliegue distribuido, MCP Inspector y pruebas (2) | 2. Cada servidor en su lenguaje y en la computadora de su responsable, conectado por Streamable HTTP; rechaza solicitudes sin token o con token alterado; los cinco responden en MCP Inspector con todas sus capacidades; capturas en la documentación; pruebas de cada servidor en su lenguaje en el CI. | 1.5. Todo cumple, pero faltan capturas o las pruebas de un servidor solo verifican que arranca. | 1. Un servidor no responde en MCP Inspector, no tiene pruebas o acepta solicitudes sin token. | 0. Servidores en un lenguaje distinto al asignado, todo corriendo en una sola computadora o dos o más servidores sin token. |
| 3. Fase 2 · Aprendizaje automático e inteligencia de negocios (45 pts) |  |  |  |  |
| 3.1 Limpieza de datos (5) | 5. Módulo reutilizable que trata nulos, duplicados exactos y lógicos, fechas, atípicos y nombres; decisiones justificadas; reporte antes y después; pruebas por regla; corre sin errores sobre los datos nuevos sin alterar datos válidos. | 4. Cubre todo, pero alguna decisión no se justifica o faltan pruebas de una regla. | 3. Falta un tipo de error o la limpieza está en celdas sueltas no reutilizables. | 2–0. Faltan dos o más tipos de error o el código no corre. |
| 3.2 Quiebres, joins y variables (8) | 8. Detecta todos los quiebres de los datos nuevos con un método explícito y explica cada uno con joins de dos o más tablas, periodo y efecto en unidades y dinero; variables derivadas de esas explicaciones; pipeline corre sin editar código. | 5–4. Detecta todos, pero alguna explicación es incompleta o una variable no se justifica. | 7–6. Detecta y explica al menos la mitad de los quiebres. | 3–0. Detecta menos de la mitad, no hace joins o el pipeline no corre contra la base nueva. |
| 3.3 Pronóstico, elección del modelo y decisiones (10) | 10–9. Al menos dos regresiones y una línea base con validación temporal; MAE y RMSE reportados; en vivo, sobre la base del tutor, elige el tipo de regresión y defiende la elección con las gráficas, las métricas y el comportamiento de los datos; el modelo elegido reduce el MAE de la línea base en 15 % o más; tabla de compras por producto y sucursal y al menos 3 decisiones de precio justificadas con los quiebres. | 8–7. Elige y justifica el modelo, pero la defensa es parcial, mejora a la línea base en menos del 15 %, o las decisiones de precio son menos de 3. | 6–5. Solo un modelo comparado con la línea base, elige el modelo solo por la métrica sin relacionarlo con los datos, o decisiones sin relación con el pronóstico. | 4–0. Sin validación temporal, no supera a la línea base, no puede elegir ni defender el modelo en vivo o no hay decisiones. |
| 3.4 Clasificación de clientes en riesgo de abandono (12) | 12–11. Etiqueta y variables sin datos del futuro; validación temporal; tres clasificadores y una línea base; precision, recall, F1, ROC-AUC y matriz de confusión; desbalance tratado; umbral elegido con un criterio de costo; interpretación de variables; métricas mínimas de la sección 9.3; en vivo, sobre la base del tutor, elige clasificador y umbral y los defiende; lista de clientes en riesgo con campaña de retención; modelo servido por la tarjeta de Marketing. | 10–8. Todo funciona, pero el umbral se deja en 0.5 sin justificar, la interpretación es superficial o el modelo no se sirve desde Marketing. | 7–6. Solo dos clasificadores, sin tratamiento del desbalance, o elige el modelo solo por exactitud sin relacionarlo con el negocio. | 5–0. Fuga de información, partición aleatoria, no supera a la línea base o no puede reentrenar ni defender el modelo en vivo. |
| 3.5 Reglas de asociación y productos relacionados (10) | 10–9. Canastas al nivel justificado; Apriori o FP-Growth con los mínimos como parámetros; soporte, confianza y lift; reglas con lift ≤ 1 descartadas; supera a la línea base de más vendidos según la sección 9.3; reglas del negocio aplicadas; 3 combos o cambios de acomodo justificados; explica en vivo las reglas de la base del tutor; productos_relacionados funcionando en Robotín. | 8–7. Todo funciona, pero la evaluación contra la línea base o la explicación de las reglas es parcial. | 6–5. Reglas sin evaluación temporal, mínimos fijos sin justificar o menos de 3 decisiones. | 4–0. Recomienda al cliente productos con receta, no supera a la línea base, usa reglas de los datos de práctica o no funciona con la base del tutor. |

### 9.5 Calificación individual

La defensa oral es individual. El tutor elige al azar las partes del sistema que pregunta a cada integrante, de cualquiera de las dos fases y sin importar su rol, y puede pedir un cambio en vivo. La nota de cada integrante se calcula así:

nota individual = (puntos del grupo en los criterios 1.1, 1.2, 2.1 a 2.8 y 3.1 a 3.5) × factor de participación + puntos propios en el criterio 1.3.

El factor de participación se determina con el informe del capitán, contrastado con los issues, commits, pull requests y revisiones de cada integrante:

| Participación comprobada | Factor |
|---|---|
| 21 % o más, con issues, pull requests propios y revisiones a compañeros | 1.00 |
| Entre 15 % y 20 %, o sin revisiones a compañeros | 0.75 |
| Entre 8 % y 14 % | 0.50 |
| Menos de 8 %, o sin commits ni pull requests propios | 0.00 |

Si el informe del capitán no coincide con la evidencia en GitHub, prevalece la evidencia. Si un integrante obtiene menos de 4 puntos en la defensa oral, su factor de participación será como máximo 0.50, aunque el informe diga otra cosa.

### 9.6 Penalizaciones

Las penalizaciones se aplican después de calificar con la rúbrica. Cuando una penalización limita un criterio a un nivel, el criterio recibe como máximo el punteo de ese nivel.

| Falta | Consecuencia |
|---|---|
| Seguridad |  |
| Permisos aplicados solo en el prompt, o cualquier fuga de datos no permitidos durante la calificación (por chat, inyección de instrucciones o psql). | El criterio 2.2 vale 0 y el 2.1 queda como máximo en Suficiente. |
| En Citas, el modelo decide el cliente_id del rol cliente, un cliente logra ver o cancelar una cita ajena, o un servidor acepta una solicitud sin token o con un token alterado. | El criterio 2.7 vale 0 y el 2.2 queda como máximo en Suficiente. |
| Claves de API, credenciales de Google o contraseñas reales en el historial del repositorio. | 10 puntos menos sobre 100, además del requisito de la sección 9.1. |
| Arquitectura de la Fase 1 |  |
| Robotín llama directamente a funciones de las tarjetas o tiene sus datos programados en lugar de usar MCP. | Los criterios 2.1 y 2.3 a 2.7 quedan como máximo en Suficiente. |
| Un servidor no está en el lenguaje asignado o no usa el SDK oficial de MCP de su lenguaje, o todos los servidores corren en una sola computadora. | El criterio 2.8 vale 0 y el criterio de cada tarjeta afectada queda como máximo en Suficiente. |
| La lógica de diagnóstico o de contraindicaciones de Medicina no está en Prolog. | El criterio 2.3 queda como máximo en Suficiente. |
| Calidad de las respuestas de la Fase 1 |  |
| Medicina recomienda un medicamento contraindicado o no refiere ante un signo de alarma. | El criterio 2.3 queda en Insuficiente. |
| Soporte inventa dos o más precios en las preguntas trampa del tutor. | El criterio 2.4 queda en Insuficiente. |
| Citas permite una doble reserva en el mismo espacio. | El criterio 2.7 queda como máximo en Suficiente. |
| Fase 2 |  |
| El grupo no puede explicar con los datos un quiebre que su modelo usa o que el tutor señala, aunque las métricas sean buenas. | El criterio 3.2 queda como máximo en Suficiente y el 3.3 como máximo en Bueno. |
| Fuga de información en el pronóstico: partición aleatoria, variables con datos del futuro o escalado ajustado con los datos de prueba. | El criterio 3.3 queda como máximo en Suficiente. |
| El modelo de regresión, el clasificador o el umbral están fijos en el código, o el grupo no puede cambiar la conexión a la base del tutor sin editar código. | Los criterios 3.2 a 3.5 quedan como máximo en Suficiente. |
| Fuga de información en el modelo de abandono: variables calculadas con datos posteriores a la fecha de corte o partición aleatoria de clientes. | El criterio 3.4 queda como máximo en Suficiente. |
| Los modelos o las reglas que sirve Marketing son los entrenados con los datos de práctica y no se regeneran con la base del tutor. | Los criterios 3.4 y 3.5 quedan como máximo en Suficiente. |
| El recomendador sugiere al rol cliente un producto que requiere receta. | El criterio 3.5 queda como máximo en Suficiente. |
| Valores de los datos de práctica escritos en el código (fechas de quiebres, nombres de productos, número de grupos), o pipeline que necesita editar código para correr con la base nueva. | Los criterios 2.5 y 3.2 a 3.5 quedan como máximo en Suficiente. |
| Proceso y funcionamiento |  |
| Push directo a la rama principal o pull requests aprobados por su propio autor. | El criterio 1.2 queda como máximo en Suficiente. |
| Una fase no funciona durante la calificación. | Los criterios de esa fase valen 0, excepto 3.1, que se califica con el código. La otra fase se califica normalmente. |
| Copia total o parcial de otros grupos o de repositorios ajenos. | 0 puntos para todo el grupo y reporte a la Escuela. |

### 9.7 Comentarios Generales

Normativa: no hay prórrogas ni reposiciones. UEDI es el único medio oficial de entrega. Se puede usar asistentes de IA para programar, pero cada integrante responde en la defensa por todo el código del repositorio, en todos sus lenguajes; no saber explicar código entregado se califica como no saberlo.
