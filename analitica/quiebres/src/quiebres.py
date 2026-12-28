"""Módulo 10: quiebres de ventas, pronóstico a 4 semanas y decisiones.

Nada depende de productos, sucursales, regiones ni fechas concretas: todo sale
de las tablas de la base que indique el pipeline.
"""

import os
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import PoissonRegressor, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from analitica.limpieza.src.limpieza import cargar_csv, limpiar_tablas

HORIZONTE = 4
SEMILLA = 7
EXTRAS = (
    "laboratorio",
    "inventario",
    "abastecimiento",
    "promocion",
    "evento_sucursal",
    "reporte_epidemiologico",
)


def _clave(texto):
    """Compara textos sin importar tildes, mayúsculas ni espacios."""
    plano = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore")
    return " ".join(plano.decode().lower().split())


# --------------------------------------------------------------------- carga


def cargar_tablas(url, datos_limpios=None):
    """Tablas limpias de M9 más las tablas que explican los quiebres."""
    motor = create_engine(
        make_url(url).set(drivername="postgresql+psycopg"),
        connect_args={"connect_timeout": 8},
    )
    try:
        with motor.connect() as db, db.begin():
            db.exec_driver_sql("SET TRANSACTION READ ONLY")
            extras = {
                t: pd.read_sql_query(f"SELECT * FROM farmacia.{t}", db) for t in EXTRAS
            }
            datos_limpios = datos_limpios or os.environ.get("M9_DATOS_DIR")
            if datos_limpios:
                limpias = cargar_csv(Path(datos_limpios))
            else:  # fuera del pipeline: se limpia aquí mismo
                from analitica.pipeline.ejecutar import extraer

                limpias, _ = limpiar_tablas(extraer(motor.url))
    finally:
        motor.dispose()
    return {**limpias, **extras}


@dataclass
class Datos:
    semanas: pd.DatetimeIndex
    unidades: pd.DataFrame  # semanas x (producto_id, sucursal_id)
    dinero: pd.DataFrame
    producto: pd.DataFrame  # índice producto_id
    sucursal: pd.DataFrame  # índice sucursal_id
    tablas: dict
    corte: pd.Timestamp


def _numero(serie):
    return pd.to_numeric(serie, errors="coerce")


def _fecha(serie):
    return pd.to_datetime(serie, errors="coerce")


def preparar(tablas, fecha_corte=None):
    """Arma las series semanales (lunes a domingo, solo semanas completas)."""
    venta = tablas["venta"][["venta_id", "fecha", "sucursal_id"]].copy()
    detalle = tablas["detalle_venta"].copy()
    for t in (venta, detalle):
        t["venta_id"] = _numero(t["venta_id"])
    venta["sucursal_id"] = _numero(venta["sucursal_id"])
    venta["fecha"] = _fecha(venta["fecha"]).dt.normalize()
    for c in ("producto_id", "cantidad", "precio_unitario", "descuento"):
        detalle[c] = _numero(detalle[c])
    lineas = detalle.merge(venta, on="venta_id").dropna(
        subset=["fecha", "sucursal_id", "producto_id", "cantidad"]
    )
    corte = pd.Timestamp(fecha_corte) if fecha_corte else lineas["fecha"].max()
    lineas = lineas[lineas["fecha"] <= corte].copy()
    if lineas.empty:
        raise ValueError("No hay ventas hasta la fecha de corte.")
    lineas["semana"] = lineas["fecha"] - pd.to_timedelta(
        lineas["fecha"].dt.weekday, unit="D"
    )
    primera = lineas["semana"].min()
    if lineas["fecha"].min() > primera:
        primera += pd.Timedelta(weeks=1)
    ultima = corte - pd.Timedelta(days=corte.weekday())
    if corte.weekday() != 6:
        ultima -= pd.Timedelta(weeks=1)
    semanas = pd.date_range(primera, ultima, freq="7D")
    if len(semanas) < 24:
        raise ValueError("Se necesitan al menos 24 semanas completas de ventas.")
    lineas["dinero"] = (
        lineas["cantidad"]
        * lineas["precio_unitario"].fillna(0)
        * (1 - lineas["descuento"].fillna(0) / 100)
    )

    def matriz(columna):
        m = lineas.pivot_table(
            index="semana",
            columns=["producto_id", "sucursal_id"],
            values=columna,
            aggfunc="sum",
        )
        return m.reindex(semanas).fillna(0).astype("float64")

    producto = tablas["producto"].copy()
    for c in ("producto_id", "laboratorio_id", "precio_venta", "costo"):
        producto[c] = _numero(producto[c]).astype("float64")
    laboratorio = tablas["laboratorio"].set_index("laboratorio_id")
    producto["tipo_lab"] = producto["laboratorio_id"].map(laboratorio["tipo"])
    producto["nombre_lab"] = producto["laboratorio_id"].map(laboratorio["nombre"])
    sucursal = tablas["sucursal"].copy()
    sucursal["sucursal_id"] = _numero(sucursal["sucursal_id"])
    return Datos(
        semanas,
        matriz("cantidad"),
        matriz("dinero"),
        producto.set_index("producto_id"),
        sucursal.set_index("sucursal_id"),
        tablas,
        corte,
    )


