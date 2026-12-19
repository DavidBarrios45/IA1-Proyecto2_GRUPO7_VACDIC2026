// Comando de línea que reindexa el catálogo y las políticas de Soporte.
// En la calificación llega un catálogo nuevo: se corre este comando y listo,
// sin editar código. Uso:
//
//	go run ./cmd/reindexar [--datos RUTA] [--indice RUTA] [--modelo M] [--url U] [--tamano N] [--umbral F]
package main

import (
	"context" // tiempo límite para la indexación
	"flag"    // argumentos del comando (sobreescriben al entorno)
	"log"     // mensajes de progreso y errores
	"time"    // tiempo máximo

	"soporte/internal/indice" // motor RAG
)

func main() {
	// Punto de partida: el entorno (o los valores por defecto).
	cfg := indice.DesdeEntorno()

	// Los flags permiten ajustar todo sin tocar código ni variables de entorno.
	flag.StringVar(&cfg.RutaDatos, "datos", cfg.RutaDatos, "carpeta con el catálogo y las políticas")
	flag.StringVar(&cfg.RutaIndice, "indice", cfg.RutaIndice, "carpeta donde se guarda el índice vectorial")
	flag.StringVar(&cfg.ModeloEmbeddings, "modelo", cfg.ModeloEmbeddings, "modelo de embeddings de Ollama")
	flag.StringVar(&cfg.URLOllama, "url", cfg.URLOllama, "URL base de Ollama (incluye /api)")
	tamano := flag.Int("tamano", cfg.TamanoFragmento, "máximo de caracteres por fragmento de política")
	umbral := flag.Float64("umbral", float64(cfg.UmbralSimilitud), "similitud mínima para aceptar un resultado")
	flag.Parse()
	cfg.TamanoFragmento = *tamano
	cfg.UmbralSimilitud = float32(*umbral)

	// Embeddings reales contra Ollama (el servidor debe estar corriendo).
	embebedor := indice.EmbebedorOllama(cfg.ModeloEmbeddings, cfg.URLOllama)
	idx, err := indice.Abrir(cfg, embebedor)
	if err != nil {
		log.Fatal(err)
	}

	// Un tiempo límite generoso: indexar muchos fragmentos puede tardar.
	ctx, cancelar := context.WithTimeout(context.Background(), 10*time.Minute)
	defer cancelar()

	log.Printf("Reindexando «%s» con el modelo %s…", cfg.RutaDatos, cfg.ModeloEmbeddings)
	reporte, err := idx.Reindexar(ctx)
	if err != nil {
		log.Fatal(err)
	}
	log.Printf("Listo: %d documentos → %d fragmentos indexados en «%s».",
		reporte.Documentos, reporte.Fragmentos, cfg.RutaIndice)
}
