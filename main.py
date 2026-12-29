import os
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import mido
from charset_normalizer import from_bytes

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False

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

def clean_title_string(text: str) -> str:
    cleaned = re.sub(r'[\(\[\{]\s*(xg|gs|gm|gm2|karaoke|kar|midi|mid|demo|psu)\s*[\)\]\}]', '', text, flags=re.IGNORECASE)
    cleaned = re.sub(r'\*\s*(xg|gs|gm|gm2)\b', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'^\d{1,3}[\s._-]+', '', cleaned)
    cleaned = cleaned.replace('_', ' ')
    cleaned = re.sub(r'\s+', ' ', cleaned).strip(' -.*')
    return cleaned if cleaned else text.strip()

def clean_filename_text(filename: str) -> str:
    return clean_title_string(os.path.splitext(filename)[0])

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

def bind_standard_edit_menu(widget):
    def delete_selection():
        try:
            if isinstance(widget, tk.Text):
                if widget.tag_ranges("sel"):
                    widget.delete("sel.first", "sel.last")
            else:
                if widget.selection_present():
                    widget.delete("sel.first", "sel.last")
        except tk.TclError:
            pass

    menu = tk.Menu(widget, tearoff=0)
    menu.add_command(label="Вырезать", command=lambda: widget.event_generate("<<Cut>>"))
    menu.add_command(label="Копировать", command=lambda: widget.event_generate("<<Copy>>"))
    menu.add_command(label="Вставить", command=lambda: widget.event_generate("<<Paste>>"))
    menu.add_command(label="Удалить", command=delete_selection)
    menu.add_separator()
    if isinstance(widget, tk.Text):
        menu.add_command(label="Выделить всё", command=lambda: widget.tag_add("sel", "1.0", "end"))
    else:
        menu.add_command(label="Выделить всё", command=lambda: widget.select_range(0, "end"))

    def show_menu(event):
        widget.focus_set()
        menu.tk_popup(event.x_root, event.y_root)

    def on_ctrl_key(event):
        if event.keycode == 67:
            widget.event_generate("<<Copy>>")
            return "break"
        elif event.keycode == 86:
            widget.event_generate("<<Paste>>")
            return "break"
        elif event.keycode == 88:
            widget.event_generate("<<Cut>>")
            return "break"
        elif event.keycode == 65:
            if isinstance(widget, tk.Text):
                widget.tag_add("sel", "1.0", "end")
            else:
                widget.select_range(0, "end")
            return "break"

    widget.bind("<Button-3>", show_menu)
    widget.bind("<Control-KeyPress>", on_ctrl_key)

def read_midi_full_meta(filepath: str) -> dict:
    try:
        mid = mido.MidiFile(filepath, clip=True)
        smf_type = f"SMF {mid.type}"
        standards = set()
        main_title = ""
        main_raw_bytes = b""
        copyright_text = ""
        comment_texts = []
        tracks_info = []

        for idx, track in enumerate(mid.tracks):
            t_name = ""
            for msg in track:
                if msg.type == 'track_name':
                    rb = extract_raw_bytes(msg.name)
                    decoded = smart_decode_bytes(rb).strip()
                    if not t_name:
                        t_name = decoded
                    if idx == 0 and not main_title:
                        main_title = decoded
                        main_raw_bytes = rb
                elif msg.type == 'copyright' and not copyright_text:
                    copyright_text = smart_decode_bytes(extract_raw_bytes(msg.text)).strip()
                elif msg.type == 'text':
                    txt = smart_decode_bytes(extract_raw_bytes(msg.text)).strip()
                    if txt and not txt.startswith('@'):
                        comment_texts.append(txt)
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

            tracks_info.append({"index": idx, "name": t_name})

        std_str = "/".join(sorted(standards)) if standards else "Standard"
        return {
            "ok": True,
            "format": f"{smf_type} ({std_str})",
            "title": main_title,
            "raw_bytes": main_raw_bytes,
            "copyright": copyright_text,
            "text": "\n".join(comment_texts),
            "tracks": tracks_info
        }
    except Exception as e:
        return {
            "ok": False,
            "format": "Unknown",
            "title": f"[Ошибка: {e}]",
            "raw_bytes": b"",
            "copyright": "",
            "text": "",
            "tracks": []
        }

