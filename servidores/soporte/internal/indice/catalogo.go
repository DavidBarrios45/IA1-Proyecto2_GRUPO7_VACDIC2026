package indice

import (
	"encoding/csv"  // lectura fila por fila del catálogo
	"fmt"           // fuentes legibles y errores con contexto
	"os"            // apertura de archivos y lectura de la carpeta
	"path/filepath" // unión de rutas y extensión de archivo
	"strings"       // limpieza y normalización del texto
	"unicode"       // plegado de acentos para comparar nombres
)

// Nombres de las columnas del catálogo que usan las tools de precio. Son los
// nombres acordados del catálogo de la farmacia; se dejan como constantes (no
// quemados en la lógica) para localizarlos en un solo lugar si cambian.
const (
	ColProducto     = "producto"     // nombre del producto
	ColPresentacion = "presentacion" // presentación (p. ej. "tabletas 400 mg x 20")
	ColPrecio       = "precio_q"     // precio en quetzales
)

// Producto es una fila del catálogo leída tal cual, para búsquedas exactas de
// precio. No pasa por el índice vectorial: así el precio nunca es aproximado.
type Producto struct {
	Documento string            // archivo de origen (p. ej. "catalogo.csv")
	Fila      int               // número de fila dentro del archivo (1 = cabecera)
	Fuente    string            // cita lista para mostrar: "catalogo.csv, fila N"
	Campos    map[string]string // columna -> valor, tal como vienen en el CSV
}

// LeerCatalogo lee todas las filas de todos los .csv de rutaDatos como productos
// estructurados. Es independiente del índice vectorial y se relee en cada consulta
// de precio, de modo que un catálogo nuevo se refleja sin reiniciar el servidor.
func LeerCatalogo(rutaDatos string) ([]Producto, error) {
	entradas, err := os.ReadDir(rutaDatos)
	if err != nil {
		return nil, fmt.Errorf("no se pudo leer la carpeta de datos %q: %w", rutaDatos, err)
	}
	var productos []Producto
	for _, entrada := range entradas {
		if entrada.IsDir() || strings.ToLower(filepath.Ext(entrada.Name())) != ".csv" {
			continue
		}
		filas, err := leerFilas(filepath.Join(rutaDatos, entrada.Name()))
		if err != nil {
			return nil, err
		}
		if len(filas) < 2 {
			continue // solo cabecera o vacío
		}
		cabecera := filas[0]
		for i, fila := range filas[1:] {
			numeroFila := i + 2 // la fila 1 es la cabecera; los datos empiezan en la 2
			campos := map[string]string{}
			for col, valor := range fila {
				if col >= len(cabecera) {
					break
				}
				campos[strings.TrimSpace(cabecera[col])] = strings.TrimSpace(valor)
			}
			productos = append(productos, Producto{
				Documento: entrada.Name(),
				Fila:      numeroFila,
				Fuente:    fmt.Sprintf("%s, fila %d", entrada.Name(), numeroFila),
				Campos:    campos,
			})
		}
	}
	return productos, nil
}

// leerFilas abre un CSV y devuelve todas sus filas.
func leerFilas(ruta string) ([][]string, error) {
	archivo, err := os.Open(ruta)
	if err != nil {
		return nil, fmt.Errorf("no se pudo abrir %q: %w", ruta, err)
	}
	defer archivo.Close()
	filas, err := csv.NewReader(archivo).ReadAll()
	if err != nil {
		return nil, fmt.Errorf("no se pudo leer el CSV %q: %w", ruta, err)
	}
	return filas, nil
}

// Documento describe un archivo fuente de datos/soporte, para los resources
// soporte://documentos y soporte://documentos/{id}.
type Documento struct {
	ID        string `json:"id"`                  // nombre del archivo (identificador del resource)
	Tipo      string `json:"tipo"`                // "catalogo" o "politica"
	MIME      string `json:"mime"`                // tipo MIME para el cliente MCP
	Contenido string `json:"contenido,omitempty"` // texto completo (solo al leer uno)
}

