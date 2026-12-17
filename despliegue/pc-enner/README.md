# Despliegue de Citas en la PC de Enner

Requiere Docker Compose v2, el esquema de Citas y la configuración de [Google Calendar](../../docs/tecnica/citas-google.md).

1. En esta carpeta crea un archivo `.env` ignorado por Git, usando como referencia `.env.example` en la raíz. Define `POSTGRES_PASSWORD`, `ROBOTIN_CITAS_PASSWORD`, `JWT_SECRET` y la ruta absoluta `GOOGLE_CREDENTIALS_FILE`. Configura `ORIGINS_PERMITIDOS` si usas un cliente web.
2. Autoriza la lectura del JSON al usuario del contenedor (UID 10001) según la configuración de tu motor. Por ejemplo, en Docker rootful en Linux puedes dar acceso exclusivamente a ese UID con `setfacl -m u:10001:r "$GOOGLE_CREDENTIALS_FILE"` sobre el archivo local. En un motor con SELinux, permite el acceso al bind mount con el etiquetado correspondiente del motor.
3. Para conectar Robotín desde otra computadora, define `CITAS_BIND_HOST` con la IP de la red privada de Enner. El valor inicial publica MCP solo en la interfaz local. PostgreSQL queda en `127.0.0.1:5434`.
4. Desde esta carpeta ejecuta `docker compose up -d --build --wait` y revisa `docker compose ps`. En el primer arranque se crea un volumen propio de este Compose. Si ya existen citas en otro volumen, migra esa base antes de reemplazar el servicio.

Inspecciona `http://127.0.0.1:8005/mcp` si se usó el enlace local. Desde Robotín
usa la dirección privada con el mismo puerto y el JWT del grupo.