# ------------------------------------------------------------------ causas


@dataclass
class Causa:
    tipo: str
    detalle: str
    tablas: str
    semanas: list  # índices de semana
    productos: set
    sucursales: set


def _semanas_de(datos, inicio, fin):
    """Semanas con al menos 3 días dentro de [inicio, fin]."""
    fin = datos.corte if pd.isna(fin) else fin
    salida = []
    for i, lunes in enumerate(datos.semanas):
        dias = (
            min(fin, lunes + pd.Timedelta(days=6)) - max(inicio, lunes)
        ).days + 1
        if dias >= 3:
            salida.append(i)
    return salida


def _tramos(indices, hueco=1):
    tramos = []
    for i in sorted(indices):
        if tramos and i - tramos[-1][-1] <= hueco + 1:
            tramos[-1].append(i)
        else:
            tramos.append([i])
    return tramos


def _serie(matriz, productos, sucursales):
    cols = [
        c for c in matriz.columns if c[0] in productos and c[1] in sucursales
    ]
    return matriz[cols].sum(axis=1).to_numpy()


def _brotes(datos):
    ira = datos.tablas["reporte_epidemiologico"].copy()
    if ira.empty:
        return []
    ira["semana_inicio"] = _fecha(ira["semana_inicio"])
    ira = ira[ira["semana_inicio"] <= datos.corte]
    ira["region_clave"] = ira["region"].map(_clave)
    sucursal = datos.sucursal.assign(region_clave=datos.sucursal["region"].map(_clave))
    causas = []
    for region, grupo in ira.groupby("region_clave"):
        sucs = set(sucursal[sucursal["region_clave"] == region].index)
        if not sucs:
            continue
        casos = grupo.groupby("semana_inicio")["casos_ira"].mean()
        casos = casos.reindex(datos.semanas, method="nearest", tolerance=pd.Timedelta(days=4))
        umbral = 2 * casos.median()
        for tramo in _tramos(np.flatnonzero(casos.to_numpy() > umbral)):
            if len(tramo) < 2:
                continue
            afectados = set()
            for categoria, prods in datos.producto.groupby("categoria").groups.items():
                serie = _serie(datos.unidades, set(prods), sucs)
                base = np.delete(serie, tramo).mean()
                total, esperado = serie[tramo].sum(), base * len(tramo)
                if total > 1.25 * esperado and total - esperado > 2 * np.sqrt(esperado + 1):
                    afectados |= set(prods)
            if afectados:
                nombres = sorted(datos.producto.loc[list(afectados), "categoria"].unique())
                causas.append(
                    Causa(
                        "brote",
                        f"Brote respiratorio en {grupo['region'].iloc[0]}: hasta "
                        f"{casos.iloc[tramo].max():.0f} casos semanales (mediana "
                        f"{casos.median():.0f}); suben {', '.join(nombres)}",
                        "venta + sucursal + reporte_epidemiologico",
                        tramo,
                        afectados,
                        sucs,
                    )
                )
    return causas


def fallos_de_abastecimiento(datos):
    """Ventanas [primer pedido fallido, siguiente entrega) por producto."""
    ab = datos.tablas["abastecimiento"].copy()
    if ab.empty:
        return []
    for c in ("fecha_pedido", "fecha_entrega"):
        ab[c] = _fecha(ab[c])
    ab = ab[ab["fecha_pedido"] <= datos.corte]
    pedida = _numero(ab["cantidad_pedida"])
    ab["fallido"] = _numero(ab["cantidad_entregada"]).fillna(0) < 0.5 * pedida
    ventanas = []
    for producto, grupo in ab.groupby("producto_id"):
        por_fecha = grupo.groupby("fecha_pedido")["fallido"].mean() >= 0.5
        inicio = None
        for fecha, fallo in por_fecha.items():
            if fallo and inicio is None:
                inicio = fecha
            elif not fallo and inicio is not None:
                entregas = grupo[grupo["fecha_pedido"] == fecha]["fecha_entrega"]
                fin = entregas.min() if entregas.notna().any() else fecha
                ventanas.append((producto, inicio, fin - pd.Timedelta(days=1)))
                inicio = None
        if inicio is not None:
            ventanas.append((producto, inicio, datos.corte))
    return ventanas


def _desabastos(datos):
    todas = set(datos.sucursal.index)
    causas = []
    for producto, inicio, fin in fallos_de_abastecimiento(datos):
        if producto not in datos.producto.index:
            continue
        ficha = datos.producto.loc[producto]
        semanas = _semanas_de(datos, inicio, fin)
        if not semanas:
            continue
        principio = _clave(ficha["principio_activo"])
        sustitutos = set(
            datos.producto[
                datos.producto["principio_activo"].map(_clave) == principio
            ].index
        ) - {producto}
        base = (
            f"Sin surtido de {ficha['nombre']} ({ficha['nombre_lab']}) desde "
            f"{inicio.date()} hasta {fin.date()}"
        )
        causas.append(
            Causa(
                "desabasto",
                base,
                "venta + producto + laboratorio + abastecimiento",
                semanas,
                {producto},
                todas,
            )
        )
        if sustitutos:
            nombres = ", ".join(datos.producto.loc[list(sustitutos), "nombre"])
            causas.append(
                Causa(
                    "sustitucion",
                    f"{base}; la demanda pasa a {nombres} (mismo principio activo)",
                    "venta + producto + laboratorio + abastecimiento",
                    semanas,
                    sustitutos,
                    todas,
                )
            )
    return causas


