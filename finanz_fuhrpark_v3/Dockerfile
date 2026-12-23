FROM node:24-alpine AS web
WORKDIR /ui
COPY ui/package*.json ./
RUN npm ci --no-audit --no-fund
COPY ui/ ./
RUN npm run build
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py editor.html bridge.js ./
COPY --from=web /ui/dist ./dist
ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 8099
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8099","--no-proxy-headers","--no-access-log"]
