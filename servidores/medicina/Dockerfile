FROM python:3.11-slim-trixie

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN apt-get update \
    && apt-get install -y --no-install-recommends swi-prolog-nox build-essential pkg-config \
    && pip install --no-cache-dir -r requirements.txt janus-swi==1.5.3 \
    && apt-get purge -y --auto-remove build-essential pkg-config \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system medicina && useradd --system --gid medicina --uid 10001 medicina

COPY --chown=medicina:medicina src servidores/medicina/src
COPY --chown=medicina:medicina prolog servidores/medicina/prolog
USER medicina

RUN python -c 'from servidores.medicina.src.motor import MotorMedicina; assert MotorMedicina().enfermedades()'

EXPOSE 8001
CMD ["python", "-m", "uvicorn", "servidores.medicina.src.servidor:desde_entorno", "--factory", "--host", "0.0.0.0", "--port", "8001"]
