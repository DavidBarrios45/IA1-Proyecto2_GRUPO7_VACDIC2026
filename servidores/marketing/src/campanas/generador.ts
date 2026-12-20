import type { PerfilSegmento } from "../clustering/kmeans.js";
import type { ReglaAsociacion } from "../models/artifactLoader.js";

export interface PropuestaCampana {
  segmento_id: number;
  nombre_segmento: string;
  objetivo: string;
  productos_sugeridos: string[];
  canal_recomendado: string;
  descuento_sugerido_pct: number;
  mensaje_propuesto: string;
  metrica_exito: string;
  justificacion_datos: {
    tamano_clientes: number;
    porcentaje_clientes: number;
    recencia_promedio_dias: number;
    frecuencia_promedio: number;
    monto_promedio: number;
    ticket_promedio: number;
    uso_promociones_promedio_pct: number;
    tasa_lealtad_pct: number;
    categorias_principales: Array<{ categoria: string; clientes: number }>;
    sucursales_principales: Array<{ sucursal: string; clientes: number }>;
  };
}

function sugerirCanal(perfil: PerfilSegmento): string {
  if (perfil.tasa_lealtad_pct >= 60) {
    return "Notificación directa en programa de lealtad + WhatsApp/correo";
  }
  if (perfil.recencia_promedio_dias >= 60) {
    return "Correo electrónico de reactivación + SMS personalizado";
  }
  return "Promoción en punto de venta en sucursales principales + correo";
}

function sugerirObjetivoPorPerfil(perfil: PerfilSegmento): string {
  if (perfil.recencia_promedio_dias >= 60) {
    return "Reactivación de clientes con alta recencia y prevención de abandono";
  }
  if (perfil.uso_promociones_promedio_pct >= 50) {
    return "Conversión mediante combos promocionales en sus categorías habituales";
  }
  if (perfil.frecuencia_promedio >= 8 && perfil.tasa_lealtad_pct >= 50) {
    return "Fidelización y venta cruzada de ticket medio-alto";
  }
  return "Incremento de frecuencia de recompra y diversidad de categorías";
}

function sugerirDescuento(perfil: PerfilSegmento, objetivo: string): number {
  const objLower = objetivo.toLowerCase();
  if (objLower.includes("reactiv") || objLower.includes("abandono") || perfil.recencia_promedio_dias >= 60) {
    return 15;
  }
  if (perfil.uso_promociones_promedio_pct >= 50) {
    return 12;
  }
  if (perfil.tasa_lealtad_pct >= 60) {
    return 8;
  }
  return 10;
}

function extraerProductosSugeridos(
  perfil: PerfilSegmento,
  reglas: ReglaAsociacion[],
): string[] {
  const sugeridos: string[] = [];
  for (const cat of perfil.categorias_principales) {
    sugeridos.push(`Categoría líder: ${cat.categoria} (${cat.clientes} clientes)`);
  }

  for (const regla of reglas.slice(0, 3)) {
    const combo = [...regla.antecedente, ...regla.consecuente].join(" + ");
    sugeridos.push(`Combo asociado (${combo}, lift ${regla.lift.toFixed(2)})`);
  }

  if (sugeridos.length === 0) {
    sugeridos.push("Catálogo disponible de mayor rotación en sucursal habitual");
  }
  return sugeridos;
}

export function generarPropuestaCampana(
  perfil: PerfilSegmento,
  objetivoUsuario?: string,
  reglas: ReglaAsociacion[] = [],
): PropuestaCampana {
  const objetivo =
    objetivoUsuario && objetivoUsuario.trim().length > 0
      ? objetivoUsuario.trim()
      : sugerirObjetivoPorPerfil(perfil);

  const descuento = sugerirDescuento(perfil, objetivo);
  const canal = sugerirCanal(perfil);
  const categoriasTexto =
    perfil.categorias_principales.map((c) => c.categoria).join(", ") ||
    "salud y bienestar";
  const sucursalLider =
    perfil.sucursales_principales[0]?.sucursal ?? "tu sucursal habitual";

  const mensaje =
    `Beneficio exclusivo de ${descuento}% en ${categoriasTexto} disponible en ${sucursalLider}, ` +
    `orientado a: ${objetivo.toLowerCase()}.`;

  const metrica =
    perfil.recencia_promedio_dias >= 60
      ? `Tasa de reactivación >= 18% en 30 días sobre los ${perfil.tamano} clientes del segmento y reducción de recencia promedio (${perfil.recencia_promedio_dias} días).`
      : `Incremento >= 12% en ticket promedio (base actual ${perfil.ticket_promedio}) o frecuencia mensual en ${sucursalLider}.`;

  return {
    segmento_id: perfil.segmento_id,
    nombre_segmento: perfil.nombre,
    objetivo,
    productos_sugeridos: extraerProductosSugeridos(perfil, reglas),
    canal_recomendado: canal,
    descuento_sugerido_pct: descuento,
    mensaje_propuesto: mensaje,
    metrica_exito: metrica,
    justificacion_datos: {
      tamano_clientes: perfil.tamano,
      porcentaje_clientes: perfil.porcentaje_clientes,
      recencia_promedio_dias: perfil.recencia_promedio_dias,
      frecuencia_promedio: perfil.frecuencia_promedio,
      monto_promedio: perfil.monto_promedio,
      ticket_promedio: perfil.ticket_promedio,
      uso_promociones_promedio_pct: perfil.uso_promociones_promedio_pct,
      tasa_lealtad_pct: perfil.tasa_lealtad_pct,
      categorias_principales: perfil.categorias_principales,
      sucursales_principales: perfil.sucursales_principales,
    },
  };
}
