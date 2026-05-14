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

# Для анимации прогресса
import time


class Spinner:
    """Анимация загрузки для неизвестного прогресса"""
    
    def __init__(self):
        self.spinning = False
        self.spinner_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.current = 0
        self.thread = None
    
    def start(self):
        self.spinning = True
        self.thread = threading.Thread(target=self._spin)
        self.thread.daemon = True
        self.thread.start()
    
    def stop(self):
        self.spinning = False
        if self.thread:
            self.thread.join(timeout=0.5)
        # Очищаем строку
        print("\r" + " " * 80 + "\r", end="", flush=True)
    
    def _spin(self):
        while self.spinning:
            print(f"\r{self.spinner_chars[self.current]} Processing... ", end="", flush=True)
            self.current = (self.current + 1) % len(self.spinner_chars)
            time.sleep(0.1)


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
                progress_callback=batch_progress,
            )
            
            print(f"\n\nCompleted {len(results)} files")
            
        else:
            # Одиночный режим
            if len(args.input) > 1 and not args.output:
                parser.error("Multiple input files require batch mode or output file")
            
            input_path = args.input[0]
            output_path = args.output
            
            # Создаем спиннер для анимации
            spinner = None
            
            # Функция прогресса
            last_progress = [0]
            last_update_time = [0]
            
            def progress_callback(processed, total):
                if total > 0:
                    percent = (processed / total) * 100
                    bar_length = 30
                    filled = int(bar_length * processed // total)
                    bar = "█" * filled + "░" * (bar_length - filled)
                    
                    # Не обновляем слишком часто
                    current_time = time.time()
                    if current_time - last_update_time[0] > 0.1 or processed == total:
                        last_update_time[0] = current_time
                        print(f"\rProgress: |{bar}| {processed}/{total} ({percent:.1f}%)", 
                              end="", flush=True)
                        last_progress[0] = processed
                elif not spinner and processed == 0:
                    # Запускаем спиннер если неизвестен общий прогресс
                    spinner = Spinner()
                    spinner.start()
            
            def segment_callback(segment, index):
                # Останавливаем спиннер если он был запущен
                if spinner and spinner.spinning:
                    spinner.stop()
            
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
                progress_callback=progress_callback if not args.no_realtime else None,
                segment_callback=segment_callback,
            )
            
            # Останавливаем спиннер если он был запущен
            if spinner and spinner.spinning:
                spinner.stop()
            
            # Финальный вывод
            print(f"\n\n✅ Transcription completed!")
            print(f"📊 Segments: {len(result.segments)}")
            if result.language:
                print(f"🌐 Detected language: {result.language}")
            if result.duration:
                print(f"⏱️  Duration: {result.duration:.2f} seconds")
            
            if output_path:
                print(f"💾 Saved to: {output_path}")
    
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
        sys.exit(1)
    except Exception as e:
        logging.error(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()