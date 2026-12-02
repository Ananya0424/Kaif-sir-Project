from __future__ import annotations

import base64
import io
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from app.core.config import get_settings
from app.services.content.language_catalog import LANGUAGE_CATALOG, get_language_spec


@dataclass
class TranscriptionResult:
    text: str
    detected_language: str
    provider: str
    confidence: float
    warning: Optional[str] = None


@dataclass
class SpeechSynthesisResult:
    audio_base64: Optional[str]
    mime_type: str
    provider: str
    bcp47_locale: str
    speaking_rate: float
    pitch: float
    use_browser_tts: bool
    captions: str


class SpeechRecognitionProvider(ABC):
    @abstractmethod
    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: Optional[str] = None,
    ) -> TranscriptionResult:
        raise NotImplementedError


class LanguageDetectionProvider(ABC):
    @abstractmethod
    def detect(self, text: str, configured_regional_code: str = "pa", fallback: str = "en-IN") -> str:
        raise NotImplementedError


class TextToSpeechProvider(ABC):
    @abstractmethod
    def synthesize(
        self,
        text: str,
        language: str = "en-IN",
        speaking_rate: float = 0.92,
        pitch: float = 1.05,
    ) -> SpeechSynthesisResult:
        raise NotImplementedError


class HeuristicScriptLanguageDetector(LanguageDetectionProvider):
    """
    Detects English, Hindi, or the configured regional Indian language using
    Unicode script blocks plus Romanized Hindi/regional cues.
    """

    HINDI_ROMAN_CUES = {
        "kya", "hai", "kaise", "namaste", "kahani", "batao", "mujhe", "hum", "aap", "shabash", "hindi"
    }
    PUNJABI_ROMAN_CUES = {
        "sat", "sri", "akal", "ki", "haal", "punjabi", "dasso", "tusi"
    }

    def detect(self, text: str, configured_regional_code: str = "pa", fallback: str = "en-IN") -> str:
        cleaned = (text or "").strip()
        if not cleaned:
            return fallback

        # Check Unicode ranges for Indian scripts
        counts: dict[str, int] = {}
        for ch in cleaned:
            cp = ord(ch)
            for lang in LANGUAGE_CATALOG:
                urange = lang["unicode_range"]
                if urange and urange[0] <= cp <= urange[1]:
                    # Distinguish Marathi vs Hindi sharing Devanagari using configured regional preference
                    code = lang["code"]
                    if code == "mr" and configured_regional_code != "mr":
                        continue
                    counts[code] = counts.get(code, 0) + 1

        if counts:
            best = max(counts.items(), key=lambda item: item[1])[0]
            if best == "hi" and configured_regional_code == "mr" and "मराठी" in cleaned:
                return "mr"
            return best

        # Check explicit language switch requests in English text
        lower = cleaned.lower()
        if "in hindi" in lower or "speak hindi" in lower or "hindi mein" in lower:
            return "hi"
        reg_spec = get_language_spec(configured_regional_code)
        if f"in {reg_spec['name'].lower()}" in lower or f"speak {reg_spec['name'].lower()}" in lower:
            return configured_regional_code
        if "in english" in lower or "speak english" in lower:
            return "en-IN"

        words = set(lower.split())
        if len(words.intersection(self.HINDI_ROMAN_CUES)) >= 2:
            return "hi"
        if configured_regional_code == "pa" and len(words.intersection(self.PUNJABI_ROMAN_CUES)) >= 2:
            return "pa"

        return fallback


