package db

import (
	"context"
	"errors"
	"fmt"
	"math"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgtype"
)

const (
	TimeoutConsulta = 5 * time.Second
	LimiteDefecto   = 100
	LimiteMaximo    = 500
)

// VistaInfo describe una vista o tabla visible para el rol activo.
type VistaInfo struct {
	Nombre      string `json:"nombre"`
	Tipo        string `json:"tipo"`
	Descripcion string `json:"descripcion"`
}

// ColumnaInfo describe una columna de una vista o tabla visible.
type ColumnaInfo struct {
	Nombre      string `json:"nombre"`
	Tipo        string `json:"tipo"`
	Nulo        bool   `json:"nulo"`
	Descripcion string `json:"descripcion"`
}

// DescripcionVista agrupa el esquema completo y un ejemplo de consulta para una vista.
type DescripcionVista struct {
	Nombre          string        `json:"nombre"`
	Tipo            string        `json:"tipo"`
	Descripcion     string        `json:"descripcion"`
	Columnas        []ColumnaInfo `json:"columnas"`
	ConsultaEjemplo string        `json:"consulta_ejemplo"`
}

// ResultadoConsulta es la salida estructurada de la tool consultar.
type ResultadoConsulta struct {
	Columnas       []string         `json:"columnas"`
	Filas          []map[string]any `json:"filas"`
	NumFilas       int              `json:"num_filas"`
	LimiteAplicado int              `json:"limite_aplicado"`
	Truncado       bool             `json:"truncado"`
	SQLEjecutado   string           `json:"sql_ejecutado"`
}

// ResultadoPlan es la salida de explicar_consulta (EXPLAIN sin ANALYZE).
type ResultadoPlan struct {
	SQLEjecutado string   `json:"sql_ejecutado"`
	Plan         []string `json:"plan"`
}

// Consultor define las operaciones de solo lectura sobre la base de la farmacia.
type Consultor interface {
	ListarVistas(ctx context.Context, rol string) ([]VistaInfo, error)
	DescribirVista(ctx context.Context, rol, nombre string) (DescripcionVista, error)
	Consultar(ctx context.Context, rol, sqlTexto string, limite int) (ResultadoConsulta, error)
	ExplicarConsulta(ctx context.Context, rol, sqlTexto string) (ResultadoPlan, error)
}

// ConsultorPG ejecuta las operaciones contra PostgreSQL usando el pool del rol del JWT.
type ConsultorPG struct {
	pools *GestorPools
}

// NuevoConsultor crea un Consultor respaldado por GestorPools.
func NuevoConsultor(pools *GestorPools) *ConsultorPG {
	return &ConsultorPG{pools: pools}
}

func (c *ConsultorPG) ejecutarSoloLectura(
	ctx context.Context,
	rol string,
	fn func(ctx context.Context, tx pgx.Tx) error,
) error {
	pool, err := c.pools.PoolPorRol(ctx, rol)
	if err != nil {
		return err
	}
	cctx, cancel := context.WithTimeout(ctx, TimeoutConsulta)
	defer cancel()

	tx, err := pool.BeginTx(cctx, pgx.TxOptions{AccessMode: pgx.ReadOnly})
	if err != nil {
		return SanitizarErrorPG(err)
	}
	defer func() { _ = tx.Rollback(cctx) }()

	if _, err := tx.Exec(cctx, "SET LOCAL statement_timeout = '5000'"); err != nil {
		return SanitizarErrorPG(err)
	}
	if _, err := tx.Exec(cctx, "SET LOCAL search_path = farmacia, public"); err != nil {
		return SanitizarErrorPG(err)
	}

	return fn(cctx, tx)
}

func (c *ConsultorPG) ListarVistas(ctx context.Context, rol string) ([]VistaInfo, error) {
	vistas := []VistaInfo{}
	err := c.ejecutarSoloLectura(ctx, rol, func(cctx context.Context, tx pgx.Tx) error {
		rows, err := tx.Query(cctx, `
			SELECT
				c.relname AS nombre,
				CASE c.relkind
					WHEN 'v' THEN 'vista'
					WHEN 'm' THEN 'vista_materializada'
					ELSE 'tabla'
				END AS tipo,
				COALESCE(pg_catalog.obj_description(c.oid, 'pg_class'), '') AS descripcion
			FROM pg_catalog.pg_class c
			JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
			WHERE n.nspname = 'farmacia'
			  AND c.relkind IN ('r', 'p', 'v', 'm')
			  AND pg_catalog.has_table_privilege(current_user, c.oid, 'SELECT')
			ORDER BY CASE WHEN c.relkind IN ('v', 'm') THEN 0 ELSE 1 END, c.relname
		`)
		if err != nil {
			return SanitizarErrorPG(err)
		}
		defer rows.Close()

		for rows.Next() {
			var v VistaInfo
			if err := rows.Scan(&v.Nombre, &v.Tipo, &v.Descripcion); err != nil {
				return SanitizarErrorPG(err)
			}
			vistas = append(vistas, v)
		}
		if err := rows.Err(); err != nil {
			return SanitizarErrorPG(err)
		}
		return nil
	})
	return vistas, err
}

