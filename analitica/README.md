# Fase 2 · Aprendizaje automático e inteligencia de negocios

| Carpeta | Módulo | Responsable |
|---|---|---|
| `limpieza/` | 9 · Limpieza de datos (módulo Python reutilizable + `pytest`) | Enner |
| `notebooks/` | 10 Quiebres y pronóstico (David) · 11 Abandono (Álvaro) · 12 Reglas de asociación (Nicole) | cada uno |
| `quiebres/` | 10 · Lógica y pruebas de quiebres y pronóstico (`pytest`) | David |
| `abandono/` | 11 · Clasificador de abandono sin fuga, umbral por costo y exportación ONNX (`pytest`) | Álvaro |
| `reglas/` | 12 · Reglas de asociación y evaluación temporal (`pytest`) | Nicole |
| `pipeline/` | Orquestador parametrizado (`papermill`): M9 → M10 → M11 → M12 | Enner |
| `reportes/` | Notebooks ejecutados / HTML generados | pipeline |

Parámetros del pipeline: `DB_URL`, `FECHA_CORTE`, `MODELO_REGRESION`, `MODELO_ABANDONO`, `UMBRAL_ABANDONO`, `SOPORTE_MIN`, `CONFIANZA_MIN`.
Los artefactos se escriben en `models/`.

## Contrato para los notebooks

Cada notebook declara una celda con etiqueta `parameters` y acepta los nombres
exactos siguientes que corresponden a su etapa. El orquestador inyecta los
valores pertinentes al ejecutar con Papermill.
Los nombres de modelo son los identificadores publicados por su módulo.

| Parámetro | Tipo | Uso |
|---|---|---|
| `DB_URL` | URL PostgreSQL, obtenida del entorno | Conexión a la base de farmacia del tutor. |
| `FECHA_CORTE` | Cadena ISO `AAAA-MM-DD` | Referencia temporal. M11 usa fechas históricas para entrenar y valida que conozca la etiqueta posterior. |
| `MODELO_REGRESION` | Cadena | Selección de la regresión final de M10. |
| `MODELO_ABANDONO` | Cadena | Selección del clasificador final de M11. |
| `UMBRAL_ABANDONO` | Número en [0, 1) | Cero selecciona el umbral por costo en M11. |
| `HORIZONTE_DIAS` | Entero positivo opcional | Días posteriores al corte para etiquetar abandono. Vacío conserva el valor de M11 (60 días). |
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

## Entradas y salidas del orquestador

M9 consulta PostgreSQL en modo de solo lectura y produce los datos limpios
junto con el perfil de calidad. Papermill ejecuta los tres notebooks en
orden. Sus nombres por defecto son `10_quiebres.ipynb`, `11_abandono.ipynb`
y `12_reglas.ipynb`. La CLI permite elegir otras rutas.

`M9_DATOS_DIR` contiene la ruta de los CSV limpios. `MODELS_DIR` identifica
el directorio temporal de los artefactos. Al terminar todas las etapas se
publican los archivos definidos en el [contrato de modelos](../models/README.md).
`tiempos.json` registra la duración y el resultado de cada etapa.

`analitica/pipeline/requirements.txt` incluye las dependencias de M9, M10,
M11 y M12 para ejecutar el orquestador completo en un entorno único.

## Ejecución desde la raíz

En un entorno Python 3.11 instala las dependencias con
`python -m pip install -r analitica/pipeline/requirements.txt`.
Completa el bloque de Fase 2 en un archivo local `.env`. Elige el corte
con suficientes días posteriores para observar el abandono y suficiente
historial para entrenar. Consulta los modelos disponibles de
[M10](quiebres/README.md) y [M11](abandono/README.md).

```bash
python -m analitica.pipeline.ejecutar --env .env --salida analitica/reportes/corrida
```

Usa una carpeta de salida nueva por corrida. Las variables ya exportadas
tienen prioridad sobre el archivo. Para ensayos, agrega
`--modelos analitica/reportes/corrida/publicados` para conservar intactos
los artefactos que consume Marketing.
