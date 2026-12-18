package mcpserver

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/auth"
	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/db"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const secretoTest = "secreto-local-de-pruebas-base-datos-012345"

type transporteBearer struct {
	token string
	base  http.RoundTripper
}

func (t transporteBearer) RoundTrip(req *http.Request) (*http.Response, error) {
	copia := req.Clone(req.Context())
	if t.token != "" {
		copia.Header.Set("Authorization", "Bearer "+t.token)
	}
	base := t.base
	if base == nil {
		base = http.DefaultTransport
	}
	return base.RoundTrip(copia)
}

func firmarTokenTest(t *testing.T, alg string, claims map[string]any, secreto string) string {
	t.Helper()
	cab, _ := json.Marshal(map[string]string{"alg": alg, "typ": "JWT"})
	cuerpo, _ := json.Marshal(claims)
	datos := base64.RawURLEncoding.EncodeToString(cab) + "." + base64.RawURLEncoding.EncodeToString(cuerpo)
	mac := hmac.New(sha256.New, []byte(secreto))
	mac.Write([]byte(datos))
	return datos + "." + base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
}

func TestTransporteHTTP_RechazoAutenticacion(t *testing.T) {
	val, err := auth.NuevoValidador(secretoTest, []string{"https://inspector.local"})
	if err != nil {
		t.Fatal(err)
	}
	srv := httptest.NewServer(CrearHandler(val, nil))
	defer srv.Close()

	valido := firmarTokenTest(t, "HS256", map[string]any{
		"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": time.Now().Unix() + 300,
	}, secretoTest)
	partes := strings.Split(valido, ".")
	firma := partes[2]
	cambia := "A"
	if firma[0] == 'A' {
		cambia = "B"
	}
	alterado := partes[0] + "." + partes[1] + "." + cambia + firma[1:]

	casos := []struct {
		nombre     string
		authHeader string
		origin     string
		status     int
		codigo     string
	}{
		{nombre: "sin token", status: http.StatusUnauthorized, codigo: "token_ausente"},
		{nombre: "firma alterada", authHeader: "Bearer " + alterado, status: http.StatusUnauthorized, codigo: "token_invalido"},
		{
			nombre:     "otro secreto",
			authHeader: "Bearer " + firmarTokenTest(t, "HS256", map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": time.Now().Unix() + 300}, "otro-secreto-no-valido-1234567890"),
			status:     http.StatusUnauthorized,
			codigo:     "token_invalido",
		},
		{
			nombre:     "alg none",
			authHeader: "Bearer " + firmarTokenTest(t, "none", map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": time.Now().Unix() + 300}, secretoTest),
			status:     http.StatusUnauthorized,
			codigo:     "token_invalido",
		},
		{
			nombre:     "expirado",
			authHeader: "Bearer " + firmarTokenTest(t, "HS256", map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": 1}, secretoTest),
			status:     http.StatusUnauthorized,
			codigo:     "token_expirado",
		},
		{
			nombre:     "cliente sin cliente_id",
			authHeader: "Bearer " + firmarTokenTest(t, "HS256", map[string]any{"rol": "cliente", "user_id": "12", "cliente_id": nil, "sucursal_id": nil, "exp": time.Now().Unix() + 300}, secretoTest),
			status:     http.StatusUnauthorized,
			codigo:     "token_invalido",
		},
		{
			nombre: "origin no permitido",
			origin: "https://otro.local",
			status: http.StatusForbidden,
			codigo: "origen_no_permitido",
		},
		{
			nombre: "origin permitido sin token",
			origin: "https://inspector.local",
			status: http.StatusUnauthorized,
			codigo: "token_ausente",
		},
	}

	for _, c := range casos {
		t.Run(c.nombre, func(t *testing.T) {
			req, err := http.NewRequest(http.MethodPost, srv.URL+"/mcp", strings.NewReader(`{}`))
			if err != nil {
				t.Fatal(err)
			}
			req.Header.Set("Content-Type", "application/json")
			if c.authHeader != "" {
				req.Header.Set("Authorization", c.authHeader)
			}
			if c.origin != "" {
				req.Header.Set("Origin", c.origin)
			}
			resp, err := http.DefaultClient.Do(req)
			if err != nil {
				t.Fatal(err)
			}
			defer resp.Body.Close()

			if resp.StatusCode != c.status {
				t.Fatalf("status = %d, esperaba %d", resp.StatusCode, c.status)
			}
			if c.status == http.StatusUnauthorized {
				if got := resp.Header.Get("WWW-Authenticate"); got != `Bearer realm="robotin"` {
					t.Fatalf("WWW-Authenticate = %q, esperaba Bearer realm=\"robotin\"", got)
				}
			}
			var cuerpo struct {
				Error string `json:"error"`
			}
			if err := json.NewDecoder(resp.Body).Decode(&cuerpo); err != nil {
				t.Fatal(err)
			}
			if cuerpo.Error != c.codigo {
				t.Fatalf("error = %q, esperaba %q", cuerpo.Error, c.codigo)
			}
		})
	}
}

func TestClienteMCPReal_StreamableHTTP(t *testing.T) {
	val, err := auth.NuevoValidador(secretoTest, nil)
	if err != nil {
		t.Fatal(err)
	}
	srv := httptest.NewServer(CrearHandler(val, nil))
	defer srv.Close()

	roles := []struct {
		nombre string
		claims map[string]any
		rol    string
	}{
		{
			nombre: "cliente",
			claims: map[string]any{"rol": "cliente", "user_id": "4", "cliente_id": 15, "sucursal_id": nil, "exp": time.Now().Unix() + 300},
			rol:    "cliente",
		},
		{
			nombre: "farmaceutico",
			claims: map[string]any{"rol": "farmaceutico", "user_id": "2", "cliente_id": nil, "sucursal_id": 1, "exp": time.Now().Unix() + 300},
			rol:    "farmaceutico",
		},
		{
			nombre: "gerente",
			claims: map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": time.Now().Unix() + 300},
			rol:    "gerente",
		},
		{
			nombre: "servicio medicina",
			claims: map[string]any{"rol": "farmaceutico", "user_id": "svc:medicina", "cliente_id": nil, "sucursal_id": nil, "servicio": "medicina", "exp": time.Now().Unix() + 300},
			rol:    "farmaceutico",
		},
		{
			nombre: "servicio marketing",
			claims: map[string]any{"rol": "gerente", "user_id": "svc:marketing", "cliente_id": nil, "sucursal_id": nil, "servicio": "marketing", "exp": time.Now().Unix() + 300},
			rol:    "gerente",
		},
	}

	for _, r := range roles {
		t.Run(r.nombre, func(t *testing.T) {
			tk := firmarTokenTest(t, "HS256", r.claims, secretoTest)
			cliente := mcp.NewClient(&mcp.Implementation{Name: "test-client", Version: "1.0.0"}, nil)
			transporte := &mcp.StreamableClientTransport{
				Endpoint:             srv.URL + "/mcp",
				HTTPClient:           &http.Client{Transport: transporteBearer{token: tk}},
				DisableStandaloneSSE: true,
			}
			sesion, err := cliente.Connect(context.Background(), transporte, nil)
			if err != nil {
				t.Fatalf("error conectando cliente MCP: %v", err)
			}
			defer sesion.Close()

			tools, err := sesion.ListTools(context.Background(), nil)
			if err != nil {
				t.Fatalf("error en ListTools: %v", err)
			}
			if len(tools.Tools) != 1 || tools.Tools[0].Name != "estado_bd" {
				t.Fatalf("tools inesperadas: %+v", tools.Tools)
			}

			res, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{Name: "estado_bd"})
			if err != nil {
				t.Fatalf("error en CallTool: %v", err)
			}
			if res.IsError {
				t.Fatalf("tool devolvió error: %+v", res.Content)
			}
			texto, ok := res.Content[0].(*mcp.TextContent)
			if !ok || !strings.Contains(texto.Text, r.rol) {
				t.Fatalf("contenido inesperado: %+v", res.Content)
			}
		})
	}
}

func TestPoolsPorRol_PostgreSQLReal(t *testing.T) {
	pwCliente := os.Getenv("ROBOTIN_CLIENTE_PASSWORD")
	pwFarm := os.Getenv("ROBOTIN_FARMACEUTICO_PASSWORD")
	pwGerente := os.Getenv("ROBOTIN_GERENTE_PASSWORD")
	if pwCliente == "" || pwFarm == "" || pwGerente == "" {
		t.Skip("sin credenciales ROBOTIN_*_PASSWORD en el entorno; se omite prueba contra PostgreSQL real")
	}

	host := os.Getenv("FARMACIA_DB_HOST")
	if host == "" {
		host = "127.0.0.1"
	}
	port := os.Getenv("FARMACIA_DB_PORT")
	if port == "" {
		port = "5433"
	}
	dbname := os.Getenv("FARMACIA_DB_NAME")
	if dbname == "" {
		dbname = "farmacia"
	}

	pools, err := db.NuevoGestorPools(db.Config{
		Host:   host,
		Port:   port,
		DBName: dbname,
		Contrasenas: map[string]string{
			"cliente":      pwCliente,
			"farmaceutico": pwFarm,
			"gerente":      pwGerente,
		},
	})
	if err != nil {
		t.Fatal(err)
	}
	defer pools.Cerrar()

	val, err := auth.NuevoValidador(secretoTest, nil)
	if err != nil {
		t.Fatal(err)
	}
	srv := httptest.NewServer(CrearHandler(val, pools))
	defer srv.Close()

	esperados := []struct {
		rol       string
		usuarioBD string
		claims    map[string]any
	}{
		{
			rol:       "cliente",
			usuarioBD: "robotin_cliente",
			claims:    map[string]any{"rol": "cliente", "user_id": "4", "cliente_id": 15, "sucursal_id": nil, "exp": time.Now().Unix() + 300},
		},
		{
			rol:       "farmaceutico",
			usuarioBD: "robotin_farmaceutico",
			claims:    map[string]any{"rol": "farmaceutico", "user_id": "svc:medicina", "cliente_id": nil, "sucursal_id": nil, "servicio": "medicina", "exp": time.Now().Unix() + 300},
		},
		{
			rol:       "gerente",
			usuarioBD: "robotin_gerente",
			claims:    map[string]any{"rol": "gerente", "user_id": "svc:marketing", "cliente_id": nil, "sucursal_id": nil, "servicio": "marketing", "exp": time.Now().Unix() + 300},
		},
	}

	for _, c := range esperados {
		t.Run(c.rol, func(t *testing.T) {
			tk := firmarTokenTest(t, "HS256", c.claims, secretoTest)
			cliente := mcp.NewClient(&mcp.Implementation{Name: "pg-test-client", Version: "1.0.0"}, nil)
			transporte := &mcp.StreamableClientTransport{
				Endpoint:             srv.URL + "/mcp",
				HTTPClient:           &http.Client{Transport: transporteBearer{token: tk}},
				DisableStandaloneSSE: true,
			}
			sesion, err := cliente.Connect(context.Background(), transporte, nil)
			if err != nil {
				t.Fatalf("error conectando: %v", err)
			}
			defer sesion.Close()

			res, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{Name: "estado_bd"})
			if err != nil {
				t.Fatalf("error llamando estado_bd: %v", err)
			}
			texto := res.Content[0].(*mcp.TextContent).Text
			if !strings.Contains(texto, c.usuarioBD) {
				t.Fatalf("esperaba usuario_bd %q en %q", c.usuarioBD, texto)
			}
		})
	}
}
