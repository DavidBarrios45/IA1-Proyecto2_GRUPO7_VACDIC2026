"""Pruebas de M10 con datos inventados en memoria (sin base de datos)."""

import numpy as np
import pandas as pd

from analitica.quiebres.src import quiebres as q


def tablas_de_prueba(semanas=40):
    rng = np.random.default_rng(1)
    inicio = pd.Timestamp("2024-01-01")  # lunes
    ventas, detalles, vid = [], [], 0
    for w in range(semanas):
        lunes = inicio + pd.Timedelta(weeks=w)
        for suc in (1, 2):
            for prod in (1, 2):
                base = 20
                if suc == 2 and 20 <= w < 23:
                    base = 0  # cierre de la sucursal 2
                if prod == 1 and 30 <= w < 34:
                    base = 0  # desabasto de la marca
                if prod == 2 and 30 <= w < 34 and base:
                    base = 40
                cantidad = int(rng.poisson(base))
                if cantidad == 0:
                    continue
                vid += 1
                ventas.append((vid, lunes + pd.Timedelta(days=2), suc))
                detalles.append((vid, prod, cantidad, 10.0, 0.0))
    dia = lambda w: inicio + pd.Timedelta(weeks=w)
    return {
        "venta": pd.DataFrame(ventas, columns=["venta_id", "fecha", "sucursal_id"]),
        "detalle_venta": pd.DataFrame(
            detalles,
            columns=["venta_id", "producto_id", "cantidad", "precio_unitario", "descuento"],
        ),
        "producto": pd.DataFrame(
            {
                "producto_id": [1, 2],
                "nombre": ["Marca", "Genérico"],
                "principio_activo": ["X", "x"],
                "laboratorio_id": [1, 2],
                "categoria": ["a", "a"],
                "precio_venta": [10, 10],
                "costo": [4, 5],
            }
        ),
        "sucursal": pd.DataFrame(
            {"sucursal_id": [1, 2], "nombre": ["Uno", "Dos"], "region": ["R", "R"]}
        ),
        "laboratorio": pd.DataFrame(
            {"laboratorio_id": [1, 2], "nombre": ["L1", "L2"], "tipo": ["marca", "generico"]}
        ),
        "inventario": pd.DataFrame(
            {
                "producto_id": [1, 2],
                "sucursal_id": [1, 1],
                "fecha": [dia(semanas - 1)] * 2,
                "existencias": [500, 0],
            }
        ),
        "abastecimiento": pd.DataFrame(
            {
                "producto_id": [1, 1, 1],
                "fecha_pedido": [dia(26), dia(30), dia(34)],
                "fecha_entrega": [dia(26), pd.NaT, dia(34)],
                "cantidad_pedida": [80, 80, 80],
                "cantidad_entregada": [80, 0, 80],
            }
        ),
        "promocion": pd.DataFrame(
            columns=["nombre", "producto_id", "categoria", "sucursal_id",
                     "fecha_inicio", "fecha_fin", "descuento_pct"]
        ),
        "evento_sucursal": pd.DataFrame(
            {
                "sucursal_id": [2],
                "tipo": ["remodelacion"],
                "fecha_inicio": [dia(20)],
                "fecha_fin": [dia(23) - pd.Timedelta(days=1)],
                "descripcion": ["sucursal cerrada"],
            }
        ),
        "reporte_epidemiologico": pd.DataFrame(
            columns=["region", "semana_inicio", "casos_ira"]
        ),
    }


def test_detectar_marca_caida_y_no_marca_una_serie_estable():
    estable, _ = q.detectar([20, 21, 19, 20, 22, 20, 18, 21, 20, 19, 22, 18])
    caida, _ = q.detectar([20, 21, 19, 20, 22, 20, 18, 21, 0, 0, 0, 20])
    assert estable == []
    ruidosa, _ = q.detectar([9, 1, 8, 17, 2, 9, 3, 7, 0, 0, 0, 6])
    assert ([8, 9, 10], -1) in ruidosa
    assert caida == [([8, 9, 10], -1)]


def test_quiebres_se_explican_con_las_tablas():
    datos = q.preparar(tablas_de_prueba())
    causas = q.causas_registradas(datos)
    assert {c.tipo for c in causas} == {"desabasto", "sustitucion", "sucursal", "traslado"}
    efectos = q.medir_efectos(datos, causas).set_index("tipo")
    assert efectos.loc["sucursal", "efecto_unidades"] < -80
    assert efectos.loc["desabasto", "efecto_Q"] < -800
    assert efectos.loc["sustitucion", "efecto_unidades"] > 80
    quiebres = q.detectar_quiebres(datos, causas)
    fila = quiebres[(quiebres["nivel"] == "producto") & (quiebres["serie"] == "Marca")]
    assert "Sin surtido" in fila["explicacion"].str.cat()


def test_las_variables_no_miran_el_futuro():
    tablas = tablas_de_prueba()
    antes = q.variables(q.preparar(tablas))
    cambiadas = dict(tablas)
    venta = tablas["venta"]
    futuras = set(venta[venta["fecha"] >= pd.Timestamp("2024-01-01") + pd.Timedelta(weeks=30)]["venta_id"])
    detalle = tablas["detalle_venta"].copy()
    detalle.loc[detalle["venta_id"].isin(futuras), "cantidad"] = 999
    cambiadas["detalle_venta"] = detalle
    despues = q.variables(q.preparar(cambiadas))
    cols = q.columnas_de(antes)
    pd.testing.assert_frame_equal(
        antes.loc[antes["origen"] < 29, cols], despues.loc[despues["origen"] < 29, cols]
    )


def test_pronostico_compras_y_decisiones():
    datos = q.preparar(tablas_de_prueba())
    tabla = q.variables(datos)
    metricas, predicciones, _ = q.validar(tabla, len(datos.semanas), modelos=["ridge"])
    assert {"ingenua_semana_anterior", "ingenua_media_movil_4", "ridge"} == set(metricas.index)
    pronostico = q.pronosticar("ridge", datos, tabla)
    assert len(pronostico) == 4 * 4 and (pronostico["pronostico"] >= 0).all()
    compras = q.tabla_de_compras(datos, pronostico, predicciones, "ridge")
    esperado = np.ceil(
        (compras["demanda_4_semanas"] + compras["stock_seguridad"] - compras["existencias"]).clip(lower=0)
    )
    assert (abs(compras["a_pedir"] - esperado) <= 1).all()
    causas = q.causas_registradas(datos)
    assert len(q.decisiones(datos, compras, q.medir_efectos(datos, causas), causas)) >= 3
