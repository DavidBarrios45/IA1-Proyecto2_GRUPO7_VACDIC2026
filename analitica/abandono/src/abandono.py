"""Módulo 11 · Clasificador de clientes en riesgo de abandono y exportación ONNX.

Toda la construcción de variables utiliza exclusivamente información con fecha <= fecha_corte
(y clientes registrados en o antes de fecha_corte). La etiqueta mira exclusivamente la ventana
futura (fecha_corte, fecha_corte + horizonte_dias].
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import onnxruntime as ort
import pandas as pd
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
from sklearn.cluster import KMeans
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

VARIABLES_ENTRADA: tuple[str, ...] = (
    "recencia_dias",
    "frecuencia_total",
    "frecuencia_90d",
    "frecuencia_30d",
    "monto_total",
    "monto_90d",
    "ticket_promedio",
    "tendencia_compras_90d",
    "intervalo_promedio_dias",
    "ratio_recencia_intervalo",
    "uso_promociones_pct",
    "descuento_promedio_pct",
    "diversidad_categorias",
    "afiliado_lealtad",
    "antiguedad_dias",
)

MODELOS_DISPONIBLES: tuple[str, ...] = (
    "logistica",
    "arbol",
    "bosque",
    "gradient_boosting",
)

ALIAS_MODELOS: dict[str, str] = {
    "regresion_logistica": "logistica",
    "logistic": "logistica",
    "decision_tree": "arbol",
    "arbol_decision": "arbol",
    "random_forest": "bosque",
    "bosque_aleatorio": "bosque",
    "gb": "gradient_boosting",
}

ETIQUETAS_HUMANAS: dict[str, str] = {
    "recencia_dias": "días desde su última compra",
    "frecuencia_total": "cantidad histórica de compras",
    "frecuencia_90d": "compras en los últimos 90 días",
    "frecuencia_30d": "compras en los últimos 30 días",
    "monto_total": "gasto acumulado histórico",
    "monto_90d": "gasto en los últimos 90 días",
    "ticket_promedio": "monto promedio por ticket",
    "tendencia_compras_90d": "cambio de compras (últimos 45 días vs. 45 previos)",
    "intervalo_promedio_dias": "días habituales entre visitas",
    "ratio_recencia_intervalo": "atraso frente a su ciclo habitual de compra",
    "uso_promociones_pct": "porcentaje de líneas compradas en promoción",
    "descuento_promedio_pct": "descuento promedio recibido",
    "diversidad_categorias": "cantidad de categorías distintas compradas",
    "afiliado_lealtad": "afiliación al programa de lealtad",
    "antiguedad_dias": "días desde su registro como cliente",
}


def cargar_datos_limpios(datos_dir: Path | str) -> dict[str, pd.DataFrame]:
    """Carga los cinco CSV generados por M9 y normaliza fechas clave."""
    base = Path(datos_dir)
    tablas: dict[str, pd.DataFrame] = {}
    for nombre in ("cliente", "sucursal", "producto", "venta", "detalle_venta"):
        ruta = base / f"{nombre}.csv"
        if not ruta.is_file():
            raise FileNotFoundError(f"Falta la tabla limpia de M9: {ruta}")
        tablas[nombre] = pd.read_csv(ruta)

    tablas["venta"]["fecha"] = pd.to_datetime(tablas["venta"]["fecha"])
    tablas["cliente"]["fecha_registro"] = pd.to_datetime(tablas["cliente"]["fecha_registro"])
    if "fecha_apertura" in tablas["sucursal"].columns:
        tablas["sucursal"]["fecha_apertura"] = pd.to_datetime(tablas["sucursal"]["fecha_apertura"])
    return tablas


def extraer_desde_postgresql(db_url: str) -> dict[str, pd.DataFrame]:
    """Extrae las 5 tablas base de PostgreSQL en transacción READ ONLY sin exponer DB_URL."""
    import psycopg

    consultas = {
        "cliente": "SELECT * FROM farmacia.cliente ORDER BY cliente_id",
        "sucursal": "SELECT * FROM farmacia.sucursal ORDER BY sucursal_id",
        "producto": (
            "SELECT p.*, l.nombre AS laboratorio "
            "FROM farmacia.producto p JOIN farmacia.laboratorio l USING (laboratorio_id) "
            "ORDER BY p.producto_id"
        ),
        "venta": "SELECT * FROM farmacia.venta ORDER BY venta_id",
        "detalle_venta": "SELECT * FROM farmacia.detalle_venta ORDER BY detalle_id",
    }
    tablas: dict[str, pd.DataFrame] = {}
    try:
        with psycopg.connect(db_url, connect_timeout=8) as conn:
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                    for nombre, sql in consultas.items():
                        cur.execute(sql)
                        cols = [desc.name for desc in (cur.description or [])]
                        tablas[nombre] = pd.DataFrame(cur.fetchall(), columns=cols)
    except Exception as exc:
        raise RuntimeError(
            f"No se pudieron leer las tablas de farmacia desde PostgreSQL ({type(exc).__name__})."
        ) from None
    return tablas


def _normalizar_booleano(valor: Any) -> float:
    if isinstance(valor, (bool, np.bool_)):
        return 1.0 if bool(valor) else 0.0
    if isinstance(valor, (int, float, np.number)) and not pd.isna(valor):
        return 1.0 if float(valor) != 0.0 else 0.0
    texto = str(valor).strip().lower()
    return 1.0 if texto in {"true", "t", "1", "si", "sí"} else 0.0


def _preparar_lineas_hasta(
    tablas: dict[str, pd.DataFrame],
    corte: pd.Timestamp,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Filtra estrictamente ventas, líneas y clientes en o antes de `corte`."""
    venta = tablas["venta"].copy()
    venta["fecha"] = pd.to_datetime(venta["fecha"])
    ventas_hist = venta[(venta["fecha"] <= corte) & (venta["cliente_id"].notna())].copy()
    ventas_hist["cliente_id"] = ventas_hist["cliente_id"].astype(int)

    cliente = tablas["cliente"].copy()
    cliente["fecha_registro"] = pd.to_datetime(cliente["fecha_registro"])
    clientes_hist = cliente[cliente["fecha_registro"] <= corte].copy()
    clientes_hist["cliente_id"] = clientes_hist["cliente_id"].astype(int)

    detalle = tablas["detalle_venta"]
    producto = tablas["producto"]
    sucursal = tablas["sucursal"]

    lineas = ventas_hist.merge(detalle, on="venta_id", how="inner")
    cols_prod = [c for c in ("producto_id", "categoria", "precio_venta", "costo") if c in producto.columns]
    lineas = lineas.merge(producto[cols_prod], on="producto_id", how="left")
    if "sucursal_id" in sucursal.columns and "nombre" in sucursal.columns:
        lineas = lineas.merge(
            sucursal[["sucursal_id", "nombre"]].rename(columns={"nombre": "sucursal"}),
            on="sucursal_id",
            how="left",
        )
    else:
        lineas["sucursal"] = "desconocida"

    lineas["categoria"] = lineas["categoria"].fillna("general").astype(str)
    lineas["sucursal"] = lineas["sucursal"].fillna("desconocida").astype(str)
    lineas["monto_linea"] = (
        lineas["cantidad"].astype(float)
        * lineas["precio_unitario"].astype(float)
        * (1.0 - lineas["descuento"].astype(float) / 100.0)
    )
    if "costo" in lineas.columns:
        lineas["margen_linea"] = (
            lineas["monto_linea"] - lineas["cantidad"].astype(float) * lineas["costo"].astype(float)
        )
    else:
        lineas["margen_linea"] = lineas["monto_linea"] * 0.30

    return ventas_hist, clientes_hist, lineas


