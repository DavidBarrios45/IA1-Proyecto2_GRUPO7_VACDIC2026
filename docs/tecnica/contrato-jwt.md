# Contrato de autenticación (JWT) y puertos

Contrato compartido entre Robotín y los 5 servidores MCP. Cualquier cambio se acuerda en el grupo y entra por PR. Issue: T1.5.

## 1. Cómo viaja el token

Robotín envía en **cada** solicitud HTTP a un servidor:

```
Authorization: Bearer <jwt>
```

- El token lo firma el código de Robotín, por sesión, al iniciar sesión. **El modelo de lenguaje nunca lo ve, no lo genera ni decide su contenido.**
- Se agrega en la capa de transporte (encabezados de la conexión MCP), no en los mensajes de la conversación.
- Los servidores nunca registran el token en logs. Solo pueden registrar `rol` y `user_id`.

## 2. Algoritmo y secreto

| Elemento | Acuerdo |
|---|---|
| Algoritmo | `HS256`, y **solo ese**. Se rechaza `none` y cualquier otro algoritmo |
| Secreto | `JWT_SECRET`, el mismo en las 4 PCs, en el `.env` de cada una (ignorado por Git) |
| Largo mínimo | 32 caracteres, aleatorio: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| Entrega a los compañeros | Por un canal privado. Nunca por el repositorio, issues, PRs ni capturas |
| Si se filtra | Se avisa al grupo, se genera uno nuevo y se reemplaza en las 4 PCs |

Los servidores deben fijar el algoritmo al verificar (por ejemplo `algorithms=["HS256"]` en PyJWT, o validar `alg` en `golang-jwt` y `jose`), nunca confiar en el que declare el token.

## 3. Claims

| Claim | Tipo | Significado |
|---|---|---|
| `rol` | texto | `"cliente"`, `"farmaceutico"` o `"gerente"` |
| `user_id` | texto | Identificador del usuario autenticado (`usuario_id` de `usuario_app`, como texto) |
| `cliente_id` | entero o `null` | Cliente vinculado a la cuenta (`cliente_id` de la tabla `cliente`) |
| `sucursal_id` | entero o `null` | Sucursal del farmacéutico (`sucursal_id` de la tabla `sucursal`) |
| `exp` | entero | Expiración, en segundos desde 1970 (UTC) |
| `servicio` | texto, opcional | Solo en tokens de servicio: `"medicina"` o `"marketing"` |

Todos los claims salvo `servicio` están siempre presentes; los que no aplican van con `null`.

### Reglas según el rol

Son las mismas que impone la tabla `usuario_app` de la base de la farmacia.

| Rol | `cliente_id` | `sucursal_id` |
|---|---|---|
| `cliente` | **obligatorio** | `null` |
| `farmaceutico` | `null` | **obligatorio** (salvo token de servicio, ver sección 5) |
| `gerente` | `null` | `null` |

Un token que incumple estas reglas es inválido (`401`), aunque la firma sea correcta.

### Origen de la identidad

`rol`, `cliente_id` y `sucursal_id` se toman **solo del token**. Si una tool recibe un argumento con el mismo nombre (por ejemplo `cliente_id` en `agendar_cita`), se ignora cuando el rol es `cliente`. El modelo nunca decide quién es el usuario.

## 4. Vigencia y renovación

| Elemento | Acuerdo |
|---|---|
| Vigencia | 10 minutos (configurable con `JWT_EXPIRA_MINUTOS`, entre 5 y 15) |
| Renovación | Robotín firma un token nuevo antes de que venza, mientras la sesión siga activa |
| Holgura de reloj | Los servidores aceptan hasta 30 segundos de desfase en `exp` |
| Sesión cerrada | Robotín deja de firmar tokens para esa sesión |

## 5. Tokens de servicio

Medicina y Marketing consultan al servidor de Base de datos (`:8004`) como clientes MCP. Para eso firman su propio token con el mismo `JWT_SECRET`:

| Servidor | `rol` | `user_id` | `servicio` | `sucursal_id` |
|---|---|---|---|---|
| Medicina | `farmaceutico` | `svc:medicina` | `medicina` | `null` |
| Marketing | `gerente` | `svc:marketing` | `marketing` | `null` |

- Vigencia de 5 minutos. Se firma uno nuevo al vencer, nunca se guarda en disco.
- La excepción de `sucursal_id` en el rol `farmaceutico` aplica **solo** cuando `servicio` está presente.
- Con este token, el servidor de Base de datos abre la conexión con el usuario de PostgreSQL del rol (`robotin_farmaceutico` o `robotin_gerente`). Lo que ve lo decide PostgreSQL con `roles.sql`.

