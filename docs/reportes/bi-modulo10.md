# Reporte de BI · Módulo 10: quiebres, pronóstico y decisiones

El detalle completo (consultas con `JOIN`, gráficas, tablas y compras por producto y sucursal) está en el [notebook ejecutado en HTML](bi-modulo10.html).

## 1. Datos y ejecución

| Dato | Valor |
| --- | --- |
| Base | Datos de ejemplo del tutor (`bd/farmacia`), 6 100 ventas |
| Semanas completas | 62, del 2025-06-02 al 2026-08-03 |
| Fecha de corte | 2026-08-12 (percentil 80 de las ventas) |
| Modelo elegido | `ridge` |
| Ejecución | Pipeline completo (M9 a M12) en 35 s, con las cinco etapas en `ok` |

Para repetirlo con otra base solo cambian `DB_URL`, `FECHA_CORTE` y `MODELO_REGRESION` en el `.env`:

```bash
python -m analitica.pipeline.ejecutar --salida <directorio nuevo>
```

## 2. Quiebres explicados

El efecto compara el periodo de cada causa con las semanas normales cercanas.

| Tipo | Causa | Periodo | Unidades | Quetzales | Tablas unidas |
| --- | --- | --- | ---: | ---: | --- |
| Brote | Casos respiratorios en Occidente (hasta 1 236 semanales; mediana 246) | 2025-11-24 a 2026-01-25 | +90 | +2 680.00 | venta, sucursal, reporte_epidemiologico |
| Desabasto | Aspirina (Bayer) sin surtido | 2026-03-09 a 2026-05-10 | −33 | −924.00 | venta, producto, laboratorio, abastecimiento |
| Sustitución | La demanda pasa a Ácido acetilsalicílico | 2026-03-09 a 2026-05-10 | +40.5 | +486.00 | venta, producto, laboratorio, abastecimiento |
| Promoción | «Vitamina C para tus defensas», 30 % | 2026-06-01 a 2026-06-21 | +65 | +1 307.20 | venta, detalle_venta, promocion |
| Cierre | Remodelación de Zona 10 | 2026-08-03 a 2026-08-09 | −39.3 | −1 505.44 | venta, sucursal, evento_sucursal |
| Traslado (posible) | Ventas que pasan a Zona 1 | 2026-08-03 a 2026-08-09 | +16.7 | +377.56 | venta, sucursal, evento_sucursal |

El efecto de las seis causas es significativo (|z| ≥ 2). El del traslado es el más débil (z = 2.1). La remodelación dura hasta el 23 de agosto; solo se mide la semana anterior al corte.

### Método de detección

Cambio frente a la media móvil de las últimas 8 semanas normales: al menos 40 % y 3 desviaciones en una semana, o 2 desviaciones dos semanas seguidas, con un efecto mínimo de 10 unidades. Las rachas de dos o más semanas en cero también cuentan. Se revisa por sucursal, por producto y por categoría y región.

### Quiebres sin causa registrada

El método detecta 31 quiebres: **9 coinciden con una causa de las tablas y 22 no**. La mayoría son series pequeñas, de 10 a 30 unidades, que pueden ser ruido.

El mayor sin explicar es **Antigripal: −54 unidades (Q 1 898.75) del 2026-03-02 al 2026-03-22**. La caída aparece en las cuatro sucursales y también en el jarabe para la tos, con el mismo precio y sin desabasto, promoción ni evento registrado. Los casos respiratorios bajan en esos meses, pero de forma gradual, así que no bastan para explicar una caída tan brusca ni la recuperación de abril. Queda como no explicado.

## 3. Variables

| Grupo | Variables |
| --- | --- |
| Serie | `lag_1`, `lag_2`, `lag_4`, `media_4`, `media_8`, `producto_media_4` |
| Identidad y horizonte | `producto`, `sucursal`, `h` |
| Calendario | `semana_sen`, `semana_cos` |
| Derivadas de las causas | `promo`, `descuento`, `abierta`, `abierta_origen`, `casos_ira`, `cambio_ira`, `sin_surtido`, `marca_sin_surtido` |

Por importancia de permutación pesan sobre todo `producto`, `media_8` y `sucursal`. **Las variables derivadas de las causas casi no cambian el MAE** en estos datos: las causas afectan a pocas series y semanas.

## 4. Comparación de modelos

Validación temporal de origen móvil: tres bloques de 4 semanas, entrenando siempre con el pasado.

| Modelo | MAE | RMSE | MAE frente a la semana anterior | MAE frente a la media móvil |
| --- | ---: | ---: | ---: | ---: |
| `ridge` (elegido) | **1.440** | **2.033** | 23.0 % menor | 7.9 % menor |
| `gradient_boosting` | 1.470 | 2.049 | 21.4 % menor | 6.0 % menor |
| `bosque_aleatorio` | 1.486 | 2.049 | 20.5 % menor | 4.9 % menor |
| `poisson` | 1.529 | 2.215 | 18.2 % menor | 2.2 % menor |
| Línea base: media móvil de 4 semanas | 1.563 | 2.185 | 16.4 % menor | — |
| Línea base: semana anterior | 1.870 | 2.731 | — | 19.6 % mayor |

`ridge` tiene el menor MAE y RMSE. Las series son cortas y de pocas unidades, con un nivel que depende del producto y la sucursal; un modelo lineal basta y los árboles no encuentran más señal.

**Límite:** la mejora es de 23 % frente a repetir la semana anterior, pero de 7.9 % frente a la media móvil, que es la línea base más exigente.

## 5. Pronóstico y compras

Se pronostica cada producto y sucursal a 4 semanas. La cantidad a pedir es la demanda de 4 semanas más el stock de seguridad (servicio del 95 %) menos las existencias.

Con el inventario actual **solo hace falta pedir 2 unidades de Acetaminofén para Quetzaltenango** (demanda 16.1, seguridad 6, existencias 21). Las demás combinaciones tienen existencias suficientes. La tabla completa está en la sección 6 del HTML.

## 6. Decisiones

| Decisión | Producto | Justificación |
| --- | --- | --- |
| No aplicar descuentos y asegurar el surtido | Jarabe para la tos | Demanda pronosticada de 35 unidades frente a 30 por cada 4 semanas recientes (+18 %) |
| Promocionar para rotar y no reponer | Simbiolax | 209 unidades en inventario, unas 113 semanas de venta, margen de 56 % |
| Mantener respaldo del sustituto | Ácido acetilsalicílico | Aspirina estuvo sin surtido hasta el 2026-05-10 |
| Repetir la promoción en temporada baja | Vitamina C | La promoción sumó 65 unidades y Q 1 307.20 |

## 7. Cuándo deja de funcionar

- Productos nuevos o sucursales recién abiertas: no hay historia suficiente.
- Un brote que empiece después de la semana de origen no se anticipa.
- Desabastos, promociones y cierres que no estén en las tablas no se conocen.
- Con poco más de un año de datos, la estacionalidad anual no se aprende bien.
- Los umbrales de detección se ajustaron con los datos de ejemplo; con otra base conviene revisar las gráficas.
