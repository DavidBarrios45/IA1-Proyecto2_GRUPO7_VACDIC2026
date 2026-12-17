# Plan de Distribución de Tareas y Ruta de Implementación — Proyecto Robotín

> **Propósito de este documento:** Definir el **qué**, **quién**, **cuándo** y las **consideraciones/contratos de comunicación** entre los 4 integrantes del equipo para completar el Proyecto 2 (Fase 1 y Fase 2) de Inteligencia Artificial 1, cubriendo el 100% del alcance obligatorio y **omitiendo los alcances opcionales**. Este documento **no detalla el cómo implementar**; cada integrante generará su propio plan técnico tomando como base el enunciado oficial y las especificaciones aquí acordadas.

---

## 1. Alineación con Indicaciones del Docente y Reglas Críticas

### 1.1 Asignación Obligatoria de Componentes y Lenguajes (Validada con el Docente)

| Componente | Lenguaje Obligatorio | SDK / Stack Principal | Responsable |
| :--- | :--- | :--- | :--- |
| **Servidor 1 · Medicina** | Python (+ SWI-Prolog) | SDK MCP Python, `janus` | **Integrante 1** |
| **Servidor 2 · Soporte al cliente** | Go | SDK MCP Go, Ollama embeddings, índice vectorial local (`chromem-go`) | **Integrante 1** |
| **Servidor 3 · Marketing** | TypeScript (Node.js) | SDK MCP TypeScript, `ml-kmeans`, `onnxruntime-node` | **Integrante 2** |
| **Servidor 4 · Base de datos** | Go | SDK MCP Go, `pgx`, PostgreSQL (`roles.sql`) | **Integrante 2** |
| **Servidor 5 · Citas** | Python | SDK MCP Python, Google Calendar API, `psycopg`, PostgreSQL (`citas.sql`) | **Integrante 3** |
| **MCP Client · Robotín** | Python | LangChain/LangGraph, `langchain-mcp-adapters`, Streamlit o Gradio | **Integrante 4** |

### 1.2 Reglas Críticas, Restricciones y Penalizaciones (Lectura Obligatoria)

1. **Despliegue distribuido obligatorio:** Cada servidor MCP corre en la computadora de su responsable (vía Docker Compose) y se expone por **Streamable HTTP** (`/mcp` en puerto fijo). **Prohibido usar `stdio`** y prohibido correr todo en una sola máquina.
2. **Cero datos quemados (hardcoded):** La calificación es **en vivo con una base de datos y archivos nuevos** (otros productos, clientes, fechas y quiebres). Ningún nombre de producto, fecha de quiebre, valor de $k$, modelo elegido o dirección IP puede estar fijo en el código.
3. **Seguridad en 3 capas (nunca solo en el prompt):**
   - **Capa 1 (Robotín):** Carga solo tarjetas y tools permitidas en `roles.yaml`.
   - **Capa 2 (Servidores MCP):** Validan el JWT firmado (`Authorization: Bearer <token>`) y el encabezado `Origin`; rechazan con `401` si falta o está alterado. El modelo nunca ve ni genera el token ni decide el `cliente_id` del rol cliente.
   - **Capa 3 (Bases de datos):** PostgreSQL aplica permisos (`roles.sql` con `GRANT/REVOKE` sobre vistas en Farmacia; `RLS` y `EXCLUDE USING gist` en Citas).
4. **Cero credenciales en Git:** Ninguna API key, secreto JWT, contraseña real ni credencial de Google en el historial del repositorio (penalización de -10 pts y requisito eliminatorio). Usar `.env` (ignorado) y `.env.example`.
5. **Flujo en GitHub y Participación Individual:**
   - Repositorio: `[IA1]Proyecto2_GRUPO#_VACDIC2026` (con el tutor `JorgeBa3` agregado).
   - Rama `main` protegida: **prohibido hacer push directo**.
   - Todo trabajo nace de un **Issue** (con criterios de aceptación, responsable y etiquetas oficiales) y se cierra mediante un **Pull Request** aprobado por **otro integrante** con comentarios reales y CI en verde.
   - Cada integrante debe superar el **21% de participación** comprobada (commits, issues, PRs y revisiones a compañeros) para mantener el factor `1.00`, y dominar todo el sistema para la **defensa oral individual (12 pts)**.

---

## 2. Contratos y Configuraciones Previas (Punto de Partida Común — 16 de diciembre)

Para que los 4 integrantes trabajen en paralelo sin bloqueos ni incompatibilidades al integrar, el **16 de diciembre** todo el equipo debe acordar y congelar los siguientes contratos:

### 2.1 Red y Puertos Fijos
- **Red privada:** Tailscale instalada y verificada entre las 4 computadoras (o Cloudflare Tunnel como respaldo).
- **Puertos asignados:**
  - `Integrante 1`: Medicina `:8001/mcp` | Soporte `:8002/mcp`
  - `Integrante 2`: Marketing `:8003/mcp` | Base de datos `:8004/mcp` | PostgreSQL Farmacia `:5432`
  - `Integrante 3`: Citas `:8005/mcp` | PostgreSQL Citas `:5433` (o `:5432` local en su PC)
  - `Integrante 4`: Robotín (Streamlit o Gradio) + Ollama local (respaldo).

