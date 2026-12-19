// Package autenticacion valida el JWT de cada petición HTTP según el contrato de Robotín.
package autenticacion

import (
	"context"       // para pasar la identidad al handler MCP
	"encoding/json" // para escribir las respuestas de error en JSON
	"errors"        // para comparar con errores concretos (p. ej. token expirado)
	"net/http"      // middleware HTTP estándar
	"strings"       // para partir el encabezado Authorization
	"time"          // para la holgura de reloj

	"github.com/golang-jwt/jwt/v5" // librería JWT oficial de Go
)

// RolesPermitidos son los roles que pueden usar el servidor de Soporte (los tres).
var RolesPermitidos = map[string]bool{"cliente": true, "farmaceutico": true, "gerente": true}

// campos del token
type Claims struct {
	Rol                  string `json:"rol"`                // cliente | farmaceutico | gerente
	UserID               string `json:"user_id"`            // identificador del usuario autenticado
	ClienteID            *int64 `json:"cliente_id"`         // entero o null
	SucursalID           *int64 `json:"sucursal_id"`        // entero o null
	Servicio             string `json:"servicio,omitempty"` // solo en tokens de servicio
	jwt.RegisteredClaims        // aporta el campo exp (expiración)
}

// claveContexto es la clave privada bajo la que viaja la identidad ya validada.
// Es un tipo propio (no un string) para que nadie más pueda colisionar con ella.
type claveContexto struct{}

// ConIdentidad guarda los claims validados en el contexto de la petición.
func ConIdentidad(ctx context.Context, c *Claims) context.Context {
	return context.WithValue(ctx, claveContexto{}, c)
}

// Identidad recupera los claims validados desde el contexto (los pone el middleware).
// El segundo valor es falso si la petición no pasó por la autenticación.
func Identidad(ctx context.Context) (*Claims, bool) {
	c, ok := ctx.Value(claveContexto{}).(*Claims)
	return c, ok
}

// Middleware envuelve al handler MCP y aplica el contrato JWT antes de dejar pasar.
type Middleware struct {
	siguiente http.Handler    // el handler MCP real
	secreto   string          // secreto HS256 compartido por el grupo
	origenes  map[string]bool // orígenes aceptados en el encabezado Origin
}

// Nuevo crea el middleware; exige un secreto de al menos 32 caracteres.
func Nuevo(siguiente http.Handler, secreto string, origenes map[string]bool) (*Middleware, error) {
	if len(secreto) < 32 {
		return nil, errors.New("defina JWT_SECRET con un mínimo de 32 caracteres")
	}
	return &Middleware{siguiente: siguiente, secreto: secreto, origenes: origenes}, nil
}

// ServeHTTP aplica las verificaciones en el orden del contrato (Origin, token, claims, rol).
func (m *Middleware) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	// 1. Si viene Origin y no está en la lista, se rechaza (protege de DNS rebinding).
	if origen := r.Header.Get("Origin"); origen != "" && !m.origenes[origen] {
		escribirError(w, http.StatusForbidden, "origen_no_permitido")
		return
	}
	// 2. Debe existir "Authorization: Bearer <token>".
	esquema, token, _ := strings.Cut(r.Header.Get("Authorization"), " ")
	token = strings.TrimSpace(token)
	if !strings.EqualFold(esquema, "bearer") || token == "" {
		escribirError(w, http.StatusUnauthorized, "token_ausente")
		return
	}
	// 3. Verifica algoritmo HS256, firma y expiración (con 30 s de holgura).
	claims := &Claims{}
	_, err := jwt.ParseWithClaims(token, claims, func(*jwt.Token) (any, error) {
		return []byte(m.secreto), nil // la clave de verificación es el secreto compartido
	}, jwt.WithValidMethods([]string{"HS256"}), jwt.WithLeeway(30*time.Second), jwt.WithExpirationRequired())
	if err != nil {
		// Un token vencido tiene su propio código; cualquier otro fallo es token_invalido.
		if errors.Is(err, jwt.ErrTokenExpired) {
			escribirError(w, http.StatusUnauthorized, "token_expirado")
		} else {
			escribirError(w, http.StatusUnauthorized, "token_invalido")
		}
		return
	}
	// 4. Los claims deben ser coherentes con el rol.
	if err := validarClaims(claims); err != nil {
		escribirError(w, http.StatusUnauthorized, "token_invalido")
		return
	}
	// 5. Soporte no recibe tokens de servicio (Medicina/Marketing los emiten hacia Base de datos).
	if claims.Servicio != "" || !RolesPermitidos[claims.Rol] {
		escribirError(w, http.StatusForbidden, "rol_no_permitido")
		return
	}
	// Identidad válida: se adjunta al contexto para que las tools la lean (p. ej.
	// reindexar_catalogo solo la permite el rol gerente) y se deja pasar al handler.
	r = r.WithContext(ConIdentidad(r.Context(), claims))
	m.siguiente.ServeHTTP(w, r)
}

// validarClaims replica las reglas por rol del contrato (sección 3).
func validarClaims(c *Claims) error {
	// user_id es texto no vacío.
	if strings.TrimSpace(c.UserID) == "" {
		return errors.New("user_id vacío")
	}
	// cliente_id y sucursal_id, si vienen, son enteros positivos dentro de rango.
	for _, id := range []*int64{c.ClienteID, c.SucursalID} {
		if id != nil && (*id < 1 || *id > 2147483647) {
			return errors.New("identificador fuera de rango")
		}
	}
	tieneCliente := c.ClienteID != nil   // ¿trae cliente_id?
	tieneSucursal := c.SucursalID != nil // ¿trae sucursal_id?
	// Token de servicio: solo Medicina y Marketing, sin cliente_id ni sucursal_id.
	if c.Servicio != "" {
		firma := c.Servicio + "|" + c.Rol + "|" + c.UserID
		if (firma != "medicina|farmaceutico|svc:medicina" && firma != "marketing|gerente|svc:marketing") || tieneCliente || tieneSucursal {
			return errors.New("token de servicio inválido")
		}
		return nil
	}
	// Token de sesión: cada rol exige su combinación de identificadores.
	switch c.Rol {
	case "cliente":
		if !tieneCliente || tieneSucursal {
			return errors.New("cliente exige cliente_id y no lleva sucursal_id")
		}
	case "farmaceutico":
		if tieneCliente || !tieneSucursal {
			return errors.New("farmaceutico exige sucursal_id y no lleva cliente_id")
		}
	case "gerente":
		if tieneCliente || tieneSucursal {
			return errors.New("gerente no lleva cliente_id ni sucursal_id")
		}
	default:
		return errors.New("rol inválido")
	}
	return nil
}

// escribirError responde en JSON con el formato del contrato ({"error","detalle"}).
func escribirError(w http.ResponseWriter, estado int, codigo string) {
	// Las respuestas 401 llevan además el encabezado WWW-Authenticate.
	if estado == http.StatusUnauthorized {
		w.Header().Set("WWW-Authenticate", `Bearer realm="robotin"`)
	}
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(estado)
	// El detalle es genérico: nunca expone el token, el secreto ni rutas internas.
	detalle := "Acceso no permitido."
	if estado == http.StatusUnauthorized {
		detalle = "Autenticación requerida o inválida."
	}
	_ = json.NewEncoder(w).Encode(map[string]string{"error": codigo, "detalle": detalle})
}
