package indice

import (
	"context" // para pasar tiempo límite a los embeddings
	"errors"  // validación de argumentos
	"fmt"     // errores con contexto
	"runtime" // concurrencia al indexar (un worker por CPU)
	"time"    // fecha de la indexación

	chromem "github.com/philippgille/chromem-go" // base vectorial local en archivos
	"golang.org/x/sync/errgroup"                 // concurrencia con propagación de errores
)

// nombreColeccion es la colección única donde viven el catálogo y las políticas.
const nombreColeccion = "soporte"

// Indice envuelve la base vectorial de chromem-go con la configuración del motor.
type Indice struct {
	cfg          Config              // parámetros (rutas, modelo, tamaño, umbral)
	db           *chromem.DB         // base persistente en archivos
	coleccion    *chromem.Collection // colección "soporte"
	embDocumento Embebedor           // embebedor con prefijo de documento (al indexar)
	embConsulta  Embebedor           // embebedor con prefijo de consulta (en la colección, al buscar)
}

// Abrir abre (o crea) el índice persistente en cfg.RutaIndice con el embebedor base dado.
// El embebedor base se envuelve con los prefijos de tarea: documento al indexar y
// consulta al buscar (la colección usa el de consulta en cada Query).
func Abrir(cfg Config, base Embebedor) (*Indice, error) {
	if base == nil {
		return nil, errors.New("se requiere una función de embeddings")
	}
	embConsulta := conPrefijo(base, cfg.PrefijoConsulta)
	embDocumento := conPrefijo(base, cfg.PrefijoDocumento)
	db, err := chromem.NewPersistentDB(cfg.RutaIndice, false)
	if err != nil {
		return nil, fmt.Errorf("no se pudo abrir el índice en %q: %w", cfg.RutaIndice, err)
	}
	// La colección guarda el embebedor de consulta: es el que se usa al hacer Query.
	coleccion, err := db.GetOrCreateCollection(nombreColeccion, nil, embConsulta)
	if err != nil {
		return nil, fmt.Errorf("no se pudo abrir la colección: %w", err)
	}
	return &Indice{cfg: cfg, db: db, coleccion: coleccion, embDocumento: embDocumento, embConsulta: embConsulta}, nil
}

// Reporte resume cuántos documentos y fragmentos se indexaron.
type Reporte struct {
	Documentos int // archivos procesados
	Fragmentos int // fragmentos indexados
}

// Reindexar reconstruye el índice desde cero con los datos de cfg.RutaDatos.
func (i *Indice) Reindexar(ctx context.Context) (Reporte, error) {
	return i.ReindexarDesde(ctx, i.cfg.RutaDatos)
}

