FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for DYMO USB communication and CUPS integration
RUN apt-get update && apt-get install -y --no-install-recommends \
    libusb-1.0-0 \
    libusb-1.0-0-dev \
    cups \
    cups-client \
    libcups2 \
    libcups2-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . /app

EXPOSE 8001

CMD ["python", "app.py"]
