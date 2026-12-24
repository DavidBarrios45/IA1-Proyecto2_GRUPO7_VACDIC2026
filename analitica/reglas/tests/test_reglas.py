"""Pruebas del Módulo 12 (reglas de asociación)."""

import json
from pathlib import Path

import pandas as pd
import pytest

from analitica.reglas.src import reglas as R

RAIZ = Path(__file__).resolve().parents[3]


def _producto():
    return pd.DataFrame(
        {
            "producto_id": [1, 2, 3, 4],
            "nombre": ["A", "B", "C", "D"],
            "principio_activo": ["pa", "pb", "pc", "pd"],
            "categoria": ["x", "x", "y", "y"],
        }
    )


def _detalle(canastas):
    """Construye un detalle_venta a partir de una lista de canastas (ids de producto)."""
    filas = []
    for venta_id, productos in enumerate(canastas, start=1):
        for pid in productos:
            filas.append({"venta_id": venta_id, "producto_id": pid})
    return pd.DataFrame(filas, columns=["venta_id", "producto_id"])


def test_construir_canastas_descarta_las_de_un_item():
    detalle = _detalle([[1, 2], [1], [3, 4, 4]])  # la 2a tiene 1 item; la 3a repite 4
    canastas = R.construir_canastas(detalle, _producto(), nivel="nombre")
    assert ["A", "B"] in canastas
    assert ["C", "D"] in canastas  # el duplicado se colapsa a un conjunto
    assert len(canastas) == 2  # la canasta de un solo item se descarta


def test_nivel_invalido():
    with pytest.raises(ValueError):
        R.construir_canastas(_detalle([[1, 2]]), _producto(), nivel="inexistente")


def _conjunto_de_reglas(reglas):
    """Representa cada regla como (antecedente, consecuente) para poder comparar dos minados."""
    return {
        (tuple(sorted(a)), tuple(sorted(c)))
        for a, c in zip(reglas["antecedents"], reglas["consequents"])
    }


def test_reparametrizar_cambia_las_reglas():
    """Mismo dataset + parametros distintos => reglas distintas, SIN editar codigo.

    Es el criterio de aceptacion de T5.2 (#49): el pipeline re-mina sobre otra
    configuracion y las reglas cambian solo por parametros (soporte/confianza),
    que en el pipeline llegan por papermill/entorno.
    """
    canastas = [[1, 2]] * 20 + [[3, 4]] * 8 + [[1, 3]] * 4
    candidatas = R.construir_canastas(_detalle(canastas), _producto(), "nombre")

    amplias = R.minar_reglas(candidatas, soporte_min=0.1, confianza_min=0.3)
    estrictas = R.minar_reglas(candidatas, soporte_min=0.3, confianza_min=0.8)

    assert not amplias.empty and not estrictas.empty  # ambas configuraciones producen reglas
    # Subir soporte/confianza filtra reglas debiles: el resultado es un subconjunto estricto.
    assert len(estrictas) < len(amplias)
    assert _conjunto_de_reglas(estrictas) < _conjunto_de_reglas(amplias)
    # La regla fuerte A<->B sobrevive en ambas; el par debil {C,D} solo esta en la amplia.
    assert any("C" in a or "C" in c for a, c in _conjunto_de_reglas(amplias))
    assert all("C" not in a and "C" not in c for a, c in _conjunto_de_reglas(estrictas))


def test_minar_reglas_encuentra_par_fuerte():
    # 20 canastas {A,B} y pocas con otros: A<->B debe salir con lift > 1.
    canastas = [[1, 2]] * 20 + [[3, 4]] * 3 + [[1, 3]] * 2
    detalle = _detalle(canastas)
    reglas = R.minar_reglas(
        R.construir_canastas(detalle, _producto(), "nombre"),
        soporte_min=0.1,
        confianza_min=0.5,
    )
    assert not reglas.empty
    assert (reglas["lift"] > 1).all()  # el módulo descarta lift <= 1
    pares = {(tuple(sorted(a)), tuple(sorted(c))) for a, c in zip(reglas["antecedents"], reglas["consequents"])}
    assert (("A",), ("B",)) in pares or (("B",), ("A",)) in pares


