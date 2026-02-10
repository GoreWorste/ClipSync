# Образ только для сервера синхронизации ClipSync (API + WebSocket)
FROM python:3.12-slim

WORKDIR /app

# Зависимости сервера
COPY requirements-server.txt .
RUN pip install --no-cache-dir -r requirements-server.txt

# Код сервера
COPY server/ ./server/

# Запуск API на 8000 порту
EXPOSE 8000
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8000"]