func (c *ConsultorPG) DescribirVista(ctx context.Context, rol, nombre string) (DescripcionVista, error) {
	limpio := strings.TrimSpace(nombre)
	limpio = strings.TrimPrefix(limpio, "farmacia.")
	if limpio == "" || strings.ContainsAny(limpio, ";\n\r\t '\"\\") {
		return DescripcionVista{}, errors.New("nombre de vista inválido")
	}

	var desc DescripcionVista
	err := c.ejecutarSoloLectura(ctx, rol, func(cctx context.Context, tx pgx.Tx) error {
		var oid uint32
		err := tx.QueryRow(cctx, `
			SELECT
				c.oid,
				c.relname,
				CASE c.relkind
					WHEN 'v' THEN 'vista'
					WHEN 'm' THEN 'vista_materializada'
					ELSE 'tabla'
				END,
				COALESCE(pg_catalog.obj_description(c.oid, 'pg_class'), '')
			FROM pg_catalog.pg_class c
			JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
			WHERE n.nspname = 'farmacia'
			  AND c.relname = $1
			  AND c.relkind IN ('r', 'p', 'v', 'm')
			  AND pg_catalog.has_table_privilege(current_user, c.oid, 'SELECT')
		`, limpio).Scan(&oid, &desc.Nombre, &desc.Tipo, &desc.Descripcion)
		if errors.Is(err, pgx.ErrNoRows) {
			return fmt.Errorf("la vista o tabla %q no existe o no es visible para este rol", limpio)
		}
		if err != nil {
			return SanitizarErrorPG(err)
		}

		rows, err := tx.Query(cctx, `
			SELECT
				a.attname,
				pg_catalog.format_type(a.atttypid, a.atttypmod),
				NOT a.attnotnull,
				COALESCE(pg_catalog.col_description(a.attrelid, a.attnum), '')
			FROM pg_catalog.pg_attribute a
			WHERE a.attrelid = $1
			  AND a.attnum > 0
			  AND NOT a.attisdropped
			ORDER BY a.attnum
		`, oid)
		if err != nil {
			return SanitizarErrorPG(err)
		}
		defer rows.Close()

		var colsEjemplo []string
		for rows.Next() {
			var col ColumnaInfo
			if err := rows.Scan(&col.Nombre, &col.Tipo, &col.Nulo, &col.Descripcion); err != nil {
				return SanitizarErrorPG(err)
			}
			desc.Columnas = append(desc.Columnas, col)
			if len(colsEjemplo) < 4 {
				colsEjemplo = append(colsEjemplo, col.Nombre)
			}
		}
		if err := rows.Err(); err != nil {
			return SanitizarErrorPG(err)
		}

		listaCols := "*"
		if len(colsEjemplo) > 0 {
			listaCols = strings.Join(colsEjemplo, ", ")
		}
		desc.ConsultaEjemplo = fmt.Sprintf("SELECT %s FROM farmacia.%s LIMIT 10", listaCols, desc.Nombre)
		return nil
	})
	return desc, err
}

