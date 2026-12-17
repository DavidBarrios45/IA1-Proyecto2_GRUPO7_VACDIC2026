# Fase 2 · Aprendizaje automático e inteligencia de negocios

| Carpeta | Módulo | Responsable |
|---|---|---|
| `limpieza/` | 9 · Limpieza de datos (módulo Python reutilizable + `pytest`) | Enner |
| `notebooks/` | 10 Quiebres y pronóstico (David) · 11 Abandono (Álvaro) · 12 Reglas de asociación (Nicole) | cada uno |
| `pipeline/` | Orquestador parametrizado (`papermill`): M9 → M10 → M11 → M12 | Enner |
| `reportes/` | Notebooks ejecutados / HTML generados | pipeline |

Parámetros del pipeline: `DB_URL`, `FECHA_CORTE`, `MODELO_REGRESION`, `MODELO_ABANDONO`, `UMBRAL_ABANDONO`, `SOPORTE_MIN`, `CONFIANZA_MIN`.
Los artefactos se escriben en `models/`.
