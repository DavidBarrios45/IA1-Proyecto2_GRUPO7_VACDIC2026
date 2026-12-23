# Ensayo de verificación de modelos reales en Marketing (`#50`)

Fecha del ensayo: 22 de diciembre de 2026.

## Objetivo

Verificar el flujo completo del día de calificación sobre una base de datos alterna:
1. Cargar una base alterna en PostgreSQL 16 y aplicar `bd/farmacia/04_roles.sql`.
2. Ejecutar el pipeline maestro (`python -m analitica.pipeline.ejecutar`) con nuevos parámetros (`FECHA_CORTE`, `MODELO_ABANDONO`, `UMBRAL_ABANDONO`, `SOPORTE_MIN`, `CONFIANZA_MIN`).
3. Reiniciar el Servidor MCP de Marketing (`:8003/mcp`) apuntando a los artefactos recién publicados en `models/` y comprobar que `riesgo_abandono`, `clientes_en_riesgo` y `productos_relacionados` responden con los nuevos metadatos y predicciones sin editar código.
4. Decidir `k` en vivo con `evaluar_k` y ejecutar `segmentar_clientes`, `describir_segmento` y `proponer_campana` sobre la base alterna.

## Base alterna y ejecución del pipeline

Se creó una base descartable `farmacia_alterna` en PostgreSQL 16 con el esquema y roles oficiales, conservando únicamente las ventas de dos sucursales (`3 589` ventas frente a `6 100` en la base del tutor). Se ejecutó el pipeline con:

- `FECHA_CORTE=2026-08-15`
- `MODELO_REGRESION=bosque_aleatorio`
- `MODELO_ABANDONO=bosque`
- `UMBRAL_ABANDONO=0.50`
- `SOPORTE_MIN=0.02`
- `CONFIANZA_MIN=0.30`

| Etapa | Estado | Tiempo |
|---|:-:|---:|
| M9 (limpieza) | `ok` | `0.605 s` |
| M10 (quiebres y pronóstico) | `ok` | `15.539 s` |
| M11 (abandono ONNX · `bosque`) | `ok` | `16.060 s` |
| M12 (reglas de asociación) | `ok` | `4.346 s` |
| Publicación atómica de artefactos | `ok` | `0.066 s` |
| **Total** | **`ok`** | **`36.616 s`** |

Los artefactos de ensayo se publicaron en un directorio aislado sin sobrescribir `models/` del repositorio, y la base `farmacia_alterna` fue eliminada al finalizar.

## Verificación de reinicio de Marketing (antes vs. después)

Con el Servidor MCP de Base de datos conectado a `farmacia_alterna`, se consultó Marketing primero con los artefactos base y luego tras reiniciar el proceso con los artefactos generados por el pipeline sobre la base alterna:

| Tool (rol) | Antes del reinicio (`models/` base) | Después del reinicio (base alterna) |
|---|---|---|
| `riesgo_abandono(15)` (`gerente`) | `v1.0.0` · corte `2026-10-01` · umbral `0.65` · prob `0.372739` | `v1.0.0` · corte **`2026-08-15`** · umbral **`0.5`** · prob **`0.232117`** |
| `riesgo_abandono(27)` (`gerente`) | — | `v1.0.0` · corte **`2026-08-15`** · umbral **`0.5`** · prob **`0.310823`** |
| `clientes_en_riesgo(5)` (`gerente`) | `v1.0.0` · corte `2026-10-01` · `80 / 119` en riesgo | `v1.0.0` · corte **`2026-08-15`** · **`69 / 119`** en riesgo |
| `productos_relacionados("Pañuelos desechables")` (`cliente`) | `v1.0.0` · corte `2026-09-01` · `Antigripal` | `v1.0.0` · corte **`2026-08-15`** · `Antigripal` (`soporte=0.307746`, `confianza=0.947939`, `lift=1.778169`, `requiere_receta=false`, `disponible=true`) |
| `productos_relacionados("Antigripal")` (`gerente`) | — | `v1.0.0` · corte **`2026-08-15`** · `Pañuelos desechables`, `Jarabe para la tos` |

## Segmentación con `k` decidido en vivo

Sobre los `119` clientes activos en `farmacia_alterna`, se invocó `evaluar_k(k_min=2, k_max=6)` sin ningún `k` fijo:

| `k` | Inercia (WCSS) | Coeficiente de silueta |
|---:|---:|---:|
| **2** | **`756.6953`** | **`0.4153`** *(sugerido)* |
| 3 | `518.2241` | `0.3025` |
| 4 | `443.2027` | `0.2244` |
| 5 | `383.3257` | `0.2443` |
| 6 | `365.0454` | `0.2082` |

Con el valor decidido en vivo (`k = 2`), se ejecutaron en secuencia:
- `segmentar_clientes(k=2)`: silueta `0.4153`, inercia `756.6953` → Segmento `0` (*Compradores ocasionales*, `110` clientes) y Segmento `1` (*Clientes frecuentes de alto valor*, `9` clientes).
- `describir_segmento(0)`: `110` clientes, recencia promedio `110.45` días.
- `proponer_campana(0)`: campaña de reactivación y prevención de abandono con descuento sugerido del `15%`.

## Prueba automatizada en CI

El ciclo de reinicio con artefactos nuevos (`version` y `fecha_corte` actualizadas en `abandono/` y `reglas/`) y la decisión dinámica de `k` (`evaluar_k` → `segmentar_clientes` → `describir_segmento`) también quedaron cubiertos en `servidores/marketing/tests/modelos-reales.test.ts` dentro del job de Marketing en GitHub Actions.
