FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
COPY public/ public/
ENV PYTHONDONTWRITEBYTECODE=1
EXPOSE 8099
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","8099","--no-proxy-headers","--no-access-log"]
