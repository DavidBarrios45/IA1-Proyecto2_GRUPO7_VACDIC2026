package servidor

import (
	"context" // contexto de cada operación
	"strings" // separación de nombre y presentación

	"soporte/internal/indice" // motor RAG (índice vectorial + lectura del catálogo)
)

// Motor es lo que las capacidades de Soporte necesitan del motor RAG. Se define
// como interfaz para poder inyectar un doble en las pruebas (así el servidor se
// prueba con un cliente MCP real sin depender de Ollama ni de un índice en disco).
type Motor interface {
	// BuscarProductos devuelve fragmentos del catálogo relevantes a la consulta.
	BuscarProductos(ctx context.Context, consulta string, k int) ([]indice.Resultado, error)
	// BuscarPolitica devuelve fragmentos de las políticas relevantes a la pregunta.
	BuscarPolitica(ctx context.Context, consulta string, k int) ([]indice.Resultado, error)
	// Precio devuelve las filas del catálogo cuyo producto coincide exactamente
	// (y, si se indica, cuya presentación contiene la pedida). Nunca aproxima.
	Precio(producto, presentacion string) ([]indice.Producto, error)
	// Reindexar reconstruye el índice; ruta vacía usa la carpeta configurada.
	Reindexar(ctx context.Context, ruta string) (indice.Reporte, error)
	// Estado describe el índice actual (para soporte://indice).
	Estado() (indice.Estado, error)
	// Documentos lista los archivos fuente (para soporte://documentos).
	Documentos() ([]indice.Documento, error)
	// Documento devuelve un archivo fuente con su contenido (soporte://documentos/{id}).
	Documento(id string) (indice.Documento, bool, error)
}

// motorRAG es la implementación real: envuelve el índice vectorial y relee el
// catálogo del disco para las consultas de precio exactas.
type motorRAG struct {
	idx *indice.Indice
	cfg indice.Config
}

// NuevoMotor arma el motor real a partir de un índice abierto y su configuración.
func NuevoMotor(idx *indice.Indice, cfg indice.Config) Motor {
	return &motorRAG{idx: idx, cfg: cfg}
}

func (m *motorRAG) BuscarProductos(ctx context.Context, consulta string, k int) ([]indice.Resultado, error) {
	return m.idx.BuscarPorTipo(ctx, consulta, k, "catalogo")
}

func (m *motorRAG) BuscarPolitica(ctx context.Context, consulta string, k int) ([]indice.Resultado, error) {
	return m.idx.BuscarPorTipo(ctx, consulta, k, "politica")
}

func (m *motorRAG) Precio(producto, presentacion string) ([]indice.Producto, error) {
	catalogo, err := indice.LeerCatalogo(m.cfg.RutaDatos)
	if err != nil {
		return nil, err
	}
	objetivo := indice.Normalizar(producto)
	coincidencias := []indice.Producto{}
	for _, p := range catalogo {
		if indice.Normalizar(p.Campos[indice.ColProducto]) != objetivo {
			continue // el nombre del producto debe coincidir exactamente
		}
		if !indice.CoincidePresentacion(p.Campos[indice.ColPresentacion], presentacion) {
			continue // si se pidió una presentación, debe estar en la del catálogo
		}
		coincidencias = append(coincidencias, p)
	}
	if len(coincidencias) > 0 || strings.TrimSpace(presentacion) != "" {
		return coincidencias, nil
	}
	// Si el modelo incluyó la presentación dentro de "producto" (p. ej. "Acetaminofén 500 mg"),
	// se separa solo cuando el prefijo coincide exactamente con el nombre del producto y
	// el resto coincide con la presentación real (sin aproximar productos ni presentaciones).
	for _, p := range catalogo {
		nombre := indice.Normalizar(p.Campos[indice.ColProducto])
		if nombre == "" || !strings.HasPrefix(objetivo, nombre+" ") {
			continue
		}
		resto := strings.TrimSpace(strings.TrimPrefix(objetivo, nombre))
		if resto != "" && indice.CoincidePresentacion(p.Campos[indice.ColPresentacion], resto) {
			coincidencias = append(coincidencias, p)
		}
	}
	return coincidencias, nil
}

func (m *motorRAG) Reindexar(ctx context.Context, ruta string) (indice.Reporte, error) {
	if ruta == "" {
		return m.idx.Reindexar(ctx)
	}
	return m.idx.ReindexarDesde(ctx, ruta)
}

func (m *motorRAG) Estado() (indice.Estado, error) {
	return indice.LeerEstado(m.cfg.RutaIndice)
}

func (m *motorRAG) Documentos() ([]indice.Documento, error) {
	return indice.ListarDocumentos(m.cfg.RutaDatos)
}

func (m *motorRAG) Documento(id string) (indice.Documento, bool, error) {
	return indice.LeerDocumento(m.cfg.RutaDatos, id)
}
