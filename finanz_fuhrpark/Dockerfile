FROM alpine:3.22
RUN apk add --no-cache python3 py3-cryptography
WORKDIR /app
COPY server.py index.html /app/
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8099
CMD ["python3", "/app/server.py"]
