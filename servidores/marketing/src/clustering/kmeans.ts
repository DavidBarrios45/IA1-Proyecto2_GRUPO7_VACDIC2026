import { kmeans } from "ml-kmeans";
import type { FilaClienteBD, FuenteDatosMarketing } from "../db/bdClient.js";
import {
  desescalarCentroide,
  escalarVariables,
  type ParametrosEscalado,
} from "./features.js";

export interface PuntoEvaluacionK {
  k: number;
  inercia: number;
  silueta: number;
}

export interface ResultadoEvaluacionK {
  total_clientes: number;
  fecha_referencia: string;
  variables: string[];
  tabla: PuntoEvaluacionK[];
  k_sugerido: number;
  justificacion: string;
}

export interface PerfilSegmento {
  segmento_id: number;
  nombre: string;
  tamano: number;
  porcentaje_clientes: number;
  centroide_original: Record<string, number>;
  recencia_promedio_dias: number;
  frecuencia_promedio: number;
  monto_promedio: number;
  ticket_promedio: number;
  uso_promociones_promedio_pct: number;
  tasa_lealtad_pct: number;
  categorias_principales: Array<{ categoria: string; clientes: number }>;
  sucursales_principales: Array<{ sucursal: string; clientes: number }>;
}

export interface ResultadoSegmentacion {
  segmentacion_id: string;
  fecha_ejecucion: string;
  fecha_referencia_datos: string;
  total_clientes: number;
  k: number;
  silueta: number;
  inercia: number;
  variables: string[];
  segmentos: PerfilSegmento[];
}

export interface AsignacionCliente {
  cliente_id: number;
  nombre: string;
  segmento_id: number;
  nombre_segmento: string;
  distancia_centroide_escalado: number;
}

function distanciaEuclidianaCuadrada(a: number[], b: number[]): number {
  let suma = 0;
  for (let i = 0; i < a.length; i++) {
    const d = a[i] - b[i];
    suma += d * d;
  }
  return suma;
}

function distanciaEuclidiana(a: number[], b: number[]): number {
  return Math.sqrt(distanciaEuclidianaCuadrada(a, b));
}

export function calcularInercia(
  datos: number[][],
  clusters: number[],
  centroides: number[][],
): number {
  let wcss = 0;
  for (let i = 0; i < datos.length; i++) {
    wcss += distanciaEuclidianaCuadrada(datos[i], centroides[clusters[i]]);
  }
  return Number(wcss.toFixed(4));
}

export function calcularSilueta(datos: number[][], clusters: number[]): number {
  const n = datos.length;
  if (n < 2) {
    return 0;
  }

  const porCluster = new Map<number, number[]>();
  for (let i = 0; i < n; i++) {
    const lista = porCluster.get(clusters[i]);
    if (lista) {
      lista.push(i);
    } else {
      porCluster.set(clusters[i], [i]);
    }
  }
  if (porCluster.size < 2) {
    return 0;
  }

  let sumaSiluetas = 0;
  for (let i = 0; i < n; i++) {
    const cActual = clusters[i];
    const miembros = porCluster.get(cActual)!;
    if (miembros.length <= 1) {
      continue;
    }

    let sumaIntra = 0;
    for (const j of miembros) {
      if (j !== i) {
        sumaIntra += distanciaEuclidiana(datos[i], datos[j]);
      }
    }
    const a = sumaIntra / (miembros.length - 1);

    let b = Number.POSITIVE_INFINITY;
    for (const [otroCluster, otrosMiembros] of porCluster.entries()) {
      if (otroCluster === cActual || otrosMiembros.length === 0) {
        continue;
      }
      let sumaInter = 0;
      for (const j of otrosMiembros) {
        sumaInter += distanciaEuclidiana(datos[i], datos[j]);
      }
      const promedioInter = sumaInter / otrosMiembros.length;
      if (promedioInter < b) {
        b = promedioInter;
      }
    }

    const denom = Math.max(a, b);
    const s = denom > 0 ? (b - a) / denom : 0;
    sumaSiluetas += s;
  }

  return Number((sumaSiluetas / n).toFixed(4));
}

