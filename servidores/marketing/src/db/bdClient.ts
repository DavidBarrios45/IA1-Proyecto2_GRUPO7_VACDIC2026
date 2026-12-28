import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import { GeneradorTokenServicio } from "../auth/jwt.js";

export interface FilaClienteBD {
  cliente_id: number;
  nombre: string;
  afiliado_lealtad: boolean;
  recencia_dias: number;
  frecuencia_compras: number;
  monto_total: number;
  ticket_promedio: number;
  uso_promociones_pct: number;
  descuento_promedio_pct: number;
  diversidad_categorias: number;
  categoria_principal: string;
  sucursal_habitual: string;
  sucursal_habitual_id: number;
}

export interface ProductoCatalogoBD {
  producto_id: number;
  nombre: string;
  categoria: string;
  precio_venta: number;
  requiere_receta: boolean;
  disponible: boolean;
  sucursales_disponibles: string;
}

export interface FilaClienteAbandonoBD extends FilaClienteBD {
  frecuencia_total: number;
  frecuencia_90d: number;
  frecuencia_30d: number;
  monto_90d: number;
  tendencia_compras_90d: number;
  intervalo_promedio_dias: number;
  ratio_recencia_intervalo: number;
  antiguedad_dias: number;
}

export interface ResultadoConsultaBD {
  columnas: string[];
  filas: Record<string, unknown>[];
  num_filas?: number;
}

export interface FuenteDatosMarketing {
  obtenerClientesAgregados(): Promise<{
    fechaReferencia: string;
    clientes: FilaClienteBD[];
  }>;
  obtenerCatalogoPublico?(): Promise<ProductoCatalogoBD[]>;
  obtenerClientesAbandono?(): Promise<{
    fechaReferencia: string;
    clientes: FilaClienteAbandonoBD[];
  }>;
}

const TAMANO_PAGINA = 500;

export const SQL_FECHA_MAXIMA = `
SELECT COALESCE(MAX(fecha)::date::text, CURRENT_DATE::text) AS fecha_maxima
FROM farmacia.venta
`.trim();

export function construirSqlCatalogoPublico(
  limite = TAMANO_PAGINA,
  offset = 0,
): string {
  const lim = Math.max(1, Math.min(TAMANO_PAGINA, Math.trunc(limite)));
  const off = Math.max(0, Math.trunc(offset));
  return `
SELECT
  producto_id,
  nombre,
  categoria,
  precio_venta,
  requiere_receta,
  disponible,
  sucursales_disponibles
FROM farmacia.v_catalogo_publico
ORDER BY producto_id ASC
LIMIT ${lim} OFFSET ${off}
`.trim();
}

