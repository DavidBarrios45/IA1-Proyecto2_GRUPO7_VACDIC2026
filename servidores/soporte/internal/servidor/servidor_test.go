package servidor

import (
	"context"           // contexto de las llamadas del cliente MCP
	"encoding/json"     // para leer el cuerpo JSON de las respuestas de error
	"net/http"          // peticiones HTTP de prueba
	"net/http/httptest" // servidor HTTP en memoria para las pruebas
	"strings"           // para verificar que la respuesta cita la fuente
	"testing"           // framework de pruebas de Go
	"time"              // expiración de los tokens

	"github.com/golang-jwt/jwt/v5"               // para firmar tokens de prueba
	"github.com/modelcontextprotocol/go-sdk/mcp" // cliente MCP real

	"soporte/internal/indice" // tipos del motor RAG que devuelve el doble de prueba
)

// secretoPrueba es un secreto local, solo para las pruebas (no operativo).
const secretoPrueba = "secreto-local-de-pruebas-no-operativo"

// motorFalso es un doble del motor RAG: devuelve datos fijos sin usar Ollama ni
// un índice en disco, para probar el servidor MCP de forma determinista.
type motorFalso struct{}

func (motorFalso) BuscarProductos(context.Context, string, int) ([]indice.Resultado, error) {
	return []indice.Resultado{{Texto: "producto de prueba", Fuente: "catalogo.csv, fila 2", Similitud: 0.9}}, nil
}
func (motorFalso) BuscarPolitica(context.Context, string, int) ([]indice.Resultado, error) {
	return []indice.Resultado{{Texto: "sección de prueba", Fuente: "02_devoluciones.md, sección «Devoluciones»", Similitud: 0.8}}, nil
}
func (motorFalso) Precio(string, string) ([]indice.Producto, error) { return nil, nil }
func (motorFalso) Reindexar(context.Context, string) (indice.Reporte, error) {
	return indice.Reporte{Documentos: 1, Fragmentos: 1}, nil
}
func (motorFalso) Estado() (indice.Estado, error)          { return indice.Estado{}, nil }
func (motorFalso) Documentos() ([]indice.Documento, error) { return nil, nil }
func (motorFalso) Documento(string) (indice.Documento, bool, error) {
	return indice.Documento{}, false, nil
}

// firmar crea un token de prueba con el método y los claims indicados.
func firmar(t *testing.T, secreto string, metodo jwt.SigningMethod, claims jwt.MapClaims) string {
	t.Helper()
	if _, hay := claims["exp"]; !hay {
		claims["exp"] = time.Now().Add(5 * time.Minute).Unix() // por defecto, vigente 5 min
	}
	var clave any = []byte(secreto) // HS256 usa el secreto como clave
	if metodo == jwt.SigningMethodNone {
		clave = jwt.UnsafeAllowNoneSignatureType // "none" necesita esta clave especial
	}
	s, err := jwt.NewWithClaims(metodo, claims).SignedString(clave)
	if err != nil {
		t.Fatalf("no se pudo firmar: %v", err)
	}
	return s
}

// clienteValido son los claims de un token de sesión de rol cliente (permitido en Soporte).
func clienteValido() jwt.MapClaims {
	return jwt.MapClaims{"rol": "cliente", "user_id": "u1", "cliente_id": 1, "sucursal_id": nil}
}

// servidorPrueba levanta la app en un servidor HTTP en memoria, montada en /mcp.
func servidorPrueba(t *testing.T, origenes map[string]bool) *httptest.Server {
	t.Helper()
	app, err := CrearApp(secretoPrueba, origenes, motorFalso{})
	if err != nil {
		t.Fatalf("CrearApp: %v", err)
	}
	mux := http.NewServeMux()
	mux.Handle("/mcp", app)
	return httptest.NewServer(mux)
}