class OpenAIWhisperSTTProvider(SpeechRecognitionProvider):
    """In-memory OpenAI Whisper STT provider. Never persists raw audio to disk."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: Optional[str] = None,
    ) -> TranscriptionResult:
        from openai import OpenAI

        client = OpenAI(api_key=self.settings.OPENAI_API_KEY)
        audio_stream = io.BytesIO(audio_bytes)
        audio_stream.name = filename or "voice.webm"

        kwargs = {"model": self.settings.OPENAI_STT_MODEL, "file": audio_stream}
        if language_hint and language_hint != "auto":
            kwargs["language"] = language_hint.split("-")[0]

        resp = client.audio.transcriptions.create(**kwargs)
        text = (getattr(resp, "text", "") or "").strip()
        return TranscriptionResult(
            text=text,
            detected_language=language_hint or "en-IN",
            provider="openai_whisper",
            confidence=0.95 if text else 0.0,
        )


class MockSTTProvider(SpeechRecognitionProvider):
    """Graceful fallback STT provider when OpenAI credentials are not configured."""

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: Optional[str] = None,
    ) -> TranscriptionResult:
        if not audio_bytes or len(audio_bytes) < 64:
            return TranscriptionResult(
                text="",
                detected_language=language_hint or "en-IN",
                provider="mock_stt",
                confidence=0.0,
                warning="Audio clip was too short or quiet. Try holding the mic button and speaking clearly, or type your question!",
            )
        return TranscriptionResult(
            text="",
            detected_language=language_hint or "en-IN",
            provider="mock_stt",
            confidence=0.0,
            warning=(
                "Backend Whisper STT requires OPENAI_API_KEY in .env. "
                "Using browser speech recognition or text input fallback automatically!"
            ),
        )


class OpenAITTSProvider(TextToSpeechProvider):
    """Generates warm, child-friendly speech audio via OpenAI TTS API."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def synthesize(
        self,
        text: str,
        language: str = "en-IN",
        speaking_rate: float = 0.92,
        pitch: float = 1.05,
    ) -> SpeechSynthesisResult:
        from openai import OpenAI

        lang_spec = get_language_spec(language)
        if language == "en-IN":
            voice = self.settings.OPENAI_TTS_VOICE_EN_IN
        elif language == "hi":
            voice = self.settings.OPENAI_TTS_VOICE_HI
        else:
            voice = self.settings.OPENAI_TTS_VOICE_REGIONAL

        client = OpenAI(api_key=self.settings.OPENAI_API_KEY)
        speed = max(0.7, min(1.25, speaking_rate))
        audio_resp = client.audio.speech.create(
            model=self.settings.OPENAI_TTS_MODEL,
            voice=voice,
            input=text,
            speed=speed,
            response_format="mp3",
        )
        raw_bytes = audio_resp.read()
        encoded = base64.b64encode(raw_bytes).decode("ascii")
        return SpeechSynthesisResult(
            audio_base64=encoded,
            mime_type="audio/mpeg",
            provider="openai_tts",
            bcp47_locale=lang_spec["bcp47"],
            speaking_rate=speed,
            pitch=pitch,
            use_browser_tts=False,
            captions=text,
        )


class BrowserWebSpeechFallbackTTSProvider(TextToSpeechProvider):
    """
    Provider-independent fallback that directs the tablet browser to speak using
    on-device Indian English / Hindi / Regional Web Speech Synthesis voices.
    """

    def synthesize(
        self,
        text: str,
        language: str = "en-IN",
        speaking_rate: float = 0.92,
        pitch: float = 1.05,
    ) -> SpeechSynthesisResult:
        lang_spec = get_language_spec(language)
        return SpeechSynthesisResult(
            audio_base64=None,
            mime_type="text/plain",
            provider="browser_webspeech",
            bcp47_locale=lang_spec["bcp47"],
            speaking_rate=speaking_rate,
            pitch=pitch,
            use_browser_tts=True,
            captions=text,
        )


class VoiceEngine:
    """Modular Voicebot coordinator assembling pluggable STT, LangDetect, and TTS providers."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.lang_detector: LanguageDetectionProvider = HeuristicScriptLanguageDetector()
        self._openai_stt = OpenAIWhisperSTTProvider()
        self._mock_stt = MockSTTProvider()
        self._openai_tts = OpenAITTSProvider()
        self._browser_tts = BrowserWebSpeechFallbackTTSProvider()

    def get_stt_provider(self, override: Optional[str] = None) -> SpeechRecognitionProvider:
        choice = override or self.settings.STT_PROVIDER
        if choice == "mock":
            return self._mock_stt
        if choice in ("openai_whisper", "auto") and self.settings.has_openai_key:
            return self._openai_stt
        return self._mock_stt

    def get_tts_provider(self, override: Optional[str] = None) -> TextToSpeechProvider:
        choice = override or self.settings.TTS_PROVIDER
        if choice in ("browser_webspeech", "mock"):
            return self._browser_tts
        if choice in ("openai_tts", "auto") and self.settings.has_openai_key:
            return self._openai_tts
        return self._browser_tts

    def transcribe(
        self,
        audio_bytes: bytes,
        filename: str,
        language_hint: Optional[str] = None,
        provider_override: Optional[str] = None,
        configured_regional_code: str = "pa",
    ) -> TranscriptionResult:
        provider = self.get_stt_provider(provider_override)
        try:
            res = provider.transcribe(audio_bytes, filename, language_hint)
        except Exception:
            res = self._mock_stt.transcribe(audio_bytes, filename, language_hint)
        if res.text:
            res.detected_language = self.lang_detector.detect(
                res.text,
                configured_regional_code=configured_regional_code,
                fallback=language_hint or "en-IN",
            )
        return res

    def synthesize(
        self,
        text: str,
        language: str = "en-IN",
        speaking_rate: float = 0.92,
        pitch: float = 1.05,
        provider_override: Optional[str] = None,
    ) -> SpeechSynthesisResult:
        provider = self.get_tts_provider(provider_override)
        try:
            return provider.synthesize(text, language, speaking_rate, pitch)
        except Exception:
            return self._browser_tts.synthesize(text, language, speaking_rate, pitch)
