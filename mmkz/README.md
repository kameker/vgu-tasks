# Задания 5 и 6 на macOS

Понадобятся macOS 13 или новее и Python 3.13. У OpenCV Contrib 4.12 есть готовые пакеты для Apple Silicon и Intel. [Пакеты OpenCV для macOS](https://pypi.org/project/opencv-contrib-python/4.12.0.88/#files)

## Установка

Если Python 3.13 ещё не установлен, скачайте его с [python.org](https://www.python.org/downloads/macos/) или установите через Homebrew командой `brew install python@3.13`.

Выполните из корня репозитория `vgu-tasks`:

```bash
cd mmkz
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install opencv-contrib-python==4.12.0.88 numpy matplotlib Pillow
```

## Запуск

Из папки `mmkz` с активным окружением:

```bash
python task5/lab_analysis.py
python task6/lab_contours.py
```

Результаты сохраняются в `task5/results` и `task6/results`. Можно запустить каждое из двух упражнений отдельно:

```bash
python task5/lab_analysis.py --remove task5/person.png
python task6/lab_contours.py --gestures-only
```

В упражнении по удалению человека выделите прямоугольник мышью и нажмите Return. Для распознавания жестов используются фотографии `1.jpg`–`5.jpg` в папке `task6`.