def _promociones(datos):
    causas = []
    for promo in datos.tablas["promocion"].to_dict("records"):
        inicio, fin = _fecha(promo["fecha_inicio"]), _fecha(promo["fecha_fin"])
        semanas = _semanas_de(datos, inicio, fin)
        if pd.notna(promo["producto_id"]):
            productos = {promo["producto_id"]} & set(datos.producto.index)
        else:
            productos = set(
                datos.producto[
                    datos.producto["categoria"].map(_clave) == _clave(promo["categoria"])
                ].index
            )
        sucursales = (
            {promo["sucursal_id"]}
            if pd.notna(promo["sucursal_id"])
            else set(datos.sucursal.index)
        )
        if semanas and productos:
            causas.append(
                Causa(
                    "promocion",
                    f"Promoción «{promo['nombre']}» ({float(promo['descuento_pct']):.0f} % "
                    f"de descuento, {inicio.date()} a {fin.date()})",
                    "venta + detalle_venta + promocion",
                    semanas,
                    productos,
                    sucursales,
                )
            )
    return causas


def _eventos(datos):
    causas = []
    productos = set(datos.producto.index)
    for evento in datos.tablas["evento_sucursal"].to_dict("records"):
        inicio, fin = _fecha(evento["fecha_inicio"]), _fecha(evento["fecha_fin"])
        semanas = _semanas_de(datos, inicio, fin)
        suc = evento["sucursal_id"]
        if not semanas or suc not in datos.sucursal.index:
            continue
        nombre = datos.sucursal.loc[suc, "nombre"]
        hasta = "sin fecha de fin" if pd.isna(fin) else f"a {fin.date()}"
        texto = f"{evento['tipo']} en {nombre} ({inicio.date()} {hasta})"
        causas.append(
            Causa(
                "sucursal",
                f"{texto}. {evento.get('descripcion') or ''}".strip(),
                "venta + sucursal + evento_sucursal",
                semanas,
                productos,
                {suc},
            )
        )
        region = _clave(datos.sucursal.loc[suc, "region"])
        vecinas = {
            s
            for s, r in datos.sucursal["region"].items()
            if _clave(r) == region and s != suc
        }
        if vecinas:
            nombres = ", ".join(datos.sucursal.loc[list(vecinas), "nombre"])
            causas.append(
                Causa(
                    "traslado",
                    f"Posible traslado de ventas a {nombres} por {texto}",
                    "venta + sucursal + evento_sucursal",
                    semanas,
                    productos,
                    vecinas,
                )
            )
    return causas


def causas_registradas(datos):
    return _brotes(datos) + _desabastos(datos) + _promociones(datos) + _eventos(datos)


def medir_efectos(datos, causas, margen=12):
    """Unidades y dinero frente a las semanas normales cercanas."""
    filas = []
    for n, causa in enumerate(causas):
        unidades = _serie(datos.unidades, causa.productos, causa.sucursales)
        dinero = _serie(datos.dinero, causa.productos, causa.sucursales)
        ocupadas = set(causa.semanas)
        for otra in causas:
            if otra.productos & causa.productos and otra.sucursales & causa.sucursales:
                ocupadas |= set(otra.semanas)
        ini, fin = causa.semanas[0], causa.semanas[-1]
        cerca = range(max(0, ini - margen), min(len(datos.semanas), fin + margen + 1))
        normales = [i for i in cerca if i not in ocupadas] or [
            i for i in range(len(datos.semanas)) if i not in causa.semanas
        ]
        if not normales:
            continue
        esperado_u = unidades[normales].mean() * len(causa.semanas)
        esperado_q = dinero[normales].mean() * len(causa.semanas)
        real_u, real_q = unidades[causa.semanas].sum(), dinero[causa.semanas].sum()
        z = (real_u - esperado_u) / np.sqrt(
            esperado_u * (1 + len(causa.semanas) / len(normales)) + 1
        )
        filas.append(
            {
                "causa_id": n,
                "tipo": causa.tipo,
                "causa": causa.detalle,
                "tablas": causa.tablas,
                "inicio": datos.semanas[ini].date(),
                "fin": (datos.semanas[fin] + pd.Timedelta(days=6)).date(),
                "unidades_esperadas": round(esperado_u, 1),
                "unidades_reales": int(real_u),
                "efecto_unidades": round(real_u - esperado_u, 1),
                "efecto_Q": round(real_q - esperado_q, 2),
                "z": round(float(z), 1),
                "significativo": bool(abs(z) >= 2),
            }
        )
    return pd.DataFrame(filas)


# ------------------------------------------------------- evidencia con JOIN

