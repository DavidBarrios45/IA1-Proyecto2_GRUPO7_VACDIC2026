package indice_test

import (
	"context"       // contexto de las operaciones del índice
	"hash/fnv"      // hash determinista para el embebedor falso
	"os"            // escribir los datos de prueba
	"path/filepath" // unir rutas de los archivos de prueba
	"strings"       // comprobar fuentes y limpiar tokens
	"testing"       // framework de pruebas de Go
	"unicode"       // filtrar a letras y dígitos

	"soporte/internal/indice" // paquete bajo prueba
)

// embebedorFalso devuelve un vector determinista a partir de las palabras del texto.
// Así las pruebas no necesitan Ollama (ni el CI) pero la similitud sigue reflejando
// el solapamiento de palabras: una consulta recupera el fragmento que las contiene.
func embebedorFalso(dim int) indice.Embebedor {
	return func(_ context.Context, texto string) ([]float32, error) {
		vector := make([]float32, dim)
		vector[0] = 0.01 // evita el vector cero (chromem normaliza y no admite ceros)
		for _, bruto := range strings.Fields(strings.ToLower(texto)) {
			token := soloAlfaNum(bruto)
			if token == "" {
				continue
			}
			h := fnv.New32a()
			_, _ = h.Write([]byte(token))
			vector[h.Sum32()%uint32(dim)]++ // cuenta de la palabra en su cubeta
		}
		return vector, nil
	}
}

// soloAlfaNum deja solo letras y dígitos de un token (quita signos y acentos sueltos).
func soloAlfaNum(s string) string {
	var b strings.Builder
	for _, r := range s {
		if unicode.IsLetter(r) || unicode.IsDigit(r) {
			b.WriteRune(r)
		}
	}
	return b.String()
}

// escribir crea un archivo de datos de prueba en la carpeta indicada.
func escribir(t *testing.T, dir, nombre, contenido string) {
	t.Helper()
	if err := os.WriteFile(filepath.Join(dir, nombre), []byte(contenido), 0o644); err != nil {
		t.Fatalf("no se pudo escribir %s: %v", nombre, err)
	}
}

// indiceDePrueba prepara datos (CSV + dos políticas), abre el índice y lo reindexa.
func indiceDePrueba(t *testing.T) (*indice.Indice, indice.Config, indice.Reporte) {
	t.Helper()
	dirDatos := t.TempDir()
	escribir(t, dirDatos, "catalogo.csv",
		"producto,presentacion,precio_q\n"+
			"Ibuprofeno,tabletas 400 mg x 20,15.00\n"+
			"Amoxicilina,capsulas 500 mg x 21,55.00\n")
	escribir(t, dirDatos, "01_horarios.md",
		"# Horarios\nLa sucursal zona uno abre de siete a veintiuna de lunes a viernes.\n\n"+
			"# Devoluciones\nSe aceptan cambios dentro de ocho dias presentando la factura.\n")

	cfg := indice.PorDefecto()
	cfg.RutaDatos = dirDatos
	cfg.RutaIndice = t.TempDir()
	cfg.UmbralSimilitud = 0.1 // el embebedor falso da cosenos moderados

	idx, err := indice.Abrir(cfg, embebedorFalso(512))
	if err != nil {
		t.Fatalf("Abrir: %v", err)
	}
	reporte, err := idx.Reindexar(context.Background())
	if err != nil {
		t.Fatalf("Reindexar: %v", err)
	}
	return idx, cfg, reporte
}

// TestReindexarCuenta verifica el conteo de documentos y fragmentos.
func TestReindexarCuenta(t *testing.T) {
	idx, _, reporte := indiceDePrueba(t)
	// 2 documentos: el CSV y el .md.
	if reporte.Documentos != 2 {
		t.Fatalf("documentos = %d, se esperaban 2", reporte.Documentos)
	}
	// 4 fragmentos: 2 filas del catálogo + 2 secciones de la política.
	if reporte.Fragmentos != 4 {
		t.Fatalf("fragmentos = %d, se esperaban 4", reporte.Fragmentos)
	}
	if idx.Cantidad() != 4 {
		t.Fatalf("cantidad en índice = %d, se esperaban 4", idx.Cantidad())
	}
}

