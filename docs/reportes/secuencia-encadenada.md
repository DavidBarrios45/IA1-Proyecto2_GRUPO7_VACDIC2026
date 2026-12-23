# Secuencia de una pregunta que encadena herramientas

Rol farmacéutico. Pregunta:

> Paciente de 30 años con fiebre y dolor muscular, alérgica a la penicilina, ¿qué le doy y hay en la sucursal Zona 10?

```mermaid
sequenceDiagram
    actor U as Farmacéutico
    participant R as Robotín
    participant L as Modelo de lenguaje
    participant M as Medicina MCP (8001)
    participant P as Prolog
    participant B as Base de datos MCP (8004)
    participant D as PostgreSQL farmacia

    U->>R: Pregunta
    R->>L: Pregunta y tools permitidas por el rol

    L-->>R: recomendar_medicamento(presentes, edad, alergias)
    R->>M: tools/call con el JWT del usuario
    M->>P: Diagnóstico, alarmas y contraindicaciones
    P-->>M: Medicamentos seguros o referencia médica
    M-->>R: Resultado
    R->>L: Resultado

    alt Hay un medicamento seguro
        L-->>R: revisar_existencias(medicamento, sucursal_id)
        R->>M: tools/call con el JWT del usuario
        M->>B: Consulta de inventario con token de servicio
        B->>D: SELECT sobre el inventario
        D-->>B: Existencias
        B-->>M: Existencias
        M-->>R: Disponibilidad
        R->>L: Resultado

        opt Sin existencias
            L-->>R: sugerir_alternativa(medicamento, alergias)
            R->>M: tools/call con el JWT del usuario
            M->>P: Equivalentes no contraindicados
            P-->>M: Alternativas
            M-->>R: Alternativas
            R->>L: Resultado
            L-->>R: revisar_existencias(alternativa, sucursal_id)
            R->>M: tools/call con el JWT del usuario
            M->>B: Consulta de inventario con token de servicio
            B-->>M: Existencias
            M-->>R: Disponibilidad
            R->>L: Resultado
        end
    else Signo de alarma o ninguna opción segura
        Note over M,L: No se propone medicamento y se refiere al médico
    end

    L-->>R: Respuesta con el aviso de que no sustituye a un profesional
    R-->>U: Respuesta y trazas de cada tool
```

## Qué muestra

- El modelo decide cada paso a partir del resultado anterior; Robotín ejecuta la tool.
- Las reglas de seguridad están en Prolog, no en el prompt.
- Medicina consulta el inventario por MCP al servidor de Base de datos, no directamente a PostgreSQL.
- Las tools de lectura no piden confirmación.

## Estado verificado

El diagrama muestra el recorrido previsto. En las pruebas con `qwen2.5:7b`, [1 de 3 casos de encadenamiento terminó sin errores](pruebas-fase1.md#61-encadenamiento-en-medicina-3-casos).
