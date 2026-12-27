"""Modelo de lenguaje elegido por configuración (LLM_PROVEEDOR y LLM_MODELO)."""

import os
from collections.abc import Mapping

import truststore
from langchain_core.language_models import BaseChatModel

# Usa los certificados del sistema: algunos antivirus o proxies inspeccionan HTTPS
# con un certificado propio. La verificación sigue activa.
truststore.inject_into_ssl()

CLAVES = {
    "groq": "GROQ_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "cloudflare": "CF_API_TOKEN",
}


def _crear(proveedor: str, nombre: str, entorno: Mapping[str, str]) -> BaseChatModel:
    if not nombre:
        raise ValueError("Falta configurar LLM_MODELO.")
    if proveedor == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=nombre,
            base_url=entorno.get("OLLAMA_URL") or "http://localhost:11434",
            # El contexto por defecto de Ollama no alcanza para todas las tools.
            num_ctx=int(entorno.get("OLLAMA_NUM_CTX") or 8192),
            temperature=0,
        )
    if proveedor not in CLAVES:
        raise ValueError("LLM_PROVEEDOR debe ser ollama, groq, gemini, openrouter o cloudflare.")
    clave = entorno.get(CLAVES[proveedor], "")
    if not clave:
        raise ValueError(f"Falta configurar {CLAVES[proveedor]}.")
    if proveedor == "openrouter":
        # El proyecto no permite servicios de pago.
        if not nombre.endswith(":free"):
            raise ValueError("Con OpenRouter solo se permiten modelos ':free'.")
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=nombre,
            base_url="https://openrouter.ai/api/v1",
            api_key=clave,
            temperature=0,
            timeout=60,
            max_retries=1,
        )
    if proveedor == "cloudflare":
        # Workers AI expone una API compatible con OpenAI por cuenta.
        cuenta = entorno.get("CF_ACCOUNT_ID", "")
        if not cuenta:
            raise ValueError("Falta configurar CF_ACCOUNT_ID.")
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=nombre,
            base_url=f"https://api.cloudflare.com/client/v4/accounts/{cuenta}/ai/v1",
            api_key=clave,
            temperature=0,
            timeout=60,
            max_retries=1,
        )
    if proveedor == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(model=nombre, api_key=clave, temperature=0, timeout=60)
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=nombre, google_api_key=clave, temperature=0, timeout=60
    )


def crear_modelos(
    entorno: Mapping[str, str] | None = None,
) -> tuple[BaseChatModel, BaseChatModel | None]:
    """Modelo principal y, si hay LLM_RESPALDO_MODELO, el respaldo local."""
    entorno = os.environ if entorno is None else entorno
    proveedor = (entorno.get("LLM_PROVEEDOR") or "ollama").strip().lower()
    principal = _crear(proveedor, entorno.get("LLM_MODELO", ""), entorno)
    nombre = entorno.get("LLM_RESPALDO_MODELO", "")
    if proveedor == "ollama" or not nombre:
        return principal, None
    return principal, _crear("ollama", nombre, entorno)
