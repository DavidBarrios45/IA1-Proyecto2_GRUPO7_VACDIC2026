import { createHmac } from "node:crypto";
import { describe, expect, it } from "vitest";
import {
  ErrorHTTP,
  GeneradorTokenServicio,
  ValidadorJWT,
} from "../src/auth/jwt.js";

const SECRETO = "secreto-local-de-pruebas-marketing-012345";

function firmar(
  alg: string,
  claims: Record<string, unknown>,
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

describe("ValidadorJWT y tokens de servicio", () => {
  const ahora = 1_700_000_000;
  const validador = new ValidadorJWT(SECRETO, [], () => ahora);

  it("acepta tokens de sesión válidos para los tres roles", () => {
    const cli = validador.validarToken(
      firmar("HS256", {
        rol: "cliente",
        user_id: "4",
        cliente_id: 15,
        sucursal_id: null,
        exp: ahora + 120,
      }),
    );
    expect(cli.rol).toBe("cliente");
    expect(cli.clienteId).toBe(15);

    const farm = validador.validarToken(
      firmar("HS256", {
        rol: "farmaceutico",
        user_id: "2",
        cliente_id: null,
        sucursal_id: 1,
        exp: ahora + 120,
      }),
    );
    expect(farm.rol).toBe("farmaceutico");
    expect(farm.sucursalId).toBe(1);

    const ger = validador.validarToken(
      firmar("HS256", {
        rol: "gerente",
        user_id: "1",
        cliente_id: null,
        sucursal_id: null,
        exp: ahora + 120,
      }),
    );
    expect(ger.rol).toBe("gerente");
  });

  it("rechaza tokens inválidos, alg none, expirados o inconsistentes", () => {
    const casos: Array<[string, string]> = [
      [
        firmar("none", {
          rol: "gerente",
          user_id: "1",
          cliente_id: null,
          sucursal_id: null,
          exp: ahora + 120,
        }),
        "token_invalido",
      ],
      [
        firmar(
          "HS256",
          {
            rol: "gerente",
            user_id: "1",
            cliente_id: null,
            sucursal_id: null,
            exp: ahora + 120,
          },
          "otro-secreto-completamente-diferente-1234",
        ),
        "token_invalido",
      ],
      [
        firmar("HS256", {
          rol: "gerente",
          user_id: "1",
          cliente_id: null,
          sucursal_id: null,
          exp: ahora - 31,
        }),
        "token_expirado",
      ],
      [
        firmar("HS256", {
          rol: "cliente",
          user_id: "4",
          cliente_id: null,
          sucursal_id: null,
          exp: ahora + 120,
        }),
        "token_invalido",
      ],
      [
        firmar("HS256", {
          rol: "gerente",
          user_id: "1",
          exp: ahora + 120,
        }),
        "token_invalido",
      ],
    ];

    for (const [tk, codigo] of casos) {
      expect(() => validador.validarToken(tk)).toThrowError(ErrorHTTP);
      try {
        validador.validarToken(tk);
      } catch (e) {
        expect((e as ErrorHTTP).codigo).toBe(codigo);
      }
    }
  });

  it("rechaza tokens de servicio entrantes en :8003 con 403 rol_no_permitido", () => {
    const gen = new GeneradorTokenServicio(SECRETO, 300, () => ahora);
    const tkSvc = gen.token();

    try {
      validador.validarToken(tkSvc);
      expect.unreachable("debió rechazar token de servicio en :8003");
    } catch (e) {
      const err = e as ErrorHTTP;
      expect(err.status).toBe(403);
      expect(err.codigo).toBe("rol_no_permitido");
    }
  });

  it("genera tokens de servicio svc:marketing con rol gerente y los renueva antes de vencer", () => {
    let reloj = ahora;
    const gen = new GeneradorTokenServicio(SECRETO, 300, () => reloj);
    const tk1 = gen.token();
    const payload1 = JSON.parse(
      Buffer.from(tk1.split(".")[1], "base64url").toString("utf-8"),
    );
    expect(payload1).toMatchObject({
      rol: "gerente",
      user_id: "svc:marketing",
      cliente_id: null,
      sucursal_id: null,
      servicio: "marketing",
    });

    reloj = ahora + 100;
    expect(gen.token()).toBe(tk1);

    reloj = ahora + 250; // quedan 50s <= 60s
    const tk2 = gen.token();
    expect(tk2).not.toBe(tk1);
  });
});