function sugerirMejorK(tabla: PuntoEvaluacionK[]): {
  k: number;
  justificacion: string;
} {
  if (tabla.length === 1) {
    const unico = tabla[0];
    return {
      k: unico.k,
      justificacion: `Único valor evaluado (k=${unico.k}) con silueta ${unico.silueta} e inercia ${unico.inercia}.`,
    };
  }

  let mejor = tabla[0];
  for (const punto of tabla) {
    if (punto.silueta > mejor.silueta) {
      mejor = punto;
    }
  }

  // Detecta el punto de codo mediante distancia perpendicular a la recta entre extremos.
  const primero = tabla[0];
  const ultimo = tabla[tabla.length - 1];
  const dx = ultimo.k - primero.k;
  const dy = ultimo.inercia - primero.inercia;
  const norm = Math.hypot(dx, dy);
  let kCodo = mejor.k;
  if (norm > 1e-9 && tabla.length >= 3) {
    let maxDist = -1;
    for (const punto of tabla) {
      const dist =
        Math.abs(
          dy * punto.k - dx * punto.inercia + ultimo.k * primero.inercia - ultimo.inercia * primero.k,
        ) / norm;
      if (dist > maxDist) {
        maxDist = dist;
        kCodo = punto.k;
      }
    }
  }

  const coinciden = kCodo === mejor.k;
  const detalleCodo = coinciden
    ? `coincide con el codo de inercia en k=${kCodo}`
    : `el codo de inercia se observa cerca de k=${kCodo}, mientras que k=${mejor.k} maximiza la separación entre grupos`;

  return {
    k: mejor.k,
    justificacion: `Se sugiere k=${mejor.k} porque alcanza el mayor coeficiente de silueta (${mejor.silueta}) con inercia ${mejor.inercia}; ${detalleCodo}.`,
  };
}

function topConteos(
  valores: string[],
  claveNombre: "categoria" | "sucursal",
  top = 3,
): Array<Record<string, unknown>> {
  const conteos = new Map<string, number>();
  for (const v of valores) {
    conteos.set(v, (conteos.get(v) ?? 0) + 1);
  }
  return Array.from(conteos.entries())
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, top)
    .map(([nombre, clientes]) => ({ [claveNombre]: nombre, clientes }));
}

function nombrarSegmento(
  perfil: Omit<PerfilSegmento, "nombre">,
  referenciaGlobal: {
    recencia: number;
    frecuencia: number;
    monto: number;
    promo: number;
  },
  usados: Set<string>,
): string {
  let base: string;
  if (
    perfil.frecuencia_promedio >= referenciaGlobal.frecuencia * 1.15 &&
    perfil.monto_promedio >= referenciaGlobal.monto * 1.15 &&
    perfil.recencia_promedio_dias <= referenciaGlobal.recencia
  ) {
    base = "Clientes frecuentes de alto valor";
  } else if (perfil.recencia_promedio_dias >= referenciaGlobal.recencia * 1.35) {
    base = "Clientes en enfriamiento o baja recencia";
  } else if (perfil.uso_promociones_promedio_pct >= referenciaGlobal.promo * 1.25) {
    base = "Compradores sensibles a promociones";
  } else if (perfil.tasa_lealtad_pct >= 65) {
    base = "Afiliados constantes";
  } else if (perfil.monto_promedio >= referenciaGlobal.monto) {
    base = "Compradores de ticket medio-alto";
  } else {
    base = "Compradores ocasionales";
  }

  let nombre = base;
  if (usados.has(nombre)) {
    const cat = perfil.categorias_principales[0]?.categoria;
    nombre = cat ? `${base} (${cat})` : `${base} #${perfil.segmento_id + 1}`;
  }
  if (usados.has(nombre)) {
    nombre = `${base} #${perfil.segmento_id + 1}`;
  }
  usados.add(nombre);
  return nombre;
}

export class MotorClustering {
  private readonly fuente: FuenteDatosMarketing;
  private ultimaSegmentacion: ResultadoSegmentacion | null = null;
  private ultimosClientes: FilaClienteBD[] = [];
  private ultimaMatrizEscalada: number[][] = [];
  private ultimosClusters: number[] = [];
  private ultimosCentroidesEscalados: number[][] = [];
  private ultimosParametros: ParametrosEscalado | null = null;

