# Citas en MCP Inspector

Las capturas muestran el servidor Citas autenticado como farmacéutico de la
sucursal 1, con PostgreSQL 16 y un calendario simulado. El puerto 18006 se usó
para aislar esta sesión de pruebas. El puerto del despliegue es 8005.

## Reproducir

1. Levanta el servidor desde `servidores/citas/` según su README y genera un JWT
   de farmacéutico para la sucursal que usarás.
2. Ejecuta `npx @modelcontextprotocol/inspector`. En la versión actual, agrega
   el servidor con **Add Servers → Add manually**, transporte **streamable-http**
   y URL `http://127.0.0.1:8005/mcp`. Abre **Settings → Custom Headers** y agrega
   `Authorization` con valor `Bearer <JWT>`. Conserva el protocolo de negociación
   **Legacy (2025-11-25 handshake)** para este SDK. En la versión usada en las
   capturas, el encabezado se configura en **Authentication → Custom Headers**
   y requiere activar su interruptor.
3. Conecta y lista las herramientas, los recursos, las plantillas y los prompts.
   Ejecuta `consultar_disponibilidad` con un servicio de la sucursal y fecha futura
   cuando haya atención. Repite con un servicio inexistente. Lee
   `citas://politica-cancelacion` y obtén `agendar_guiado` con el servicio elegido.

## Evidencia

| Operación | Resultado |
|---|---|
| Descubrimiento MCP con JWT de farmacéutico | [Catálogo y esquema de la tool](citas-catalogo.png) |
| `consultar_disponibilidad` con servicio y fecha válidos | [Disponibilidad en intervalos de 20 minutos](citas-tool-valida.png) |
| `consultar_disponibilidad` con servicio inexistente | [Error de validación](citas-tool-invalida.png) |
| Listado de recursos y lectura de la política de cancelación | [Recursos, plantilla y respuesta](citas-recursos.png) |
| Listado de prompts y obtención de `agendar_guiado` | [Prompt con el argumento de servicio](citas-prompts.png) |

Cada rol tiene su propio catálogo. `mis_citas` se muestra con un token de
cliente. `agenda_sucursal` y el recurso de agenda se muestran con tokens
de personal autorizado.

[Documentación oficial de MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector).
