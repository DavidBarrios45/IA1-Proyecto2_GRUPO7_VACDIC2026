package indice

import "testing"

func TestContienePalabras(t *testing.T) {
	pagos := "Formas de pago. - Efectivo. - Tarjeta de débito y de crédito. No se aceptan cheques."
	horarios := "Horarios y sucursales. | Sucursal | Horario | Todas las sucursales abren de 9:00 a 14:00."
	casos := []struct {
		texto, consulta string
		esperado        bool
	}{
		{pagos, "¿Aceptan tarjeta?", true},
		{pagos, "pagos tarjetas", true},
		{pagos, "métodos de pago", true},
		{horarios, "¿A qué hora abren?", true},
		{pagos, "¿Aceptan tarjeta de regalo?", false},
		{pagos, "¿Aceptan criptomonedas?", false},
		{pagos, "¿Aceptan?", false}, // sin palabras importantes
	}
	for _, c := range casos {
		if obtenido := contienePalabras(c.texto, c.consulta); obtenido != c.esperado {
			t.Errorf("contienePalabras(%q) = %v, se esperaba %v", c.consulta, obtenido, c.esperado)
		}
	}
}
