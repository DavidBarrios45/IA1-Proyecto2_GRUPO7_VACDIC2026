package mcpserver

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/auth"
	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/db"
	"github.com/modelcontextprotocol/go-sdk/mcp"
)

const secretoTest = "secreto-local-de-pruebas-base-datos-012345"

type consultorStub struct{}

func (consultorStub) ListarVistas(_ context.Context, rol string) ([]db.VistaInfo, error) {
	if rol == "cliente" {
		return []db.VistaInfo{{Nombre: "v_catalogo_publico", Tipo: "vista", Descripcion: "Catálogo público"}}, nil
	}
	return []db.VistaInfo{
		{Nombre: "v_catalogo_publico", Tipo: "vista", Descripcion: "Catálogo público"},
		{Nombre: "v_inventario_actual", Tipo: "vista", Descripcion: "Inventario actual"},
	}, nil
}

func (consultorStub) DescribirVista(_ context.Context, rol, nombre string) (db.DescripcionVista, error) {
	if rol == "cliente" && nombre != "v_catalogo_publico" {
		return db.DescripcionVista{}, errors.New("vista no visible")
	}
	return db.DescripcionVista{
		Nombre:      nombre,
		Tipo:        "vista",
		Descripcion: "Vista de prueba",
		Columnas: []db.ColumnaInfo{
			{Nombre: "producto_id", Tipo: "integer", Nulo: false},
			{Nombre: "nombre", Tipo: "text", Nulo: false},
		},
		ConsultaEjemplo: "SELECT producto_id, nombre FROM farmacia." + nombre + " LIMIT 10",
	}, nil
}

func (consultorStub) Consultar(_ context.Context, _ string, sqlTexto string, limite int) (db.ResultadoConsulta, error) {
	limpio, err := db.ValidarSelectUnico(sqlTexto)
	if err != nil {
		return db.ResultadoConsulta{}, err
	}
	if limite <= 0 {
		limite = db.LimiteDefecto
	}
	return db.ResultadoConsulta{
		Columnas:       []string{"producto_id", "nombre"},
		Filas:          []map[string]any{{"producto_id": 1, "nombre": "Aspirina"}},
		NumFilas:       1,
		LimiteAplicado: limite,
		SQLEjecutado:   limpio,
	}, nil
}

func (consultorStub) ExplicarConsulta(_ context.Context, _ string, sqlTexto string) (db.ResultadoPlan, error) {
	limpio, err := db.ValidarSelectUnico(sqlTexto)
	if err != nil {
		return db.ResultadoPlan{}, err
	}
	return db.ResultadoPlan{
		SQLEjecutado: "EXPLAIN (FORMAT TEXT) " + limpio,
		Plan:         []string{"Seq Scan on producto  (cost=0.00..1.19 rows=19 width=40)"},
	}, nil
}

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

func conectarClienteTest(t *testing.T, url, tk string) *mcp.ClientSession {
	t.Helper()
	cliente := mcp.NewClient(&mcp.Implementation{Name: "test-client", Version: "1.0.0"}, nil)
	transporte := &mcp.StreamableClientTransport{
		Endpoint:             url,
		HTTPClient:           &http.Client{Transport: transporteBearer{token: tk}},
		DisableStandaloneSSE: true,
	}
	sesion, err := cliente.Connect(context.Background(), transporte, nil)
	if err != nil {
		t.Fatalf("error conectando cliente MCP: %v", err)
	}
	return sesion
}

