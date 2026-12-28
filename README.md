# Robotín · Asistente inteligente de farmacia con tarjetas MCP y analítica de ventas

Proyecto 2 · Inteligencia Artificial 1 · USAC · Escuela de Vacaciones Diciembre 2026 · **Grupo 7**

Sistema con fines exclusivamente académicos. Los datos son ficticios y no sustituye el criterio de un profesional de la salud.

[Video demostrativo de Robotín · 1 min 42 s (MP4)](docs/video/Robotin.mp4) · [Índice por escena y transcripción](docs/video/README.md)

## Equipo

| Integrante | Persona | Componentes |
|:-:|---|---|
| 1 | Nicole | Medicina (`:8001`), Soporte RAG (`:8002`), M12 reglas de asociación |
| 2 | Álvaro | Marketing (`:8003`), Base de datos (`:8004`), `roles.sql`, M11 abandono |
| 3 | Enner | Citas (`:8005`), `citas.sql`, M9 limpieza, pipeline parametrizado |
| 4 | David (capitán) | Robotín, repo/CI/red, M8 evaluación, M10 quiebres y pronóstico |

## Estructura

```
servidores/   5 servidores MCP (medicina, soporte, marketing, base-datos, citas)
robotin/      cliente MCP + agente (app, config/, evaluacion/)
bd/           PostgreSQL: farmacia (roles.sql) y citas (citas.sql)
analitica/    Fase 2: limpieza, notebooks, pipeline, reportes
models/       artefactos ONNX/JSON que carga Marketing
datos/        CSV de práctica y documentos de soporte (tutor)
despliegue/   docker-compose por PC y guía de red
scripts/      herramientas de apoyo (generador de tokens JWT)
docs/         enunciado, gestión, técnica, usuario, reportes
.github/      CI, plantilla de PR e issues
```

Cada carpeta tiene su `README.md` con responsable, stack y contrato.

## Reglas del repositorio

- `main` protegida: sin push directo; PR con 1 aprobación de otro integrante y CI en verde.
- Todo trabajo nace de un issue (criterios de aceptación, responsable, etiquetas).
- **Cero credenciales en Git**: usar `.env` (ignorado) y copiar de `.env.example`.
- Convenciones de ramas y commits: ver `docs/gestion/convenciones.md`.
