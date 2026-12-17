# Fase 2 · Aprendizaje automático e inteligencia de negocios

| Carpeta | Módulo | Responsable |
|---|---|---|
| `limpieza/` | 9 · Limpieza de datos (módulo Python reutilizable + `pytest`) | Enner |
| `notebooks/` | 10 Quiebres y pronóstico (David) · 11 Abandono (Nicole) · 12 Reglas de asociación (Álvaro) | cada uno |
| `pipeline/` | Orquestador parametrizado (`papermill`): M9 → M10 → M11 → M12 | Enner |
| `reportes/` | Notebooks ejecutados / HTML generados | pipeline |

Parámetros del pipeline: `DB_URL`, `FECHA_CORTE`, `MODELO_REGRESION`, `MODELO_ABANDONO`, `UMBRAL_ABANDONO`, `SOPORTE_MIN`, `CONFIANZA_MIN`.
Los artefactos se escriben en `models/`.

## Contrato para los notebooks

Cada notebook declara una celda con etiqueta `parameters` y acepta los nombres
exactos siguientes. El orquestador inyecta los valores al ejecutar con Papermill.
Los nombres de modelo son los identificadores publicados por su módulo.

| Parámetro | Tipo | Uso |
|---|---|---|
| `DB_URL` | URL PostgreSQL, obtenida del entorno | Conexión a la base de farmacia del tutor. |
| `FECHA_CORTE` | Cadena ISO `AAAA-MM-DD` | Referencia temporal. M11 usa fechas históricas para entrenar y valida que conozca la etiqueta posterior. |
| `MODELO_REGRESION` | Cadena | Selección de la regresión final de M10. |
| `MODELO_ABANDONO` | Cadena | Selección del clasificador final de M11. |
| `UMBRAL_ABANDONO` | Número entre 0 y 1 | Umbral de decisión de M11. |
| `SOPORTE_MIN` | Número mayor que 0 y hasta 1 | Soporte mínimo de M12. |
| `CONFIANZA_MIN` | Número entre 0 y 1 | Confianza mínima de M12. |

Declara `DB_URL = None` y usa `os.environ["DB_URL"]` en la celda de conexión.
El orquestador transmite la URL por el entorno del kernel, porque Papermill
escribe los parámetros inyectados en el notebook de salida. Evita imprimir
la URL, el entorno o una excepción que contenga la conexión.

M9 distingue los cinco DataFrames de entrada de los de salida y genera
`calidad.json`. Su API es `limpiar_tablas(tablas)` en
`analitica.limpieza.src.limpieza`. Mantén los IDs al unir los datos y usa las
tablas limpias para el aprendizaje. La limpieza está implementada en el PR #82.

## Ejecutar el pipeline

Desde la raíz con Python 3.11, instala el orquestador y el entorno de los notebooks.

```bash
python -m pip install -r analitica/pipeline/requirements.txt
python -m ipykernel install --user --name robotin-analitica
python -m analitica.pipeline.ejecutar --kernel robotin-analitica \
  --env .env --salida analitica/reportes/calificacion
```

Configura los siete parámetros en `.env` o en el entorno. Usar otra base consiste
en cambiar `DB_URL` y la fecha de corte y elegir un directorio nuevo para la salida.
M9 consulta PostgreSQL en modo de solo lectura y deja cinco CSV limpios y un
reporte. Los tres notebooks corren en orden y reciben `M9_DATOS_DIR` y
`MODELS_DIR` por el entorno. Usa esas rutas para leer la limpieza y escribir
los artefactos durante la ejecución. Después de verificar la salida de todas
las etapas, el pipeline publica los cuatro archivos del contrato de
[modelos](../models/README.md) en `models/`. Para ensayos aislados,
usa `--modelos` con un directorio aparte.

Los nombres esperados en `analitica/notebooks/` son `10_quiebres.ipynb`,
`11_abandono.ipynb` y `12_reglas.ipynb`. Pueden pasarse otras rutas con
`--m10`, `--m11` y `--m12`. Cada notebook debe tener una única celda
de código etiquetada `parameters` con las variables compartidas.
`tiempos.json` registra la duración y el resultado de cada etapa. Las
salidas son locales y pueden incluir datos de la base. Revisa su contenido
antes de publicar reportes de calificación.