  constructor(fuente: FuenteDatosMarketing) {
    this.fuente = fuente;
  }

  async evaluarK(
    kMin = 2,
    kMax = 10,
    variables?: string[],
  ): Promise<ResultadoEvaluacionK> {
    if (!Number.isInteger(kMin) || !Number.isInteger(kMax) || kMin < 2 || kMax < kMin) {
      throw new Error("El rango [k_min, k_max] debe cumplir 2 <= k_min <= k_max.");
    }

    const { fechaReferencia, clientes } =
      await this.fuente.obtenerClientesAgregados();
    if (clientes.length < 3) {
      throw new Error(
        `Se requieren al menos 3 clientes con compras para evaluar k (actuales: ${clientes.length}).`,
      );
    }

    const limiteKMax = Math.min(kMax, clientes.length - 1);
    if (kMin > limiteKMax) {
      throw new Error(
        `k_min (${kMin}) supera el máximo evaluable (${limiteKMax}) para ${clientes.length} clientes.`,
      );
    }

    const { matriz, parametros } = escalarVariables(clientes, variables);
    const tabla: PuntoEvaluacionK[] = [];

    for (let k = kMin; k <= limiteKMax; k++) {
      const modelo = kmeans(matriz, k, {
        initialization: "kmeans++",
        seed: 42,
        maxIterations: 150,
      });
      tabla.push({
        k,
        inercia: calcularInercia(matriz, modelo.clusters, modelo.centroids),
        silueta: calcularSilueta(matriz, modelo.clusters),
      });
    }

    const sugerencia = sugerirMejorK(tabla);
    return {
      total_clientes: clientes.length,
      fecha_referencia: fechaReferencia,
      variables: parametros.variables,
      tabla,
      k_sugerido: sugerencia.k,
      justificacion: sugerencia.justificacion,
    };
  }

