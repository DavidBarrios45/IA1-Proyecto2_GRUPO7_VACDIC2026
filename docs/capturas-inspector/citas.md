# Citas en MCP Inspector

Las capturas muestran el servidor Citas autenticado como farmacéutico de la
sucursal 1, con PostgreSQL 16 y un calendario simulado. El puerto 18006 se usó
para aislar esta sesión de pruebas. El puerto del despliegue es 8005.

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
