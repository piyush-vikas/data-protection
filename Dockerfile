FROM python:3.11-slim
 
WORKDIR /app
 
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080
 
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*
 
 
COPY requirements.txt .
 
 
RUN pip install --no-cache-dir --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
 
 
COPY . .
 
RUN useradd -u 10001 -m appuser
USER appuser
 
CMD ["waitress-serve", "--host=0.0.0.0", "--port=8080", "app:app"]
