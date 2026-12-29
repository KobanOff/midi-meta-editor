<div align="center">

# 🎹 MIDI Meta Editor

**Открытая утилита с графическим интерфейсом для пакетного редактирования метаданных, исправления кодировок и настройки инструментов внутри MIDI-файлов.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)]()
[![Build Status](https://github.com/KobanOff/midi-meta-editor/actions/workflows/build-windows.yml/badge.svg)](https://github.com/KobanOff/midi-meta-editor/actions)

![SMF 0/1](https://img.shields.io/badge/Format-SMF%200%2F1-blueviolet.svg)
![GM](https://img.shields.io/badge/Standard-GM-green.svg)
![GM2](https://img.shields.io/badge/Standard-GM2-green.svg)
![GS](https://img.shields.io/badge/Standard-Roland%20GS-orange.svg)
![XG](https://img.shields.io/badge/Standard-Yamaha%20XG-red.svg)

</div>

---

## ✨ Возможности программы

| Инструмент | Что делает |
| :--- | :--- |
| 📂 **Гибкая загрузка и Drag-and-Drop** | Открывает отдельные файлы, группы файлов (`Ctrl` / `Shift`), папки целиком или перетаскиванием прямо в окно (с защитой от дубликатов и перегрузки на больших архивах). |
| 🔍 **Анализ форматов** | Автоматически определяет контейнер (`SMF 0` / `SMF 1`), темп (`BPM`) и стандарты синтезаторов (`GM`, `GM2`, `GS`, `XG`). |
| 🎹 **Инспектор 16 MIDI-каналов** | По двойному клику показывает все активные каналы, нотные диапазоны, громкость/панораму и позволяет назначить любой из 128 GM-инструментов (`Program Change`) без нарушения структуры файла. |
| 📝 **Умная таблица и редактор** | Поддерживает длинные и многострочные названия (с горизонтальной прокруткой и удобным окном правки тегов и дорожек по двойному клику). |
| 📄 **Пакетное заполнение** | Подставляет имя `.mid`-файла в метаданные трека — для всех файлов сразу или только для пустых/мусорных полей, а также приводит треки к единому стандарту без смены `SMF 0` / `SMF 1`. |
| 🔤 **Лечение кодировок** | Исправляет старую «битую» кириллицу (`Windows-1251` → `UTF-8`, двойную перекодировку `CP1251 ↔ CP866`) и умеет переводить названия в транслит для железных синтезаторов. |
| 🛡️ **Безопасная запись** | Перед изменением файла автоматически сохраняет резервную копию `.bak` (можно отключить галочкой) и позволяет выбрать кодировку записи (`UTF-8` или `CP1251`). |

---

## 🚀 Быстрый старт

### Вариант 1: Готовая сборка для Windows, Linux и macOS
1. Перейдите во вкладку [**Releases**](https://github.com) (или [**Actions**](https://github.com)).
2. Скачайте актуальный архив для вашей системы (например, `MidiMetaEditor-Windows-x64.zip`).
3. Распакуйте и запустите `MidiMetaEditor.exe` — установка Python не требуется.

### Вариант 2: Запуск из исходного кода
1. Клонируйте репозиторий и установите зависимости:
   ```bash
   git clone https://github.com
   cd midi-meta-editor
   pip install -r requirements.txt
   ```
2. Запустите графический интерфейс:
   ```bash
   python main.py
   ```

---

## 🤝 Участие и лицензия

Проект полностью открыт и распространяется под лицензией **MIT** — вы можете свободно использовать, изменять и распространять код.  
Нашли баг или хотите предложить новую функцию? Создайте **Issue** или отправьте **Pull Request**!
