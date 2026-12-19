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
cmd/soporte/           main.go: arranca el servidor en :8002/mcp
internal/autenticacion/ middleware que valida el JWT (401/403) del contrato
internal/servidor/     arma el servidor MCP y registra las capacidades
```

## Estado

- **Esqueleto (T1.9):** servidor MCP en Go por Streamable HTTP con autenticación JWT
  (contrato en `docs/tecnica/contrato-jwt.md`) y la tool de prueba `estado_soporte`.
- **Indexación RAG (T2.2, #16):** motor que fragmenta `datos/soporte/`, calcula
  embeddings con Ollama y los guarda en un índice vectorial local (`chromem-go`),
  con un comando para reindexar. Vive en `internal/indice/` y `cmd/reindexar/`.
- **Pendiente (otros issues):** las 4 tools, los 3 resources y los 2 prompts del
  enunciado (módulo 3) que consultan este índice.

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
Desde la raíz del repositorio:

```bash
go -C servidores/soporte run ./cmd/reindexar --datos datos/soporte

# En la calificación llega un catálogo nuevo: se apunta a su carpeta y listo.
go -C servidores/soporte run ./cmd/reindexar --datos /ruta/al/catalogo-nuevo
```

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
go test ./...               # 401/403, conexión MCP real e indexación RAG
# Las pruebas del índice usan un embebedor falso determinista: no necesitan Ollama (ni el CI).

# Token válido para MCP Inspector (cualquiera de los tres roles)
python ../../scripts/generar_token.py --rol cliente --user-id 12 --cliente-id 15
```

En MCP Inspector: transporte **Streamable HTTP**, URL `http://localhost:8002/mcp`,
encabezado `Authorization: Bearer <token>`. Sin token o con el token alterado el
servidor responde `401`; un token de servicio recibe `403`.