# Consultas sobre las tablas originales (sin limpiar) para comprobar cada causa.
_VENTAS = """
    SELECT date_trunc('week', v.fecha)::date AS semana, v.sucursal_id,
           sum(d.cantidad) AS unidades,
           round(sum(d.cantidad * d.precio_unitario * (1 - d.descuento / 100)), 2) AS total_q,
           round(avg(d.descuento), 1) AS descuento_medio
    FROM farmacia.venta v
    JOIN farmacia.detalle_venta d USING (venta_id)
    WHERE d.producto_id = ANY(:productos) AND v.sucursal_id = ANY(:sucursales)
    GROUP BY 1, 2
"""
_SEMANAS = """
    SELECT g::date AS semana
    FROM generate_series(CAST(:desde AS date), CAST(:hasta AS date), interval '7 day') g
"""
_SUCURSAL = f"""
    SELECT w.semana, s.nombre AS sucursal, coalesce(sum(x.unidades), 0) AS unidades,
           coalesce(sum(x.total_q), 0) AS total_q, max(e.tipo) AS evento
    FROM ({_SEMANAS}) w
    JOIN farmacia.sucursal s ON s.sucursal_id = ANY(:sucursales)
    LEFT JOIN ({_VENTAS}) x ON x.semana = w.semana AND x.sucursal_id = s.sucursal_id
    LEFT JOIN farmacia.evento_sucursal e ON e.sucursal_id = ANY(:evento_en)
          AND e.fecha_inicio <= w.semana + 6
          AND coalesce(e.fecha_fin, w.semana + 6) >= w.semana
    GROUP BY 1, 2 ORDER BY 1, 2
"""
_ABASTO = f"""
    WITH pedidos AS (
        SELECT date_trunc('week', a.fecha_pedido)::date AS semana,
               string_agg(DISTINCT p.nombre || ' / ' || l.nombre, ', ') AS producto_pedido,
               sum(a.cantidad_pedida) AS pedida, sum(a.cantidad_entregada) AS entregada
        FROM farmacia.abastecimiento a
        JOIN farmacia.producto p USING (producto_id)
        JOIN farmacia.laboratorio l ON l.laboratorio_id = a.laboratorio_id
        WHERE a.producto_id = ANY(:pedidos_de)
        GROUP BY 1
    )
    SELECT w.semana, coalesce(sum(x.unidades), 0) AS unidades,
           coalesce(sum(x.total_q), 0) AS total_q,
           max(o.producto_pedido) AS producto_pedido,
           max(o.pedida) AS pedida, max(o.entregada) AS entregada
    FROM ({_SEMANAS}) w
    LEFT JOIN ({_VENTAS}) x ON x.semana = w.semana
    LEFT JOIN pedidos o ON o.semana = w.semana
    GROUP BY 1 ORDER BY 1
"""
CONSULTAS = {
    "brote": f"""
    SELECT x.semana, s.region, sum(x.unidades) AS unidades, sum(x.total_q) AS total_q,
           max(r.casos_ira) AS casos_ira
    FROM ({_VENTAS}) x
    JOIN farmacia.sucursal s USING (sucursal_id)
    JOIN farmacia.reporte_epidemiologico r
      ON lower(trim(r.region)) = lower(trim(s.region))
     AND date_trunc('week', r.semana_inicio)::date = x.semana
    WHERE x.semana BETWEEN CAST(:desde AS date) AND CAST(:hasta AS date)
    GROUP BY 1, 2 ORDER BY 1
""",
    "desabasto": _ABASTO,
    "sustitucion": _ABASTO,
    "promocion": f"""
    SELECT w.semana, coalesce(sum(x.unidades), 0) AS unidades,
           coalesce(sum(x.total_q), 0) AS total_q,
           round(avg(x.descuento_medio), 1) AS descuento_medio,
           max(pr.nombre) AS promocion
    FROM ({_SEMANAS}) w
    LEFT JOIN ({_VENTAS}) x ON x.semana = w.semana
    LEFT JOIN farmacia.promocion pr
      ON (pr.producto_id = ANY(:productos) OR lower(pr.categoria) IN (
              SELECT lower(categoria) FROM farmacia.producto
              WHERE producto_id = ANY(:productos)))
     AND pr.fecha_inicio <= w.semana + 6 AND pr.fecha_fin >= w.semana
    GROUP BY 1 ORDER BY 1
""",
    "sucursal": _SUCURSAL,
    "traslado": _SUCURSAL,
}


def evidencia(url, datos, causas, margen=3):
    """Ejecuta el JOIN de cada causa, con unas semanas antes y después."""
    motor = create_engine(
        make_url(url).set(drivername="postgresql+psycopg"),
        connect_args={"connect_timeout": 8},
    )
    cerradas = {s for c in causas if c.tipo == "sucursal" for s in c.sucursales}
    resultados = []
    try:
        with motor.connect() as db, db.begin():
            db.exec_driver_sql("SET TRANSACTION READ ONLY")
            for causa in causas:
                ini = max(0, causa.semanas[0] - margen)
                fin = min(len(datos.semanas) - 1, causa.semanas[-1] + margen)
                productos = [int(p) for p in causa.productos]
                pedidos = productos
                if causa.tipo == "sustitucion":  # los pedidos son de la marca
                    pedidos = [
                        int(p)
                        for c in causas
                        if c.tipo == "desabasto" and c.semanas == causa.semanas
                        for p in c.productos
                    ]
                evento_en = (
                    cerradas if causa.tipo == "traslado" else causa.sucursales
                )
                parametros = {
                    "productos": productos,
                    "pedidos_de": pedidos,
                    "sucursales": [int(s) for s in causa.sucursales],
                    "evento_en": [int(s) for s in evento_en],
                    "desde": datos.semanas[ini].date(),
                    "hasta": datos.semanas[fin].date(),
                }
                tabla = pd.read_sql_query(text(CONSULTAS[causa.tipo]), db, params=parametros)
                resultados.append((causa, parametros, tabla))
    finally:
        motor.dispose()
    return resultados


