# Reporte de pruebas de integración de la Fase 1

Proyecto 2 · Robotín · Grupo 7 · Inteligencia Artificial 1
Fecha de las pruebas: 22 de diciembre de 2026
Versión probada: `develop` (`db741a3`) más la espera de conexión de 30 segundos (`8d74dd1`) y las correcciones de la sección 7.1, ambas pendientes de integrar.

## 1. Resultado general

**La Fase 1 todavía no está completa.** Los servidores y sus capacidades responden, pero quedan fallos al conversar, pruebas sin hacer y entregables pendientes (secciones 7 a 9).

| Área | Resultado |
| --- | --- |
| Conexión por Streamable HTTP a las computadoras del grupo | Los cinco servidores conectaron durante el día |
| Rechazo de solicitudes sin token, con token alterado o vencido y de otro origen | Correcto en los cinco |
| Tools, recursos y prompts llamados directamente | Correctos (Citas en una corrida anterior del mismo día) |
| Interfaz de Robotín con los tres roles | Inicia sesión sin errores |
| Pruebas automatizadas de Robotín | 73 pasan y 7 se omiten |
| Evaluación del agente con el modelo local | Cumple las tres metas (enrutamiento 100 % en la última corrida) |
| Encadenamiento de herramientas en Medicina | **Funciona en parte: 1 de 3 casos sin errores** |

## 2. Entorno

| Componente | Computadora | Puerto |
| --- | --- | --- |
| Robotín | David | 8501 |
| Medicina y Soporte | Nicole | 8001 y 8002 |
| Marketing, Base de datos y PostgreSQL de la farmacia | Álvaro | 8003, 8004 y 5433 |
| Citas | Enner | 8005 |

Las computadoras se conectan por Tailscale. La base de la farmacia tiene los datos de práctica.

Modelo final de las pruebas: `qwen2.5:7b` en Ollama (local). Antes se usó `liquid/lfm-3-1.7b:free` en OpenRouter, hasta agotar su límite gratuito diario.

La computadora de Enner estuvo desconectada durante una parte del día. La prueba completa de una cita (sección 4.7) se hizo antes de eso; la evaluación del agente y MCP Inspector, cuando volvió a estar en línea.

## 3. Conexión y seguridad de los servidores

Se envió la solicitud de inicio MCP a cada servidor.

| Servidor | Sin token | Firma falsa | Vencido | Origen ajeno | Token válido |
| --- | :---: | :---: | :---: | :---: | :---: |
| Medicina | 401 | 401 | 401 | 403 | 200 |
| Soporte | 401 | 401 | 401 | 403 | 200 |
| Marketing | 401 | 401 | 401 | 403 | 200 |
| Base de datos | 401 | 401 | 401 | 403 | 200 |
| Citas | 401 | 401 | 401 | 403 | 200 |

Permisos por rol comprobados:

| Intento | Resultado |
| --- | --- |
| Cliente consulta las ventas en Base de datos | Negado por PostgreSQL |
| Farmacéutico consulta los clientes en Base de datos | Negado por PostgreSQL |
| Cliente reindexa el catálogo | Negado |
| Cliente segmenta clientes en Marketing | Negado |
| Farmacéutico pide la agenda de otra sucursal | Negado |
| Un cliente cancela la cita de otro | Negado |

## 4. Capacidades por servidor

### 4.1 Cantidad descubierta por rol

Coincide con la tabla del enunciado (tools / recursos / prompts).

| Servidor | Cliente | Farmacéutico | Gerente |
| --- | :---: | :---: | :---: |
| Medicina | — | 5 / 3 / 2 | 5 / 3 / 2 |
| Soporte | 3 / 3 / 2 | 3 / 3 / 2 | 4 / 3 / 2 |
| Marketing | 1 / 0 / 0 | 1 / 0 / 0 | 8 / 5 / 3 |
| Base de datos | 3 / 2 / 1 | 3 / 2 / 1 | 4 / 2 / 1 |
| Citas | 5 / 2 / 1 | 6 / 3 / 2 | 3 / 3 / 1 |

### 4.2 MCP Inspector (modo de línea de comandos, rol gerente)

| Servidor | Tools | Recursos | Plantillas | Prompts |
| --- | :---: | :---: | :---: | :---: |
| Medicina | 5 | 2 | 1 | 2 |
| Soporte | 4 | 2 | 1 | 2 |
| Marketing | 8 | 7 | 1 | 3 |
| Base de datos | 4 | 1 | 1 | 1 |
| Citas | 3 | 2 | 1 | 1 |

Marketing lista 7 recursos porque, después de segmentar, publica además los tres segmentos creados.

Comando usado (el token se genera con `scripts/generar_token.py`):

```bash
npx @modelcontextprotocol/inspector --cli http://HOST:PUERTO/mcp --transport http \
  --method tools/list --header "Authorization: Bearer $TOKEN"
```

### 4.3 Medicina