def construir_variables_corte(
    tablas: dict[str, pd.DataFrame],
    fecha_corte: str | pd.Timestamp,
) -> pd.DataFrame:
    """Construye variables por cliente usando EXCLUSIVAMENTE datos <= fecha_corte."""
    corte = pd.Timestamp(fecha_corte)
    ventas_hist, clientes_hist, lineas = _preparar_lineas_hasta(tablas, corte)

    columnas_salida = [
        "cliente_id",
        "nombre",
        "fecha_corte",
        "categoria_principal",
        "sucursal_habitual",
        *VARIABLES_ENTRADA,
    ]
    if ventas_hist.empty or lineas.empty or clientes_hist.empty:
        return pd.DataFrame(columns=columnas_salida)

    reg_por_id = clientes_hist.drop_duplicates("cliente_id").set_index("cliente_id")
    ventas_por_cliente = {int(cid): g for cid, g in ventas_hist.groupby("cliente_id", sort=True)}

    hace_90 = corte - pd.Timedelta(days=90)
    hace_45 = corte - pd.Timedelta(days=45)
    hace_30 = corte - pd.Timedelta(days=30)

    filas: list[dict[str, Any]] = []
    for cid, g_lin in lineas.groupby("cliente_id", sort=True):
        cid_int = int(cid)
        if cid_int not in reg_por_id.index:
            continue
        g_ven = ventas_por_cliente.get(cid_int)
        if g_ven is None or g_ven.empty:
            continue

        fechas = g_ven["fecha"]
        f_max = fechas.max()
        f_min = fechas.min()
        recencia_dias = max(0.0, (corte - f_max).total_seconds() / 86400.0)
        frecuencia_total = int(g_ven["venta_id"].nunique())
        frecuencia_90d = int(g_ven.loc[fechas >= hace_90, "venta_id"].nunique())
        frecuencia_30d = int(g_ven.loc[fechas >= hace_30, "venta_id"].nunique())
        freq_ult45 = int(g_ven.loc[fechas >= hace_45, "venta_id"].nunique())
        freq_prev45 = int(g_ven.loc[(fechas >= hace_90) & (fechas < hace_45), "venta_id"].nunique())
        tendencia_90d = float(freq_ult45 - freq_prev45)

        monto_total = float(g_lin["monto_linea"].sum())
        monto_90d = float(g_lin.loc[g_lin["fecha"] >= hace_90, "monto_linea"].sum())
        ticket_promedio = monto_total / frecuencia_total if frecuencia_total > 0 else 0.0

        if frecuencia_total > 1:
            intervalo_prom = ((f_max - f_min).total_seconds() / 86400.0) / (frecuencia_total - 1)
            ratio_rec = recencia_dias / max(intervalo_prom, 1.0)
        else:
            intervalo_prom = max(recencia_dias, 30.0)
            ratio_rec = recencia_dias / 30.0

        uso_promociones_pct = 100.0 * float((g_lin["descuento"].astype(float) > 0).mean())
        descuento_prom_pct = float(g_lin["descuento"].astype(float).mean())
        diversidad_categorias = int(g_lin["categoria"].nunique())

        fila_cliente = reg_por_id.loc[cid_int]
        afiliado = _normalizar_booleano(fila_cliente["afiliado_lealtad"])
        antiguedad_dias = max(0.0, (corte - pd.Timestamp(fila_cliente["fecha_registro"])).total_seconds() / 86400.0)

        cat_gasto = g_lin.groupby("categoria")["monto_linea"].sum().sort_values(ascending=False)
        categoria_principal = str(cat_gasto.index[0]) if not cat_gasto.empty else "general"

        suc_visitas = g_lin.groupby("sucursal")["venta_id"].nunique().sort_values(ascending=False)
        sucursal_habitual = str(suc_visitas.index[0]) if not suc_visitas.empty else "desconocida"

        filas.append(
            {
                "cliente_id": cid_int,
                "nombre": str(fila_cliente["nombre"]),
                "fecha_corte": str(corte.date()),
                "categoria_principal": categoria_principal,
                "sucursal_habitual": sucursal_habitual,
                "recencia_dias": round(recencia_dias, 4),
                "frecuencia_total": float(frecuencia_total),
                "frecuencia_90d": float(frecuencia_90d),
                "frecuencia_30d": float(frecuencia_30d),
                "monto_total": round(monto_total, 4),
                "monto_90d": round(monto_90d, 4),
                "ticket_promedio": round(ticket_promedio, 4),
                "tendencia_compras_90d": tendencia_90d,
                "intervalo_promedio_dias": round(intervalo_prom, 4),
                "ratio_recencia_intervalo": round(ratio_rec, 4),
                "uso_promociones_pct": round(uso_promociones_pct, 4),
                "descuento_promedio_pct": round(descuento_prom_pct, 4),
                "diversidad_categorias": float(diversidad_categorias),
                "afiliado_lealtad": afiliado,
                "antiguedad_dias": round(antiguedad_dias, 4),
            }
        )

    return pd.DataFrame(filas, columns=columnas_salida).sort_values("cliente_id").reset_index(drop=True)


