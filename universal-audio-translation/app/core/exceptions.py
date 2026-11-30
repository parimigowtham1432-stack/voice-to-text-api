"""Domain-specific exceptions for universal audio translation."""


class AudioTranslationException(Exception):
    """Base exception for audio translation domain."""

    def __init__(self, message: str, status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class ProviderNotAvailableError(AudioTranslationException):
    """Raised when a requested AI provider is not configured or unavailable."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=503)


class ProviderInitializationError(AudioTranslationException):
    """Raised when an AI provider fails during initialization."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=500)


class AudioProcessingError(AudioTranslationException):
    """Raised when audio transcription or translation processing fails."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=502)


class UnsupportedFormatError(AudioTranslationException):
    """Raised when an unsupported audio format/MIME type is provided."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=415)


class UnsupportedLanguageError(AudioTranslationException):
    """Raised when a requested language is not supported."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=400)


class InvalidAudioError(AudioTranslationException):
    """Raised when the uploaded audio file is invalid, empty, or corrupted."""

    def __init__(self, message: str):
        super().__init__(message=message, status_code=400)


class LiveAudioError(AudioTranslationException):
    """Raised when live streaming audio translation fails."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message=message, status_code=status_code)


class LiveSessionTimeoutError(LiveAudioError):
    """Raised when a live session exceeds the maximum allowed duration."""

    def __init__(self, message: str = "Live audio session exceeded maximum allowed duration"):
        super().__init__(message=message, status_code=408)


class LiveSessionLimitError(LiveAudioError):
    """Raised when the maximum concurrent live session limit is reached."""

    def __init__(self, message: str = "Maximum concurrent live sessions reached"):
        super().__init__(message=message, status_code=429)
