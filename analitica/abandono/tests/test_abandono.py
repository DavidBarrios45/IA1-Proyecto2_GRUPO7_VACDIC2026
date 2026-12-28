"""Pruebas automatizadas anti-fuga, validación temporal y exportación ONNX (M11)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd
import pytest

from analitica.abandono.src import abandono as A


def _datos_sinteticos() -> dict[str, pd.DataFrame]:
    """Genera un dataset sintético controlado (14 meses, 60 clientes) con dos perfiles claros."""
    rng = np.random.default_rng(123)
    inicio = pd.Timestamp("2025-05-01")
    fin = pd.Timestamp("2026-07-31")

    sucursal = pd.DataFrame(
        [
            {"sucursal_id": 1, "nombre": "Zona 1", "region": "Metropolitana", "fecha_apertura": "2020-01-01", "estado": "abierta"},
            {"sucursal_id": 2, "nombre": "Zona 10", "region": "Metropolitana", "fecha_apertura": "2021-01-01", "estado": "abierta"},
        ]
    )
    producto = pd.DataFrame(
        [
            {"producto_id": 1, "nombre": "Acetaminofén", "laboratorio": "LabA", "principio_activo": "Paracetamol", "presentacion": "Caja", "categoria": "analgesico", "precio_venta": 20.0, "costo": 10.0, "requiere_receta": False},
            {"producto_id": 2, "nombre": "Vitamina C", "laboratorio": "LabB", "principio_activo": "Ascorbico", "presentacion": "Frasco", "categoria": "vitaminas", "precio_venta": 35.0, "costo": 18.0, "requiere_receta": False},
            {"producto_id": 3, "nombre": "Antigripal", "laboratorio": "LabA", "principio_activo": "Clorfeniramina", "presentacion": "Caja", "categoria": "antigripal", "precio_venta": 45.0, "costo": 22.0, "requiere_receta": False},
        ]
    )

    clientes = []
    ventas = []
    detalles = []
    vid = 1
    did = 1

    for cid in range(1, 61):
        es_inactivo = cid > 36
        reg = inicio + pd.Timedelta(days=int(rng.integers(0, 15)))
        clientes.append(
            {
                "cliente_id": cid,
                "nombre": f"Cliente {cid}",
                "genero": "F" if cid % 2 == 0 else "M",
                "fecha_nacimiento": "1990-01-01",
                "correo": f"c{cid}@ejemplo.test",
                "municipio": "Guatemala",
                "afiliado_lealtad": not es_inactivo,
                "fecha_registro": reg.strftime("%Y-%m-%d"),
            }
        )
        # Los clientes que abandonan dejan de comprar ~70-120 días antes del final;
        # los activos compran cada 10-20 días durante todo el periodo.
        fecha_actual = reg + pd.Timedelta(days=int(rng.integers(1, 10)))
        tope = fin - pd.Timedelta(days=int(rng.integers(85, 160))) if es_inactivo else fin
        while fecha_actual <= tope:
            suc = 1 if cid % 2 == 0 else 2
            pid = int(rng.integers(1, 4))
            cant = int(rng.integers(1, 4))
            precio = float(producto.loc[producto["producto_id"] == pid, "precio_venta"].iloc[0])
            desc = 15.0 if es_inactivo else 5.0
            total = round(cant * precio * (1.0 - desc / 100.0), 2)
            ventas.append(
                {
                    "venta_id": vid,
                    "fecha": fecha_actual.strftime("%Y-%m-%d %H:%M:%S"),
                    "sucursal_id": suc,
                    "cliente_id": cid,
                    "total": total,
                }
            )
            detalles.append(
                {
                    "detalle_id": did,
                    "venta_id": vid,
                    "producto_id": pid,
                    "cantidad": cant,
                    "precio_unitario": precio,
                    "descuento": desc,
                }
            )
            vid += 1
            did += 1
            paso = int(rng.integers(10, 22)) if not es_inactivo else int(rng.integers(25, 45))
            fecha_actual += pd.Timedelta(days=paso)

    # Cliente registrado DESPUÉS de la fecha de corte (no debe entrar a cohortes anteriores)
    clientes.append(
        {
            "cliente_id": 999,
            "nombre": "Cliente Futuro",
            "genero": "M",
            "fecha_nacimiento": "1995-05-05",
            "correo": "futuro@ejemplo.test",
            "municipio": "Guatemala",
            "afiliado_lealtad": True,
            "fecha_registro": "2026-06-15",
        }
    )
    ventas.append(
        {
            "venta_id": vid,
            "fecha": "2026-06-20 10:00:00",
            "sucursal_id": 1,
            "cliente_id": 999,
            "total": 40.0,
        }
    )
    detalles.append(
        {
            "detalle_id": did,
            "venta_id": vid,
            "producto_id": 1,
            "cantidad": 2,
            "precio_unitario": 20.0,
            "descuento": 0.0,
        }
    )

    tablas = {
        "cliente": pd.DataFrame(clientes),
        "sucursal": sucursal,
        "producto": producto,
        "venta": pd.DataFrame(ventas),
        "detalle_venta": pd.DataFrame(detalles),
    }
    tablas["venta"]["fecha"] = pd.to_datetime(tablas["venta"]["fecha"])
    tablas["cliente"]["fecha_registro"] = pd.to_datetime(tablas["cliente"]["fecha_registro"])
    return tablas


def test_variables_sin_fuga_de_datos_futuros():
    """Modificar, agregar o borrar ventas > fecha_corte debe producir la MISMA matriz X."""
    tablas_base = _datos_sinteticos()
    corte = pd.Timestamp("2026-05-01")
    vars_base = A.construir_variables_corte(tablas_base, corte)

    # Cliente registrado después del corte no debe aparecer
    assert 999 not in set(vars_base["cliente_id"])

    # Alteramos agresivamente todo lo posterior a fecha_corte (montos, descuentos y nuevas ventas)
    tablas_mutadas = {k: df.copy() for k, df in tablas_base.items()}
    v_fut = tablas_mutadas["venta"]["fecha"] > corte
    ids_fut = set(tablas_mutadas["venta"].loc[v_fut, "venta_id"])
    tablas_mutadas["venta"].loc[v_fut, "total"] = 999999.0
    tablas_mutadas["detalle_venta"].loc[
        tablas_mutadas["detalle_venta"]["venta_id"].isin(ids_fut), "precio_unitario"
    ] = 8888.0

    # Agregamos una venta futura masiva a un cliente existente
    nueva_vid = int(tablas_mutadas["venta"]["venta_id"].max()) + 1
    nueva_did = int(tablas_mutadas["detalle_venta"]["detalle_id"].max()) + 1
    tablas_mutadas["venta"] = pd.concat(
        [
            tablas_mutadas["venta"],
            pd.DataFrame(
                [
                    {
                        "venta_id": nueva_vid,
                        "fecha": pd.Timestamp("2026-05-10 12:00:00"),
                        "sucursal_id": 1,
                        "cliente_id": 1,
                        "total": 50000.0,
                    }
                ]
            ),
        ],
        ignore_index=True,
    )
    tablas_mutadas["detalle_venta"] = pd.concat(
        [
            tablas_mutadas["detalle_venta"],
            pd.DataFrame(
                [
                    {
                        "detalle_id": nueva_did,
                        "venta_id": nueva_vid,
                        "producto_id": 2,
                        "cantidad": 100,
                        "precio_unitario": 500.0,
                        "descuento": 50.0,
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    vars_mutadas = A.construir_variables_corte(tablas_mutadas, corte)

    assert list(vars_base["cliente_id"]) == list(vars_mutadas["cliente_id"])
    np.testing.assert_allclose(
        vars_base[list(A.VARIABLES_ENTRADA)].to_numpy(dtype=float),
        vars_mutadas[list(A.VARIABLES_ENTRADA)].to_numpy(dtype=float),
        rtol=0.0,
        atol=0.0,
    )

    # Borrar por completo todas las ventas posteriores a fecha_corte tampoco puede cambiar X
    tablas_sin_futuro = {k: df.copy() for k, df in tablas_base.items()}
    tablas_sin_futuro["venta"] = tablas_sin_futuro["venta"].loc[~v_fut].copy()
    vars_sin_futuro = A.construir_variables_corte(tablas_sin_futuro, corte)
    np.testing.assert_allclose(
        vars_base[list(A.VARIABLES_ENTRADA)].to_numpy(dtype=float),
        vars_sin_futuro[list(A.VARIABLES_ENTRADA)].to_numpy(dtype=float),
        rtol=0.0,
        atol=0.0,
    )


def test_validacion_temporal_sin_solapamiento_de_ventanas():
    """Toda fecha de entrenamiento debe cumplir t_train + H <= t_eval."""
    tablas = _datos_sinteticos()
    H = 60
    fecha_eval, fechas_train, _ = A.resolver_fechas_temporales(
        tablas, fecha_corte="2026-05-15", horizonte_dias=H
    )
    assert len(fechas_train) >= 1
    assert fecha_eval + pd.Timedelta(days=H) <= tablas["venta"]["fecha"].max()
    for t_tr in fechas_train:
        assert t_tr + pd.Timedelta(days=H) <= fecha_eval


def test_cohorte_rechaza_horizonte_sin_futuro_disponible():
    tablas = _datos_sinteticos()
    with pytest.raises(ValueError, match="excede la última fecha disponible"):
        A.construir_cohorte(tablas, fecha_corte="2026-07-15", horizonte_dias=60)


def test_entrenamiento_tabla_costos_y_onnx_sin_zipmap(tmp_path: Path):
    """Entrena los 4 modelos, verifica umbral por costo, exporta ONNX float32 sin ZipMap y valida contrato."""
    tablas = _datos_sinteticos()
    datos_dir = tmp_path / "m9"
    models_dir = tmp_path / "models"
    datos_dir.mkdir()
    for nombre, df in tablas.items():
        df.to_csv(datos_dir / f"{nombre}.csv", index=False)

    res = A.entrenar_y_exportar(
        datos_dir=datos_dir,
        models_dir=models_dir,
        fecha_corte="2026-05-15",
        horizonte_dias=60,
        modelo_abandono="bosque",
        umbral_abandono=None,
        version="1.0.0-test",
    )

    assert len(res.comparacion_modelos) == 4
    assert set(res.comparacion_modelos["modelo"]) == set(A.MODELOS_DISPONIBLES)
    assert res.clasificador_elegido == "bosque"
    assert len(res.tabla_umbrales) >= 10
    assert {"umbral", "precision", "recall", "f1", "costo_total"}.issubset(
        res.tabla_umbrales.columns
    )
    assert res.max_diff_onnx < 1e-4
    assert len(res.ejemplo_explicado["factores"]) == 3
    assert not res.campanas_por_segmento.empty

    ruta_onnx = models_dir / "abandono" / "modelo.onnx"
    ruta_metrics = models_dir / "abandono" / "metrics.json"
    assert ruta_onnx.is_file() and ruta_onnx.stat().st_size > 0
    assert ruta_metrics.is_file()

    metrics = json.loads(ruta_metrics.read_text(encoding="utf-8"))
    for campo in (
        "version",
        "fecha_corte",
        "horizonte_dias",
        "clasificador",
        "umbral",
        "metricas",
        "matriz_confusion",
        "variables_entrada",
    ):
        assert campo in metrics
    assert metrics["variables_entrada"] == list(A.VARIABLES_ENTRADA)

    # Verifica que ONNX devuelve tensor float32 [N, 2] (zipmap=False, compatible con onnxruntime-node)
    sesion = ort.InferenceSession(str(ruta_onnx), providers=["CPUExecutionProvider"])
    x_test = np.zeros((3, len(A.VARIABLES_ENTRADA)), dtype=np.float32)
    salidas = sesion.run(None, {sesion.get_inputs()[0].name: x_test})
    tensores_prob = [
        np.asarray(o)
        for o in salidas
        if isinstance(o, np.ndarray) and o.ndim == 2 and o.shape == (3, 2)
    ]
    assert len(tensores_prob) == 1
    assert tensores_prob[0].dtype == np.float32


def test_contrato_notebook_parameters():
    """Valida que 11_abandono.ipynb tenga exactamente una celda de código etiquetada 'parameters'."""
    nb_path = Path(__file__).resolve().parents[2] / "notebooks" / "11_abandono.ipynb"
    assert nb_path.is_file(), f"Falta el notebook {nb_path}"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    etiquetadas = [
        c
        for c in nb["cells"]
        if c.get("cell_type") == "code"
        and "parameters" in c.get("metadata", {}).get("tags", [])
    ]
    assert len(etiquetadas) == 1
    codigo = "".join(etiquetadas[0].get("source", []))
    for parametro in ("DB_URL = None", "FECHA_CORTE", "MODELO_ABANDONO", "UMBRAL_ABANDONO"):
        assert parametro in codigo, f"Falta {parametro} en la celda parameters de 11_abandono.ipynb"


def test_parametros_clasificador_y_umbral_sin_editar_codigo(tmp_path: Path):
    """Cambiar MODELO_ABANDONO y UMBRAL_ABANDONO actualiza matriz de confusión y artefactos."""
    tablas = _datos_sinteticos()
    datos_dir = tmp_path / "m9"
    datos_dir.mkdir()
    for nombre, df in tablas.items():
        df.to_csv(datos_dir / f"{nombre}.csv", index=False)

    casos = [
        ("logistica", 0.55),
        ("bosque", 0.40),
    ]
    for modelo, umbral in casos:
        models_dir = tmp_path / f"models_{modelo}"
        res = A.entrenar_y_exportar(
            datos_dir=datos_dir,
            models_dir=models_dir,
            fecha_corte="2026-05-15",
            horizonte_dias=60,
            modelo_abandono=modelo,
            umbral_abandono=umbral,
            version="1.0.0-pipeline",
        )
        metrics = json.loads((models_dir / "abandono" / "metrics.json").read_text(encoding="utf-8"))
        assert metrics["clasificador"] == modelo
        assert metrics["umbral"] == pytest.approx(umbral)
        cm = metrics["matriz_confusion"]
        assert len(cm) == 2 and len(cm[0]) == 2 and len(cm[1]) == 2
        assert sum(sum(fila) for fila in cm) > 0
        assert (models_dir / "abandono" / "modelo.onnx").stat().st_size > 0
        assert res.max_diff_onnx < 1e-4


def test_pipeline_requirements_incluye_abandono():
    """El entorno único del pipeline debe incluir las dependencias de M11 (skl2onnx y onnxruntime)."""
    req_path = Path(__file__).resolve().parents[2] / "pipeline" / "requirements.txt"
    contenido = req_path.read_text(encoding="utf-8")
    assert "../abandono/requirements.txt" in contenido
