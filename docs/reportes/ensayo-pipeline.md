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
tiempos incluyen el arranque de los kernels. Falta medir el entrenamiento y la
generación de artefactos con M10 de David, M11 de Álvaro y M12 de Nicole. Estos
tiempos corresponden al ensayo del orquestador.
