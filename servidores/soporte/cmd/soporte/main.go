// arranca el servidor MCP de Soporte en :8002/mcp por Streamable HTTP.
package main

import (
	"log"      // mensajes de arranque y errores fatales
	"net/http" // servidor HTTP

	"soporte/internal/servidor" // arma la app (MCP + autenticación)
)

func main() {
	// Construye la app desde las variables de entorno (JWT_SECRET, ORIGINS_PERMITIDOS).
	app, err := servidor.DesdeEntorno()
	if err != nil {
		log.Fatal(err) // sin secreto válido no se arranca
	}
	// Expone el endpoint MCP en la ruta /mcp (puerto fijo 8002).
	mux := http.NewServeMux()
	mux.Handle("/mcp", app)
	log.Println("Soporte MCP escuchando en :8002/mcp")
	// Prohibido stdio: solo Streamable HTTP.
	if err := http.ListenAndServe(":8002", mux); err != nil {
		log.Fatal(err)
	}
}