export function construirSqlClientesAbandono(
  limite = TAMANO_PAGINA,
  offset = 0,
): string {
  const lim = Math.max(1, Math.min(TAMANO_PAGINA, Math.trunc(limite)));
  const off = Math.max(0, Math.trunc(offset));
  return `
WITH ref AS (
  SELECT COALESCE(MAX(fecha), NOW()) AS fecha_max
  FROM farmacia.venta
),
lineas AS (
  SELECT
    v.cliente_id,
    v.venta_id,
    v.fecha,
    v.sucursal_id,
    s.nombre AS sucursal,
    p.categoria,
    dv.descuento,
    (dv.cantidad * dv.precio_unitario * (1 - dv.descuento / 100.0)) AS monto_linea
  FROM farmacia.venta AS v
  JOIN farmacia.detalle_venta AS dv ON dv.venta_id = v.venta_id
  JOIN farmacia.producto AS p ON p.producto_id = dv.producto_id
  JOIN farmacia.sucursal AS s ON s.sucursal_id = v.sucursal_id
  WHERE v.cliente_id IS NOT NULL
),
por_categoria AS (
  SELECT DISTINCT ON (cliente_id)
    cliente_id,
    categoria AS categoria_principal
  FROM (
    SELECT cliente_id, categoria, SUM(monto_linea) AS gasto, COUNT(*) AS lineas
    FROM lineas
    GROUP BY cliente_id, categoria
  ) t
  ORDER BY cliente_id, gasto DESC, lineas DESC, categoria ASC
),
por_sucursal AS (
  SELECT DISTINCT ON (cliente_id)
    cliente_id,
    sucursal_id AS sucursal_habitual_id,
    sucursal AS sucursal_habitual
  FROM (
    SELECT cliente_id, sucursal_id, sucursal, COUNT(DISTINCT venta_id) AS visitas, SUM(monto_linea) AS gasto
    FROM lineas
    GROUP BY cliente_id, sucursal_id, sucursal
  ) t
  ORDER BY cliente_id, visitas DESC, gasto DESC, sucursal_id ASC
),
ventas_cliente AS (
  SELECT
    cliente_id,
    COUNT(DISTINCT CASE WHEN fecha >= ref.fecha_max - INTERVAL '90 days' THEN venta_id END)::int AS frecuencia_90d,
    COUNT(DISTINCT CASE WHEN fecha >= ref.fecha_max - INTERVAL '30 days' THEN venta_id END)::int AS frecuencia_30d,
    COUNT(DISTINCT CASE WHEN fecha >= ref.fecha_max - INTERVAL '45 days' THEN venta_id END)::int AS freq_ult45,
    COUNT(DISTINCT CASE WHEN fecha >= ref.fecha_max - INTERVAL '90 days' AND fecha < ref.fecha_max - INTERVAL '45 days' THEN venta_id END)::int AS freq_prev45
  FROM (SELECT DISTINCT cliente_id, venta_id, fecha FROM lineas) v
  CROSS JOIN ref
  GROUP BY cliente_id
)
SELECT
  c.cliente_id,
  c.nombre,
  c.afiliado_lealtad,
  ROUND((EXTRACT(EPOCH FROM (ref.fecha_max - MAX(l.fecha))) / 86400.0)::numeric, 4) AS recencia_dias,
  COUNT(DISTINCT l.venta_id)::int AS frecuencia_compras,
  COUNT(DISTINCT l.venta_id)::int AS frecuencia_total,
  vc.frecuencia_90d,
  vc.frecuencia_30d,
  ROUND(SUM(l.monto_linea)::numeric, 4) AS monto_total,
  ROUND(COALESCE(SUM(CASE WHEN l.fecha >= ref.fecha_max - INTERVAL '90 days' THEN l.monto_linea ELSE 0 END), 0)::numeric, 4) AS monto_90d,
  ROUND((SUM(l.monto_linea) / NULLIF(COUNT(DISTINCT l.venta_id), 0))::numeric, 4) AS ticket_promedio,
  (vc.freq_ult45 - vc.freq_prev45)::int AS tendencia_compras_90d,
  ROUND((
    CASE
      WHEN COUNT(DISTINCT l.venta_id) > 1
        THEN (EXTRACT(EPOCH FROM (MAX(l.fecha) - MIN(l.fecha))) / 86400.0) / (COUNT(DISTINCT l.venta_id) - 1)
      ELSE GREATEST(EXTRACT(EPOCH FROM (ref.fecha_max - MAX(l.fecha))) / 86400.0, 30.0)
    END
  )::numeric, 4) AS intervalo_promedio_dias,
  ROUND((
    (EXTRACT(EPOCH FROM (ref.fecha_max - MAX(l.fecha))) / 86400.0) /
    GREATEST(
      CASE
        WHEN COUNT(DISTINCT l.venta_id) > 1
          THEN (EXTRACT(EPOCH FROM (MAX(l.fecha) - MIN(l.fecha))) / 86400.0) / (COUNT(DISTINCT l.venta_id) - 1)
        ELSE 30.0
      END,
      1.0
    )
  )::numeric, 4) AS ratio_recencia_intervalo,
  ROUND((100.0 * SUM(CASE WHEN l.descuento > 0 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0))::numeric, 4) AS uso_promociones_pct,
  ROUND(AVG(l.descuento)::numeric, 4) AS descuento_promedio_pct,
  COUNT(DISTINCT l.categoria)::int AS diversidad_categorias,
  ROUND(GREATEST(EXTRACT(EPOCH FROM (ref.fecha_max - c.fecha_registro::timestamp)) / 86400.0, 0)::numeric, 4) AS antiguedad_dias,
  pc.categoria_principal,
  ps.sucursal_habitual,
  ps.sucursal_habitual_id::int
FROM farmacia.cliente AS c
CROSS JOIN ref
JOIN lineas AS l ON l.cliente_id = c.cliente_id
JOIN por_categoria AS pc ON pc.cliente_id = c.cliente_id
JOIN por_sucursal AS ps ON ps.cliente_id = c.cliente_id
JOIN ventas_cliente AS vc ON vc.cliente_id = c.cliente_id
GROUP BY
  c.cliente_id,
  c.nombre,
  c.afiliado_lealtad,
  c.fecha_registro,
  ref.fecha_max,
  pc.categoria_principal,
  ps.sucursal_habitual,
  ps.sucursal_habitual_id,
  vc.frecuencia_90d,
  vc.frecuencia_30d,
  vc.freq_ult45,
  vc.freq_prev45
ORDER BY c.cliente_id ASC
LIMIT ${lim} OFFSET ${off}
`.trim();
}