def construir_cohorte(
    tablas: dict[str, pd.DataFrame],
    fecha_corte: str | pd.Timestamp,
    horizonte_dias: int = 60,
) -> pd.DataFrame:
    """Construye variables (<= fecha_corte) y etiqueta abandono en (fecha_corte, fecha_corte + H]."""
    if horizonte_dias <= 0:
        raise ValueError("horizonte_dias debe ser un entero positivo.")

    corte = pd.Timestamp(fecha_corte)
    venta = tablas["venta"].copy()
    venta["fecha"] = pd.to_datetime(venta["fecha"])
    fecha_max = venta["fecha"].max()
    fin_ventana = corte + pd.Timedelta(days=horizonte_dias)
    if fin_ventana > fecha_max:
        raise ValueError(
            f"La ventana de etiqueta ({corte.date()} + {horizonte_dias}d = {fin_ventana.date()}) "
            f"excede la última fecha disponible ({fecha_max.date()})."
        )

    df = construir_variables_corte(tablas, corte)
    if df.empty:
        df["abandono"] = pd.Series(dtype="int64")
        return df

    futuras = venta[(venta["fecha"] > corte) & (venta["fecha"] <= fin_ventana) & (venta["cliente_id"].notna())]
    compraron_futuro = set(futuras["cliente_id"].astype(int).tolist())
    df["abandono"] = df["cliente_id"].map(lambda cid: 0 if int(cid) in compraron_futuro else 1).astype(int)
    return df


