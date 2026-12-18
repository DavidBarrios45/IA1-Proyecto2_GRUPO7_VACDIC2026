package auth

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"testing"
	"time"
)

const secretoPrueba = "secreto-local-de-pruebas-base-datos-012345"

func firmarPrueba(t *testing.T, alg string, claims map[string]any, secreto string) string {
	t.Helper()
	cab, err := json.Marshal(map[string]string{"alg": alg, "typ": "JWT"})
	if err != nil {
		t.Fatal(err)
	}
	cuerpo, err := json.Marshal(claims)
	if err != nil {
		t.Fatal(err)
	}
	encCab := base64.RawURLEncoding.EncodeToString(cab)
	encCuerpo := base64.RawURLEncoding.EncodeToString(cuerpo)
	datos := encCab + "." + encCuerpo
	mac := hmac.New(sha256.New, []byte(secreto))
	mac.Write([]byte(datos))
	firma := base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
	return datos + "." + firma
}

func TestValidarToken_CasosContrato(t *testing.T) {
	val, err := NuevoValidador(secretoPrueba, nil)
	if err != nil {
		t.Fatalf("validador inesperado: %v", err)
	}
	ahora := time.Unix(1_700_000_000, 0)
	val.ConReloj(func() time.Time { return ahora })

	casosValidos := []struct {
		nombre string
		claims map[string]any
		rol    string
	}{
		{
			nombre: "cliente",
			claims: map[string]any{"rol": "cliente", "user_id": "12", "cliente_id": 15, "sucursal_id": nil, "exp": ahora.Unix() + 120},
			rol:    "cliente",
		},
		{
			nombre: "farmaceutico",
			claims: map[string]any{"rol": "farmaceutico", "user_id": "3", "cliente_id": nil, "sucursal_id": 2, "exp": ahora.Unix() + 120},
			rol:    "farmaceutico",
		},
		{
			nombre: "gerente",
			claims: map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": ahora.Unix() + 120},
			rol:    "gerente",
		},
		{
			nombre: "servicio medicina",
			claims: map[string]any{"rol": "farmaceutico", "user_id": "svc:medicina", "cliente_id": nil, "sucursal_id": nil, "servicio": "medicina", "exp": ahora.Unix() + 120},
			rol:    "farmaceutico",
		},
		{
			nombre: "servicio marketing",
			claims: map[string]any{"rol": "gerente", "user_id": "svc:marketing", "cliente_id": nil, "sucursal_id": nil, "servicio": "marketing", "exp": ahora.Unix() + 120},
			rol:    "gerente",
		},
	}

	for _, c := range casosValidos {
		t.Run("valido_"+c.nombre, func(t *testing.T) {
			tk := firmarPrueba(t, "HS256", c.claims, secretoPrueba)
			id, err := val.ValidarToken(tk)
			if err != nil {
				t.Fatalf("esperaba token válido, error: %v", err)
			}
			if id.Rol != c.rol {
				t.Fatalf("rol = %q, esperaba %q", id.Rol, c.rol)
			}
		})
	}

	casosInvalidos := []struct {
		nombre string
		token  string
		codigo string
	}{
		{
			nombre: "alg none",
			token:  firmarPrueba(t, "none", map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": ahora.Unix() + 120}, secretoPrueba),
			codigo: "token_invalido",
		},
		{
			nombre: "otro secreto",
			token:  firmarPrueba(t, "HS256", map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": ahora.Unix() + 120}, "otro-secreto-completamente-distinto-123456"),
			codigo: "token_invalido",
		},
		{
			nombre: "expirado fuera de holgura",
			token:  firmarPrueba(t, "HS256", map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": ahora.Unix() - 31}, secretoPrueba),
			codigo: "token_expirado",
		},
		{
			nombre: "cliente sin cliente_id",
			token:  firmarPrueba(t, "HS256", map[string]any{"rol": "cliente", "user_id": "12", "cliente_id": nil, "sucursal_id": nil, "exp": ahora.Unix() + 120}, secretoPrueba),
			codigo: "token_invalido",
		},
		{
			nombre: "farmaceutico sin sucursal_id ni servicio",
			token:  firmarPrueba(t, "HS256", map[string]any{"rol": "farmaceutico", "user_id": "3", "cliente_id": nil, "sucursal_id": nil, "exp": ahora.Unix() + 120}, secretoPrueba),
			codigo: "token_invalido",
		},
		{
			nombre: "gerente con sucursal_id",
			token:  firmarPrueba(t, "HS256", map[string]any{"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": 2, "exp": ahora.Unix() + 120}, secretoPrueba),
			codigo: "token_invalido",
		},
		{
			nombre: "servicio no reconocido",
			token:  firmarPrueba(t, "HS256", map[string]any{"rol": "gerente", "user_id": "svc:citas", "cliente_id": nil, "sucursal_id": nil, "servicio": "citas", "exp": ahora.Unix() + 120}, secretoPrueba),
			codigo: "token_invalido",
		},
		{
			nombre: "falta claim null requerido",
			token:  firmarPrueba(t, "HS256", map[string]any{"rol": "gerente", "user_id": "1", "exp": ahora.Unix() + 120}, secretoPrueba),
			codigo: "token_invalido",
		},
	}

	for _, c := range casosInvalidos {
		t.Run("invalido_"+c.nombre, func(t *testing.T) {
			_, err := val.ValidarToken(c.token)
			if err == nil {
				t.Fatalf("esperaba error %s", c.codigo)
			}
			errHTTP, ok := err.(*ErrorHTTP)
			if !ok || errHTTP.Codigo != c.codigo {
				t.Fatalf("error = %v, esperaba código %s", err, c.codigo)
			}
		})
	}
}

func TestHolguraExpiracion(t *testing.T) {
	val, err := NuevoValidador(secretoPrueba, nil)
	if err != nil {
		t.Fatal(err)
	}
	ahora := time.Unix(1_700_000_000, 0)
	val.ConReloj(func() time.Time { return ahora })

	tkEnHolgura := firmarPrueba(t, "HS256", map[string]any{
		"rol": "gerente", "user_id": "1", "cliente_id": nil, "sucursal_id": nil, "exp": ahora.Unix() - 30,
	}, secretoPrueba)
	if _, err := val.ValidarToken(tkEnHolgura); err != nil {
		t.Fatalf("esperaba aceptación dentro de la holgura de 30s, error: %v", err)
	}
}
