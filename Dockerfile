FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/home/app/.cache/huggingface
WORKDIR /app
RUN useradd --create-home --uid 10001 app
COPY requirements.txt requirements.lock.txt ./
RUN pip install --no-cache-dir torch==2.16.0+cpu --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -c requirements.lock.txt -r requirements.txt
COPY backend ./backend
COPY src/__init__.py src/embeddings.py src/generate_synthetic_candidates.py ./src/
COPY scripts/__init__.py scripts/retention.py ./scripts/
COPY app.py alembic.ini ./
RUN mkdir -p /home/app/.cache/huggingface && chown -R app:app /home/app /app
USER app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app:app --host 0.0.0.0 --port 8000 --no-access-log"]
