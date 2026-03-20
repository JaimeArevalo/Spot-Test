#!/bin/bash

echo "Starting Ollama initialization..."

# Start Ollama server in background
ollama serve &

# Wait for Ollama to be ready using ollama list command
echo "Waiting for Ollama to be ready..."
until ollama list > /dev/null 2>&1; do
  echo "Still waiting for Ollama..."
  sleep 3
done

echo "Ollama is ready! Pulling model gemma2:2b..."
ollama pull gemma2:2b

echo "Model pulled successfully. Warming up model..."
ollama run gemma2:2b "Hello, this is a warmup message." > /dev/null 2>&1 &

echo "Ollama setup complete and ready to serve requests!"

# Keep the container running
wait