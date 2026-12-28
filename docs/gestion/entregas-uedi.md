# Entregas individuales en UEDI

Enner confirmó el 26 de diciembre de 2026 que el equipo ya realizó la entrega.
David confirmó la suya el 27 de diciembre. Cada integrante conserva su
comprobante en UEDI. Las confirmaciones no acreditan una hora exacta ni una
evaluación del desempeño oral.

| Integrante | Entrega confirmada | Ejercicio de defensa                                                                                                                                        |
| ---------- | ------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Nicole     | [x] #70            | Seguir una pregunta sin evidencia desde el índice de Soporte hasta la respuesta. Explicar la diferencia entre similitud y confianza de una regla de compra. |
| Álvaro     | [x] #71            | Mostrar cómo cambia una consulta según el rol SQL. Justificar qué costo tiene omitir un abandono frente a contactar a un cliente activo.                    |
| Enner      | [x] #72            | Explicar una reserva concurrente y seguir el recorrido desde una base nueva hasta los modelos publicados.                                                   |
| David      | [x] #73            | Conocer la estructura del proyecto y probar cada uno de los módulos.                                                                                        |

## Ensayo cruzado

Usar el [recorrido completo](simulacro-enner.md) por turnos. Una persona
formula la pregunta, otra localiza la implementación y la tercera verifica
la traza y cambia un dato de entrada. Rotar después de cada caso.

- En Python y Prolog, seguir la [consulta encadenada](../reportes/secuencia-encadenada.md).
- En Go y SQL, comparar el [acceso a las vistas](../tecnica/vistas-sql.md) con las herramientas que ofrece el cliente.
- En TypeScript, contrastar la versión que sirve Marketing con el [ensayo de modelos](../reportes/ensayo-marketing-modelos.md).
- En Python, reconstruir los tiempos de cada etapa del [pipeline](../reportes/ensayo-pipeline.md).

La revisión de código se comprueba en los PR y sus ejecuciones de CI. Las
aprobaciones y el cierre de la versión se gestionan por separado.