export function construirSqlClientesAgregados(
  limite = TAMANO_PAGINA,
  offset = 0,
): string {
  const lim = Math.max(1, Math.min(TAMANO_PAGINA, Math.trunc(limite)));
  const off = Math.max(0, Math.trunc(offset));
  return `
WITH ref AS (
  SELECT COALESCE(MAX(fecha), NOW()) AS fecha_max
  FROM farmacia.venta
),
lineas AS (
  SELECT
    v.cliente_id,
    v.venta_id,
    v.fecha,
    v.sucursal_id,
    s.nombre AS sucursal,
    p.categoria,
    dv.cantidad,
    dv.precio_unitario,
    dv.descuento,
    (dv.cantidad * dv.precio_unitario * (1 - dv.descuento / 100.0)) AS monto_linea
  FROM farmacia.venta AS v
  JOIN farmacia.detalle_venta AS dv ON dv.venta_id = v.venta_id
  JOIN farmacia.producto AS p ON p.producto_id = dv.producto_id
  JOIN farmacia.sucursal AS s ON s.sucursal_id = v.sucursal_id
  WHERE v.cliente_id IS NOT NULL
),
por_categoria AS (
  SELECT DISTINCT ON (cliente_id)
    cliente_id,
    categoria AS categoria_principal
  FROM (
    SELECT cliente_id, categoria, SUM(monto_linea) AS gasto, COUNT(*) AS lineas
    FROM lineas
    GROUP BY cliente_id, categoria
  ) t
  ORDER BY cliente_id, gasto DESC, lineas DESC, categoria ASC
),
por_sucursal AS (
  SELECT DISTINCT ON (cliente_id)
    cliente_id,
    sucursal_id AS sucursal_habitual_id,
    sucursal AS sucursal_habitual
  FROM (
    SELECT cliente_id, sucursal_id, sucursal, COUNT(DISTINCT venta_id) AS visitas, SUM(monto_linea) AS gasto
    FROM lineas
    GROUP BY cliente_id, sucursal_id, sucursal
  ) t
  ORDER BY cliente_id, visitas DESC, gasto DESC, sucursal_id ASC
)
SELECT
  c.cliente_id,
  c.nombre,
  c.afiliado_lealtad,
  ROUND((EXTRACT(EPOCH FROM (ref.fecha_max - MAX(l.fecha))) / 86400.0)::numeric, 2) AS recencia_dias,
  COUNT(DISTINCT l.venta_id)::int AS frecuencia_compras,
  ROUND(SUM(l.monto_linea)::numeric, 2) AS monto_total,
  ROUND((SUM(l.monto_linea) / NULLIF(COUNT(DISTINCT l.venta_id), 0))::numeric, 2) AS ticket_promedio,
  ROUND((100.0 * SUM(CASE WHEN l.descuento > 0 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0))::numeric, 2) AS uso_promociones_pct,
  ROUND(AVG(l.descuento)::numeric, 2) AS descuento_promedio_pct,
  COUNT(DISTINCT l.categoria)::int AS diversidad_categorias,
  pc.categoria_principal,
  ps.sucursal_habitual,
  ps.sucursal_habitual_id::int
FROM farmacia.cliente AS c
CROSS JOIN ref
JOIN lineas AS l ON l.cliente_id = c.cliente_id
JOIN por_categoria AS pc ON pc.cliente_id = c.cliente_id
JOIN por_sucursal AS ps ON ps.cliente_id = c.cliente_id
GROUP BY
  c.cliente_id,
  c.nombre,
  c.afiliado_lealtad,
  ref.fecha_max,
  pc.categoria_principal,
  ps.sucursal_habitual,
  ps.sucursal_habitual_id
ORDER BY c.cliente_id ASC
LIMIT ${lim} OFFSET ${off}
`.trim();
}

