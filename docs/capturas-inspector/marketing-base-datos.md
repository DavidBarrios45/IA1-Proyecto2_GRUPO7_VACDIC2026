# Marketing y Base de datos en MCP Inspector

Se usó MCP Inspector 2.21.0 con transporte Streamable HTTP y un JWT de gerente.
Las capturas corresponden a los servicios del equipo. Un proxy de prueba en
loopback añadió el encabezado de autorización a las llamadas de los puertos
18003 y 18004 y las remitió a 8003 y 8004 respectivamente. Para repetir la
prueba se puede conectar directamente a cada servidor.

## Conexión desde la raíz del proyecto

Con Node.js y Python instalados, exporta las variables de la red privada y
`JWT_SECRET` en una terminal local. Usa el identificador real de la cuenta
de prueba. Este ejemplo usa el gerente de los datos de ejemplo.

```bash
python scripts/generar_token.py --rol gerente --user-id 1 --minutos 10
npx -y @modelcontextprotocol/inspector@2.21.0
```

Abre la dirección local que imprime Inspector. En **Servers → Add Servers →
Add manually**, elige `streamable-http`. Para Marketing introduce el valor
de `MCP_MARKETING_URL` y para Base de datos el de `MCP_BASE_DATOS_URL`.
Configura el encabezado `Authorization` con `Bearer` seguido de un espacio y
el JWT en la conexión. Activa un servidor a la vez. Ante un 401 verifica
la vigencia del JWT y el secreto compartido. Mantén fuera de las capturas
la terminal, la URL privada de Inspector y los encabezados.

## Marketing

| Pestaña y acción | Resultado observado |
|---|---|
| Tools → `riesgo_abandono` con `cliente_id=15` | [Devuelve probabilidad, umbral y versión](marketing-valida.png) |
| Repetir con `cliente_id=999999` | [Error por falta de historial](marketing-invalida.png) |
| Resources → `marketing://modelos/abandono` | [Ficha del clasificador cargado](marketing-recurso.png) |
| Prompts → `explicar_segmentacion` sin argumentos | [Instrucciones para justificar los segmentos](marketing-prompt.png) |

## Base de datos

| Pestaña y acción | Resultado observado |
|---|---|
| Tools → `describir_vista` con `nombre=v_sucursales` | [Tipos de columna y consulta de ejemplo](bd-valida.png) |
| Repetir con `nombre=v_inexistente` | [Error de vista inexistente o no visible](bd-invalida.png) |
| Resources → `bd://vistas` | [Vistas visibles para el rol](bd-recurso.png) |
| Prompts → `pregunta_a_sql` con «¿Cuántas sucursales hay?» | [Guía de consulta de solo lectura](bd-prompt.png) |

Los errores prueban la validación de los argumentos sobre esta base.
Obtener el prompt solo devuelve instrucciones. Para comprobar el resultado
SQL hay que ejecutar la consulta con la herramienta correspondiente.