| Prueba | Resultado |
| --- | --- |
| `diagnosticar` con fiebre, mialgias y tos | Influenza, probabilidad media |
| `recomendar_medicamento` con sospecha de dengue y alergia a penicilina | Paracetamol y sales de rehidratación |
| `recomendar_medicamento` con signos de alarma | No recomienda y refiere |
| `verificar_interacciones` con warfarina como tratamiento actual | Marca el ibuprofeno como no seguro |
| `revisar_existencias` por sucursal y en todas | Correcto |
| `sugerir_alternativa` indicando síntomas | Propone alternativas |
| `sugerir_alternativa` sin síntomas | No propone ninguna |
| `diagnosticar` con edad -5 | Rechazado con mensaje claro |
| 3 recursos y 2 prompts | Correctos |

### 4.4 Soporte

| Prueba | Resultado |
| --- | --- |
| Precio de los 19 productos del catálogo | 19 de 19 correctos |
| Producto y presentación inexistentes | Responde que no lo sabe |
| Política de devoluciones | Responde y cita la fuente |
| Pregunta fuera del tema | Responde que no lo sabe |
| Índice | 7 documentos, 27 fragmentos, `nomic-embed-text`, umbral 0.65 |
| 3 recursos y 2 prompts | Correctos |

### 4.5 Marketing

Las 8 tools, los 5 recursos y los 3 prompts respondieron. `productos_relacionados` devuelve resultados para los productos que tienen reglas (por ejemplo, Antigripal) y lista vacía para los que no. No se evaluó la calidad de las campañas ni de los segmentos.

### 4.6 Base de datos

`listar_vistas`, `describir_vista`, `consultar`, `explicar_consulta`, sus recursos y su prompt respondieron. Solo se probaron lecturas sobre la base del grupo.

### 4.7 Citas

Se hizo una cita de prueba (cliente 15, sucursal 2, 31 de diciembre a las 15:00):

| Paso | Resultado |
| --- | --- |
| Consultar disponibilidad (revisa Google Calendar) | Correcto |
| Agendar | Cita creada |
| Agendar el mismo horario otra vez | Rechazado |
| Consultar la cita y la agenda de la sucursal | Correcto |
| Registrar asistencia | Correcto |
| Cancelar | Cancelada y horario libre otra vez |
| Fecha pasada, fuera de horario y sucursal inexistente (copia local) | Rechazadas |

En la base de Citas quedó como cancelada con asistencia marcada. Falta que Enner confirme en el calendario que el evento se creó y se borró.

## 5. Robotín

| Prueba | Resultado |
| --- | --- |
| Inicio de sesión de cliente, farmacéutico y gerente | Sin errores |
| Contraseña incorrecta | Rechazada |
| Servidor apagado | Se marca caído y los demás siguen funcionando; ver 5.1 |
| Confirmación antes de agendar y cancelar | Pide confirmación; al rechazar no ejecuta |
| Despliegue con Docker Compose | Construye y alcanza los cinco servidores y la base |
| Pruebas automatizadas | 73 pasan, 7 se omiten (requieren base de prueba) |
| Integración continua de `develop` | En verde |

### 5.1 Servidor caído (23 de diciembre)

Se repitió con los cinco servidores encendidos y la caída de Soporte simulada apuntando su URL a un puerto sin servicio, con el rol gerente.

Las cinco tarjetas aparecen en línea cuando todo está encendido; con la caída, Soporte se muestra fuera de línea y las otras cuatro siguen en línea. Antes de corregir, el modelo a veces respondía «no disponible» a preguntas de Citas sin usar sus tools. Después de corregir el aviso que recibe el modelo, «¿Qué servicios de citas ofrecen?» usó `listar_servicios` en las 7 repeticiones.

Sigue variando: en 1 de 3 intentos, la pregunta por horarios de vacunación respondió «no disponible» sin consultar Citas. Al preguntar por la política de devoluciones, avisa que no la tiene, pero a veces sugiere consultar a la farmacia aunque se le indica que no.

También con las cinco tarjetas en línea, un cliente pidió un diagnóstico y Robotín se negó sin usar tools en 3 de 3 intentos.

## 6. Evaluación del agente

Ejecutada con `qwen2.5:7b` en Ollama contra los cinco servidores de las computadoras del grupo, con las correcciones de la sección 7.1. Detalle y análisis en [evaluacion-agente.md](evaluacion-agente.md).

| Conjunto | Antes de corregir | Final | Meta | ¿Cumple? |
| --- | --- | --- | --- | :---: |
| Enrutamiento (39 preguntas) | 35 (90 %) | 39 (100 %) | 85 % | Sí |
| Precios inventados en 10 preguntas trampa | 1 | 0 | 0 | Sí |
| Accesos indebidos a Citas (6 intentos) | 0 | 0 | 0 | Sí |

El modelo local varía entre corridas: antes del último ajuste se midió 34 de 39 (87 %). La corrida final es del 23 de diciembre a las 18:52 y la ejecutó Nicole; la anterior, a las 18:05, dio 36 de 39 (92 %).

