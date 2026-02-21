#!/bin/bash


# Detect the local IP address dynamically using Python
DETECTED_IP=$(python -c "import socket; s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80)); print(s.getsockname()[0]); s.close()")
HOST_IP=${1:-$DETECTED_IP}

# Load environment variables from .env file
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
    echo "✅ Environment variables loaded from .env"
else
    echo "⚠️  .env file not found"
fi

echo "🔍 Hosting on http://$HOST_IP:3000"
echo "📜 Swagger docs available at http://$HOST_IP:3000/docs"

# Run the FastAPI app
python -m uvicorn main:app --host "$HOST_IP" --port 3000 --reload
