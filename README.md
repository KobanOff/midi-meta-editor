<div align="center">

# 🎹 MIDI Meta Editor

**Открытая утилита с графическим интерфейсом для пакетного редактирования метаданных, исправления кодировок и распознавания мелодий внутри MIDI-файлов.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)]()
[![Build Status](https://github.com/KobanOff/midi-meta-editor/actions/workflows/build.yml/badge.svg)](https://github.com/KobanOff/midi-meta-editor/actions)

![SMF 0/1](https://img.shields.io/badge/SMF-0%20%7C%201-6e7681)
![GM](https://img.shields.io/badge/GM-Standard-8957e5)
![GM2](https://img.shields.io/badge/GM2-Supported-00b4d8)
![GS](https://img.shields.io/badge/Roland%20GS-Supported-f77f00)
![XG](https://img.shields.io/badge/Yamaha%20XG-Supported-2ea44f)

</div>

---

## ✨ Возможности программы

| Инструмент | Что делает |
| :--- | :--- |
| 🔍 **Анализ форматов** | Автоматически определяет контейнер (`SMF 0` / `SMF 1`) и стандарты синтезаторов (`GM`, `GM2`, `GS`, `XG`). |
| 📝 **Умная таблица и редактор** | Поддерживает длинные и многострочные названия (с горизонтальной прокруткой и удобным окном правки по двойному клику). |
| 📄 **Пакетное заполнение** | Подставляет имя `.mid`-файла в метаданные трека — для всех файлов сразу или только для пустых/мусорных полей. |
| 🔤 **Лечение кодировок** | Исправляет старую «битую» кириллицу (`Windows-1251` → `UTF-8`) и умеет переводить названия в транслит для железных синтезаторов. |
| 🎵 **Распознавание по звуку** | Синтезирует аудио из MIDI через открытый **FluidSynth** (`.sf2`) и определяет композицию через `ShazamIO` **без API-ключей и регистрации**. |
| 🛡️ **Безопасная запись** | Перед изменением файла автоматически сохраняет резервную копию `.bak` (можно отключить галочкой). |

---

## 🚀 Быстрый старт

### Вариант 1: Готовая сборка для Windows (`.exe`)
1. Перейдите во вкладку [**Releases**](https://github.com/KobanOff/midi-meta-editor/releases) (или [**Actions**](https://github.com/KobanOff/midi-meta-editor/actions)).
2. Скачайте актуальный файл `MidiMetaEditor.exe`.
3. Запустите программу — установка Python не требуется.

### Вариант 2: Запуск из исходного кода
1. Клонируйте репозиторий и установите зависимости:
   ```bash
   git clone https://github.com/KobanOff/midi-meta-editor.git
   cd midi-meta-editor
   pip install -r requirements.txt
   ```
2. Запустите графический интерфейс:
   ```bash
   python main.py
   ```

---

## 🎹 Настройка распознавания мелодий по звуку

Функция **«Определить по звуку»** работает на базе 100% открытых инструментов:
1. Установите открытый программный синтезатор [**FluidSynth**](https://www.fluidsynth.org/) и убедитесь, что он добавлен в системную переменную `PATH`.
2. Скачайте любой бесплатный банк инструментов **SoundFont (`.sf2`)** — например, *GeneralUser GS* или *FluidR3_GM*.
3. В окне программы нажмите **«🎹 Выбрать SoundFont (.sf2)»**, укажите скачанный файл, выделите нужные треки и нажмите **«🎵 Определить по звуку»**.

---

## 🤝 Участие и лицензия

Проект полностью открыт и распространяется под лицензией **MIT** — вы можете свободно использовать, изменять и распространять код.  
Нашли баг или хотите предложить новую функцию? Создайте **Issue** или отправьте **Pull Request**!
