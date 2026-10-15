"""Audio processing, validation, and ephemeral storage helpers."""

import os
import tempfile
from typing import Tuple
from backend.app.core.config import settings
from backend.app.voice.exceptions import AudioValidationError, EmptyAudioError

SUPPORTED_AUDIO_EXTENSIONS = {".wav", ".webm", ".mp3", ".ogg", ".m4a"}
SUPPORTED_MIME_TYPES = {
    "audio/wav", "audio/x-wav", "audio/webm", "audio/mpeg", 
    "audio/mp3", "audio/ogg", "audio/mp4", "audio/x-m4a"
}


def validate_audio_payload(audio_bytes: bytes, filename: str = "audio.wav", content_type: str = "audio/wav") -> None:
    """Validates uploaded audio payload size, format, and content integrity."""
    if not audio_bytes or len(audio_bytes) == 0:
        raise EmptyAudioError("Audio payload is empty (0 bytes).")

    max_bytes = getattr(settings, "VOICE_MAX_AUDIO_BYTES", 10 * 1024 * 1024)
    if len(audio_bytes) > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise AudioValidationError(f"Audio file size exceeds maximum permitted limit of {max_mb:.1f} MB.")

    ext = os.path.splitext(filename)[1].lower() if filename else ".wav"
    if ext and ext not in SUPPORTED_AUDIO_EXTENSIONS and content_type not in SUPPORTED_MIME_TYPES:
        raise AudioValidationError(f"Unsupported audio format '{ext}'. Allowed: {', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}")

    # Check for truncated or corrupt wav files
    if (ext == ".wav" or content_type in ("audio/wav", "audio/x-wav")) and len(audio_bytes) < 44:
        raise AudioValidationError("Audio file is corrupted or too short for a valid WAV header.")
    if (ext == ".wav" or content_type in ("audio/wav", "audio/x-wav")) and not audio_bytes.startswith(b"RIFF"):
        raise AudioValidationError("Audio header is malformed or invalid WAV container.")


def save_ephemeral_audio(audio_bytes: bytes, suffix: str = ".wav") -> str:
    """Saves audio bytes to an ephemeral temporary file and returns its path."""
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        temp_file.write(audio_bytes)
        temp_file.flush()
        return temp_file.name
    finally:
        temp_file.close()


def cleanup_ephemeral_audio(file_path: str) -> None:
    """Safely cleans up ephemeral audio file if it exists."""
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception:
            pass