def write_midi_full_meta(
    filepath: str,
    title: str,
    copyright_text: str | None = None,
    comment_text: str | None = None,
    track_names: list[str] | None = None,
    backup: bool = True,
    encoding: str = 'utf-8'
):
    if backup:
        bak_path = filepath + ".bak"
        if not os.path.exists(bak_path):
            shutil.copy2(filepath, bak_path)

    mid = mido.MidiFile(filepath, clip=True)
    if not mid.tracks:
        return

    if track_names is not None:
        for idx, track in enumerate(mid.tracks):
            if idx >= len(track_names):
                break
            new_tname = track_names[idx]
            enc_tname = encode_for_mido(new_tname, encoding)
            found = False
            for msg in track:
                if msg.type == 'track_name':
                    msg.name = enc_tname
                    found = True
                    break
            if not found and new_tname.strip():
                track.insert(0, mido.MetaMessage('track_name', name=enc_tname, time=0))
    else:
        enc_title = encode_for_mido(title, encoding)
        found = False
        for msg in mid.tracks[0]:
            if msg.type == 'track_name':
                msg.name = enc_title
                found = True
                break
        if not found:
            mid.tracks[0].insert(0, mido.MetaMessage('track_name', name=enc_title, time=0))

    if copyright_text is not None:
        enc_copy = encode_for_mido(copyright_text, encoding)
        found_copy = False
        for track in mid.tracks:
            for msg in track:
                if msg.type == 'copyright':
                    msg.text = enc_copy
                    found_copy = True
                    break
            if found_copy:
                break
        if not found_copy and copyright_text.strip():
            mid.tracks[0].insert(0, mido.MetaMessage('copyright', text=enc_copy, time=0))

    if comment_text is not None:
        enc_comm = encode_for_mido(comment_text, encoding)
        found_text = False
        for track in mid.tracks:
            for msg in track:
                if msg.type == 'text' and not getattr(msg, 'text', '').startswith('@'):
                    msg.text = enc_comm
                    found_text = True
                    break
            if found_text:
                break
        if not found_text and comment_text.strip():
            mid.tracks[0].insert(0, mido.MetaMessage('text', text=enc_comm, time=0))

    mid.save(filepath)

