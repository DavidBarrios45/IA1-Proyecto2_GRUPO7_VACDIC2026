"""Módulo 12 — Reglas de asociación (market basket) 

Construye canastas por venta a partir de los datos limpios, mina reglas con
Apriori o FP-Growth (`mlxtend`), descarta `lift <= 1`, hace una evaluación temporal
(entrena con ventas antiguas y mide el acierto top-5 en las ventas recientes frente a
la línea base de productos más vendidos) y exporta los artefactos `reglas.json` y
`metrics.json` del contrato con Marketing (`models/reglas/`).

"""

import json
from pathlib import Path

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder

# Niveles admitidos para definir el "ítem" de la canasta.
NIVELES = ("nombre", "principio_activo", "categoria")
# Algoritmos de minería de itemsets frecuentes disponibles.
ALGORITMOS = {"apriori": apriori, "fpgrowth": fpgrowth}
# Columnas de reglas.json (contrato con Marketing, ver models/README.md).
MINIMO_ITEMS = 2  # una canasta aporta a las reglas solo si tiene 2+ ítems distintos


def cargar_datos_limpios(datos_dir) -> dict[str, pd.DataFrame]:
    """Lee las tablas limpias que deja M9 (`venta`, `detalle_venta`, `producto`)."""
    datos_dir = Path(datos_dir)
    venta = pd.read_csv(datos_dir / "venta.csv", parse_dates=["fecha"])
    detalle = pd.read_csv(datos_dir / "detalle_venta.csv")
    producto = pd.read_csv(datos_dir / "producto.csv")
    return {"venta": venta, "detalle_venta": detalle, "producto": producto}


def construir_canastas(detalle: pd.DataFrame, producto: pd.DataFrame, nivel: str = "nombre") -> list[list[str]]:
    """Agrupa el detalle por venta y devuelve las canastas (conjuntos de ítems) con
    al menos dos ítems distintos. El ítem se toma del `nivel` indicado del producto."""
    if nivel not in NIVELES:
        raise ValueError(f"nivel inválido: {nivel!r} (use uno de {NIVELES}).")
    mapa = producto.dropna(subset=[nivel]).set_index("producto_id")[nivel]
    df = detalle[["venta_id", "producto_id"]].copy()
    df["item"] = df["producto_id"].map(mapa)
    df = df.dropna(subset=["item", "venta_id"])
    por_venta = df.groupby("venta_id")["item"].apply(lambda s: sorted(set(s)))
    return [canasta for canasta in por_venta if len(canasta) >= MINIMO_ITEMS]


def _matriz(canastas: list[list[str]]) -> pd.DataFrame:
    """Codifica las canastas como una matriz one-hot (una columna por ítem)."""
    codificador = TransactionEncoder()
    arreglo = codificador.fit_transform(canastas)
    return pd.DataFrame(arreglo, columns=codificador.columns_)


def minar_reglas(
    canastas: list[list[str]],
    soporte_min: float = 0.01,
    confianza_min: float = 0.3,
    algoritmo: str = "apriori",
) -> pd.DataFrame:
    """Mina reglas de asociación y devuelve solo las de `lift > 1`, ordenadas por lift.

    Si no hay canastas o itemsets frecuentes, devuelve un DataFrame vacío con las
    columnas esperadas, para que el resto del flujo no falle."""
    if algoritmo not in ALGORITMOS:
        raise ValueError(f"algoritmo inválido: {algoritmo!r} (use {tuple(ALGORITMOS)}).")
    vacio = pd.DataFrame(
        columns=["antecedents", "consequents", "support", "confidence", "lift"]
    )
    if not canastas:
        return vacio
    matriz = _matriz(canastas)
    frecuentes = ALGORITMOS[algoritmo](matriz, min_support=soporte_min, use_colnames=True)
    if frecuentes.empty:
        return vacio
    reglas = association_rules(
        frecuentes,
        num_itemsets=len(matriz),
        metric="confidence",
        min_threshold=confianza_min,
        return_metrics=["support", "confidence", "lift"],
    )
    reglas = reglas[reglas["lift"] > 1].copy()
    if reglas.empty:
        return vacio
    return reglas.sort_values(
        ["lift", "confidence", "support"], ascending=False
    ).reset_index(drop=True)


def reglas_a_json(reglas: pd.DataFrame, maximo: int | None = None) -> list[dict]:
    """Convierte el DataFrame de reglas al formato del contrato: antecedente y
    consecuente como listas de ítems, con soporte, confianza y lift."""
    salida = []
    for _, fila in reglas.iterrows():
        salida.append(
            {
                "antecedente": sorted(fila["antecedents"]),
                "consecuente": sorted(fila["consequents"]),
                "soporte": round(float(fila["support"]), 6),
                "confianza": round(float(fila["confidence"]), 6),
                "lift": round(float(fila["lift"]), 6),
            }
        )
        if maximo is not None and len(salida) >= maximo:
            break
    return salida


