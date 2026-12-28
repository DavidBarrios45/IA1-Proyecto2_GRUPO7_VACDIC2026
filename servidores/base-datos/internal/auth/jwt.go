package auth

import (
	"bytes"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"net/http"
	"strconv"
	"strings"
	"time"
)

const (
	// HolguraRelojSegundos permite hasta 30 segundos de desfase según contrato-jwt.md.
	HolguraRelojSegundos int64 = 30
	largoMinimoSecreto         = 32
	maxInt32             int64 = math.MaxInt32
)

type ctxKeyIdentidad struct{}

// Identidad representa los claims validados del JWT entrante.
type Identidad struct {
	Rol        string
	UserID     string
	ClienteID  *int32
	SucursalID *int32
	Servicio   string
}

// ErrorHTTP representa un rechazo estructurado 401/403 según contrato-jwt.md.
type ErrorHTTP struct {
	Status  int
	Codigo  string
	Detalle string
}

func (e *ErrorHTTP) Error() string {
	return fmt.Sprintf("%d %s: %s", e.Status, e.Codigo, e.Detalle)
}

// Validador verifica Origin y JWT HS256 siguiendo exactamente contrato-jwt.md.
type Validador struct {
	secreto  []byte
	origenes map[string]struct{}
	ahora    func() time.Time
}

// NuevoValidador crea un validador HS256. Exige JWT_SECRET de al menos 32 bytes.
func NuevoValidador(secreto string, origenesPermitidos []string) (*Validador, error) {
	if len(secreto) < largoMinimoSecreto {
		return nil, errors.New("JWT_SECRET debe tener al menos 32 caracteres")
	}
	origenes := make(map[string]struct{}, len(origenesPermitidos))
	for _, origen := range origenesPermitidos {
		limpio := strings.TrimSpace(origen)
		if limpio != "" {
			origenes[limpio] = struct{}{}
		}
	}
	return &Validador{
		secreto:  []byte(secreto),
		origenes: origenes,
		ahora:    time.Now,
	}, nil
}

// ConReloj permite fijar el reloj en pruebas unitarias.
func (v *Validador) ConReloj(ahora func() time.Time) {
	v.ahora = ahora
}

// IdentidadDesdeContexto extrae la identidad validada por el middleware.
func IdentidadDesdeContexto(ctx context.Context) (Identidad, bool) {
	id, ok := ctx.Value(ctxKeyIdentidad{}).(Identidad)
	return id, ok
}

// ConIdentidad inserta una identidad en el contexto (útil en pruebas internas).
func ConIdentidad(ctx context.Context, id Identidad) context.Context {
	return context.WithValue(ctx, ctxKeyIdentidad{}, id)
}

// Middleware protege cualquier http.Handler exigiendo Origin válido y JWT HS256.
func (v *Validador) Middleware(siguiente http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if origen := r.Header.Get("Origin"); origen != "" {
			if _, ok := v.origenes[origen]; !ok {
				escribirError(w, http.StatusForbidden, "origen_no_permitido", "Acceso no permitido.")
				return
			}
		}

		cabecera := r.Header.Get("Authorization")
		esquema, token, encontrado := strings.Cut(cabecera, " ")
		if !encontrado || !strings.EqualFold(esquema, "Bearer") || strings.TrimSpace(token) == "" {
			escribirError(w, http.StatusUnauthorized, "token_ausente", "Autenticación requerida o inválida.")
			return
		}

		identidad, err := v.ValidarToken(strings.TrimSpace(token))
		if err != nil {
			var errHTTP *ErrorHTTP
			if errors.As(err, &errHTTP) {
				escribirError(w, errHTTP.Status, errHTTP.Codigo, errHTTP.Detalle)
				return
			}
			escribirError(w, http.StatusUnauthorized, "token_invalido", "Autenticación requerida o inválida.")
			return
		}

		ctx := ConIdentidad(r.Context(), identidad)
		siguiente.ServeHTTP(w, r.WithContext(ctx))
	})
}

