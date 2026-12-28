package indice

import "testing"

func TestCoincidePresentacion(t *testing.T) {
	casos := []struct {
		catalogo, pedida string
		esperado         bool
	}{
		{"tabletas 500 mg x 24", "", true},
		{"tabletas 500 mg x 24", "500 mg", true},
		{"tabletas 500 mg x 24", "500mg", true},
		{"tabletas 500 mg x 24", "tabletas de 500 mg", true},
		{"cápsulas 20 mg x 14", "Capsulas 20 MG", true},
		{"sobre 1 L", "1 L", true},
		{"tabletas 500 mg x 100", "100 mg", false},
		{"tabletas 500 mg x 24", "50 mg", false},
		{"tabletas 400 mg x 20", "jarabe de 1 litro", false},
		{"tabletas 500 mg x 24", "jarabe", false},
		{"tabletas 500 mg x 24", "de", false},
	}
	for _, c := range casos {
		if obtenido := CoincidePresentacion(c.catalogo, c.pedida); obtenido != c.esperado {
			t.Errorf("CoincidePresentacion(%q, %q) = %v", c.catalogo, c.pedida, obtenido)
		}
	}
}
