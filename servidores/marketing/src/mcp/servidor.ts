import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { McpServer, ResourceTemplate } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { z } from "zod";
import { type Identidad, ValidadorJWT, escribirErrorHTTP } from "../auth/jwt.js";
import { generarPropuestaCampana } from "../campanas/generador.js";
import { VARIABLES_CLUSTERING } from "../clustering/features.js";
import type { MotorClustering } from "../clustering/kmeans.js";
import type {
  FilaClienteAbandonoBD,
  FilaClienteBD,
  FuenteDatosMarketing,
  ProductoCatalogoBD,
} from "../db/bdClient.js";
import { CargadorModelos } from "../models/artifactLoader.js";

export interface DependenciasMarketing {
  validador: ValidadorJWT;
  motor?: MotorClustering;
  fuente?: FuenteDatosMarketing;
  modelos?: CargadorModelos;
}

function respuestaTextoJSON(datos: unknown) {
  return {
    content: [
      {
        type: "text" as const,
        text: JSON.stringify(datos),
      },
    ],
  };
}

function respuestaErrorTool(error: unknown) {
  const mensaje =
    error instanceof Error ? error.message : "Error inesperado en Marketing.";
  return {
    isError: true,
    content: [
      {
        type: "text" as const,
        text: mensaje,
      },
    ],
  };
}

function calcularPromediosCohorte(
  registros: Array<Record<string, unknown>>,
  variables: string[],
): number[] {
  if (registros.length === 0) {
    return variables.map(() => 0);
  }
  return variables.map((v) => {
    let suma = 0;
    for (const fila of registros) {
      const val = fila[v];
      if (typeof val === "number" && Number.isFinite(val)) {
        suma += val;
      } else if (typeof val === "boolean") {
        suma += val ? 1 : 0;
      }
    }
    return suma / registros.length;
  });
}

function clienteARegistroNumerico(
  cliente: FilaClienteBD | FilaClienteAbandonoBD,
  segmentoId?: number,
): Record<string, unknown> {
  const ext = cliente as Partial<FilaClienteAbandonoBD>;
  return {
    cliente_id: cliente.cliente_id,
    recencia_dias: cliente.recencia_dias,
    frecuencia_compras: cliente.frecuencia_compras,
    frecuencia_total: ext.frecuencia_total ?? cliente.frecuencia_compras,
    frecuencia_90d: ext.frecuencia_90d ?? cliente.frecuencia_compras,
    frecuencia_30d: ext.frecuencia_30d ?? 0,
    monto_total: cliente.monto_total,
    monto_90d: ext.monto_90d ?? cliente.monto_total,
    ticket_promedio: cliente.ticket_promedio,
    tendencia_compras_90d: ext.tendencia_compras_90d ?? 0,
    intervalo_promedio_dias: ext.intervalo_promedio_dias ?? 30,
    ratio_recencia_intervalo: ext.ratio_recencia_intervalo ?? 1,
    uso_promociones_pct: cliente.uso_promociones_pct,
    descuento_promedio_pct: cliente.descuento_promedio_pct,
    diversidad_categorias: cliente.diversidad_categorias,
    afiliado_lealtad: cliente.afiliado_lealtad ? 1 : 0,
    antiguedad_dias: ext.antiguedad_dias ?? cliente.recencia_dias,
    segmento_kmeans: segmentoId ?? 0,
  };
}

async function obtenerClientesParaAbandono(
  fuente?: FuenteDatosMarketing,
): Promise<{
  fechaReferencia: string;
  clientes: Array<FilaClienteBD | FilaClienteAbandonoBD>;
}> {
  if (!fuente) {
    throw new Error("No hay fuente de datos configurada para consultar clientes.");
  }
  if (typeof fuente.obtenerClientesAbandono === "function") {
    return fuente.obtenerClientesAbandono();
  }
  return fuente.obtenerClientesAgregados();
}

