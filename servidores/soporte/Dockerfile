# Etapa de compilación: construye el binario estático de Soporte.
FROM golang:1.25 AS build
WORKDIR /app
# Primero las dependencias, para aprovechar la caché de capas.
COPY go.mod go.sum ./
RUN go mod download
# Luego el código y la compilación (binario estático, sin CGO).
COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -o /soporte ./cmd/soporte \
    && mkdir /indice

# Imagen final mínima: solo el binario, usuario sin privilegios.
FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /soporte /soporte
COPY --from=build --chown=65532:65532 /indice /indice
EXPOSE 8002
ENTRYPOINT ["/soporte"]