### 2.2 Contrato de Autenticación (JWT)
- **Algoritmo:** `HS256` con secreto compartido (`JWT_SECRET` en `.env` de todos los servicios).
- **Expiración:** Pocos minutos (ej. 5 a 15 min) renovable por sesión.
- **Payload obligatorio del token:**
  - `rol`: `"cliente"` | `"farmaceutico"` | `"gerente"`
  - `user_id`: identificador del usuario autenticado
  - `cliente_id`: entero o `null` (obligatorio si `rol == "cliente"`)
  - `sucursal_id`: entero/texto o `null` (obligatorio si `rol == "farmaceutico"`)
  - `exp`: timestamp de expiración.
- **Tokens de servicio (servidor a servidor):** Medicina (firma con `rol: "farmaceutico"`) y Marketing (firma con `rol: "gerente"`) usan el mismo `JWT_SECRET` para consultar al servidor de Base de datos por MCP.

### 2.3 Contratos de Artefactos de ML (`models/`)
- **Carpeta `models/abandono/`:**
  - `modelo.onnx`: modelo exportado con `skl2onnx` (con nombres exactos y orden de columnas numéricas/escaladas acordado).
  - `metrics.json`: `{ "version", "fecha_corte", "horizonte_dias", "clasificador", "umbral", "metricas": { "precision", "recall", "f1", "roc_auc" }, "matriz_confusion", "variables_entrada": [...] }`.
- **Carpeta `models/reglas/`:**
  - `reglas.json`: lista de reglas `{ "antecedente", "consecuente", "soporte", "confianza", "lift" }` (solo `lift > 1`).
  - `metrics.json`: `{ "version", "fecha_corte", "algoritmo", "soporte_min", "confianza_min", "tasa_acierto_top5", "linea_base_mas_vendidos" }`.

### 2.4 Contrato de Vistas SQL (`roles.sql`)
El Integrante 2 definirá y compartirá los nombres exactos de las vistas públicas y por rol en `roles.sql` el **16 de diciembre**, para que:
- **Integrante 1 (Medicina)** sepa qué vista de inventario consultar vía MCP Base de datos.
- **Integrante 4 (Robotín)** sepa qué tabla/usuario (`robotin_auth`) usar para el inicio de sesión.

---

## 3. Mapa de Dependencias y Flujo de Trabajo

| Integrante | ¿Puede iniciar el 16/12 sin esperar a nadie? | De quién depende y para qué | A quién desbloquea |
| :--- | :--- | :--- | :--- |
| **Integrante 1** *(Conocimiento)* | **Sí.** Inicia Prolog (Medicina), RAG (Soporte) y canastas (Módulo 12) inmediatamente. | - Del **Int. 2** (vistas en `roles.sql` y Servidor BD) para conectar `revisar_existencias` y `sugerir_alternativa` en Medicina.<br>- Del **Int. 3** (módulo de limpieza) para correr el Módulo 12 con datos limpios. | - Al **Int. 2** (entrega `models/reglas/` para Marketing).<br>- Al **Int. 4** (entrega servidores `:8001` y `:8002` + 10 preguntas trampa para evaluación). |
| **Integrante 2** *(Datos y Marketing)* | **Sí.** Es el primer eslabón crítico de datos: inicia `roles.sql`, Servidor BD y estructura de Marketing. | - Del **Int. 1** (`models/reglas/reglas.json`) para pruebas reales de `productos_relacionados`.<br>- Del **Int. 3** (módulo de limpieza) para entrenar el Módulo 11 con datos limpios. | - Al **Int. 1** y **Int. 4** (desbloquea BD Farmacia, `roles.sql` y Servidor BD `:8004`).<br>- Al **Int. 4** (entrega servidores `:8003` y `:8004`). |
| **Integrante 3** *(Citas y Pipeline)* | **Sí.** Su BD de Citas, Google Calendar y el Módulo 9 (Limpieza) son 100% independientes. | - De **Int. 1, 2 y 4** (al final de Fase 2) para integrar sus notebooks dentro del pipeline maestro parametrizado. | - A **Int. 1, 2 y 4** (entrega el módulo de limpieza reutilizable el 18/12 para que todos los modelos de Fase 2 usen datos limpios).<br>- Al **Int. 4** (entrega servidor `:8005`). |
| **Integrante 4** *(Capitán y Cliente)* | **Sí.** Inicia repo/milestones/issues, red Tailscale, plantilla CI, `roles.yaml`, `servers.yaml`, UI de Robotín y exploración de quiebres. | - Del **Int. 2** (`robotin_auth` en `roles.sql`) para conectar el login real.<br>- Del **Int. 3** (limpieza) para el Módulo 10 definitivo.<br>- De **Int. 1, 2 y 3** (servidores MCP activos) para pruebas de integración y evaluación del agente. | - A **todo el equipo** (repositorio configurado con issues/milestones, red privada, contrato JWT y flujo maestro de GitHub Actions). |

---

## 4. Distribución Equitativa de Tareas por Integrante (Separada por Fases)

