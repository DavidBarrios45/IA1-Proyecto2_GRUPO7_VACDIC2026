# Módulo 11 · Clasificador de clientes en riesgo de abandono

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | Python + `pandas` + `scikit-learn` + `skl2onnx` + `onnxruntime` + `matplotlib` |
| Entrada | Datos limpios de M9 (`cliente`, `sucursal`, `producto`, `venta`, `detalle_venta`) |
| Salida | `models/abandono/modelo.onnx` y `models/abandono/metrics.json` (contrato con Marketing) |
| Pruebas | `pytest analitica/abandono/tests` (pruebas anti-fuga, validación temporal y ONNX sin red ni BD) |

Construye variables estrictamente históricas (`fecha <= fecha_corte`) y etiquetas de abandono (`0` compras en los `horizonte_dias` siguientes, por defecto 60 días), valida temporalmente sin solapamiento entre ventanas de entrenamiento y evaluación (`t_train + H <= t_eval`), compara 4 clasificadores (`logistica`, `arbol`, `bosque`, `gradient_boosting`) contra la línea base `recencia_dias > 45`, trata el desbalance con pesos de clase y ajuste de umbral por costo económico, interpreta las variables por permutación y exporta el modelo ganador a ONNX (`zipmap=False`) para consumo directo desde TypeScript (`onnxruntime-node`) en Marketing (`:8003/mcp`).

## Estructura

```text
analitica/abandono/
  src/abandono.py          lógica sin fuga, entrenamiento, umbral por costo, ONNX
  tests/test_abandono.py   pruebas anti-fuga, temporalidad y paridad ONNX
  requirements.txt         dependencias Python
analitica/notebooks/
  11_abandono.ipynb        notebook parametrizado para el pipeline (papermill)
```

## Parámetros (`papermill` / pipeline)

- `FECHA_CORTE`: fecha ISO `AAAA-MM-DD` (vacío usa el corte más reciente cuya ventana de `HORIZONTE_DIAS` ya concluyó).
- `HORIZONTE_DIAS`: horizonte futuro de abandono en días (por defecto `60`).
- `MODELO_ABANDONO`: `logistica`, `arbol`, `bosque` o `gradient_boosting` (vacío selecciona automáticamente el ganador por ROC-AUC y F1).
- `UMBRAL_ABANDONO`: número en `(0, 1)` (valor `0` o vacío usa el umbral óptimo por costo económico).

## Cómo ejecutarlo y probarlo

```powershell
# 1. Instalar dependencias
python -m pip install -r analitica/abandono/requirements.txt pytest

# 2. Correr pruebas anti-fuga y ONNX
python -m pytest -v analitica/abandono/tests

# 3. Generar datos limpios M9 y entrenar/exportar artefactos
python -m analitica.limpieza.src.limpieza datos/practica .tmp/m9
$env:M9_DATOS_DIR = ".tmp/m9"
$env:MODELS_DIR = "models"
papermill analitica/notebooks/11_abandono.ipynb .tmp/m11_ejecutado.ipynb
```
