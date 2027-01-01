FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 BIND_HOST=0.0.0.0
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock && useradd -m procure && mkdir runtime && chown procure runtime
COPY backend backend
COPY mcp_servers mcp_servers
COPY database database
COPY data data
COPY frontend/dist frontend/dist
USER procure
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
