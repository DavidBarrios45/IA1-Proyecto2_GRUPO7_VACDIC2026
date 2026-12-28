# Integracion del Modulo 12 (reglas de asociacion) en el pipeline — T5.2 (#49)

## Objetivo

Dejar el Modulo 12 integrado dentro del pipeline de Fase 2, de modo que se pueda
re-minar sobre otra base o con otra configuracion y las reglas cambien **sin editar
codigo**, solo cambiando parametros.

## Como queda integrado

- El notebook `analitica/notebooks/12_reglas.ipynb` corre dentro del pipeline
  (`analitica/pipeline/ejecutar.py`, etapa `m12`) mediante **papermill**.
- Tiene una unica celda etiquetada `parameters` que expone `FECHA_CORTE`,
  `SOPORTE_MIN` y `CONFIANZA_MIN`. El pipeline los inyecta desde sus parametros
  (`PARAMETROS_ETAPA["m12"]`), que a su vez llegan por variables de entorno.
- Artefactos que produce la etapa: `reglas/reglas.json` y `reglas/metrics.json`,
  respetando el contrato de claves acordado con Marketing (`version`, `fecha_corte`,
  `algoritmo`, `soporte_min`, `confianza_min`, `tasa_acierto_top5`,
  `linea_base_mas_vendidos`).

## Evidencia de que re-minar cambia las reglas sin tocar codigo

1. **End to end (pipeline completo):** el ensayo integral documentado en
   [`ensayo-pipeline.md`](ensayo-pipeline.md) corrio el pipeline sobre dos bases
   distintas —la base del tutor (6100 ventas) y una base alterna (2114 ventas)—
   cambiando unicamente los parametros por entorno. Ambas produjeron reglas con
   metricas distintas (tasa de acierto top-5 **74,93 %** vs **73,57 %**), sin
   modificar una sola linea del modulo.

2. **A nivel de modulo (prueba automatizada):** el test
   `test_reparametrizar_cambia_las_reglas` en
   `analitica/reglas/tests/test_reglas.py` garantiza el invariante de forma
   permanente: sobre el **mismo** dataset, al subir `soporte_min`/`confianza_min`
   el conjunto de reglas resultante es un subconjunto estricto del anterior
   (las reglas debiles se filtran). Es decir, el resultado depende solo de los
   parametros, que es exactamente lo que pide T5.2.

## Pruebas

- `analitica/reglas/tests/test_reglas.py`: **9/9** (incluye el test de
  reparametrizacion).
- `analitica/pipeline/tests/test_pipeline.py`: **7/7** (verifica el orden de
  etapas m9 -> m10 -> m11 -> m12).

## Resumen

El Modulo 12 queda integrado y parametrizable dentro del pipeline. El ensayo integral
demuestra el cambio de reglas al re-minar sobre otra base, y el test de modulo lo
blinda para que no se rompa en el futuro.
