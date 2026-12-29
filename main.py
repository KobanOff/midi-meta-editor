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

GM_INSTRUMENTS = [
    "0: Acoustic Grand Piano", "1: Bright Acoustic Piano", "2: Electric Grand Piano",
    "3: Honky-tonk Piano", "4: Electric Piano 1 (Rhodes)", "5: Electric Piano 2 (DX)",
    "6: Harpsichord", "7: Clavi", "8: Celesta", "9: Glockenspiel",
    "10: Music Box", "11: Vibraphone", "12: Marimba", "13: Xylophone",
    "14: Tubular Bells", "15: Dulcimer", "16: Drawbar Organ", "17: Percussive Organ",
    "18: Rock Organ", "19: Church Organ", "20: Reed Organ", "21: Accordion",
    "22: Harmonica", "23: Tango Accordion", "24: Acoustic Guitar (nylon)",
    "25: Acoustic Guitar (steel)", "26: Electric Guitar (jazz)", "27: Electric Guitar (clean)",
    "28: Electric Guitar (muted)", "29: Overdriven Guitar", "30: Distortion Guitar",
    "31: Guitar Harmonics", "32: Acoustic Bass", "33: Electric Bass (finger)",
    "34: Electric Bass (pick)", "35: Fretless Bass", "36: Slap Bass 1",
    "37: Slap Bass 2", "38: Synth Bass 1", "39: Synth Bass 2",
    "40: Violin", "41: Viola", "42: Cello", "43: Contrabass",
    "44: Tremolo Strings", "45: Pizzicato Strings", "46: Orchestral Harp",
    "47: Timpani", "48: String Ensemble 1", "49: String Ensemble 2",
    "50: SynthStrings 1", "51: SynthStrings 2", "52: Choir Aahs",
    "53: Voice Oohs", "54: Synth Voice", "55: Orchestra Hit",
    "56: Trumpet", "57: Trombone", "58: Tuba", "59: Muted Trumpet",
    "60: French Horn", "61: Brass Section", "62: SynthBrass 1",
    "63: SynthBrass 2", "64: Soprano Sax", "65: Alto Sax",
    "66: Tenor Sax", "67: Baritone Sax", "68: Oboe", "69: English Horn",
    "70: Bassoon", "71: Clarinet", "72: Piccolo", "73: Flute",
    "74: Recorder", "75: Pan Flute", "76: Blown Bottle", "77: Shakuhachi",
    "78: Whistle", "79: Ocarina", "80: Lead 1 (square)", "81: Lead 2 (sawtooth)",
    "82: Lead 3 (calliope)", "83: Lead 4 (chiff)", "84: Lead 5 (charang)",
    "85: Lead 6 (voice)", "86: Lead 7 (fifths)", "87: Lead 8 (bass + lead)",
    "88: Pad 1 (new age)", "89: Pad 2 (warm)", "90: Pad 3 (polysynth)",
    "91: Pad 4 (choir)", "92: Pad 5 (bowed)", "93: Pad 6 (metallic)",
    "94: Pad 7 (halo)", "95: Pad 8 (sweep)", "96: FX 1 (rain)",
    "97: FX 2 (soundtrack)", "98: FX 3 (crystal)", "99: FX 4 (atmosphere)",
    "100: FX 5 (brightness)", "101: FX 6 (goblins)", "102: FX 7 (echoes)",
    "103: FX 8 (sci-fi)", "104: Sitar", "105: Banjo", "106: Shamisen",
    "107: Koto", "108: Kalimba", "109: Bag pipe", "110: Fiddle",
    "111: Shanai", "112: Tinkle Bell", "113: Agogo", "114: Steel Drums",
    "115: Woodblock", "116: Taiko Drum", "117: Melodic Tom", "118: Synth Drum",
    "119: Reverse Cymbal", "120: Guitar Fret Noise", "121: Breath Noise",
    "122: Seashore", "123: Bird Tweet", "124: Telephone Ring",
    "125: Helicopter", "126: Applause", "127: Gunshot"
]

