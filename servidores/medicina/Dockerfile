FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system medicina && useradd --system --gid medicina --uid 10001 medicina

COPY --chown=medicina:medicina src servidores/medicina/src
USER medicina

EXPOSE 8001
CMD ["python", "-m", "uvicorn", "servidores.medicina.src.servidor:desde_entorno", "--factory", "--host", "0.0.0.0", "--port", "8001"]
