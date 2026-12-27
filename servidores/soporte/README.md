# Servidor 2 · Soporte al cliente (RAG)

| | |
|---|---|
| Responsable | Nicole (Integrante 1) |
| Stack | Go, SDK oficial MCP para Go, embeddings con Ollama, índice vectorial local (`chromem-go`) |
| Puerto | `:8002/mcp` (Streamable HTTP) |
| Roles | cliente, farmacéutico, gerente |
| Pruebas | `go test` con cliente MCP real (incluye rechazo de token inválido → 401) |

- No se conecta a ninguna base de datos.
- Documentos y catálogo: `datos/soporte/` (en calificación llegan nuevos → `reindexar_catalogo`).
- Capacidades: 4 tools, 3 resources, 2 prompts (ver enunciado, módulo 3).
- Las 10 preguntas trampa viven en `robotin/evaluacion/`.

## Estructura

```
cmd/soporte/            main.go: arranca el servidor en :8002/mcp
cmd/reindexar/          comando de línea para reconstruir el índice
internal/autenticacion/ middleware que valida el JWT (401/403) y publica la identidad
internal/indice/        motor RAG: fragmentación, embeddings y búsqueda
internal/servidor/      arma el servidor MCP y registra las capacidades
  servidor.go             CrearApp/DesdeEntorno (transporte y cableado del motor)
  motor.go                interfaz Motor (inyectable) y su implementación real
  herramientas.go         las 4 tools
  recursos.go             los 3 resources
  prompts.go              los 2 prompts
```

## Estado

- **Esqueleto (T1.9):** servidor MCP en Go por Streamable HTTP con autenticación JWT
  (contrato en `docs/tecnica/contrato-jwt.md`).
