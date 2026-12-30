# === РАЗДЕЛ: Импорты и проверка Drag-and-Drop ===
import os
import re
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import mido

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False

# === РАЗДЕЛ: Справочник инструментов GM и ударных (только для просмотра каналов) ===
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
    0: "0: Standard Drum Kit", 8: "8: Room Drum Kit", 16: "16: Power Drum Kit",
    24: "24: Electronic Drum Kit", 25: "25: TR-808 Drum Kit", 32: "32: Jazz Drum Kit",
    40: "40: Brush Drum Kit", 48: "48: Orchestra Drum Kit", 56: "56: SFX Drum Kit"
}

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

def midi_note_to_name(note: int) -> str:
    return f"{NOTE_NAMES[note % 12]}{(note // 12) - 1}"

# === РАЗДЕЛ: Транслит и очистка названий от технических тегов ===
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

GENERIC_TRACK_NAMES = {
    "untitled", "track 0", "track 1", "track 2", "track 3", "track 4",
    "piano", "bass", "drums", "gm drums", "guitar", "strings", "melody",
    "lead", "pad", "synth", "chords", "percussion", "words", "soft karaoke",
    "karaoke", "lyrics", "vocal", "voice", "tempo track", "master"
}

TEXT_META_TYPES = ('track_name', 'copyright', 'text', 'lyrics', 'marker', 'cue_point', 'instrument_name')

# === РАЗДЕЛ: Умный декодер кодировок и сборка караоке ===
def _score_russian_readability(text: str) -> float:
    if not text:
        return -9999.0
    score = 0.0
    vowels = set("аеёиоуыэюяАЕЁИОУЫЭЮЯaeiouyAEIOUY")
    bad_cp1251_codes = {0x0403, 0x201A, 0x201E, 0x2026, 0x2020, 0x2021, 0x20AC, 0x2030, 0x2039, 0x2122, 0x203A, 0x00A6}

    for w in re.findall(r"[а-яА-ЯёЁa-zA-Z0-9-]+", text):
        score += len(w) * 1.5
        if len(w) >= 3 and any(c in vowels for c in w):
            score += 3.0
        if len(w) >= 3 and any("а" <= c <= "я" for c in w) and any("А" <= c <= "Я" or c == "Ё" for c in w[1:]):
            score -= 6.0

    for ch in text:
        code = ord(ch)
        if code == 0xFFFD:
            score -= 25.0
        elif 0x2500 <= code <= 0x259F:
            score -= 12.0
        elif code in bad_cp1251_codes:
            score -= 10.0
        elif ch in ("Р", "С", "Ð", "Ñ"):
            score -= 0.5
    return score

def decode_bytes_with_mode(raw: bytes, mode: str = "auto") -> str:
    if not raw:
        return ""
    if mode in ("utf-8", "cp1251", "cp866", "koi8-r", "latin1"):
        return raw.decode(mode, errors="replace")
    if mode == "cp866_via_cp1251":
        try:
            s = raw.decode("cp1251", errors="ignore")
            s = s.replace("L.\u00a6", "А.М").replace("\u2514.\u256c", "А.М").replace("\u2514.", "А.")
            return s.encode("cp866", errors="ignore").decode("cp1251", errors="replace")
        except Exception:
            return raw.decode("cp1251", errors="replace")

    candidates = []
    try:
        candidates.append(("utf-8", raw.decode("utf-8")))
    except UnicodeDecodeError:
        pass

    cp1251_str = raw.decode("cp1251", errors="replace")
    has_copyright_byte = b"\xa9" in raw
    candidates.append(("cp1251", cp1251_str))
    candidates.append(("cp866", raw.decode("cp866", errors="replace")))
    candidates.append(("koi8-r", raw.decode("koi8-r", errors="replace")))

    try:
        patched = cp1251_str.replace("L.\u00a6", "А.М").replace("\u2514.\u256c", "А.М").replace("\u2514.", "А.")
        double_cp = patched.encode("cp866", errors="ignore").decode("cp1251", errors="ignore")
        if double_cp.strip():
            candidates.append(("double_cp", double_cp))
    except Exception:
        pass

    try:
        utf_in_1251 = cp1251_str.encode("cp1251", errors="ignore").decode("utf-8")
        if utf_in_1251.strip():
            candidates.append(("utf_in_1251", utf_in_1251))
    except Exception:
        pass

    best_text, best_score = cp1251_str, -99999.0
    for name, cand_text in candidates:
        sc = _score_russian_readability(cand_text)
        if name == "utf-8":
            sc += 2.0
        elif name == "cp1251":
            sc += 4.0 if has_copyright_byte else 1.0
        if sc > best_score:
            best_score, best_text = sc, cand_text
    return best_text

def encode_for_mido(text: str, encoding: str = 'utf-8') -> str:
    try:
        return text.encode(encoding, errors='replace').decode('latin1')
    except Exception:
        return text.encode('utf-8').decode('latin1')

def format_karaoke_syllables(syllables: list[str]) -> str:
    out = []
    for syl in syllables:
        if not syl:
            continue
        if syl.startswith("\\"):
            out.append("\n\n" + syl[1:])
        elif syl.startswith("/"):
            out.append("\n" + syl[1:])
        else:
            out.append(syl)
    return "".join(out).strip()

