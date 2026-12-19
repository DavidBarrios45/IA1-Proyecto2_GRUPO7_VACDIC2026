import { ValidadorJWT } from "./auth/jwt.js";
import { MotorClustering } from "./clustering/kmeans.js";
import { ClienteMCPBaseDatos } from "./db/bdClient.js";
import { crearServidorHTTPMarketing } from "./mcp/servidor.js";

function valorODefault(clave: string, defecto: string): string {
  const valor = process.env[clave]?.trim();
  return valor && valor.length > 0 ? valor : defecto;
}

function main(): void {
  const jwtSecret = process.env.JWT_SECRET ?? "";
  const origenes = (process.env.ORIGINS_PERMITIDOS ?? "").split(",");
  const validador = new ValidadorJWT(jwtSecret, origenes);

  const bdUrl = valorODefault("MCP_BASE_DATOS_URL", "http://127.0.0.1:8004/mcp");
  const bdClient = new ClienteMCPBaseDatos(bdUrl, jwtSecret);
  const motor = new MotorClustering(bdClient);

  const host = valorODefault("MARKETING_HOST", "0.0.0.0");
  const puerto = Number(valorODefault("MARKETING_PORT", "8003"));

  const srv = crearServidorHTTPMarketing({ validador, motor });
  srv.listen(puerto, host, () => {
    console.log(
      `Servidor MCP Marketing escuchando en http://${host}:${puerto}/mcp (BD: ${bdUrl})`,
    );
  });

  const cerrar = () => {
    srv.close(() => {
      process.exit(0);
    });
  };
  process.on("SIGINT", cerrar);
  process.on("SIGTERM", cerrar);
}

main();
