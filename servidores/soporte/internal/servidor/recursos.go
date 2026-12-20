package servidor

import (
	"context"       // contexto de cada lectura de resource
	"encoding/json" // los resources de índice y lista se sirven como JSON
	"fmt"           // errores con contexto
	"strings"       // para extraer el id de la plantilla de URI

	"github.com/modelcontextprotocol/go-sdk/mcp" // SDK oficial de MCP para Go
)

// prefijoDocumentos es el prefijo de la plantilla soporte://documentos/{id}.
const prefijoDocumentos = "soporte://documentos/"

// registrarRecursos registra los 3 resources de Soporte.
func registrarRecursos(s *mcp.Server, motor Motor) {
	// soporte://indice: estado del índice (fecha, documentos, fragmentos, modelo, umbral).
	s.AddResource(&mcp.Resource{
		Name:        "indice",
		URI:         "soporte://indice",
		Title:       "Estado del índice",
		Description: "Estado del índice vectorial: fecha de la última indexación, cuántos documentos y fragmentos contiene, el modelo de embeddings, el tamaño de fragmento y el umbral de similitud.",
		MIMEType:    "application/json",
	}, recursoIndice(motor))

	// soporte://documentos: lista de los archivos fuente indexados.
	s.AddResource(&mcp.Resource{
		Name:        "documentos",
		URI:         "soporte://documentos",
		Title:       "Documentos fuente",
		Description: "Lista de los documentos fuente (el catálogo y las políticas) con su tipo.",
		MIMEType:    "application/json",
	}, recursoDocumentos(motor))

	// soporte://documentos/{id}: contenido de un documento fuente.
	s.AddResourceTemplate(&mcp.ResourceTemplate{
		Name:        "documento",
		URITemplate: prefijoDocumentos + "{id}",
		Title:       "Documento fuente",
		Description: "Contenido completo de un documento fuente, identificado por su nombre de archivo (p. ej. soporte://documentos/02_devoluciones.md).",
	}, recursoDocumento(motor))
}

// recursoIndice sirve el estado del índice como JSON.
func recursoIndice(motor Motor) mcp.ResourceHandler {
	return func(_ context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
		estado, err := motor.Estado()
		var datos []byte
		if err != nil {
			// Aún no se ha reindexado (no existe estado.json): se informa sin fallar.
			datos, _ = json.MarshalIndent(map[string]any{"indexado": false}, "", "  ")
		} else {
			datos, _ = json.MarshalIndent(estado, "", "  ")
		}
		return jsonResource(req.Params.URI, datos), nil
	}
}

// recursoDocumentos sirve la lista de documentos fuente como JSON.
func recursoDocumentos(motor Motor) mcp.ResourceHandler {
	return func(_ context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
		docs, err := motor.Documentos()
		if err != nil {
			return nil, fmt.Errorf("no se pudieron listar los documentos: %w", err)
		}
		datos, _ := json.MarshalIndent(docs, "", "  ")
		return jsonResource(req.Params.URI, datos), nil
	}
}

// recursoDocumento sirve el contenido de un documento fuente según el id de la URI.
func recursoDocumento(motor Motor) mcp.ResourceHandler {
	return func(_ context.Context, req *mcp.ReadResourceRequest) (*mcp.ReadResourceResult, error) {
		id := strings.TrimPrefix(req.Params.URI, prefijoDocumentos)
		doc, ok, err := motor.Documento(id)
		if err != nil {
			return nil, fmt.Errorf("no se pudo leer el documento: %w", err)
		}
		if !ok {
			return nil, fmt.Errorf("no existe el documento %q", id)
		}
		return &mcp.ReadResourceResult{
			Contents: []*mcp.ResourceContents{{
				URI:      req.Params.URI,
				MIMEType: doc.MIME,
				Text:     doc.Contenido,
			}},
		}, nil
	}
}

// jsonResource arma un resultado de resource con un cuerpo JSON.
func jsonResource(uri string, datos []byte) *mcp.ReadResourceResult {
	return &mcp.ReadResourceResult{
		Contents: []*mcp.ResourceContents{{
			URI:      uri,
			MIMEType: "application/json",
			Text:     string(datos),
		}},
	}
}