## 6. Qué valida cada servidor, y en qué orden

| # | Verificación | Si falla |
|---|---|---|
| 1 | `Origin` (si viene): debe estar en `ORIGINS_PERMITIDOS` | `403` `origen_no_permitido` |
| 2 | Existe `Authorization: Bearer …` | `401` `token_ausente` |
| 3 | Algoritmo `HS256`, firma correcta y `exp` vigente | `401` `token_invalido` o `token_expirado` |
| 4 | Claims completos y coherentes con el rol (sección 3) | `401` `token_invalido` |
| 5 | El rol puede usar este servidor (sección 8) | `403` `rol_no_permitido` |
| 6 | La tool, resource o prompt está permitido para el rol | Error de la herramienta, sin ejecutar nada |

Formato de las respuestas de error (JSON, `Content-Type: application/json`):

```json
{"error": "token_invalido", "detalle": "firma inválida"}
```

- Las respuestas `401` llevan además `WWW-Authenticate: Bearer realm="robotin"`.
- El `detalle` es genérico: nunca incluye el token, el secreto, rutas internas ni la causa exacta de una firma fallida.
- Códigos de `error`: `token_ausente`, `token_invalido`, `token_expirado`, `origen_no_permitido`, `rol_no_permitido`.

### Encabezado `Origin`

Protege contra ataques desde navegadores (DNS rebinding):

- `ORIGINS_PERMITIDOS`: lista separada por comas en el `.env` de cada servidor. Por ejemplo, la URL donde corre MCP Inspector o la interfaz de Robotín.
- Si la solicitud **trae** `Origin` y no está en la lista: `403`.
- Si **no** trae `Origin` (clientes que no son navegador, como Robotín o las pruebas automáticas): se continúa con la verificación del token.

## 7. Puertos y responsables

Todos los servidores usan Streamable HTTP en el endpoint `/mcp`. **Prohibido `stdio`.**

| Servidor | Puerto | Responsable | PC | Lenguaje |
|---|:-:|---|---|---|
| Medicina | `8001` | Nicole | pc-nicole | Python + Prolog |
| Soporte al cliente | `8002` | Nicole | pc-nicole | Go |
| Marketing | `8003` | Álvaro | pc-alvaro | TypeScript |
| Base de datos | `8004` | Álvaro | pc-alvaro | Go |
| Citas | `8005` | Enner | pc-enner | Python |
| Robotín (interfaz) | a elección | David | pc-david | Python |

PostgreSQL: la farmacia corre en la PC de Álvaro y Citas en la de Enner. Los puertos del Compose del tutor son `5433` y `5434`. Hay que fijarlos antes de cerrar M1 (el plan menciona `5432` y `5433`).

Las direcciones reales (nombre de host en la red privada) van en `robotin/config/servers.yaml`, leídas de variables de entorno. Nunca en el código.

## 8. Qué rol puede usar cada servidor

| Servidor | cliente | farmacéutico | gerente |
|---|:-:|:-:|:-:|
| Medicina | — | ✅ | ✅ |
| Soporte | ✅ | ✅ | ✅ |
| Marketing | solo `productos_relacionados` | solo `productos_relacionados` | todo |
| Base de datos | ✅ (usuario `robotin_cliente`) | ✅ (`robotin_farmaceutico`) | ✅ (`robotin_gerente`) |
| Citas | ✅ (solo sus citas) | ✅ (su sucursal) | ✅ (solo lectura) |

Cada servidor, además, filtra por rol su lista de tools, resources y prompts (`tools/list` devuelve solo lo permitido). El detalle por rol está en el enunciado y en `robotin/config/roles.yaml`.

## 9. Token de ejemplo para MCP Inspector

> **El secreto de práctica es público y no es real. Nunca se usa fuera de pruebas locales.**
>
> `JWT_SECRET = secreto-de-practica-NO-ES-REAL-0123456789`

Estos tres tokens se generaron con ese secreto y vencen el **31/12/2026 23:59:59 UTC**. Solo sirven para un servidor que arranque con ese mismo secreto de práctica.

