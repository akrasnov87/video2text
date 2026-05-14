# Video2Text

Библиотека для транскрибации аудио и видео файлов на основе [Whisper](https://github.com/openai/whisper) от OpenAI.

## Возможности

- Поддержка видео файлов (mp4, mkv, webm, avi, mov)
- Поддержка аудио файлов (mp3, wav, m4a, flac, ogg)
- Автоматическое извлечение аудио из видео с помощью ffmpeg
- Несколько размеров моделей Whisper (tiny, base, small, medium, large)
- Поддержка CPU и GPU (CUDA)
- Прогресс транскрибации
- Таймкоды в результатах
- Пакетная обработка файлов
- CLI интерфейс
- Использование как Python библиотеки

## Быстрый старт

```
video2text datasets/example.mp4 -l ru -o datasets/transcript.txt
```

## Установка

### Предварительные требования

Установите ffmpeg:

```bash
# Ubuntu/Debian
sudo apt update && sudo apt install ffmpeg

# MacOS
brew install ffmpeg

# Windows
# Скачайте с https://ffmpeg.org/ и добавьте в PATH
```

### Установка из PyPI

```bash
pip install video2text
```

### Установка из исходников

```bash
git clone https://github.com/yourusername/video2text.git
cd video2text
pip install -e .
```

### Установка с поддержкой GPU

Для использования GPU необходимо установить CUDA и cuDNN, затем:

```bash
pip install video2text
# или
pip install faster-whisper[cuda]
```

### После исправлений переустановите пакет

```bash
# Переустановка
pip uninstall video2text -y
pip install -e .

# Запуск
video2text datasets/example.mp4 -l ru -o datasets/transcript.txt
```

## Использование CLI

### Базовые команды

```bash
# Транскрибация видео файла
video2text meeting.mp4 -o transcript.txt

# Транскрибация аудио файла
video2text interview.mp3 -o interview.txt

# Пакетная обработка нескольких файлов
video2text *.mp4 -o ./transcripts/ --batch
```

### Выбор модели

```bash
# Маленькая модель (быстро, но менее точно)
video2text audio.mp3 -m tiny -o output.txt

# Средняя модель (баланс скорости и качества)
video2text audio.mp3 -m medium -o output.txt

# Большая модель (медленно, но максимально точно)
video2text audio.mp3 -m large -o output.txt
```

### Выбор языка

```bash
# Русский язык
video2text video.mp4 -l ru -o transcript.txt

# Английский язык
video2text video.mp4 -l en -o transcript.txt

# Автоопределение языка
video2text video.mp4 -l auto -o transcript.txt
```

### Использование GPU

```bash
# Использование CUDA с float16 для ускорения
video2text video.mp4 -d cuda -t float16 -o output.txt

# Использование GPU с int8 (меньше памяти)
video2text video.mp4 -d cuda -t int8 -o output.txt
```

### Дополнительные опции

```bash
# Без таймкодов в выводе
video2text video.mp4 --no-timestamps -o output.txt

# Отключение VAD фильтра
video2text video.mp4 --no-vad -o output.txt

# Изменение размера чанка (секунды)
video2text video.mp4 --chunk-length 60 -o output.txt

# Включение отладочного вывода
video2text video.mp4 -v -o output.txt

# Сохранение временных аудио файлов
video2text video.mp4 --keep-temp -o output.txt
```

### Полный пример

```bash
# Русское видео, большая модель на GPU, с таймкодами
video2text presentation.mp4 -m large -l ru -d cuda -t float16 -o presentation.txt

# Английское аудио, средняя модель на CPU
video2text podcast.mp3 -m medium -l en -o podcast.txt
```

## Использование как Python библиотеки

### Простой пример

```python
from video2text import transcribe_file

# Транскрибация видео файла
result = transcribe_file("meeting.mp4", "meeting.txt")
print(f"Обработано сегментов: {len(result.segments)}")
print(f"Полный текст: {result.get_full_text()}")
```

### Расширенное использование

```python
from video2text import transcribe_file, WhisperTranscriber

# С расширенными параметрами
result = transcribe_file(
    input_path="video.mp4",
    output_path="output.txt",
    model_size="medium",      # tiny, base, small, medium, large
    device="cuda",            # cpu или cuda
    compute_type="float16",   # int8, float16, float32
    language="ru",            # код языка или None для автоопределения
    beam_size=5,              # размер beam search
    chunk_length=30,          # длина чанка в секундах
    vad_filter=True,          # фильтрация пауз
)

# Доступ к результатам
print(f"Язык: {result.language}")
print(f"Длительность: {result.duration} сек")
print(f"Количество сегментов: {len(result.segments)}")

# Сохранение в другой формат
result.save_to_file("output_no_timestamps.txt", include_timestamps=False)

# Вывод всех сегментов
for segment in result.segments:
    print(f"{segment.start} - {segment.end}: {segment.text}")
```

### Использование класса транскрайбера

```python
from video2text import WhisperTranscriber

# Создание экземпляра
transcriber = WhisperTranscriber(
    model_size="medium",
    device="cpu",
    compute_type="int8"
)

# Потоковая транскрибация (по мере обработки)
for segment in transcriber.transcribe_streaming("audio.wav", language="ru"):
    print(f"[{segment.start} → {segment.end}]: {segment.text}")

# Обычная транскрибация с прогрессом
def show_progress(processed, total):
    print(f"Прогресс: {processed}/{total} ({processed/total*100:.1f}%)")

result = transcriber.transcribe(
    "audio.wav",
    language="ru",
    progress_callback=show_progress
)
```

### Пакетная обработка

```python
from video2text import transcribe_batch

# Обработка нескольких файлов
results = transcribe_batch(
    input_paths=["video1.mp4", "video2.mp4", "audio.mp3"],
    output_dir="./transcripts/",
    model_size="medium",
    language="ru"
)

for input_path, result in results:
    print(f"{input_path}: {len(result.segments)} сегментов")
```

### Обработка ошибок

```python
from video2text import transcribe_file
from faster_whisper import WhisperError

try:
    result = transcribe_file("video.mp4", "output.txt")
except FileNotFoundError as e:
    print(f"Файл не найден: {e}")
except WhisperError as e:
    print(f"Ошибка транскрибации: {e}")
except Exception as e:
    print(f"Другая ошибка: {e}")
```

## Форматы файлов

### Поддерживаемые видео форматы
- `.mp4` - MPEG-4
- `.mkv` - Matroska
- `.webm` - WebM
- `.avi` - AVI
- `.mov` - QuickTime
- `.flv` - Flash Video

### Поддерживаемые аудио форматы
- `.mp3` - MP3
- `.wav` - WAV
- `.m4a` - AAC
- `.flac` - FLAC
- `.ogg` - OGG
- `.aac` - AAC

## Системные требования

### Минимальные требования
- Python 3.8 или выше
- 4 GB RAM (для модели tiny/base)
- 2 GB свободного места

### Рекомендуемые требования
- Python 3.10+
- 8+ GB RAM (для модели medium/large)
- 4+ GB свободного места
- GPU с 4+ GB VRAM (для ускорения)

### Размеры моделей и требования к памяти

| Модель | Параметры | RAM (CPU) | VRAM (GPU) | Скорость |
|--------|-----------|-----------|------------|----------|
| tiny   | 39M       | ~1 GB     | ~500 MB    | очень быстро |
| base   | 74M       | ~1.5 GB   | ~700 MB    | быстро |
| small  | 244M      | ~2.5 GB   | ~1 GB      | средне |
| medium | 769M      | ~5 GB     | ~2.5 GB    | медленно |
| large  | 1550M     | ~10 GB    | ~5 GB      | очень медленно |

## Примеры использования

### Расшифровка лекции

```bash
video2text lecture.mp4 -l ru -m medium -o lecture.txt
```

### Субтитры для видео

```bash
video2text video.mp4 -l en -m base -o subtitles.txt --no-timestamps
```

### Расшифровка подкаста

```bash
video2text podcast.mp3 -l ru -m large -o podcast.txt
```

### Пакетная обработка звонков

```bash
video2text calls/*.mp4 -o ./transcripts/ --batch -l ru -m medium
```

## Устранение проблем

### ffmpeg не найден

**Ошибка:** `RuntimeError: ffmpeg not found`

**Решение:** Установите ffmpeg:
```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# MacOS
brew install ffmpeg

# Windows: скачайте с https://ffmpeg.org/ и добавьте в PATH
```

### Не хватает памяти

**Ошибка:** `RuntimeError: CUDA out of memory`

**Решение:** Используйте меньшую модель или CPU:
```bash
# Используйте модель tiny или base
video2text video.mp4 -m tiny -o output.txt

# Используйте CPU вместо GPU
video2text video.mp4 -d cpu -o output.txt
```

### Долгая транскрибация

**Решение:** 
- Используйте модель `tiny` или `base` для предварительного просмотра
- Включите `vad_filter` (включен по умолчанию)
- Используйте GPU если возможно
- Уменьшите `beam_size` до 3

## Лицензия

MIT

## Ссылки

- [Whisper от OpenAI](https://github.com/openai/whisper)
- [faster-whisper](https://github.com/guillaumekln/faster-whisper)
- [Документация PyPI](https://pypi.org/project/video2text/)
```

Этот README содержит полную информацию об установке, использовании CLI и Python библиотеки, системных требованиях, примерах и устранении проблем.