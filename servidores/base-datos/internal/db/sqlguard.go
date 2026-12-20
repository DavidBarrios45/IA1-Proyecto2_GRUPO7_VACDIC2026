package db

import (
	"errors"
	"fmt"
	"strings"
	"unicode"
)

const largoMaximoSQL = 16384

var palabrasProhibidas = map[string]struct{}{
	"INSERT":     {},
	"UPDATE":     {},
	"DELETE":     {},
	"MERGE":      {},
	"UPSERT":     {},
	"DROP":       {},
	"ALTER":      {},
	"CREATE":     {},
	"TRUNCATE":   {},
	"REPLACE":    {},
	"GRANT":      {},
	"REVOKE":     {},
	"COMMIT":     {},
	"ROLLBACK":   {},
	"SAVEPOINT":  {},
	"RELEASE":    {},
	"BEGIN":      {},
	"START":      {},
	"SET":        {},
	"RESET":      {},
	"SHOW":       {},
	"COPY":       {},
	"CALL":       {},
	"DO":         {},
	"EXECUTE":    {},
	"PREPARE":    {},
	"DEALLOCATE": {},
	"LOCK":       {},
	"VACUUM":     {},
	"ANALYZE":    {},
	"EXPLAIN":    {},
	"REINDEX":    {},
	"CLUSTER":    {},
	"COMMENT":    {},
	"DISCARD":    {},
	"LISTEN":     {},
	"NOTIFY":     {},
	"UNLISTEN":   {},
	"INTO":       {},
}

// ValidarSelectUnico verifica que el SQL contenga exactamente una sentencia SELECT (o WITH ... SELECT)
// sin instrucciones de escritura, DDL, control transaccional ni palabras prohibidas fuera de literales.
// Devuelve la sentencia limpia sin punto y coma final.
func ValidarSelectUnico(sqlOriginal string) (string, error) {
	limpio := strings.TrimSpace(sqlOriginal)
	if limpio == "" {
		return "", errors.New("la consulta SQL no puede estar vacía")
	}
	if len(limpio) > largoMaximoSQL {
		return "", errors.New("la consulta SQL supera el tamaño máximo permitido")
	}

	palabras, finSinPuntoYComa, err := escanearTokensSQL(limpio)
	if err != nil {
		return "", err
	}
	if len(palabras) == 0 {
		return "", errors.New("la consulta SQL no contiene instrucciones ejecutables")
	}

	primera := palabras[0]
	if primera != "SELECT" && primera != "WITH" {
		return "", fmt.Errorf("solo se permiten consultas SELECT (se recibió %s)", primera)
	}

	for i, palabra := range palabras {
		if _, prohibida := palabrasProhibidas[palabra]; prohibida {
			return "", fmt.Errorf("instrucción o cláusula no permitida en modo solo lectura: %s", palabra)
		}
		if palabra == "FOR" && i+1 < len(palabras) {
			siguiente := palabras[i+1]
			if siguiente == "UPDATE" || siguiente == "SHARE" || siguiente == "NO" || siguiente == "KEY" {
				return "", errors.New("no se permiten bloqueos de filas (FOR UPDATE / FOR SHARE) en modo solo lectura")
			}
		}
	}

	return strings.TrimSpace(limpio[:finSinPuntoYComa]), nil
}

// escanearTokensSQL recorre la consulta respetando literales ('...'), identificadores ("..."),
// etiquetas dólar ($tag$...$tag$) y comentarios (-- y /* ... */), verificando que no haya
// más de una sentencia separada por ';'.
func escanearTokensSQL(s string) ([]string, int, error) {
	var palabras []string
	n := len(s)
	vioPuntoYComa := false
	finSentencia := n

	i := 0
	for i < n {
		c := s[i]

		// Espacios
		if unicode.IsSpace(rune(c)) {
			i++
			continue
		}

		// Comentario de línea --
		if c == '-' && i+1 < n && s[i+1] == '-' {
			i += 2
			for i < n && s[i] != '\n' {
				i++
			}
			continue
		}

		// Comentario de bloque /* ... */ (anidable en PostgreSQL)
		if c == '/' && i+1 < n && s[i+1] == '*' {
			profundidad := 1
			i += 2
			for i < n && profundidad > 0 {
				if s[i] == '/' && i+1 < n && s[i+1] == '*' {
					profundidad++
					i += 2
					continue
				}
				if s[i] == '*' && i+1 < n && s[i+1] == '/' {
					profundidad--
					i += 2
					continue
				}
				i++
			}
			if profundidad > 0 {
				return nil, 0, errors.New("comentario de bloque sin cerrar en la consulta SQL")
			}
			continue
		}

		if vioPuntoYComa {
			return nil, 0, errors.New("solo se permite una única sentencia SELECT por llamada")
		}

		// Punto y coma
		if c == ';' {
			vioPuntoYComa = true
			finSentencia = i
			i++
			continue
		}

		// Literal de texto '...'
		if c == '\'' {
			i++
			cerrado := false
			for i < n {
				if s[i] == '\'' {
					if i+1 < n && s[i+1] == '\'' {
						i += 2
						continue
					}
					i++
					cerrado = true
					break
				}
				i++
			}
			if !cerrado {
				return nil, 0, errors.New("cadena de texto sin cerrar en la consulta SQL")
			}
			continue
		}

		// Identificador entre comillas dobles "..."
		if c == '"' {
			i++
			cerrado := false
			for i < n {
				if s[i] == '"' {
					if i+1 < n && s[i+1] == '"' {
						i += 2
						continue
					}
					i++
					cerrado = true
					break
				}
				i++
			}
			if !cerrado {
				return nil, 0, errors.New("identificador entre comillas sin cerrar en la consulta SQL")
			}
			continue
		}

		// Literal dollar-quoted $$...$$ o $tag$...$tag$
		if c == '$' {
			if finTag := leerFinTagDolar(s, i); finTag > i {
				tag := s[i:finTag]
				cierre := strings.Index(s[finTag:], tag)
				if cierre < 0 {
					return nil, 0, errors.New("literal delimitado por $ sin cerrar en la consulta SQL")
				}
				i = finTag + cierre + len(tag)
				continue
			}
		}

		// Palabra clave o identificador sin comillas
		if esInicioIdentificador(c) {
			inicio := i
			i++
			for i < n && esContinuacionIdentificador(s[i]) {
				i++
			}
			palabras = append(palabras, strings.ToUpper(s[inicio:i]))
			continue
		}

		i++
	}

	return palabras, finSentencia, nil
}

func leerFinTagDolar(s string, inicio int) int {
	n := len(s)
	j := inicio + 1
	if j < n && s[j] == '$' {
		return j + 1
	}
	if j >= n || (!((s[j] >= 'a' && s[j] <= 'z') || (s[j] >= 'A' && s[j] <= 'Z') || s[j] == '_')) {
		return inicio
	}
	j++
	for j < n {
		c := s[j]
		if c == '$' {
			return j + 1
		}
		if !((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_') {
			return inicio
		}
		j++
	}
	return inicio
}

func esInicioIdentificador(c byte) bool {
	return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c == '_'
}

func esContinuacionIdentificador(c byte) bool {
	return esInicioIdentificador(c) || (c >= '0' && c <= '9')
}
