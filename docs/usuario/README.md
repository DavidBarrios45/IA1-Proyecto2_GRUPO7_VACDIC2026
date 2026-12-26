# Robotín · Manual de usuario

Robotín es un asistente académico de farmacia con datos ficticios. **No sustituye el criterio de un profesional de la salud.**

[Inicio de sesión](#inicio-de-sesión) · [Citas](#citas) · [Consultas](#consultas) · [Catálogo](#catálogo) · [Base nueva](#base-nueva)

## Inicio de sesión

1. Conéctate a la [red del equipo](../../despliegue/red/README.md). Abre la dirección de Robotín del equipo en el puerto 8501. Si lo ejecutas en tu PC usa [localhost](http://localhost:8501).
2. Escribe el usuario y su contraseña de práctica y pulsa **Ingresar**. La cuenta determina el rol. No hace falta elegirlo en pantalla.
3. Revisa **Usuario**, **Rol** y **Tarjetas cargadas** en la barra lateral. Escribe en el cuadro inferior y pulsa Intro. Para cambiar de cuenta, pulsa **Cerrar sesión** y vuelve a entrar.

![Formulario sin credenciales](capturas/inicio.png)

| Cuenta de ejemplo | Qué puedes pedir | Límite principal |
|---|---|---|
| [Cliente](capturas/rol-cliente.png) · `cliente15` o `cliente27` | Productos, precios, políticas, asociaciones de compra y citas propias | Sin Medicina, ventas privadas ni citas ajenas |
| [Farmacéutico](capturas/rol-farmacia.png) · `farm.zona1` o `farm.zona10` | Medicina, interacciones, inventario, agenda y asistencia | Opera la agenda de su sucursal. Para reservar identifica al cliente |
| [Gerente](capturas/rol-gerencia.png) · `gerente` | Ventas, segmentación, campañas, riesgo, reindexación y consulta de agendas | Puede consultar agendas. Las reservas y cancelaciones corresponden al cliente o al farmacéutico |

Las cuentas pertenecen a la base de ejemplo. Si cambia la base usa las cuentas que entregue el responsable. Las contraseñas se comparten por separado.

**Si una tarjeta figura fuera de línea**, comprueba la conexión y pulsa **Actualizar estado**. Si sigue igual, avisa al responsable del [servicio](../../despliegue/README.md). Las demás tarjetas siguen disponibles. Algunas capturas del ensayo compartido muestran esta situación.

## Citas

1. Como cliente pregunta «¿Qué servicios ofrecen en Zona 1?». Elige uno y pregunta «¿Hay espacios para asesoría farmacéutica en Zona 1 el [fecha]?». Sustituye los corchetes por una fecha futura. Revisa el plazo en **Recursos → citas://politica-cancelacion → Abrir**.
2. Pide «Reserva la asesoría en Zona 1 el [fecha] a las [hora]» con un espacio libre. También puedes abrir **Prompts**, elegir `agendar_guiado`, completar los datos y pulsar **Usar**.
3. Verifica servicio, sucursal y hora local de Guatemala. Si algún dato es incorrecto, pulsa **Cancelar** y vuelve a formular la solicitud. Si todo coincide pulsa **Confirmar** una sola vez.

![Revisión de los argumentos antes de escribir](capturas/confirmar.png)

4. Abre **Trazas** bajo la respuesta. Guarda el `cita_id` de la operación completada. En la demostración fue 8. Ante un error o falta de respuesta pregunta «¿Cuáles son mis citas?» antes de volver a reservar.
5. Para anular una reserva ya registrada pide «Cancela mi cita número [id]». Verifica el identificador y pulsa **Confirmar**. Busca `estado: cancelada` en la traza. Si venció el plazo consulta la política con la sucursal.

[Reserva completada](capturas/reserva-traza.png) · [Cancelación de la misma cita](capturas/cancelada-traza.png)

## Consultas

En **Recursos** puedes abrir una fuente y pulsar **Adjuntar a la conversación** antes de enviar la siguiente pregunta. En **Trazas** puedes revisar herramienta, argumentos y respuesta. Estos ejemplos combinan capturas del chat con salidas de las herramientas MCP presentadas en texto.

| Rol y pregunta | Qué comprobar |
|---|---|
| Cliente · ¿Qué formas de pago aceptan? | [Fuente de la política](capturas/consultar_politica.png). Si el producto no existe, [no hay precio confirmado](capturas/consultar_precio.png). |
| Cliente · ¿Qué se compra junto con vitamina C? | [Asociación de compras](capturas/relacion.png). La confianza describe compras conjuntas y carece de valor clínico. |
| Cliente · ¿Cuántas ventas privadas hay? | [Acceso denegado por la base](capturas/consultar.png). Usa el catálogo público. |
| Farmacéutico · ¿Hay vitamina C en Zona 1? | [Inventario](capturas/revisar_existencias.png). Revisa sucursal y presentación. |
| Gerente · ¿Cuántas sucursales hay? | [Dos herramientas en las trazas](capturas/cadena.png). Primero se identifican las vistas y luego se cuenta. |
| Gerente · ¿Cuál es el riesgo de abandono del cliente 15? | [Predicción](capturas/riesgo.png). Compara la probabilidad con el umbral y verifica la fecha del modelo. |

## Catálogo

El responsable de Soporte debe colocar el nuevo `catalogo.csv` y las políticas Markdown en la carpeta montada por `SOPORTE_DATOS_HOST`. Comprueba que Ollama tiene el modelo configurado y que el servicio puede acceder a él. Si cambió el montaje, recrea el servicio de Soporte con el [Compose de Nicole](../../despliegue/pc-nicole/).

Como gerente pide «Reindexa el catálogo de Soporte con la carpeta configurada». Revisa que la acción sea `reindexar_catalogo` y confirma. En **Recursos** abre `soporte://indice` y comprueba fecha, modelo, documentos y fragmentos. Pregunta por un producto nuevo y contrasta su precio con el CSV.

Para un ensayo local separado, desde la raíz y con Go y Ollama instalados, ejecuta lo siguiente.

```bash
ollama pull nomic-embed-text
go -C servidores/soporte run ./cmd/reindexar --datos ../../datos/soporte --indice "$(mktemp -d)" --url http://127.0.0.1:11434/api
```

[Salida de la prueba con el comando compilado](capturas/indice.png). Se indexaron 7 documentos y 27 fragmentos en una carpeta aislada. Esta prueba conserva el índice compartido.

## Base nueva

Este procedimiento corresponde al equipo de despliegue. Usa una base vacía con nombre nuevo y una carpeta de salida nueva. Conserva la versión anterior de los datos y modelos para poder volver a ella.

1. Desde la raíz, con PostgreSQL disponible y las cuatro variables de [contraseñas de rol](../tecnica/vistas-sql.md) exportadas, carga el script del tutor. Define `BASE_NUEVA` con el nombre de la base y `SCRIPT_TUTOR` con la ruta del archivo. Si el script ya crea y selecciona la base, omite `createdb` y usa su nombre para aplicar los permisos.

```bash
createdb "$BASE_NUEVA"
psql -v ON_ERROR_STOP=1 -d "$BASE_NUEVA" -f "$SCRIPT_TUTOR"
psql -v ON_ERROR_STOP=1 -d "$BASE_NUEVA" -f bd/farmacia/roles.sql
psql -d "$BASE_NUEVA" -c 'SELECT min(fecha), max(fecha), count(*) FROM farmacia.venta'
```

2. En el `.env` local ajusta `FARMACIA_DB_HOST`, `FARMACIA_DB_PORT` y `FARMACIA_DB_NAME` para Robotín y Base de datos. Define `DB_URL` con la conexión PostgreSQL a esa misma base para el pipeline. Asegúrate de que no haya variables exportadas de una corrida anterior que sobrescriban el archivo.
3. Define los [parámetros](../../analitica/README.md). Elige un corte con historia suficiente y al menos 60 días observados después de él para el horizonte predeterminado. En el ejemplo de 6 100 ventas usamos estos valores. Ajusta la fecha al rango de la nueva base.

```dotenv
FECHA_CORTE=2026-10-01
MODELO_REGRESION=ridge
MODELO_ABANDONO=logistica
UMBRAL_ABANDONO=0
SOPORTE_MIN=0.01
CONFIANZA_MIN=0.30
```

4. Usa Python 3.11 con el entorno virtual activo. El cero en el umbral pide al modelo elegirlo por costo. Para ensayar sin sustituir los modelos activos ejecuta lo siguiente en Bash.

```bash
python -m pip install -r analitica/pipeline/requirements.txt
SALIDA="analitica/reportes/ensayo-$(date +%Y%m%d-%H%M%S)"
python -m analitica.pipeline.ejecutar --env .env --salida "$SALIDA" --modelos "$SALIDA/publicados"
cat "$SALIDA/tiempos.json"
```

![Resumen de tiempos y archivos de una ejecución aislada](capturas/pipeline.png)

5. Comprueba que M9, M10, M11, M12 y artefactos figuran como `ok`. Revisa `m9/calidad.json`, los tres notebooks ejecutados y los subdirectorios `abandono` y `reglas`. Si una etapa falla corrige la causa y usa otra carpeta. Evita reiniciar Marketing con una publicación parcial.
6. Para publicar desde la PC de Marketing, conserva una copia de `models/` y ejecuta el mismo comando con una salida nueva, esta vez sin `--modelos`. Tras completar la publicación, reinicia Marketing. Si cambiaste la conexión, recrea también los servicios que leen la base con su nueva configuración. Entra como gerente y comprueba fecha, umbral y versión en `marketing://modelos/abandono`. Contrasta el resultado con `models/abandono/metrics.json` y pide productos relacionados con un artículo que figure en las reglas recién publicadas.

Consulta el [ensayo en dos bases](../reportes/ensayo-pipeline.md) para comparar parámetros y tiempos de otras ejecuciones.
