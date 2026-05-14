"""
Video2Text - библиотека для транскрибации аудио и видео файлов
"""

__version__ = "0.1.0"
__author__ = "Aleksandr Krasnov"
__license__ = "MIT"

from .core import transcribe_file, transcribe_audio, transcribe_batch
from .transcriber import WhisperTranscriber, TranscriptionResult, TranscriptionSegment
from .utils import seconds_to_hms, setup_logging

__all__ = [
    "transcribe_file",
    "transcribe_audio",
    "transcribe_batch",
    "WhisperTranscriber",
    "TranscriptionResult",
    "TranscriptionSegment",
    "seconds_to_hms",
    "setup_logging",
]