// ValidarToken verifica formato, algoritmo HS256, firma, exp y coherencia de claims.
func (v *Validador) ValidarToken(token string) (Identidad, error) {
	partes := strings.Split(token, ".")
	if len(partes) != 3 {
		return Identidad{}, errInvalido()
	}

	cabeceraBytes, err := base64.RawURLEncoding.DecodeString(partes[0])
	if err != nil {
		return Identidad{}, errInvalido()
	}
	var cabecera struct {
		Alg string `json:"alg"`
	}
	if err := json.Unmarshal(cabeceraBytes, &cabecera); err != nil || cabecera.Alg != "HS256" {
		return Identidad{}, errInvalido()
	}

	firmaRecibida, err := base64.RawURLEncoding.DecodeString(partes[2])
	if err != nil {
		return Identidad{}, errInvalido()
	}
	mac := hmac.New(sha256.New, v.secreto)
	mac.Write([]byte(partes[0]))
	mac.Write([]byte("."))
	mac.Write([]byte(partes[1]))
	if !hmac.Equal(firmaRecibida, mac.Sum(nil)) {
		return Identidad{}, errInvalido()
	}

	cuerpoBytes, err := base64.RawURLEncoding.DecodeString(partes[1])
	if err != nil {
		return Identidad{}, errInvalido()
	}
	var crudos map[string]json.RawMessage
	dec := json.NewDecoder(bytes.NewReader(cuerpoBytes))
	dec.UseNumber()
	if err := dec.Decode(&crudos); err != nil || crudos == nil {
		return Identidad{}, errInvalido()
	}

	for _, requerido := range []string{"rol", "user_id", "cliente_id", "sucursal_id", "exp"} {
		if _, existe := crudos[requerido]; !existe {
			return Identidad{}, errInvalido()
		}
	}

	exp, ok := parseEnteroStrict(crudos["exp"])
	if !ok {
		return Identidad{}, errInvalido()
	}
	if exp+HolguraRelojSegundos < v.ahora().Unix() {
		return Identidad{}, &ErrorHTTP{
			Status:  http.StatusUnauthorized,
			Codigo:  "token_expirado",
			Detalle: "Autenticación requerida o inválida.",
		}
	}

	rol, ok := parseTextoStrict(crudos["rol"])
	if !ok {
		return Identidad{}, errInvalido()
	}
	userID, ok := parseTextoStrict(crudos["user_id"])
	if !ok || strings.TrimSpace(userID) == "" {
		return Identidad{}, errInvalido()
	}

	clienteID, ok := parseIDOpcional(crudos["cliente_id"])
	if !ok {
		return Identidad{}, errInvalido()
	}
	sucursalID, ok := parseIDOpcional(crudos["sucursal_id"])
	if !ok {
		return Identidad{}, errInvalido()
	}

	var servicio string
	if rawServicio, tieneServicio := crudos["servicio"]; tieneServicio {
		var okSvc bool
		servicio, okSvc = parseTextoStrict(rawServicio)
		if !okSvc || clienteID != nil || sucursalID != nil {
			return Identidad{}, errInvalido()
		}
		if !esServicioValido(servicio, rol, userID) {
			return Identidad{}, errInvalido()
		}
		return Identidad{
			Rol:      rol,
			UserID:   userID,
			Servicio: servicio,
		}, nil
	}

	switch rol {
	case "cliente":
		if clienteID == nil || sucursalID != nil {
			return Identidad{}, errInvalido()
		}
	case "farmaceutico":
		if clienteID != nil || sucursalID == nil {
			return Identidad{}, errInvalido()
		}
	case "gerente":
		if clienteID != nil || sucursalID != nil {
			return Identidad{}, errInvalido()
		}
	default:
		return Identidad{}, errInvalido()
	}

	return Identidad{
		Rol:        rol,
		UserID:     userID,
		ClienteID:  clienteID,
		SucursalID: sucursalID,
	}, nil
}

func esServicioValido(servicio, rol, userID string) bool {
	return (servicio == "medicina" && rol == "farmaceutico" && userID == "svc:medicina") ||
		(servicio == "marketing" && rol == "gerente" && userID == "svc:marketing")
}

func parseTextoStrict(raw json.RawMessage) (string, bool) {
	if bytes.Equal(bytes.TrimSpace(raw), []byte("null")) {
		return "", false
	}
	var s string
	if err := json.Unmarshal(raw, &s); err != nil {
		return "", false
	}
	return s, true
}

func parseEnteroStrict(raw json.RawMessage) (int64, bool) {
	trimmed := bytes.TrimSpace(raw)
	if len(trimmed) == 0 || bytes.Equal(trimmed, []byte("null")) || trimmed[0] == '"' {
		return 0, false
	}
	val, err := strconv.ParseInt(string(trimmed), 10, 64)
	if err != nil {
		return 0, false
	}
	return val, true
}

func parseIDOpcional(raw json.RawMessage) (*int32, bool) {
	trimmed := bytes.TrimSpace(raw)
	if bytes.Equal(trimmed, []byte("null")) {
		return nil, true
	}
	val, ok := parseEnteroStrict(trimmed)
	if !ok || val < 1 || val > maxInt32 {
		return nil, false
	}
	id := int32(val)
	return &id, true
}

func errInvalido() *ErrorHTTP {
	return &ErrorHTTP{
		Status:  http.StatusUnauthorized,
		Codigo:  "token_invalido",
		Detalle: "Autenticación requerida o inválida.",
	}
}

func escribirError(w http.ResponseWriter, status int, codigo, detalle string) {
	if status == http.StatusUnauthorized {
		w.Header().Set("WWW-Authenticate", `Bearer realm="robotin"`)
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(struct {
		Error   string `json:"error"`
		Detalle string `json:"detalle"`
	}{
		Error:   codigo,
		Detalle: detalle,
	})
}