# ---------------------------------------------------------------- detección


def detectar(y, ventana=8, z_fuerte=3.0, z_suave=2.0, cambio=0.4, minimo=10, tope=12):
    """Cambio frente a la media móvil de las últimas 8 semanas normales.

    Una semana es candidata si se aleja de la media de referencia al menos
    ``cambio`` (40 %) y ``z_suave`` desviaciones (con piso de Poisson). Hay
    quiebre si supera ``z_fuerte`` o hay dos candidatas seguidas del mismo
    signo, y el efecto total llega a ``minimo`` unidades. Solo las semanas
    sobre ``z_fuerte`` salen de la referencia, para no sesgarla.
    """
    y = np.asarray(y, dtype=float)
    z, base = np.zeros(len(y)), np.full(len(y), np.nan)
    normales, seguidas = [], 0
    for t, valor in enumerate(y):
        ref = y[normales[-ventana:]]
        if len(ref) >= ventana:
            media = ref.mean()
            varianza = max(media, ref.var(ddof=1), 1.0)
            base[t] = media
            if abs(valor - media) >= cambio * media:
                z[t] = (valor - media) / np.sqrt(varianza * (1 + 1 / len(ref)))
        if abs(z[t]) >= z_fuerte and seguidas < tope:
            seguidas += 1
        else:  # semana normal, o el cambio ya es el nuevo nivel
            normales.append(t)
            seguidas = 0
    marcas = []
    for signo in (1, -1):
        for tramo in _tramos(np.flatnonzero(signo * z >= z_suave)):
            intenso = len(tramo) >= 2 or signo * z[tramo].max() >= z_fuerte
            if intenso and abs(np.nansum(y[tramo] - base[tramo])) >= minimo:
                marcas.append((tramo, signo))
    # Rachas en cero (desabasto, cierre): aunque la serie sea ruidosa, varias
    # semanas sin ninguna venta donde se esperaban ``minimo`` unidades.
    for tramo in _tramos(np.flatnonzero(y == 0), hueco=0):
        previas = y[max(0, tramo[0] - ventana) : tramo[0]]
        if len(tramo) < 2 or len(previas) < ventana:
            continue
        if previas.mean() * len(tramo) < minimo:
            continue
        base[tramo] = previas.mean()
        marcas = [m for m in marcas if not (m[1] < 0 and set(m[0]) & set(tramo))]
        marcas.append((tramo, -1))
    return marcas, base


def series_a_revisar(datos):
    sucursal = datos.sucursal
    todas, productos = set(sucursal.index), set(datos.producto.index)
    for s in sucursal.index:
        yield "sucursal", sucursal.loc[s, "nombre"], productos, {s}
    for p in datos.producto.index:
        yield "producto", datos.producto.loc[p, "nombre"], {p}, todas
    for region, grupo in sucursal.groupby("region"):
        for categoria, prods in datos.producto.groupby("categoria").groups.items():
            yield "categoria y region", f"{categoria} en {region}", set(prods), set(grupo.index)


def detectar_quiebres(datos, causas):
    """Quiebres detectados en las series, cruzados con las causas de las tablas."""
    filas = []
    for nivel, nombre, productos, sucursales in series_a_revisar(datos):
        y = _serie(datos.unidades, productos, sucursales)
        dinero = _serie(datos.dinero, productos, sucursales)
        marcas, base = detectar(y)
        precio = dinero.sum() / max(y.sum(), 1)
        for tramo, signo in marcas:
            amplio = set(range(tramo[0] - 1, tramo[-1] + 2))
            explicacion = [
                n
                for n, c in enumerate(causas)
                if amplio & set(c.semanas)
                and c.productos & productos
                and c.sucursales & sucursales
            ]
            efecto = float(np.nansum(y[tramo] - base[tramo]))
            filas.append(
                {
                    "nivel": nivel,
                    "serie": nombre,
                    "inicio": datos.semanas[tramo[0]].date(),
                    "fin": (datos.semanas[tramo[-1]] + pd.Timedelta(days=6)).date(),
                    "sentido": "sube" if signo > 0 else "cae",
                    "efecto_unidades": round(efecto, 1),
                    "efecto_Q": round(efecto * precio, 2),
                    "causas": explicacion,
                    "explicacion": " | ".join(causas[n].detalle for n in explicacion)
                    or "Sin causa registrada en las tablas",
                }
            )
    columnas = [
        "nivel", "serie", "inicio", "fin", "sentido",
        "efecto_unidades", "efecto_Q", "causas", "explicacion",
    ]
    return pd.DataFrame(filas, columns=columnas)


# ---------------------------------------------------------------- variables

CATEGORICAS = ["producto", "sucursal"]


