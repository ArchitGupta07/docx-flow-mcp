# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MCP_TRANSPORT=http \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8000 \
    FILES_DIR=/data/files \
    OUTPUT_DIR=/data/output

RUN groupadd -r app && useradd -r -g app app \
 && mkdir -p /data/files /data/output && chown -R app:app /data

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

USER app
VOLUME ["/data/files", "/data/output"]
EXPOSE 8000

CMD ["docx-flow-mcp"]
