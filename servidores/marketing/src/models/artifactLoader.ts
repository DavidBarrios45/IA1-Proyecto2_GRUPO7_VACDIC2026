import { existsSync, statSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import * as ort from "onnxruntime-node";
import type { ProductoCatalogoBD } from "../db/bdClient.js";

export interface MetricasAbandono {
  version: string;
  fecha_corte: string;
  horizonte_dias: number;
  clasificador: string;
  umbral: number;
  metricas: {
    precision: number;
    recall: number;
    f1: number;
    roc_auc: number;
  };
  matriz_confusion: number[][];
  variables_entrada: string[];
  importancias?: Record<string, number>;
  estadisticas_variables?: Record<string, { media: number; desviacion: number }>;
}

export interface ReglaAsociacion {
  antecedente: string[];
  consecuente: string[];
  soporte: number;
  confianza: number;
  lift: number;
}

export interface MetricasReglas {
  version: string;
  fecha_corte: string;
  algoritmo: string;
  soporte_min: number;
  confianza_min: number;
  tasa_acierto_top5?: number;
  linea_base_mas_vendidos?: number;
}

export interface EstadoAbandono {
  disponible: boolean;
  version: string | null;
  fecha_corte: string | null;
  mensaje?: string;
  ficha: MetricasAbandono | null;
}

export interface EstadoReglas {
  disponible: boolean;
  version: string | null;
  fecha_corte: string | null;
  mensaje?: string;
  metricas: MetricasReglas | null;
  total_reglas: number;
  reglas: ReglaAsociacion[];
}

export interface FactorExplicacion {
  variable: string;
  valor_cliente: number;
  impacto_relativo: number;
  interpretacion: string;
}

export interface ResultadoRecomendacionProducto {
  producto_consultado: string;
  rol: string;
  version: string;
  fecha_corte: string;
  algoritmo: string;
  total_encontrados: number;
  excluidos_por_rol: number;
  recomendaciones: Array<{
    producto: string;
    soporte: number;
    confianza: number;
    lift: number;
    requiere_receta?: boolean;
    disponible?: boolean;
    sucursales_disponibles?: string;
  }>;
}

export function normalizarNombreProducto(texto: string): string {
  return texto
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/\s+/g, " ")
    .trim();
}

function resolverDirModelsPorDefecto(): string {
  const actual = dirname(fileURLToPath(import.meta.url));
  const candidatos = [
    resolve(actual, "../../../../models"),
    resolve(actual, "../../../models"),
    resolve(process.cwd(), "../../models"),
    resolve(process.cwd(), "models"),
  ];
  for (const cand of candidatos) {
    if (existsSync(cand)) {
      return cand;
    }
  }
  return candidatos[0];
}

function mtimeSegura(ruta: string): number | null {
  try {
    return statSync(ruta).mtimeMs;
  } catch {
    return null;
  }
}

