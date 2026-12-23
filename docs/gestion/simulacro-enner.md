# Simulacro de defensa y entrega individual · Enner

Usa una base descartable y cuentas de prueba. En cada ejercicio muestra
el resultado, ubica la decisión en el código y explica qué pasaría al
cambiar la entrada. Contrasta el recorrido con el [enunciado](../enunciado/PR2_enunciado.md).

## Recorrido de una pregunta

1. **Python y YAML.** Inicia sesión como cliente. ¿Por qué falta Medicina?
   Sigue la cuenta desde [cuentas.py](../../robotin/app/cuentas.py) hasta
   [roles.yaml](../../robotin/config/roles.yaml) y el
   [descubrimiento](../../robotin/app/mcp_cliente.py). Enseña cómo el cliente
   filtra herramientas y adjunta el JWT vigente. Repite como farmacéutico.
   Con una tarjeta desconectada, verifica qué otras consultas siguen disponibles.
2. **Prolog y Python.** En [Medicina](../../servidores/medicina/prolog/)
   identifica un hecho y la regla que lo usa. Cambia un síntoma presente a
   ausente, explica cómo cambia el resultado y señala cuándo faltan datos.
   Distingue el razonamiento local de la consulta de existencias a otra tarjeta.
3. **Go y SQL.** Sigue una consulta de catálogo hasta el
   [pool de Farmacia](../../servidores/base-datos/internal/db/). Compara
   una consulta permitida con el acceso a una vista reservada al gerente.
   Identifica los permisos efectivos en [roles.sql](../../bd/farmacia/roles.sql).
   Explica qué control queda si se omite el filtro del cliente.
4. **Go y recuperación documental.** Localiza cómo se crea el
   [índice de Soporte](../../servidores/soporte/internal/indice/). Cambia un
   precio en una copia del catálogo, reindexa como gerente y compara la fuente
   recuperada. ¿Por qué pueden cambiar los resultados sin entrenar el modelo?
5. **TypeScript.** En [Marketing](../../servidores/marketing/src/) muestra
   la estandarización de variables y justifica la elección de k con inercia
   y silueta. Explica un centroide en las unidades originales. Compara
   pertenecer a un segmento con superar un umbral de riesgo individual.

## Reserva concurrente

- Consulta una franja disponible. Rechaza la primera confirmación y verifica
  que la agenda siga igual. Después confirma en dos sesiones para la misma
  sucursal y franja. ¿Por qué consultar disponibilidad no basta?
- Ubica la transacción en [agenda.py](../../servidores/citas/src/agenda.py)
  y la exclusión en [citas.sql](../../bd/citas/citas.sql). Dos intervalos
  activos superpuestos compiten por la misma sucursal. Los intervalos
  consecutivos pueden compartir el límite porque el extremo final se excluye.
- Compara `mis_citas` con otra cuenta. Explica cómo las políticas por fila
  usan la identidad del JWT. Revisa en [Calendar](../tecnica/citas-google.md)
  qué datos salen de PostgreSQL y qué ocurre si falla la creación del evento.
  Cancela la reserva de prueba y vuelve a comprobar la disponibilidad.

## Ensayo con datos nuevos

Ejecuta el [pipeline](../../analitica/README.md) con salida nueva y publicación
aislada. Cronometra desde el lanzamiento. El límite de preparación del grupo
es de 20 minutos. Abre los siguientes resultados durante la explicación.

| Resultado | Pregunta para defenderlo |
|---|---|
| M9, `calidad.json` | ¿Cuántos registros se descartaron por tabla y qué clave evita dejar detalles huérfanos? |
| M10, notebook ejecutado | ¿Qué evidencia SQL respalda la causa de un quiebre? Compara el error del pronóstico con una línea base temporal. |
| M11, matriz de confusión | ¿Qué compras se permiten en las variables y cuáles definen la etiqueta? Baja el umbral y explica el costo de contactar a más clientes. |
| M12, reglas | ¿Qué añade el lift a la confianza? Compara el acierto top-5 con los productos más vendidos. |
| Marketing, después del reinicio | Contrasta la fecha de corte y el umbral con las métricas publicadas. ¿Cómo detectarías un montaje antiguo? |

## Cierre personal

- [ ] Revisar los PR pendientes, la aprobación y el CI del commit de entrega.
- [ ] Repetir el recorrido sin apuntes y registrar las dudas que queden.
- [ ] Verificar la versión publicada por el capitán, los enlaces, los permisos
      y que los adjuntos no incluyan credenciales ni archivos de entorno.
- [ ] Entregar individualmente en UEDI antes de las 23:59 del 27/12/2026
      y conservar la constancia.
