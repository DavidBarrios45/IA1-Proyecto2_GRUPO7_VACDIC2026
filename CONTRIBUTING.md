<div align="center">

<img src="robotin/app/robotin.svg" alt="Robotín" width="72" />

# Cómo contribuir a Robotín

[Reportar un error](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/new?template=bug.yml) · [Proponer una mejora](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/new?template=tarea.yml) · [Ver issues abiertos](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues)

</div>

Puedes empezar corrigiendo un paso del [manual de usuario](docs/usuario/README.md), reproduciendo un error con los [datos ficticios](datos/practica/) o añadiendo una prueba. Para estos aportes puedes trabajar sin acceso a la red del equipo.

Consulta el [código de conducta](CODE_OF_CONDUCT.md) y la [política de seguridad](SECURITY.md) antes de compartir capturas o reportes.

## 1. Elige un issue

Busca primero si alguien ya describió el problema. Si quieres trabajar en un issue abierto, deja un comentario con el cambio que propones. Si es nuevo, elige el formulario que corresponda.

| Tipo de aporte | Qué incluir |
|---|---|
| Error | Rol, componente, pasos mínimos para reproducirlo, resultado observado y resultado esperado. |
| Mejora | A quién ayuda, qué necesidad resuelve y cómo comprobar que funciona. |
| Documentación | Enlace a la sección, paso que genera dudas y una redacción alternativa. Usa el formulario de mejora. |

Si no puedes asignar etiquetas, responsable o hito, el equipo puede completarlos. Para cambios que afecten a varios componentes, acuerda el alcance con sus [responsables](.github/CODEOWNERS) antes de implementar.

> **Privacidad.** Usa ejemplos ficticios. Revisa las capturas, trazas y salidas de notebooks antes de publicarlas. Si detectas una credencial expuesta, avisa en privado al equipo sin copiar su valor en el issue ni en el PR.

## 2. Prepara tu rama

Si contribuyes desde fuera del equipo, [crea un fork](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/fork) y reemplaza `TU_USUARIO` por tu cuenta de GitHub.

```bash
git clone https://github.com/TU_USUARIO/IA1-Proyecto2_GRUPO7_VACDIC2026.git
cd IA1-Proyecto2_GRUPO7_VACDIC2026
git remote add upstream https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026.git
git fetch upstream develop
git switch -c docs/123-mejorar-manual upstream/develop
```

Si ya tienes acceso de escritura y clonaste el repositorio original, ejecuta estos comandos desde la raíz en lugar de crear un fork.

```bash
git fetch origin develop
git switch -c docs/123-mejorar-manual origin/develop
```

Sustituye `123` por el número de tu issue y adapta la descripción. Los prefijos de rama son `docs/`, `fix/`, `feature/`, `test/` y `devops/`. Conserva las credenciales en tu entorno local y usa [`.env.example`](.env.example) como referencia.

## 3. Verifica tu aporte

Ejecuta las comprobaciones del componente que cambiaste desde la raíz del repositorio. Los comandos de ejemplo usan Bash.

| Componente | Comprobación local |
|---|---|
| Documentación | Abre la vista previa de Markdown, comprueba los enlaces y ejecuta los ejemplos que modificaste. |
| Limpieza (M9) | `uv run --no-project --python 3.11 --with-requirements analitica/limpieza/requirements.txt --with pytest python -m pytest -q analitica/limpieza/tests` |
| Soporte | `(cd servidores/soporte && go vet ./... && go test ./...)` |
| Marketing | `(cd servidores/marketing && npm ci && npm run typecheck && npm test)` |

Desde la raíz puedes reproducir la medición de cobertura de M9 con Python 3.11.

```bash
uv run --no-project --python 3.11 --with-requirements analitica/limpieza/requirements.txt \
  --with pytest --with pytest-cov python -m pytest -q analitica/limpieza/tests \
  --cov=analitica.limpieza.src --cov-report=term-missing
```

Para los demás módulos, consulta las [pruebas del manual técnico](docs/tecnica/manual-tecnico.md#14-pruebas-y-ci) y el [flujo de integración continua](.github/workflows/ci.yml). Si cambias una herramienta MCP, incluye una prueba o una [captura de MCP Inspector](docs/README.md#mcp-inspector) que permita verificar el resultado.

## 4. Envía el pull request

Ejemplo para una corrección del manual de usuario. Cambia la ruta y el mensaje según tu aporte.

```bash
git add docs/usuario/README.md
git diff --cached --check
git diff --cached
```

Comprueba que el diff contenga solo los cambios previstos. Después crea un commit en español y publica la rama en tu repositorio.

```bash
git commit -m "docs(usuario): aclara cómo confirmar una cita"
git push -u origin HEAD
```

Abre un PR hacia **`DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026:develop`** y completa la [plantilla](.github/pull_request_template.md).

- Vincula el issue con `Closes #123` y explica cómo reproducir el resultado.
- Indica qué pruebas ejecutaste y cuáles quedaron pendientes.
- Si modificaste un contrato compartido, actualiza también su documentación y avisa a los responsables.
- Responde a los comentarios con nuevos commits en la misma rama, sin forzar el push.

La integración requiere una aprobación de otro integrante del equipo y las comprobaciones de CI en verde. El equipo reserva `main` para entregas estables.

[Convenciones del equipo](docs/gestion/convenciones.md) · [Documentación técnica](docs/README.md) · [Volver a la portada](README.md)
