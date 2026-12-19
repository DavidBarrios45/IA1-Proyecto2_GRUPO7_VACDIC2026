import { describe, expect, it } from "vitest";
import { escalarVariables } from "../src/clustering/features.js";
import { MotorClustering } from "../src/clustering/kmeans.js";
import type { FilaClienteBD, FuenteDatosMarketing } from "../src/db/bdClient.js";

function clientesSinteticos(): FilaClienteBD[] {
  // 3 grupos bien diferenciados: VIP frecuentes, sensibles a promo, inactivos
  return [
    // Grupo A: Frecuentes alto valor
    ...[1, 2, 3, 4].map((i) => ({
      cliente_id: i,
      nombre: `Frecuente ${i}`,
      afiliado_lealtad: true,
      recencia_dias: 3 + i,
      frecuencia_compras: 18 + i,
      monto_total: 2400 + i * 80,
      ticket_promedio: 130 + i * 2,
      uso_promociones_pct: 10,
      descuento_promedio_pct: 2,
      diversidad_categorias: 6,
      categoria_principal: "crónicos",
      sucursal_habitual: "Zona 10",
      sucursal_habitual_id: 2,
    })),
    // Grupo B: Sensibles a promociones
    ...[5, 6, 7, 8].map((i) => ({
      cliente_id: i,
      nombre: `Promo ${i}`,
      afiliado_lealtad: true,
      recencia_dias: 15 + (i - 4),
      frecuencia_compras: 7 + (i % 2),
      monto_total: 620 + (i - 4) * 20,
      ticket_promedio: 85,
      uso_promociones_pct: 82 + (i - 4),
      descuento_promedio_pct: 25,
      diversidad_categorias: 3,
      categoria_principal: "vitaminas",
      sucursal_habitual: "Zona 1",
      sucursal_habitual_id: 1,
    })),
    // Grupo C: Inactivos / baja recencia
    ...[9, 10, 11, 12].map((i) => ({
      cliente_id: i,
      nombre: `Inactivo ${i}`,
      afiliado_lealtad: false,
      recencia_dias: 140 + (i - 8) * 5,
      frecuencia_compras: 1,
      monto_total: 45 + (i - 8) * 5,
      ticket_promedio: 45 + (i - 8) * 5,
      uso_promociones_pct: 0,
      descuento_promedio_pct: 0,
      diversidad_categorias: 1,
      categoria_principal: "analgésico",
      sucursal_habitual: "Escuintla",
      sucursal_habitual_id: 4,
    })),
  ];
}

function fuenteFija(clientes: FilaClienteBD[]): FuenteDatosMarketing {
  return {
    async obtenerClientesAgregados() {
      return { fechaReferencia: "2026-11-30", clientes };
    },
  };
}

describe("Escalado de variables y K-means dinámico", () => {
  it("estandariza variables a media 0 y desviación estándar 1 (protegiendo varianza 0)", () => {
    const datos = clientesSinteticos();
    const { matriz, parametros } = escalarVariables(datos, [
      "recencia_dias",
      "monto_total",
      "uso_promociones_pct",
    ]);
    expect(matriz).toHaveLength(datos.length);
    expect(parametros.variables).toEqual([
      "recencia_dias",
      "monto_total",
      "uso_promociones_pct",
    ]);

    for (let j = 0; j < 3; j++) {
      const col = matriz.map((f) => f[j]);
      const media = col.reduce((a, b) => a + b, 0) / col.length;
      const varianza =
        col.reduce((a, b) => a + (b - media) ** 2, 0) / col.length;
      expect(Math.abs(media)).toBeLessThan(1e-9);
      expect(Math.sqrt(varianza)).toBeCloseTo(1, 6);
    }

    // Columna constante (diversidad_categorias = 1 en todos) -> 0 sin NaN
    const constantes = datos.slice(8, 12);
    const escConst = escalarVariables(constantes, ["diversidad_categorias"]);
    expect(escConst.matriz.flat()).toEqual([0, 0, 0, 0]);
  });

  it("evalúa k dinámicamente (codo + silueta) y sugiere k=3 para 3 grupos separados", async () => {
    const motor = new MotorClustering(fuenteFija(clientesSinteticos()));
    const evalRes = await motor.evaluarK(2, 5);

    expect(evalRes.total_clientes).toBe(12);
    expect(evalRes.tabla.map((t) => t.k)).toEqual([2, 3, 4, 5]);
    for (let i = 1; i < evalRes.tabla.length; i++) {
      expect(evalRes.tabla[i].inercia).toBeLessThanOrEqual(
        evalRes.tabla[i - 1].inercia + 1e-6,
      );
    }
    expect(evalRes.k_sugerido).toBe(3);
    expect(evalRes.tabla.find((t) => t.k === 3)!.silueta).toBeGreaterThan(0.75);
  });

  it("permite segmentar con cualquier k sin valor fijo, desescala centroides y asigna clientes", async () => {
    const motor = new MotorClustering(fuenteFija(clientesSinteticos()));

    const seg2 = await motor.segmentarClientes(2);
    expect(seg2.k).toBe(2);
    expect(seg2.segmentos).toHaveLength(2);

    const seg3 = await motor.segmentarClientes(3);
    expect(seg3.k).toBe(3);
    expect(seg3.segmentos).toHaveLength(3);
    expect(seg3.silueta).toBeGreaterThan(0.75);

    const sumaTamanos = seg3.segmentos.reduce((a, s) => a + s.tamano, 0);
    expect(sumaTamanos).toBe(12);

    for (const seg of seg3.segmentos) {
      expect(seg.nombre.length).toBeGreaterThan(3);
      expect(seg.centroide_original).toHaveProperty("recencia_dias");
      expect(seg.centroide_original).toHaveProperty("monto_total");
      expect(seg.categorias_principales.length).toBeGreaterThan(0);
      expect(seg.sucursales_principales.length).toBeGreaterThan(0);
    }

    const asig = motor.segmentoDeCliente(1);
    const asig2 = motor.segmentoDeCliente(2);
    const asig9 = motor.segmentoDeCliente(9);
    expect(asig.segmento_id).toBe(asig2.segmento_id);
    expect(asig9.segmento_id).not.toBe(asig.segmento_id);
  });
});
