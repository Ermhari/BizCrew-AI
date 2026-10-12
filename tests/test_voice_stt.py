"""Tests for Speech-To-Text audio validation and transcription provider."""

import io
import wave
import pytest
from backend.app.voice.audio import (
    validate_audio_payload,
    save_ephemeral_audio,
    cleanup_ephemeral_audio
)
from backend.app.voice.exceptions import AudioValidationError, STTProcessingError
from backend.app.voice.stt.faster_whisper import FasterWhisperSTT


def create_dummy_wav(duration_seconds: float = 0.5) -> bytes:
    """Generates a minimal valid WAV file in memory."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * int(16000 * duration_seconds))
    return buf.getvalue()


def test_audio_validation_rejects_empty():
    with pytest.raises(AudioValidationError, match="empty"):
        validate_audio_payload(b"", filename="test.wav")


def test_audio_validation_rejects_oversized():
    huge_bytes = b"0" * (11 * 1024 * 1024)  # 11 MB > 10 MB limit
    with pytest.raises(AudioValidationError, match="exceeds maximum permitted limit"):
        validate_audio_payload(huge_bytes, filename="test.wav")


def test_audio_validation_rejects_unsupported_format():
    with pytest.raises(AudioValidationError, match="Unsupported audio format"):
        validate_audio_payload(b"some audio data", filename="audio.exe", content_type="application/octet-stream")


def test_audio_validation_accepts_valid_wav_and_webm():
    wav_bytes = create_dummy_wav(0.2)
    # Should not raise
    validate_audio_payload(wav_bytes, filename="voice.wav", content_type="audio/wav")
    validate_audio_payload(wav_bytes, filename="speech.webm", content_type="audio/webm")


def test_ephemeral_audio_lifecycle():
    wav_bytes = create_dummy_wav(0.1)
    temp_path = save_ephemeral_audio(wav_bytes, suffix=".wav")
    import os
    assert os.path.exists(temp_path)
    cleanup_ephemeral_audio(temp_path)
    assert not os.path.exists(temp_path)


def test_faster_whisper_transcribe_dummy_audio():
    stt = FasterWhisperSTT(model_size="base")
    wav_bytes = create_dummy_wav(0.5)
    result = stt.transcribe(wav_bytes, filename="dummy.wav")
    assert result is not None
    assert result.duration_seconds >= 0.0
    assert result.provider in ("faster-whisper", "audio-stream-parser")


def test_faster_whisper_rejects_empty_audio():
    stt = FasterWhisperSTT()
    with pytest.raises(STTProcessingError):
        stt.transcribe(b"", filename="empty.wav")
