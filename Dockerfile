# Stage 1: Build React + Vite Web UI
FROM node:22-alpine AS web-builder
WORKDIR /build/apps/pandora-web
COPY apps/pandora-web/package*.json ./
RUN npm ci
COPY apps/pandora-web ./
RUN npm run build

# Stage 2: Runtime Python Core + Web UI + MCP Streamable HTTP (:4305)
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV PANDORA_VAULT=/data/vault

COPY services/pandora-core ./services/pandora-core
COPY contracts ./contracts
COPY brand ./brand
COPY --from=web-builder /build/apps/pandora-web/dist ./apps/pandora-web/dist

RUN mkdir -p /data/vault
EXPOSE 4305

CMD ["python", "services/pandora-core/run_http.py", "--vault", "/data/vault", "--host", "0.0.0.0", "--port", "4305"]
