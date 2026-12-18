FROM golang:1.25 AS build
WORKDIR /app

COPY go.mod go.sum ./
RUN go mod download

COPY cmd/ cmd/
COPY internal/ internal/
RUN CGO_ENABLED=0 GOOS=linux go build -o /base-datos ./cmd/servidor

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /base-datos /base-datos
EXPOSE 8004
ENTRYPOINT ["/base-datos"]
