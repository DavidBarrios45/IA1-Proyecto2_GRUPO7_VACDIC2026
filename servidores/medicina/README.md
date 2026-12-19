# Servidor 1 · Medicina

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Python + SWI-Prolog (`janus`), SDK oficial MCP para Python |
| Puerto | `:8001/mcp` (Streamable HTTP) |
| Roles | farmacéutico, gerente (el rol cliente recibe `403`) |
| Pruebas | `pytest` con cliente MCP real (incluye rechazo de token inválido → 401) |

- `src/`: servidor MCP (solo traduce entre MCP y Prolog) y el puente `motor.py`.
- `prolog/`: base de conocimiento `.pl` (toda la lógica de diagnóstico y contraindicaciones vive aquí).
- `tests/`: pruebas de Python (`pytest`).
- Existencias: las pide por MCP al servidor de Base de datos (`:8004`) con token de servicio `rol: farmaceutico`.
- Capacidades: 5 tools, 3 resources, 2 prompts (ver enunciado, módulo 2).

## Estado

- **T1.8 (esqueleto):** el servidor valida el JWT (contrato en `docs/tecnica/contrato-jwt.md`)
  y expone la tool de prueba `estado_medicina`.
- **T2.1 (motor Prolog):** base de conocimiento del Proyecto 1 adaptada a la farmacia,
  motor de consulta en vivo y puente `janus` Python ↔ Prolog, con pruebas en ambos lados.

Las 5 tools, 3 resources y 2 prompts del enunciado (módulo 2) se agregan en los issues siguientes.

## Motor de conocimiento en Prolog (T2.1)

Toda la inferencia vive en Prolog; Python solo le pasa los datos y lee la respuesta.

```
prolog/
  farmacia.pl              punto de entrada: carga todo y expone el motor de consulta
  conocimiento/
    enfermedades.pl        12 enfermedades, evidencias, criterios y signos de alarma
    medicamentos.pl        26 medicamentos, contraindicaciones, interacciones, edades
  reglas/
    utilidades.pl          listas y recursividad
    diagnostico.pl         diagnóstico diferencial y probabilidad (r01..r10)
    contradicciones.pl     contradicciones y signos de alarma (r11..r13)
    tratamiento.pl         seguridad farmacológica y alternativas (r14..r20)
    explicacion.pl         reglas activadas en cada conclusión
  pruebas/
    motor_test.pl          pruebas plunit del motor (casos principales)
```

**Sin datos quemados:** a diferencia del Proyecto 1, aquí no se guardan pacientes.
Cada consulta llega en vivo, se evalúa dentro de un `snapshot` y se descarta. El
conocimiento médico (enfermedades y medicamentos) sí permanece, porque es conocimiento,
no un dato de calificación.

**Contrato de la consulta** (dict / JSON que recibe el motor, todas las claves opcionales):

| Clave | Tipo | Significado |
|---|---|---|
| `presentes` | lista | evidencias presentes (síntomas, signos, pruebas) |
| `ausentes` | lista | evidencias confirmadas como ausentes |
| `edad` | entero | años del paciente |
| `embarazo` | bool | gestación en curso |
| `alergias` | lista | principios activos o familias a las que es alérgico |
| `cronicas` | lista | enfermedades crónicas |
| `tratamiento_actual` | lista | principios activos que ya toma |
| `dias_evolucion` | entero | días desde el inicio del cuadro |
| `candidatas` | lista | enfermedades a evaluar (vacío = todas) |

El resultado trae `diagnostico`, `nivel`, `puntaje`, `probabilidades`, `tratamiento`
(solo medicamentos seguros), `descartados` (con su motivo), `alarmas`, `requiere_referencia`
y `reglas` activadas.

## Cómo correrlo en local

```bash
# 1. Dependencias (idealmente en un entorno virtual)
python -m pip install -r servidores/medicina/requirements.txt

# 2. Secreto compartido del grupo (mínimo 32 caracteres; nunca al repo)
#    Bash:        export JWT_SECRET="<secreto del .env>"
#    PowerShell:  $env:JWT_SECRET = "<secreto del .env>"

# 3. Levantar el servidor por Streamable HTTP en :8001/mcp
python -m uvicorn servidores.medicina.src.servidor:desde_entorno --factory --host 0.0.0.0 --port 8001
```

## Cómo probarlo

```bash
# Pruebas de la lógica en Prolog (plunit) — requieren SWI-Prolog instalado
swipl -g run_tests -t halt servidores/medicina/prolog/pruebas/motor_test.pl

# Pruebas de Python: 401/403, conexión MCP real y puente janus
python -m pytest -q servidores/medicina/tests

# Demostración rápida del motor desde Python (imprime un diagnóstico de ejemplo)
python servidores/medicina/src/motor.py

# Token válido para MCP Inspector (rol farmacéutico o gerente)
python scripts/generar_token.py --rol farmaceutico --user-id 3 --sucursal-id 2
```

> El puente `janus` necesita **SWI-Prolog** y el paquete `janus_swi`
> (`python -m pip install --user janus_swi`). En Windows, `janus_swi` requiere las
> Build Tools de Visual C++. Si `janus_swi` no está instalado, `test_motor.py` se omite
> automáticamente para no romper el CI.

En MCP Inspector: transporte **Streamable HTTP**, URL `http://localhost:8001/mcp`,
encabezado `Authorization: Bearer <token>`. Sin token o con el token alterado el
servidor responde `401`; con un token de rol `cliente`, `403`.
