import os
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import mido
from charset_normalizer import from_bytes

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

GENERIC_NAMES = {
    "track 1", "track 01", "track01", "untitled", "noname", "no name",
    "sequence", "song", "midi", "music", "new song", "by", "created by",
    "неизв.автор", "неизв. автор", "unknown"
}

JUNK_TAG_PREFIXES = (
    "@", "creator:", "soft", "converted with", "http://", "https://", "www."
)

def to_translit(text: str) -> str:
    return ''.join(TRANSLIT_MAP.get(ch, ch) for ch in text)

def clean_filename_text(filename: str) -> str:
    """Очищает имя файла от тегов (XG), [GS], номеров треков и подчёркиваний."""
    name = os.path.splitext(filename)[0]
    name = re.sub(r'[\(\[\{]\s*(xg|gs|gm|gm2|karaoke|kar|midi|mid|demo|psu)\s*[\)\]\}]', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^\d{1,3}[\s._-]+', '', name)
    name = name.replace('_', ' ')
    name = re.sub(r'\s+', ' ', name).strip(' -.')
    return name if name else os.path.splitext(filename)[0]

def clean_tag_value(text: str) -> str:
    """Очищает тег от рамок из символов '====' и лишних пробелов."""
    cleaned = re.sub(r'[=\-*#_~]{3,}', ' ', text)
    cleaned = " ".join(cleaned.split()).strip()
    return cleaned

def is_useful_tag(text: str) -> bool:
    low = text.lower().strip()
    if not low or len(low) < 2 or len(low) > 120:
        return False
    if low in GENERIC_NAMES:
        return False
    if any(low.startswith(p) for p in JUNK_TAG_PREFIXES):
        return False
    # Отсеиваем дубли слов вроде "неизв.автор неизв.автор"
    parts = low.split()
    if len(parts) == 2 and parts[0] == parts[1] and parts[0] in GENERIC_NAMES:
        return False
    return True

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

    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        pass

    cyr_bytes = sum(1 for b in raw if (0xC0 <= b <= 0xFF) or b in (0xA8, 0xB8))
    if cyr_bytes >= 2:
        try:
            return raw.decode('cp1251')
        except UnicodeDecodeError:
            pass

    best = from_bytes(raw).best()
    if best is not None:
        return str(best)

    return raw.decode('latin1', errors='replace')

def encode_for_mido(text: str, encoding: str = 'utf-8') -> str:
    try:
        return text.encode(encoding, errors='replace').decode('latin1')
    except Exception:
        return text.encode('utf-8').decode('latin1')

def analyze_midi(filepath: str) -> tuple[str, bytes, str, str]:
    """Возвращает (название_трека, исходные_байты, формат_MIDI, доп_инфо_из_тегов)."""
    try:
        mid = mido.MidiFile(filepath, clip=True)
        smf_type = f"SMF {mid.type}"
        standards = set()
        track_title = ""
        raw_bytes = b""
        extra_tags = []

        for t_idx, track in enumerate(mid.tracks):
            for msg in track:
                if msg.type == 'track_name' and msg.name.strip():
                    rb = extract_raw_bytes(msg.name)
                    decoded = smart_decode_bytes(rb).strip()
                    if t_idx == 0 and not track_title:
                        track_title = decoded
                        raw_bytes = rb
                    elif not track_title and decoded.lower() not in GENERIC_NAMES:
                        track_title = decoded
                        raw_bytes = rb
                    else:
                        cleaned = clean_tag_value(decoded)
                        if is_useful_tag(cleaned) and cleaned.lower() != track_title.lower() and cleaned not in extra_tags:
                            extra_tags.append(cleaned)
                elif msg.type in ('text', 'copyright'):
                    text_val = getattr(msg, 'text', '').strip()
                    if text_val:
                        decoded_txt = smart_decode_bytes(extract_raw_bytes(text_val)).strip()
                        cleaned = clean_tag_value(decoded_txt)
                        if is_useful_tag(cleaned) and cleaned.lower() != track_title.lower() and cleaned not in extra_tags:
                            extra_tags.append(cleaned)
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
        extra_str = " | ".join(extra_tags[:2])
        return track_title, raw_bytes, f"{smf_type} ({std_str})", extra_str
    except Exception as e:
        return f"[Ошибка: {e}]", b"", "Unknown", ""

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
        self.root.geometry("1260x660")

        self.files_data = {}
        self.raw_titles = {}
        self.backup_var = tk.BooleanVar(value=True)
        self.all_tracks_var = tk.BooleanVar(value=False)
        self.save_encoding_var = tk.StringVar(value="utf-8")

        self._build_ui()

    @staticmethod
    def _display_text(text: str) -> str:
        return text.replace("\r\n", " ↵ ").replace("\n", " ↵ ").replace("\r", " ↵ ")

    def _build_ui(self):
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        ttk.Button(top_frame, text="📂 Открыть папку с MIDI", command=self.load_folder).pack(side=tk.LEFT, padx=5)

        ttk.Checkbutton(top_frame, text="Делать бэкап (.bak)", variable=self.backup_var).pack(side=tk.RIGHT, padx=5)
        ttk.Checkbutton(top_frame, text="Писать во все дорожки", variable=self.all_tracks_var).pack(side=tk.RIGHT, padx=5)

        enc_box = ttk.Combobox(
            top_frame,
            textvariable=self.save_encoding_var,
            values=["utf-8", "cp1251"],
            state="readonly",
            width=8
        )
        enc_box.pack(side=tk.RIGHT, padx=5)
        ttk.Label(top_frame, text="Кодировка записи:").pack(side=tk.RIGHT)

        actions_frame = ttk.LabelFrame(
            self.root,
            text="Массовые действия (для выделенных строк, или для всех если ничего не выделено)",
            padding=10
        )
        actions_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(actions_frame, text="📄 Взять из имени файла", command=self.action_from_filename).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🧹 Очистить имя файла", command=self.action_clean_filename).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="Empty → Имя файла", command=self.action_fill_empty).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="➕ Дописать из тегов (2-я строка)", command=self.action_append_extra_tags).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🔤 Принудительно CP1251", command=self.action_fix_encoding).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🌐 В транслит", command=self.action_translit).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="↩️ Откатить", command=self.action_revert).pack(side=tk.RIGHT, padx=4)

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
        self.tree.column("current_title", width=270, minwidth=150, stretch=False)
        self.tree.column("new_title", width=330, minwidth=180, stretch=False)
        self.tree.column("status", width=240, minwidth=140, stretch=True)

        v_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Shift-MouseWheel>", lambda e: self.tree.xview_scroll(int(-1 * (e.delta / 120)), "units"))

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
                    current_title, raw_bytes, midi_format, extra_tags = analyze_midi(full_path)
                    disp = self._display_text(current_title)
                    status = "Загружен"
                    if extra_tags:
                        status = f"Доп. тег: {extra_tags[:28]}"
                    item_id = self.tree.insert(
                        "", tk.END,
                        values=(file, midi_format, disp, disp, status)
                    )
                    self.files_data[item_id] = full_path
                    self.raw_titles[item_id] = {
                        "current": current_title,
                        "new": current_title,
                        "bytes": raw_bytes,
                        "extra": extra_tags
                    }
                    count += 1

        self.status_label.config(text=f"Найдено MIDI файлов: {count}")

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

    def action_clean_filename(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            cleaned = clean_filename_text(vals[0])
            self._update_row_new_title(item_id, cleaned, "Очищено из имени")

    def action_fill_empty(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            raw_cur = self.raw_titles[item_id]["current"]
            clean_current = raw_cur.strip(" \r\n\t-_.*#@!0123456789")
            if not raw_cur.strip() or not clean_current or raw_cur.strip().lower() in GENERIC_NAMES:
                base_name = clean_filename_text(vals[0])
                self._update_row_new_title(item_id, base_name, "Заполнено (было пусто)")

    def action_append_extra_tags(self):
        for item_id in self._target_items():
            extra = self.raw_titles[item_id].get("extra", "")
            if not extra:
                continue
            cur_new = self.raw_titles[item_id]["new"].strip()
            if not cur_new or cur_new.lower() in GENERIC_NAMES:
                self._update_row_new_title(item_id, extra, "Взято из тега")
            elif extra.lower() not in cur_new.lower():
                combined = f"{cur_new}\n{extra}"
                self._update_row_new_title(item_id, combined, "+ Дописана 2-я строка")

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

    def action_revert(self):
        for item_id in self._target_items():
            orig = self.raw_titles[item_id]["current"]
            if self.raw_titles[item_id]["new"] != orig:
                self._update_row_new_title(item_id, orig, "Откат к исходному")

    def save_all(self):
        changed = 0
        errors = 0
        enc = self.save_encoding_var.get()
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
                        encoding=enc
                    )
                    self.raw_titles[item_id]["current"] = new_raw
                    self.raw_titles[item_id]["bytes"] = new_raw.encode(enc, errors='replace')
                    vals[2] = self._display_text(new_raw)
                    vals[4] = f"💾 Сохранено ({enc})"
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
