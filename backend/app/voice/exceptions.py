"""Voice module exception definitions."""

class VoiceError(Exception):
    """Base exception for voice interface operations."""
    pass


class AudioValidationError(VoiceError):
    """Raised when uploaded audio is empty, corrupted, or exceeds size limits."""
    pass


class STTProcessingError(VoiceError):
    """Raised when speech-to-text transcription fails."""
    pass


class TTSProcessingError(VoiceError):
    """Raised when text-to-speech synthesis fails."""
    pass


class UnauthorizedVoiceApprovalError(VoiceError):
    """Raised when an unauthenticated or non-owner caller attempts approval via voice."""
    pass
