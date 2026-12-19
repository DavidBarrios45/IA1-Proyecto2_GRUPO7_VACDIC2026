package indice

import (
	"encoding/json" // el estado se guarda como JSON legible
	"os"            // escritura y lectura del archivo
	"path/filepath" // para ubicar estado.json dentro del índice
	"time"          // fecha de la última indexación
)

// Estado describe el índice actual. Se guarda junto a los vectores y alimentará
// el resource soporte://indice (fecha, número de documentos y fragmentos, modelo,
// tamaño de fragmento y umbral) en el issue de las tools.
type Estado struct {
	Fecha           time.Time `json:"fecha"`            // momento de la última indexación (UTC)
	Documentos      int       `json:"documentos"`       // archivos procesados
	Fragmentos      int       `json:"fragmentos"`       // fragmentos indexados en total
	Modelo          string    `json:"modelo"`           // modelo de embeddings usado
	TamanoFragmento int       `json:"tamano_fragmento"` // tamaño máximo de fragmento usado
	Umbral          float32   `json:"umbral_similitud"` // umbral de similitud configurado
}

// archivoEstado es el nombre del archivo de estado dentro de la carpeta del índice.
const archivoEstado = "estado.json"

// guardarEstado escribe estado.json dentro de la carpeta del índice.
func guardarEstado(dirIndice string, estado Estado) error {
	if err := os.MkdirAll(dirIndice, 0o755); err != nil {
		return err
	}
	datos, err := json.MarshalIndent(estado, "", "  ")
	if err != nil {
		return err
	}
	return os.WriteFile(filepath.Join(dirIndice, archivoEstado), datos, 0o644)
}

// LeerEstado devuelve el estado guardado del índice (para el resource soporte://indice).
func LeerEstado(dirIndice string) (Estado, error) {
	datos, err := os.ReadFile(filepath.Join(dirIndice, archivoEstado))
	if err != nil {
		return Estado{}, err
	}
	var estado Estado
	err = json.Unmarshal(datos, &estado)
	return estado, err
}
