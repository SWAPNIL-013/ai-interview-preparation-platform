"""
Speech-to-Text service using faster-whisper (local, no API key needed).
Model is loaded once at import time to avoid reloading per request.
Falls back gracefully if faster-whisper is not installed.
"""

_model = None


def _get_model():
    global _model
    if _model is None:
        try:
            from faster_whisper import WhisperModel
            # "base" is fast and accurate enough for interview transcription
            _model = WhisperModel("base", device="cpu", compute_type="int8")
            print("✅ Whisper STT model loaded.")
        except ImportError:
            print("⚠️  faster-whisper not installed. STT will return empty string.")
            _model = "unavailable"
    return _model


def speech_to_text(audio_path: str) -> str:
    """
    Transcribe an audio file and return the text.
    Supports wav, mp3, m4a, webm, ogg.
    """
    model = _get_model()
    if model == "unavailable":
        return ""

    try:
        segments, _info = model.transcribe(audio_path, beam_size=5)
        return " ".join(seg.text.strip() for seg in segments).strip()
    except Exception as e:
        print(f"STT error: {e}")
        return ""