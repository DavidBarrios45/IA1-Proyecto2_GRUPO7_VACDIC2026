# Servidor 1 · Medicina

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Python + SWI-Prolog (`janus`), SDK oficial MCP para Python |
| Puerto | `:8001/mcp` (Streamable HTTP) |
| Roles | farmacéutico, gerente (el rol cliente recibe `403`) |
| Pruebas | `pytest` con cliente MCP real (incluye rechazo de token inválido → 401) |

- `src/`: servidor MCP (solo traduce entre MCP y Prolog), el puente `motor.py` y el
  cliente `base_datos.py` (consulta existencias a `:8004` por MCP con token de servicio).
- `prolog/`: base de conocimiento `.pl` (toda la lógica de diagnóstico y contraindicaciones vive aquí).
- `tests/`: pruebas de Python (`pytest`).
- Existencias: las pide por MCP al servidor de Base de datos (`:8004`) con token de servicio `rol: farmaceutico`.
- Capacidades: 5 tools, 3 resources, 2 prompts (ver enunciado, módulo 2).

## Estado

- **T1.8 (esqueleto):** el servidor valida el JWT (contrato en `docs/tecnica/contrato-jwt.md`).
- **T2.1 (motor Prolog):** base de conocimiento del Proyecto 1 adaptada a la farmacia,
  motor de consulta en vivo y puente `janus` Python ↔ Prolog, con pruebas en ambos lados.
- **T3.1 (#25):** las 5 tools, los 3 resources y los 2 prompts del enunciado (módulo 2).
  Ver «Capacidades MCP» abajo.
- **T3.2 (#26):** reglas de seguridad reforzadas (referir ante signos de alarma antes de
  recomendar, rechazo de entradas fuera de rango) y conexión real a Base de datos (`:8004`)
  por MCP con token de servicio. Ver «Seguridad» y «Conexión a Base de datos» abajo.
- **T3.3 (#27):** pruebas `pytest` con cliente MCP real (sin LLM), incluidos los rechazos
  `401`/`403`, que corren en CI. El motor de conocimiento es inyectable en `crear_app`, así
  que un doble (`MotorFalso`) permite ejercitar las 5 tools por un cliente MCP real **sin
  SWI-Prolog ni janus**; por eso esas pruebas también corren en el runner de GitHub Actions.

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
    consultas_mcp.pl       consultas JSON que exponen lo anterior a las tools MCP
  pruebas/
    motor_test.pl          pruebas plunit del motor (casos principales)
```

`consultas_mcp.pl` no agrega lógica clínica: solo expone en JSON lo que las reglas ya
razonan (para `verificar_interacciones` y `sugerir_alternativa`) y los hechos del
conocimiento (para los resources). Así las tools no reimplementan nada.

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

## Capacidades MCP (tools, resources, prompts)

Las tools solo traducen entre MCP y Prolog: **toda la decisión clínica vive en Prolog**.

**Tools (5):**

| Tool | Qué hace |
|---|---|
| `diagnosticar` | Diagnóstico más probable a partir de síntomas presentes/ausentes, con probabilidades, signos de alarma y si requiere referencia. No diagnostica si faltan datos. |
| `recomendar_medicamento` | Solo medicamentos **seguros** para el diagnóstico, con su dosis del catálogo; lista los descartados con su motivo. Nunca recomienda uno contraindicado. |
| `verificar_interacciones` | Revisa uno o varios medicamentos contra el perfil del paciente (alergia, contraindicación, edad, embarazo, interacción) y devuelve `seguro` + `hallazgos`. |
| `sugerir_alternativa` | Propone alternativas seguras (mismo propósito, distinto principio activo) a un medicamento que no se puede usar. |
| `revisar_existencias` | Disponibilidad en inventario. Consulta por MCP al servidor de Base de datos (`:8004`) con token de servicio; devuelve si está disponible, el total y el detalle por sucursal. |

**Resources (3):**

| Resource | Contenido |
|---|---|
| `medicina://enfermedades` | Enfermedades diagnosticables con sus síntomas cardinales. |
| `medicina://medicamentos/{principio_activo}` | Medicamentos con ese principio activo: dosis, edad mínima, indicaciones, contraindicaciones e interacciones. |
| `medicina://signos-alarma` | Signos y síntomas de alarma que obligan a referir. |

**Prompts (2):** `consulta_paciente` (atender a un paciente: diagnosticar → recomendar con
seguridad) y `revisar_tratamiento` (verificar interacciones y proponer alternativas).

> Las existencias (`revisar_existencias`) se inyectan con un parámetro de `crear_app`,
> de modo que el servidor se prueba sin depender del servidor de Base de datos; en
> producción `desde_entorno` cablea el cliente real (ver «Conexión a Base de datos»).

## Seguridad (T3.2)

Las reglas de seguridad **no viven en el prompt**: las aplica el motor Prolog o el
servidor, así el modelo no puede saltárselas.

- **Cero medicamentos contraindicados y sin dosis inventadas:** `recomendar_medicamento`
  solo devuelve el `tratamiento` que Prolog marca como seguro, con la dosis del catálogo;
  cualquier medicamento con alergia, contraindicación, edad, embarazo o interacción cae en
  `descartados` con su motivo.
- **Referir ante signos de alarma antes de recomendar:** cuando el motor marca
  `requiere_referencia`, `recomendar_medicamento` añade `alarmas` y una `advertencia`
  explícita de referir a valoración médica antes que cualquier medicamento.
- **Rechazar entradas fuera de rango:** el servidor valida los datos del paciente
  (`edad` 0..120, `dias_evolucion` ≥ 0, `sucursal_id` ≥ 1, identificadores no vacíos) y
  devuelve error antes de llamar al motor, para no razonar sobre datos imposibles.

## Conexión a Base de datos (T3.2)

Medicina no toca PostgreSQL: para revisar existencias actúa como **cliente MCP** del
servidor de Base de datos (`:8004`). `src/base_datos.py` firma un **token de servicio**
(rol `farmaceutico`, `user_id: svc:medicina`, `servicio: medicina`) con el secreto JWT
compartido, se conecta por Streamable HTTP y llama a la tool `consultar` con un `SELECT`
de solo lectura sobre la vista `farmacia.v_inventario_actual`. El modelo nunca ve ese
token: lo emite y lo usa el servidor. La URL se configura con `BD_URL`
(por defecto `http://localhost:8004/mcp`).

**Ejemplo que encadena 3 tools** (cubre el criterio del enunciado):

1. `diagnosticar` con `presentes: [fiebre, mialgias, dolor_retroocular]` y
   `candidatas: [dengue, influenza]` → diagnostica **dengue**.
2. `recomendar_medicamento` con el mismo caso → devuelve solo medicamentos seguros
   (nunca ibuprofeno, contraindicado en dengue) con su dosis.
3. `revisar_existencias` del medicamento recomendado → consulta el inventario en
   Base de datos y responde si hay existencias y en qué sucursales.

La prueba `test_encadena_tres_tools` ejecuta exactamente esta cadena.

## Cómo correrlo en local

```bash
# 1. Dependencias (idealmente en un entorno virtual)
python -m pip install -r servidores/medicina/requirements.txt

# 2. Secreto compartido del grupo (mínimo 32 caracteres; nunca al repo)
#    Bash:        export JWT_SECRET="<secreto del .env>"
#    PowerShell:  $env:JWT_SECRET = "<secreto del .env>"
#    (opcional) URL del servidor de Base de datos: BD_URL (por defecto :8004)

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
