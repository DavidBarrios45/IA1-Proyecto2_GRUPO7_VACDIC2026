package mcpserver

import (
	"context"
	"fmt"
	"net/http"

	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/auth"
	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/db"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

type estadoEntrada struct{}

type estadoSalida struct {
	Estado    string `json:"estado"`
	Rol       string `json:"rol"`
	UsuarioBD string `json:"usuario_bd,omitempty"`
}

// CrearHandler construye el servidor MCP de Base de datos protegido con JWT HS256
// y expuesto por Streamable HTTP. Si pools es nil, responde en modo esqueleto sin BD.
func CrearHandler(validador *auth.Validador, pools *db.GestorPools) http.Handler {
	server := mcp.NewServer(
		&mcp.Implementation{
			Name:    "Base de datos",
			Version: "0.1.0",
		},
		nil,
	)

	mcp.AddTool(
		server,
		&mcp.Tool{
			Name:        "estado_bd",
			Description: "Verifica que el servidor MCP de Base de datos responde autenticado y abre el pool del rol correspondiente.",
			Annotations: &mcp.ToolAnnotations{
				ReadOnlyHint: true,
			},
		},
		func(ctx context.Context, _ *mcp.CallToolRequest, _ estadoEntrada) (*mcp.CallToolResult, estadoSalida, error) {
			identidad, ok := auth.IdentidadDesdeContexto(ctx)
			if !ok {
				return nil, estadoSalida{}, fmt.Errorf("identidad no presente en el contexto")
			}
			salida := estadoSalida{
				Estado: "Base de datos disponible",
				Rol:    identidad.Rol,
			}
			if pools != nil {
				usuarioBD, err := pools.UsuarioActivo(ctx, identidad.Rol)
				if err != nil {
					return nil, estadoSalida{}, err
				}
				salida.UsuarioBD = usuarioBD
			}
			return nil, salida, nil
		},
	)

	handler := mcp.NewStreamableHTTPHandler(
		func(_ *http.Request) *mcp.Server {
			return server
		},
		&mcp.StreamableHTTPOptions{
			Stateless:                  true,
			JSONResponse:               true,
			DisableLocalhostProtection: true,
		},
	)

	mux := http.NewServeMux()
	mux.Handle("/mcp", validador.Middleware(handler))
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "application/json; charset=utf-8")
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte(`{"estado":"ok"}`))
	})
	return mux
}