def variables(datos):
    """Una fila por (producto, sucursal, semana de origen, horizonte).

    Del pasado solo se usa lo conocido en la semana de origen; del futuro,
    calendario, promociones y eventos ya programados.
    """
    cols = list(datos.unidades.columns)
    u = datos.unidades.to_numpy()
    n_semanas, n_series = len(datos.semanas), len(cols)
    total = n_semanas + HORIZONTE
    calendario = pd.date_range(datos.semanas[0], periods=total, freq="7D")

    abierta = np.ones((total, n_series))
    promo = np.zeros((total, n_series))
    ev = datos.tablas["evento_sucursal"]
    for e in ev.to_dict("records"):
        inicio, fin = _fecha(e["fecha_inicio"]), _fecha(e["fecha_fin"])
        texto = _clave(f"{e['tipo']} {e.get('descripcion') or ''}")
        if not any(p in texto for p in ("cerrad", "cierre", "remodel")):
            continue
        for t, lunes in enumerate(calendario):
            fin_real = lunes + pd.Timedelta(days=6) if pd.isna(fin) else fin
            dias = (min(fin_real, lunes + pd.Timedelta(days=6)) - max(inicio, lunes)).days + 1
            if dias > 0:
                for j, (_, s) in enumerate(cols):
                    if s == e["sucursal_id"]:
                        abierta[t, j] = min(abierta[t, j], 1 - min(dias, 7) / 7)
    for p in datos.tablas["promocion"].to_dict("records"):
        inicio, fin = _fecha(p["fecha_inicio"]), _fecha(p["fecha_fin"])
        for j, (prod, s) in enumerate(cols):
            if pd.notna(p["sucursal_id"]) and p["sucursal_id"] != s:
                continue
            if pd.notna(p["producto_id"]):
                aplica = p["producto_id"] == prod
            else:
                aplica = _clave(p["categoria"]) == _clave(datos.producto.loc[prod, "categoria"])
            if aplica:
                activa = (calendario <= fin) & (calendario + pd.Timedelta(days=6) >= inicio)
                promo[activa, j] = np.maximum(promo[activa, j], float(p["descuento_pct"]))

    # Disponibilidad: hubo un pedido fallido reciente y aún no llega otro.
    propio, marca = np.zeros((n_semanas, n_series)), np.zeros((n_semanas, n_series))
    principios = datos.producto["principio_activo"].map(_clave)
    for prod, inicio, fin in fallos_de_abastecimiento(datos):
        if prod not in principios.index:
            continue
        for t, lunes in enumerate(datos.semanas):
            if inicio <= lunes + pd.Timedelta(days=6) and fin >= lunes:
                for j, (p, _) in enumerate(cols):
                    if p == prod:
                        propio[t, j] = 1
                    elif (
                        principios[p] == principios[prod]
                        and datos.producto.loc[prod, "tipo_lab"] == "marca"
                    ):
                        marca[t, j] = 1

    casos = np.zeros((n_semanas, n_series))
    ira = datos.tablas["reporte_epidemiologico"]
    if not ira.empty:
        tabla = ira.assign(
            semana_inicio=_fecha(ira["semana_inicio"]), region=ira["region"].map(_clave)
        ).pivot_table(index="semana_inicio", columns="region", values="casos_ira")
        tabla = tabla.reindex(datos.semanas, method="ffill").bfill()
        for j, (_, s) in enumerate(cols):
            region = _clave(datos.sucursal.loc[s, "region"])
            if region in tabla:
                casos[:, j] = tabla[region].fillna(0).to_numpy()

    du = pd.DataFrame(u)
    medias = {k: du.rolling(k, min_periods=1).mean().to_numpy() for k in (2, 4, 8)}
    mediana_8 = du.rolling(8, min_periods=1).median().to_numpy()
    por_producto = du.T.groupby(np.array([c[0] for c in cols])).transform("sum").T
    producto_4 = por_producto.rolling(4, min_periods=1).mean().to_numpy()

    filas = []
    series = np.arange(n_series)
    for origen in range(8, n_semanas):
        for h in range(1, HORIZONTE + 1):
            objetivo = origen + h
            semana = calendario[objetivo].isocalendar().week
            bloque = {
                "origen": origen,
                "h": h,
                "producto": [c[0] for c in cols],
                "sucursal": [c[1] for c in cols],
                "serie": series,
                "lag_1": u[origen],
                "lag_2": u[origen - 1],
                "lag_4": u[origen - 3],
                "media_2": medias[2][origen],
                "media_4": medias[4][origen],
                "media_8": medias[8][origen],
                "mediana_8": mediana_8[origen],
                "tendencia_4_8": medias[4][origen] - medias[8][origen],
                "producto_media_4": producto_4[origen] / len(datos.sucursal),
                "semana_sen": np.sin(2 * np.pi * semana / 52),
                "semana_cos": np.cos(2 * np.pi * semana / 52),
                "promo": (promo[objetivo] > 0).astype(float),
                "descuento": promo[objetivo],
                "abierta": abierta[objetivo],
                "abierta_origen": abierta[origen],
                "casos_ira": casos[origen],
                "cambio_ira": casos[origen] - casos[origen - 4],
                "sin_surtido": propio[origen],
                "marca_sin_surtido": marca[origen],
                "y": u[objetivo] if objetivo < n_semanas else np.nan,
            }
            filas.append(pd.DataFrame(bloque))
    return pd.concat(filas, ignore_index=True)


