"""
Command Line Interface для video2text
"""

import argparse
import sys
import logging
import threading
from pathlib import Path

from .core import transcribe_file, transcribe_batch
from .utils import setup_logging

import time


class Spinner:
    """Анимация загрузки"""
    
    def __init__(self, text="Processing"):
        self.spinning = False
        self.spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.current = 0
        self.thread = None
        self.text = text
        self.start_time = None
    
    def start(self):
        self.spinning = True
        self.start_time = time.time()
        self.thread = threading.Thread(target=self._spin)
        self.thread.daemon = True
        self.thread.start()
    
    def stop(self):
        self.spinning = False
        if self.thread:
            self.thread.join(timeout=0.5)
        # Очищаем строку
        print("\r" + " " * 100 + "\r", end="", flush=True)
    
    def _spin(self):
        while self.spinning:
            elapsed = time.time() - self.start_time
            elapsed_str = self._format_time(elapsed)
            print(f"\r{self.spinner_chars[self.current]} {self.text}... ({elapsed_str})", 
                  end="", flush=True)
            self.current = (self.current + 1) % len(self.spinner_chars)
            time.sleep(0.1)
    
    @staticmethod
    def _format_time(seconds):
        """Форматирование времени"""
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            minutes = int(seconds // 60)
            secs = int(seconds % 60)
            return f"{minutes}m {secs}s"
        else:
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            return f"{hours}h {minutes}m"


def format_time(seconds):
    """Форматирование времени"""
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def format_file_size(size_bytes):
    """Форматирование размера файла"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def format_timestamp(seconds):
    """Форматирование временной метки в формат HH:MM:SS"""
    if seconds is None:
        return "??:??:??"
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def main():
    """Основная функция CLI"""
    parser = argparse.ArgumentParser(
        description="Transcribe audio or video files using Whisper",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s video.mp4 -o transcript.txt
  %(prog)s audio.wav -m base -l en
  %(prog)s video.mp4 -m large -o output.txt --no-timestamps
  %(prog)s *.mp4 -o ./transcripts/ --batch
        """
    )
    
    # Основные аргументы
    parser.add_argument(
        "input",
        nargs="+",
        help="Input file(s) (audio or video)",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output text file (for single file mode)",
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        help="Process multiple files (output directory must be specified with -o)",
    )
    
    # Параметры модели
    parser.add_argument(
        "-m", "--model",
        default="medium",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model size (default: medium)",
    )
    parser.add_argument(
        "-l", "--language",
        default="ru",
        help="Language code (default: ru, use 'auto' for auto-detection)",
    )
    
    # Параметры устройства
    parser.add_argument(
        "-d", "--device",
        default="cpu",
        choices=["cpu", "cuda"],
        help="Device to use (default: cpu)",
    )
    parser.add_argument(
        "-t", "--compute-type",
        default="int8",
        choices=["int8", "float16", "float32"],
        help="Compute type (default: int8)",
    )
    
    # Параметры транскрибации
    parser.add_argument(
        "--beam-size",
        type=int,
        default=5,
        help="Beam size (default: 5)",
    )
    parser.add_argument(
        "--no-vad",
        action="store_true",
        help="Disable VAD filter",
    )
    parser.add_argument(
        "--no-timestamps",
        action="store_true",
        help="Don't include timestamps in output",
    )
    parser.add_argument(
        "--no-word-timestamps",
        action="store_true",
        help="Disable word-level timestamps",
    )
    
    # Прочие параметры
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Keep temporary audio files",
    )
    parser.add_argument(
        "--no-realtime",
        action="store_true",
        help="Disable real-time output (wait for complete transcription)",
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="Disable progress indicator",
    )
    
    args = parser.parse_args()
    
    # Настройка логирования
    log_level = "DEBUG" if args.verbose else "INFO"
    setup_logging(log_level)
    
    # Отключаем логирование сегментов если не verbose
    if not args.verbose:
        logging.getLogger("video2text.transcriber").setLevel(logging.WARNING)
    
    language = None if args.language == "auto" else args.language
    
    try:
        if args.batch:
            # Пакетный режим
            if not args.output:
                parser.error("Batch mode requires output directory with -o")
            
            output_dir = Path(args.output)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Функция прогресса для batch режима
            def batch_progress(current, total, filename):
                if not args.no_progress:
                    print(f"\rBatch progress: {current}/{total} - {Path(filename).name}", end="", flush=True)
            
            results = transcribe_batch(
                args.input,
                args.output,
                model_size=args.model,
                device=args.device,
                compute_type=args.compute_type,
                language=language,
                beam_size=args.beam_size,
                vad_filter=not args.no_vad,
                word_timestamps=not args.no_word_timestamps,
                remove_temp_audio=not args.keep_temp,
                realtime_output=not args.no_realtime,
                progress_callback=batch_progress if not args.no_progress else None,
            )
            
            print(f"\n\n✅ Completed {len(results)} files")
            
        else:
            # Одиночный режим
            if len(args.input) > 1 and not args.output:
                parser.error("Multiple input files require batch mode or output file")
            
            input_path = args.input[0]
            output_path = args.output
            
            # Переменные для отслеживания прогресса
            last_update = [0]
            start_time = time.time()
            result = None
            audio_total_duration = None
            spinner = None
            
            # Создаем спиннер для анимации (только если нет прогресс-бара и не realtime режим)
            if args.no_realtime and not args.no_progress:
                spinner = Spinner(text="Processing audio")
                spinner.start()
            
            def progress_callback(percent, total, current_time):
                """Обновление прогресса"""
                if args.no_progress:
                    return
                
                # Останавливаем спиннер если он был запущен
                nonlocal spinner, audio_total_duration
                if spinner and spinner.spinning:
                    spinner.stop()
                    spinner = None
                
                current_wall_time = time.time()
                if current_wall_time - last_update[0] > 0.3 or percent == 100:
                    last_update[0] = current_wall_time
                    elapsed = time.time() - start_time
                    
                    if total == 100:
                        # Прогресс в процентах
                        bar_length = 30
                        filled = int(bar_length * percent // 100)
                        bar = "█" * filled + "░" * (bar_length - filled)
                        
                        # Оцениваем общую длительность если еще неизвестна
                        if audio_total_duration is None and current_time and current_time > 0 and percent > 0:
                            audio_total_duration = current_time / (percent / 100)
                        
                        # Форматируем текущее время
                        current_time_str = format_timestamp(current_time) if current_time else "??:??:??"
                        
                        # Форматируем общую длительность
                        if audio_total_duration and audio_total_duration > 0:
                            total_time_str = format_timestamp(audio_total_duration)
                            
                            # Показываем ETA если есть информация
                            if percent > 0 and percent < 100:
                                eta = (elapsed / percent) * (100 - percent)
                                eta_str = format_time(eta)
                                print(f"\rProgress: |{bar}| {percent}% | Time: {current_time_str} / {total_time_str} | ETA: {eta_str}", 
                                      end="", flush=True)
                            else:
                                print(f"\rProgress: |{bar}| {percent}% | Time: {current_time_str} / {total_time_str}", 
                                      end="", flush=True)
                        else:
                            if percent > 0 and percent < 100:
                                eta = (elapsed / percent) * (100 - percent)
                                eta_str = format_time(eta)
                                print(f"\rProgress: |{bar}| {percent}% | ETA: {eta_str}", 
                                      end="", flush=True)
                            else:
                                print(f"\rProgress: |{bar}| {percent}%", 
                                      end="", flush=True)
                    
                    elif total > 0:
                        # Прогресс в сегментах
                        percent_val = (percent / total) * 100
                        bar_length = 30
                        filled = int(bar_length * percent // total)
                        bar = "█" * filled + "░" * (bar_length - filled)
                        print(f"\rProgress: |{bar}| {percent}/{total} ({percent_val:.1f}%) | Elapsed: {format_time(elapsed)}", 
                              end="", flush=True)
                    
                    elif percent > 0:
                        # Неизвестный total - показываем количество сегментов и время
                        print(f"\rProcessed: {percent} segments | Elapsed: {format_time(elapsed)}", 
                              end="", flush=True)
            
            def segment_callback(segment, index, current_time):
                """Колбэк для сегментов - обновляет текущую временную метку"""
                nonlocal audio_total_duration
                # Обновляем общую длительность если знаем текущее время и индекс
                if audio_total_duration is None and current_time and current_time > 0 and index > 0:
                    # Примерная оценка на основе среднего времени сегмента
                    avg_segment_time = current_time / index
                    estimated_total = avg_segment_time * 100  # примерное количество сегментов
                    if estimated_total > 0:
                        pass  # Не используем оценку, ждем точное значение из result
            
            # Запускаем транскрибацию
            result = transcribe_file(
                input_path,
                output_path,
                model_size=args.model,
                device=args.device,
                compute_type=args.compute_type,
                language=language,
                beam_size=args.beam_size,
                vad_filter=not args.no_vad,
                word_timestamps=not args.no_word_timestamps,
                remove_temp_audio=not args.keep_temp,
                realtime_output=not args.no_realtime,
                progress_callback=progress_callback if not args.no_progress else None,
                segment_callback=segment_callback,
            )
            
            # Сохраняем общую длительность из результата
            if result and result.duration:
                audio_total_duration = result.duration
            
            # Останавливаем спиннер если он был запущен
            if spinner and spinner.spinning:
                spinner.stop()
            
            # Финальный вывод
            elapsed_time = time.time() - start_time
            print(f"\n\n✅ Transcription completed!")
            print(f"📊 Segments: {len(result.segments)}")
            if result.language:
                print(f"🌐 Detected language: {result.language}")
            if result.duration:
                print(f"⏱️  Duration: {format_time(result.duration)}")
            print(f"⏰ Processing time: {format_time(elapsed_time)}")
            
            if output_path:
                output_file = Path(output_path)
                if output_file.exists():
                    file_size = output_file.stat().st_size
                    print(f"💾 Saved to: {output_path} ({format_file_size(file_size)})")
                else:
                    print(f"💾 Saved to: {output_path}")
            
            # Показываем пример транскрипции
            if result.segments and not args.no_realtime:
                print(f"\n📝 Sample of transcription:")
                for i, seg in enumerate(result.segments[:3]):
                    print(f"   {seg.to_line()}")
                if len(result.segments) > 3:
                    print(f"   ... and {len(result.segments) - 3} more segments")
    
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
        sys.exit(1)
    except Exception as e:
        logging.error(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()