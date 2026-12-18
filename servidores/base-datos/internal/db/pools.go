package db

import (
	"context"
	"errors"
	"fmt"
	"net"
	"net/url"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

const timeoutVerificacion = 5 * time.Second

// UsuariosPorRol mapea cada rol de Robotín al usuario PostgreSQL de roles.sql.
var UsuariosPorRol = map[string]string{
	"cliente":      "robotin_cliente",
	"farmaceutico": "robotin_farmaceutico",
	"gerente":      "robotin_gerente",
}

// Config agrupa los parámetros de conexión a la base de la farmacia.
type Config struct {
	Host        string
	Port        string
	DBName      string
	SSLMode     string
	Contrasenas map[string]string
}

// GestorPools administra pools independientes de pgxpool por rol de aplicación.
type GestorPools struct {
	cfg   Config
	mu    sync.RWMutex
	pools map[string]*pgxpool.Pool
}

// NuevoGestorPools valida que existan credenciales para los 3 roles y prepara el gestor.
func NuevoGestorPools(cfg Config) (*GestorPools, error) {
	if cfg.Host == "" {
		cfg.Host = "127.0.0.1"
	}
	if cfg.Port == "" {
		cfg.Port = "5433"
	}
	if cfg.DBName == "" {
		cfg.DBName = "farmacia"
	}
	if cfg.SSLMode == "" {
		cfg.SSLMode = "disable"
	}
	for rol := range UsuariosPorRol {
		if cfg.Contrasenas[rol] == "" {
			return nil, fmt.Errorf("falta definir la contraseña de PostgreSQL para el rol %s", rol)
		}
	}
	return &GestorPools{
		cfg:   cfg,
		pools: make(map[string]*pgxpool.Pool, len(UsuariosPorRol)),
	}, nil
}

// PoolPorRol abre (si aún no existe) y devuelve el pool de conexiones del rol indicado.
func (g *GestorPools) PoolPorRol(ctx context.Context, rol string) (*pgxpool.Pool, error) {
	usuarioBD, valido := UsuariosPorRol[rol]
	if !valido {
		return nil, fmt.Errorf("rol sin pool configurado: %s", rol)
	}

	g.mu.RLock()
	pool := g.pools[rol]
	g.mu.RUnlock()
	if pool != nil {
		return pool, nil
	}

	g.mu.Lock()
	defer g.mu.Unlock()
	if pool = g.pools[rol]; pool != nil {
		return pool, nil
	}

	dsn := construirDSN(g.cfg, usuarioBD, g.cfg.Contrasenas[rol])
	poolCfg, err := pgxpool.ParseConfig(dsn)
	if err != nil {
		return nil, errors.New("configuración de conexión inválida para el rol")
	}
	poolCfg.MaxConns = 5
	poolCfg.MinConns = 0
	poolCfg.ConnConfig.ConnectTimeout = timeoutVerificacion

	nuevoPool, err := pgxpool.NewWithConfig(ctx, poolCfg)
	if err != nil {
		return nil, errors.New("no se pudo inicializar el pool de base de datos")
	}
	g.pools[rol] = nuevoPool
	return nuevoPool, nil
}

// UsuarioActivo verifica la conexión del pool del rol en una transacción de solo lectura
// y devuelve el usuario efectivo de PostgreSQL (current_user).
func (g *GestorPools) UsuarioActivo(ctx context.Context, rol string) (string, error) {
	pool, err := g.PoolPorRol(ctx, rol)
	if err != nil {
		return "", err
	}
	cctx, cancel := context.WithTimeout(ctx, timeoutVerificacion)
	defer cancel()

	tx, err := pool.BeginTx(cctx, pgx.TxOptions{AccessMode: pgx.ReadOnly})
	if err != nil {
		return "", errors.New("no se pudo conectar a la base de datos de la farmacia")
	}
	defer func() { _ = tx.Rollback(cctx) }()

	var usuario string
	if err := tx.QueryRow(cctx, "SELECT current_user").Scan(&usuario); err != nil {
		return "", errors.New("no se pudo consultar la identidad activa en PostgreSQL")
	}
	return usuario, nil
}

// Cerrar libera todos los pools abiertos.
func (g *GestorPools) Cerrar() {
	g.mu.Lock()
	defer g.mu.Unlock()
	for rol, pool := range g.pools {
		pool.Close()
		delete(g.pools, rol)
	}
}

func construirDSN(cfg Config, usuario, contrasena string) string {
	u := &url.URL{
		Scheme: "postgres",
		User:   url.UserPassword(usuario, contrasena),
		Host:   net.JoinHostPort(cfg.Host, cfg.Port),
		Path:   cfg.DBName,
	}
	q := u.Query()
	q.Set("sslmode", cfg.SSLMode)
	u.RawQuery = q.Encode()
	return u.String()
}
