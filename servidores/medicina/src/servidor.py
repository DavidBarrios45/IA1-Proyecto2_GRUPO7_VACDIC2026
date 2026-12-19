"""Punto de entrada ASGI del servidor MCP de Medicina.

Expone el servidor por Streamable HTTP en /mcp detrás de la autenticación JWT.
Toda la lógica clínica (diagnóstico, contraindicaciones, signos de alarma y
seguridad farmacológica) vive en Prolog (prolog/); estas tools, resources y
prompts solo consultan el motor a través del puente janus (src/motor.py).
"""

import json
import os
from typing import Any, Callable, Optional

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from .autenticacion import Autenticacion
from .motor import motor as obtener_motor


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
        "presentes": presentes or [],
        "ausentes": ausentes or [],
        "alergias": alergias or [],
        "cronicas": cronicas or [],
        "tratamiento_actual": tratamiento_actual or [],
        "candidatas": candidatas or [],
    }
    if dias_evolucion is not None:
        consulta["dias_evolucion"] = dias_evolucion
    return consulta


def _inventario_no_conectado(medicamento: str, sucursal_id: Optional[int]) -> dict:
    """Respuesta por defecto de revisar_existencias mientras no se inyecta el
    cliente MCP del servidor de Base de datos (eso llega en T3.2, issue #26)."""
    return {
        "medicamento": medicamento,
        "sucursal_id": sucursal_id,
        "disponible": None,
        "mensaje": (
            "La verificación de existencias consulta al servidor de Base de datos "
            "(:8004) con token de servicio; esa conexión se habilita en la tarea "
            "T3.2 (#26)."
        ),
    }


def crear_app(
    secreto: str,
    origenes: set[str],
    revisar_inventario: Optional[Callable[[str, Optional[int]], dict]] = None,
):
    """Construye la app ASGI de Medicina.

    revisar_inventario: función que resuelve existencias (inyectable). Por defecto
    informa que la conexión a Base de datos aún no está disponible (#26). Esto
    permite probar el servidor sin depender de otro servidor del equipo.
    """
    inventario = revisar_inventario or _inventario_no_conectado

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
    ) -> dict:
        """Razona el diagnóstico más probable a partir de los síntomas presentes y
        ausentes del paciente. Devuelve el diagnóstico, su nivel y puntaje, las
        probabilidades por enfermedad, los signos de alarma detectados y si el
        paciente requiere referencia médica. No inventa: si los datos no alcanzan,
        el diagnóstico es nulo y pide referencia."""
        resultado = obtener_motor().consultar(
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
    ) -> dict:
        """Recomienda únicamente medicamentos SEGUROS para el diagnóstico más
        probable del paciente, con su dosis de referencia del catálogo (nunca
        inventada). Devuelve también los medicamentos descartados con su motivo
        (alergia, contraindicación, edad, embarazo o interacción) y si requiere
        referencia médica. Nunca recomienda un medicamento contraindicado."""
        resultado = obtener_motor().consultar(
            _consulta(presentes, ausentes, edad, sexo, embarazo,
                      alergias, cronicas, tratamiento_actual, candidatas, dias_evolucion)
        )
        return {
            "diagnostico": resultado["diagnostico"],
            "diagnostico_nombre": resultado["diagnostico_nombre"],
            "tratamiento": resultado["tratamiento"],
            "descartados": resultado["descartados"],
            "requiere_referencia": resultado["requiere_referencia"],
        }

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
        """Verifica, para cada medicamento indicado, si es seguro para el paciente:
        revisa alergias, contraindicaciones (diagnóstico, crónicas o embarazo),
        edad mínima e interacciones con su tratamiento actual. Cada medicamento
        vuelve con 'seguro' y la lista de 'hallazgos' que lo descartarían. Acepta
        el id del catálogo (p. ej. 'ibuprofeno_400') o el principio activo."""
        consulta = {
            "medicamentos": medicamentos,
            "edad": edad,
            "embarazo": embarazo,
            "alergias": alergias or [],
            "cronicas": cronicas or [],
            "tratamiento_actual": tratamiento_actual or [],
            "candidatas": candidatas or [],
        }
        return obtener_motor().verificar(consulta)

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
        consulta = _consulta(presentes, ausentes, edad, sexo, embarazo,
                             alergias, cronicas, tratamiento_actual, candidatas, dias_evolucion)
        consulta["medicamento"] = medicamento
        return obtener_motor().sugerir(consulta)

    @mcp.tool()
    def revisar_existencias(medicamento: str, sucursal_id: Optional[int] = None) -> dict:
        """Revisa la disponibilidad de un medicamento en el inventario de la
        farmacia. Consulta al servidor de Base de datos (no decide el precio ni los
        permisos: eso lo aplica la base). La conexión real se habilita en #26."""
        return inventario(medicamento, sucursal_id)

    # ------------------------------------------------------------ RESOURCES ---

    @mcp.resource(
        "medicina://enfermedades",
        name="enfermedades",
        title="Catálogo de enfermedades",
        description="Las enfermedades que el motor puede diagnosticar, con sus síntomas cardinales.",
        mime_type="application/json",
    )
    def recurso_enfermedades() -> str:
        return json.dumps(obtener_motor().enfermedades(), ensure_ascii=False, indent=2)

    @mcp.resource(
        "medicina://medicamentos/{principio_activo}",
        name="medicamentos",
        title="Medicamentos por principio activo",
        description="Medicamentos del catálogo con ese principio activo: dosis, edad mínima, indicaciones, contraindicaciones e interacciones.",
        mime_type="application/json",
    )
    def recurso_medicamentos(principio_activo: str) -> str:
        return json.dumps(
            obtener_motor().medicamentos_por_principio(principio_activo),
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
        return json.dumps(obtener_motor().signos_alarma(), ensure_ascii=False, indent=2)

    # -------------------------------------------------------------- PROMPTS ---

    @mcp.prompt(
        name="consulta_paciente",
        title="Consulta de un paciente",
        description="Guía para atender a un paciente: diagnosticar y recomendar con seguridad, citando las reglas y refiriendo ante signos de alarma.",
    )
    def consulta_paciente(sintomas: str) -> str:
        return (
            "Eres el asistente clínico de una farmacia. Atiende esta consulta usando "
            "SOLO las tools de Medicina. Procede así:\n"
            "1. Llama a `diagnosticar` con los síntomas presentes y ausentes del paciente.\n"
            "2. Si hay signos de alarma o el motor pide referencia, recomienda acudir a "
            "valoración médica antes que cualquier medicamento.\n"
            "3. Si procede, llama a `recomendar_medicamento` y ofrece solo los medicamentos "
            "que el motor marque como seguros, con la dosis de referencia que devuelve "
            "(nunca inventes dosis).\n"
            "4. Explica tu razonamiento citando las reglas (r01..r20) que devuelve el motor.\n\n"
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
    return crear_app(os.environ.get("JWT_SECRET", ""), origenes - {""})
