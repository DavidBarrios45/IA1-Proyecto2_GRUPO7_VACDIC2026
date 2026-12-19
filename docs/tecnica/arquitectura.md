# Arquitectura técnica de Robotín

Robotín se ejecuta en la PC de David y consulta cinco tarjetas MCP por
Streamable HTTP a través de la red privada del equipo. Cada tarjeta valida
el JWT firmado por Robotín. Las bases de Farmacia y Citas son independientes.
La autorización de cada operación depende del rol del token y, cuando
corresponde, se refuerza con permisos en PostgreSQL.

## Distribución y contratos

| PC | Componente | Stack | Puerto y ruta |
|---|---|---|---|
| Nicole | Medicina | Python, SDK MCP para Python, SWI-Prolog | `8001/mcp` |
| Nicole | Soporte | Go, SDK MCP para Go, RAG local | `8002/mcp` |
| Álvaro | Marketing | TypeScript, SDK MCP para TypeScript, ONNX y reglas JSON | `8003/mcp` |
| Álvaro | Base de datos | Go, SDK MCP para Go, PostgreSQL | `8004/mcp`, PostgreSQL local `5433` |
| Enner | Citas | Python, SDK MCP para Python, psycopg y Google Calendar | `8005/mcp`, PostgreSQL local `5434` |
| David | Robotín | Python, LangChain/LangGraph | Puerto de la interfaz definido en el despliegue |

El [contrato JWT](contrato-jwt.md) fija el algoritmo, las identidades y la
matriz inicial por rol. Las direcciones privadas se configuran por entorno
mediante [servers.yaml](../../robotin/config/servers.yaml) y el JWT se
transmite mediante el encabezado `Authorization`.

## Autenticación, descubrimiento y permisos

Robotín autentica al usuario con `robotin_auth` en la base de Farmacia de
Álvaro, consulta `farmacia.usuario_app` en modo de solo lectura y comprueba
el hash bcrypt. Firma JWT HS256 con los identificadores de la cuenta y los
renueva mientras la sesión siga activa. El modelo de lenguaje recibe el rol
y las herramientas disponibles. El cliente HTTP añade el JWT vigente a cada
solicitud fuera del alcance del modelo.

| Rol | Medicina | Soporte | Marketing | Base de datos | Citas |
|---|---|---|---|---|---|
| Cliente | — | Búsqueda, precio, políticas | Productos relacionados | Catálogo público | Servicios, disponibilidad, reservas propias |
| Farmacéutico | Cinco tools | Búsqueda, precio, políticas | Productos relacionados | Catálogo, inventario, sucursales y enfermedades | Reservas, agenda y asistencia de su sucursal |
| Gerente | Cinco tools | Búsqueda, precio, políticas, reindexación | Todas las tools | Vistas y tablas de negocio autorizadas | Servicios, disponibilidad y consulta de agenda |

La matriz resume el contrato de [roles.yaml](../../robotin/config/roles.yaml).
El cliente de Robotín descubre las tarjetas del rol en paralelo mediante
`MultiServerMCPClient`, consulta los recursos y prompts registrados y filtra
las herramientas por la lista permitida. Si una tarjeta no responde en ocho
segundos, se marca como no disponible y las demás siguen operativas.

El agente usa LangChain y LangGraph, con un máximo de ocho llamadas al modelo
por pregunta. El proveedor se elige con `LLM_PROVEEDOR` y `LLM_MODELO` y puede
tener Ollama como respaldo (`LLM_RESPALDO_MODELO`). El código admite Ollama,
Groq, Gemini y OpenRouter con modelos `:free`. Antes de ejecutar una
herramienta que modifica datos, el agente se detiene y Robotín pide la
confirmación del usuario. Cada llamada queda en el panel de trazas y en la
bitácora, y los recursos y prompts también se filtran por rol con
`roles.yaml`.

El servidor de Base de datos abre un pool PostgreSQL separado por rol. Los
permisos efectivos, incluyendo los tokens de servicio de Medicina y Marketing,
se detallan en el [contrato de vistas SQL](vistas-sql.md). Los servidores
Medicina, Soporte y Base de datos exponen actualmente las pruebas de estado
`estado_medicina`, `estado_soporte` y `estado_bd` (sin argumentos), con JWT.
Sus catálogos funcionales se completan en #25, #28 y #30. Marketing se
integra en #32. Las tools de estado sirven para validar el transporte y no
forman parte de la lista funcional de `roles.yaml`.

```mermaid
sequenceDiagram
    actor U as Usuario
    participant R as Robotín
    participant F as Farmacia PostgreSQL
    participant M as Servidores MCP del rol
    participant L as Modelo de lenguaje
    U->>R: Usuario y contraseña
    R->>F: Consulta cuenta con robotin_auth
    F-->>R: Cuenta, rol y hash bcrypt
    R->>R: Verifica contraseña y firma JWT
    R->>M: initialize y descubrimiento con JWT
    M-->>R: Capacidades disponibles
    R->>R: Filtra tools por roles.yaml
    U->>R: Pregunta
    R->>L: Conversación y esquemas permitidos
    L-->>R: Llamada a una tool de lectura
    R->>M: tools/call con JWT vigente
    M-->>R: Resultado autorizado
    R->>L: Resultado de la herramienta
    L-->>R: Respuesta
    R-->>U: Respuesta en español
```

## Secuencia de una reserva