export function crearServidorMCPParaRol(
  identidad: Identidad,
  motor?: MotorClustering,
  fuente?: FuenteDatosMarketing,
  modelos: CargadorModelos = new CargadorModelos(),
): McpServer {
  const server = new McpServer({
    name: "Marketing",
    version: "1.0.0",
  });

  const esGerente = identidad.rol === "gerente";

  // Tool compartida: cliente, farmacéutico y gerente.
  server.registerTool(
    "productos_relacionados",
    {
      description:
        "Productos que se compran junto con el indicado según las reglas de asociación (soporte, confianza y lift). Para el rol cliente excluye productos con receta y sin disponibilidad.",
      inputSchema: {
        producto: z
          .string()
          .min(1)
          .describe("Nombre del producto de referencia."),
        n: z
          .number()
          .int()
          .min(1)
          .max(50)
          .optional()
          .default(5)
          .describe("Número máximo de recomendaciones a devolver (por defecto 5)."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ producto, n }) => {
      try {
        let catalogo: ProductoCatalogoBD[] | undefined;
        if (fuente && typeof fuente.obtenerCatalogoPublico === "function") {
          catalogo = await fuente.obtenerCatalogoPublico();
        } else if (identidad.rol === "cliente") {
          throw new Error(
            "No es posible verificar receta y disponibilidad en el catálogo para el rol cliente.",
          );
        }

        const resultado = await modelos.obtenerProductosRelacionados({
          producto,
          n: n ?? 5,
          rol: identidad.rol,
          catalogo,
        });
        return respuestaTextoJSON(resultado);
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  // Cliente y farmacéutico solo acceden a productos_relacionados.
  if (!esGerente) {
    return server;
  }

  const exigirMotor = (): MotorClustering => {
    if (!motor) {
      throw new Error("El motor de clustering no está configurado.");
    }
    return motor;
  };

  server.registerTool(
    "evaluar_k",
    {
      description:
        "Calcula para cada k en [k_min, k_max] la inercia (método del codo) y el coeficiente de silueta sobre variables escaladas, y devuelve el k sugerido con su justificación.",
      inputSchema: {
        k_min: z
          .number()
          .int()
          .min(2)
          .max(30)
          .optional()
          .default(2)
          .describe("Cantidad mínima de segmentos a evaluar (mínimo 2)."),
        k_max: z
          .number()
          .int()
          .min(2)
          .max(30)
          .optional()
          .default(10)
          .describe("Cantidad máxima de segmentos a evaluar (por defecto 10)."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ k_min, k_max }) => {
      try {
        const res = await exigirMotor().evaluarK(k_min ?? 2, k_max ?? 10);
        return respuestaTextoJSON(res);
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  server.registerTool(
    "segmentar_clientes",
    {
      description:
        "Ejecuta K-means sobre los clientes con variables estandarizadas Z-score para el valor k elegido en vivo (sin valor fijo en código). Devuelve segmentacion_id, silueta, inercia, tamaños y centroides originales.",
      inputSchema: {
        k: z
          .number()
          .int()
          .min(2)
          .describe("Número de segmentos elegido por el usuario o por evaluar_k."),
        variables: z
          .array(z.string())
          .optional()
          .describe("Lista opcional de variables a utilizar; si se omite usa todas."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ k, variables }) => {
      try {
        const res = await exigirMotor().segmentarClientes(k, variables);
        return respuestaTextoJSON(res);
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  server.registerTool(
    "describir_segmento",
    {
      description:
        "Devuelve el perfil detallado de un segmento de la segmentación actual: recencia, frecuencia y monto promedio, categorías, sucursales principales, uso de promociones y nombre propuesto.",
      inputSchema: {
        segmento_id: z
          .number()
          .int()
          .min(0)
          .describe("Identificador numérico del segmento (0 a k-1)."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ segmento_id }) => {
      try {
        const perfil = exigirMotor().describirSegmento(segmento_id);
        return respuestaTextoJSON(perfil);
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  server.registerTool(
    "segmento_de_cliente",
    {
      description:
        "Devuelve el segmento asignado a un cliente específico en la segmentación actual y la distancia a su centroide escalado.",
      inputSchema: {
        cliente_id: z
          .number()
          .int()
          .min(1)
          .describe("Identificador del cliente en la base de la farmacia."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ cliente_id }) => {
      try {
        const asignacion = exigirMotor().segmentoDeCliente(cliente_id);
        return respuestaTextoJSON(asignacion);
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  server.registerTool(
    "riesgo_abandono",
    {
      description:
        "Calcula la probabilidad de abandono de un cliente usando el modelo ONNX de Fase 2 cargado al iniciar, indica si supera el umbral, versión, fecha de corte y variables que más pesan en su caso.",
      inputSchema: {
        cliente_id: z
          .number()
          .int()
          .min(1)
          .describe("Identificador del cliente a evaluar."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ cliente_id }) => {
      try {
        const estado = await modelos.estadoAbandono();
        if (!estado.disponible || !estado.ficha) {
          throw new Error(
            estado.mensaje ??
              "Aún no se han generado los artefactos de abandono.",
          );
        }

        const { fechaReferencia, clientes } =
          await obtenerClientesParaAbandono(fuente);
        const encontrado = clientes.find((c) => c.cliente_id === cliente_id);
        if (!encontrado) {
          throw new Error(
            `No se encontró historial de compras para el cliente ${cliente_id}.`,
          );
        }

        const segActual = motor?.obtenerSegmentacionActual() ?? null;
        const mapaSeg = (id: number): number | undefined => {
          if (!segActual || !motor) {
            return undefined;
          }
          try {
            return motor.segmentoDeCliente(id).segmento_id;
          } catch {
            return undefined;
          }
        };

        const registros = clientes.map((c) =>
          clienteARegistroNumerico(c, mapaSeg(c.cliente_id)),
        );
        const idxObjetivo = clientes.findIndex((c) => c.cliente_id === cliente_id);
        const { ficha, probabilidades, vectores } =
          await modelos.predecirAbandono(registros);

        const prob = probabilidades[idxObjetivo];
        const promedios = calcularPromediosCohorte(
          registros,
          ficha.variables_entrada,
        );
        const factores = await modelos.explicarFactoresCliente(
          vectores[idxObjetivo],
          prob,
          promedios,
        );

        const segInfo =
          segActual && motor
            ? (() => {
                try {
                  return motor.segmentoDeCliente(cliente_id);
                } catch {
                  return null;
                }
              })()
            : null;

        return respuestaTextoJSON({
          version: ficha.version,
          fecha_corte: ficha.fecha_corte,
          fecha_referencia_datos: fechaReferencia,
          clasificador: ficha.clasificador,
          umbral: ficha.umbral,
          cliente_id: encontrado.cliente_id,
          nombre: encontrado.nombre,
          segmento_id: segInfo?.segmento_id ?? null,
          nombre_segmento: segInfo?.nombre_segmento ?? null,
          probabilidad_abandono: prob,
          en_riesgo: prob >= ficha.umbral,
          variables_mas_influyentes: factores,
        });
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  server.registerTool(
    "clientes_en_riesgo",
    {
      description:
        "Lista los n clientes con mayor probabilidad de abandono por encima del umbral según el modelo ONNX vigente (opcionalmente filtrado por segmento), reportando versión y fecha de corte.",
      inputSchema: {
        n: z
          .number()
          .int()
          .min(1)
          .max(200)
          .optional()
          .default(20)
          .describe("Cantidad máxima de clientes en riesgo a devolver (por defecto 20)."),
        segmento_id: z
          .number()
          .int()
          .min(0)
          .optional()
          .describe("Segmento opcional para filtrar resultados de la segmentación actual."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ n, segmento_id }) => {
      try {
        const estado = await modelos.estadoAbandono();
        if (!estado.disponible || !estado.ficha) {
          throw new Error(
            estado.mensaje ??
              "Aún no se han generado los artefactos de abandono.",
          );
        }

        if (segmento_id !== undefined) {
          exigirMotor().describirSegmento(segmento_id);
        }

        const { fechaReferencia, clientes } =
          await obtenerClientesParaAbandono(fuente);
        const segActual = motor?.obtenerSegmentacionActual() ?? null;

        const asignacionPorCliente = new Map<
          number,
          { segmento_id: number; nombre_segmento: string }
        >();
        if (segActual && motor) {
          for (const c of clientes) {
            try {
              const asig = motor.segmentoDeCliente(c.cliente_id);
              asignacionPorCliente.set(c.cliente_id, {
                segmento_id: asig.segmento_id,
                nombre_segmento: asig.nombre_segmento,
              });
            } catch {
              // Cliente agregado después de la última segmentación
            }
          }
        }

        const registros = clientes.map((c) =>
          clienteARegistroNumerico(
            c,
            asignacionPorCliente.get(c.cliente_id)?.segmento_id,
          ),
        );
        const { ficha, probabilidades } =
          await modelos.predecirAbandono(registros);

        const enRiesgo = clientes
          .map((c, idx) => {
            const asig = asignacionPorCliente.get(c.cliente_id);
            return {
              cliente_id: c.cliente_id,
              nombre: c.nombre,
              recencia_dias: c.recencia_dias,
              monto_total: c.monto_total,
              probabilidad_abandono: probabilidades[idx],
              segmento_id: asig?.segmento_id ?? null,
              nombre_segmento: asig?.nombre_segmento ?? null,
            };
          })
          .filter((item) => item.probabilidad_abandono >= ficha.umbral)
          .filter(
            (item) =>
              segmento_id === undefined || item.segmento_id === segmento_id,
          )
          .sort((a, b) => b.probabilidad_abandono - a.probabilidad_abandono);

        return respuestaTextoJSON({
          version: ficha.version,
          fecha_corte: ficha.fecha_corte,
          fecha_referencia_datos: fechaReferencia,
          clasificador: ficha.clasificador,
          umbral: ficha.umbral,
          total_evaluados: clientes.length,
          total_en_riesgo: enRiesgo.length,
          clientes: enRiesgo.slice(0, n ?? 20),
        });
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  server.registerTool(
    "proponer_campana",
    {
      description:
        "Propone una campaña de marketing concreta para un segmento (objetivo, productos, canal, descuento, mensaje y métrica de éxito) justificada con el perfil del segmento.",
      inputSchema: {
        segmento_id: z
          .number()
          .int()
          .min(0)
          .describe("Identificador del segmento de la segmentación actual."),
        objetivo: z
          .string()
          .optional()
          .describe("Objetivo comercial opcional (por ejemplo: retención o ticket promedio)."),
      },
      annotations: {
        readOnlyHint: true,
        openWorldHint: false,
      },
    },
    async ({ segmento_id, objetivo }) => {
      try {
        const perfil = exigirMotor().describirSegmento(segmento_id);
        const estadoReglas = await modelos.estadoReglas();
        const propuesta = generarPropuestaCampana(
          perfil,
          objetivo,
          estadoReglas.reglas,
        );
        return respuestaTextoJSON(propuesta);
      } catch (err) {
        return respuestaErrorTool(err);
      }
    },
  );

  // --- 5 Resources (solo gerente) ---

  server.registerResource(
    "variables_clustering",
    "marketing://variables",
    {
      title: "Variables de clustering RFM y comportamiento",
      description:
        "Definición de cada variable usada en la segmentación, cómo se calcula desde PostgreSQL y cómo se estandariza con Z-score.",
      mimeType: "application/json",
    },
    async (uri) => ({
      contents: [
        {
          uri: uri.href,
          mimeType: "application/json",
          text: JSON.stringify(
            {
              metodo_escalado:
                "Estandarización Z-score por columna: z = (x - media) / desviación_estándar (con protección 0 cuando desviación <= 1e-9). Los centroides devueltos se desescalan a unidades originales.",
              variables: VARIABLES_CLUSTERING,
            },
            null,
            2,
          ),
        },
      ],
    }),
  );

  server.registerResource(
    "segmentacion_actual",
    "marketing://segmentacion/actual",
    {
      title: "Segmentación actual de clientes",
      description:
        "Última segmentación ejecutada: k, silueta, inercia, fecha, tamaño y nombre de cada segmento.",
      mimeType: "application/json",
    },
    async (uri) => {
      const actual = motor?.obtenerSegmentacionActual() ?? null;
      const cuerpo = actual
        ? actual
        : {
            disponible: false,
            mensaje:
              "Aún no se ha ejecutado segmentar_clientes en esta sesión.",
          };
      return {
        contents: [
          {
            uri: uri.href,
            mimeType: "application/json",
            text: JSON.stringify(cuerpo, null, 2),
          },
        ],
      };
    },
  );

  server.registerResource(
    "segmento_detalle",
    new ResourceTemplate("marketing://segmentos/{id}", {
      list: async () => {
        const actual = motor?.obtenerSegmentacionActual();
        if (!actual) {
          return { resources: [] };
        }
        return {
          resources: actual.segmentos.map((s) => ({
            uri: `marketing://segmentos/${s.segmento_id}`,
            name: `segmento_${s.segmento_id}`,
            title: s.nombre,
            description: `Perfil y campaña propuesta para ${s.nombre} (${s.tamano} clientes).`,
            mimeType: "application/json",
          })),
        };
      },
    }),
    {
      title: "Perfil y campaña de un segmento",
      description:
        "Perfil completo del segmento indicado y su propuesta de campaña.",
      mimeType: "application/json",
    },
    async (uri, variables) => {
      const rawId = Array.isArray(variables.id)
        ? variables.id[0]
        : variables.id;
      const segmentoId = Number(rawId);
      if (!Number.isInteger(segmentoId) || segmentoId < 0) {
        throw new Error(`Identificador de segmento inválido: ${String(rawId)}`);
      }
      const perfil = exigirMotor().describirSegmento(segmentoId);
      const estadoReglas = await modelos.estadoReglas();
      const campana = generarPropuestaCampana(
        perfil,
        undefined,
        estadoReglas.reglas,
      );
      return {
        contents: [
          {
            uri: uri.href,
            mimeType: "application/json",
            text: JSON.stringify({ perfil, campana_propuesta: campana }, null, 2),
          },
        ],
      };
    },
  );

  server.registerResource(
    "modelo_abandono",
    "marketing://modelos/abandono",
    {
      title: "Ficha del modelo de abandono",
      description:
        "Metadatos, versión, fecha de corte, horizonte, umbral, métricas y matriz de confusión del modelo de abandono en ONNX.",
      mimeType: "application/json",
    },
    async (uri) => {
      const estado = await modelos.estadoAbandono();
      return {
        contents: [
          {
            uri: uri.href,
            mimeType: "application/json",
            text: JSON.stringify(estado, null, 2),
          },
        ],
      };
    },
  );

  server.registerResource(
    "reglas_asociacion",
    "marketing://reglas-asociacion",
    {
      title: "Reglas de asociación vigentes",
      description:
        "Reglas principales (soporte, confianza y lift > 1) con versión, fecha de corte y mínimos configurados.",
      mimeType: "application/json",
    },
    async (uri) => {
      const estado = await modelos.estadoReglas();
      return {
        contents: [
          {
            uri: uri.href,
            mimeType: "application/json",
            text: JSON.stringify(
              {
                ...estado,
                reglas: estado.reglas.slice(0, 50),
              },
              null,
              2,
            ),
          },
        ],
      };
    },
  );

  // --- 3 Prompts (solo gerente) ---

  server.registerPrompt(
    "plan_de_campanas",
    {
      title: "Plan de campañas mensual",
      description:
        "Encadena evaluar_k, segmentar_clientes, describir_segmento y proponer_campana para construir el plan de campañas del mes.",
      argsSchema: {
        mes: z
          .string()
          .min(1)
          .describe("Mes o periodo objetivo para el plan de campañas."),
      },
    },
    async ({ mes }) => ({
      messages: [
        {
          role: "user",
          content: {
            type: "text",
            text:
              `Construye el plan de campañas de marketing para el mes de ${mes} siguiendo estrictamente estos pasos:\n` +
              "1. Llama a `evaluar_k` para revisar la curva de inercia (codo) y el coeficiente de silueta sobre los clientes actuales.\n" +
              "2. Elige o confirma un valor de `k` justificado y ejecuta `segmentar_clientes` con ese `k`.\n" +
              "3. Para cada segmento resultante (0 a k-1), llama a `describir_segmento` y luego a `proponer_campana`.\n" +
              "4. Presenta un resumen ejecutivo con nombre de cada segmento, tamaño, canal, descuento, productos sugeridos y métrica de éxito respaldada por los datos.",
          },
        },
      ],
    }),
  );

  server.registerPrompt(
    "explicar_segmentacion",
    {
      title: "Explicación gerencial de segmentación",
      description:
        "Plantilla para explicar a gerencia, sin tecnicismos ni jerga estadística, por qué se eligió k y qué distingue a cada segmento.",
    },
    async () => ({
      messages: [
        {
          role: "user",
          content: {
            type: "text",
            text:
              "Explica a la gerencia, en lenguaje claro de negocio y sin jerga matemática, cómo quedaron agrupados los clientes:\n" +
              "1. Lee el recurso `marketing://segmentacion/actual` y `marketing://variables` (si aún no hay segmentación, ejecuta primero `evaluar_k` y `segmentar_clientes`).\n" +
              "2. Usa `describir_segmento` para revisar los promedios reales (recencia, frecuencia, gasto, promociones, lealtad, categorías y sucursales).\n" +
              "3. Justifica por qué la cantidad de grupos elegida (`k`) separa bien los comportamientos y resume qué caracteriza a cada segmento de forma accionable.",
          },
        },
      ],
    }),
  );

  server.registerPrompt(
    "plan_de_retencion",
    {
      title: "Plan de retención de clientes en riesgo",
      description:
        "Encadena clientes_en_riesgo, describir_segmento y proponer_campana para diseñar acciones contra el abandono.",
      argsSchema: {
        segmento_id: z
          .string()
          .optional()
          .describe("Identificador de segmento opcional para enfocar la campaña de retención."),
      },
    },
    async ({ segmento_id }) => {
      const enfoque =
        segmento_id && segmento_id.trim().length > 0
          ? `enfocándote en el segmento ${segmento_id.trim()}`
          : "considerando todos los segmentos disponibles";
      return {
        messages: [
          {
            role: "user",
            content: {
              type: "text",
              text:
                `Diseña un plan de retención de clientes en riesgo de abandono ${enfoque}:\n` +
                "1. Consulta `marketing://modelos/abandono` para citar la versión del modelo, su fecha de corte y el umbral de decisión.\n" +
                `2. Llama a \`clientes_en_riesgo\`${segmento_id && segmento_id.trim().length > 0 ? ` con segmento_id=${segmento_id.trim()}` : ""} y, para los casos prioritarios, consulta \`riesgo_abandono\` para identificar los factores que más pesan.\n` +
                "3. Llama a `describir_segmento` y `proponer_campana` sobre los segmentos más afectados con objetivo de retención.\n" +
                "4. Entrega la lista priorizada, las razones principales de riesgo sin jerga y las acciones concretas recomendadas.",
            },
          },
        ],
      };
    },
  );

  return server;
}

export function crearHandlerMarketing(deps: DependenciasMarketing) {
  const modelos = deps.modelos ?? new CargadorModelos();

  return async (req: IncomingMessage, res: ServerResponse): Promise<void> => {
    const ruta = (req.url ?? "/").split("?")[0];

    if (ruta === "/healthz" && req.method === "GET") {
      res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
      res.end('{"estado":"ok"}');
      return;
    }

    if (ruta !== "/mcp") {
      res.writeHead(404, { "Content-Type": "application/json; charset=utf-8" });
      res.end('{"error":"no_encontrado"}');
      return;
    }

    const identidad = deps.validador.autenticarRequest(req, res);
    if (!identidad) {
      return;
    }

    const server = crearServidorMCPParaRol(
      identidad,
      deps.motor,
      deps.fuente,
      modelos,
    );
    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: undefined,
      enableJsonResponse: true,
      enableDnsRebindingProtection: false,
    });

    res.on("close", () => {
      void transport.close();
      void server.close();
    });

    try {
      await server.connect(transport);
      await transport.handleRequest(req, res);
    } catch {
      if (!res.headersSent) {
        escribirErrorHTTP(
          res,
          500,
          "error_interno",
          "Error procesando solicitud MCP.",
        );
      }
    }
  };
}

export function crearServidorHTTPMarketing(deps: DependenciasMarketing): Server {
  const handler = crearHandlerMarketing(deps);
  return createServer((req, res) => {
    void handler(req, res);
  });
}
