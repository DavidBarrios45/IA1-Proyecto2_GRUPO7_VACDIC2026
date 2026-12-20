package indice

import (
	"encoding/csv"  // para leer el catálogo fila por fila
	"fmt"           // para construir identificadores y fuentes legibles
	"os"            // apertura y lectura de archivos
	"path/filepath" // para unir rutas y leer la extensión
	"strconv"       // número de fila como texto en los metadatos
	"strings"       // troceo y limpieza del texto
	"unicode/utf8"  // conteo de caracteres respetando los acentos
)

// Fragmento es una pieza de texto lista para indexar, con su fuente citable.
// La fuente (documento y fila o sección) es obligatoria: toda respuesta del RAG
// debe poder citar de dónde salió el dato.
type Fragmento struct {
	ID        string            // identificador único y estable del fragmento
	Texto     string            // contenido que se embebe y que se cita
	Metadatos map[string]string // documento, fuente, tipo y campos del catálogo
}

// fragmentarDirectorio recorre la carpeta de datos y fragmenta cada archivo según
// su tipo: el .csv por fila (un producto por fragmento) y los .md por sección.
// Devuelve los fragmentos y cuántos documentos (archivos) se procesaron.
func fragmentarDirectorio(ruta string, tamano int) ([]Fragmento, int, error) {
	entradas, err := os.ReadDir(ruta)
	if err != nil {
		return nil, 0, fmt.Errorf("no se pudo leer la carpeta de datos %q: %w", ruta, err)
	}
	var fragmentos []Fragmento
	documentos := 0
	for _, entrada := range entradas {
		if entrada.IsDir() {
			continue // solo archivos en el primer nivel
		}
		nombre := entrada.Name()
		completa := filepath.Join(ruta, nombre)
		switch strings.ToLower(filepath.Ext(nombre)) {
		case ".csv": // catálogo: un fragmento por fila
			fs, err := fragmentarCatalogo(completa, nombre)
			if err != nil {
				return nil, 0, err
			}
			fragmentos = append(fragmentos, fs...)
			documentos++
		case ".md", ".txt": // políticas: un fragmento por sección (troceada si es larga)
			fs, err := fragmentarPolitica(completa, nombre, tamano)
			if err != nil {
				return nil, 0, err
			}
			fragmentos = append(fragmentos, fs...)
			documentos++
		}
	}
	return fragmentos, documentos, nil
}

// fragmentarCatalogo convierte cada fila del CSV en un fragmento con sus campos
// en los metadatos y la fila exacta como fuente (para citar "catalogo.csv, fila N").
func fragmentarCatalogo(ruta, nombre string) ([]Fragmento, error) {
	archivo, err := os.Open(ruta)
	if err != nil {
		return nil, fmt.Errorf("no se pudo abrir %q: %w", nombre, err)
	}
	defer archivo.Close()

	filas, err := csv.NewReader(archivo).ReadAll()
	if err != nil {
		return nil, fmt.Errorf("no se pudo leer el CSV %q: %w", nombre, err)
	}
	if len(filas) < 2 {
		return nil, nil // solo cabecera o archivo vacío: nada que indexar
	}
	cabecera := filas[0]

	var fragmentos []Fragmento
	for i, fila := range filas[1:] {
		numeroFila := i + 2 // la fila 1 es la cabecera; los datos empiezan en la 2
		var partes []string
		metadatos := map[string]string{
			"documento": nombre,
			"tipo":      "catalogo",
			"fila":      strconv.Itoa(numeroFila),
			"fuente":    fmt.Sprintf("%s, fila %d", nombre, numeroFila),
		}
		for col, valor := range fila {
			if col >= len(cabecera) {
				break // fila con más columnas que la cabecera: se ignora el sobrante
			}
			clave := strings.TrimSpace(cabecera[col])
			valor = strings.TrimSpace(valor)
			metadatos["campo_"+clave] = valor                   // cada columna queda consultable
			partes = append(partes, etiqueta(clave)+": "+valor) // texto legible para el embedding
		}
		fragmentos = append(fragmentos, Fragmento{
			ID:        fmt.Sprintf("%s#fila-%d", nombre, numeroFila),
			Texto:     strings.Join(partes, ". ") + ".",
			Metadatos: metadatos,
		})
	}
	return fragmentos, nil
}

// fragmentarPolitica divide un documento de política por sus encabezados Markdown.
// Cada sección es un fragmento (o varios, si supera el tamaño) que cita su título.
func fragmentarPolitica(ruta, nombre string, tamano int) ([]Fragmento, error) {
	datos, err := os.ReadFile(ruta)
	if err != nil {
		return nil, fmt.Errorf("no se pudo leer %q: %w", nombre, err)
	}

	// La sección por defecto es el nombre del archivo (por si el texto no trae encabezados).
	seccion := strings.TrimSuffix(nombre, filepath.Ext(nombre))
	var cuerpo strings.Builder
	var fragmentos []Fragmento
	contador := 0

	// emitir cierra la sección acumulada y agrega sus fragmentos.
	emitir := func() {
		texto := strings.TrimSpace(cuerpo.String())
		cuerpo.Reset()
		for _, trozo := range trocear(texto, tamano) {
			contador++
			fragmentos = append(fragmentos, Fragmento{
				ID:    fmt.Sprintf("%s#frag-%d", nombre, contador),
				Texto: seccion + ". " + trozo, // el título ayuda a recuperar la sección
				Metadatos: map[string]string{
					"documento": nombre,
					"tipo":      "politica",
					"seccion":   seccion,
					"fuente":    fmt.Sprintf("%s, sección «%s»", nombre, seccion),
				},
			})
		}
	}

	for _, linea := range strings.Split(string(datos), "\n") {
		if recortada := strings.TrimSpace(linea); strings.HasPrefix(recortada, "#") {
			emitir()                                                       // cierra la sección anterior
			seccion = strings.TrimSpace(strings.TrimLeft(recortada, "# ")) // nuevo título
			continue
		}
		cuerpo.WriteString(linea)
		cuerpo.WriteString("\n")
	}
	emitir() // última sección del archivo
	return fragmentos, nil
}

// trocear parte un texto en trozos de a lo sumo "tamano" caracteres, cortando por
// palabras completas. Si el texto cabe entero, devuelve un solo trozo.
func trocear(texto string, tamano int) []string {
	normal := normalizarEspacios(texto)
	if normal == "" {
		return nil
	}
	if tamano <= 0 || utf8.RuneCountInString(normal) <= tamano {
		return []string{normal}
	}
	var trozos []string
	var actual strings.Builder
	for _, palabra := range strings.Fields(normal) {
		// Si agregar la palabra excede el tamaño, cierra el trozo actual.
		if actual.Len() > 0 && utf8.RuneCountInString(actual.String())+1+utf8.RuneCountInString(palabra) > tamano {
			trozos = append(trozos, actual.String())
			actual.Reset()
		}
		if actual.Len() > 0 {
			actual.WriteString(" ")
		}
		actual.WriteString(palabra)
	}
	if actual.Len() > 0 {
		trozos = append(trozos, actual.String())
	}
	return trozos
}

// normalizarEspacios colapsa saltos de línea y espacios repetidos en un solo espacio.
func normalizarEspacios(texto string) string {
	return strings.Join(strings.Fields(texto), " ")
}

// etiqueta vuelve legible el nombre de una columna (precio_q -> "precio q").
func etiqueta(clave string) string {
	return strings.ReplaceAll(clave, "_", " ")
}
