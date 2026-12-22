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

El criterio de menos de 20 minutos del issue #52 será evaluado con el
entrenamiento y los artefactos reales de M11 una vez completados #42 y #51,
y la integración final de M10 y M12 (#53 y #49).