# --------------------------------------------------------------- pronóstico

NO_SON_VARIABLES = ("origen", "serie", "y")


def _lineal(estimador, columnas):
    numericas = [c for c in columnas if c not in CATEGORICAS]
    return make_pipeline(
        ColumnTransformer(
            [
                ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAS),
                ("num", StandardScaler(), numericas),
            ]
        ),
        estimador,
    )


MODELOS = {
    "ridge": lambda cols: _lineal(Ridge(alpha=10.0), cols),
    "poisson": lambda cols: _lineal(PoissonRegressor(alpha=0.1, max_iter=1000), cols),
    "bosque_aleatorio": lambda cols: RandomForestRegressor(
        n_estimators=100,
        min_samples_leaf=20,
        max_features=0.6,
        n_jobs=-1,
        random_state=SEMILLA,
    ),
    "gradient_boosting": lambda cols: HistGradientBoostingRegressor(
        loss="poisson",
        learning_rate=0.03,
        max_iter=200,
        max_leaf_nodes=15,
        min_samples_leaf=50,
        random_state=SEMILLA,
    ),
}
BASES = {"ingenua_semana_anterior": "lag_1", "ingenua_media_movil_4": "media_4"}


def columnas_de(tabla):
    return [c for c in tabla.columns if c not in NO_SON_VARIABLES]


def _entrenar(nombre, tabla, hasta):
    """Entrena solo con objetivos que ya se conocían en la semana ``hasta``."""
    cols = columnas_de(tabla)
    pasado = tabla[(tabla["origen"] + tabla["h"] <= hasta) & tabla["y"].notna()]
    return MODELOS[nombre](cols).fit(pasado[cols], pasado["y"])


def validar(tabla, n_semanas, pliegues=3, modelos=None):
    """Validación temporal con origen móvil sobre las últimas semanas.

    Devuelve las métricas, las predicciones y el último modelo de cada tipo.
    """
    cols = columnas_de(tabla)
    modelos = modelos or list(MODELOS)
    partes, ultimos = [], {}
    for k in range(pliegues, 0, -1):
        origen = n_semanas - 1 - k * HORIZONTE
        prueba = tabla[tabla["origen"] == origen]
        pred = prueba[["serie", "origen", "h", "y"]].copy()
        for nombre, columna in BASES.items():
            pred[nombre] = prueba[columna]
        for nombre in modelos:
            ultimos[nombre] = _entrenar(nombre, tabla, origen)
            pred[nombre] = np.clip(ultimos[nombre].predict(prueba[cols]), 0, None)
        partes.append(pred)
    pred = pd.concat(partes, ignore_index=True)
    mejor_base = min((pred["y"] - pred[b]).abs().mean() for b in BASES)
    filas = []
    for nombre in [*BASES, *modelos]:
        error = pred["y"] - pred[nombre]
        filas.append(
            {
                "modelo": nombre,
                "MAE": error.abs().mean(),
                "RMSE": np.sqrt((error**2).mean()),
                "mejora_MAE_vs_semana_anterior_%": 100
                * (1 - error.abs().mean() / (pred["y"] - pred["ingenua_semana_anterior"]).abs().mean()),
                "mejora_MAE_vs_mejor_base_%": 100 * (1 - error.abs().mean() / mejor_base),
            }
        )
    metricas = pd.DataFrame(filas).set_index("modelo").round(3)
    return metricas, pred, ultimos


def importancia(modelo, tabla, n_semanas):
    """Variables que más pesan, por permutación sobre el último tramo de prueba."""
    cols = columnas_de(tabla)
    prueba = tabla[tabla["origen"] == n_semanas - 1 - HORIZONTE]
    r = permutation_importance(
        modelo,
        prueba[cols],
        prueba["y"],
        scoring="neg_mean_absolute_error",
        n_repeats=5,
        random_state=SEMILLA,
    )
    return pd.Series(r.importances_mean, index=cols).sort_values(ascending=False)


def pronosticar(nombre, datos, tabla):
    """Pronóstico de las 4 semanas siguientes por producto y sucursal."""
    if nombre not in MODELOS:
        raise ValueError(f"MODELO_REGRESION debe ser uno de: {', '.join(MODELOS)}.")
    ultima = len(datos.semanas) - 1
    modelo = _entrenar(nombre, tabla, ultima)
    futuro = tabla[tabla["origen"] == ultima]
    salida = futuro[["producto", "sucursal", "serie", "h"]].copy()
    salida["semana"] = [datos.semanas[-1] + pd.Timedelta(weeks=int(h)) for h in salida["h"]]
    salida["pronostico"] = np.clip(modelo.predict(futuro[columnas_de(tabla)]), 0, None)
    return salida


# --------------------------------------------------------------- decisiones


