"""
Whisper транскрайбер
"""

import logging
import time
from typing import Optional, Iterator, Callable, Union
from pathlib import Path
from dataclasses import dataclass

from faster_whisper import WhisperModel

from .utils import seconds_to_hms

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionSegment:
    """Сегмент транскрибации"""
    start: float
    end: float
    text: str
    
    def to_line(self) -> str:
        """Преобразование в строку с таймкодами"""
        return f"[{seconds_to_hms(self.start)} → {seconds_to_hms(self.end)}]: {self.text}"
    
    def to_dict(self) -> dict:
        """Преобразование в словарь"""
        return {
            "start": self.start,
            "end": self.end,
            "text": self.text,
            "start_hms": seconds_to_hms(self.start),
            "end_hms": seconds_to_hms(self.end),
        }


@dataclass
class TranscriptionResult:
    """Результат транскрибации"""
    segments: list[TranscriptionSegment]
    language: Optional[str] = None
    duration: Optional[float] = None
    
    def save_to_file(self, filepath: str, include_timestamps: bool = True) -> str:
        """
        Сохранить результат в текстовый файл
        
        Args:
            filepath: Путь к выходному файлу
            include_timestamps: Включать ли таймкоды
            
        Returns:
            Путь к сохраненному файлу
        """
        with open(filepath, "w", encoding="utf-8") as f:
            if include_timestamps:
                for seg in self.segments:
                    f.write(seg.to_line() + "\n")
            else:
                for seg in self.segments:
                    f.write(seg.text + "\n")
        
        logger.info(f"Transcription saved to {filepath}")
        return filepath
    
    def get_full_text(self) -> str:
        """Получить полный текст без таймкодов"""
        return " ".join(seg.text for seg in self.segments)
    
    def to_dict(self) -> dict:
        """Преобразовать результат в словарь"""
        return {
            "segments": [seg.to_dict() for seg in self.segments],
            "language": self.language,
            "duration": self.duration,
            "full_text": self.get_full_text(),
        }


