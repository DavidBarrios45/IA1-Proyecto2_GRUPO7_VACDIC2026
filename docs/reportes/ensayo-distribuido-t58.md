# Ensayo distribuido y caída de un servidor (T5.8)

Fecha: 2026-12-27. Roles usados: `gerente` y `cliente15`. Código: `develop` en `c87addb`, más las correcciones de los problemas 1, 4, 6 y 7. Modelo: GLM 4.7 Flash.

## Montaje

| PC | Ejecuta |
|---|---|
| David | Robotín |
| Nicole | Medicina (8001) y Soporte (8002) |
| Álvaro | Marketing (8003), Base de datos (8004) y PostgreSQL de la farmacia |
| Enner | Citas (8005) |

Las cuatro computadoras se comunican por la red privada del grupo.

## Cómo se probó la caída

Primero se simuló: cada servidor real se conectó a través de un puente local que se cortó
con la sesión ya iniciada. Se repitió con los cinco. Después Enner detuvo de verdad el
servidor de Citas y se probó desde el navegador como `cliente15`.

## Resultados de la simulación

Antes de cada corte, las cinco tarjetas aparecían en línea. Se corrió primero con el
código de `develop` (`c87addb`) y después con la corrección del problema 1.

| Servidor caído | Antes de la corrección | Con la corrección | Otra tarjeta | Tras «Actualizar estado» |
|---|---|---|---|---|
| Medicina | «No tengo información para este diagnóstico.» | Aviso: «Medicina» no está disponible | Soporte respondió | Solo Medicina fuera |
| Soporte | «No tengo información sobre si aceptan tarjeta…» | Aviso: «Soporte al cliente» no está disponible | Marketing respondió | Solo Soporte fuera |
| Marketing | «No hay datos disponibles para esta consulta.» | Aviso: «Marketing» no está disponible | Base de datos respondió | Solo Marketing fuera |
| Base de datos | Avisó que la herramienta no estaba disponible | Aviso: «Base de datos» no está disponible | Citas respondió | Solo Base de datos fuera |
| Citas | «No tengo información disponible…» | Aviso: «Citas» no está disponible | Medicina respondió | Solo Citas fuera |

En ningún caso se cerró la aplicación ni inventó una respuesta. La traza marcó con error
la herramienta que falló. Después del aviso, el texto del modelo todavía puede decir que
no tiene información, como pasó con Soporte.

## Caída real de Citas

### Detenido antes de iniciar sesión

| Paso | Resultado |
|---|---|
| Iniciar sesión | Entra en 27 s; Citas aparece «Sin conexión» y las otras tres tarjetas del cliente en línea |
| «¿Cuáles son mis citas?» | «El servicio de citas no está disponible en este momento. Inténtalo más tarde.» y un aviso fijo sobre la caja de preguntas |
| Preguntar un precio | Respondió con el precio del catálogo |
| «Actualizar estado» | Citas sigue fuera; las demás en línea |

Antes de corregir el problema 4, la misma pregunta respondía «no tengo la capacidad de
consultar citas» y mandaba a una aplicación de la farmacia que no existe.

### Detenido con la sesión ya iniciada

La sesión se inició con las cuatro tarjetas del cliente en línea y después Enner detuvo Citas.

| Paso | Resultado |
|---|---|
| «¿Cuáles son mis citas?» sin actualizar | Aviso: el servicio «Citas» no está disponible (61 s) |
| Preguntar un precio sin actualizar | Respondió con el precio del catálogo (41 s) |
| «Actualizar estado» | Solo Citas fuera (26 s) |

## Problemas encontrados

| # | Problema | Responsable | Estado |
|:-:|---|---|---|
| 1 | Con un servidor caído a media sesión, cuatro de las cinco respuestas decían que no había información o datos. | David (Robotín) | Corregido: Robotín antepone un aviso con el nombre del servicio, sin depender de cómo redacte el modelo. |
| 2 | Sin el PostgreSQL de la PC de Álvaro nadie puede iniciar sesión. Se observó el mismo día, antes del ensayo. | Álvaro | Esa PC debe estar encendida durante toda la calificación. |
| 3 | «Fiebre y dolor de cuerpo», el ejemplo del enunciado, termina en referencia médica y no encadena existencias. | Nicole (Medicina) | Pendiente. |
| 4 | Con un servidor caído desde el inicio de sesión, la respuesta decía que Robotín o el rol no podían hacer esa consulta. | David (Robotín) | Corregido: el modelo recibe qué hacía el servicio caído y la pantalla muestra un aviso fijo. |
| 5 | Con una PC apagada, iniciar sesión y actualizar el estado tardan cerca de 27 s. | David (Robotín) | Se deja así: es el tiempo de espera por servidor. |
| 6 | Con Citas caído y sin actualizar el estado, cada pregunta se demora, aunque no use Citas: Robotín intenta leer de ahí los nombres de las sucursales. | David (Robotín) | Corregido: tras el primer fallo no vuelve a leer de ese servicio. Comprobado con una prueba automática, sin repetir la caída. |
| 7 | En la caída a media sesión, el texto del modelo sugirió ir a la sucursal. | David (Robotín) | Corregido en las instrucciones del modelo. No se repitió la caída a media sesión para confirmarlo. |

Medicina consulta las existencias al servidor de Base de datos, así que una caída real
de este también afecta esa consulta. El puente local no reproduce esa dependencia.