func TestTransporteHTTP_RechazoAutenticacion(t *testing.T) {
	val, err := auth.NuevoValidador(secretoTest, []string{"https://inspector.local"})
	if err != nil {
		t.Fatal(err)
	}
	srv := httptest.NewServer(CrearHandler(val, consultorStub{}))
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

func TestCapacidadesMCP_PorRolYContrato(t *testing.T) {
	val, err := auth.NuevoValidador(secretoTest, nil)
	if err != nil {
		t.Fatal(err)
	}
	srv := httptest.NewServer(CrearHandler(val, consultorStub{}))
	defer srv.Close()

	tkCliente := firmarTokenTest(t, "HS256", map[string]any{
		"rol": "cliente", "user_id": "4", "cliente_id": 15, "sucursal_id": nil, "exp": time.Now().Unix() + 300,
	}, secretoTest)
	tkFarm := firmarTokenTest(t, "HS256", map[string]any{
		"rol": "farmaceutico", "user_id": "2", "cliente_id": nil, "sucursal_id": 1, "exp": time.Now().Unix() + 300,
	}, secretoTest)
	tkGerente := firmarTokenTest(t, "HS256", map[string]any{
		"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": time.Now().Unix() + 300,
	}, secretoTest)

	// Cliente y farmacéutico: 3 tools, 2 resources (1 fijo + 1 plantilla) y 1 prompt
	for _, par := range []struct {
		nombre string
		tk     string
	}{
		{"cliente", tkCliente},
		{"farmaceutico", tkFarm},
	} {
		t.Run("descubrimiento_"+par.nombre, func(t *testing.T) {
			sesion := conectarClienteTest(t, srv.URL+"/mcp", par.tk)
			defer sesion.Close()

			tools, err := sesion.ListTools(context.Background(), nil)
			if err != nil {
				t.Fatal(err)
			}
			var nombres []string
			for _, tool := range tools.Tools {
				nombres = append(nombres, tool.Name)
			}
			slices.Sort(nombres)
			esperado := "consultar,describir_vista,listar_vistas"
			if strings.Join(nombres, ",") != esperado {
				t.Fatalf("tools = %v, esperaba %s", nombres, esperado)
			}

			// explicar_consulta debe fallar si un no-gerente intenta llamarla directo
			if _, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
				Name:      "explicar_consulta",
				Arguments: map[string]any{"sql": "SELECT 1"},
			}); err == nil {
				t.Fatalf("esperaba rechazo al invocar explicar_consulta con rol %s", par.nombre)
			}
		})
	}

	// Gerente: 4 tools, 2 resources, 1 prompt
	t.Run("capacidades_gerente", func(t *testing.T) {
		sesion := conectarClienteTest(t, srv.URL+"/mcp", tkGerente)
		defer sesion.Close()

		tools, err := sesion.ListTools(context.Background(), nil)
		if err != nil {
			t.Fatal(err)
		}
		var nombres []string
		for _, tool := range tools.Tools {
			nombres = append(nombres, tool.Name)
		}
		slices.Sort(nombres)
		if strings.Join(nombres, ",") != "consultar,describir_vista,explicar_consulta,listar_vistas" {
			t.Fatalf("tools gerente = %v", nombres)
		}

		resFijos, err := sesion.ListResources(context.Background(), nil)
		if err != nil {
			t.Fatal(err)
		}
		if len(resFijos.Resources) != 1 || resFijos.Resources[0].URI != "bd://vistas" {
			t.Fatalf("resources = %+v", resFijos.Resources)
		}

		plantillas, err := sesion.ListResourceTemplates(context.Background(), nil)
		if err != nil {
			t.Fatal(err)
		}
		if len(plantillas.ResourceTemplates) != 1 || plantillas.ResourceTemplates[0].URITemplate != "bd://vistas/{nombre}" {
			t.Fatalf("templates = %+v", plantillas.ResourceTemplates)
		}

		prompts, err := sesion.ListPrompts(context.Background(), nil)
		if err != nil {
			t.Fatal(err)
		}
		if len(prompts.Prompts) != 1 || prompts.Prompts[0].Name != "pregunta_a_sql" {
			t.Fatalf("prompts = %+v", prompts.Prompts)
		}

		leido, err := sesion.ReadResource(context.Background(), &mcp.ReadResourceParams{URI: "bd://vistas"})
		if err != nil || !strings.Contains(leido.Contents[0].Text, "v_catalogo_publico") {
			t.Fatalf("ReadResource bd://vistas falló: %v", err)
		}

		leidoDet, err := sesion.ReadResource(context.Background(), &mcp.ReadResourceParams{URI: "bd://vistas/v_catalogo_publico"})
		if err != nil || !strings.Contains(leidoDet.Contents[0].Text, "ConsultaEjemplo") && !strings.Contains(leidoDet.Contents[0].Text, "consulta_ejemplo") {
			t.Fatalf("ReadResource plantilla falló: %v", err)
		}

		promptRes, err := sesion.GetPrompt(context.Background(), &mcp.GetPromptParams{
			Name:      "pregunta_a_sql",
			Arguments: map[string]string{"pregunta": "¿Cuánto cuesta la Aspirina?"},
		})
		if err != nil || len(promptRes.Messages) != 1 {
			t.Fatalf("GetPrompt falló: %v", err)
		}

		planRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "explicar_consulta",
			Arguments: map[string]any{"sql": "SELECT * FROM farmacia.producto"},
		})
		if err != nil || planRes.IsError {
			t.Fatalf("explicar_consulta falló: %v", err)
		}

		// Rechaza DELETE en consultar
		delRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "consultar",
			Arguments: map[string]any{"sql": "DELETE FROM farmacia.venta"},
		})
		if err == nil && !delRes.IsError {
			t.Fatalf("consultar debió rechazar DELETE")
		}
	})
}