class WhisperTranscriber:
    """
    Транскрайбер на основе faster-whisper
    """
    
    def __init__(
        self,
        model_size: str = "medium",
        device: str = "cpu",
        compute_type: str = "int8",
        cpu_threads: int = 0,
        num_workers: int = 1,
    ):
        """
        Инициализация транскрайбера
        
        Args:
            model_size: Размер модели ('tiny', 'base', 'small', 'medium', 'large')
            device: Устройство ('cpu' или 'cuda')
            compute_type: Тип вычислений ('int8', 'float16', 'float32')
            cpu_threads: Количество CPU потоков (0 = авто)
            num_workers: Количество воркеров
        """
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        
        logger.info(f"Loading Whisper model: {model_size} on {device}")
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=compute_type,
            cpu_threads=cpu_threads,
            num_workers=num_workers,
        )
        logger.info("Model loaded successfully")
    
    def transcribe(
        self,
        audio_path: str,
        language: Optional[str] = None,
        task: str = "transcribe",
        beam_size: int = 5,
        best_of: int = 5,
        temperature: float = 0.0,
        vad_filter: bool = True,
        vad_parameters: Optional[dict] = None,
        word_timestamps: bool = True,
        progress_callback: Optional[Callable[[int, int, Optional[float]], None]] = None,
        segment_callback: Optional[Callable[['TranscriptionSegment', int, float], None]] = None,
    ) -> TranscriptionResult:
        """
        Транскрибация аудио файла с потоковой обработкой
        
        Args:
            audio_path: Путь к аудио файлу
            language: Язык (например 'ru', 'en'). None = автоопределение
            task: Задача ('transcribe' или 'translate')
            beam_size: Размер beam search
            best_of: Количество вариантов при beam search
            temperature: Температура для sampling
            vad_filter: Использовать VAD фильтр
            vad_parameters: Параметры VAD
            word_timestamps: Включать таймкоды для слов
            progress_callback: Функция обратного вызова для прогресса (percent, total, current_time)
            segment_callback: Функция обратного вызова для каждого сегмента (segment, index, current_time)
            
        Returns:
            TranscriptionResult объект
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        logger.info(f"Starting transcription: {audio_path}")
        
        # Настройка VAD параметров
        if vad_parameters is None:
            vad_parameters = {
                "threshold": 0.5,
                "min_speech_duration_ms": 250,
                "min_silence_duration_ms": 100,
                "speech_pad_ms": 400,
            }
        
        # Выполнение транскрибации с обратной совместимостью
        try:
            segments, info = self.model.transcribe(
                str(audio_path),
                language=language,
                task=task,
                beam_size=beam_size,
                best_of=best_of,
                temperature=temperature,
                vad_filter=vad_filter,
                vad_parameters=vad_parameters,
                word_timestamps=word_timestamps,
            )
        except TypeError as e:
            # Если какая-то версия не поддерживает параметр
            if "unexpected keyword" in str(e):
                logger.warning(f"Some parameters not supported, using fallback: {e}")
                segments, info = self.model.transcribe(
                    str(audio_path),
                    language=language,
                    task=task,
                    beam_size=beam_size,
                    temperature=temperature,
                    vad_filter=vad_filter,
                )
            else:
                raise
        
        # Обработка результатов в реальном времени
        result_segments = []
        segment_count = 0
        
        # Получаем длительность аудио для прогресса
        audio_duration = info.duration if hasattr(info, 'duration') and info.duration else None
        if audio_duration:
            logger.info(f"Audio duration: {seconds_to_hms(audio_duration)}")
        
        start_time = time.time()
        last_progress_update = 0
        
        # Обрабатываем сегменты по мере их поступления
        for segment in segments:
            segment_count += 1
            trans_segment = TranscriptionSegment(
                start=segment.start,
                end=segment.end,
                text=segment.text.strip(),
            )
            result_segments.append(trans_segment)
            
            # Вывод в реальном времени
            line = trans_segment.to_line()
            logger.info(line)
            
            # Текущее время обработки (конец текущего сегмента)
            current_time_pos = segment.end
            
            # Вызов колбэка для сегмента с передачей текущего времени
            if segment_callback:
                segment_callback(trans_segment, segment_count, current_time_pos)
            
            # Обновление прогресса на основе времени (не чаще 0.3 секунды)
            current_wall_time = time.time()
            if progress_callback and (current_wall_time - last_progress_update > 0.3 or segment_count == 1):
                last_progress_update = current_wall_time
                
                if audio_duration and audio_duration > 0:
                    # Прогресс на основе процента от длительности
                    percent = min(99, int((current_time_pos / audio_duration) * 100))
                    progress_callback(percent, 100, current_time_pos)
                else:
                    # Если нет длительности, показываем количество сегментов
                    progress_callback(segment_count, 0, current_time_pos)
        
        # Финальное обновление прогресса (100%)
        if progress_callback:
            progress_callback(100, 100, audio_duration if audio_duration else 0)
        
        elapsed_time = time.time() - start_time
        logger.info(f"Transcription completed. Processed {len(result_segments)} segments in {elapsed_time:.2f}s")
        
        return TranscriptionResult(
            segments=result_segments,
            language=info.language,
            duration=audio_duration,
        )
    
    def transcribe_streaming(
        self,
        audio_path: str,
        language: Optional[str] = None,
    ) -> Iterator[TranscriptionSegment]:
        """
        Потоковая транскрибация (генерация по мере обработки)
        
        Args:
            audio_path: Путь к аудио файлу
            language: Язык
            
        Yields:
            TranscriptionSegment объекты по мере их готовности
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        segments, _ = self.model.transcribe(
            str(audio_path),
            language=language,
            vad_filter=True,
        )
        
        for segment in segments:
            yield TranscriptionSegment(
                start=segment.start,
                end=segment.end,
                text=segment.text.strip(),
            )