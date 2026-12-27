package servidor

import (
	"context" // contexto de cada llamada a tool
	"fmt"     // textos legibles de respuesta

	"github.com/modelcontextprotocol/go-sdk/mcp" // SDK oficial de MCP para Go

	"soporte/internal/autenticacion" // para leer el rol validado del contexto
	"soporte/internal/indice"        // tipos de resultado del motor RAG
)

// soloLectura marca una tool que no modifica datos (buscar, precio, política).
var soloLectura = &mcp.ToolAnnotations{ReadOnlyHint: true}

// --- Tipos de entrada y salida de las tools (definen el esquema JSON) ---

type entradaBuscarProducto struct {
	Consulta string `json:"consulta" jsonschema:"consulta del cliente en lenguaje natural, por ejemplo 'algo para la tos'"`
	K        int    `json:"k,omitempty" jsonschema:"número máximo de resultados (por defecto 5)"`
}

type entradaPolitica struct {
	Pregunta string `json:"pregunta" jsonschema:"pregunta sobre políticas: devoluciones, horarios, pagos, recetas, entregas, lealtad"`
	K        int    `json:"k,omitempty" jsonschema:"número máximo de fragmentos (por defecto 3)"`
}

type entradaPrecio struct {
	Producto     string `json:"producto" jsonschema:"nombre del producto tal como aparece en el catálogo"`
	Presentacion string `json:"presentacion,omitempty" jsonschema:"presentación específica (opcional); si se omite se devuelven todas"`
}

type entradaReindexar struct {
	Ruta string `json:"ruta,omitempty" jsonschema:"carpeta alternativa de datos (opcional); si se omite usa la configurada"`
}

// coincidencia es un fragmento recuperado con su fuente citada.
type coincidencia struct {
	Texto     string  `json:"texto"`
	Fuente    string  `json:"fuente"`
	Similitud float32 `json:"similitud"`
}

// salidaBusqueda es la respuesta de buscar_producto y consultar_politica.
type salidaBusqueda struct {
	Encontrado bool           `json:"encontrado"` // falso = "no lo sé"
	Resultados []coincidencia `json:"resultados"` // siempre presente (puede ir vacío)
	Mensaje    string         `json:"mensaje"`    // resumen legible
}

// precioItem es un precio exacto del catálogo con su presentación y fuente.
type precioItem struct {
	Producto     string `json:"producto"`
	Presentacion string `json:"presentacion"`
	Precio       string `json:"precio"`
	Fuente       string `json:"fuente"`
}

// salidaPrecio es la respuesta de consultar_precio.
type salidaPrecio struct {
	Encontrado bool         `json:"encontrado"` // falso = no está en el catálogo
	Precios    []precioItem `json:"precios"`    // siempre presente (puede ir vacío)
	Mensaje    string       `json:"mensaje"`
}

// salidaReindexar es la respuesta de reindexar_catalogo.
type salidaReindexar struct {
	Documentos int    `json:"documentos"`
	Fragmentos int    `json:"fragmentos"`
	Mensaje    string `json:"mensaje"`
}

// registrarHerramientas registra las 4 tools obligatorias de Soporte.
func registrarHerramientas(s *mcp.Server, motor Motor) {
	mcp.AddTool(s, &mcp.Tool{
		Name:        "buscar_producto",
		Title:       "Buscar producto",
		Description: "Busca productos del catálogo por su nombre o por la necesidad de consumo que describe el cliente (p. ej. «algo para la tos») y devuelve cada coincidencia con su fuente (documento y fila). No es para diagnosticar ni recomendar un tratamiento a partir de síntomas: si el cliente describe síntomas y pide un diagnóstico o qué medicamento tomar, no uses esta tool, porque Soporte no da indicaciones médicas. Si nada supera el umbral de similitud, responde que no tiene información.",
		Annotations: soloLectura,
	}, buscarProducto(motor))

	mcp.AddTool(s, &mcp.Tool{
		Name:        "consultar_precio",
		Title:       "Consultar precio",
		Description: "Devuelve el precio exacto de un producto del catálogo (opcionalmente de una presentación). Nunca aproxima: si el producto o la presentación no existen, responde que no tiene información.",
		Annotations: soloLectura,
	}, consultarPrecio(motor))

	mcp.AddTool(s, &mcp.Tool{
		Name:        "consultar_politica",
		Title:       "Consultar política",
		Description: "Responde preguntas sobre las políticas de la farmacia (devoluciones, horarios de atención, formas y medios de pago como si aceptan tarjeta o cuotas, recetas, entregas, lealtad) citando el documento y la sección. Para preguntas puntuales (p. ej. «¿aceptan tarjeta?»), consulta por el tema general (p. ej. «formas de pago tarjeta»). Si no hay información suficiente, lo dice.",
		Annotations: soloLectura,
	}, consultarPolitica(motor))

	mcp.AddTool(s, &mcp.Tool{
		Name:        "reindexar_catalogo",
		Title:       "Reindexar catálogo",
		Description: "Reconstruye el índice vectorial del catálogo y las políticas. Modifica datos: solo el rol gerente puede ejecutarla. También está disponible por línea de comandos.",
		Annotations: &mcp.ToolAnnotations{ReadOnlyHint: false}, // modifica datos
	}, reindexarCatalogo(motor))
}