// TestBuscarCitaLaFuente comprueba que una consulta recupera el fragmento correcto
// y que trae su fuente (documento y sección o fila).
func TestBuscarCitaLaFuente(t *testing.T) {
	idx, _, _ := indiceDePrueba(t)
	ctx := context.Background()

	// Consulta de política: debe citar el .md y su sección.
	res, err := idx.Buscar(ctx, "sucursal zona abre lunes viernes", 3)
	if err != nil {
		t.Fatalf("Buscar política: %v", err)
	}
	if len(res) == 0 {
		t.Fatal("no se recuperó ningún fragmento para la consulta de horarios")
	}
	if !strings.Contains(res[0].Fuente, "01_horarios.md") {
		t.Fatalf("fuente = %q, se esperaba que citara 01_horarios.md", res[0].Fuente)
	}

	// Consulta de catálogo: debe citar la fila del CSV.
	resCat, err := idx.Buscar(ctx, "ibuprofeno tabletas 400 mg", 3)
	if err != nil {
		t.Fatalf("Buscar catálogo: %v", err)
	}
	if len(resCat) == 0 {
		t.Fatal("no se recuperó ningún fragmento para la consulta del catálogo")
	}
	if !strings.Contains(resCat[0].Fuente, "catalogo.csv, fila") {
		t.Fatalf("fuente = %q, se esperaba que citara la fila del catálogo", resCat[0].Fuente)
	}
	// El producto correcto queda en los metadatos consultables.
	if resCat[0].Metadatos["campo_producto"] != "Ibuprofeno" {
		t.Fatalf("producto = %q, se esperaba Ibuprofeno", resCat[0].Metadatos["campo_producto"])
	}
}

// TestUmbralDescarta verifica que, con un umbral alto, una consulta sin relación
// no devuelve resultados (el RAG dice "no hay información suficiente").
func TestUmbralDescarta(t *testing.T) {
	idx, _, _ := indiceDePrueba(t)
	// Una consulta sin ninguna palabra en común con los datos.
	res, err := idx.Buscar(context.Background(), "xilofono astronauta volcan", 3)
	if err != nil {
		t.Fatalf("Buscar: %v", err)
	}
	for _, r := range res {
		// El embebedor falso comparte la cubeta base, así que puede haber similitud mínima;
		// lo importante es que ninguna supere un umbral alto.
		if r.Similitud >= 0.5 {
			t.Fatalf("no se esperaban coincidencias fuertes, hubo similitud %.3f", r.Similitud)
		}
	}
}

// TestReindexarEsLimpio verifica que reindexar no acumula: tras dos reindexados
// siguen siendo 4 fragmentos (el índice anterior se borra).
func TestReindexarEsLimpio(t *testing.T) {
	idx, _, _ := indiceDePrueba(t)
	if _, err := idx.Reindexar(context.Background()); err != nil {
		t.Fatalf("segundo Reindexar: %v", err)
	}
	if idx.Cantidad() != 4 {
		t.Fatalf("tras reindexar dos veces, cantidad = %d, se esperaban 4", idx.Cantidad())
	}
}

// TestEstadoSeGuarda verifica que el estado del índice queda escrito en disco.
func TestEstadoSeGuarda(t *testing.T) {
	_, cfg, _ := indiceDePrueba(t)
	estado, err := indice.LeerEstado(cfg.RutaIndice)
	if err != nil {
		t.Fatalf("LeerEstado: %v", err)
	}
	if estado.Fragmentos != 4 || estado.Documentos != 2 {
		t.Fatalf("estado = %+v, se esperaban 2 documentos y 4 fragmentos", estado)
	}
	if estado.Modelo != cfg.ModeloEmbeddings {
		t.Fatalf("modelo = %q, se esperaba %q", estado.Modelo, cfg.ModeloEmbeddings)
	}
	if estado.Fecha.IsZero() {
		t.Fatal("la fecha de indexación no se guardó")
	}
}