| Rol | Claims | Token |
|---|---|---|
| cliente | `user_id` `12`, `cliente_id` `15` | `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjbGllbnRlX2lkIjoxNSwiZXhwIjoxNzk4NzYxNTk5LCJyb2wiOiJjbGllbnRlIiwic3VjdXJzYWxfaWQiOm51bGwsInVzZXJfaWQiOiIxMiJ9.u-5qR3WDa-9AuTh9onk3PfkRuRpwaXFkVZqrB_cJyU0` |
| farmacéutico | `user_id` `3`, `sucursal_id` `2` | `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjbGllbnRlX2lkIjpudWxsLCJleHAiOjE3OTg3NjE1OTksInJvbCI6ImZhcm1hY2V1dGljbyIsInN1Y3Vyc2FsX2lkIjoyLCJ1c2VyX2lkIjoiMyJ9.yE6F9-PvDPqiBymWYFzxhgY25xPHSPY_N_wIgOe6tCI` |
| gerente | `user_id` `1` | `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJjbGllbnRlX2lkIjpudWxsLCJleHAiOjE3OTg3NjE1OTksInJvbCI6ImdlcmVudGUiLCJzdWN1cnNhbF9pZCI6bnVsbCwidXNlcl9pZCI6IjEifQ.b2PRDwbCKUEqUSUUozSXlkpJ9jOCs19ID1SXWL9_BvI` |

### Generar tokens propios

Con el secreto real del grupo, `scripts/generar_token.py` genera y verifica tokens (solo biblioteca estándar de Python):

```bash
# Bash                                   # PowerShell
export JWT_SECRET="<secreto del .env>"   $env:JWT_SECRET = "<secreto del .env>"

python scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15
python scripts/generar_token.py --rol farmaceutico --user-id 3 --sucursal-id 2 --minutos 30
python scripts/generar_token.py --rol gerente --user-id 1
python scripts/generar_token.py --rol gerente --servicio marketing        # token de servicio
python scripts/generar_token.py --verificar <token>
```

### Usarlo en MCP Inspector

1. Levantar el servidor con el mismo `JWT_SECRET` que el token.
2. Abrir MCP Inspector: `npx @modelcontextprotocol/inspector`.
3. Elegir el transporte **Streamable HTTP** e ingresar la URL, por ejemplo `http://localhost:8001/mcp`.
4. En el panel *Authentication*, pegar el token como Bearer, o definir el encabezado `Authorization` con el valor `Bearer <token>`.
5. Conectar y verificar tools, resources y prompts. Repetir sin token, o con un carácter cambiado, y comprobar que el servidor responde `401`.

## 10. Pruebas obligatorias en cada servidor

Cada servidor incluye pruebas automáticas, con un cliente MCP real y sin modelo de lenguaje (`pytest`, `go test` o Vitest/Jest). Como mínimo:

| Caso | Resultado esperado |
|---|---|
| Sin encabezado `Authorization` | `401` `token_ausente` |
| Token con la firma alterada | `401` `token_invalido` |
| Token firmado con otro secreto | `401` `token_invalido` |
| Token expirado (más allá de la holgura) | `401` `token_expirado` |
| Token con `alg: none` | `401` `token_invalido` |
| Rol `cliente` sin `cliente_id`, o `farmaceutico` sin `sucursal_id` | `401` `token_invalido` |
| `Origin` que no está en la lista | `403` `origen_no_permitido` |
| Rol que no puede usar el servidor (cliente en Medicina) | `403` `rol_no_permitido` |
| Token válido | La conexión se establece y `tools/list` devuelve solo lo permitido al rol |

## 11. Variables de entorno relacionadas

| Variable | Uso |
|---|---|
| `JWT_SECRET` | Secreto compartido (todas las PCs) |
| `JWT_EXPIRA_MINUTOS` | Vigencia de los tokens de sesión que firma Robotín |
| `ORIGINS_PERMITIDOS` | Orígenes aceptados por cada servidor (separados por comas) |

## 12. Decisiones abiertas

Se resuelven con el grupo antes de cerrar M1:

1. **Tokens de servicio sin `sucursal_id`:** Medicina necesita consultar existencias de todas las sucursales, así que su token de servicio no lleva una sucursal. Álvaro debe confirmar que el servidor de Base de datos lo acepta. El acceso real lo limita `robotin_farmaceutico` en PostgreSQL.
2. **Puertos de PostgreSQL:** fijar `5433`/`5434` (Compose del tutor) o `5432`/`5433` (plan).
3. **Reintento tras `401` por expiración:** propuesta: Robotín renueva el token y reintenta una sola vez.
