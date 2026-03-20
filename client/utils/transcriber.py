import time
import os
import asyncio
from faster_whisper import WhisperModel
from concurrent.futures import ThreadPoolExecutor

class WhisperTranscriber:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(WhisperTranscriber, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, model_size="base", device="cpu", compute_type="int8", language="en"):
        if self._initialized:
            return  

        start_load = time.time()
        self.language = language
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
            cpu_threads=os.cpu_count(),
            num_workers=1
        )
        self.executor = ThreadPoolExecutor(max_workers=2)
        end_load = time.time()
        print(f"[Whisper] Model loaded in {end_load - start_load:.2f} seconds")

        self._initialized = True

    def _transcribe_sync(self, audio_path: str):
        segments, info = self.model.transcribe(
            audio_path,
            beam_size=5,
            language=self.language,
            condition_on_previous_text=False,
            temperature=0.0,
            vad_filter=True,
            word_timestamps=False,
            without_timestamps=True,
            initial_prompt=None
        )
        full_text = " ".join(segment.text for segment in segments)
        return full_text.strip(), info.language, info.language_probability

    async def transcribe(self, audio_path: str):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(self.executor, self._transcribe_sync, audio_path)
    
transcriber = WhisperTranscriber()