# === РАЗДЕЛ: Чтение всех текстовых метаданных и портов из MIDI ===
def read_midi_full_meta(filepath: str, enc_mode: str = "auto") -> dict:
    try:
        mid = mido.MidiFile(filepath, clip=True)
        smf_type = f"SMF {mid.type}"
        standards = set()
        tpb = mid.ticks_per_beat or 480

        tracks_info = []
        all_text_events = []
        karaoke_items = []
        note_lines = []
        found_titles = []
        found_copyrights = []
        channels = {}

        for idx, track in enumerate(mid.tracks):
            abs_tick = 0
            cur_port = 0
            t_name = ""
            t_raw = b""
            track_notes = 0
            has_kar_header = False

            for m in track:
                if m.type == 'note_on' and m.velocity > 0:
                    track_notes += 1
                elif m.type == 'text' and extract_raw_bytes(m.text).startswith(b'@KMIDI'):
                    has_kar_header = True

            for m_idx, msg in enumerate(track):
                abs_tick += msg.time
                bar_num = (abs_tick // (tpb * 4)) + 1

                if msg.type == 'midi_port':
                    cur_port = msg.port

                elif msg.type in TEXT_META_TYPES:
                    raw_val = extract_raw_bytes(msg.name if msg.type == 'track_name' else msg.text)
                    dec_val = decode_bytes_with_mode(raw_val, enc_mode)
                    clean_dec = dec_val.strip()

                    all_text_events.append({
                        "track": idx,
                        "msg_idx": m_idx,
                        "bar": bar_num,
                        "tick": abs_tick,
                        "type": msg.type,
                        "raw": raw_val,
                        "text": clean_dec,
                        "orig_text": clean_dec,
                        "deleted": False,
                        "is_new": False
                    })

                    if msg.type == 'track_name':
                        if not t_name:
                            t_name = clean_dec
                            t_raw = raw_val
                        if clean_dec and clean_dec.lower() not in GENERIC_TRACK_NAMES:
                            priority = 0 if idx == 0 else (1 if track_notes == 0 else 2)
                            found_titles.append((priority, idx, clean_dec, raw_val))

                    elif msg.type == 'copyright':
                        if clean_dec:
                            found_copyrights.append((0, idx, clean_dec))

                    elif msg.type == 'lyrics':
                        karaoke_items.append((abs_tick, idx, m_idx, raw_val))

                    elif msg.type == 'text':
                        if clean_dec.startswith('@KMIDI') or clean_dec.startswith('@L'):
                            continue
                        elif clean_dec.startswith('@T'):
                            tag_body = clean_dec[2:].strip()
                            if tag_body:
                                found_titles.append((1, idx, tag_body, raw_val[2:]))
                                note_lines.append(tag_body)
                        elif clean_dec.startswith('@I'):
                            tag_body = clean_dec[2:].strip()
                            if tag_body:
                                found_copyrights.append((1, idx, tag_body))
                                note_lines.append(tag_body)
                        elif has_kar_header or abs_tick > 0:
                            karaoke_items.append((abs_tick, idx, m_idx, raw_val))
                        else:
                            if clean_dec:
                                low = clean_dec.lower()
                                if any(k in low for k in ("©", "(c)", "copyright", "arr", "by ", "midi")):
                                    found_copyrights.append((2, idx, clean_dec))
                                note_lines.append(clean_dec)

                    elif msg.type in ('marker', 'cue_point') and abs_tick == 0 and clean_dec:
                        if clean_dec.lower() not in GENERIC_TRACK_NAMES:
                            found_titles.append((3, idx, clean_dec, raw_val))


                # === БЛОК: Определение стандарта (GM / GM2 / GS / XG) ===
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

                # === БЛОК: Сбор статистики по каналам и портам (только для просмотра) ===
                elif hasattr(msg, 'channel'):
                    g_ch = cur_port * 16 + msg.channel
                    if g_ch not in channels:
                        channels[g_ch] = {
                            "channel": g_ch, "port": cur_port, "raw_ch": msg.channel,
                            "notes": 0, "min_note": 128, "max_note": -1,
                            "program": None, "volume": None, "pan": None
                        }
                    if msg.type == 'note_on' and msg.velocity > 0:
                        channels[g_ch]["notes"] += 1
                        if msg.note < channels[g_ch]["min_note"]:
                            channels[g_ch]["min_note"] = msg.note
                        if msg.note > channels[g_ch]["max_note"]:
                            channels[g_ch]["max_note"] = msg.note
                    elif msg.type == 'program_change' and channels[g_ch]["program"] is None:
                        channels[g_ch]["program"] = msg.program
                    elif msg.type == 'control_change':
                        if msg.control == 7 and channels[g_ch]["volume"] is None:
                            channels[g_ch]["volume"] = msg.value
                        elif msg.control == 10 and channels[g_ch]["pan"] is None:
                            channels[g_ch]["pan"] = msg.value

            tracks_info.append({"index": idx, "name": t_name, "raw": t_raw, "notes": track_notes})

        # === БЛОК: Выбор главного названия, автора и сборка караоке ===
        found_titles.sort(key=lambda x: (x[0], x[1]))
        main_title = found_titles[0][2] if found_titles else (tracks_info[0]["name"] if tracks_info else "")
        main_raw_bytes = found_titles[0][3] if found_titles else (tracks_info[0]["raw"] if tracks_info else b"")

        found_copyrights.sort(key=lambda x: (x[0], x[1]))
        copyright_text = found_copyrights[0][2] if found_copyrights else ""

        karaoke_items.sort(key=lambda x: (x[0], x[1], x[2]))
        karaoke_text = ""
        if karaoke_items:
            joined_raw = b"\x00".join(item[3] for item in karaoke_items)
            joined_dec = decode_bytes_with_mode(joined_raw, enc_mode)
            syllables = joined_dec.split("\x00")
            karaoke_text = format_karaoke_syllables(syllables)

        active_channels = [
            channels[k] for k in sorted(channels.keys())
            if channels[k]["notes"] > 0 or channels[k]["program"] is not None
        ]
        std_str = "/".join(sorted(standards)) if standards else "Standard"

        return {
            "ok": True,
            "format": f"{smf_type} ({std_str})",
            "smf_type": smf_type,
            "title": main_title,
            "raw_bytes": main_raw_bytes,
            "copyright": copyright_text,
            "text": "\n".join(note_lines),
            "karaoke": karaoke_text,
            "all_events": all_text_events,
            "tracks": tracks_info,
            "channels": active_channels
        }
    except Exception as e:
        return {
            "ok": False, "format": "Unknown", "smf_type": "Unknown",
            "title": f"[Ошибка: {e}]", "raw_bytes": b"", "copyright": "",
            "text": "", "karaoke": "", "all_events": [], "tracks": [],
            "channels": []
        }


# === РАЗДЕЛ: Контекстное меню (Копировать / Вставить / Удалить) ===
def bind_standard_edit_menu(widget):
    def delete_selection():
        if str(widget.cget("state")) == "disabled":
            return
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

# === РАЗДЕЛ: Запись текстовых метаданных в MIDI (без изменения нот и инструментов) ===
def write_midi_full_meta(
    filepath: str,
    title: str,
    copyright_text: str | None = None,
    comment_text: str | None = None,
    track_names: list[str] | None = None,
    edited_events: list[dict] | None = None,
    karaoke_edited: bool = False,
    new_karaoke_text: str | None = None,
    reencode_karaoke_from: str | None = None,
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

    # 1. Применение точечных правок / удалений / добавлений из таблицы "Все теги файла"
    if edited_events is not None:
        by_track_mod = {}
        new_events = []
        for ev in edited_events:
            if ev.get("is_new"):
                if not ev.get("deleted") and ev.get("text", "").strip():
                    new_events.append(ev)
            else:
                by_track_mod[(ev["track"], ev["msg_idx"])] = ev

        for t_idx, track in enumerate(mid.tracks):
            new_track = mido.MidiTrack()
            carry_time = 0
            for m_idx, msg in enumerate(track):
                mod = by_track_mod.get((t_idx, m_idx))
                if mod is not None:
                    if mod.get("deleted"):
                        carry_time += msg.time
                        continue
                    enc_val = encode_for_mido(mod["text"], encoding)
                    if msg.type == 'track_name':
                        msg.name = enc_val
                    else:
                        msg.text = enc_val
                msg.time += carry_time
                carry_time = 0
                new_track.append(msg)
            if carry_time > 0 and new_track:
                new_track[-1].time += carry_time
            mid.tracks[t_idx] = new_track

        for ev in new_events:
            t_idx = min(max(0, ev["track"]), len(mid.tracks) - 1)
            etype = ev["type"]
            enc_val = encode_for_mido(ev["text"], encoding)
            if etype == 'track_name':
                meta_msg = mido.MetaMessage('track_name', name=enc_val, time=0)
            else:
                meta_msg = mido.MetaMessage(etype, text=enc_val, time=0)
            mid.tracks[t_idx].insert(0, meta_msg)


    # 2. Обновление текста песни / караоке (если редактировалось в окне караоке или менялась кодировка)
    if karaoke_edited:
        for t_idx, track in enumerate(mid.tracks):
            new_track = mido.MidiTrack()
            carry_time = 0
            has_kar = any(m.type == 'text' and extract_raw_bytes(m.text).startswith(b'@KMIDI') for m in track)
            abs_t = 0
            for msg in track:
                abs_t += msg.time
                is_kar_msg = (msg.type == 'lyrics') or (
                    msg.type == 'text' and (has_kar or abs_t > 0) and not extract_raw_bytes(msg.text).startswith(b'@')
                )
                if is_kar_msg:
                    carry_time += msg.time
                    continue
                msg.time += carry_time
                carry_time = 0
                new_track.append(msg)
            if carry_time > 0 and new_track:
                new_track[-1].time += carry_time
            mid.tracks[t_idx] = new_track

        clean_kar = (new_karaoke_text or "").strip()
        if clean_kar and clean_kar != "[В этом файле нет текста караоке / слогов]":
            lines = clean_kar.splitlines()
            insert_pos = 0
            for line in lines:
                line_val = "/" + line if insert_pos > 0 else line
                enc_line = encode_for_mido(line_val, encoding)
                mid.tracks[0].insert(insert_pos, mido.MetaMessage('lyrics', text=enc_line, time=0))
                insert_pos += 1
    elif reencode_karaoke_from:
        for track in mid.tracks:
            abs_t = 0
            has_kar = any(m.type == 'text' and extract_raw_bytes(m.text).startswith(b'@KMIDI') for m in track)
            for msg in track:
                abs_t += msg.time
                if msg.type == 'lyrics':
                    rb = extract_raw_bytes(msg.text)
                    dec = decode_bytes_with_mode(rb, reencode_karaoke_from)
                    msg.text = encode_for_mido(dec, encoding)
                elif msg.type == 'text' and (has_kar or abs_t > 0):
                    rb = extract_raw_bytes(msg.text)
                    if not rb.startswith(b'@'):
                        dec = decode_bytes_with_mode(rb, reencode_karaoke_from)
                        msg.text = encode_for_mido(dec, encoding)

    # 3. Запись названий дорожек (track_name)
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

    # 4. Запись автора / копирайта (copyright)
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

    # 5. Запись служебного комментария в начале файла (text на такте 0)
    if comment_text is not None:
        enc_comm = encode_for_mido(comment_text, encoding)
        found_text = False
        for track in mid.tracks:
            abs_t = 0
            for msg in track:
                abs_t += msg.time
                if msg.type == 'text' and abs_t == 0 and not getattr(msg, 'text', '').startswith('@'):
                    msg.text = enc_comm
                    found_text = True
                    break
            if found_text:
                break
        if not found_text and comment_text.strip():
            mid.tracks[0].insert(0, mido.MetaMessage('text', text=enc_comm, time=0))

    mid.save(filepath)


# === РАЗДЕЛ: Диалог инспектора MIDI (просмотр по умолчанию + кнопка «Редактировать») ===
class FullMetaEditorDialog(tk.Toplevel):
    ENC_MODES = [
        ("Авто (умный подбор)", "auto"),
        ("CP1251 (Windows)", "cp1251"),
        ("CP866 (DOS)", "cp866"),
        ("UTF-8", "utf-8"),
        ("KOI8-R", "koi8-r"),
        ("CP866 -> CP1251 (двойная)", "cp866_via_cp1251"),
        ("Latin1 (без перекодировки)", "latin1")
    ]

    def __init__(self, parent, filepath: str, filename: str, meta: dict):
        super().__init__(parent)
        self.title(f"Инспектор MIDI: {filename}")
        self.geometry("920x760")
        self.resizable(True, True)
        self.filepath = filepath
        self.filename = filename
        self.meta = meta
        self.result = None
        self.selected_reencode_mode = None
        self.is_editing = False
        self.karaoke_modified = False

        # === БЛОК: Верхняя панель (информация о файле, кнопка «Редактировать» и кодировка) ===
        info_bar = ttk.Frame(self, padding=(10, 8, 10, 0))
        info_bar.pack(fill=tk.X)
        ttk.Label(
            info_bar,
            text=f"Файл: {filename}   |   {meta.get('format', '')}",
            font=("Segoe UI", 9, "bold")
        ).pack(side=tk.LEFT)

        enc_bar = ttk.Frame(info_bar)
        enc_bar.pack(side=tk.RIGHT)

        self.edit_toggle_btn = ttk.Button(
            enc_bar,
            text="Редактировать",
            command=self._toggle_edit_mode
        )
        self.edit_toggle_btn.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(enc_bar, text="Кодировка чтения:").pack(side=tk.LEFT, padx=(0, 4))
        self.read_enc_var = tk.StringVar(value=self.ENC_MODES[0][0])
        self.read_enc_combo = ttk.Combobox(
            enc_bar,
            textvariable=self.read_enc_var,
            values=[m[0] for m in self.ENC_MODES],
            state="readonly",
            width=25
        )
        self.read_enc_combo.pack(side=tk.LEFT)
        self.read_enc_combo.bind("<<ComboboxSelected>>", self._on_read_encoding_changed)

        # === БЛОК: Основные текстовые поля (Название, Копирайт, Информация) ===
        title_frame = ttk.LabelFrame(self, text="1. Название композиции (Track 0 — track_name)", padding=8)
        title_frame.pack(fill=tk.X, padx=10, pady=(8, 4))

        self.title_var = tk.StringVar(value=meta.get("title", ""))
        self.title_entry = ttk.Entry(title_frame, textvariable=self.title_var, font=("Segoe UI", 10))
        self.title_entry.pack(fill=tk.X, pady=(0, 5))
        bind_standard_edit_menu(self.title_entry)

        t_btns = ttk.Frame(title_frame)
        t_btns.pack(fill=tk.X)
        self.btn_from_fn = ttk.Button(t_btns, text="Взять из имени файла", command=self._fill_from_filename)
        self.btn_from_fn.pack(side=tk.LEFT, padx=(0, 5))
        self.btn_clean_t = ttk.Button(t_btns, text="Очистить от тегов (*XG/GS)", command=self._clean_title)
        self.btn_clean_t.pack(side=tk.LEFT, padx=(0, 5))

        meta_row = ttk.Frame(self)
        meta_row.pack(fill=tk.X, padx=10, pady=4)

        copy_frame = ttk.LabelFrame(meta_row, text="2. Автор / Копирайт (copyright)", padding=8)
        copy_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        self.copy_var = tk.StringVar(value=meta.get("copyright", ""))
        self.copy_entry = ttk.Entry(copy_frame, textvariable=self.copy_var, font=("Segoe UI", 10))
        self.copy_entry.pack(fill=tk.X)
        bind_standard_edit_menu(self.copy_entry)

        text_frame = ttk.LabelFrame(meta_row, text="3. Информация от автора (служебный text в начале)", padding=8)
        text_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        self.text_widget = tk.Text(text_frame, wrap=tk.WORD, height=2, font=("Segoe UI", 9))
        self.text_widget.insert("1.0", meta.get("text", ""))
        self.text_widget.pack(fill=tk.X)
        bind_standard_edit_menu(self.text_widget)


        # === БЛОК: Вкладки с тегами, текстом песни, дорожками и каналами ===
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)

        # --- Вкладка 1: Все теги файла (главный инструмент редактирования любого текста) ---
        ev_tab = ttk.Frame(notebook, padding=8)
        notebook.add(ev_tab, text="Все теги файла (Track 0..N)")

        ev_box = ttk.Frame(ev_tab)
        ev_box.pack(fill=tk.BOTH, expand=True)

        self.ev_tree = ttk.Treeview(
            ev_box,
            columns=("trk", "bar", "etype", "etext"),
            show="headings",
            height=7,
            selectmode="browse"
        )
        self.ev_tree.heading("trk", text="Дорожка")
        self.ev_tree.heading("bar", text="Такт")
        self.ev_tree.heading("etype", text="Тип тега")
        self.ev_tree.heading("etext", text="Содержимое")

        self.ev_tree.column("trk", width=85, stretch=False)
        self.ev_tree.column("bar", width=65, stretch=False)
        self.ev_tree.column("etype", width=115, stretch=False)
        self.ev_tree.column("etext", width=550, stretch=True)

        ev_scroll = ttk.Scrollbar(ev_box, orient=tk.VERTICAL, command=self.ev_tree.yview)
        self.ev_tree.configure(yscrollcommand=ev_scroll.set)
        self.ev_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ev_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # Панель правки выбранного тега
        ev_edit_bar = ttk.Frame(ev_tab)
        ev_edit_bar.pack(fill=tk.X, pady=(6, 0))
        ttk.Label(ev_edit_bar, text="Текст тега:").pack(side=tk.LEFT, padx=(0, 5))
        self.ev_edit_var = tk.StringVar()
        self.ev_edit_entry = ttk.Entry(ev_edit_bar, textvariable=self.ev_edit_var, font=("Segoe UI", 10))
        self.ev_edit_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        bind_standard_edit_menu(self.ev_edit_entry)

        # Кнопки управления тегами
        ev_btns = ttk.Frame(ev_tab)
        ev_btns.pack(fill=tk.X, pady=(6, 0))
        self.btn_add_ev = ttk.Button(ev_btns, text="+ Добавить тег", command=self._add_new_event)
        self.btn_add_ev.pack(side=tk.LEFT, padx=(0, 5))
        self.btn_del_ev = ttk.Button(ev_btns, text="Удалить тег", command=self._delete_selected_event)
        self.btn_del_ev.pack(side=tk.LEFT, padx=(0, 12))
        self.btn_ev_title = ttk.Button(ev_btns, text="Взять в Название", command=self._use_event_as_title)
        self.btn_ev_title.pack(side=tk.LEFT, padx=(0, 5))
        self.btn_ev_copy = ttk.Button(ev_btns, text="Взять в Копирайт", command=self._use_event_as_copy)
        self.btn_ev_copy.pack(side=tk.LEFT, padx=(0, 5))
        self.btn_ev_note = ttk.Button(ev_btns, text="В Информацию", command=self._use_event_as_note)
        self.btn_ev_note.pack(side=tk.LEFT)

        # --- Вкладка 2: Текст песни / Караоке ---
        kar_tab = ttk.Frame(notebook, padding=8)
        notebook.add(kar_tab, text="Текст песни / Караоке")

        kar_box = ttk.Frame(kar_tab)
        kar_box.pack(fill=tk.BOTH, expand=True)
        self.kar_text = tk.Text(kar_box, wrap=tk.WORD, font=("Segoe UI", 10))
        kar_scroll = ttk.Scrollbar(kar_box, orient=tk.VERTICAL, command=self.kar_text.yview)
        self.kar_text.configure(yscrollcommand=kar_scroll.set)
        self.kar_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        kar_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.kar_text.insert("1.0", meta.get("karaoke", "") or "[В этом файле нет текста караоке / слогов]")
        bind_standard_edit_menu(self.kar_text)
        self.kar_text.bind("<<Modified>>", self._on_kar_modified)

        kar_btns = ttk.Frame(kar_tab)
        kar_btns.pack(fill=tk.X, pady=(6, 0))
        self.btn_clear_kar = ttk.Button(kar_btns, text="Очистить текст песни", command=self._clear_karaoke)
        self.btn_clear_kar.pack(side=tk.LEFT)


        # --- Вкладка 3: Дорожки (SMF) ---
        tr_tab = ttk.Frame(notebook, padding=8)
        notebook.add(tr_tab, text="Дорожки (SMF)")

        tree_box = ttk.Frame(tr_tab)
        tree_box.pack(fill=tk.BOTH, expand=True)

        self.tracks_tree = ttk.Treeview(tree_box, columns=("idx", "tname"), show="headings", height=7, selectmode="browse")
        self.tracks_tree.heading("idx", text="№ дорожки")
        self.tracks_tree.heading("tname", text="Название дорожки (track_name)")
        self.tracks_tree.column("idx", width=100, stretch=False)
        self.tracks_tree.column("tname", width=700, stretch=True)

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

        # --- Вкладка 4: MIDI-каналы и инструменты (только для справки и просмотра) ---
        ch_tab = ttk.Frame(notebook, padding=8)
        notebook.add(ch_tab, text="MIDI-каналы (просмотр)")

        ch_tree_box = ttk.Frame(ch_tab)
        ch_tree_box.pack(fill=tk.BOTH, expand=True)

        self.ch_tree = ttk.Treeview(
            ch_tree_box,
            columns=("ch", "notes", "range", "inst", "vol_pan"),
            show="headings",
            height=7,
            selectmode="browse"
        )
        self.ch_tree.heading("ch", text="Канал")
        self.ch_tree.heading("notes", text="Нот")
        self.ch_tree.heading("range", text="Диапазон")
        self.ch_tree.heading("inst", text="Инструмент (только просмотр)")
        self.ch_tree.heading("vol_pan", text="Vol / Pan")

        self.ch_tree.column("ch", width=125, stretch=False)
        self.ch_tree.column("notes", width=65, stretch=False)
        self.ch_tree.column("range", width=105, stretch=False)
        self.ch_tree.column("inst", width=390, stretch=True)
        self.ch_tree.column("vol_pan", width=110, stretch=False)

        ch_scroll = ttk.Scrollbar(ch_tree_box, orient=tk.VERTICAL, command=self.ch_tree.yview)
        self.ch_tree.configure(yscrollcommand=ch_scroll.set)
        self.ch_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ch_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        for c in meta.get("channels", []):
            ch = c["channel"]
            port = c.get("port", ch // 16)
            raw_ch = c.get("raw_ch", ch % 16)
            port_prefix = f"P{port + 1}:" if port > 0 else ""
            ch_label = f"{port_prefix}Ch {ch + 1} (Ударные)" if raw_ch == 9 else f"{port_prefix}Ch {ch + 1}"
            rng = f"{midi_note_to_name(c['min_note'])} - {midi_note_to_name(c['max_note'])}" if c["notes"] > 0 else "-"
            inst_str = self._format_program(ch, c["program"])
            vp_str = f"{c['volume'] if c['volume'] is not None else '-'} / {c['pan'] if c['pan'] is not None else '-'}"
            self.ch_tree.insert("", tk.END, iid=str(ch), values=(ch_label, c["notes"], rng, inst_str, vp_str))

        # === БЛОК: Заполнение списков дорожек, тегов и нижние кнопки окна ===
        self.track_list = [dict(t) for t in meta.get("tracks", [])]
        if not self.track_list:
            self.track_list = [{"index": 0, "name": self.title_var.get()}]
        else:
            self.track_list[0]["name"] = self.title_var.get()

        for t in self.track_list:
            self.tracks_tree.insert("", tk.END, iid=str(t["index"]), values=(f"Track {t['index']}", t["name"]))

        self.events_list = [dict(ev) for ev in meta.get("all_events", [])]
        self._populate_all_events(self.events_list)

        self._updating_entry = False
        self.ev_tree.bind("<<TreeviewSelect>>", self._on_event_select)
        self.ev_edit_var.trace_add("write", self._on_event_entry_changed)
        self.tracks_tree.bind("<<TreeviewSelect>>", self._on_track_select)
        self.track_edit_var.trace_add("write", self._on_track_entry_changed)
        self.title_var.trace_add("write", self._sync_track0_from_title)

        bottom = ttk.Frame(self, padding=10)
        bottom.pack(fill=tk.X)

        self.lock_hint_lbl = ttk.Label(
            bottom,
            text="Режим просмотра: нажмите «Редактировать» сверху, чтобы изменить или удалить теги.",
            foreground="#555555"
        )
        self.lock_hint_lbl.pack(side=tk.LEFT)

        ttk.Button(bottom, text="Закрыть", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        self.btn_apply = ttk.Button(bottom, text="Применить к файлу", command=self._apply)
        self.btn_apply.pack(side=tk.RIGHT)

        self._apply_edit_lock_state()
        self.transient(parent)
        self.grab_set()
        parent.wait_window(self)


    # === БЛОК: Переключение режима «Редактировать» / «Только просмотр» ===
    def _toggle_edit_mode(self):
        self.is_editing = not self.is_editing
        self._apply_edit_lock_state()

    def _apply_edit_lock_state(self):
        entry_state = "normal" if self.is_editing else "readonly"
        text_state = "normal" if self.is_editing else "disabled"
        btn_state = "normal" if self.is_editing else "disabled"

        self.title_entry.config(state=entry_state)
        self.copy_entry.config(state=entry_state)
        self.ev_edit_entry.config(state=entry_state)
        self.track_edit_entry.config(state=entry_state)

        self.text_widget.config(state=text_state)
        self.kar_text.config(state=text_state)

        for b in (
            self.btn_from_fn, self.btn_clean_t,
            self.btn_add_ev, self.btn_del_ev,
            self.btn_ev_title, self.btn_ev_copy, self.btn_ev_note,
            self.btn_clear_kar, self.btn_apply
        ):
            b.config(state=btn_state)

        if self.is_editing:
            self.edit_toggle_btn.config(text="Заблокировать")
            self.lock_hint_lbl.config(text="Режим редактирования активен: правки затронут только текстовые теги.", foreground="#006600")
        else:
            self.edit_toggle_btn.config(text="Редактировать")
            self.lock_hint_lbl.config(text="Режим просмотра: нажмите «Редактировать» сверху, чтобы изменить или удалить теги.", foreground="#555555")

    # === БЛОК: Управление списком всех текстовых тегов (правка, добавление, удаление) ===
    def _populate_all_events(self, events: list[dict]):
        self.ev_tree.delete(*self.ev_tree.get_children())
        for i, ev in enumerate(events):
            if ev.get("deleted"):
                continue
            self.ev_tree.insert(
                "", tk.END, iid=str(i),
                values=(f"Track {ev['track']}", ev["bar"], ev["type"], ev["text"].replace("\n", " "))
            )

    def _on_event_select(self, _):
        sel = self.ev_tree.selection()
        self._updating_entry = True
        if sel:
            idx = int(sel[0])
            self.ev_edit_var.set(self.events_list[idx]["text"])
        else:
            self.ev_edit_var.set("")
        self._updating_entry = False

    def _on_event_entry_changed(self, *_):
        if self._updating_entry or not self.is_editing:
            return
        sel = self.ev_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        new_val = self.ev_edit_var.get()
        self.events_list[idx]["text"] = new_val
        vals = list(self.ev_tree.item(str(idx), "values"))
        vals[3] = new_val.replace("\n", " ")
        self.ev_tree.item(str(idx), values=vals)

    def _delete_selected_event(self):
        if not self.is_editing:
            return
        sel = self.ev_tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        self.events_list[idx]["deleted"] = True
        self.ev_tree.delete(str(idx))
        self._updating_entry = True
        self.ev_edit_var.set("")
        self._updating_entry = False

    def _add_new_event(self):
        if not self.is_editing:
            return
        dlg = tk.Toplevel(self)
        dlg.title("Добавить новый текстовый тег")
        dlg.geometry("420x210")
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()

        frm = ttk.Frame(dlg, padding=12)
        frm.pack(fill=tk.BOTH, expand=True)

        row1 = ttk.Frame(frm)
        row1.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(row1, text="Дорожка (Track):").pack(side=tk.LEFT)
        max_trk = max(0, len(self.track_list) - 1)
        trk_var = tk.IntVar(value=0)
        ttk.Spinbox(row1, from_=0, to=max_trk, textvariable=trk_var, width=6).pack(side=tk.LEFT, padx=(6, 16))

        ttk.Label(row1, text="Тип тега:").pack(side=tk.LEFT)
        type_var = tk.StringVar(value="text")
        ttk.Combobox(
            row1, textvariable=type_var,
            values=["text", "copyright", "marker", "cue_point", "lyrics", "track_name"],
            state="readonly", width=14
        ).pack(side=tk.LEFT, padx=(6, 0))

        ttk.Label(frm, text="Текст тега:").pack(anchor="w")
        txt_var = tk.StringVar()
        ent = ttk.Entry(frm, textvariable=txt_var, font=("Segoe UI", 10))
        ent.pack(fill=tk.X, pady=(4, 12))
        bind_standard_edit_menu(ent)
        ent.focus_set()

        def ok_add():
            val = txt_var.get().strip()
            if not val:
                dlg.destroy()
                return
            new_ev = {
                "track": trk_var.get(),
                "msg_idx": -1,
                "bar": 1,
                "tick": 0,
                "type": type_var.get(),
                "raw": b"",
                "text": val,
                "orig_text": "",
                "deleted": False,
                "is_new": True
            }
            new_idx = len(self.events_list)
            self.events_list.append(new_ev)
            self.ev_tree.insert(
                "", tk.END, iid=str(new_idx),
                values=(f"Track {new_ev['track']}", 1, new_ev["type"], val)
            )
            self.ev_tree.selection_set(str(new_idx))
            dlg.destroy()

        btns = ttk.Frame(frm)
        btns.pack(fill=tk.X)
        ttk.Button(btns, text="Отмена", command=dlg.destroy).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(btns, text="Добавить", command=ok_add).pack(side=tk.RIGHT)
        self.wait_window(dlg)



    # === БЛОК: Смена кодировки чтения, работа с караоке и синхронизация дорожек ===
    def _on_read_encoding_changed(self, _):
        label = self.read_enc_var.get()
        mode = next((m[1] for m in self.ENC_MODES if m[0] == label), "auto")
        self.selected_reencode_mode = mode if mode != "auto" else None

        re_meta = read_midi_full_meta(self.filepath, enc_mode=mode)
        if not re_meta["ok"]:
            return

        prev_state = self.is_editing
        self.is_editing = True
        self._apply_edit_lock_state()

        self.title_var.set(re_meta["title"])
        self.copy_var.set(re_meta["copyright"])
        self.text_widget.delete("1.0", "end")
        self.text_widget.insert("1.0", re_meta["text"])

        self.kar_text.delete("1.0", "end")
        self.kar_text.insert("1.0", re_meta["karaoke"] or "[В этом файле нет текста караоке / слогов]")
        self.kar_text.edit_modified(False)
        self.karaoke_modified = False

        self.track_list = [dict(t) for t in re_meta["tracks"]]
        for t in self.track_list:
            if self.tracks_tree.exists(str(t["index"])):
                self.tracks_tree.item(str(t["index"]), values=(f"Track {t['index']}", t["name"]))

        self.events_list = [dict(ev) for ev in re_meta["all_events"]]
        self._populate_all_events(self.events_list)

        self.is_editing = prev_state
        self._apply_edit_lock_state()

    def _on_kar_modified(self, _):
        if self.kar_text.edit_modified():
            if self.is_editing:
                self.karaoke_modified = True
            self.kar_text.edit_modified(False)

    def _clear_karaoke(self):
        if not self.is_editing:
            return
        self.kar_text.delete("1.0", "end")
        self.karaoke_modified = True

    def _use_event_as_title(self):
        if not self.is_editing:
            return
        sel = self.ev_tree.selection()
        if sel:
            self.title_var.set(self.events_list[int(sel[0])]["text"])

    def _use_event_as_copy(self):
        if not self.is_editing:
            return
        sel = self.ev_tree.selection()
        if sel:
            self.copy_var.set(self.events_list[int(sel[0])]["text"])

    def _use_event_as_note(self):
        if not self.is_editing:
            return
        sel = self.ev_tree.selection()
        if sel:
            val = self.events_list[int(sel[0])]["text"]
            cur = self.text_widget.get("1.0", "end-1c").strip()
            self.text_widget.delete("1.0", "end")
            self.text_widget.insert("1.0", f"{cur}\n{val}".strip() if cur else val)

    @staticmethod
    def _format_program(ch: int, prog: int | None) -> str:
        if prog is None:
            return "[Не задан]"
        if (ch % 16) == 9:
            return DRUM_KITS.get(prog, f"{prog}: Drum Kit")
        return GM_INSTRUMENTS[prog] if 0 <= prog < 128 else str(prog)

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
        if self._updating_entry or not self.is_editing:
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
        if self.is_editing:
            self.title_var.set(clean_filename_text(self.filename))

    def _clean_title(self):
        if self.is_editing:
            self.title_var.set(clean_title_string(self.title_var.get()))

    def _apply(self):
        changed_events = [
            ev for ev in self.events_list
            if ev.get("deleted") or ev.get("is_new") or ev.get("text") != ev.get("orig_text")
        ]
        self.result = {
            "title": self.title_var.get(),
            "copyright": self.copy_var.get(),
            "text": self.text_widget.get("1.0", "end-1c"),
            "tracks": [t["name"] for t in self.track_list],
            "edited_events": changed_events if changed_events else None,
            "karaoke_edited": self.karaoke_modified,
            "new_karaoke_text": self.kar_text.get("1.0", "end-1c"),
            "reencode_karaoke_from": self.selected_reencode_mode
        }
        self.destroy()



# === РАЗДЕЛ: Главное окно программы MidiMetaEditorApp ===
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
        return text.replace("\r\n", " / ").replace("\n", " / ").replace("\r", " / ")

    # === БЛОК: Построение элементов главного окна ===
    def _build_ui(self):
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        ttk.Button(top_frame, text="Открыть файлы", command=self.load_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(top_frame, text="Открыть папку", command=self.load_folder).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Очистить список", command=self.clear_all).pack(side=tk.LEFT, padx=5)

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
            text="Пакетные действия (двойной клик по строке — открыть инспектор тегов и текста песни)",
            padding=10
        )
        actions_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(actions_frame, text="Взять из имени файла", command=self.action_from_filename).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="Почистить названия", command=self.action_clean_titles).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="Empty -> Имя файла", command=self.action_fill_empty).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="Починить кракозябры", command=self.action_fix_encoding).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="В транслит", command=self.action_translit).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="Привести к стандарту", command=self.action_standardize).pack(side=tk.LEFT, padx=3)
        ttk.Button(actions_frame, text="Откатить", command=self.action_revert).pack(side=tk.RIGHT, padx=3)

        table_frame = ttk.Frame(self.root, padding=10)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("filename", "format", "current_title", "new_title", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="extended")
        self.tree.heading("filename", text="Файл на диске")
        self.tree.heading("format", text="Формат")
        self.tree.heading("current_title", text="Название в MIDI (Track 0)")
        self.tree.heading("new_title", text="Новое название")
        self.tree.heading("status", text="Статус / Теги / Текст")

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

        ttk.Button(bottom_frame, text="Сохранить изменения в MIDI", command=self.save_all).pack(side=tk.RIGHT, padx=5)



    # === БЛОК: Загрузка файлов, папок и Drag-and-Drop ===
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

            meta = read_midi_full_meta(full_path, enc_mode="auto")
            cur_title = meta["title"]
            disp = self._display_text(cur_title)
            filename = os.path.basename(full_path)

            info_parts = [f"кан: {len(meta['channels'])}", f"тегов: {len(meta['all_events'])}"]
            if meta["karaoke"]:
                info_parts.append("караоке")
            if meta["copyright"]:
                info_parts.append("(c)")
            status = ", ".join(info_parts)

            item_id = self.tree.insert("", tk.END, values=(filename, meta["format"], disp, disp, status))
            self.files_data[item_id] = full_path
            self.loaded_paths.add(norm_path)
            self.meta_store[item_id] = {
                "orig_title": cur_title,
                "new_title": cur_title,
                "raw_bytes": meta["raw_bytes"],
                "format": meta["format"],
                "copyright": meta["copyright"],
                "text": meta["text"],
                "karaoke": meta["karaoke"],
                "all_events": meta["all_events"],
                "tracks": meta["tracks"],
                "channels": meta["channels"],
                "edited_full": None
            }
            added += 1

            if i % 100 == 0:
                self.status_label.config(text=f"Загрузка: {i} из {total}...")
                self.root.update_idletasks()

        self.status_label.config(text=f"Добавлено: {added} | Всего в списке: {len(self.files_data)}")

    # === БЛОК: Открытие инспектора и пакетные действия ===
    def on_double_click(self, event):
        item_id = self.tree.identify_row(event.y)
        if not item_id:
            return
        vals = self.tree.item(item_id, "values")
        st = self.meta_store[item_id]

        current_card_data = {
            "title": st["new_title"],
            "format": st["format"],
            "copyright": st["edited_full"]["copyright"] if st["edited_full"] else st["copyright"],
            "text": st["edited_full"]["text"] if st["edited_full"] else st["text"],
            "karaoke": st["edited_full"]["new_karaoke_text"] if (st["edited_full"] and st["edited_full"].get("karaoke_edited")) else st["karaoke"],
            "all_events": st["all_events"],
            "tracks": (
                [{"index": i, "name": n} for i, n in enumerate(st["edited_full"]["tracks"])]
                if st["edited_full"] else st["tracks"]
            ),
            "channels": st["channels"]
        }

        dialog = FullMetaEditorDialog(self.root, self.files_data[item_id], vals[0], current_card_data)
        if dialog.result is not None:
            st["edited_full"] = dialog.result
            self._update_row_new_title(item_id, dialog.result["title"], "Изменены текстовые теги")

    def action_from_filename(self):
        for item_id in self._target_items():
            vals = self.tree.item(item_id, "values")
            self._update_row_new_title(item_id, clean_filename_text(vals[0]), "Из имени файла")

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
                self._update_row_new_title(item_id, clean_filename_text(vals[0]), "Заполнено из имени")

    def action_fix_encoding(self):
        for item_id in self._target_items():
            st = self.meta_store[item_id]
            raw_b = st.get("raw_bytes") or st["orig_title"].encode("cp1251", errors="ignore")
            fixed = decode_bytes_with_mode(raw_b, mode="auto")
            if _score_russian_readability(fixed) > _score_russian_readability(st["new_title"]) + 1.0:
                self._update_row_new_title(item_id, fixed, "Исправлена кодировка")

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
            title = st["new_title"].strip()
            clean_check = title.strip(" \r\n\t-_.*#@!0123456789")
            if not title or not clean_check:
                title = clean_filename_text(vals[0])
            else:
                title = clean_title_string(title)

            st["edited_full"] = {
                "title": title,
                "copyright": st["copyright"] if st["copyright"] else "MIDI Archive",
                "text": st["text"],
                "tracks": [t["name"] for t in st["tracks"]],
                "edited_events": None,
                "karaoke_edited": False,
                "new_karaoke_text": None,
                "reencode_karaoke_from": None
            }
            self._update_row_new_title(item_id, title, "Готов к стандартизации")

    def action_revert(self):
        for item_id in self._target_items():
            st = self.meta_store[item_id]
            st["edited_full"] = None
            self._update_row_new_title(item_id, st["orig_title"], "Откат к исходному")

    # === БЛОК: Сохранение всех текстовых изменений в MIDI-файлы ===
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
                            edited_events=full_edit.get("edited_events"),
                            karaoke_edited=full_edit.get("karaoke_edited", False),
                            new_karaoke_text=full_edit.get("new_karaoke_text"),
                            reencode_karaoke_from=full_edit.get("reencode_karaoke_from"),
                            backup=self.backup_var.get(),
                            encoding=enc
                        )
                        re_meta = read_midi_full_meta(self.files_data[item_id], enc_mode="auto")
                        if re_meta["ok"]:
                            st["copyright"] = re_meta["copyright"]
                            st["text"] = re_meta["text"]
                            st["karaoke"] = re_meta["karaoke"]
                            st["all_events"] = re_meta["all_events"]
                            st["tracks"] = re_meta["tracks"]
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
                    vals[4] = f"Сохранено ({enc})"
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
