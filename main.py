import asyncio
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import mido
from charset_normalizer import from_bytes

try:
    from shazamio import Shazam
    SHAZAM_AVAILABLE = True
    SHAZAM_IMPORT_ERR = ""
except Exception as e:
    SHAZAM_AVAILABLE = False
    SHAZAM_IMPORT_ERR = str(e)

TRANSLIT_MAP = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
    'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D', 'Е': 'E', 'Ё': 'Yo',
    'Ж': 'Zh', 'З': 'Z', 'И': 'I', 'Й': 'Y', 'К': 'K', 'Л': 'L', 'М': 'M',
    'Н': 'N', 'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U',
    'Ф': 'F', 'Х': 'Kh', 'Ц': 'Ts', 'Ч': 'Ch', 'Ш': 'Sh', 'Щ': 'Shch',
    'Ъ': '', 'Ы': 'Y', 'Ь': '', 'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya'
}

def to_translit(text: str) -> str:
    return ''.join(TRANSLIT_MAP.get(ch, ch) for ch in text)

def extract_raw_bytes(mido_str: str) -> bytes:
    if not mido_str:
        return b""
    try:
        return mido_str.encode('latin1')
    except UnicodeEncodeError:
        return mido_str.encode('utf-8', errors='replace')

def smart_decode_bytes(raw: bytes) -> str:
    if not raw:
        return ""

    # 1. Чистый ASCII или строгий UTF-8
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        pass

    # 2. Если есть байты кириллицы Windows-1251 (0xC0..0xFF, 0xA8, 0xB8) — проверяем CP1251 раньше CP1250
    cyr_bytes = sum(1 for b in raw if (0xC0 <= b <= 0xFF) or b in (0xA8, 0xB8))
    if cyr_bytes >= 2:
        try:
            return raw.decode('cp1251')
        except UnicodeDecodeError:
            pass

    # 3. Все остальные кодировки и языки (китайский, японский, арабский, польский, немецкий и др.)
    best = from_bytes(raw).best()
    if best is not None:
        return str(best)

    return raw.decode('latin1', errors='replace')

def encode_for_mido(text: str, encoding: str = 'utf-8') -> str:
    try:
        return text.encode(encoding, errors='replace').decode('latin1')
    except Exception:
        return text.encode('utf-8').decode('latin1')

def find_fluidsynth_exe() -> str | None:
    app_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
    for name in ("fluidsynth.exe", "fluidsynth"):
        local_bin = os.path.join(app_dir, name)
        if os.path.exists(local_bin):
            return local_bin
    return shutil.which("fluidsynth")

def analyze_midi(filepath: str) -> tuple[str, bytes, str]:
    """Возвращает (декодированное_название, исходные_байты, формат_MIDI)."""
    try:
        mid = mido.MidiFile(filepath, clip=True)
        smf_type = f"SMF {mid.type}"
        standards = set()
        track_title = ""
        raw_bytes = b""

        for track in mid.tracks:
            for msg in track:
                if msg.type == 'track_name' and not track_title and msg.name.strip():
                    raw_bytes = extract_raw_bytes(msg.name)
                    track_title = smart_decode_bytes(raw_bytes)
                elif msg.type == 'sysex':
                    data = msg.data
                    if len(data) >= 4 and data[0] == 0x7E and data[2] == 0x09 and data[3] == 0x01:
                        standards.add("GM")
                    elif len(data) >= 4 and data[0] == 0x7E and data[2] == 0x09 and data[3] == 0x03:
                        standards.add("GM2")
                    elif len(data) >= 4 and data[0] == 0x41 and data[2] == 0x42:
                        standards.add("GS")
                    elif len(data) >= 4 and data[0] == 0x43 and (data[1] & 0xF0) == 0x10 and data[2] == 0x4C:
                        standards.add("XG")

        std_str = "/".join(sorted(standards)) if standards else "Standard"
        return track_title, raw_bytes, f"{smf_type} ({std_str})"
    except Exception as e:
        return f"[Ошибка: {e}]", b"", "Unknown"