function aListaProductos(valor: unknown): string[] {
  if (Array.isArray(valor)) {
    return valor
      .map((item) => String(item ?? "").trim())
      .filter((item) => item.length > 0);
  }
  if (typeof valor === "string") {
    return valor
      .split(",")
      .map((s) => s.trim())
      .filter((s) => s.length > 0);
  }
  return [];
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

function extraerProbabilidadPositiva(
  salida: ort.InferenceSession.OnnxValueMapType,
  numFilas: number,
): number[] {
  const nombresPrioritarios = [
    "probabilities",
    "output_probability",
    "probs",
    "probabilidad",
    "output",
  ];
  const llaves = [
    ...nombresPrioritarios.filter((k) => k in salida),
    ...Object.keys(salida).filter((k) => !nombresPrioritarios.includes(k)),
  ];

  for (const llave of llaves) {
    const val = salida[llave];
    if (!val || typeof val !== "object" || !("data" in val) || !("dims" in val)) {
      continue;
    }
    const tensor = val as ort.Tensor;
    if (tensor.type !== "float32" && tensor.type !== "float64") {
      continue;
    }
    const datos = tensor.data as Float32Array | Float64Array;
    const dims = tensor.dims;

    if (dims.length === 2 && dims[0] === numFilas && dims[1] >= 2) {
      const cols = dims[1];
      const probs: number[] = [];
      for (let i = 0; i < numFilas; i++) {
        const p = Number(datos[i * cols + 1]);
        probs.push(Math.max(0, Math.min(1, Number(p.toFixed(6)))));
      }
      return probs;
    }

    if (
      (dims.length === 1 && dims[0] === numFilas) ||
      (dims.length === 2 && dims[0] === numFilas && dims[1] === 1)
    ) {
      const probs: number[] = [];
      for (let i = 0; i < numFilas; i++) {
        const p = Number(datos[i]);
        probs.push(Math.max(0, Math.min(1, Number(p.toFixed(6)))));
      }
      return probs;
    }
  }

  throw new Error(
    "La salida del modelo ONNX de abandono no contiene un tensor de probabilidades válido.",
  );
}

const ETIQUETAS_VARIABLES: Record<string, string> = {
  recencia_dias: "días sin comprar",
  frecuencia_compras: "frecuencia total de compras",
  frecuencia_total: "frecuencia total de compras",
  frecuencia_90d: "compras en los últimos 90 días",
  frecuencia_30d: "compras en los últimos 30 días",
  monto_total: "gasto histórico acumulado",
  monto_90d: "gasto en los últimos 90 días",
  ticket_promedio: "ticket promedio",
  tendencia_compras_90d: "tendencia reciente de compras",
  intervalo_promedio_dias: "intervalo habitual entre compras",
  ratio_recencia_intervalo: "atraso frente a su ciclo habitual",
  uso_promociones_pct: "uso de promociones (%)",
  descuento_promedio_pct: "descuento promedio (%)",
  diversidad_categorias: "diversidad de categorías",
  afiliado_lealtad: "afiliación al programa de lealtad",
  antiguedad_dias: "antigüedad como cliente",
};

export class CargadorModelos {
  readonly dirModels: string;

  private sesionAbandono: ort.InferenceSession | null = null;
  private fichaAbandono: MetricasAbandono | null = null;
  private mtimeAbandonoMetrics: number | null = null;
  private mtimeAbandonoOnnx: number | null = null;

  private reglas: ReglaAsociacion[] = [];
  private metricasReglas: MetricasReglas | null = null;
  private mtimeReglasMetrics: number | null = null;
  private mtimeReglasJson: number | null = null;

  constructor(dirModels?: string) {
    const desdeEnv = process.env.MODELS_DIR?.trim();
    this.dirModels =
      dirModels && dirModels.trim().length > 0
        ? resolve(dirModels)
        : desdeEnv && desdeEnv.length > 0
          ? resolve(desdeEnv)
          : resolverDirModelsPorDefecto();
  }

  async cargarAlInicio(): Promise<void> {
    await Promise.all([this.recargarAbandonoSiCambio(), this.recargarReglasSiCambio()]);
  }

  private async recargarAbandonoSiCambio(): Promise<void> {
    const rutaMetrics = resolve(this.dirModels, "abandono/metrics.json");
    const rutaOnnx = resolve(this.dirModels, "abandono/modelo.onnx");
    const mMetrics = mtimeSegura(rutaMetrics);
    const mOnnx = mtimeSegura(rutaOnnx);

    if (mMetrics === null || mOnnx === null) {
      this.sesionAbandono = null;
      this.fichaAbandono = null;
      this.mtimeAbandonoMetrics = null;
      this.mtimeAbandonoOnnx = null;
      return;
    }

    if (
      this.sesionAbandono &&
      this.fichaAbandono &&
      this.mtimeAbandonoMetrics === mMetrics &&
      this.mtimeAbandonoOnnx === mOnnx
    ) {
      return;
    }

    const texto = await readFile(rutaMetrics, "utf-8");
    const crudo = JSON.parse(texto) as Partial<MetricasAbandono>;
    if (
      !crudo.version ||
      !crudo.fecha_corte ||
      !Array.isArray(crudo.variables_entrada) ||
      crudo.variables_entrada.length === 0
    ) {
      throw new Error(
        "El archivo models/abandono/metrics.json no cumple el contrato requerido.",
      );
    }

    const sesion = await ort.InferenceSession.create(rutaOnnx);
    this.sesionAbandono = sesion;
    this.fichaAbandono = {
      version: String(crudo.version),
      fecha_corte: String(crudo.fecha_corte),
      horizonte_dias: aNumero(crudo.horizonte_dias, 60),
      clasificador: String(crudo.clasificador ?? "desconocido"),
      umbral: aNumero(crudo.umbral, 0.5),
      metricas: {
        precision: aNumero(crudo.metricas?.precision),
        recall: aNumero(crudo.metricas?.recall),
        f1: aNumero(crudo.metricas?.f1),
        roc_auc: aNumero(crudo.metricas?.roc_auc),
      },
      matriz_confusion: Array.isArray(crudo.matriz_confusion)
        ? crudo.matriz_confusion
        : [],
      variables_entrada: crudo.variables_entrada.map(String),
      importancias: crudo.importancias,
      estadisticas_variables: crudo.estadisticas_variables,
    };
    this.mtimeAbandonoMetrics = mMetrics;
    this.mtimeAbandonoOnnx = mOnnx;
  }

  private async recargarReglasSiCambio(): Promise<void> {
    const rutaMetrics = resolve(this.dirModels, "reglas/metrics.json");
    const rutaReglas = resolve(this.dirModels, "reglas/reglas.json");
    const mMetrics = mtimeSegura(rutaMetrics);
    const mReglas = mtimeSegura(rutaReglas);

    if (mMetrics === null || mReglas === null) {
      this.reglas = [];
      this.metricasReglas = null;
      this.mtimeReglasMetrics = null;
      this.mtimeReglasJson = null;
      return;
    }

    if (
      this.metricasReglas &&
      this.mtimeReglasMetrics === mMetrics &&
      this.mtimeReglasJson === mReglas
    ) {
      return;
    }

    const [textoMetrics, textoReglas] = await Promise.all([
      readFile(rutaMetrics, "utf-8"),
      readFile(rutaReglas, "utf-8"),
    ]);

    const rawMetrics = JSON.parse(textoMetrics) as Partial<MetricasReglas>;
    if (!rawMetrics.version || !rawMetrics.fecha_corte) {
      throw new Error(
        "El archivo models/reglas/metrics.json no cumple el contrato requerido.",
      );
    }

    const parsedReglas = JSON.parse(textoReglas) as
      | Array<Record<string, unknown>>
      | { reglas?: Array<Record<string, unknown>> };
    const listaCruda = Array.isArray(parsedReglas)
      ? parsedReglas
      : Array.isArray(parsedReglas.reglas)
        ? parsedReglas.reglas
        : [];

    const reglasNormalizadas: ReglaAsociacion[] = listaCruda
      .map((item) => ({
        antecedente: aListaProductos(item.antecedente),
        consecuente: aListaProductos(item.consecuente),
        soporte: aNumero(item.soporte),
        confianza: aNumero(item.confianza),
        lift: aNumero(item.lift),
      }))
      .filter(
        (r) =>
          r.antecedente.length > 0 && r.consecuente.length > 0 && r.lift > 1,
      )
      .sort((a, b) => b.lift - a.lift || b.confianza - a.confianza);

    this.metricasReglas = {
      version: String(rawMetrics.version),
      fecha_corte: String(rawMetrics.fecha_corte),
      algoritmo: String(rawMetrics.algoritmo ?? "apriori"),
      soporte_min: aNumero(rawMetrics.soporte_min),
      confianza_min: aNumero(rawMetrics.confianza_min),
      tasa_acierto_top5:
        rawMetrics.tasa_acierto_top5 !== undefined
          ? aNumero(rawMetrics.tasa_acierto_top5)
          : undefined,
      linea_base_mas_vendidos:
        rawMetrics.linea_base_mas_vendidos !== undefined
          ? aNumero(rawMetrics.linea_base_mas_vendidos)
          : undefined,
    };
    this.reglas = reglasNormalizadas;
    this.mtimeReglasMetrics = mMetrics;
    this.mtimeReglasJson = mReglas;
  }

  async estadoAbandono(): Promise<EstadoAbandono> {
    await this.recargarAbandonoSiCambio();
    if (!this.fichaAbandono || !this.sesionAbandono) {
      return {
        disponible: false,
        version: null,
        fecha_corte: null,
        mensaje:
          "Aún no se han publicado los artefactos de abandono (models/abandono/modelo.onnx y metrics.json). Ejecuta el pipeline de Fase 2.",
        ficha: null,
      };
    }
    return {
      disponible: true,
      version: this.fichaAbandono.version,
      fecha_corte: this.fichaAbandono.fecha_corte,
      ficha: this.fichaAbandono,
    };
  }

  async estadoReglas(): Promise<EstadoReglas> {
    await this.recargarReglasSiCambio();
    if (!this.metricasReglas) {
      return {
        disponible: false,
        version: null,
        fecha_corte: null,
        mensaje:
          "Aún no se han publicado las reglas de asociación (models/reglas/reglas.json y metrics.json). Ejecuta el pipeline de Fase 2.",
        metricas: null,
        total_reglas: 0,
        reglas: [],
      };
    }
    return {
      disponible: true,
      version: this.metricasReglas.version,
      fecha_corte: this.metricasReglas.fecha_corte,
      metricas: this.metricasReglas,
      total_reglas: this.reglas.length,
      reglas: this.reglas,
    };
  }

  async predecirAbandono(
    registros: Array<Record<string, unknown>>,
  ): Promise<{
    ficha: MetricasAbandono;
    probabilidades: number[];
    vectores: number[][];
  }> {
    await this.recargarAbandonoSiCambio();
    if (!this.sesionAbandono || !this.fichaAbandono) {
      throw new Error(
        "El modelo de abandono aún no está disponible en models/abandono/.",
      );
    }
    if (registros.length === 0) {
      return { ficha: this.fichaAbandono, probabilidades: [], vectores: [] };
    }

    const vars = this.fichaAbandono.variables_entrada;
    const n = registros.length;
    const d = vars.length;
    const buffer = new Float32Array(n * d);
    const vectores: number[][] = [];

    for (let i = 0; i < n; i++) {
      const fila = registros[i];
      const vec: number[] = [];
      for (let j = 0; j < d; j++) {
        const valor = aNumero(fila[vars[j]], 0);
        buffer[i * d + j] = valor;
        vec.push(valor);
      }
      vectores.push(vec);
    }

    const nombreEntrada = this.sesionAbandono.inputNames[0];
    const tensor = new ort.Tensor("float32", buffer, [n, d]);
    const salida = await this.sesionAbandono.run({ [nombreEntrada]: tensor });
    const probabilidades = extraerProbabilidadPositiva(salida, n);

    return { ficha: this.fichaAbandono, probabilidades, vectores };
  }

  async explicarFactoresCliente(
    vectorCliente: number[],
    probabilidadBase: number,
    promediosCohorte: number[],
  ): Promise<FactorExplicacion[]> {
    if (!this.fichaAbandono || !this.sesionAbandono) {
      return [];
    }
    const vars = this.fichaAbandono.variables_entrada;
    const d = vars.length;
    const nombreEntrada = this.sesionAbandono.inputNames[0];
    const importancias = this.fichaAbandono.importancias;
    const stats = this.fichaAbandono.estadisticas_variables;

    const factores: FactorExplicacion[] = [];

    if (importancias) {
      for (let j = 0; j < d; j++) {
        const variable = vars[j];
        const valor = vectorCliente[j];
        const media = stats?.[variable]?.media ?? promediosCohorte[j] ?? 0;
        const desv = Math.max(stats?.[variable]?.desviacion ?? 1, 1e-6);
        const imp = Math.abs(aNumero(importancias[variable], 0));
        const z = (valor - media) / desv;
        const impacto = Number((imp * (1 + Math.abs(z))).toFixed(4));
        const etiqueta = ETIQUETAS_VARIABLES[variable] ?? variable;
        const comparacion =
          valor >= media ? "por encima del promedio" : "por debajo del promedio";
        factores.push({
          variable,
          valor_cliente: Number(valor.toFixed(2)),
          impacto_relativo: impacto,
          interpretacion: `${etiqueta}: ${Number(valor.toFixed(2))} (${comparacion}, ref. ${Number(media.toFixed(2))})`,
        });
      }
    } else {
      for (let j = 0; j < d; j++) {
        const variable = vars[j];
        const valor = vectorCliente[j];
        const media = stats?.[variable]?.media ?? promediosCohorte[j] ?? 0;
        const perturbado = Float32Array.from(vectorCliente);
        perturbado[j] = media;
        const salida = await this.sesionAbandono.run({
          [nombreEntrada]: new ort.Tensor("float32", perturbado, [1, d]),
        });
        const [probPert] = extraerProbabilidadPositiva(salida, 1);
        const delta = Math.abs(probabilidadBase - probPert);
        const etiqueta = ETIQUETAS_VARIABLES[variable] ?? variable;
        const comparacion =
          valor >= media ? "por encima del promedio" : "por debajo del promedio";
        factores.push({
          variable,
          valor_cliente: Number(valor.toFixed(2)),
          impacto_relativo: Number(delta.toFixed(4)),
          interpretacion: `${etiqueta}: ${Number(valor.toFixed(2))} (${comparacion}, ref. ${Number(media.toFixed(2))})`,
        });
      }
    }

    return factores
      .sort((a, b) => b.impacto_relativo - a.impacto_relativo)
      .slice(0, 4);
  }

  async obtenerProductosRelacionados(params: {
    producto: string;
    n: number;
    rol: "cliente" | "farmaceutico" | "gerente";
    catalogo?: ProductoCatalogoBD[];
  }): Promise<ResultadoRecomendacionProducto> {
    const estado = await this.estadoReglas();
    if (!estado.disponible || !estado.metricas) {
      throw new Error(
        estado.mensaje ??
          "Las reglas de asociación aún no están disponibles en models/reglas/.",
      );
    }

    const consultaNorm = normalizarNombreProducto(params.producto);
    if (!consultaNorm) {
      throw new Error("Debe indicar el nombre del producto a consultar.");
    }

    const porNombreCatalogo = new Map<string, ProductoCatalogoBD>();
    for (const prod of params.catalogo ?? []) {
      porNombreCatalogo.set(normalizarNombreProducto(prod.nombre), prod);
    }

    // Coincidencia exacta primero; si no hay, coincidencia parcial en antecedente.
    let coincidentes = estado.reglas.filter((r) =>
      r.antecedente.some((a) => normalizarNombreProducto(a) === consultaNorm),
    );
    if (coincidentes.length === 0) {
      coincidentes = estado.reglas.filter((r) =>
        r.antecedente.some((a) =>
          normalizarNombreProducto(a).includes(consultaNorm),
        ),
      );
    }

    const mejoresPorProducto = new Map<
      string,
      {
        producto: string;
        soporte: number;
        confianza: number;
        lift: number;
      }
    >();

    for (const regla of coincidentes) {
      for (const cons of regla.consecuente) {
        const consNorm = normalizarNombreProducto(cons);
        if (consNorm === consultaNorm) {
          continue;
        }
        const existente = mejoresPorProducto.get(consNorm);
        if (
          !existente ||
          regla.lift > existente.lift ||
          (regla.lift === existente.lift &&
            regla.confianza > existente.confianza)
        ) {
          mejoresPorProducto.set(consNorm, {
            producto: cons,
            soporte: regla.soporte,
            confianza: regla.confianza,
            lift: regla.lift,
          });
        }
      }
    }

    const candidatosOrdenados = Array.from(mejoresPorProducto.values()).sort(
      (a, b) => b.lift - a.lift || b.confianza - a.confianza,
    );

    const recomendaciones: ResultadoRecomendacionProducto["recomendaciones"] =
      [];
    let excluidosPorRol = 0;

    for (const cand of candidatosOrdenados) {
      const cat = porNombreCatalogo.get(normalizarNombreProducto(cand.producto));

      if (params.rol === "cliente") {
        // Para cliente es obligatorio verificar en catálogo público que no requiera receta y esté disponible.
        if (!cat || cat.requiere_receta || !cat.disponible) {
          excluidosPorRol++;
          continue;
        }
      }

      recomendaciones.push({
        producto: cat?.nombre ?? cand.producto,
        soporte: cand.soporte,
        confianza: cand.confianza,
        lift: cand.lift,
        ...(cat
          ? {
              requiere_receta: cat.requiere_receta,
              disponible: cat.disponible,
              sucursales_disponibles: cat.sucursales_disponibles,
            }
          : {}),
      });

      if (recomendaciones.length >= params.n) {
        break;
      }
    }

    return {
      producto_consultado: params.producto,
      rol: params.rol,
      version: estado.metricas.version,
      fecha_corte: estado.metricas.fecha_corte,
      algoritmo: estado.metricas.algoritmo,
      total_encontrados: candidatosOrdenados.length,
      excluidos_por_rol: excluidosPorRol,
      recomendaciones,
    };
  }
}
