<div align="center">

<img src="../robotin/app/robotin.svg" alt="Robotín" width="72" />

# Documentación de Robotín

[Portada](../README.md) · [Demostración](video/README.md) · [Manual de usuario](usuario/README.md) · [Manual técnico](tecnica/manual-tecnico.md)

</div>

## Por dónde empezar

| Quiero… | Recorrido |
|---|---|
| Ver el asistente en acción | [Video de 1:42](video/Robotin.mp4) · [Escenas y transcripción](video/README.md) · [Consulta encadenada](reportes/secuencia-encadenada.md) |
| Montar el sistema | [Instalación completa](tecnica/manual-tecnico.md#15-levantar-todo-el-sistema-de-principio-a-fin) · [Despliegue](../despliegue/README.md) · [Red](../despliegue/red/README.md) · [Google Calendar](tecnica/citas-google.md) |
| Entender los permisos | [Arquitectura](tecnica/arquitectura.md) · [Contrato JWT](tecnica/contrato-jwt.md) · [Vistas SQL](tecnica/vistas-sql.md) |
| Revisar la entrega | [Enunciado](enunciado/PR2_enunciado.md) · [PDF](enunciado/PR2_enunciado.pdf) · [Material del tutor](tutor/README_material_inicial.md) · [Verificación final](reportes/verificacion-final.md) |

## MCP Inspector

En la fase 1, las capturas muestran cómo probar las herramientas (**Tools**), leer los recursos (**Resources**) y obtener las plantillas de instrucciones (**Prompts**). El [catálogo MCP](tecnica/catalogo-mcp.json) reúne las capacidades publicadas por cada servidor.

| Tarjeta | Guía | Ejecución válida | Entrada inválida |
|---|---|---|---|
| Medicina | [Guía](capturas-inspector/medicina.md) | [Respuesta](capturas-inspector/medicina-tool-valida.png) | [Validación](capturas-inspector/medicina-tool-invalida.png) |
| Soporte | [Guía](capturas-inspector/soporte.md) | [Respuesta](capturas-inspector/soporte-tool-valida.png) | [Validación](capturas-inspector/soporte-tool-invalida.png) |
| Marketing | [Guía](capturas-inspector/marketing-base-datos.md) | [Respuesta](capturas-inspector/marketing-valida.png) | [Validación](capturas-inspector/marketing-invalida.png) |
| Base de datos | [Guía](capturas-inspector/marketing-base-datos.md) | [Respuesta](capturas-inspector/bd-valida.png) | [Validación](capturas-inspector/bd-invalida.png) |
| Citas | [Guía](capturas-inspector/citas.md) | [Respuesta](capturas-inspector/citas-tool-valida.png) | [Validación](capturas-inspector/citas-tool-invalida.png) |

[Pruebas de fase 1](reportes/pruebas-fase1.md) · [Evaluación del agente](reportes/evaluacion-agente.md) · [Ensayo distribuido](reportes/ensayo-distribuido-t58.md)

## Analítica y modelos

| Fase 2 | Implementación | Informe |
|---|---|---|
| M9 · Calidad de los datos | [Limpieza y pruebas](../analitica/limpieza/) | [Nulos, duplicados y descartes](reportes/limpieza.md) |
| M10 · Inventario | [Quiebres y pronóstico](../analitica/notebooks/10_quiebres.ipynb) | [Análisis de ventas](reportes/bi-modulo10.md) |
| M11 · Clientes | [Riesgo de abandono](../analitica/notebooks/11_abandono.ipynb) | [Evaluación del clasificador](reportes/abandono-modulo11.md) |
| M12 · Productos | [Reglas de asociación](../analitica/notebooks/12_reglas.ipynb) | [Evaluación de las reglas](reportes/reglas-modulo12.md) |

Para reproducir el análisis, consulta los [parámetros del pipeline](../analitica/README.md) y el [ensayo de ejecución](reportes/ensayo-pipeline.md). Las pruebas de integración cubren el [cambio de base](reportes/ensayo-base-alterna.md) y la [carga de modelos en Marketing](reportes/ensayo-marketing-modelos.md).

## Organización del equipo

[Distribución del trabajo](gestion/plan_distribucion.md) · [Convenciones](gestion/convenciones.md) · [Backlog](gestion/backlog.md) · [Kanban](gestion/kanban.md) · [Reuniones](gestion/reuniones.md) · [Participación](gestion/informe_participacion.md)
