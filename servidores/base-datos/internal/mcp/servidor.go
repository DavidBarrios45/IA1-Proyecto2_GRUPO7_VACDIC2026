package mcpserver

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/url"
	"strings"

	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/auth"
	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/db"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const prefijoVista = "bd://vistas/"

var anotacionSoloLectura = &mcp.ToolAnnotations{
	ReadOnlyHint:  true,
	OpenWorldHint: boolPtr(false),
}

type vacioEntrada struct{}

type entradaDescribirVista struct {
	Nombre string `json:"nombre" jsonschema:"nombre de la vista o tabla visible para el rol (por ejemplo v_catalogo_publico)"`
}

type entradaConsultar struct {
	SQL    string `json:"sql" jsonschema:"sentencia SELECT única en dialecto PostgreSQL"`
	Limite int    `json:"limite,omitempty" jsonschema:"número máximo de filas a devolver (por defecto 100, máximo 500)"`
}

type entradaExplicar struct {
	SQL string `json:"sql" jsonschema:"sentencia SELECT única cuyo plan de ejecución se desea inspeccionar (sin ANALYZE)"`
}

type salidaListarVistas struct {
	Rol    string         `json:"rol"`
	Vistas []db.VistaInfo `json:"vistas"`
	Total  int            `json:"total"`
}

