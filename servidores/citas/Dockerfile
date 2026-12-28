FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system citas && useradd --system --gid citas --uid 10001 citas

COPY --chown=citas:citas src servidores/citas/src
USER citas

EXPOSE 8005
CMD ["python", "-m", "uvicorn", "servidores.citas.src.servidor:desde_entorno", "--factory", "--host", "0.0.0.0", "--port", "8005"]
