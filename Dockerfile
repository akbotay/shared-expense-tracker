FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY frontend frontend
COPY docker/entrypoint.py docker/entrypoint.py
RUN useradd --system app && mkdir data && chown app data
USER app
WORKDIR /app/backend
EXPOSE 8000
ENTRYPOINT ["python", "/app/docker/entrypoint.py"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