DRUM_KITS = {
    0: "0: Standard Drum Kit",
    8: "8: Room Drum Kit",
    16: "16: Power Drum Kit",
    24: "24: Electronic Drum Kit",
    25: "25: TR-808 Drum Kit",
    32: "32: Jazz Drum Kit",
    40: "40: Brush Drum Kit",
    48: "48: Orchestra Drum Kit",
    56: "56: SFX Drum Kit"
}

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

def midi_note_to_name(note: int) -> str:
    octave = (note // 12) - 1
    return f"{NOTE_NAMES[note % 12]}{octave}"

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

def score_russian_readability(text: str) -> float:
    if not text:
        return 0.0
    score = 0.0
    vowels = set("аеёиоуыэюяАЕЁИОУЫЭЮЯ")
    consonants = set("бвгджзйклмнпрстфхцчшщБВГДЖЗЙКЛМНПРСТФХЦЧШЩ")
    pseudo_or_junk = set("¦╠└┘┌┐┴┬├─┼═║╣╔╗╚╝╦╩╬▀▄█▌▐░▒▓■□▪▫•◘○◙♂♀♪♫☼►◄↕‼¶§▬↨↑↓→←∟↔▲▼Ѓѓ‚„…†‡€‰‹›‘’“”–—™¤§©®°±µ·»«¿¡¬ÐÑ×ØÞßàáâãäåæçèéêëìíîïðñòóôõö÷øùúûüýþÿ\ufffd")

    prev_type = None
    for i, ch in enumerate(text):
        if ch in vowels or ch in consonants:
            score += 2.0
            if i > 0 and ch.islower():
                score += 0.5
            cur_type = "v" if ch in vowels else "c"
            if prev_type and prev_type != cur_type:
                score += 0.6
            prev_type = cur_type
        elif "a" <= ch.lower() <= "z" or ch.isdigit():
            score += 1.0
            prev_type = None
        elif ch in " -.,!?():;'\"/\\":
            score += 0.5
            prev_type = None
        elif ch in pseudo_or_junk:
            score -= 6.0
            prev_type = None
        elif ch in "Ёў":
            score -= 2.5
            prev_type = None
        else:
            score -= 2.0
            prev_type = None

    if re.search(r'(?:[РСÐÑ][^а-яА-Яa-zA-Z0-9\s]){2,}', text):
        score -= 12.0

    return score

def repair_mojibake_text(text: str, mode: str = "auto") -> str:
    if not text:
        return text

    PATCH_MAP = {
        "L.¦": "А.М",
        "└.╠": "А.М",
        "└.": "А.",
    }

    def fix_line(line: str) -> str:
        s = line
        for bad_pref, good_pref in PATCH_MAP.items():
            if bad_pref in s:
                s = s.replace(bad_pref, good_pref)

        if mode == "cp866_to_cp1251":
            try:
                return s.encode("cp866", errors="ignore").decode("cp1251", errors="replace")
            except Exception:
                return s
        elif mode == "cp1251_to_cp866":
            try:
                return s.encode("cp1251", errors="ignore").decode("cp866", errors="replace")
            except Exception:
                return s
        elif mode == "koi8r_to_cp1251":
            try:
                return s.encode("koi8-r", errors="ignore").decode("cp1251", errors="replace")
            except Exception:
                return s

        candidates = [s]
        for enc_from, enc_to in [
            ("cp866", "cp1251"),
            ("cp1251", "cp866"),
            ("cp1251", "utf-8"),
            ("latin1", "utf-8"),
            ("latin1", "cp1251"),
            ("koi8-r", "cp1251"),
        ]:
            try:
                cand = s.encode(enc_from).decode(enc_to)
                candidates.append(cand)
            except Exception:
                pass

        base_score = score_russian_readability(s)
        best_text = s
        best_score = base_score

        for cand in candidates[1:]:
            sc = score_russian_readability(cand)
            if sc > best_score + 1.5:
                best_score = sc
                best_text = cand

        return best_text

    return "\n".join(fix_line(ln) for ln in text.splitlines())

def smart_decode_bytes(raw: bytes) -> str:
    if not raw:
        return ""
    candidates = []

    try:
        u = raw.decode('utf-8')
        candidates.append(u)
        candidates.append(repair_mojibake_text(u, mode="auto"))
    except UnicodeDecodeError:
        pass

    for enc in ('cp1251', 'cp866', 'koi8-r'):
        try:
            d = raw.decode(enc)
            candidates.append(d)
            candidates.append(repair_mojibake_text(d, mode="auto"))
        except UnicodeDecodeError:
            pass

    best_cn = from_bytes(raw).best()
    if best_cn is not None:
        s_cn = str(best_cn)
        candidates.append(s_cn)
        candidates.append(repair_mojibake_text(s_cn, mode="auto"))

    if not candidates:
        return raw.decode('latin1', errors='replace')

    best_str = candidates[0]
    best_sc = score_russian_readability(best_str)
    for c in candidates[1:]:
        sc = score_russian_readability(c)
        if sc > best_sc + 1.0:
            best_sc = sc
            best_str = c

    return best_str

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
        tempo_bpm = 120

        channels = {
            ch: {
                "channel": ch,
                "notes": 0,
                "min_note": 128,
                "max_note": -1,
                "program": None,
                "volume": None,
                "pan": None
            }
            for ch in range(16)
        }

        for idx, track in enumerate(mid.tracks):
            t_name = ""
            for msg in track:
                if msg.type == 'set_tempo' and tempo_bpm == 120:
                    tempo_bpm = round(mido.tempo2bpm(msg.tempo))
                elif msg.type == 'track_name':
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
                elif hasattr(msg, 'channel'):
                    ch = msg.channel
                    if msg.type == 'note_on' and msg.velocity > 0:
                        channels[ch]["notes"] += 1
                        if msg.note < channels[ch]["min_note"]:
                            channels[ch]["min_note"] = msg.note
                        if msg.note > channels[ch]["max_note"]:
                            channels[ch]["max_note"] = msg.note
                    elif msg.type == 'program_change' and channels[ch]["program"] is None:
                        channels[ch]["program"] = msg.program
                    elif msg.type == 'control_change':
                        if msg.control == 7 and channels[ch]["volume"] is None:
                            channels[ch]["volume"] = msg.value
                        elif msg.control == 10 and channels[ch]["pan"] is None:
                            channels[ch]["pan"] = msg.value

            tracks_info.append({"index": idx, "name": t_name})

        active_channels = [c for c in channels.values() if c["notes"] > 0 or c["program"] is not None]
        missing_pc = sum(1 for c in active_channels if c["notes"] > 0 and c["program"] is None)

        std_str = "/".join(sorted(standards)) if standards else "Standard"
        return {
            "ok": True,
            "format": f"{smf_type} ({std_str})",
            "smf_type": smf_type,
            "tempo": tempo_bpm,
            "title": main_title,
            "raw_bytes": main_raw_bytes,
            "copyright": copyright_text,
            "text": "\n".join(comment_texts),
            "tracks": tracks_info,
            "channels": active_channels,
            "missing_pc": missing_pc
        }
    except Exception as e:
        return {
            "ok": False,
            "format": "Unknown",
            "smf_type": "Unknown",
            "tempo": 120,
            "title": f"[Ошибка: {e}]",
            "raw_bytes": b"",
            "copyright": "",
            "text": "",
            "tracks": [],
            "channels": [],
            "missing_pc": 0
        }

def write_midi_full_meta(
    filepath: str,
    title: str,
    copyright_text: str | None = None,
    comment_text: str | None = None,
    track_names: list[str] | None = None,
    channel_patches: dict[int, int] | None = None,
    add_gm_reset: bool = False,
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

    if add_gm_reset:
        has_reset = False
        for track in mid.tracks:
            for msg in track:
                if msg.type == 'sysex':
                    has_reset = True
                    break
            if has_reset:
                break
        if not has_reset:
            mid.tracks[0].insert(0, mido.Message('sysex', data=(0x7E, 0x7F, 0x09, 0x01), time=0))

    if channel_patches:
        for ch, prog in channel_patches.items():
            if prog is None:
                continue
            target_track = None
            updated = False

            for track in mid.tracks:
                for msg in track:
                    if hasattr(msg, 'channel') and msg.channel == ch:
                        if target_track is None:
                            target_track = track
                        if msg.type == 'program_change':
                            msg.program = prog
                            updated = True
                            break
                if updated:
                    break

            if not updated:
                if target_track is None:
                    target_track = mid.tracks[0]
                target_track.insert(0, mido.Message('program_change', channel=ch, program=prog, time=0))

    mid.save(filepath)


class FullMetaEditorDialog(tk.Toplevel):
    def __init__(self, parent, filename: str, meta: dict):
        super().__init__(parent)
        self.title(f"Инспектор MIDI (как в VanBasco): {filename}")
        self.geometry("820x700")
        self.resizable(True, True)
        self.filename = filename
        self.result = None

        info_bar = ttk.Frame(self, padding=(10, 8, 10, 0))
        info_bar.pack(fill=tk.X)
        ttk.Label(
            info_bar,
            text=f"Файл: {filename}   |   Структура: {meta.get('format', '')}   |   Темп: ~{meta.get('tempo', 120)} BPM",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)

        title_frame = ttk.LabelFrame(self, text="1. Название композиции (Track 0 — track_name)", padding=8)
        title_frame.pack(fill=tk.X, padx=10, pady=(8, 4))

        self.title_var = tk.StringVar(value=meta.get("title", ""))
        title_entry = ttk.Entry(title_frame, textvariable=self.title_var, font=("Segoe UI", 10))
        title_entry.pack(fill=tk.X, pady=(0, 5))
        bind_standard_edit_menu(title_entry)

        t_btns = ttk.Frame(title_frame)
        t_btns.pack(fill=tk.X)
        ttk.Button(t_btns, text="Взять из имени файла", command=self._fill_from_filename).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(t_btns, text="Очистить от тегов (*XG/GS)", command=self._clean_title).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(t_btns, text="🔤 Починить кодировку всех полей", command=self._fix_all_card_mojibake).pack(side=tk.RIGHT)

        meta_row = ttk.Frame(self)
        meta_row.pack(fill=tk.X, padx=10, pady=4)

        copy_frame = ttk.LabelFrame(meta_row, text="2. Автор / Издатель (copyright)", padding=8)
        copy_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        self.copy_var = tk.StringVar(value=meta.get("copyright", ""))
        copy_entry = ttk.Entry(copy_frame, textvariable=self.copy_var, font=("Segoe UI", 10))
        copy_entry.pack(fill=tk.X)
        bind_standard_edit_menu(copy_entry)

        text_frame = ttk.LabelFrame(meta_row, text="3. Примечания / Текст (text)", padding=8)
        text_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        self.text_widget = tk.Text(text_frame, wrap=tk.WORD, height=2, font=("Segoe UI", 9))
        self.text_widget.insert("1.0", meta.get("text", ""))
        self.text_widget.pack(fill=tk.X)
        bind_standard_edit_menu(self.text_widget)

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        ch_tab = ttk.Frame(notebook, padding=8)
        notebook.add(ch_tab, text="🎹 16 MIDI-каналов и Инструменты (VanBasco-вид)")

        ch_tree_box = ttk.Frame(ch_tab)
        ch_tree_box.pack(fill=tk.BOTH, expand=True)

        self.ch_tree = ttk.Treeview(
            ch_tree_box,
            columns=("ch", "notes", "range", "inst", "vol_pan"),
            show="headings",
            height=8,
            selectmode="browse"
        )
        self.ch_tree.heading("ch", text="Канал")
        self.ch_tree.heading("notes", text="Нот")
        self.ch_tree.heading("range", text="Диапазон")
        self.ch_tree.heading("inst", text="Инструмент (Program Change)")
        self.ch_tree.heading("vol_pan", text="Vol / Pan")

        self.ch_tree.column("ch", width=110, stretch=False)
        self.ch_tree.column("notes", width=65, stretch=False)
        self.ch_tree.column("range", width=105, stretch=False)
        self.ch_tree.column("inst", width=360, stretch=True)
        self.ch_tree.column("vol_pan", width=110, stretch=False)

        ch_scroll = ttk.Scrollbar(ch_tree_box, orient=tk.VERTICAL, command=self.ch_tree.yview)
        self.ch_tree.configure(yscrollcommand=ch_scroll.set)
        self.ch_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ch_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        ch_edit_bar = ttk.Frame(ch_tab)
        ch_edit_bar.pack(fill=tk.X, pady=(8, 0))

        self.sel_ch_lbl = ttk.Label(ch_edit_bar, text="Выберите канал:", width=18)
        self.sel_ch_lbl.pack(side=tk.LEFT)

        self.inst_combo_var = tk.StringVar()
        self.inst_combo = ttk.Combobox(
            ch_edit_bar,
            textvariable=self.inst_combo_var,
            values=["[Не задан — пианино по умолчанию]"] + GM_INSTRUMENTS,
            state="readonly",
            width=45
        )
        self.inst_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.inst_combo.bind("<<ComboboxSelected>>", self._on_inst_selected)

        ttk.Button(
            ch_edit_bar,
            text="Заполнить пустые → Piano (0)",
            command=self._fill_missing_programs
        ).pack(side=tk.RIGHT)

        self.channels_data = [dict(c) for c in meta.get("channels", [])]
        for c in self.channels_data:
            ch = c["channel"]
            ch_label = f"Ch {ch + 1} (Ударные)" if ch == 9 else f"Ch {ch + 1}"
            rng = f"{midi_note_to_name(c['min_note'])} – {midi_note_to_name(c['max_note'])}" if c["notes"] > 0 else "—"
            inst_str = self._format_program(ch, c["program"])
            vp_str = f"{c['volume'] if c['volume'] is not None else '—'} / {c['pan'] if c['pan'] is not None else '—'}"
            self.ch_tree.insert("", tk.END, iid=str(ch), values=(ch_label, c["notes"], rng, inst_str, vp_str))

        self.ch_tree.bind("<<TreeviewSelect>>", self._on_ch_select)

        tr_tab = ttk.Frame(notebook, padding=8)
        notebook.add(tr_tab, text="📑 Дорожки контейнера (Track 0..N)")

        tree_box = ttk.Frame(tr_tab)
        tree_box.pack(fill=tk.BOTH, expand=True)

        self.tracks_tree = ttk.Treeview(tree_box, columns=("idx", "tname"), show="headings", height=7, selectmode="browse")
        self.tracks_tree.heading("idx", text="№ дорожки")
        self.tracks_tree.heading("tname", text="Название дорожки (track_name)")
        self.tracks_tree.column("idx", width=100, stretch=False)
        self.tracks_tree.column("tname", width=620, stretch=True)

        t_scroll = ttk.Scrollbar(tree_box, orient=tk.VERTICAL, command=self.tracks_tree.yview)
        self.tracks_tree.configure(yscrollcommand=t_scroll.set)
        self.tracks_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        t_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        edit_bar = ttk.Frame(tr_tab)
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
        self.track_edit_var.trace_add("write", self._on_track_entry_changed)
        self.title_var.trace_add("write", self._sync_track0_from_title)

        bottom = ttk.Frame(self, padding=10)
        bottom.pack(fill=tk.X)

        self.gm_reset_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            bottom,
            text="Добавить GM System On (если в файле нет SysEx сброса)",
            variable=self.gm_reset_var
        ).pack(side=tk.LEFT)

        ttk.Button(bottom, text="Отмена", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(bottom, text="Применить к файлу", command=self._apply).pack(side=tk.RIGHT)

        self.transient(parent)
        self.grab_set()
        title_entry.focus_set()
        parent.wait_window(self)

    def _fix_all_card_mojibake(self):
        self.title_var.set(repair_mojibake_text(self.title_var.get(), mode="auto"))
        self.copy_var.set(repair_mojibake_text(self.copy_var.get(), mode="auto"))
        cur_txt = self.text_widget.get("1.0", "end-1c")
        self.text_widget.delete("1.0", "end")
        self.text_widget.insert("1.0", repair_mojibake_text(cur_txt, mode="auto"))
        for t in self.track_list:
            t["name"] = repair_mojibake_text(t["name"], mode="auto")
            if self.tracks_tree.exists(str(t["index"])):
                self.tracks_tree.item(str(t["index"]), values=(f"Track {t['index']}", t["name"]))

    @staticmethod
    def _format_program(ch: int, prog: int | None) -> str:
        if prog is None:
            return "[Не задан — играет Piano (0)]"
        if ch == 9:
            return DRUM_KITS.get(prog, f"{prog}: Drum Kit")
        return GM_INSTRUMENTS[prog] if 0 <= prog < 128 else str(prog)

    def _on_ch_select(self, _):
        sel = self.ch_tree.selection()
        if not sel:
            return
        ch = int(sel[0])
        self.sel_ch_lbl.config(text=f"Канал {ch + 1}:")
        c_item = next((c for c in self.channels_data if c["channel"] == ch), None)
        if c_item:
            if ch == 9:
                self.inst_combo.config(values=["[Не задан — Standard Kit 0]"] + list(DRUM_KITS.values()))
            else:
                self.inst_combo.config(values=["[Не задан — пианино по умолчанию]"] + GM_INSTRUMENTS)
            if c_item["program"] is None:
                self.inst_combo.current(0)
            else:
                self.inst_combo_var.set(self._format_program(ch, c_item["program"]))

    def _on_inst_selected(self, _):
        sel = self.ch_tree.selection()
        if not sel:
            return
        ch = int(sel[0])
        val = self.inst_combo_var.get()
        c_item = next((c for c in self.channels_data if c["channel"] == ch), None)
        if not c_item:
            return
        if val.startswith("[Не задан"):
            c_item["program"] = None
        else:
            prog_num = int(val.split(":")[0])
            c_item["program"] = prog_num
        vals = list(self.ch_tree.item(str(ch), "values"))
        vals[3] = self._format_program(ch, c_item["program"])
        self.ch_tree.item(str(ch), values=vals)

    def _fill_missing_programs(self):
        for c in self.channels_data:
            if c["program"] is None:
                c["program"] = 0
                ch = c["channel"]
                vals = list(self.ch_tree.item(str(ch), "values"))
                vals[3] = self._format_program(ch, 0)
                self.ch_tree.item(str(ch), values=vals)
        self._on_ch_select(None)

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

    def _fill_from_filename(self):
        self.title_var.set(clean_filename_text(self.filename))

    def _clean_title(self):
        self.title_var.set(clean_title_string(self.title_var.get()))

    def _apply(self):
        ch_patches = {c["channel"]: c["program"] for c in self.channels_data if c["program"] is not None}
        self.result = {
            "title": self.title_var.get(),
            "copyright": self.copy_var.get(),
            "text": self.text_widget.get("1.0", "end-1c"),
            "tracks": [t["name"] for t in self.track_list],
            "channels": self.channels_data,
            "channel_patches": ch_patches,
            "add_gm_reset": self.gm_reset_var.get()
        }
        self.destroy()


class MidiMetaEditorApp:
    MAX_WARN_FILES = 1000

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MIDI Meta Editor (Open Source)")
        self.root.geometry("1280x660")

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
            text="Пакетные действия (двойной клик по строке — открыть инспектор каналов, инструментов и тегов)",
            padding=10
        )
        actions_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(actions_frame, text="📄 Взять из имени файла", command=self.action_from_filename).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="🧹 Почистить названия", command=self.action_clean_titles).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="Empty → Имя файла", command=self.action_fill_empty).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="🔤 Починить кракозябры", command=self.action_fix_encoding).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="🌐 В транслит", command=self.action_translit).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="🛠 Привести к стандарту", command=self.action_standardize).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="↩️ Откатить", command=self.action_revert).pack(side=tk.RIGHT, padx=3)

        table_frame = ttk.Frame(self.root, padding=10)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("filename", "format", "current_title", "new_title", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("filename", text="Файл на диске")
        self.tree.heading("format", text="Формат")
        self.tree.heading("current_title", text="Название в MIDI (Track 0)")
        self.tree.heading("new_title", text="Новое название")
        self.tree.heading("status", text="Статус / Каналы")

        self.tree.column("filename", width=210, minwidth=120, stretch=False)
        self.tree.column("format", width=115, minwidth=95, stretch=False)
        self.tree.column("current_title", width=275, minwidth=150, stretch=False)
        self.tree.column("new_title", width=295, minwidth=180, stretch=False)
        self.tree.column("status", width=290, minwidth=160, stretch=True)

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

            info_parts = [f"каналов: {len(meta['channels'])}"]
            if meta["missing_pc"] > 0:
                info_parts.append(f"без патча: {meta['missing_pc']}")
            if meta["copyright"]:
                info_parts.append("©")
            status = f"{', '.join(info_parts)}"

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
                "format": meta["format"],
                "tempo": meta["tempo"],
                "copyright": meta["copyright"],
                "text": meta["text"],
                "tracks": meta["tracks"],
                "channels": meta["channels"],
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
            "format": st["format"],
            "tempo": st["tempo"],
            "copyright": st["edited_full"]["copyright"] if st["edited_full"] else st["copyright"],
            "text": st["edited_full"]["text"] if st["edited_full"] else st["text"],
            "tracks": (
                [{"index": i, "name": n} for i, n in enumerate(st["edited_full"]["tracks"])]
                if st["edited_full"] else st["tracks"]
            ),
            "channels": st["edited_full"]["channels"] if st["edited_full"] else st["channels"]
        }

        dialog = FullMetaEditorDialog(self.root, vals[0], current_card_data)
        if dialog.result is not None:
            st["edited_full"] = dialog.result
            self._update_row_new_title(item_id, dialog.result["title"], "Изменена карточка / каналы")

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
            st = self.meta_store[item_id]
            base_title = st["orig_title"]
            if st.get("raw_bytes"):
                from_bytes_fixed = smart_decode_bytes(st["raw_bytes"])
                if score_russian_readability(from_bytes_fixed) > score_russian_readability(base_title) + 1.0:
                    fixed = from_bytes_fixed
                else:
                    fixed = repair_mojibake_text(base_title, mode="auto")
            else:
                fixed = repair_mojibake_text(base_title, mode="auto")

            fixed_copy = repair_mojibake_text(st["copyright"], mode="auto")
            fixed_text = repair_mojibake_text(st["text"], mode="auto")
            fixed_tracks = [repair_mojibake_text(t["name"], mode="auto") for t in st["tracks"]]

            if fixed != st["new_title"] or fixed_copy != st["copyright"] or fixed_text != st["text"]:
                st["edited_full"] = {
                    "title": fixed,
                    "copyright": fixed_copy,
                    "text": fixed_text,
                    "tracks": fixed_tracks,
                    "channels": st["channels"],
                    "channel_patches": None,
                    "add_gm_reset": False
                }
                self._update_row_new_title(item_id, fixed, "Исправлена кодировка")
            else:
                vals = list(self.tree.item(item_id, "values"))
                vals[4] = "Кодировка в порядке"
                self.tree.item(item_id, values=vals)

    def action_translit(self):
        for item_id in self._target_items():
            raw_new = self.meta_store[item_id]["new_title"]
            trans = to_translit(raw_new)
            if trans != raw_new:
                self._update_row_new_title(item_id, trans, "Транслит")

    def action_standardize(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            st = self.meta_store[item_id]

            title = repair_mojibake_text(st["new_title"].strip(), mode="auto")
            clean_check = title.strip(" \r\n\t-_.*#@!0123456789")
            if not title or not clean_check:
                title = clean_filename_text(vals[0])
            else:
                title = clean_title_string(title)

            updated_channels = [dict(c) for c in st["channels"]]
            ch_patches = {}
            for c in updated_channels:
                if c["program"] is None:
                    c["program"] = 0
                ch_patches[c["channel"]] = c["program"]

            st["edited_full"] = {
                "title": title,
                "copyright": repair_mojibake_text(st["copyright"], mode="auto") if st["copyright"] else "MIDI Archive",
                "text": repair_mojibake_text(st["text"], mode="auto"),
                "tracks": [repair_mojibake_text(t["name"], mode="auto") for t in st["tracks"]],
                "channels": updated_channels,
                "channel_patches": ch_patches,
                "add_gm_reset": True
            }
            self._update_row_new_title(item_id, title, "🛠 Готов к стандартизации")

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
                            channel_patches=full_edit.get("channel_patches"),
                            add_gm_reset=full_edit.get("add_gm_reset", False),
                            backup=self.backup_var.get(),
                            encoding=enc
                        )
                        st["copyright"] = full_edit["copyright"]
                        st["text"] = full_edit["text"]
                        st["tracks"] = [{"index": i, "name": n} for i, n in enumerate(full_edit["tracks"])]
                        st["channels"] = full_edit["channels"]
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
