"""Punto de entrada ASGI del servidor MCP de Medicina.

Expone el servidor por Streamable HTTP en /mcp detrás de la autenticación JWT.
Toda la lógica clínica (diagnóstico, contraindicaciones, signos de alarma y
seguridad farmacológica) vive en Prolog (prolog/); estas tools, resources y
prompts solo consultan el motor a través del puente janus (src/motor.py).
"""

import json
import os
import re
import unicodedata
from typing import Any, Awaitable, Callable, Optional

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from .autenticacion import Autenticacion
from .motor import motor as obtener_motor


# Formas corrientes de decir un síntoma que Prolog conoce con otro nombre.
_SINONIMOS = {
    "dolor_de_cuerpo": "mialgias",
    "dolor_corporal": "mialgias",
    "dolor_muscular": "mialgias",
}


def _identificadores(sintomas: Optional[list[str]]) -> list[str]:
    """Escribe cada síntoma como lo nombra Prolog ('Congestión nasal' es
    'congestion_nasal'): el modelo no siempre respeta los guiones bajos."""
    resultado = []
    for sintoma in sintomas or []:
        sin_tildes = unicodedata.normalize("NFKD", sintoma).encode("ascii", "ignore").decode()
        identificador = re.sub(r"[\s_-]+", "_", sin_tildes.strip().lower())
        resultado.append(_SINONIMOS.get(identificador, identificador))
    return resultado


def _consulta(
    presentes: Optional[list[str]],
    ausentes: Optional[list[str]],
    edad: int,
    sexo: str,
    embarazo: bool,
    alergias: Optional[list[str]],
    cronicas: Optional[list[str]],
    tratamiento_actual: Optional[list[str]],
    candidatas: Optional[list[str]],
    dias_evolucion: Optional[int],
) -> dict:
    """Arma el dict de consulta para el motor, omitiendo lo que no se indicó."""
    consulta: dict[str, Any] = {
        "edad": edad,
        "sexo": sexo,
        "embarazo": embarazo,
        "presentes": _identificadores(presentes),
        "ausentes": _identificadores(ausentes),
        "alergias": alergias or [],
        "cronicas": cronicas or [],
        "tratamiento_actual": tratamiento_actual or [],
        "candidatas": candidatas or [],
    }
    if dias_evolucion is not None:
        consulta["dias_evolucion"] = dias_evolucion
    return consulta


async def _inventario_no_conectado(medicamento: str, sucursal_id: Optional[int]) -> dict:
    """Respuesta por defecto de revisar_existencias cuando no se inyecta ni se
    configura el cliente MCP del servidor de Base de datos (p. ej. en pruebas sin
    BD_URL). Permite ejecutar Medicina sin depender de otro servidor del equipo."""
    return {
        "medicamento": medicamento,
        "sucursal_id": sucursal_id,
        "disponible": None,
        "mensaje": (
            "La verificación de existencias consulta al servidor de Base de datos "
            "(:8004) con token de servicio; configura BD_URL y JWT_SECRET para "
            "habilitar la conexión."
        ),
    }


def _termino_inventario(obtener_motor: Callable[[], Any], medicamento: str) -> str:
    """Traduce el identificador del catálogo (p. ej. 'paracetamol_500') a su
    principio activo ('paracetamol'), que es como la Base de datos nombra el
    inventario. Así revisar_existencias acepta los ids que devuelven
    recomendar_medicamento y sugerir_alternativa, en vez de buscar el id literal
    (que nunca aparece en el inventario). Si no hay motor disponible o el término
    no es un id/principio conocido, devuelve el texto original para buscarlo tal
    cual (p. ej. cuando ya viene 'paracetamol' o un nombre comercial)."""
    try:
        resolver = getattr(obtener_motor(), "termino_inventario", None)
        if resolver is None:
            return medicamento
        info = resolver(medicamento)
    except Exception:
        return medicamento
    if isinstance(info, dict) and info.get("encontrado") and info.get("principio"):
        # El principio activo del conocimiento usa guiones bajos; la base lo nombra
        # con espacios (p. ej. 'sales_rehidratacion' -> 'sales rehidratacion').
        return str(info["principio"]).replace("_", " ")
    return medicamento


