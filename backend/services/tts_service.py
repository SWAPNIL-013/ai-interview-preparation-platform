# """
# Text-to-Speech service using ElevenLabs API.
# Returns base64-encoded MP3 audio string, or None on failure.
# """
# import base64
# import requests
# import sys, os
# sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# from config.config import ELEVENLABS_API_KEY

# VOICE_ID = "oO7sLA3dWfQXsKeSAjpA"   # change to any ElevenLabs voice ID you prefer
# MODEL_ID  = "eleven_multilingual_v2"


# def generate_tts(text: str) -> str | None:
#     """
#     Call ElevenLabs TTS API and return base64-encoded MP3.
#     Returns None if the API call fails or key is not set.
#     """
#     if not ELEVENLABS_API_KEY:
#         print("⚠️  ELEVENLABS_API_KEY not set. Skipping TTS.")
#         return None

#     url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
#     headers = {
#         "xi-api-key": ELEVENLABS_API_KEY,
#         "Content-Type": "application/json",
#     }
#     payload = {
#         "text": text[:500],       # ElevenLabs free tier limit
#         "model_id": MODEL_ID,
#         "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
#     }

#     try:
#         resp = requests.post(url, json=payload, headers=headers, timeout=15)
#         if resp.status_code == 200:
#             return base64.b64encode(resp.content).decode("utf-8")
#         else:
#             print(f"ElevenLabs TTS error {resp.status_code}: {resp.text[:200]}")
#             return None
#     except Exception as e:
#         print(f"ElevenLabs TTS exception: {e}")
#         return None
"""
Text-to-Speech service using Edge TTS (FREE).
Returns base64-encoded MP3 audio string, or None on failure.
"""

import base64
import asyncio
import edge_tts


# Choose a good voice
VOICE = "en-US-JennyNeural"   
# Other options:
# "en-IN-NeerjaNeural" (female)
# "en-US-GuyNeural"
# "en-GB-SoniaNeural"


async def _generate_audio(text: str) -> bytes:
    communicate = edge_tts.Communicate(text=text[:1000], voice=VOICE)
    
    audio_bytes = b""
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]
    
    return audio_bytes


def generate_tts(text: str) -> str | None:
    """
    Generate TTS using Edge TTS and return base64 MP3.
    """
    try:
        audio_bytes = asyncio.run(_generate_audio(text))
        return base64.b64encode(audio_bytes).decode("utf-8")
    except Exception as e:
        print(f"Edge TTS error: {e}")
        return None