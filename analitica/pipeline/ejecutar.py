"""Ejecuta M9 → M10 → M11 → M12 sobre una base PostgreSQL del tutor."""

import argparse
import json
import os
import re
from datetime import date
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from time import perf_counter

import nbformat
import pandas as pd
import papermill
from dotenv import load_dotenv
from filelock import FileLock
from papermill.exceptions import PapermillException
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from analitica.limpieza.src.limpieza import CLAVES, guardar, limpiar_tablas

RAIZ = Path(__file__).resolve().parents[2]
ETAPAS = {
    "m10": "10_quiebres.ipynb",
    "m11": "11_abandono.ipynb",
    "m12": "12_reglas.ipynb",
}
ARTEFACTOS = (
    Path("abandono/modelo.onnx"),
    Path("abandono/metrics.json"),
    Path("reglas/reglas.json"),
    Path("reglas/metrics.json"),
)
PARAMETROS = (
    "FECHA_CORTE",
    "MODELO_REGRESION",
    "MODELO_ABANDONO",
    "UMBRAL_ABANDONO",
    "SOPORTE_MIN",
    "CONFIANZA_MIN",
)
PARAMETROS_ETAPA = {
    "m10": ("FECHA_CORTE", "MODELO_REGRESION"),
    "m11": ("FECHA_CORTE", "MODELO_ABANDONO", "UMBRAL_ABANDONO", "HORIZONTE_DIAS"),
    "m12": ("FECHA_CORTE", "SOPORTE_MIN", "CONFIANZA_MIN"),
}


def configuracion():
    url = os.environ.get("DB_URL", "").strip()
    valores = {nombre: os.environ.get(nombre, "").strip() for nombre in PARAMETROS}
    faltan = [
        nombre for nombre, valor in {"DB_URL": url, **valores}.items() if not valor
    ]
    if faltan:
        raise ValueError(f"Falta configurar {', '.join(faltan)}.")
    try:
        driver = make_url(url)
        if driver.get_backend_name() != "postgresql":
            raise ValueError
    except (ValueError, SQLAlchemyError):
        raise ValueError("DB_URL debe ser una URL PostgreSQL válida.") from None
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", valores["FECHA_CORTE"]):
        raise ValueError("FECHA_CORTE debe tener formato AAAA-MM-DD.")
    try:
        date.fromisoformat(valores["FECHA_CORTE"])
    except ValueError:
        raise ValueError("FECHA_CORTE debe ser una fecha válida.") from None
    for nombre in ("UMBRAL_ABANDONO", "SOPORTE_MIN", "CONFIANZA_MIN"):
        try:
            numero = float(valores[nombre])
        except ValueError:
            raise ValueError(f"{nombre} debe ser un número.") from None
        if not 0 <= numero <= 1 or (nombre == "SOPORTE_MIN" and numero == 0):
            raise ValueError(f"{nombre} está fuera del rango permitido.")
        valores[nombre] = numero
    if valores["UMBRAL_ABANDONO"] == 1:
        raise ValueError("UMBRAL_ABANDONO debe ser menor que 1 (0 activa el cálculo por costo).")
    horizonte = os.environ.get("HORIZONTE_DIAS", "").strip()
    if horizonte:
        try:
            dias = int(horizonte)
            if dias <= 0:
                raise ValueError
        except ValueError:
            raise ValueError("HORIZONTE_DIAS debe ser un entero positivo.") from None
        valores["HORIZONTE_DIAS"] = dias
    return driver.set(drivername="postgresql+psycopg"), valores


def extraer(url):
    motor = create_engine(url, connect_args={"connect_timeout": 8})
    try:
        with motor.connect() as db, db.begin():
            db.exec_driver_sql(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
            )
            consultas = {
                tabla: f"SELECT * FROM farmacia.{tabla} ORDER BY {clave}"
                for tabla, clave in CLAVES.items()
            }
            consultas["producto"] = """
                SELECT p.*, l.nombre AS laboratorio
                FROM farmacia.producto p JOIN farmacia.laboratorio l USING (laboratorio_id)
                ORDER BY p.producto_id
            """
            tablas = {
                tabla: pd.read_sql_query(sql, db) for tabla, sql in consultas.items()
            }
    finally:
        motor.dispose()
    return tablas


