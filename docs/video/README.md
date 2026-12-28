# Robotín · Video demostrativo v2 (1 min 42 s)

[Ver o descargar el video en MP4](Robotin.mp4) (1920 × 1080, 30 fps, H.264 + AAC, 22.5 MB). Si GitHub solo ofrece la ficha del archivo, pulsa **Download raw file**. Incluye narración en español generada localmente con **Kokoro (`em_alex`)**, subtítulos sincronizados, música instrumental y efectos de sonido puntuales.

## Índice y narración por escena

| Inicio | Duración | Escena | Contenido |
|---|---:|---|---|
| 00:00.0 | 7.52 s | `s01_intro` | Presentación de Robotín (mascota SVG animada con *lip-sync*): una misma farmacia, tres cuentas distintas y cinco tarjetas MCP protegidas. |
| 00:07.5 | 10.52 s | `s02_arquitectura` | Mapa animado de red MCP (Medicina `:8001`, Soporte `:8002`, Marketing `:8003`, Base de datos `:8004`, Citas `:8005`) conectado con JWT HS256 y permisos por rol. |
| 00:18.0 | 7.66 s | `s03_cliente_acceso` | Rol **Cliente** (`cliente15`): cuatro tarjetas activas y Medicina bloqueada en descubrimiento mediante `roles.yaml`. |
| 00:25.7 | 10.21 s | `s04_soporte_trampa` | **Soporte RAG** (`chromem-go`): responde pagos desde `04_formas_de_pago.md` (quetzales y tarjetas) y con *Vibranium-X* admite que no figura en el catálogo en lugar de inventar precio. |
| 00:35.9 | 9.15 s | `s05_rls_bloqueo` | Defensa en profundidad: PostgreSQL rechaza `SELECT COUNT(*) FROM v_ventas_detalle` con el rol cliente (escudo RLS / GRANT). |
| 00:45.1 | 11.11 s | `s06_citas_flujo` | **Citas** en Zona 1 (`2027-01-07 10:00–10:30`): cursor animado pulsando **Confirmar**, alta de la cita #8 (`4.60 s`) y cancelación (`2.30 s`) tras segunda confirmación. |
| 00:56.2 | 9.43 s | `s07_farmaceutico` | Rol **Farmacéutico** (`farm.zona1`): desbloquea Medicina (SWI-Prolog) y consulta Vitamina C (`52` unidades disponibles, sin receta). |
| 01:05.6 | 9.10 s | `s08_gerente_cadena` | Rol **Gerente**: las cinco tarjetas activas (Marketing con 8 herramientas) y consulta encadenada `listar_vistas` (`1.03 s`) → `consultar(v_sucursales)` (`1.02 s`) → **4 sucursales**. |
| 01:14.7 | 9.50 s | `s09_pipeline_datos` | **Fase 2 · Pipeline M9–M12**: gráfica animada con tiempos reales (`m9`: `0.574 s`, `m10`: `16.156 s`, `m11`: `14.033 s`, `m12`: `2.665 s`, publicación: `0.001 s`, total **`33.43 s`** sobre 6 100 ventas) y vista de MCP Inspector (`riesgo_abandono`). |
| 01:24.2 | 17.75 s | `s10_marketing_cierre` | Gauge radial de abandono del cliente 15 (**`26.24 %`** vs umbral **`65 %`**), regla de asociación Vitamina C → Vibranium-C (**`52.53 %`** confianza, lift `6.16`, top-5 `+13.04 %`) y cierre del Grupo 7 · IA 1 · USAC. |

## Procedencia y especificaciones técnicas

- **Capturas y datos reales:** se reutilizaron las capturas auténticas de Robotín (Streamlit), MCP Inspector y salidas de cliente MCP / `tiempos.json` de los datos ficticios de práctica del proyecto. Ninguna cifra fue inventada.
- **Composición editable:** [HyperFrames](https://github.com/heygen-com/hyperframes) `0.10.75` (proyecto fuente editable conservado fuera del repositorio), GSAP y rig SVG determinístico (`robotin-rig.js`) con *lip-sync* precalculado a 30 fps.
- **Audio:** narración local con **Kokoro-82M ONNX (`em_alex`, español)**, música instrumental original a volumen reducido bajo la voz (`0.13`, fade-in `0.8 s`, fade-out `2.4 s`) y 8 efectos SFX puntuales. Mezcla verificada por medición (`ffmpeg loudnorm`): `-17.89 LUFS` integrados, pico verdadero `-1.04 dBTP`, rango dinámico `5.70 LU`.
- **Descargo:** demostración exclusivamente académica con datos ficticios; no sustituye el criterio de un profesional de la salud.