def test_reglas_a_json_formato_contrato():
    canastas = [[1, 2]] * 20 + [[3, 4]] * 3
    reglas = R.minar_reglas(R.construir_canastas(_detalle(canastas), _producto(), "nombre"), 0.1, 0.5)
    rj = R.reglas_a_json(reglas)
    assert rj, "debe haber al menos una regla"
    for r in rj:
        assert set(r) == {"antecedente", "consecuente", "soporte", "confianza", "lift"}
        assert isinstance(r["antecedente"], list) and isinstance(r["consecuente"], list)
        assert r["lift"] > 1


def test_recomendar_usa_las_reglas():
    reglas_json = [
        {"antecedente": ["A"], "consecuente": ["B"], "soporte": 0.5, "confianza": 0.9, "lift": 2.0},
        {"antecedente": ["A"], "consecuente": ["C"], "soporte": 0.3, "confianza": 0.6, "lift": 1.5},
    ]
    rec = R.recomendar({"A"}, reglas_json, top=5)
    assert rec == ["B", "C"]  # ordenado por (lift, confianza)
    assert R.recomendar({"Z"}, reglas_json) == []  # sin regla aplicable, no recomienda


def test_evaluacion_temporal_devuelve_metricas():
    canastas = [[1, 2]] * 30 + [[3, 4]] * 10
    detalle = _detalle(canastas)
    fechas = ["2025-01-01"] * 30 + ["2026-01-01"] * 10  # 30 train, 10 test
    venta = pd.DataFrame(
        {"venta_id": range(1, 41), "fecha": pd.to_datetime(fechas)}
    )
    met = R.evaluacion_temporal(venta, detalle, _producto(), "2025-07-01", 0.1, 0.5, nivel="nombre")
    assert set(["tasa_acierto_top5", "linea_base_mas_vendidos", "casos_evaluados"]) <= set(met)
    assert met["casos_evaluados"] > 0
    assert 0.0 <= met["tasa_acierto_top5"] <= 1.0


def test_generar_escribe_artefactos(tmp_path):
    # Prepara datos limpios M9 en disco (venta, detalle_venta, producto).
    canastas = [[1, 2]] * 30 + [[3, 4]] * 10
    datos = tmp_path / "m9"
    datos.mkdir()
    _detalle(canastas).to_csv(datos / "detalle_venta.csv", index=False)
    _producto().to_csv(datos / "producto.csv", index=False)
    fechas = ["2025-01-01"] * 30 + ["2026-01-01"] * 10
    pd.DataFrame({"venta_id": range(1, 41), "fecha": fechas}).to_csv(datos / "venta.csv", index=False)

    rj, met = R.generar(datos, tmp_path / "models", 0.1, 0.5, "2025-07-01", nivel="nombre")
    reglas = json.loads((tmp_path / "models" / "reglas" / "reglas.json").read_text(encoding="utf-8"))
    metrics = json.loads((tmp_path / "models" / "reglas" / "metrics.json").read_text(encoding="utf-8"))
    assert reglas == rj
    # metrics.json respeta las claves del contrato con Marketing.
    for clave in ("version", "fecha_corte", "algoritmo", "soporte_min", "confianza_min", "tasa_acierto_top5", "linea_base_mas_vendidos"):
        assert clave in metrics


@pytest.mark.skipif(
    not (RAIZ / "datos" / "practica" / "venta.csv").exists(),
    reason="requiere los datos de práctica",
)
def test_integracion_con_limpieza_m9():
    """Integración real: limpia datos/practica con M9 y mina reglas (sin tocar disco)."""
    from analitica.limpieza.src.limpieza import cargar_csv, limpiar_tablas

    tablas, _ = limpiar_tablas(cargar_csv(RAIZ / "datos" / "practica"))
    canastas = R.construir_canastas(tablas["detalle_venta"], tablas["producto"], "nombre")
    assert len(canastas) > 0
    reglas = R.minar_reglas(canastas, 0.01, 0.25)
    assert (reglas["lift"] > 1).all()