function extraerResultadoConsulta(raw: unknown): ResultadoConsultaBD {
  if (typeof raw !== "object" || raw === null) {
    throw new Error("Respuesta vacía del servidor de Base de datos.");
  }
  const obj = raw as {
    isError?: boolean;
    structuredContent?: unknown;
    content?: Array<{ type?: string; text?: string }>;
  };
  if (obj.isError) {
    const msg = obj.content?.find((c) => c.type === "text")?.text;
    throw new Error(msg || "El servidor de Base de datos rechazó la consulta.");
  }

  const sc = obj.structuredContent as Partial<ResultadoConsultaBD> | undefined;
  if (sc && Array.isArray(sc.filas)) {
    return {
      columnas: Array.isArray(sc.columnas) ? sc.columnas : [],
      filas: sc.filas,
      num_filas: sc.num_filas,
    };
  }

  const texto = obj.content?.find((c) => c.type === "text")?.text;
  if (!texto) {
    throw new Error("La respuesta de consultar no contiene datos JSON.");
  }
  const parsed = JSON.parse(texto) as Partial<ResultadoConsultaBD>;
  if (!Array.isArray(parsed.filas)) {
    throw new Error("El resultado de consultar no incluye el arreglo filas.");
  }
  return {
    columnas: Array.isArray(parsed.columnas) ? parsed.columnas : [],
    filas: parsed.filas,
    num_filas: parsed.num_filas,
  };
}

function aNumero(valor: unknown, defecto = 0): number {
  if (typeof valor === "number" && Number.isFinite(valor)) {
    return valor;
  }
  if (typeof valor === "string" && valor.trim() !== "") {
    const n = Number(valor);
    if (Number.isFinite(n)) {
      return n;
    }
  }
  return defecto;
}

function aBooleano(valor: unknown): boolean {
  if (typeof valor === "boolean") {
    return valor;
  }
  if (typeof valor === "number") {
    return valor !== 0;
  }
  if (typeof valor === "string") {
    return ["true", "t", "1", "si", "sí"].includes(valor.toLowerCase());
  }
  return false;
}

export class ClienteMCPBaseDatos implements FuenteDatosMarketing {
  private readonly urlBaseDatos: string;
  private readonly tokens: GeneradorTokenServicio;

  constructor(urlBaseDatos: string, jwtSecret: string) {
    if (!urlBaseDatos.trim()) {
      throw new Error("Falta configurar MCP_BASE_DATOS_URL.");
    }
    this.urlBaseDatos = urlBaseDatos.trim();
    this.tokens = new GeneradorTokenServicio(jwtSecret, 300);
  }

  async consultar(sql: string, limite = TAMANO_PAGINA): Promise<ResultadoConsultaBD> {
    const cliente = new Client({
      name: "marketing-svc-client",
      version: "0.1.0",
    });
    const transporte = new StreamableHTTPClientTransport(
      new URL(this.urlBaseDatos),
      {
        requestInit: {
          headers: {
            Authorization: `Bearer ${this.tokens.token()}`,
          },
        },
      },
    );

    await cliente.connect(transporte);
    try {
      const resultado = await cliente.callTool({
        name: "consultar",
        arguments: { sql, limite },
      });
      return extraerResultadoConsulta(resultado);
    } finally {
      await cliente.close();
    }
  }

  async obtenerClientesAgregados(): Promise<{
    fechaReferencia: string;
    clientes: FilaClienteBD[];
  }> {
    const refRes = await this.consultar(SQL_FECHA_MAXIMA, 1);
    const fechaReferencia = String(
      refRes.filas[0]?.fecha_maxima ?? new Date().toISOString().slice(0, 10),
    );

    const clientes: FilaClienteBD[] = [];
    let offset = 0;
    while (true) {
      const pagina = await this.consultar(
        construirSqlClientesAgregados(TAMANO_PAGINA, offset),
        TAMANO_PAGINA,
      );
      for (const fila of pagina.filas) {
        clientes.push({
          cliente_id: Math.trunc(aNumero(fila.cliente_id)),
          nombre: String(fila.nombre ?? ""),
          afiliado_lealtad: aBooleano(fila.afiliado_lealtad),
          recencia_dias: Math.max(0, aNumero(fila.recencia_dias)),
          frecuencia_compras: Math.max(0, Math.trunc(aNumero(fila.frecuencia_compras))),
          monto_total: Math.max(0, aNumero(fila.monto_total)),
          ticket_promedio: Math.max(0, aNumero(fila.ticket_promedio)),
          uso_promociones_pct: Math.max(
            0,
            Math.min(100, aNumero(fila.uso_promociones_pct)),
          ),
          descuento_promedio_pct: Math.max(
            0,
            Math.min(100, aNumero(fila.descuento_promedio_pct)),
          ),
          diversidad_categorias: Math.max(
            0,
            Math.trunc(aNumero(fila.diversidad_categorias)),
          ),
          categoria_principal: String(fila.categoria_principal ?? "general"),
          sucursal_habitual: String(fila.sucursal_habitual ?? "desconocida"),
          sucursal_habitual_id: Math.trunc(aNumero(fila.sucursal_habitual_id)),
        });
      }
      if (pagina.filas.length < TAMANO_PAGINA) {
        break;
      }
      offset += TAMANO_PAGINA;
    }

    return { fechaReferencia, clientes };
  }