func (c *ConsultorPG) Consultar(ctx context.Context, rol, sqlTexto string, limite int) (ResultadoConsulta, error) {
	sqlLimpio, err := ValidarSelectUnico(sqlTexto)
	if err != nil {
		return ResultadoConsulta{}, err
	}

	if limite <= 0 {
		limite = LimiteDefecto
	} else if limite > LimiteMaximo {
		limite = LimiteMaximo
	}

	res := ResultadoConsulta{
		Columnas:       []string{},
		Filas:          []map[string]any{},
		LimiteAplicado: limite,
		SQLEjecutado:   sqlLimpio,
	}

	err = c.ejecutarSoloLectura(ctx, rol, func(cctx context.Context, tx pgx.Tx) error {
		rows, err := tx.Query(cctx, sqlLimpio)
		if err != nil {
			return SanitizarErrorPG(err)
		}
		defer rows.Close()

		campos := rows.FieldDescriptions()
		clavesMapa := make([]string, len(campos))
		conteos := make(map[string]int, len(campos))
		for i, campo := range campos {
			nombre := campo.Name
			res.Columnas = append(res.Columnas, nombre)
			conteos[nombre]++
			if conteos[nombre] == 1 {
				clavesMapa[i] = nombre
			} else {
				clavesMapa[i] = fmt.Sprintf("%s_%d", nombre, conteos[nombre])
			}
		}

		for rows.Next() {
			if len(res.Filas) >= limite {
				res.Truncado = true
				break
			}
			valores, err := rows.Values()
			if err != nil {
				return SanitizarErrorPG(err)
			}
			fila := make(map[string]any, len(clavesMapa))
			for i, val := range valores {
				fila[clavesMapa[i]] = normalizarValorPG(val)
			}
			res.Filas = append(res.Filas, fila)
		}
		if err := rows.Err(); err != nil {
			return SanitizarErrorPG(err)
		}
		res.NumFilas = len(res.Filas)
		return nil
	})
	return res, err
}

func (c *ConsultorPG) ExplicarConsulta(ctx context.Context, rol, sqlTexto string) (ResultadoPlan, error) {
	sqlLimpio, err := ValidarSelectUnico(sqlTexto)
	if err != nil {
		return ResultadoPlan{}, err
	}

	salida := ResultadoPlan{
		SQLEjecutado: "EXPLAIN (FORMAT TEXT) " + sqlLimpio,
		Plan:         []string{},
	}

	err = c.ejecutarSoloLectura(ctx, rol, func(cctx context.Context, tx pgx.Tx) error {
		rows, err := tx.Query(cctx, salida.SQLEjecutado)
		if err != nil {
			return SanitizarErrorPG(err)
		}
		defer rows.Close()

		for rows.Next() {
			var linea string
			if err := rows.Scan(&linea); err != nil {
				return SanitizarErrorPG(err)
			}
			salida.Plan = append(salida.Plan, linea)
		}
		if err := rows.Err(); err != nil {
			return SanitizarErrorPG(err)
		}
		return nil
	})
	return salida, err
}

// SanitizarErrorPG traduce errores de PostgreSQL a mensajes claros sin exponer credenciales ni DSN.
func SanitizarErrorPG(err error) error {
	if err == nil {
		return nil
	}
	if errors.Is(err, context.DeadlineExceeded) {
		return errors.New("la consulta superó el tiempo máximo permitido (5 segundos)")
	}
	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) {
		switch pgErr.Code {
		case "42501":
			return errors.New("permiso denegado por PostgreSQL: el rol actual no tiene acceso a ese recurso")
		case "42P01":
			return errors.New("la tabla o vista consultada no existe")
		case "42703":
			return errors.New("una columna indicada no existe (use describir_vista para confirmar las columnas)")
		case "42601":
			return fmt.Errorf("error de sintaxis SQL: %s", pgErr.Message)
		case "57014":
			return errors.New("la consulta superó el tiempo máximo permitido (5 segundos)")
		case "25006":
			return errors.New("operación rechazada: la transacción es estrictamente de solo lectura")
		default:
			return fmt.Errorf("error en PostgreSQL (%s): %s", pgErr.Code, pgErr.Message)
		}
	}
	return errors.New("no se pudo conectar o ejecutar la consulta en la base de datos de la farmacia")
}

func normalizarValorPG(v any) any {
	switch x := v.(type) {
	case nil:
		return nil
	case pgtype.Numeric:
		if !x.Valid {
			return nil
		}
		if f, err := x.Float64Value(); err == nil && f.Valid && !math.IsNaN(f.Float64) && !math.IsInf(f.Float64, 0) {
			return f.Float64
		}
		return fmt.Sprintf("%v", x.Int)
	case pgtype.Date:
		if !x.Valid {
			return nil
		}
		return x.Time.Format("2006-01-02")
	case pgtype.Timestamp:
		if !x.Valid {
			return nil
		}
		return x.Time.Format(time.RFC3339)
	case pgtype.Timestamptz:
		if !x.Valid {
			return nil
		}
		return x.Time.Format(time.RFC3339)
	case time.Time:
		if x.Hour() == 0 && x.Minute() == 0 && x.Second() == 0 && x.Nanosecond() == 0 {
			return x.Format("2006-01-02")
		}
		return x.Format(time.RFC3339)
	case [16]byte:
		return fmt.Sprintf("%x-%x-%x-%x-%x", x[0:4], x[4:6], x[6:8], x[8:10], x[10:16])
	case []byte:
		return string(x)
	default:
		return x
	}
}
