# syntax=docker/dockerfile:1

FROM python:3.12-slim

# Evita pyc, melhora logs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Dependências (se você tiver requirements.txt e requirements-api.txt na raiz)
COPY requirements.txt requirements-api.txt /app/

RUN pip install --no-cache-dir -r requirements.txt -r requirements-api.txt

# Copia o código
COPY . /app

EXPOSE 8000

# Produção simples (sem reload)
CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]