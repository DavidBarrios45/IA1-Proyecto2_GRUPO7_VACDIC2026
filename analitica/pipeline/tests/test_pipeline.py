import json
from argparse import Namespace
from pathlib import Path

import pytest

from analitica.pipeline import ejecutar as pipeline


@pytest.fixture
def entorno(monkeypatch):
    monkeypatch.delenv("HORIZONTE_DIAS", raising=False)
    for nombre, valor in {
        "DB_URL": "postgresql://localhost/ensayo",
        "FECHA_CORTE": "2024-02-29",
        "MODELO_REGRESION": "regresion",
        "MODELO_ABANDONO": "clasificador",
        "UMBRAL_ABANDONO": "0",
        "SOPORTE_MIN": "0.1",
        "CONFIANZA_MIN": "0.3",
    }.items():
        monkeypatch.setenv(nombre, valor)


@pytest.mark.parametrize(
    "nombre,valor",
    [
        ("UMBRAL_ABANDONO", "1"),
        ("UMBRAL_ABANDONO", "nan"),
        ("SOPORTE_MIN", "0"),
        ("HORIZONTE_DIAS", "0"),
        ("HORIZONTE_DIAS", "1.5"),
    ],
)
def test_rechaza_configuracion_invalida(entorno, monkeypatch, nombre, valor):
    monkeypatch.setenv(nombre, valor)
    with pytest.raises(ValueError, match=nombre):
        pipeline.configuracion()


@pytest.mark.parametrize("horizonte", ["", "30"])
def test_orquestacion(entorno, monkeypatch, tmp_path, horizonte):
    monkeypatch.setenv("HORIZONTE_DIAS", horizonte)
    for nombre in ("MODELS_DIR", "M9_DATOS_DIR"):
        monkeypatch.delenv(nombre, raising=False)
    args = Namespace(
        salida=tmp_path / "salida",
        modelos=tmp_path / "publicados",
        kernel="python3",
        **{
            k: pipeline.RAIZ / "analitica/notebooks" / v
            for k, v in pipeline.ETAPAS.items()
        },
    )
    llamadas = {}
    monkeypatch.setattr(pipeline, "extraer", lambda url: {})
    monkeypatch.setattr(pipeline, "limpiar_tablas", lambda tablas: (tablas, {}))
    monkeypatch.setattr(
        pipeline, "guardar", lambda tablas, reporte, datos: datos.mkdir()
    )

    def ejecutar_notebook(origen, destino, parameters, **kwargs):
        assert (args.salida / "m9").is_dir()
        etapa = Path(destino).stem
        llamadas[etapa] = parameters
        assert "DB_URL" not in parameters
        assert not args.modelos.exists()
        for ruta in pipeline.ARTEFACTOS:
            if (etapa, ruta.parent.name) in {("m11", "abandono"), ("m12", "reglas")}:
                (args.salida / "models" / ruta).write_text(etapa)

    monkeypatch.setattr(pipeline.papermill, "execute_notebook", ejecutar_notebook)
    pipeline.ejecutar(args)
    assert list(llamadas) == ["m10", "m11", "m12"]
    assert llamadas["m11"]["UMBRAL_ABANDONO"] == 0
    assert llamadas["m11"].get("HORIZONTE_DIAS") == (30 if horizonte else None)
    assert all("HORIZONTE_DIAS" not in llamadas[k] for k in ("m10", "m12"))
    assert all((args.modelos / ruta).is_file() for ruta in pipeline.ARTEFACTOS)
    etapas = json.loads((args.salida / "tiempos.json").read_text())["etapas"]
    assert list(etapas) == ["m9", "m10", "m11", "m12", "artefactos"]