// TestRechazaToken cubre los casos que deben responder 401.
func TestRechazaToken(t *testing.T) {
	expirado := jwt.MapClaims{"rol": "cliente", "user_id": "u1", "cliente_id": 1, "sucursal_id": nil, "exp": 1}
	clienteSinID := jwt.MapClaims{"rol": "cliente", "user_id": "u1", "cliente_id": nil, "sucursal_id": nil}
	farmaceuticoSinSucursal := jwt.MapClaims{"rol": "farmaceutico", "user_id": "u1", "cliente_id": nil, "sucursal_id": nil}

	casos := []struct {
		nombre string
		auth   string // valor de Authorization; "" = sin encabezado
		codigo string
	}{
		{"sin token", "", "token_ausente"},
		{"mal formado", "Bearer mal.form.ado", "token_invalido"},
		{"otro secreto", "Bearer " + firmar(t, "otro-secreto-local-de-pruebas-uuid", jwt.SigningMethodHS256, clienteValido()), "token_invalido"},
		{"alg none", "Bearer " + firmar(t, "", jwt.SigningMethodNone, clienteValido()), "token_invalido"},
		{"expirado", "Bearer " + firmar(t, secretoPrueba, jwt.SigningMethodHS256, expirado), "token_expirado"},
		{"cliente sin cliente_id", "Bearer " + firmar(t, secretoPrueba, jwt.SigningMethodHS256, clienteSinID), "token_invalido"},
		{"farmaceutico sin sucursal_id", "Bearer " + firmar(t, secretoPrueba, jwt.SigningMethodHS256, farmaceuticoSinSucursal), "token_invalido"},
	}

	servidorHTTP := servidorPrueba(t, nil)
	defer servidorHTTP.Close()
	for _, c := range casos {
		t.Run(c.nombre, func(t *testing.T) {
			req, _ := http.NewRequest(http.MethodPost, servidorHTTP.URL+"/mcp", nil)
			if c.auth != "" {
				req.Header.Set("Authorization", c.auth)
			}
			resp, err := http.DefaultClient.Do(req)
			if err != nil {
				t.Fatalf("petición: %v", err)
			}
			defer resp.Body.Close()
			if resp.StatusCode != http.StatusUnauthorized {
				t.Fatalf("estado = %d, se esperaba 401", resp.StatusCode)
			}
			if resp.Header.Get("WWW-Authenticate") != `Bearer realm="robotin"` {
				t.Fatalf("falta el encabezado WWW-Authenticate")
			}
			var cuerpo map[string]string
			_ = json.NewDecoder(resp.Body).Decode(&cuerpo)
			if cuerpo["error"] != c.codigo {
				t.Fatalf("error = %q, se esperaba %q", cuerpo["error"], c.codigo)
			}
		})
	}
}

