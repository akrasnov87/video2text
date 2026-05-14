"""
Основные функции библиотеки
"""

import os
import logging
import time
from pathlib import Path
from typing import Optional, Callable

from .transcriber import WhisperTranscriber, TranscriptionResult, TranscriptionSegment
from .audio_extractor import AudioExtractor

logger = logging.getLogger(__name__)


def transcribe_file(
    input_path: str,
    output_path: Optional[str] = None,
    model_size: str = "medium",
    device: str = "cpu",
    compute_type: str = "int8",
    language: str = "ru",
    beam_size: int = 5,
    vad_filter: bool = True,
    word_timestamps: bool = True,
    progress_callback: Optional[Callable[[int, int, Optional[float]], None]] = None,
    segment_callback: Optional[Callable[[TranscriptionSegment, int, float], None]] = None,
    remove_temp_audio: bool = True,
    realtime_output: bool = True,
) -> TranscriptionResult:
    """
    Транскрибация видео или аудио файла
    
    Args:
        input_path: Путь к входному файлу (видео или аудио)
        output_path: Путь к выходному текстовому файлу (опционально)
        model_size: Размер модели whisper ('tiny', 'base', 'small', 'medium', 'large')
        device: Устройство ('cpu' или 'cuda')
        compute_type: Тип вычислений ('int8', 'float16', 'float32')
        language: Язык транскрибации (например 'ru', 'en', 'auto')
        beam_size: Размер beam search
        vad_filter: Использовать VAD фильтр
        word_timestamps: Включать таймкоды для слов
        progress_callback: Функция обратного вызова для прогресса (percent, total, current_time)
        segment_callback: Функция обратного вызова для каждого сегмента (segment, index, current_time)
        remove_temp_audio: Удалять ли временный аудио файл
        realtime_output: Выводить ли результаты в реальном времени
        
    Returns:
        TranscriptionResult объект с результатами транскрибации
    """
    # Проверка входного файла
    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    
    # Настройка путей
    temp_audio_path = None
    audio_path = input_path
    
    # Определяем тип файла
    video_extensions = {'.mp4', '.mkv', '.webm', '.avi', '.mov', '.flv'}
    audio_extensions = {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.aac'}
    
    if input_path.suffix.lower() in video_extensions:
        logger.info(f"Extracting audio from video: {input_path}")
        extractor = AudioExtractor()
        
        # Создаем временный аудио файл в той же папке
        temp_audio_path = input_path.parent / f"_{input_path.stem}_temp.wav"
        audio_path = extractor.extract(str(input_path), str(temp_audio_path))
        logger.info(f"Audio extracted to: {audio_path}")
    
    elif input_path.suffix.lower() in audio_extensions:
        logger.info(f"Using audio file directly: {input_path}")
        audio_path = input_path
    else:
        raise ValueError(f"Unsupported file format: {input_path.suffix}")
    
    try:
        # Транскрибация
        transcriber = WhisperTranscriber(
            model_size=model_size,
            device=device,
            compute_type=compute_type,
        )
        
        # Преобразуем 'auto' в None для автоопределения
        lang = None if language == "auto" else language
        
        # Открываем файл для записи в реальном времени
        output_file = None
        if output_path:
            output_file = open(output_path, "w", encoding="utf-8")
        
        # Флаг для отслеживания первого сегмента
        first_segment_printed = [False]
        
        try:
            def handle_segment(segment: TranscriptionSegment, index: int, current_time: float):
                """Обработчик сегмента для реального времени"""
                line = segment.to_line()
                
                # Запись в файл если открыт
                if output_file:
                    output_file.write(line + "\n")
                    output_file.flush()
                
                # Вызов пользовательского колбэка
                if segment_callback:
                    segment_callback(segment, index, current_time)
                
                # Вывод в консоль в реальном времени
                if realtime_output:
                    # Если был прогресс-бар, очищаем строку
                    if not first_segment_printed[0] and progress_callback:
                        logger.debug("\r" + " " * 100 + "\r", end="", flush=True)
                    first_segment_printed[0] = True
                    logger.debug(line, flush=True)
            
            result = transcriber.transcribe(
                audio_path=str(audio_path),
                language=lang,
                beam_size=beam_size,
                vad_filter=vad_filter,
                word_timestamps=word_timestamps,
                progress_callback=progress_callback,
                segment_callback=handle_segment,
            )
            
        finally:
            if output_file:
                output_file.close()
        
        return result
        
    finally:
        # Очистка временных файлов
        if temp_audio_path and remove_temp_audio and temp_audio_path.exists():
            os.remove(temp_audio_path)
            logger.debug(f"Removed temporary audio file: {temp_audio_path}")


def transcribe_audio(
    audio_path: str,
    output_path: Optional[str] = None,
    **kwargs,
) -> TranscriptionResult:
    """Транскрибация аудио файла (без извлечения из видео)"""
    return transcribe_file(audio_path, output_path, **kwargs)


def transcribe_batch(
    input_paths: list[str],
    output_dir: str,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    **kwargs,
) -> list[tuple[str, TranscriptionResult]]:
    """Пакетная транскрибация нескольких файлов"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    results = []
    total = len(input_paths)
    
    for i, input_path in enumerate(input_paths, 1):
        logger.info(f"Processing {i}/{total}: {input_path}")
        
        if progress_callback:
            progress_callback(i, total, str(input_path))
        
        input_path_obj = Path(input_path)
        output_path = output_dir / f"{input_path_obj.stem}.txt"
        
        try:
            result = transcribe_file(
                str(input_path_obj),
                str(output_path),
                **kwargs,
            )
            results.append((str(input_path_obj), result))
            logger.info(f"Completed: {input_path_obj}")
        except Exception as e:
            logger.error(f"Failed to process {input_path_obj}: {e}")
            raise
    
    return results