"""
Avi Voice Engine
Speech-to-Text: OpenAI Whisper (runs locally, free)
Text-to-Speech: gTTS (Google TTS, free) + pyttsx3 (offline fallback)
Supports: Telugu, English, Tenglish, Hindi
"""

import os
import asyncio
import tempfile
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

class AviVoice:
    def __init__(self):
        self.voice_dir = Path("./data/voice_cache")
        self.voice_dir.mkdir(parents=True, exist_ok=True)
        self.enabled = os.getenv("VOICE_ENABLED", "true").lower() == "true"
        self.default_lang = os.getenv("VOICE_LANGUAGE", "te")
        self._whisper_model = None
        print("✅ Voice Engine ready — Telugu + English TTS/STT")

    def _load_whisper(self):
        """Load Whisper model lazily"""
        if self._whisper_model is None:
            try:
                import whisper
                # Use 'base' model — fast, runs on CPU, good for Telugu+English
                self._whisper_model = whisper.load_model("base")
                print("   Whisper model loaded")
            except ImportError:
                print("⚠️  Whisper not installed. Run: pip install openai-whisper")
                self._whisper_model = None
        return self._whisper_model

    async def transcribe(self, audio_bytes: bytes, language: str = None) -> str:
        """
        Transcribe audio bytes to text using Whisper.
        Handles Telugu, English, Tenglish automatically.
        """
        if not audio_bytes:
            return ""

        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        try:
            model = self._load_whisper()
            if model is None:
                return "Voice transcription unavailable — install whisper"

            # Run in thread pool to not block async
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: model.transcribe(
                    tmp_path,
                    language=language or "te",  # Telugu first
                    task="transcribe",
                    fp16=False  # CPU compatible
                )
            )
            return result.get("text", "").strip()
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    async def transcribe_file(self, audio_path: str, language: str = "te") -> str:
        """Transcribe an audio file"""
        with open(audio_path, "rb") as f:
            return await self.transcribe(f.read(), language)

    async def speak(self, text: str, lang: str = None, output_path: str = None) -> str:
        """
        Convert text to speech.
        Returns path to generated MP3 file.
        """
        lang = lang or self.default_lang
        if output_path is None:
            import hashlib
            hash_key = hashlib.md5(f"{text}{lang}".encode()).hexdigest()[:8]
            output_path = str(self.voice_dir / f"avi_speech_{hash_key}.mp3")

        # Check cache
        if Path(output_path).exists():
            return output_path

        success = await self._gtts_speak(text, lang, output_path)
        if not success:
            await self._pyttsx3_speak(text, output_path)

        return output_path

    async def _gtts_speak(self, text: str, lang: str, output_path: str) -> bool:
        """Google TTS — online, high quality, free"""
        try:
            from gtts import gTTS
            # Map language codes
            lang_map = {
                "te": "te",       # Telugu
                "en": "en",       # English
                "tenglish": "te", # Tenglish uses Telugu TTS
                "hi": "hi",       # Hindi
                "ta": "ta",       # Tamil
                "kn": "kn",       # Kannada
            }
            tts_lang = lang_map.get(lang, "en")

            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: gTTS(text=text, lang=tts_lang, slow=False).save(output_path)
            )
            return True
        except Exception as e:
            print(f"   gTTS error: {e}")
            return False

    async def _pyttsx3_speak(self, text: str, output_path: str) -> bool:
        """Offline TTS fallback using pyttsx3"""
        try:
            import pyttsx3
            loop = asyncio.get_event_loop()

            def _speak():
                engine = pyttsx3.init()
                engine.setProperty("rate", 160)
                engine.setProperty("volume", 1.0)
                engine.save_to_file(text, output_path.replace(".mp3", ".wav"))
                engine.runAndWait()

            await loop.run_in_executor(None, _speak)
            return True
        except Exception as e:
            print(f"   pyttsx3 error: {e}")
            return False

    def get_supported_languages(self):
        return {
            "te": "Telugu",
            "en": "English",
            "hi": "Hindi",
            "ta": "Tamil",
            "kn": "Kannada",
            "tenglish": "Tenglish (Telugu+English mix)"
        }
