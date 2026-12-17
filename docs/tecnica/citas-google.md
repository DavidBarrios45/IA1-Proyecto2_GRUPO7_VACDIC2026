# Google Calendar para Citas

La PC de Enner ejecuta el servidor MCP y conserva sus credenciales. PostgreSQL guarda el calendario asociado a cada horario y el identificador del evento de cada cita. La aplicación consulta disponibilidad con `freeBusy` y escribe eventos sin invitados ni datos personales.

## Configuración en la cuenta de Google

1. En [Google Cloud Console](https://console.cloud.google.com/), crea o selecciona el proyecto académico y habilita **Google Calendar API** en **APIs y servicios → Biblioteca**.
2. En **IAM y administración → Cuentas de servicio**, crea una cuenta de servicio exclusiva de Citas. No necesita un rol general del proyecto para acceder a calendarios compartidos. Si tu organización permite claves, crea una clave JSON para esa cuenta.
3. Desde [Google Calendar](https://calendar.google.com/), crea al menos dos calendarios secundarios, uno por cada sucursal que se probará. Usa `America/Guatemala` como zona horaria. En **Configuración y uso compartido**, comparte cada calendario con el correo de la cuenta de servicio y concede **Hacer cambios en eventos**. Mantén los calendarios privados. Si la organización restringe el acceso, pide la habilitación al administrador. [Permisos de calendarios](https://developers.google.com/workspace/calendar/api/concepts/sharing).
4. En **Integrar calendario**, copia su **ID del calendario**. Guárdalo en la configuración local. Guarda la clave fuera del repositorio, por ejemplo en `~/.config/robotin/citas-google.json`, con permisos `chmod 600`, y configura `GOOGLE_CREDENTIALS_FILE` con su ruta absoluta. Nunca adjuntes el JSON a un issue, PR, chat o captura.

## Asociar los calendarios con los horarios

1. En la base de Citas, consulta qué sucursales tienen horario:

   ```sql
   SELECT DISTINCT sucursal_id, sucursal_nombre
   FROM agenda.horario_atencion
   ORDER BY sucursal_id;
   ```

2. Conecta como administrador con `psql`. Sustituye los valores entre ángulos por el ID de sucursal y el ID de Google de **esa misma sucursal**. Repite por cada sucursal habilitada. Esto actualiza los horarios existentes y conserva las citas:

   ```sql
   \set sucursal <ID_DE_SUCURSAL>
   \set calendario <ID_DEL_CALENDARIO>
   UPDATE agenda.horario_atencion
   SET calendario_google = :'calendario'
   WHERE sucursal_id = :'sucursal'::integer;
   ```

3. Configura todos los horarios que se usarán antes de reservar. Si se migra una sucursal con citas activas, conserva el calendario original hasta resolver esas citas, pues sus identificadores de evento pertenecen a ese calendario.

## Comprobación en la PC de Enner

Con el servidor de Citas implementado y configurado, genera un JWT local con el [contrato JWT](contrato-jwt.md) y abre `/mcp` en MCP Inspector. En cada uno de los dos calendarios, consulta un horario futuro, agenda una cita de prueba y verifica el evento en Google Calendar. Luego cancélala dentro del plazo del servicio y verifica que el evento desaparezca y la fila quede cancelada. Usa datos académicos.

Si falla `freeBusy`, comprueba el ID, los permisos de la cuenta de servicio y que la API esté habilitada. Google indica errores por calendario incluso cuando la respuesta HTTP es exitosa. [Referencia de freeBusy](https://developers.google.com/workspace/calendar/api/v3/reference/freebusy/query).
