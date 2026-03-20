# Spot Voice Command Simulator

A simulation system for testing voice commands on Boston Dynamics' Spot robot. This repository contains a server that simulates command execution and a client application that processes voice commands via API.

## Software Components

### Server (`command_executor_service.py`)

- gRPC service simulating Spot command execution
- Built using bosdyn SDK
- Supported commands: sit down, get up, walk, jump, turn left, turn right, run, bow, spin, wave, crawl, stretch, lay down, stop, look around, wiggle, dance

### Client (`app.py`)

- FastAPI application with audio processing capabilities
- Features:
  - Audio file upload endpoint
  - Speech-to-text transcription
  - Command extraction using NLP
  - gRPC communication with Spot server

### Dependencies

**Server Requirements (`requirements.server.txt`):**

```plaintext
bosdyn-client
bosdyn-mission
```

**Client Requirements (`requirements.client.txt`):**

```plaintext
fastapi
uvicorn[standard]
faster-whisper
python-multipart
ollama
grpcio
bosdyn-client
bosdyn-mission
```

### Supporting Utilities

- `spot.py`: gRPC client for Spot command server
- `transcriber.py`: Audio transcription module
- `extractor.py`: Command extraction logic

## Docker Deployment

1. **Build and start all services:**

```bash
docker-compose up --build
```

2. **Access the client API:**

- Endpoint: `http://localhost:5050/audio`
- Swagger UI: `http://localhost:5050/docs` (Interactive API documentation)
- Use POST requests with audio files to test voice commands

3. **Service Ports:**

- Client: 5050 (mapped to 5000 internally)
- Server: 50051
- Ollama: 11434

4. **Ollama Initialization:**

- The Ollama service automatically initializes with required models
- Initialization script: `ollama/ollama-init.sh`

The system will be fully operational after containers start. No manual environment setup required.

## Directory Structure

```
├── base-images/
│   ├── Dockerfile.client.base
│   └── Dockerfile.server.base
├── client/
│   ├── app.py
│   └── utils/
│       ├── extractor.py
│       ├── spot.py
│       ├── transcriber.py
│       └── spot_commands.txt
├── ollama/
│   └── ollama-init.sh
├── server/
│   └── command_executor_service.py
├── docker-compose.yml
├── Dockerfile.client
├── Dockerfile.server
├── requirements.client.txt
├── requirements.server.txt
└── README.md
```

## Troubleshooting

### 1. Ollama Connection Errors

```bash
Error: "Failed to connect to Ollama"
```

- **Solution**: Verify Ollama service is running:
  ```bash
  docker logs spot-test-ollama-1
  ```
- Ensure models are initialized in `ollama/ollama-init.sh`

### 2. Port Conflicts

```bash
Address already in use
```

- **Solution**: Stop services using ports 5050, 50051, or 11434
  ```bash
  netstat -ano | findstr :<PORT>
  taskkill /PID <PID> /F
  ```

### 3. Audio Processing Failures

```bash
Transcription/command extraction failed
```

- Check client logs:
  ```bash
  docker logs spot-test-client-1
  ```
- Verify audio file format (supports: wav, mp3, flac)

### 4. Spot Server Connection Issues

```bash
gRPC connection failed
```

- Verify server container is running:
  ```bash
  docker ps --filter name=server
  ```
- Check server logs:
  ```bash
  docker logs spot-test-server-1
  ```

## Diagram

<img src="./diagram.png" alt="System Architecture Diagram" style="max-width: 100%; height: auto; max-height: 1000px;">
