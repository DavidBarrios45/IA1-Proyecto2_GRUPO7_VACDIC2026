package indice

import (
	"context" // contexto que viaja a cada llamada de embeddings

	chromem "github.com/philippgille/chromem-go" // índice vectorial local en archivos
)

// Embebedor convierte texto en un vector. chromem-go la usa tanto para indexar
// como para consultar. En producción apunta a Ollama; en las pruebas se inyecta
// una versión determinista que no necesita Ollama
type Embebedor = chromem.EmbeddingFunc

// EmbebedorOllama crea la función de embeddings real contra Ollama.
// chromem-go añade "/embeddings" a la URL base, así que urlBase debe terminar en /api.
func EmbebedorOllama(modelo, urlBase string) Embebedor {
	return chromem.NewEmbeddingFuncOllama(modelo, urlBase)
}

// conPrefijo antepone un prefijo de tarea al texto antes de embeberlo. nomic-embed-text
// se entrena con "search_document:" para los documentos y "search_query:" para las
// consultas; usarlos separa mucho mejor lo relevante de lo irrelevante. Si el prefijo
// está vacío (otros modelos), devuelve el embebedor base sin cambios.
func conPrefijo(base Embebedor, prefijo string) Embebedor {
	if prefijo == "" {
		return base
	}
	return func(ctx context.Context, texto string) ([]float32, error) {
		return base(ctx, prefijo+texto)
	}
}