def tabla_de_compras(datos, pronostico, predicciones, modelo, z_servicio=1.65):
    """Pedido = demanda de 4 semanas + stock de seguridad - existencias."""
    inv = datos.tablas["inventario"].copy()
    inv["fecha"] = _fecha(inv["fecha"])
    inv = inv[inv["fecha"] <= datos.corte].sort_values("fecha")
    existencias = inv.groupby(["producto_id", "sucursal_id"])["existencias"].last()

    ab = datos.tablas["abastecimiento"]
    espera = (_fecha(ab["fecha_entrega"]) - _fecha(ab["fecha_pedido"])).dt.days
    semanas_espera = max(1.0, float(np.nan_to_num(espera.median(), nan=7.0)) / 7)

    error = predicciones["y"] - predicciones[modelo]
    sigma = np.sqrt((error**2).groupby(predicciones["serie"]).mean())
    tabla = pronostico.groupby(["serie", "producto", "sucursal"], as_index=False)[
        "pronostico"
    ].sum()
    tabla["existencias"] = [
        int(existencias.get((p, s), 0)) for p, s in zip(tabla["producto"], tabla["sucursal"])
    ]
    tabla["stock_seguridad"] = np.ceil(
        z_servicio * tabla["serie"].map(sigma) * np.sqrt(semanas_espera)
    ).astype(int)
    tabla["a_pedir"] = np.ceil(
        (tabla["pronostico"] + tabla["stock_seguridad"] - tabla["existencias"]).clip(lower=0)
    ).astype(int)
    tabla.insert(0, "nombre_sucursal", tabla["sucursal"].map(datos.sucursal["nombre"]))
    tabla.insert(0, "nombre_producto", tabla["producto"].map(datos.producto["nombre"]))
    tabla["demanda_4_semanas"] = tabla.pop("pronostico").round(1)
    columnas = [
        "nombre_producto", "nombre_sucursal", "demanda_4_semanas",
        "existencias", "stock_seguridad", "a_pedir", "producto", "sucursal",
    ]
    return tabla[columnas].sort_values("a_pedir", ascending=False, ignore_index=True)


def decisiones(datos, compras, efectos, causas):
    """Decisiones de precio y promoción, cada una con la cifra que la sustenta."""
    ficha = datos.producto
    reciente = datos.unidades.iloc[-2 * HORIZONTE:].sum().groupby(level=0).sum() / 2
    total = compras.groupby("producto")[["demanda_4_semanas", "existencias"]].sum()
    total["cambio"] = total["demanda_4_semanas"] / reciente.reindex(total.index).clip(lower=1) - 1
    total["cobertura"] = total["existencias"] / (total["demanda_4_semanas"] / HORIZONTE).clip(lower=0.25)
    total["margen"] = 1 - ficha["costo"] / ficha["precio_venta"]
    salida = []

    def agregar(decision, producto, motivo):
        salida.append(
            {"decision": decision, "producto": ficha.loc[producto, "nombre"], "justificacion": motivo}
        )

    sube = total["cambio"].idxmax()
    agregar(
        "No aplicar descuentos y asegurar el surtido",
        sube,
        f"La demanda pronosticada es {total.loc[sube, 'demanda_4_semanas']:.0f} unidades frente a "
        f"{reciente.get(sube, 0):.0f} por cada 4 semanas en las últimas 8 ({total.loc[sube, 'cambio']:+.0%}).",
    )
    sobra = total.drop(index=sube)["cobertura"].idxmax()
    agregar(
        "Promocionar para rotar inventario y no reponer",
        sobra,
        f"Hay {total.loc[sobra, 'existencias']:.0f} unidades, unas {total.loc[sobra, 'cobertura']:.0f} "
        f"semanas de venta, con margen de {total.loc[sobra, 'margen']:.0%}.",
    )
    for producto, _, fin in fallos_de_abastecimiento(datos):
        if producto not in ficha.index:
            continue
        iguales = ficha["principio_activo"].map(_clave) == _clave(ficha.loc[producto, "principio_activo"])
        for sustituto in ficha[iguales].index.drop(producto):
            vigente = fin >= datos.semanas[-1]
            agregar(
                "Reforzar el sustituto mientras dura el desabasto" if vigente
                else "Mantener stock de respaldo del sustituto",
                sustituto,
                f"{ficha.loc[producto, 'nombre']} "
                + ("sigue sin surtido." if vigente else f"estuvo sin surtido hasta {fin.date()}."),
            )
    if not efectos.empty:
        for fila in efectos[efectos["tipo"] == "promocion"].to_dict("records"):
            causa = causas[fila["causa_id"]]
            producto = min(causa.productos)
            conviene = fila["efecto_Q"] > 0 and fila["significativo"]
            agregar(
                "Repetir la promoción en temporada baja" if conviene else "No repetir el descuento",
                producto,
                f"{fila['causa']}: {fila['efecto_unidades']:+.0f} unidades y "
                f"Q{fila['efecto_Q']:+.2f} frente a las semanas normales.",
            )
    margen = total.drop(index=[sube, sobra])
    if len(salida) < 3 and not margen.empty:
        mejor = margen["margen"].idxmax()
        agregar(
            "Impulsar sin descuento (paquete o exhibición)",
            mejor,
            f"Es el de mayor margen ({margen.loc[mejor, 'margen']:.0%}) entre los restantes.",
        )
    return pd.DataFrame(salida)
