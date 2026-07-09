FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy frontend source
COPY frontend/ .

# Uploads directory persisted via volume mount
RUN mkdir -p uploads

EXPOSE 5000

CMD ["python", "app.py"]
