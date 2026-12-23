"""Puente janus entre Python y el motor experto en Prolog 
carga la base de conocimiento con janus y le pasa cada consulta.

Flujo de una consulta:
    1. Python arma un dict con los datos del paciente (sintomas, edad, alergias...).
    2. Se serializa a JSON y se le pasa a Prolog (evaluar_consulta_json/2).
    3. Prolog razona y devuelve otro JSON con diagnostico, tratamiento y alarmas.
    4. Python lo deserializa a un dict y lo entrega.

Transportar JSON evita cualquier ambiguedad de tipos entre Python y Prolog.
"""

import json
from pathlib import Path

# Ruta al punto de entrada de Prolog, relativa a este archivo:
#   servidores/medicina/src/motor.py  ->  servidores/medicina/prolog/farmacia.pl
RUTA_FARMACIA = Path(__file__).resolve().parent.parent / "prolog" / "farmacia.pl"


class MotorMedicina:
    """Envuelve la base de conocimiento de Prolog y la expone a Python."""

    def __init__(self, ruta_farmacia: Path = RUTA_FARMACIA):
        # Importa janus aqui (no al inicio del modulo) para que importar este
        # archivo no falle si janus aun no esta instalado; el error solo salta
        # cuando de verdad se intenta usar el motor.
        try:
            import janus_swi as janus
        except ImportError as error:  # pragma: no cover - depende del entorno
            raise RuntimeError(
                "janus_swi no esta instalado. Instalalo con "
                "'python -m pip install --user janus_swi' (requiere SWI-Prolog y, "
                "en Windows, las Build Tools de Visual C++)."
            ) from error

        self._janus = janus
        self._ruta = Path(ruta_farmacia)
        if not self._ruta.exists():
            raise FileNotFoundError(f"No se encontro farmacia.pl en {self._ruta}")

        # Carga la base de conocimiento una sola vez (as_posix para que la ruta
        # de Windows use '/', que es lo que espera SWI-Prolog).
        janus.consult(self._ruta.as_posix())

        # Verifica que el conocimiento quedo cargado antes de aceptar consultas.
        if not self._verdad("motor_listo"):
            raise RuntimeError("La base de conocimiento de Prolog no cargo correctamente.")

    def _verdad(self, objetivo: str) -> bool:
        """Devuelve True si el objetivo Prolog (sin variables) tiene exito."""
        solucion = self._janus.query_once(objetivo)
        # janus devuelve {'truth': False} cuando el objetivo falla.
        return bool(solucion) and solucion.get("truth", True) is not False

    def _consulta_json(self, objetivo: str, consulta: dict) -> dict:
        """Ejecuta un predicado Prolog Nombre(Entrada, Salida) que recibe y
        devuelve JSON, y deserializa la salida a un dict de Python."""
        entrada = json.dumps(consulta)
        # Pasa el JSON como variable Entrada; recibe el JSON de salida en Salida.
        solucion = self._janus.query_once(objetivo, {"Entrada": entrada})
        if not solucion or "Salida" not in solucion:
            raise RuntimeError("El motor de Prolog no devolvio resultado.")
        return json.loads(solucion["Salida"])

    def consultar(self, consulta: dict) -> dict:
        """Evalua una consulta clinica y devuelve el resultado del motor.

        consulta: dict con claves opcionales 'presentes', 'ausentes', 'edad',
                  'peso', 'sexo', 'embarazo', 'alergias', 'cronicas',
                  'tratamiento_actual', 'dias_evolucion', 'candidatas'.
        retorna:  dict con 'diagnostico', 'nivel', 'puntaje', 'probabilidades',
                  'tratamiento', 'descartados', 'alarmas', 'requiere_referencia'
                  y 'reglas'.
        """
        return self._consulta_json("evaluar_consulta_json(Entrada, Salida)", consulta)

    def verificar(self, consulta: dict) -> dict:
        """Revisa cada medicamento de 'medicamentos' contra el perfil del paciente
        (alergias, contraindicaciones, edad, embarazo e interacciones) y devuelve
        'medicamentos' con 'seguro' y 'hallazgos' por cada uno."""
        return self._consulta_json("verificar_medicamentos_json(Entrada, Salida)", consulta)

    def sugerir(self, consulta: dict) -> dict:
        """Sugiere alternativas seguras al 'medicamento' dado para el cuadro del
        paciente (mismo proposito terapeutico y distinto principio activo)."""
        return self._consulta_json("sugerir_alternativa_json(Entrada, Salida)", consulta)

    def enfermedades(self) -> dict:
        """Catalogo de enfermedades con sus sintomas cardinales."""
        solucion = self._janus.query_once("enfermedades_json(Salida)")
        return json.loads(solucion["Salida"])

    def signos_alarma(self) -> dict:
        """Lista de signos y sintomas de alarma que obligan a referir."""
        solucion = self._janus.query_once("signos_alarma_json(Salida)")
        return json.loads(solucion["Salida"])

    def medicamentos_por_principio(self, principio: str) -> dict:
        """Medicamentos del catalogo con ese principio activo, con dosis,
        edad minima, indicaciones, contraindicaciones e interacciones."""
        solucion = self._janus.query_once(
            "medicamentos_por_principio_json(Principio, Salida)",
            {"Principio": principio},
        )
        return json.loads(solucion["Salida"])

    def termino_inventario(self, medicamento: str) -> dict:
        """Resuelve un id del catalogo (p.ej. 'paracetamol_500') o un principio
        activo a su principio activo, que es como la Base de datos nombra el
        inventario. Devuelve un dict con 'encontrado' y, si lo es, 'medicamento'
        (id), 'nombre' y 'principio'. Asi revisar_existencias acepta los ids que
        devuelven recomendar_medicamento y sugerir_alternativa."""
        solucion = self._janus.query_once(
            "termino_inventario_json(Entrada, Salida)",
            {"Entrada": medicamento},
        )
        if not solucion or "Salida" not in solucion:
            return {"encontrado": False}
        return json.loads(solucion["Salida"])


# Instancia unica reutilizable (se crea la primera vez que se pide).
_motor: "MotorMedicina | None" = None


def motor() -> MotorMedicina:
    """Devuelve el motor compartido, creandolo la primera vez."""
    global _motor
    if _motor is None:
        _motor = MotorMedicina()
    return _motor


if __name__ == "__main__":  # Demostracion rapida por linea de comandos.
    demo = {
        "edad": 15,
        "candidatas": ["dengue", "influenza", "covid19", "faringitis_bacteriana"],
        "presentes": [
            "fiebre", "escalofrios", "mialgias", "cefalea", "fatiga", "tos",
            "rinorrea_acuosa", "odinofagia", "prueba_influenza_positiva",
            "prueba_covid_negativa", "prueba_estreptococo_negativa",
        ],
        "ausentes": ["dolor_retroocular", "exantema", "exudado_amigdalino", "anosmia_ageusia"],
        "dias_evolucion": 3,
    }
    resultado = motor().consultar(demo)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