  async segmentarClientes(
    k: number,
    variables?: string[],
  ): Promise<ResultadoSegmentacion> {
    if (!Number.isInteger(k) || k < 2) {
      throw new Error("El parámetro k debe ser un entero mayor o igual a 2.");
    }

    const { fechaReferencia, clientes } =
      await this.fuente.obtenerClientesAgregados();
    if (clientes.length <= k) {
      throw new Error(
        `No se pueden crear ${k} segmentos con solo ${clientes.length} clientes.`,
      );
    }

    const { matriz, parametros } = escalarVariables(clientes, variables);
    const modelo = kmeans(matriz, k, {
      initialization: "kmeans++",
      seed: 42,
      maxIterations: 150,
    });

    const inercia = calcularInercia(matriz, modelo.clusters, modelo.centroids);
    const silueta = calcularSilueta(matriz, modelo.clusters);

    const n = clientes.length;
    const referenciaGlobal = {
      recencia: clientes.reduce((acc, c) => acc + c.recencia_dias, 0) / n,
      frecuencia:
        clientes.reduce((acc, c) => acc + c.frecuencia_compras, 0) / n,
      monto: clientes.reduce((acc, c) => acc + c.monto_total, 0) / n,
      promo: clientes.reduce((acc, c) => acc + c.uso_promociones_pct, 0) / n,
    };

    const grupos = new Map<number, FilaClienteBD[]>();
    for (let s = 0; s < k; s++) {
      grupos.set(s, []);
    }
    for (let i = 0; i < n; i++) {
      grupos.get(modelo.clusters[i])!.push(clientes[i]);
    }

    const nombresUsados = new Set<string>();
    const segmentos: PerfilSegmento[] = [];

    for (let s = 0; s < k; s++) {
      const miembros = grupos.get(s)!;
      const tam = miembros.length;
      const sinNombre: Omit<PerfilSegmento, "nombre"> = {
        segmento_id: s,
        tamano: tam,
        porcentaje_clientes: Number(((tam * 100) / n).toFixed(2)),
        centroide_original: desescalarCentroide(modelo.centroids[s], parametros),
        recencia_promedio_dias:
          tam > 0
            ? Number(
                (
                  miembros.reduce((a, c) => a + c.recencia_dias, 0) / tam
                ).toFixed(2),
              )
            : 0,
        frecuencia_promedio:
          tam > 0
            ? Number(
                (
                  miembros.reduce((a, c) => a + c.frecuencia_compras, 0) / tam
                ).toFixed(2),
              )
            : 0,
        monto_promedio:
          tam > 0
            ? Number(
                (miembros.reduce((a, c) => a + c.monto_total, 0) / tam).toFixed(
                  2,
                ),
              )
            : 0,
        ticket_promedio:
          tam > 0
            ? Number(
                (
                  miembros.reduce((a, c) => a + c.ticket_promedio, 0) / tam
                ).toFixed(2),
              )
            : 0,
        uso_promociones_promedio_pct:
          tam > 0
            ? Number(
                (
                  miembros.reduce((a, c) => a + c.uso_promociones_pct, 0) / tam
                ).toFixed(2),
              )
            : 0,
        tasa_lealtad_pct:
          tam > 0
            ? Number(
                (
                  (miembros.filter((c) => c.afiliado_lealtad).length * 100) /
                  tam
                ).toFixed(2),
              )
            : 0,
        categorias_principales: topConteos(
          miembros.map((m) => m.categoria_principal),
          "categoria",
        ) as Array<{ categoria: string; clientes: number }>,
        sucursales_principales: topConteos(
          miembros.map((m) => m.sucursal_habitual),
          "sucursal",
        ) as Array<{ sucursal: string; clientes: number }>,
      };

      segmentos.push({
        ...sinNombre,
        nombre: nombrarSegmento(sinNombre, referenciaGlobal, nombresUsados),
      });
    }

    const fechaEjecucion = new Date().toISOString();
    const resultado: ResultadoSegmentacion = {
      segmentacion_id: `seg-${fechaEjecucion.replace(/[:.]/g, "-")}-k${k}`,
      fecha_ejecucion: fechaEjecucion,
      fecha_referencia_datos: fechaReferencia,
      total_clientes: n,
      k,
      silueta,
      inercia,
      variables: parametros.variables,
      segmentos,
    };

    this.ultimaSegmentacion = resultado;
    this.ultimosClientes = clientes;
    this.ultimaMatrizEscalada = matriz;
    this.ultimosClusters = modelo.clusters;
    this.ultimosCentroidesEscalados = modelo.centroids;
    this.ultimosParametros = parametros;

    return resultado;
  }

  obtenerSegmentacionActual(): ResultadoSegmentacion | null {
    return this.ultimaSegmentacion;
  }

  describirSegmento(segmentoId: number): PerfilSegmento {
    if (!this.ultimaSegmentacion) {
      throw new Error(
        "Aún no se ha ejecutado ninguna segmentación. Ejecuta segmentar_clientes primero.",
      );
    }
    const seg = this.ultimaSegmentacion.segmentos.find(
      (s) => s.segmento_id === segmentoId,
    );
    if (!seg) {
      throw new Error(`No existe el segmento ${segmentoId}.`);
    }
    return seg;
  }

  segmentoDeCliente(clienteId: number): AsignacionCliente {
    if (!this.ultimaSegmentacion || !this.ultimosParametros) {
      throw new Error(
        "Aún no se ha ejecutado ninguna segmentación. Ejecuta segmentar_clientes primero.",
      );
    }
    const idx = this.ultimosClientes.findIndex(
      (c) => c.cliente_id === clienteId,
    );
    if (idx < 0) {
      throw new Error(
        `No se encontró el cliente ${clienteId} en la segmentación actual.`,
      );
    }
    const segmentoId = this.ultimosClusters[idx];
    const seg = this.describirSegmento(segmentoId);
    const distancia = distanciaEuclidiana(
      this.ultimaMatrizEscalada[idx],
      this.ultimosCentroidesEscalados[segmentoId],
    );

    return {
      cliente_id: clienteId,
      nombre: this.ultimosClientes[idx].nombre,
      segmento_id: segmentoId,
      nombre_segmento: seg.nombre,
      distancia_centroide_escalado: Number(distancia.toFixed(4)),
    };
  }
}
