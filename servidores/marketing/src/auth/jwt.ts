import { createHmac, timingSafeEqual } from "node:crypto";
import type { IncomingMessage, ServerResponse } from "node:http";

export const HOLGURA_RELOJ_SEGUNDOS = 30;
const LARGO_MINIMO_SECRETO = 32;
const MAX_INT32 = 2147483647;

export type Rol = "cliente" | "farmaceutico" | "gerente";

export interface Identidad {
  rol: Rol;
  userId: string;
  clienteId: number | null;
  sucursalId: number | null;
}

export class ErrorHTTP extends Error {
  readonly status: number;
  readonly codigo: string;
  readonly detalle: string;

  constructor(status: number, codigo: string, detalle: string) {
    super(`${status} ${codigo}: ${detalle}`);
    this.status = status;
    this.codigo = codigo;
    this.detalle = detalle;
  }
}

function esEnteroPositivo32(valor: unknown): valor is number {
  return (
    typeof valor === "number" &&
    Number.isInteger(valor) &&
    valor >= 1 &&
    valor <= MAX_INT32
  );
}

function base64UrlEncode(datos: Buffer | string): string {
  const buf = typeof datos === "string" ? Buffer.from(datos, "utf-8") : datos;
  return buf.toString("base64url");
}

function base64UrlDecode(texto: string): Buffer {
  if (!/^[A-Za-z0-9_-]*$/.test(texto)) {
    throw new Error("base64url inválido");
  }
  return Buffer.from(texto, "base64url");
}

function errorInvalido(): ErrorHTTP {
  return new ErrorHTTP(
    401,
    "token_invalido",
    "Autenticación requerida o inválida.",
  );
}

export function escribirErrorHTTP(
  res: ServerResponse,
  status: number,
  codigo: string,
  detalle: string,
): void {
  const headers: Record<string, string> = {
    "Content-Type": "application/json; charset=utf-8",
  };
  if (status === 401) {
    headers["WWW-Authenticate"] = 'Bearer realm="robotin"';
  }
  res.writeHead(status, headers);
  res.end(JSON.stringify({ error: codigo, detalle }));
}

export class ValidadorJWT {
  private readonly secreto: Buffer;
  private readonly origenes: Set<string>;
  private readonly ahora: () => number;

  constructor(
    secreto: string,
    origenesPermitidos: string[] = [],
    ahora: () => number = () => Math.floor(Date.now() / 1000),
  ) {
    if (secreto.length < LARGO_MINIMO_SECRETO) {
      throw new Error("JWT_SECRET debe tener al menos 32 caracteres.");
    }
    this.secreto = Buffer.from(secreto, "utf-8");
    this.origenes = new Set(
      origenesPermitidos.map((o) => o.trim()).filter((o) => o.length > 0),
    );
    this.ahora = ahora;
  }

  validarToken(token: string): Identidad {
    const partes = token.split(".");
    if (partes.length !== 3) {
      throw errorInvalido();
    }

    let cabecera: { alg?: unknown };
    let claims: Record<string, unknown>;
    let firmaRecibida: Buffer;

    try {
      cabecera = JSON.parse(base64UrlDecode(partes[0]).toString("utf-8"));
      const decodificado = JSON.parse(
        base64UrlDecode(partes[1]).toString("utf-8"),
      );
      if (
        typeof decodificado !== "object" ||
        decodificado === null ||
        Array.isArray(decodificado)
      ) {
        throw new Error("claims inválidos");
      }
      claims = decodificado as Record<string, unknown>;
      firmaRecibida = base64UrlDecode(partes[2]);
    } catch {
      throw errorInvalido();
    }

    if (cabecera.alg !== "HS256") {
      throw errorInvalido();
    }

    const firmaEsperada = createHmac("sha256", this.secreto)
      .update(`${partes[0]}.${partes[1]}`, "ascii")
      .digest();

    if (
      firmaRecibida.length !== firmaEsperada.length ||
      !timingSafeEqual(firmaRecibida, firmaEsperada)
    ) {
      throw errorInvalido();
    }

    for (const requerido of [
      "rol",
      "user_id",
      "cliente_id",
      "sucursal_id",
      "exp",
    ]) {
      if (!(requerido in claims)) {
        throw errorInvalido();
      }
    }

    const exp = claims.exp;
    if (typeof exp !== "number" || !Number.isInteger(exp)) {
      throw errorInvalido();
    }
    if (exp + HOLGURA_RELOJ_SEGUNDOS < this.ahora()) {
      throw new ErrorHTTP(
        401,
        "token_expirado",
        "Autenticación requerida o inválida.",
      );
    }

    const rol = claims.rol;
    const userId = claims.user_id;
    const clienteId = claims.cliente_id;
    const sucursalId = claims.sucursal_id;

    if (typeof userId !== "string" || userId.trim().length === 0) {
      throw errorInvalido();
    }

    if (
      (clienteId !== null && !esEnteroPositivo32(clienteId)) ||
      (sucursalId !== null && !esEnteroPositivo32(sucursalId))
    ) {
      throw errorInvalido();
    }

    if ("servicio" in claims) {
      // Marketing no acepta tokens de servicio entrantes; los emite hacia :8004.
      throw new ErrorHTTP(403, "rol_no_permitido", "Acceso no permitido.");
    }

    if (
      rol === "cliente" &&
      esEnteroPositivo32(clienteId) &&
      sucursalId === null
    ) {
      return { rol, userId, clienteId, sucursalId: null };
    }
    if (
      rol === "farmaceutico" &&
      clienteId === null &&
      esEnteroPositivo32(sucursalId)
    ) {
      return { rol, userId, clienteId: null, sucursalId };
    }
    if (rol === "gerente" && clienteId === null && sucursalId === null) {
      return { rol, userId, clienteId: null, sucursalId: null };
    }

    throw errorInvalido();
  }

