FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml requirements.txt README.md ./
COPY tldr_rag ./tldr_rag

RUN pip install --no-cache-dir .

ENTRYPOINT ["tldr-rag"]
CMD ["--help"]