```mermaid
sequenceDiagram
    actor U as Usuario
    participant R as Robotín
    participant C as Citas MCP
    participant P as PostgreSQL Citas
    participant G as Google Calendar
    U->>R: Solicita horario
    R->>C: consultar_disponibilidad con JWT
    C->>P: Lee horarios e intervalos ocupados
    C->>G: Consulta freeBusy
    C-->>R: Responde horarios disponibles
    R-->>U: Solicita confirmación
    U->>R: Confirma
    R->>C: agendar_cita con JWT
    C->>P: Inicia transacción, aplica RLS e inserta
    C->>G: Crea evento con ID privado de la cita
    alt Google confirma
        C->>P: COMMIT
        C-->>R: Devuelve el identificador
    else Google falla
        C->>P: ROLLBACK
        C-->>R: Devuelve un error de agenda
    end
```

## Citas

La identidad sale de los claims JWT. PostgreSQL recibe las variables locales de
transacción para controlar quién ve cada cita. La exclusión sobre el intervalo
activo y la sucursal protege contra reservas solapadas. Calendar ofrece
disponibilidad y sincronización de eventos sin nombres ni invitados. Los
identificadores visibles al cliente se consultan en PostgreSQL. La clave de
Google reside fuera del repositorio, en la PC de Enner.

| Capacidad | Entradas | Roles |
|---|---|---|
| `listar_servicios` | Ninguna | Los tres |
| `consultar_disponibilidad` | Servicio, sucursal, fecha local ISO | Los tres |
| `agendar_cita` | Servicio, sucursal, inicio ISO y cliente indicado por el farmacéutico | Cliente, farmacéutico |
| `mis_citas` | Ninguna | Cliente |
| `cancelar_cita` | ID de cita | Cliente, farmacéutico |
| `agenda_sucursal` | Sucursal y fecha local ISO | Farmacéutico, gerente |
| `registrar_asistencia` | ID de cita y booleano de asistencia | Farmacéutico |
| `citas://servicios`, `citas://politica-cancelacion` | Recursos JSON | Los tres |
| `citas://agenda/{sucursal}/{fecha}` | Plantilla de recurso JSON | Farmacéutico, gerente |
| `agendar_guiado` | Servicio | Cliente, farmacéutico |
| `resumen_agenda` | Sucursal y fecha | Farmacéutico, gerente |

Los esquemas MCP se exponen en las operaciones de descubrimiento. Los
argumentos `servicio` y `servicio_id` son cadenas; `sucursal` y `cita_id`
son enteros positivos (32 y 64 bits con signo, respectivamente). `fecha`
se valida como fecha ISO en las tools y la plantilla de recurso; `inicio`
es una fecha y hora ISO en la zona de Guatemala si no indica un desfase.
En la tool de reserva, `cliente_id` es opcional en el esquema y obligatorio
para el farmacéutico; para un cliente se usa la identidad del JWT.

| Herramienta | Esquema de respuesta (campos) |
|---|---|
| `listar_servicios` | Lista de servicios (`servicio_id`, `nombre`, `duracion_min`, `plazo_cancelacion_horas`, `horarios` con `sucursal_id`, `sucursal`, `dia_semana`, `desde`, `hasta`) |
| `consultar_disponibilidad` | Lista de horas de inicio ISO |
| `agendar_cita` | `cita_id`, `inicio`, `fin` |
| `mis_citas`, `agenda_sucursal` | Lista con `cita_id`, `cliente_id`, `sucursal_id`, `servicio_id`, `inicio`, `fin`, `estado`, `asistio` (booleano o nulo) |
| `cancelar_cita` | `cita_id`, `estado` |
| `registrar_asistencia` | `cita_id`, `asistio` |

Los recursos devuelven JSON. `citas://servicios` devuelve el catálogo;
`citas://politica-cancelacion` incluye `condiciones` y `plazos_horas` por
servicio; `citas://agenda/{sucursal}/{fecha}` devuelve la lista de citas.
Los prompts aceptan `servicio` (texto) o `sucursal` (entero) y `fecha`
(texto) y orientan las consultas sin modificar datos por sí mismos.
Las tres herramientas de escritura están marcadas con
`requiere_confirmacion` en sus metadatos MCP. Citas verifica nuevamente los
permisos en descubrimiento y ejecución, y PostgreSQL aplica RLS sobre los
registros. La integración de Calendar y sus pruebas reales se documentan en
[citas-google.md](citas-google.md).

## Fase analítica

M9 lee cinco tablas en una transacción de solo lectura, valida claves e
importes, normaliza fechas y nombres y deja un reporte auditable de exclusiones.
El pipeline pasa los parámetros comunes a los notebooks de quiebres, abandono
y reglas con Papermill. Se preserva la conexión en el entorno local.
Marketing consume los [artefactos de abandono y reglas](../../models/README.md).

## Insumos por integrar

- Nicole aporta los esquemas de Medicina y Soporte, las decisiones de RAG
  y el reporte de reglas de asociación (#59).
- Álvaro aporta los esquemas funcionales de Base de datos y Marketing, las
  decisiones de K-means y el reporte de abandono (#61). El contrato de
  permisos y vistas de Farmacia ya está integrado.
- David aporta la secuencia final de Robotín con los cinco servidores y los
  reportes de pronóstico y evaluación (#65 y #66). Los contratos
  `roles.yaml`, `servers.yaml` y el descubrimiento están integrados.