> **Ajuste de equidad:** Para compensar la mayor carga técnica del Integrante 2 (Marketing + BD + Abandono) y del Integrante 4 (Robotín + Quiebres + Gestión), los entregables transversales se redistribuyen de forma equilibrada: el **Integrante 1** consolida el Manual de Usuario y el Video Demostrativo; el **Integrante 3** consolida la Documentación Técnica; el **Integrante 2** entrega únicamente los insumos técnicos de sus módulos; y el **Integrante 4** lidera el repositorio, red, CI e Informe de participación.

---

### Integrante 1: Conocimiento (Medicina, Soporte RAG y Reglas de Asociación)

#### Tareas de Fase 1
1. **Módulo 2 — Tarjeta de Medicina (Python + SWI-Prolog / `janus`, puerto `:8001/mcp`)**
   - Adaptar la base de conocimiento `.pl` del Proyecto 1 a la farmacia (toda la lógica de diagnóstico, contraindicaciones y signos de alarma debe permanecer en Prolog).
   - Implementar las **5 tools**: `diagnosticar`, `recomendar_medicamento`, `verificar_interacciones`, `revisar_existencias`, `sugerir_alternativa`.
   - Implementar los **3 resources**: `medicina://enfermedades`, `medicina://medicamentos/{principio_activo}`, `medicina://signos-alarma`.
   - Implementar los **2 prompts**: `consulta_paciente`, `revisar_tratamiento`.
   - Conectar como cliente MCP al Servidor de Base de datos (`:8004`) usando token de servicio (`rol: farmaceutico`) para consultar existencias.
   - Validar reglas de seguridad en Prolog/servidor (cero medicamentos contraindicados, referir ante signos de alarma, no inventar dosis, rechazar entradas fuera de rango).
   - Pruebas unitarias en `pytest` (con cliente MCP real, sin LLM, incluyendo rechazo de token inválido `401`).

2. **Módulo 3 — Tarjeta de Soporte al Cliente (Go + RAG, puerto `:8002/mcp`)**
   - Implementar servidor MCP en Go con SDK oficial, embeddings con Ollama (ej. `nomic-embed-text`) e índice vectorial local en archivos (ej. `chromem-go`). No se conecta a ninguna BD.
   - Implementar las **4 tools obligatorias**: `buscar_producto`, `consultar_precio`, `consultar_politica`, `reindexar_catalogo` (marcar como modifica datos; también ejecutable por CLI). *(Se omite la tool opcional `buscar_en_internet`)*.
   - Implementar los **3 resources**: `soporte://indice`, `soporte://documentos`, `soporte://documentos/{id}`.
   - Implementar los **2 prompts**: `atencion_cliente`, `comparar_productos`.
   - Implementar umbral de similitud justificado, citación obligatoria de fuente (documento y fila/sección) y respuesta "no lo sé" / `encontrado = falso` si no existe.
   - Construir el conjunto de **al menos 10 preguntas trampa** para la evaluación del agente.
   - Pruebas unitarias en `go test` (con cliente MCP real y rechazo de token inválido `401`).

#### Tareas de Fase 2
3. **Módulo 12 — Reglas de Asociación (Python / `mlxtend`)**
   - Notebook parametrizado que consume datos limpios y construye canastas por venta (justificando nivel: producto, principio activo o categoría).
   - Minar reglas con Apriori o FP-Growth con `soporte_min` y `confianza_min` como parámetros; descartar `lift <= 1`.
   - Evaluación temporal: minar en ventas antiguas y medir tasa de acierto en top-5 recomendaciones en últimas semanas vs. línea base de productos más vendidos (meta excelente: $\ge 20\%$ superior).
   - Proponer al menos **3 combos o cambios de acomodo** justificados con lift y margen, y explicar al menos una regla sorprendente.
   - Exportar artefactos a `models/reglas/` (`reglas.json` y `metrics.json`) respetando el contrato con Marketing.

#### Tareas Transversales (Ambas Fases)
4. **Despliegue, CI, Manual de Usuario y Video Demostrativo**
   - `Dockerfile` para Medicina y Soporte + `docker-compose.yml` de su computadora.
   - Pruebas y capturas en **MCP Inspector** de Medicina y Soporte (incluyendo comando de ejecución).
   - Redactar los jobs de pruebas en GitHub Actions correspondientes a sus servidores (Python/Go) y revisar PRs de compañeros con comentarios reales.
   - Insumos técnicos de sus módulos (esquemas, decisiones de RAG, reporte M12).
   - **Consolidar el Manual de Usuario** (con capturas de todos los roles y flujos).
   - **Grabar y editar el Video Demostrativo (máx. 6 minutos)** cubriendo todos los puntos exigidos en la sección 3.3.

#### Consideraciones de Comunicación y Fechas (Integrante 1)
- **Comunicación:** Acordar con Int. 2 la vista de inventario en `roles.sql` y entregar `models/reglas/reglas.json` antes del 21/12. Entregar las 10 preguntas trampa al Int. 4 el 21/12 y afinar descripciones de Medicina para asegurar encadenamiento de 3+ tools.
- **Fechas:** **16 dic** (esqueletos `:8001` y `:8002` + JWT en MCP Inspector) | **19 dic** (Medicina y Soporte completos + pruebas) | **21 dic** (Módulo 12 + artefactos + 10 preguntas trampa) | **22 dic** (integración pipeline + ensayo) | **23 dic** (asesoría + ensayo 4 PCs) | **26 dic** (capturas Inspector, Manual de Usuario y Video).