def resolver_fechas_temporales(
    tablas: dict[str, pd.DataFrame],
    fecha_corte: str | None = None,
    horizonte_dias: int = 60,
    paso_dias: int = 30,
    historia_min_dias: int = 60,
    max_cortes_train: int = 12,
) -> tuple[pd.Timestamp, list[pd.Timestamp], pd.Timestamp]:
    """Calcula (fecha_eval, fechas_train, fecha_scoring) sin solapamiento temporal.

    Garantiza:
    - fecha_eval + horizonte_dias <= max(venta.fecha)
    - t_train + horizonte_dias <= fecha_eval para toda fecha en fechas_train
    """
    fechas = pd.to_datetime(tablas["venta"]["fecha"])
    fecha_min = fechas.min().normalize()
    fecha_max = fechas.max()

    if fecha_corte and str(fecha_corte).strip():
        ref = pd.Timestamp(str(fecha_corte).strip())
        if ref + pd.Timedelta(days=horizonte_dias) <= fecha_max:
            fecha_eval = ref
        else:
            fecha_eval = min(ref, fecha_max) - pd.Timedelta(days=horizonte_dias)
        fecha_scoring = min(ref, fecha_max)
    else:
        fecha_eval = (fecha_max - pd.Timedelta(days=horizonte_dias)).normalize()
        fecha_scoring = fecha_max

    limite_superior_train = fecha_eval - pd.Timedelta(days=horizonte_dias)
    limite_inferior_train = fecha_min + pd.Timedelta(days=historia_min_dias)

    fechas_train: list[pd.Timestamp] = []
    actual = limite_superior_train
    while actual >= limite_inferior_train and len(fechas_train) < max_cortes_train:
        fechas_train.append(actual)
        actual = actual - pd.Timedelta(days=paso_dias)

    fechas_train.sort()
    if not fechas_train:
        raise ValueError(
            "El rango histórico de ventas es insuficiente para construir cohortes de entrenamiento "
            f"sin solapar la ventana de evaluación ({fecha_eval.date()}, H={horizonte_dias}d)."
        )

    return fecha_eval, fechas_train, fecha_scoring


def normalizar_nombre_modelo(nombre: str | None) -> str | None:
    if nombre is None or str(nombre).strip() == "":
        return None
    clave = str(nombre).strip().lower()
    if clave in {"auto", "optimo", "óptimo"}:
        return None
    clave = ALIAS_MODELOS.get(clave, clave)
    if clave not in MODELOS_DISPONIBLES:
        raise ValueError(
            f"MODELO_ABANDONO '{nombre}' no soportado. Opciones: {', '.join(MODELOS_DISPONIBLES)} (o 'auto')."
        )
    return clave


def _crear_pipeline_clasificador(nombre: str, semilla: int = 42) -> Pipeline:
    if nombre == "logistica":
        clf = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=semilla)
    elif nombre == "arbol":
        clf = DecisionTreeClassifier(
            class_weight="balanced", max_depth=4, min_samples_leaf=10, random_state=semilla
        )
    elif nombre == "bosque":
        clf = RandomForestClassifier(
            class_weight="balanced",
            n_estimators=200,
            max_depth=6,
            min_samples_leaf=5,
            random_state=semilla,
        )
    elif nombre == "gradient_boosting":
        clf = GradientBoostingClassifier(
            n_estimators=120, max_depth=3, learning_rate=0.05, random_state=semilla
        )
    else:
        raise ValueError(f"Clasificador desconocido: {nombre}")

    if nombre == "logistica":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("clf", clf),
            ]
        )

    return Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("clf", clf),
        ]
    )


def _pesos_balanceados(y: np.ndarray) -> np.ndarray:
    n = len(y)
    pos = max(int((y == 1).sum()), 1)
    neg = max(int((y == 0).sum()), 1)
    return np.where(y == 1, n / (2.0 * pos), n / (2.0 * neg))


def estimar_parametros_costo(
    tablas: dict[str, pd.DataFrame],
    fecha_eval: pd.Timestamp,
    horizonte_dias: int = 60,
    fraccion_costo_campana: float = 0.15,
    tasa_exito_retencion: float = 0.35,
) -> dict[str, float]:
    """Estima margen esperado perdido por abandono y costo de campaña desde datos <= fecha_eval."""
    _, _, lineas = _preparar_lineas_hasta(tablas, fecha_eval)
    if lineas.empty:
        return {
            "margen_esperado_horizonte": 120.0,
            "costo_campana_por_cliente": 18.0,
            "tasa_exito_retencion": tasa_exito_retencion,
            "costo_fn": 120.0,
            "costo_fp": 18.0,
        }

    ventana_ini = fecha_eval - pd.Timedelta(days=horizonte_dias)
    recientes = lineas[lineas["fecha"] >= ventana_ini]
    base = recientes if not recientes.empty else lineas
    margen_por_cliente = base.groupby("cliente_id")["margen_linea"].sum()
    margen_positivo = margen_por_cliente[margen_por_cliente > 0]
    margen_medio = float(margen_positivo.median()) if not margen_positivo.empty else 120.0
    margen_medio = max(margen_medio, 20.0)

    costo_campana = max(round(margen_medio * fraccion_costo_campana, 2), 10.0)
    # Costo económico esperado:
    # - FP: gastamos costo_campana en un cliente que igual iba a comprar.
    # - FN: perdemos el margen esperado que habría salvado la campaña (tasa_exito_retencion * margen_medio)
    #       o el margen completo del horizonte; usamos margen esperado perdido en horizonte.
    costo_fn = round(margen_medio, 2)
    costo_fp = round(costo_campana, 2)
    return {
        "margen_esperado_horizonte": round(margen_medio, 2),
        "costo_campana_por_cliente": costo_campana,
        "tasa_exito_retencion": tasa_exito_retencion,
        "costo_fn": costo_fn,
        "costo_fp": costo_fp,
    }


