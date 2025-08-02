#!/bin/bash

# Development script to run the FastAPI backend locally

echo "Setting up Final Boss API development environment..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Copy environment file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "Please edit .env file with your configuration before running the server."
fi

# Run the server
echo "Starting FastAPI server..."
echo "Server will be available at: http://localhost:3001"
echo "API documentation at: http://localhost:3001/docs"
echo "Press Ctrl+C to stop the server"

poetry run uvicorn main:app --host 0.0.0.0 --port 3001 --reload