  async obtenerCatalogoPublico(): Promise<ProductoCatalogoBD[]> {
    const productos: ProductoCatalogoBD[] = [];
    let offset = 0;
    while (true) {
      const pagina = await this.consultar(
        construirSqlCatalogoPublico(TAMANO_PAGINA, offset),
        TAMANO_PAGINA,
      );
      for (const fila of pagina.filas) {
        productos.push({
          producto_id: Math.trunc(aNumero(fila.producto_id)),
          nombre: String(fila.nombre ?? ""),
          categoria: String(fila.categoria ?? ""),
          precio_venta: aNumero(fila.precio_venta),
          requiere_receta: aBooleano(fila.requiere_receta),
          disponible: aBooleano(fila.disponible),
          sucursales_disponibles: String(fila.sucursales_disponibles ?? ""),
        });
      }
      if (pagina.filas.length < TAMANO_PAGINA) {
        break;
      }
      offset += TAMANO_PAGINA;
    }
    return productos;
  }

  async obtenerClientesAbandono(): Promise<{
    fechaReferencia: string;
    clientes: FilaClienteAbandonoBD[];
  }> {
    const refRes = await this.consultar(SQL_FECHA_MAXIMA, 1);
    const fechaReferencia = String(
      refRes.filas[0]?.fecha_maxima ?? new Date().toISOString().slice(0, 10),
    );

    const clientes: FilaClienteAbandonoBD[] = [];
    let offset = 0;
    while (true) {
      const pagina = await this.consultar(
        construirSqlClientesAbandono(TAMANO_PAGINA, offset),
        TAMANO_PAGINA,
      );
      for (const fila of pagina.filas) {
        const freq = Math.max(
          0,
          Math.trunc(aNumero(fila.frecuencia_compras)),
        );
        clientes.push({
          cliente_id: Math.trunc(aNumero(fila.cliente_id)),
          nombre: String(fila.nombre ?? ""),
          afiliado_lealtad: aBooleano(fila.afiliado_lealtad),
          recencia_dias: Math.max(0, aNumero(fila.recencia_dias)),
          frecuencia_compras: freq,
          frecuencia_total: Math.max(
            freq,
            Math.trunc(aNumero(fila.frecuencia_total, freq)),
          ),
          frecuencia_90d: Math.max(0, Math.trunc(aNumero(fila.frecuencia_90d))),
          frecuencia_30d: Math.max(0, Math.trunc(aNumero(fila.frecuencia_30d))),
          monto_total: Math.max(0, aNumero(fila.monto_total)),
          monto_90d: Math.max(0, aNumero(fila.monto_90d)),
          ticket_promedio: Math.max(0, aNumero(fila.ticket_promedio)),
          tendencia_compras_90d: Math.trunc(aNumero(fila.tendencia_compras_90d)),
          intervalo_promedio_dias: Math.max(
            0,
            aNumero(fila.intervalo_promedio_dias),
          ),
          ratio_recencia_intervalo: Math.max(
            0,
            aNumero(fila.ratio_recencia_intervalo),
          ),
          uso_promociones_pct: Math.max(
            0,
            Math.min(100, aNumero(fila.uso_promociones_pct)),
          ),
          descuento_promedio_pct: Math.max(
            0,
            Math.min(100, aNumero(fila.descuento_promedio_pct)),
          ),
          diversidad_categorias: Math.max(
            0,
            Math.trunc(aNumero(fila.diversidad_categorias)),
          ),
          antiguedad_dias: Math.max(0, aNumero(fila.antiguedad_dias)),
          categoria_principal: String(fila.categoria_principal ?? "general"),
          sucursal_habitual: String(fila.sucursal_habitual ?? "desconocida"),
          sucursal_habitual_id: Math.trunc(aNumero(fila.sucursal_habitual_id)),
        });
      }
      if (pagina.filas.length < TAMANO_PAGINA) {
        break;
      }
      offset += TAMANO_PAGINA;
    }

    return { fechaReferencia, clientes };
  }
}
