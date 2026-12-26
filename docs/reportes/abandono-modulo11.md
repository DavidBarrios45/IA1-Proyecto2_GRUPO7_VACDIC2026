# M11 · ¿A quién contactar antes de perder una compra?

En la [evaluación versionada](../../models/abandono/metrics.json) del 1 de
octubre de 2026, la regresión logística detectó 39 de 42 abandonos. Para
ello habría que contactar a 45 de 120 clientes. Seis de esos contactos
corresponden a personas que sí volvieron a comprar. La decisión favorece la
detección y tiene un costo medible.

## Población y tiempo

Para un corte t se consideran clientes registrados a esa fecha. Las compras
hasta t alimentan las variables. La etiqueta vale 1 cuando no hay compras
en los 60 días siguientes, desde después de t hasta t + 60 inclusive. Por
tanto, un cliente con una sola compra en esa ventana pertenece a la clase 0.

Se entrenó con doce cortes separados por 30 días, del 6 de septiembre de
2025 al 2 de agosto de 2026. La última etiqueta de entrenamiento termina
el 1 de octubre. La evaluación usa como futuro el periodo hasta el 30 de
noviembre. Los clientes pueden repetirse entre cohortes y las ventanas de
entrenamiento se solapan entre sí. Ninguna de sus etiquetas requiere las
compras futuras de la evaluación.

| Señal | Variables del vector de entrada |
|---|---|
| Tiempo y ritmo | `recencia_dias`, `antiguedad_dias`, `intervalo_promedio_dias`, `ratio_recencia_intervalo` |
| Actividad | `frecuencia_total`, `frecuencia_90d`, `frecuencia_30d`, `tendencia_compras_90d` |
| Valor | `monto_total`, `monto_90d`, `ticket_promedio` |
| Preferencias | `uso_promociones_pct`, `descuento_promedio_pct`, `diversidad_categorias`, `afiliado_lealtad` |

El identificador permite unir resultados y queda fuera del vector. Se usan
pesos balanceados de clase o por observación para que la mayoría de clientes
activos no domine el ajuste. El umbral se decide por separado.

## Comparación en los mismos 120 clientes

La matriz se lee por filas de clase real y columnas de predicción, en orden
activo, abandono. Cada celda de la última columna muestra **[VN, FP] / [FN, VP]**.
Los conteos se recuperan con 42 positivos, 78 negativos y la precisión y
sensibilidad publicadas para cada modelo.

| Modelo | Umbral | Precisión | Sensibilidad | F1 | ROC-AUC | Matriz |
|---|---:|---:|---:|---:|---:|---|
| Recencia > 45 días | — | 0,9487 | 0,8810 | 0,9136 | 0,9277 | [76, 2] / [5, 37] |
| Logística | 0,65 | 0,8667 | 0,9286 | 0,8966 | 0,9609 | [72, 6] / [3, 39] |
| Árbol | 0,65 | 0,9268 | 0,9048 | 0,9157 | 0,9550 | [75, 3] / [4, 38] |
| Gradient boosting | 0,45 | 0,8298 | 0,9286 | 0,8764 | 0,9518 | [70, 8] / [3, 39] |
| Bosque | 0,55 | 0,8478 | 0,9286 | 0,8864 | 0,9499 | [71, 7] / [3, 39] |

El [entrenador](../../analitica/abandono/src/abandono.py) ordena por ROC-AUC
y desempata por F1 si no se indica un modelo. La logística separa mejor a
los clientes por riesgo. El árbol consigue el mayor F1 y la regla simple
supera a la logística en F1. Frente a esa regla, la logística detecta dos
abandonos adicionales y genera cuatro falsas alarmas más.

## Umbral y costo de la decisión

Se prueban umbrales de 0,10 a 0,90 en pasos de 0,05. Una probabilidad igual
al umbral activa el contacto. Se minimiza el costo y se desempata por F1.
Cada contacto cuesta Q24,71 y cada abandono omitido Q164,75. La función
cobra la campaña tanto al verdadero positivo como al falso positivo.

| Política | Contactos | Abandonos omitidos | Costo estimado |
|---|---:|---:|---:|
| Sin campaña | 0 | 42 | Q6 919,50 |
| Regla de recencia | 39 | 5 | Q1 787,44 |
| Logística | 45 | 3 | Q1 606,20 |
| Árbol | 41 | 4 | Q1 672,11 |
| Gradient boosting | 47 | 3 | Q1 655,62 |
| Bosque | 46 | 3 | Q1 630,91 |

Para la logística se obtiene 45 × 24,71 + 3 × 164,75. Es una estimación.
La tasa de éxito registrada no multiplica el costo en esta función.
La selección y el ajuste de umbral usan la misma ventana de evaluación.
Antes de prometer ahorro conviene medir en otra ventana posterior y
contrastar la retención con un grupo de control.

## Interpretación y uso

Al permutar cada variable diez veces, la mayor caída media de ROC-AUC fue
la de recencia (0,2131), seguida por frecuencia total (0,0211) y el cociente
entre recencia e intervalo (0,0186). Un retraso tiene distinto significado
para alguien que compraba cada semana y para quien acudía cada dos meses.
La importancia global no demuestra causalidad.

En la [corrida del pipeline](../../analitica/README.md) con la base de
ejemplo, corte 2026-10-01, `logistica` y `UMBRAL_ABANDONO=0`, se reprodujeron
las métricas y la matriz de la logística. El artefacto guardado en Git
distingue corte de evaluación y fecha de puntuación (2026-11-30). Al fijar
el corte en la nueva ejecución, ambas fechas fueron 2026-10-01. Comparar
siempre las fechas y los archivos de la misma corrida.

[Marketing](../../servidores/marketing/README.md) carga el ONNX y las
métricas al arrancar. Como gerente, comprobar versión, fecha, probabilidad
y umbral con `riesgo_abandono`. En el ensayo el cliente 15 obtuvo 26,24 %,
por debajo del 65 %. Para revisar la lista usar `clientes_en_riesgo`.

## Contratos de las dos tarjetas

- [Catálogo con esquemas MCP](../tecnica/catalogo-mcp.json) y [permisos por rol y vista](../tecnica/vistas-sql.md). [roles.sql](../../bd/farmacia/roles.sql) separa autenticación y lectura por rol. [Base de datos](../../servidores/base-datos/README.md) ejecuta una consulta de lectura por llamada.
- [Segmentación](../reportes/ensayo-marketing-modelos.md) usa variables estandarizadas para que el gasto no domine por escala. En la base alterna, k=2 maximizó la silueta (0,4153) entre 2 y 6. Repetir la comparación en cada base. El grupo describe comportamiento y el clasificador estima abandono.