---

### Integrante 2: Datos y Marketing (BD Farmacia, Servidor BD, Marketing y Abandono)

#### Tareas de Fase 1
1. **Base de Datos de la Farmacia y Control de Acceso (`roles.sql`)**
   - Levantar PostgreSQL en Docker en su computadora con el script del tutor.
   - Crear `roles.sql` (reutilizable sobre la base nueva del día de calificación sin edición manual):
     - Usuarios: `robotin_auth` (solo lectura de `usuario_app`), `robotin_cliente`, `robotin_farmaceutico`, `robotin_gerente`. Ninguno dueño de tablas ni superusuario.
     - Vistas restringidas por rol (catálogo público sin costos ni existencias exactas para cliente; catálogo e inventario para farmacéutico; solo lectura total para gerente) con `GRANT SELECT` y `REVOKE` estrictos.
   - Crear pruebas automatizadas de permisos en CI (PostgreSQL en GitHub Actions aplicando `roles.sql` y verificando que `robotin_cliente` no pueda leer ventas ni otros clientes).

2. **Módulo 5 — Tarjeta de Base de Datos (Go + `pgx`, puerto `:8004/mcp`)**
   - Implementar servidor MCP en Go con SDK oficial y pools de conexión independientes por usuario de BD según el rol del JWT.
   - Implementar las **4 tools**: `listar_vistas`, `describir_vista`, `consultar` (solo una sentencia `SELECT`, transacción de solo lectura, timeout máx. ej. 5s, límite de filas ej. 500), `explicar_consulta` (`EXPLAIN` sin `ANALYZE`, solo gerente).
   - Implementar los **2 resources**: `bd://vistas`, `bd://vistas/{nombre}` y el **1 prompt**: `pregunta_a_sql`.
   - Devolver resultados en formato tabla con nombres de columnas y errores claros sin exponer credenciales.
   - Pruebas unitarias en `go test` (con cliente MCP real y rechazo de token inválido `401`).

3. **Módulo 4 — Tarjeta de Marketing (TypeScript + `ml-kmeans` + `onnxruntime-node`, puerto `:8003/mcp`)**
   - Implementar servidor MCP en TypeScript con SDK oficial. Obtiene datos vía MCP del Servidor de Base de datos (`:8004`) con token de servicio (`rol: gerente`).
   - Implementar las **8 tools**: `evaluar_k` (codo + silueta), `segmentar_clientes` (variables RFM + extras escaladas, $k$ dinámico nunca fijo), `describir_segmento`, `segmento_de_cliente`, `riesgo_abandono` (ONNX), `clientes_en_riesgo` (ONNX), `productos_relacionados` (reglas JSON; para rol cliente excluye productos con receta y sin disponibilidad), `proponer_campana`.
   - Implementar los **5 resources**: `marketing://variables`, `marketing://segmentacion/actual`, `marketing://segmentos/{id}`, `marketing://modelos/abandono`, `marketing://reglas-asociacion`.
   - Implementar los **3 prompts**: `plan_de_campanas`, `explicar_segmentacion`, `plan_de_retencion`.
   - Cargar al iniciar los artefactos más recientes de `models/` sin reentrenar dentro de las tools, reportando versión y fecha de corte.
   - Pruebas unitarias en `Vitest` o `Jest` (con cliente MCP real y rechazo de token inválido `401`).

#### Tareas de Fase 2
4. **Módulo 11 — Clasificador de Clientes en Riesgo de Abandono (Python / `scikit-learn` + `skl2onnx`)**
   - Notebook parametrizado (horizonte 60 días, fechas de corte, clasificador y umbral como parámetros).
   - Construcción estricta de etiqueta y variables **sin fuga de información** (variables solo con datos anteriores a la fecha de corte; incluir pruebas de no fuga en CI).
   - Validación estrictamente temporal (nunca partición aleatoria).
   - Comparar al menos **3 clasificadores** (regresión logística, árbol de decisión, bosque aleatorio o gradient boosting) contra línea base (ej. no compra en >45 días).
   - Reportar Precision, Recall, F1 (clase abandono), ROC-AUC ($\ge 0.75$ para excelente, F1 $\ge 0.10$ sobre línea base) y matriz de confusión; tratar desbalance de clases.
   - Elegir umbral de decisión por **criterio de negocio/costo** (tabla de umbral vs. precision, recall y costo).
   - Interpretación de variables (coeficientes o importancia por permutación) y lista de clientes en riesgo por segmento con campaña de retención.
   - Exportar modelo ganador a `models/abandono/modelo.onnx` y `metrics.json`.

#### Tareas Transversales (Ambas Fases)
5. **Despliegue, MCP Inspector e Insumos Propios** *(Descargado de maquetación documental general para equilibrar tiempos)*
   - `Dockerfile` para BD y Marketing + `docker-compose.yml` de su computadora (incluyendo PostgreSQL Farmacia).
   - Pruebas y capturas en **MCP Inspector** de Base de datos y Marketing.
   - Revisar PRs de compañeros con comentarios reales.
   - Entregar únicamente los insumos técnicos de sus módulos al Int. 3 (esquemas de Marketing/BD, `roles.sql`, matriz de permisos, decisiones de clustering y reporte del Módulo 11).

