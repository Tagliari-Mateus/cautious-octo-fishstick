# Imagem da API de pré-dimensionamento fotovoltaico.
# Inclui as bibliotecas nativas exigidas pelo WeasyPrint (Pango/HarfBuzz) para a
# geração do memorial de cálculo em PDF (RF11).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libharfbuzz0b \
        libharfbuzz-subset0 \
        libffi8 \
        libjpeg62-turbo \
        libopenjp2-7 \
        shared-mime-info \
        fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Instala as dependências antes de copiar o código para aproveitar o cache de camadas.
COPY pyproject.toml README.md ./
RUN mkdir -p app && touch app/__init__.py \
 && pip install --upgrade pip \
 && pip install -e ".[dev]"

COPY . .

# Executa como usuário sem privilégios.
RUN useradd --create-home --uid 1000 appuser \
 && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
