FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY mirror.py .
COPY config.json .

RUN mkdir -p /app/tmp

CMD ["python3", "-u", "mirror.py"]