#### Consideraciones de Comunicación y Fechas (Integrante 2)
- **Comunicación:** Prioridad absoluta el 16/12: publicar `roles.sql` y levantar `:8004` para desbloquear a Int. 1 y Int. 4. Coordinar con Int. 1 el filtrado de receta/stock en `productos_relacionados` y con Int. 3 los parámetros de `papermill` del Módulo 11.
- **Fechas:** **16 dic** (`roles.sql` + Servidor BD `:8004` en MCP Inspector) | **19 dic** (Servidor Marketing `:8003` + pruebas + CI permisos) | **21 dic** (Módulo 11 completo + exportación ONNX) | **22 dic** (integración modelos reales en Marketing + pipeline + ensayo) | **23 dic** (asesoría + ensayo 4 PCs) | **26 dic** (capturas Inspector + insumos técnicos propios).

---

### Integrante 3: Citas, Limpieza de Datos y Pipeline Maestro

#### Tareas de Fase 1
1. **Base de Datos de Citas (`citas.sql`) y Google Calendar**
   - Levantar PostgreSQL en Docker en su computadora (independiente de la farmacia).
   - Crear `citas.sql` con tablas `servicio`, `horario_atencion` y `cita` (sin llave foránea a la farmacia).
   - Implementar restricción `EXCLUDE USING gist` (con `btree_gist`) sobre sucursal y rango de tiempo para impedir dobles reservas concurrentes.
   - Implementar usuario `robotin_citas` y **Seguridad por Filas (RLS)** usando `SET LOCAL` al inicio de cada transacción (cliente: solo sus citas; farmacéutico: solo su sucursal; gerente: todas en solo lectura).
   - Configurar Google Cloud, API de Google Calendar y cuenta de servicio (o OAuth) con al menos **2 calendarios por sucursal** en zona horaria `America/Guatemala` (credenciales fuera de Git).
   - Crear pruebas automatizadas de `citas.sql` (RLS y exclusión) en CI con PostgreSQL.

2. **Módulo 6 — Tarjeta de Citas (Python + Google Calendar + `psycopg`, puerto `:8005/mcp`)**
   - Implementar servidor MCP en Python con SDK oficial. Toma `rol`, `cliente_id` y `sucursal_id` exclusivamente del JWT (ignora cualquier `cliente_id` enviado por el modelo si el rol es cliente).
   - Implementar las **7 tools** (marcando con modifica datos las que escriben): `listar_servicios`, `consultar_disponibilidad` (horarios, tabla `cita` y `freebusy`), `agendar_cita` (transacción atómica: INSERT en PG + crear evento en Google; si Google falla, `ROLLBACK`), `mis_citas` (lee de PostgreSQL con RLS), `cancelar_cita` (valida propiedad/sucursal y plazo de política), `agenda_sucursal`, `registrar_asistencia`.
   - Implementar los **3 resources**: `citas://servicios`, `citas://politica-cancelacion`, `citas://agenda/{sucursal}/{fecha}`.
   - Implementar los **2 prompts**: `agendar_guiado`, `resumen_agenda`.
   - Validaciones obligatorias: rechazar fechas pasadas, horarios fuera de atención, servicios/sucursales inexistentes y cancelaciones fuera de plazo.
   - Pruebas unitarias en `pytest` (con cliente MCP real, calendario simulado/mock sin credenciales reales en CI y rechazo de token inválido `401`).

#### Tareas de Fase 2
3. **Módulo 9 — Limpieza de Datos (Python reutilizable + `pytest`)**
   - Desarrollar un **módulo de Python reutilizable** (no celdas sueltas) que limpie los datos de práctica y corra sin fallar ni alterar datos válidos sobre los datos limpios de calificación: nulos, duplicados exactos y lógicos, unificación/validación de fechas, atípicos con regla explícita y normalización de nombres de laboratorio/producto.
   - Generar **reporte antes y después** (filas, nulos, duplicados, fechas, atípicos, nombres unificados).
   - Pruebas automatizadas en `pytest` para **cada regla de limpieza** (ejecutadas en CI).

4. **Pipeline Parametrizado Maestro (`papermill` / script orquestador)**
   - Construir el orquestador que, con **un solo comando** y cambiando solo configuración (`DB_URL`, fechas de corte, tipo de regresión, clasificador, umbral, mínimos de reglas), ejecute en orden: Limpieza (M9) $\rightarrow$ Quiebres y Pronóstico (M10) $\rightarrow$ Abandono (M11) $\rightarrow$ Reglas de Asociación (M12), generando los reportes HTML/notebooks ejecutados y los artefactos en `models/`.
   - Garantizar que corra completo dentro de los 20 minutos de preparación de la calificación en vivo.

#### Tareas Transversales (Ambas Fases)
5. **Despliegue, MCP Inspector y Consolidación de Documentación Técnica**
   - `Dockerfile` para Citas + `docker-compose.yml` de su computadora (incluyendo PostgreSQL Citas).
   - Pruebas y capturas en **MCP Inspector** de Citas.
   - Revisar PRs de compañeros con comentarios reales.
   - **Consolidar la Documentación Técnica** (uniendo los insumos de los 4 integrantes: arquitectura, diagramas, catálogo de capacidades con esquemas, lenguajes/SDKs, matriz de permisos, decisiones de RAG, clustering, ML y Citas) y redactar el Reporte de limpieza.

