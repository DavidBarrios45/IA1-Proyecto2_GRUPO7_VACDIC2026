// Package servidor arma el servidor MCP de Soporte sobre Streamable HTTP.
package servidor

import (
	"net/http" // handler HTTP
	"os"       // lectura de variables de entorno
	"strings"  // para separar la lista de orígenes

	"github.com/modelcontextprotocol/go-sdk/mcp" // SDK oficial de MCP para Go

	"soporte/internal/autenticacion" // nuestro middleware JWT
	"soporte/internal/indice"        // motor RAG (índice vectorial + catálogo)
)

// CrearApp construye el handler MCP de Soporte (tools, resources y prompts)
// detrás de la autenticación JWT, usando el motor RAG que se le inyecte.
// El motor es un parámetro para poder probar el servidor sin Ollama.
func CrearApp(secreto string, origenes map[string]bool, motor Motor) (http.Handler, error) {
	// Servidor MCP con nombre y versión.
	servidorMCP := mcp.NewServer(&mcp.Implementation{Name: "Soporte", Version: "1.0.0"}, nil)

	// Registra las capacidades: 4 tools, 3 resources y 2 prompts.
	registrarHerramientas(servidorMCP, motor)
	registrarRecursos(servidorMCP, motor)
	registrarPrompts(servidorMCP)

	// Transporte Streamable HTTP, sin estado y con respuesta JSON (como el resto del equipo).
	handler := mcp.NewStreamableHTTPHandler(func(*http.Request) *mcp.Server { return servidorMCP }, &mcp.StreamableHTTPOptions{
		Stateless:                  true, // una sesión temporal por petición
		JSONResponse:               true, // responde application/json, no event-stream
		DisableLocalhostProtection: true, // el Origin lo valida nuestro middleware
	})
	// Envuelve el handler MCP con la verificación del JWT.
	return autenticacion.Nuevo(handler, secreto, origenes)
}

// DesdeEntorno lee la configuración del entorno, abre el índice con embeddings de
// Ollama y arma la app. Es lo que usa el binario del servidor.
func DesdeEntorno() (http.Handler, error) {
	// ORIGINS_PERMITIDOS es una lista separada por comas; la convertimos en un conjunto.
	origenes := map[string]bool{}
	for _, o := range strings.Split(os.Getenv("ORIGINS_PERMITIDOS"), ",") {
		if o = strings.TrimSpace(o); o != "" {
			origenes[o] = true
		}
	}

	// Configuración del motor RAG (rutas, modelo, umbral) desde el entorno.
	cfg := indice.DesdeEntorno()
	base := indice.EmbebedorOllama(cfg.ModeloEmbeddings, cfg.URLOllama)
	idx, err := indice.Abrir(cfg, base)
	if err != nil {
		return nil, err
	}
	motor := NuevoMotor(idx, cfg)

	return CrearApp(os.Getenv("JWT_SECRET"), origenes, motor)
}
