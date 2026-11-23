FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends iputils-ping && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 5000
RUN useradd --create-home --uid 1000 appuser && mkdir -p /dane && chown -R appuser:appuser /app /dane
USER appuser
CMD ["sh", "-c", "python inicjalizuj_baze.py && python app.py"]