// TestRechazaRolNoPermitido verifica que un token de servicio reciba 403 (Soporte no los recibe).
func TestRechazaRolNoPermitido(t *testing.T) {
	servidorHTTP := servidorPrueba(t, nil)
	defer servidorHTTP.Close()
	servicio := jwt.MapClaims{"rol": "farmaceutico", "user_id": "svc:medicina", "cliente_id": nil, "sucursal_id": nil, "servicio": "medicina"}
	req, _ := http.NewRequest(http.MethodPost, servidorHTTP.URL+"/mcp", nil)
	req.Header.Set("Authorization", "Bearer "+firmar(t, secretoPrueba, jwt.SigningMethodHS256, servicio))
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatalf("petición: %v", err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusForbidden {
		t.Fatalf("estado = %d, se esperaba 403", resp.StatusCode)
	}
	var cuerpo map[string]string
	_ = json.NewDecoder(resp.Body).Decode(&cuerpo)
	if cuerpo["error"] != "rol_no_permitido" {
		t.Fatalf("error = %q, se esperaba rol_no_permitido", cuerpo["error"])
	}
}

// TestOrigen verifica la validación del encabezado Origin (403 si no está permitido).
func TestOrigen(t *testing.T) {
	servidorHTTP := servidorPrueba(t, map[string]bool{"https://inspector.local": true})
	defer servidorHTTP.Close()

	// Origin no permitido: 403, aunque no haya token.
	req, _ := http.NewRequest(http.MethodPost, servidorHTTP.URL+"/mcp", nil)
	req.Header.Set("Origin", "https://otro.local")
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatalf("petición: %v", err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusForbidden {
		t.Fatalf("origen no permitido: estado = %d, se esperaba 403", resp.StatusCode)
	}

	// Origin permitido pero sin token: 401.
	req2, _ := http.NewRequest(http.MethodPost, servidorHTTP.URL+"/mcp", nil)
	req2.Header.Set("Origin", "https://inspector.local")
	resp2, err := http.DefaultClient.Do(req2)
	if err != nil {
		t.Fatalf("petición: %v", err)
	}
	defer resp2.Body.Close()
	if resp2.StatusCode != http.StatusUnauthorized {
		t.Fatalf("origen permitido sin token: estado = %d, se esperaba 401", resp2.StatusCode)
	}
}

// conectar abre una sesión MCP contra el servidor de prueba con el token dado.
func conectar(t *testing.T, url, token string) *mcp.ClientSession {
	t.Helper()
	httpCliente := &http.Client{Transport: conAutorizacion{token: token, base: http.DefaultTransport}}
	transporte := &mcp.StreamableClientTransport{Endpoint: url + "/mcp", HTTPClient: httpCliente, DisableStandaloneSSE: true}
	cliente := mcp.NewClient(&mcp.Implementation{Name: "prueba", Version: "0.1.0"}, nil)
	sesion, err := cliente.Connect(context.Background(), transporte, nil)
	if err != nil {
		t.Fatalf("conectar: %v", err)
	}
	return sesion
}

// TestReindexarSoloGerente verifica que reindexar_catalogo (modifica datos) solo
// la permite el rol gerente. Comprueba que la identidad del JWT llega al handler.
func TestReindexarSoloGerente(t *testing.T) {
	servidorHTTP := servidorPrueba(t, nil)
	defer servidorHTTP.Close()
	ctx := context.Background()

	// Un cliente no puede reindexar: la tool responde con error.
	tokenCliente := firmar(t, secretoPrueba, jwt.SigningMethodHS256, clienteValido())
	sesCliente := conectar(t, servidorHTTP.URL, tokenCliente)
	defer sesCliente.Close()
	resCliente, err := sesCliente.CallTool(ctx, &mcp.CallToolParams{Name: "reindexar_catalogo"})
	if err != nil {
		t.Fatalf("call tool (cliente): %v", err)
	}
	if !resCliente.IsError {
		t.Fatal("un cliente no debería poder reindexar, pero la tool no devolvió error")
	}

	// Un gerente sí puede: la tool responde sin error.
	gerente := jwt.MapClaims{"rol": "gerente", "user_id": "g1", "cliente_id": nil, "sucursal_id": nil}
	tokenGerente := firmar(t, secretoPrueba, jwt.SigningMethodHS256, gerente)
	sesGerente := conectar(t, servidorHTTP.URL, tokenGerente)
	defer sesGerente.Close()
	resGerente, err := sesGerente.CallTool(ctx, &mcp.CallToolParams{Name: "reindexar_catalogo"})
	if err != nil {
		t.Fatalf("call tool (gerente): %v", err)
	}
	if resGerente.IsError {
		t.Fatalf("un gerente debería poder reindexar, pero la tool devolvió error: %+v", resGerente.Content)
	}
}

// conAutorizacion agrega el encabezado Authorization a cada petición del cliente de prueba.
type conAutorizacion struct {
	token string
	base  http.RoundTripper
}

func (c conAutorizacion) RoundTrip(r *http.Request) (*http.Response, error) {
	r = r.Clone(r.Context())
	r.Header.Set("Authorization", "Bearer "+c.token)
	return c.base.RoundTrip(r)
}

// TestConexionMCP verifica que un token válido conecta, lista las 4 tools reales
// y que una llamada a consultar_politica responde con su fuente citada.
func TestConexionMCP(t *testing.T) {
	servidorHTTP := servidorPrueba(t, nil)
	defer servidorHTTP.Close()

	token := firmar(t, secretoPrueba, jwt.SigningMethodHS256, clienteValido())
	// Cliente HTTP que agrega el Bearer en cada petición.
	httpCliente := &http.Client{Transport: conAutorizacion{token: token, base: http.DefaultTransport}}
	transporte := &mcp.StreamableClientTransport{
		Endpoint:             servidorHTTP.URL + "/mcp",
		HTTPClient:           httpCliente,
		DisableStandaloneSSE: true, // el servidor es sin estado (no admite el GET de SSE)
	}

	cliente := mcp.NewClient(&mcp.Implementation{Name: "prueba", Version: "0.1.0"}, nil)
	ctx := context.Background()
	sesion, err := cliente.Connect(ctx, transporte, nil)
	if err != nil {
		t.Fatalf("conectar: %v", err)
	}
	defer sesion.Close()

	tools, err := sesion.ListTools(ctx, nil)
	if err != nil {
		t.Fatalf("list tools: %v", err)
	}
	esperadas := map[string]bool{"buscar_producto": true, "consultar_precio": true, "consultar_politica": true, "reindexar_catalogo": true}
	if len(tools.Tools) != len(esperadas) {
		t.Fatalf("tools = %d, se esperaban %d: %+v", len(tools.Tools), len(esperadas), tools.Tools)
	}
	for _, tl := range tools.Tools {
		if !esperadas[tl.Name] {
			t.Fatalf("tool inesperada: %q", tl.Name)
		}
	}

	// Llama a consultar_politica: el motor falso devuelve un resultado con fuente.
	res, err := sesion.CallTool(ctx, &mcp.CallToolParams{
		Name:      "consultar_politica",
		Arguments: map[string]any{"pregunta": "¿cómo son las devoluciones?"},
	})
	if err != nil {
		t.Fatalf("call tool: %v", err)
	}
	if res.IsError {
		t.Fatalf("consultar_politica devolvió error: %+v", res.Content)
	}
	texto := ""
	if len(res.Content) > 0 {
		if tc, ok := res.Content[0].(*mcp.TextContent); ok {
			texto = tc.Text
		}
	}
	if !strings.Contains(texto, "02_devoluciones.md") {
		t.Fatalf("texto = %q, se esperaba que citara la fuente 02_devoluciones.md", texto)
	}
}