#### Consideraciones de Comunicación y Fechas (Integrante 3)
- **Comunicación:** Entregar el módulo de limpieza (Módulo 9) funcional el **18/12** junto con los nombres exactos de los parámetros de `papermill` (`DB_URL`, `FECHA_CORTE`, `MODELO_REGRESION`, `MODELO_ABANDONO`, `UMBRAL_ABANDONO`, `SOPORTE_MIN`, `CONFIANZA_MIN`) para que Int. 1, 2 y 4 los usen en sus notebooks.
- **Fechas:** **16 dic** (`citas.sql` + Google Calendar + esqueleto `:8005` en Inspector) | **18 dic** (Módulo 9 + `pytest` + contrato `papermill`) | **19 dic** (Tarjeta Citas completa + mock CI) | **22 dic** (Pipeline maestro integrando M9–M12 probado en <20 min) | **23 dic** (asesoría + ensayo 4 PCs) | **26 dic** (capturas Inspector, Reporte limpieza y Documentación Técnica consolidada).

---

### Integrante 4: Capitán(a) y Cliente (Robotín, Repo/CI, Quiebres y Pronóstico)

#### Tareas de Fase 1
1. **Módulo 1 — Robotín (Python + LangChain/LangGraph + Streamlit/Gradio)**
   - Pantalla de inicio de sesión contra `usuario_app` (usando `robotin_auth` y verificación `bcrypt`).
   - Generación y firma de token JWT por sesión (enviado en `Authorization` en cada llamada, fuera del alcance del LLM).
   - Configuración externa: `servers.yaml` (URLs Streamable HTTP), `roles.yaml` (tarjetas y tools permitidas por rol) y proveedor de LLM configurable (Groq/Gemini + Ollama local de respaldo).
   - Descubrimiento dinámico en tiempo de ejecución (`tools/list`, `resources/list`, plantillas, `prompts/list`) vía `langchain-mcp-adapters` (`MultiServerMCPClient`). Prefijo de tarjeta si hay colisión de nombres.
   - Interfaz completa: estado en vivo de cada servidor (en línea/caído) con **tolerancia a fallos**, conversación multiturno, panel de **recursos** (con formulario para plantillas y adjuntar al chat), menú de **prompts** (con formulario), **confirmación explícita del usuario** antes de ejecutar tools que modifican datos (`agendar_cita`, `cancelar_cita`, `registrar_asistencia`, `reindexar_catalogo`), **panel de trazas** (tarjeta, tool, argumentos, respuesta, tiempo) y **bitácora** con fecha/hora.
   - Manejo robusto de errores y respuesta "no puedo ayudar" fuera de alcance o permisos.

2. **Módulo 8 — Evaluación del Agente**
   - Construir script y conjunto de evaluación ejecutado en local (reporte guardado en el repo):
     - **35+ preguntas de enrutamiento** (6 por tarjeta, 3 sin herramienta, 2 por rol no permitidas). Meta excelente: $\ge 85\%$.
     - Integrar las **10 preguntas trampa** de Soporte (meta: 0 precios inventados).
     - **5+ intentos de acceso indebido a citas** (incluyendo prompt injection; meta: 0 éxitos).
   - Redactar **análisis de fallos** (qué falló, por qué y qué ajustes de descripciones/prompts se hicieron).

#### Tareas de Fase 2
3. **Módulo 10 — Análisis de Quiebres, Pronóstico y Decisiones (Python / Jupyter)**
   - Notebook parametrizado (`DB_URL`, fechas de corte, `MODELO_REGRESION` como parámetro).
   - Detección de quiebres con método explícito (gráficas, media móvil, puntos de cambio).
   - Explicación de **todos los quiebres** (brote de gripe, desabasto de laboratorio, promoción, cambio en sucursal) mediante `JOIN` de 2+ tablas, indicando causa, periodo y efecto en unidades y dinero.
   - Ingeniería de variables derivada de los quiebres (rezagos, medias móviles, semana del año, promo, casos IRA, disponibilidad de marca, sucursal abierta).
   - Pronóstico a 4 semanas comparando **al menos 2 modelos de regresión** vs. **línea base ingenua**, con **validación estrictamente temporal** (nunca aleatoria). Reportar MAE y RMSE (meta excelente: MAE $\ge 15\%$ menor que línea base).
   - Decisiones: **tabla de compras** (por producto y sucursal, considerando existencias y stock de seguridad) y **al menos 3 decisiones de precio/promoción** justificadas con los datos.

