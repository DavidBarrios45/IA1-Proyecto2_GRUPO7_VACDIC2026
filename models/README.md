# Artefactos de los modelos (contrato con Marketing)

- `abandono/`: `modelo.onnx` + `metrics.json` (`version`, `fecha_corte`, `horizonte_dias`, `clasificador`, `umbral`, `metricas{precision,recall,f1,roc_auc}`, `matriz_confusion`, `variables_entrada`). Lo genera Álvaro (M11).
- `reglas/`: `reglas.json` (`antecedente`, `consecuente`, `soporte`, `confianza`, `lift`; solo `lift > 1`) + `metrics.json` (`version`, `fecha_corte`, `algoritmo`, `soporte_min`, `confianza_min`, `tasa_acierto_top5`, `linea_base_mas_vendidos`). Lo genera Nicole (M12).

Los genera el pipeline; Marketing los carga al iniciar. Se versionan en Git.
