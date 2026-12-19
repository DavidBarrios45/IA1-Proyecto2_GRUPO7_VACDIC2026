import type { FilaClienteBD } from "../db/bdClient.js";

export interface DefinicionVariable {
  nombre: string;
  descripcion: string;
  unidad: string;
}

export const VARIABLES_CLUSTERING: DefinicionVariable[] = [
  {
    nombre: "recencia_dias",
    descripcion: "Días transcurridos entre la última compra del cliente y la fecha más reciente de ventas en la base.",
    unidad: "días",
  },
  {
    nombre: "frecuencia_compras",
    descripcion: "Cantidad total de compras (tickets distintos) realizadas por el cliente.",
    unidad: "compras",
  },
  {
    nombre: "monto_total",
    descripcion: "Gasto neto acumulado del cliente descontando promociones.",
    unidad: "moneda",
  },
  {
    nombre: "ticket_promedio",
    descripcion: "Monto neto promedio por compra (monto_total / frecuencia_compras).",
    unidad: "moneda",
  },
  {
    nombre: "uso_promociones_pct",
    descripcion: "Porcentaje de líneas compradas que tuvieron algún descuento aplicado.",
    unidad: "%",
  },
  {
    nombre: "descuento_promedio_pct",
    descripcion: "Porcentaje de descuento promedio recibido en las líneas compradas.",
    unidad: "%",
  },
  {
    nombre: "diversidad_categorias",
    descripcion: "Número de categorías terapéuticas o comerciales distintas compradas por el cliente.",
    unidad: "categorías",
  },
  {
    nombre: "afiliado_lealtad",
    descripcion: "Indicador binario de afiliación al programa de lealtad (1 = sí, 0 = no).",
    unidad: "indicador",
  },
];

export const NOMBRES_VARIABLES_DEFECTO = VARIABLES_CLUSTERING.map(
  (v) => v.nombre,
);

export interface ParametrosEscalado {
  variables: string[];
  medias: number[];
  desviaciones: number[];
}

export interface MatrizEscalada {
  matriz: number[][];
  parametros: ParametrosEscalado;
}

export function validarVariablesSolicitadas(variables?: string[]): string[] {
  if (!variables || variables.length === 0) {
    return [...NOMBRES_VARIABLES_DEFECTO];
  }
  const permitidas = new Set(NOMBRES_VARIABLES_DEFECTO);
  const limpias = Array.from(
    new Set(variables.map((v) => v.trim()).filter((v) => v.length > 0)),
  );
  if (limpias.length === 0) {
    throw new Error("Debe indicar al menos una variable válida para agrupar.");
  }
  const invalidas = limpias.filter((v) => !permitidas.has(v));
  if (invalidas.length > 0) {
    throw new Error(
      `Variables no soportadas: ${invalidas.join(", ")}. Disponibles: ${NOMBRES_VARIABLES_DEFECTO.join(", ")}.`,
    );
  }
  return limpias;
}

export function extraerValorVariable(
  cliente: FilaClienteBD,
  variable: string,
): number {
  switch (variable) {
    case "recencia_dias":
      return cliente.recencia_dias;
    case "frecuencia_compras":
      return cliente.frecuencia_compras;
    case "monto_total":
      return cliente.monto_total;
    case "ticket_promedio":
      return cliente.ticket_promedio;
    case "uso_promociones_pct":
      return cliente.uso_promociones_pct;
    case "descuento_promedio_pct":
      return cliente.descuento_promedio_pct;
    case "diversidad_categorias":
      return cliente.diversidad_categorias;
    case "afiliado_lealtad":
      return cliente.afiliado_lealtad ? 1 : 0;
    default:
      throw new Error(`Variable desconocida: ${variable}`);
  }
}

export function escalarVariables(
  clientes: FilaClienteBD[],
  variables?: string[],
): MatrizEscalada {
  if (clientes.length === 0) {
    throw new Error("No hay clientes con historial de compra para agrupar.");
  }
  const seleccionadas = validarVariablesSolicitadas(variables);
  const n = clientes.length;
  const d = seleccionadas.length;

  const crudos: number[][] = clientes.map((cliente) =>
    seleccionadas.map((variable) => extraerValorVariable(cliente, variable)),
  );

  const medias = new Array<number>(d).fill(0);
  for (const fila of crudos) {
    for (let j = 0; j < d; j++) {
      medias[j] += fila[j];
    }
  }
  for (let j = 0; j < d; j++) {
    medias[j] /= n;
  }

  const desviaciones = new Array<number>(d).fill(0);
  for (const fila of crudos) {
    for (let j = 0; j < d; j++) {
      const diff = fila[j] - medias[j];
      desviaciones[j] += diff * diff;
    }
  }
  for (let j = 0; j < d; j++) {
    desviaciones[j] = Math.sqrt(desviaciones[j] / n);
  }

  const matriz: number[][] = crudos.map((fila) =>
    fila.map((valor, j) => {
      const std = desviaciones[j];
      return std > 1e-9 ? (valor - medias[j]) / std : 0;
    }),
  );

  return {
    matriz,
    parametros: {
      variables: seleccionadas,
      medias,
      desviaciones,
    },
  };
}

export function desescalarCentroide(
  centroideEscalado: number[],
  parametros: ParametrosEscalado,
): Record<string, number> {
  const resultado: Record<string, number> = {};
  for (let j = 0; j < parametros.variables.length; j++) {
    const variable = parametros.variables[j];
    const valor =
      centroideEscalado[j] * parametros.desviaciones[j] + parametros.medias[j];
    resultado[variable] = Number(valor.toFixed(4));
  }
  return resultado;
}