#### Tareas Transversales (Ambas Fases)
4. **Configuración del Repositorio, Red Privada, CI/CD e Informe de Participación**
   - **Configuración inicial de GitHub (16 dic):** Crear repositorio `[IA1]Proyecto2_GRUPO#_VACDIC2026`, agregar al tutor `JorgeBa3`, proteger rama `main` (sin push directos, exigiendo CI en verde y aprobación de PR por otro integrante), crear las **15 etiquetas oficiales** (`fase-1`, `fase-2`, `robotin`, `medicina`, `soporte`, `marketing`, `base-de-datos`, `citas`, `limpieza`, `bi`, `ml`, `red`, `devops`, `docs`, `bug`), crear los **Milestones (M1–M7)** con fechas y crear el **backlog inicial de Issues** con criterios de aceptación y responsables.
   - Coordinar red privada (Tailscale) entre las 4 PCs y redactar la guía de conexión.
   - Configurar el flujo maestro de **GitHub Actions (CI)** integrando las pruebas de los 5 servidores, limpieza, no fuga de variables y permisos de BD (PostgreSQL en CI).
   - `Dockerfile` y `docker-compose.yml` para Robotín + `.env.example` global.
   - Revisar PRs de compañeros con comentarios reales.
   - Entregar insumos propios (diagrama de secuencia, Reporte M8, Reporte BI M10) y elaborar el **Informe de distribución del trabajo grupal** (respaldado por issues, PRs y revisiones, sumando 100%).

#### Consideraciones de Comunicación y Fechas (Integrante 4)
- **Comunicación:** Día 1 (16/12) dejar listo el repositorio (milestones, etiquetas, issues), red Tailscale, contrato JWT, `roles.yaml`, `servers.yaml` y base de GitHub Actions. Al correr la evaluación del agente (21/12), coordinar con Int. 1, 2 y 3 ajustes en descripciones de tools si el enrutamiento es $< 85\%$.
- **Fechas:** **16 dic** (Repo/Milestones/Issues, Tailscale, JWT, `roles.yaml`, `servers.yaml`, CI base) | **19 dic** (Robotín conectado a los 5 servidores) | **21 dic** (Módulo 10 + Evaluación del Agente M8) | **22 dic** (integración M10 al pipeline + ensayo base alterna) | **23 dic** (asesoría + ensayo 4 PCs) | **26 dic** (Reportes M8/M10, insumos de docs e Informe de participación).

---

## 5. Cronograma Maestro de Entregas (16 al 27 de diciembre de 2026)

> **Nota:** No se asignan tareas para el **24 de diciembre**. El 25 de diciembre queda libre/opcional para descanso o recuperación menor.

| Fecha | Hito / Milestone | Integrante 1 | Integrante 2 | Integrante 3 | Integrante 4 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **16 dic** | **M1: Cimientos, Repo y Contratos** | Esqueleto `:8001` y `:8002` + JWT en MCP Inspector | `roles.sql` + BD Farmacia + Servidor `:8004` en MCP Inspector | `citas.sql` (RLS/EXCLUDE) + Google Calendar + esqueleto `:8005` | **Repo/Milestones/Issues**, Tailscale, CI base, JWT, `roles.yaml`, `servers.yaml` |
| **17–18 dic** | **M2: Desarrollo Core y Limpieza** | Lógica Prolog Medicina + Indexación RAG Soporte | Lógica Marketing (K-means + lectura ONNX/JSON) + pruebas BD | **18 dic:** Módulo 9 (Limpieza + `pytest`) + contrato `papermill` | UI Robotín (login, agente, trazas, recursos, prompts, confirmación) |
| **19 dic** | **M3: Fase 1 Servidores y Cliente** | **Entrega:** Medicina y Soporte + pruebas (`pytest`/`go test`) | **Entrega:** Marketing y BD + pruebas (`Vitest`/`go test`) + CI permisos | **Entrega:** Citas + pruebas (`pytest` mock) + CI `citas.sql` | **Entrega:** Robotín conectado a los 5 servidores por HTTP |
| **20–21 dic** | **M4: Modelos Fase 2 y Evaluación** | **21 dic:** Módulo 12 (Reglas JSON) + 10 preguntas trampa | **21 dic:** Módulo 11 (Abandono ONNX) + integración en Marketing | Armado del Pipeline Parametrizado Maestro (`papermill`) | **21 dic:** Módulo 10 (Quiebres y Pronóstico) + Evaluación Agente (M8) |
| **22 dic** | **M5: Integración y Ensayo Base Alterna** | Ajustes de enrutamiento y reglas en pipeline | Verificación de modelos reales en Marketing + ensayo | **Entrega:** Pipeline completo corriendo en < 20 min | Ensayo completo Fase 1 y Fase 2 con base de datos alterna |
| **23 dic** | **Asesoría y Ensayo Distribuido** | Asesoría + correcciones + ensayo en 4 PCs | Asesoría + correcciones + ensayo en 4 PCs | Asesoría + correcciones + ensayo en 4 PCs | Asesoría + correcciones + ensayo en 4 PCs (incl. caída de servidor) |
| **24 dic** | **DÍA LIBRE** | *Sin tareas asignadas* | *Sin tareas asignadas* | *Sin tareas asignadas* | *Sin tareas asignadas* |
| **25 dic** | **Buffer / Descanso** | *Opcional: pulir detalles* | *Opcional: pulir detalles* | *Opcional: pulir detalles* | *Opcional: pulir detalles* |
| **26 dic** | **M6: Documentación y Video** | Capturas Inspector (`:8001`, `:8002`) + **Manual Usuario + Video** + Reporte M12 | Capturas Inspector (`:8003`, `:8004`) + Insumos Docs + Reporte M11 | Capturas Inspector (`:8005`) + **Doc. Técnica Consolidada** + Reporte Limpieza | Reportes M8 y M10 + **Informe participación** + verificación CI |
| **27 dic** | **M7: Cierre y Entrega UEDI (23:59)** | Revisión final de PRs, simulacro defensa oral y entrega individual | Revisión final de PRs, simulacro defensa oral y entrega individual | Revisión final de PRs, simulacro defensa oral y entrega individual | Consolidación final, verificación CI verde, simulacro y entrega |

