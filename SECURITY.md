# Seguridad de Robotín

Robotín es un proyecto académico con datos ficticios. Evita conectar historias clínicas, credenciales de producción o calendarios personales durante las pruebas.

## Comunicar una vulnerabilidad

1. Abre la [sección Security del repositorio](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/security). Si aparece **Report a vulnerability**, usa ese formulario privado.
2. Si el formulario no está disponible, solicita un canal privado al [equipo](README.md#equipo). Puedes abrir un [issue de coordinación](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/new?template=tarea.yml) con el título «Solicitud de contacto privado» y tu usuario de GitHub. Omite el componente afectado, los detalles del hallazgo y tus datos de contacto personales.
3. Comparte únicamente por el canal privado la versión o commit, el rol utilizado, el impacto observado y los pasos mínimos con datos ficticios. Elimina claves, tokens y cadenas de conexión, incluso en capturas y trazas.

Si una credencial quedó expuesta, quien la administra debe revocarla o rotarla cuanto antes. Avisa al equipo en privado para revisar el historial y los registros de ejecución.

## Desarrollo local

- Parte de [`.env.example`](.env.example) y guarda los valores locales fuera del control de versiones. Mantén los archivos de Google fuera del repositorio.
- Revisa las salidas de notebooks, los informes y las capturas antes de compartirlos.
- Si cambias permisos, prueba tanto el acceso permitido como el rechazo desde otro rol. Consulta el [contrato JWT](docs/tecnica/contrato-jwt.md) y las [vistas SQL](docs/tecnica/vistas-sql.md).

Para errores funcionales sin información sensible, utiliza la [guía de contribución](CONTRIBUTING.md).
