import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { type Identidad, ValidadorJWT, escribirErrorHTTP } from "../auth/jwt.js";
import type { MotorClustering } from "../clustering/kmeans.js";

export interface DependenciasMarketing {
  validador: ValidadorJWT;
  motor?: MotorClustering;
}

export function crearServidorMCPParaRol(
  identidad: Identidad,
  _motor?: MotorClustering,
): McpServer {
  const server = new McpServer({
    name: "Marketing",
    version: "0.1.0",
  });

  // Esqueleto T2.3: estado_marketing valida transporte HTTP + JWT por rol.
  // Las 8 tools, 5 resources y 3 prompts completos se registran en T3.8 (#32).
  server.registerTool(
    "estado_marketing",
    {
      description:
        "Verifica que el servidor MCP de Marketing responde autenticado por Streamable HTTP.",
      annotations: {
        readOnlyHint: true,
      },
    },
    async () => ({
      content: [
        {
          type: "text",
          text: JSON.stringify({
            estado: "Marketing disponible",
            rol: identidad.rol,
          }),
        },
      ],
    }),
  );

  return server;
}

export function crearHandlerMarketing(deps: DependenciasMarketing) {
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

    const server = crearServidorMCPParaRol(identidad, deps.motor);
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
  return createServer((req, res) => {
    void crearHandlerMarketing(deps)(req, res);
  });
}
