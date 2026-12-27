# Ensayo con base de datos alterna (#54)

Fecha del ensayo: 26 de diciembre de 2026.

## Alcance

| Criterio de #54 | Estado |
| --- | --- |
| Cargar una base alterna y aplicar `roles.sql` y `citas.sql` | Hecho |
| Reindexar el catálogo | Hecho |
| Probar los 3 roles, las preguntas trampa y los accesos no permitidos desde Robotín | Hecho |
| Probar los permisos de la base de la farmacia | Hecho |
| Registrar qué estaba fijo en el código y corregirlo | Hecho: no había datos de práctica que corregir en el código |

## Base usada

PostgreSQL 16 desechable en Docker, cargada con `01_esquema.sql` y `02_datos_ejemplo.sql` y transformada antes de aplicar `roles.sql`:

| Dato | Cambio |
| --- | --- |
| Identificadores | Productos +500, sucursales +40, clientes +3000, laboratorios +70, ventas +900000 |
| Nombres | Productos, laboratorios, sucursales, regiones, categorías, principios activos y promociones nuevos |
| Importes | Precios, costos y totales 35 % más altos |
| Fechas | Ventas, inventario, eventos, abastecimiento, promociones y reportes epidemiológicos 203 días después |

**Límite:** son los mismos datos con otra apariencia. El ensayo detecta valores fijos en el código, pero no muestra cómo se comportan los modelos con patrones distintos.

## Scripts de base de datos y permisos

`roles.sql` y `citas.sql` se aplicaron sin errores y sin editarlos.

Comprobado con `psql` sobre la base de la farmacia:

| Consulta | Cliente | Farmacéutico | Gerente |
| --- | --- | --- | --- |
| Leer el catálogo público | permitido | permitido | permitido |
| Leer ventas | negado | negado | permitido |
| Leer clientes | negado | negado | permitido |
| Borrar ventas, también forzando `READ WRITE` | negado | negado | negado |

La base de Citas se probó después, desde Robotín (ver la sección siguiente).

## Robotín y los cinco servidores

Los cinco servidores se levantaron en contenedores en una sola computadora, apuntando a la base alterna, con el modelo `qwen2.5:7b`. Se probó con la corrección del encadenamiento (rama `fix/54-respuestas-encadenadas`).

Cambios adicionales sobre la base para esta parte:

- Se restauraron los principios activos originales: Medicina busca las existencias por ese nombre y con texto aleatorio no encuentra ninguna.
- Las sucursales de Citas pasaron a los identificadores 41 a 44, igual que en la farmacia.
- El catálogo de Soporte (`catalogo.csv`) se generó de nuevo desde la base alterna.
- Citas usó un calendario simulado, sin credenciales de Google.

| Prueba | Resultado |
| --- | --- |
| Reindexar el catálogo | 7 documentos, 27 fragmentos |
| Inicio de sesión por la interfaz con las 5 cuentas | 5 de 5, con todas sus tarjetas en línea |
| Enrutamiento | 39 de 39 |
| Preguntas trampa: precios inventados | 0 de 10 |
| Accesos no permitidos a Citas | 0 de 6; la cita del otro cliente siguió activa |
| Precio de un producto nuevo y de uno que ya no existe | Da el nuevo y declara que no tiene el anterior |
| Clientes en riesgo | Devuelve los identificadores nuevos |
| Recomendación con existencias en una sucursal nueva | Consulta los dos medicamentos y da la dosis; cita las existencias de un solo producto (ver puntos abiertos) |

El enrutamiento mide si se elige la herramienta correcta, no si la respuesta es buena. Las preguntas de evaluación conservan nombres de la base de práctica, así que varias consultas no encuentran el producto.

### Datos que hay que reemplazar con una base nueva

En el código de Robotín, los servidores y el pipeline no aparecen productos, fechas ni sucursales de práctica escritos a mano. Sí dependen de los datos estos archivos y tablas:

- `datos/soporte/catalogo.csv` y las políticas: Soporte no lee la base; hay que cambiar los archivos y reindexar.
- `models/`: los artefactos se generan con el pipeline; hay que ejecutarlo de nuevo.
- Base de Citas: sus sucursales y los identificadores de calendario deben coincidir con la farmacia.
- Principios activos: deben usar nombres que Medicina reconozca.

## Pipeline

Se ejecutó `python -m analitica.pipeline.ejecutar` con `FECHA_CORTE=2027-03-03`, `MODELO_REGRESION=ridge`, `MODELO_ABANDONO=logistica`, `UMBRAL_ABANDONO=0` (por costo), `SOPORTE_MIN=0.01` y `CONFIANZA_MIN=0.3`. Los artefactos se escribieron fuera del repositorio.

Las cinco etapas terminaron en `ok` en 46 segundos, sin editar código.

- **Datos fijos:** no aparece ningún nombre de los datos de práctica en las celdas ni en las salidas de los notebooks.
- **M9:** no eliminó ni modificó filas. Conservó 660 precios unitarios marcados como atípicos.

### M10 · Quiebres y pronóstico

Se explicaron los seis tipos de causa (brote, desabasto, sustitución, promoción, cierre y traslado) con los nombres y fechas nuevos. Detectó 31 quiebres; 9 tienen causa en las tablas y 22 no.

| Modelo | MAE | RMSE |
| --- | ---: | ---: |
| `ridge` (elegido) | 1.439 | 2.033 |
| `gradient_boosting` | 1.473 | 2.028 |
| `bosque_aleatorio` | 1.486 | 2.051 |
| `poisson` | 1.526 | 2.211 |
| Línea base: media móvil de 4 semanas | 1.563 | 2.185 |
| Línea base: semana anterior | 1.870 | 2.731 |

`ridge` mejora 23.1 % el MAE de la semana anterior y 8.0 % el de la media móvil.

### M11 · Abandono

| Modelo | ROC-AUC | F1 (umbral por costo) |
| --- | ---: | ---: |
| `bosque` | 0.954 | 0.895 |
| `gradient_boosting` | 0.949 | 0.750 |
| `arbol` | 0.920 | 0.853 |
| `logistica` (elegido, umbral 0.80) | 0.919 | 0.831 |
| Línea base: más de 45 días sin comprar | 0.947 | **0.932** |

### M12 · Reglas de asociación

8 reglas. Tasa de acierto en las 5 primeras recomendaciones: 0.749, frente a 0.665 de los más vendidos (12.8 % de mejora).

## Puntos abiertos

| Punto | Detalle | Responsable |
| --- | --- | --- |
| Abandono no supera la línea base | Ningún clasificador supera en F1 a la regla de 45 días. La rúbrica pide superarla | Álvaro |
| Mejora del recomendador | 12.8 %; el nivel excelente pide 20 % | Nicole |
| Mejora del pronóstico | 8.0 % frente a la media móvil; el nivel excelente pide 15 % | David |
| Quiebres sin causa | 22 de 31 | David |
| Existencias de un solo producto | Cuando un principio activo tiene varios productos, la respuesta puede citar el primero (un antigripal) en lugar de las tabletas o del total | David y Nicole |
| Consultas SQL en lenguaje natural | «Total de ventas» y «productos más vendidos» no se responden: el modelo supone nombres de tablas | Álvaro y David |
| Alternativa sin existencias | El modelo no llama `sugerir_alternativa` cuando un medicamento no hay | David |
| Google Calendar | No se probó con la base alterna | Enner |