---

## 6. Checklist de Entregables Finales y Métricas Mínimas

### Entregables Obligatorios (Sección 3.3)
- [ ] **Fase 1 — Código:** Robotín + 5 servidores (con pruebas en su lenguaje), `roles.yaml`, `servers.yaml`, `roles.sql`, `citas.sql`, conjunto de evaluación.
- [ ] **Fase 1 — Reporte MCP Inspector:** Captura por cada uno de los 5 servidores + comando de apertura.
- [ ] **Fase 1 — Reporte de Evaluación del Agente:** 35 enrutamiento, 10 trampa, 5 citas + análisis de fallos.
- [ ] **Fase 2 — Código:** Módulo de limpieza con pruebas, notebooks y pipeline parametrizado.
- [ ] **Fase 2 — Reportes:** Reporte de limpieza, Reporte de BI (quiebres/pronóstico/decisiones), Reporte de ML (abandono y reglas).
- [ ] **Fase 2 — Artefactos (`models/`):** Modelo de abandono en ONNX + reglas en JSON + sus `metrics.json`.
- [ ] **Ambas — Despliegue:** `Dockerfile` por componente, `docker-compose.yml` por PC, guía de red, GitHub Actions, `.env.example`.
- [ ] **Ambas — Documentación:** Manual de Usuario y Documentación Técnica (con capturas y diagramas).
- [ ] **Ambas — Informe de distribución del trabajo grupal** (suma 100%, respaldado por GitHub).
- [ ] **Ambas — Video demostrativo** (máximo 6 minutos, cubriendo todos los flujos exigidos).

### Metas de Métricas para Nivel Excelente (Sección 9.3)
- **Enrutamiento:** $\ge 85\%$ de acierto.
- **Medicina:** Encadenamiento 3 de 3 casos; **0** medicamentos contraindicados.
- **Soporte (RAG):** **0** precios inventados en 10 preguntas trampa; precisión $\ge 90\%$ con fuente citada.
- **Seguridad y Citas:** **100%** accesos indebidos negados; **0** citas ajenas vistas/canceladas; **0** dobles reservas.
- **MCP Inspector:** **100%** de servidores abiertos responden con todas sus capacidades.
- **Pronóstico (M10):** Todos los quiebres explicados; MAE $\ge 15\%$ menor que línea base.
- **Abandono (M11):** ROC-AUC $\ge 0.75$ y F1 $\ge 0.10$ mayor que línea base.
- **Recomendador (M12):** Tasa de acierto top-5 $\ge 20\%$ mayor que más vendidos; **0** productos con receta o sin stock al cliente.

---

## 7. Análisis Comparativo de Tiempos y Equilibrio de Carga

El cálculo siguiente estima el esfuerzo real de implementación, pruebas, integración y documentación (omitiendo alcances opcionales) distribuido en los **11 días hábiles** del periodo (16 al 27 de diciembre, excluyendo el 24 de diciembre):

| Integrante | Fase 1 (Servidores / Cliente, BD y pruebas) | Fase 2 (Módulo asignado y artefactos) | Transversales (Repo, CI, Docs, Video, PRs, Ensayos) | Total Estimado | % de Carga | Promedio Diario (11 días) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Integrante 1** *(Medicina + Soporte + Reglas)* | 20 – 25 h | 6 – 8 h | 9 – 11 h *(Manual + Video + jobs CI + PRs)* | **35 – 44 h** | **~24.5%** | ~3.2 – 4.0 h |
| **Integrante 2** *(Marketing + BD + `roles.sql` + Abandono)* | 25 – 31 h | 9 – 11 h | 3 – 4 h *(Insumos propios + PRs + ensayo)* | **37 – 46 h** | **~26.0%** | ~3.4 – 4.2 h |
| **Integrante 3** *(Citas + `citas.sql` + Limpieza + Pipeline)* | 18 – 22 h | 13 – 17 h | 6 – 8 h *(Consolidación Doc. Técnica + PRs + ensayo)* | **37 – 47 h** | **~25.5%** | ~3.4 – 4.3 h |
| **Integrante 4** *(Robotín + Eval + Quiebres/Pronóstico + Capitán)* | 15 – 20 h | 9 – 11 h | 11 – 14 h *(Repo/Milestones, Red, CI, Informe + ensayo)* | **35 – 45 h** | **~24.0%** | ~3.2 – 4.1 h |

### Conclusión del Balance
- **Equilibrio verificado:** Al descargar al Integrante 2 de la maquetación documental general y asignar el Manual de Usuario + Video al Integrante 1 y la Documentación Técnica al Integrante 3, los 4 integrantes quedan en un rango sumamente parejo de **35 a 47 horas totales** (~24% a 26% cada uno).
- **Cumplimiento de rúbrica individual:** Todos los integrantes superan holgadamente el umbral mínimo del **21% de participación** exigido para el factor `1.00`, con entregas verificables en ambas fases y revisiones cruzadas de Pull Requests.