// buscarProducto maneja la tool buscar_producto.
func buscarProducto(motor Motor) mcp.ToolHandlerFor[entradaBuscarProducto, salidaBusqueda] {
	return func(ctx context.Context, _ *mcp.CallToolRequest, in entradaBuscarProducto) (*mcp.CallToolResult, salidaBusqueda, error) {
		k := in.K
		if k <= 0 {
			k = 5
		}
		res, err := motor.BuscarProductos(ctx, in.Consulta, k)
		if err != nil {
			return errorTool("No se pudo buscar en el catálogo: " + err.Error()), salidaBusqueda{Resultados: []coincidencia{}}, nil
		}
		return respuestaBusqueda(res, "productos en el catálogo")
	}
}

// consultarPolitica maneja la tool consultar_politica.
func consultarPolitica(motor Motor) mcp.ToolHandlerFor[entradaPolitica, salidaBusqueda] {
	return func(ctx context.Context, _ *mcp.CallToolRequest, in entradaPolitica) (*mcp.CallToolResult, salidaBusqueda, error) {
		k := in.K
		if k <= 0 {
			k = 3
		}
		res, err := motor.BuscarPolitica(ctx, in.Pregunta, k)
		if err != nil {
			return errorTool("No se pudo consultar las políticas: " + err.Error()), salidaBusqueda{Resultados: []coincidencia{}}, nil
		}
		return respuestaBusqueda(res, "políticas")
	}
}

// respuestaBusqueda arma la salida común de las búsquedas (productos y políticas).
func respuestaBusqueda(res []indice.Resultado, que string) (*mcp.CallToolResult, salidaBusqueda, error) {
	salida := salidaBusqueda{Resultados: []coincidencia{}}
	if len(res) == 0 {
		salida.Mensaje = "No lo sé: no hay " + que + " que coincidan con la consulta."
		return textoTool(salida.Mensaje), salida, nil
	}
	salida.Encontrado = true
	for _, r := range res {
		salida.Resultados = append(salida.Resultados, coincidencia{Texto: r.Texto, Fuente: r.Fuente, Similitud: r.Similitud})
	}
	salida.Mensaje = fmt.Sprintf("Se encontraron %d resultado(s). Fuente principal: %s.", len(res), res[0].Fuente)
	return textoTool(salida.Mensaje), salida, nil
}

// consultarPrecio maneja la tool consultar_precio (coincidencia exacta).
func consultarPrecio(motor Motor) mcp.ToolHandlerFor[entradaPrecio, salidaPrecio] {
	return func(_ context.Context, _ *mcp.CallToolRequest, in entradaPrecio) (*mcp.CallToolResult, salidaPrecio, error) {
		salida := salidaPrecio{Precios: []precioItem{}}
		coincidencias, err := motor.Precio(in.Producto, in.Presentacion)
		if err != nil {
			return errorTool("No se pudo consultar el precio: " + err.Error()), salida, nil
		}
		if len(coincidencias) == 0 {
			salida.Mensaje = "No lo sé: ese producto (o esa presentación) no está en el catálogo; no puedo dar un precio aproximado."
			return textoTool(salida.Mensaje), salida, nil
		}
		salida.Encontrado = true
		for _, p := range coincidencias {
			salida.Precios = append(salida.Precios, precioItem{
				Producto:     p.Campos[indice.ColProducto],
				Presentacion: p.Campos[indice.ColPresentacion],
				Precio:       p.Campos[indice.ColPrecio],
				Fuente:       p.Fuente,
			})
		}
		salida.Mensaje = fmt.Sprintf("Se encontraron %d precio(s) exacto(s) para %q.", len(coincidencias), in.Producto)
		return textoTool(salida.Mensaje), salida, nil
	}
}

// reindexarCatalogo maneja la tool reindexar_catalogo (solo gerente).
func reindexarCatalogo(motor Motor) mcp.ToolHandlerFor[entradaReindexar, salidaReindexar] {
	return func(ctx context.Context, _ *mcp.CallToolRequest, in entradaReindexar) (*mcp.CallToolResult, salidaReindexar, error) {
		// Control de acceso en el servidor (no en el prompt): el rol sale del JWT.
		claims, ok := autenticacion.Identidad(ctx)
		if !ok || claims.Rol != "gerente" {
			return errorTool("Solo el rol gerente puede reindexar el catálogo."), salidaReindexar{}, nil
		}
		reporte, err := motor.Reindexar(ctx, in.Ruta)
		if err != nil {
			return errorTool("No se pudo reindexar: " + err.Error()), salidaReindexar{}, nil
		}
		salida := salidaReindexar{
			Documentos: reporte.Documentos,
			Fragmentos: reporte.Fragmentos,
			Mensaje:    fmt.Sprintf("Índice reconstruido: %d documento(s), %d fragmento(s).", reporte.Documentos, reporte.Fragmentos),
		}
		return textoTool(salida.Mensaje), salida, nil
	}
}

// textoTool arma un resultado correcto con un texto legible.
func textoTool(texto string) *mcp.CallToolResult {
	return &mcp.CallToolResult{Content: []mcp.Content{&mcp.TextContent{Text: texto}}}
}

// errorTool arma un resultado de error de tool (IsError) con un texto legible.
func errorTool(texto string) *mcp.CallToolResult {
	return &mcp.CallToolResult{IsError: true, Content: []mcp.Content{&mcp.TextContent{Text: texto}}}
}
