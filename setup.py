from setuptools import setup, find_packages
from pathlib import Path

# Чтение README.md
readme_path = Path(__file__).parent / "README.md"
if readme_path.exists():
    with open(readme_path, "r", encoding="utf-8") as fh:
        long_description = fh.read()
else:
    long_description = "Библиотека для транскрибации аудио и видео файлов на основе Whisper"

# Чтение requirements.txt
requirements = []
requirements_path = Path(__file__).parent / "requirements.txt"
if requirements_path.exists():
    with open(requirements_path, "r", encoding="utf-8") as f:
        requirements = [
            line.strip() 
            for line in f 
            if line.strip() and not line.startswith("#")
        ]
else:
    requirements = [
        "faster-whisper>=1.0.0",
        "mutagen>=1.45.0",
    ]

setup(
    name="video2text",
    version="0.1.0",
    author="Alkesandr Krasnov",
    author_email="akrasnov87@gmail.com",
    description="Библиотека для транскрибации аудио и видео файлов на основе Whisper",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/akrasnov87/video2text",
    packages=find_packages(exclude=["tests", "tests.*"]),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "video2text=video2text.cli:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)