"""
Извлечение аудио из видео файлов
"""

import subprocess
import logging
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class AudioExtractor:
    """
    Извлечение аудио дорожки из видео файлов с помощью ffmpeg
    """
    
    def __init__(self, ffmpeg_path: str = "ffmpeg", timeout: int = 300):
        """
        Инициализация экстрактора
        
        Args:
            ffmpeg_path: Путь к ffmpeg (по умолчанию в PATH)
            timeout: Таймаут для ffmpeg в секундах (по умолчанию 300)
        """
        self.ffmpeg_path = ffmpeg_path
        self.timeout = timeout
        self._check_ffmpeg()
    
    def _check_ffmpeg(self):
        """Проверка наличия ffmpeg"""
        try:
            subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                check=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("ffmpeg version check timed out")
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise RuntimeError(
                "ffmpeg not found. Please install ffmpeg:\n"
                "  Ubuntu/Debian: sudo apt install ffmpeg\n"
                "  MacOS: brew install ffmpeg\n"
                "  Windows: download from https://ffmpeg.org/"
            )
    
    def extract(
        self,
        video_path: str,
        output_path: Optional[str] = None,
        audio_format: str = "wav",
        sample_rate: int = 16000,
        audio_codec: str = "pcm_s16le",
        channels: int = 1,
    ) -> str:
        """
        Извлечение аудио из видео файла
        
        Args:
            video_path: Путь к видео файлу
            output_path: Путь для сохранения аудио (опционально)
            audio_format: Формат аудио ('wav', 'mp3', 'm4a')
            sample_rate: Частота дискретизации (Гц)
            audio_codec: Аудио кодек
            channels: Количество каналов (1 = моно, 2 = стерео)
            
        Returns:
            Путь к извлеченному аудио файлу
            
        Examples:
            >>> extractor = AudioExtractor()
            >>> extractor.extract("video.mp4", "audio.wav")
            'audio.wav'
        """
        video_path = Path(video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")
        
        # Автоматическое определение выходного пути
        if output_path is None:
            output_path = str(video_path.parent / f"{video_path.stem}.{audio_format}")
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Extracting audio from {video_path} to {output_path}")
        
        # Команда ffmpeg
        cmd = [
            self.ffmpeg_path,
            "-i", str(video_path),
            "-vn",  # Без видео
            "-acodec", audio_codec,
            "-ar", str(sample_rate),
            "-ac", str(channels),
            "-y",  # Перезапись существующего файла
            str(output_path),
        ]
        
        # Для mp3 используем другой кодек
        if audio_format == "mp3":
            cmd[cmd.index("-acodec") + 1] = "libmp3lame"
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=self.timeout,
            )
            logger.debug(f"ffmpeg output: {result.stderr}")
            logger.info(f"Audio extracted successfully: {output_path}")
            
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"ffmpeg timed out after {self.timeout} seconds")
        except subprocess.CalledProcessError as e:
            logger.error(f"ffmpeg error: {e.stderr}")
            raise RuntimeError(f"Failed to extract audio: {e.stderr}")
        
        return str(output_path)
    
    def get_audio_info(self, file_path: str) -> dict:
        """
        Получить информацию об аудио файле
        
        Args:
            file_path: Путь к аудио или видео файлу
            
        Returns:
            Словарь с информацией
        """
        cmd = [
            self.ffmpeg_path,
            "-i", file_path,
            "-f", "null",
            "-",
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            # Парсим вывод ffmpeg
            info = {
                "duration": None,
                "bitrate": None,
                "sample_rate": None,
                "channels": None,
            }
            
            stderr = result.stderr
            
            # Поиск длительности
            duration_match = re.search(r"Duration: (\d{2}):(\d{2}):(\d{2})\.(\d+)", stderr)
            if duration_match:
                hours, minutes, seconds, ms = duration_match.groups()
                info["duration"] = int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(ms) / 100
            
            # Поиск частоты дискретизации
            sample_rate_match = re.search(r"(\d+) Hz", stderr)
            if sample_rate_match:
                info["sample_rate"] = int(sample_rate_match.group(1))
            
            # Поиск количества каналов
            channels_match = re.search(r"(\d+) channels", stderr)
            if channels_match:
                info["channels"] = int(channels_match.group(1))
            
            return info
            
        except subprocess.TimeoutExpired:
            logger.warning("ffmpeg info check timed out")
            return {}
        except Exception as e:
            logger.warning(f"Failed to get audio info: {e}")
            return {}