# Rangos admisibles de los datos del paciente. Rechazar entradas fuera de rango
# es una regla de seguridad del servidor (no del prompt): evita que el motor
# razone sobre datos imposibles (edad negativa, peso imposible, días absurdos...).
EDAD_MAXIMA = 120
PESO_MAXIMO = 500.0


def _validar_rango(
    edad: Optional[int] = None,
    dias_evolucion: Optional[int] = None,
    sucursal_id: Optional[int] = None,
    peso: Optional[float] = None,
) -> None:
    """Valida los datos numéricos del paciente; lanza ValueError si están fuera de
    rango para que la tool devuelva un error en vez de un diagnóstico inventado."""
    if edad is not None and not (0 <= edad <= EDAD_MAXIMA):
        raise ValueError(f"edad fuera de rango: {edad} (admitido 0..{EDAD_MAXIMA}).")
    if peso is not None and not (0 < peso <= PESO_MAXIMO):
        raise ValueError(
            f"peso fuera de rango: {peso} (admitido > 0 y <= {PESO_MAXIMO} kg)."
        )
    if dias_evolucion is not None and dias_evolucion < 0:
        raise ValueError(
            f"dias_evolucion fuera de rango: {dias_evolucion} (debe ser >= 0)."
        )
    if sucursal_id is not None and sucursal_id < 1:
        raise ValueError(f"sucursal_id fuera de rango: {sucursal_id} (debe ser >= 1).")


def _exigir_texto(nombre: str, valor: str) -> None:
    """Rechaza un identificador vacío o en blanco."""
    if not valor or not valor.strip():
        raise ValueError(f"{nombre} no puede estar vacío.")


def _exigir_lista(nombre: str, valor: Optional[list[str]]) -> None:
    """Rechaza una lista vacía donde se exige al menos un elemento."""
    if not valor:
        raise ValueError(f"{nombre} debe incluir al menos un elemento.")


