"""
Вспомогательные утилиты
"""

import logging
import sys
from typing import Optional


def seconds_to_hms(seconds: float) -> str:
    """
    Преобразование секунд в формат HH:MM:SS
    
    Args:
        seconds: Количество секунд
        
    Returns:
        Строка в формате HH:MM:SS
        
    Examples:
        >>> seconds_to_hms(3661)
        '01:01:01'
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def hms_to_seconds(hms: str) -> float:
    """
    Преобразование формата HH:MM:SS в секунды
    
    Args:
        hms: Строка в формате HH:MM:SS
        
    Returns:
        Количество секунд
        
    Examples:
        >>> hms_to_seconds("01:01:01")
        3661.0
    """
    parts = hms.strip().split(":")
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return int(hours) * 3600 + int(minutes) * 60 + float(seconds)
    elif len(parts) == 2:
        minutes, seconds = parts
        return int(minutes) * 60 + float(seconds)
    else:
        return float(parts[0])


def setup_logging(
    level: str = "INFO",
    format_string: Optional[str] = None,
) -> None:
    """
    Настройка логирования
    
    Args:
        level: Уровень логирования ('DEBUG', 'INFO', 'WARNING', 'ERROR')
        format_string: Формат логов (опционально)
    """
    if format_string is None:
        format_string = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=format_string,
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def get_audio_duration(file_path: str) -> Optional[float]:
    """
    Получение длительности аудио файла
    
    Args:
        file_path: Путь к файлу
        
    Returns:
        Длительность в секундах или None если не удалось определить
    """
    try:
        from mutagen import File
        audio = File(file_path)
        if audio and hasattr(audio.info, 'length'):
            return audio.info.length
    except ImportError:
        pass
    except Exception:
        pass
    
    return None


def validate_file_size(file_path: str, max_size_mb: int = 2000) -> bool:
    """
    Проверка размера файла
    
    Args:
        file_path: Путь к файлу
        max_size_mb: Максимальный размер в МБ
        
    Returns:
        True если размер не превышает лимит
    """
    import os
    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    return size_mb <= max_size_mb