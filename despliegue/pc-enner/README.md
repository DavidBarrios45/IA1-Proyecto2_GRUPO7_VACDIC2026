# Despliegue de Citas en la PC de Enner

Este Compose reúne el servidor MCP de Citas y su base PostgreSQL 16. PostgreSQL
publica un puerto local y almacena la agenda en un volumen persistente.
El servicio MCP escucha en `8005` y la interfaz publicada se controla con
`CITAS_BIND_HOST`, cuyo valor predeterminado es `127.0.0.1`.

La aplicación se ejecuta con el usuario de contenedor 10001 por defecto.
`CITAS_CONTAINER_USER` permite configurar el UID:GID no privilegiado que
puede leer el archivo en Docker sobre Linux. La credencial
externa de Calendar se monta como archivo de solo lectura. Los valores
operativos residen en el entorno local.
