"""Pruebas del puente janus Python <-> Prolog 

Verifican que Python puede consultar el motor experto en Prolog y que las reglas
de seguridad (contraindicaciones, alergias, alarmas) llegan correctas a Python.

"""

import pytest

# Si janus_swi no esta instalado, se saltan todas las pruebas de este archivo.
pytest.importorskip("janus_swi", reason="janus_swi requiere SWI-Prolog y un compilador de C++")

from servidores.medicina.src.motor import MotorMedicina


# Consulta febril: influenza confirmada, pero el dengue no se descarta (bloquea AINE).
CONSULTA_FIEBRE = {
    "edad": 15,
    "alergias": ["penicilinas"],
    "candidatas": ["dengue", "influenza", "covid19", "faringitis_bacteriana"],
    "presentes": [
        "fiebre", "escalofrios", "mialgias", "cefalea", "fatiga", "tos",
        "rinorrea_acuosa", "odinofagia", "prueba_influenza_positiva",
        "prueba_covid_negativa", "prueba_estreptococo_negativa",
    ],
    "ausentes": ["dolor_retroocular", "exantema", "exudado_amigdalino", "anosmia_ageusia"],
    "dias_evolucion": 3,
}


@pytest.fixture(scope="module")
def motor():
    # Carga la base de conocimiento de Prolog una sola vez para todas las pruebas.
    return MotorMedicina()


def ids_tratamiento(resultado):
    # Extrae los ids de los medicamentos recomendados del resultado del motor.
    return [med["medicamento"] for med in resultado["tratamiento"]]


def motivos_descarte(resultado):
    # Lista de pares (medicamento, motivo) descartados por el motor.
    return [(d["medicamento"], d["motivo"]) for d in resultado["descartados"]]


def test_diagnostico_mas_probable_es_influenza(motor):
    resultado = motor.consultar(CONSULTA_FIEBRE)
    assert resultado["diagnostico"] == "influenza"
    assert resultado["nivel"] == "alta"


def test_ibuprofeno_nunca_se_recomienda_con_dengue(motor):
    # Regla de seguridad clave: el dengue no descartable contraindica los AINE.
    resultado = motor.consultar(CONSULTA_FIEBRE)
    assert ("ibuprofeno_400", "contraindicacion") in motivos_descarte(resultado)
    assert "ibuprofeno_400" not in ids_tratamiento(resultado)


def test_tratamiento_seguro_contiene_paracetamol_y_oseltamivir(motor):
    resultado = motor.consultar(CONSULTA_FIEBRE)
    ids = ids_tratamiento(resultado)
    assert "paracetamol_500" in ids
    assert "oseltamivir_75" in ids


def test_sin_alarma_no_requiere_referencia(motor):
    resultado = motor.consultar(CONSULTA_FIEBRE)
    assert resultado["requiere_referencia"] is False


def test_signo_de_alarma_obliga_referencia(motor):
    # La sangre en heces es signo de alarma: el motor debe exigir referencia medica.
    resultado = motor.consultar({
        "edad": 30,
        "candidatas": ["amebiasis", "gastroenteritis_viral"],
        "presentes": ["diarrea_con_moco", "dolor_abdominal", "tenesmo_rectal", "sangre_en_heces"],
        "dias_evolucion": 10,
    })
    alarmas = [a["evidencia"] for a in resultado["alarmas"]]
    assert "sangre_en_heces" in alarmas
    assert resultado["requiere_referencia"] is True


def test_datos_insuficientes_no_diagnostican(motor):
    resultado = motor.consultar({"edad": 30, "presentes": []})
    assert resultado["diagnostico"] is None
    assert resultado["requiere_referencia"] is True


def test_verificar_detecta_interaccion_entre_medicamentos_de_la_lista(motor):
    # verificar_interacciones debe cruzar los medicamentos de la lista entre si:
    # ibuprofeno + warfarina en la misma lista marca al ibuprofeno como no seguro.
    resultado = motor.verificar({"medicamentos": ["ibuprofeno_400", "warfarina"]})
    ibu = next(m for m in resultado["medicamentos"] if m.get("medicamento") == "ibuprofeno_400")
    assert ibu["seguro"] is False
    motivos = [(h["motivo"], h["detalle"]) for h in ibu["hallazgos"]]
    assert ("interaccion", "warfarina") in motivos


def test_verificar_un_solo_medicamento_sin_interaccion_es_seguro(motor):
    # Control: sin otro medicamento concomitante no se inventan interacciones.
    resultado = motor.verificar({"medicamentos": ["ibuprofeno_400"]})
    assert resultado["medicamentos"][0]["seguro"] is True
