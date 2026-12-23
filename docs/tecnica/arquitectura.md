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
| David | Robotín | Python, LangChain/LangGraph y Streamlit | `8501` |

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
se detallan en el [contrato de vistas SQL](vistas-sql.md). Los cinco servidores
ya publican sus capacidades funcionales. El [catálogo MCP](catalogo-mcp.json)
recoge los esquemas reales de entrada/salida, metadatos, recursos, plantillas
y argumentos de prompts, obtenidos mediante descubrimiento autenticado.
`roles_descubrimiento` indica los roles en los que se observó una capacidad;
la autorización de ejecución depende de `roles.yaml`, los controles del
servidor y los permisos de la base.

| Servidor | Tools | Recursos fijos y plantillas | Prompts |
|---|---:|---:|---:|
| Medicina | 5 | 3 | 2 |
| Soporte | 4 | 3 | 2 |
| Marketing | 8 | 5 | 3 |
| Base de datos | 4 | 2 | 1 |
| Citas | 7 | 3 | 2 |

Los Compose viven en [despliegue](../../despliegue/README.md). Medicina incluye
Janus para consultar la base de conocimiento SWI-Prolog, marketing lee los
artefactos con un montaje y Soporte conserva su índice en un volumen. Los dos
servicios PostgreSQL tienen almacenamiento independiente.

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

### Descubrimiento y caída de una tarjeta

En la [red privada](../../despliegue/red/README.md), un gerente puede
descubrir las cinco tarjetas. El [cliente](../../robotin/app/mcp_cliente.py)
crea una sesión por servidor y limita el tiempo de cada descubrimiento.
Este ejemplo muestra qué ocurre si Soporte falla al iniciar la sesión.

```mermaid
sequenceDiagram
    participant R as Robotín
    participant M as Medicina
    participant S as Soporte
    participant K as Marketing
    participant B as Base de datos
    participant C as Citas
    par Medicina
        R->>M: initialize y listas con JWT
        M-->>R: Capacidades
    and Soporte
        R->>S: initialize con JWT
        Note over R,S: Expira el tiempo de espera
    and Marketing
        R->>K: initialize y listas con JWT
        K-->>R: Capacidades
    and Base de datos
        R->>B: initialize y listas con JWT
        B-->>R: Capacidades
    and Citas
        R->>C: initialize y listas con JWT
        C-->>R: Capacidades
    end
    R->>R: Vacía las listas de Soporte y marca la tarjeta sin conexión
    R->>R: Filtra las cuatro tarjetas disponibles por rol
```

El filtro compara nombres de herramientas y prompts, URI de recursos y
plantillas. Si dos tarjetas ofrecen una herramienta con el mismo nombre,
el cliente antepone la clave del servidor y conserva el nombre original para
comprobar si requiere confirmación. La falta de Soporte impide consultar sus
políticas, pero el gerente aún puede consultar la agenda de Citas.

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

### Decisiones técnicas por módulo

- **Medicina:** las reglas y el conocimiento se mantienen en Prolog; el puente
  Python–Janus intercambia JSON. Las decisiones de diagnóstico, seguridad y
  contraindicaciones se resuelven por reglas; las existencias se consultan con
  token de servicio en Base de datos.
- **Soporte:** RAG sobre catálogo CSV y políticas Markdown, fragmentado por
  fila o sección con referencia a la fuente. Los embeddings se calculan con
  Ollama, y `chromem-go` persiste el índice vectorial local. Umbral, modelo y
  tamaño de fragmentos son configurables. Las preguntas sin coincidencia
  suficiente reciben una respuesta de falta de evidencia. Véase el
  [diseño de RAG](../../servidores/soporte/README.md).
- **Marketing:** las variables por cliente se estandarizan mediante Z-score.
  Se comparan la inercia y la silueta para el rango de `k`, se segmenta con el
  elegido y se devuelven los centroides en sus unidades originales. Las
  recomendaciones consumen reglas JSON y los riesgos de abandono un ONNX
  conforme al contrato de modelos. Véase el [servidor de Marketing](../../servidores/marketing/README.md).
- **M10:** las causas de quiebre se contrastan con abastecimiento, eventos,
  promociones y casos respiratorios mediante consultas SQL. El pronóstico
  semanal compara cuatro regresiones y dos líneas base con validación temporal;
  el modelo final es configurable. Las compras propuestas consideran demanda,
  stock de seguridad y existencias. Véase el [método](../../analitica/quiebres/README.md).
- **M11:** la etiqueta indica que el cliente no volvió a comprar durante
  el horizonte posterior al corte. Las variables usan solo la historia
  disponible en ese corte. La última ventana de etiquetas de entrenamiento
  debe terminar a más tardar en el corte de evaluación. Se comparan regresión
  logística, árbol, bosque y gradient boosting frente a una regla de recencia.
  ROC-AUC mide la separación entre clases. El umbral determina cuántos
  clientes se contactarán y se puede elegir por costo de falsos positivos
  y negativos. El [clasificador](../../analitica/abandono/README.md) exporta
  ONNX con probabilidades en una matriz y las métricas registran el orden
  de variables y el umbral que usa Marketing.
- **M12:** se construyen canastas por venta, se minan reglas con Apriori o
  FP-Growth y se descartan reglas con `lift <= 1`. Se evalúa temporalmente el
  recomendador top-5 frente a los ítems más vendidos. Los umbrales de soporte
  y confianza son parámetros. Véase el [método](../../analitica/reglas/README.md).

### Del entrenamiento a Marketing

El [orquestador](../../analitica/pipeline/ejecutar.py) entrega los CSV limpios
a M11 y M12 mediante `M9_DATOS_DIR`. M10 consulta también la base para
reconstruir la evidencia de los quiebres. La conexión viaja en el entorno
del kernel, fuera de los parámetros guardados por Papermill.

Tras verificar que existen los cuatro archivos y tienen contenido, el
orquestador bloquea el destino para otros publicadores, prepara copias y
reemplaza cada archivo por separado. Para evitar mezclar versiones, se
reinicia Marketing después de completar la publicación. El
[ensayo de consumo](../reportes/ensayo-marketing-modelos.md) contrasta
predicciones y recomendaciones antes y después del reinicio.

## Insumos por integrar

- Nicole aporta el reporte final de reglas de asociación (#59); los esquemas
  de Medicina y Soporte y las decisiones de RAG están integrados.
- Álvaro aporta el reporte del clasificador de abandono (#61). Ya se
  integraron la implementación y la exportación de M11 (#42 y #51). Los esquemas de Base de datos y Marketing, las decisiones de
  K-means y los permisos y vistas de Farmacia están integrados.
- David aporta la secuencia final de Robotín con los cinco servidores y los
  reportes de pronóstico y evaluación (#65 y #66). Los contratos
  `roles.yaml`, `servers.yaml` y el descubrimiento están integrados.