class FullMetaEditorDialog(tk.Toplevel):
    def __init__(self, parent, filename: str, meta: dict):
        super().__init__(parent)
        self.title(f"Карточка метаданных: {filename}")
        self.geometry("720x580")
        self.resizable(True, True)
        self.filename = filename
        self.result = None

        title_frame = ttk.LabelFrame(self, text="1. Название композиции (Track 0 — track_name)", padding=8)
        title_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

        self.title_var = tk.StringVar(value=meta.get("title", ""))
        title_entry = ttk.Entry(title_frame, textvariable=self.title_var, font=("Segoe UI", 10))
        title_entry.pack(fill=tk.X, pady=(0, 5))
        bind_standard_edit_menu(title_entry)

        t_btns = ttk.Frame(title_frame)
        t_btns.pack(fill=tk.X)
        ttk.Button(t_btns, text="Взять из имени файла", command=self._fill_from_filename).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(t_btns, text="Очистить от тегов (*XG/GS)", command=self._clean_title).pack(side=tk.LEFT)

        copy_frame = ttk.LabelFrame(self, text="2. Авторские права / Издатель (copyright)", padding=8)
        copy_frame.pack(fill=tk.X, padx=10, pady=5)

        self.copy_var = tk.StringVar(value=meta.get("copyright", ""))
        copy_entry = ttk.Entry(copy_frame, textvariable=self.copy_var, font=("Segoe UI", 10))
        copy_entry.pack(fill=tk.X)
        bind_standard_edit_menu(copy_entry)

        text_frame = ttk.LabelFrame(self, text="3. Текст / Примечания внутри MIDI (text)", padding=8)
        text_frame.pack(fill=tk.X, padx=10, pady=5)

        self.text_widget = tk.Text(text_frame, wrap=tk.WORD, height=3, font=("Segoe UI", 9))
        self.text_widget.insert("1.0", meta.get("text", ""))
        self.text_widget.pack(fill=tk.X)
        bind_standard_edit_menu(self.text_widget)

        tracks_frame = ttk.LabelFrame(
            self,
            text="4. Дорожки внутри файла (выберите дорожку для правки в поле ниже)",
            padding=8
        )
        tracks_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        tree_box = ttk.Frame(tracks_frame)
        tree_box.pack(fill=tk.BOTH, expand=True)

        self.tracks_tree = ttk.Treeview(tree_box, columns=("idx", "tname"), show="headings", height=6, selectmode="browse")
        self.tracks_tree.heading("idx", text="№ дорожки")
        self.tracks_tree.heading("tname", text="Название дорожки (track_name)")
        self.tracks_tree.column("idx", width=95, stretch=False)
        self.tracks_tree.column("tname", width=560, stretch=True)

        t_scroll = ttk.Scrollbar(tree_box, orient=tk.VERTICAL, command=self.tracks_tree.yview)
        self.tracks_tree.configure(yscrollcommand=t_scroll.set)
        self.tracks_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        t_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        edit_bar = ttk.Frame(tracks_frame)
        edit_bar.pack(fill=tk.X, pady=(8, 0))

        self.selected_track_lbl = ttk.Label(edit_bar, text="Выберите дорожку:", width=18)
        self.selected_track_lbl.pack(side=tk.LEFT)

        self.track_edit_var = tk.StringVar()
        self.track_edit_entry = ttk.Entry(edit_bar, textvariable=self.track_edit_var, font=("Segoe UI", 10))
        self.track_edit_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        bind_standard_edit_menu(self.track_edit_entry)

        self.track_list = [dict(t) for t in meta.get("tracks", [])]
        if not self.track_list:
            self.track_list = [{"index": 0, "name": self.title_var.get()}]
        else:
            self.track_list[0]["name"] = self.title_var.get()

        for t in self.track_list:
            self.tracks_tree.insert("", tk.END, iid=str(t["index"]), values=(f"Track {t['index']}", t["name"]))

        self._updating_entry = False
        self.tracks_tree.bind("<<TreeviewSelect>>", self._on_track_select)
        self.tracks_tree.bind("<Control-KeyPress>", self._on_tree_ctrl_key)
        self.tracks_tree.bind("<Delete>", lambda e: self._delete_selected_track_text())
        self.track_edit_var.trace_add("write", self._on_track_entry_changed)
        self.title_var.trace_add("write", self._sync_track0_from_title)

        tree_menu = tk.Menu(self.tracks_tree, tearoff=0)
        tree_menu.add_command(label="Вырезать", command=self._cut_selected_track_text)
        tree_menu.add_command(label="Копировать", command=self._copy_selected_track_text)
        tree_menu.add_command(label="Вставить", command=self._paste_to_selected_track)
        tree_menu.add_command(label="Удалить", command=self._delete_selected_track_text)
        self.tracks_tree.bind("<Button-3>", lambda e: self._show_tree_menu(e, tree_menu))

        bottom = ttk.Frame(self, padding=10)
        bottom.pack(fill=tk.X)
        ttk.Button(bottom, text="Отмена", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(bottom, text="Применить к файлу", command=self._apply).pack(side=tk.RIGHT)

        self.transient(parent)
        self.grab_set()
        title_entry.focus_set()
        parent.wait_window(self)

    def _show_tree_menu(self, event, menu):
        row = self.tracks_tree.identify_row(event.y)
        if row:
            self.tracks_tree.selection_set(row)
            menu.tk_popup(event.x_root, event.y_root)

    def _on_track_select(self, _):
        sel = self.tracks_tree.selection()
        self._updating_entry = True
        if sel:
            idx = int(sel[0])
            self.selected_track_lbl.config(text=f"Track {idx}:")
            self.track_edit_var.set(self.track_list[idx]["name"])
        else:
            self.selected_track_lbl.config(text="Выберите дорожку:")
            self.track_edit_var.set("")
        self._updating_entry = False

    def _on_track_entry_changed(self, *_):
        if self._updating_entry:
            return
        sel = self.tracks_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        new_val = self.track_edit_var.get()
        self.track_list[idx]["name"] = new_val
        self.tracks_tree.item(str(idx), values=(f"Track {idx}", new_val))
        if idx == 0:
            self.title_var.set(new_val)

    def _sync_track0_from_title(self, *_):
        new_t = self.title_var.get()
        if self.track_list:
            self.track_list[0]["name"] = new_t
            if self.tracks_tree.exists("0"):
                self.tracks_tree.item("0", values=("Track 0", new_t))
            sel = self.tracks_tree.selection()
            if sel and sel[0] == "0" and not self._updating_entry:
                self._updating_entry = True
                self.track_edit_var.set(new_t)
                self._updating_entry = False

    def _on_tree_ctrl_key(self, event):
        if event.keycode == 67:
            self._copy_selected_track_text()
            return "break"
        elif event.keycode == 88:
            self._cut_selected_track_text()
            return "break"
        elif event.keycode == 86:
            self._paste_to_selected_track()
            return "break"

    def _copy_selected_track_text(self):
        sel = self.tracks_tree.selection()
        if sel:
            idx = int(sel[0])
            self.clipboard_clear()
            self.clipboard_append(self.track_list[idx]["name"])

    def _cut_selected_track_text(self):
        self._copy_selected_track_text()
        self._delete_selected_track_text()

    def _paste_to_selected_track(self):
        sel = self.tracks_tree.selection()
        if sel:
            try:
                pasted = self.clipboard_get()
                self.track_edit_var.set(pasted)
            except tk.TclError:
                pass

    def _delete_selected_track_text(self):
        sel = self.tracks_tree.selection()
        if sel:
            self.track_edit_var.set("")

    def _fill_from_filename(self):
        self.title_var.set(clean_filename_text(self.filename))

    def _clean_title(self):
        self.title_var.set(clean_title_string(self.title_var.get()))

    def _apply(self):
        self.result = {
            "title": self.title_var.get(),
            "copyright": self.copy_var.get(),
            "text": self.text_widget.get("1.0", "end-1c"),
            "tracks": [t["name"] for t in self.track_list]
        }
        self.destroy()

class MidiMetaEditorApp:
    MAX_WARN_FILES = 1000

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MIDI Meta Editor (Open Source)")
        self.root.geometry("1260x660")

        self.files_data = {}
        self.loaded_paths = set()
        self.meta_store = {}
        self.backup_var = tk.BooleanVar(value=True)
        self.save_encoding_var = tk.StringVar(value="utf-8")

        self._build_ui()
        self._setup_drag_and_drop()

    @staticmethod
    def _display_text(text: str) -> str:
        return text.replace("\r\n", " ↵ ").replace("\n", " ↵ ").replace("\r", " ↵ ")

    def _build_ui(self):
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        ttk.Button(top_frame, text="📄 Открыть файлы", command=self.load_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(top_frame, text="📂 Открыть папку", command=self.load_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="🗑 Очистить список", command=self.clear_all).pack(side=tk.LEFT, padx=5)

        ttk.Checkbutton(top_frame, text="Делать бэкап (.bak)", variable=self.backup_var).pack(side=tk.RIGHT, padx=5)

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
            text="Пакетные действия для названия композиции (двойной клик по строке — открыть все теги и дорожки файла)",
            padding=10
        )
        actions_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(actions_frame, text="📄 Взять из имени файла", command=self.action_from_filename).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🧹 Почистить названия", command=self.action_clean_titles).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="Empty → Имя файла", command=self.action_fill_empty).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🔤 Принудительно CP1251", command=self.action_fix_encoding).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="🌐 В транслит", command=self.action_translit).pack(side=tk.LEFT, padx=4)
        ttk.Button(actions_frame, text="↩️ Откатить", command=self.action_revert).pack(side=tk.RIGHT, padx=4)

        table_frame = ttk.Frame(self.root, padding=10)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("filename", "format", "current_title", "new_title", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("filename", text="Файл на диске")
        self.tree.heading("format", text="Формат")
        self.tree.heading("current_title", text="Название в MIDI (Track 0)")
        self.tree.heading("new_title", text="Новое название")
        self.tree.heading("status", text="Статус / Доп. поля")

        self.tree.column("filename", width=220, minwidth=120, stretch=False)
        self.tree.column("format", width=115, minwidth=95, stretch=False)
        self.tree.column("current_title", width=285, minwidth=150, stretch=False)
        self.tree.column("new_title", width=310, minwidth=180, stretch=False)
        self.tree.column("status", width=250, minwidth=140, stretch=True)

        v_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Delete>", lambda e: self.remove_selected_rows())
        self.tree.bind("<Shift-MouseWheel>", lambda e: self.tree.xview_scroll(int(-1 * (e.delta / 120)), "units"))

        bottom_frame = ttk.Frame(self.root, padding=10)
        bottom_frame.pack(fill=tk.X)

        dnd_hint = "или перетащите файлы/папки прямо в окно" if HAS_DND else ""
        self.status_label = ttk.Label(bottom_frame, text=f"Готово к работе. Выберите файлы, папку {dnd_hint}.")
        self.status_label.pack(side=tk.LEFT)

        ttk.Button(bottom_frame, text="💾 Сохранить изменения в MIDI", command=self.save_all).pack(side=tk.RIGHT, padx=5)

    def _setup_drag_and_drop(self):
        if not HAS_DND:
            return
        self.root.drop_target_register(DND_FILES)
        self.root.dnd_bind("<<Drop>>", self._on_drop)

    def _on_drop(self, event):
        raw_paths = self.root.tk.splitlist(event.data)
        self.process_paths(raw_paths, clear_before=False)

    def clear_all(self):
        self.tree.delete(*self.tree.get_children())
        self.files_data.clear()
        self.loaded_paths.clear()
        self.meta_store.clear()
        self.status_label.config(text="Список очищен.")

    def remove_selected_rows(self):
        selected = self.tree.selection()
        if not selected:
            return
        for item_id in selected:
            path = self.files_data.pop(item_id, None)
            if path:
                self.loaded_paths.discard(os.path.normcase(os.path.abspath(path)))
            self.meta_store.pop(item_id, None)
            self.tree.delete(item_id)
        self.status_label.config(text=f"Файлов в списке: {len(self.files_data)}")

    def _target_items(self):
        selected = self.tree.selection()
        return selected if selected else self.tree.get_children()

    def _update_row_new_title(self, item_id: str, new_raw_text: str, status_text: str):
        self.meta_store[item_id]["new_title"] = new_raw_text
        vals = list(self.tree.item(item_id, "values"))
        vals[3] = self._display_text(new_raw_text)
        vals[4] = status_text
        self.tree.item(item_id, values=vals)

    def load_files(self):
        files = filedialog.askopenfilenames(
            title="Выберите один или несколько MIDI файлов",
            filetypes=[("MIDI файлы", "*.mid *.midi"), ("Все файлы", "*.*")]
        )
        if files:
            self.process_paths(files, clear_before=False)

    def load_folder(self):
        folder = filedialog.askdirectory(title="Выберите папку с MIDI файлами")
        if folder:
            self.process_paths([folder], clear_before=True)

    def process_paths(self, paths, clear_before: bool = False):
        candidate_files = []

        for p in paths:
            clean_p = p.strip("{}")
            if os.path.isfile(clean_p):
                if clean_p.lower().endswith((".mid", ".midi")):
                    candidate_files.append(clean_p)
            elif os.path.isdir(clean_p):
                for root_dir, _, files in os.walk(clean_p):
                    for file in sorted(files):
                        if file.lower().endswith((".mid", ".midi")):
                            candidate_files.append(os.path.join(root_dir, file))

        if not candidate_files:
            messagebox.showinfo("Нет файлов", "MIDI-файлы (.mid, .midi) не найдены.")
            return

        if len(candidate_files) > self.MAX_WARN_FILES:
            proceed = messagebox.askyesno(
                "Обнаружено очень много файлов",
                f"Найдено файлов: {len(candidate_files)}.\n"
                f"Загрузка такого большого объёма может занять продолжительное время.\n\n"
                f"Загрузить только первые {self.MAX_WARN_FILES} файлов?\n"
                f"• «Да» — загрузить первые {self.MAX_WARN_FILES} шт.\n"
                f"• «Нет» — загрузить все {len(candidate_files)} шт."
            )
            if proceed:
                candidate_files = candidate_files[:self.MAX_WARN_FILES]

        if clear_before:
            self.clear_all()

        added = 0
        total = len(candidate_files)

        for i, full_path in enumerate(candidate_files, start=1):
            norm_path = os.path.normcase(os.path.abspath(full_path))
            if norm_path in self.loaded_paths:
                continue

            meta = read_midi_full_meta(full_path)
            cur_title = meta["title"]
            disp = self._display_text(cur_title)
            filename = os.path.basename(full_path)

            info_parts = [f"дорожек: {len(meta['tracks'])}"]
            if meta["copyright"]:
                info_parts.append("©")
            if meta["text"]:
                info_parts.append("text")
            status = f"Загружен ({', '.join(info_parts)})"

            item_id = self.tree.insert(
                "", tk.END,
                values=(filename, meta["format"], disp, disp, status)
            )
            self.files_data[item_id] = full_path
            self.loaded_paths.add(norm_path)
            self.meta_store[item_id] = {
                "orig_title": cur_title,
                "new_title": cur_title,
                "raw_bytes": meta["raw_bytes"],
                "copyright": meta["copyright"],
                "text": meta["text"],
                "tracks": meta["tracks"],
                "edited_full": None
            }
            added += 1

            if i % 100 == 0:
                self.status_label.config(text=f"Загрузка: {i} из {total}...")
                self.root.update_idletasks()

        self.status_label.config(text=f"Добавлено: {added} | Всего в списке: {len(self.files_data)}")

    def on_double_click(self, event):
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        vals = self.tree.item(item_id, "values")
        st = self.meta_store[item_id]

        current_card_data = {
            "title": st["new_title"],
            "copyright": st["edited_full"]["copyright"] if st["edited_full"] else st["copyright"],
            "text": st["edited_full"]["text"] if st["edited_full"] else st["text"],
            "tracks": (
                [{"index": i, "name": n} for i, n in enumerate(st["edited_full"]["tracks"])]
                if st["edited_full"] else st["tracks"]
            )
        }

        dialog = FullMetaEditorDialog(self.root, vals[0], current_card_data)
        if dialog.result is not None:
            st["edited_full"] = dialog.result
            self._update_row_new_title(item_id, dialog.result["title"], "Изменена карточка файла")

    def action_from_filename(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            base_name = clean_filename_text(vals[0])
            self._update_row_new_title(item_id, base_name, "Из имени файла")

    def action_clean_titles(self):
        for item_id in self._target_items():
            cur_new = self.meta_store[item_id]["new_title"]
            if cur_new.strip():
                cleaned = clean_title_string(cur_new)
                if cleaned != cur_new:
                    self._update_row_new_title(item_id, cleaned, "Очищено от тегов")

    def action_fill_empty(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            raw_cur = self.meta_store[item_id]["orig_title"]
            clean_current = raw_cur.strip(" \r\n\t-_.*#@!0123456789")
            if not raw_cur.strip() or not clean_current:
                base_name = clean_filename_text(vals[0])
                self._update_row_new_title(item_id, base_name, "Заполнено из имени")

    def action_fix_encoding(self):
        for item_id in self._target_items():
            raw_bytes = self.meta_store[item_id].get("raw_bytes", b"")
            if raw_bytes:
                fixed = raw_bytes.decode("cp1251", errors="replace")
                if fixed != self.meta_store[item_id]["new_title"]:
                    self._update_row_new_title(item_id, fixed, "Кодировка CP1251")

    def action_translit(self):
        for item_id in self._target_items():
            raw_new = self.meta_store[item_id]["new_title"]
            trans = to_translit(raw_new)
            if trans != raw_new:
                self._update_row_new_title(item_id, trans, "Транслит")

    def action_revert(self):
        for item_id in self._target_items():
            st = self.meta_store[item_id]
            st["edited_full"] = None
            orig = st["orig_title"]
            self._update_row_new_title(item_id, orig, "Откат к исходному")

    def save_all(self):
        changed = 0
        errors = 0
        enc = self.save_encoding_var.get()
        for item_id in self.tree.get_children():
            st = self.meta_store[item_id]
            old_raw = st["orig_title"]
            new_raw = st["new_title"]
            full_edit = st["edited_full"]
            vals = list(self.tree.item(item_id, "values"))

            if old_raw != new_raw or full_edit is not None:
                try:
                    if full_edit is not None:
                        write_midi_full_meta(
                            self.files_data[item_id],
                            title=full_edit["title"],
                            copyright_text=full_edit["copyright"],
                            comment_text=full_edit["text"],
                            track_names=full_edit["tracks"],
                            backup=self.backup_var.get(),
                            encoding=enc
                        )
                        st["copyright"] = full_edit["copyright"]
                        st["text"] = full_edit["text"]
                        st["tracks"] = [{"index": i, "name": n} for i, n in enumerate(full_edit["tracks"])]
                        st["edited_full"] = None
                    else:
                        write_midi_full_meta(
                            self.files_data[item_id],
                            title=new_raw,
                            backup=self.backup_var.get(),
                            encoding=enc
                        )

                    st["orig_title"] = new_raw
                    st["raw_bytes"] = new_raw.encode(enc, errors='replace')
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
    root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
    app = MidiMetaEditorApp(root)
    root.mainloop()
