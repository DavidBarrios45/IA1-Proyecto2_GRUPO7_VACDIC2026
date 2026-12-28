# Robotín · Manual de usuario

**Asistente de una cadena de farmacias**

| Dato | Detalle |
|---|---|
| Proyecto | Proyecto 2 · Inteligencia Artificial 1 · Grupo 7 |
| Versión del manual | 2.0 |
| Fecha | 26 de diciembre de 2026 |
| Dirigido a | Clientes, farmacéuticos, gerencia y responsables del despliegue |

> Robotín es un proyecto académico con datos ficticios. **No sustituye el criterio de un profesional de la salud.**

---

## Índice

1. [Introducción](#1-introducción)
2. [Alcance](#2-alcance)
3. [Requisitos y puesta en marcha](#3-requisitos-y-puesta-en-marcha)
4. [Acceso a la aplicación](#4-acceso-a-la-aplicación)
5. [La pantalla de Robotín](#5-la-pantalla-de-robotín)
6. [Roles y permisos](#6-roles-y-permisos)
7. [Guía del cliente](#7-guía-del-cliente)
8. [Gestión de citas](#8-gestión-de-citas)
9. [Guía del farmacéutico](#9-guía-del-farmacéutico)
10. [Guía de la gerencia](#10-guía-de-la-gerencia)
11. [Recursos, adjuntos, prompts y trazas](#11-recursos-adjuntos-prompts-y-trazas)
12. [Actualización del catálogo](#12-actualización-del-catálogo)
13. [Carga de una base nueva y ejecución del pipeline](#13-carga-de-una-base-nueva-y-ejecución-del-pipeline)
14. [Solución de problemas](#14-solución-de-problemas)
15. [Recomendaciones de uso y limitaciones](#15-recomendaciones-de-uso-y-limitaciones)
16. [Glosario](#16-glosario)

---

## 1. Introducción

Robotín es un asistente conversacional para una cadena de farmacias. El usuario escribe su pregunta en lenguaje natural y el asistente consulta los servicios que corresponden a su rol: catálogo y políticas, orientación sobre medicamentos, inventario, citas, información de ventas y análisis de clientes.

Este manual explica cómo acceder, qué puede hacer cada rol, cómo realizar las operaciones principales y cómo resolver los problemas más comunes.

## 2. Alcance

**Este manual cubre:**

- El acceso a la aplicación y la descripción de su pantalla.
- Las funciones disponibles para los roles cliente, farmacéutico y gerente.
- La reserva, consulta y cancelación de citas.
- El uso de recursos, adjuntos, prompts y trazas.
- La actualización del catálogo y la carga de una base de datos nueva con su pipeline de análisis.

**No cubre:**

- La instalación de cada servidor ni la configuración de la red. Consulte la [documentación de despliegue](../../despliegue/README.md) y la [guía de red](../../despliegue/red/README.md).
- El diseño interno de los servidores y modelos. Consulte la [documentación técnica](../tecnica/).

Las capturas se tomaron con cuentas y datos de ejemplo. El texto de las respuestas puede variar de una consulta a otra; los datos que provienen de las herramientas deben coincidir.

## 3. Requisitos y puesta en marcha

### 3.1 Para usar Robotín

- Un navegador actualizado (Chrome, Edge o similar).
- La dirección de la aplicación, que entrega el responsable.
- Una cuenta con su contraseña.

### 3.2 Para ejecutar Robotín en una computadora

- Python 3.11.
- El archivo `.env` del equipo en la carpeta del proyecto. Se crea a partir de [`.env.example`](../../.env.example) y **no debe subirse a Git**.
- Conexión con los servidores de las tarjetas y con la base de datos.
- Un modelo de lenguaje configurado.

Desde la carpeta del proyecto, en PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r robotin/requirements.txt
.venv\Scripts\python -m streamlit run robotin/app/interfaz.py
```

La instalación de dependencias solo es necesaria la primera vez. Deje la ventana abierta mientras use la aplicación; para apagarla pulse `Ctrl+C`.

### 3.3 Elección del modelo de lenguaje

El modelo se define en `.env` sin cambiar el código. Después de modificarlo, reinicie la aplicación.

| `LLM_PROVEEDOR` | Qué necesita | Ejemplo de `LLM_MODELO` |
|---|---|---|
| `ollama` | Ollama instalado en la computadora | `qwen2.5:7b` |
| `cloudflare` | `CF_ACCOUNT_ID` y `CF_API_TOKEN` | `@cf/zai-org/glm-4.7-flash` |
| `groq` | `GROQ_API_KEY` | según el proveedor |
| `gemini` | `GEMINI_API_KEY` | según el proveedor |
| `openrouter` | `OPENROUTER_API_KEY` (solo modelos `:free`) | según el proveedor |

`LLM_RESPALDO_MODELO` es opcional: indica un modelo de Ollama que responde si falla el proveedor en la nube.

Con un proveedor en la nube, las preguntas y los resultados de las herramientas se envían a ese servicio, y la cuota gratuita es limitada.

## 4. Acceso a la aplicación

1. Abra la dirección de Robotín. En la computadora que lo ejecuta es [http://localhost:8501](http://localhost:8501).
2. Escriba su **Usuario** y su **Contraseña**.
3. Pulse **Ingresar**. La cuenta determina el rol; no se elige en pantalla.

![Pantalla de inicio de sesión](capturas/manual/acceso.png)

| Cuenta de ejemplo | Rol |
|---|---|
| `cliente15`, `cliente27` | Cliente |
| `farm.zona1`, `farm.zona10` | Farmacéutico de la sucursal indicada |
| `gerente` | Gerente |

Las contraseñas se comparten por separado. Si se carga otra base de datos, utilice las cuentas que entregue el responsable.

**Sesión.** La casilla **Mantener sesión iniciada durante 7 días** evita volver a escribir la contraseña en el mismo navegador. Funciona en `localhost` o con una dirección segura (`https`). En un equipo compartido, desmárquela. Para salir o cambiar de cuenta, pulse **Cerrar sesión**.

## 5. La pantalla de Robotín

![Pantalla inicial de un cliente](capturas/manual/inicio-cliente.png)

| Elemento | Función |
|---|---|
| Usuario y rol | Identifican la cuenta activa. |
| Modelo | Modelo de lenguaje que está respondiendo. |
| Tarjetas cargadas | Servicios disponibles para el rol, con su estado y número de herramientas. |
| **Recursos** | Documentos y datos que se pueden leer y adjuntar. |
| **Prompts** | Formularios con preguntas guiadas. |
| **Actualizar estado** | Vuelve a comprobar la conexión con las tarjetas. |
| Cuadro de texto | Escriba la pregunta y pulse `Enter`. Las sugerencias del centro sirven como punto de partida. |

Espere la respuesta antes de enviar otra pregunta. Para empezar una conversación nueva, recargue la página.

En un teléfono, el panel lateral queda oculto. Ábralo con el botón **»** de la esquina superior izquierda.

<img src="capturas/manual/movil.png" alt="Robotín en una pantalla de teléfono" width="300">

## 6. Roles y permisos

Cada rol ve solo lo que le corresponde. El control se aplica en la aplicación, en los servidores y en la base de datos.

| Tarjeta | Cliente | Farmacéutico | Gerente |
|---|---|---|---|
| Medicina | Sin acceso | Diagnóstico orientativo, recomendación, interacciones, inventario y alternativas | Igual que el farmacéutico |
| Soporte al cliente | Productos, precios y políticas | Productos, precios y políticas | Además, actualizar el índice del catálogo |
| Marketing | Productos relacionados | Productos relacionados | Segmentación, riesgo de abandono, asociaciones y campañas |
| Base de datos | Consultas del catálogo público | Consultas permitidas al farmacéutico | Consultas de gestión y plan de ejecución |
| Citas | Reservar, consultar y cancelar citas propias | Agenda de su sucursal, reservar para un cliente, cancelar y registrar asistencia | Solo consultar servicios, horarios y agendas |

![Panel del farmacéutico](capturas/manual/inicio-farmaceutico.png)

![Panel de la gerencia](capturas/manual/inicio-gerente.png)

## 7. Guía del cliente

### 7.1 Consultar precios y productos

Pregunte por el nombre del producto, por ejemplo: «¿Cuánto cuesta el acetaminofén?». La respuesta indica el precio y la presentación según el catálogo.

![Consulta de precio](capturas/manual/precio.png)

Si el producto no está en el catálogo, Robotín lo indica y no inventa un precio. Si no encuentra un producto que sí existe, repita la pregunta solo con su nombre, sin la dosis.

### 7.2 Consultar políticas

Puede preguntar por devoluciones, formas de pago, horarios, venta con receta, lealtad y entregas a domicilio.

![Consulta de la política de devoluciones](capturas/manual/politica.png)

### 7.3 Ejemplos de preguntas

- «¿Tienen jarabe para la tos?»
- «¿Qué formas de pago aceptan?»
- «Si compro vitamina C, ¿qué otros productos me recomiendas llevar?»
- «¿Cuáles son mis próximas citas?»

El cliente no recibe diagnósticos ni recomendaciones de medicamentos, ni puede ver ventas o datos de otras personas.

## 8. Gestión de citas

Las sucursales atienden citas de lunes a viernes de 08:00 a 17:00 y los sábados de 09:00 a 13:00. La vacunación solo se ofrece en Zona 1 y Quetzaltenango. Indique siempre la fecha completa y una fecha futura.

### 8.1 Consultar disponibilidad

«¿Hay espacio para asesoría farmacéutica en Zona 1 el 30 de diciembre de 2026?»

![Horarios disponibles](capturas/manual/disponibilidad.png)

### 8.2 Reservar

1. Escriba: «Reserva la asesoría farmacéutica en Zona 1 el 30 de diciembre de 2026 a las 09:00».
2. Revise en el cuadro de confirmación el **servicio**, la **sucursal** y el **inicio**.
3. Pulse **Confirmar** una sola vez, o **Cancelar** si algún dato no es correcto.

![Confirmación antes de reservar](capturas/manual/reserva-confirmar.png)

4. Anote el número de cita (**Cita ID**) de la respuesta.

![Cita reservada](capturas/manual/reserva-hecha.png)

Toda operación que modifica datos pide confirmación. Mientras no pulse **Confirmar**, no se guarda nada.

### 8.3 Ver sus citas

«¿Cuáles son mis próximas citas?»

![Lista de citas propias](capturas/manual/mis-citas.png)

### 8.4 Cancelar

1. Escriba: «Cancela mi cita número 7», con su número.
2. Compruebe que el `cita_id` del cuadro sea el que pidió.
3. Pulse **Confirmar**.

![Confirmación antes de cancelar](capturas/manual/cancelar-confirmar.png)

![Cita cancelada](capturas/manual/cancelar-hecha.png)

4. Compruebe el resultado preguntando de nuevo por sus citas.

El plazo mínimo para cancelar depende del servicio. Consúltelo en **Recursos → citas://politica-cancelacion**.

## 9. Guía del farmacéutico

> La orientación sobre medicamentos es un apoyo académico. La decisión corresponde siempre al profesional.

### 9.1 Interacciones

«¿Hay interacción entre ibuprofeno y warfarina si los toma el mismo paciente?»

![Advertencia de interacción](capturas/manual/interaccion.png)

### 9.2 Recomendación y existencias en una sola pregunta

Incluya la edad, los síntomas, las alergias y la sucursal:

«Paciente de 30 años con fiebre, mialgias y dolor retroocular, alérgica a la penicilina, ¿qué le doy y hay en la sucursal Zona 10?»

![Diagnóstico orientativo, recomendación y existencias](capturas/manual/encadenada.png)

Cuando los datos no bastan para orientar un diagnóstico, o hay signos de alarma, Robotín pide referir al paciente a valoración médica. En ese caso agregue síntomas más específicos o refiera al paciente.

Revise las existencias por producto en las trazas: una búsqueda por principio activo puede incluir productos combinados.

### 9.3 Agenda de la sucursal

«¿Qué citas tiene mi sucursal el 30 de diciembre de 2026?»

![Agenda de la sucursal](capturas/manual/agenda.png)

El farmacéutico también puede:

- Reservar para un cliente: «Agenda una toma de presión en Zona 10 el 30 de diciembre de 2026 a las 11:00 para el cliente 27».
- Registrar la asistencia: «Registra que el cliente de la cita número 5 sí asistió».
- Cancelar una cita: «Cancela la cita número 5».

Las tres operaciones piden confirmación.

## 10. Guía de la gerencia

### 10.1 Riesgo de abandono

«¿Cuál es el riesgo de abandono del cliente 15?»

![Riesgo de abandono de un cliente](capturas/manual/riesgo.png)

Compare la probabilidad con el umbral y revise la fecha de corte del modelo.

### 10.2 Productos que se compran juntos

«¿Qué productos suelen comprarse junto con la vitamina C?»

![Productos relacionados](capturas/manual/relacion.png)

La asociación describe compras conjuntas y no tiene valor clínico.

### 10.3 Otras consultas

- «Segmenta a los clientes en grupos según su comportamiento de compra.»
- «Describe el segmento 0.»
- «¿Qué clientes están en riesgo de abandonar la farmacia?»
- «¿Qué vistas de la base de datos puedo consultar?»
- «Muéstrame los 5 productos más vendidos.»

Haga un análisis por conversación y contraste las cifras con las trazas, en especial los totales y conteos.

## 11. Recursos, adjuntos, prompts y trazas

### 11.1 Recursos

1. Abra **Recursos** en el panel lateral.
2. Elija un recurso y pulse **Abrir**.
3. Si el recurso pide un dato, por ejemplo un identificador, complételo antes de abrirlo.

<img src="capturas/manual/recurso.png" alt="Recurso abierto en el panel lateral" width="300">

### 11.2 Adjuntos

Pulse **Adjuntar a la conversación** para que la siguiente pregunta use ese recurso. Los adjuntos pendientes aparecen sobre el cuadro de texto y puede retirarlos con **Quitar**. Los recursos muy largos se recortan y la pantalla lo avisa.

![Recurso adjunto para el próximo mensaje](capturas/manual/adjunto.png)

### 11.3 Prompts

Abra **Prompts**, elija uno, complete los campos con asterisco y pulse **Usar**.

<img src="capturas/manual/prompt.png" alt="Formulario de un prompt" width="300">

### 11.4 Trazas

Bajo cada respuesta, **Trazas** muestra qué tarjeta y herramienta se usaron, con qué argumentos, cuánto tardó y qué devolvió. Es la forma de verificar de dónde salió un dato.

![Traza de una consulta de precio](capturas/manual/traza.png)

## 12. Actualización del catálogo

1. El responsable de Soporte coloca el nuevo `catalogo.csv` y las políticas en formato Markdown en la carpeta configurada en `SOPORTE_DATOS_HOST`.
2. Comprueba que Ollama tiene el modelo de vectores configurado y que el servicio puede usarlo. Si cambió la carpeta, recrea el servicio con el [Compose correspondiente](../../despliegue/pc-nicole/).
3. Como gerente, escriba: «Reconstruye el índice del catálogo y las políticas».
4. Verifique que la acción sea `reindexar_catalogo` y pulse **Confirmar**.

![Confirmación antes de reindexar](capturas/manual/reindexar-confirmar.png)

5. En **Recursos**, abra `soporte://indice` y revise la fecha, el modelo, los documentos y los fragmentos.
6. Pregunte por un producto nuevo y contraste su precio con el archivo.

Para ensayar en una computadora sin tocar el índice compartido, con Go y Ollama instalados, ejecute en Bash:

```bash
ollama pull nomic-embed-text
go -C servidores/soporte run ./cmd/reindexar --datos ../../datos/soporte --indice "$(mktemp -d)" --url http://127.0.0.1:11434/api
```

## 13. Carga de una base nueva y ejecución del pipeline

Procedimiento para el equipo de despliegue. Use una base vacía con un nombre nuevo y una carpeta de salida nueva, y conserve la versión anterior de los datos y modelos para poder volver a ella.

### 13.1 Cargar la base

Con PostgreSQL disponible y las cuatro variables de [contraseñas de rol](../tecnica/vistas-sql.md) exportadas, defina `BASE_NUEVA` con el nombre de la base y `SCRIPT_TUTOR` con la ruta del script. Si el script ya crea y selecciona la base, omita `createdb`.

```bash
createdb "$BASE_NUEVA"
psql -v ON_ERROR_STOP=1 -d "$BASE_NUEVA" -f "$SCRIPT_TUTOR"
psql -v ON_ERROR_STOP=1 -d "$BASE_NUEVA" -f bd/farmacia/roles.sql
psql -d "$BASE_NUEVA" -c 'SELECT min(fecha), max(fecha), count(*) FROM farmacia.venta'
```

### 13.2 Configurar

En `.env` ajuste `FARMACIA_DB_HOST`, `FARMACIA_DB_PORT` y `FARMACIA_DB_NAME`, y defina `DB_URL` con la conexión a la misma base. Compruebe que no haya variables de una corrida anterior que sustituyan al archivo.

Defina los [parámetros](../../analitica/README.md). Elija un corte con historia suficiente y al menos 60 días observados después de él. Ejemplo:

```dotenv
FECHA_CORTE=2026-10-01
MODELO_REGRESION=ridge
MODELO_ABANDONO=logistica
UMBRAL_ABANDONO=0
SOPORTE_MIN=0.01
CONFIANZA_MIN=0.30
```

Con `UMBRAL_ABANDONO=0`, el umbral se elige por costo.

### 13.3 Ensayar sin reemplazar los modelos activos

Con Python 3.11 y el entorno virtual activo:

```bash
python -m pip install -r analitica/pipeline/requirements.txt
SALIDA="analitica/reportes/ensayo-$(date +%Y%m%d-%H%M%S)"
python -m analitica.pipeline.ejecutar --env .env --salida "$SALIDA" --modelos "$SALIDA/publicados"
cat "$SALIDA/tiempos.json"
```

![Resumen de tiempos y archivos de una ejecución aislada](capturas/pipeline.png)

Compruebe que M9, M10, M11, M12 y los artefactos figuren como `ok`. Revise `m9/calidad.json`, los tres notebooks ejecutados y las carpetas `abandono` y `reglas`. Si una etapa falla, corrija la causa y use otra carpeta.

### 13.4 Publicar

1. En la computadora de Marketing, conserve una copia de `models/`.
2. Ejecute el mismo comando con una salida nueva y **sin** `--modelos`.
3. Reinicie Marketing. Si cambió la conexión, recree también los servicios que leen la base.
4. Como gerente, revise la fecha, el umbral y la versión en `marketing://modelos/abandono` y compare con `models/abandono/metrics.json`.

No reinicie Marketing con una publicación incompleta. Para comparar tiempos y parámetros, consulte el [ensayo en dos bases](../reportes/ensayo-pipeline.md).

## 14. Solución de problemas

| Situación | Qué hacer |
|---|---|
| La página no abre | Verifique que Robotín esté encendido y la dirección sea correcta. |
| No puede iniciar sesión | Revise usuario y contraseña, y que la base de datos esté disponible. |
| Una tarjeta aparece **Sin conexión** | Revise la red, pulse **Actualizar estado** y avise al responsable. Las demás tarjetas siguen disponibles. |
| Robotín no logra responder | Recargue la página y formule una pregunta más corta. |
| Aviso de que el modelo no está disponible | Revise Ollama, o las credenciales y la cuota del proveedor en la nube. |
| La respuesta tarda demasiado | No repita una reserva: primero consulte sus citas. |
| Soporte no encuentra información que existe | La gerencia debe [actualizar el catálogo](#12-actualización-del-catálogo). |

## 15. Recomendaciones de uso y limitaciones

- **Revise las trazas** cuando un precio, una cifra o una existencia sean importantes.
- **Verifique las operaciones.** Un mensaje de «reservada» o «cancelada» se confirma consultando las citas o la traza, sobre todo si usted pulsó **Cancelar** en el cuadro.
- **Lea el cuadro de confirmación** completo antes de aceptar.
- **Una tarea a la vez.** Las preguntas claras y separadas dan mejores respuestas.
- **Información clínica.** Las respuestas no reemplazan la valoración de un profesional.
- **Datos personales.** No escriba información real de pacientes ni contraseñas en el chat.

## 16. Glosario

| Término | Significado |
|---|---|
| Tarjeta | Servicio especializado al que se conecta Robotín, como Medicina o Citas. |
| Herramienta | Acción concreta de una tarjeta, como consultar un precio. |
| Recurso | Documento o dato que se puede leer y adjuntar. |
| Prompt | Plantilla de pregunta con campos por completar. |
| Traza | Registro de las herramientas usadas en una respuesta. |
| Modelo de lenguaje | Componente que interpreta la pregunta y redacta la respuesta. |
| Pipeline | Proceso que limpia los datos y genera los modelos de análisis. |