def evaluar_tabla_umbrales(
    y_true: np.ndarray,
    probabilidades: np.ndarray,
    costo_fp: float,
    costo_fn: float,
    costo_tp: float | None = None,
    umbrales: np.ndarray | None = None,
) -> tuple[pd.DataFrame, float]:
    """Evalúa umbrales [0.10..0.90] en precision, recall, F1 y costo económico total."""
    if umbrales is None:
        umbrales = np.round(np.arange(0.10, 0.91, 0.05), 2)
    # Costo en TP: se invierte la campaña (costo_fp) en vez de perder el margen completo.
    c_tp = costo_fp if costo_tp is None else costo_tp
    costo_sin_actuar = float((y_true == 1).sum()) * costo_fn

    filas = []
    for u in umbrales:
        y_pred = (probabilidades >= u).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))
        f1 = float(f1_score(y_true, y_pred, zero_division=0))
        costo_total = float(fp * costo_fp + fn * costo_fn + tp * c_tp)
        ahorro = costo_sin_actuar - costo_total
        filas.append(
            {
                "umbral": round(float(u), 2),
                "tp": int(tp),
                "fp": int(fp),
                "fn": int(fn),
                "tn": int(tn),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "costo_total": round(costo_total, 2),
                "ahorro_vs_no_actuar": round(ahorro, 2),
            }
        )

    tabla = pd.DataFrame(filas)
    # Elegimos el menor costo total; en empate, mayor F1.
    mejor = tabla.sort_values(["costo_total", "f1"], ascending=[True, False]).iloc[0]
    return tabla, float(mejor["umbral"])


def calcular_metricas_clasificacion(
    y_true: np.ndarray,
    probabilidades: np.ndarray,
    umbral: float,
) -> dict[str, Any]:
    y_pred = (probabilidades >= umbral).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    auc = float(roc_auc_score(y_true, probabilidades)) if len(np.unique(y_true)) > 1 else 0.0
    return {
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(auc, 4),
        "matriz_confusion": cm.astype(int).tolist(),
    }


def exportar_onnx_y_verificar(
    pipeline: Pipeline,
    ruta_onnx: Path,
    X_muestra: np.ndarray,
    tolerancia: float = 1e-4,
) -> float:
    """Exporta Pipeline scikit-learn a ONNX (zipmap=False) y verifica paridad con onnxruntime."""
    ruta_onnx.parent.mkdir(parents=True, exist_ok=True)
    clf = pipeline.named_steps["clf"]
    n_features = X_muestra.shape[1]
    modelo_onnx = convert_sklearn(
        pipeline,
        initial_types=[("float_input", FloatTensorType([None, n_features]))],
        options={id(clf): {"zipmap": False}},
        target_opset=13,
    )
    ruta_onnx.write_bytes(modelo_onnx.SerializeToString())

    X_f32 = np.asarray(X_muestra, dtype=np.float32)
    prob_sk = pipeline.predict_proba(X_f32)[:, 1]

    sesion = ort.InferenceSession(str(ruta_onnx), providers=["CPUExecutionProvider"])
    nombre_entrada = sesion.get_inputs()[0].name
    salidas = sesion.run(None, {nombre_entrada: X_f32})

    prob_onnx: np.ndarray | None = None
    for out in salidas:
        arr = np.asarray(out)
        if arr.ndim == 2 and arr.shape[0] == len(X_f32) and arr.shape[1] >= 2 and np.issubdtype(arr.dtype, np.floating):
            prob_onnx = arr[:, 1]
            break
    if prob_onnx is None:
        raise RuntimeError("El modelo ONNX exportado no produjo tensor float de probabilidades [N, 2].")

    max_diff = float(np.max(np.abs(prob_sk - prob_onnx)))
    if max_diff > tolerancia:
        raise RuntimeError(
            f"Discrepancia entre scikit-learn y ONNX ({max_diff:.6f} > {tolerancia})."
        )
    return max_diff


def explicar_cliente_sin_jerga(
    fila_cliente: pd.Series,
    probabilidad: float,
    umbral: float,
    importancias: dict[str, float],
    estadisticas: dict[str, dict[str, float]],
    top_n: int = 3,
) -> dict[str, Any]:
    """Genera una explicación en lenguaje de negocio de por qué un cliente quedó en riesgo."""
    razones = []
    for var in VARIABLES_ENTRADA:
        val = float(fila_cliente[var])
        media = estadisticas[var]["media"]
        desv = max(estadisticas[var]["desviacion"], 1e-6)
        z = (val - media) / desv
        peso = abs(importancias.get(var, 0.0)) * (1.0 + abs(z))
        etiqueta = ETIQUETAS_HUMANAS.get(var, var)
        tendencia = "muy por encima" if z > 0.75 else "por encima" if z > 0 else "por debajo"
        razones.append(
            {
                "variable": var,
                "valor": round(val, 2),
                "promedio_clientes": round(media, 2),
                "peso": round(peso, 4),
                "texto": f"{etiqueta}: {round(val, 1)} ({tendencia} del promedio general de {round(media, 1)})",
            }
        )
    razones.sort(key=lambda r: r["peso"], reverse=True)
    principales = razones[:top_n]
    estado = "en riesgo alto de abandono" if probabilidad >= umbral else "bajo riesgo actual"
    resumen = (
        f"El cliente {fila_cliente['nombre']} (ID {int(fila_cliente['cliente_id'])}) "
        f"tiene una probabilidad estimada de {probabilidad:.1%} ({estado}, umbral {umbral:.0%}). "
        "Los factores que más explican este resultado son: "
        + "; ".join(r["texto"] for r in principales)
        + "."
    )
    return {
        "cliente_id": int(fila_cliente["cliente_id"]),
        "nombre": str(fila_cliente["nombre"]),
        "probabilidad_abandono": round(float(probabilidad), 4),
        "en_riesgo": bool(probabilidad >= umbral),
        "factores": principales,
        "explicacion": resumen,
    }