// CrearHandler construye el servidor MCP de Base de datos protegido con JWT HS256
// y expuesto por Streamable HTTP en /mcp, eligiendo el catálogo de tools según el rol.
func CrearHandler(validador *auth.Validador, consultor db.Consultor) http.Handler {
	if consultor == nil {
		panic("consultor no puede ser nil")
	}

	servidorBase := crearServidorRol(consultor, false)
	servidorGerente := crearServidorRol(consultor, true)

	handler := mcp.NewStreamableHTTPHandler(
		func(r *http.Request) *mcp.Server {
			identidad, ok := auth.IdentidadDesdeContexto(r.Context())
			if ok && identidad.Rol == "gerente" {
				return servidorGerente
			}
			return servidorBase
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

func crearServidorRol(consultor db.Consultor, incluirGerente bool) *mcp.Server {
	server := mcp.NewServer(
		&mcp.Implementation{
			Name:    "Base de datos",
			Version: "1.0.0",
		},
		nil,
	)

	registrarTools(server, consultor, incluirGerente)
	registrarResources(server, consultor)
	registrarPrompts(server)

	return server
}

func registrarTools(server *mcp.Server, consultor db.Consultor, incluirGerente bool) {
	mcp.AddTool(
		server,
		&mcp.Tool{
			Name:        "listar_vistas",
			Title:       "Listar vistas disponibles",
			Description: "Enumera los nombres de todas las vistas y tablas del esquema farmacia que el rol del usuario autenticado puede consultar en PostgreSQL (sin argumentos). Úsala cuando pregunten qué vistas o tablas existen o se pueden consultar; no muestra columnas.",
			Annotations: anotacionSoloLectura,
		},
		func(ctx context.Context, _ *mcp.CallToolRequest, _ vacioEntrada) (*mcp.CallToolResult, salidaListarVistas, error) {
			identidad, ok := auth.IdentidadDesdeContexto(ctx)
			if !ok {
				return nil, salidaListarVistas{}, errors.New("identidad no presente en el contexto")
			}
			vistas, err := consultor.ListarVistas(ctx, identidad.Rol)
			if err != nil {
				return nil, salidaListarVistas{}, err
			}
			return nil, salidaListarVistas{
				Rol:    identidad.Rol,
				Vistas: vistas,
				Total:  len(vistas),
			}, nil
		},
	)

	mcp.AddTool(
		server,
		&mcp.Tool{
			Name:        "describir_vista",
			Title:       "Describir vista o tabla",
			Description: "Devuelve las columnas, tipos de dato, descripciones y una consulta de ejemplo de UNA sola vista o tabla específica cuyo nombre ya se conoce (por ejemplo v_catalogo_publico). No la uses para listar todas las vistas disponibles; para eso usa listar_vistas.",
			Annotations: anotacionSoloLectura,
		},
		func(ctx context.Context, _ *mcp.CallToolRequest, in entradaDescribirVista) (*mcp.CallToolResult, db.DescripcionVista, error) {
			identidad, ok := auth.IdentidadDesdeContexto(ctx)
			if !ok {
				return nil, db.DescripcionVista{}, errors.New("identidad no presente en el contexto")
			}
			desc, err := consultor.DescribirVista(ctx, identidad.Rol, in.Nombre)
			if err != nil {
				return nil, db.DescripcionVista{}, err
			}
			return nil, desc, nil
		},
	)

	mcp.AddTool(
		server,
		&mcp.Tool{
			Name:        "consultar",
			Title:       "Ejecutar consulta SELECT",
			Description: "Ejecuta una única sentencia SELECT sobre la base de la farmacia en una transacción de solo lectura (límite máximo 500 filas, timeout 5 segundos) con el usuario de BD del rol.",
			Annotations: anotacionSoloLectura,
		},
		func(ctx context.Context, _ *mcp.CallToolRequest, in entradaConsultar) (*mcp.CallToolResult, db.ResultadoConsulta, error) {
			identidad, ok := auth.IdentidadDesdeContexto(ctx)
			if !ok {
				return nil, db.ResultadoConsulta{}, errors.New("identidad no presente en el contexto")
			}
			res, err := consultor.Consultar(ctx, identidad.Rol, in.SQL, in.Limite)
			if err != nil {
				return nil, db.ResultadoConsulta{}, err
			}
			return nil, res, nil
		},
	)

	if incluirGerente {
		mcp.AddTool(
			server,
			&mcp.Tool{
				Name:        "explicar_consulta",
				Title:       "Explicar plan de consulta",
				Description: "Muestra el plan de ejecución estimado por PostgreSQL (EXPLAIN sin ANALYZE) para una consulta SELECT. Solo disponible para el rol gerente.",
				Annotations: anotacionSoloLectura,
			},
			func(ctx context.Context, _ *mcp.CallToolRequest, in entradaExplicar) (*mcp.CallToolResult, db.ResultadoPlan, error) {
				identidad, ok := auth.IdentidadDesdeContexto(ctx)
				if !ok {
					return nil, db.ResultadoPlan{}, errors.New("identidad no presente en el contexto")
				}
				if identidad.Rol != "gerente" {
					return nil, db.ResultadoPlan{}, errors.New("herramienta disponible únicamente para el rol gerente")
				}
				plan, err := consultor.ExplicarConsulta(ctx, identidad.Rol, in.SQL)
				if err != nil {
					return nil, db.ResultadoPlan{}, err
				}
				return nil, plan, nil
			},
		)
	}
}

func registrarResources(server *mcp.Server, consultor db.Consultor) {
	server.AddResource(
		&mcp.Resource{
			Name:        "vistas",
			URI:         "bd://vistas",
			Title:       "Vistas disponibles por rol",
			Description: "Lista de las vistas y tablas visibles para el rol actual con una línea de descripción cada una.",
			MIMEType:    "application/json",
		},
		func(ctx context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
			identidad, ok := auth.IdentidadDesdeContexto(ctx)
			if !ok {
				return nil, errors.New("identidad no presente en el contexto")
			}
			vistas, err := consultor.ListarVistas(ctx, identidad.Rol)
			if err != nil {
				return nil, err
			}
			datos, err := json.MarshalIndent(map[string]any{
				"rol":    identidad.Rol,
				"vistas": vistas,
			}, "", "  ")
			if err != nil {
				return nil, err
			}
			return jsonResource(req.Params.URI, datos), nil
		},
	)

	server.AddResourceTemplate(
		&mcp.ResourceTemplate{
			Name:        "vista_detalle",
			URITemplate: prefijoVista + "{nombre}",
			Title:       "Definición de vista",
			Description: "Esquema de una vista visible (columnas, tipos y ejemplo de consulta), por ejemplo bd://vistas/v_catalogo_publico.",
			MIMEType:    "application/json",
		},
		func(ctx context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
			identidad, ok := auth.IdentidadDesdeContexto(ctx)
			if !ok {
				return nil, errors.New("identidad no presente en el contexto")
			}
			bruto := strings.TrimPrefix(req.Params.URI, prefijoVista)
			nombre, err := url.PathUnescape(bruto)
			if err != nil {
				nombre = bruto
			}
			desc, err := consultor.DescribirVista(ctx, identidad.Rol, nombre)
			if err != nil {
				return nil, err
			}
			datos, err := json.MarshalIndent(desc, "", "  ")
			if err != nil {
				return nil, err
			}
			return jsonResource(req.Params.URI, datos), nil
		},
	)
}

func registrarPrompts(server *mcp.Server) {
	server.AddPrompt(
		&mcp.Prompt{
			Name:        "pregunta_a_sql",
			Title:       "Pregunta a SQL en solo lectura",
			Description: "Guía para traducir una pregunta del usuario a una consulta SELECT segura revisando antes las vistas y columnas disponibles.",
			Arguments: []*mcp.PromptArgument{
				{
					Name:        "pregunta",
					Description: "pregunta en lenguaje natural que se desea responder consultando la base de datos",
					Required:    true,
				},
			},
		},
		func(_ context.Context, req *mcp.GetPromptRequest) (*mcp.GetPromptResult, error) {
			pregunta := strings.TrimSpace(req.Params.Arguments["pregunta"])
			if pregunta == "" {
				pregunta = "(sin pregunta especificada)"
			}
			texto := fmt.Sprintf(
				"Responde la siguiente pregunta consultando únicamente lo que tu rol tiene permitido leer en la base de datos de la farmacia. "+
					"Sigue estrictamente estos pasos:\n"+
					"1. Llama primero a `listar_vistas` y luego a `describir_vista` sobre la vista relevante para confirmar los nombres exactos de tablas y columnas.\n"+
					"2. Construye una única consulta `SELECT` usando solo columnas que existan (nunca inventes columnas ni vistas) y ejecútala con `consultar`.\n"+
					"3. Si PostgreSQL deniega el acceso o la vista no existe para el rol actual, informa que no tienes permiso o información sin intentar eludir los permisos.\n"+
					"4. Muestra en tu respuesta el SQL exacto que ejecutaste junto con el resultado obtenido.\n\n"+
					"Pregunta del usuario: %s",
				pregunta,
			)
			return &mcp.GetPromptResult{
				Messages: []*mcp.PromptMessage{{
					Role:    "user",
					Content: &mcp.TextContent{Text: texto},
				}},
			}, nil
		},
	)
}

func jsonResource(uri string, datos []byte) *mcp.ReadResourceResult {
	return &mcp.ReadResourceResult{
		Contents: []*mcp.ResourceContents{{
			URI:      uri,
			MIMEType: "application/json",
			Text:     string(datos),
		}},
	}
}

func boolPtr(v bool) *bool {
	return &v
}
