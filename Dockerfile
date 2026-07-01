# AI7 Digital Bioreactor - Production Dockerfile
# Base image with Python and Torch support
FROM python:3.9-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Installation of system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Create directories for persistent data
RUN mkdir -p data/raw data/processed data/audits

# Expose port (for future API/Dashboard)
EXPOSE 8000

# Default command: Run the V3 Experiment
CMD ["python", "main_v3.py"]
