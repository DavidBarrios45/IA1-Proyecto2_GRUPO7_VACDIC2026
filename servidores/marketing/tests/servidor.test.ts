import { createHmac } from "node:crypto";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { z } from "zod";
import { ValidadorJWT } from "../src/auth/jwt.js";
import { MotorClustering } from "../src/clustering/kmeans.js";
import { ClienteMCPBaseDatos } from "../src/db/bdClient.js";
import { crearServidorHTTPMarketing } from "../src/mcp/servidor.js";

const SECRETO = "secreto-local-de-pruebas-integracion-0123";

function firmar(
  claims: Record<string, unknown>,
  alg = "HS256",
  secreto = SECRETO,
): string {
  const cab = Buffer.from(JSON.stringify({ alg, typ: "JWT" })).toString(
    "base64url",
  );
  const cuerpo = Buffer.from(JSON.stringify(claims)).toString("base64url");
  const datos = `${cab}.${cuerpo}`;
  const firma = createHmac("sha256", Buffer.from(secreto, "utf-8"))
    .update(datos, "ascii")
    .digest("base64url");
  return `${datos}.${firma}`;
}

async function iniciarStubBD(): Promise<{
  url: string;
  consultasRecibidas: string[];
  cerrar: () => Promise<void>;
}> {
  const consultasRecibidas: string[] = [];
  const filasClientes = [
    {
      cliente_id: 1,
      nombre: "Peter Parker",
      afiliado_lealtad: false,
      recencia_dias: 5,
      frecuencia_compras: 12,
      monto_total: 1200,
      ticket_promedio: 100,
      uso_promociones_pct: 15,
      descuento_promedio_pct: 4,
      diversidad_categorias: 4,
      categoria_principal: "analgésico",
      sucursal_habitual: "Zona 1",
      sucursal_habitual_id: 1,
    },
    {
      cliente_id: 2,
      nombre: "Wanda Maximoff",
      afiliado_lealtad: true,
      recencia_dias: 8,
      frecuencia_compras: 14,
      monto_total: 1450,
      ticket_promedio: 103.57,
      uso_promociones_pct: 12,
      descuento_promedio_pct: 3,
      diversidad_categorias: 5,
      categoria_principal: "analgésico",
      sucursal_habitual: "Zona 10",
      sucursal_habitual_id: 2,
    },
    {
      cliente_id: 3,
      nombre: "Victor von Doom",
      afiliado_lealtad: true,
      recencia_dias: 95,
      frecuencia_compras: 2,
      monto_total: 150,
      ticket_promedio: 75,
      uso_promociones_pct: 75,
      descuento_promedio_pct: 22,
      diversidad_categorias: 2,
      categoria_principal: "especialidades",
      sucursal_habitual: "Zona 10",
      sucursal_habitual_id: 2,
    },
    {
      cliente_id: 4,
      nombre: "Bruce Banner",
      afiliado_lealtad: true,
      recencia_dias: 110,
      frecuencia_compras: 1,
      monto_total: 80,
      ticket_promedio: 80,
      uso_promociones_pct: 80,
      descuento_promedio_pct: 25,
      diversidad_categorias: 1,
      categoria_principal: "especialidades",
      sucursal_habitual: "Escuintla",
      sucursal_habitual_id: 4,
    },
  ];

  const srv = createServer(async (req, res) => {
    const auth = req.headers.authorization ?? "";
    const [, tk] = auth.split(" ");
    if (!tk) {
      res.writeHead(401).end('{"error":"token_ausente"}');
      return;
    }
    const payload = JSON.parse(
      Buffer.from(tk.split(".")[1], "base64url").toString("utf-8"),
    );
    if (
      payload.servicio !== "marketing" ||
      payload.rol !== "gerente" ||
      payload.user_id !== "svc:marketing"
    ) {
      res.writeHead(403).end('{"error":"rol_no_permitido"}');
      return;
    }

    const mcp = new McpServer({ name: "StubBD", version: "0.1.0" });
    mcp.registerTool(
      "consultar",
      {
        description: "Stub consultar",
        inputSchema: {
          sql: z.string(),
          limite: z.number().optional(),
        },
      },
      async ({ sql }) => {
        consultasRecibidas.push(sql);
        const esFechaMax = sql.includes("fecha_maxima");
        const respuesta = esFechaMax
          ? {
              columnas: ["fecha_maxima"],
              filas: [{ fecha_maxima: "2026-11-30" }],
              num_filas: 1,
            }
          : {
              columnas: Object.keys(filasClientes[0]),
              filas: filasClientes,
              num_filas: filasClientes.length,
            };
        return {
          content: [{ type: "text", text: JSON.stringify(respuesta) }],
        };
      },
    );

    const transport = new StreamableHTTPServerTransport({
      sessionIdGenerator: undefined,
      enableJsonResponse: true,
    });
    await mcp.connect(transport);
    await transport.handleRequest(req, res);
  });

  await new Promise<void>((resolve) => srv.listen(0, "127.0.0.1", resolve));
  const addr = srv.address() as AddressInfo;
  return {
    url: `http://127.0.0.1:${addr.port}/mcp`,
    consultasRecibidas,
    cerrar: () => new Promise((resolve) => srv.close(() => resolve())),
  };
}

