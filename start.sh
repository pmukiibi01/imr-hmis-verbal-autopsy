#!/bin/bash
# IMR System Startup Script

echo "Starting Integrated Mortality Review (IMR) System..."
echo "=================================================="

# Create necessary directories
mkdir -p data output logs

# Check if Docker is available
if command -v docker &> /dev/null; then
    echo "Docker found. Starting with Docker Compose..."
    
    # Build and start services
    docker-compose up --build -d
    
    echo ""
    echo "Services started successfully!"
    echo "=============================="
    echo "Main Application: http://localhost:8000"
    echo "RStudio (optional): http://localhost:8787"
    echo "  - Username: rstudio"
    echo "  - Password: imr2024"
    echo ""
    echo "To stop services: docker-compose down"
    echo "To view logs: docker-compose logs -f"
    
else
    echo "Docker not found. Please install Docker to run this application."
    echo "Alternatively, you can run the Python application directly:"
    echo "  python3 app.py"
    echo ""
    echo "Note: R dependencies will need to be installed separately."
    exit 1
fi