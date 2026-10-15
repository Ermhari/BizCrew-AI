"""Voice module exception definitions."""

class VoiceError(Exception):
    """Base exception for voice interface operations."""
    pass


class STTProcessingError(VoiceError):
    """Raised when speech-to-text transcription fails."""
    pass


class AudioValidationError(STTProcessingError):
    """Raised when uploaded audio is empty, corrupted, or exceeds size limits."""
    pass


class EmptyAudioError(AudioValidationError):
    """Raised when uploaded audio contains no audio data or purely silence."""
    pass


class STTModelUnavailableError(STTProcessingError):
    """Raised when the STT model weights or engine are unavailable or initialization times out."""
    pass


class STTTimeoutError(STTProcessingError):
    """Raised when speech transcription operation exceeds allowed timeout."""
    pass


class TTSProcessingError(VoiceError):
    """Raised when text-to-speech synthesis fails."""
    pass


class TTSTimeoutError(TTSProcessingError):
    """Raised when text-to-speech synthesis times out."""
    pass


class UnauthorizedVoiceApprovalError(VoiceError):
    """Raised when an unauthenticated or non-owner caller attempts approval via voice."""
    pass
