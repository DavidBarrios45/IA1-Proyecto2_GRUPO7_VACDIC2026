from copy import deepcopy

import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from analitica.limpieza.src.limpieza import limpiar_tablas


@pytest.fixture
def tablas():
    return {
        nombre: pd.DataFrame(filas)
        for nombre, filas in {
            "cliente": [
                {
                    "cliente_id": 101,
                    "nombre": "Persona",
                    "fecha_registro": "2028-01-01",
                    "fecha_nacimiento": "2000-02-29",
                    "afiliado_lealtad": True,
                    "correo": None,
                }
            ],
            "sucursal": [
                {
                    "sucursal_id": 25,
                    "nombre": "Norte",
                    "region": "Región",
                    "estado": "abierta",
                    "fecha_apertura": "2020-01-01",
                }
            ],
            "producto": [
                {
                    "producto_id": 90,
                    "nombre": "Crème",
                    "laboratorio": "Ejemplo",
                    "principio_activo": "x",
                    "presentacion": "30 g",
                    "categoria": "cat",
                    "precio_venta": 36,
                    "costo": 12,
                    "requiere_receta": False,
                }
            ],
            "venta": [
                {
                    "venta_id": 313,
                    "fecha": "2028-05-20 12:45:00",
                    "cliente_id": 101,
                    "sucursal_id": 25,
                    "total": 32.4,
                }
            ],
            "detalle_venta": [
                {
                    "detalle_id": 520,
                    "venta_id": 313,
                    "producto_id": 90,
                    "cantidad": 1,
                    "precio_unitario": 36,
                    "descuento": 10,
                }
            ],
        }.items()
    }


def agregar(tablas, clave, **campos):
    tabla = tablas[clave]
    fila = {**tabla.iloc[0].to_dict(), **campos}
    tablas[clave] = pd.concat([tabla, pd.DataFrame([fila])], ignore_index=True)


def test_datos_limpios_preservan_valores_y_son_idempotentes(tablas):
    inicial = deepcopy(tablas)
    limpio, reporte = limpiar_tablas(tablas)
    otra_vez, _ = limpiar_tablas(limpio)
    for tabla in tablas:
        assert_frame_equal(tablas[tabla], inicial[tabla])
        assert_frame_equal(limpio[tabla], otra_vez[tabla])
        assert len(limpio[tabla]) == len(tablas[tabla])
        assert not reporte["descartes"][tabla]
    assert limpio["producto"].iloc[0]["nombre"] == "Crème"
    assert limpio["venta"].iloc[0]["total"] == pytest.approx(32.4)
    assert pd.isna(limpio["cliente"].iloc[0]["correo"])


def test_nulos_importe_recuperable_y_venta_sin_sucursal(tablas):
    tablas["venta"].loc[0, ["cliente_id", "total"]] = None
    agregar(tablas, "venta", venta_id=314, sucursal_id=None)
    agregar(tablas, "venta", venta_id=315, total=None)
    limpio, reporte = limpiar_tablas(tablas)
    assert limpio["venta"]["venta_id"].tolist() == [313]
    assert limpio["venta"].iloc[0]["total"] == pytest.approx(32.4)
    assert limpio["venta"]["cliente_id"].isna().all()
    assert reporte["cambios"]["venta"]["totales_reconstruidos"] == 1
    assert [fila["clave"] for fila in reporte["descartes"]["venta"]] == ["314", "315"]


def test_duplicados_exactos_logicos_y_canasta_anonima(tablas):
    agregar(tablas, "cliente", nombre="PERSONA", correo="p@example.invalid")
    agregar(tablas, "venta")
    agregar(tablas, "venta", venta_id=314, fecha="20/05/2028 12:45")
    agregar(tablas, "detalle_venta", detalle_id=521, venta_id=314)
    for venta in (315, 316):
        agregar(tablas, "venta", venta_id=venta, cliente_id=None)
        agregar(tablas, "detalle_venta", detalle_id=venta + 300, venta_id=venta)
    limpio, reporte = limpiar_tablas(tablas)
    assert limpio["venta"]["venta_id"].tolist() == [313, 315, 316]
    assert limpio["cliente"].iloc[0]["correo"] == "p@example.invalid"
    assert reporte["cambios"]["venta"]["duplicados_exactos"] == 1
    assert reporte["cambios"]["venta"]["duplicados_logicos"] == 1
    assert reporte["cambios"]["cliente"]["duplicados_logicos"] == 1


