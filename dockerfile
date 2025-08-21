FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create tables at container startup
CMD ["sh", "-c", "python -c 'from backend.database import Base, engine; import backend.models; Base.metadata.create_all(bind=engine)' && gunicorn -w 3 -k uvicorn.workers.UvicornWorker backend.main:app --bind 0.0.0.0:8000"]