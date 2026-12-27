package servidor

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/modelcontextprotocol/go-sdk/mcp"

	"soporte/internal/indice"
)

func TestPrecioAceptaPresentacionEnProductoSinAproximar(t *testing.T) {
	dir := t.TempDir()
	csv := "producto,presentacion,categoria,laboratorio,precio_q,requiere_receta\n" +
		"Acetaminofén,tabletas 500 mg x 24,analgésico,Lab,10.00,no\n" +
		"Ibuprofeno,tabletas 400 mg x 20,analgésico,Lab,15.00,no\n"
	if err := os.WriteFile(filepath.Join(dir, "catalogo.csv"), []byte(csv), 0o600); err != nil {
		t.Fatalf("WriteFile: %v", err)
	}
	motor := &motorRAG{cfg: indice.Config{RutaDatos: dir}}

	res, err := motor.Precio("acetaminofén 500 mg", "")
	if err != nil {
		t.Fatalf("Precio: %v", err)
	}
	if len(res) != 1 || res[0].Campos[indice.ColPrecio] != "10.00" {
		t.Fatalf("esperaba 10.00 para 'acetaminofén 500 mg', obtuve %+v", res)
	}

	// Presentaciones o productos inventados siguen devolviendo vacío.
	for _, falso := range []string{"Ibuprofeno Extra Forte Max", "Ibuprofeno en jarabe de 1 litro", "Vibranium-X"} {
		res, err := motor.Precio(falso, "")
		if err != nil {
			t.Fatalf("Precio(%q): %v", falso, err)
		}
		if len(res) != 0 {
			t.Fatalf("esperaba vacío para %q, obtuve %+v", falso, res)
		}
	}
}

func TestPromptCompararProductosNoInduceConsejoMedico(t *testing.T) {
	req := &mcp.GetPromptRequest{
		Params: &mcp.GetPromptParams{
			Arguments: map[string]string{"producto_a": "Ibuprofeno", "producto_b": "Acetaminofén"},
		},
	}
	res, err := promptCompararProductos(context.Background(), req)
	if err != nil {
		t.Fatalf("promptCompararProductos: %v", err)
	}
	texto := strings.ToLower(res.Messages[0].Content.(*mcp.TextContent).Text)
	if !strings.Contains(texto, "no des indicaciones médicas") {
		t.Fatalf("el prompt debe prohibir indicaciones médicas: %s", texto)
	}
}
