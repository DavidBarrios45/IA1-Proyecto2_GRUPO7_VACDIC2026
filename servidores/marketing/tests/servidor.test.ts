import { createHmac } from "node:crypto";
import { mkdtemp, mkdir, rm, writeFile } from "node:fs/promises";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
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
import { CargadorModelos } from "../src/models/artifactLoader.js";
import { construirModeloAbandonoONNX } from "./helpers/onnxFixture.js";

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

async function conectarCliente(url: string, token: string): Promise<Client> {
  const cliente = new Client({ name: "test-mcp", version: "1.0.0" });
  const transporte = new StreamableHTTPClientTransport(new URL(url), {
    requestInit: {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  });
  await cliente.connect(transporte);
  return cliente;
}

function parsearTextoTool(res: Awaited<ReturnType<Client["callTool"]>>) {
  const texto = (res.content as Array<{ type: string; text: string }>)[0].text;
  return JSON.parse(texto) as Record<string, unknown>;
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
      frecuencia_total: 12,
      frecuencia_90d: 4,
      frecuencia_30d: 2,
      monto_total: 1200,
      monto_90d: 420,
      ticket_promedio: 100,
      tendencia_compras_90d: 1,
      intervalo_promedio_dias: 15,
      ratio_recencia_intervalo: 0.33,
      uso_promociones_pct: 15,
      descuento_promedio_pct: 4,
      diversidad_categorias: 4,
      antiguedad_dias: 240,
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
      frecuencia_total: 14,
      frecuencia_90d: 5,
      frecuencia_30d: 2,
      monto_total: 1450,
      monto_90d: 510,
      ticket_promedio: 103.57,
      tendencia_compras_90d: 1,
      intervalo_promedio_dias: 14,
      ratio_recencia_intervalo: 0.57,
      uso_promociones_pct: 12,
      descuento_promedio_pct: 3,
      diversidad_categorias: 5,
      antiguedad_dias: 300,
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
      frecuencia_total: 2,
      frecuencia_90d: 0,
      frecuencia_30d: 0,
      monto_total: 150,
      monto_90d: 0,
      ticket_promedio: 75,
      tendencia_compras_90d: -2,
      intervalo_promedio_dias: 45,
      ratio_recencia_intervalo: 2.11,
      uso_promociones_pct: 75,
      descuento_promedio_pct: 22,
      diversidad_categorias: 2,
      antiguedad_dias: 190,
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
      frecuencia_total: 1,
      frecuencia_90d: 0,
      frecuencia_30d: 0,
      monto_total: 80,
      monto_90d: 0,
      ticket_promedio: 80,
      tendencia_compras_90d: -1,
      intervalo_promedio_dias: 30,
      ratio_recencia_intervalo: 3.67,
      uso_promociones_pct: 80,
      descuento_promedio_pct: 25,
      diversidad_categorias: 1,
      antiguedad_dias: 110,
      categoria_principal: "especialidades",
      sucursal_habitual: "Escuintla",
      sucursal_habitual_id: 4,
    },
  ];

  const catalogoProductos = [
    {
      producto_id: 1,
      nombre: "Ibuprofeno",
      categoria: "analgésico",
      precio_venta: 18,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1, Zona 10",
    },
    {
      producto_id: 2,
      nombre: "Amoxicilina",
      categoria: "antibiótico",
      precio_venta: 45,
      requiere_receta: true,
      disponible: true,
      sucursales_disponibles: "Zona 10",
    },
    {
      producto_id: 3,
      nombre: "Jarabe antigripal agotado",
      categoria: "respiratorio",
      precio_venta: 32,
      requiere_receta: false,
      disponible: false,
      sucursales_disponibles: "",
    },
    {
      producto_id: 4,
      nombre: "Vitamina C",
      categoria: "vitaminas",
      precio_venta: 25,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1",
    },
    {
      producto_id: 5,
      nombre: "Suero oral",
      categoria: "hidratación",
      precio_venta: 15,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1, Escuintla",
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
        const esCatalogo = sql.includes("v_catalogo_publico");
        const respuesta = esFechaMax
          ? {
              columnas: ["fecha_maxima"],
              filas: [{ fecha_maxima: "2026-11-30" }],
              num_filas: 1,
            }
          : esCatalogo
            ? {
                columnas: Object.keys(catalogoProductos[0]),
                filas: catalogoProductos,
                num_filas: catalogoProductos.length,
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

describe("Servidor MCP Marketing: 8 tools, 5 resources, 3 prompts, roles y artefactos ONNX/JSON", () => {
  let tmpModelsDir: string;
  let stubBD: Awaited<ReturnType<typeof iniciarStubBD>>;
  let srvMarketing: Server;
  let urlMarketing: string;
  let motor: MotorClustering;

  beforeAll(async () => {
    tmpModelsDir = await mkdtemp(join(tmpdir(), "marketing-models-"));
    await mkdir(join(tmpModelsDir, "abandono"), { recursive: true });
    await mkdir(join(tmpModelsDir, "reglas"), { recursive: true });

    await writeFile(
      join(tmpModelsDir, "abandono", "modelo.onnx"),
      construirModeloAbandonoONNX(),
    );
    await writeFile(
      join(tmpModelsDir, "abandono", "metrics.json"),
      JSON.stringify({
        version: "abandono-v1.0-test",
        fecha_corte: "2026-10-01",
        horizonte_dias: 60,
        clasificador: "regresion_logistica_onnx",
        umbral: 0.5,
        metricas: {
          precision: 0.84,
          recall: 0.81,
          f1: 0.82,
          roc_auc: 0.89,
        },
        matriz_confusion: [
          [42, 6],
          [5, 22],
        ],
        variables_entrada: [
          "recencia_dias",
          "frecuencia_compras",
          "monto_total",
        ],
      }),
    );

    await writeFile(
      join(tmpModelsDir, "reglas", "metrics.json"),
      JSON.stringify({
        version: "reglas-v1.0-test",
        fecha_corte: "2026-11-30",
        algoritmo: "apriori",
        soporte_min: 0.02,
        confianza_min: 0.3,
        tasa_acierto_top5: 0.62,
        linea_base_mas_vendidos: 0.38,
      }),
    );
    await writeFile(
      join(tmpModelsDir, "reglas", "reglas.json"),
      JSON.stringify([
        {
          antecedente: ["Ibuprofeno"],
          consecuente: ["Amoxicilina"],
          soporte: 0.12,
          confianza: 0.8,
          lift: 3.9,
        },
        {
          antecedente: ["Ibuprofeno"],
          consecuente: ["Jarabe antigripal agotado"],
          soporte: 0.1,
          confianza: 0.72,
          lift: 3.2,
        },
        {
          antecedente: ["Ibuprofeno"],
          consecuente: ["Vitamina C"],
          soporte: 0.15,
          confianza: 0.68,
          lift: 2.5,
        },
        {
          antecedente: ["Ibuprofeno"],
          consecuente: ["Suero oral"],
          soporte: 0.09,
          confianza: 0.55,
          lift: 1.9,
        },
      ]),
    );

    stubBD = await iniciarStubBD();
    const bdClient = new ClienteMCPBaseDatos(stubBD.url, SECRETO);
    motor = new MotorClustering(bdClient);
    const modelos = new CargadorModelos(tmpModelsDir);
    await modelos.cargarAlInicio();

    const validador = new ValidadorJWT(SECRETO, ["https://inspector.local"]);
    srvMarketing = crearServidorHTTPMarketing({
      validador,
      motor,
      fuente: bdClient,
      modelos,
    });
    await new Promise<void>((resolve) =>
      srvMarketing.listen(0, "127.0.0.1", resolve),
    );
    const addr = srvMarketing.address() as AddressInfo;
    urlMarketing = `http://127.0.0.1:${addr.port}/mcp`;
  });

  afterAll(async () => {
    if (srvMarketing) {
      await new Promise<void>((resolve) => srvMarketing.close(() => resolve()));
    }
    if (stubBD) {
      await stubBD.cerrar();
    }
    if (tmpModelsDir) {
      await rm(tmpModelsDir, { recursive: true, force: true });
    }
  });

  it("rechaza los casos de token inválido 401, servicio entrante 403, Origin 403 y fallo de cliente MCP", async () => {
    const sinToken = await fetch(urlMarketing, { method: "POST" });
    expect(sinToken.status).toBe(401);
    expect(sinToken.headers.get("www-authenticate")).toBe(
      'Bearer realm="robotin"',
    );
    expect(await sinToken.json()).toMatchObject({ error: "token_ausente" });

    const ahora = Math.floor(Date.now() / 1000);
    const valido = firmar({
      rol: "gerente",
      user_id: "1",
      cliente_id: null,
      sucursal_id: null,
      exp: ahora + 300,
    });
    const partes = valido.split(".");
    const firmaAlt =
      (partes[2][0] === "A" ? "B" : "A") + partes[2].slice(1);
    const alterado = `${partes[0]}.${partes[1]}.${firmaAlt}`;

    const casosRechazo: Array<{
      nombre: string;
      authHeader?: string;
      origin?: string;
      status: number;
      error: string;
    }> = [
      {
        nombre: "firma alterada",
        authHeader: `Bearer ${alterado}`,
        status: 401,
        error: "token_invalido",
      },
      {
        nombre: "otro secreto",
        authHeader: `Bearer ${firmar(
          {
            rol: "gerente",
            user_id: "1",
            cliente_id: null,
            sucursal_id: null,
            exp: ahora + 300,
          },
          "HS256",
          "otro-secreto-invalido-0123456789abc",
        )}`,
        status: 401,
        error: "token_invalido",
      },
      {
        nombre: "alg none",
        authHeader: `Bearer ${firmar(
          {
            rol: "gerente",
            user_id: "1",
            cliente_id: null,
            sucursal_id: null,
            exp: ahora + 300,
          },
          "none",
        )}`,
        status: 401,
        error: "token_invalido",
      },
      {
        nombre: "expirado > 30s",
        authHeader: `Bearer ${firmar({
          rol: "gerente",
          user_id: "1",
          cliente_id: null,
          sucursal_id: null,
          exp: ahora - 35,
        })}`,
        status: 401,
        error: "token_expirado",
      },
      {
        nombre: "cliente sin cliente_id",
        authHeader: `Bearer ${firmar({
          rol: "cliente",
          user_id: "15",
          cliente_id: null,
          sucursal_id: null,
          exp: ahora + 300,
        })}`,
        status: 401,
        error: "token_invalido",
      },
      {
        nombre: "farmaceutico sin sucursal_id",
        authHeader: `Bearer ${firmar({
          rol: "farmaceutico",
          user_id: "3",
          cliente_id: null,
          sucursal_id: null,
          exp: ahora + 300,
        })}`,
        status: 401,
        error: "token_invalido",
      },
      {
        nombre: "gerente con sucursal_id",
        authHeader: `Bearer ${firmar({
          rol: "gerente",
          user_id: "1",
          cliente_id: null,
          sucursal_id: 2,
          exp: ahora + 300,
        })}`,
        status: 401,
        error: "token_invalido",
      },
      {
        nombre: "token de servicio entrante prohibido en :8003",
        authHeader: `Bearer ${firmar({
          rol: "gerente",
          user_id: "svc:marketing",
          cliente_id: null,
          sucursal_id: null,
          servicio: "marketing",
          exp: ahora + 300,
        })}`,
        status: 403,
        error: "rol_no_permitido",
      },
      {
        nombre: "origin no permitido",
        origin: "https://otro.local",
        status: 403,
        error: "origen_no_permitido",
      },
    ];

    for (const caso of casosRechazo) {
      const headers: Record<string, string> = {};
      if (caso.authHeader) {
        headers.Authorization = caso.authHeader;
      }
      if (caso.origin) {
        headers.Origin = caso.origin;
      }
      const resp = await fetch(urlMarketing, { method: "POST", headers });
      expect(resp.status, caso.nombre).toBe(caso.status);
      if (caso.status === 401) {
        expect(resp.headers.get("www-authenticate"), caso.nombre).toBe(
          'Bearer realm="robotin"',
        );
      }
      expect(await resp.json(), caso.nombre).toMatchObject({
        error: caso.error,
      });
    }

    // Cliente MCP real debe fallar al conectarse con token inválido (401)
    await expect(conectarCliente(urlMarketing, alterado)).rejects.toThrow();
  });

  it("expone solo productos_relacionados a cliente y excluye receta y agotados", async () => {
    const tkCliente = firmar({
      rol: "cliente",
      user_id: "15",
      cliente_id: 15,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });
    const cliente = await conectarCliente(urlMarketing, tkCliente);
    try {
      const lista = await cliente.listTools();
      expect(lista.tools.map((t) => t.name)).toEqual(["productos_relacionados"]);
      expect(cliente.getServerCapabilities()?.resources).toBeUndefined();
      expect(cliente.getServerCapabilities()?.prompts).toBeUndefined();

      const res = await cliente.callTool({
        name: "productos_relacionados",
        arguments: { producto: "ibuprofeno", n: 5 },
      });
      const datos = parsearTextoTool(res);
      expect(datos.version).toBe("reglas-v1.0-test");
      expect(datos.fecha_corte).toBe("2026-11-30");
      expect(datos.excluidos_por_rol).toBe(2);

      const recs = datos.recomendaciones as Array<{
        producto: string;
        requiere_receta: boolean;
        disponible: boolean;
      }>;
      expect(recs.map((r) => r.producto)).toEqual(["Vitamina C", "Suero oral"]);
      expect(recs.every((r) => !r.requiere_receta && r.disponible)).toBe(true);

      const toolsRestringidas: Array<{ name: string; args: Record<string, unknown> }> = [
        { name: "evaluar_k", args: { k_min: 2, k_max: 4 } },
        { name: "segmentar_clientes", args: { k: 2 } },
        { name: "describir_segmento", args: { segmento_id: 0 } },
        { name: "segmento_de_cliente", args: { cliente_id: 1 } },
        { name: "riesgo_abandono", args: { cliente_id: 1 } },
        { name: "clientes_en_riesgo", args: { n: 5 } },
        { name: "proponer_campana", args: { segmento_id: 0 } },
      ];
      for (const t of toolsRestringidas) {
        const noPermitida = await cliente.callTool({
          name: t.name,
          arguments: t.args,
        });
        expect(noPermitida.isError, t.name).toBe(true);
        expect(
          (noPermitida.content as Array<{ text: string }>)[0].text,
        ).toContain(`${t.name} not found`);
      }

      await expect(
        cliente.readResource({ uri: "marketing://variables" }),
      ).rejects.toThrow();
      await expect(
        cliente.getPrompt({ name: "explicar_segmentacion" }),
      ).rejects.toThrow();
    } finally {
      await cliente.close();
    }
  });

  it("expone solo productos_relacionados a farmaceutico sin ocultar productos con receta", async () => {
    const tkFarm = firmar({
      rol: "farmaceutico",
      user_id: "3",
      cliente_id: null,
      sucursal_id: 1,
      exp: Math.floor(Date.now() / 1000) + 300,
    });
    const farm = await conectarCliente(urlMarketing, tkFarm);
    try {
      const lista = await farm.listTools();
      expect(lista.tools.map((t) => t.name)).toEqual(["productos_relacionados"]);
      expect(farm.getServerCapabilities()?.resources).toBeUndefined();
      expect(farm.getServerCapabilities()?.prompts).toBeUndefined();

      const res = await farm.callTool({
        name: "productos_relacionados",
        arguments: { producto: "Ibuprofeno", n: 2 },
      });
      const datos = parsearTextoTool(res);
      expect(datos.excluidos_por_rol).toBe(0);
      const recs = datos.recomendaciones as Array<{ producto: string }>;
      expect(recs[0].producto).toBe("Amoxicilina");

      const denegada = await farm.callTool({
        name: "segmentar_clientes",
        arguments: { k: 2 },
      });
      expect(denegada.isError).toBe(true);
      expect((denegada.content as Array<{ text: string }>)[0].text).toContain(
        "segmentar_clientes not found",
      );
    } finally {
      await farm.close();
    }
  });

  it("expone las 8 tools, 5 resources y 3 prompts al gerente y ejecuta ONNX + K-means dinámico", async () => {
    const tkGerente = firmar({
      rol: "gerente",
      user_id: "1",
      cliente_id: null,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });
    const gerente = await conectarCliente(urlMarketing, tkGerente);
    try {
      const tools = await gerente.listTools();
      expect(tools.tools.map((t) => t.name).sort()).toEqual([
        "clientes_en_riesgo",
        "describir_segmento",
        "evaluar_k",
        "productos_relacionados",
        "proponer_campana",
        "riesgo_abandono",
        "segmentar_clientes",
        "segmento_de_cliente",
      ]);

      const resources = await gerente.listResources();
      expect(resources.resources.map((r) => r.uri).sort()).toEqual([
        "marketing://modelos/abandono",
        "marketing://reglas-asociacion",
        "marketing://segmentacion/actual",
        "marketing://variables",
      ]);

      const templates = await gerente.listResourceTemplates();
      expect(templates.resourceTemplates.map((t) => t.uriTemplate)).toEqual([
        "marketing://segmentos/{id}",
      ]);

      const prompts = await gerente.listPrompts();
      expect(prompts.prompts.map((p) => p.name).sort()).toEqual([
        "explicar_segmentacion",
        "plan_de_campanas",
        "plan_de_retencion",
      ]);

      // 1) evaluar_k y segmentar_clientes con k dinámico
      const evalRes = parsearTextoTool(
        await gerente.callTool({
          name: "evaluar_k",
          arguments: { k_min: 2, k_max: 3 },
        }),
      );
      expect(evalRes.k_sugerido).toBe(2);

      // segmentar_clientes sin k debe fallar validación de esquema
      const sinK = await gerente.callTool({
        name: "segmentar_clientes",
        arguments: {},
      });
      expect(sinK.isError).toBe(true);
      expect((sinK.content as Array<{ text: string }>)[0].text).toContain(
        "expected number, received undefined at k",
      );

      const segRes3 = parsearTextoTool(
        await gerente.callTool({
          name: "segmentar_clientes",
          arguments: { k: 3 },
        }),
      );
      expect(segRes3.k).toBe(3);
      expect((segRes3.segmentos as unknown[]).length).toBe(3);

      const segRes = parsearTextoTool(
        await gerente.callTool({
          name: "segmentar_clientes",
          arguments: { k: 2 },
        }),
      );
      expect(segRes.k).toBe(2);
      expect((segRes.segmentos as unknown[]).length).toBe(2);

      // 2) describir_segmento, segmento_de_cliente y proponer_campana
      const descRes = parsearTextoTool(
        await gerente.callTool({
          name: "describir_segmento",
          arguments: { segmento_id: 0 },
        }),
      );
      expect(descRes.segmento_id).toBe(0);

      const asigRes = parsearTextoTool(
        await gerente.callTool({
          name: "segmento_de_cliente",
          arguments: { cliente_id: 3 },
        }),
      );
      expect(asigRes.cliente_id).toBe(3);

      const campRes = parsearTextoTool(
        await gerente.callTool({
          name: "proponer_campana",
          arguments: { segmento_id: 0, objetivo: "Retención de clientes" },
        }),
      );
      expect(campRes.objetivo).toBe("Retención de clientes");
      expect((campRes.productos_sugeridos as string[]).length).toBeGreaterThan(0);

      // 3) Inferencia ONNX real con riesgo_abandono y clientes_en_riesgo
      const riesgoDoom = parsearTextoTool(
        await gerente.callTool({
          name: "riesgo_abandono",
          arguments: { cliente_id: 3 },
        }),
      );
      expect(riesgoDoom.version).toBe("abandono-v1.0-test");
      expect(riesgoDoom.fecha_corte).toBe("2026-10-01");
      expect(riesgoDoom.en_riesgo).toBe(true);
      expect(Number(riesgoDoom.probabilidad_abandono)).toBeGreaterThan(0.5);
      expect(
        (riesgoDoom.variables_mas_influyentes as unknown[]).length,
      ).toBeGreaterThan(0);

      const listaRiesgo = parsearTextoTool(
        await gerente.callTool({
          name: "clientes_en_riesgo",
          arguments: { n: 10 },
        }),
      );
      expect(listaRiesgo.version).toBe("abandono-v1.0-test");
      const clientesRiesgo = listaRiesgo.clientes as Array<{
        cliente_id: number;
        segmento_id: number | null;
      }>;
      expect(clientesRiesgo.map((c) => c.cliente_id).sort()).toEqual([3, 4]);

      const segDoom = clientesRiesgo[0].segmento_id!;
      const listaFiltrada = parsearTextoTool(
        await gerente.callTool({
          name: "clientes_en_riesgo",
          arguments: { n: 10, segmento_id: segDoom },
        }),
      );
      expect(
        (listaFiltrada.clientes as Array<{ segmento_id: number }>).every(
          (c) => c.segmento_id === segDoom,
        ),
      ).toBe(true);

      // 4) Lectura de los 5 resources y los 3 prompts
      for (const uri of [
        "marketing://variables",
        "marketing://segmentacion/actual",
        "marketing://segmentos/0",
        "marketing://modelos/abandono",
        "marketing://reglas-asociacion",
      ]) {
        const readRes = await gerente.readResource({ uri });
        expect(readRes.contents.length).toBe(1);
        expect(() =>
          JSON.parse((readRes.contents[0] as { text: string }).text),
        ).not.toThrow();
      }

      const p1 = await gerente.getPrompt({
        name: "plan_de_campanas",
        arguments: { mes: "enero" },
      });
      expect(p1.messages[0].content.text).toContain("enero");

      const p2 = await gerente.getPrompt({ name: "explicar_segmentacion" });
      expect(p2.messages[0].content.text).toContain("marketing://segmentacion/actual");

      const p3 = await gerente.getPrompt({
        name: "plan_de_retencion",
        arguments: { segmento_id: "0" },
      });
      expect(p3.messages[0].content.text).toContain("segmento 0");
    } finally {
      await gerente.close();
    }
  });

  it("arranca sin errores cuando models/ aún no tiene artefactos e informa estado pendiente", async () => {
    const dirVacio = await mkdtemp(join(tmpdir(), "marketing-vacio-"));
    try {
      const modelosVacios = new CargadorModelos(dirVacio);
      await modelosVacios.cargarAlInicio();

      const validador = new ValidadorJWT(SECRETO, []);
      const srv = crearServidorHTTPMarketing({
        validador,
        motor,
        fuente: new ClienteMCPBaseDatos(stubBD.url, SECRETO),
        modelos: modelosVacios,
      });
      await new Promise<void>((resolve) => srv.listen(0, "127.0.0.1", resolve));
      const addr = srv.address() as AddressInfo;
      const tkGerente = firmar({
        rol: "gerente",
        user_id: "1",
        cliente_id: null,
        sucursal_id: null,
        exp: Math.floor(Date.now() / 1000) + 300,
      });
      const cli = await conectarCliente(
        `http://127.0.0.1:${addr.port}/mcp`,
        tkGerente,
      );
      try {
        const resModelo = await cli.readResource({
          uri: "marketing://modelos/abandono",
        });
        const ficha = JSON.parse(
          (resModelo.contents[0] as { text: string }).text,
        ) as { disponible: boolean };
        expect(ficha.disponible).toBe(false);

        const riesgoErr = await cli.callTool({
          name: "riesgo_abandono",
          arguments: { cliente_id: 1 },
        });
        expect(riesgoErr.isError).toBe(true);
      } finally {
        await cli.close();
        await new Promise<void>((resolve) => srv.close(() => resolve()));
      }
    } finally {
      await rm(dirVacio, { recursive: true, force: true });
    }
  });
});
