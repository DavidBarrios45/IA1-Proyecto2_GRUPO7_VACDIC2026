# Manual técnico · Robotín

Asistente inteligente de farmacia con cinco tarjetas MCP, un cliente agente y una
fase de aprendizaje automático e inteligencia de negocios.
Proyecto 2 · Inteligencia Artificial 1 · USAC · Escuela de Vacaciones Diciembre 2026 · **Grupo 7**.

Este manual reúne, en un solo lugar, cómo está construido el sistema, cómo se
despliega y cómo se opera. 
> Sistema con fines exclusivamente académicos. Los datos son ficticios y el sistema
> no sustituye el criterio de un profesional de la salud.

## Índice

1. [Visión general](#1-vision-general)
2. [Arquitectura y distribución](#2-arquitectura-y-distribucion)
3. [Modelo de seguridad (JWT, roles y PostgreSQL)](#3-modelo-de-seguridad)
4. [Protocolo MCP y transporte](#4-protocolo-mcp-y-transporte)
5. [Servidor 1 · Medicina](#5-servidor-1--medicina)
6. [Servidor 2 · Soporte al cliente (RAG)](#6-servidor-2--soporte-al-cliente-rag)
7. [Servidor 3 · Marketing](#7-servidor-3--marketing)
8. [Servidor 4 · Base de datos](#8-servidor-4--base-de-datos)
9. [Servidor 5 · Citas](#9-servidor-5--citas)
10. [Robotín · cliente MCP y agente](#10-robotin--cliente-mcp-y-agente)
11. [Fase 2 · Aprendizaje automático e inteligencia de negocios](#11-fase-2--aprendizaje-automatico-e-inteligencia-de-negocios)
12. [Bases de datos](#12-bases-de-datos)
13. [Despliegue](#13-despliegue)
14. [Pruebas y CI](#14-pruebas-y-ci)
15. [Levantar todo el sistema de principio a fin](#15-levantar-todo-el-sistema-de-principio-a-fin)
16. [Variables de entorno](#16-variables-de-entorno)
17. [Documentos de referencia](#17-documentos-de-referencia)

---

## 1. Visión general

Robotín es un asistente conversacional para una cadena de farmacias. El usuario
escribe en lenguaje natural y un agente decide qué herramientas invocar sobre
cinco servidores especializados, cada uno expuesto como una **tarjeta MCP**
(Model Context Protocol). Las cinco tarjetas son independientes, viven en
distintas computadoras del equipo y se comunican por **Streamable HTTP**
autenticado con **JWT**.

| Servidor | Función | Stack | Puerto |
|---|---|---|:-:|
| Medicina | Diagnóstico y recomendación segura de medicamentos (reglas) | Python + SWI-Prolog | `8001` |
| Soporte | Preguntas sobre catálogo y políticas (RAG) | Go | `8002` |
| Marketing | Segmentación, riesgo de abandono y recomendaciones | TypeScript | `8003` |
| Base de datos | Única puerta de lectura a la base de la farmacia | Go + PostgreSQL | `8004` |
| Citas | Agenda de servicios con Google Calendar | Python + PostgreSQL | `8005` |
| Robotín | Cliente MCP + agente conversacional | Python (LangChain/LangGraph, Streamlit) | `8501` |

Además del sistema en línea, el proyecto incluye una **Fase 2 analítica** que
entrena, fuera de línea, los modelos que Marketing consume (abandono de clientes
y reglas de asociación) y que produce reportes de negocio (quiebres y pronóstico).

El equipo y la autoría de cada componente:

| Integrante | Persona | Componentes |
|:-:|---|---|
| 1 | Nicole | Medicina (`:8001`), Soporte RAG (`:8002`), M12 reglas de asociación |
| 2 | Álvaro | Marketing (`:8003`), Base de datos (`:8004`), `roles.sql`, M11 abandono |
| 3 | Enner | Citas (`:8005`), `citas.sql`, M9 limpieza, pipeline parametrizado |
| 4 | David (capitán) | Robotín, repo/CI/red, M8 evaluación, M10 quiebres y pronóstico |

---

## 2. Arquitectura y distribución

El agente corre en la PC del integrante 4 y consulta las cinco tarjetas por la red
privada del equipo. Cada tarjeta valida el JWT firmado por Robotín. Las bases de
**Farmacia** y **Citas** son independientes y viven en PCs distintas. La
autorización de cada operación depende del rol del token y, cuando corresponde,
se refuerza con permisos en PostgreSQL.

| PC | Componente | Stack | Puerto y ruta |
|---|---|---|---|
| Nicole | Medicina | Python, SDK MCP, SWI-Prolog | `8001/mcp` |
| Nicole | Soporte | Go, SDK MCP, RAG local | `8002/mcp` |
| Álvaro | Marketing | TypeScript, SDK MCP, ONNX y reglas JSON | `8003/mcp` |
| Álvaro | Base de datos | Go, SDK MCP, PostgreSQL | `8004/mcp`, PostgreSQL `5433` |
| Enner | Citas | Python, SDK MCP, psycopg y Google Calendar | `8005/mcp`, PostgreSQL `5434` |
| David | Robotín | Python, LangChain/LangGraph y Streamlit | `8501` |

### Flujo de una conversación

1. El usuario inicia sesión en Robotín con usuario y contraseña. Robotín los
   valida contra `farmacia.usuario_app` (usuario de BD `robotin_auth`, solo
   lectura, hash bcrypt) y firma un **JWT HS256** con la identidad de la cuenta.
2. Robotín descubre, en paralelo, las tarjetas correspondientes al rol
   (`MultiServerMCPClient`), lista sus tools, resources y prompts, y las filtra con
   `robotin/config/roles.yaml`. Si una tarjeta no responde en 30 s se marca sin
   conexión y las demás siguen operativas.
3. Por cada pregunta, el agente conversa con el modelo de lenguaje (máximo ocho
   llamadas por pregunta) y decide qué tools llamar. El cliente HTTP añade el JWT
   vigente a cada solicitud, **fuera del alcance del modelo**.
4. Antes de ejecutar una tool que modifica datos, el agente se detiene y Robotín
   pide confirmación explícita al usuario (human-in-the-loop).
5. Cada llamada queda registrada en el panel de trazas y en la bitácora.

El detalle de los diagramas de secuencia (descubrimiento, caída de una tarjeta,
consulta encadenada y reserva de cita) está en
[arquitectura.md](arquitectura.md). El catálogo exacto de capacidades de las
cinco tarjetas, obtenido por descubrimiento autenticado, está en
[catalogo-mcp.json](catalogo-mcp.json).

| Servidor | Tools | Recursos fijos y plantillas | Prompts |
|---|---:|---:|---:|
| Medicina | 5 | 3 | 2 |
| Soporte | 4 | 3 | 2 |
| Marketing | 8 | 5 | 3 |
| Base de datos | 4 | 2 | 1 |
| Citas | 7 | 3 | 2 |

---

## 3. Modelo de seguridad

El contrato completo (algoritmo, claims, orden de validación, tokens de servicio
y pruebas obligatorias) está en [contrato-jwt.md](contrato-jwt.md). Resumen para
operar y evaluar:

### 3.1 JWT

- El token viaja en el encabezado `Authorization: Bearer <jwt>` de **cada**
  solicitud HTTP, en la capa de transporte, nunca en los mensajes de la
  conversación. **El modelo de lenguaje nunca ve ni genera el token.**
- Algoritmo **`HS256` y solo ese**: se rechaza `none` y cualquier otro. El secreto
  `JWT_SECRET` (mínimo 32 caracteres aleatorios) es el mismo en las 4 PCs y vive
  en el `.env` de cada una, nunca en Git.
- Claims: `rol` (`cliente`/`farmaceutico`/`gerente`), `user_id`, `cliente_id`,
  `sucursal_id`, `exp` y, solo en tokens de servicio, `servicio`. La identidad
  (`rol`, `cliente_id`, `sucursal_id`) se toma **solo del token**; si una tool
  recibe un argumento homónimo, se ignora para el rol cliente.
- Vigencia de 10 minutos (configurable 5–15 con `JWT_EXPIRA_MINUTOS`); Robotín
  renueva antes de que venza. Holgura de reloj de 30 s.

### 3.2 Orden de validación en cada servidor

1. `Origin` (si viene) debe estar en `ORIGINS_PERMITIDOS` → si no, `403 origen_no_permitido`.
2. Existe `Authorization: Bearer …` → si no, `401 token_ausente`.
3. Algoritmo HS256, firma correcta y `exp` vigente → si no, `401 token_invalido`/`token_expirado`.
4. Claims completos y coherentes con el rol → si no, `401 token_invalido`.
5. El rol puede usar este servidor → si no, `403 rol_no_permitido`.
6. La tool/resource/prompt está permitida para el rol → si no, error sin ejecutar nada.

Los errores se devuelven como JSON genérico (sin filtrar token, secreto ni rutas);
las respuestas `401` llevan `WWW-Authenticate: Bearer realm="robotin"`.

### 3.3 Tokens de servicio

Medicina y Marketing son, a su vez, clientes MCP del servidor de Base de datos.
Firman su propio token con el mismo secreto:

| Servidor | `rol` | `user_id` | `servicio` |
|---|---|---|---|
| Medicina | `farmaceutico` | `svc:medicina` | `medicina` |
| Marketing | `gerente` | `svc:marketing` | `marketing` |

Vigencia de 5 minutos, nunca en disco. La excepción de `sucursal_id` para el rol
`farmaceutico` aplica solo cuando `servicio` está presente.

### 3.4 Qué rol puede usar cada servidor

| Servidor | cliente | farmacéutico | gerente |
|---|:-:|:-:|:-:|
| Medicina | — | ✅ | ✅ |
| Soporte | ✅ | ✅ | ✅ |
| Marketing | solo `productos_relacionados` | solo `productos_relacionados` | todo |
| Base de datos | ✅ (`robotin_cliente`) | ✅ (`robotin_farmaceutico`) | ✅ (`robotin_gerente`) |
| Citas | ✅ (solo sus citas) | ✅ (su sucursal) | ✅ (solo lectura) |

### 3.5 Permisos en PostgreSQL (defensa en profundidad)

El servidor de Base de datos no tiene lógica de permisos propia: abre un pool
distinto por rol con un usuario de PostgreSQL de **solo lectura** y es PostgreSQL
quien decide qué ve cada uno, mediante vistas con `security_barrier`. El contrato
completo de vistas y roles está en [vistas-sql.md](vistas-sql.md) y el script
idempotente en [bd/farmacia/roles.sql](../../bd/farmacia/roles.sql). Citas aplica
además **RLS** sobre los registros de citas.

### 3.6 Generar tokens para pruebas

Con el secreto real del grupo, `scripts/generar_token.py` (solo biblioteca
estándar) genera y verifica tokens:

```bash
export JWT_SECRET="<secreto del .env>"          # PowerShell: $env:JWT_SECRET = "..."
python scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15
python scripts/generar_token.py --rol farmaceutico --user-id 3 --sucursal-id 2
python scripts/generar_token.py --rol gerente --user-id 1
python scripts/generar_token.py --rol gerente --servicio marketing   # token de servicio
python scripts/generar_token.py --verificar <token>
```

Hay tres tokens de ejemplo (secreto de práctica público, solo local) en la
sección 9 de [contrato-jwt.md](contrato-jwt.md) para usar con MCP Inspector.

---

## 4. Protocolo MCP y transporte

- Todas las tarjetas exponen MCP sobre **Streamable HTTP** en el endpoint `/mcp`.
  **`stdio` está prohibido.**
- Cada servidor publica tres tipos de capacidad:
  - **Tools:** operaciones invocables (lectura o escritura). Las de escritura
    llevan en sus metadatos MCP `requiere_confirmacion`.
  - **Resources:** datos consultables por URI (fijos o con plantilla `{param}`),
    devueltos como JSON.
  - **Prompts:** guías parametrizadas que orientan una consulta sin modificar
    datos por sí mismas.
- El descubrimiento (`tools/list`, `resources/list`, `prompts/list`) ya está
  filtrado por rol en el servidor: solo devuelve lo permitido al token.
- Robotín descubre las capacidades en vivo y vuelve a filtrarlas con `roles.yaml`;
  si dos tarjetas ofrecen una tool con el mismo nombre, antepone la clave del
  servidor y conserva el nombre original para saber si requiere confirmación.
- Para inspeccionar manualmente una tarjeta: `npx @modelcontextprotocol/inspector`,
  transporte **Streamable HTTP**, URL `http://localhost:<puerto>/mcp` y un header
  `Authorization: Bearer <token>`. Sin token o con el token alterado el servidor
  responde `401`.

---

## 5. Servidor 1 · Medicina

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Python + SWI-Prolog (`janus`), SDK oficial MCP para Python |
| Puerto | `:8001/mcp` |
| Roles | farmacéutico, gerente (cliente recibe `403`) |

**Idea clave:** toda la decisión clínica (diagnóstico, seguridad,
contraindicaciones) vive en **Prolog**. El servidor MCP solo traduce entre MCP y
Prolog; las tools no reimplementan lógica. No se guardan pacientes: cada consulta
llega en vivo, se evalúa dentro de un `snapshot` y se descarta. Solo permanece el
conocimiento médico (enfermedades y medicamentos).

### 5.1 Motor de conocimiento (Prolog)

```
prolog/
  farmacia.pl              punto de entrada: carga todo y expone el motor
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
  pruebas/motor_test.pl    pruebas plunit del motor
```

El puente `src/motor.py` usa `janus` para intercambiar JSON con Prolog. El
contrato de consulta acepta claves opcionales (`presentes`, `ausentes`, `edad`,
`embarazo`, `alergias`, `cronicas`, `tratamiento_actual`, `dias_evolucion`,
`candidatas`) y devuelve `diagnostico`, `nivel`, `puntaje`, `probabilidades`,
`tratamiento` (solo seguro), `descartados` (con motivo), `alarmas`,
`requiere_referencia` y `reglas` activadas.

### 5.2 Capacidades MCP

**Tools (5):**

| Tool | Qué hace |
|---|---|
| `diagnosticar` | Diagnóstico más probable con probabilidades, signos de alarma y si requiere referencia. No diagnostica si faltan datos. |
| `recomendar_medicamento` | Solo medicamentos seguros con su dosis del catálogo; lista los descartados con su motivo. Nunca recomienda uno contraindicado. |
| `verificar_interacciones` | Revisa medicamentos contra el perfil del paciente (alergia, contraindicación, edad, embarazo, interacción). |
| `sugerir_alternativa` | Propone alternativas seguras a un medicamento que no se puede usar. |
| `revisar_existencias` | Disponibilidad en inventario; consulta por MCP a Base de datos (`:8004`) con token de servicio. |

**Resources (3):** `medicina://enfermedades`,
`medicina://medicamentos/{principio_activo}`, `medicina://signos-alarma`.

**Prompts (2):** `consulta_paciente` (diagnosticar → recomendar con seguridad) y
`revisar_tratamiento` (verificar interacciones y proponer alternativas).

### 5.3 Seguridad reforzada (no vive en el prompt)

- **Cero medicamentos contraindicados y sin dosis inventadas:** solo se devuelve
  el tratamiento que Prolog marca seguro; lo demás cae en `descartados` con motivo.
- **Referir ante signos de alarma antes de recomendar:** cuando el motor marca
  `requiere_referencia`, se añade `alarmas` y una advertencia explícita.
- **Rechazo de entradas fuera de rango:** el servidor valida `edad` 0..120,
  `dias_evolucion` ≥ 0, `sucursal_id` ≥ 1 e identificadores no vacíos antes de
  llamar al motor.

### 5.4 Conexión a Base de datos

Medicina no toca PostgreSQL. Para `revisar_existencias` actúa como cliente MCP de
`:8004`: `src/base_datos.py` firma un token de servicio (`svc:medicina`) y llama a
la tool `consultar` con un `SELECT` de solo lectura sobre
`farmacia.v_inventario_actual`. La URL se configura con `BD_URL`
(por defecto `http://localhost:8004/mcp`). El cliente de existencias es inyectable
en `crear_app`, así que las pruebas no dependen de `:8004`.

**Ejemplo que encadena 3 tools** (criterio del enunciado, cubierto por
`test_encadena_tres_tools`): `diagnosticar` (p. ej. dengue) →
`recomendar_medicamento` (nunca ibuprofeno en dengue) → `revisar_existencias` del
medicamento recomendado.

### 5.5 Cómo correrlo y probarlo

```bash
python -m pip install -r servidores/medicina/requirements.txt
export JWT_SECRET="<secreto del .env>"
python -m uvicorn servidores.medicina.src.servidor:desde_entorno --factory --host 0.0.0.0 --port 8001

# Pruebas
swipl -g run_tests -t halt servidores/medicina/prolog/pruebas/motor_test.pl   # lógica Prolog
python -m pytest -q servidores/medicina/tests                                  # 401/403, MCP real, janus
```

El motor es inyectable: un doble (`MotorFalso`) permite ejercitar las 5 tools por
un cliente MCP real **sin SWI-Prolog ni janus**, por eso las pruebas corren en CI.
`janus_swi` requiere SWI-Prolog (en Windows, Build Tools de Visual C++); si no
está, `test_motor.py` se omite automáticamente.

Detalle: [servidores/medicina/README.md](../../servidores/medicina/README.md) ·
Evidencia Inspector: [capturas-inspector/medicina.md](../capturas-inspector/medicina.md).

---

## 6. Servidor 2 · Soporte al cliente (RAG)

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Go, SDK oficial MCP para Go, embeddings con Ollama, índice vectorial local (`chromem-go`) |
| Puerto | `:8002/mcp` |
| Roles | cliente, farmacéutico, gerente |

No se conecta a ninguna base de datos. Responde sobre el catálogo y las políticas
del tutor (`datos/soporte/`) mediante **RAG**. Toda respuesta **cita su fuente**
(documento y fila o sección) y aplica un **umbral de similitud**: si nada lo
supera, responde «no lo sé» (`encontrado = falso`) en vez de inventar.

### 6.1 Estructura

```
cmd/soporte/            main.go: arranca el servidor en :8002/mcp
cmd/reindexar/          CLI para reconstruir el índice
internal/autenticacion/ middleware JWT (401/403) que publica la identidad
internal/indice/        motor RAG: fragmentación, embeddings y búsqueda
internal/servidor/      arma el servidor MCP y registra capacidades
```

### 6.2 Capacidades MCP

**Tools (4):**

| Tool | Qué hace |
|---|---|
| `buscar_producto(consulta, k=5)` | Busca productos por significado; cada coincidencia con fuente y similitud. |
| `consultar_precio(producto, presentacion?)` | Precio exacto leyendo el catálogo fila por fila; si no existe → `encontrado = falso`. |
| `consultar_politica(pregunta, k=3)` | Responde sobre políticas citando documento y sección. |
| `reindexar_catalogo(ruta?)` | Reconstruye el índice. **Modifica datos: solo gerente** (rol tomado del JWT). También por CLI. |

**Resources (3):** `soporte://indice` (estado), `soporte://documentos` (lista),
`soporte://documentos/{id}` (contenido). **Prompts (2):** `atencion_cliente`,
`comparar_productos`.

### 6.3 Motor RAG (decisiones)

- **Fragmentación con fuente:** `catalogo.csv` una fila por fragmento; políticas
  `.md` por sección según encabezados. Objetivo ~800 caracteres por fragmento.
- **Embeddings con Ollama** (`nomic-embed-text`), con prefijos de tarea
  `search_document:` al indexar y `search_query:` al consultar.
- **Índice en archivos** con `chromem-go` (`.gob` + `estado.json`), ignorado por git.
- **Umbral `0.65`:** calibrado con `nomic-embed-text` (aciertos ≥ 0.66, preguntas
  trampa ≤ 0.63). Si se cambia el modelo, reconstruir el índice y recalibrar.
- **Cero datos quemados:** en la calificación llega un catálogo nuevo y basta
  reindexar apuntando a su carpeta.

Todo es configurable por variables de entorno (`SOPORTE_DATOS`, `SOPORTE_INDICE`,
`SOPORTE_MODELO_EMBEDDINGS`, `SOPORTE_OLLAMA_URL`, `SOPORTE_TAMANO_FRAGMENTO`,
`SOPORTE_UMBRAL_SIMILITUD`, prefijos de tarea), con flags de CLI prioritarios.

### 6.4 Cómo correrlo y probarlo

```bash
# Reindexar (requiere Ollama con el modelo: ollama pull nomic-embed-text)
go -C servidores/soporte run ./cmd/reindexar --datos ../../datos/soporte

export JWT_SECRET="<secreto del .env>"
cd servidores/soporte && go run ./cmd/soporte        # :8002/mcp

go vet ./... && go test ./...                        # 401/403, MCP real, reindexar solo gerente, RAG
```

Las pruebas del índice usan un embebedor falso determinista: no necesitan Ollama
(ni el CI). Las 10 preguntas trampa viven en `robotin/evaluacion/`.

Detalle: [servidores/soporte/README.md](../../servidores/soporte/README.md) ·
Evidencia Inspector: [capturas-inspector/soporte.md](../capturas-inspector/soporte.md).

---

## 7. Servidor 3 · Marketing

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | TypeScript (Node ≥ 20), `@modelcontextprotocol/sdk`, `ml-kmeans`, `onnxruntime-node`, Vitest |
| Puerto | `:8003/mcp` y `:8003/healthz` |
| Roles | gerente (todo); cliente y farmacéutico solo `productos_relacionados` |

Obtiene datos agregados de clientes y catálogo público por MCP desde Base de
datos (`:8004`) con un token de servicio en memoria (`svc:marketing`).
Estandariza variables por cliente con **Z-score** y ejecuta **K-means dinámico**
(sin ningún `k` fijo). Carga al iniciar los artefactos más recientes de
`MODELS_DIR` (por defecto `../../models`): `abandono/{modelo.onnx,metrics.json}`
(M11) y `reglas/{reglas.json,metrics.json}` (M12), reportando siempre `version` y
`fecha_corte`. No reentrena dentro de las tools.

### 7.1 Capacidades MCP

**Tools (8):**

1. `evaluar_k(k_min=2, k_max=10)` *(gerente)* — inercia (codo), silueta y `k` sugerido.
2. `segmentar_clientes(k, variables?)` *(gerente)* — K-means con el `k` elegido; centroides en escala original.
3. `describir_segmento(segmento_id)` *(gerente)* — perfil completo del segmento.
4. `segmento_de_cliente(cliente_id)` *(gerente)* — segmento asignado y distancia al centroide.
5. `riesgo_abandono(cliente_id)` *(gerente)* — inferencia ONNX, umbral, versión, fecha de corte y variables influyentes.
6. `clientes_en_riesgo(n=20, segmento_id?)` *(gerente)* — top `n` sobre el umbral.
7. `productos_relacionados(producto, n=5)` *(los tres roles)* — reglas de asociación (`soporte`, `confianza`, `lift`); para cliente excluye receta y productos sin disponibilidad.
8. `proponer_campana(segmento_id, objetivo?)` *(gerente)* — propuesta de campaña justificada con el perfil.

**Resources (5, gerente):** `marketing://variables`,
`marketing://segmentacion/actual`, `marketing://segmentos/{id}`,
`marketing://modelos/abandono`, `marketing://reglas-asociacion`.
**Prompts (3, gerente):** `plan_de_campanas(mes)`, `explicar_segmentacion()`,
`plan_de_retencion(segmento_id?)`.

Las **ocho variables** por defecto son recencia, frecuencia, gasto, ticket medio,
uso de promociones, descuento medio, diversidad de categorías y afiliación.

### 7.2 Cómo correrlo y probarlo

```powershell
cd servidores\marketing
pnpm install; pnpm run build; pnpm start        # CI: npm ci, npm run typecheck, npm test
```

`tests/modelos-reales.test.ts` verifica la inferencia ONNX contra los artefactos
reales de `models/`, la normalización de `reglas.json`, la exclusión de
receta/agotados para cliente, la recarga tras reinicio y la segmentación con `k`
decidido en vivo.

Detalle: [servidores/marketing/README.md](../../servidores/marketing/README.md) ·
ensayo: [ensayo-marketing-modelos.md](../reportes/ensayo-marketing-modelos.md).

---

## 8. Servidor 4 · Base de datos

| | |
|---|---|
| Responsable | Álvaro (Integrante 2) |
| Stack | Go, SDK oficial MCP para Go, `pgx/v5` |
| Puerto | `:8004/mcp` |
| Roles | cliente, farmacéutico, gerente (incluye `svc:medicina` y `svc:marketing`) |

Única puerta de acceso **de solo lectura** a la base de la farmacia. Mantiene un
pool independiente por usuario de BD (`robotin_cliente`, `robotin_farmaceutico`,
`robotin_gerente`) seleccionado según el rol del JWT. **No tiene lógica de
permisos propia:** lo que cada rol lee lo decide PostgreSQL
([roles.sql](../../bd/farmacia/roles.sql)).

Incluye un validador léxico que acepta **una sola** sentencia `SELECT`
(o `WITH … SELECT`) por llamada, en transacción de solo lectura, con timeout de
`5s`, límite por defecto de `100` filas y tope de `500`. Los errores de PostgreSQL
se traducen sin exponer credenciales ni cadenas de conexión.

### 8.1 Capacidades MCP

| Tipo | Nombre | Descripción | Roles |
|---|---|---|---|
| Tool | `listar_vistas()` | Vistas y tablas visibles para el rol | Los tres |
| Tool | `describir_vista(nombre)` | Columnas, tipos, descripción y ejemplo | Los tres |
| Tool | `consultar(sql, limite=100)` | Un `SELECT` en transacción read-only | Los tres |
| Tool | `explicar_consulta(sql)` | Plan de ejecución (`EXPLAIN` sin `ANALYZE`) | gerente |
| Resource | `bd://vistas` | Lista JSON de vistas visibles | Los tres |
| Resource | `bd://vistas/{nombre}` | Esquema y ejemplo de una vista | Los tres |
| Prompt | `pregunta_a_sql(pregunta)` | Guía para construir el SELECT con columnas reales | Los tres |

El contrato de vistas por rol (qué columnas ve cada usuario, qué se excluye) está
en [vistas-sql.md](vistas-sql.md).

### 8.2 Cómo correrlo y probarlo

```powershell
# Definir variables en .env (ver .env.example), desde servidores/base-datos/
go run ./cmd/servidor
go test -v ./...                                 # sin BD: unit + transporte MCP
go test -v -count=1 ./...                        # con PostgreSQL de farmacia en :5433
```

Detalle: [servidores/base-datos/README.md](../../servidores/base-datos/README.md).

---

## 9. Servidor 5 · Citas

| | |
|---|---|
| Responsable | Enner (Integrante 3) |
| Stack | Python, SDK oficial MCP para Python, API de Google Calendar, `psycopg` |
| Puerto | `:8005/mcp`, PostgreSQL de citas `:5434` |
| Roles | cliente, farmacéutico, gerente |

El JWT determina rol e identidad; descubrimiento y ejecución filtran por rol.
PostgreSQL controla el acceso a las citas con **RLS** y evita reservas activas
solapadas por sucursal (exclusión sobre el intervalo activo). Google Calendar
aporta disponibilidad (`freeBusy`) y sincroniza eventos **sin nombres ni
invitados**: el evento usa un identificador interno y la relación cita–cliente
vive en PostgreSQL. La clave de Google reside fuera del repositorio, en la PC de
Enner.

### 9.1 Capacidades MCP

| Capacidad | Entradas | Roles |
|---|---|---|
| `listar_servicios` | — | los tres |
| `consultar_disponibilidad` | servicio, sucursal, fecha ISO | los tres |
| `agendar_cita` | servicio, sucursal, inicio ISO y cliente (si farmacéutico) | cliente, farmacéutico |
| `mis_citas` | — | cliente |
| `cancelar_cita` | id de cita | cliente, farmacéutico |
| `agenda_sucursal` | sucursal y fecha ISO | farmacéutico, gerente |
| `registrar_asistencia` | id de cita y booleano | farmacéutico |
| `citas://servicios`, `citas://politica-cancelacion` | recursos JSON | los tres |
| `citas://agenda/{sucursal}/{fecha}` | plantilla JSON | farmacéutico, gerente |
| `agendar_guiado` | servicio | cliente, farmacéutico |
| `resumen_agenda` | sucursal y fecha | farmacéutico, gerente |

> **Importante para operar:** `consultar_disponibilidad` y `agendar_cita` esperan
> el **`servicio_id`** (p. ej. `vacunacion`, `asesoria`, `glucosa`, `presion`),
> **no** el nombre visible; un nombre devuelve «servicio inexistente». `sucursal`
> y `cita_id` son enteros positivos. `inicio` es fecha y hora ISO en zona de
> Guatemala si no indica desfase. Para el cliente, `cliente_id` se ignora y se usa
> la identidad del JWT.

Las tres herramientas de escritura (`agendar_cita`, `cancelar_cita`,
`registrar_asistencia`) están marcadas con `requiere_confirmacion`: Robotín pide
confirmación antes de ejecutarlas.

### 9.2 Transaccionalidad con Calendar

Al agendar, Citas inicia transacción, aplica RLS e inserta; crea el evento en
Calendar y, si Google confirma, hace `COMMIT`; si Google falla, `ROLLBACK` y
devuelve un error de agenda. La integración y sus pruebas reales están en
[citas-google.md](citas-google.md); la política SQL de identidad y concurrencia en
[bd/citas/citas.sql](../../bd/citas/citas.sql).

Detalle: [servidores/citas/README.md](../../servidores/citas/README.md) ·
Evidencia Inspector: [capturas-inspector/citas.md](../capturas-inspector/citas.md).

---

## 10. Robotín · cliente MCP y agente

| | |
|---|---|
| Responsable | David (Integrante 4, capitán) |
| Stack | Python, LangChain/LangGraph, `langchain-mcp-adapters`, Streamlit |
| Corre en | PC de David, junto con Ollama (respaldo) |

### 10.1 Estructura

- `app/`: interfaz y paneles, login, firma del JWT, agente, trazas y bitácora.
- `config/`: `servers.yaml` (URLs de los 5 servidores, desde variables `MCP_*_URL`)
  y `roles.yaml` (tarjetas, tools, recursos, prompts por rol y tools que piden
  confirmación). Nada fijo en el código; `app/configuracion.py` `cargar()` lee
  ambos desde el entorno ya definido.
- `evaluacion/`: Módulo 8 — 35+ preguntas de enrutamiento, 10 trampa de Soporte,
  5+ accesos indebidos a citas, script y reporte.
- `tests/`: pruebas.

### 10.2 Agente

`app/mcp_cliente.py` descubre en vivo tools, recursos y prompts de cada servidor y
aplica `roles.yaml`. `app/agente.py` conversa con el modelo que indiquen
`LLM_PROVEEDOR` y `LLM_MODELO` (`ollama`, `groq`, `gemini` u `openrouter` —este
solo con modelos `:free`); con `LLM_RESPALDO_MODELO` usa Ollama si el principal
falla. Máximo ocho llamadas al modelo por pregunta.

### 10.3 Confirmación, trazas, recursos, prompts y bitácora

- **Confirmación:** antes de una tool listada en `requiere_confirmacion`, el
  agente se detiene (`HumanInTheLoopMiddleware`) y la pantalla muestra la tarjeta,
  la tool y los argumentos; solo se ejecuta al pulsar **Confirmar**.
- **Trazas:** cada respuesta muestra tarjeta, tool, argumentos, resultado y
  tiempo. Una tool caída o con error queda marcada y no tumba la respuesta.
- **Recursos:** se abren desde la barra lateral (las plantillas piden sus
  parámetros) y se pueden adjuntar al siguiente mensaje (límite 4000 caracteres).
- **Prompts:** se eligen en la barra lateral; el mensaje que devuelve el servidor
  se envía al agente. Es el **camino determinista** (p. ej. `consulta_paciente`
  encadena las tools de Medicina de forma fiable).
- **Bitácora:** `logs/bitacora.log` (o `BITACORA_ARCHIVO`), una línea JSON por
  evento, con fecha, hora y rol. **No guarda** contraseñas, tokens ni resultados
  correctos de las tools. Git ignora los `*.log`.

### 10.4 Inicio de sesión y sesión recordada

`app/cuentas.py` valida usuario y contraseña (bcrypt) contra
`farmacia.usuario_app` con el usuario de BD `robotin_auth`. `app/tokens.py` firma
y renueva el JWT de sesión. «Mantener sesión iniciada» permite volver 7 días desde
el mismo navegador y dirección mediante la cookie `__Host-robotin` (identificador
aleatorio, `Secure`, `SameSite=Strict`); la huella se guarda en
`sesiones.sqlite3` junto a la bitácora. «Cerrar sesión» revoca el permiso.

### 10.5 Cómo correrlo y probarlo

```bash
# Con el .env de la raíz completo (JWT_SECRET, ROBOTIN_AUTH_PASSWORD, FARMACIA_DB_*, LLM_*)
streamlit run robotin/app/interfaz.py            # http://localhost:8501

pip install -r robotin/requirements.txt pytest
python -m pytest -q robotin/tests
```

`tests/test_login.py` solo corre si `ROBOTIN_TEST_DSN` apunta a una base
descartable con los scripts `01` y `02` de la farmacia.

Detalle: [robotin/README.md](../../robotin/README.md) ·
evaluación del agente: [evaluacion-agente.md](../reportes/evaluacion-agente.md).

---

## 11. Fase 2 · Aprendizaje automático e inteligencia de negocios

Entrena fuera de línea los modelos que Marketing consume y produce reportes de
negocio. Un **orquestador con Papermill** ejecuta en orden M9 → M10 → M11 → M12.

| Carpeta | Módulo | Responsable |
|---|---|---|
| `limpieza/` | 9 · Limpieza de datos (módulo reutilizable + pytest) | Enner |
| `quiebres/` | 10 · Quiebres y pronóstico | David |
| `abandono/` | 11 · Clasificador de abandono (ONNX) | Álvaro |
| `reglas/` | 12 · Reglas de asociación | Nicole |
| `pipeline/` | Orquestador parametrizado | Enner |
| `notebooks/`, `reportes/` | notebooks fuente / ejecutados | — |

### 11.1 Módulos

- **M9 (limpieza):** lee cinco tablas en una transacción de solo lectura, valida
  claves e importes, normaliza fechas y nombres y deja `calidad.json` auditable.
  API `limpiar_tablas(tablas)` en `analitica.limpieza.src.limpieza`.
- **M10 (quiebres y pronóstico):** contrasta causas de quiebre con
  abastecimiento, eventos, promociones y casos respiratorios; pronóstico semanal
  comparando cuatro regresiones y dos líneas base con validación temporal;
  compras propuestas por demanda, stock de seguridad y existencias.
- **M11 (abandono):** etiqueta si el cliente no volvió a comprar en el horizonte
  posterior al corte, sin fuga de información. Compara regresión logística, árbol,
  bosque y gradient boosting frente a una regla de recencia; mide ROC-AUC; umbral
  por costo de falsos positivos/negativos. Exporta **ONNX** con probabilidades y
  registra el orden de variables y el umbral que usa Marketing. La versión 1.0.0
  usa 15 variables, horizonte de 60 días y umbral 0.65.
- **M12 (reglas de asociación):** construye canastas por venta, mina reglas con
  Apriori o FP-Growth, descarta `lift ≤ 1` y evalúa temporalmente el recomendador
  top-5 frente a los más vendidos. Soporte y confianza son parámetros.

### 11.2 Contrato de artefactos (en `models/`, versionados en Git)

- `abandono/`: `modelo.onnx` + `metrics.json` (`version`, `fecha_corte`,
  `horizonte_dias`, `clasificador`, `umbral`, `metricas{precision,recall,f1,roc_auc}`,
  `matriz_confusion`, `variables_entrada`).
- `reglas/`: `reglas.json` (`antecedente`, `consecuente`, `soporte`, `confianza`,
  `lift`; solo `lift > 1`) + `metrics.json` (`version`, `fecha_corte`, `algoritmo`,
  `soporte_min`, `confianza_min`, `tasa_acierto_top5`, `linea_base_mas_vendidos`).

### 11.3 Ejecución

Parámetros del pipeline: `DB_URL`, `FECHA_CORTE`, `MODELO_REGRESION`,
`MODELO_ABANDONO`, `UMBRAL_ABANDONO`, `HORIZONTE_DIAS`, `SOPORTE_MIN`,
`CONFIANZA_MIN`. La URL de BD viaja por el entorno del kernel, nunca en los
parámetros que Papermill guarda en el notebook de salida.

```bash
python -m pip install -r analitica/pipeline/requirements.txt    # Python 3.11
python -m analitica.pipeline.ejecutar --env .env --salida analitica/reportes/corrida
```

Usa una carpeta de salida nueva por corrida. Tras publicar los artefactos se
**reinicia Marketing** para no mezclar versiones. Para ensayos, `--modelos …/publicados`
conserva intactos los artefactos que consume Marketing. `tiempos.json` registra
duración y resultado de cada etapa.

Detalle: [analitica/README.md](../../analitica/README.md),
[quiebres](../../analitica/quiebres/README.md),
[abandono](../../analitica/abandono/README.md),
[reglas](../../analitica/reglas/README.md).

---

## 12. Bases de datos

Hay **dos** PostgreSQL independientes:

- **Farmacia** (PC de Álvaro, puerto `5433`): catálogo, inventario, ventas,
  clientes, sucursales, enfermedades y `usuario_app` (cuentas de Robotín).
  Scripts en `bd/farmacia/`: `01_esquema.sql`, `02_datos_ejemplo.sql`,
  `03_verificar.sql` y `roles.sql` (idempotente, lee contraseñas del entorno o de
  parámetros `-v` de `psql`). En Docker, `roles.sql` se monta como `04_roles.sql`
  y se ejecuta tras los anteriores. Roles de solo lectura: `robotin_auth`,
  `robotin_cliente`, `robotin_farmaceutico`, `robotin_gerente`
  (ver [vistas-sql.md](vistas-sql.md)).
- **Citas** (PC de Enner, puerto `5434`): servicios, horarios y citas, con **RLS**
  y exclusión de solapamientos. Script en [bd/citas/citas.sql](../../bd/citas/citas.sql).

```bash
psql -U postgres -d farmacia -v ON_ERROR_STOP=1 -f bd/farmacia/roles.sql
```

---

## 13. Despliegue

Cada integrante levanta lo suyo con **Docker Compose** en su computadora. Todos
los servidores usan Streamable HTTP en `/mcp`.

| Carpeta | Qué corre |
|---|---|
| `despliegue/pc-nicole/` | Medicina `:8001`, Soporte `:8002` |
| `despliegue/pc-alvaro/` | Marketing `:8003`, Base de datos `:8004`, PostgreSQL Farmacia |
| `despliegue/pc-enner/` | Citas `:8005`, PostgreSQL Citas |
| `despliegue/pc-david/` | Robotín (+ Ollama de respaldo) |
| `despliegue/red/` | Guía para unir las 4 PCs (Tailscale) |

- Los Compose de Nicole y Álvaro publican en la interfaz elegida con
  `MEDICINA_BIND_HOST`, `SOPORTE_BIND_HOST`, `MARKETING_BIND_HOST`,
  `BASE_DATOS_BIND_HOST` y `FARMACIA_BIND_HOST` (localhost por defecto; en la red
  del equipo, la dirección privada de la PC).
- El Compose de Álvaro reutiliza el servicio y el volumen de Farmacia con
  `include` (Compose ≥ 2.20); la conexión interna del MCP usa `farmacia:5432` y
  Marketing accede a `mcp-base-datos:8004/mcp` montando `models/` en solo lectura.
- Medicina consulta Base de datos por `MCP_BASE_DATOS_URL` y su imagen incluye
  SWI-Prolog y Janus. Soporte monta el catálogo del tutor (`SOPORTE_DATOS_HOST`)
  en solo lectura, persiste el índice en un volumen propio y usa Ollama
  (`SOPORTE_OLLAMA_URL`) en la PC de Nicole.

Detalle: [despliegue/README.md](../../despliegue/README.md) y
[despliegue/red/README.md](../../despliegue/red/README.md).

---

## 14. Pruebas y CI

Cada servidor incluye pruebas automáticas con un **cliente MCP real y sin modelo
de lenguaje** (`pytest`, `go test` o Vitest). Como mínimo, el contrato JWT exige
cubrir: sin `Authorization` → `401`; firma alterada → `401`; otro secreto → `401`;
token expirado → `401`; `alg: none` → `401`; claims incoherentes con el rol →
`401`; `Origin` no permitido → `403`; rol que no puede usar el servidor → `403`;
token válido → conexión y `tools/list` filtrado por rol.

| Componente | Comando |
|---|---|
| Medicina | `python -m pytest -q servidores/medicina/tests` (+ `swipl … motor_test.pl`) |
| Soporte | `cd servidores/soporte && go vet ./... && go test ./...` |
| Marketing | `cd servidores/marketing && npm ci && npm run typecheck && npm test` |
| Base de datos | `cd servidores/base-datos && go test -v ./...` |
| Citas | cliente MCP oficial + PostgreSQL + calendario simulado |
| Robotín | `python -m pytest -q robotin/tests` |

Los motores pesados (Prolog/janus, Ollama, ONNX) son **inyectables** mediante
dobles deterministas, de modo que las pruebas de capacidades corren en el runner
de GitHub Actions sin esas dependencias. `main` está protegida: PR con una
aprobación de otro integrante y CI en verde.

Reportes de prueba: [pruebas-fase1.md](../reportes/pruebas-fase1.md),
[evaluacion-agente.md](../reportes/evaluacion-agente.md).

---

## 15. Levantar todo el sistema de principio a fin

Para una demostración en una sola máquina (todo en `localhost`):

1. **`.env` en la raíz** a partir de `.env.example`: `JWT_SECRET` (≥ 32
   caracteres), contraseñas de los roles de BD, `FARMACIA_DB_*`, `MCP_*_URL`,
   `LLM_*`. Nunca se sube a Git.
2. **PostgreSQL Farmacia** (`:5433`): cargar `01`, `02`, `03` y `roles.sql`.
3. **PostgreSQL Citas** (`:5434`): cargar `bd/citas/citas.sql`.
4. **Ollama** con los modelos necesarios: `ollama pull nomic-embed-text`
   (Soporte) y el modelo de respaldo del agente (p. ej. `qwen2.5:7b`).
5. **Servidores**, cada uno en su terminal:
   - Base de datos `:8004` (primero, porque Medicina y Marketing dependen de él).
   - Medicina `:8001`, Soporte `:8002` (reindexar una vez), Marketing `:8003`, Citas `:8005`.
6. **Robotín:** `streamlit run robotin/app/interfaz.py` → http://localhost:8501.
7. Iniciar sesión con una cuenta de `usuario_app` del rol a demostrar.

La alternativa reproducible es levantar cada grupo de servicios con el Docker
Compose de su carpeta en `despliegue/` (sección 13). El orden recomendado de
arranque es: PostgreSQL → Base de datos → el resto de servidores → Robotín.

---

## 16. Variables de entorno

Las direcciones y secretos **nunca** van en el código: se leen del `.env` de cada
PC (ignorado por Git). Las principales:

| Variable | Uso |
|---|---|
| `JWT_SECRET` | Secreto compartido HS256 (las 4 PCs) |
| `JWT_EXPIRA_MINUTOS` | Vigencia de los tokens de sesión (5–15) |
| `ORIGINS_PERMITIDOS` | Orígenes aceptados por cada servidor (coma) |
| `MCP_MEDICINA_URL` … `MCP_CITAS_URL` | URLs de las tarjetas para Robotín (`servers.yaml`) |
| `BD_URL` / `MCP_BASE_DATOS_URL` | URL de Base de datos para Medicina y Marketing |
| `ROBOTIN_AUTH_PASSWORD` | Usuario de BD de autenticación de Robotín |
| `ROBOTIN_CLIENTE_PASSWORD`, `ROBOTIN_FARMACEUTICO_PASSWORD`, `ROBOTIN_GERENTE_PASSWORD` | Usuarios de BD por rol |
| `FARMACIA_DB_*` | Conexión de Robotín a la base de la farmacia |
| `LLM_PROVEEDOR`, `LLM_MODELO`, `LLM_RESPALDO_MODELO` | Modelo del agente |
| `SOPORTE_*` | Datos, índice, modelo, URL de Ollama, tamaño y umbral de Soporte |
| `MODELS_DIR` | Artefactos que Marketing carga al iniciar |
| `DB_URL`, `FECHA_CORTE`, `MODELO_*`, `UMBRAL_ABANDONO`, `HORIZONTE_DIAS`, `SOPORTE_MIN`, `CONFIANZA_MIN` | Pipeline de Fase 2 |
| `BITACORA_ARCHIVO` | Ruta de la bitácora de Robotín |
| `*_BIND_HOST` | Interfaz donde cada Compose publica su servicio |

---

## 17. Documentos de referencia

- [Arquitectura técnica](arquitectura.md) — diagramas de secuencia y decisiones por módulo.
- [Contrato de autenticación (JWT) y puertos](contrato-jwt.md) — claims, orden de validación, tokens de servicio, pruebas obligatorias.
- [Vistas SQL y control de acceso](vistas-sql.md) — roles de PostgreSQL y vistas por rol.
- [Catálogo MCP](catalogo-mcp.json) — esquemas reales de tools, resources y prompts.
- [Integración de Citas con Google Calendar](citas-google.md).
- READMEs de cada componente: `servidores/*/README.md`, `robotin/README.md`, `analitica/README.md`, `bd/*/README.md`, `despliegue/README.md`, `models/README.md`.
- Reportes de la Fase 2 y de pruebas: `docs/reportes/`.
- Evidencia en MCP Inspector: `docs/capturas-inspector/`.
