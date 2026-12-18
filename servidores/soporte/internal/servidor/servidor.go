// Package servidor arma el servidor MCP de Soporte sobre Streamable HTTP.
package servidor

import (
	"context"  // contexto de cada llamada a tool
	"net/http" // handler HTTP
	"os"       // lectura de variables de entorno
	"strings"  // para separar la lista de orígenes

	"github.com/modelcontextprotocol/go-sdk/mcp" // SDK oficial de MCP para Go

	"soporte/internal/autenticacion" // nuestro middleware JWT
)

// sinArgumentos es la entrada de una tool que no recibe parámetros.
type sinArgumentos struct{}

// estadoSoporte es la tool de prueba: confirma que el servidor responde autenticado.
func estadoSoporte(_ context.Context, _ *mcp.CallToolRequest, _ sinArgumentos) (*mcp.CallToolResult, any, error) {
	return &mcp.CallToolResult{
		Content: []mcp.Content{&mcp.TextContent{Text: "Soporte disponible"}},
	}, nil, nil
}

// CrearApp construye el handler MCP de Soporte detrás de la autenticación JWT.
func CrearApp(secreto string, origenes map[string]bool) (http.Handler, error) {
	// Servidor MCP con nombre y versión.
	servidorMCP := mcp.NewServer(&mcp.Implementation{Name: "Soporte", Version: "0.1.0"}, nil)
	// Registra la tool de prueba (las 4 tools reales de RAG van en otro issue).
	mcp.AddTool(servidorMCP, &mcp.Tool{
		Name:        "estado_soporte",
		Description: "Verifica que el servidor de Soporte responde a una conexión autenticada.",
	}, estadoSoporte)
	// Transporte Streamable HTTP, sin estado y con respuesta JSON (como el resto del equipo).
	handler := mcp.NewStreamableHTTPHandler(func(*http.Request) *mcp.Server { return servidorMCP }, &mcp.StreamableHTTPOptions{
		Stateless:                  true, // una sesión temporal por petición
		JSONResponse:               true, // responde application/json, no event-stream
		DisableLocalhostProtection: true, // el Origin lo valida nuestro middleware
	})
	// Envuelve el handler MCP con la verificación del JWT.
	return autenticacion.Nuevo(handler, secreto, origenes)
}

// DesdeEntorno lee la configuración del entorno y arma la app.
func DesdeEntorno() (http.Handler, error) {
	// ORIGINS_PERMITIDOS es una lista separada por comas; la convertimos en un conjunto.
	origenes := map[string]bool{}
	for _, o := range strings.Split(os.Getenv("ORIGINS_PERMITIDOS"), ",") {
		if o = strings.TrimSpace(o); o != "" {
			origenes[o] = true
		}
	}
	return CrearApp(os.Getenv("JWT_SECRET"), origenes)
}