def test_fechas_con_siglo_formatos_e_imposibles(tablas):
    tablas["cliente"].loc[0, "fecha_nacimiento"] = "29-02-00"
    tablas["venta"].loc[0, "fecha"] = "20/05/2028 12:45"
    agregar(tablas, "venta", venta_id=314, fecha="31/02/2028 12:45")
    agregar(tablas, "detalle_venta", detalle_id=521, venta_id=314)
    limpio, reporte = limpiar_tablas(tablas)
    assert limpio["cliente"].iloc[0]["fecha_nacimiento"] == pd.Timestamp("2000-02-29")
    assert limpio["venta"]["fecha"].tolist() == [pd.Timestamp("2028-05-20 12:45")]
    assert limpio["detalle_venta"]["venta_id"].tolist() == [313]
    assert reporte["cambios"]["venta"]["fecha_invalidas"] == 1


def test_atipicos_invalidos_y_validos_y_precio_reconstruido(tablas):
    tablas["producto"].loc[0, "precio_venta"] = 0
    for venta in range(301, 310):
        agregar(
            tablas,
            "venta",
            venta_id=venta,
            total=36.0,
            fecha=f"2028-05-{venta - 300:02d} 12:45:00",
        )
        agregar(
            tablas,
            "detalle_venta",
            detalle_id=venta + 300,
            venta_id=venta,
            cantidad=1 if venta % 2 else 2,
            descuento=0,
            precio_unitario=36,
        )
    for venta, cantidad, descuento, precio, total in (
        (314, 350, 0, 36, 12600.0),  # venta mayorista consistente: se conserva
        (315, -1, 0, 36, 32.4),  # cantidad negativa: se excluye
        (316, 1, 110, 36, 32.4),  # descuento > 100: se excluye
        (317, 1, 0, 0, 32.4),  # precio unitario 0: se excluye
        (318, 500, 0, 36, 36.0),  # cantidad atípica incompatible con total: se excluye
    ):
        agregar(tablas, "venta", venta_id=venta, total=total)
        agregar(
            tablas,
            "detalle_venta",
            detalle_id=venta + 300,
            venta_id=venta,
            cantidad=cantidad,
            descuento=descuento,
            precio_unitario=precio,
        )
    limpio, reporte = limpiar_tablas(tablas)
    assert 350 in limpio["detalle_venta"]["cantidad"].tolist()
    assert 500 not in limpio["detalle_venta"]["cantidad"].tolist()
    assert limpio["producto"]["precio_venta"].tolist() == [36]
    assert reporte["cambios"]["producto"]["precios_reconstruidos"] == 1
    assert reporte["cambios"]["detalle_venta"]["atipico_inconsistente_con_total"] == 1
    assert len(reporte["descartes"]["detalle_venta"]) == 4


def test_aliases_sin_mezclar_distintas_presentaciones(tablas):
    agregar(
        tablas, "producto", producto_id=91, laboratorio="EJEMPLO S.A.", nombre="CREME"
    )
    agregar(tablas, "producto", producto_id=92, nombre="CREME", presentacion="60 g")
    limpio, reporte = limpiar_tablas(tablas)
    assert limpio["producto"]["laboratorio"].tolist() == ["Ejemplo"] * 3
    assert limpio["producto"]["nombre"].tolist() == ["Crème", "Crème", "CREME"]
    assert reporte["cambios"]["producto"]["nombre_unificados"] == 1


def test_fecha_de_nacimiento_opcional_en_entrada(tablas):
    tablas["cliente"] = tablas["cliente"].drop(columns="fecha_nacimiento")
    limpio, _ = limpiar_tablas(tablas)
    assert limpio["cliente"]["cliente_id"].tolist() == [101]
    assert "fecha_nacimiento" not in limpio["cliente"]


def test_error_claro_si_falta_una_tabla(tablas):
    del tablas["sucursal"]
    with pytest.raises(ValueError, match="Falta la tabla sucursal"):
        limpiar_tablas(tablas)