def _asignar_segmentos_y_campanas(
    df_scoring: pd.DataFrame,
    probabilidades: np.ndarray,
    umbral: float,
    k_segmentos: int = 3,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Agrupa clientes evaluados en segmentos K-means y arma plan de retención por segmento."""
    out = df_scoring.copy()
    out["probabilidad_abandono"] = np.round(probabilidades, 4)
    out["en_riesgo"] = out["probabilidad_abandono"] >= umbral

    vars_seg = [
        "recencia_dias",
        "frecuencia_total",
        "monto_total",
        "uso_promociones_pct",
        "diversidad_categorias",
        "afiliado_lealtad",
    ]
    n = len(out)
    k = max(1, min(k_segmentos, n))
    if k >= 2:
        X_seg = StandardScaler().fit_transform(out[vars_seg].astype(float))
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        out["segmento_id"] = km.fit_predict(X_seg)
    else:
        out["segmento_id"] = 0

    g_rec = float(out["recencia_dias"].mean())
    g_monto = float(out["monto_total"].mean())
    g_promo = float(out["uso_promociones_pct"].mean())

    nombres_seg: dict[int, str] = {}
    campanas: list[dict[str, Any]] = []
    for seg_id, grp in out.groupby("segmento_id", sort=True):
        r_m = float(grp["recencia_dias"].mean())
        m_m = float(grp["monto_total"].mean())
        p_m = float(grp["uso_promociones_pct"].mean())
        if r_m >= g_rec * 1.25:
            nombre = "Clientes en enfriamiento"
            canal = "Correo de reactivación + SMS personalizado"
            accion = "Cupón de regreso 15% en su categoría habitual válido por 14 días"
        elif m_m >= g_monto * 1.15:
            nombre = "Clientes frecuentes de alto valor"
            canal = "Contacto preferente de programa de lealtad + WhatsApp"
            accion = "Beneficio VIP 10% + recordatorio personalizado de reposición"
        elif p_m >= g_promo * 1.15:
            nombre = "Compradores sensibles a promociones"
            canal = "Correo promocional segmentado + punto de venta"
            accion = "Combo 2x1 o 12% en productos recurrentes de su sucursal"
        else:
            nombre = f"Segmento general {int(seg_id) + 1}"
            canal = "Correo electrónico + recordatorio en sucursal"
            accion = "Descuento 10% en próxima compra y alta en programa de lealtad"

        nombres_seg[int(seg_id)] = nombre
        en_riesgo = grp[grp["en_riesgo"]]
        cat_top = (
            en_riesgo["categoria_principal"].mode().iloc[0]
            if not en_riesgo.empty
            else grp["categoria_principal"].mode().iloc[0]
        )
        suc_top = (
            en_riesgo["sucursal_habitual"].mode().iloc[0]
            if not en_riesgo.empty
            else grp["sucursal_habitual"].mode().iloc[0]
        )
        campanas.append(
            {
                "segmento_id": int(seg_id),
                "nombre_segmento": nombre,
                "total_clientes": int(len(grp)),
                "clientes_en_riesgo": int(len(en_riesgo)),
                "probabilidad_promedio_riesgo": round(
                    float(en_riesgo["probabilidad_abandono"].mean()) if not en_riesgo.empty else 0.0,
                    4,
                ),
                "categoria_principal": str(cat_top),
                "sucursal_principal": str(suc_top),
                "canal": canal,
                "campana_retencion": accion,
            }
        )

    out["nombre_segmento"] = out["segmento_id"].map(nombres_seg)
    en_riesgo_df = (
        out[out["en_riesgo"]]
        .sort_values("probabilidad_abandono", ascending=False)
        .reset_index(drop=True)
    )
    return en_riesgo_df, pd.DataFrame(campanas)


@dataclass
class ResultadoEntrenamiento:
    fecha_eval: str
    fechas_train: list[str]
    fecha_scoring: str
    horizonte_dias: int
    clasificador_elegido: str
    umbral_elegido: float
    umbral_optimo_costo: float
    parametros_costo: dict[str, float]
    linea_base: dict[str, Any]
    comparacion_modelos: pd.DataFrame
    tabla_umbrales: pd.DataFrame
    importancias: pd.DataFrame
    ejemplo_explicado: dict[str, Any]
    clientes_en_riesgo: pd.DataFrame
    campanas_por_segmento: pd.DataFrame
    metrics_json: dict[str, Any]
    max_diff_onnx: float


def entrenar_y_exportar(
    datos_dir: Path | str,
    models_dir: Path | str,
    fecha_corte: str | None = None,
    horizonte_dias: int = 60,
    modelo_abandono: str | None = None,
    umbral_abandono: float | None = None,
    version: str = "1.0.0",
    semilla: int = 42,
) -> ResultadoEntrenamiento:
    """Ejecuta el flujo completo de M11 sin fuga y publica models/abandono/{modelo.onnx,metrics.json}."""
    tablas = cargar_datos_limpios(datos_dir)
    fecha_eval, fechas_train, fecha_scoring = resolver_fechas_temporales(
        tablas, fecha_corte=fecha_corte, horizonte_dias=horizonte_dias
    )

    cohortes_train = [construir_cohorte(tablas, f, horizonte_dias=horizonte_dias) for f in fechas_train]
    df_train = pd.concat([df for df in cohortes_train if not df.empty], ignore_index=True)
    df_eval = construir_cohorte(tablas, fecha_eval, horizonte_dias=horizonte_dias)

    if df_train.empty or df_eval.empty:
        raise ValueError("No fue posible construir cohortes válidas de entrenamiento o evaluación.")

    X_train = df_train[list(VARIABLES_ENTRADA)].astype(np.float32).to_numpy()
    y_train = df_train["abandono"].to_numpy(dtype=int)
    X_eval = df_eval[list(VARIABLES_ENTRADA)].astype(np.float32).to_numpy()
    y_eval = df_eval["abandono"].to_numpy(dtype=int)

    # Línea base de negocio: no compra en más de 45 días.
    y_base_prob = (df_eval["recencia_dias"].to_numpy(dtype=float) > 45.0).astype(float)
    linea_base = {
        "regla": "recencia_dias > 45",
        **calcular_metricas_clasificacion(y_eval, y_base_prob, umbral=0.5),
    }

    parametros_costo = estimar_parametros_costo(tablas, fecha_eval, horizonte_dias=horizonte_dias)
    sw_train = _pesos_balanceados(y_train)

    pipelines: dict[str, Pipeline] = {}
    probs_eval: dict[str, np.ndarray] = {}
    tablas_umbral_por_modelo: dict[str, tuple[pd.DataFrame, float]] = {}
    filas_comp: list[dict[str, Any]] = []

    for nombre in MODELOS_DISPONIBLES:
        pipe = _crear_pipeline_clasificador(nombre, semilla=semilla)
        if nombre == "gradient_boosting":
            pipe.fit(X_train, y_train, clf__sample_weight=sw_train)
        else:
            pipe.fit(X_train, y_train)
        prob = pipe.predict_proba(X_eval)[:, 1]
        tabla_u, u_opt = evaluar_tabla_umbrales(
            y_eval,
            prob,
            costo_fp=parametros_costo["costo_fp"],
            costo_fn=parametros_costo["costo_fn"],
        )
        m_opt = calcular_metricas_clasificacion(y_eval, prob, umbral=u_opt)
        m_05 = calcular_metricas_clasificacion(y_eval, prob, umbral=0.5)
        costo_min = float(tabla_u.loc[tabla_u["umbral"] == u_opt, "costo_total"].iloc[0])

        pipelines[nombre] = pipe
        probs_eval[nombre] = prob
        tablas_umbral_por_modelo[nombre] = (tabla_u, u_opt)
        filas_comp.append(
            {
                "modelo": nombre,
                "roc_auc": m_opt["roc_auc"],
                "umbral_optimo_costo": u_opt,
                "precision": m_opt["precision"],
                "recall": m_opt["recall"],
                "f1": m_opt["f1"],
                "f1_umbral_050": m_05["f1"],
                "costo_total_optimo": costo_min,
                "matriz_confusion": m_opt["matriz_confusion"],
            }
        )

    comparacion_df = pd.DataFrame(filas_comp).sort_values(
        ["roc_auc", "f1"], ascending=[False, False]
    ).reset_index(drop=True)

    elegido = normalizar_nombre_modelo(modelo_abandono) or str(comparacion_df.iloc[0]["modelo"])
    pipe_ganador = pipelines[elegido]
    prob_ganador = probs_eval[elegido]
    tabla_umbrales, u_opt_ganador = tablas_umbral_por_modelo[elegido]

    if umbral_abandono is not None and 0.0 < float(umbral_abandono) < 1.0:
        umbral_final = round(float(umbral_abandono), 4)
    else:
        umbral_final = u_opt_ganador

    metricas_finales = calcular_metricas_clasificacion(y_eval, prob_ganador, umbral=umbral_final)

    # Importancia por permutación sobre el conjunto temporal de evaluación
    scoring_perm = "roc_auc" if len(np.unique(y_eval)) > 1 else "f1"
    perm = permutation_importance(
        pipe_ganador,
        X_eval,
        y_eval,
        scoring=scoring_perm,
        n_repeats=10,
        random_state=semilla,
    )
    importancias_dict = {
        var: round(float(perm.importances_mean[i]), 6)
        for i, var in enumerate(VARIABLES_ENTRADA)
    }
    importancias_df = (
        pd.DataFrame(
            {
                "variable": list(VARIABLES_ENTRADA),
                "importancia_permutacion": [round(float(x), 6) for x in perm.importances_mean],
                "desviacion": [round(float(x), 6) for x in perm.importances_std],
            }
        )
        .sort_values("importancia_permutacion", ascending=False)
        .reset_index(drop=True)
    )

    estadisticas_vars = {
        var: {
            "media": round(float(df_eval[var].mean()), 4),
            "desviacion": round(float(df_eval[var].std(ddof=0)), 4),
        }
        for var in VARIABLES_ENTRADA
    }

    # Explicación sin jerga del cliente en mayor riesgo en evaluación
    idx_top = int(np.argmax(prob_ganador))
    ejemplo_explicado = explicar_cliente_sin_jerga(
        df_eval.iloc[idx_top],
        float(prob_ganador[idx_top]),
        umbral_final,
        importancias_dict,
        estadisticas_vars,
    )

    # Scoring actual de clientes y campañas de retención por segmento
    df_scoring = construir_variables_corte(tablas, fecha_scoring)
    X_scoring = df_scoring[list(VARIABLES_ENTRADA)].astype(np.float32).to_numpy()
    prob_scoring = pipe_ganador.predict_proba(X_scoring)[:, 1]
    clientes_riesgo_df, campanas_df = _asignar_segmentos_y_campanas(
        df_scoring, prob_scoring, umbral_final
    )

    # Exportar artefactos ONNX + metrics.json
    destino = Path(models_dir) / "abandono"
    destino.mkdir(parents=True, exist_ok=True)
    ruta_onnx = destino / "modelo.onnx"
    max_diff = exportar_onnx_y_verificar(pipe_ganador, ruta_onnx, X_eval)

    metrics_json: dict[str, Any] = {
        "version": str(version),
        "fecha_corte": str(fecha_eval.date()),
        "fecha_scoring": str(fecha_scoring.date()),
        "fechas_entrenamiento": [str(f.date()) for f in fechas_train],
        "horizonte_dias": int(horizonte_dias),
        "clasificador": elegido,
        "umbral": umbral_final,
        "umbral_optimo_costo": u_opt_ganador,
        "tratamiento_desbalance": "pesos balanceados por clase (class_weight='balanced' / sample_weight inverso) + ajuste de umbral por costo",
        "parametros_costo": parametros_costo,
        "metricas": {
            "precision": metricas_finales["precision"],
            "recall": metricas_finales["recall"],
            "f1": metricas_finales["f1"],
            "roc_auc": metricas_finales["roc_auc"],
        },
        "matriz_confusion": metricas_finales["matriz_confusion"],
        "linea_base": linea_base,
        "variables_entrada": list(VARIABLES_ENTRADA),
        "importancias": importancias_dict,
        "estadisticas_variables": estadisticas_vars,
        "comparacion_modelos": [
            {
                "modelo": str(row["modelo"]),
                "roc_auc": float(row["roc_auc"]),
                "umbral_optimo_costo": float(row["umbral_optimo_costo"]),
                "precision": float(row["precision"]),
                "recall": float(row["recall"]),
                "f1": float(row["f1"]),
                "costo_total_optimo": float(row["costo_total_optimo"]),
            }
            for _, row in comparacion_df.iterrows()
        ],
    }
    (destino / "metrics.json").write_text(
        json.dumps(metrics_json, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return ResultadoEntrenamiento(
        fecha_eval=str(fecha_eval.date()),
        fechas_train=[str(f.date()) for f in fechas_train],
        fecha_scoring=str(fecha_scoring.date()),
        horizonte_dias=int(horizonte_dias),
        clasificador_elegido=elegido,
        umbral_elegido=umbral_final,
        umbral_optimo_costo=u_opt_ganador,
        parametros_costo=parametros_costo,
        linea_base=linea_base,
        comparacion_modelos=comparacion_df,
        tabla_umbrales=tabla_umbrales,
        importancias=importancias_df,
        ejemplo_explicado=ejemplo_explicado,
        clientes_en_riesgo=clientes_riesgo_df,
        campanas_por_segmento=campanas_df,
        metrics_json=metrics_json,
        max_diff_onnx=max_diff,
    )


def cargar_o_limpiar_desde_entorno(
    datos_dir: Path | str | None = None,
) -> Path:
    """Devuelve directorio con CSV limpios de M9 (usando M9_DATOS_DIR o limpiando datos/practica)."""
    if datos_dir and Path(datos_dir).is_dir() and (Path(datos_dir) / "venta.csv").is_file():
        return Path(datos_dir)
    desde_env = os.environ.get("M9_DATOS_DIR", "").strip()
    if desde_env and (Path(desde_env) / "venta.csv").is_file():
        return Path(desde_env)
    raise FileNotFoundError(
        "No se encontró M9_DATOS_DIR con los CSV limpios de M9. Ejecuta primero M9 o el pipeline."
    )