def recomendar(carrito: set[str], reglas_json: list[dict], top: int = 5) -> list[str]:
    """Recomienda hasta `top` ítems para un carrito: toma las reglas cuyo antecedente
    está contenido en el carrito y ordena los consecuentes nuevos por (lift, confianza)."""
    candidatos: dict[str, tuple[float, float]] = {}
    for regla in reglas_json:
        if set(regla["antecedente"]) <= carrito:
            for item in regla["consecuente"]:
                if item in carrito:
                    continue
                puntaje = (regla["lift"], regla["confianza"])
                if item not in candidatos or puntaje > candidatos[item]:
                    candidatos[item] = puntaje
    return sorted(candidatos, key=lambda item: candidatos[item], reverse=True)[:top]


def evaluacion_temporal(
    venta: pd.DataFrame,
    detalle: pd.DataFrame,
    producto: pd.DataFrame,
    fecha_corte,
    soporte_min: float,
    confianza_min: float,
    nivel: str = "nombre",
    algoritmo: str = "apriori",
    top: int = 5,
) -> dict:
    """mina reglas con las ventas ANTERIORES a
    `fecha_corte` y mide, en las ventas desde esa fecha, la tasa de acierto top-5
    (dejando un ítem fuera de cada canasta) frente a la línea base de los productos
    más vendidos del periodo de entrenamiento."""
    fecha_corte = pd.Timestamp(fecha_corte)
    venta = venta.dropna(subset=["fecha"]).copy()
    venta["fecha"] = pd.to_datetime(venta["fecha"], errors="coerce")
    ids_train = venta.loc[venta["fecha"] < fecha_corte, "venta_id"]
    ids_test = venta.loc[venta["fecha"] >= fecha_corte, "venta_id"]
    det_train = detalle[detalle["venta_id"].isin(ids_train)]
    det_test = detalle[detalle["venta_id"].isin(ids_test)]

    reglas = minar_reglas(
        construir_canastas(det_train, producto, nivel), soporte_min, confianza_min, algoritmo
    )
    reglas_json = reglas_a_json(reglas)

    # Popularidad del entrenamiento: ítems ordenados por nº de canastas distintas.
    mapa = producto.dropna(subset=[nivel]).set_index("producto_id")[nivel]
    conteo = det_train.assign(item=det_train["producto_id"].map(mapa)).dropna(subset=["item"])
    populares = list(
        conteo.groupby("item")["venta_id"].nunique().sort_values(ascending=False).index
    )

    # Acierto top-5 dejando un ítem fuera de cada canasta de prueba. Se comparan:
    #  - recomendador HÍBRIDO: reglas primero y, si faltan, relleno con populares.
    #  - línea base: solo los `top` más vendidos (ambos excluyen lo ya en el carrito).
    aciertos_reglas = aciertos_base = casos = 0
    for canasta in construir_canastas(det_test, producto, nivel):
        conjunto = set(canasta)
        for objetivo in canasta:
            carrito = conjunto - {objetivo}
            casos += 1
            base = [item for item in populares if item not in carrito][:top]
            hibrido = recomendar(carrito, reglas_json, top)
            hibrido += [item for item in base if item not in hibrido]
            if objetivo in hibrido[:top]:
                aciertos_reglas += 1
            if objetivo in base:
                aciertos_base += 1

    tasa = aciertos_reglas / casos if casos else 0.0
    base = aciertos_base / casos if casos else 0.0
    return {
        "tasa_acierto_top5": round(tasa, 4),
        "linea_base_mas_vendidos": round(base, 4),
        "mejora_relativa": round((tasa / base - 1), 4) if base else None,
        "casos_evaluados": casos,
        "reglas_entrenamiento": len(reglas_json),
    }


def exportar(reglas_json: list[dict], metrics: dict, destino) -> None:
    """Escribe `reglas.json` y `metrics.json` en la carpeta destino (`models/reglas/`)."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "reglas.json").write_text(
        json.dumps(reglas_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (destino / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def generar(
    datos_dir,
    modelos_dir,
    soporte_min: float,
    confianza_min: float,
    fecha_corte,
    nivel: str = "nombre",
    algoritmo: str = "apriori",
    version: str = "1.0.0",
) -> tuple[list[dict], dict]:
    """Flujo completo carga datos limpios, mina las reglas
    de TODO el histórico para `reglas.json`, calcula las métricas con evaluación
    temporal y publica los artefactos en `modelos_dir/reglas/`."""
    datos = cargar_datos_limpios(datos_dir)
    venta, detalle, producto = datos["venta"], datos["detalle_venta"], datos["producto"]

    reglas = minar_reglas(
        construir_canastas(detalle, producto, nivel), soporte_min, confianza_min, algoritmo
    )
    reglas_json = reglas_a_json(reglas)

    evaluacion = evaluacion_temporal(
        venta, detalle, producto, fecha_corte, soporte_min, confianza_min, nivel, algoritmo
    )
    metrics = {
        "version": version,
        "fecha_corte": str(pd.Timestamp(fecha_corte).date()),
        "algoritmo": algoritmo,
        "nivel": nivel,
        "soporte_min": float(soporte_min),
        "confianza_min": float(confianza_min),
        "tasa_acierto_top5": evaluacion["tasa_acierto_top5"],
        "linea_base_mas_vendidos": evaluacion["linea_base_mas_vendidos"],
        "mejora_relativa": evaluacion["mejora_relativa"],
        "reglas_totales": len(reglas_json),
        "casos_evaluados": evaluacion["casos_evaluados"],
    }
    exportar(reglas_json, metrics, Path(modelos_dir) / "reglas")
    return reglas_json, metrics
