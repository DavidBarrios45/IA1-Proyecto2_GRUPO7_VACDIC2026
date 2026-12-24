# Reporte de ML · Módulo 12: reglas de asociación (market basket)

Insumo para el reporte de ML. Documenta los mínimos usados, las reglas obtenidas, su
evaluación contra la línea base y las decisiones de diseño. Los artefactos del contrato
con Marketing están en [`models/reglas/reglas.json`](../../models/reglas/reglas.json) y
[`models/reglas/metrics.json`](../../models/reglas/metrics.json); el módulo vive en
`analitica/reglas/src/reglas.py` y corre dentro del pipeline como etapa `m12`.

## 1. Datos y ejecución

| Dato | Valor |
| --- | --- |
| Base | Datos de ejemplo del tutor (`bd/farmacia`), 6 100 ventas |
| Ítem de la canasta | Nombre del producto (`nivel = "nombre"`) |
| Canastas válidas | Solo ventas con 2+ ítems distintos |
| Algoritmo | Apriori (`mlxtend`) |
| Soporte mínimo | 0.01 |
| Confianza mínima | 0.25 |
| Fecha de corte (evaluación) | 2026-09-01 |
| Ejecución | Etapa `m12` del pipeline (M9 → M12) |

Para repetirlo con otra base o configuración solo cambian las variables de entorno
(`FECHA_CORTE`, `SOPORTE_MIN`, `CONFIANZA_MIN`) que el pipeline pasa por papermill; no se
toca código:

```bash
python -m analitica.pipeline.ejecutar --salida <directorio nuevo>
```

## 2. Mínimos y cómo se eligieron

- **Soporte mínimo 0.01.** Con 6 100 ventas, exige que un conjunto aparezca en ≥ 1 % de
  las canastas; filtra coincidencias anecdóticas sin perder pares reales de rotación media.
- **Confianza mínima 0.25.** Deja pasar asociaciones con al menos 25 % de probabilidad
  condicional, suficiente para recomendar sin inundar de reglas débiles.
- **Filtro `lift > 1`.** Además de los mínimos, el módulo descarta toda regla con
  `lift ≤ 1`: sin esto quedarían pares que ocurren juntos solo porque ambos son muy
  vendidos, no por una asociación real. Es la decisión que más limpia el resultado.

## 3. Reglas obtenidas

Ocho reglas (cuatro pares bidireccionales), ordenadas por lift:

| Antecedente | Consecuente | Soporte | Confianza | Lift |
| --- | --- | ---: | ---: | ---: |
| Vibranium-C | Vitamina C | 0.065 | 0.761 | 6.16 |
| Vitamina C | Vibranium-C | 0.065 | 0.525 | 6.16 |
| Multiversina | Suero oral | 0.074 | 0.756 | 6.09 |
| Suero oral | Multiversina | 0.074 | 0.592 | 6.09 |
| Pañuelos desechables | Antigripal | 0.320 | 0.948 | 1.71 |
| Antigripal | Pañuelos desechables | 0.320 | 0.578 | 1.71 |
| Jarabe para la tos | Antigripal | 0.223 | 0.909 | 1.64 |
| Antigripal | Jarabe para la tos | 0.223 | 0.403 | 1.64 |

Lectura: los dos pares de lift alto son asociaciones fuertes pero poco frecuentes
(complementos de vitamina C; rehidratante con Multiversina). Los dos pares de lift menor
son frecuentes y muy accionables para la farmacia: quien lleva pañuelos o jarabe casi
siempre lleva antigripal (confianza 0.95 y 0.91).

## 4. Evaluación contra la línea base

Evaluación **temporal**: se minan reglas con las ventas anteriores a la fecha de corte y
se mide el acierto en las ventas posteriores, dejando un ítem fuera de cada canasta
(*leave-one-out*). Se compara un recomendador **híbrido** (reglas primero y, si faltan,
relleno con los más vendidos) contra la **línea base** de solo los productos más vendidos.

| Métrica | Valor |
| --- | --- |
| Tasa de acierto top-5 (híbrido) | **0.738** |
| Línea base (más vendidos) | 0.653 |
| Mejora relativa | **+13.04 %** |
| Casos evaluados | 893 |

El recomendador con reglas supera a la línea base en 13 %: las reglas aportan señal real
por encima de "recomendar siempre lo más vendido".

## 5. Decisiones de diseño

- **Nivel = nombre de producto.** Se eligió el nombre (no principio activo ni categoría)
  porque la recomendación al cliente es por producto concreto; el módulo admite los otros
  niveles si Marketing los pide.
- **Apriori sobre FP-Growth.** El módulo soporta ambos; se usó Apriori por el tamaño
  manejable del catálogo y por trazabilidad de los itemsets.
- **Reglas bidireccionales.** Se conservan ambos sentidos (A→B y B→A) porque su confianza
  difiere y sirven para recomendar en cualquier dirección del carrito.
- **Recomendador híbrido con respaldo.** Si ninguna regla cubre el carrito, se rellena con
  los más vendidos, de modo que la recomendación nunca queda vacía.

## 6. Re-minado sobre otra base (sin editar código)

El pipeline re-mina sobre otra base cambiando solo parámetros por entorno. El ensayo
integral ([`ensayo-pipeline.md`](ensayo-pipeline.md)) corrió M12 sobre la base del tutor y
una base alterna (2 114 ventas) con parámetros distintos, y las reglas y métricas
cambiaron (tasa top-5 74,93 % vs 73,57 %) sin tocar el módulo. El invariante queda blindado
por la prueba `test_reparametrizar_cambia_las_reglas` en
`analitica/reglas/tests/test_reglas.py`. El detalle de la integración está en
[`integracion-m12-pipeline.md`](integracion-m12-pipeline.md).