func TestIntegracionPostgreSQLReal_RolesVistasYConsultas(t *testing.T) {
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
	srv := httptest.NewServer(CrearHandler(val, db.NuevoConsultor(pools)))
	defer srv.Close()

	// 1) Cliente: solo v_catalogo_publico, sin ventas/costos, ni fuga de DSN en errores
	t.Run("cliente_postgresql_real", func(t *testing.T) {
		tk := firmarTokenTest(t, "HS256", map[string]any{
			"rol": "cliente", "user_id": "4", "cliente_id": 15, "sucursal_id": nil, "exp": time.Now().Unix() + 300,
		}, secretoTest)
		sesion := conectarClienteTest(t, srv.URL+"/mcp", tk)
		defer sesion.Close()

		vistasRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{Name: "listar_vistas"})
		if err != nil || vistasRes.IsError {
			t.Fatalf("listar_vistas cliente falló: %v", err)
		}
		var lv salidaListarVistas
		if err := json.Unmarshal([]byte(vistasRes.Content[0].(*mcp.TextContent).Text), &lv); err != nil {
			t.Fatal(err)
		}
		if len(lv.Vistas) != 1 || lv.Vistas[0].Nombre != "v_catalogo_publico" {
			t.Fatalf("vistas de cliente = %+v, esperaba solo v_catalogo_publico", lv.Vistas)
		}

		consRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "consultar",
			Arguments: map[string]any{"sql": "SELECT producto_id, nombre, precio_venta, disponible FROM farmacia.v_catalogo_publico ORDER BY producto_id", "limite": 3},
		})
		if err != nil || consRes.IsError {
			t.Fatalf("consultar catálogo público falló: %v", err)
		}
		var qc db.ResultadoConsulta
		if err := json.Unmarshal([]byte(consRes.Content[0].(*mcp.TextContent).Text), &qc); err != nil {
			t.Fatal(err)
		}
		if qc.NumFilas != 3 || !qc.Truncado || qc.LimiteAplicado != 3 {
			t.Fatalf("resultado inesperado: %+v", qc)
		}
		if _, esNumero := qc.Filas[0]["precio_venta"].(float64); !esNumero {
			t.Fatalf("esperaba precio_venta numérico en JSON, obtenido %T", qc.Filas[0]["precio_venta"])
		}

		// Intento de leer venta como cliente -> PostgreSQL lo rechaza sin filtrar contraseña ni DSN
		ventaRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "consultar",
			Arguments: map[string]any{"sql": "SELECT * FROM farmacia.venta LIMIT 1"},
		})
		if err == nil && !ventaRes.IsError {
			t.Fatalf("cliente pudo consultar farmacia.venta")
		}
		if ventaRes != nil && len(ventaRes.Content) > 0 {
			msg := ventaRes.Content[0].(*mcp.TextContent).Text
			if strings.Contains(msg, pwCliente) || strings.Contains(msg, "postgres://") {
				t.Fatalf("el error filtró credenciales: %s", msg)
			}
		}
	})

	// 2) Farmacéutico (token de servicio Medicina): lee inventario actual, no lee ventas
	t.Run("farmaceutico_svc_medicina_postgresql_real", func(t *testing.T) {
		tk := firmarTokenTest(t, "HS256", map[string]any{
			"rol": "farmaceutico", "user_id": "svc:medicina", "cliente_id": nil, "sucursal_id": nil, "servicio": "medicina", "exp": time.Now().Unix() + 300,
		}, secretoTest)
		sesion := conectarClienteTest(t, srv.URL+"/mcp", tk)
		defer sesion.Close()

		res, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "consultar",
			Arguments: map[string]any{"sql": "SELECT producto, sucursal, existencias FROM farmacia.v_inventario_actual ORDER BY producto_id, sucursal_id", "limite": 999},
		})
		if err != nil || res.IsError {
			t.Fatalf("consultar v_inventario_actual falló: %v", err)
		}
		var qc db.ResultadoConsulta
		_ = json.Unmarshal([]byte(res.Content[0].(*mcp.TextContent).Text), &qc)
		if qc.LimiteAplicado != 500 || qc.NumFilas == 0 {
			t.Fatalf("esperaba límite máximo 500 y filas > 0, obtenido %+v", qc)
		}

		ventaRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "consultar",
			Arguments: map[string]any{"sql": "SELECT * FROM farmacia.venta LIMIT 1"},
		})
		if err == nil && !ventaRes.IsError {
			t.Fatalf("farmacéutico pudo leer ventas")
		}
	})

	// 3) Gerente (token de servicio Marketing): explicar_consulta sin ANALYZE, lectura de ventas, usuario_app bloqueada
	t.Run("gerente_svc_marketing_postgresql_real", func(t *testing.T) {
		tk := firmarTokenTest(t, "HS256", map[string]any{
			"rol": "gerente", "user_id": "svc:marketing", "cliente_id": nil, "sucursal_id": nil, "servicio": "marketing", "exp": time.Now().Unix() + 300,
		}, secretoTest)
		sesion := conectarClienteTest(t, srv.URL+"/mcp", tk)
		defer sesion.Close()

		planRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "explicar_consulta",
			Arguments: map[string]any{"sql": "SELECT COUNT(*) FROM farmacia.venta"},
		})
		if err != nil || planRes.IsError {
			t.Fatalf("explicar_consulta gerente falló: %v", err)
		}
		var plan db.ResultadoPlan
		_ = json.Unmarshal([]byte(planRes.Content[0].(*mcp.TextContent).Text), &plan)
		if len(plan.Plan) == 0 || !strings.HasPrefix(plan.SQLEjecutado, "EXPLAIN (FORMAT TEXT)") {
			t.Fatalf("plan inesperado: %+v", plan)
		}

		// usuario_app bloqueada incluso para gerente
		authRes, err := sesion.CallTool(context.Background(), &mcp.CallToolParams{
			Name:      "consultar",
			Arguments: map[string]any{"sql": "SELECT * FROM farmacia.usuario_app"},
		})
		if err == nil && !authRes.IsError {
			t.Fatalf("gerente pudo leer usuario_app")
		}
	})
}
