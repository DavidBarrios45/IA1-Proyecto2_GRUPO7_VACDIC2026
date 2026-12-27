package indice

import (
	"strings" // prefijos de palabra
	"unicode" // separación en palabras
)

// similitudMinimaConPalabras evita aceptar un fragmento ajeno solo porque repite
// una palabra de la pregunta.
const similitudMinimaConPalabras = 0.5

// palabrasVacias no dicen de qué trata la pregunta: artículos, verbos genéricos y
// términos que casi cualquier consulta a la farmacia puede traer.
var palabrasVacias = conjunto(`a al algo como con cual cuales cuando cuanto de del donde el en es esta
este hay la las le lo los me mi para pero por puedo puede pueden que quien se si sin son su sus
tiene tienen un una uno y o hace hacen ofrece ofrecen acepta aceptan vende venden necesito quiero
sobre forma formas metodo metodos medio medios politica politicas farmacia farmacias robotin
ustedes servicio servicios`)

func conjunto(texto string) map[string]bool {
	m := map[string]bool{}
	for _, p := range strings.Fields(texto) {
		m[p] = true
	}
	return m
}

// palabras devuelve las palabras de un texto en minúsculas y sin tildes.
func palabras(texto string) []string {
	return strings.FieldsFunc(Normalizar(texto), func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsDigit(r)
	})
}

// sinPlural quita la terminación de plural cuando queda una raíz reconocible.
func sinPlural(palabra string) string {
	for _, fin := range []string{"es", "s"} {
		if raiz, hay := strings.CutSuffix(palabra, fin); hay && len(raiz) >= 4 {
			return raiz
		}
	}
	return palabra
}

// contienePalabras indica si cada palabra importante de la consulta inicia alguna
// palabra del texto ("hora" en "horario"). Sin palabras importantes, es falso.
func contienePalabras(texto, consulta string) bool {
	disponibles := palabras(texto)
	buscadas := 0
	for _, p := range palabras(consulta) {
		if len(p) <= 2 || palabrasVacias[p] {
			continue
		}
		buscadas++
		raiz := sinPlural(p)
		hallada := false
		for _, d := range disponibles {
			if strings.HasPrefix(d, raiz) {
				hallada = true
				break
			}
		}
		if !hallada {
			return false
		}
	}
	return buscadas > 0
}