- **Indexación RAG (T2.2, #16):** motor que fragmenta `datos/soporte/`, calcula
  embeddings con Ollama y los guarda en un índice vectorial local (`chromem-go`),
  con un comando para reindexar. Vive en `internal/indice/` y `cmd/reindexar/`.
- **Tools, resources y prompts (T3.4, #28):** las 4 tools, los 3 resources y los 2
  prompts del enunciado (módulo 3) que consultan este índice. Ver abajo.
- **Pruebas y CI (T3.5, #29):** `go test` con cliente MCP real (sin LLM), incluidos los
  rechazos `401`/`403`. El motor RAG se inyecta como un doble (`motorFalso`), así que las
  4 tools, los 3 resources y los 2 prompts se ejercitan por un cliente MCP real **sin
  Ollama ni índice en disco**; por eso esas pruebas también corren en el runner de CI.

## Capacidades MCP (tools, resources, prompts)

Todas las respuestas **citan su fuente** (documento y fila o sección) y aplican el
**umbral de similitud**: si nada lo supera, responden «no lo sé» (`encontrado = falso`)
en vez de inventar.

**Tools (4):**

| Tool | Qué hace | Notas |
|---|---|---|
| `buscar_producto(consulta, k=5)` | Busca productos del catálogo por significado. | Solo lectura; devuelve cada coincidencia con su fuente y similitud. |
| `consultar_precio(producto, presentacion?)` | Precio **exacto** de un producto (y presentación). | Lee el catálogo fila por fila; nunca aproxima. Si no existe → `encontrado = falso`. |
| `consultar_politica(pregunta, k=3)` | Responde sobre políticas (devoluciones, horarios, pagos, recetas, entregas, lealtad). | Solo lectura; cita documento y sección. |
| `reindexar_catalogo(ruta?)` | Reconstruye el índice. | **Modifica datos: solo el rol gerente.** El rol sale del JWT, no del modelo. También por CLI (`cmd/reindexar`). |

**Resources (3):**

| Resource | Contenido |
|---|---|
| `soporte://indice` | Estado del índice (fecha, documentos, fragmentos, modelo, tamaño, umbral). |
| `soporte://documentos` | Lista de los documentos fuente con su tipo. |
| `soporte://documentos/{id}` | Contenido completo de un documento (id = nombre de archivo). |

**Prompts (2):**

| Prompt | Argumentos |
|---|---|
| `atencion_cliente` | `pregunta` — guía para responder citando fuente y sin inventar. |
| `comparar_productos` | `producto_a`, `producto_b` — guía para compararlos con sus precios exactos. |

La identidad (rol) de cada llamada la publica el middleware de autenticación en el
contexto de la petición; `reindexar_catalogo` la lee de ahí para su control de acceso.
El motor RAG se inyecta a través de la interfaz `Motor` (ver `internal/servidor/motor.go`),
de modo que las pruebas usan un doble determinista sin Ollama.

## Motor RAG (indexación)

El paquete `internal/indice` construye un índice vectorial local a partir de los
documentos del tutor en `datos/soporte/`:

- **Fragmentación con fuente.** El `catalogo.csv` se parte **una fila por fragmento**
  (fuente: `catalogo.csv, fila N`, con cada columna en los metadatos); las políticas
  `.md` se parten **por sección** según sus encabezados (fuente: `archivo.md, sección «…»`).
  Así toda respuesta del RAG puede citar documento y fila o sección.
- **Embeddings con Ollama.** Por defecto `nomic-embed-text`. Se usan sus prefijos de
  tarea (`search_document:` al indexar, `search_query:` al consultar), que mejoran
  mucho la separación entre lo relevante y lo irrelevante.
- **Índice en archivos.** `chromem-go` persiste cada fragmento como `.gob` en la carpeta
  del índice, más un `estado.json` (fecha, documentos, fragmentos, modelo, tamaño y umbral).
- **Cero datos quemados.** Nada del catálogo está en el código: en la calificación llega
  uno nuevo y basta reindexar.

### Decisiones (justificación)

| Parámetro | Valor por defecto | Por qué |
|---|---|---|
| Tamaño de fragmento | `800` caracteres | Las políticas son cortas; una sección cabe en un fragmento enfocado y preciso. |
| Umbral de similitud | `0.65` | Calibrado con `nomic-embed-text`: los aciertos quedan en ≥0.66 y las preguntas trampa en ≤0.63. |
| Prefijos de tarea | `search_document:` / `search_query:` | Es la forma documentada de usar `nomic-embed-text`; sin ellos las similitudes se juntan. |
| Coincidencia por palabras (solo políticas) | similitud ≥ `0.5` y todas las palabras importantes en el texto | Las preguntas cortas («¿Aceptan tarjeta?», «¿A qué hora abren?») quedan bajo `0.65` aunque el documento las responda, y bajar el umbral dejaría pasar preguntas trampa. |

### Configuración (variables de entorno)

Todo es configurable sin tocar código (los flags del comando tienen prioridad):

| Variable | Flag | Por defecto |
|---|---|---|
| `SOPORTE_DATOS` | `--datos` | `datos/soporte` |
| `SOPORTE_INDICE` | `--indice` | `.indice/soporte` |
| `SOPORTE_MODELO_EMBEDDINGS` | `--modelo` | `nomic-embed-text` |
| `SOPORTE_OLLAMA_URL` | `--url` | `http://localhost:11434/api` |
| `SOPORTE_TAMANO_FRAGMENTO` | `--tamano` | `800` |
| `SOPORTE_UMBRAL_SIMILITUD` | `--umbral` | `0.65` |
| `SOPORTE_PREFIJO_DOCUMENTO` | — | `search_document: ` |
| `SOPORTE_PREFIJO_CONSULTA` | — | `search_query: ` |

### Reindexar (con un comando)

Requiere Ollama corriendo con el modelo descargado (`ollama pull nomic-embed-text`).
Desde la raíz del repositorio (con `-C` el programa corre dentro de
`servidores/soporte`, así que la ruta de datos es relativa a esa carpeta):

```bash
go -C servidores/soporte run ./cmd/reindexar --datos ../../datos/soporte

# En la calificación llega un catálogo nuevo: se apunta a su carpeta y listo.
go -C servidores/soporte run ./cmd/reindexar --datos /ruta/al/catalogo-nuevo
```

El índice queda en `servidores/soporte/.indice/soporte` (ignorado por git).

## Cómo correrlo en local

Requiere Go 1.25 o superior.

```bash
# Secreto compartido del grupo (mínimo 32 caracteres; nunca al repo)
#   Bash:        export JWT_SECRET="<secreto del .env>"
#   PowerShell:  $env:JWT_SECRET = "<secreto del .env>"

cd servidores/soporte
go run ./cmd/soporte        # levanta :8002/mcp
```

## Cómo probarlo

```bash
cd servidores/soporte
go vet ./...
go test ./...               # 401/403, conexión MCP real, reindexar solo gerente e indexación RAG
# Las pruebas del índice usan un embebedor falso determinista: no necesitan Ollama (ni el CI).

# Token válido para MCP Inspector (cualquiera de los tres roles)
python ../../scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15
```

### Probar a mano en MCP Inspector

1. **Reindexa** (una vez, requiere Ollama): ver «Reindexar» arriba.
2. **Levanta el servidor** con el `JWT_SECRET` del grupo (ver «Cómo correrlo»); deja la
   terminal abierta.
3. **Genera un token** con **el mismo** `JWT_SECRET`:
   ```bash
   python scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15
   ```
4. Abre el Inspector (`npx @modelcontextprotocol/inspector`) y agrega el servidor:
   - **Transport:** `Streamable HTTP` · **URL:** `http://localhost:8002/mcp`.
   - En **Settings → Custom Headers**, añade **Name** `Authorization`, **Value**
     `Bearer <token>` (el token `eyJ...`, **no** el secreto). Reconecta (apaga y
     enciende el switch). Debe quedar **Connected**.
5. Prueba: `consultar_politica` (cita la fuente), `consultar_precio` (precio exacto o
   «no lo sé»), `buscar_producto`, y `reindexar_catalogo` con rol cliente (da error:
   solo gerente). Resources `soporte://indice`, `soporte://documentos`,
   `soporte://documentos/02_devoluciones.md`. Prompts `atencion_cliente` y `comparar_productos`.

**Errores frecuentes:**

| Síntoma en el Inspector | Causa | Solución |
|---|---|---|
| `Dynamic Client Registration rejected (HTTP 404)` (llamadas a `/register` y `/.well-known/oauth-*`) | El servidor respondió `401` y el Inspector intentó OAuth. El `401` es porque el token **no es válido para el servidor** (secreto distinto, o pusiste el secreto en vez del token). | Pon en el header el **token** `eyJ...` (no el secreto) y arranca el servidor con **el mismo** `JWT_SECRET` con que firmaste el token. |
| `Failed to fetch` | El servidor **no responde** en `:8002` (caído o no relanzado). | Relanza `go run ./cmd/soporte`; comprueba con `curl.exe -i -X POST http://localhost:8002/mcp` (debe dar `401 token_ausente`). |
| `token_expirado` | El token caducó (~1 h). | Genera uno nuevo y actualiza el header. |

> El **secreto** (`JWT_SECRET`) solo se usa para arrancar el servidor y firmar tokens;
> nunca viaja en una petición. El **token** (`eyJ...`) es lo que va en
> `Authorization: Bearer`. Deben haberse firmado y verificado con el mismo secreto.
>
> Sin token o con el token alterado el servidor responde `401`; un token de servicio recibe `403`.
