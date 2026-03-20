import time
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import shutil
import os
import uuid

from utils.transcriber import transcriber
from utils.extractor import extractor
from utils.spot import SpotCommandClient

app = FastAPI(
    title="Spot",
    version="1.0.0",
    openapi_version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Or specify domains: ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.post("/audio")
async def transcribe_audio(audio: UploadFile = File(...)):
    start_total = time.time()

    try:
        # Save temporary file
        start_save = time.time()
        ext = os.path.splitext(audio.filename)[-1]
        temp_filename = f"{uuid.uuid4()}{ext}"
        temp_path = os.path.join(UPLOAD_DIR, temp_filename)

        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(audio.file, buffer)
        end_save = time.time()
        print(f"[LOG] Saved file in {end_save - start_save:.3f} seconds")

        # Transcription
        start_transcribe = time.time()
        text, lang, prob = await transcriber.transcribe(temp_path)
        end_transcribe = time.time()
        print(f"[LOG] Transcription in {end_transcribe - start_transcribe:.3f} seconds")

        # Command extraction
        start_extract = time.time()
        commands = extractor.extract_commands(text)
        end_extract = time.time()
        print(f"[LOG] Command extraction in {end_extract - start_extract:.3f} seconds")


        if commands == "OLLAMA_CONNECTION_ERROR":
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Error extracting commands: Failed to connect to Ollama. Please check that Ollama is downloaded, running and accessible. https://ollama.com/download"
                }
            )

        if not commands:
            return JSONResponse(
                status_code=200,
                content={
                    "status": "no_command_sent",
                    "commands": [],
                    "server_response": "No commands were sent to Spot because no valid commands could be matched from the instruction."
                }
            )

        # Send commands to Spot
        spot_client = SpotCommandClient(
            hostname=os.getenv("SPOT_SERVER_HOST", "localhost"),
            port=int(os.getenv("SPOT_SERVER_PORT", "50051"))
        )

        if spot_client.connect():
            responses = spot_client.send_multiple_commands(commands)
            spot_client.disconnect()

            formatted_responses = [
                f"{i+1}. {cmd}: {resp}" for i, (cmd, resp) in enumerate(zip(commands, responses))
            ]

            return JSONResponse(
                status_code=200,
                content={
                    "status": "success",
                    "commands": commands,
                    "server_response": " | ".join(formatted_responses),
                    "individual_responses": responses
                }
            )
        else:
            return JSONResponse(status_code=500, content={"error": "Failed to connect to Spot server"})

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

    finally:
        # Delete temporary file
        start_delete = time.time()
        if os.path.exists(temp_path):
            os.remove(temp_path)
        end_delete = time.time()
        print(f"[LOG] Deleted file in {end_delete - start_delete:.3f} seconds")

        end_total = time.time()
        print(f"[LOG] Total endpoint time: {end_total - start_total:.3f} seconds")
