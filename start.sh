#!/bin/bash

# Flask Demo App startup script
# Convenient script for starting the Flask application

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Error: Virtual environment does not exist. Please create it first with:"
    echo "python3 -m venv venv"
    exit 1
fi

# Check if app.py exists
if [ ! -f "app.py" ]; then
    echo "Error: app.py file not found"
    exit 1
fi

# Kill any running Flask applications
echo "Checking and stopping any running Flask applications..."

# Kill processes by pattern
pkill -f "python app.py" 2>/dev/null || true
pkill -f "opentelemetry-instrument" 2>/dev/null || true

# Kill any process using port 5000
echo "Checking for processes using port 5000..."
PORT_PID=$(lsof -ti:5000 2>/dev/null || true)
if [ ! -z "$PORT_PID" ]; then
    echo "Killing process $PORT_PID using port 5000..."
    kill -9 $PORT_PID 2>/dev/null || true
fi

# Wait for processes to fully terminate
sleep 2

# Double check port 5000 is free
if lsof -ti:5000 >/dev/null 2>&1; then
    echo "Warning: Port 5000 may still be in use. App startup may fail."
else
    echo "Port 5000 is now available."
fi

echo "Starting Flask Demo App with OpenTelemetry instrumentation..."
echo "============================================================="

# Activate virtual environment and start the application with OpenTelemetry
# Set environment variables to ensure console logging works properly
source venv/bin/activate && \
PYTHONUNBUFFERED=1 \
OTEL_TRACES_EXPORTER=console,otlp \
OTEL_PYTHON_DISTRO=aws_distro \
OTEL_PYTHON_CONFIGURATOR=aws_configurator \
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://xray.us-west-2.amazonaws.com/v1/traces \
OTEL_METRICS_EXPORTER=none \
OTEL_LOGS_EXPORTER=none \
OTEL_RESOURCE_ATTRIBUTES="service.name=myFlaskService" \
opentelemetry-instrument flask run
