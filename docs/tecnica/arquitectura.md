# Arquitectura técnica de Robotín

Robotín se ejecuta en la PC de David y consulta cinco tarjetas MCP por
Streamable HTTP a través de la red privada del equipo. Cada tarjeta valida
el JWT firmado por Robotín. Las bases de Farmacia y Citas son independientes.
La autorización de cada operación depende del rol del token y, cuando
corresponde, se refuerza con permisos en PostgreSQL.

## Distribución y contratos

| PC | Componente | Stack | Puerto y ruta |
|---|---|---|---|
| Álvaro | Medicina | Python, SDK MCP para Python, SWI-Prolog | `8001/mcp` |
| Álvaro | Soporte | Go, SDK MCP para Go, RAG local | `8002/mcp` |
| Nicole | Marketing | TypeScript, SDK MCP para TypeScript, ONNX y reglas JSON | `8003/mcp` |
| Nicole | Base de datos | Go, SDK MCP para Go, PostgreSQL | `8004/mcp`, PostgreSQL local `5433` |
| Enner | Citas | Python, SDK MCP para Python, psycopg y Google Calendar | `8005/mcp`, PostgreSQL local `5434` |
| David | Robotín | Python, LangChain/LangGraph | Puerto de la interfaz definido en el despliegue |

El [contrato JWT](contrato-jwt.md) fija el algoritmo, las identidades y la
matriz inicial por rol. Robotín restringe qué capacidades descubre y ejecuta
cada usuario. Las direcciones privadas se configuran por entorno y el JWT
se transmite mediante el encabezado `Authorization`.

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

Los esquemas MCP se exponen en las operaciones de descubrimiento. Las tres
herramientas de escritura requieren confirmación desde Robotín.

## Fase analítica

M9 lee cinco tablas en una transacción de solo lectura, valida claves e
importes, normaliza fechas y nombres y deja un reporte auditable de exclusiones.
El pipeline pasa los parámetros comunes a los notebooks de quiebres, abandono
y reglas con Papermill. Se preserva la conexión en el entorno local.
Marketing consume los [artefactos de abandono y reglas](../../models/README.md).

## Insumos por integrar

- Álvaro aporta esquemas efectivos de Medicina y Soporte, decisiones del índice
  RAG y el reporte de reglas de asociación (#59 corresponde a los
  insumos de Álvaro).
- Nicole aporta permisos y vistas de Farmacia, esquemas de Base de datos y
  Marketing, decisiones de K-means y el reporte de abandono (#61).
- David aporta la secuencia general de Robotín, `roles.yaml`, `servers.yaml`,
  configuración de red y los reportes de pronóstico y evaluación (#65 y #66).
