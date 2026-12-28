package servidor

import (
	"context" // contexto de cada obtención de prompt
	"fmt"     // armado del texto del prompt
	"strings" // valores por defecto de los argumentos

	"github.com/modelcontextprotocol/go-sdk/mcp" // SDK oficial de MCP para Go
)

// registrarPrompts registra los 2 prompts de Soporte.
func registrarPrompts(s *mcp.Server) {
	s.AddPrompt(&mcp.Prompt{
		Name:        "atencion_cliente",
		Title:       "Atención al cliente",
		Description: "Guía para responder la pregunta de un cliente usando solo las tools de Soporte y citando la fuente.",
		Arguments: []*mcp.PromptArgument{
			{Name: "pregunta", Description: "la pregunta del cliente", Required: true},
		},
	}, promptAtencionCliente)

	s.AddPrompt(&mcp.Prompt{
		Name:        "comparar_productos",
		Title:       "Comparar productos",
		Description: "Guía para comparar dos productos del catálogo (precio y características) citando la fuente de cada dato.",
		Arguments: []*mcp.PromptArgument{
			{Name: "producto_a", Description: "primer producto a comparar", Required: true},
			{Name: "producto_b", Description: "segundo producto a comparar", Required: true},
		},
	}, promptCompararProductos)
}

// promptAtencionCliente arma el mensaje guía para atender a un cliente.
func promptAtencionCliente(_ context.Context, req *mcp.GetPromptRequest) (*mcp.GetPromptResult, error) {
	pregunta := strings.TrimSpace(req.Params.Arguments["pregunta"])
	if pregunta == "" {
		pregunta = "(el cliente no escribió su pregunta)"
	}
	texto := fmt.Sprintf(
		"Eres el asistente de soporte de una farmacia. Responde la pregunta del cliente usando SOLO la información de las tools de Soporte "+
			"(buscar_producto, consultar_precio y consultar_politica). Reglas:\n"+
			"- Cita siempre la fuente (documento y fila o sección) de cada dato.\n"+
			"- Si las tools no devuelven información suficiente, responde «no lo sé»; nunca inventes datos ni precios.\n"+
			"- Para precios usa consultar_precio y da el valor exacto del catálogo; no lo aproximes.\n"+
			"- No das diagnósticos ni recomiendas medicamentos a partir de síntomas; para eso está el farmacéutico. Si el cliente pide un diagnóstico o qué tomar, acláralo y limítate a buscar productos del catálogo si procede.\n\n"+
			"Pregunta del cliente: %s", pregunta)
	return mensajeUsuario(texto), nil
}

// promptCompararProductos arma el mensaje guía para comparar dos productos.
func promptCompararProductos(_ context.Context, req *mcp.GetPromptRequest) (*mcp.GetPromptResult, error) {
	a := strings.TrimSpace(req.Params.Arguments["producto_a"])
	b := strings.TrimSpace(req.Params.Arguments["producto_b"])
	texto := fmt.Sprintf(
		"Compara estos dos productos de la farmacia usando buscar_producto y consultar_precio "+
			"para obtener sus datos y precios exactos, y cita la fuente de cada dato. Si de alguno no hay información, dilo claramente "+
			"en vez de suponer.\n\n- Producto A: %s\n- Producto B: %s\n\n"+
			"Presenta una comparación objetiva (precio, presentación, categoría, laboratorio y si requiere receta) usando solo los datos devueltos por las tools. "+
			"No des indicaciones médicas, no expliques para qué sirve ni recomiendes cuál tomar para un síntoma; para eso se debe consultar a un farmacéutico.", a, b)
	return mensajeUsuario(texto), nil
}

// mensajeUsuario arma un GetPromptResult con un único mensaje de rol "user".
func mensajeUsuario(texto string) *mcp.GetPromptResult {
	return &mcp.GetPromptResult{
		Messages: []*mcp.PromptMessage{{
			Role:    "user",
			Content: &mcp.TextContent{Text: texto},
		}},
	}
}