def set_midi_track_name(filepath: str, new_name: str, all_tracks: bool = False, backup: bool = True, encoding: str = 'utf-8'):
    if backup:
        bak_path = filepath + ".bak"
        if not os.path.exists(bak_path):
            shutil.copy2(filepath, bak_path)

    mid = mido.MidiFile(filepath, clip=True)
    if not mid.tracks:
        return

    encoded_name = encode_for_mido(new_name, encoding)
    target_tracks = mid.tracks if all_tracks else [mid.tracks[0]]
    for track in target_tracks:
        found = False
        for msg in track:
            if msg.type == 'track_name':
                msg.name = encoded_name
                found = True
                break
        if not found:
            track.insert(0, mido.MetaMessage('track_name', name=encoded_name, time=0))

    mid.save(filepath)
class MultilineEditDialog(tk.Toplevel):
    def __init__(self, parent, filename: str, initial_text: str):
        super().__init__(parent)
        self.title(f"Редактирование: {filename}")
        self.geometry("540x240")
        self.resizable(True, True)
        self.result = None

        ttk.Label(self, text="Введите новое название (поддерживаются длинные и многострочные имена):").pack(
            anchor=tk.W, padx=10, pady=(10, 5)
        )

        text_frame = ttk.Frame(self)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.text_widget = tk.Text(text_frame, wrap=tk.WORD, height=6, font=("Segoe UI", 10))
        self.text_widget.insert("1.0", initial_text)
        self.text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text_widget.yview)
        self.text_widget.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(btn_frame, text="Очистить переносы (в одну строку)", command=self._flatten).pack(side=tk.LEFT)
        ttk.Button(btn_frame, text="Отмена", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Применить", command=self._save).pack(side=tk.RIGHT)

        self.transient(parent)
        self.grab_set()
        self.text_widget.focus_set()
        parent.wait_window(self)

    def _flatten(self):
        raw = self.text_widget.get("1.0", "end-1c")
        single = " ".join(raw.split())
        self.text_widget.delete("1.0", tk.END)
        self.text_widget.insert("1.0", single)

    def _save(self):
        self.result = self.text_widget.get("1.0", "end-1c")
        self.destroy()

class MidiMetaEditorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MIDI Meta Editor (Open Source)")
        self.root.geometry("1220x660")

        self.files_data = {}
        self.raw_titles = {}
        self.sf2_path = tk.StringVar(value=self._find_default_sf2())
        self.backup_var = tk.BooleanVar(value=True)
        self.all_tracks_var = tk.BooleanVar(value=False)

        self._build_ui()

    def _find_default_sf2(self) -> str:
        app_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(app_dir, "soundfont.sf2"),
            os.path.join(app_dir, "GeneralUser.sf2"),
            "soundfont.sf2",
            "GeneralUser.sf2",
            "/usr/share/sounds/sf2/FluidR3_GM.sf2",
            "/usr/share/soundfonts/default.sf2",
        ]
        for path in candidates:
            if os.path.exists(path):
                return os.path.abspath(path)
        return ""

    @staticmethod
    def _display_text(text: str) -> str:
        return text.replace("\r\n", " ↵ ").replace("\n", " ↵ ").replace("\r", " ↵ ")

    def _build_ui(self):
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        ttk.Button(top_frame, text="📂 Открыть папку с MIDI", command=self.load_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="🎹 Выбрать SoundFont (.sf2)", command=self.select_sf2).pack(side=tk.LEFT, padx=5)

        ttk.Checkbutton(top_frame, text="Делать бэкап (.bak)", variable=self.backup_var).pack(side=tk.RIGHT, padx=5)
        ttk.Checkbutton(top_frame, text="Писать во все дорожки", variable=self.all_tracks_var).pack(side=tk.RIGHT, padx=5)

        actions_frame = ttk.LabelFrame(
            self.root,
            text="Массовые действия (для выделенных строк, или для всех если ничего не выделено)",
            padding=10
        )
        actions_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(actions_frame, text="📄 Взять из имени файла", command=self.action_from_filename).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="Empty → Имя файла", command=self.action_fill_empty).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🔤 Принудительно CP1251", command=self.action_fix_encoding).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🌐 В транслит", command=self.action_translit).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🎵 Определить по звуку (Shazam)", command=self.action_recognize_audio).pack(side=tk.LEFT, padx=4)

        table_frame = ttk.Frame(self.root, padding=10)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("filename", "format", "current_title", "new_title", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("filename", text="Файл на диске")
        self.tree.heading("format", text="Формат")
        self.tree.heading("current_title", text="Текущее название в MIDI")
        self.tree.heading("new_title", text="Новое название (двойной клик)")
        self.tree.heading("status", text="Статус")

        self.tree.column("filename", width=210, minwidth=120, stretch=False)
        self.tree.column("format", width=115, minwidth=95, stretch=False)
        self.tree.column("current_title", width=265, minwidth=150, stretch=False)
        self.tree.column("new_title", width=265, minwidth=150, stretch=False)
        self.tree.column("status", width=300, minwidth=160, stretch=True)

        v_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self.on_double_click)

        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(fill=tk.X)

        self.status_label = ttk.Label(bottom_frame, text="Готово к работе. Выберите папку с .mid файлами.")
        self.status_label.pack(side=tk.LEFT)

        ttk.Button(bottom_frame, text="💾 Сохранить изменения в MIDI", command=self.save_all).pack(side=tk.RIGHT, padx=5)
    def _target_items(self):
        selected = self.tree.selection()
        return selected if selected else self.tree.get_children()

    def _update_row_new_title(self, item_id: str, new_raw_text: str, status_text: str):
        self.raw_titles[item_id]["new"] = new_raw_text
        vals = list(self.tree.item(item_id, "values"))
        vals[3] = self._display_text(new_raw_text)
        vals[4] = status_text
        self.tree.item(item_id, values=vals)

    def load_folder(self):
        folder = filedialog.askdirectory(title="Выберите папку с MIDI файлами")
        if not folder:
            return

        self.tree.delete(*self.tree.get_children())
        self.files_data.clear()
        self.raw_titles.clear()

        count = 0
        for root_dir, _, files in os.walk(folder):
            for file in sorted(files):
                if file.lower().endswith((".mid", ".midi")):
                    full_path = os.path.join(root_dir, file)
                    current_title, raw_bytes, midi_format = analyze_midi(full_path)
                    disp = self._display_text(current_title)
                    item_id = self.tree.insert(
                        "", tk.END,
                        values=(file, midi_format, disp, disp, "Загружен")
                    )
                    self.files_data[item_id] = full_path
                    self.raw_titles[item_id] = {
                        "current": current_title,
                        "new": current_title,
                        "bytes": raw_bytes
                    }
                    count += 1

        self.status_label.config(text=f"Найдено MIDI файлов: {count}")

    def select_sf2(self):
        path = filedialog.askopenfilename(
            title="Выберите SoundFont файл (.sf2)",
            filetypes=[("SoundFont files", "*.sf2"), ("All files", "*.*")]
        )
        if path:
            self.sf2_path.set(path)
            self.status_label.config(text=f"SoundFont подключён: {os.path.basename(path)}")

    def on_double_click(self, event):
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        vals = self.tree.item(item_id, "values")
        current_raw = self.raw_titles[item_id]["new"]
        dialog = MultilineEditDialog(self.root, vals[0], current_raw)
        if dialog.result is not None:
            self._update_row_new_title(item_id, dialog.result, "Изменено вручную")

    def action_from_filename(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            base_name = os.path.splitext(vals[0])[0]
            self._update_row_new_title(item_id, base_name, "Из имени файла")

    def action_fill_empty(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            raw_cur = self.raw_titles[item_id]["current"]
            clean_current = raw_cur.strip(" \r\n\t-_.*#@!0123456789")
            if not raw_cur.strip() or not clean_current:
                base_name = os.path.splitext(vals[0])[0]
                self._update_row_new_title(item_id, base_name, "Заполнено (было пусто)")

    def action_fix_encoding(self):
        for item_id in self._target_items():
            raw_bytes = self.raw_titles[item_id].get("bytes", b"")
            if raw_bytes:
                fixed = raw_bytes.decode("cp1251", errors="replace")
                if fixed != self.raw_titles[item_id]["new"]:
                    self._update_row_new_title(item_id, fixed, "Кодировка CP1251")

    def action_translit(self):
        for item_id in self._target_items():
            raw_new = self.raw_titles[item_id]["new"]
            trans = to_translit(raw_new)
            if trans != raw_new:
                self._update_row_new_title(item_id, trans, "Транслит")

    def action_recognize_audio(self):
        if not SHAZAM_AVAILABLE:
            messagebox.showerror("Ошибка ShazamIO", f"Модуль shazamio недоступен:\n{SHAZAM_IMPORT_ERR}")
            return

        fs_bin = find_fluidsynth_exe()
        if not fs_bin:
            messagebox.showerror(
                "Не найден FluidSynth",
                "Не найден fluidsynth.exe рядом с программой или в системном PATH."
            )
            return

        sf2 = self.sf2_path.get()
        if not sf2 or not os.path.exists(sf2):
            messagebox.showwarning(
                "Нужен SoundFont (.sf2)",
                "Для синтеза звука из MIDI укажите SoundFont-файл (.sf2) через кнопку 'Выбрать SoundFont'."
            )
            return

        items = self._target_items()
        if not items:
            return

        self.status_label.config(text="Запуск распознавания по звуку...")
        threading.Thread(target=self._recognize_worker, args=(items, sf2, fs_bin), daemon=True).start()

    def _recognize_worker(self, items, sf2_path, fs_bin):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        shazam = Shazam()
        creation_flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

        for idx, item_id in enumerate(items, 1):
            midi_path = self.files_data[item_id]
            vals = list(self.tree.item(item_id, "values"))
            self.root.after(0, lambda v=vals[0], i=idx, t=len(items): self.status_label.config(
                text=f"[{i}/{t}] Синтез и поиск: {v}..."
            ))

            wav_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_wav:
                    wav_path = tmp_wav.name

                cmd = [fs_bin, "-ni", "-F", wav_path, "-r", "22050", sf2_path, midi_path]
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=30,
                    creationflags=creation_flags
                )
                if proc.returncode != 0 or not os.path.exists(wav_path) or os.path.getsize(wav_path) < 1000:
                    err_msg = proc.stderr.decode('utf-8', errors='ignore').strip()[:60] or f"код {proc.returncode}"
                    vals[4] = f"Ошибка FluidSynth: {err_msg}"
                    self.root.after(0, lambda iid=item_id, v=vals: self.tree.item(iid, values=v))
                    continue

                result = loop.run_until_complete(shazam.recognize(wav_path))

                track_info = result.get("track")
                if track_info:
                    title = track_info.get("title", "")
                    subtitle = track_info.get("subtitle", "")
                    recognized_name = f"{subtitle} - {title}".strip(" -")
                    self.root.after(0, lambda iid=item_id, name=recognized_name: self._update_row_new_title(
                        iid, name, "✅ Распознано"
                    ))
                else:
                    vals[4] = "❌ Не найдено в Shazam"
                    self.root.after(0, lambda iid=item_id, v=vals: self.tree.item(iid, values=v))

            except Exception as e:
                vals[4] = f"Ошибка: {str(e)[:60]}"
                self.root.after(0, lambda iid=item_id, v=vals: self.tree.item(iid, values=v))
            finally:
                if wav_path and os.path.exists(wav_path):
                    try:
                        os.remove(wav_path)
                    except OSError:
                        pass

        loop.close()
        self.root.after(0, lambda: self.status_label.config(text="Распознавание завершено."))

    def save_all(self):
        changed = 0
        errors = 0
        for item_id in self.tree.get_children():
            old_raw = self.raw_titles[item_id]["current"]
            new_raw = self.raw_titles[item_id]["new"]
            vals = list(self.tree.item(item_id, "values"))

            if old_raw != new_raw:
                try:
                    set_midi_track_name(
                        self.files_data[item_id],
                        new_raw,
                        all_tracks=self.all_tracks_var.get(),
                        backup=self.backup_var.get(),
                        encoding='utf-8'
                    )
                    self.raw_titles[item_id]["current"] = new_raw
                    self.raw_titles[item_id]["bytes"] = new_raw.encode('utf-8')
                    vals[2] = self._display_text(new_raw)
                    vals[4] = "💾 Сохранено"
                    self.tree.item(item_id, values=vals)
                    changed += 1
                except Exception as e:
                    vals[4] = f"Ошибка: {e}"
                    self.tree.item(item_id, values=vals)
                    errors += 1

        messagebox.showinfo("Готово", f"Обновлено файлов: {changed}\nОшибок: {errors}")
        self.status_label.config(text=f"Сохранено файлов: {changed}")

if __name__ == "__main__":
    root = tk.Tk()
    app = MidiMetaEditorApp(root)
    root.mainloop()