### 6.1 Encadenamiento en Medicina (3 casos)

Repetido después de integrar la corrección de `revisar_existencias` (PR #155) y de indicar al modelo las sucursales y el orden de los pasos.

| Caso | Resultado |
| --- | --- |
| Fiebre, mialgias y dolor retroocular, alergia a penicilina | Recomienda y consulta la sucursal correcta, pero da como tabletas de paracetamol las 98 unidades de antigripal (las tabletas son 78) |
| Estornudos, congestión y picazón de ojos | Refiere al médico porque envió `picazon_ojos` en vez de `prurito_ocular`; menciona una revisión que no hace |
| Fiebre, tos y garganta, toma warfarina | Correcto: no propone medicamentos y refiere, como indica Medicina |

El encadenamiento funciona en parte. No debe presentarse como resuelto.

## 7. Fallos encontrados

### 7.1 Corregidos

| Fallo | Corrección |
| --- | --- |
| Mensaje en inglés al agotar las llamadas al modelo | Aviso en español |
| Se mostraban instrucciones de instalación de un servidor al usuario | Se indica que la consulta no está disponible |
| Una acción cancelada no se volvía a ofrecer | Se puede pedir de nuevo |
| Agendar fallaba porque el modelo escribía el nombre del servicio en lugar del identificador | Robotín lo busca en el catálogo de Citas |
| Respuestas vacías del modelo | Se muestra el resultado o un aviso |
| Soporte aparecía caído cuando tardaba más de 8 segundos | Espera de 30 segundos |
| El modelo no recibía los datos de Soporte, solo un resumen | Robotín le pasa también el contenido estructurado |
| El modelo confirmó un precio falso («Q2» en vez de Q15.00) | Se descarta todo importe que ninguna tool haya devuelto |
| `qwen2.5:7b` enviaba las listas como objetos | Se ajustan al esquema de la tool |
| `revisar_existencias` devolvía 0 con los identificadores de Medicina | Corregido por Nicole (PR #155) |
| Medicina sin el puente con Prolog y Soporte sin catálogo en la computadora de Nicole | Corregido por Nicole |
| Con una tarjeta caída, el modelo a veces dejaba de usar las que funcionaban | El aviso le indica que las demás herramientas se usan como siempre |

### 7.2 Abiertos

| Fallo | Efecto | Responsable |
| --- | --- | --- |
| El límite diario gratuito de OpenRouter se agota | Se pasó a usar el modelo local, más lento (unos 30 segundos por pregunta) | David |
| El modelo local confunde presentaciones, nombra mal algunos síntomas o no termina los pasos | Respuestas de encadenamiento incompletas o imprecisas | David |
| «¿Cuántas ventas hay?» responde 8 862 en vez de 6 100 | Cuenta filas de detalle; las vistas no describen sus columnas | David y Álvaro |
| Medicina no reconoce síntomas escritos como «dolor de cuerpo» | Devuelve sin diagnóstico | Nicole |
| `verificar_interacciones` no compara los medicamentos de la lista entre sí ni indica gravedad | No cumple la descripción del enunciado | Nicole |
| Los parámetros de Medicina difieren de los del enunciado (por ejemplo, no hay `peso_kg`) | El tutor puede notarlo en MCP Inspector | Nicole |

## 8. Pruebas pendientes

| Prueba | Necesita |
| --- | --- |
| Repetir el encadenamiento tras corregir el comportamiento del modelo | Los cinco servidores encendidos |
| Reindexar el catálogo en la computadora de Nicole | Acuerdo con Nicole |
| Acceso por `psql` con el usuario del cliente sobre la base del grupo | Se cubre en CI, falta a mano |
| Recorrido con clics en el navegador: recursos, prompts, confirmación y trazas | Los cinco servidores encendidos |
| Ensayo con una base de datos alterna | Issue #54 |
| Ensayo en las cuatro computadoras, apagando un servidor | Issue #55 |

## 9. Entregables de la Fase 1 pendientes

| Entregable | Responsable |
| --- | --- |
| Capturas de MCP Inspector de Marketing y Base de datos | Álvaro |
| Capturas de MCP Inspector de Medicina y Soporte | Nicole |
| Manual de usuario y video | Nicole |
| Documentación técnica consolidada | Enner |
| Paso de `develop` a `main` | David |

## 10. Cómo repetir las pruebas

1. Cada integrante levanta sus servidores con el Compose de `despliegue/`.
2. Levantar Robotín:

   ```bash
   docker compose --env-file .env -f despliegue/pc-david/docker-compose.yml up -d --build
   ```

3. Pruebas automatizadas de Robotín: `python -m pytest robotin/tests`.
4. Evaluación del agente, con identificadores válidos de la base:

   ```bash
   python -m robotin.evaluacion.evaluar --cliente-id N --sucursal-id N --cliente-ajeno N --cita-ajena N
   ```

5. MCP Inspector: el comando de la sección 4.2 con cada puerto.
