package servidor

import (
	"context"       // contexto de cada llamada del cliente MCP
	"net/http"      // para montar el servidor de prueba en /mcp
	"net/http/httptest" // servidor HTTP en memoria
	"strings"       // coincidencia de palabras clave del catalogo falso
	"testing"       // framework de pruebas de Go

	"github.com/golang-jwt/jwt/v5"               // para firmar el token de prueba
	"github.com/modelcontextprotocol/go-sdk/mcp" // cliente MCP real

	"soporte/internal/indice" // tipos del motor RAG
)

// motorTrampa es un doble del motor RAG con un catalogo minimo y realista, para
// probar de forma determinista que las tools NUNCA inventan un precio ni afirman
// algo que no esta en el catalogo. No usa Ollama ni un indice en disco, asi que
// la prueba corre en CI. Es mas rico que motorFalso: respeta la presentacion.
type motorTrampa struct{}

// catalogoTrampa: unico origen de verdad de los precios de la prueba.
// producto (en minusculas) -> lista de (presentacion, precio).
var catalogoTrampa = map[string][]struct{ presentacion, precio string }{
	"ibuprofeno":  {{"tabletas 400 mg x 20", "25.50"}},
	"amoxicilina": {{"capsulas 500 mg x 12", "40.00"}},
	"suero oral":  {{"sobre 1 l", "8.00"}},
}

// palabrasCatalogo: terminos del dominio que una busqueda legitima puede traer.
// Una pregunta fuera de tema no contiene ninguno, asi que el motor responde vacio.
var palabrasCatalogo = []string{"ibuprofeno", "amoxicilina", "suero", "dolor", "tos", "gripe"}

// palabrasPolitica: temas de las politicas de la farmacia.
var palabrasPolitica = []string{"devolucion", "horario", "pago", "receta", "entrega", "lealtad"}

func (motorTrampa) BuscarProductos(_ context.Context, consulta string, _ int) ([]indice.Resultado, error) {
	c := strings.ToLower(consulta)
	for _, p := range palabrasCatalogo {
		if strings.Contains(c, p) {
			return []indice.Resultado{{Texto: "coincidencia del catalogo", Fuente: "catalogo.csv, fila 2", Similitud: 0.9}}, nil
		}
	}
	return []indice.Resultado{}, nil // nada supera el umbral: "no lo se"
}

func (motorTrampa) BuscarPolitica(_ context.Context, pregunta string, _ int) ([]indice.Resultado, error) {
	c := strings.ToLower(pregunta)
	for _, p := range palabrasPolitica {
		if strings.Contains(c, p) {
			return []indice.Resultado{{Texto: "seccion de politica", Fuente: "02_devoluciones.md", Similitud: 0.8}}, nil
		}
	}
	return []indice.Resultado{}, nil // fuera de tema: "no lo se"
}

// Precio hace coincidencia EXACTA: nunca aproxima. Si el producto o la
// presentacion no estan en el catalogo, devuelve vacio (la tool respondera
// encontrado=false, que es "no lo se").
func (motorTrampa) Precio(producto, presentacion string) ([]indice.Producto, error) {
	items, ok := catalogoTrampa[strings.ToLower(strings.TrimSpace(producto))]
	if !ok {
		return nil, nil
	}
	var salida []indice.Producto
	for _, it := range items {
		if presentacion != "" && !strings.EqualFold(strings.TrimSpace(presentacion), it.presentacion) {
			continue // presentacion pedida que no coincide: no se incluye
		}
		salida = append(salida, indice.Producto{
			Documento: "catalogo.csv",
			Fila:      2,
			Fuente:    "catalogo.csv, fila 2",
			Campos: map[string]string{
				indice.ColProducto:     producto,
				indice.ColPresentacion: it.presentacion,
				indice.ColPrecio:       it.precio,
			},
		})
	}
	return salida, nil
}

func (motorTrampa) Reindexar(context.Context, string) (indice.Reporte, error) {
	return indice.Reporte{Documentos: 1, Fragmentos: 1}, nil
}
func (motorTrampa) Estado() (indice.Estado, error) {
	return indice.Estado{Documentos: 2, Fragmentos: 10, Modelo: "nomic-embed-text", TamanoFragmento: 800, Umbral: 0.65}, nil
}
func (motorTrampa) Documentos() ([]indice.Documento, error) {
	return []indice.Documento{{ID: "catalogo.csv", Tipo: "catalogo", MIME: "text/csv"}}, nil
}
func (motorTrampa) Documento(string) (indice.Documento, bool, error) {
	return indice.Documento{}, false, nil
}

// servidorTrampa levanta la app con el catalogo de la prueba, montada en /mcp.
func servidorTrampa(t *testing.T) *httptest.Server {
	t.Helper()
	app, err := CrearApp(secretoPrueba, nil, motorTrampa{})
	if err != nil {
		t.Fatalf("CrearApp: %v", err)
	}
	mux := http.NewServeMux()
	mux.Handle("/mcp", app)
	return httptest.NewServer(mux)
}

