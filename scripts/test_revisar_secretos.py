"""Las credenciales falsas se arman al vuelo para no marcar este archivo."""

import base64
import hashlib
import hmac

import pytest

from revisar_secretos import SECRETO_DE_PRACTICA, revisar

RELLENO = "A1b2" * 12


def diff(ruta, *lineas, desde=1):
    cuerpo = "".join(f"+{linea}\n" for linea in lineas)
    return (
        f"diff --git a/{ruta} b/{ruta}\n--- /dev/null\n+++ b/{ruta}\n"
        f"@@ -0,0 +{desde},{len(lineas)} @@\n{cuerpo}"
    )


@pytest.mark.parametrize(
    "secreto",
    [
        "sk-or-v1-" + RELLENO,
        "gsk_" + RELLENO,
        "AIza" + RELLENO[:35],
        "GOCSPX-" + RELLENO,
        "ghp_" + RELLENO,
        "AKIA" + "ABCD" * 4,
        "tskey-" + RELLENO,
        "-----BEGIN " + "PRIVATE KEY-----",
        ".".join(["eyJ" + RELLENO, "eyJ" + RELLENO, RELLENO]),
    ],
)
def test_detecta_credenciales_conocidas(secreto):
    ((ruta, linea, _),) = revisar(diff("app/x.py", "a = 1", f'k = "{secreto}"', desde=7))
    assert (ruta, linea) == ("app/x.py", 8)


@pytest.mark.parametrize(
    "linea",
    [
        "JWT_SECRET=" + RELLENO,
        "ROBOTIN_AUTH_PASSWORD='clave-real'",
        "export OPENROUTER_API_KEY=abc123",
    ],
)
def test_detecta_valores_en_un_env_de_ejemplo(linea):
    assert len(revisar(diff(".env.example", linea))) == 1


@pytest.mark.parametrize(
    "linea",
    [
        "ROBOTIN_AUTH_PASSWORD=",
        "JWT_SECRET=cambiar_por_un_secreto_largo",
        "JWT_EXPIRA_MINUTOS=10",
        "POSTGRES_PASSWORD=${POSTGRES_PASSWORD}",
        "GOOGLE_CREDENTIALS_FILE=   # ruta fuera del repo",
    ],
)
def test_acepta_valores_vacios_o_de_relleno(linea):
    assert revisar(diff(".env.example", linea)) == []


def test_acepta_los_tokens_firmados_con_el_secreto_de_practica():
    firmado = "eyJ" + RELLENO + ".eyJ" + RELLENO
    digest = hmac.new(SECRETO_DE_PRACTICA, firmado.encode(), hashlib.sha256).digest()
    token = firmado + "." + base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    assert revisar(diff("docs/x.md", f"| cliente | `{token}` |")) == []


def test_un_env_real_no_se_versiona():
    assert revisar(diff("despliegue/.env", "PUERTO=1"))[0][2] == "archivo .env versionado"


def test_ignora_codigo_normal_y_lineas_borradas():
    normal = diff(
        "app/x.py",
        'clave = os.environ["GROQ_API_KEY"]',
        "task-force-de-nombre-muy-largo-que-no-es-clave",
        'PASSWORD = "local-test-postgres"',
    )
    borrado = (
        "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1 +0,0 @@\n-gsk_" + RELLENO + "\n"
    )
    assert revisar(normal) == [] and revisar(borrado) == []


def test_quita_el_prefijo_del_ci():
    texto = diff("nuevo/app/x.py", "gsk_" + RELLENO)
    assert revisar(texto, "b/nuevo/")[0][0] == "app/x.py"
