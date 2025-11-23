# Minimal Dockerfile for Pixtral
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential gcc git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . /app

# Expose common pixtral agent port(s)
EXPOSE 5001 5002 5003 5004 5005 5006

# Environment
ENV PYTHONUNBUFFERED=1

# Default command: start agent API (adjust if you prefer another entrypoint)
CMD ["python", "agent_api_endpoint.py"]
