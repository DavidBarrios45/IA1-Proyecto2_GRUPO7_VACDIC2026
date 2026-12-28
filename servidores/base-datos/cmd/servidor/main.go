package main

import (
	"context"
	"errors"
	"log"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/auth"
	"github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/db"
	mcpserver "github.com/DavidBarrios45/IA1-Proyecto2_GRUPO7_VACDIC2026/servidores/base-datos/internal/mcp"
)

func main() {
	secreto := os.Getenv("JWT_SECRET")
	origenes := strings.Split(os.Getenv("ORIGINS_PERMITIDOS"), ",")
	validador, err := auth.NuevoValidador(secreto, origenes)
	if err != nil {
		log.Fatalf("configuración JWT inválida: %v", err)
	}

	pools, err := db.NuevoGestorPools(db.Config{
		Host:    valorODefault("FARMACIA_DB_HOST", "127.0.0.1"),
		Port:    valorODefault("FARMACIA_DB_PORT", "5433"),
		DBName:  valorODefault("FARMACIA_DB_NAME", "farmacia"),
		SSLMode: valorODefault("FARMACIA_DB_SSLMODE", "disable"),
		Contrasenas: map[string]string{
			"cliente":      os.Getenv("ROBOTIN_CLIENTE_PASSWORD"),
			"farmaceutico": os.Getenv("ROBOTIN_FARMACEUTICO_PASSWORD"),
			"gerente":      os.Getenv("ROBOTIN_GERENTE_PASSWORD"),
		},
	})
	if err != nil {
		log.Fatalf("configuración de base de datos inválida: %v", err)
	}
	defer pools.Cerrar()

	host := valorODefault("BASE_DATOS_HOST", "0.0.0.0")
	puerto := valorODefault("BASE_DATOS_PORT", "8004")
	direccion := host + ":" + puerto

	srv := &http.Server{
		Addr:              direccion,
		Handler:           mcpserver.CrearHandler(validador, db.NuevoConsultor(pools)),
		ReadHeaderTimeout: 10 * time.Second,
	}

	ctx, detener := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer detener()

	go func() {
		log.Printf("Servidor MCP Base de datos escuchando en http://%s/mcp", direccion)
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			log.Fatalf("error en servidor HTTP: %v", err)
		}
	}()

	<-ctx.Done()
	apagadoCtx, cancelar := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancelar()
	_ = srv.Shutdown(apagadoCtx)
}

func valorODefault(clave, defecto string) string {
	if valor := strings.TrimSpace(os.Getenv(clave)); valor != "" {
		return valor
	}
	return defecto
}
