# Сборка и публикация video2text

## 📋 Содержание

1. [Подготовка окружения](#подготовка-окружения)
2. [Структура проекта](#структура-проекта)
3. [Сборка пакета](#сборка-пакета)
4. [Локальное тестирование](#локальное-тестирование)
5. [Публикация на PyPI](#публикация-на-pypi)
6. [Обновление версии](#обновление-версии)
7. [Устранение проблем](#устранение-проблем)

---

## Подготовка окружения

### 1. Установка необходимых инструментов

```bash
# Установка pip и setuptools
pip install --upgrade pip setuptools wheel

# Установка build и twine
pip install --upgrade build twine

# Если в России, используйте зеркало
pip install --upgrade pip setuptools wheel build twine \
  -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 2. Проверка версий

```bash
python --version  # Python 3.8+
pip --version
twine --version
```

---

## Структура проекта

Убедитесь, что структура проекта соответствует стандарту:

```
video2text/
├── video2text/                 # Основной пакет
│   ├── __init__.py
│   ├── __main__.py
│   ├── audio_extractor.py
│   ├── cli.py
│   ├── core.py
│   ├── transcriber.py
│   └── utils.py
├── tests/                      # Тесты (опционально)
│   └── __init__.py
├── LICENSE                     # Лицензия (обязательно)
├── README.md                   # Документация (обязательно)
├── requirements.txt            # Зависимости
├── setup.py                    # Конфигурация установки
├── pyproject.toml              # Современный формат конфигурации
└── BUILD.md                    # Этот файл
```

### Проверка наличия обязательных файлов

```bash
# Проверка структуры
ls -la video2text/
ls -la *.py *.md *.txt 2>/dev/null
```

---

## Сборка пакета

### 1. Очистка предыдущих сборок

```bash
# Удаление старых сборок
rm -rf build/
rm -rf dist/
rm -rf *.egg-info/
rm -rf video2text.egg-info/

# Или одной командой
rm -rf build/ dist/ *.egg-info/ video2text.egg-info/
```

### 2. Сборка с помощью build (рекомендуется)

```bash
# Стандартная сборка
python -m build

# Если проблемы с подключением (для России)
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
pip config set global.trusted-host pypi.tuna.tsinghua.edu.cn
python -m build
```

### 3. Сборка с помощью setup.py (альтернатива)

```bash
# Сборка исходного дистрибутива и колеса
python setup.py sdist bdist_wheel

# Или только колесо
python setup.py bdist_wheel
```

### 4. Результат сборки

После успешной сборки в директории `dist/` появятся файлы:

```bash
ls dist/
# video2text-0.1.0-py3-none-any.whl  # Wheel-пакет
# video2text-0.1.0.tar.gz            # Исходный дистрибутив
```

---

## Локальное тестирование

### 1. Установка из собранного пакета

```bash
# Установка wheel-пакета
pip install dist/video2text-0.1.0-py3-none-any.whl

# Или установка из tar.gz
pip install dist/video2text-0.1.0.tar.gz
```

### 2. Установка в режиме разработки

```bash
# Установка для разработки (изменения применяются сразу)
pip install -e .

# Проверка установки
pip list | grep video2text
```

### 3. Тестирование CLI

```bash
# Проверка help
video2text --help

# Тест на реальном файле
video2text test.mp4 -l ru -o test.txt

# Проверка версии
python -c "import video2text; print(video2text.__version__)"
```

### 4. Тестирование как библиотеки

```python
# test_import.py
from video2text import transcribe_file, __version__

print(f"Version: {__version__}")
print("Import successful!")

# Тест транскрибации
result = transcribe_file("test.mp4", "output.txt", model_size="tiny")
print(f"Segments: {len(result.segments)}")
```

```bash
python test_import.py
```

---

## Публикация на PyPI

### 1. Регистрация на PyPI

1. Перейдите на [https://pypi.org](https://pypi.org)
2. Зарегистрируйте аккаунт
3. Подтвердите email
4. (Опционально) Настройте 2FA

### 2. Настройка API токена

```bash
# Создайте файл ~/.pypirc (в домашней директории)
cat > ~/.pypirc << EOF
[pypi]
username = __token__
password = pypi-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

[testpypi]
username = __token__
password = pypi-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
EOF

# Установите правильные права доступа
chmod 600 ~/.pypirc
```

> **Важно:** Никогда не коммитьте `.pypirc` в репозиторий! Добавьте его в `.gitignore`.

### 3. Публикация на Test PyPI (рекомендуется)

Test PyPI - это тестовый сервер для проверки публикации.

```bash
# Загрузка на Test PyPI
twine upload --repository testpypi dist/*

# Установка с Test PyPI
pip install --index-url https://test.pypi.org/simple/ video2text

# Тестирование с Test PyPI
video2text --help
```

### 4. Публикация на Production PyPI

```bash
# Загрузка на официальный PyPI
twine upload dist/*

# Альтернатива (с указанием репозитория)
twine upload --repository pypi dist/*
```

### 5. Проверка публикации

```bash
# Установка с официального PyPI
pip install video2text

# Проверка версии
pip show video2text

# Тестирование
video2text --help
```

---

## Обновление версии

### 1. Семантическое версионирование

Используйте [Semantic Versioning](https://semver.org/):

- **MAJOR** (0.x.x → 1.0.0): Несовместимые изменения API
- **MINOR** (x.0.x → x.1.0): Добавление функциональности (обратно совместимо)
- **PATCH** (x.x.0 → x.x.1): Исправление багов

### 2. Обновление версии в файлах

Обновите версию в следующих файлах:

**`video2text/__init__.py`:**
```python
__version__ = "0.2.0"  # Новая версия
```

**`setup.py`:**
```python
setup(
    version="0.2.0",  # Новая версия
    ...
)
```

**`pyproject.toml`:**
```toml
[project]
version = "0.2.0"  # Новая версия
```

### 3. Автоматизация обновления (опционально)

```bash
# Функция для обновления версии (добавьте в .bashrc)
update_version() {
    OLD=$1
    NEW=$2
    
    # Обновление в файлах
    sed -i "s/__version__ = \"$OLD\"/__version__ = \"$NEW\"/" video2text/__init__.py
    sed -i "s/version=\"$OLD\"/version=\"$NEW\"/" setup.py
    sed -i "s/version = \"$OLD\"/version = \"$NEW\"/" pyproject.toml
    
    echo "Version updated: $OLD → $NEW"
}

# Использование
update_version "0.1.0" "0.2.0"
```

### 4. Процесс обновления

```bash
# 1. Обновите версию
vim video2text/__init__.py

# 2. Обновите CHANGELOG.md (рекомендуется)
vim CHANGELOG.md

# 3. Очистите старые сборки
rm -rf dist/ build/ *.egg-info/

# 4. Соберите новый пакет
python -m build

# 5. Проверьте содержимое пакета
tar -tzf dist/video2text-*.tar.gz | head -20

# 6. Загрузите на PyPI
twine upload dist/*
```

---

## Устранение проблем

### Проблема 1: Ошибки подключения при сборке

**Ошибка:** `ReadTimeoutError` или `Could not find a version`

**Решение:** Используйте зеркало для России

```bash
# Временная настройка зеркала
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
pip config set global.trusted-host pypi.tuna.tsinghua.edu.cn

# Или используйте прокси
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=http://proxy.example.com:8080
```

### Проблема 2: Ошибка валидации пакета

**Ошибка:** `Check dist/video2text-*.tar.gz: FAILED`

**Решение:** Проверьте правильность метаданных

```bash
# Проверка пакета перед публикацией
twine check dist/*

# Исправьте ошибки в setup.py или pyproject.toml
```

### Проблема 3: Ошибка аутентификации на PyPI

**Ошибка:** `HTTPError: 403 Forbidden`

**Решение:** 

1. Проверьте API токен
2. Убедитесь, что токен имеет права на загрузку
3. Обновите токен в `~/.pypirc`

```bash
# Использование токена напрямую
twine upload dist/* -u __token__ -p pypi-xxxxxxxxx
```

### Проблема 4: Пакет уже существует

**Ошибка:** `HTTPError: 400 Client Error: File already exists`

**Решение:** Увеличьте версию пакета

```bash
# Увеличьте версию в __init__.py
vim video2text/__init__.py

# Пересоберите
rm -rf dist/
python -m build

# Загрузите снова
twine upload dist/*
```

### Проблема 5: Отсутствуют обязательные файлы

**Ошибка:** `error: can't find file 'LICENSE'`

**Решение:** Создайте недостающие файлы

```bash
# Создание LICENSE
cat > LICENSE << EOF
MIT License

Copyright (c) 2024 Your Name

Permission is hereby granted...
EOF

# Создание README.md (если нет)
echo "# video2text" > README.md
```

---

## Быстрые команды

### Полный цикл сборки и публикации

```bash
# 1. Очистка
rm -rf dist/ build/ *.egg-info/

# 2. Обновление версии
sed -i 's/0.1.0/0.2.0/' video2text/__init__.py

# 3. Сборка
python -m build

# 4. Проверка
twine check dist/*

# 5. Тестовая публикация
twine upload --repository testpypi dist/*

# 6. Проверка тестовой установки
pip uninstall video2text -y
pip install --index-url https://test.pypi.org/simple/ video2text

# 7. Боевая публикация
twine upload dist/*
```

### Makefile для автоматизации

Создайте `Makefile` в корне проекта:

```makefile
.PHONY: clean build install test publish publish-test

clean:
	rm -rf build/ dist/ *.egg-info/ video2text.egg-info/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

build: clean
	python -m build

install: build
	pip install dist/*.whl

test:
	python -m pytest tests/ -v

publish-test: build
	twine upload --repository testpypi dist/*

publish: build
	twine upload dist/*

version:
	@echo "Current version: $$(python -c 'import video2text; print(video2text.__version__)')"

all: clean build test publish
```

Использование:

```bash
make clean      # Очистка
make build      # Сборка
make install    # Локальная установка
make publish-test  # Публикация на Test PyPI
make publish    # Публикация на PyPI
```

---

## Полезные ссылки

- [PyPI Official Website](https://pypi.org/)
- [Test PyPI](https://test.pypi.org/)
- [Packaging Python Projects](https://packaging.python.org/tutorials/packaging-projects/)
- [Semantic Versioning](https://semver.org/)
- [Python Packaging User Guide](https://packaging.python.org/)

---

## Чеклист перед публикацией

- [ ] Все тесты проходят успешно
- [ ] Обновлена версия в `__init__.py`
- [ ] Обновлена версия в `setup.py` (если используется)
- [ ] Обновлена версия в `pyproject.toml`
- [ ] Обновлен `CHANGELOG.md` (если есть)
- [ ] `README.md` актуален и содержит примеры
- [ ] Лицензия указана в `LICENSE`
- [ ] Нет секретов/токенов в коде
- [ ] Старые сборки удалены (`rm -rf dist/`)
- [ ] Пакет собирается без ошибок (`python -m build`)
- [ ] Проверен пакет (`twine check dist/*`)
- [ ] Протестирована установка с Test PyPI
- [ ] Подготовлены инструкции для пользователей

---

## Поддержка

Если у вас возникли проблемы:

1. Проверьте [официальную документацию PyPI](https://packaging.python.org/)
2. Проверьте [PyPA](https://www.pypa.io/) для лучших практик
3. Откройте issue в репозитории проекта


Этот файл содержит полную инструкцию по сборке, тестированию и публикации Python библиотеки на PyPI, включая решение типичных проблем и автоматизацию процессов.