package db

import "testing"

func TestValidarSelectUnico(t *testing.T) {
	validas := []struct {
		nombre   string
		sql      string
		esperado string
	}{
		{
			nombre:   "select simple",
			sql:      "SELECT * FROM farmacia.v_catalogo_publico LIMIT 10",
			esperado: "SELECT * FROM farmacia.v_catalogo_publico LIMIT 10",
		},
		{
			nombre:   "select con punto y coma final y espacios",
			sql:      "  SELECT nombre, precio_venta FROM farmacia.v_catalogo_publico;  -- fin\n",
			esperado: "SELECT nombre, precio_venta FROM farmacia.v_catalogo_publico",
		},
		{
			nombre:   "with cte y join",
			sql:      "WITH top_prod AS (SELECT producto_id FROM farmacia.producto) SELECT * FROM top_prod",
			esperado: "WITH top_prod AS (SELECT producto_id FROM farmacia.producto) SELECT * FROM top_prod",
		},
		{
			nombre:   "palabra prohibida dentro de literal o comentario",
			sql:      "/* DELETE FROM venta */ SELECT nombre FROM farmacia.v_catalogo_publico WHERE nombre <> 'DROP TABLE; COMMIT'",
			esperado: "/* DELETE FROM venta */ SELECT nombre FROM farmacia.v_catalogo_publico WHERE nombre <> 'DROP TABLE; COMMIT'",
		},
		{
			nombre:   "identificador entre comillas con nombre reservado",
			sql:      `SELECT "update" FROM farmacia.v_catalogo_publico`,
			esperado: `SELECT "update" FROM farmacia.v_catalogo_publico`,
		},
	}

	for _, c := range validas {
		t.Run("valida_"+c.nombre, func(t *testing.T) {
			limpio, err := ValidarSelectUnico(c.sql)
			if err != nil {
				t.Fatalf("esperaba SQL válido, error: %v", err)
			}
			if limpio != c.esperado {
				t.Fatalf("limpio = %q, esperaba %q", limpio, c.esperado)
			}
		})
	}

	invalidas := []struct {
		nombre string
		sql    string
	}{
		{nombre: "vacia", sql: "   -- solo comentario"},
		{nombre: "insert", sql: "INSERT INTO farmacia.sucursal (nombre) VALUES ('X')"},
		{nombre: "update", sql: "UPDATE farmacia.producto SET precio_venta = 1"},
		{nombre: "delete", sql: "DELETE FROM farmacia.venta"},
		{nombre: "drop", sql: "DROP TABLE farmacia.venta"},
		{nombre: "dos sentencias", sql: "SELECT 1; SELECT 2"},
		{nombre: "escape con commit", sql: "SELECT 1; COMMIT; DELETE FROM farmacia.venta"},
		{nombre: "cte modificadora", sql: "WITH x AS (DELETE FROM farmacia.venta RETURNING *) SELECT * FROM x"},
		{nombre: "select into", sql: "SELECT * INTO tmp_copia FROM farmacia.venta"},
		{nombre: "for update", sql: "SELECT * FROM farmacia.v_catalogo_publico FOR UPDATE"},
		{nombre: "set transaction", sql: "SET TRANSACTION READ WRITE"},
		{nombre: "explain analyze directo", sql: "EXPLAIN ANALYZE SELECT 1"},
		{nombre: "copy", sql: "COPY farmacia.venta TO '/tmp/out.csv'"},
		{nombre: "bloque do", sql: "DO $$ BEGIN RAISE NOTICE 'hola'; END $$"},
		{nombre: "comentario sin cerrar", sql: "SELECT 1 /* abierto"},
	}

	for _, c := range invalidas {
		t.Run("invalida_"+c.nombre, func(t *testing.T) {
			if _, err := ValidarSelectUnico(c.sql); err == nil {
				t.Fatalf("esperaba rechazo para %q", c.sql)
			}
		})
	}
}