// ListarDocumentos devuelve los archivos indexables de rutaDatos, sin su contenido.
func ListarDocumentos(rutaDatos string) ([]Documento, error) {
	entradas, err := os.ReadDir(rutaDatos)
	if err != nil {
		return nil, fmt.Errorf("no se pudo leer la carpeta de datos %q: %w", rutaDatos, err)
	}
	documentos := []Documento{}
	for _, entrada := range entradas {
		if entrada.IsDir() {
			continue
		}
		if tipo, mime, ok := clasificar(entrada.Name()); ok {
			documentos = append(documentos, Documento{ID: entrada.Name(), Tipo: tipo, MIME: mime})
		}
	}
	return documentos, nil
}

// LeerDocumento devuelve un documento con su contenido. El segundo valor es falso
// si el id no corresponde a ningún archivo indexable (también evita rutas con
// separadores o ".." para no salir de la carpeta de datos).
func LeerDocumento(rutaDatos, id string) (Documento, bool, error) {
	if id == "" || id != filepath.Base(id) {
		return Documento{}, false, nil // id con ruta: no se permite
	}
	tipo, mime, ok := clasificar(id)
	if !ok {
		return Documento{}, false, nil
	}
	datos, err := os.ReadFile(filepath.Join(rutaDatos, id))
	if err != nil {
		if os.IsNotExist(err) {
			return Documento{}, false, nil
		}
		return Documento{}, false, fmt.Errorf("no se pudo leer %q: %w", id, err)
	}
	return Documento{ID: id, Tipo: tipo, MIME: mime, Contenido: string(datos)}, true, nil
}

// clasificar deduce el tipo y el MIME de un archivo por su extensión.
func clasificar(nombre string) (tipo, mime string, ok bool) {
	switch strings.ToLower(filepath.Ext(nombre)) {
	case ".csv":
		return "catalogo", "text/csv", true
	case ".md":
		return "politica", "text/markdown", true
	case ".txt":
		return "politica", "text/plain", true
	default:
		return "", "", false
	}
}

// Normalizar deja un texto comparable: minúsculas, sin acentos, con los espacios
// colapsados. Sirve para comparar nombres de producto sin depender de tildes ni
// de espacios de más, manteniendo la comparación exacta en lo esencial.
func Normalizar(s string) string {
	var b strings.Builder
	for _, r := range strings.ToLower(strings.TrimSpace(s)) {
		b.WriteRune(plegarAcento(r))
	}
	return strings.Join(strings.Fields(b.String()), " ")
}

// CoincidePresentacion indica si la presentación pedida aparece, en palabras
// completas y seguidas, dentro de la del catálogo: "500 mg" coincide con
// "tabletas 500 mg x 24", pero "100 mg" no coincide con "tabletas 500 mg x 100".
// Una presentación pedida vacía coincide con cualquiera.
func CoincidePresentacion(catalogo, pedida string) bool {
	buscadas := palabrasPresentacion(pedida)
	if len(buscadas) == 0 {
		return strings.TrimSpace(pedida) == ""
	}
	disponibles := " " + strings.Join(palabrasPresentacion(catalogo), " ") + " "
	return strings.Contains(disponibles, " "+strings.Join(buscadas, " ")+" ")
}

// palabrasPresentacion separa las cantidades de sus unidades ("500mg") y
// descarta los enlaces que no cambian la presentación ("caja de 100").
func palabrasPresentacion(s string) []string {
	var b strings.Builder
	var anterior rune
	for _, r := range Normalizar(s) {
		if (unicode.IsDigit(anterior) && unicode.IsLetter(r)) ||
			(unicode.IsLetter(anterior) && unicode.IsDigit(r)) {
			b.WriteRune(' ')
		}
		b.WriteRune(r)
		anterior = r
	}
	palabras := []string{}
	for _, p := range strings.Fields(b.String()) {
		p = strings.Trim(p, ".,;:()")
		if p != "" && p != "de" && p != "en" {
			palabras = append(palabras, p)
		}
	}
	return palabras
}

// plegarAcento reemplaza las vocales acentuadas y la ñ por su letra base.
func plegarAcento(r rune) rune {
	switch r {
	case 'á', 'à', 'ä', 'â':
		return 'a'
	case 'é', 'è', 'ë', 'ê':
		return 'e'
	case 'í', 'ì', 'ï', 'î':
		return 'i'
	case 'ó', 'ò', 'ö', 'ô':
		return 'o'
	case 'ú', 'ù', 'ü', 'û':
		return 'u'
	case 'ñ':
		return 'n'
	}
	if unicode.IsSpace(r) {
		return ' '
	}
	return r
}
