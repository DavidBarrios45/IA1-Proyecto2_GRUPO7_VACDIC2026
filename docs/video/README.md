# Robotín · Recorrido de dos minutos

[Ver o descargar el video en MP4](Robotin.mp4). Si GitHub solo ofrece la ficha del archivo, pulsa **Download raw file**. El texto de pantalla contiene toda la explicación. La música es instrumental.

## Índice y transcripción descriptiva

| Inicio | Cuenta o proceso | Demostración |
|---|---|---|
| 00:00 | Inicio | El formulario de Robotín solicita usuario y contraseña. |
| 00:07,5 | Cliente | La cuenta tiene Soporte, Marketing, Base de datos y Citas. |
| 00:15 | Soporte | «¿Qué formas de pago aceptan?» recupera la política de pagos. El documento menciona efectivo en quetzales y tarjetas. |
| 00:22,5 | Pregunta trampa | «¿Cuánto cuesta Vibranium-X?» El producto no figura en el catálogo y la herramienta evita ofrecer un precio aproximado. |
| 00:30 | Acceso denegado | PostgreSQL rechaza el conteo de ventas privadas con el rol cliente. |
| 00:37,5 | Citas | Se revisan los argumentos para agendar una asesoría en Zona 1 a las 10:00. |
| 00:45 | Reserva | La traza de alta muestra la cita 8, de 10:00 a 10:30. |
| 00:52,5 | Cancelación | La segunda confirmación cancela la misma cita. La traza devuelve el estado final. |
| 01:00 | Farmacéutico | La cuenta de Zona 1 tiene acceso a Medicina. |
| 01:07,5 | Medicina | «¿Hay vitamina C en Zona 1?» La tarjeta devuelve 52 unidades en la consulta de ejemplo. |
| 01:15 | Gerente | Las cinco tarjetas están disponibles. Marketing ofrece ocho herramientas. |
| 01:22,5 | Consulta encadenada | «¿Cuántas sucursales hay?» Robotín llama a `listar_vistas` y `consultar`. La base devuelve cuatro. |
| 01:30 | MCP Inspector | El gerente prueba `riesgo_abandono` con el cliente 15 en Marketing. |
| 01:37,5 | Pipeline | Se muestran el comando, los tiempos de M9 a M12 y la publicación de los cuatro archivos en una carpeta de ensayo. |
| 01:45 | Riesgo en Robotín | La probabilidad de abandono es 26,24 %, por debajo del umbral de 65 %. |
| 01:52,5 | Productos relacionados en Robotín | La regla de vitamina C y Vibranium-C tiene una confianza de 52,53 %. Es una asociación estadística de compras. |

## Procedencia

Se combinaron capturas de Robotín y MCP Inspector con salidas de llamadas
autenticadas desde el cliente MCP del proyecto. Los paneles oscuros presentan
esas salidas y un resumen de `tiempos.json` para facilitar la lectura.
Las pantallas pertenecen a sesiones distintas. La publicación del pipeline
se ensayó en un destino aislado. Las consultas de Marketing usan los
modelos que ya estaban activos en la red del equipo.

Se usaron los datos ficticios del proyecto. Los resultados pueden cambiar
al cargar otra base o al actualizar el catálogo. La demostración es académica
y no sustituye el criterio de un profesional de la salud.

La composición se realizó con [Hyperframes](https://github.com/heygen-com/hyperframes)
y música original de Sound. Se revisaron los cortes y el archivo codificado
para comprobar que las escenas animadas conservaran el movimiento.
