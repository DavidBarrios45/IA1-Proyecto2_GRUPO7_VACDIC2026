# Red privada del grupo

Las 4 computadoras se unen con [Tailscale](https://tailscale.com/), cada una desde su casa. El plan gratuito Personal admite hasta 6 usuarios en una misma red ([precios](https://tailscale.com/pricing)).

## Quién expone qué

| PC | Puertos | Quién necesita llegar |
|---|---|---|
| Nicole | `8001` Medicina, `8002` Soporte | Robotín (David) |
| Álvaro | `8003` Marketing, `8004` Base de datos | Robotín. Medicina (Nicole) también usa `8004` |
| Álvaro | `5433` PostgreSQL de la farmacia | Robotín, solo para el inicio de sesión (`robotin_auth`) |
| Enner | `8005` Citas | Robotín |

El PostgreSQL de Citas no se expone: solo lo usa el servidor de Citas en su misma PC.

## 1. Instalar y unirse

1. David crea la red (tailnet) con su cuenta e invita a los otros tres desde la [consola de administración](https://login.tailscale.com/admin/users).
2. Cada quien acepta la invitación e instala el cliente. En Windows:

   ```powershell
   winget install --id Tailscale.Tailscale
   ```

3. Iniciar sesión desde el icono de Tailscale, eligiendo la red del grupo.
4. Verificar y anotar el nombre y la IP propios:

   ```powershell
   tailscale status
   tailscale ip -4
   ```

## 2. Nombres de host y `.env`

Con [MagicDNS](https://tailscale.com/kb/1081/magicdns) cada PC se alcanza por su nombre (el que muestra `tailscale status`). Las direcciones van **solo en el `.env`** de cada PC, nunca en el código ni en Git:

```dotenv
MCP_MEDICINA_URL=http://<pc-nicole>:8001/mcp
MCP_SOPORTE_URL=http://<pc-nicole>:8002/mcp
MCP_MARKETING_URL=http://<pc-alvaro>:8003/mcp
MCP_BASE_DATOS_URL=http://<pc-alvaro>:8004/mcp
MCP_CITAS_URL=http://<pc-enner>:8005/mcp
FARMACIA_DB_HOST=<pc-alvaro>
```

Si un contenedor de Docker no resuelve el nombre, usar la IP de `tailscale ip -4`.

## 3. Abrir los puertos

- Los servicios deben escuchar en una interfaz alcanzable, no solo en `127.0.0.1`. En la PC de Enner el Compose usa `127.0.0.1` por defecto: definir `CITAS_BIND_HOST` con su IP de Tailscale.
- En Windows, permitir los puertos propios solo por la interfaz de Tailscale (PowerShell como administrador, ajustando `-LocalPort`):

  ```powershell
  New-NetFirewallRule -DisplayName "Robotin" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8001,8002 -InterfaceAlias "Tailscale"
  ```

## 4. Comprobar la conexión

Antes de tener los servidores, se prueba con `scripts/probar_red.py` (Python 3.11, sin dependencias).

En la PC que expone, con sus puertos:

```powershell
python scripts/probar_red.py escuchar 8001 8002
```

Desde la otra PC:

```powershell
python scripts/probar_red.py comprobar <pc-nicole>:8001 <pc-nicole>:8002
```

Para PostgreSQL basta `comprobar <pc-alvaro>:5433` con la base levantada. Al terminar, detener `escuchar` con Ctrl+C.

### Registro de verificación

Las 4 PCs están unidas a la red. El ping (`tailscale ping`) confirma que la PC responde; el puerto se comprueba aparte, porque el ping no pasa por el firewall.

| Origen → destino | Ping (17/12) | Puertos | Puerto verificado |
|---|:-:|---|:-:|
| David → Nicole | Responde | 8001, 8002 | Sí (17/12) |
| David → Álvaro | Responde | 8003, 8004, 5433 | Sí (17/12) |
| David → Enner | Responde | 8005 | Sí (17/12) |
| Nicole → Álvaro | — | 8004 | Sí (17/12) |

## 5. Reconectarse

| Síntoma | Qué hacer |
|---|---|
| La PC aparece como `offline` en `tailscale status` | Abrir Tailscale, o ejecutar `tailscale up` |
| La sesión venció | `tailscale login` y entrar de nuevo a la red del grupo |
| `tailscale ping <pc>` responde pero el puerto falla | Revisar que el servicio esté levantado, la interfaz en la que escucha y el firewall |
| El nombre no resuelve | Usar la IP de `tailscale ip -4` de esa PC |

Antes de la calificación: confirmar que la sesión siga activa en las 4 PCs y que no estén en suspensión.

## 6. Respaldo: Cloudflare Tunnel

Si Tailscale falla, cada servidor MCP se puede publicar con un [túnel rápido](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/):

```powershell
cloudflared tunnel --url http://localhost:8001
```

La URL `https://…trycloudflare.com` que muestra (más `/mcp`) va en la variable `MCP_*_URL` correspondiente. Cambia en cada arranque y queda accesible desde internet, así que la única protección es el token: cerrar el túnel al terminar. No cubre PostgreSQL, y hay que probar cada servidor con MCP Inspector a través del túnel antes de depender de él.
