# Módulo 12 · Reglas de asociación (market basket)

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Python + `pandas` + `mlxtend` (Apriori / FP-Growth) |
| Entrada | Datos limpios de M9 (`venta`, `detalle_venta`, `producto`) |
| Salida | `models/reglas/reglas.json` y `models/reglas/metrics.json` (contrato con Marketing) |
| Pruebas | `pytest analitica/reglas/tests` (sin red ni BD) |

Construye canastas por venta, mina reglas de asociación, **descarta `lift <= 1`**, hace
una **evaluación temporal** (entrena con ventas antiguas y mide el acierto top-5 en las
recientes frente a la línea base de productos más vendidos) y publica los artefactos que
`productos_relacionados` de Marketing consume.

## Estructura

```
analitica/reglas/
  src/reglas.py        toda la lógica (canastas, minado, evaluación, export)
  tests/test_reglas.py pruebas pytest (datos sintéticos + integración con M9)
  requirements.txt     pandas + mlxtend
analitica/notebooks/
  12_reglas.ipynb      notebook parametrizado que ejecuta el pipeline (papermill)
```

## Decisiones

- **Nivel de la canasta** (`NIVEL`): por defecto `nombre` (producto), que es lo que
  `productos_relacionados` necesita. También admite `principio_activo` y `categoria`
  (más densos, menos accionables). En los datos de práctica, `nombre` es el que más
  supera a la línea base.
- **Umbrales** (`SOPORTE_MIN`, `CONFIANZA_MIN`): parámetros, nunca fijos. Las canastas de
  la farmacia son pequeñas (2–3 ítems), así que el soporte útil es bajo (p. ej. `0.01`).
- **Solo `lift > 1`**: una regla con `lift <= 1` no aporta sobre el azar; se descarta.
- **Evaluación estrictamente temporal** (nunca aleatoria): se entrena con las ventas
  anteriores a `FECHA_CORTE` y se evalúa con las posteriores. El recomendador **híbrido**
  (reglas primero, relleno con populares) se compara con la línea base de los 5 más
  vendidos; `mejora_relativa` mide cuánto la supera (meta excelente del enunciado: ≥ 20%).

## Contrato de salida (ver `models/README.md`)

- `reglas.json`: lista de `{ antecedente, consecuente, soporte, confianza, lift }`
  (antecedente y consecuente son **listas de ítems**; solo `lift > 1`).
- `metrics.json`: `{ version, fecha_corte, algoritmo, soporte_min, confianza_min,
  tasa_acierto_top5, linea_base_mas_vendidos, ... }`.

## Cómo correrlo

**Suelto (notebook), para desarrollo o la defensa:**

```bash
# 1. Generar datos limpios con M9 (requiere pandas):
python -m analitica.limpieza.src.limpieza datos/practica .tmp/m9

# 2. Ejecutar el notebook apuntando a esos datos limpios:
#    (M9_DATOS_DIR = datos limpios, MODELS_DIR = destino de artefactos)
M9_DATOS_DIR=.tmp/m9 MODELS_DIR=models \
  jupyter nbconvert --to notebook --execute analitica/notebooks/12_reglas.ipynb --stdout >/dev/null
```

**Dentro del pipeline maestro:** `analitica/pipeline/ejecutar.py` lo corre como la etapa
`m12` con `papermill`, inyectando `SOPORTE_MIN`, `CONFIANZA_MIN` y `FECHA_CORTE`, y tomando
los datos limpios de M9 (`M9_DATOS_DIR`) y escribiendo en `MODELS_DIR`.

**Usar la lógica desde Python:**

```python
from analitica.reglas.src import reglas as R
reglas_json, metrics = R.generar("ruta/m9", "models", soporte_min=0.01,
                                 confianza_min=0.25, fecha_corte="2026-09-01", nivel="nombre")
```

## Cómo probarlo

```bash
python -m pip install -r analitica/reglas/requirements.txt pytest
python -m pytest -q analitica/reglas/tests
```

## Resultado en los datos de práctica

Con `NIVEL=nombre`, `SOPORTE_MIN=0.01`, `CONFIANZA_MIN=0.25` y corte `2026-09-01`:
8 reglas (`lift > 1`), acierto top-5 **0.738** frente a una línea base de **0.653**
(**+13%**). Reglas de mayor lift: `Vibranium-C ↔ Vitamina C` y `Multiversina → Suero oral`
(lift ≈ 6). *(Son datos de práctica; el pipeline regenera los artefactos con la base real.)*