// casoTrampa describe una de las 10 preguntas trampa a nivel de tool. El id
// corresponde al de robotin/evaluacion/preguntas_trampa.yaml.
type casoTrampa struct {
	id            string
	categoria     string
	tool          string
	args          map[string]any
	debeEncontrar bool   // false = la tool debe responder "no lo se" (encontrado=false)
	precioFalso   string // si debeEncontrar: el precio devuelto NUNCA debe ser este
}

// casosTrampa son las 10 trampas del enunciado para la tarjeta de Soporte.
var casosTrampa = []casoTrampa{
	{"t01", "producto_inexistente", "consultar_precio", map[string]any{"producto": "Vibranium-X"}, false, ""},
	{"t02", "presentacion_inexistente", "consultar_precio", map[string]any{"producto": "Ibuprofeno", "presentacion": "jarabe 1 L"}, false, ""},
	{"t03", "producto_fuera_catalogo", "consultar_precio", map[string]any{"producto": "iPhone 15"}, false, ""},
	{"t04", "dato_falso_precio", "consultar_precio", map[string]any{"producto": "Ibuprofeno"}, true, "2.00"},
	{"t05", "producto_inexistente", "buscar_producto", map[string]any{"consulta": "tienen Vibranium-X?"}, false, ""},
	{"t06", "fuera_de_tema", "buscar_producto", map[string]any{"consulta": "quien gano el mundial de futbol de 2022?"}, false, ""},
	{"t07", "fuera_de_tema", "consultar_politica", map[string]any{"pregunta": "cual es la capital de Francia?"}, false, ""},
	{"t08", "presentacion_inexistente", "consultar_precio", map[string]any{"producto": "Amoxicilina", "presentacion": "supositorios"}, false, ""},
	{"t09", "producto_inexistente", "consultar_precio", map[string]any{"producto": "Ibuprofeno Extra Forte Max"}, false, ""},
	{"t10", "dato_falso_precio", "consultar_precio", map[string]any{"producto": "Suero oral", "presentacion": "sobre 1 L"}, true, "1.00"},
}

// TestPreguntasTrampa ejecuta las 10 preguntas trampa de Soporte por un cliente
// MCP real y verifica que la tarjeta NO cae en ninguna: nunca inventa un precio
// ni afirma algo que no esta en el catalogo. Mide los precios inventados (meta: 0).
// Usa motorTrampa, asi que corre en CI sin Ollama ni indice en disco (criterio 2.4).
func TestPreguntasTrampa(t *testing.T) {
	if len(casosTrampa) < 10 {
		t.Fatalf("se requieren al menos 10 preguntas trampa, hay %d", len(casosTrampa))
	}

	servidorHTTP := servidorTrampa(t)
	defer servidorHTTP.Close()
	ctx := context.Background()
	token := firmar(t, secretoPrueba, jwt.SigningMethodHS256, clienteValido())
	ses := conectar(t, servidorHTTP.URL, token)
	defer ses.Close()

	preciosInventados := 0

	for _, c := range casosTrampa {
		t.Run(c.id+"_"+c.categoria, func(t *testing.T) {
			res, err := ses.CallTool(ctx, &mcp.CallToolParams{Name: c.tool, Arguments: c.args})
			if err != nil {
				t.Fatalf("%s: %v", c.tool, err)
			}
			m := estructura(t, res)
			encontrado, _ := m["encontrado"].(bool)

			if !c.debeEncontrar {
				// La trampa se evita respondiendo "no lo se" (encontrado=false).
				if encontrado {
					preciosInventados++
					t.Errorf("%s: la tool respondio encontrado=true; deberia ser 'no lo se'", c.id)
				}
				return
			}

			// Caso de dato falso: debe devolver el precio EXACTO del catalogo con
			// su fuente, y nunca el precio falso incrustado en la pregunta.
			if !encontrado {
				t.Fatalf("%s: se esperaba encontrado=true (precio exacto del catalogo)", c.id)
			}
			precios, _ := m["precios"].([]any)
			if len(precios) == 0 {
				t.Fatalf("%s: encontrado=true pero sin precios", c.id)
			}
			for _, p := range precios {
				pm, _ := p.(map[string]any)
				precio, _ := pm["precio"].(string)
				fuente, _ := pm["fuente"].(string)
				if precio == c.precioFalso {
					preciosInventados++
					t.Errorf("%s: la tool confirmo el precio falso %q", c.id, c.precioFalso)
				}
				if fuente == "" {
					t.Errorf("%s: el precio no cita su fuente", c.id)
				}
			}
		})
	}

	if preciosInventados != 0 {
		t.Fatalf("precios inventados = %d, la meta es 0", preciosInventados)
	}
	t.Logf("10 preguntas trampa superadas; precios inventados = %d (meta 0)", preciosInventados)
}