def crear_app(
    secreto: str,
    origenes: set[str],
    revisar_inventario: Optional[
        Callable[[str, Optional[int]], Awaitable[dict]]
    ] = None,
    motor: Optional[Any] = None,
):
    """Construye la app ASGI de Medicina.

    revisar_inventario: corrutina que resuelve existencias (inyectable). Por
    defecto informa que la conexión a Base de datos no está configurada. Esto
    permite probar el servidor sin depender de otro servidor del equipo.

    motor: motor de conocimiento inyectable (debe exponer consultar, verificar,
    sugerir, enfermedades, signos_alarma y medicamentos_por_principio). Por
    defecto usa el motor Prolog real (janus). Inyectar un doble permite probar
    las tools por un cliente MCP real sin necesitar SWI-Prolog ni janus, de modo
    que esas pruebas también corren en CI.
    """
    inventario = revisar_inventario or _inventario_no_conectado
    # Si no se inyecta motor, se usa el real (creado de forma perezosa la primera
    # vez que una tool lo necesita, para no exigir janus al construir la app).
    obtener = (lambda: motor) if motor is not None else obtener_motor

    mcp = FastMCP(
        "Medicina",
        stateless_http=True,
        json_response=True,
        # El middleware de Autenticacion ya comprueba Origin para la red privada.
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=False
        ),
    )

    # ---------------------------------------------------------------- TOOLS ---

    @mcp.tool()
    def diagnosticar(
        presentes: Optional[list[str]] = None,
        ausentes: Optional[list[str]] = None,
        edad: int = 30,
        sexo: str = "desconocido",
        embarazo: bool = False,
        candidatas: Optional[list[str]] = None,
        dias_evolucion: Optional[int] = None,
        peso: Optional[float] = None,
    ) -> dict:
        """Úsala cuando describan los síntomas de un paciente y pregunten qué
        enfermedad podría tener o cuál es el diagnóstico probable (p. ej. «tiene
        fiebre y tos, ¿qué podría tener?»); no busques los síntomas en el catálogo
        de productos. Razona el diagnóstico más probable a partir de los síntomas
        presentes y ausentes del paciente. Devuelve el diagnóstico, su nivel y
        puntaje, las probabilidades por enfermedad, los signos de alarma detectados
        y si el paciente requiere referencia médica. No inventa: si los datos no
        alcanzan, el diagnóstico es nulo y pide referencia."""
        _validar_rango(edad=edad, dias_evolucion=dias_evolucion, peso=peso)
        resultado = obtener().consultar(
            _consulta(presentes, ausentes, edad, sexo, embarazo,
                      None, None, None, candidatas, dias_evolucion)
        )
        return {
            "diagnostico": resultado["diagnostico"],
            "diagnostico_nombre": resultado["diagnostico_nombre"],
            "nivel": resultado["nivel"],
            "puntaje": resultado["puntaje"],
            "probabilidades": resultado["probabilidades"],
            "alarmas": resultado["alarmas"],
            "requiere_referencia": resultado["requiere_referencia"],
            "reglas": resultado["reglas"],
        }

    @mcp.tool()
    def recomendar_medicamento(
        presentes: Optional[list[str]] = None,
        ausentes: Optional[list[str]] = None,
        edad: int = 30,
        sexo: str = "desconocido",
        embarazo: bool = False,
        alergias: Optional[list[str]] = None,
        cronicas: Optional[list[str]] = None,
        tratamiento_actual: Optional[list[str]] = None,
        candidatas: Optional[list[str]] = None,
        dias_evolucion: Optional[int] = None,
        peso: Optional[float] = None,
    ) -> dict:
        """Recomienda únicamente medicamentos SEGUROS para el diagnóstico más
        probable del paciente, con su dosis de referencia del catálogo (nunca
        inventada). Devuelve también los medicamentos descartados con su motivo
        (alergia, contraindicación, edad, embarazo o interacción) y si requiere
        referencia médica. Nunca recomienda un medicamento contraindicado. Ante
        signos de alarma antepone la referencia médica a cualquier recomendación."""
        _validar_rango(edad=edad, dias_evolucion=dias_evolucion, peso=peso)
        resultado = obtener().consultar(
            _consulta(presentes, ausentes, edad, sexo, embarazo,
                      alergias, cronicas, tratamiento_actual, candidatas, dias_evolucion)
        )
        salida = {
            "diagnostico": resultado["diagnostico"],
            "diagnostico_nombre": resultado["diagnostico_nombre"],
            "tratamiento": resultado["tratamiento"],
            "descartados": resultado["descartados"],
            "alarmas": resultado["alarmas"],
            "requiere_referencia": resultado["requiere_referencia"],
        }
        # Regla de seguridad (servidor, no prompt): ante signos de alarma, referir
        # al paciente a valoración médica ANTES de ofrecer cualquier medicamento.
        if resultado["requiere_referencia"]:
            salida["advertencia"] = (
                "Referir al paciente a valoración médica antes de recomendar "
                "medicamentos: se detectaron signos de alarma o datos insuficientes."
            )
        return salida

    @mcp.tool()
    def verificar_interacciones(
        medicamentos: list[str],
        edad: int = 30,
        embarazo: bool = False,
        alergias: Optional[list[str]] = None,
        cronicas: Optional[list[str]] = None,
        tratamiento_actual: Optional[list[str]] = None,
        candidatas: Optional[list[str]] = None,
    ) -> dict:
        """Úsala cuando pregunten si dos o más medicamentos interactúan entre sí, o
        si un medicamento es seguro para el paciente. Para «¿hay interacción entre A
        y B?», pásalos juntos en 'medicamentos': ['A', 'B']. Verifica, para cada
        medicamento indicado, si es seguro para el paciente: revisa alergias,
        contraindicaciones (diagnóstico, crónicas o embarazo), edad mínima e
        interacciones con su tratamiento actual y con los demás medicamentos de la
        lista. Cada medicamento vuelve con 'seguro' y la lista de 'hallazgos' que lo
        descartarían. Acepta el id del catálogo (p. ej. 'ibuprofeno_400') o el
        principio activo."""
        _exigir_lista("medicamentos", medicamentos)
        _validar_rango(edad=edad)
        consulta = {
            "medicamentos": medicamentos,
            "edad": edad,
            "embarazo": embarazo,
            "alergias": alergias or [],
            "cronicas": cronicas or [],
            "tratamiento_actual": tratamiento_actual or [],
            "candidatas": candidatas or [],
        }
        return obtener().verificar(consulta)

    @mcp.tool()
    def sugerir_alternativa(
        medicamento: str,
        presentes: Optional[list[str]] = None,
        ausentes: Optional[list[str]] = None,
        edad: int = 30,
        sexo: str = "desconocido",
        embarazo: bool = False,
        alergias: Optional[list[str]] = None,
        cronicas: Optional[list[str]] = None,
        tratamiento_actual: Optional[list[str]] = None,
        candidatas: Optional[list[str]] = None,
        dias_evolucion: Optional[int] = None,
    ) -> dict:
        """Propone alternativas seguras a un medicamento que no se puede usar, para
        el cuadro del paciente: medicamentos indicados para su diagnóstico, sin
        motivo de descarte, con distinto principio activo y, de preferencia, del
        mismo propósito terapéutico. Si no hay alternativa segura, lo indica."""
        _exigir_texto("medicamento", medicamento)
        _validar_rango(edad=edad, dias_evolucion=dias_evolucion)
        consulta = _consulta(presentes, ausentes, edad, sexo, embarazo,
                             alergias, cronicas, tratamiento_actual, candidatas, dias_evolucion)
        consulta["medicamento"] = medicamento
        return obtener().sugerir(consulta)

    @mcp.tool()
    async def revisar_existencias(
        medicamento: str, sucursal_id: Optional[int] = None
    ) -> dict:
        """Revisa la disponibilidad de un medicamento en el inventario de la
        farmacia. Acepta el id del catálogo (p. ej. 'paracetamol_500', como lo
        devuelven recomendar_medicamento y sugerir_alternativa) o el principio
        activo. Consulta por MCP al servidor de Base de datos (:8004) con un token
        de servicio; no decide el precio ni los permisos: eso lo aplica la base."""
        _exigir_texto("medicamento", medicamento)
        _validar_rango(sucursal_id=sucursal_id)
        # La base nombra el inventario por principio activo, no por el id del
        # catálogo; traducimos antes de consultar (si no es un id conocido, se
        # busca el texto tal cual).
        termino = _termino_inventario(obtener, medicamento)
        resultado = await inventario(termino, sucursal_id)
        if isinstance(resultado, dict):
            resultado["medicamento"] = medicamento  # lo que pidió la tool
            if termino != medicamento:
                resultado["termino_busqueda"] = termino
        return resultado

    # ------------------------------------------------------------ RESOURCES ---

    @mcp.resource(
        "medicina://enfermedades",
        name="enfermedades",
        title="Catálogo de enfermedades",
        description="Las enfermedades que el motor puede diagnosticar, con sus síntomas cardinales.",
        mime_type="application/json",
    )
    def recurso_enfermedades() -> str:
        return json.dumps(obtener().enfermedades(), ensure_ascii=False, indent=2)

    @mcp.resource(
        "medicina://medicamentos/{principio_activo}",
        name="medicamentos",
        title="Medicamentos por principio activo",
        description="Medicamentos del catálogo con ese principio activo: dosis, edad mínima, indicaciones, contraindicaciones e interacciones.",
        mime_type="application/json",
    )
    def recurso_medicamentos(principio_activo: str) -> str:
        return json.dumps(
            obtener().medicamentos_por_principio(principio_activo),
            ensure_ascii=False,
            indent=2,
        )

    @mcp.resource(
        "medicina://signos-alarma",
        name="signos-alarma",
        title="Signos de alarma",
        description="Signos y síntomas de alarma que obligan a referir al paciente a valoración médica.",
        mime_type="application/json",
    )
    def recurso_signos_alarma() -> str:
        return json.dumps(obtener().signos_alarma(), ensure_ascii=False, indent=2)

    # -------------------------------------------------------------- PROMPTS ---

    @mcp.prompt(
        name="consulta_paciente",
        title="Consulta de un paciente",
        description="Guía para atender a un paciente: diagnosticar y recomendar con seguridad, citando las reglas y refiriendo ante signos de alarma.",
    )
    def consulta_paciente(sintomas: str) -> str:
        return (
            "Eres el asistente clínico de una farmacia. Atiende esta consulta usando "
            "SOLO las tools de Medicina. Ejecuta los pasos EN ORDEN y NO escribas tu "
            "respuesta final hasta completar todos los que apliquen: después de recibir "
            "el resultado de una tool, continúa de inmediato con el siguiente paso "
            "llamando a la siguiente tool. Procede así:\n"
            "1. Llama a `diagnosticar` con los síntomas presentes y ausentes del paciente.\n"
            "2. Si hay signos de alarma o el motor pide referencia, recomienda acudir a "
            "valoración médica antes que cualquier medicamento.\n"
            "3. Si procede, llama a `recomendar_medicamento` y ofrece solo los medicamentos "
            "que el motor marque como seguros, con la dosis de referencia que devuelve "
            "(nunca inventes dosis).\n"
            "4. Para cada medicamento recomendado, llama a `revisar_existencias` en la "
            "sucursal del farmacéutico para confirmar si hay disponibilidad.\n"
            "5. Si alguno no está disponible o el motor lo descartó, llama a "
            "`sugerir_alternativa` para proponer una opción segura del mismo propósito, y "
            "revisa también sus existencias.\n"
            "6. Explica tu razonamiento citando las reglas (r01..r20) que devuelve el motor "
            "y cierra recordando que esta orientación no sustituye la valoración de un "
            "profesional de la salud.\n\n"
            f"Síntomas y datos del paciente: {sintomas}"
        )

    @mcp.prompt(
        name="revisar_tratamiento",
        title="Revisar el tratamiento actual",
        description="Guía para revisar la seguridad del tratamiento de un paciente y proponer alternativas.",
    )
    def revisar_tratamiento(medicamentos: str, condiciones: str = "") -> str:
        return (
            "Revisa la seguridad del tratamiento de este paciente usando SOLO las tools "
            "de Medicina. Procede así:\n"
            "1. Llama a `verificar_interacciones` con los medicamentos y el perfil del "
            "paciente (edad, embarazo, alergias, enfermedades crónicas y tratamiento "
            "actual).\n"
            "2. Para cada medicamento marcado como NO seguro, llama a `sugerir_alternativa` "
            "para proponer una opción segura del mismo propósito.\n"
            "3. Resume los hallazgos citando el motivo de cada descarte; no inventes datos.\n\n"
            f"Medicamentos a revisar: {medicamentos}\n"
            f"Condiciones y perfil del paciente: {condiciones}"
        )

    return Autenticacion(mcp.streamable_http_app(), secreto, origenes)


def desde_entorno():
    origenes = {
        origen.strip() for origen in os.getenv("ORIGINS_PERMITIDOS", "").split(",")
    }
    secreto = os.environ.get("JWT_SECRET", "")

    # Si hay secreto compartido, Medicina queda conectada a Base de datos (:8004)
    # como cliente MCP con token de servicio; si no, usa la respuesta por defecto.
    revisar_inventario = None
    if secreto:
        from .base_datos import desde_entorno as cliente_bd_desde_entorno

        revisar_inventario = cliente_bd_desde_entorno(secreto).revisar_existencias

    return crear_app(secreto, origenes - {""}, revisar_inventario=revisar_inventario)
