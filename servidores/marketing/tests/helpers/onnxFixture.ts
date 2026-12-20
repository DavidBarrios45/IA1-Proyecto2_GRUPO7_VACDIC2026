function varint(n: number | bigint): Buffer {
  let v = typeof n === "bigint" ? n : BigInt(n);
  const out: number[] = [];
  do {
    let b = Number(v & 0x7fn);
    v >>= 7n;
    if (v > 0n) {
      b |= 0x80;
    }
    out.push(b);
  } while (v > 0n);
  return Buffer.from(out);
}

function fieldVarint(field: number, val: number | bigint): Buffer {
  return Buffer.concat([varint((field << 3) | 0), varint(val)]);
}

function fieldBytes(field: number, data: Buffer): Buffer {
  return Buffer.concat([varint((field << 3) | 2), varint(data.length), data]);
}

function fieldString(field: number, texto: string): Buffer {
  return fieldBytes(field, Buffer.from(texto, "utf-8"));
}

function tensorFloat(name: string, dims: number[], valores: number[]): Buffer {
  const f32 = new Float32Array(valores);
  const raw = Buffer.from(f32.buffer, f32.byteOffset, f32.byteLength);
  return Buffer.concat([
    ...dims.map((d) => fieldVarint(1, d)),
    fieldVarint(2, 1), // FLOAT
    fieldString(8, name),
    fieldBytes(9, raw),
  ]);
}

function valueInfoFloat(name: string, cols: number): Buffer {
  const dimBatch = fieldString(2, "N");
  const dimCols = fieldVarint(1, cols);
  const shape = Buffer.concat([fieldBytes(1, dimBatch), fieldBytes(1, dimCols)]);
  const tensorType = Buffer.concat([fieldVarint(1, 1), fieldBytes(2, shape)]);
  const typeProto = fieldBytes(1, tensorType);
  return Buffer.concat([fieldString(1, name), fieldBytes(2, typeProto)]);
}

function node(opType: string, inputs: string[], outputs: string[], name: string): Buffer {
  return Buffer.concat([
    ...inputs.map((i) => fieldString(1, i)),
    ...outputs.map((o) => fieldString(2, o)),
    fieldString(3, name),
    fieldString(4, opType),
  ]);
}

/**
 * Construye un modelo ONNX válido (opset 13: MatMul -> Add -> Softmax) sobre
 * 3 variables [recencia_dias, frecuencia_compras, monto_total], generando
 * probabilidades [1 - p, p] sin depender de Python en CI de Node.
 */
export function construirModeloAbandonoONNX(): Buffer {
  // Pesos [3, 2]: clase 0 baja recencia / alta frecuencia; clase 1 alta recencia
  const pesos = tensorFloat("W", [3, 2], [
    -0.06, 0.06,
    0.25, -0.25,
    0.001, -0.001,
  ]);
  const sesgo = tensorFloat("B", [2], [1.2, -1.2]);

  const nMatMul = node("MatMul", ["float_input", "W"], ["mm"], "matmul_0");
  const nAdd = node("Add", ["mm", "B"], ["logits"], "add_0");
  const nSoftmax = node("Softmax", ["logits"], ["probabilities"], "softmax_0");

  const graph = Buffer.concat([
    fieldBytes(1, nMatMul),
    fieldBytes(1, nAdd),
    fieldBytes(1, nSoftmax),
    fieldString(2, "abandono_lineal_test"),
    fieldBytes(5, pesos),
    fieldBytes(5, sesgo),
    fieldBytes(11, valueInfoFloat("float_input", 3)),
    fieldBytes(12, valueInfoFloat("probabilities", 2)),
  ]);

  const opset = fieldVarint(2, 13);
  return Buffer.concat([
    fieldVarint(1, 7), // ir_version = 7
    fieldBytes(7, graph),
    fieldBytes(8, opset),
  ]);
}
