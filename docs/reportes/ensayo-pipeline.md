# Ensayo del orquestador M9–M12

Se prepararon dos bases descartables en PostgreSQL 16 con los scripts de
Farmacia del tutor. La base alterna conservó las ventas y detalles de una
sucursal. Cada ensayo ejecutó M9 real y tres notebooks sintéticos que
comprueban los parámetros, la lectura de los CSV limpios y la publicación
de archivos de prueba por etapa.

| Entrada | Ventas en origen | M9 | M10 | M11 | M12 | Total |
|---|---:|---:|---:|---:|---:|---:|
| Base del tutor | 6 100 | 0,594 s | 1,742 s | 1,122 s | 1,056 s | 4,516 s |
| Base alterna | 2 114 | 0,359 s | 1,103 s | 1,091 s | 1,071 s | 3,625 s |

Ambos ensayos completaron la lectura de PostgreSQL, la limpieza, la ejecución
ordenada de los notebooks y la publicación de cuatro archivos de prueba. Los
tiempos incluyen el arranque de los kernels.

## Segundo ensayo · 21 de diciembre de 2026

Se ejecutaron M9, el notebook real de M10 (quiebres y pronóstico) y el
notebook real de M12 (reglas de asociación). M11 sigue pendiente de #42:
se usó un notebook temporal de simulación que comprobó los CSV de M9 y
generó dos archivos de prueba. Se emplearon PostgreSQL 16, Python 3.11 y
Papermill. Las fechas de corte se calcularon con el percentil 80 de las
ventas de cada base; la base alterna conserva una sucursal.

| Base | Ventas | M9 | M10 | M11 simulado | M12 | Publicación | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tutor | 6 100 | 0,608 s | 13,593 s | 0,802 s | 2,823 s | 0,002 s | 17,829 s |
| Alterna | 2 114 | 0,419 s | 8,855 s | 0,800 s | 2,775 s | 0,002 s | 12,852 s |

Las dos corridas produjeron tres notebooks ejecutados, los CSV limpios,
`calidad.json`, `tiempos.json` y los dos artefactos reales de reglas de
asociación. Los cuatro archivos se publicaron en directorios aislados de
ensayo, incluyendo los dos archivos simulados de abandono. Los artefactos
de prueba no se incorporaron a `models/` del proyecto.

La primera ejecución reveló advertencias de Papermill por parámetros
ajenos a M10 y un comentario en su celda de parámetros. Se ajustó la
inyección por etapa y se repitieron las dos ejecuciones con éxito. El
entorno único del pipeline instaló todas las dependencias disponibles;
las suites de M9, M10 y M12 aprobaron 20 pruebas.

## Ensayo completo del 22 de diciembre de 2026

**Las dos corridas terminaron en menos de 24 segundos**, incluido el arranque
de Python. Se ejecutó M9 y se procesaron los tres notebooks reales con Papermill
en Python 3.11 y PostgreSQL 16 local. Se usó el orquestador de `1cabc25` con
el horizonte predeterminado de 60 días. El tiempo de preparación de las bases
y la instalación de dependencias quedan fuera de la medición.

| Base | Ventas | M9 | M10 | M11 | M12 | Publicación | Total interno | Tiempo de pared |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ejemplo, 4 sucursales | 6 100 | 0,516 s | 9,078 s | 8,886 s | 2,165 s | 0,002 s | 20,647 s | 23,262 s |
| Alterna, 1 sucursal | 2 114 | 0,273 s | 5,868 s | 10,423 s | 2,008 s | 0,001 s | 18,574 s | 19,388 s |

### Cómo repetir la prueba

1. Cargar `bd/farmacia/01_esquema.sql` y `02_datos_ejemplo.sql` en una base
   descartable. Clonarla y conservar en la copia las ventas de la sucursal de
   menor ID y sus detalles. Mantener intactas las tablas maestras.
2. En cada base obtener el corte con
   `SELECT (percentile_disc(0.8) WITHIN GROUP (ORDER BY fecha))::date FROM farmacia.venta`.
   Usar la conexión correspondiente en `DB_URL` y confianza mínima 0,30.
   Para reproducir el entorno, limitar OpenBLAS, OpenMP y MKL a un hilo.
3. Ejecutar en Bash con las variables exportadas y directorios nuevos por base.
   Comparar el tiempo de pared de `time` con el desglose en `tiempos.json`.

```bash
time python -m analitica.pipeline.ejecutar --salida "$SALIDA" --modelos "$PUBLICADOS"
```

| Base | Corte | Regresión | Clasificador | Umbral | Soporte |
|---|---|---|---|---:|---:|
| Ejemplo | 2026-08-12 | ridge | logistica | 0,50 | 0,01 |
| Alterna | 2026-08-15 | poisson | bosque | 0,45 | 0,02 |

### Verificaciones e incidencias

Las cinco etapas quedaron en estado `ok` en ambas bases. Ninguna celda
registró errores. Se validaron los ONNX con `onnx.checker.check_model`,
se contrastaron clasificador y umbral en las métricas y se compararon byte
por byte los cuatro archivos de cada corrida con sus copias publicadas.
Ambas produjeron ocho reglas. La tasa de acierto top-5 fue 74,93 % y 73,57 %
respectivamente. Los directorios de publicación se mantuvieron separados
de los modelos de Marketing.

Los kernels locales advirtieron sobre transporte TCP sin cifrado. La prueba
se realizó en la misma máquina, sin exponer los kernels a la red del equipo.
El límite de 20 minutos se cumplió para estas dos entradas. La medición
distribuida y el arranque del resto de servicios corresponden al ensayo grupal.
