# Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Render가 PORT 환경변수를 내려줌. 없으면 8000
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn server:asgi --host 0.0.0.0 --port ${PORT:-8000}"]
