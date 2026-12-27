"""Limpieza reproducible de las tablas compartidas por los modelos de Robotín."""

import argparse
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd

CLAVES = {
    "cliente": "cliente_id",
    "sucursal": "sucursal_id",
    "producto": "producto_id",
    "venta": "venta_id",
    "detalle_venta": "detalle_id",
}
REQUERIDAS = {
    "cliente": ("nombre", "fecha_registro", "afiliado_lealtad"),
    "sucursal": ("nombre", "fecha_apertura", "region", "estado"),
    "producto": (
        "nombre",
        "laboratorio",
        "principio_activo",
        "presentacion",
        "categoria",
        "precio_venta",
        "costo",
        "requiere_receta",
    ),
    "venta": ("fecha", "sucursal_id", "cliente_id", "total"),
    "detalle_venta": (
        "venta_id",
        "producto_id",
        "cantidad",
        "precio_unitario",
        "descuento",
    ),
}
FORMATOS_FECHA = (
    (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d"),
    (r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(\.\d{1,9})?", "ISO8601"),
    (r"\d{2}/\d{2}/\d{4}", "%d/%m/%Y"),
    (r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}", "%d/%m/%Y %H:%M"),
    (r"\d{2}-\d{2}-\d{2}", "%d-%m-%y"),
)
BOOLEANOS = {
    "sí": True,
    "si": True,
    "true": True,
    "1": True,
    "no": False,
    "false": False,
    "0": False,
}
SUFIJO_SOCIEDAD = re.compile(r"\s+(?:s\.?\s*a\.?|inc\.?|ltd\.?|llc)$")


def _texto_clave(valor: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", valor.casefold())
    return " ".join(
        "".join(c for c in descompuesto if not unicodedata.combining(c)).split()
    )


class Calidad:
    def __init__(self, entrada):
        self.antes = self.perfil(entrada)
        self.cambios = {tabla: Counter() for tabla in entrada}
        self.descartes = {tabla: [] for tabla in entrada}

    @staticmethod
    def perfil(tablas):
        return {
            nombre: {
                "filas": len(tabla),
                "nulos": tabla.isna().sum().astype(int).to_dict(),
                "duplicados_exactos": int(tabla.duplicated().sum()),
                "claves_repetidas": int(tabla[CLAVES[nombre]].duplicated().sum()),
            }
            for nombre, tabla in tablas.items()
        }

    def excluir(self, nombre, tabla, mascara, motivo):
        mascara = mascara.fillna(False)
        filas = tabla.loc[mascara, CLAVES[nombre]]
        self.cambios[nombre][motivo] += len(filas)
        self.descartes[nombre].extend(
            {
                "fila_origen": int(indice) + 1,
                "clave": None if pd.isna(valor) else str(valor),
                "motivo": motivo,
            }
            for indice, valor in filas.items()
        )
        return tabla.loc[~mascara].copy()

    def resultado(self, tablas):
        return {
            "antes": self.antes,
            "despues": self.perfil(tablas),
            "cambios": {
                tabla: dict(conteos) for tabla, conteos in self.cambios.items()
            },
            "descartes": self.descartes,
        }


def _enteros(serie):
    numeros = pd.to_numeric(serie, errors="coerce")
    return numeros.where(
        (numeros >= 1) & (numeros < 2**63) & (numeros % 1 == 0)
    ).astype("Int64")


def _fechas(tabla, columna, cambios, referencia=None):
    texto = tabla[columna].astype("string")
    resultado = pd.Series(pd.NaT, index=tabla.index, dtype="datetime64[ns]")
    for patron, formato in FORMATOS_FECHA:
        seleccion = texto.str.fullmatch(patron, na=False)
        fecha = pd.to_datetime(texto[seleccion], format=formato, errors="coerce")
        if formato == "%d-%m-%y" and referencia is not None:
            # Usa el año de registro para resolver el siglo, sin depender del día de ejecución.
            yy = pd.to_numeric(texto[seleccion].str[-2:])
            anio = referencia[seleccion].dt.year
            candidato = (anio // 100) * 100 + yy
            candidato = candidato.where(candidato <= anio, candidato - 100)
            expandida = texto[seleccion].str[:6] + candidato.astype("Int64").astype(
                "string"
            )
            fecha = pd.to_datetime(expandida, format="%d-%m-%Y", errors="coerce")
            mismo_dia_futuro = fecha.gt(referencia[seleccion])
            expandida = texto[seleccion].str[:6] + (candidato - 100).astype(
                "Int64"
            ).astype("string")
            fecha = fecha.where(
                ~mismo_dia_futuro,
                pd.to_datetime(expandida, format="%d-%m-%Y", errors="coerce"),
            )
        resultado.loc[seleccion] = fecha
    iso = texto.str.fullmatch(
        r"\d{4}-\d{2}-\d{2}( \d{2}:\d{2}:\d{2}(\.\d{1,9})?)?", na=False
    )
    cambios[f"{columna}_normalizadas"] = int((resultado.notna() & ~iso).sum())
    cambios[f"{columna}_invalidas"] = int((texto.notna() & resultado.isna()).sum())
    tabla[columna] = resultado


def _unificar(tabla, columna, grupos, cambios):
    datos = tabla[[*grupos, columna]].dropna().copy()
    clave = datos[columna].map(_texto_clave)
    if columna == "laboratorio":
        clave = clave.str.replace(SUFIJO_SOCIEDAD, "", regex=True)
    datos["_clave"] = clave
    columnas = [*grupos, "_clave"]
    conteos = (
        datos.groupby([*columnas, columna], sort=False)
        .size()
        .rename("_n")
        .reset_index()
    )
    conteos["_sin_sufijo"] = ~conteos[columna].str.casefold().str.contains(
        SUFIJO_SOCIEDAD
    )
    conteos["_mixto"] = ~conteos[columna].str.isupper()
    canon = (
        conteos.sort_values(
            ["_sin_sufijo", "_mixto", "_n", columna],
            ascending=[False, False, False, True],
        )
        .drop_duplicates(columnas)
        .set_index(columnas)[columna]
    )
    anterior = tabla.loc[datos.index, columna]
    indice = datos.set_index(columnas).index
    nuevo = canon.reindex(indice).set_axis(datos.index)
    cambios[f"{columna}_unificados"] = int(anterior.ne(nuevo).sum())
    tabla.loc[datos.index, columna] = nuevo


def _duplicados_de_venta(ventas, detalles):
    """Detecta tickets identificados con misma marca temporal y canasta completa."""

    canastas = detalles.sort_values(
        ["venta_id", "producto_id", "cantidad", "precio_unitario", "descuento"]
    ).copy()
    canastas["_linea"] = list(
        zip(
            canastas["producto_id"],
            canastas["cantidad"],
            canastas["precio_unitario"],
            canastas["descuento"],
        )
    )
    firmas = canastas.groupby("venta_id")["_linea"].agg(tuple)
    candidatas = ventas.sort_values("venta_id").assign(
        _firma=ventas["venta_id"].map(firmas)
    )
    columnas = ["cliente_id", "sucursal_id", "fecha", "total", "_firma"]
    candidatas = candidatas.dropna(subset=columnas)
    repetidas = candidatas.index[candidatas.duplicated(subset=columnas)]
    return pd.Series(ventas.index.isin(repetidas), index=ventas.index)


def limpiar_tablas(
    entrada: dict[str, pd.DataFrame],
) -> tuple[dict[str, pd.DataFrame], dict]:
    """Devuelve copias tipadas y un reporte auditable. Conserva columnas adicionales."""

    for nombre, clave in CLAVES.items():
        if nombre not in entrada:
            raise ValueError(f"Falta la tabla {nombre}.")
        faltan = {clave, *REQUERIDAS[nombre]} - set(entrada[nombre])
        if faltan:
            raise ValueError(f"{nombre}: faltan columnas {', '.join(sorted(faltan))}")
    tablas = {
        nombre: entrada[nombre].reset_index(drop=True).copy() for nombre in CLAVES
    }
    calidad = Calidad(tablas)

    for nombre, tabla in tablas.items():
        clave = CLAVES[nombre]
        registrar = calidad.cambios[nombre]
        tabla = calidad.excluir(nombre, tabla, tabla.duplicated(), "duplicados_exactos")
        for columna in tabla.select_dtypes(include=["object", "string"]):
            tabla[columna] = (
                tabla[columna].astype("string").str.strip().replace("", pd.NA)
            )
        for columna in set(tabla) & {*CLAVES.values(), "cantidad"}:
            tabla[columna] = _enteros(tabla[columna])
        tabla = calidad.excluir(nombre, tabla, tabla[clave].isna(), "clave_invalida")
        if nombre == "cliente":
            # Las copias de cliente admiten completar campos vacíos desde la copia más completa.
            orden = (
                tabla.assign(_nulos=tabla.isna().sum(axis=1))
                .sort_values(
                    "_nulos",
                    kind="stable",
                )
                .drop(columns="_nulos")
            )
            elegidas = orden.drop_duplicates(clave).copy()
            fusion = orden.groupby(clave, sort=False).first().reindex(elegidas[clave])
            fusion.index = elegidas.index
            registrar["campos_cliente_completados"] = int(
                (elegidas.drop(columns=clave).isna() & fusion.notna()).sum().sum()
            )
            mascara = ~tabla.index.isin(elegidas.index)
            tabla = calidad.excluir(
                nombre,
                tabla,
                pd.Series(mascara, index=tabla.index),
                "duplicados_logicos",
            )
            tabla = (
                tabla.set_index(clave)
                .combine_first(fusion.set_axis(elegidas[clave], axis=0))
                .reset_index()
            )
            tabla.index = tabla[clave].map(
                pd.Series(elegidas.index, index=elegidas[clave])
            )
        else:
            tabla = calidad.excluir(
                nombre, tabla, tabla[clave].duplicated(keep=False), "clave_en_conflicto"
            )

        for columna in set(tabla) & {"afiliado_lealtad", "requiere_receta"}:
            normal = (
                tabla[columna]
                .astype("string")
                .str.casefold()
                .map(BOOLEANOS)
                .astype("boolean")
            )
            registrar[f"{columna}_normalizados"] = int(
                (
                    normal.notna()
                    & ~tabla[columna].astype("string").isin(["True", "False"])
                ).sum()
            )
            tabla[columna] = normal
        for columna in set(tabla) & {
            "precio_venta",
            "costo",
            "total",
            "precio_unitario",
            "descuento",
        }:
            numeros = pd.to_numeric(tabla[columna], errors="coerce")
            tabla[columna] = numeros.where(numeros.abs().lt(float("inf"))).astype(
                "Float64"
            )
        for columna in (
            "fecha",
            "fecha_registro",
            "fecha_nacimiento",
            "fecha_apertura",
        ):
            if columna in tabla:
                referencia = (
                    tabla["fecha_registro"] if columna == "fecha_nacimiento" else None
                )
                _fechas(tabla, columna, registrar, referencia)
        tablas[nombre] = tabla

    cliente = tablas["cliente"]
    if "fecha_nacimiento" in cliente:
        invalido = cliente["fecha_nacimiento"].gt(cliente["fecha_registro"])
        calidad.cambios["cliente"]["nacimientos_posteriores_al_registro"] = int(
            invalido.sum()
        )
        cliente.loc[invalido, "fecha_nacimiento"] = pd.NaT
    for nombre in ("cliente", "sucursal", "producto", "venta", "detalle_venta"):
        obligatorios = set(REQUERIDAS[nombre]) - {"cliente_id", "total"}
        if nombre == "producto":
            obligatorios.remove("precio_venta")
        tabla = tablas[nombre]
        tablas[nombre] = calidad.excluir(
            nombre,
            tabla,
            tabla[sorted(obligatorios)].isna().any(axis=1),
            "campo_obligatorio_invalido",
        )

    producto = tablas["producto"]
    detalle = tablas["detalle_venta"]
    precios = (
        detalle.loc[
            detalle["precio_unitario"].gt(0)
            & detalle["cantidad"].notna()
            & detalle["venta_id"].isin(tablas["venta"]["venta_id"])
        ]
        .groupby("producto_id")
        .agg(
            precio=("precio_unitario", "first"),
            variantes=("precio_unitario", "nunique"),
            ventas=("venta_id", "nunique"),
        )
    )
    precio_observado = precios.loc[
        precios["variantes"].eq(1) & precios["ventas"].ge(2), "precio"
    ]
    precio_invalido = producto["precio_venta"].isna() | producto["precio_venta"].le(0)
    imputar = precio_invalido & producto["producto_id"].isin(precio_observado.index)
    producto.loc[imputar, "precio_venta"] = producto.loc[imputar, "producto_id"].map(
        precio_observado
    )
    calidad.cambios["producto"]["precios_reconstruidos"] = int(imputar.sum())
    producto = calidad.excluir(
        "producto",
        producto,
        (precio_invalido & ~imputar) | (producto["costo"] <= 0),
        "atipico_fuera_de_regla",
    )
    _unificar(producto, "laboratorio", [], calidad.cambios["producto"])
    _unificar(
        producto,
        "nombre",
        ["principio_activo", "presentacion", "laboratorio"],
        calidad.cambios["producto"],
    )
    tablas["producto"] = producto

    venta = tablas["venta"]
    venta = calidad.excluir(
        "venta",
        venta,
        ~venta["sucursal_id"].isin(tablas["sucursal"]["sucursal_id"]),
        "sucursal_desconocida",
    )
    cliente_ausente = venta["cliente_id"].notna() & ~venta["cliente_id"].isin(
        tablas["cliente"]["cliente_id"]
    )
    calidad.cambios["venta"]["cliente_sin_referencia_conservado_como_anonimo"] = int(
        cliente_ausente.sum()
    )
    venta.loc[cliente_ausente, "cliente_id"] = pd.NA
    detalle = tablas["detalle_venta"]
    bruto_por_venta = entrada["detalle_venta"].drop_duplicates()["venta_id"]
    original = _enteros(bruto_por_venta).value_counts()
    detalle = calidad.excluir(
        "detalle_venta",
        detalle,
        (detalle["precio_unitario"] <= 0) | ~detalle["descuento"].between(0, 100),
        "atipico_fuera_de_regla",
    )
    detalle = calidad.excluir(
        "detalle_venta",
        detalle,
        ~detalle["producto_id"].isin(producto["producto_id"]),
        "producto_descartado_o_desconocido",
    )
    q1_cant, q3_cant = detalle["cantidad"].quantile([0.25, 0.75]).tolist()
    if pd.notna(q3_cant) and q3_cant > q1_cant:
        limite_cant = q3_cant + 3 * (q3_cant - q1_cant)
        total_venta = detalle["venta_id"].map(venta.set_index("venta_id")["total"])
        importe_linea = (
            detalle["cantidad"]
            * detalle["precio_unitario"]
            * (1 - detalle["descuento"] / 100)
        )
        inconsistente = (
            (detalle["cantidad"] > limite_cant)
            & total_venta.notna()
            & (total_venta > 0)
            & (importe_linea > total_venta + 0.01)
        )
        detalle = calidad.excluir(
            "detalle_venta",
            detalle,
            inconsistente,
            "atipico_inconsistente_con_total",
        )
    for columna in ("cantidad", "precio_unitario"):
        q1, q3 = detalle[columna].quantile([0.25, 0.75]).tolist()
        calidad.cambios["detalle_venta"][f"atipicos_{columna}_conservados"] = (
            int((detalle[columna] > q3 + 3 * (q3 - q1)).sum())
            if pd.notna(q3) and q3 > q1
            else 0
        )
    importes = (
        detalle["cantidad"]
        * detalle["precio_unitario"]
        * (1 - detalle["descuento"] / 100)
    ).round(2)
    totales = importes.groupby(detalle["venta_id"]).sum()
    completos = detalle["venta_id"].value_counts().eq(original)
    total_invalido = venta["total"].isna() | (venta["total"] < 0)
    imputables = total_invalido & venta["venta_id"].isin(completos[completos].index)
    venta.loc[imputables, "total"] = venta.loc[imputables, "venta_id"].map(totales)
    calidad.cambios["venta"]["totales_reconstruidos"] = int(imputables.sum())
    venta = calidad.excluir(
        "venta", venta, total_invalido & ~imputables, "total_sin_detalle_completo"
    )
    completas = venta["venta_id"].isin(completos[completos].index)
    logicas = _duplicados_de_venta(venta.loc[completas], detalle).reindex(
        venta.index, fill_value=False
    )
    tablas["venta"] = calidad.excluir("venta", venta, logicas, "duplicados_logicos")
    tablas["detalle_venta"] = calidad.excluir(
        "detalle_venta",
        detalle,
        ~detalle["venta_id"].isin(tablas["venta"]["venta_id"]),
        "venta_descartada_o_desconocida",
    )
    reporte = calidad.resultado(tablas)
    return {
        nombre: tabla.reset_index(drop=True) for nombre, tabla in tablas.items()
    }, reporte


def cargar_csv(origen: Path) -> dict[str, pd.DataFrame]:
    return {
        nombre: pd.read_csv(
            origen / f"{nombre}.csv",
            dtype="string",
            keep_default_na=False,
            na_values=[""],
        )
        for nombre in CLAVES
    }


def guardar(tablas, reporte, destino: Path):
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, tabla in tablas.items():
        tabla.to_csv(destino / f"{nombre}.csv", index=False)
    (destino / "calidad.json").write_text(
        json.dumps(reporte, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origen", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    if args.origen.resolve() == args.destino.resolve():
        parser.error("El destino debe ser distinto del directorio de datos de entrada.")
    tablas, reporte = limpiar_tablas(cargar_csv(args.origen))
    guardar(tablas, reporte, args.destino)


if __name__ == "__main__":
    main()