describe("Servidor MCP Marketing y cliente MCP hacia Base de datos", () => {
  let stubBD: Awaited<ReturnType<typeof iniciarStubBD>>;
  let srvMarketing: Server;
  let urlMarketing: string;
  let motor: MotorClustering;

  beforeAll(async () => {
    stubBD = await iniciarStubBD();
    const bdClient = new ClienteMCPBaseDatos(stubBD.url, SECRETO);
    motor = new MotorClustering(bdClient);

    const validador = new ValidadorJWT(SECRETO, ["https://inspector.local"]);
    srvMarketing = crearServidorHTTPMarketing({ validador, motor });
    await new Promise<void>((resolve) =>
      srvMarketing.listen(0, "127.0.0.1", resolve),
    );
    const addr = srvMarketing.address() as AddressInfo;
    urlMarketing = `http://127.0.0.1:${addr.port}/mcp`;
  });

  afterAll(async () => {
    await new Promise<void>((resolve) => srvMarketing.close(() => resolve()));
    await stubBD.cerrar();
  });

  it("rechaza solicitudes sin token, con token alterado o con Origin no permitido", async () => {
    const sinToken = await fetch(urlMarketing, { method: "POST" });
    expect(sinToken.status).toBe(401);
    expect(sinToken.headers.get("www-authenticate")).toBe(
      'Bearer realm="robotin"',
    );
    expect(await sinToken.json()).toMatchObject({ error: "token_ausente" });

    const valido = firmar({
      rol: "gerente",
      user_id: "1",
      cliente_id: null,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });
    const partes = valido.split(".");
    const firmaAlt =
      (partes[2][0] === "A" ? "B" : "A") + partes[2].slice(1);
    const alterado = `${partes[0]}.${partes[1]}.${firmaAlt}`;

    const respAlterado = await fetch(urlMarketing, {
      method: "POST",
      headers: { Authorization: `Bearer ${alterado}` },
    });
    expect(respAlterado.status).toBe(401);
    expect(await respAlterado.json()).toMatchObject({ error: "token_invalido" });

    const originMalo = await fetch(urlMarketing, {
      method: "POST",
      headers: { Origin: "https://otro.local" },
    });
    expect(originMalo.status).toBe(403);
    expect(await originMalo.json()).toMatchObject({
      error: "origen_no_permitido",
    });
  });

  it("conecta con cliente MCP oficial por Streamable HTTP y ejecuta estado_marketing", async () => {
    const tokenGerente = firmar({
      rol: "gerente",
      user_id: "1",
      cliente_id: null,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });

    const cliente = new Client({ name: "test-mcp", version: "1.0.0" });
    const transporte = new StreamableHTTPClientTransport(new URL(urlMarketing), {
      requestInit: {
        headers: {
          Authorization: `Bearer ${tokenGerente}`,
        },
      },
    });

    await cliente.connect(transporte);
    try {
      const lista = await cliente.listTools();
      expect(lista.tools.map((t) => t.name)).toEqual(["estado_marketing"]);

      const res = await cliente.callTool({
        name: "estado_marketing",
        arguments: {},
      });
      const texto = (res.content as Array<{ type: string; text: string }>)[0]
        .text;
      expect(JSON.parse(texto)).toEqual({
        estado: "Marketing disponible",
        rol: "gerente",
      });
    } finally {
      await cliente.close();
    }
  });

  it("obtiene variables por cliente vía MCP (:8004) con token de servicio y ejecuta K-means", async () => {
    const evaluacion = await motor.evaluarK(2, 3);
    expect(stubBD.consultasRecibidas.length).toBeGreaterThanOrEqual(2);
    expect(evaluacion.fecha_referencia).toBe("2026-11-30");
    expect(evaluacion.total_clientes).toBe(4);
    expect(evaluacion.k_sugerido).toBe(2);

    const seg = await motor.segmentarClientes(evaluacion.k_sugerido);
    expect(seg.segmentos).toHaveLength(2);
    expect(motor.segmentoDeCliente(1).segmento_id).toBe(
      motor.segmentoDeCliente(2).segmento_id,
    );
    expect(motor.segmentoDeCliente(3).segmento_id).toBe(
      motor.segmentoDeCliente(4).segmento_id,
    );
    expect(motor.segmentoDeCliente(1).segmento_id).not.toBe(
      motor.segmentoDeCliente(3).segmento_id,
    );
  });
});
