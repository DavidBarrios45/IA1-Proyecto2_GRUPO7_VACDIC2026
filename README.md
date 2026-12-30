<a id="top"></a>

<div align="center">

<h1><img src="docs/media/robotin.svg" width="100%" alt="Robotín · Asistente inteligente de farmacia" /></h1>

**Consulta el catálogo, reserva citas y analiza las ventas de una farmacia simulada desde una misma conversación.**

[![Versión 1.0.0](https://img.shields.io/badge/versi%C3%B3n-v1.0.0-116660)](CHANGELOG.md)
[![Cobertura de M9 en v1.0.0](https://img.shields.io/badge/M9_v1.0.0-92%25-087766)](#resultados)
[![CI](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Go](https://img.shields.io/badge/Go-006D83?logo=go&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
[![Licencia MIT](https://img.shields.io/badge/Licencia-MIT-116660)](LICENSE)

**Grupo 7 · Proyecto 2 · Inteligencia Artificial 1 · Universidad de San Carlos de Guatemala**<br/>
Escuela de Vacaciones · Diciembre de 2026

[Video · 1:42](docs/video/Robotin.mp4) · [Recorrido](#recorrido) · [Inicio rápido](#inicio-rápido) · [Arquitectura](#arquitectura) · [Analítica](#analítica) · [Resultados](#resultados) · [Equipo](#equipo) · [Contribuir](CONTRIBUTING.md) · [Documentación](docs/README.md)

</div>

[![Pantalla de gerencia de Robotín con las cinco tarjetas conectadas](docs/usuario/capturas/manual/inicio-gerente.png)](docs/video/README.md)

> **Uso académico.** Los datos son ficticios. Robotín no sustituye el criterio de un profesional de la salud.

## Recorrido

Una misma conversación puede pasar de consultar un precio a reservar una cita. El rol de quien inicia sesión determina qué herramientas puede usar Robotín.

| Acceso | Pregunta de ejemplo | Qué observar |
|---|---|---|
| [Cliente](docs/usuario/capturas/manual/inicio-cliente.png) | ¿Qué horarios hay disponibles para una cita? | El cliente elige un horario y confirma antes de reservar. |
| [Farmacéutico](docs/usuario/capturas/manual/inicio-farmaceutico.png) | ¿Hay interacción entre ibuprofeno y warfarina? | La tarjeta de Medicina consulta las reglas en Prolog. |
| [Gerencia](docs/usuario/capturas/manual/inicio-gerente.png) | ¿Qué productos suelen comprarse juntos? | Marketing consulta las reglas de asociación obtenidas de las ventas. |

[![Robotín solicita confirmación para reservar y cancelar una cita](docs/media/citas.gif)](docs/video/README.md)

<details>
<summary>Ver las capturas de Citas y Marketing a tamaño completo</summary>

| Confirmación de una cita | Productos relacionados |
|:---:|:---:|
| [![Resumen de la reserva antes de confirmar](docs/usuario/capturas/manual/reserva-confirmar.png)](docs/usuario/capturas/manual/reserva-confirmar.png) | [![Respuesta de Marketing con productos relacionados](docs/usuario/capturas/manual/relacion.png)](docs/usuario/capturas/manual/relacion.png) |

</details>

[Manual por rol](docs/usuario/README.md) · [Video por escenas y transcripción](docs/video/README.md) · [Ejemplo con varias tarjetas](docs/reportes/secuencia-encadenada.md)

## Inicio rápido

**Prueba la limpieza de datos sin PostgreSQL ni credenciales.** Con Git y [uv](https://docs.astral.sh/uv/) instalados, ejecuta en Bash:

```bash
git clone https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026.git
cd IA1-Proyecto2_GRUPO7_VACDIC2026
uv run --no-project --python 3.11 --with-requirements analitica/limpieza/requirements.txt \
  python -m analitica.limpieza.src.limpieza datos/practica analitica/reportes/demo-m9
```

Abre `analitica/reportes/demo-m9/calidad.json` junto a los cinco CSV limpios. Compara `antes.cliente` con `despues.cliente`. Con los [datos de práctica](datos/practica), las claves repetidas bajan de **4 a 0** y los 10 correos faltantes siguen identificados como nulos.

<details>
<summary><strong>Ejecutar las pruebas de limpieza</strong></summary>

```bash
uv run --no-project --python 3.11 --with-requirements analitica/limpieza/requirements.txt \
  --with pytest python -m pytest -q analitica/limpieza/tests
```

</details>

**Para ejecutar el asistente completo**, sigue la [sección 15 del manual técnico](docs/tecnica/manual-tecnico.md#15-levantar-todo-el-sistema-de-principio-a-fin). Allí se indica en qué orden preparar las bases, conectar los servidores e iniciar la aplicación.

## Arquitectura

En la **fase 1**, [Robotín](robotin/) actúa como cliente del *Model Context Protocol* (MCP). El agente selecciona una herramienta y cada servidor verifica los permisos de la solicitud.

```mermaid
flowchart LR
    U["Cliente · Farmacéutico · Gerente"] --> R["Robotín<br/>Streamlit · LangGraph"]
    R --> M["Medicina"]
    R --> S["Soporte"]
    R --> K["Marketing"]
    R --> B["Base de datos"]
    R --> C["Citas"]
    M & K --> B
    B --> F[("Farmacia")]
    C --> A[("Agenda")]
    C --> G["Google Calendar"]
    P["Fase 2 · ONNX y JSON"] --> K
    style R fill:#103c40,color:#fff,stroke:#18bda0,stroke-width:3px
    style P fill:#b0f3df,color:#103c40,stroke:#116660
```

| Tarjeta y código | Puerto | Herramientas | Función |
|---|:---:|:---:|---|
| [Medicina](servidores/medicina/) | 8001 | 5 | Evalúa casos simulados e interacciones con Python y SWI-Prolog. |
| [Soporte](servidores/soporte/) | 8002 | 4 | Consulta precios y recupera políticas con Go y Ollama. |
| [Marketing](servidores/marketing/) | 8003 | 8 | Segmenta clientes y consulta modelos y reglas desde TypeScript. |
| [Base de datos](servidores/base-datos/) | 8004 | 4 | Expone consultas de lectura por rol con Go y PostgreSQL. |
| [Citas](servidores/citas/) | 8005 | 7 | Gestiona reservas en PostgreSQL y sincroniza Google Calendar. |

[Catálogo de 28 herramientas](docs/tecnica/catalogo-mcp.json) · [Permisos y arquitectura](docs/tecnica/arquitectura.md) · [Capturas de MCP Inspector](docs/README.md#mcp-inspector)

En la [evaluación del agente](docs/reportes/evaluacion-agente.md) con Qwen2.5 de 7B, Robotín eligió la herramienta correcta en **39 de 39 consultas**. La prueba rechazó las confirmaciones de escritura para mantener intactas las bases.

## Analítica

En la **fase 2**, el [pipeline](analitica/pipeline/ejecutar.py) ejecuta la limpieza y los tres notebooks. Marketing consume el clasificador de abandono y las reglas de asociación desde [`models/`](models/).

| Módulo | Pregunta | Código | Evidencia |
|---|---|---|---|
| M9 · Limpieza | ¿Qué cambió en las cinco tablas de origen? | [Python](analitica/limpieza/src/limpieza.py) | [Calidad de datos](docs/reportes/limpieza.md) |
| M10 · Inventario | ¿Dónde hubo quiebres de stock y qué demanda se espera en cuatro semanas? | [Notebook](analitica/notebooks/10_quiebres.ipynb) | [Pronóstico](docs/reportes/bi-modulo10.md) |
| M11 · Abandono | ¿Qué clientes podrían pasar 60 días sin comprar? | [Notebook](analitica/notebooks/11_abandono.ipynb) | [Clasificador y umbral](docs/reportes/abandono-modulo11.md) |
| M12 · Asociación | ¿Qué productos aparecen juntos con más frecuencia de la esperada? | [Notebook](analitica/notebooks/12_reglas.ipynb) | [Reglas de compra](docs/reportes/reglas-modulo12.md) |

[Parámetros de ejecución](analitica/README.md) · [Ensayo del pipeline](docs/reportes/ensayo-pipeline.md) · [Integración con Marketing](docs/reportes/ensayo-marketing-modelos.md)

## Resultados

Estas mediciones corresponden a los datos ficticios de práctica. Cada informe detalla el corte temporal y el método de evaluación.

| Evaluación | Resultado | Interpretación |
|---|---|---|
| [M10 · Pronóstico](docs/reportes/bi-modulo10.md) | **MAE de 1,44** con Ridge | El error absoluto medio fue un 7,9 % menor que con la media móvil. |
| [M11 · Abandono](docs/reportes/abandono-modulo11.md) | **ROC-AUC de 0,9609** con regresión logística | Con un umbral de 0,65 se detectaron 39 de 42 abandonos. La misma ventana sirvió para elegir el modelo y ajustar el umbral. |
| [M12 · Asociación](docs/reportes/reglas-modulo12.md) | **8 reglas** en cuatro pares | Vitamina C y Vibranium-C aparecieron juntas 6,16 veces más de lo esperado si sus compras fueran independientes. |

**Cobertura de M9 en v1.0.0** · Las [ocho pruebas de limpieza](analitica/limpieza/tests/) ejecutaron 181 de 196 líneas medibles (92 %). El [flujo de CI](.github/workflows/limpieza.yml) publica la medición de cada ejecución en el resumen de GitHub Actions.

## Equipo

<table align="center">
<tr>
<td align="center"><a href="https://github.com/Yuliniclee"><img src="https://avatars.githubusercontent.com/u/126835335?s=144" width="72" alt="Perfil de Nicole" /><br/><strong>Nicole</strong></a></td>
<td align="center"><a href="https://github.com/AlvaroCeballos"><img src="https://avatars.githubusercontent.com/u/160156912?s=144" width="72" alt="Perfil de Álvaro" /><br/><strong>Álvaro</strong></a></td>
<td align="center"><a href="https://github.com/ennero"><img src="https://avatars.githubusercontent.com/u/159963896?s=144" width="72" alt="Perfil de Enner" /><br/><strong>Enner</strong></a></td>
<td align="center"><a href="https://github.com/DavidBarrios45"><img src="https://avatars.githubusercontent.com/u/160565263?s=144" width="72" alt="Perfil de David" /><br/><strong>David</strong></a></td>
</tr>
</table>

| Integrante | Responsabilidades |
|---|---|
| [Nicole](https://github.com/Yuliniclee) | Medicina, Soporte RAG y reglas de asociación (M12). |
| [Álvaro](https://github.com/AlvaroCeballos) | Marketing, Base de datos, `roles.sql` y abandono (M11). |
| [Enner](https://github.com/Ennero) | Citas, `citas.sql`, limpieza (M9) y pipeline parametrizado. |
| [David](https://github.com/DavidBarrios45) · Capitán | Robotín, repositorio, CI, red, evaluación (M8) y pronóstico (M10). |

## Hoja de ruta

Estas propuestas están abiertas a discusión. Puedes [proponer una mejora](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/new?template=tarea.yml) para ayudar a definirlas.

- [ ] Preparar una demostración local con datos ficticios y una agenda simulada que arranque con un solo comando.
- [ ] Evaluar el modelo de abandono en un periodo posterior al ajuste del umbral.
- [ ] Comparar el error del pronóstico por sucursal y semana en un tablero interactivo.

## Cómo contribuir

¿Encontraste un error o tienes una idea para Robotín? La [guía de contribución](CONTRIBUTING.md) explica cómo trabajar desde un fork, probar cada cambio y enviar un PR a `develop`.

[Reportar un error](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/new?template=bug.yml) · [Proponer una mejora](https://github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/issues/new?template=tarea.yml) · [Convenciones del equipo](docs/gestion/convenciones.md)

[Código de conducta](CODE_OF_CONDUCT.md) · [Reportar una vulnerabilidad](SECURITY.md) · [Historial de cambios](CHANGELOG.md) · [Citar Robotín](CITATION.cff)

Usa [`.env.example`](.env.example) como plantilla local para `.env`. Mantén las credenciales fuera de Git.

<div align="center">

[Documentación](docs/README.md) · [Despliegue](despliegue/) · [Bases de datos](bd/) · [Scripts](scripts/) · [Automatización](.github/workflows/) · [Volver arriba](#top)

</div>