def notebooks_validados(rutas):
    faltan = [etapa.upper() for etapa, ruta in rutas.items() if not ruta.is_file()]
    if faltan:
        raise ValueError(
            f"Faltan notebooks: {', '.join(faltan)}. Indica sus rutas en la CLI."
        )
    for etapa, ruta in rutas.items():
        try:
            notebook = nbformat.read(ruta, as_version=4)
        except (OSError, ValueError):
            raise ValueError(f"No se pudo abrir el notebook {etapa.upper()}.") from None
        parametros = [
            celda
            for celda in notebook.cells
            if celda.cell_type == "code"
            and "parameters" in celda.metadata.get("tags", [])
        ]
        if len(parametros) != 1:
            raise ValueError(
                f"{etapa.upper()} debe tener una celda de código etiquetada parameters."
            )


def publicar_artefactos(modelos: Path, destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    # Un solo publicador por destino. Todas las copias se preparan antes de reemplazar.
    with (
        FileLock(destino / ".pipeline.lock", timeout=60),
        TemporaryDirectory(prefix=".pipeline-", dir=destino) as temporal,
    ):
        preparados = Path(temporal)
        for archivo in ARTEFACTOS:
            objetivo = destino / archivo
            objetivo.parent.mkdir(parents=True, exist_ok=True)
            copia = preparados / archivo
            copia.parent.mkdir(parents=True, exist_ok=True)
            copyfile(modelos / archivo, copia)
        for archivo in ARTEFACTOS:
            (preparados / archivo).replace(destino / archivo)


def ejecutar(args):
    url, valores = configuracion()
    rutas = {etapa: getattr(args, etapa).resolve() for etapa in ETAPAS}
    notebooks_validados(rutas)
    salida = args.salida.resolve()
    salida.mkdir(parents=True, exist_ok=False)
    datos = salida / "m9"
    modelos = salida / "models"
    for nombre in ("abandono", "reglas"):
        (modelos / nombre).mkdir(parents=True, exist_ok=False)

    # Papermill incluye los parámetros en el notebook ejecutado. La URL vive solo en el entorno.
    os.environ["M9_DATOS_DIR"] = str(datos)
    os.environ["MODELS_DIR"] = str(modelos)
    os.environ["DB_URL"] = os.environ["DB_URL"].strip()
    etapas = {}
    total = perf_counter()
    etapa = "m9"
    inicio = total
    try:
        tablas, reporte = limpiar_tablas(extraer(url))
        guardar(tablas, reporte, datos)
        etapas[etapa] = {"estado": "ok", "segundos": round(perf_counter() - inicio, 3)}
        for etapa, ruta in rutas.items():
            inicio = perf_counter()
            papermill.execute_notebook(
                str(ruta),
                str(salida / f"{etapa}.ipynb"),
                parameters={
                    nombre: valores[nombre]
                    for nombre in PARAMETROS_ETAPA[etapa]
                    if nombre in valores
                },
                cwd=str(RAIZ),
                kernel_name=args.kernel,
                progress_bar=False,
                log_output=False,
            )
            etapas[etapa] = {
                "estado": "ok",
                "segundos": round(perf_counter() - inicio, 3),
            }
        etapa = "artefactos"
        inicio = perf_counter()
        faltantes = [
            str(archivo)
            for archivo in ARTEFACTOS
            if not (modelos / archivo).is_file()
            or (modelos / archivo).stat().st_size == 0
        ]
        if faltantes:
            raise ValueError(f"Faltan artefactos: {', '.join(faltantes)}.")
        publicar_artefactos(modelos, args.modelos.resolve())
        etapas[etapa] = {"estado": "ok", "segundos": round(perf_counter() - inicio, 3)}
    except (SQLAlchemyError, PapermillException, OSError, ValueError) as error:
        etapas[etapa] = {
            "estado": "error",
            "segundos": round(perf_counter() - inicio, 3),
            "tipo": type(error).__name__,
        }
        if etapa == "artefactos" and isinstance(error, ValueError):
            raise
        raise ValueError(
            f"Falló {etapa.upper()} ({type(error).__name__}). Revisa la salida local de la etapa."
        ) from None
    finally:
        resumen = {
            "segundos_totales": round(perf_counter() - total, 3),
            "etapas": etapas,
        }
        (salida / "tiempos.json").write_text(
            json.dumps(resumen, indent=2) + "\n", encoding="utf-8"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", type=Path, default=RAIZ / ".env")
    parser.add_argument(
        "--salida", type=Path, required=True, help="Directorio nuevo para el resultado."
    )
    parser.add_argument(
        "--modelos",
        type=Path,
        default=RAIZ / "models",
        help="Destino de los artefactos publicados.",
    )
    parser.add_argument("--kernel", default="python3")
    for etapa, archivo in ETAPAS.items():
        parser.add_argument(
            f"--{etapa}", type=Path, default=RAIZ / "analitica/notebooks" / archivo
        )
    args = parser.parse_args()
    load_dotenv(args.env, override=False)
    try:
        ejecutar(args)
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