// ReindexarDesde reconstruye el índice leyendo los datos de rutaDatos (que puede
// ser distinta de la configurada, para la tool reindexar_catalogo(ruta?)).
// Borra el índice anterior primero, de modo que un catálogo nuevo no deje residuos
// del anterior (clave para la calificación en vivo con datos nuevos).
func (i *Indice) ReindexarDesde(ctx context.Context, rutaDatos string) (Reporte, error) {
	fragmentos, documentos, err := fragmentarDirectorio(rutaDatos, i.cfg.TamanoFragmento)
	if err != nil {
		return Reporte{}, err
	}
	if len(fragmentos) == 0 {
		return Reporte{}, fmt.Errorf("no se hallaron fragmentos en %q", rutaDatos)
	}

	// Índice limpio: borra la colección anterior y la vuelve a crear vacía.
	if err := i.db.DeleteCollection(nombreColeccion); err != nil {
		return Reporte{}, fmt.Errorf("no se pudo limpiar el índice anterior: %w", err)
	}
	coleccion, err := i.db.GetOrCreateCollection(nombreColeccion, nil, i.embConsulta)
	if err != nil {
		return Reporte{}, fmt.Errorf("no se pudo recrear la colección: %w", err)
	}

	// Calcula los embeddings de los documentos con el prefijo de documento (en paralelo).
	vectores, err := i.embeberDocumentos(ctx, fragmentos)
	if err != nil {
		return Reporte{}, fmt.Errorf("no se pudieron calcular los embeddings (¿está Ollama disponible?): %w", err)
	}

	// Agrega los documentos con su embedding ya calculado (chromem solo los normaliza y guarda).
	documentosChromem := make([]chromem.Document, len(fragmentos))
	for n, f := range fragmentos {
		documentosChromem[n] = chromem.Document{ID: f.ID, Content: f.Texto, Metadata: f.Metadatos, Embedding: vectores[n]}
	}
	if err := coleccion.AddDocuments(ctx, documentosChromem, runtime.NumCPU()); err != nil {
		return Reporte{}, fmt.Errorf("no se pudieron guardar los fragmentos: %w", err)
	}
	i.coleccion = coleccion

	// Guarda el estado para el resource soporte://indice.
	estado := Estado{
		Fecha:           time.Now().UTC(),
		Documentos:      documentos,
		Fragmentos:      len(fragmentos),
		Modelo:          i.cfg.ModeloEmbeddings,
		TamanoFragmento: i.cfg.TamanoFragmento,
		Umbral:          i.cfg.UmbralSimilitud,
	}
	if err := guardarEstado(i.cfg.RutaIndice, estado); err != nil {
		return Reporte{}, fmt.Errorf("no se pudo guardar el estado del índice: %w", err)
	}

	return Reporte{Documentos: documentos, Fragmentos: len(fragmentos)}, nil
}

// embeberDocumentos calcula el embedding de cada fragmento con el prefijo de
// documento, en paralelo (un worker por CPU) para no esperar a Ollama de a uno.
func (i *Indice) embeberDocumentos(ctx context.Context, fragmentos []Fragmento) ([][]float32, error) {
	vectores := make([][]float32, len(fragmentos))
	grupo, ctxGrupo := errgroup.WithContext(ctx)
	grupo.SetLimit(runtime.NumCPU()) // limita las peticiones simultáneas a Ollama
	for n := range fragmentos {
		n := n // captura la variable del bucle para la goroutine
		grupo.Go(func() error {
			vector, err := i.embDocumento(ctxGrupo, fragmentos[n].Texto)
			if err != nil {
				return err
			}
			vectores[n] = vector
			return nil
		})
	}
	if err := grupo.Wait(); err != nil {
		return nil, err
	}
	return vectores, nil
}

// Cantidad devuelve cuántos fragmentos hay en el índice.
func (i *Indice) Cantidad() int { return i.coleccion.Count() }

// Resultado es un fragmento recuperado por una búsqueda, con su fuente y similitud.
type Resultado struct {
	Texto     string            // contenido del fragmento recuperado
	Fuente    string            // documento y fila o sección de donde salió
	Similitud float32           // coseno con la consulta, en el rango [-1, 1]
	Metadatos map[string]string // metadatos completos (campos del catálogo, etc.)
}

// Buscar recupera los k fragmentos más parecidos a la consulta que superen el umbral.
// Si ninguno lo supera, devuelve una lista vacía: "no hay información suficiente".
func (i *Indice) Buscar(ctx context.Context, consulta string, k int) ([]Resultado, error) {
	total := i.coleccion.Count()
	if total == 0 {
		return nil, nil // índice vacío: aún no se ha reindexado
	}
	if k < 1 {
		k = 1
	}
	if k > total {
		k = total // chromem-go exige pedir a lo sumo tantos resultados como documentos
	}
	crudos, err := i.coleccion.Query(ctx, consulta, k, nil, nil)
	if err != nil {
		return nil, fmt.Errorf("no se pudo consultar el índice: %w", err)
	}
	var resultados []Resultado
	for _, c := range crudos {
		if c.Similarity < i.cfg.UmbralSimilitud {
			continue // bajo el umbral: se descarta para no inventar
		}
		resultados = append(resultados, Resultado{
			Texto:     c.Content,
			Fuente:    c.Metadata["fuente"],
			Similitud: c.Similarity,
			Metadatos: c.Metadata,
		})
	}
	return resultados, nil
}
