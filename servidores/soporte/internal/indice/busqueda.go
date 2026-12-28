package indice

import (
	"context" // contexto de la consulta
	"fmt"     // errores con contexto
)

// BuscarPorTipo recupera los k fragmentos del tipo indicado ("catalogo" o
// "politica") más parecidos a la consulta que superen el umbral. Si tipo es "",
// no filtra. Devuelve una lista vacía cuando ninguno supera el umbral: así la
// tool responde "no lo sé" en vez de inventar.
//
// Pide todos los candidatos al índice y filtra en memoria: el catálogo y las
// políticas de una farmacia son pequeños, y así el filtro por tipo nunca deja
// la respuesta corta por haber pedido pocos resultados al motor vectorial.
func (i *Indice) BuscarPorTipo(ctx context.Context, consulta string, k int, tipo string) ([]Resultado, error) {
	total := i.coleccion.Count()
	if total == 0 {
		return nil, nil // índice vacío: aún no se ha reindexado
	}
	if k < 1 {
		k = 1
	}
	crudos, err := i.coleccion.Query(ctx, consulta, total, nil, nil)
	if err != nil {
		return nil, fmt.Errorf("no se pudo consultar el índice: %w", err)
	}
	resultados := []Resultado{}
	for _, c := range crudos {
		if tipo != "" && c.Metadata["tipo"] != tipo {
			continue // otro tipo de documento: no corresponde a esta tool
		}
		// En políticas, una pregunta corta ("¿Aceptan tarjeta?") queda bajo el
		// umbral aunque el documento la responda: se acepta también si el texto
		// contiene todas sus palabras importantes.
		if c.Similarity < i.cfg.UmbralSimilitud &&
			!(tipo == "politica" && c.Similarity >= similitudMinimaConPalabras && contienePalabras(c.Content, consulta)) {
			continue // bajo el umbral: se descarta para no inventar
		}
		resultados = append(resultados, Resultado{
			Texto:     c.Content,
			Fuente:    c.Metadata["fuente"],
			Similitud: c.Similarity,
			Metadatos: c.Metadata,
		})
		if len(resultados) >= k {
			break // ya hay suficientes del tipo pedido
		}
	}
	return resultados, nil
}
