import { createHmac } from "node:crypto";
import { cp, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import type { Server } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { ValidadorJWT } from "../src/auth/jwt.js";
import { MotorClustering } from "../src/clustering/kmeans.js";
import type {
  FilaClienteAbandonoBD,
  FuenteDatosMarketing,
  ProductoCatalogoBD,
} from "../src/db/bdClient.js";
import { crearServidorHTTPMarketing } from "../src/mcp/servidor.js";
import { CargadorModelos } from "../src/models/artifactLoader.js";

const SECRETO = "secreto-local-de-pruebas-modelos-reales-01";
const MODELS_REALES_DIR = resolve(process.cwd(), "../../models");

function firmar(claims: Record<string, unknown>): string {
  const cab = Buffer.from(JSON.stringify({ alg: "HS256", typ: "JWT" })).toString(
    "base64url",
  );
  const cuerpo = Buffer.from(JSON.stringify(claims)).toString("base64url");
  const datos = `${cab}.${cuerpo}`;
  const firma = createHmac("sha256", Buffer.from(SECRETO, "utf-8"))
    .update(datos, "ascii")
    .digest("base64url");
  return `${datos}.${firma}`;
}

async function conectarCliente(url: string, token: string): Promise<Client> {
  const cliente = new Client({ name: "test-modelos-reales", version: "1.0.0" });
  const transporte = new StreamableHTTPClientTransport(new URL(url), {
    requestInit: { headers: { Authorization: `Bearer ${token}` } },
  });
  await cliente.connect(transporte);
  return cliente;
}

function parsearTool(res: Awaited<ReturnType<Client["callTool"]>>) {
  expect(res.isError).not.toBe(true);
  const texto = (res.content as Array<{ type: string; text: string }>)[0].text;
  return JSON.parse(texto) as Record<string, unknown>;
}

describe("Integración de artefactos reales de models/ (ONNX de M11 + reglas.json de M12)", () => {
  let srv: Server;
  let url: string;
  let metricsAbandono: {
    version: string;
    fecha_corte: string;
    umbral: number;
    variables_entrada: string[];
  };
  let metricsReglas: {
    version: string;
    fecha_corte: string;
  };

  const clientesPrueba: FilaClienteAbandonoBD[] = [
    {
      cliente_id: 15,
      nombre: "Cliente Activo",
      afiliado_lealtad: true,
      recencia_dias: 4,
      frecuencia_compras: 30,
      frecuencia_total: 30,
      frecuencia_90d: 8,
      frecuencia_30d: 3,
      monto_total: 4200,
      monto_90d: 1100,
      ticket_promedio: 140,
      tendencia_compras_90d: 1,
      intervalo_promedio_dias: 12,
      ratio_recencia_intervalo: 0.33,
      uso_promociones_pct: 5,
      descuento_promedio_pct: 1,
      diversidad_categorias: 8,
      antiguedad_dias: 420,
      categoria_principal: "analgésico",
      sucursal_habitual: "Zona 1",
      sucursal_habitual_id: 1,
    },
    {
      cliente_id: 99,
      nombre: "Cliente Inactivo Riesgo",
      afiliado_lealtad: false,
      recencia_dias: 160,
      frecuencia_compras: 3,
      frecuencia_total: 3,
      frecuencia_90d: 0,
      frecuencia_30d: 0,
      monto_total: 180,
      monto_90d: 0,
      ticket_promedio: 60,
      tendencia_compras_90d: -3,
      intervalo_promedio_dias: 45,
      ratio_recencia_intervalo: 3.55,
      uso_promociones_pct: 0,
      descuento_promedio_pct: 0,
      diversidad_categorias: 2,
      antiguedad_dias: 350,
      categoria_principal: "antigripal",
      sucursal_habitual: "Escuintla",
      sucursal_habitual_id: 4,
    },
  ];

  // Catálogo controlado para probar coincidencia normalizada y exclusión de receta/agotados sobre reglas.json real
  const catalogoPrueba: ProductoCatalogoBD[] = [
    {
      producto_id: 5,
      nombre: "Antigripal",
      categoria: "antigripal",
      precio_venta: 25,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1, Zona 10",
    },
    {
      producto_id: 6,
      nombre: "Jarabe para la tos",
      categoria: "antigripal",
      precio_venta: 34,
      requiere_receta: false,
      disponible: false, // Simula producto agotado para validar exclusión a cliente
      sucursales_disponibles: "",
    },
    {
      producto_id: 7,
      nombre: "Pañuelos desechables",
      categoria: "cuidado personal",
      precio_venta: 12,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1",
    },
    {
      producto_id: 8,
      nombre: "Vitamina C",
      categoria: "vitaminas",
      precio_venta: 30,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 10",
    },
    {
      producto_id: 9,
      nombre: "Suero oral",
      categoria: "hidratación",
      precio_venta: 18,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1",
    },
    {
      producto_id: 17,
      nombre: "Vibranium-C",
      categoria: "especialidades",
      precio_venta: 95,
      requiere_receta: true, // Simula restricción de receta para validar exclusión a cliente
      disponible: true,
      sucursales_disponibles: "Zona 10",
    },
    {
      producto_id: 18,
      nombre: "Multiversina",
      categoria: "especialidades",
      precio_venta: 110,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1",
    },
  ];

  const fuente: FuenteDatosMarketing = {
    obtenerClientesAgregados: async () => ({
      fechaReferencia: "2026-11-30",
      clientes: clientesPrueba,
    }),
    obtenerClientesAbandono: async () => ({
      fechaReferencia: "2026-11-30",
      clientes: clientesPrueba,
    }),
    obtenerCatalogoPublico: async () => catalogoPrueba,
  };

  beforeAll(async () => {
    metricsAbandono = JSON.parse(
      await readFile(resolve(MODELS_REALES_DIR, "abandono/metrics.json"), "utf-8"),
    );
    metricsReglas = JSON.parse(
      await readFile(resolve(MODELS_REALES_DIR, "reglas/metrics.json"), "utf-8"),
    );

    const modelos = new CargadorModelos(MODELS_REALES_DIR);
    await modelos.cargarAlInicio();

    const validador = new ValidadorJWT(SECRETO, []);
    const motor = new MotorClustering(fuente);
    srv = crearServidorHTTPMarketing({ validador, motor, fuente, modelos });
    await new Promise<void>((resolveListen) =>
      srv.listen(0, "127.0.0.1", resolveListen),
    );
    const addr = srv.address() as AddressInfo;
    url = `http://127.0.0.1:${addr.port}/mcp`;
  });

  afterAll(async () => {
    if (srv) {
      await new Promise<void>((resolveClose) => srv.close(() => resolveClose()));
    }
  });

  it("ejecuta riesgo_abandono y clientes_en_riesgo con el ONNX real de models/abandono/ reportando versión y fecha_corte", async () => {
    const tkGerente = firmar({
      rol: "gerente",
      user_id: "1",
      cliente_id: null,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });
    const gerente = await conectarCliente(url, tkGerente);
    try {
      const fichaRes = await gerente.readResource({
        uri: "marketing://modelos/abandono",
      });
      const ficha = JSON.parse(
        (fichaRes.contents[0] as { text: string }).text,
      ) as { disponible: boolean; version: string; fecha_corte: string };
      expect(ficha.disponible).toBe(true);
      expect(ficha.version).toBe(metricsAbandono.version);
      expect(ficha.fecha_corte).toBe(metricsAbandono.fecha_corte);

      const activo = parsearTool(
        await gerente.callTool({
          name: "riesgo_abandono",
          arguments: { cliente_id: 15 },
        }),
      );
      expect(activo.version).toBe(metricsAbandono.version);
      expect(activo.fecha_corte).toBe(metricsAbandono.fecha_corte);
      expect(activo.en_riesgo).toBe(false);
      expect(Number(activo.probabilidad_abandono)).toBeLessThan(
        metricsAbandono.umbral,
      );

      const inactivo = parsearTool(
        await gerente.callTool({
          name: "riesgo_abandono",
          arguments: { cliente_id: 99 },
        }),
      );
      expect(inactivo.version).toBe(metricsAbandono.version);
      expect(inactivo.fecha_corte).toBe(metricsAbandono.fecha_corte);
      expect(inactivo.en_riesgo).toBe(true);
      expect(Number(inactivo.probabilidad_abandono)).toBeGreaterThanOrEqual(
        metricsAbandono.umbral,
      );
      expect(
        (inactivo.variables_mas_influyentes as unknown[]).length,
      ).toBeGreaterThan(0);

      const lista = parsearTool(
        await gerente.callTool({
          name: "clientes_en_riesgo",
          arguments: { n: 10 },
        }),
      );
      expect(lista.version).toBe(metricsAbandono.version);
      expect(lista.fecha_corte).toBe(metricsAbandono.fecha_corte);
      const ids = (lista.clientes as Array<{ cliente_id: number }>).map(
        (c) => c.cliente_id,
      );
      expect(ids).toEqual([99]);
    } finally {
      await gerente.close();
    }
  });

  it("ejecuta productos_relacionados con el reglas.json real de models/reglas/ y aplica filtro por rol", async () => {
    const tkCliente = firmar({
      rol: "cliente",
      user_id: "15",
      cliente_id: 15,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });
    const tkGerente = firmar({
      rol: "gerente",
      user_id: "1",
      cliente_id: null,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });

    const cliente = await conectarCliente(url, tkCliente);
    const gerente = await conectarCliente(url, tkGerente);
    try {
      const regRes = await gerente.readResource({
        uri: "marketing://reglas-asociacion",
      });
      const estadoReg = JSON.parse(
        (regRes.contents[0] as { text: string }).text,
      ) as { disponible: boolean; version: string; fecha_corte: string; total_reglas: number };
      expect(estadoReg.disponible).toBe(true);
      expect(estadoReg.version).toBe(metricsReglas.version);
      expect(estadoReg.fecha_corte).toBe(metricsReglas.fecha_corte);
      expect(estadoReg.total_reglas).toBeGreaterThan(0);

      // Coincidencia normalizada sin tilde/ñ: "panuelos desechables" -> "Antigripal"
      const relPanuelos = parsearTool(
        await cliente.callTool({
          name: "productos_relacionados",
          arguments: { producto: "panuelos desechables", n: 5 },
        }),
      );
      expect(relPanuelos.version).toBe(metricsReglas.version);
      expect(relPanuelos.fecha_corte).toBe(metricsReglas.fecha_corte);
      expect(
        (relPanuelos.recomendaciones as Array<{ producto: string }>).map(
          (r) => r.producto,
        ),
      ).toContain("Antigripal");

      // Antigripal en reglas.json sugiere Pañuelos desechables (disponible) y Jarabe para la tos (agotado en fixture)
      const relAntigripalCli = parsearTool(
        await cliente.callTool({
          name: "productos_relacionados",
          arguments: { producto: "Antigripal", n: 5 },
        }),
      );
      const recsCli = relAntigripalCli.recomendaciones as Array<{
        producto: string;
        requiere_receta: boolean;
        disponible: boolean;
      }>;
      expect(recsCli.map((r) => r.producto)).toEqual(["Pañuelos desechables"]);
      expect(recsCli.every((r) => !r.requiere_receta && r.disponible)).toBe(true);

      // Vitamina C en reglas.json sugiere Vibranium-C (marcado con receta en fixture -> excluido a cliente, visible a gerente)
      const relVitCli = parsearTool(
        await cliente.callTool({
          name: "productos_relacionados",
          arguments: { producto: "Vitamina C", n: 5 },
        }),
      );
      expect((relVitCli.recomendaciones as unknown[]).length).toBe(0);
      expect(relVitCli.excluidos_por_rol).toBe(1);

      const relVitGer = parsearTool(
        await gerente.callTool({
          name: "productos_relacionados",
          arguments: { producto: "Vitamina C", n: 5 },
        }),
      );
      expect(
        (relVitGer.recomendaciones as Array<{ producto: string }>).map(
          (r) => r.producto,
        ),
      ).toContain("Vibranium-C");
    } finally {
      await cliente.close();
      await gerente.close();
    }
  });
});

describe("Verificación tras reinicio con modelos nuevos y decisión de k en vivo (#50)", () => {
  const clientesSegmentacion: FilaClienteAbandonoBD[] = [
    // Grupo 1: frecuentes de alto valor (recencia baja, monto alto)
    ...[1, 2, 3].map((i) => ({
      cliente_id: i,
      nombre: `Frecuente ${i}`,
      afiliado_lealtad: true,
      recencia_dias: 3 + i,
      frecuencia_compras: 28 + i,
      frecuencia_total: 28 + i,
      frecuencia_90d: 8,
      frecuencia_30d: 3,
      monto_total: 3800 + i * 150,
      monto_90d: 1000,
      ticket_promedio: 135,
      tendencia_compras_90d: 2,
      intervalo_promedio_dias: 10,
      ratio_recencia_intervalo: 0.4,
      uso_promociones_pct: 5,
      descuento_promedio_pct: 1,
      diversidad_categorias: 7,
      antiguedad_dias: 410,
      categoria_principal: "vitaminas",
      sucursal_habitual: "Zona 10",
      sucursal_habitual_id: 2,
    })),
    // Grupo 2: sensibles a promociones (recencia media, uso alto de promos)
    ...[4, 5, 6].map((i) => ({
      cliente_id: i,
      nombre: `Promocional ${i}`,
      afiliado_lealtad: true,
      recencia_dias: 28 + i,
      frecuencia_compras: 14 + (i - 4),
      frecuencia_total: 14 + (i - 4),
      frecuencia_90d: 3,
      frecuencia_30d: 1,
      monto_total: 1100 + i * 40,
      monto_90d: 280,
      ticket_promedio: 78,
      tendencia_compras_90d: 0,
      intervalo_promedio_dias: 22,
      ratio_recencia_intervalo: 1.3,
      uso_promociones_pct: 75,
      descuento_promedio_pct: 14,
      diversidad_categorias: 4,
      antiguedad_dias: 360,
      categoria_principal: "analgésico",
      sucursal_habitual: "Zona 1",
      sucursal_habitual_id: 1,
    })),
    // Grupo 3: en enfriamiento / riesgo alto de abandono
    ...[7, 8, 9].map((i) => ({
      cliente_id: i,
      nombre: `Riesgo ${i}`,
      afiliado_lealtad: false,
      recencia_dias: 155 + i * 5,
      frecuencia_compras: 3,
      frecuencia_total: 3,
      frecuencia_90d: 0,
      frecuencia_30d: 0,
      monto_total: 190 + i * 10,
      monto_90d: 0,
      ticket_promedio: 65,
      tendencia_compras_90d: -3,
      intervalo_promedio_dias: 45,
      ratio_recencia_intervalo: 3.6,
      uso_promociones_pct: 0,
      descuento_promedio_pct: 0,
      diversidad_categorias: 2,
      antiguedad_dias: 340,
      categoria_principal: "antigripal",
      sucursal_habitual: "Escuintla",
      sucursal_habitual_id: 4,
    })),
  ];

  const catalogoAlterno: ProductoCatalogoBD[] = [
    {
      producto_id: 5,
      nombre: "Antigripal",
      categoria: "antigripal",
      precio_venta: 25,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1, Zona 10",
    },
    {
      producto_id: 7,
      nombre: "Pañuelos desechables",
      categoria: "cuidado personal",
      precio_venta: 12,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 1",
    },
    {
      producto_id: 8,
      nombre: "Vitamina C",
      categoria: "vitaminas",
      precio_venta: 30,
      requiere_receta: false,
      disponible: true,
      sucursales_disponibles: "Zona 10",
    },
  ];

  const fuenteAlterna: FuenteDatosMarketing = {
    obtenerClientesAgregados: async () => ({
      fechaReferencia: "2026-11-20",
      clientes: clientesSegmentacion,
    }),
    obtenerClientesAbandono: async () => ({
      fechaReferencia: "2026-11-20",
      clientes: clientesSegmentacion,
    }),
    obtenerCatalogoPublico: async () => catalogoAlterno,
  };

  async function iniciarInstancia(dirModels: string): Promise<{ srv: Server; url: string }> {
    const modelos = new CargadorModelos(dirModels);
    await modelos.cargarAlInicio();
    const validador = new ValidadorJWT(SECRETO, []);
    const motor = new MotorClustering(fuenteAlterna);
    const srv = crearServidorHTTPMarketing({
      validador,
      motor,
      fuente: fuenteAlterna,
      modelos,
    });
    await new Promise<void>((r) => srv.listen(0, "127.0.0.1", r));
    const addr = srv.address() as AddressInfo;
    return { srv, url: `http://127.0.0.1:${addr.port}/mcp` };
  }

  async function detenerInstancia(srv: Server): Promise<void> {
    await new Promise<void>((r) => srv.close(() => r()));
  }

  it("carga artefactos nuevos al reiniciar, reporta versión/fecha nuevas y decide k en vivo", async () => {
    const dirTmp = await mkdtemp(join(tmpdir(), "marketing-reinicio-50-"));
    const tkGerente = firmar({
      rol: "gerente",
      user_id: "1",
      cliente_id: null,
      sucursal_id: null,
      exp: Math.floor(Date.now() / 1000) + 300,
    });

    try {
      await cp(resolve(MODELS_REALES_DIR, "abandono"), join(dirTmp, "abandono"), {
        recursive: true,
      });
      await cp(resolve(MODELS_REALES_DIR, "reglas"), join(dirTmp, "reglas"), {
        recursive: true,
      });

      const metricsOrigAb = JSON.parse(
        await readFile(join(dirTmp, "abandono", "metrics.json"), "utf-8"),
      ) as Record<string, unknown>;
      const metricsOrigReg = JSON.parse(
        await readFile(join(dirTmp, "reglas", "metrics.json"), "utf-8"),
      ) as Record<string, unknown>;

      // 1) Primera instancia con los modelos originales
      const inst1 = await iniciarInstancia(dirTmp);
      try {
        const cli1 = await conectarCliente(inst1.url, tkGerente);
        try {
          const r1 = parsearTool(
            await cli1.callTool({
              name: "riesgo_abandono",
              arguments: { cliente_id: 7 },
            }),
          );
          expect(r1.version).toBe(metricsOrigAb.version);
          expect(r1.fecha_corte).toBe(metricsOrigAb.fecha_corte);
        } finally {
          await cli1.close();
        }
      } finally {
        await detenerInstancia(inst1.srv);
      }

      // 2) Simula reentrenamiento del pipeline sobre base alterna (nueva versión y fecha de corte)
      const nuevaVersion = "2.0.0-alterna";
      const nuevaFechaAbandono = "2026-11-15";
      const nuevaFechaReglas = "2026-11-10";

      await writeFile(
        join(dirTmp, "abandono", "metrics.json"),
        JSON.stringify(
          {
            ...metricsOrigAb,
            version: nuevaVersion,
            fecha_corte: nuevaFechaAbandono,
          },
          null,
          2,
        ),
        "utf-8",
      );
      await writeFile(
        join(dirTmp, "reglas", "metrics.json"),
        JSON.stringify(
          {
            ...metricsOrigReg,
            version: nuevaVersion,
            fecha_corte: nuevaFechaReglas,
          },
          null,
          2,
        ),
        "utf-8",
      );
      const reglasCrudas = JSON.parse(
        await readFile(join(dirTmp, "reglas", "reglas.json"), "utf-8"),
      ) as Array<Record<string, unknown>>;
      const reglasNuevas = [
        ...reglasCrudas,
        {
          antecedente: ["Pañuelos desechables"],
          consecuente: ["Vitamina C"],
          soporte: 0.12,
          confianza: 0.72,
          lift: 2.4,
        },
      ];
      await writeFile(
        join(dirTmp, "reglas", "reglas.json"),
        JSON.stringify(reglasNuevas, null, 2),
        "utf-8",
      );

      // 3) Reinicio de Marketing apuntando al mismo directorio models/
      const inst2 = await iniciarInstancia(dirTmp);
      try {
        const cli2 = await conectarCliente(inst2.url, tkGerente);
        try {
          const riesgo = parsearTool(
            await cli2.callTool({
              name: "riesgo_abandono",
              arguments: { cliente_id: 7 },
            }),
          );
          expect(riesgo.version).toBe(nuevaVersion);
          expect(riesgo.fecha_corte).toBe(nuevaFechaAbandono);
          expect(riesgo.en_riesgo).toBe(true);

          const enRiesgo = parsearTool(
            await cli2.callTool({
              name: "clientes_en_riesgo",
              arguments: { n: 5 },
            }),
          );
          expect(enRiesgo.version).toBe(nuevaVersion);
          expect(enRiesgo.fecha_corte).toBe(nuevaFechaAbandono);
          expect(Number(enRiesgo.total_en_riesgo)).toBeGreaterThanOrEqual(3);

          const rel = parsearTool(
            await cli2.callTool({
              name: "productos_relacionados",
              arguments: { producto: "Pañuelos desechables", n: 5 },
            }),
          );
          expect(rel.version).toBe(nuevaVersion);
          expect(rel.fecha_corte).toBe(nuevaFechaReglas);
          const prodsRel = (
            rel.recomendaciones as Array<{ producto: string }>
          ).map((r) => r.producto);
          expect(prodsRel).toContain("Antigripal");
          expect(prodsRel).toContain("Vitamina C");

          // 4) Segmentación con k decidido en vivo (evaluar_k -> segmentar_clientes -> describir_segmento)
          const evalK = parsearTool(
            await cli2.callTool({
              name: "evaluar_k",
              arguments: { k_min: 2, k_max: 4 },
            }),
          );
          const kElegido = Number(evalK.k_sugerido);
          expect(kElegido).toBeGreaterThanOrEqual(2);
          expect(kElegido).toBeLessThanOrEqual(4);
          expect(
            (evalK.tabla as Array<{ k: number; inercia: number; silueta: number }>).length,
          ).toBe(3);

          const seg = parsearTool(
            await cli2.callTool({
              name: "segmentar_clientes",
              arguments: { k: kElegido },
            }),
          );
          expect(seg.k).toBe(kElegido);
          expect(seg.total_clientes).toBe(clientesSegmentacion.length);

          const desc = parsearTool(
            await cli2.callTool({
              name: "describir_segmento",
              arguments: { segmento_id: 0 },
            }),
          );
          expect(desc.segmento_id).toBe(0);
          expect(Number(desc.tamano)).toBeGreaterThan(0);
        } finally {
          await cli2.close();
        }
      } finally {
        await detenerInstancia(inst2.srv);
      }
    } finally {
      await rm(dirTmp, { recursive: true, force: true });
    }
  });
});
