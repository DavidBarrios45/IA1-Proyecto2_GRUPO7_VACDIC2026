# Módulo 10 · Quiebres, pronóstico y decisiones

Lógica en `src/quiebres.py`; el reporte es `../notebooks/10_quiebres.ipynb`, que el pipeline ejecuta como etapa M10.

## Cómo se ejecuta

```bash
python -m pip install -r analitica/quiebres/requirements.txt
python -m pytest analitica/quiebres/tests
python -m analitica.pipeline.ejecutar --salida <directorio nuevo>
```

El pipeline toma `DB_URL`, `FECHA_CORTE` y `MODELO_REGRESION` del `.env`.

`MODELO_REGRESION`: `ridge`, `poisson`, `bosque_aleatorio` o `gradient_boosting`. El reporte compara siempre los cuatro contra las dos líneas base y usa el elegido para el pronóstico.

## Método

- **Causas:** cruces de ventas con casos respiratorios (brote), abastecimiento y laboratorio (desabasto y sustitución), promociones y eventos de sucursal (cierre y traslado).
- **Evidencia:** el reporte ejecuta, por cada causa, el `JOIN` en SQL con sus parámetros para comprobarla.
- **Detección:** cambio frente a la media móvil de las últimas 8 semanas normales (40 % y 3 desviaciones, o 2 desviaciones dos semanas seguidas, con un efecto de al menos 10 unidades). Las rachas de dos o más semanas en cero también cuentan.
- **Efecto:** unidades y quetzales frente a las semanas normales cercanas.
- **Pronóstico:** semanal por producto y sucursal, a 1-4 semanas, con validación temporal de origen móvil (3 bloques).
- **Compras:** demanda de 4 semanas + stock de seguridad − existencias.

Se leen datos limpios de M9 para ventas, productos y sucursales; las demás tablas se consultan en solo lectura.