  autenticarRequest(
    req: IncomingMessage,
    res: ServerResponse,
  ): Identidad | null {
    const origin = req.headers.origin;
    if (typeof origin === "string") {
      if (!this.origenes.has(origin)) {
        escribirErrorHTTP(res, 403, "origen_no_permitido", "Acceso no permitido.");
        return null;
      }
      res.setHeader("Access-Control-Allow-Origin", origin);
      res.setHeader("Vary", "Origin");
      res.setHeader(
        "Access-Control-Allow-Methods",
        "GET, POST, DELETE, OPTIONS",
      );
      res.setHeader(
        "Access-Control-Allow-Headers",
        "Authorization, Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version",
      );
      res.setHeader(
        "Access-Control-Expose-Headers",
        "Mcp-Session-Id, WWW-Authenticate",
      );
      if (req.method === "OPTIONS") {
        res.writeHead(204);
        res.end();
        return null;
      }
    }

    const authHeader = req.headers.authorization ?? "";
    const espacioIdx = authHeader.indexOf(" ");
    const esquema = espacioIdx >= 0 ? authHeader.slice(0, espacioIdx) : "";
    const token =
      espacioIdx >= 0 ? authHeader.slice(espacioIdx + 1).trim() : "";

    if (esquema.toLowerCase() !== "bearer" || token.length === 0) {
      escribirErrorHTTP(
        res,
        401,
        "token_ausente",
        "Autenticación requerida o inválida.",
      );
      return null;
    }

    try {
      return this.validarToken(token);
    } catch (error) {
      if (error instanceof ErrorHTTP) {
        escribirErrorHTTP(res, error.status, error.codigo, error.detalle);
        return null;
      }
      escribirErrorHTTP(
        res,
        401,
        "token_invalido",
        "Autenticación requerida o inválida.",
      );
      return null;
    }
  }
}

export class GeneradorTokenServicio {
  private readonly secreto: string;
  private readonly vigenciaSegundos: number;
  private readonly ahora: () => number;
  private tokenActual = "";
  private expiraEn = 0;

  constructor(
    secreto: string,
    vigenciaSegundos = 300,
    ahora: () => number = () => Math.floor(Date.now() / 1000),
  ) {
    if (secreto.length < LARGO_MINIMO_SECRETO) {
      throw new Error("JWT_SECRET debe tener al menos 32 caracteres.");
    }
    this.secreto = secreto;
    this.vigenciaSegundos = vigenciaSegundos;
    this.ahora = ahora;
  }

  token(): string {
    const t = this.ahora();
    if (!this.tokenActual || this.expiraEn - t <= 60) {
      this.expiraEn = t + this.vigenciaSegundos;
      const cabecera = base64UrlEncode(
        JSON.stringify({ alg: "HS256", typ: "JWT" }),
      );
      const cuerpo = base64UrlEncode(
        JSON.stringify({
          rol: "gerente",
          user_id: "svc:marketing",
          cliente_id: null,
          sucursal_id: null,
          servicio: "marketing",
          exp: this.expiraEn,
        }),
      );
      const firmado = `${cabecera}.${cuerpo}`;
      const firma = createHmac("sha256", Buffer.from(this.secreto, "utf-8"))
        .update(firmado, "ascii")
        .digest("base64url");
      this.tokenActual = `${firmado}.${firma}`;
    }
    return this.tokenActual;
  }
}
