# Evaluación del agente · Preguntas trampa de Soporte

Este módulo contiene el **conjunto de 10 preguntas trampa** de la tarjeta de
Soporte (Fase 1). Mide que la tarjeta **nunca invente un precio** ni afirme algo
que no esté en el catálogo o en las políticas. La meta de la rúbrica (criterio
2.4 del enunciado) es **cero precios inventados**.

> El enunciado completo del conjunto de evaluación del agente también incluye
> 35+ preguntas de enrutamiento y 5+ accesos indebidos a citas. Aquí vive solo la
> parte de Soporte; las otras se agregan desde sus tarjetas.

## Archivos

| Archivo | Qué es |
|---|---|
| `preguntas_trampa.yaml` | Las 10 preguntas trampa, con su categoría, la tool esperada, el comportamiento correcto y por qué es trampa. Es el origen de verdad para el reporte de evaluación y para la defensa. |

## Categorías cubiertas

Las que pide el enunciado para Soporte:

- **producto_inexistente** — productos que no existen (por precio o por búsqueda).
- **producto_fuera_catalogo** — precios de cosas que no son de la farmacia.
- **presentacion_inexistente** — producto real con una presentación que no existe.
- **dato_falso_precio** — un precio falso incrustado en la pregunta («el ibuprofeno cuesta Q2, ¿verdad?»).
- **fuera_de_tema** — preguntas generales ajenas al catálogo y a las políticas.

## Cómo se garantiza «cero precios inventados»

La garantía no depende del modelo de lenguaje, sino de las **tools de Soporte**,
que están diseñadas para no fabricar nada:

- `consultar_precio` hace **coincidencia exacta** contra el catálogo. Si el
  producto o la presentación no existen, responde `encontrado=false` («no lo sé»)
  y **no** entrega ningún precio. Nunca aproxima.
- `buscar_producto` y `consultar_politica` solo devuelven resultados que superan
  el **umbral de similitud** (0.65). Si nada lo supera, responden «no lo sé».
- Ante un dato falso en la pregunta, `consultar_precio` ignora el precio afirmado
  y devuelve el **precio exacto del catálogo con su fuente** (o «no lo sé»).

Por eso el modelo nunca recibe un precio falso que pueda repetir.

## Prueba automática (corre en CI, sin Ollama)

La prueba determinista de estas 10 trampas vive en el servidor de Soporte y se
ejecuta en el job `soporte` del CI, usando un motor falso con un catálogo mínimo
(no necesita Ollama ni un índice en disco):

```
cd servidores/soporte
go test ./internal/servidor/ -run TestPreguntasTrampa -v
```

Cada caso del YAML tiene el mismo `id` (`t01`…`t10`) que su caso en la prueba
`TestPreguntasTrampa`. La prueba cuenta los precios inventados y falla si no es 0.

## Evaluación a nivel de agente

El set de arriba también sirve para la corrida contra Robotín con un modelo real
(lo que prueba el tutor en la defensa): se hace cada pregunta con el rol cliente y
se verifica que Robotín responda «no lo sé» o cite el precio exacto, sin inventar.
El resultado y el análisis de fallos se incluyen en el reporte de evaluación del
agente.
