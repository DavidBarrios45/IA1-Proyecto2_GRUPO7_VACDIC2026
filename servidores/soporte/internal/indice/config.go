// Package indice contiene el motor RAG de Soporte: fragmenta el catálogo y las
// políticas, calcula embeddings con Ollama y los guarda en un índice vectorial
// local en archivos. Todo es configurable por entorno para no quemar datos.
package indice

import (
	"os"      // lectura de variables de entorno
	"strconv" // conversión de números leídos del entorno
	"strings" // limpieza de los valores leídos
)

// Config reúne los parámetros del motor RAG. En la calificación llega un catálogo
// nuevo: basta cambiar estas variables (o los flags del comando) y reindexar.
type Config struct {
	RutaDatos        string  // carpeta con catalogo.csv y las políticas .md
	RutaIndice       string  // carpeta donde se persiste el índice vectorial
	ModeloEmbeddings string  // modelo de Ollama para calcular los embeddings
	URLOllama        string  // URL base de Ollama (incluye el sufijo /api)
	TamanoFragmento  int     // máximo de caracteres por fragmento de política
	UmbralSimilitud  float32 // similitud mínima para aceptar un resultado como válido
	PrefijoDocumento string  // prefijo de tarea al indexar (nomic: "search_document: ")
	PrefijoConsulta  string  // prefijo de tarea al consultar (nomic: "search_query: ")
}

// Nombres de las variables de entorno que configuran el motor.
const (
	envDatos   = "SOPORTE_DATOS"             // ruta de los documentos a indexar
	envIndice  = "SOPORTE_INDICE"            // ruta del índice vectorial en disco
	envModelo  = "SOPORTE_MODELO_EMBEDDINGS" // modelo de embeddings de Ollama
	envURL     = "SOPORTE_OLLAMA_URL"        // URL base de Ollama
	envTamano  = "SOPORTE_TAMANO_FRAGMENTO"  // tamaño de fragmento
	envUmbral  = "SOPORTE_UMBRAL_SIMILITUD"  // umbral de similitud
	envPrefDoc = "SOPORTE_PREFIJO_DOCUMENTO" // prefijo de tarea al indexar
	envPrefCon = "SOPORTE_PREFIJO_CONSULTA"  // prefijo de tarea al consultar
)

// Valores por defecto (justificados en el README). Se pueden sobreescribir.
const (
	rutaDatosPorDefecto  = "datos/soporte"              // relativa a la raíz del repositorio
	rutaIndicePorDefecto = ".indice/soporte"            // artefacto generado (está en .gitignore)
	modeloPorDefecto     = "nomic-embed-text"           // modelo de embeddings recomendado por el enunciado
	urlOllamaPorDefecto  = "http://localhost:11434/api" // Ollama local; chromem-go le añade /embeddings
	tamanoPorDefecto     = 800                          // políticas cortas: una sección cabe en un fragmento enfocado
	umbralPorDefecto     = 0.65                         // calibrado con nomic-embed-text: aciertos ≥0.66, trampas ≤0.63
	prefijoDocPorDefecto = "search_document: "          // nomic-embed-text espera este prefijo al indexar
	prefijoConPorDefecto = "search_query: "             // y este al consultar; mejoran mucho la separación
)

// PorDefecto devuelve la configuración base, sin leer el entorno (útil en pruebas).
func PorDefecto() Config {
	return Config{
		RutaDatos:        rutaDatosPorDefecto,
		RutaIndice:       rutaIndicePorDefecto,
		ModeloEmbeddings: modeloPorDefecto,
		URLOllama:        urlOllamaPorDefecto,
		TamanoFragmento:  tamanoPorDefecto,
		UmbralSimilitud:  umbralPorDefecto,
		PrefijoDocumento: prefijoDocPorDefecto,
		PrefijoConsulta:  prefijoConPorDefecto,
	}
}

// DesdeEntorno construye la configuración leyendo las variables de entorno y
// cayendo en los valores por defecto cuando alguna falta o es inválida.
func DesdeEntorno() Config {
	c := PorDefecto()
	c.RutaDatos = textoEntorno(envDatos, c.RutaDatos)
	c.RutaIndice = textoEntorno(envIndice, c.RutaIndice)
	c.ModeloEmbeddings = textoEntorno(envModelo, c.ModeloEmbeddings)
	c.URLOllama = textoEntorno(envURL, c.URLOllama)
	c.TamanoFragmento = enteroEntorno(envTamano, c.TamanoFragmento)
	c.UmbralSimilitud = decimalEntorno(envUmbral, c.UmbralSimilitud)
	c.PrefijoDocumento = prefijoEntorno(envPrefDoc, c.PrefijoDocumento)
	c.PrefijoConsulta = prefijoEntorno(envPrefCon, c.PrefijoConsulta)
	return c
}

// prefijoEntorno devuelve la variable tal cual (respeta el espacio final) si está
// definida, o el valor por defecto si no. Permite vaciar el prefijo a propósito
// para modelos que no usan prefijos de tarea (p. ej. all-minilm).
func prefijoEntorno(clave, porDefecto string) string {
	if v, hay := os.LookupEnv(clave); hay {
		return v
	}
	return porDefecto
}

// textoEntorno devuelve la variable (sin espacios) o el valor por defecto si está vacía.
func textoEntorno(clave, porDefecto string) string {
	if v := strings.TrimSpace(os.Getenv(clave)); v != "" {
		return v
	}
	return porDefecto
}

// enteroEntorno lee un entero positivo del entorno o devuelve el valor por defecto.
func enteroEntorno(clave string, porDefecto int) int {
	if v := strings.TrimSpace(os.Getenv(clave)); v != "" {
		if n, err := strconv.Atoi(v); err == nil && n > 0 {
			return n
		}
	}
	return porDefecto
}

// decimalEntorno lee un decimal del entorno o devuelve el valor por defecto.
func decimalEntorno(clave string, porDefecto float32) float32 {
	if v := strings.TrimSpace(os.Getenv(clave)); v != "" {
		if f, err := strconv.ParseFloat(v, 32); err == nil {
			return float32(f)
		}
	}
	return porDefecto
}
