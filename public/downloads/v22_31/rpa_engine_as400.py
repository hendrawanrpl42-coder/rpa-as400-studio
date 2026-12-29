# ==============================================================================
# RPA AS/400 ENGINE - EVENT-DRIVEN PCOMM, STEP-LEVEL PAUSE & NEW DSL EXECUTOR
# Dual-Mode Ready (Called by RPA_AS400_Studio.exe --engine or standalone)
# 100% Offline | Python 3.14 Compatible | Clean Architecture
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

import base64
import gzip
import csv
import ctypes
import ctypes.wintypes
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile

try:
    import openpyxl
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.styles import Alignment, Font, PatternFill
except ImportError:
    openpyxl = None

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None

from rpa_table_core import (
    BASE_DIR,
    BUILTIN_VARS_SET,
    assign_step_temp_names,
    build_table_stores,
    build_var_expr,
    compile_flex_search_pattern,
    compute_screen_diff_rows,
    convert_type,
    detect_label_candidate_fields,
    find_first_text_pos_in_lines,
    find_flex_matches_in_line,
    find_text_pos_in_lines,
    fn_clean_read,
    is_screen_trace_enabled,
    normalize_5250_lines,
    normalize_5250_text,
    eval_condition,
    eval_expr,
    excel_com_read_workbook,
    excel_com_write_workbook,
    interpolate_text,
    open_workbook_resilient,
    parse_config,
    parse_duration_ms,
    parse_duration_sec,
    resolve_local_path,
    synthesize_fields_from_screen,
    to_display_path,
    validate_value_against_spec,
    workflow_requires_5250,
)
from rpa_integrations import (
    _format_json_leaf,
    _resolve_json_raw,
    SqlSessionManager,
    TempDataStore,
    execute_cl_cmd_step,
    execute_find_data_step,
    execute_http_request,
    execute_mft_sftp,
    execute_sql_step,
    execute_tcp_send,
    ingest_integration_result_to_temp_store,
    maybe_handle_ssh_askpass,
)
from rpa_mail_owa import get_mail_profile, prepare_attachments, send_email_owa

PS32_PATH = r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe"
PS_WIN_PATH = PS32_PATH if os.path.exists(PS32_PATH) else "powershell.exe"
NO_WINDOW_FLAG = getattr(subprocess, "CREATE_NO_WINDOW", 0)

PCOMM_KEY_MAP = {
    **{f"F{i}": f"[pf{i}]" for i in range(1, 25)},
    "ENTER": "[enter]", "NEWLINE": "[newline]", "TAB": "[tab]", "BACKTAB": "[backtab]", "BACKSPACE": "[backspace]",
    "SPACE": " ", "DELETE": "[delete]", "HOME": "[home]", "END": "[end]",
    "RESET": "[reset]", "ERASEFIELD": "[eraseeof]", "PAGEUP": "[pageup]", "PAGEDOWN": "[pagedn]",
    "UP": "[up]", "DOWN": "[down]", "LEFT": "[left]", "RIGHT": "[right]",
    "FIELDEXIT": "[fldext]", "FIELD+": "[field+]", "FIELD-": "[field-]",
}


_WIN_PATH_TOKEN_RE = re.compile(r"(?:[A-Za-z]:\\|\\\\[^\\\s\r\n]+\\)[^\s\r\n\"'<>|]*")
_WIN_PATH_EXT_NL_RE = re.compile(r"^(.*?\.[A-Za-z0-9]{1,6})(\\n.*)$")


def expand_text_newlines(text):
    """Normalisasi token baris baru ({NL}, {NEWLINE}, \\n literal non-Windows-path, \\r\\n) ke newline asli."""
    s = str(text if text is not None else "")
    if not s:
        return ""
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\{(?:NL|NEWLINE)\}", "\n", s, flags=re.IGNORECASE)
    if "\\n" not in s:
        return s

    out = []
    pos = 0
    for m in _WIN_PATH_TOKEN_RE.finditer(s):
        if m.start() > pos:
            out.append(s[pos:m.start()].replace("\\n", "\n"))
        tok = m.group(0)
        em = _WIN_PATH_EXT_NL_RE.match(tok)
        if em:
            out.append(em.group(1))
            out.append(em.group(2).replace("\\n", "\n"))
        else:
            out.append(tok)
        pos = m.end()
    if pos < len(s):
        out.append(s[pos:].replace("\\n", "\n"))
    return "".join(out)


def split_multiline_5250_text(text):
    """Pecah teks multi-baris (mis. query STRSQL) menjadi daftar baris untuk dikirim dengan [newline] / @N."""
    norm = expand_text_newlines(text)
    if "\n" not in norm:
        return [norm]
    return norm.split("\n")


# ==============================================================================
# 1. SINYAL KONTROL EKSEKUSI
# ==============================================================================

class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class ScriptStopSignal(Exception):
    """Perintah `stop`: hentikan total seluruh program RPA secara bersih."""
    pass


class EmergencyStopError(Exception):
    """Dipicu oleh STOP.txt atau Hotkey Darurat (SHIFT+ESC)."""
    pass


# ==============================================================================
# 2. DEKRIPSI BRANKAS WINDOWS DPAPI (READ-ONLY)
# ==============================================================================

VAULT_PREFIX = "DPAPI_V1:"
VAULT_ENTROPY = b"RPA_AS400_CBS_2026_VAULT"


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


_crypt32 = None
_kernel32 = None
if hasattr(ctypes, "windll"):
    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32
    _crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB), ctypes.POINTER(ctypes.wintypes.LPWSTR), ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, ctypes.wintypes.DWORD, ctypes.POINTER(_DATA_BLOB),
    ]
    _crypt32.CryptUnprotectData.restype = ctypes.wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p


def _dpapi_decrypt(enc_bytes):
    in_buf = ctypes.create_string_buffer(enc_bytes, len(enc_bytes))
    ent_buf = ctypes.create_string_buffer(VAULT_ENTROPY, len(VAULT_ENTROPY))
    b_in = _DATA_BLOB(len(enc_bytes), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
    b_ent = _DATA_BLOB(len(VAULT_ENTROPY), ctypes.cast(ent_buf, ctypes.POINTER(ctypes.c_char)))
    b_out = _DATA_BLOB()
    if not _crypt32.CryptUnprotectData(ctypes.byref(b_in), None, ctypes.byref(b_ent), None, None, 0x01, ctypes.byref(b_out)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(b_out.pbData, b_out.cbData)
    finally:
        _kernel32.LocalFree(ctypes.cast(b_out.pbData, ctypes.c_void_p))


def load_auth_vault(auth_path):
    full = resolve_local_path(auth_path)
    if not full or not os.path.isfile(full):
        return {}
    with open(full, "r", encoding="utf-8") as f:
        raw = f.read().strip()
    if not raw:
        return {}
    if raw.startswith(VAULT_PREFIX):
        dec = json.loads(_dpapi_decrypt(base64.b64decode(raw[len(VAULT_PREFIX):].encode("ascii"))).decode("utf-8"))
    else:
        dec = json.loads(base64.b64decode(raw.encode("utf-8")).decode("utf-8"))
    out = {}
    if isinstance(dec, dict) and isinstance(dec.get("user"), str) and "pass" in dec:
        out["SPV_DEFAULT"] = {"user": str(dec["user"]), "pass": str(dec["pass"])}
    elif isinstance(dec, dict):
        for k, v in dec.items():
            if isinstance(v, dict):
                ak = str(k).strip().upper().replace(" ", "_")
                if ak:
                    out[ak] = {"user": str(v.get("user", "")), "pass": str(v.get("pass", ""))}
    return out


# ==============================================================================
# 3. LOGGER HARIAN, DIALOG NATIVE (POPUP / ASK) & RENDER GAMBAR 5250
# ==============================================================================

class EngineLogger:
    def __init__(self, log_dir):
        self.log_dir = resolve_local_path(log_dir or os.path.join("logs", "activity"))
        os.makedirs(self.log_dir, exist_ok=True)
        self.log_file = os.path.join(self.log_dir, f"log_{time.strftime('%Y%m%d')}.txt")
        self._lock = threading.Lock()

    def write(self, msg, tag="INFO"):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] [{tag}] {msg}" if tag else f"[{ts}] {msg}"
        with self._lock:
            try:
                print(line, flush=True)
            except Exception:
                pass
            try:
                with open(self.log_file, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except Exception:
                pass


class ScreenTraceLogger:
    """v22.6 Continuous 5250 Screen Activity Trace Logger (24x80 ASCII + Diff + Safe Cap)."""

    def __init__(self, trace_dir, module_name="RPA_Run", session_name="A", max_frames=5000):
        self.trace_dir = resolve_local_path(trace_dir or os.path.join("logs", "screen_trace"))
        os.makedirs(self.trace_dir, exist_ok=True)
        safe_mod = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(module_name or "RPA_Run").strip()) or "RPA_Run"
        ts = time.strftime("%Y%m%d_%H%M%S")
        base_path = os.path.join(self.trace_dir, f"trace_{safe_mod}_{ts}.txt")
        bump = 1
        while os.path.exists(base_path):
            bump += 1
            base_path = os.path.join(self.trace_dir, f"trace_{safe_mod}_{ts}_{bump}.txt")
        self.trace_file = base_path
        self.module_name = str(module_name or "RPA_Run")
        self.session_name = str(session_name or "A")
        try:
            self.max_frames = max(0, int(max_frames))
        except Exception:
            self.max_frames = 5000
        self.frame_count = 0
        self.limit_reached = False
        self._last_lines = []
        self._last_full_seq = 0
        self._lock = threading.Lock()
        self._init_file()

    def _init_file(self):
        cap_txt = str(self.max_frames) if self.max_frames > 0 else "Unlimited"
        hdr = [
            "# ==============================================================================",
            "# RPA AS/400 STUDIO v22.7 — SCREEN ACTIVITY TRACE (24x80)",
            f"# Module     : {self.module_name}",
            f"# Session    : {self.session_name}",
            f"# Started    : {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"# Max Frames : {cap_txt}",
            "# Security   : Password / Non-Display (DSPATR-ND) otomatis disensor",
            "# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.",
            "# ==============================================================================",
            "",
        ]
        try:
            with open(self.trace_file, "w", encoding="utf-8") as f:
                f.write("\n".join(hdr))
        except Exception:
            pass

    @staticmethod
    def _sanitize_hdr_field(val, max_len=140):
        s = str(val or "").replace("\r", " ").replace("\n", " ").replace("|", "/").strip()
        if len(s) > max_len:
            s = s[: max_len - 3] + "..."
        return s

    def record(
        self,
        lines,
        action="",
        phase="AFTER",
        row_index=0,
        section="RUN",
        step_path="",
        status="OK",
        elapsed_ms=0,
        session_name="",
        allow_dedup=False,
    ):
        with self._lock:
            if self.max_frames > 0 and self.frame_count >= self.max_frames:
                if not self.limit_reached:
                    self.limit_reached = True
                    try:
                        with open(self.trace_file, "a", encoding="utf-8") as f:
                            f.write(
                                f"\n================================================================================\n"
                                f"[TRACE LIMIT REACHED] Batas maksimal {self.max_frames} frame tercapai. Perekaman dihentikan aman.\n"
                                f"================================================================================\n"
                            )
                    except Exception:
                        pass
                return self.frame_count

            now = time.time()
            ms = int((now - int(now)) * 1000)
            ts = f"{time.strftime('%H:%M:%S', time.localtime(now))}.{ms:03d}"
            self.frame_count += 1
            seq = self.frame_count
            norm_lines = [str(ln).rstrip("\r\n") for ln in (lines or [])]
            if not norm_lines:
                norm_lines = [""] * 24

            sec_clean = self._sanitize_hdr_field(section or "RUN", 32).upper()
            path_clean = self._sanitize_hdr_field(step_path or "-", 48)
            act_clean = self._sanitize_hdr_field(action or "screen", 140)
            ph_clean = self._sanitize_hdr_field(phase or "AFTER", 12).upper()
            if ph_clean not in ("BEFORE", "AFTER", "ERROR", "INFO"):
                ph_clean = "AFTER"
            st_clean = self._sanitize_hdr_field(status or "OK", 60)
            sess_clean = self._sanitize_hdr_field(session_name or self.session_name or "A", 16)
            el_ms = max(0, int(elapsed_ms or 0))
            r_idx = max(0, int(row_index or 0))

            changed_rows = compute_screen_diff_rows(self._last_lines, norm_lines) if self._last_lines else []
            is_same = bool(self._last_lines) and (len(changed_rows) == 0)

            out_lines = [
                "================================================================================",
                f"#{seq:04d} | {ts} | Row {r_idx} | [{sec_clean}] {path_clean} | {act_clean} | {ph_clean} | {st_clean} | {el_ms}ms | Sesi {sess_clean}",
            ]
            if allow_dedup and is_same and self._last_full_seq > 0:
                out_lines.append(f"(Layar identik dengan frame #{self._last_full_seq:04d})")
            else:
                if self._last_lines:
                    if changed_rows:
                        diff_str = ", ".join(str(r) for r in changed_rows)
                        out_lines.append(f"Δ Baris berubah: {diff_str}")
                    else:
                        out_lines.append("Δ Baris berubah: (tidak ada perubahan teks)")
                out_lines.append("--------------------------------------------------------------------------------")
                for idx, row_txt in enumerate(norm_lines, start=1):
                    out_lines.append(f"{idx:02d}|{row_txt.ljust(80)}")
                self._last_lines = list(norm_lines)
                self._last_full_seq = seq

            try:
                with open(self.trace_file, "a", encoding="utf-8") as f:
                    f.write("\n".join(out_lines) + "\n")
            except Exception:
                pass
            return seq



def show_popup_dialog(message, title="Notifikasi RPA"):
    try:
        # MB_OK | MB_ICONINFORMATION | MB_SYSTEMMODAL | MB_SETFOREGROUND
        ctypes.windll.user32.MessageBoxW(0, str(message), str(title), 0x00000040 | 0x00001000 | 0x00010000)
    except Exception:
        pass


PS_ASK_DIALOG_SCRIPT = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$cfg = ([Console]::In.ReadToEnd()) | ConvertFrom-Json
$form = New-Object System.Windows.Forms.Form
$form.Text = [string]$cfg.title
$form.StartPosition = "CenterScreen"
$form.TopMost = $true
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false; $form.MinimizeBox = $false
$form.BackColor = [System.Drawing.Color]::FromArgb(15, 23, 42)
$form.ForeColor = [System.Drawing.Color]::White
$form.Width = 460; $form.Height = 200
$lbl = New-Object System.Windows.Forms.Label
$lbl.Text = [string]$cfg.msg
$lbl.AutoSize = $false; $lbl.Width = 416; $lbl.Height = 90
$lbl.Location = New-Object System.Drawing.Point(16, 16)
$lbl.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$form.Controls.Add($lbl)
$script:choice = ""
$btns = @($cfg.buttons)
$bw = [Math]::Min(120, [Math]::Max(80, [int](400 / [Math]::Max(1, $btns.Count)) - 8))
$totalW = ($bw * $btns.Count) + (8 * ($btns.Count - 1))
$startX = [int](($form.ClientSize.Width - $totalW) / 2)
for ($i = 0; $i -lt $btns.Count; $i++) {
    $b = New-Object System.Windows.Forms.Button
    $b.Text = [string]$btns[$i]
    $b.Width = $bw; $b.Height = 34
    $b.Location = New-Object System.Drawing.Point(($startX + $i * ($bw + 8)), 118)
    $b.BackColor = [System.Drawing.Color]::FromArgb(30, 41, 59)
    $b.ForeColor = [System.Drawing.Color]::White
    $b.FlatStyle = "Flat"
    $b.Add_Click({ param($s, $e) $script:choice = $s.Text; $form.Close() })
    $form.Controls.Add($b)
}
$form.Add_Shown({ $form.Activate() })
[void]$form.ShowDialog()
Write-Output $script:choice
"""


def show_ask_dialog(message, buttons_str="SKIP | STOP", title="Konfirmasi RPA"):
    btns = [b.strip() for b in str(buttons_str or "OK").split("|") if b.strip()] or ["OK"]
    try:
        res = subprocess.run(
            [PS_WIN_PATH, "-NoProfile", "-STA", "-Command", PS_ASK_DIALOG_SCRIPT],
            input=json.dumps({"msg": str(message), "title": str(title), "buttons": btns}),
            capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW_FLAG,
        )
        ans = res.stdout.strip()
        return ans if ans else btns[-1]
    except Exception:
        return btns[-1]


PS_INPUT_DIALOG_SCRIPT = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$cfg = ([Console]::In.ReadToEnd()) | ConvertFrom-Json
$form = New-Object System.Windows.Forms.Form
$form.Text = [string]$cfg.title
$form.StartPosition = "CenterScreen"
$form.TopMost = $true
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false; $form.MinimizeBox = $false
$form.BackColor = [System.Drawing.Color]::FromArgb(15, 23, 42)
$form.ForeColor = [System.Drawing.Color]::White
$form.Width = 460; $form.Height = 210
$lbl = New-Object System.Windows.Forms.Label
$lbl.Text = [string]$cfg.msg
$lbl.AutoSize = $false; $lbl.Width = 416; $lbl.Height = 52
$lbl.Location = New-Object System.Drawing.Point(16, 14)
$lbl.Font = New-Object System.Drawing.Font("Segoe UI", 10)
$form.Controls.Add($lbl)
$tb = New-Object System.Windows.Forms.TextBox
$tb.Text = [string]$cfg.default_val
$tb.Width = 412; $tb.Height = 28
$tb.Location = New-Object System.Drawing.Point(16, 74)
$tb.Font = New-Object System.Drawing.Font("Consolas", 11)
$tb.BackColor = [System.Drawing.Color]::FromArgb(30, 41, 59)
$tb.ForeColor = [System.Drawing.Color]::White
$form.Controls.Add($tb)
$script:valOut = ""
$bOk = New-Object System.Windows.Forms.Button
$bOk.Text = "OK"; $bOk.Width = 100; $bOk.Height = 32
$bOk.Location = New-Object System.Drawing.Point(220, 122)
$bOk.BackColor = [System.Drawing.Color]::FromArgb(37, 99, 235)
$bOk.ForeColor = [System.Drawing.Color]::White; $bOk.FlatStyle = "Flat"
$bOk.Add_Click({ $script:valOut = $tb.Text; $form.Close() })
$form.Controls.Add($bOk)
$bCancel = New-Object System.Windows.Forms.Button
$bCancel.Text = "Batal"; $bCancel.Width = 100; $bCancel.Height = 32
$bCancel.Location = New-Object System.Drawing.Point(328, 122)
$bCancel.BackColor = [System.Drawing.Color]::FromArgb(51, 65, 85)
$bCancel.ForeColor = [System.Drawing.Color]::White; $bCancel.FlatStyle = "Flat"
$bCancel.Add_Click({ $script:valOut = ""; $form.Close() })
$form.Controls.Add($bCancel)
$form.AcceptButton = $bOk
$form.CancelButton = $bCancel
$form.Add_Shown({ $form.Activate(); $tb.Focus(); $tb.SelectAll() })
[void]$form.ShowDialog()
Write-Output $script:valOut
"""


def show_input_dialog(message, default_val="", title="Input Operator"):
    try:
        res = subprocess.run(
            [PS_WIN_PATH, "-NoProfile", "-STA", "-Command", PS_INPUT_DIALOG_SCRIPT],
            input=json.dumps({"msg": str(message), "title": str(title), "default_val": str(default_val or "")}),
            capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW_FLAG,
        )
        return res.stdout.strip()
    except Exception:
        return str(default_val or "")


# Palet standar 16 warna PC5250 / CGA-EGA (untuk EHLLAPI Extended Attribute Byte)
_PC5250_PALETTE_16 = [
    (0, 0, 0),        # 0: Black
    (95, 145, 255),   # 1: Blue (PC5250 F-keys / header)
    (0, 224, 65),     # 2: Green (PC5250 normal text)
    (0, 225, 240),    # 3: Cyan / Turquoise
    (228, 28, 28),    # 4: Red (PC5250 error / red block)
    (245, 95, 240),   # 5: Magenta / Pink
    (245, 232, 65),   # 6: Yellow / Brown
    (240, 240, 240),  # 7: White (PC5250 white text / white reverse bar)
    (115, 125, 140),  # 8: Dark Gray
    (115, 175, 255),  # 9: Bright Blue
    (55, 255, 105),   # 10: Bright Green
    (80, 250, 255),   # 11: Bright Cyan
    (255, 55, 55),    # 12: Bright Red
    (255, 130, 255),  # 13: Bright Magenta
    (255, 245, 85),   # 14: Bright Yellow
    (255, 255, 255),  # 15: Bright White
]

_C5250_BG = (0, 0, 0)
_C5250_GREEN = (0, 224, 65)
_C5250_WHITE = (242, 242, 242)
_C5250_RED = (228, 28, 28)
_C5250_CYAN = (0, 230, 242)
_C5250_YELLOW = (255, 242, 75)
_C5250_PINK = (255, 115, 245)
_C5250_BLUE = (95, 150, 255)


def _decode_5250_attr_byte(attr):
    """
    Mendekode byte atribut layar IBM 5250 (0x20..0x3F) menjadi (fg, bg, underline, blink, hidden).
    Mengikuti spesifikasi standar IBM 5250 Color Display Attribute Table.
    """
    a = int(attr) & 0xFF
    if a < 0x20 or a > 0x3F:
        return None
    if a in (0x27, 0x2F, 0x37, 0x3F):
        return (_C5250_BG, _C5250_BG, False, False, True)
    ri = bool(a & 0x01)
    hi = bool(a & 0x02)
    ul = bool(a & 0x04)
    bl = bool(a & 0x08)
    cs = bool(a & 0x10)

    if cs and bl and hi:
        base_col = _C5250_BLUE
    elif cs and bl:
        base_col = _C5250_PINK
    elif cs and hi:
        base_col = _C5250_YELLOW
    elif cs:
        base_col = _C5250_CYAN
    elif bl:
        base_col = _C5250_RED
    elif hi:
        base_col = _C5250_WHITE
    else:
        base_col = _C5250_GREEN

    if ri:
        return ((0, 0, 0), base_col, ul, bl, False)
    return (base_col, _C5250_BG, ul, bl, False)


def _decode_eab_byte_cga(eab):
    """Mendekode Extended Attribute Byte (EAB) PC CGA/EGA -> (fg, bg, underline, blink, hidden)."""
    b = int(eab) & 0xFF
    if b == 0:
        return None
    fg_idx = b & 0x0F
    bg_idx = (b >> 4) & 0x07
    blink = bool(b & 0x80)
    fg = _PC5250_PALETTE_16[fg_idx]
    bg = _PC5250_PALETTE_16[bg_idx]
    if fg_idx == 0 and bg_idx == 0:
        return (_C5250_BG, _C5250_BG, False, False, True)
    if fg == bg and bg_idx != 0:
        fg = (0, 0, 0)
    return (fg, bg, False, blink, False)


def _decode_eab_byte_ibm_ext(eab):
    """
    Mendekode IBM EHLLAPI Extended Attribute Byte (format PCOMM/3270/5250 EAB):
    - Bits 7-6 (0xC0): Highlighting (00=Normal, 01=Blink, 10=Reverse, 11=Underscore)
    - Bits 5-3 (0x38): Color (0=Default/Green, 1=Blue, 2=Red, 3=Pink, 4=Green, 5=Cyan, 6=Yellow, 7=White)
    - Bits 2-0 (0x07): Field/PS flags
    """
    b = int(eab) & 0xFF
    if b == 0:
        return None
    hl = (b >> 6) & 0x03
    col_code = (b >> 3) & 0x07
    col_map = {
        0: _C5250_GREEN,
        1: _C5250_BLUE,
        2: _C5250_RED,
        3: _C5250_PINK,
        4: _C5250_GREEN,
        5: _C5250_CYAN,
        6: _C5250_YELLOW,
        7: _C5250_WHITE,
    }
    base = col_map.get(col_code, _C5250_GREEN)
    if hl == 2:  # Reverse video
        return ((0, 0, 0), base, False, False, False)
    if hl == 3:  # Underscore
        return (base, _C5250_BG, True, False, False)
    if hl == 1:  # Blink
        return (base, _C5250_BG, False, True, False)
    return (base, _C5250_BG, False, False, False)


def _detect_eab_format(eab_bytes, total_cells):
    """Mendeteksi otomatis apakah buffer EAB memakai format 5250 raw (0x20..0x3F) atau PC CGA/EGA color."""
    sample = eab_bytes[:total_cells]
    nz = [b for b in sample if b != 0]
    if not nz:
        return "none"
    in_5250 = sum(1 for b in nz if 0x20 <= b <= 0x3F)
    in_cga_fg = sum(1 for b in nz if 0x01 <= b <= 0x0F)
    if in_cga_fg >= max(3, int(len(nz) * 0.05)):
        return "cga"
    if in_5250 >= int(len(nz) * 0.85):
        return "5250"
    return "cga"


def _load_mono_font(size=14):
    for fpath in (r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\lucon.ttf", r"C:\Windows\Fonts\cour.ttf"):
        if os.path.exists(fpath):
            try:
                return ImageFont.truetype(fpath, size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_screen_to_png(lines, out_path, header_text="", marks=None):
    """Merender layar 24x80 AS/400 ke PNG tajam (mode render klasik, aman walau PC5250 minimized) + opsional Red Marks."""
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    if Image is None:
        txt_p = os.path.splitext(out_path)[0] + ".txt"
        with open(txt_p, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return txt_p

    font = _load_mono_font(14)
    rows = max(24, len(lines))
    cols = max(80, max((len(x) for x in lines), default=80))
    char_w, char_h = 8.4, 18
    pad_x, pad_y, hdr_h = 14, 12, 26
    w = int(cols * char_w + pad_x * 2)
    h = int(rows * char_h + pad_y * 2 + hdr_h)

    img = Image.new("RGB", (w, h), (7, 14, 9))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, hdr_h], fill=(15, 32, 22))
    draw.text((pad_x, 5), header_text or f"RPA AS/400 Capture | {time.strftime('%Y-%m-%d %H:%M:%S')}", fill=(160, 235, 190), font=font)
    for idx, ln in enumerate(lines):
        y = hdr_h + pad_y + idx * char_h
        color = (255, 110, 110) if (idx == len(lines) - 1 and ln.strip()) else (68, 255, 120)
        draw.text((pad_x, y), ln, fill=color, font=font)
    if marks:
        img = _draw_red_marks_on_image(img, marks, pad_x, hdr_h + pad_y, char_w, char_h, rows, cols, font=font)
    img.save(out_path, "PNG")
    return out_path


def _rgb_to_5250_code(fg, bg, hidden):
    """Konversi (fg, bg, hidden) ke 1 karakter kode warna CSS (huruf kecil = teks, huruf besar = reverse image)."""
    if hidden:
        return "h"
    is_rev = (bg != _C5250_BG)
    ref = bg if is_rev else fg
    r, g, b = ref
    if r > 180 and g < 90 and b < 90:
        ch = "r"
    elif r > 200 and g > 200 and b > 200:
        ch = "w"
    elif r > 200 and g > 190 and b < 120:
        ch = "y"
    elif r > 190 and g < 150 and b > 190:
        ch = "p"
    elif r < 100 and g > 180 and b > 180:
        ch = "c"
    elif r < 140 and g < 185 and b > 200:
        ch = "b"
    else:
        ch = "g"
    return ch.upper() if is_rev else ch


def encode_screen_color_codes(lines, all_fields=None, eab_bytes=None, attr_bytes=None):
    """
    Menghasilkan daftar string kode warna 5250 (1 char per sel) untuk Live Web Terminal di browser:
    g=green, w=white, r=red, c=cyan, y=yellow, p=pink, b=blue, h=hidden (PASS),
    G/W/R/C/Y/P/B = Reverse Image block.
    """
    rows = max(24, len(lines or []))
    cols = max(80, max((len(x) for x in (lines or [])), default=80))
    total_cells = rows * cols
    norm_lines = [normalize_5250_text(lines[r] if r < len(lines) else "").ljust(cols)[:cols] for r in range(rows)]
    grid = [[[_C5250_GREEN, _C5250_BG, False, False, False] for _ in range(cols)] for _ in range(rows)]

    used_eab = False
    if eab_bytes and len(eab_bytes) >= total_cells:
        eab_fmt = _detect_eab_format(eab_bytes, total_cells)
        if eab_fmt != "none":
            used_eab = True
            for r in range(rows):
                base_i = r * cols
                for c in range(cols):
                    raw_b = eab_bytes[base_i + c]
                    dec = _decode_5250_attr_byte(raw_b) if eab_fmt == "5250" else _decode_eab_byte_cga(raw_b)
                    if dec is not None:
                        grid[r][c] = list(dec)

    field_attr_positions = set()
    for f in (all_fields or []):
        try:
            sr_f = int(f.get("row", 0)) - 1
            sc_f = int(f.get("col", 0)) - 1
            fl_f = int(f.get("len", 0))
        except Exception:
            continue
        if sr_f >= 0 and sc_f >= 0 and fl_f >= 1:
            p0 = sr_f * cols + sc_f
            if p0 > 0:
                field_attr_positions.add(p0 - 1)
            if p0 + fl_f < total_cells:
                field_attr_positions.add(p0 + fl_f)

    used_attrb = False
    if attr_bytes and len(attr_bytes) >= total_cells:
        attr_hits = sum(
            1 for pos in range(total_cells)
            if norm_lines[pos // cols][pos % cols] == " " and (0x21 <= attr_bytes[pos] <= 0x3F)
        )
        if attr_hits > 0:
            used_attrb = True
            cur_style = [_C5250_GREEN, _C5250_BG, False, False, False]
            for pos in range(total_cells):
                rr, cc = divmod(pos, cols)
                if cc == 0:
                    cur_style = [_C5250_GREEN, _C5250_BG, False, False, False]
                b = attr_bytes[pos]
                if norm_lines[rr][cc] == " " and (0x21 <= b <= 0x3F):
                    dec = _decode_5250_attr_byte(b)
                    if dec is not None:
                        cur_style = list(dec)
                        # Sel byte atribut 5250 (FAB) selalu kosong tak berwarna (fix blok merah IBM ACS EAB 0x4x)
                        grid[rr][cc] = [_C5250_GREEN, _C5250_BG, False, False, False]
                        continue
                if not used_eab:
                    grid[rr][cc] = list(cur_style)
                elif cur_style[4]:
                    grid[rr][cc] = [_C5250_BG, _C5250_BG, False, False, True]

    # Pastikan posisi batas Field Attribute Byte (p0-1 & p0+len) pada sel spasi tidak menampilkan blok EAB palsu (mis. 0x40 merah IBM ACS)
    if used_eab and field_attr_positions:
        for pos in field_attr_positions:
            rr, cc = divmod(pos, cols)
            if 0 <= rr < rows and 0 <= cc < cols and norm_lines[rr][cc] == " ":
                grid[rr][cc] = [_C5250_GREEN, _C5250_BG, False, False, False]

    has_field_attr = False
    for f in (all_fields or []):
        try:
            sr = int(f.get("row", 0)) - 1
            sc = int(f.get("col", 0)) - 1
            flen = int(f.get("len", 0))
        except Exception:
            continue
        if sr < 0 or sc < 0 or flen < 1:
            continue
        prot = bool(f.get("prot", True))
        disp = bool(f.get("disp", True))
        hi = bool(f.get("hi", False))
        num = bool(f.get("num", False))
        raw_attr = f.get("attr", -1)
        pos0 = sr * cols + sc
        dec5250 = _decode_5250_attr_byte(raw_attr) if (isinstance(raw_attr, int) and 0x20 <= raw_attr <= 0x3F) else None
        if dec5250 is not None:
            has_field_attr = True
        for offset in range(flen):
            rr, cc = divmod(pos0 + offset, cols)
            if rr >= rows:
                break
            if not disp:
                grid[rr][cc] = [_C5250_BG, _C5250_BG, False, False, True]
                continue
            if used_eab:
                continue
            if dec5250 is not None:
                grid[rr][cc] = list(dec5250)
            elif not used_attrb:
                if not prot:
                    fg = _C5250_YELLOW if num else (_C5250_WHITE if hi else _C5250_GREEN)
                    grid[rr][cc] = [fg, _C5250_BG, True, False, False]
                elif hi:
                    grid[rr][cc] = [_C5250_WHITE, _C5250_BG, False, False, False]

    if (not used_eab) and (not used_attrb) and (not has_field_attr):
        if norm_lines[0].strip():
            for c in range(cols):
                if grid[0][c][0] == _C5250_GREEN and grid[0][c][1] == _C5250_BG:
                    grid[0][c][0] = _C5250_WHITE
        for r in range(max(0, rows - 4), rows):
            if re.search(r"\bF\d{1,2}=", norm_lines[r]):
                for c in range(cols):
                    if grid[r][c][1] == _C5250_BG and not grid[r][c][2]:
                        grid[r][c][0] = _C5250_BLUE
        l_last = norm_lines[rows - 1].strip()
        if l_last and not re.search(r"\bF\d{1,2}=", l_last):
            is_err = bool(re.search(r"(CPF|MCH|RNQ|KSM|ERR|INVALID|NOT FOUND|FAILED|SALAH|GAGAL)", l_last, re.I))
            col_l = _C5250_RED if is_err else _C5250_WHITE
            for c in range(cols):
                if grid[rows - 1][c][1] == _C5250_BG and not grid[rows - 1][c][2]:
                    grid[rows - 1][c][0] = col_l

    return [
        "".join(_rgb_to_5250_code(grid[r][c][0], grid[r][c][1], grid[r][c][4]) for c in range(cols))
        for r in range(rows)
    ]


def strip_hidden_5250_chars(lines, all_fields=None, eab_bytes=None, attr_bytes=None):
    """
    Menyembunyikan seluruh karakter ber-atribut Non-Display (DSPATR(ND) / byte 0x27, 0x2F, 0x37, 0x3F
    atau field disp=False) menjadi spasi agar dump teks (.txt), render klasik, dan Debug Workbench
    bersih persis seperti tampilan layar PC5250.
    """
    if not lines:
        return lines
    codes = encode_screen_color_codes(
        lines,
        all_fields=all_fields,
        eab_bytes=eab_bytes,
        attr_bytes=attr_bytes,
    )
    cleaned = []
    for r_idx, ln in enumerate(lines):
        crow = codes[r_idx] if r_idx < len(codes) else ""
        if "h" not in crow:
            cleaned.append(ln)
            continue
        chars = [
            (" " if (c_idx < len(crow) and crow[c_idx] == "h") else ch)
            for c_idx, ch in enumerate(ln)
        ]
        cleaned.append("".join(chars))
    return cleaned


def render_screen_color_to_png(
    lines,
    out_path,
    all_fields=None,
    eab_bytes=None,
    attr_bytes=None,
    cursor_pos=(0, 0),
    header_text="",
    session_name="A",
    marks=None,
):
    """
    Merender layar AS/400 (24x80 / 27x132) lengkap dengan warna 5250, blok Reverse Image (merah/putih/hijau/cyan),
    garis bawah field, atribut High Intensity / Blink, kursor aktif, serta garis OIA bawah.
    Berjalan 100% meskipun jendela PC5250 dalam keadaan minimized.
    """
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    if Image is None:
        txt_p = os.path.splitext(out_path)[0] + ".txt"
        with open(txt_p, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return txt_p

    rows = max(24, len(lines))
    cols = max(80, max((len(x) for x in lines), default=80))
    total_cells = rows * cols
    norm_lines = [(lines[r] if r < len(lines) else "").ljust(cols)[:cols] for r in range(rows)]

    # Default style per sel: [fg, bg, underline, blink, hidden]
    grid = [[[_C5250_GREEN, _C5250_BG, False, False, False] for _ in range(cols)] for _ in range(rows)]

    # Layer 1: EHLLAPI Extended Attribute Byte (warna & blok reverse image per sel)
    used_eab = False
    eab_fmt = "none"
    if eab_bytes and len(eab_bytes) >= total_cells:
        eab_fmt = _detect_eab_format(eab_bytes, total_cells)
        if eab_fmt != "none":
            used_eab = True
            for r in range(rows):
                base_i = r * cols
                for c in range(cols):
                    raw_b = eab_bytes[base_i + c]
                    dec = _decode_5250_attr_byte(raw_b) if eab_fmt == "5250" else _decode_eab_byte_cga(raw_b)
                    if dec is not None:
                        grid[r][c] = list(dec)

    # Layer 1B: EHLLAPI ATTRB raw 5250 attribute bytes (0x20..0x3F) pada batas field & inline
    used_attrb = False
    field_attr_positions = set()
    for f in (all_fields or []):
        try:
            sr_f = int(f.get("row", 0)) - 1
            sc_f = int(f.get("col", 0)) - 1
            fl_f = int(f.get("len", 0))
        except Exception:
            continue
        if sr_f >= 0 and sc_f >= 0 and fl_f >= 1:
            p0 = sr_f * cols + sc_f
            if p0 > 0:
                field_attr_positions.add(p0 - 1)
            if p0 + fl_f < total_cells:
                field_attr_positions.add(p0 + fl_f)

    if attr_bytes and len(attr_bytes) >= total_cells:
        attr_hits = 0
        for pos in range(total_cells):
            rr, cc = divmod(pos, cols)
            b = attr_bytes[pos]
            if norm_lines[rr][cc] == " " and (0x21 <= b <= 0x3F):
                attr_hits += 1
        if attr_hits > 0:
            used_attrb = True
            cur_style = [_C5250_GREEN, _C5250_BG, False, False, False]
            for pos in range(total_cells):
                rr, cc = divmod(pos, cols)
                if cc == 0:
                    cur_style = [_C5250_GREEN, _C5250_BG, False, False, False]
                b = attr_bytes[pos]
                is_space = (norm_lines[rr][cc] == " ")
                # Byte 0x21..0x3F di posisi spasi = atribut baru; 0x20 hanya reset di batas field atau jeda spasi panjang
                is_new_attr = is_space and (0x21 <= b <= 0x3F)
                is_field_reset = is_space and b == 0x20 and (pos in field_attr_positions)
                is_gap_reset = (
                    is_space and b == 0x20 and cur_style[0] != _C5250_GREEN and cur_style[1] == _C5250_BG
                    and cc + 1 < cols and norm_lines[rr][cc + 1] == " "
                )
                if is_new_attr or is_field_reset or is_gap_reset:
                    dec = _decode_5250_attr_byte(b)
                    if dec is not None:
                        cur_style = list(dec)
                        # Sel byte atribut 5250 (FAB) selalu kosong tanpa blok warna (fix blok merah IBM ACS EAB 0x4x)
                        if is_new_attr or is_field_reset or (not used_eab):
                            grid[rr][cc] = [_C5250_GREEN, _C5250_BG, False, False, False]
                        continue
                if not used_eab:
                    grid[rr][cc] = list(cur_style)
                else:
                    if cur_style[2]:
                        grid[rr][cc][2] = True
                    if cur_style[4]:
                        grid[rr][cc] = [_C5250_BG, _C5250_BG, False, False, True]

    # Pastikan posisi batas Field Attribute Byte (p0-1 & p0+len) pada sel spasi tidak menampilkan blok EAB palsu (mis. 0x40 merah IBM ACS)
    if used_eab and field_attr_positions:
        for pos in field_attr_positions:
            rr, cc = divmod(pos, cols)
            if 0 <= rr < rows and 0 <= cc < cols and norm_lines[rr][cc] == " ":
                grid[rr][cc] = [_C5250_GREEN, _C5250_BG, False, False, False]

    # Layer 2: Field Attributes dari COM autECLFieldList (semua field: Protected & Unprotected)
    has_field_attr = False
    for f in (all_fields or []):
        try:
            sr = int(f.get("row", 0)) - 1
            sc = int(f.get("col", 0)) - 1
            flen = int(f.get("len", 0))
        except Exception:
            continue
        if sr < 0 or sc < 0 or flen < 1:
            continue

        prot = bool(f.get("prot", True))
        disp = bool(f.get("disp", True))
        hi = bool(f.get("hi", False))
        num = bool(f.get("num", False))
        raw_attr = f.get("attr", -1)

        # Jika ada attr_bytes tepat 1 sel sebelum field, gunakan sebagai byte atribut 5250 resmi field ini
        pos0 = sr * cols + sc
        if (not isinstance(raw_attr, int) or raw_attr < 0x20 or raw_attr > 0x3F) and used_attrb and pos0 > 0:
            prev_b = attr_bytes[pos0 - 1]
            if 0x20 <= prev_b <= 0x3F:
                raw_attr = int(prev_b)

        dec5250 = _decode_5250_attr_byte(raw_attr) if (isinstance(raw_attr, int) and 0x20 <= raw_attr <= 0x3F) else None
        if dec5250 is not None:
            has_field_attr = True

        for offset in range(flen):
            idx_cell = pos0 + offset
            rr, cc = divmod(idx_cell, cols)
            if rr >= rows:
                break
            if not disp:
                grid[rr][cc] = [_C5250_BG, _C5250_BG, False, False, True]
                continue
            if used_eab:
                if not prot:
                    grid[rr][cc][2] = True
            elif dec5250 is not None:
                fg, bg, ul, bl, hid = dec5250
                if not prot and not hid:
                    ul = True
                grid[rr][cc] = [fg, bg, ul, bl, hid]
            elif not used_attrb:
                if not prot:
                    fg = _C5250_YELLOW if num else (_C5250_WHITE if hi else _C5250_GREEN)
                    grid[rr][cc] = [fg, _C5250_BG, True, False, False]
                elif hi:
                    grid[rr][cc] = [_C5250_WHITE, _C5250_BG, False, False, False]

    # Layer 3: Heuristik warna 5250 ringan (hanya bila EAB, ATTRB & byte 0x20..0x3F semuanya tidak tersedia)
    if (not used_eab) and (not used_attrb) and (not has_field_attr):
        if norm_lines[0].strip():
            for c in range(cols):
                if grid[0][c][0] == _C5250_GREEN and grid[0][c][1] == _C5250_BG:
                    grid[0][c][0] = _C5250_WHITE
        for r in range(max(0, rows - 4), rows):
            if re.search(r"\bF\d{1,2}=", norm_lines[r]):
                for c in range(cols):
                    if grid[r][c][1] == _C5250_BG and not grid[r][c][2]:
                        grid[r][c][0] = _C5250_BLUE
        l_last = norm_lines[rows - 1].strip()
        if l_last and not re.search(r"\bF\d{1,2}=", l_last):
            is_err_msg = bool(re.search(r"(CPF|MCH|RNQ|KSM|ERR|INVALID|NOT FOUND|FAILED|SALAH|GAGAL)", l_last, re.I))
            msg_col = _C5250_RED if is_err_msg else _C5250_WHITE
            for c in range(cols):
                if grid[rows - 1][c][1] == _C5250_BG and not grid[rows - 1][c][2]:
                    grid[rows - 1][c][0] = msg_col

    font_size = 13 if cols > 80 else 15
    font = _load_mono_font(font_size)
    try:
        bbox = font.getbbox("M")
        char_w = max(8, int(round(bbox[2] - bbox[0])) + 1)
    except Exception:
        char_w = 8 if cols > 80 else 9
    char_h = 18 if cols > 80 else 20
    pad_x, pad_y = 14, 10
    hdr_h = 26
    oia_h = 24
    w = cols * char_w + pad_x * 2
    h = hdr_h + pad_y * 2 + rows * char_h + oia_h

    img = Image.new("RGB", (w, h), _C5250_BG)
    draw = ImageDraw.Draw(img)

    # Top title strip
    draw.rectangle([0, 0, w, hdr_h], fill=(12, 22, 34))
    if used_eab and used_attrb:
        src_tag = f"EAB+{eab_fmt.upper()}+ATTRB"
    elif used_eab:
        src_tag = f"EAB-{eab_fmt.upper()}"
    elif used_attrb:
        src_tag = "ATTRB-5250"
    elif has_field_attr:
        src_tag = "ATTR-5250"
    else:
        src_tag = "FIELDS-5250"
    hdr_lbl = header_text or f"PC5250 Session {session_name} | {time.strftime('%Y-%m-%d %H:%M:%S')}"
    draw.text((pad_x, 5), f"{hdr_lbl}  [{src_tag}]", fill=(148, 226, 213), font=font)

    # Draw every cell: Reverse-Image block (with PC5250 underline gap if underlined), text & underline
    y0 = hdr_h + pad_y
    for r in range(rows):
        y = y0 + r * char_h
        ln = norm_lines[r]
        for c in range(cols):
            fg, bg, ul, bl, hid = grid[r][c]
            x = pad_x + c * char_w
            if bg != _C5250_BG:
                if ul and (not hid):
                    # Gaya PC5250 asli: blok warna penuh di atas, celah hitam 1px, garis bawah warna blok di bawah
                    draw.rectangle([x, y, x + char_w - 1, y + char_h - 4], fill=bg)
                    draw.rectangle([x, y + char_h - 2, x + char_w - 1, y + char_h - 1], fill=bg)
                else:
                    draw.rectangle([x, y, x + char_w - 1, y + char_h - 1], fill=bg)
            ch = ln[c]
            if (not hid) and ch != " ":
                draw.text((x, y), ch, fill=fg, font=font)
            if ul and (not hid) and bg == _C5250_BG:
                draw.line([x, y + char_h - 2, x + char_w - 1, y + char_h - 2], fill=fg, width=1)

    # Draw active cursor indicator (5250 white bar)
    cur_r, cur_c = cursor_pos if isinstance(cursor_pos, (tuple, list)) and len(cursor_pos) == 2 else (0, 0)
    if 1 <= int(cur_r or 0) <= rows and 1 <= int(cur_c or 0) <= cols:
        cx = pad_x + (int(cur_c) - 1) * char_w
        cy = y0 + (int(cur_r) - 1) * char_h
        draw.rectangle([cx, cy + char_h - 4, cx + char_w - 1, cy + char_h - 1], fill=(255, 255, 255))

    # Bottom 5250 OIA divider + status line
    oia_y = hdr_h + pad_y * 2 + rows * char_h
    draw.line([pad_x, oia_y, w - pad_x, oia_y], fill=(95, 150, 255), width=2)
    cur_txt = f"{int(cur_r):02d}/{int(cur_c):03d}" if (cur_r and cur_c) else "--/---"
    draw.text((pad_x, oia_y + 4), f"MA  Session {session_name}   {rows}x{cols}", fill=_C5250_BLUE, font=font)
    draw.text((w - pad_x - 10 * char_w, oia_y + 4), cur_txt, fill=_C5250_WHITE, font=font)

    if marks:
        img = _draw_red_marks_on_image(img, marks, pad_x, y0, char_w, char_h, rows, cols, font=font)

    img.save(out_path, "PNG")
    return out_path


# ==============================================================================
# 3B. FUNGSI MARKING MERAH STANDALONE (`mark:` -> khusus `snap:` & `snap_err:`)
# ==============================================================================

def resolve_int_coord(expr, vars_dict=None, default=1):
    """
    Mengubah nilai koordinat statis (mis. 8), variabel dinamis (mis. [CURSOR_ROW]),
    atau ekspresi penjumlahan/pengurangan sederhana (mis. [CURSOR_ROW]+1, [CURSOR_COL]-2) menjadi int.
    """
    raw = interpolate_text(str("" if expr is None else expr), vars_dict or {}).strip()
    if not raw:
        return int(default)
    try:
        return int(raw)
    except Exception:
        pass
    if re.fullmatch(r"[+-]?\s*\d+(?:\s*[+-]\s*\d+)+", raw):
        total = 0
        for tok in re.findall(r"[+-]?\s*\d+", raw):
            total += int(tok.replace(" ", ""))
        return total
    try:
        return int(float(raw))
    except Exception:
        return int(default)


def _parse_hex_rgba(color_hex, alpha=255):
    s = str(color_hex or "#FF1E1E").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        return (255, 30, 30, int(alpha))
    try:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(alpha))
    except Exception:
        return (255, 30, 30, int(alpha))


def _find_label_pos_in_lines(lines, label):
    return find_first_text_pos_in_lines(lines, label, case_sensitive=False, try_stripped_label=True)


def _parse_row_range(rows_spec, total_rows):
    rs = str(rows_spec or "").strip()
    if not rs:
        return 1, total_rows
    m = re.fullmatch(r"(\d+)\s*-\s*(\d+)", rs)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        if b < a:
            a, b = b, a
        return max(1, a), min(total_rows, b)
    m1 = re.fullmatch(r"(\d+)", rs)
    if m1:
        v = max(1, min(total_rows, int(m1.group(1))))
        return v, v
    return 1, total_rows


def resolve_mark_steps(mark_steps, lines, all_fields=None, vars_dict=None):
    """
    Mengubah daftar antrean langkah `mark:` (coord / text / field) menjadi daftar
    kotak koordinat 1-based siap gambar pada layar PNG maupun anotasi teks `dump:`.
    """
    resolved = []
    if not mark_steps or not lines:
        return resolved
    rows = max(24, len(lines))
    cols = max(80, max((len(x) for x in lines), default=80))
    norm_lines = [(lines[r] if r < len(lines) else "").ljust(cols)[:cols] for r in range(rows)]
    vdict = vars_dict or {}

    for step in mark_steps:
        if not isinstance(step, dict) or step.get("disabled"):
            continue
        mm = str(step.get("mode", "field")).strip().lower()
        if mm == "clear":
            resolved.clear()
            continue

        style = str(step.get("style", "fill") or "fill").strip().lower()
        if style not in ("fill", "box", "underline", "double", "arrow"):
            style = "fill"
        color = interpolate_text(str(step.get("color", "") or "#FF1E1E"), vdict).strip() or "#FF1E1E"
        label = interpolate_text(str(step.get("label", "")), vdict).strip()
        try:
            width = max(1, min(8, int(str(step.get("width", "3") or "3").strip())))
        except Exception:
            width = 3

        if mm == "coord":
            try:
                r1 = resolve_int_coord(step.get("row", "1"), vdict, 1)
                er_raw = str(step.get("end_row", "") or "").strip()
                r2 = resolve_int_coord(er_raw, vdict, r1) if er_raw else r1
                c1 = resolve_int_coord(step.get("col", "1"), vdict, 1)
                ln = max(1, resolve_int_coord(step.get("len", "10"), vdict, 10))
                if r1 < 1 or c1 < 1:
                    continue
            except Exception:
                continue
            if r2 < r1:
                r1, r2 = r2, r1
            r1 = max(1, min(rows, r1))
            r2 = max(r1, min(rows, r2))
            c1 = max(1, min(cols, c1))
            ln = max(1, min(cols - c1 + 1, ln))
            resolved.append({
                "mode": "coord",
                "row": r1, "end_row": r2, "col": c1, "len": ln,
                "style": style, "color": color, "width": width, "label": label,
                "source_desc": f"COORD ({r1}{'-'+str(r2) if r2!=r1 else ''},{c1},{ln})",
            })

        elif mm == "text":
            txt = interpolate_text(str(step.get("text", "")), vdict)
            if not txt:
                continue
            r_min, r_max = _parse_row_range(interpolate_text(str(step.get("rows", "")), vdict), rows)
            occ = str(step.get("occurrence", "1") or "1").strip().lower()
            case_sens = str(step.get("case", "no") or "no").strip().lower() == "yes"
            hits = []
            for r_num in range(r_min, r_max + 1):
                line = norm_lines[r_num - 1]
                for c1_m, c2_m in find_flex_matches_in_line(line, txt, case_sensitive=case_sens):
                    hits.append((r_num, c1_m, c2_m - c1_m + 1))
            if not hits:
                continue
            if occ == "all":
                chosen = hits
            elif occ == "last":
                chosen = [hits[-1]]
            else:
                try:
                    idx = max(1, int(occ)) - 1
                except Exception:
                    idx = 0
                chosen = [hits[idx]] if idx < len(hits) else []
            for r_num, c_num, m_len in chosen:
                resolved.append({
                    "mode": "text",
                    "row": r_num, "end_row": r_num, "col": c_num, "len": m_len,
                    "style": style, "color": color, "width": width, "label": label,
                    "source_desc": f'TEXT "{txt}"',
                })

        elif mm == "field":
            tgt = interpolate_text(str(step.get("target", "")), vdict).strip()
            if not tgt:
                continue
            rows_f = interpolate_text(str(step.get("rows", "")), vdict).strip()
            occ_f = interpolate_text(str(step.get("occurrence", "1")), vdict).strip() or "1"
            pos = find_text_pos_in_lines(
                norm_lines, tgt, case_sensitive=False,
                rows_spec=rows_f, occurrence=occ_f, try_stripped_label=True,
            )
            if not pos:
                continue
            r_lbl, c1_lbl, c2_lbl = pos
            d_want = str(step.get("dir", "right") or "right").strip().lower()
            if d_want not in ("right", "left", "below"):
                d_want = "right"
            s_want = str(step.get("slot", "1") or "1").strip().lower()
            try:
                l_want = max(1, int(str(step.get("line", "1") or "1").strip()))
            except Exception:
                l_want = 1
            # Gunakan field input (unprotected) secara STRICT hanya pada arah & baris yang diminta
            inp_fields = [f for f in (all_fields or []) if not (f.get("protected") or f.get("prot"))]
            cands = detect_label_candidate_fields(
                norm_lines, inp_fields, r_lbl, c1_lbl, c2_lbl,
                dir_filter=d_want,
                include_multiline=(d_want == "right" and l_want > 1),
            )
            if not cands:
                continue
            # Filter ketat: left WAJIB di baris yang sama (r_lbl), right (line 1) WAJIB di baris yang sama (r_lbl)!
            if d_want == "left":
                dir_cands = [c for c in cands if c.get("dir") == "left" and int(c.get("row", 0)) == r_lbl]
            elif d_want == "right" and l_want == 1:
                dir_cands = [c for c in cands if c.get("dir") == "right" and int(c.get("row", 0)) == r_lbl and int(c.get("line", 1)) == 1]
            elif d_want == "below":
                dir_cands = [c for c in cands if c.get("dir") == "below" and int(c.get("row", 0)) == r_lbl + 1]
            else:
                dir_cands = [c for c in cands if c.get("dir") == d_want]
            if not dir_cands:
                continue
            if s_want == "all":
                chosen = dir_cands
            else:
                try:
                    s_no = max(1, int(s_want))
                except Exception:
                    s_no = 1
                chosen = [c for c in dir_cands if int(c.get("slot", 1)) == s_no and int(c.get("line", 1)) == l_want]
            for c in chosen:
                resolved.append({
                    "mode": "field",
                    "row": int(c["row"]), "end_row": int(c["row"]),
                    "col": int(c["col"]), "len": max(1, int(c.get("len", 1))),
                    "style": style, "color": color, "width": width, "label": label,
                    "source_desc": f'FIELD "{tgt}" ({c.get("dir")}#{c.get("slot")})',
                })

    return resolved



def _draw_red_marks_on_image(img, marks, pad_x, y0, char_w, char_h, rows, cols, font=None):
    """Menggambar tanda blok merah / kotak merah / garis bawah merah di atas gambar PNG 5250."""
    if not marks or Image is None:
        return img
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    iw, ih = base.size
    lbl_font = _load_mono_font(11)

    for m in marks:
        try:
            r1 = max(1, min(rows, int(m.get("row", 1))))
            r2 = max(r1, min(rows, int(m.get("end_row", r1))))
            c1 = max(1, min(cols, int(m.get("col", 1))))
            mlen = max(1, int(m.get("len", 1)))
            c2 = max(c1, min(cols, c1 + mlen - 1))
        except Exception:
            continue

        x1 = int(round(pad_x + (c1 - 1) * char_w))
        y1 = int(round(y0 + (r1 - 1) * char_h))
        x2 = int(round(pad_x + c2 * char_w))
        y2 = int(round(y0 + r2 * char_h))

        pad = 3
        bx1 = max(1, x1 - pad)
        by1 = max(1, y1 - pad)
        bx2 = min(iw - 2, x2 + pad)
        by2 = min(ih - 2, y2 + pad)

        style = str(m.get("style", "fill")).lower()
        color_hex = str(m.get("color", "#FF1E1E"))
        stroke = _parse_hex_rgba(color_hex, 255)
        try:
            thick = max(1, min(8, int(m.get("width", 3))))
        except Exception:
            thick = 3

        if style == "fill":
            fill_col = _parse_hex_rgba(color_hex, 78)
            odraw.rectangle([bx1, by1, bx2, by2], fill=fill_col, outline=stroke, width=thick)
        elif style == "underline":
            ly = min(ih - 2, y2 + 1)
            odraw.line([bx1, ly, bx2, ly], fill=stroke, width=thick)
            tk = max(3, thick + 1)
            odraw.line([bx1, ly - tk, bx1, ly + 1], fill=stroke, width=max(1, thick - 1))
            odraw.line([bx2, ly - tk, bx2, ly + 1], fill=stroke, width=max(1, thick - 1))
        elif style == "double":
            odraw.rectangle([bx1, by1, bx2, by2], outline=stroke, width=thick)
            g = thick + 2
            odraw.rectangle(
                [max(1, bx1 - g), max(1, by1 - g), min(iw - 2, bx2 + g), min(ih - 2, by2 + g)],
                outline=stroke, width=max(1, thick - 1)
            )
        elif style == "arrow":
            odraw.rectangle([bx1, by1, bx2, by2], outline=stroke, width=thick)
            mid_y = (by1 + by2) // 2
            ax2 = max(4, bx1 - 3)
            ax1 = max(2, ax2 - 20)
            if ax2 - ax1 >= 8:
                odraw.line([ax1, mid_y, ax2, mid_y], fill=stroke, width=thick)
                odraw.polygon([(ax2, mid_y), (ax2 - 8, mid_y - 5), (ax2 - 8, mid_y + 5)], fill=stroke)
        else:
            odraw.rectangle([bx1, by1, bx2, by2], outline=stroke, width=thick)

        lbl = str(m.get("label", "")).strip()
        if lbl:
            try:
                tb = odraw.textbbox((0, 0), lbl, font=lbl_font)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
            except Exception:
                tw, th = len(lbl) * 7, 12
            bw, bh = tw + 8, th + 4
            lx = max(2, min(iw - bw - 2, bx1))
            ly = by1 - bh - 1
            if ly < 2:
                ly = min(ih - bh - 2, by2 + 2)
            odraw.rectangle([lx, ly, lx + bw, ly + bh], fill=stroke)
            odraw.text((lx + 4, ly + 1), lbl, fill=(255, 255, 255, 255), font=lbl_font)

    return Image.alpha_composite(base, overlay).convert("RGB")


# ==============================================================================
# 4. MONITOR HOTKEY DARURAT (STOP) & HOTKEY PAUSE (STEP-LEVEL)
# ==============================================================================

VK_MAP = {
    "SHIFT": 0x10, "CTRL": 0x11, "ALT": 0x12, "ESC": 0x1B, "PAUSE": 0x13, "SPACE": 0x20,
    **{f"F{i}": 0x6F + i for i in range(1, 13)},
    **{chr(c): c for c in range(ord("A"), ord("Z") + 1)},
    **{str(d): ord(str(d)) for d in range(10)},
}


def _parse_hotkey(spec):
    codes = []
    for part in str(spec or "").upper().replace(" ", "").split("+"):
        if part in VK_MAP:
            codes.append(VK_MAP[part])
    return codes


class SafetyMonitor:
    def __init__(self, headers, logger):
        self.logger = logger
        self.stop_flag_path = resolve_local_path(headers.get("emergency_flag_file", "STOP.txt"))
        self.pause_flag_path = resolve_local_path(headers.get("pause_flag_file", "PAUSE.txt"))
        self.stop_vks = _parse_hotkey(headers.get("emergency_hotkey", "SHIFT+ESC"))
        self.pause_vks = _parse_hotkey(headers.get("pause_hotkey", "SHIFT+F9"))
        self.notify_mode = str(headers.get("emergency_notify", "popup")).strip().lower()
        self.stop_event = threading.Event()
        self.pause_active = False
        self._alive = True
        self._last_pause_toggle = 0.0
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _keys_down(self, vks):
        if not vks:
            return False
        u32 = ctypes.windll.user32
        return all((u32.GetAsyncKeyState(vk) & 0x8000) != 0 for vk in vks)

    def _loop(self):
        while self._alive:
            try:
                if self.stop_vks and self._keys_down(self.stop_vks):
                    self.stop_event.set()
                    self.logger.write("Hotkey STOP DARURAT ditekan!", "EMERGENCY")
                    break
                if self.pause_vks and self._keys_down(self.pause_vks):
                    now = time.time()
                    if now - self._last_pause_toggle > 0.6:
                        self._last_pause_toggle = now
                        self.toggle_pause_file()
            except Exception:
                pass
            time.sleep(0.08)

    def toggle_pause_file(self):
        if os.path.exists(self.pause_flag_path):
            try:
                os.remove(self.pause_flag_path)
            except Exception:
                pass
            self.logger.write("Hotkey PAUSE ditekan -> RESUME eksekusi.", "PAUSE")
        else:
            try:
                with open(self.pause_flag_path, "w", encoding="utf-8") as f:
                    f.write("PAUSE")
            except Exception:
                pass
            self.logger.write("Hotkey PAUSE ditekan -> PAUSE aktif.", "PAUSE")

    def request_pause(self, reason=""):
        try:
            with open(self.pause_flag_path, "w", encoding="utf-8") as f:
                f.write(reason or "PAUSE")
        except Exception:
            pass

    def check_stop(self):
        if self.stop_event.is_set() or (self.stop_flag_path and os.path.exists(self.stop_flag_path)):
            self.stop_event.set()
            raise EmergencyStopError("Eksekusi dihentikan oleh sinyal STOP DARURAT.")

    def check_pause_and_stop(self, step_label=""):
        """Dipanggil sebelum setiap langkah & di sela tunggu. Mengembalikan total detik pause."""
        self.check_stop()
        if not (self.pause_flag_path and os.path.exists(self.pause_flag_path)):
            return 0.0
        t0 = time.time()
        self.pause_active = True
        self.logger.write(f"DIJEDA (PAUSED){f' di {step_label}' if step_label else ''}. Tekan Resume atau hotkey Pause untuk lanjut...", "PAUSE")
        while os.path.exists(self.pause_flag_path):
            self.check_stop()
            time.sleep(0.15)
        self.pause_active = False
        dur = time.time() - t0
        self.logger.write(f"DILANJUTKAN (RESUMED) setelah jeda {dur:.1f}s.", "PAUSE")
        return dur

    def close(self):
        self._alive = False


# ==============================================================================
# 5. PERSISTENT POWERSHELL 32-BIT DUAL-BACKEND BRIDGE (PCOMM COM + IBM i ACS EHLLAPI)
# ==============================================================================

PS_EHLLAPI_COMMON = r"""
$script:ehllTypes = @{}
$script:ehllLastErr = ""
$script:ehllActiveType = $null
$script:ehllActiveDll = ""
$script:ehllActiveBackend = ""
$script:ehllRows = 24
$script:ehllCols = 80
$script:ehllSess = ""

function Test-AcsProcessRunning {
    try {
        $p = Get-Process -Name "acslaunch_win-32","acslaunch_win-64" -ErrorAction SilentlyContinue
        if ($p) { return $true }
    } catch {}
    try {
        $jp = Get-Process -Name "javaw","java" -ErrorAction SilentlyContinue
        foreach ($x in $jp) {
            if ($x.MainWindowTitle -and ($x.MainWindowTitle -match "^[A-Z]\s*-\s*|5250|Access Client Solutions|IBM i|Session [A-Z]|Emulator")) { return $true }
        }
    } catch {}
    return $false
}

function Test-PcommProcessRunning {
    try {
        $p = Get-Process -Name "pcsws","pcscm","cwbemul" -ErrorAction SilentlyContinue
        if ($p) { return $true }
    } catch {}
    return $false
}

function Find-EhllapiDllCandidates([string]$prefer = "acs") {
    $pcommRunning = Test-PcommProcessRunning
    $acsDirs = New-Object System.Collections.Generic.List[string]
    $pcommDirs = New-Object System.Collections.Generic.List[string]
    $addDir = {
        param($list, $d)
        if ($d) {
            $dt = $d.Trim().Trim('"')
            if ($dt -and (Test-Path -LiteralPath $dt) -and (-not $list.Contains($dt))) { [void]$list.Add($dt) }
        }
    }

    # A. IBM i Access Client Solutions (ACS) EHLLAPI Bridge locations
    foreach ($rk in @(
        "HKLM:\SOFTWARE\IBM\EHLLAPI",
        "HKLM:\SOFTWARE\WOW6432Node\IBM\EHLLAPI",
        "HKLM:\SOFTWARE\IBM\ClientSolutions\EHLLAPI",
        "HKLM:\SOFTWARE\WOW6432Node\IBM\ClientSolutions\EHLLAPI"
    )) {
        try {
            $props = Get-ItemProperty -Path $rk -ErrorAction SilentlyContinue
            if ($props) {
                foreach ($pn in @("InstallPath", "Path", "Directory", "(default)")) {
                    $v = $props.$pn
                    if ($v) { & $addDir $acsDirs ([string]$v) }
                }
            }
        } catch {}
    }
    foreach ($ad in @(
        "C:\Program Files (x86)\IBM\EHLLAPI",
        "C:\Program Files\IBM\EHLLAPI",
        "C:\Program Files (x86)\IBM\ClientSolutions\EHLLAPI",
        "C:\Program Files\IBM\ClientSolutions\EHLLAPI",
        "$env:USERPROFILE\IBM\ClientSolutions\EHLLAPI",
        "$env:USERPROFILE\IBM\ClientSolutions"
    )) { & $addDir $acsDirs $ad }

    # B. IBM Personal Communications (PCOMM) & Client Access locations (fast Get-Process, zero slow WMI/CIM)
    try {
        foreach ($gp in @(Get-Process -Name "pcsws","pcscm" -ErrorAction SilentlyContinue)) {
            $ep = ""
            try { $ep = $gp.MainModule.FileName } catch {}
            if ($ep) { & $addDir $pcommDirs (Split-Path -Parent $ep) }
        }
    } catch {}
    foreach ($rk in @(
        "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\pcsws.exe",
        "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\pcsws.exe"
    )) {
        try {
            $v = (Get-ItemProperty -Path $rk -ErrorAction SilentlyContinue).'(default)'
            if ($v) { & $addDir $pcommDirs (Split-Path -Parent ($v.Trim('"'))) }
        } catch {}
    }
    foreach ($std in @(
        "C:\Program Files (x86)\IBM\Personal Communications",
        "C:\Program Files\IBM\Personal Communications",
        "C:\Program Files (x86)\IBM\Client Access\Emulator",
        "C:\Program Files\IBM\Client Access\Emulator",
        "C:\Program Files (x86)\IBM\Client Access\Shared",
        "C:\Program Files\IBM\Client Access\Shared"
    )) { & $addDir $pcommDirs $std }
    foreach ($pe in ($env:PATH -split ";")) { & $addDir $pcommDirs $pe }

    $dllNames = @("pcshll32.dll", "ehlapi32.dll", "whllapi.dll")
    $collectDlls = {
        param($dirs)
        $res = New-Object System.Collections.Generic.List[string]
        foreach ($d in $dirs) {
            foreach ($dn in $dllNames) {
                $full = Join-Path $d $dn
                if ((Test-Path -LiteralPath $full) -and (-not $res.Contains($full))) {
                    [void]$res.Add($full)
                    break
                }
            }
        }
        return $res
    }

    $acsDlls = & $collectDlls $acsDirs
    $pcommDlls = & $collectDlls $pcommDirs
    $out = New-Object System.Collections.Generic.List[string]
    if ($prefer -eq "pcomm") {
        foreach ($f in $pcommDlls) { if (-not $out.Contains($f)) { [void]$out.Add($f) } }
        foreach ($f in $acsDlls) { if (-not $out.Contains($f)) { [void]$out.Add($f) } }
    } else {
        # Default for ACS/Auto discovery: ALWAYS prioritize ACS EHLLAPI Bridge DLLs first!
        # If ACS DLL is found and PCOMM is NOT running, don't load stale PCOMM pcshll32.dll (prevents LoadLibrary conflict!)
        foreach ($f in $acsDlls) { if (-not $out.Contains($f)) { [void]$out.Add($f) } }
        if ($out.Count -eq 0 -or $pcommRunning) {
            foreach ($f in $pcommDlls) { if (-not $out.Contains($f)) { [void]$out.Add($f) } }
        }
    }
    return ,([string[]]$out.ToArray())
}

function Find-EhllapiDllPath([string]$prefer = "pcomm") {
    $cands = @(Find-EhllapiDllCandidates $prefer)
    if ($cands.Count -gt 0 -and ([string]$cands[0]).Length -gt 3) { return [string]$cands[0] }
    return "pcshll32.dll"
}

function Get-EhllapiTypeForDll([string]$dllPath) {
    if (-not $dllPath) { return $null }
    if ($script:ehllTypes.ContainsKey($dllPath)) { return $script:ehllTypes[$dllPath] }
    # Pure in-memory Reflection.Emit P/Invoke (ZERO csc.exe, ZERO temp files — aman dari AppLocker kantor!)
    foreach ($ep in @("hllapi", "HLLAPI")) {
        try {
            $uid = [Guid]::NewGuid().ToString("N").Substring(0, 8)
            $asmName = New-Object System.Reflection.AssemblyName("RpaHllAsm_$uid")
            $asmB = [AppDomain]::CurrentDomain.DefineDynamicAssembly($asmName, [System.Reflection.Emit.AssemblyBuilderAccess]::Run)
            $modB = $asmB.DefineDynamicModule("RpaHllMod_$uid", $false)
            $typB = $modB.DefineType("RpaHllType_$uid", ([System.Reflection.TypeAttributes]::Public -bor [System.Reflection.TypeAttributes]::Class -bor [System.Reflection.TypeAttributes]::Sealed -bor [System.Reflection.TypeAttributes]::Abstract))
            $byRefInt = [int].MakeByRefType()
            $pTypes = [Type[]]@($byRefInt, [byte[]], $byRefInt, $byRefInt)
            $mAttr = [System.Reflection.MethodAttributes]::Public -bor [System.Reflection.MethodAttributes]::Static -bor [System.Reflection.MethodAttributes]::PinvokeImpl
            $mb = $typB.DefinePInvokeMethod(
                "CallHllapi",
                $dllPath,
                $ep,
                $mAttr,
                [System.Reflection.CallingConventions]::Standard,
                [void],
                $pTypes,
                [System.Runtime.InteropServices.CallingConvention]::StdCall,
                [System.Runtime.InteropServices.CharSet]::Ansi
            )
            $inOut = [System.Reflection.ParameterAttributes]::In -bor [System.Reflection.ParameterAttributes]::Out
            [void]$mb.DefineParameter(1, $inOut, "func")
            [void]$mb.DefineParameter(2, $inOut, "data")
            [void]$mb.DefineParameter(3, $inOut, "len")
            [void]$mb.DefineParameter(4, $inOut, "retc")
            $mb.SetImplementationFlags($mb.GetMethodImplementationFlags() -bor [System.Reflection.MethodImplAttributes]::PreserveSig)
            $tCreated = $typB.CreateType()
            # Validate DLL load & entry point with Function 10 (Query Sessions)
            $tf = [int]10; $tbuf = New-Object byte[] 384; $tlen = [int]384; $trc = [int]0
            $tCreated::CallHllapi([ref]$tf, $tbuf, [ref]$tlen, [ref]$trc)
            $script:ehllTypes[$dllPath] = $tCreated
            $script:ehllLastErr = ""
            return $tCreated
        } catch {
            $script:ehllLastErr = "$ep @ $dllPath => $($_.Exception.Message)"
        }
    }
    $script:ehllTypes[$dllPath] = $null
    return $null
}

function Convert-PcommKeyToEhllapi([string]$raw, [bool]$isKeyToken) {
    if ($null -eq $raw) { return "" }
    if (-not $isKeyToken) {
        return $raw.Replace("@", "@@")
    }
    $kMap = @{
        "[enter]"     = "@E"
        "[tab]"       = "@T"
        "[backtab]"   = "@B"
        "[eraseeof]"  = "@F"
        "[fldext]"    = "@A@E"
        "[fieldexit]" = "@A@E"
        "[field+]"    = "@A@+"
        "[field-]"    = "@A@-"
        "[reset]"     = "@R"
        "[clear]"     = "@C"
        "[home]"      = "@0"
        "[end]"       = "@q"
        "[delete]"    = "@D"
        "[backspace]" = "@<"
        "[insert]"    = "@I"
        "[newline]"   = "@N"
        "[up]"        = "@U"
        "[down]"      = "@V"
        "[left]"      = "@L"
        "[right]"     = "@Z"
        "[pageup]"    = "@u"
        "[pgup]"      = "@u"
        "[pagedown]"  = "@v"
        "[pagedn]"    = "@v"
        "[pgdn]"      = "@v"
        "[roll down]" = "@u"
        "[roll up]"   = "@v"
        "[attn]"      = "@A@Q"
        "[sysreq]"    = "@A@H"
        "[help]"      = "@H"
        "[dup]"       = "@S@x"
        "[print]"     = "@P"
        "[pf1]"  = "@1"; "[pf2]"  = "@2"; "[pf3]"  = "@3"; "[pf4]"  = "@4"
        "[pf5]"  = "@5"; "[pf6]"  = "@6"; "[pf7]"  = "@7"; "[pf8]"  = "@8"
        "[pf9]"  = "@9"; "[pf10]" = "@a"; "[pf11]" = "@b"; "[pf12]" = "@c"
        "[pf13]" = "@d"; "[pf14]" = "@e"; "[pf15]" = "@f"; "[pf16]" = "@g"
        "[pf17]" = "@h"; "[pf18]" = "@i"; "[pf19]" = "@j"; "[pf20]" = "@k"
        "[pf21]" = "@l"; "[pf22]" = "@m"; "[pf23]" = "@n"; "[pf24]" = "@o"
    }
    $low = $raw.Trim().ToLower()
    if ($kMap.ContainsKey($low)) { return $kMap[$low] }
    return $raw.Replace("@", "@@")
}

function Guess-EhllapiBackendLabel([string]$dllPath) {
    if ($dllPath -match "EHLLAPI|ClientSolutions|acs") { return "ACS" }
    if ((Test-AcsProcessRunning) -and (-not (Test-PcommProcessRunning))) { return "ACS" }
    if ($dllPath -match "Personal Communications|Client Access") { return "PCOMM-EHLLAPI" }
    return "ACS"
}

function Get-EhllapiSessionDims($t, [string]$sessLetter) {
    $rows = 24; $cols = 80
    $ch = [byte][char]($sessLetter.Substring(0, 1).ToUpper())
    try {
        $qbuf = New-Object byte[] 24
        $qbuf[0] = $ch
        $f = [int]22; $ln = [int]20; $rc = [int]0
        $t::CallHllapi([ref]$f, $qbuf, [ref]$ln, [ref]$rc)
        if ($rc -eq 0) {
            $r1 = [BitConverter]::ToUInt16($qbuf, 16); $c1 = [BitConverter]::ToUInt16($qbuf, 18)
            $r2 = [BitConverter]::ToUInt16($qbuf, 14); $c2 = [BitConverter]::ToUInt16($qbuf, 16)
            if ($r1 -ge 20 -and $r1 -le 50 -and $c1 -ge 40 -and $c1 -le 160) {
                return @{ rows = [int]$r1; cols = [int]$c1; ok = $true }
            }
            if ($r2 -ge 20 -and $r2 -le 50 -and $c2 -ge 40 -and $c2 -le 160) {
                return @{ rows = [int]$r2; cols = [int]$c2; ok = $true }
            }
            return @{ rows = 24; cols = 80; ok = $true }
        }
    } catch {}
    return @{ rows = $rows; cols = $cols; ok = $false }
}

function Probe-EhllapiDimsConnected($t, [int]$hintRows, [int]$hintCols) {
    if ($hintRows -ge 20 -and $hintRows -le 50 -and $hintCols -ge 40 -and $hintCols -le 160 -and ($hintRows -ne 24 -or $hintCols -ne 80)) {
        return @{ rows = $hintRows; cols = $hintCols }
    }
    # Verify 27x132 (3564) vs 24x80 (1920) safely via Copy PS to String (Func 8)
    try {
        $pSet = [System.Text.Encoding]::ASCII.GetBytes("NOEAB,NOATTRB")
        $f = [int]9; $ln = [int]$pSet.Length; $rc = [int]0
        $t::CallHllapi([ref]$f, $pSet, [ref]$ln, [ref]$rc)
        $buf = New-Object byte[] 3600
        $f = [int]8; $ln = [int]3564; $rc = [int]1
        $t::CallHllapi([ref]$f, $buf, [ref]$ln, [ref]$rc)
        if ($rc -eq 0 -or $rc -eq 4 -or $rc -eq 5) {
            return @{ rows = 27; cols = 132 }
        }
    } catch {}
    return @{ rows = 24; cols = 80 }
}

function List-EhllapiSessionsForDll([string]$dllPath) {
    $found = @()
    $t = Get-EhllapiTypeForDll $dllPath
    if ($null -eq $t) { return @() }
    $seen = @{}
    # 1. Func 10 (Query Sessions) — fast single IPC call (~10ms on IBM ACS)
    try {
        $buf = New-Object byte[] 512
        $f = [int]10; $ln = [int]384; $rc = [int]0
        $t::CallHllapi([ref]$f, $buf, [ref]$ln, [ref]$rc)
        if ($rc -eq 0 -and $ln -gt 0) {
            # Detect 12-byte vs 16-byte record layout automatically
            $stride = 12
            if ($ln -ge 16 -and ($ln % 16) -eq 0 -and ($ln % 12) -ne 0) { $stride = 16 }
            $cnt = if ($ln -le 32) { $ln } else { [int]([Math]::Floor($ln / $stride)) }
            for ($i = 0; $i -lt $cnt; $i++) {
                $off = $i * $stride
                if (($off + $stride - 1) -ge $buf.Length) { break }
                $b0 = $buf[$off]
                if ($b0 -ge 65 -and $b0 -le 90) {
                    $ltr = [string][char]$b0
                    if (-not $seen.ContainsKey($ltr)) {
                        $seen[$ltr] = $true
                        $psSz = if ($stride -eq 12) { [BitConverter]::ToUInt16($buf, $off + 10) } else { [BitConverter]::ToUInt16($buf, $off + 14) }
                        $rDef = if ($psSz -eq 3564) { 27 } else { 24 }
                        $cDef = if ($psSz -eq 3564) { 132 } else { 80 }
                        $found += @{ name = $ltr; rows = $rDef; cols = $cDef; dll = $dllPath; backend = (Guess-EhllapiBackendLabel $dllPath) }
                    }
                }
            }
        }
    } catch {}
    # 2. ONLY if Func 10 returned 0 sessions, lightweight probe A..H (8 letters max, NEVER 26!)
    if ($found.Count -eq 0) {
        foreach ($code in 65..72) {
            $ltr = [string][char]$code
            if ($seen.ContainsKey($ltr)) { continue }
            $dm = Get-EhllapiSessionDims $t $ltr
            if ($dm.ok) {
                $seen[$ltr] = $true
                $found += @{ name = $ltr; rows = $dm.rows; cols = $dm.cols; dll = $dllPath; backend = (Guess-EhllapiBackendLabel $dllPath) }
            }
        }
    }
    return @($found)
}

function Find-EhllapiSessionAcrossDlls([string]$sessLetter) {
    $want = $sessLetter.Substring(0, 1).ToUpper()
    foreach ($dll in @(Find-EhllapiDllCandidates)) {
        $t = Get-EhllapiTypeForDll $dll
        if ($null -eq $t) { continue }
        # Direct Connect PS (Func 1) first — avoids redundant IPC round-trip on IBM ACS
        $ch = [byte][char]$want
        $sid = [byte[]]@($ch, 32, 32, 32)
        $f = [int]1; $ln = [int]1; $rc = [int]0
        $t::CallHllapi([ref]$f, $sid, [ref]$ln, [ref]$rc)
        if ($rc -eq 0 -or $rc -eq 4 -or $rc -eq 5) {
            $pSet = [System.Text.Encoding]::ASCII.GetBytes("NOEAB,NOATTRB,NOWAIT,SRCHALL")
            $f9 = [int]9; $l9 = [int]$pSet.Length; $r9 = [int]0
            $t::CallHllapi([ref]$f9, $pSet, [ref]$l9, [ref]$r9)
            $dm = Get-EhllapiSessionDims $t $want
            $dims = Probe-EhllapiDimsConnected $t $dm.rows $dm.cols
            return @{ ok = $true; type = $t; dll = $dll; rows = $dims.rows; cols = $dims.cols; backend = (Guess-EhllapiBackendLabel $dll) }
        }
    }
    return @{ ok = $false; err = $script:ehllLastErr }
}

function Disconnect-EhllapiPs($t) {
    if ($null -eq $t) { return }
    try {
        $fd = [int]2; $emp = New-Object byte[] 4; $ld = [int]0; $rcd = [int]0
        $t::CallHllapi([ref]$fd, $emp, [ref]$ld, [ref]$rcd)
    } catch {}
}

function Read-EhllapiLines($t, [int]$rows, [int]$cols) {
    $cells = $rows * $cols
    $pSet = [System.Text.Encoding]::ASCII.GetBytes("NOEAB,NOATTRB")
    $f = [int]9; $ln = [int]$pSet.Length; $rc = [int]0
    $t::CallHllapi([ref]$f, $pSet, [ref]$ln, [ref]$rc)
    $buf = New-Object byte[] ($cells + 32)
    $f = [int]8; $ln = [int]$cells; $rc = [int]1
    $t::CallHllapi([ref]$f, $buf, [ref]$ln, [ref]$rc)
    if ($rc -ne 0 -and $rc -ne 4 -and $rc -ne 5) {
        throw "EHLLAPI CopyPS gagal (rc=$rc)"
    }
    $enc = [System.Text.Encoding]::Default
    $arr = @()
    for ($r = 0; $r -lt $rows; $r++) {
        $rawStr = $enc.GetString($buf, $r * $cols, $cols).Replace([char]0, ' ')
        $arr += $rawStr
    }
    return $arr
}

function Read-EhllapiColorBytes($t, [int]$rows, [int]$cols, [string]$dllLabel) {
    $res = @{ eab_b64 = ""; attr_b64 = ""; diag = "" }
    $cells = $rows * $cols
    if ($cells -le 0 -or $null -eq $t) { return $res }
    try {
        $pSet = [System.Text.Encoding]::ASCII.GetBytes("EAB,NOATTRB")
        $f = [int]9; $ln = [int]$pSet.Length; $rc = [int]0
        $t::CallHllapi([ref]$f, $pSet, [ref]$ln, [ref]$rc)
        if ($rc -ne 0) {
            $pSet = [System.Text.Encoding]::ASCII.GetBytes("EAB")
            $f = [int]9; $ln = [int]$pSet.Length; $rc = [int]0
            $t::CallHllapi([ref]$f, $pSet, [ref]$ln, [ref]$rc)
        }
        $eabRc9 = $rc
        $buf = New-Object byte[] ($cells * 2 + 32)
        $f = [int]8; $ln = [int]($cells * 2); $rc = [int]1
        $t::CallHllapi([ref]$f, $buf, [ref]$ln, [ref]$rc)
        $eabRc8 = $rc
        if ($rc -eq 0 -or $rc -eq 4 -or $rc -eq 5) {
            $eabs = New-Object byte[] $cells
            for ($i = 0; $i -lt $cells; $i++) { $eabs[$i] = $buf[$i * 2 + 1] }
            $res.eab_b64 = [Convert]::ToBase64String($eabs)
        }

        $pAttr = [System.Text.Encoding]::ASCII.GetBytes("NOEAB,ATTRB")
        $f = [int]9; $ln = [int]$pAttr.Length; $rc = [int]0
        $t::CallHllapi([ref]$f, $pAttr, [ref]$ln, [ref]$rc)
        if ($rc -ne 0) {
            $pAttr = [System.Text.Encoding]::ASCII.GetBytes("ATTRB")
            $f = [int]9; $ln = [int]$pAttr.Length; $rc = [int]0
            $t::CallHllapi([ref]$f, $pAttr, [ref]$ln, [ref]$rc)
        }
        $buf2 = New-Object byte[] ($cells + 32)
        $f = [int]8; $ln = [int]$cells; $rc = [int]1
        $t::CallHllapi([ref]$f, $buf2, [ref]$ln, [ref]$rc)
        $attrRc8 = $rc
        if ($rc -eq 0 -or $rc -eq 4 -or $rc -eq 5) {
            $ab = New-Object byte[] $cells
            [Array]::Copy($buf2, 0, $ab, 0, $cells)
            $res.attr_b64 = [Convert]::ToBase64String($ab)
        }

        $pRst = [System.Text.Encoding]::ASCII.GetBytes("NOEAB,NOATTRB")
        $f = [int]9; $ln = [int]$pRst.Length; $rc = [int]0
        $t::CallHllapi([ref]$f, $pRst, [ref]$ln, [ref]$rc)
        $res.diag = "OK dll=$dllLabel rc9=$eabRc9 rc8=$eabRc8 attrRc8=$attrRc8"
    } catch {
        $res.diag = "CALL_ERR: $($_.Exception.Message)"
    }
    return $res
}

function Get-EhllapiFields($t, [int]$rows, [int]$cols, $lines, [bool]$includeProtected) {
    $cells = $rows * $cols
    $fields = @()
    $seen = @{}
    $idx = 0
    $pos = 1
    $codeStr = if ($includeProtected) { "N " } else { "NU" }
    $codeBytes = [System.Text.Encoding]::ASCII.GetBytes($codeStr)
    $thisBytes = [System.Text.Encoding]::ASCII.GetBytes("T ")
    $emp4 = New-Object byte[] 4

    # First check field AT position 1 itself if unprotected/any
    $firstBuf = [System.Text.Encoding]::ASCII.GetBytes("T ")
    $f31 = [int]31; $l31 = [int]2; $r31 = [int]1
    $t::CallHllapi([ref]$f31, $firstBuf, [ref]$l31, [ref]$r31)
    $startQueue = New-Object System.Collections.Generic.List[int]
    if ($r31 -eq 0 -and $l31 -ge 1 -and $l31 -le $cells) { [void]$startQueue.Add([int]$l31) }

    $guard = 0
    while ($pos -le $cells -and $guard -lt 600) {
        $guard++
        $cb = [byte[]]$codeBytes.Clone()
        $f = [int]31; $ln = [int]2; $rc = [int]$pos
        $t::CallHllapi([ref]$f, $cb, [ref]$ln, [ref]$rc)
        if ($rc -ne 0 -or $ln -lt 1 -or $ln -gt $cells) { break }
        if ($seen.ContainsKey($ln)) { break }
        $seen[$ln] = $true
        [void]$startQueue.Add([int]$ln)
        if ($ln -lt $pos) { break }
        $pos = $ln + 1
    }

    $seenOut = @{}
    foreach ($fPos in $startQueue) {
        if ($seenOut.ContainsKey($fPos)) { continue }
        $seenOut[$fPos] = $true
        $tb = [byte[]]$thisBytes.Clone()
        $fl = [int]32; $flen = [int]2; $frc = [int]$fPos
        $t::CallHllapi([ref]$fl, $tb, [ref]$flen, [ref]$frc)
        if ($frc -ne 0 -or $flen -lt 1) { continue }

        $fa = [int]14; $fattr = [int]0; $farc = [int]$fPos
        $t::CallHllapi([ref]$fa, $emp4, [ref]$fattr, [ref]$farc)
        $prot = (($fattr -band 0x20) -ne 0)
        if ((-not $includeProtected) -and $prot) { continue }
        $num = (($fattr -band 0x10) -ne 0)
        $hidden = (($fattr -band 0x0C) -eq 0x0C)
        $hi = (($fattr -band 0x0C) -eq 0x08)

        $sr = [int]([Math]::Floor(($fPos - 1) / $cols)) + 1
        $sc = [int](($fPos - 1) % $cols) + 1
        if ($sr -lt 1 -or $sr -gt $rows -or $sc -lt 1 -or $sc -gt $cols) { continue }

        if ($includeProtected) {
            $fields += @{ row = $sr; col = $sc; len = [int]$flen; prot = $prot; disp = (-not $hidden); hi = $hi; num = $num; attr = [int]$fattr }
        } else {
            $idx++
            $val = ""
            try {
                if ($lines -and $sr -le $lines.Count) {
                    $lnStr = [string]$lines[$sr - 1]
                    $take = [Math]::Min([int]$flen, [Math]::Max(0, $lnStr.Length - ($sc - 1)))
                    if ($take -gt 0) { $val = $lnStr.Substring($sc - 1, $take) }
                }
            } catch {}
            $ftype = if ($hidden) { "PASS" } elseif ($num) { "NUM" } else { "ALPHA" }
            $fields += @{ idx = $idx; row = $sr; col = $sc; len = [int]$flen; type = $ftype; hidden = $hidden; protected = $false; value = $val }
        }
    }
    return @($fields)
}

function Get-EhllapiCursor($t, [int]$cols) {
    $emp = New-Object byte[] 4
    $f = [int]7; $pos = [int]0; $rc = [int]0
    $t::CallHllapi([ref]$f, $emp, [ref]$pos, [ref]$rc)
    if ($rc -eq 0 -and $pos -ge 1) {
        return @{ row = ([int]([Math]::Floor(($pos - 1) / $cols)) + 1); col = ([int](($pos - 1) % $cols) + 1) }
    }
    return @{ row = 1; col = 1 }
}

function Set-EhllapiCursor($t, [int]$row, [int]$col, [int]$cols) {
    $pos = ([Math]::Max(1, $row) - 1) * $cols + [Math]::Max(1, $col)
    $emp = New-Object byte[] 4
    $f = [int]40; $ln = [int]0; $rc = [int]$pos
    $t::CallHllapi([ref]$f, $emp, [ref]$ln, [ref]$rc)
}

function Send-EhllapiRaw($t, [string]$ehllStr) {
    if (-not $ehllStr) { return 0 }
    $bytes = [System.Text.Encoding]::Default.GetBytes($ehllStr)
    $f = [int]3; $ln = [int]$bytes.Length; $rc = [int]0
    $t::CallHllapi([ref]$f, $bytes, [ref]$ln, [ref]$rc)
    return $rc
}

function Get-EhllapiOiaCode($t) {
    $pNw = [System.Text.Encoding]::ASCII.GetBytes("NOWAIT")
    $f9 = [int]9; $l9 = [int]$pNw.Length; $r9 = [int]0
    $t::CallHllapi([ref]$f9, $pNw, [ref]$l9, [ref]$r9)
    $emp = New-Object byte[] 4
    $f4 = [int]4; $l4 = [int]0; $r4 = [int]0
    $t::CallHllapi([ref]$f4, $emp, [ref]$l4, [ref]$r4)
    return $r4
}

function Wait-EhllapiOiaReady($t, [int]$timeoutMs, [int]$settleMs, [bool]$autoReset, [int]$maxRetry) {
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $tries = 0
    while ($true) {
        $code = Get-EhllapiOiaCode $t
        if ($code -eq 0) {
            if ($settleMs -gt 0) { Start-Sleep -Milliseconds $settleMs }
            return @{ ready = $true; code = 0; status = "READY" }
        }
        if ($code -eq 5 -and $autoReset -and $tries -lt $maxRetry) {
            $tries++
            [void](Send-EhllapiRaw $t "@R")
            Start-Sleep -Milliseconds 150
            continue
        }
        if ($sw.ElapsedMilliseconds -ge $timeoutMs) {
            return @{ ready = $false; code = $code; status = "INHIBITED_$code" }
        }
        Start-Sleep -Milliseconds 50
    }
}
"""

PS_PCOMM_WORKER = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"

$script:backend = "pcomm"
$script:sess = $null
$script:ps = $null
$script:oia = $null
""" + PS_EHLLAPI_COMMON + r"""
function Get-ScreenLines {
    if ($script:backend -eq "ehllapi") {
        return (Read-EhllapiLines $script:ehllActiveType $script:ehllRows $script:ehllCols)
    }
    $rows = [int]$script:ps.NumRows; $cols = [int]$script:ps.NumCols
    $arr = @()
    for ($r = 1; $r -le $rows; $r++) { $arr += ([string]$script:ps.GetText($r, 1, $cols)).Replace([char]0, ' ') }
    return $arr
}

function Read-PcommFieldObj($f, $psObj, [ref]$idxRef) {
    if ($null -eq $f) { return $null }
    $prot = $false
    try { $prot = [bool]$f.Protected } catch {
        try { $prot = [bool]($f.GetType().InvokeMember("Protected", [System.Reflection.BindingFlags]::GetProperty, $null, $f, $null)) } catch { $prot = $false }
    }
    if ($prot) { return $null }
    $sr = 0; $sc = 0; $ln = 0
    try {
        $sr = [int]$f.StartRow
        $sc = [int]$f.StartCol
        $ln = [int]$f.Length
    } catch { return $null }
    if ($sr -lt 1 -or $sc -lt 1 -or $ln -lt 1) { return $null }
    $idxRef.Value = $idxRef.Value + 1
    $disp = $true; $num = $false; $val = ""
    try { $disp = [bool]$f.Display } catch {}
    try { $num = [bool]$f.Numeric } catch {}
    try { $val = [string]$f.GetText() } catch {
        try { $val = [string]$psObj.GetText($sr, $sc, $ln) } catch { $val = "" }
    }
    if ($null -ne $val) { $val = $val.Replace([char]0, ' ') }
    $ftype = if (-not $disp) { "PASS" } elseif ($num) { "NUM" } else { "ALPHA" }
    return @{
        idx = $idxRef.Value; row = $sr; col = $sc; len = $ln;
        type = $ftype; hidden = (-not $disp); protected = $false; value = $val
    }
}

function Get-PcommUnprotectedFields($psObj, [int]$rows, [int]$cols) {
    $fields = @()
    $flCount = 0
    $methodUsed = "none"
    $lastErr = ""
    $idx = 0
    try {
        $fl = $psObj.autECLFieldList
        if ($null -eq $fl) {
            return @{ fields = @(); fl_count = 0; method = "null_fl"; err = "autECLFieldList null" }
        }
        $fl.Refresh()
        try { $flCount = [int]$fl.Count } catch { $flCount = 0 }

        # Method 1: DISPID 0 default property (same as VBScript autECLFieldList(i)) & Item GetProperty
        if ($flCount -gt 0) {
            for ($i = 1; $i -le $flCount; $i++) {
                $f = $null
                try {
                    $f = $fl.GetType().InvokeMember("", [System.Reflection.BindingFlags]::GetProperty, $null, $fl, @([int]$i))
                    $methodUsed = "dispid0"
                } catch {
                    try {
                        $f = $fl.GetType().InvokeMember("Item", [System.Reflection.BindingFlags]::GetProperty, $null, $fl, @([int]$i))
                        $methodUsed = "item_prop"
                    } catch {
                        try {
                            $f = $fl.Item.Invoke($i)
                            $methodUsed = "item_invoke"
                        } catch {
                            $lastErr = $_.Exception.Message
                            break
                        }
                    }
                }
                $item = Read-PcommFieldObj $f $psObj ([ref]$idx)
                if ($null -ne $item) { $fields += $item }
            }
        }

        # Method 2: COM IEnumVARIANT (foreach)
        if ($fields.Count -eq 0 -and $flCount -gt 0) {
            try {
                foreach ($f in $fl) {
                    $item = Read-PcommFieldObj $f $psObj ([ref]$idx)
                    if ($null -ne $item) { $fields += $item }
                }
                if ($fields.Count -gt 0) { $methodUsed = "foreach" }
            } catch {
                $lastErr = $_.Exception.Message
            }
        }

        # Method 3: FindFieldByRowCol sweep (true COM method, immune to indexed property issues)
        if ($fields.Count -eq 0) {
            try {
                $seen = @{}
                for ($r = 1; $r -le $rows; $r++) {
                    $c = 1
                    while ($c -le $cols) {
                        $f = $null
                        try { $f = $fl.FindFieldByRowCol($r, $c) } catch { $f = $null }
                        if ($null -ne $f) {
                            $sr = 0; $sc = 0; $ln = 0
                            try { $sr = [int]$f.StartRow; $sc = [int]$f.StartCol; $ln = [int]$f.Length } catch {}
                            if ($sr -ge 1 -and $sc -ge 1 -and $ln -ge 1) {
                                $k = "$sr,$sc"
                                if (-not $seen.ContainsKey($k)) {
                                    $seen[$k] = $true
                                    $item = Read-PcommFieldObj $f $psObj ([ref]$idx)
                                    if ($null -ne $item) { $fields += $item }
                                }
                                if ($sr -eq $r -and ($sc + $ln) -gt $c) {
                                    $c = $sc + $ln
                                    continue
                                }
                            }
                        }
                        $c++
                    }
                }
                if ($fields.Count -gt 0) { $methodUsed = "find_rc" }
            } catch {
                $lastErr = $_.Exception.Message
            }
        }
    } catch {
        $lastErr = $_.Exception.Message
    }
    return @{ fields = @($fields); fl_count = $flCount; method = $methodUsed; err = $lastErr }
}

function Get-FieldList($linesHint = $null) {
    if ($script:backend -eq "ehllapi") {
        $lns = if ($null -ne $linesHint) { $linesHint } else { Get-ScreenLines }
        return (Get-EhllapiFields $script:ehllActiveType $script:ehllRows $script:ehllCols $lns $false)
    }
    $rows = [int]$script:ps.NumRows; $cols = [int]$script:ps.NumCols
    $res = Get-PcommUnprotectedFields $script:ps $rows $cols
    return @($res.fields)
}

function Invoke-EhllapiColorRead([string]$sessLetter, [int]$rows, [int]$cols) {
    if ($script:backend -eq "ehllapi" -and $null -ne $script:ehllActiveType) {
        return (Read-EhllapiColorBytes $script:ehllActiveType $rows $cols $script:ehllActiveDll)
    }
    $res = @{ eab_b64 = ""; attr_b64 = ""; diag = "" }
    $dll = Find-EhllapiDllPath
    $t = Get-EhllapiTypeForDll $dll
    if ($null -eq $t) {
        $res.diag = "LOAD_FAIL: $($script:ehllLastErr)"
        return $res
    }
    $cells = $rows * $cols
    if ($cells -le 0 -or -not $sessLetter) { return $res }
    $ch = [byte][char]($sessLetter.Substring(0, 1).ToUpper())
    $sid = [byte[]]@($ch, 32, 32, 32)
    $f = [int]1; $ln = [int]1; $rc = [int]0
    try {
        $t::CallHllapi([ref]$f, $sid, [ref]$ln, [ref]$rc)
        if ($rc -ne 0 -and $rc -ne 4 -and $rc -ne 5) {
            $res.diag = "CONNECT_RC=$rc (dll=$dll)"
            return $res
        }
        try {
            $res = Read-EhllapiColorBytes $t $rows $cols $dll
        } finally {
            Disconnect-EhllapiPs $t
        }
    } catch {
        $res.diag = "CALL_ERR: $($_.Exception.Message)"
    }
    return $res
}

function Read-PcommAnyFieldObj($f) {
    if ($null -eq $f) { return $null }
    $sr = 0; $sc = 0; $ln = 0
    try {
        $sr = [int]$f.StartRow
        $sc = [int]$f.StartCol
        $ln = [int]$f.Length
    } catch { return $null }
    if ($sr -lt 1 -or $sc -lt 1 -or $ln -lt 1) { return $null }
    $prot = $true; $disp = $true; $hi = $false; $num = $false; $attr = -1
    try { $prot = [bool]$f.Protected } catch {}
    try { $disp = [bool]$f.Display } catch {}
    try { $hi = [bool]$f.HighIntensity } catch {}
    try { $num = [bool]$f.Numeric } catch {}
    try { $attr = [int]$f.AttributeRaw } catch {
        try { $attr = [int]$f.Attribute } catch { $attr = -1 }
    }
    return @{ row = $sr; col = $sc; len = $ln; prot = $prot; disp = $disp; hi = $hi; num = $num; attr = $attr }
}

function Get-PcommAllFields($psObj, [int]$rows, [int]$cols) {
    if ($script:backend -eq "ehllapi") {
        return (Get-EhllapiFields $script:ehllActiveType $rows $cols $null $true)
    }
    $fields = @()
    try {
        $fl = $psObj.autECLFieldList
        if ($null -eq $fl) { return @() }
        $fl.Refresh()
        $flCount = 0
        try { $flCount = [int]$fl.Count } catch { $flCount = 0 }
        if ($flCount -gt 0) {
            for ($i = 1; $i -le $flCount; $i++) {
                $f = $null
                try { $f = $fl.GetType().InvokeMember("", [System.Reflection.BindingFlags]::GetProperty, $null, $fl, @([int]$i)) } catch {
                    try { $f = $fl.GetType().InvokeMember("Item", [System.Reflection.BindingFlags]::GetProperty, $null, $fl, @([int]$i)) } catch {
                        try { $f = $fl.Item.Invoke($i) } catch { break }
                    }
                }
                $it = Read-PcommAnyFieldObj $f
                if ($null -ne $it) { $fields += $it }
            }
        }
        if ($fields.Count -eq 0 -and $flCount -gt 0) {
            try {
                foreach ($f in $fl) {
                    $it = Read-PcommAnyFieldObj $f
                    if ($null -ne $it) { $fields += $it }
                }
            } catch {}
        }
        if ($fields.Count -eq 0) {
            $seen = @{}
            for ($r = 1; $r -le $rows; $r++) {
                $c = 1
                while ($c -le $cols) {
                    $f = $null
                    try { $f = $fl.FindFieldByRowCol($r, $c) } catch { $f = $null }
                    if ($null -ne $f) {
                        $it = Read-PcommAnyFieldObj $f
                        if ($null -ne $it) {
                            $k = "$($it.row),$($it.col)"
                            if (-not $seen.ContainsKey($k)) {
                                $seen[$k] = $true
                                $fields += $it
                            }
                            if ($it.row -eq $r -and ($it.col + $it.len) -gt $c) {
                                $c = $it.col + $it.len
                                continue
                            }
                        }
                    }
                    $c++
                }
            }
        }
    } catch {}
    return @($fields)
}

function Wait-OiaReady([int]$timeoutMs, [int]$settleMs, [bool]$autoReset, [int]$maxRetry) {
    if ($script:backend -eq "ehllapi") {
        return (Wait-EhllapiOiaReady $script:ehllActiveType $timeoutMs $settleMs $autoReset $maxRetry)
    }
    $tries = 0
    while ($true) {
        $okApp = $true; $okInp = $true
        try { $okApp = [bool]$script:oia.WaitForAppAvailable($timeoutMs) } catch { $okApp = $true }
        try { $okInp = [bool]$script:oia.WaitForInputReady($timeoutMs) } catch { $okInp = $true }
        $inh = 0
        try { $inh = [int]$script:oia.InputInhibited } catch { $inh = 0 }
        if ($inh -ne 0 -and $autoReset -and $tries -lt $maxRetry) {
            $tries++
            $script:ps.SendKeys("[reset]")
            Start-Sleep -Milliseconds 150
            continue
        }
        if ($settleMs -gt 0) { Start-Sleep -Milliseconds $settleMs }
        return @{ready=($okApp -and $okInp -and $inh -eq 0); code=$inh; status=$(if ($inh -eq 0) {"READY"} else {"INHIBITED_$inh"})}
    }
}

function Send-ActiveKey([string]$pcommKey) {
    if ($script:backend -eq "ehllapi") {
        $eh = Convert-PcommKeyToEhllapi $pcommKey $true
        [void](Send-EhllapiRaw $script:ehllActiveType $eh)
    } else {
        $script:ps.SendKeys($pcommKey)
    }
}

function Send-PcommLiteralSegment([string]$seg) {
    if ($null -eq $seg -or $seg.Length -eq 0) { return }
    if ($seg.Contains("[")) {
        $cr0 = [int]$script:ps.CursorPosRow; $cc0 = [int]$script:ps.CursorPosCol
        $script:ps.SetText($seg, $cr0, $cc0)
        $nc = [Math]::Min([int]$script:ps.NumCols, $cc0 + $seg.Length)
        try { $script:ps.SetCursorPos($cr0, $nc) } catch {}
    } else {
        $script:ps.SendKeys($seg)
    }
}

function Send-ActiveText([string]$txt) {
    if ($null -eq $txt -or $txt.Length -eq 0) { return }
    $norm = $txt.Replace("`r`n", "`n").Replace("`r", "`n")
    $norm = [regex]::Replace($norm, '\{(?:NL|NEWLINE)\}', "`n", [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    if ($norm.Contains("\n")) {
        $sb = New-Object System.Text.StringBuilder
        $pos = 0
        $pathMatches = [regex]::Matches($norm, '(?:[A-Za-z]:\\|\\\\[^\\\s\r\n]+\\)[^\s\r\n"''<>|]*')
        foreach ($pm in $pathMatches) {
            if ($pm.Index -gt $pos) {
                [void]$sb.Append($norm.Substring($pos, $pm.Index - $pos).Replace("\n", "`n"))
            }
            $tok = $pm.Value
            $em = [regex]::Match($tok, '^(.*?\.[A-Za-z0-9]{1,6})(\\n.*)$')
            if ($em.Success) {
                [void]$sb.Append($em.Groups[1].Value)
                [void]$sb.Append($em.Groups[2].Value.Replace("\n", "`n"))
            } else {
                [void]$sb.Append($tok)
            }
            $pos = $pm.Index + $pm.Length
        }
        if ($pos -lt $norm.Length) {
            [void]$sb.Append($norm.Substring($pos).Replace("\n", "`n"))
        }
        $norm = $sb.ToString()
    }
    if ($norm.Contains("`n")) {
        $parts = $norm.Split([char]10)
        for ($li = 0; $li -lt $parts.Length; $li++) {
            $seg = $parts[$li]
            if ($seg.Length -gt 0) {
                if ($script:backend -eq "ehllapi") {
                    $eh = Convert-PcommKeyToEhllapi $seg $false
                    [void](Send-EhllapiRaw $script:ehllActiveType $eh)
                } else {
                    Send-PcommLiteralSegment $seg
                }
            }
            if ($li -lt ($parts.Length - 1)) {
                Send-ActiveKey "[newline]"
            }
        }
        return
    }
    if ($script:backend -eq "ehllapi") {
        $eh = Convert-PcommKeyToEhllapi $norm $false
        [void](Send-EhllapiRaw $script:ehllActiveType $eh)
    } else {
        Send-PcommLiteralSegment $norm
    }
}

function Set-ActiveCursor([int]$r, [int]$c) {
    if ($script:backend -eq "ehllapi") {
        Set-EhllapiCursor $script:ehllActiveType $r $c $script:ehllCols
    } else {
        $script:ps.SetCursorPos($r, $c)
    }
}

function Get-ActiveCursor {
    if ($script:backend -eq "ehllapi") {
        return (Get-EhllapiCursor $script:ehllActiveType $script:ehllCols)
    }
    $cr = 1; $cc = 1
    try { $cr = [int]$script:ps.CursorPosRow; $cc = [int]$script:ps.CursorPosCol } catch {}
    return @{ row = $cr; col = $cc }
}

function Get-ActiveDims {
    if ($script:backend -eq "ehllapi") {
        return @{ rows = $script:ehllRows; cols = $script:ehllCols }
    }
    return @{ rows = [int]$script:ps.NumRows; cols = [int]$script:ps.NumCols }
}

function Get-ActiveInhibited {
    if ($script:backend -eq "ehllapi") {
        return (Get-EhllapiOiaCode $script:ehllActiveType)
    }
    $inh = 0
    try { $inh = [int]$script:oia.InputInhibited } catch { $inh = 0 }
    return $inh
}

function Get-ActiveTextAt([int]$r, [int]$c, [int]$ln) {
    if ($script:backend -eq "ehllapi") {
        $lns = Get-ScreenLines
        if ($r -ge 1 -and $r -le $lns.Count) {
            $s = [string]$lns[$r - 1]
            $take = [Math]::Min($ln, [Math]::Max(0, $s.Length - ($c - 1)))
            if ($take -gt 0) { return $s.Substring($c - 1, $take) }
        }
        return ""
    }
    return ([string]$script:ps.GetText($r, $c, $ln)).Replace([char]0, ' ')
}

Write-Output (@{status="READY"} | ConvertTo-Json -Compress)

while ($true) {
    $raw = [Console]::In.ReadLine()
    if ($null -eq $raw) { break }
    $raw = $raw.Trim()
    if (-not $raw) { continue }
    try {
        $req = $raw | ConvertFrom-Json
        $cmd = [string]$req.cmd

        if ($cmd -eq "quit") {
            if ($script:backend -eq "ehllapi" -and $null -ne $script:ehllActiveType) {
                Disconnect-EhllapiPs $script:ehllActiveType
            }
            Write-Output (@{status="OK"} | ConvertTo-Json -Compress)
            break
        }
        elseif ($cmd -eq "list_sessions") {
            $seen = @{}
            $foundList = @()
            $pref = if ($req.emulator) { ([string]$req.emulator).Trim().ToLower() } else { "auto" }
            # 1. Scan PCOMM COM sessions ONLY if PCOMM is running (or forced) — avoids DCOM hang on ACS PCs!
            if (($pref -ne "acs") -and (($pref -eq "pcomm") -or (Test-PcommProcessRunning))) {
                try {
                    $cm = New-Object -ComObject PCOMM.autECLConnMgr
                    $cm.autECLConnList.Refresh()
                    foreach ($code in 65..90) {
                        $ltr = [string][char]$code
                        if ($null -ne $cm.autECLConnList.FindConnectionByName($ltr)) {
                            $seen[$ltr] = $true
                            $foundList += $ltr
                        }
                    }
                } catch {}
            }
            # 2. Scan IBM ACS / EHLLAPI sessions (stop after first working DLL to prevent duplicate pcshll32.dll conflict)
            if ($pref -ne "pcomm") {
                foreach ($dll in @(Find-EhllapiDllCandidates "acs")) {
                    $ehHits = List-EhllapiSessionsForDll $dll
                    foreach ($it in $ehHits) {
                        if (-not $seen.ContainsKey($it.name)) {
                            $seen[$it.name] = $true
                            $foundList += $it.name
                        }
                    }
                    if ($ehHits.Count -gt 0) { break }
                }
            }
            Write-Output (@{status="OK"; sessions=@($foundList | Sort-Object)} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "connect") {
            $nm = ([string]$req.session).Trim().ToUpper()
            $pref = if ($req.emulator) { ([string]$req.emulator).Trim().ToLower() } else { "auto" }
            if ($script:backend -eq "ehllapi" -and $null -ne $script:ehllActiveType) {
                Disconnect-EhllapiPs $script:ehllActiveType
                $script:ehllActiveType = $null
            }
            $connectedOk = $false
            $lastErr = ""
            $rows = 24; $cols = 80; $usedBackend = "PCOMM"

            # Path A: Try PCOMM COM first ONLY if PCOMM is running (or forced to pcomm)
            if (($pref -ne "acs") -and (($pref -eq "pcomm") -or (Test-PcommProcessRunning))) {
                for ($att = 1; $att -le 2; $att++) {
                    try {
                        $cm = New-Object -ComObject PCOMM.autECLConnMgr
                        $cm.autECLConnList.Refresh()
                        if ($null -eq $cm.autECLConnList.FindConnectionByName($nm)) {
                            $lastErr = "Sesi PCOMM '$nm' tidak ditemukan."
                            break
                        }
                        $script:sess = New-Object -ComObject PCOMM.autECLSession
                        $script:sess.SetConnectionByName($nm)
                        $script:ps = $script:sess.autECLPS
                        $script:oia = $script:sess.autECLOIA
                        $script:backend = "pcomm"
                        $rows = [int]$script:ps.NumRows; $cols = [int]$script:ps.NumCols
                        try {
                            $inhInit = [int]$script:oia.InputInhibited
                            if ($inhInit -ne 0) { $script:ps.SendKeys("[reset]"); Start-Sleep -Milliseconds 120 }
                        } catch {}
                        $usedBackend = "PCOMM"
                        $connectedOk = $true
                        break
                    } catch {
                        $lastErr = $_.Exception.Message
                        if ($lastErr -match "80040154|Class not registered|Retrieving the COM class factory|Cannot create ActiveX|ProgID") { break }
                        if ($att -lt 2) { Start-Sleep -Milliseconds 150 }
                    }
                }
            }

            # Path B: Auto-fallback to IBM i ACS / EHLLAPI Bridge (or direct when emulator=acs)
            if ((-not $connectedOk) -and ($pref -ne "pcomm")) {
                for ($att = 1; $att -le 2; $att++) {
                    $ef = Find-EhllapiSessionAcrossDlls $nm
                    if ($ef.ok) {
                        $script:backend = "ehllapi"
                        $script:ehllActiveType = $ef.type
                        $script:ehllActiveDll = $ef.dll
                        $script:ehllActiveBackend = $ef.backend
                        $script:ehllRows = $ef.rows
                        $script:ehllCols = $ef.cols
                        $script:ehllSess = $nm
                        $rows = $ef.rows; $cols = $ef.cols
                        $usedBackend = $ef.backend
                        try {
                            $inhInit = Get-EhllapiOiaCode $script:ehllActiveType
                            if ($inhInit -eq 5) { [void](Send-EhllapiRaw $script:ehllActiveType "@R"); Start-Sleep -Milliseconds 120 }
                        } catch {}
                        $connectedOk = $true
                        break
                    } else {
                        if ($ef.err) { $lastErr = "EHLLAPI/ACS: $($ef.err)" }
                        if ($att -lt 2) { Start-Sleep -Milliseconds 250 }
                    }
                }
            }

            if (-not $connectedOk) {
                $acsHint = ""
                if (Test-AcsProcessRunning) {
                    $cands = @(Find-EhllapiDllCandidates)
                    if ($cands.Count -eq 0) {
                        $acsHint = " (IBM ACS terdeteksi aktif, tetapi EHLLAPI Bridge pcshll32.dll belum terpasang. Pasang acshllapi.exe & aktifkan Auto-start HLLAPI di ACS.)"
                    } else {
                        $acsHint = " (Pastikan sesi '$nm' terbuka di IBM ACS dan 'Auto-start HLLAPI' aktif di Communication -> Configure -> Preferences -> Start Options.)"
                    }
                }
                throw "Sesi 5250 '$nm' tidak ditemukan di PCOMM maupun IBM ACS.$acsHint Detail: $lastErr"
            }
            Write-Output (@{status="OK"; rows=$rows; cols=$cols; backend=$usedBackend; dll=$script:ehllActiveDll} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "screen") {
            $lines = $null; $lastErr = $null
            for ($att = 1; $att -le 3; $att++) {
                try { $lines = Get-ScreenLines; $lastErr = $null; break } catch { $lastErr = $_.Exception; Start-Sleep -Milliseconds 250 }
            }
            if ($null -ne $lastErr) { throw $lastErr }
            Write-Output (@{status="OK"; lines=$lines} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "screen_fields") {
            $lines = $null; $fields = @(); $lastErr = $null
            for ($att = 1; $att -le 3; $att++) {
                try { $lines = Get-ScreenLines; $fields = Get-FieldList $lines; $lastErr = $null; break } catch { $lastErr = $_.Exception; Start-Sleep -Milliseconds 250 }
            }
            if ($null -ne $lastErr) { throw $lastErr }
            Write-Output (@{status="OK"; lines=$lines; fields=@($fields)} | ConvertTo-Json -Compress -Depth 4)
        }
        elseif ($cmd -eq "screen_color") {
            $sn = [string]$req.session
            $rows = 24; $cols = 80; $lines = @(); $allFields = @(); $curR = 0; $curC = 0; $hllRes = @{ eab_b64=""; attr_b64=""; diag="" }
            $lastErr = $null
            for ($att = 1; $att -le 3; $att++) {
                try {
                    $dm = Get-ActiveDims; $rows = $dm.rows; $cols = $dm.cols
                    $lines = Get-ScreenLines
                    $allFields = Get-PcommAllFields $script:ps $rows $cols
                    $cp = Get-ActiveCursor; $curR = $cp.row; $curC = $cp.col
                    $hllRes = Invoke-EhllapiColorRead $sn $rows $cols
                    $lastErr = $null
                    break
                } catch {
                    $lastErr = $_.Exception
                    try { Send-ActiveKey "[reset]" } catch {}
                    Start-Sleep -Milliseconds 300
                }
            }
            if ($null -ne $lastErr) { throw $lastErr }
            Write-Output (@{
                status = "OK"
                rows = $rows
                cols = $cols
                lines = $lines
                all_fields = @($allFields)
                cursor_row = $curR
                cursor_col = $curC
                eab_b64 = [string]$hllRes.eab_b64
                attr_b64 = [string]$hllRes.attr_b64
                eab_diag = [string]$hllRes.diag
            } | ConvertTo-Json -Compress -Depth 4)
        }
        elseif ($cmd -eq "set_cursor") {
            Set-ActiveCursor ([int]$req.row) ([int]$req.col)
            Write-Output (@{status="OK"} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "read") {
            $txt = Get-ActiveTextAt ([int]$req.row) ([int]$req.col) ([int]$req.len)
            Write-Output (@{status="OK"; value=$txt.Trim()} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "wait_ready") {
            $o = Wait-OiaReady ([int]$req.timeout) ([int]$req.settle) ([bool]$req.auto_reset) ([int]$req.max_retry)
            Write-Output (@{status="OK"; oia=$o} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "press") {
            Send-ActiveKey ([string]$req.pcomm_key)
            $o = if ([bool]$req.auto_wait) { Wait-OiaReady ([int]$req.timeout) ([int]$req.settle) ([bool]$req.auto_reset) ([int]$req.max_retry) } else { @{ready=$true; code=0; status="READY"} }
            if ($script:backend -eq "ehllapi") {
                $dm = Get-ActiveDims
                $l24 = (Get-ActiveTextAt $dm.rows 1 $dm.cols).Trim()
            } else {
                $l24 = ([string]$script:ps.GetText([int]$script:ps.NumRows, 1, [int]$script:ps.NumCols)).Replace([char]0, ' ').Trim()
            }
            Write-Output (@{status="OK"; oia=$o; line24=$l24} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "type") {
            Send-ActiveText ([string]$req.value)
            Write-Output (@{status="OK"} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "type_at") {
            Set-ActiveCursor ([int]$req.row) ([int]$req.col)
            Send-ActiveText ([string]$req.value)
            Write-Output (@{status="OK"} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "fill_at") {
            $sr = [int]$req.row; $sc = [int]$req.col
            $flen = 0
            try { $flen = [int]$req.field_len } catch { $flen = 0 }
            $doErase = if ($null -ne $req.erase) { [bool]$req.erase } else { $true }
            $inh0 = Get-ActiveInhibited
            if ($inh0 -ne 0) { Send-ActiveKey "[reset]"; Start-Sleep -Milliseconds 80 }
            Set-ActiveCursor $sr $sc
            if ($script:backend -eq "ehllapi") {
                if ($doErase) { Send-ActiveKey "[eraseeof]" }
            } else {
                if ($doErase) { $script:ps.SendKeys("[eraseeof]") }
            }
            if ([string]$req.value -ne "") { Send-ActiveText ([string]$req.value) }
            if ($doErase -and [bool]$req.field_exit) {
                $stillIn = $true
                if ($flen -gt 0) {
                    try {
                        $cp = Get-ActiveCursor
                        $stillIn = ($cp.row -eq $sr -and $cp.col -ge $sc -and $cp.col -lt ($sc + $flen))
                    } catch { $stillIn = $true }
                }
                if ($stillIn) { Send-ActiveKey "[fldext]" }
            }
            $inh1 = Get-ActiveInhibited
            if ($inh1 -ne 0) { Send-ActiveKey "[reset]"; Start-Sleep -Milliseconds 80 }
            Write-Output (@{status="OK"} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "fill" -or $cmd -eq "focus") {
            $lbl = ([string]$req.label).Replace([char]0, ' ')
            $lblToks = @($lbl.Trim() -split '\s+' | Where-Object { $_ -ne "" })
            $flexPat = if ($lblToks.Count -ge 2) { ($lblToks | ForEach-Object { [regex]::Escape($_) }) -join '[ \t]+' } else { "" }
            $dm = Get-ActiveDims; $rows = $dm.rows; $cols = $dm.cols
            $allLns = Get-ScreenLines
            $found = $false
            for ($r = 1; $r -le $rows; $r++) {
                $ln = ([string]$allLns[$r - 1]).Replace([char]0, ' ')
                $mPos = $ln.IndexOf($lbl, [System.StringComparison]::OrdinalIgnoreCase)
                $mLen = $lbl.Length
                if ($mPos -lt 0 -and $flexPat -ne "") {
                    $rm = [regex]::Match($ln, $flexPat, [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
                    if ($rm.Success) { $mPos = $rm.Index; $mLen = $rm.Length }
                }
                if ($mPos -ge 0) {
                    # Taruh kursor di ujung akhir teks cocok (aman untuk label maupun blok 2 field input -> [tab] lanjut ke field ke-3)
                    $endCol = [Math]::Min($cols, $mPos + [Math]::Max(1, $mLen))
                    Set-ActiveCursor $r $endCol
                    Send-ActiveKey "[tab]"
                    $cp = Get-ActiveCursor; $cr = $cp.row; $cc = $cp.col
                    if ($cr -ne $r -or $cc -le $endCol) {
                        # Guard ketat 1 baris: [tab] melompat ke baris lain atau wrap ke kiri -> batalkan!
                        $found = $false; break
                    }
                    if ($cmd -eq "fill") {
                        $doErase = if ($null -ne $req.erase) { [bool]$req.erase } else { $true }
                        if ($script:backend -eq "ehllapi") {
                            if ($doErase) { Send-ActiveKey "[eraseeof]" }
                        } else {
                            if ($doErase) { $script:ps.SendKeys("[eraseeof]") }
                        }
                        if ([string]$req.value -ne "") { Send-ActiveText ([string]$req.value) }
                        if ($doErase -and [bool]$req.field_exit) {
                            $cpAfter = Get-ActiveCursor
                            $sameRowAfter = ($cpAfter.row -eq $cr)
                            if ($sameRowAfter) { Send-ActiveKey "[fldext]" }
                        }
                        $inh1 = Get-ActiveInhibited
                        if ($inh1 -ne 0) { Send-ActiveKey "[reset]"; Start-Sleep -Milliseconds 80 }
                    }
                    $found = $true; break
                }
            }
            Write-Output (@{status="OK"; found=$found} | ConvertTo-Json -Compress)
        }
        elseif ($cmd -eq "term_interact") {
            $sn = [string]$req.session
            $doWait = [bool]$req.wait_ready
            $wantColor = [bool]$req.want_color
            $fastSnap = [bool]$req.fast_snap
            $tmo = if ($req.timeout) { [int]$req.timeout } else { 8000 }
            $settle = if ($null -ne $req.settle) { [int]$req.settle } else { 100 }
            if ($req.set_cursor) {
                Set-ActiveCursor ([int]$req.row) ([int]$req.col)
            }
            if ($req.pcomm_key) {
                Send-ActiveKey ([string]$req.pcomm_key)
                if ($doWait) {
                    $oiaRes = Wait-OiaReady $tmo $settle $true 2
                } else {
                    if (-not $fastSnap) { Start-Sleep -Milliseconds 35 }
                    $inhNow = Get-ActiveInhibited
                    $oiaRes = @{ ready = ($inhNow -eq 0); code = $inhNow; status = $(if ($inhNow -eq 0) { "READY" } else { "INHIBITED_$inhNow" }) }
                }
            } elseif ($req.text) {
                $inh0 = Get-ActiveInhibited
                if ($inh0 -ne 0) { Send-ActiveKey "[reset]"; Start-Sleep -Milliseconds 40 }
                $txtIn = [string]$req.text
                if ($script:backend -eq "pcomm" -and $txtIn.Contains("[")) {
                    $cr0 = [int]$script:ps.CursorPosRow; $cc0 = [int]$script:ps.CursorPosCol
                    $script:ps.SetText($txtIn, $cr0, $cc0)
                    $nc = [Math]::Min([int]$script:ps.NumCols, $cc0 + $txtIn.Length)
                    try { $script:ps.SetCursorPos($cr0, $nc) } catch {}
                } else {
                    Send-ActiveText $txtIn
                }
                if (-not $fastSnap) { Start-Sleep -Milliseconds 25 }
                $inhNow = Get-ActiveInhibited
                $oiaRes = @{ ready = ($inhNow -eq 0); code = $inhNow; status = $(if ($inhNow -eq 0) { "READY" } else { "INHIBITED_$inhNow" }) }
            } else {
                $inhNow = Get-ActiveInhibited
                $oiaRes = @{ ready = ($inhNow -eq 0); code = $inhNow; status = $(if ($inhNow -eq 0) { "READY" } else { "INHIBITED_$inhNow" }) }
            }

            $dm = Get-ActiveDims; $rows = $dm.rows; $cols = $dm.cols
            $lines = Get-ScreenLines
            $cp = Get-ActiveCursor; $curR = $cp.row; $curC = $cp.col
            $outObj = @{
                status = "OK"
                fast = $fastSnap
                rows = $rows
                cols = $cols
                lines = $lines
                cursor_row = $curR
                cursor_col = $curC
                oia = $oiaRes
                backend = $(if ($script:backend -eq "ehllapi") { $script:ehllActiveBackend } else { "PCOMM" })
            }
            if (-not $fastSnap) {
                $fields = Get-FieldList $lines
                $outObj["fields"] = @($fields)
                if ($wantColor) {
                    $allF = Get-PcommAllFields $script:ps $rows $cols
                    $hllR = Invoke-EhllapiColorRead $sn $rows $cols
                    $outObj["all_fields"] = @($allF)
                    $outObj["eab_b64"] = [string]$hllR.eab_b64
                    $outObj["attr_b64"] = [string]$hllR.attr_b64
                }
            }
            Write-Output ($outObj | ConvertTo-Json -Compress -Depth 4)
        }
        elseif ($cmd -eq "close_session") {
            if ($script:backend -eq "ehllapi") {
                Disconnect-EhllapiPs $script:ehllActiveType
                $script:ehllActiveType = $null
            } else {
                try { $script:sess.StopCommunication() } catch {}
            }
            Write-Output (@{status="OK"} | ConvertTo-Json -Compress)
        }
        else {
            throw "Perintah worker tidak dikenal: $cmd"
        }
    } catch {
        Write-Output (@{status="ERROR"; msg=$_.Exception.Message} | ConvertTo-Json -Compress)
    }
}
"""


def find_pcsws_exe():
    """Mencari path eksekusi IBM Personal Communications (pcsws.exe) untuk fallback auto-launch."""
    candidates = [
        r"C:\Program Files (x86)\IBM\Personal Communications\pcsws.exe",
        r"C:\Program Files\IBM\Personal Communications\pcsws.exe",
        r"C:\Program Files (x86)\IBM\Client Access\Emulator\pcsws.exe",
        r"C:\Program Files\IBM\Client Access\Emulator\pcsws.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    try:
        import winreg
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for sub in (
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\pcsws.exe",
                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\pcsws.exe",
            ):
                try:
                    with winreg.OpenKey(root, sub) as k:
                        val, _ = winreg.QueryValueEx(k, None)
                        p = str(val or "").strip().strip('"')
                        if p and os.path.isfile(p):
                            return p
                except OSError:
                    continue
    except Exception:
        pass
    return ""


EHLLAPI_KEY_MAP = {
    "[enter]": "@E",
    "[tab]": "@T",
    "[backtab]": "@B",
    "[eraseeof]": "@F",
    "[fldext]": "@A@E",
    "[fieldexit]": "@A@E",
    "[field+]": "@A@+",
    "[field-]": "@A@-",
    "[reset]": "@R",
    "[clear]": "@C",
    "[home]": "@0",
    "[end]": "@q",
    "[delete]": "@D",
    "[backspace]": "@<",
    "[insert]": "@I",
    "[newline]": "@N",
    "[up]": "@U",
    "[down]": "@V",
    "[left]": "@L",
    "[right]": "@Z",
    "[pageup]": "@u",
    "[pgup]": "@u",
    "[pagedown]": "@v",
    "[pagedn]": "@v",
    "[pgdn]": "@v",
    "[roll down]": "@u",
    "[roll up]": "@v",
    "[attn]": "@A@Q",
    "[sysreq]": "@A@H",
    "[help]": "@H",
    "[dup]": "@S@x",
    "[print]": "@P",
    "[pf1]": "@1", "[pf2]": "@2", "[pf3]": "@3", "[pf4]": "@4",
    "[pf5]": "@5", "[pf6]": "@6", "[pf7]": "@7", "[pf8]": "@8",
    "[pf9]": "@9", "[pf10]": "@a", "[pf11]": "@b", "[pf12]": "@c",
    "[pf13]": "@d", "[pf14]": "@e", "[pf15]": "@f", "[pf16]": "@g",
    "[pf17]": "@h", "[pf18]": "@i", "[pf19]": "@j", "[pf20]": "@k",
    "[pf21]": "@l", "[pf22]": "@m", "[pf23]": "@n", "[pf24]": "@o",
}


def pcomm_key_to_ehllapi(raw_str, is_key_token=False):
    """Konversi kunci PCOMM ([enter], [pf1]..[pf24], [fldext], [eraseeof], atau nama tombol ENTER/F3/PAGEDOWN) atau teks biasa ke format IBM EHLLAPI."""
    s = "" if raw_str is None else str(raw_str)
    if not is_key_token:
        return s.replace("@", "@@")
    trimmed = s.strip()
    low = trimmed.lower()
    if low in EHLLAPI_KEY_MAP:
        return EHLLAPI_KEY_MAP[low]
    up = trimmed.upper()
    if up in PCOMM_KEY_MAP:
        mapped = PCOMM_KEY_MAP[up].lower()
        if mapped in EHLLAPI_KEY_MAP:
            return EHLLAPI_KEY_MAP[mapped]
        return PCOMM_KEY_MAP[up].replace("@", "@@")
    bracketed = f"[{low}]"
    if bracketed in EHLLAPI_KEY_MAP:
        return EHLLAPI_KEY_MAP[bracketed]
    return s.replace("@", "@@")


def find_acs_exe():
    """Mencari path eksekusi IBM i Access Client Solutions (acslaunch_win-32.exe / acslaunch_win-64.exe)."""
    user_prof = os.environ.get("USERPROFILE", "")
    bases = [
        os.path.join(user_prof, "IBM", "ClientSolutions") if user_prof else "",
        r"C:\Users\Public\IBM\ClientSolutions",
        r"C:\Program Files (x86)\IBM\ClientSolutions",
        r"C:\Program Files\IBM\ClientSolutions",
        r"C:\IBM\ClientSolutions",
        r"C:\IBM\ACS",
    ]
    sub_exes = [
        os.path.join("Start_Programs", "Windows_i386-32", "acslaunch_win-32.exe"),
        os.path.join("Start_Programs", "Windows_x86-64", "acslaunch_win-64.exe"),
        "acslaunch_win-32.exe",
        "acslaunch_win-64.exe",
    ]
    for b in bases:
        if not b:
            continue
        for sub in sub_exes:
            cand = os.path.join(b, sub)
            if os.path.isfile(cand):
                return cand
    return ""


def launch_emulator_profile(profile_path, emulator_pref="auto"):
    """Meluncurkan file profil emulator PCOMM (.ws) maupun IBM i ACS (.hod) secara otomatis."""
    full_p = str(profile_path or "").strip()
    if not full_p or not os.path.isfile(full_p):
        raise FileNotFoundError(f"File profil emulator (.ws / .hod) tidak ditemukan: '{profile_path}'.")
    ext = os.path.splitext(full_p)[1].lower()
    pref = str(emulator_pref or "auto").strip().lower()

    # Jika pengguna memaksa ACS atau file .hod -> prioritaskan launcher ACS atau asosiasi Windows
    if pref == "acs" or ext == ".hod":
        acs = find_acs_exe()
        if acs:
            subprocess.Popen([acs, "/plugin=5250", full_p])
            return f"ACS ({os.path.basename(acs)})"
        try:
            os.startfile(full_p)
            return "OS_ASSOC"
        except Exception as e:
            raise RuntimeError(f"Gagal meluncurkan profil ACS ({e}) dan acslaunch_win tidak ditemukan.")

    if pref == "pcomm":
        pcsws = find_pcsws_exe()
        if pcsws:
            subprocess.Popen([pcsws, full_p])
            return f"PCOMM ({os.path.basename(pcsws)})"

    # Mode auto untuk .ws: coba asosiasi Windows dulu, lalu pcsws.exe, lalu ACS launcher
    try:
        os.startfile(full_p)
        return "OS_ASSOC"
    except Exception as e:
        pcsws = find_pcsws_exe()
        if pcsws:
            subprocess.Popen([pcsws, full_p])
            return f"PCOMM ({os.path.basename(pcsws)})"
        acs = find_acs_exe()
        if acs:
            subprocess.Popen([acs, "/plugin=5250", full_p])
            return f"ACS ({os.path.basename(acs)})"
        raise RuntimeError(f"Gagal meluncurkan profil emulator ({e}) — pcsws.exe maupun acslaunch tidak ditemukan.")


_PS_GZ_BOOTSTRAP = (
    "$b='';$i=0;"
    "while($null -ne ($v=[Environment]::GetEnvironmentVariable('_RPA_PS_GZ_'+$i))){"
    "$b+=$v;[Environment]::SetEnvironmentVariable('_RPA_PS_GZ_'+$i,$null);$i++};"
    "$bytes=[Convert]::FromBase64String($b);"
    "$ms=New-Object System.IO.MemoryStream(,$bytes);"
    "$gz=New-Object System.IO.Compression.GZipStream($ms,[System.IO.Compression.CompressionMode]::Decompress);"
    "$sr=New-Object System.IO.StreamReader($gz,[System.Text.Encoding]::UTF8);"
    "$code=$sr.ReadToEnd();$sr.Dispose();$gz.Dispose();$ms.Dispose();"
    ".([scriptblock]::Create($code))"
)
_PS_GZ_BOOTSTRAP_ENC = base64.b64encode(_PS_GZ_BOOTSTRAP.encode("utf-16le")).decode("ascii")


def build_ps_launch_args(script_text, ps_exe=None, extra_args=None, chunk_size=16000):
    """
    Menyiapkan argumen & environment untuk meluncurkan skrip PowerShell besar secara aman di Windows:
    - Mengompres skrip (GZip + Base64) ke environment variable `_RPA_PS_GZ_0..N` lalu mengeksekusi
      bootstrap singkat lewat `-EncodedCommand` (~1.4 KB), sehingga TIDAK PERNAH terkena batas
      32.767 karakter Windows CreateProcessW (`[WinError 206] The filename or extension is too long`).
    - 100% in-memory tanpa menulis file `.ps1` (aman dari AppLocker & ExecutionPolicy kantor).
    """
    exe = ps_exe or PS_WIN_PATH
    extra = list(extra_args or [])
    gz_b64 = base64.b64encode(gzip.compress(str(script_text or "").encode("utf-8"), compresslevel=9)).decode("ascii")
    env = os.environ.copy()
    # Bersihkan sisa key lama bila ada
    for k in list(env.keys()):
        if k.startswith("_RPA_PS_GZ_"):
            del env[k]
    csize = max(1024, min(28000, int(chunk_size or 16000)))
    for idx, pos in enumerate(range(0, len(gz_b64), csize)):
        env[f"_RPA_PS_GZ_{idx}"] = gz_b64[pos : pos + csize]
    cmd = [exe, "-NoProfile", *extra, "-EncodedCommand", _PS_GZ_BOOTSTRAP_ENC]
    return cmd, env


class PcommBridge:
    def __init__(self, headers, logger):
        self.headers = headers
        self.logger = logger
        self.requested_session = str(headers.get("session", "A")).strip().upper() or "A"
        self.session_name = self.requested_session
        self.emulator_pref = str(headers.get("emulator", "auto") or "auto").strip().lower()
        self.backend = ""
        self.auto_wait = str(headers.get("auto_wait_ready", "yes")).lower() == "yes"
        self.auto_reset = str(headers.get("auto_reset_inhibit", "yes")).lower() == "yes"
        self.default_timeout = max(500, int(headers.get("default_timeout") or 15000))
        self.settle_ms = max(0, int(headers.get("settle_ms") or 200))
        self.max_retry = max(0, int(headers.get("max_reset_retry") or 3))
        self.proc = None
        self.connected = False
        self._launched_by_me = False

    def list_sessions(self):
        r = self._call({"cmd": "list_sessions", "emulator": self.emulator_pref})
        if r.get("status") != "OK":
            return []
        raw = r.get("sessions") or []
        if isinstance(raw, str):
            raw = [raw]
        return [str(x).strip().upper() for x in raw if str(x).strip()]

    def start(self):
        ps_cmd, ps_env = build_ps_launch_args(PS_PCOMM_WORKER, ps_exe=PS_WIN_PATH)
        self.proc = subprocess.Popen(
            ps_cmd, env=ps_env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1, creationflags=NO_WINDOW_FLAG,
        )
        ready_line = self.proc.stdout.readline().strip()
        if not ready_line:
            err = self.proc.stderr.read().strip()
            raise RuntimeError(f"Gagal memulai 5250 worker (PCOMM/ACS): {err or 'tidak ada respon'}")

        is_auto_sess = (self.requested_session == "AUTO")
        is_auto_launch = str(self.headers.get("auto_launch", "no")).lower() == "yes"
        if is_auto_sess or is_auto_launch:
            self._auto_launch_ws(force_new=is_auto_sess)

        res = self._call({"cmd": "connect", "session": self.session_name, "emulator": self.emulator_pref})
        if res.get("status") != "OK":
            raise RuntimeError(res.get("msg", f"Gagal terhubung ke sesi 5250 {self.session_name}"))
        self.connected = True
        self.backend = str(res.get("backend") or "PCOMM").upper()
        self.logger.write(f"Sesi 5250 terikat ke: {self.session_name} [{self.backend}]", "SESSION_BOUND")
        self.logger.write(f"Terhubung ke {self.backend} Sesi {self.session_name} ({res.get('rows')}x{res.get('cols')}).", "OIA READY")

    def _auto_launch_ws(self, force_new=False):
        ws_path = resolve_local_path(self.headers.get("ws_profile", ""))
        if not ws_path or not os.path.isfile(ws_path):
            if force_new:
                raise RuntimeError(f"Mode Session AUTO memerlukan file profil .ws / .hod (ws_profile) yang valid: '{self.headers.get('ws_profile', '')}'.")
            return

        if not force_new:
            res = self._call({"cmd": "connect", "session": self.session_name, "emulator": self.emulator_pref})
            if res.get("status") == "OK":
                return

        before_sessions = set(self.list_sessions())
        self.logger.write(f"Meluncurkan profil emulator 5250: {to_display_path(ws_path)} (sesi awal: {sorted(before_sessions) or 'kosong'})", "INFO")
        launched_via = launch_emulator_profile(ws_path, emulator_pref=self.emulator_pref)
        self.logger.write(f"Profil diluncurkan via {launched_via}. Menunggu sesi baru aktif...", "INFO")

        tmo = max(8, int(self.headers.get("launch_timeout") or 20))
        t_start = time.time()
        deadline = t_start + tmo
        fallback_tried = False

        while time.time() < deadline:
            time.sleep(0.8)
            now_sessions = set(self.list_sessions())
            diff = sorted(now_sessions - before_sessions)
            if diff:
                picked = self.requested_session if (not force_new and self.requested_session in diff) else diff[0]
                self.session_name = picked
                self._launched_by_me = True
                self.logger.write(f"Auto-detect sesi emulator baru berhasil -> Sesi {picked}.", "INFO")
                # Tunggu sebentar agar layar & API PCOMM/ACS benar-benar stabil
                time.sleep(0.6)
                if self._call({"cmd": "connect", "session": picked, "emulator": self.emulator_pref}).get("status") == "OK":
                    return
            elif (not force_new) and (self.requested_session in now_sessions):
                if self._call({"cmd": "connect", "session": self.requested_session, "emulator": self.emulator_pref}).get("status") == "OK":
                    return

            # Fallback otomatis setelah 5 detik jika asosiasi file belum membuka emulator yang sesuai
            if (not fallback_tried) and (time.time() - t_start >= 5.0):
                fallback_tried = True
                ext = os.path.splitext(ws_path)[1].lower()
                fb_exe = find_acs_exe() if (ext == ".hod" or self.emulator_pref == "acs") else (find_pcsws_exe() or find_acs_exe())
                if fb_exe:
                    self.logger.write(f"Belum ada sesi baru dalam 5s -> fallback langsung via {fb_exe}...", "WARN")
                    try:
                        cmd_fb = [fb_exe, "/plugin=5250", ws_path] if "acslaunch" in os.path.basename(fb_exe).lower() else [fb_exe, ws_path]
                        subprocess.Popen(cmd_fb)
                    except Exception:
                        pass

        if force_new:
            raise RuntimeError(f"Timeout ({tmo}s) menunggu sesi 5250 baru setelah membuka '{to_display_path(ws_path)}'.")

    def _call(self, payload):
        if not self.proc or self.proc.poll() is not None:
            raise RuntimeError("PCOMM worker terputus.")
        self.proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline().strip()
        if not line:
            raise RuntimeError("PCOMM worker tidak merespon.")
        return json.loads(line)

    def get_screen(self):
        r = self._call({"cmd": "screen"})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal membaca layar."))
        return normalize_5250_lines(r.get("lines") or [])

    def read(self, row, col, length):
        r = self._call({"cmd": "read", "row": int(row), "col": int(col), "len": int(length)})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal membaca teks."))
        return r.get("value", "")

    def wait_ready(self, timeout_ms=None):
        r = self._call({
            "cmd": "wait_ready",
            "timeout": int(timeout_ms or self.default_timeout),
            "settle": self.settle_ms,
            "auto_reset": self.auto_reset,
            "max_retry": self.max_retry,
        })
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal wait_ready."))
        return r.get("oia") or {"ready": True, "code": 0, "status": "READY"}

    def press(self, key_name):
        k = str(key_name or "ENTER").strip().upper()
        pcomm_k = PCOMM_KEY_MAP.get(k, k.lower())
        r = self._call({
            "cmd": "press", "pcomm_key": pcomm_k, "auto_wait": self.auto_wait,
            "timeout": self.default_timeout, "settle": self.settle_ms,
            "auto_reset": self.auto_reset, "max_retry": self.max_retry,
        })
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", f"Gagal menekan {k}."))
        return r.get("oia") or {"ready": True, "code": 0, "status": "READY"}, r.get("line24", "")

    def get_screen_with_fields(self):
        r = self._call({"cmd": "screen_fields"})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal membaca layar & daftar field 5250."))
        lines = normalize_5250_lines(r.get("lines") or [])
        fields = r.get("fields") or []
        if isinstance(fields, dict):
            fields = [fields]
        if not fields:
            fields = synthesize_fields_from_screen(lines)
        return lines, fields

    def get_screen_color_data(self):
        r = self._call({"cmd": "screen_color", "session": self.session_name})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal membaca layar warna 5250."))
        lines = normalize_5250_lines(r.get("lines") or [])
        all_fields = r.get("all_fields") or []
        if isinstance(all_fields, dict):
            all_fields = [all_fields]
        eab_bytes = None
        eab_b64 = r.get("eab_b64") or ""
        if eab_b64:
            try:
                eab_bytes = base64.b64decode(eab_b64)
            except Exception:
                eab_bytes = None
        attr_bytes = None
        attr_b64 = r.get("attr_b64") or ""
        if attr_b64:
            try:
                attr_bytes = base64.b64decode(attr_b64)
            except Exception:
                attr_bytes = None
        return {
            "lines": lines,
            "all_fields": all_fields,
            "eab_bytes": eab_bytes,
            "attr_bytes": attr_bytes,
            "eab_diag": str(r.get("eab_diag") or ""),
            "cursor_pos": (int(r.get("cursor_row") or 0), int(r.get("cursor_col") or 0)),
        }

    def set_cursor(self, row, col):
        r = self._call({"cmd": "set_cursor", "row": int(row), "col": int(col)})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal set_cursor."))

    def cursor_at(self, row, col):
        try:
            r_num = int(str(row).strip())
            c_num = int(str(col).strip())
        except Exception:
            return False, 0, 0, "INVALID_COORDS"
        if r_num < 1 or c_num < 1 or r_num > 27 or c_num > 132:
            return False, 0, 0, f"OUT_OF_RANGE({r_num},{c_num})"
        self.set_cursor(r_num, c_num)
        return True, r_num, c_num, "OK"

    def cursor_text(self, text_spec, rows_spec="", occurrence="1", offset_col=0, case_sensitive=False):
        lines = self.get_screen()
        if not lines:
            return False, 0, 0, "EMPTY_SCREEN", ""
        targets = [t.strip() for t in str(text_spec or "").split("|") if t.strip()]
        if not targets:
            return False, 0, 0, "EMPTY_TEXT", ""
        max_rows = len(lines)
        max_cols = max((len(ln) for ln in lines), default=80)
        r1, r2 = 1, max_rows
        rs = str(rows_spec or "").strip()
        if rs:
            if "-" in rs:
                try:
                    a, b = rs.split("-", 1)
                    r1, r2 = max(1, int(a.strip())), min(max_rows, int(b.strip()))
                except Exception:
                    pass
            elif rs.isdigit():
                r_only = max(1, min(max_rows, int(rs)))
                r1, r2 = r_only, r_only

        lines = normalize_5250_lines(lines)
        matches = []
        for r_idx in range(r1, r2 + 1):
            ln = lines[r_idx - 1]
            for tg in targets:
                for c1_m, _c2_m in find_flex_matches_in_line(ln, tg, case_sensitive=case_sensitive):
                    matches.append((r_idx, c1_m, tg))

        if not matches:
            return False, 0, 0, "TEXT_NOT_FOUND", ""

        # Sort by (row, col) so multi-target matches follow natural reading order
        matches.sort(key=lambda item: (item[0], item[1]))
        occ_str = str(occurrence or "1").strip().lower()
        if occ_str in ("last", "-1"):
            picked = matches[-1]
        else:
            try:
                occ_i = int(occ_str)
            except Exception:
                occ_i = 1
            if occ_i < 0:
                idx_m = len(matches) + occ_i
                if idx_m < 0 or idx_m >= len(matches):
                    return False, 0, 0, f"OCCURRENCE_NOT_FOUND({occ_str})", ""
                picked = matches[idx_m]
            else:
                if occ_i < 1 or occ_i > len(matches):
                    return False, 0, 0, f"OCCURRENCE_NOT_FOUND({occ_i}/{len(matches)})", ""
                picked = matches[occ_i - 1]

        try:
            off_c = int(str(offset_col or "0").strip())
        except Exception:
            off_c = 0
        target_r = picked[0]
        target_c = max(1, min(max_cols, picked[1] + off_c))
        self.set_cursor(target_r, target_c)
        return True, target_r, target_c, "OK", picked[2]

    def fill(self, label, value, field_exit=False, erase=True):
        r = self._call({"cmd": "fill", "label": str(label), "value": str(value), "field_exit": bool(field_exit) if erase else False, "erase": bool(erase)})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal fill."))
        return bool(r.get("found"))

    def fill_at(self, row, col, value, field_exit=False, field_len=0, erase=True):
        r = self._call({"cmd": "fill_at", "row": int(row), "col": int(col), "value": str(value), "field_exit": bool(field_exit) if erase else False, "field_len": int(field_len or 0), "erase": bool(erase)})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal fill_at."))

    def _find_label_pos(self, lines, label, rows_spec="", occurrence="1"):
        if str(rows_spec or "").strip() or str(occurrence or "1").strip().lower() not in ("", "1"):
            return find_text_pos_in_lines(
                lines, label, case_sensitive=False,
                rows_spec=rows_spec, occurrence=occurrence, try_stripped_label=True,
            )
        return find_first_text_pos_in_lines(lines, label, case_sensitive=False, try_stripped_label=True)

    def _pick_candidate(self, lines, fields, label, dir_mode="right", slot=1, line=1, rows_spec="", occurrence="1"):
        pos = self._find_label_pos(lines, label, rows_spec=rows_spec, occurrence=occurrence)
        if not pos:
            return None, "LABEL_NOT_FOUND"
        r, c1, c2 = pos
        d_norm = str(dir_mode or "right").strip().lower()
        if d_norm not in ("right", "left", "below"):
            d_norm = "right"
        s_no = max(1, int(slot or 1))
        l_no = max(1, int(line or 1))
        cands = detect_label_candidate_fields(
            lines, fields, r, c1, c2,
            dir_filter=d_norm,
            include_multiline=(d_norm == "right" and l_no > 1),
        )
        if not cands:
            return None, f"FIELD_NOT_FOUND_{d_norm.upper()}_IN_ROW"
        for c in cands:
            if c["dir"] != d_norm:
                continue
            # Fokus ketat 1 baris untuk left (selalu) dan right (line 1) agar tidak pernah bocor ke baris lain
            if d_norm == "left" and int(c.get("row", 0)) != r:
                continue
            if d_norm == "right" and l_no == 1 and int(c.get("row", 0)) != r:
                continue
            if d_norm == "below" and int(c.get("row", 0)) != r + 1:
                continue
            if int(c["slot"]) == s_no and int(c["line"]) == l_no:
                return c, "OK"
        return None, f"SLOT_NOT_FOUND({d_norm}#{s_no},L{l_no})"

    def fill_smart(self, label, value, dir_mode="right", slot=1, line=1, field_exit=False, rows_spec="", occurrence="1", erase=True):
        lines, fields = self.get_screen_with_fields()
        cand, reason = self._pick_candidate(lines, fields, label, dir_mode, slot, line, rows_spec=rows_spec, occurrence=occurrence)
        if not cand:
            # Jangan pernah fallback ke self.fill() ([tab]) agar tidak bocor ke baris lain!
            return False, reason
        max_l = int(cand.get("len") or 0)
        if max_l > 0 and len(str(value)) > max_l:
            self.logger.write(f"Length Guard: nilai '{value}' ({len(str(value))}) melebihi kapasitas field {max_l}.", "WARN")
        spec_s = cand.get("spec") or ""
        if spec_s:
            s_err = validate_value_against_spec(value, spec_s)
            if s_err:
                self.logger.write(f"Spec Guard ({spec_s}): {s_err}", "WARN")
        if not erase:
            self.fill_at(cand["row"], cand["col"], value, field_exit=False, field_len=cand.get("len", 0), erase=False)
        else:
            self.fill_at(cand["row"], cand["col"], value, field_exit=field_exit, field_len=cand.get("len", 0))
        return True, "OK"

    def focus_smart(self, label, dir_mode="right", slot=1, line=1, rows_spec="", occurrence="1"):
        lines, fields = self.get_screen_with_fields()
        cand, reason = self._pick_candidate(lines, fields, label, dir_mode, slot, line, rows_spec=rows_spec, occurrence=occurrence)
        if not cand:
            # Jangan pernah fallback ke self.focus() ([tab]) agar tidak lompat ke baris lain!
            return False, reason
        self.set_cursor(cand["row"], cand["col"])
        return True, "OK"

    def find_fill_row_target(self, match_text, col="", dir_mode="left", slot=1, rows_spec="", exact_match=False, lines=None, fields=None):
        """Cari baris yang cocok di layar aktif dan kembalikan (ok, target_info, reason) tanpa mengetik."""
        if lines is None or fields is None:
            lines, fields = self.get_screen_with_fields()
        if not lines:
            return False, None, "EMPTY_SCREEN"
        lines = normalize_5250_lines(lines)
        m_raw = normalize_5250_text(match_text).strip()
        if not m_raw:
            return False, None, "EMPTY_MATCH_TEXT"
        r1, r2 = _parse_row_range(rows_spec, len(lines))
        key_parts = [p.strip() for p in re.split(r"\s*&&\s*", m_raw) if p.strip()]
        target_r, match_c1, match_c2 = None, None, None
        for r_idx in range(r1, r2 + 1):
            ln_txt = lines[r_idx - 1]
            c1_min, c2_max = None, None
            all_hit = True
            for kp in key_parts:
                hits = find_flex_matches_in_line(ln_txt, kp, case_sensitive=False, exact_match=bool(exact_match))
                if not hits:
                    all_hit = False
                    break
                c1_min = hits[0][0] if c1_min is None else min(c1_min, hits[0][0])
                c2_max = hits[0][1] if c2_max is None else max(c2_max, hits[0][1])
            if all_hit and c1_min is not None:
                target_r, match_c1, match_c2 = r_idx, c1_min, c2_max
                break
        if target_r is None:
            return False, None, "ROW_NOT_FOUND"

        ln_full = lines[target_r - 1]
        row_c1 = 1
        row_c2 = len(ln_full.rstrip()) or len(ln_full) or 80
        stripped = ln_full.lstrip()
        if stripped:
            row_c1 = len(ln_full) - len(stripped) + 1
        row_rect = {"row": target_r, "col": row_c1, "len": max(1, row_c2 - row_c1 + 1)}

        col_s = str(col or "").strip()
        if col_s.isdigit() and int(col_s) >= 1:
            tc = int(col_s)
            matched_fld = next(
                (f for f in (fields or []) if not (f.get("protected") or f.get("prot")) and int(f.get("row", 0)) == target_r and int(f.get("col", 0)) <= tc <= int(f.get("col", 0)) + max(1, int(f.get("len", 1))) - 1),
                None,
            )
            flen = int(matched_fld.get("len", 0)) if matched_fld else 8
            return True, {
                "row": target_r, "col": tc, "len": flen,
                "match_c1": match_c1, "match_c2": match_c2, "row_rect": row_rect,
            }, "OK"

        row_fields = [
            f for f in (fields or [])
            if not (f.get("protected") or f.get("prot")) and int(f.get("row", 0)) == target_r
        ]
        if not row_fields:
            return False, None, "FIELD_NOT_FOUND_IN_ROW"
        row_fields.sort(key=lambda f: int(f["col"]))
        d_mode = str(dir_mode or "left").strip().lower()
        slot_n = max(1, int(slot or 1))
        if d_mode == "right":
            rights = [f for f in row_fields if int(f["col"]) > match_c2]
            if not rights:
                return False, None, "FIELD_NOT_FOUND_RIGHT_IN_ROW"
            if slot_n > len(rights):
                return False, None, f"SLOT_OUT_OF_RANGE({slot_n}/{len(rights)})"
            cand = rights[slot_n - 1]
        else:
            lefts = [f for f in row_fields if (int(f["col"]) + max(1, int(f.get("len", 1))) - 1) < match_c1]
            if not lefts:
                return False, None, "FIELD_NOT_FOUND_LEFT_IN_ROW"
            cand = lefts[-min(slot_n, len(lefts))]
        return True, {
            "row": int(cand["row"]), "col": int(cand["col"]), "len": max(1, int(cand.get("len", 1))),
            "match_c1": match_c1, "match_c2": match_c2, "row_rect": row_rect,
        }, "OK"

    @staticmethod
    def _subfile_area_sig(lines, rows_spec=""):
        """Sidik jari area subfile; jika rows_spec kosong, kecualikan header (1-3) & footer (22-24) agar jam/status tidak menipu."""
        norm = normalize_5250_lines(lines or [])
        if not norm:
            return ""
        total_r = len(norm)
        if str(rows_spec or "").strip():
            r1, r2 = _parse_row_range(rows_spec, total_r)
        else:
            r1 = 4 if total_r >= 10 else 1
            r2 = (total_r - 3) if total_r >= 10 else total_r
        return "\n".join(norm[r1 - 1:r2])

    def _ensure_cursor_in_subfile(self, lines, fields, rows_spec=""):
        """Pengaman AS/400: arahkan kursor masuk ke area baris subfile sebelum PAGEDOWN/PAGEUP agar tidak ditolak header."""
        norm = normalize_5250_lines(lines or [])
        if not norm:
            return
        total_r = len(norm)
        has_rows_spec = bool(str(rows_spec or "").strip())
        if has_rows_spec:
            r1, r2 = _parse_row_range(rows_spec, total_r)
        else:
            r1 = 4 if total_r >= 10 else 1
            r2 = (total_r - 3) if total_r >= 10 else total_r
        sub_flds = [
            f for f in (fields or [])
            if not (f.get("protected") or f.get("prot")) and r1 <= int(f.get("row", 0)) <= r2
        ]
        try:
            if sub_flds:
                sub_flds.sort(key=lambda f: (int(f["row"]), int(f["col"])))
                # Jika rows_spec kosong, pilih field tengah agar tidak nyangkut di input filter/header baris 4-5
                pick = sub_flds[0] if has_rows_spec else sub_flds[len(sub_flds) // 2]
                self.set_cursor(int(pick["row"]), int(pick["col"]))
            else:
                mid_r = r1 if has_rows_spec else max(r1, (r1 + r2) // 2)
                self.set_cursor(mid_r, 2)
        except Exception:
            pass

    def _scroll_subfile_step(self, key_name, prev_sig, rows_spec="", safety=None, on_scroll=None, lines=None, fields=None):
        """Pastikan kursor di subfile, tekan tombol scroll, auto-RESET bila terkunci, jalankan on_scroll [SUB] opsional, kembalikan (moved, lines, fields, new_sig, line24)."""
        if safety is not None:
            safety.check_pause_and_stop(f"fill_row:{key_name}")
        if str(key_name or "").strip().upper() in ("PAGEDOWN", "PAGEUP") and lines is not None:
            self._ensure_cursor_in_subfile(lines, fields, rows_spec)
        oia, l24 = self.press(key_name)
        l24_low = str(l24 or "").lower()
        inh_code = int((oia or {}).get("code", 0) or 0)
        if inh_code != 0 or any(tok in l24_low for tok in ("rolled past", "roll up or down", "past the first", "past the last", "beyond the first", "beyond the last")):
            try:
                self.press("RESET")
            except Exception:
                pass
        if callable(on_scroll):
            on_scroll(key_name)
        new_lines, new_fields = self.get_screen_with_fields()
        new_sig = self._subfile_area_sig(new_lines, rows_spec)
        moved = bool(new_sig and new_sig != prev_sig)
        return moved, new_lines, new_fields, new_sig, l24

    def resolve_fill_row_with_scroll(
        self,
        match_text,
        col="",
        dir_mode="left",
        slot=1,
        rows_spec="",
        exact_match=False,
        scroll_mode="off",
        max_pages=50,
        end_text="Bottom",
        top_text="",
        key_down="PAGEDOWN",
        key_up="PAGEUP",
        safety=None,
        on_scroll=None,
        log_fn=None,
    ):
        """Cari baris target pada subfile/menu dengan opsi Auto-Scroll 2-arah, batas bawah/atas teks, tombol kustom, & hook After Scroll [SUB]."""
        sc = str(scroll_mode or "off").strip().lower()
        max_p = max(1, int(max_pages or 50))
        end_tok = str(end_text or "").strip().lower()
        top_tok = str(top_text or "").strip().lower()
        kd = str(key_down or "PAGEDOWN").strip().upper() or "PAGEDOWN"
        ku = str(key_up or "PAGEUP").strip().upper() or "PAGEUP"

        def _slog(msg):
            if callable(log_fn):
                try:
                    log_fn(msg)
                except Exception:
                    pass

        lines, fields = self.get_screen_with_fields()
        ok, info, reason = self.find_fill_row_target(
            match_text, col=col, dir_mode=dir_mode, slot=slot,
            rows_spec=rows_spec, exact_match=exact_match, lines=lines, fields=fields,
        )
        if ok or sc == "off":
            return ok, info, reason

        cur_sig = self._subfile_area_sig(lines, rows_spec)

        def _has_marker_tokens(lns, raw_spec, extra_line=""):
            toks = [t.strip() for t in str(raw_spec or "").split("|") if t.strip()]
            if not toks:
                return False
            hay = "\n".join(normalize_5250_lines(lns or []))
            if extra_line:
                hay = hay + "\n" + str(extra_line)
            for tk in toks:
                pat = re.escape(tk)
                if tk[0].isalnum():
                    pat = r"(?<![A-Za-z0-9])" + pat
                if tk[-1].isalnum():
                    pat = pat + r"(?![A-Za-z0-9])"
                if re.search(pat, hay, re.IGNORECASE) is not None:
                    return True
            return False

        def _has_end_marker(lns, extra_line=""):
            return _has_marker_tokens(lns, end_tok, extra_line=extra_line)

        def _has_top_marker(lns, extra_line=""):
            return _has_marker_tokens(lns, top_tok, extra_line=extra_line)

        try:
            if sc == "top_down":
                for _ in range(max_p):
                    if _has_top_marker(lines):
                        break
                    moved, lines, fields, cur_sig, l24_t = self._scroll_subfile_step(
                        ku, cur_sig, rows_spec, safety=safety, on_scroll=on_scroll, lines=lines, fields=fields,
                    )
                    if not moved or _has_top_marker([], extra_line=l24_t):
                        break
                ok, info, reason = self.find_fill_row_target(
                    match_text, col=col, dir_mode=dir_mode, slot=slot,
                    rows_spec=rows_spec, exact_match=exact_match, lines=lines, fields=fields,
                )
                if ok:
                    return True, info, "OK"
                for _ in range(max_p):
                    if _has_end_marker(lines):
                        break
                    moved, lines, fields, cur_sig, _ = self._scroll_subfile_step(
                        kd, cur_sig, rows_spec, safety=safety, on_scroll=on_scroll, lines=lines, fields=fields,
                    )
                    if not moved:
                        break
                    ok, info, reason = self.find_fill_row_target(
                        match_text, col=col, dir_mode=dir_mode, slot=slot,
                        rows_spec=rows_spec, exact_match=exact_match, lines=lines, fields=fields,
                    )
                    if ok:
                        return True, info, "OK"
                return False, None, "ROW_NOT_FOUND_ALL_PAGES"

            if sc == "down":
                for _ in range(max_p):
                    if _has_end_marker(lines):
                        break
                    moved, lines, fields, cur_sig, _ = self._scroll_subfile_step(
                        kd, cur_sig, rows_spec, safety=safety, on_scroll=on_scroll, lines=lines, fields=fields,
                    )
                    if not moved:
                        break
                    ok, info, reason = self.find_fill_row_target(
                        match_text, col=col, dir_mode=dir_mode, slot=slot,
                        rows_spec=rows_spec, exact_match=exact_match, lines=lines, fields=fields,
                    )
                    if ok:
                        return True, info, "OK"
                return False, None, "ROW_NOT_FOUND_ALL_PAGES"

            if sc == "up":
                for _ in range(max_p):
                    if _has_top_marker(lines):
                        break
                    moved, lines, fields, cur_sig, l24_u = self._scroll_subfile_step(
                        ku, cur_sig, rows_spec, safety=safety, on_scroll=on_scroll, lines=lines, fields=fields,
                    )
                    if not moved:
                        break
                    ok, info, reason = self.find_fill_row_target(
                        match_text, col=col, dir_mode=dir_mode, slot=slot,
                        rows_spec=rows_spec, exact_match=exact_match, lines=lines, fields=fields,
                    )
                    if ok:
                        return True, info, "OK"
                    if _has_top_marker([], extra_line=l24_u):
                        break
                return False, None, "ROW_NOT_FOUND_ALL_PAGES"

            # Default sc == "auto": Fase 1 turun (kd) sampai mentok/Bottom -> Fase 2 balik naik (ku) sampai mentok/Top!
            down_steps = 0
            p1_stop = "max_pages"
            for _ in range(max_p):
                if _has_end_marker(lines):
                    p1_stop = f"Bottom '{end_text}'"
                    break
                moved, lines, fields, cur_sig, l24_d = self._scroll_subfile_step(
                    kd, cur_sig, rows_spec, safety=safety, on_scroll=on_scroll, lines=lines, fields=fields,
                )
                if not moved:
                    p1_stop = f"mentok ({l24_d})" if str(l24_d or "").strip() else "mentok"
                    break
                down_steps += 1
                ok, info, reason = self.find_fill_row_target(
                    match_text, col=col, dir_mode=dir_mode, slot=slot,
                    rows_spec=rows_spec, exact_match=exact_match, lines=lines, fields=fields,
                )
                if ok:
                    return True, info, "OK"
                if _has_end_marker([], extra_line=l24_d):
                    p1_stop = f"Bottom '{end_text}'"
                    break

            _slog(f"Auto-Scroll Fase 1 ({kd}) selesai ({down_steps} hal, {p1_stop}) -> lanjut Fase 2 naik ({ku})...")

            # Fase 2: balik naik (ku) ke atas — selalu pindai tiap halaman (anti kelewat pada subfile partial/overlap)
            # Catatan: bila baru turun (down_steps > 0) atau layar saat ini adalah halaman Bottom, jangan berhenti sebelum 1x naik
            # (mencegah false-stop bila Top Text kebetulan ada di judul/baris halaman Bottom).
            up_budget = down_steps + max_p
            up_steps = 0
            p2_stop = "max_pages"
            top_present_on_bottom = bool(top_tok and _has_top_marker(lines))
            for _ in range(up_budget):
                if up_steps > 0 and _has_top_marker(lines):
                    p2_stop = f"Top '{top_text}'"
                    break
                if up_steps == 0 and down_steps == 0 and not _has_end_marker(lines) and top_present_on_bottom:
                    p2_stop = f"Top '{top_text}'"
                    break
                moved, lines, fields, cur_sig, l24_u = self._scroll_subfile_step(
                    ku, cur_sig, rows_spec, safety=safety, on_scroll=on_scroll, lines=lines, fields=fields,
                )
                if not moved:
                    p2_stop = f"mentok ({l24_u})" if str(l24_u or "").strip() else "mentok"
                    break
                up_steps += 1
                ok, info, reason = self.find_fill_row_target(
                    match_text, col=col, dir_mode=dir_mode, slot=slot,
                    rows_spec=rows_spec, exact_match=exact_match, lines=lines, fields=fields,
                )
                if ok:
                    return True, info, "OK"
                if _has_top_marker([], extra_line=l24_u):
                    p2_stop = f"Top '{top_text}'"
                    break
            _slog(f"Auto-Scroll Fase 2 ({ku}) selesai ({up_steps} hal, {p2_stop}) — data '{match_text}' tidak ditemukan.")
            return False, None, "ROW_NOT_FOUND_ALL_PAGES"
        except BreakSignal:
            return False, None, "SCROLL_ABORTED_BY_SUB"

    def fill_row(self, match_text, value, col="", dir_mode="left", rows_spec="", field_exit=False, erase=True, slot=1, exact_match=False):
        ok, info, reason = PcommBridge.find_fill_row_target(
            self, match_text, col=col, dir_mode=dir_mode, slot=slot, rows_spec=rows_spec, exact_match=exact_match,
        )
        if not ok or not info:
            return False, reason
        self.last_fill_rect = info
        if str(value) == "":
            self.set_cursor(info["row"], info["col"])
            return True, "OK"
        if not erase:
            self.fill_at(info["row"], info["col"], value, field_exit=False, field_len=info.get("len", 0), erase=False)
        else:
            self.fill_at(info["row"], info["col"], value, field_exit=field_exit, field_len=info.get("len", 0))
        return True, "OK"

    def read_near(self, label, dir_mode="right", slot=1, length=20, rows_spec="", occurrence="1"):
        lines, fields = self.get_screen_with_fields()
        pos = self._find_label_pos(lines, label, rows_spec=rows_spec, occurrence=occurrence)
        if not pos:
            return False, "", "LABEL_NOT_FOUND"
        r, c1, c2 = pos
        cand, _ = self._pick_candidate(lines, fields, label, dir_mode, slot, 1, rows_spec=rows_spec, occurrence=occurrence)
        if cand:
            return True, self.read(cand["row"], cand["col"], cand["len"]), "OK"
        d_norm = str(dir_mode or "right").strip().lower()
        ln_len = max(1, int(length or 20))
        max_cols = max((len(x) for x in lines), default=80)
        if d_norm == "below":
            if r >= len(lines):
                return False, "", "FIELD_NOT_FOUND_BELOW"
            return True, self.read(r + 1, c1, min(ln_len, max_cols - c1 + 1)), "OK"
        if d_norm == "left":
            if c1 <= 1:
                return False, "", "FIELD_NOT_FOUND_LEFT_IN_ROW"
            sc = max(1, c1 - ln_len - 1)
            return True, self.read(r, sc, min(ln_len, c1 - sc)), "OK"
        if c2 >= max_cols:
            return False, "", "FIELD_NOT_FOUND_RIGHT_IN_ROW"
        sc = min(max_cols, c2 + 2)
        return True, self.read(r, sc, min(ln_len, max_cols - sc + 1)), "OK"

    def focus(self, label):
        r = self._call({"cmd": "focus", "label": str(label)})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal focus."))
        return bool(r.get("found"))

    def type_text(self, value):
        r = self._call({"cmd": "type", "value": str(value)})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal type."))

    def type_at(self, row, col, value):
        r = self._call({"cmd": "type_at", "row": int(row), "col": int(col), "value": str(value)})
        if r.get("status") != "OK":
            raise RuntimeError(r.get("msg", "Gagal type_at."))

    def close_session(self):
        try:
            self._call({"cmd": "close_session"})
        except Exception:
            pass

    def close(self):
        if self.proc and self.proc.poll() is None:
            try:
                self._call({"cmd": "quit"})
            except Exception:
                pass
            try:
                self.proc.terminate()
            except Exception:
                pass
        self.proc = None
# ==============================================================================
# 6. DATA STORE (EXCEL / CSV / TXT / NONE) + AUTO-BACKUP + SUBFILE + SUMMARY
# ==============================================================================

class DataStore:
    def __init__(self, headers, logger):
        self.headers = headers
        self.logger = logger
        self.mode = str(headers.get("mode", "none")).strip().lower()
        self.src_path = resolve_local_path(headers.get("source_path", "")) if self.mode != "none" else ""
        raw_out = headers.get("output_path", "") if self.mode == "none" else (headers.get("output_path", "") or headers.get("source_path", ""))
        self.out_path = resolve_local_path(raw_out)
        self.src_sheet = str(headers.get("source_sheet", "")).strip()
        self.out_sheet = str(headers.get("output_sheet", "")).strip()
        self.start_row = max(1, int(headers.get("start_row") or 1))
        self.end_row = max(0, int(headers.get("end_row") or 0))
        self.wb = None
        self.ws = None
        self.col_map = {}
        self.rows = []          # list of (excel_row_num, dict_row)
        self.subfile_rows = {}  # {sheet_name: [dict_row, ...]}
        self.csv_headers = []
        self.csv_data = []
        # Mode Microsoft Excel COM fallback (untuk Sensitivity Label / DLP / .xls / .xlsb / .xlsm)
        self._use_excel_com = False
        self._com_sheet_name = ""
        self._com_max_col = 0
        self._com_new_headers = []
        self._com_cell_writes = []
        self._com_img_writes = []
        # Mode Output-Only Excel (mode: none + output_path, atau mode: excel tanpa source_path)
        self._output_only = False
        self._setup_row_ref = None
        self._has_output_writes = False
        # Koordinat (row_1based, col_1based) sel yang sudah memiliki gambar tertanam (untuk Custom Skip Completed)
        self.image_cells = set()
        # Pelacakan penulisan vertikal (Auto-Shift Insert Row di sheet utama & Append-Down di sheet tujuan)
        self._sheet_col_maps = {}
        self._sheet_image_cells = {}
        self._sheet_col_next_row = {}
        self._active_loop_base_row = None
        self._active_loop_span = 1
        self._active_loop_col_offsets = {}

    @staticmethod
    def _sanitize_sheet_name(name):
        cleaned = re.sub(r"[\\/*?:\[\]]+", "_", str(name or "").strip())
        return (cleaned[:31].strip() or "Hasil")

    def begin_loop_row(self, row_ref):
        self._active_loop_base_row = int(row_ref) if row_ref is not None else None
        self._active_loop_span = 1
        self._active_loop_col_offsets = {}

    def end_loop_row(self):
        self._active_loop_base_row = None
        self._active_loop_span = 1
        self._active_loop_col_offsets = {}

    def _init_output_only_workbook(self):
        self._output_only = True
        if self.out_path and os.path.isfile(self.out_path):
            try:
                self.wb = openpyxl.load_workbook(self.out_path)
                want_sh = self.out_sheet.strip()
                if want_sh:
                    if want_sh in self.wb.sheetnames:
                        self.ws = self.wb[want_sh]
                    else:
                        self.ws = self.wb.create_sheet(title=self._sanitize_sheet_name(want_sh))
                else:
                    non_sum = [s for s in self.wb.sheetnames if s.lower() != "summary"]
                    self.ws = self.wb[non_sum[0]] if non_sum else self.wb.active
                self.out_sheet = self.ws.title
                self.col_map = {}
                for c_idx in range(1, (self.ws.max_column or 0) + 1):
                    hv = self.ws.cell(row=1, column=c_idx).value
                    if hv is not None and str(hv).strip():
                        self.col_map[str(hv).strip()] = c_idx
                self._scan_openpyxl_image_cells()
                self._setup_row_ref = 2
                self.logger.write(
                    f"Mode Output-Only Excel aktif (memuat file yang sudah ada, sheet '{self.ws.title}') -> {to_display_path(self.out_path)}",
                    "INFO",
                )
                return
            except Exception as ex:
                self.logger.write(f"Gagal memuat file output lama '{to_display_path(self.out_path)}' ({ex}); membuat workbook baru.", "WARN")
        self.wb = openpyxl.Workbook()
        self.ws = self.wb.active
        sh_name = self._sanitize_sheet_name(self.out_sheet or "Hasil")
        self.ws.title = sh_name
        self.out_sheet = self.ws.title
        self._setup_row_ref = 2
        self.logger.write(
            f"Mode Output-Only Excel aktif -> hasil save:/save_img:/subfile akan disimpan ke {to_display_path(self.out_path)}",
            "INFO",
        )

    def _scan_openpyxl_image_cells(self):
        self.image_cells.clear()
        if self.ws is None:
            return
        for img in getattr(self.ws, "_images", []) or []:
            anc = getattr(img, "anchor", None)
            try:
                if isinstance(anc, str):
                    r_1, c_1 = openpyxl.utils.coordinate_to_tuple(anc)
                    self.image_cells.add((int(r_1), int(c_1)))
                elif anc is not None and hasattr(anc, "_from") and anc._from is not None:
                    self.image_cells.add((int(anc._from.row) + 1, int(anc._from.col) + 1))
            except Exception:
                pass

    def _resolve_col_ci(self, col_name):
        want = str(col_name or "").strip().lower()
        if not want:
            return None, None
        for k, c_idx in self.col_map.items():
            if str(k).strip().lower() == want:
                return k, c_idx
        return None, None

    def get_retry_status_value(self, row_dict):
        raw_cols = str(self.headers.get("skip_check_cols", "STATUS") or "STATUS")
        first_col = next((c.strip() for c in raw_cols.split(",") if c.strip()), "STATUS")
        for cand in (first_col, "STATUS"):
            for k, v in (row_dict or {}).items():
                if str(k).strip().lower() == cand.lower():
                    return str(v or "").strip().upper()
        return ""

    def is_row_completed(self, row_ref, row_dict):
        raw_cols = str(self.headers.get("skip_check_cols", "STATUS") or "STATUS")
        cols = [c.strip() for c in raw_cols.split(",") if c.strip()] or ["STATUS"]
        cond = str(self.headers.get("skip_condition", "value") or "value").strip().lower()
        if cond not in ("value", "not_empty", "has_image", "not_empty_or_image"):
            cond = "value"
        raw_vals = str(self.headers.get("skip_done_values", "BERHASIL, OK, DONE, SUKSES") or "BERHASIL, OK, DONE, SUKSES")
        done_set = {v.strip().upper() for v in raw_vals.split(",") if v.strip()} or {"BERHASIL"}

        row_ci = {str(k).strip().lower(): str(v or "").strip() for k, v in (row_dict or {}).items()}
        matched_parts = []
        for col in cols:
            actual_k, col_idx = self._resolve_col_ci(col)
            val_str = row_ci.get(col.lower(), "")
            val_up = val_str.upper()
            is_err_val = (
                "GAGAL" in val_up
                or "FAIL" in val_up
                or "ERROR" in val_up
                or val_up.startswith("ERR")
            )
            has_img = (
                row_ref is not None
                and col_idx is not None
                and (int(row_ref), int(col_idx)) in self.image_cells
            )
            if cond == "value":
                ok = val_up in done_set
                if ok:
                    matched_parts.append(f"{actual_k or col}='{val_str}'")
            elif cond == "not_empty":
                ok = bool(val_str) and not is_err_val
                if ok:
                    matched_parts.append(f"{actual_k or col} terisi")
            elif cond == "has_image":
                ok = has_img
                if ok:
                    matched_parts.append(f"{actual_k or col} ada gambar")
            else:  # not_empty_or_image
                ok = has_img or (bool(val_str) and not is_err_val)
                if ok:
                    matched_parts.append(f"{actual_k or col} {'ada gambar' if has_img else 'terisi'}")
            if not ok:
                return False, ""
        return True, ", ".join(matched_parts)

    def load(self):
        if self.mode == "none":
            if self.out_path and self.out_path.lower().endswith((".xlsx", ".xlsm")):
                self._init_output_only_workbook()
            return
        if not self.src_path:
            if self.mode == "excel" and self.out_path:
                self._init_output_only_workbook()
            return
        if not os.path.isfile(self.src_path):
            raise FileNotFoundError(f"File sumber data tidak ditemukan: {self.src_path}")

        if self.mode == "excel":
            if str(self.headers.get("auto_backup_excel", "yes")).lower() == "yes":
                bdir = resolve_local_path(self.headers.get("backup_dir", os.path.join("data", "backups")))
                os.makedirs(bdir, exist_ok=True)
                base_n, base_ext = os.path.splitext(os.path.basename(self.src_path))
                bfile = os.path.join(bdir, f"{base_n}_bak_{time.strftime('%Y%m%d_%H%M%S')}{base_ext or '.xlsx'}")
                shutil.copy2(self.src_path, bfile)
                self.logger.write(f"Auto-Backup Excel -> {to_display_path(bfile)}", "BACKUP")

            try:
                self.wb, xl_mode = open_workbook_resilient(self.src_path, read_only=False, data_only=False)
                if xl_mode == "openpyxl_repaired":
                    self.logger.write("File Excel diperbaiki otomatis di memori (ZIP-EOCD repair).", "INFO")
                sh = self.src_sheet if (self.src_sheet and self.src_sheet in self.wb.sheetnames) else next(
                    (n for n in self.wb.sheetnames if n.strip().lower() != "summary"), self.wb.sheetnames[0]
                )
                self.ws = self.wb[sh]
                self.out_sheet = self.out_sheet or sh

                cached_rows = {}
                try:
                    wb_vals, _ = open_workbook_resilient(self.src_path, read_only=True, data_only=True)
                    try:
                        if sh in wb_vals.sheetnames:
                            for r_i, row_t in enumerate(wb_vals[sh].iter_rows(values_only=True), start=1):
                                cached_rows[r_i] = row_t
                    finally:
                        wb_vals.close()
                except Exception:
                    cached_rows = {}

                def _resolved_cell(r_i, c_i):
                    raw_v = self.ws.cell(row=r_i, column=c_i).value
                    if isinstance(raw_v, str) and raw_v.startswith("="):
                        crow = cached_rows.get(r_i)
                        if crow is not None and (c_i - 1) < len(crow) and crow[c_i - 1] is not None:
                            return crow[c_i - 1]
                    return raw_v

                for c_idx in range(1, self.ws.max_column + 1):
                    val = _resolved_cell(1, c_idx)
                    if val is not None and str(val).strip():
                        self.col_map[str(val).strip()] = c_idx
                self._scan_openpyxl_image_cells()

                data_idx = 0
                for r_idx in range(2, self.ws.max_row + 1):
                    vals = [_resolved_cell(r_idx, c) for c in range(1, self.ws.max_column + 1)]
                    if not any(v is not None and str(v).strip() != "" for v in vals):
                        continue
                    data_idx += 1
                    if data_idx < self.start_row:
                        continue
                    if self.end_row > 0 and data_idx > self.end_row:
                        break
                    row_d = {col_nm: self._cell_str(_resolved_cell(r_idx, c_i)) for col_nm, c_i in self.col_map.items()}
                    self.rows.append((r_idx, row_d))
            except Exception as ox_err:
                self.logger.write(f"openpyxl tidak bisa membuka langsung ({ox_err}) -> beralih ke Microsoft Excel COM...", "INFO")
                com_res = excel_com_read_workbook(self.src_path)
                if com_res.get("status") != "OK":
                    raise RuntimeError(f"Gagal membaca Excel baik via openpyxl maupun Microsoft Excel COM: {com_res.get('msg') or ox_err}")
                sheets = com_res.get("sheets") or []
                if not sheets:
                    raise RuntimeError("Workbook Excel tidak memiliki sheet.")
                sh = self.src_sheet if (self.src_sheet and self.src_sheet in sheets) else next(
                    (n for n in sheets if n.strip().lower() != "summary"), sheets[0]
                )
                self._use_excel_com = True
                self._com_sheet_name = sh
                self.out_sheet = self.out_sheet or sh
                self.image_cells.clear()
                for pair in ((com_res.get("images") or {}).get(sh) or []):
                    if isinstance(pair, (list, tuple)) and len(pair) >= 2:
                        try:
                            self.image_cells.add((int(pair[0]), int(pair[1])))
                        except Exception:
                            pass
                raw_rows = (com_res.get("data") or {}).get(sh) or []
                if raw_rows:
                    hdr_row = raw_rows[0]
                    self._com_max_col = len(hdr_row)
                    for c_i, val in enumerate(hdr_row, start=1):
                        if val is not None and str(val).strip():
                            self.col_map[str(val).strip()] = c_i
                    data_idx = 0
                    for r_idx, row_vals in enumerate(raw_rows[1:], start=2):
                        if not any(v is not None and str(v).strip() != "" for v in row_vals):
                            continue
                        data_idx += 1
                        if data_idx < self.start_row:
                            continue
                        if self.end_row > 0 and data_idx > self.end_row:
                            break
                        row_d = {
                            col_nm: self._cell_str(row_vals[c_i - 1] if (c_i - 1) < len(row_vals) else None)
                            for col_nm, c_i in self.col_map.items()
                        }
                        self.rows.append((r_idx, row_d))
                self.logger.write(f"Excel berhasil dimuat via Microsoft Excel COM (sheet '{sh}', {len(self.rows)} baris).", "INFO")

        elif self.mode == "csv":
            with open(self.src_path, "r", encoding="utf-8", errors="replace", newline="") as f:
                raw_rows = list(csv.reader(f))
            if raw_rows:
                self.csv_headers = [h.strip() for h in raw_rows[0]]
                for idx, r in enumerate(raw_rows[1:], start=1):
                    if not any(x.strip() for x in r):
                        continue
                    if idx < self.start_row or (self.end_row > 0 and idx > self.end_row):
                        continue
                    d = {self.csv_headers[i]: (r[i] if i < len(r) else "") for i in range(len(self.csv_headers))}
                    self.csv_data.append(d)
                    self.rows.append((len(self.csv_data) - 1, d))

        elif self.mode == "txt":
            with open(self.src_path, "r", encoding="utf-8", errors="replace") as f:
                lines = [ln.rstrip("\r\n") for ln in f.readlines()]
            for idx, ln in enumerate(lines, start=1):
                if not ln.strip():
                    continue
                if idx < self.start_row or (self.end_row > 0 and idx > self.end_row):
                    continue
                d = {"LINE": ln}
                self.csv_data.append(d)
                self.rows.append((len(self.csv_data) - 1, d))

    @staticmethod
    def _cell_str(val):
        if val is None:
            return ""
        if isinstance(val, (datetime.datetime, datetime.date)):
            return val.strftime("%Y-%m-%d")
        if isinstance(val, float) and val.is_integer():
            return str(int(val))
        return str(val).strip()

    def _ensure_excel_col(self, col_name):
        if col_name in self.col_map:
            return self.col_map[col_name]
        if self._use_excel_com:
            self._com_max_col = max(self._com_max_col, max(self.col_map.values(), default=0)) + 1
            new_c = self._com_max_col
            self.col_map[col_name] = new_c
            self._com_new_headers.append({"col": new_c, "name": col_name})
            return new_c
        if not self.col_map and self.ws.max_column == 1 and self.ws.cell(row=1, column=1).value is None:
            new_c = 1
        else:
            new_c = self.ws.max_column + 1
        cell = self.ws.cell(row=1, column=new_c, value=col_name)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
        self.col_map[col_name] = new_c
        return new_c

    def _get_target_ws(self, sheet_name=""):
        sh = str(sheet_name or "").strip()
        if not sh or (self.ws is not None and sh.lower() == self.ws.title.lower()):
            return self.ws, self.col_map, self.image_cells, True
        if self.wb is None:
            return None, {}, set(), False
        safe_sh = self._sanitize_sheet_name(sh)
        if safe_sh in self.wb.sheetnames:
            ws_t = self.wb[safe_sh]
        else:
            ws_t = self.wb.create_sheet(title=safe_sh)
        if safe_sh not in self._sheet_col_maps:
            cmap = {}
            for c_idx in range(1, (ws_t.max_column or 0) + 1):
                hv = ws_t.cell(row=1, column=c_idx).value
                if hv is not None and str(hv).strip():
                    cmap[str(hv).strip()] = c_idx
            self._sheet_col_maps[safe_sh] = cmap
        if safe_sh not in self._sheet_image_cells:
            imgs = set()
            for img in getattr(ws_t, "_images", []) or []:
                anc = getattr(img, "anchor", None)
                try:
                    if isinstance(anc, str):
                        r_1, c_1 = openpyxl.utils.coordinate_to_tuple(anc)
                        imgs.add((int(r_1), int(c_1)))
                    elif anc is not None and hasattr(anc, "_from") and anc._from is not None:
                        imgs.add((int(anc._from.row) + 1, int(anc._from.col) + 1))
                except Exception:
                    pass
            self._sheet_image_cells[safe_sh] = imgs
        return ws_t, self._sheet_col_maps[safe_sh], self._sheet_image_cells[safe_sh], False

    def _ensure_col_on_ws(self, ws, cmap, col_name, is_main_sheet):
        if is_main_sheet:
            return self._ensure_excel_col(col_name)
        if col_name in cmap:
            return cmap[col_name]
        if not cmap and ws.max_column == 1 and ws.cell(row=1, column=1).value is None:
            new_c = 1
        else:
            new_c = ws.max_column + 1
        cell = ws.cell(row=1, column=new_c, value=col_name)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
        cmap[col_name] = new_c
        return new_c

    def _shift_openpyxl_images_and_heights(self, ws, insert_at, amount=1):
        # Shift image anchors at 1-based row >= insert_at down by amount
        for img in getattr(ws, "_images", []) or []:
            anc = getattr(img, "anchor", None)
            try:
                if isinstance(anc, str):
                    r_1, c_1 = openpyxl.utils.coordinate_to_tuple(anc)
                    if int(r_1) >= insert_at:
                        col_let = openpyxl.utils.get_column_letter(int(c_1))
                        img.anchor = f"{col_let}{int(r_1) + amount}"
                elif anc is not None and hasattr(anc, "_from") and anc._from is not None:
                    if int(anc._from.row) + 1 >= insert_at:
                        anc._from.row += amount
                        if hasattr(anc, "_to") and anc._to is not None:
                            anc._to.row += amount
            except Exception:
                pass
        # Shift custom row heights down so shifted images keep their row height
        try:
            old_heights = {
                int(r): dim.height
                for r, dim in list(ws.row_dimensions.items())
                if isinstance(r, int) and r >= insert_at and dim.height is not None
            }
            for r in sorted(old_heights.keys(), reverse=True):
                ws.row_dimensions[r + amount].height = old_heights[r]
                ws.row_dimensions[r].height = None
        except Exception:
            pass

    def _insert_main_sheet_row(self, insert_at):
        if self.ws is None:
            return
        self.ws.insert_rows(insert_at, amount=1)
        self._shift_openpyxl_images_and_heights(self.ws, insert_at, amount=1)
        self.image_cells = {
            (r + 1 if r >= insert_at else r, c)
            for (r, c) in self.image_cells
        }
        for j in range(len(self.rows)):
            r_old, r_dict = self.rows[j]
            if isinstance(r_old, int) and r_old >= insert_at:
                self.rows[j] = (r_old + 1, r_dict)

    def _next_append_row_for_col(self, ws, col_name, col_idx, imgs_set):
        sh_key = (ws.title, col_name)
        highest = 1
        max_r = ws.max_row or 1
        for r in range(max_r, 1, -1):
            v = ws.cell(row=r, column=col_idx).value
            if (v is not None and str(v) != "") or ((r, col_idx) in imgs_set):
                highest = r
                break
        for (ir, ic) in imgs_set:
            if ic == col_idx and ir > highest:
                highest = ir
        tracked = self._sheet_col_next_row.get(sh_key, 2)
        target = max(highest + 1, tracked, 2)
        self._sheet_col_next_row[sh_key] = target + 1
        return target

    def _resolve_vertical_row(self, row_ref, ws, col_name, col_idx, imgs_set, is_main_sheet):
        if is_main_sheet and self.mode == "excel" and self._active_loop_base_row is not None and row_ref is not None:
            offset = self._active_loop_col_offsets.get(col_name, 0)
            target_row = self._active_loop_base_row + offset
            if offset >= self._active_loop_span:
                insert_at = self._active_loop_base_row + self._active_loop_span
                self._insert_main_sheet_row(insert_at)
                self._active_loop_span += 1
            self._active_loop_col_offsets[col_name] = offset + 1
            return target_row
        return self._next_append_row_for_col(ws, col_name, col_idx, imgs_set)

    def save_value(self, row_ref, col_name, value, vertical=False, split_lines=False, sheet="", caption_col="", caption=""):
        is_vert = bool(vertical) or bool(split_lines)
        target_sheet = str(sheet or "").strip()
        cap_col = str(caption_col or "").strip()
        cap_val = "" if caption is None else str(caption)

        if self.mode == "none" and not self._output_only:
            self.logger.write(f"save: '{col_name}' dilewati — isi Output Excel File (output_path) di Settings untuk menyimpan ke Excel.", "WARN")
            return
        if self.mode in ("csv", "txt") and row_ref is not None and 0 <= row_ref < len(self.csv_data):
            self.csv_data[row_ref][col_name] = value
            if col_name not in self.csv_headers:
                self.csv_headers.append(col_name)
            return
        if not (self.mode == "excel" or self._output_only):
            return

        values_to_write = (str(value).splitlines() or [""]) if split_lines else [value]

        if self._use_excel_com:
            eff_row = row_ref if row_ref is not None else (self._setup_row_ref if self._output_only else None)
            if eff_row is None:
                return
            c_idx = self._ensure_excel_col(col_name)
            for idx_v, v_item in enumerate(values_to_write):
                wr_row = int(eff_row) + (idx_v if is_vert else 0)
                self._com_cell_writes.append({"row": wr_row, "col": int(c_idx), "value": v_item})
                if cap_col:
                    cap_c = self._ensure_excel_col(cap_col)
                    self._com_cell_writes.append({"row": wr_row, "col": int(cap_c), "value": cap_val})
            self._has_output_writes = True
            return

        ws_t, cmap_t, imgs_t, is_main = self._get_target_ws(target_sheet)
        if ws_t is None:
            return
        c_idx = self._ensure_col_on_ws(ws_t, cmap_t, col_name, is_main)
        cap_c_idx = self._ensure_col_on_ws(ws_t, cmap_t, cap_col, is_main) if cap_col else None

        if is_vert or (not is_main):
            for v_item in values_to_write:
                wr_row = self._resolve_vertical_row(row_ref, ws_t, col_name, c_idx, imgs_t, is_main)
                ws_t.cell(row=wr_row, column=c_idx, value=v_item)
                if cap_c_idx is not None:
                    ws_t.cell(row=wr_row, column=cap_c_idx, value=cap_val)
            self._has_output_writes = True
            return

        eff_row = row_ref if row_ref is not None else (self._setup_row_ref if self._output_only else None)
        if eff_row is not None:
            ws_t.cell(row=eff_row, column=c_idx, value=value)
            if cap_c_idx is not None:
                ws_t.cell(row=eff_row, column=cap_c_idx, value=cap_val)
            self._has_output_writes = True

    def save_image(self, row_ref, col_name, img_path, vertical=False, sheet="", caption_col="", caption=""):
        is_vert = bool(vertical)
        target_sheet = str(sheet or "").strip()
        cap_col = str(caption_col or "").strip()
        cap_val = "" if caption is None else str(caption)

        if not (self.mode == "excel" or self._output_only):
            self.logger.write(f"save_img: '{col_name}' dilewati — isi Output Excel File (output_path) di Settings untuk menempel gambar ke Excel.", "WARN")
            return
        full_img = resolve_local_path(img_path)
        if not full_img or not os.path.isfile(full_img):
            self.logger.write(f"save_img: file gambar '{img_path}' tidak ditemukan untuk kolom '{col_name}'.", "WARN")
            return
        if self._use_excel_com:
            eff_row = row_ref if row_ref is not None else (self._setup_row_ref if self._output_only else None)
            if eff_row is None:
                self.logger.write(f"save_img: '{col_name}' dilewati karena dijalankan di luar baris [LOOP] pada mode Excel bersumber file.", "WARN")
                return
            c_idx = self._ensure_excel_col(col_name)
            self._com_img_writes.append({"row": int(eff_row), "col": int(c_idx), "path": full_img})
            if cap_col:
                cap_c = self._ensure_excel_col(cap_col)
                self._com_cell_writes.append({"row": int(eff_row), "col": int(cap_c), "value": cap_val})
            self.image_cells.add((int(eff_row), int(c_idx)))
            self._has_output_writes = True
            self.logger.write(f"Gambar dimasukkan ke kolom Excel '{col_name}' (baris {eff_row}) <- {to_display_path(full_img)}", "EXCEL")
            return

        ws_t, cmap_t, imgs_t, is_main = self._get_target_ws(target_sheet)
        if ws_t is None:
            return
        c_idx = self._ensure_col_on_ws(ws_t, cmap_t, col_name, is_main)
        cap_c_idx = self._ensure_col_on_ws(ws_t, cmap_t, cap_col, is_main) if cap_col else None

        if is_vert or (not is_main):
            eff_row = self._resolve_vertical_row(row_ref, ws_t, col_name, c_idx, imgs_t, is_main)
        else:
            eff_row = row_ref if row_ref is not None else (self._setup_row_ref if self._output_only else None)
            if eff_row is None:
                self.logger.write(f"save_img: '{col_name}' dilewati karena dijalankan di luar baris [LOOP] pada mode Excel bersumber file.", "WARN")
                return

        col_letter = openpyxl.utils.get_column_letter(c_idx)
        try:
            xl_img = XLImage(full_img)
            xl_img.width = 240
            xl_img.height = 145
            ws_t.add_image(xl_img, f"{col_letter}{eff_row}")
            ws_t.row_dimensions[eff_row].height = max(ws_t.row_dimensions[eff_row].height or 18, 112)
            ws_t.column_dimensions[col_letter].width = max(ws_t.column_dimensions[col_letter].width or 14, 34)
        except Exception:
            ws_t.cell(row=eff_row, column=c_idx, value=to_display_path(full_img))
        if cap_c_idx is not None:
            ws_t.cell(row=eff_row, column=cap_c_idx, value=cap_val)
        imgs_t.add((int(eff_row), int(c_idx)))
        self._has_output_writes = True
        sh_lbl = f" [Sheet: {ws_t.title}]" if not is_main else ""
        self.logger.write(f"Gambar dimasukkan ke kolom Excel '{col_name}' (baris {eff_row}){sh_lbl} <- {to_display_path(full_img)}", "EXCEL")

    def append_subfile_rows(self, sheet_name, rows_list):
        if not rows_list:
            return
        self.subfile_rows.setdefault(sheet_name or "Subfile_Data", []).extend(rows_list)

    def flush(self, summary_stats=None):
        if self.mode == "excel" and self._use_excel_com:
            sf_payload = []
            for sh_name, rlist in self.subfile_rows.items():
                if not rlist:
                    continue
                cols = list(rlist[0].keys())
                sf_payload.append({
                    "name": sh_name,
                    "cols": cols,
                    "rows": [[row_d.get(cn, "") for cn in cols] for row_d in rlist],
                })
            sum_rows = []
            if summary_stats and str(self.headers.get("generate_summary_sheet", "yes")).lower() == "yes":
                sum_rows = [
                    ["RPA AS/400 Execution Summary", ""],
                    ["Waktu Selesai", time.strftime("%Y-%m-%d %H:%M:%S")],
                    ["Nama Modul", summary_stats.get("run_name", "")],
                    ["Sesi PC5250", summary_stats.get("session", "")],
                    ["Total Diproses", summary_stats.get("processed", 0)],
                    ["Berhasil", summary_stats.get("success", 0)],
                    ["Gagal", summary_stats.get("failed", 0)],
                    ["Dilewati (Skip)", summary_stats.get("skipped", 0)],
                    ["Total Step Dijalankan", f'{summary_stats.get("executed_steps", 0)} (Planned: {summary_stats.get("total_steps", 0)})'],
                    ["Durasi (detik)", summary_stats.get("duration_sec", 0)],
                ]
            has_changes = bool(self._com_new_headers or self._com_cell_writes or self._com_img_writes or sf_payload or sum_rows or (self.out_path and self.out_path.lower() != self.src_path.lower()))
            if has_changes:
                res = excel_com_write_workbook(self.src_path, self.out_path, {
                    "sheet_name": self._com_sheet_name,
                    "new_headers": self._com_new_headers,
                    "cell_writes": self._com_cell_writes,
                    "img_writes": self._com_img_writes,
                    "subfile_sheets": sf_payload,
                    "summary_rows": sum_rows,
                    "summary_position": str(self.headers.get("summary_position", "last")).lower(),
                })
                if res.get("status") != "OK":
                    raise RuntimeError(res.get("msg", "Gagal menyimpan file Excel via Microsoft Excel COM."))
                self._com_new_headers.clear()
                self._com_cell_writes.clear()
                self._com_img_writes.clear()
                self.subfile_rows.clear()
                if self.out_path and os.path.isfile(self.out_path):
                    self.src_path = self.out_path
                self.logger.write(f"Hasil Excel disimpan via Microsoft Excel COM -> {to_display_path(self.out_path)}", "INFO")
            return
        if (self.mode == "excel" or self._output_only) and self.wb is not None and self.out_path:
            if self._output_only and not self._has_output_writes and not self.subfile_rows and self.mode == "none":
                return
            for sh_name, rlist in self.subfile_rows.items():
                if not rlist:
                    continue
                ws_sf = self.wb[sh_name] if sh_name in self.wb.sheetnames else self.wb.create_sheet(title=sh_name)
                cols = list(rlist[0].keys())
                if ws_sf.max_row == 1 and ws_sf.cell(1, 1).value is None:
                    for ci, cn in enumerate(cols, 1):
                        c = ws_sf.cell(1, ci, cn)
                        c.font = Font(bold=True, color="FFFFFF")
                        c.fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
                for row_d in rlist:
                    ws_sf.append([row_d.get(cn, "") for cn in cols])

            if summary_stats and str(self.headers.get("generate_summary_sheet", "yes")).lower() == "yes":
                self._write_summary_sheet(summary_stats)

            os.makedirs(os.path.dirname(self.out_path) or ".", exist_ok=True)
            tmp_xlsx = f"{self.out_path}.{os.getpid()}.tmp.xlsx"
            try:
                self.wb.save(tmp_xlsx)
                os.replace(tmp_xlsx, self.out_path)
            except Exception:
                if os.path.exists(tmp_xlsx):
                    try:
                        os.remove(tmp_xlsx)
                    except Exception:
                        pass
                raise
            self.subfile_rows.clear()
            if self._output_only:
                self.logger.write(f"File output Excel berhasil disimpan -> {to_display_path(self.out_path)}", "EXCEL")

        elif self.mode == "csv" and self.out_path and self.csv_data:
            os.makedirs(os.path.dirname(self.out_path) or ".", exist_ok=True)
            tmp_csv = f"{self.out_path}.{os.getpid()}.tmp"
            try:
                with open(tmp_csv, "w", encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=self.csv_headers)
                    w.writeheader()
                    w.writerows(self.csv_data)
                os.replace(tmp_csv, self.out_path)
            except Exception:
                if os.path.exists(tmp_csv):
                    try:
                        os.remove(tmp_csv)
                    except Exception:
                        pass
                raise

        elif self.mode == "txt" and self.out_path and self.csv_data:
            os.makedirs(os.path.dirname(self.out_path) or ".", exist_ok=True)
            tmp_txt = f"{self.out_path}.{os.getpid()}.tmp"
            try:
                with open(tmp_txt, "w", encoding="utf-8") as f:
                    for d in self.csv_data:
                        f.write(" | ".join(str(v) for v in d.values()) + "\n")
                os.replace(tmp_txt, self.out_path)
            except Exception:
                if os.path.exists(tmp_txt):
                    try:
                        os.remove(tmp_txt)
                    except Exception:
                        pass
                raise

    def _write_summary_sheet(self, stats):
        if "Summary" in self.wb.sheetnames:
            del self.wb["Summary"]
        pos = 0 if str(self.headers.get("summary_position", "last")).lower() == "first" else len(self.wb.sheetnames)
        ws = self.wb.create_sheet(title="Summary", index=pos)
        rows = [
            ("RPA AS/400 Execution Summary", ""),
            ("Waktu Selesai", time.strftime("%Y-%m-%d %H:%M:%S")),
            ("Nama Modul", stats.get("run_name", "")),
            ("Sesi PC5250", stats.get("session", "")),
            ("Total Diproses", stats.get("processed", 0)),
            ("Berhasil", stats.get("success", 0)),
            ("Gagal", stats.get("failed", 0)),
            ("Dilewati (Skip)", stats.get("skipped", 0)),
            ("Total Step Dijalankan", f'{stats.get("executed_steps", 0)} (Planned: {stats.get("total_steps", 0)})'),
            ("Durasi (detik)", stats.get("duration_sec", 0)),
        ]
        for idx, (k, v) in enumerate(rows, 1):
            c1, c2 = ws.cell(idx, 1, k), ws.cell(idx, 2, v)
            if idx == 1:
                c1.font = Font(bold=True, size=12, color="FFFFFF")
                c1.fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
                c2.fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
            else:
                c1.font = Font(bold=True)
                c2.alignment = Alignment(horizontal="left")
        ws.column_dimensions["A"].width = 24
        ws.column_dimensions["B"].width = 34

    def close(self):
        if self.wb is not None:
            try:
                self.wb.close()
            except Exception:
                pass
            self.wb = None


# ==============================================================================
# 7. ORKESTRATOR UTAMA RPA ENGINE (NEW DSL + STEP-LEVEL PAUSE + DEBUG VARS)
# ==============================================================================

class RPAEngine:
    def __init__(
        self,
        cfg,
        debug_vars_path=None,
        debug_mode=False,
        debug_state_path=None,
        debug_cmd_path=None,
        monitor_state_path=None,
    ):
        self.cfg = cfg
        self.headers = cfg.get("headers") or {}
        self.debug_vars_path = debug_vars_path
        self.debug_mode = bool(debug_mode)
        self.debug_state_path = debug_state_path
        self.debug_cmd_path = debug_cmd_path
        self.monitor_state_path = monitor_state_path
        self.step_over_mode = False
        self._last_debug_seq = 0
        self.logger = EngineLogger(self.headers.get("log_dir"))
        self.safety = SafetyMonitor(self.headers, self.logger)
        self.bridge = PcommBridge(self.headers, self.logger)
        self.store = DataStore(self.headers, self.logger)
        self.tables = {}
        self.auth_map = {}
        self.vars = {
            "ROW_INDEX": 0, "TIMESTAMP": "", "AUTH_PROFILE": "", "AUTH_USER": "", "AUTH_PASS": "",
            "FILL_OK": True, "FILL_REASON": "OK",
            "READ_OK": True, "READ_REASON": "OK",
            "WAIT_OK": True, "WAIT_MATCHED": "", "WAIT_REASON": "OK",
            "SCREEN_READY": True, "OIA_CODE": 0, "OIA_STATUS": "READY",
            "LAST_LINE24": "", "LAST_SNAP_IMG": "", "LAST_ERR_IMG": "",
            "LAST_DUMP_FILE": "", "LAST_ZIP_FILE": "",
            "LOG_FILE": to_display_path(self.logger.log_file),
            "OUTPUT_FILE": to_display_path(self.store.out_path) if self.store.out_path else "",
            "SUBFILE_COUNT": 0, "LOOKUP_OK": False, "HAS_ERROR": False,
            "MONITOR_LOOP": 0, "MONITOR_ELAPSED": 0.0,
            "MAIL_OK": True, "MAIL_REASON": "OK", "MAIL_ATTACH_COUNT": 0,
            "CURSOR_OK": True, "CURSOR_REASON": "OK", "CURSOR_ROW": 0, "CURSOR_COL": 0, "LAST_MARK_COUNT": 0,
            "SUMMARY_TEXT": "", "SUMMARY_FILE": "",
            "TOTAL_ROWS": 0, "PROCESSED_COUNT": 0, "SUCCESS_COUNT": 0, "FAIL_COUNT": 0, "SKIP_COUNT": 0,
            "TOTAL_STEPS": 0, "EXECUTED_STEPS": 0, "DURATION_SEC": 0.0,
            "FOUND_ROW": 0, "FOUND_COL": 0, "LAST_BEFORE_IMG": "", "LAST_AFTER_IMG": "",
            "LAST_TRACE_FILE": "", "TRACE_FRAME_COUNT": 0,
        }
        self.current_row_ref = None
        self.artifacts = []
        self.dump_files = []
        self.error_files = []
        self.snap_files = []
        self._active_marks = []
        self._marks_consumed = False
        self.success_count = 0
        self.fail_count = 0
        self.skip_count = 0
        self._run_start_epoch = time.time()
        self._total_rows_loaded = 0
        self.planned_setup_steps = 0
        self.planned_loop_steps = 0
        self.planned_end_steps = 0
        self.global_step_total = 0
        self.global_step_done = 0
        self.executed_steps_total = 0
        self.summary_file_path = ""
        self.screen_trace = None
        self.trace_file_path = ""
        if is_screen_trace_enabled(self.headers):
            rname_t = self.headers.get("run_name") or self.cfg.get("name") or "RPA_Run"
            max_fr = self.headers.get("screen_trace_max_frames", "5000")
            self.screen_trace = ScreenTraceLogger(
                self.headers.get("screen_trace_dir", os.path.join("logs", "screen_trace")),
                module_name=rname_t,
                session_name=self.headers.get("session", "A"),
                max_frames=max_fr,
            )
            self.trace_file_path = self.screen_trace.trace_file
            self.vars["LAST_TRACE_FILE"] = to_display_path(self.trace_file_path)
            self.artifacts.append(self.trace_file_path)
        self.sql_sessions = SqlSessionManager()
        self._sql_group_plan = {}
        self.temp_store = TempDataStore()
        self._step_temp_names = assign_step_temp_names(self.cfg)
        self._mon_state_cache = {"active": False}
        self._step_telemetry = {
            "step_section": "",
            "step_index": 0,
            "step_total": 0,
            "step_label": "",
            "global_step_done": 0,
            "global_step_total": 0,
            "global_step_pct": 0,
            "executed_steps": 0,
            "summary_text": "",
            "summary_file": "",
            "trace_file": to_display_path(self.trace_file_path) if self.trace_file_path else "",
            "trace_frames": 0,
        }

    @staticmethod
    def _count_active_steps(steps):
        return sum(1 for x in (steps or []) if not x.get("disabled"))

    @staticmethod
    def _write_json_atomic(path, payload):
        if not path:
            return
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, default=str)
            os.replace(tmp, path)
        except Exception:
            pass

    def _flush_live_state(self):
        if not self.monitor_state_path:
            return
        payload = dict(self._mon_state_cache)
        payload.update(self._step_telemetry)
        payload["updated_at"] = time.strftime("%H:%M:%S")
        payload["updated_epoch"] = time.time()
        payload["line24"] = self.vars.get("LAST_LINE24", "")
        payload["session"] = self.bridge.session_name
        self._write_json_atomic(self.monitor_state_path, payload)

    def _update_monitor_state(self, active, **kwargs):
        self._mon_state_cache = {"active": bool(active)}
        self._mon_state_cache.update(kwargs)
        self._flush_live_state()

    def _calc_global_step_pct(self):
        tot = int(getattr(self, "global_step_total", 0) or 0)
        done = int(getattr(self, "global_step_done", 0) or 0)
        ex = int(getattr(self, "executed_steps_total", 0) or 0)
        if tot <= 0:
            return 100 if ex > 0 else 0
        return min(100, max(0, int(round((done / tot) * 100))))

    def _sync_global_step_telemetry(self, sec_lbl=None, step_idx=None, step_total=None, label=None):
        if not hasattr(self, "_step_telemetry") or not isinstance(self._step_telemetry, dict):
            self._step_telemetry = {}
        if sec_lbl is not None:
            self._step_telemetry["step_section"] = sec_lbl
        if step_idx is not None:
            self._step_telemetry["step_index"] = int(step_idx)
        if step_total is not None:
            self._step_telemetry["step_total"] = int(step_total)
        if label is not None:
            self._step_telemetry["step_label"] = str(label)[:90]
        self._step_telemetry["global_step_done"] = int(getattr(self, "global_step_done", 0) or 0)
        self._step_telemetry["global_step_total"] = int(getattr(self, "global_step_total", 0) or 0)
        self._step_telemetry["global_step_pct"] = self._calc_global_step_pct()
        self._step_telemetry["executed_steps"] = int(getattr(self, "executed_steps_total", 0) or 0)
        self._flush_live_state()

    def _update_step_telemetry(self, path_prefix, step_idx, step_total, step):
        sec = str(path_prefix or "root").split("[", 1)[0].split(".", 1)[0]
        if sec.startswith("sub:"):
            sec_lbl = f"SUB:{sec[4:]}"
        else:
            sec_lbl = sec.upper()
        summary = self._step_brief_summary(step)
        t = step.get("type", "")
        lbl = f"{t}: {summary}" if summary else t
        self._sync_global_step_telemetry(sec_lbl=sec_lbl, step_idx=step_idx, step_total=step_total, label=lbl)

    def _build_summary_text(self, dur_sec=None):
        dur = round(time.time() - self._run_start_epoch, 1) if dur_sec is None else round(float(dur_sec), 1)
        processed = self.success_count + self.fail_count
        rname = str(self.headers.get("run_name") or self.cfg.get("name", "") or "RPA_Run")
        sess = str(self.bridge.session_name or self.headers.get("session", "A") or "A")
        mode_lbl = str(self.store.mode or "none").upper()
        out_disp = to_display_path(self.store.out_path) if self.store.out_path else "-"
        lines = [
            "========================================",
            "RPA AS/400 EXECUTION SUMMARY",
            "========================================",
            f"Modul            : {rname}",
            f"Sesi 5250        : {sess} (Mode: {mode_lbl})",
            f"Waktu Selesai    : {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Durasi           : {dur} detik",
            "----------------------------------------",
        ]
        if self.store.mode != "none":
            lines.extend([
                f"Total Data       : {self._total_rows_loaded} baris",
                f"Diproses         : {processed} baris",
                f"  - Sukses       : {self.success_count}",
                f"  - Gagal        : {self.fail_count}",
                f"  - Dilewati     : {self.skip_count}",
            ])
        else:
            lines.append("Data Loop        : Mode None (Tanpa Loop Data)")
        lines.append(
            f"Total Step       : {self.executed_steps_total} dijalankan"
            + (f" ({self.global_step_done}/{self.global_step_total} planned)" if self.global_step_total > 0 else "")
        )
        if out_disp and out_disp != "-":
            lines.append(f"Output File      : {out_disp}")
        lines.append("========================================")
        return "\n".join(lines)

    def _refresh_summary_vars(self, t0=None, write_file=False):
        base_t0 = self._run_start_epoch if t0 is None else t0
        dur = round(time.time() - base_t0, 1)
        processed = self.success_count + self.fail_count
        self.vars["TOTAL_ROWS"] = int(self._total_rows_loaded)
        self.vars["PROCESSED_COUNT"] = int(processed)
        self.vars["SUCCESS_COUNT"] = int(self.success_count)
        self.vars["FAIL_COUNT"] = int(self.fail_count)
        self.vars["SKIP_COUNT"] = int(self.skip_count)
        self.vars["TOTAL_STEPS"] = int(self.global_step_total)
        self.vars["EXECUTED_STEPS"] = int(self.executed_steps_total)
        self.vars["DURATION_SEC"] = dur
        txt = self._build_summary_text(dur)
        self.vars["SUMMARY_TEXT"] = txt
        self._step_telemetry["summary_text"] = txt
        if write_file:
            try:
                if self.summary_file_path:
                    spath = self.summary_file_path
                    os.makedirs(os.path.dirname(spath) or ".", exist_ok=True)
                else:
                    log_dir = resolve_local_path(self.headers.get("log_dir") or os.path.join("logs", "activity"))
                    os.makedirs(log_dir, exist_ok=True)
                    rname = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(self.headers.get("run_name") or self.cfg.get("name") or "RPA_Run"))
                    spath = os.path.join(log_dir, f"summary_{rname}_{time.strftime('%Y%m%d_%H%M%S')}.txt")
                with open(spath, "w", encoding="utf-8") as sf:
                    sf.write(txt + "\n")
                self.summary_file_path = spath
                disp = to_display_path(spath)
                self.vars["SUMMARY_FILE"] = disp
                self._step_telemetry["summary_file"] = disp
                if spath not in self.artifacts:
                    self.artifacts.append(spath)
            except Exception as se:
                self.logger.write(f"Gagal menulis file summary text: {se}", "WARN")
        self._flush_live_state()
        return txt

    def _step_brief_summary(self, step):
        t = step.get("type", "")
        if t == "fill":
            return f'"{step.get("label", "")}"'
        if t == "fill_row":
            return f'"{step.get("match", "")}"'
        if t in ("if", "while", "do_while"):
            return str(step.get("cond", ""))[:60]
        if t == "press":
            return str(step.get("key", "ENTER"))
        if t == "wait_text":
            return f'"{step.get("text", "")}"'
        if t == "log":
            return str(step.get("msg", ""))[:50]
        if t == "call":
            return str(step.get("sub", ""))
        if t == "lookup":
            return f'[{step.get("table", "")}]'
        if t in ("read", "read_near", "var", "ask"):
            return f'[{step.get("var", "")}]'
        if t == "send_email":
            return f'-> {step.get("to", "")} ({step.get("action", "send")})'
        if t == "tcp_send":
            ep = step.get("profile") or f'{step.get("host", "")}:{step.get("port", "")}'
            return f'TCP {ep}'
        if t == "http_req":
            return f'{step.get("method", "GET")} {str(step.get("url", ""))[:40]}'
        if t == "mft_sftp":
            return f'{step.get("mode", "send_wait")} {step.get("wait_pattern") or step.get("local_in", "")}'
        if t == "sql_exec":
            sm = str(step.get("mode", "query") or "query").upper()
            if sm in ("TX", "TRANSACTION"):
                return f'SQL TX {str(step.get("tx_action", "begin") or "begin").upper()} ({step.get("profile") or "inline"})'
            sq = " ".join(str(step.get("sql", "") or "").split())[:42]
            return f'SQL {sm} {sq}'
        if t == "cl_cmd":
            cc = " ".join(str(step.get("cmd", "") or "").split())[:46]
            return f'CL {cc}'
        if t == "find_data":
            src = str(step.get("source", "") or "").strip()
            srch = str(step.get("search", "") or "")[:34]
            return f'[{src}] "{srch}"'
        if t == "zip_files":
            return f'{step.get("files", "@DUMPS")}'
        if t == "cursor_at":
            return f'({step.get("row", "1")}, {step.get("col", "1")})'
        if t == "cursor_text":
            return f'"{step.get("text", "")}"'
        if t == "mark":
            mm = str(step.get("mode", "field")).lower()
            if mm == "clear":
                return "clear"
            if mm == "coord":
                return f'coord ({step.get("row", 1)},{step.get("col", 1)},{step.get("len", 10)})'
            if mm == "field":
                return f'field "{step.get("target", "")}"'
            return f'text "{step.get("text", "")}"'
        return ""

    def _wait_debug_breakpoint(self, step, step_path):
        if not self.debug_mode:
            return
        is_bp = bool(step.get("breakpoint"))
        if not is_bp and not self.step_over_mode:
            return
        reason = "breakpoint" if is_bp else "step_over"
        summary = self._step_brief_summary(step)
        self._save_debug_vars()
        live_lines = []
        try:
            live_lines = self._get_visible_screen_lines()
            if live_lines:
                self.vars["LAST_LINE24"] = live_lines[-1].strip()
        except Exception:
            live_lines = []
        safe_vars = {k: v for k, v in self.vars.items() if not str(k).upper().startswith("AUTH_")}
        self._write_json_atomic(self.debug_state_path, {
            "paused": True,
            "done": False,
            "reason": reason,
            "path": step_path,
            "type": step.get("type", ""),
            "summary": summary,
            "row_index": self.vars.get("ROW_INDEX", 0),
            "timestamp": time.strftime("%H:%M:%S"),
            "screen_lines": live_lines,
            "vars": safe_vars,
        })
        self.logger.write(
            f"Berhenti di {step_path} ({step.get('type', '')}{': ' + summary if summary else ''}) — menunggu aksi Debug (Lanjut / Step Over / Stop)...",
            "BREAKPOINT",
        )
        while True:
            self.safety.check_stop()
            if self.debug_cmd_path and os.path.isfile(self.debug_cmd_path):
                cmd_data = None
                try:
                    with open(self.debug_cmd_path, "r", encoding="utf-8") as cf:
                        cmd_data = json.load(cf)
                except Exception:
                    cmd_data = None
                if isinstance(cmd_data, dict):
                    seq = int(cmd_data.get("seq", 0) or 0)
                    action = str(cmd_data.get("action", "")).strip().lower()
                    if seq > self._last_debug_seq or seq == 0:
                        self._last_debug_seq = max(self._last_debug_seq + 1, seq)
                        try:
                            os.remove(self.debug_cmd_path)
                        except Exception:
                            pass
                        self._write_json_atomic(self.debug_state_path, {
                            "paused": False,
                            "done": False,
                            "reason": action,
                            "path": step_path,
                            "type": step.get("type", ""),
                            "summary": summary,
                            "timestamp": time.strftime("%H:%M:%S"),
                        })
                        if action == "stop":
                            self.logger.write("Debug dihentikan oleh pengguna.", "BREAKPOINT")
                            raise ScriptStopSignal()
                        elif action == "step":
                            self.step_over_mode = True
                            self.logger.write(f"Step Over -> menjalankan {step_path}.", "BREAKPOINT")
                            return
                        else:
                            self.step_over_mode = False
                            self.logger.write(f"Lanjut (Continue) dari {step_path}.", "BREAKPOINT")
                            return
            time.sleep(0.12)

    def _sleep_interruptible(self, sec, label="sleep"):
        rem = max(0.0, float(sec or 0.0))
        paused_total = 0.0
        while rem > 0:
            paused_total += self.safety.check_pause_and_stop(label)
            chunk = min(0.2, rem)
            time.sleep(chunk)
            rem -= chunk
        return paused_total

    def _load_debug_vars(self):
        if not self.debug_vars_path or not os.path.isfile(self.debug_vars_path):
            return
        try:
            with open(self.debug_vars_path, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                for k, v in saved.items():
                    if not str(k).upper().startswith("AUTH_"):
                        self.vars[k] = v
        except Exception:
            pass

    def _save_debug_vars(self):
        if not self.debug_vars_path:
            return
        try:
            os.makedirs(os.path.dirname(self.debug_vars_path) or ".", exist_ok=True)
            safe_dump = {k: v for k, v in self.vars.items() if not str(k).upper().startswith("AUTH_")}
            with open(self.debug_vars_path, "w", encoding="utf-8") as f:
                json.dump(safe_dump, f, indent=2, ensure_ascii=False, default=str)
        except Exception:
            pass

    def _update_oia(self, oia_dict):
        self.vars["SCREEN_READY"] = bool(oia_dict.get("ready", True))
        self.vars["OIA_CODE"] = int(oia_dict.get("code", 0))
        self.vars["OIA_STATUS"] = str(oia_dict.get("status", "READY"))

    def _resolve_active_marks(self, lines, all_fields=None):
        if not getattr(self, "_active_marks", None):
            return []
        flds = all_fields
        need_fields = any(str(m.get("mode", "")).lower() == "field" for m in self._active_marks)
        if need_fields and flds is None:
            try:
                _, flds = self.bridge.get_screen_with_fields()
            except Exception:
                try:
                    flds = (self.bridge.get_screen_color_data() or {}).get("all_fields", [])
                except Exception:
                    flds = []
        resolved = resolve_mark_steps(self._active_marks, lines, all_fields=flds, vars_dict=self.vars)
        self.vars["LAST_MARK_COUNT"] = len(resolved)
        self._marks_consumed = True
        return resolved

    def _auto_clear_consumed_marks(self):
        if getattr(self, "_marks_consumed", False) and getattr(self, "_active_marks", None):
            self._active_marks.clear()
            self._marks_consumed = False

    def _get_visible_screen_lines(self):
        """Ambil teks layar 5250 dengan menyembunyikan seluruh field Non-Display (DSPATR(ND))."""
        if getattr(self.bridge, "connected", True) is False:
            return []
        try:
            cdata = self.bridge.get_screen_color_data()
            if cdata and cdata.get("lines"):
                return strip_hidden_5250_chars(
                    cdata["lines"],
                    all_fields=cdata.get("all_fields"),
                    eab_bytes=cdata.get("eab_bytes"),
                    attr_bytes=cdata.get("attr_bytes"),
                )
        except Exception:
            pass
        return self.bridge.get_screen()

    def _trace_mask_secret(self, text):
        s = str(text or "")
        pwd = str(self.vars.get("AUTH_PASS") or "")
        if len(pwd) >= 2 and pwd in s:
            s = s.replace(pwd, "*" * min(8, len(pwd)))
        return s

    def _trace_step_desc(self, step):
        t = str(step.get("type", "") or "").strip()
        raw_val = str(step.get("value", "") or "")
        lbl_low = str(step.get("label", "") or step.get("match", "") or "").lower()
        is_secret_val = (
            "[AUTH_PASS]" in raw_val.upper()
            or any(tok in lbl_low for tok in ("password", "passwd", "sandi", "pin"))
        )
        if t == "press":
            return f"press: {step.get('key', 'ENTER')}"
        if t == "fill":
            lbl = interpolate_text(step.get("label", ""), self.vars)
            val_disp = "***" if is_secret_val else self._trace_mask_secret(interpolate_text(raw_val, self.vars))
            return f'fill: "{lbl}" = "{val_disp}"'
        if t == "fill_row":
            mt = interpolate_text(step.get("match", ""), self.vars)
            val_disp = "***" if is_secret_val else self._trace_mask_secret(interpolate_text(raw_val, self.vars))
            return f'fill_row: "{mt}" = "{val_disp}"'
        if t == "fill_at":
            val_disp = "***" if is_secret_val else self._trace_mask_secret(interpolate_text(raw_val, self.vars))
            return f'fill_at: ({step.get("row", "")},{step.get("col", "")}) = "{val_disp}"'
        if t == "type":
            val_disp = "***" if is_secret_val else self._trace_mask_secret(interpolate_text(raw_val, self.vars))
            return f'type: "{val_disp}"'
        if t == "type_at":
            val_disp = "***" if is_secret_val else self._trace_mask_secret(interpolate_text(raw_val, self.vars))
            return f'type_at: ({step.get("row", "")},{step.get("col", "")}) = "{val_disp}"'
        if t == "use_auth":
            return f'use_auth: {interpolate_text(step.get("alias", ""), self.vars)}'
        if t == "save":
            val_disp = self._trace_mask_secret(interpolate_text(raw_val, self.vars))
            return f'save: {step.get("col", "STATUS")} = "{val_disp}"'
        return f"{t}: {self._trace_mask_secret(self._step_brief_summary(step))}".strip(": ")

    def _trace_step_status(self, step):
        t = str(step.get("type", "") or "").strip()
        if t in ("fill", "fill_row", "fill_at", "focus"):
            if not self.vars.get("FILL_OK", True):
                return f"FAIL ({self.vars.get('FILL_REASON', 'ERR')})"
        elif t in ("read", "read_near"):
            if not self.vars.get("READ_OK", True):
                return f"FAIL ({self.vars.get('READ_REASON', 'ERR')})"
        elif t == "wait_text":
            if not self.vars.get("WAIT_OK", True):
                return f"TIMEOUT ({self.vars.get('WAIT_REASON', 'TIMEOUT')})"
        elif t in ("cursor_at", "cursor_text"):
            if not self.vars.get("CURSOR_OK", True):
                return f"FAIL ({self.vars.get('CURSOR_REASON', 'ERR')})"
        elif t == "lookup":
            if not self.vars.get("LOOKUP_OK", True):
                return "NOT_FOUND"
        elif t == "send_email":
            if not self.vars.get("MAIL_OK", True):
                return f"FAIL ({self.vars.get('MAIL_REASON', 'ERR')})"
        elif t == "tcp_send":
            if not self.vars.get("TCP_OK", True):
                return f"FAIL ({str(self.vars.get('TCP_ERR', 'ERR'))[:40]})"
        elif t == "http_req":
            if not self.vars.get("HTTP_OK", True):
                return f"HTTP_{self.vars.get('HTTP_STATUS', 0)}"
        elif t == "mft_sftp":
            if not self.vars.get("MFT_OK", True):
                return f"FAIL ({str(self.vars.get('MFT_ERR', 'ERR'))[:40]})"
        elif t == "sql_exec":
            if not self.vars.get("SQL_OK", True):
                return f"FAIL ({str(self.vars.get('SQL_STATE') or self.vars.get('SQL_ERR') or 'ERR')[:40]})"
        elif t == "cl_cmd":
            if not self.vars.get("CL_OK", True):
                return f"FAIL ({str(self.vars.get('CL_MSG_ID') or self.vars.get('CL_ERR') or 'ERR')[:40]})"
        elif t == "find_data":
            if not self.vars.get("FIND_OK", False):
                ferr = str(self.vars.get("FIND_ERR") or "NOT_FOUND")[:40]
                return f"NOT_FOUND ({ferr})" if ferr != "NOT_FOUND" else "NOT_FOUND"
        elif t == "press":
            oia_code = int(self.vars.get("OIA_CODE", 0) or 0)
            if oia_code != 0:
                return f"OIA_INHIBIT({oia_code})"
        return "OK"

    def _trace_record(self, phase, action_desc, section="RUN", step_path="", status="OK", elapsed_ms=0, allow_dedup=False):
        st = getattr(self, "screen_trace", None)
        if not st:
            return
        try:
            if getattr(self.bridge, "connected", True) is False:
                lines = []
            else:
                lines = self._get_visible_screen_lines()
        except Exception:
            try:
                lines = [] if getattr(self.bridge, "connected", True) is False else self.bridge.get_screen()
            except Exception:
                lines = []
        pwd = str(self.vars.get("AUTH_PASS") or "")
        if len(pwd) >= 2 and lines:
            masked_tok = "*" * len(pwd)
            lines = [ln.replace(pwd, masked_tok) if pwd in ln else ln for ln in lines]
        seq = st.record(
            lines,
            action=self._trace_mask_secret(action_desc),
            phase=phase,
            row_index=self.vars.get("ROW_INDEX", 0),
            section=section,
            step_path=step_path,
            status=status,
            elapsed_ms=elapsed_ms,
            session_name=getattr(self.bridge, "session_name", self.headers.get("session", "A")),
            allow_dedup=allow_dedup,
        )
        self.vars["TRACE_FRAME_COUNT"] = int(seq or 0)
        if isinstance(getattr(self, "_step_telemetry", None), dict):
            self._step_telemetry["trace_frames"] = int(seq or 0)

    def _capture_screen(self, is_error=False, mode_override="", tag=""):
        now = time.time()
        ts = time.strftime("%Y%m%d_%H%M%S", time.localtime(now))
        ms = int((now - int(now)) * 1000)
        seq = int(getattr(self, "_snap_seq", 0) or 0) + 1
        self._snap_seq = seq
        r_idx = self.vars.get("ROW_INDEX", 0)
        folder = resolve_local_path(self.headers.get("error_log_dir" if is_error else "capture_log_dir"))
        os.makedirs(folder, exist_ok=True)
        clean_tag = re.sub(r"[^A-Za-z0-9_\-]+", "", str(tag or "").strip().lower())
        tag_part = f"_{clean_tag}" if clean_tag else ""
        base_pfx = "err" if is_error else "snap"
        fname = f"{base_pfx}_row{r_idx}{tag_part}_{ts}_{ms:03d}_{seq:03d}.png"
        target_png = os.path.join(folder, fname)
        bump = 1
        while os.path.exists(target_png):
            bump += 1
            fname = f"{base_pfx}_row{r_idx}{tag_part}_{ts}_{ms:03d}_{seq:03d}_{bump}.png"
            target_png = os.path.join(folder, fname)
        hdr_txt = f"Sesi {self.bridge.session_name} | Row {r_idx} | {time.strftime('%H:%M:%S')}"

        req_mode = str(mode_override or self.headers.get("capture_mode") or "render_color").strip().lower()
        if req_mode not in ("render_color", "render"):
            req_mode = "render_color"

        lines = None
        visible_lines = None
        all_fields = None
        cdata = None
        used_mode = req_mode
        out_p = target_png
        resolved_marks = []

        if req_mode == "render_color":
            try:
                cdata = self.bridge.get_screen_color_data()
                lines = cdata["lines"]
                all_fields = cdata.get("all_fields")
                visible_lines = strip_hidden_5250_chars(
                    lines,
                    all_fields=all_fields,
                    eab_bytes=cdata.get("eab_bytes"),
                    attr_bytes=cdata.get("attr_bytes"),
                )
                if not cdata.get("eab_bytes") and not cdata.get("attr_bytes") and cdata.get("eab_diag"):
                    self.logger.write(f"Info EHLLAPI color plane: {cdata['eab_diag']}", "INFO")
                resolved_marks = self._resolve_active_marks(visible_lines, all_fields=all_fields)
                out_p = render_screen_color_to_png(
                    lines,
                    target_png,
                    all_fields=all_fields,
                    eab_bytes=cdata["eab_bytes"],
                    attr_bytes=cdata.get("attr_bytes"),
                    cursor_pos=cdata["cursor_pos"],
                    header_text=hdr_txt,
                    session_name=self.bridge.session_name,
                    marks=resolved_marks or None,
                )
                used_mode = "render_color"
            except Exception as ce:
                self.logger.write(f"Capture mode 'render_color' gagal ({ce}) -> fallback ke 'render'.", "WARN")
                req_mode = "render"

        if req_mode == "render":
            if visible_lines is None:
                visible_lines = self._get_visible_screen_lines()
            if lines is None:
                lines = visible_lines
            if not resolved_marks and getattr(self, "_active_marks", None):
                resolved_marks = self._resolve_active_marks(visible_lines, all_fields=all_fields)
            out_p = render_screen_to_png(visible_lines, target_png, hdr_txt, marks=resolved_marks or None)
            used_mode = "render"

        clean_lines = visible_lines if visible_lines is not None else lines
        if clean_lines:
            self.vars["LAST_LINE24"] = clean_lines[-1].strip()
        disp = to_display_path(out_p)
        self.artifacts.append(out_p)
        mark_tag = f" (+{len(resolved_marks)} mark)" if resolved_marks else ""
        if is_error:
            self.vars["LAST_ERR_IMG"] = disp
            self.vars["HAS_ERROR"] = True
            self.error_files.append(out_p)
            self.logger.write(f"Bukti error [{used_mode}]{mark_tag} disimpan -> {disp}", "SNAP ERROR")
            if str(self.headers.get("dump_text_on_error", "yes")).lower() == "yes" and clean_lines:
                self._dump_screen(clean_lines, f"dump_err_row{r_idx}_{ts}.txt", is_error_dump=True)
        else:
            self.vars["LAST_SNAP_IMG"] = disp
            self.snap_files.append(out_p)
            self.logger.write(f"(Row {r_idx}) Bukti [{used_mode}]{mark_tag} disimpan -> {disp}", "SNAP")
        return disp

    def _dump_screen(self, lines, filename, is_error_dump=False, log_label=""):
        ddir = resolve_local_path(self.headers.get("dump_log_dir", os.path.join("logs", "dumps")))
        os.makedirs(ddir, exist_ok=True)
        out_p = os.path.join(ddir, os.path.basename(filename))
        tmp_p = out_p + ".tmp"
        with open(tmp_p, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(tmp_p, out_p)
        disp = to_display_path(out_p)
        self.vars["LAST_DUMP_FILE"] = disp
        self.artifacts.append(out_p)
        self.dump_files.append(out_p)
        if is_error_dump:
            self.error_files.append(out_p)
        msg = f"{log_label} -> {disp}" if log_label else f"Dump teks layar -> {disp}"
        self.logger.write(msg, "DUMP")
        return disp

    def _exec_dump(self, step):
        fname = interpolate_text(step.get("file", "dump_row_[ROW_INDEX].txt"), self.vars).strip() or "dump_row_[ROW_INDEX].txt"
        pages_v = str(step.get("pages", "") or "").strip().lower()
        if pages_v not in ("all", "multi", "multi-page", "multipage"):
            lines = self._get_visible_screen_lines()
            self._dump_screen(lines, fname)
            self.vars["DUMP_PAGES"] = 1
            self.vars["DUMP_LINES"] = len(lines)
            self.vars["DUMP_MATCH_COUNT"] = len(lines)
            return

        # Multi-Page Full Dump (Joblog / Spool / Long List)
        rows_raw = interpolate_text(step.get("rows", ""), self.vars).strip()
        r_start, r_end = 1, 999
        if rows_raw:
            try:
                if "-" in rows_raw:
                    p1, p2 = rows_raw.split("-", 1)
                    r_start = max(1, int(p1.strip()))
                    r_end = max(r_start, int(p2.strip()))
                else:
                    r_start = max(1, int(rows_raw))
                    r_end = r_start
            except Exception:
                r_start, r_end = 1, 999

        end_raw = interpolate_text(step.get("end", "Bottom") if step.get("end") is not None else "Bottom", self.vars).strip()
        end_tokens = [tok.strip().lower() for tok in end_raw.split("|") if tok.strip()]

        scroll_key = str(step.get("key", "PAGEDOWN") or "PAGEDOWN").strip().upper()
        if scroll_key not in ("PAGEDOWN", "PAGEUP", "ENTER"):
            scroll_key = "PAGEDOWN"

        max_pages = max(1, min(2000, resolve_int_coord(step.get("max_pages", 100), self.vars, 100)))
        keep_header = str(step.get("keep_header", "yes")).strip().lower() != "no"
        do_dedup = str(step.get("dedup", "yes")).strip().lower() != "no"
        flt_raw = interpolate_text(step.get("filter", ""), self.vars).strip()
        flt_tokens = [tok.strip().lower() for tok in flt_raw.split("|") if tok.strip()]

        header_lines = []
        collected_body = []
        pages_read = 0
        prev_sig = None

        for page in range(1, max_pages + 1):
            self.safety.check_pause_and_stop(f"dump multi-page hal.{page}")
            screen_lines = self._get_visible_screen_lines()
            cur_sig = "\n".join(ln.rstrip() for ln in screen_lines)
            if prev_sig is not None and cur_sig == prev_sig:
                break
            prev_sig = cur_sig

            eff_r2 = min(len(screen_lines), r_end)
            eff_r1 = min(max(1, r_start), max(1, len(screen_lines)))
            if page == 1 and keep_header and eff_r1 > 1:
                header_lines = list(screen_lines[: eff_r1 - 1])

            page_body = list(screen_lines[eff_r1 - 1 : eff_r2])
            while page_body and not page_body[-1].strip():
                page_body.pop()
            if do_dedup and collected_body and page_body:
                max_k = min(6, len(collected_body), len(page_body))
                trim_k = 0
                for k in range(max_k, 0, -1):
                    tail_prev = [ln.rstrip() for ln in collected_body[-k:]]
                    head_curr = [ln.rstrip() for ln in page_body[:k]]
                    if tail_prev == head_curr and any(x.strip() for x in head_curr):
                        trim_k = k
                        break
                if trim_k > 0:
                    page_body = page_body[trim_k:]

            collected_body.extend(page_body)
            pages_read += 1

            full_lower = "\n".join(screen_lines).lower()
            if end_tokens and any(tok in full_lower for tok in end_tokens):
                break
            if page < max_pages:
                t_pk = time.time()
                oia, l24 = self.bridge.press(scroll_key)
                self._update_oia(oia)
                self.vars["LAST_LINE24"] = l24
                self._trace_record(
                    "AFTER",
                    f"dump scroll: {scroll_key} (hal {page + 1})",
                    section="DUMP",
                    step_path="dump:scroll",
                    status="OK" if int((oia or {}).get("code", 0) or 0) == 0 else f"OIA({oia.get('code')})",
                    elapsed_ms=int((time.time() - t_pk) * 1000),
                )

        if flt_tokens:
            body_out = [ln for ln in collected_body if any(tok in ln.lower() for tok in flt_tokens)]
        else:
            body_out = collected_body

        final_lines = header_lines + body_out
        self.vars["DUMP_PAGES"] = pages_read
        self.vars["DUMP_LINES"] = len(final_lines)
        self.vars["DUMP_MATCH_COUNT"] = len(body_out)
        flt_info = f", filter={len(body_out)} cocok" if flt_tokens else ""
        self._dump_screen(
            final_lines,
            fname,
            log_label=f"Dump Multi-Page ({pages_read} hal, {len(final_lines)} baris, key={scroll_key}{flt_info})",
        )

    def _runtime_file_context(self):
        return {
            "dump_files": list(self.dump_files),
            "error_files": list(self.error_files),
            "snap_files": list(self.snap_files),
            "artifacts": list(self.artifacts),
            "log_file": self.logger.log_file,
            "output_file": self.store.out_path or "",
            "run_name": self.headers.get("run_name") or self.cfg.get("name", "RPA_Run"),
        }

    def _flush_store_if_referenced(self, spec_text):
        up = str(spec_text or "").upper()
        needs_flush = any(tok in up for tok in ("@ARTIFACTS", "@EXCEL", "@OUTPUT"))
        if not needs_flush and self.store.out_path:
            out_base = os.path.basename(self.store.out_path).upper()
            if out_base and out_base in up:
                needs_flush = True
        if needs_flush and (self.store.mode != "none" or self.store._output_only):
            try:
                self.store.flush()
                self.logger.write("Auto-flush file hasil sebelum membungkus/melampirkan ke email.", "MAIL")
            except Exception as fe:
                self.logger.write(f"Peringatan auto-flush data: {fe}", "WARN")

    def _exec_zip_files(self, step):
        files_spec = interpolate_text(step.get("files", "@DUMPS"), self.vars)
        out_spec = interpolate_text(step.get("out", ""), self.vars)
        max_mb = float(step.get("max_mb") or 10)
        self._flush_store_if_referenced(files_spec)
        info = prepare_attachments(
            files_spec,
            runtime_ctx=self._runtime_file_context(),
            zip_mode=True,
            zip_name=out_spec,
            max_mb=max_mb,
            mail_pack_dir=self.headers.get("mail_pack_dir", os.path.join("logs", "mail_pack")),
        )
        if info.get("warning"):
            self.logger.write(info["warning"], "WARN")
        zp = info.get("zip_path", "")
        if zp:
            disp = to_display_path(zp)
            self.vars["LAST_ZIP_FILE"] = disp
            self.vars["MAIL_ATTACH_COUNT"] = int(info.get("included_count", 0))
            self.artifacts.append(zp)
            self.logger.write(f"ZIP selesai ({info.get('included_count', 0)} file) -> {disp}", "ZIP")
        else:
            self.vars["LAST_ZIP_FILE"] = ""
            self.vars["MAIL_ATTACH_COUNT"] = 0
            self.logger.write(f"zip_files: tidak ada file yang cocok untuk '{files_spec}'.", "WARN")

    def _exec_send_email(self, step):
        self._refresh_summary_vars(write_file=True)
        prof_alias = interpolate_text(step.get("profile", "") or self.headers.get("mail_profile", ""), self.vars).strip()
        to_val = interpolate_text(step.get("to", ""), self.vars).strip()
        cc_val = interpolate_text(step.get("cc", ""), self.vars).strip()
        bcc_val = interpolate_text(step.get("bcc", ""), self.vars).strip()
        subj_val = interpolate_text(step.get("subject", ""), self.vars).strip()
        body_val = expand_text_newlines(interpolate_text(step.get("body", ""), self.vars))
        attach_spec = interpolate_text(step.get("attach", ""), self.vars).strip()
        zip_mode = str(step.get("zip", "yes")).strip().lower() == "yes"
        zip_name = interpolate_text(step.get("zip_name", ""), self.vars).strip()
        only_if = str(step.get("only_if_files", "no")).strip().lower() == "yes"
        action = str(step.get("action", "send")).strip().lower()

        prof = get_mail_profile(prof_alias)
        default_max_mb = float((prof or {}).get("max_mb") or 10)
        try:
            max_mb = float(step.get("max_mb") or default_max_mb)
        except Exception:
            max_mb = default_max_mb

        final_files = []
        if attach_spec:
            self._flush_store_if_referenced(attach_spec)
            att_info = prepare_attachments(
                attach_spec,
                runtime_ctx=self._runtime_file_context(),
                zip_mode=zip_mode,
                zip_name=zip_name,
                max_mb=max_mb,
                mail_pack_dir=self.headers.get("mail_pack_dir", os.path.join("logs", "mail_pack")),
            )
            if att_info.get("warning"):
                self.logger.write(att_info["warning"], "WARN")
                body_val = (body_val.rstrip() + "\n\n[Catatan Lampiran]: " + att_info["warning"]) if body_val.strip() else att_info["warning"]
            if att_info.get("zip_path"):
                self.vars["LAST_ZIP_FILE"] = to_display_path(att_info["zip_path"])
                self.artifacts.append(att_info["zip_path"])
            final_files = att_info.get("files") or []
            self.vars["MAIL_ATTACH_COUNT"] = int(att_info.get("included_count", 0))
            if only_if and not final_files:
                self.vars["MAIL_OK"] = True
                self.vars["MAIL_REASON"] = "SKIPPED_NO_FILES"
                self.logger.write(f"send_email dilewati (only_if_files=yes & tidak ada file untuk '{attach_spec}').", "MAIL")
                return
        else:
            self.vars["MAIL_ATTACH_COUNT"] = 0
            if only_if:
                self.vars["MAIL_OK"] = True
                self.vars["MAIL_REASON"] = "SKIPPED_NO_FILES"
                self.logger.write("send_email dilewati (only_if_files=yes & attach kosong).", "MAIL")
                return

        ok, reason = send_email_owa(
            profile_alias=prof_alias,
            to_addrs=to_val,
            subject=subj_val,
            body=body_val,
            cc_addrs=cc_val,
            bcc_addrs=bcc_val,
            attachments=final_files,
            action=action,
            logger=self.logger,
        )
        self.vars["MAIL_OK"] = bool(ok)
        self.vars["MAIL_REASON"] = str(reason)
        if not ok:
            self.logger.write(f"Gagal kirim email OWA ({prof_alias or 'DEFAULT'}): {reason}", "WARN")

    def _get_auth_vault_for_integration(self):
        if getattr(self, "auth_map", None):
            return self.auth_map
        ap = self.headers.get("auth_path", "")
        full_ap = resolve_local_path(ap) if ap else ""
        if full_ap and os.path.isfile(full_ap):
            try:
                self.auth_map = load_auth_vault(full_ap)
            except Exception:
                self.auth_map = {}
        return getattr(self, "auth_map", {}) or {}

    def _ingest_step_temp_dataset(self, step_type, step, res):
        if not getattr(self, "temp_store", None) or not isinstance(res, dict):
            return
        ds_name = (self._step_temp_names or {}).get(id(step)) or str(step.get("temp_name", "") or "").strip()
        try:
            ingest_integration_result_to_temp_store(
                self.temp_store,
                step_type,
                ds_name,
                res,
                logger=self.logger,
            )
        except Exception as te:
            self.logger.write(f"[TEMP STORE] Gagal menyimpan dataset '{ds_name}': {te}", "WARN")

    def _exec_tcp_send(self, step):
        res = execute_tcp_send(step, self.vars, logger=self.logger)
        self._ingest_step_temp_dataset("tcp_send", step, res)
        self.vars.update(res.get("vars") or {})

    def _exec_http_req(self, step):
        res = execute_http_request(step, self.vars, auth_vault=self._get_auth_vault_for_integration(), logger=self.logger)
        self._ingest_step_temp_dataset("http_req", step, res)
        self.vars.update(res.get("vars") or {})

    def _exec_mft_sftp(self, step):
        res = execute_mft_sftp(
            step,
            self.vars,
            auth_vault=self._get_auth_vault_for_integration(),
            safety=self.safety,
            logger=self.logger,
        )
        self._ingest_step_temp_dataset("mft_sftp", step, res)
        self.vars.update(res.get("vars") or {})
        out_f = (res.get("vars") or {}).get("MFT_OUT_FILE", "")
        if out_f and os.path.isfile(out_f) and out_f not in self.artifacts:
            self.artifacts.append(out_f)
        ready_f = (res.get("vars") or {}).get("MFT_READY_PATH", "")
        if ready_f and os.path.isfile(ready_f) and ready_f not in self.artifacts:
            self.artifacts.append(ready_f)

    def _build_sql_group_plan(self, steps_list):
        """Pre-scans a section's step tree so named SQL Groups know exact card count (1..N) and commit/rollback scope."""
        grouped = {}
        has_explicit = set()

        def _walk(lst):
            for st in (lst or []):
                if not isinstance(st, dict) or st.get("disabled"):
                    continue
                tp = st.get("type")
                if tp == "sql_exec":
                    grp = str(st.get("sql_group", "") or "").strip()
                    if grp:
                        gk = grp.upper()
                        sm = str(st.get("mode", "query") or "query").strip().lower()
                        if sm in ("tx", "group", "transaction", "trans"):
                            has_explicit.add(gk)
                        else:
                            grouped.setdefault(gk, []).append((id(st), grp))
                elif tp == "if":
                    _walk(st.get("thenSteps"))
                    _walk(st.get("elseSteps"))
                elif tp in ("while", "do_while", "for_each"):
                    _walk(st.get("bodySteps"))

        _walk(steps_list)
        plan = {}
        for gk, items in grouped.items():
            tot = len(items)
            exp = gk in has_explicit
            for idx, (sid, orig_name) in enumerate(items, start=1):
                plan[sid] = {
                    "name": orig_name,
                    "index": idx,
                    "total": tot,
                    "is_first": (idx == 1),
                    "is_last": (idx == tot),
                    "has_explicit_control": exp,
                }
        return plan

    def _exec_sql_exec(self, step):
        gmeta = (self._sql_group_plan or {}).get(id(step))
        res = execute_sql_step(
            step,
            self.vars,
            auth_vault=self._get_auth_vault_for_integration(),
            session_mgr=self.sql_sessions,
            logger=self.logger,
            group_meta=gmeta,
        )
        sm = str(step.get("mode", "query") or "query").strip().lower()
        if sm not in ("tx", "transaction", "group"):
            self._ingest_step_temp_dataset("sql_exec", step, res)
        self.vars.update(res.get("vars") or {})
        exp_f = (res.get("vars") or {}).get("SQL_EXPORT_FILE", "")
        if exp_f and os.path.isfile(exp_f) and exp_f not in self.artifacts:
            self.artifacts.append(exp_f)

    def _exec_cl_cmd(self, step):
        res = execute_cl_cmd_step(
            step,
            self.vars,
            auth_vault=self._get_auth_vault_for_integration(),
            is_live_test=False,
            logger=self.logger,
        )
        self._ingest_step_temp_dataset("cl_cmd", step, res)
        self.vars.update(res.get("vars") or {})
        exp_f = (res.get("vars") or {}).get("CL_EXPORT_FILE", "")
        if exp_f and os.path.isfile(exp_f) and exp_f not in self.artifacts:
            self.artifacts.append(exp_f)

    def _exec_find_data(self, step):
        res = execute_find_data_step(
            step,
            self.vars,
            temp_store=self.temp_store,
            logger=self.logger,
        )
        self.vars.update(res.get("vars") or {})

    def _parse_timeout_sec(self, val):
        s = str(val or "10s").strip().lower()
        if any(s.endswith(suf) for suf in ("ms", "s", "m", "h", "d")):
            return max(0.2, parse_duration_sec(s, 10.0))
        try:
            num = float(s)
        except Exception:
            return 10.0
        return (num / 1000.0) if num > 120 else max(0.2, num)

    def _exec_wait_text(self, step):
        target_raw = interpolate_text(step.get("text", ""), self.vars)
        targets = [t.strip() for t in target_raw.split("|") if t.strip()]
        w_mode = str(step.get("mode", "appear") or "appear").strip().lower()
        tmo_sec = self._parse_timeout_sec(step.get("timeout", "10s"))
        deadline = time.time() + tmo_sec
        self.vars["WAIT_OK"] = False
        self.vars["WAIT_MATCHED"] = ""

        while True:
            paused_dur = self.safety.check_pause_and_stop("wait_text")
            if paused_dur > 0:
                deadline += paused_dur  # Bekukan jam timeout selama PAUSE
            lines = normalize_5250_lines(self.bridge.get_screen())
            self.vars["LAST_LINE24"] = lines[-1].strip() if lines else ""
            scr_clean = "\n".join(lines)
            scr_lower = scr_clean.lower()
            found_tg = ""
            for tg in targets:
                matched = tg.lower() in scr_lower
                if not matched and len(tg.split()) >= 2:
                    pat = compile_flex_search_pattern(tg, case_sensitive=False)
                    matched = bool(pat and pat.search(scr_clean))
                if matched:
                    found_tg = tg
                    break
            if w_mode == "disappear":
                if not found_tg:
                    self.vars["WAIT_OK"] = True
                    self.vars["WAIT_MATCHED"] = ""
                    self.vars["WAIT_REASON"] = "OK"
                    return
                if time.time() >= deadline:
                    self.vars["WAIT_MATCHED"] = found_tg
                    self.vars["WAIT_REASON"] = f"TIMEOUT_DISAPPEAR_{step.get('timeout', '10s')}"
                    self.logger.write(f"wait_text (disappear) timeout ({tmo_sec:.1f}s), teks masih ada: '{found_tg}'", "WARN")
                    return
            else:
                if found_tg:
                    self.vars["WAIT_OK"] = True
                    self.vars["WAIT_MATCHED"] = found_tg
                    self.vars["WAIT_REASON"] = "OK"
                    return
                if time.time() >= deadline:
                    self.vars["WAIT_REASON"] = f"TIMEOUT_{step.get('timeout', '10s')}"
                    self.logger.write(f"wait_text timeout ({tmo_sec:.1f}s) menunggu: '{target_raw}'", "WARN")
                    return
            time.sleep(0.2)

    def _exec_optional_then_press(self, s, ok):
        tp = str(s.get("then_press", "") or "").strip().upper()
        if ok and tp:
            self._auto_clear_consumed_marks()
            oia, l24 = self.bridge.press(tp)
            self._update_oia(oia)
            self.vars["LAST_LINE24"] = l24
            self.logger.write(f"Then Press otomatis: {tp}", "INFO")

    def _exec_read_subfile(self, step):
        r_range = interpolate_text(str(step.get("rows", "8-18")), self.vars).strip() or "8-18"
        if "-" in r_range:
            p1, p2 = r_range.split("-", 1)
            r1, r2 = max(1, int(p1.strip())), max(1, int(p2.strip()))
        else:
            r1 = r2 = max(1, int(r_range))
        if r2 < r1:
            r1, r2 = r2, r1
        col_defs = []
        for part in str(step.get("cols", "")).split("|"):
            if "=" in part:
                cn, rng = part.split("=", 1)
                rng_s = rng.strip()
                if "-" in rng_s:
                    c1, c2 = [int(x.strip()) for x in rng_s.split("-", 1)]
                else:
                    c1 = c2 = int(rng_s)
                col_defs.append((cn.strip(), max(0, c1 - 1), max(c1, c2)))
        end_raw = interpolate_text(step.get("end_text", "Bottom"), self.vars).strip()
        end_tokens = [tok.strip().lower() for tok in end_raw.split("|") if tok.strip()]
        max_pages = max(1, resolve_int_coord(step.get("max_pages", 50), self.vars, 50))
        out_sheet = interpolate_text(step.get("out_sheet", "Subfile_Data"), self.vars)
        out_file_raw = interpolate_text(step.get("out_file", ""), self.vars).strip()
        tag_raw = interpolate_text(step.get("tag", ""), self.vars)
        tag_dict = {}
        if "=" in tag_raw:
            tk, tv = tag_raw.split("=", 1)
            tag_dict[tk.strip()] = tv.strip()

        collected = []
        prev_sig = None
        for page in range(1, max_pages + 1):
            self.safety.check_pause_and_stop(f"read_subfile hal.{page}")
            lines = self.bridge.get_screen()
            eff_r1 = max(1, r1)
            eff_r2 = min(len(lines), r2)
            cur_sig = "\n".join(ln.rstrip() for ln in lines)
            if prev_sig is not None and cur_sig == prev_sig:
                break
            prev_sig = cur_sig
            for r_i in range(eff_r1, eff_r2 + 1):
                ln = lines[r_i - 1]
                row_d = dict(tag_dict)
                has_val = False
                for cn, cs, ce in col_defs:
                    v = ln[cs:ce].strip()
                    row_d[cn] = v
                    if v:
                        has_val = True
                if has_val:
                    collected.append(row_d)
            full_lower = "\n".join(lines).lower()
            if end_tokens and any(tok in full_lower for tok in end_tokens):
                break
            if page < max_pages:
                t_pk = time.time()
                oia, l24 = self.bridge.press("PAGEDOWN")
                self._update_oia(oia)
                self.vars["LAST_LINE24"] = l24
                self._trace_record(
                    "AFTER",
                    f"read_subfile scroll: PAGEDOWN (hal {page + 1})",
                    section="SUBFILE",
                    step_path="read_subfile:scroll",
                    status="OK" if int((oia or {}).get("code", 0) or 0) == 0 else f"OIA({oia.get('code')})",
                    elapsed_ms=int((time.time() - t_pk) * 1000),
                )

        self.vars["SUBFILE_COUNT"] = len(collected)
        self.store.append_subfile_rows(out_sheet, collected)
        if out_file_raw:
            out_abs = resolve_local_path(out_file_raw)
            os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
            fieldnames = list(collected[0].keys()) if collected else (list(tag_dict.keys()) + [cn for cn, _, _ in col_defs])
            tmp_sf = f"{out_abs}.{os.getpid()}.tmp"
            try:
                with open(tmp_sf, "w", encoding="utf-8", newline="") as sf_f:
                    w = csv.DictWriter(sf_f, fieldnames=fieldnames)
                    if fieldnames:
                        w.writeheader()
                        w.writerows(collected)
                os.replace(tmp_sf, out_abs)
                if out_abs not in self.artifacts:
                    self.artifacts.append(out_abs)
                self.logger.write(f"Subfile ditulis ke file '{to_display_path(out_abs)}' ({len(collected)} baris).", "SUBFILE")
            except Exception:
                if os.path.exists(tmp_sf):
                    try:
                        os.remove(tmp_sf)
                    except Exception:
                        pass
                raise
        self.logger.write(f"Tarik subfile selesai: {len(collected)} baris -> sheet '{out_sheet}'.", "SUBFILE")

    def _exec_auto_mark_fill(self, step, rect, do_fill_fn, row_rect=None):
        """Eksekusi fill dengan dukungan Auto-Mark opsional: off | after | before_after (+ label kustom, multi-rect, auto-snap & opsional auto save_img)."""
        mk_mode = str(step.get("mark", "off") or "off").strip().lower()
        if mk_mode in ("yes", "true", "1"):
            mk_mode = "after"
        if mk_mode not in ("after", "before_after"):
            return do_fill_fn()

        mk_target = str(step.get("mark_target", "field") or "field").strip().lower()
        mk_style = str(step.get("mark_style", "fill") or "fill").strip().lower()

        if mk_target == "row" and row_rect:
            rect_list = [row_rect]
        elif isinstance(rect, list):
            rect_list = [r for r in rect if isinstance(r, dict)]
        elif isinstance(rect, dict):
            rect_list = [rect]
        else:
            rect_list = []

        def _make_marks(lbl_txt):
            out_m = []
            for r_obj in rect_list:
                out_m.append({
                    "type": "mark", "mode": "coord",
                    "row": str(int(r_obj.get("row", 1))), "end_row": "",
                    "col": str(int(r_obj.get("col", 1))),
                    "len": str(max(1, int(r_obj.get("len", 8) or 8))),
                    "style": mk_style, "label": lbl_txt,
                })
            return out_m

        if mk_mode == "after":
            res = do_fill_fn()
            ok_val = res[0] if isinstance(res, tuple) else bool(res)
            if ok_val and rect_list:
                raw_lbl = step["mark_label"] if "mark_label" in step else "after"
                lbl_after = interpolate_text(str(raw_lbl if raw_lbl is not None else ""), self.vars).strip()
                if not hasattr(self, "_active_marks") or self._active_marks is None:
                    self._active_marks = []
                self._active_marks.extend(_make_marks(lbl_after))
                self._marks_consumed = False
            return res

        # mk_mode == "before_after"
        if not rect_list:
            return do_fill_fn()

        raw_bef = step["label_before"] if "label_before" in step else "before"
        raw_aft = step["label_after"] if "label_after" in step else "after"
        lbl_before = interpolate_text(str(raw_bef if raw_bef is not None else ""), self.vars).strip()
        lbl_after = interpolate_text(str(raw_aft if raw_aft is not None else ""), self.vars).strip()

        prev_marks = list(getattr(self, "_active_marks", []) or [])
        prev_consumed = bool(getattr(self, "_marks_consumed", False))

        def _snap_tagged(t_lbl):
            try:
                self._capture_screen(is_error=False, tag=t_lbl)
            except TypeError:
                self._capture_screen(is_error=False)

        try:
            # 1. Mark & Snap BEFORE
            self._active_marks = _make_marks(lbl_before)
            self._marks_consumed = False
            _snap_tagged(lbl_before or "before")
            before_img = self.vars.get("LAST_SNAP_IMG", "")
            self.vars["LAST_BEFORE_IMG"] = before_img
            sb_col = interpolate_text(str(step.get("save_before", "") or ""), self.vars).strip()
            if sb_col and before_img:
                self.store.save_image(self.current_row_ref, sb_col, before_img)

            # 2. Perform actual fill
            self._active_marks = []
            self._marks_consumed = False
            res = do_fill_fn()
            ok_val = res[0] if isinstance(res, tuple) else bool(res)

            # 3. Mark & Snap AFTER
            if ok_val:
                self._active_marks = _make_marks(lbl_after)
                self._marks_consumed = False
                _snap_tagged(lbl_after or "after")
                after_img = self.vars.get("LAST_SNAP_IMG", "")
                self.vars["LAST_AFTER_IMG"] = after_img
                sa_col = interpolate_text(str(step.get("save_after", "") or ""), self.vars).strip()
                if sa_col and after_img:
                    self.store.save_image(self.current_row_ref, sa_col, after_img)
            return res
        finally:
            self._active_marks = prev_marks
            self._marks_consumed = prev_consumed

    def _resolve_fill_label_rect(self, lbl, dir_mode="right", slot=1, line_off=1, rows_spec="", occurrence="1", lines=None, fields=None):
        try:
            if lines is None or fields is None:
                lines, fields = self.bridge.get_screen_with_fields()
            cand, _ = self.bridge._pick_candidate(
                lines, fields, lbl, dir_mode=dir_mode, slot=slot, line=line_off,
                rows_spec=rows_spec, occurrence=occurrence,
            )
            if cand:
                return {"row": int(cand["row"]), "col": int(cand["col"]), "len": max(1, int(cand.get("len", 8)))}
            # Fallback bila layar tidak melaporkan daftar field COM: tandai area dekat label
            pos = self.bridge._find_label_pos(lines, lbl, rows_spec=rows_spec, occurrence=occurrence)
            if pos:
                r, c1, c2 = pos
                d_norm = str(dir_mode or "right").strip().lower()
                if d_norm == "below":
                    return {"row": min(len(lines), r + 1), "col": c1, "len": max(8, c2 - c1 + 1)}
                if d_norm == "left":
                    return {"row": r, "col": max(1, c1 - 10), "len": min(9, max(1, c1 - 1))}
                return {"row": r, "col": min(80, c2 + 2), "len": min(14, max(1, 80 - c2 - 1))}
        except Exception:
            pass
        return None

    def _exec_fill(self, step):
        lbl = interpolate_text(step.get("label", ""), self.vars)
        rows_s = interpolate_text(step.get("rows", ""), self.vars).strip()
        occ_s = interpolate_text(step.get("occurrence", ""), self.vars).strip()
        extra_kw = {}
        if rows_s:
            extra_kw["rows_spec"] = rows_s
        if occ_s and occ_s != "1":
            extra_kw["occurrence"] = occ_s
        mk_mode = str(step.get("mark", "off") or "off").strip().lower()
        slots = step.get("slots")
        if isinstance(slots, list) and slots:
            active_slots = []
            for sl in slots:
                if sl.get("disabled"):
                    continue
                val = interpolate_text(sl.get("value", ""), self.vars)
                if val == "":
                    continue
                active_slots.append((sl, val))

            if not active_slots:
                self.vars["FILL_OK"] = True
                self.vars["FILL_REASON"] = "NO_ACTIVE_SLOTS"
                return

            if not active_slots:
                self.vars["FILL_OK"] = True
                self.vars["FILL_REASON"] = "NO_ACTIVE_SLOTS"
                return

            rects = []
            if mk_mode in ("after", "before_after", "yes", "true", "1") and active_slots:
                try:
                    lns0, flds0 = self.bridge.get_screen_with_fields()
                except Exception:
                    lns0, flds0 = None, None
                for sl, _v in active_slots:
                    s_no = max(1, resolve_int_coord(sl.get("slot", 1), self.vars, 1))
                    l_no = max(1, resolve_int_coord(sl.get("line", 1), self.vars, 1))
                    rc = self._resolve_fill_label_rect(
                        lbl, dir_mode=sl.get("dir", "right"), slot=s_no, line_off=l_no,
                        rows_spec=rows_s, occurrence=occ_s or "1", lines=lns0, fields=flds0,
                    )
                    if rc:
                        rects.append(rc)
                if rects:
                    self.vars["FOUND_ROW"] = rects[0]["row"]
                    self.vars["FOUND_COL"] = rects[0]["col"]

            def _do_multi():
                all_ok = True
                reasons = []
                for sl, val in active_slots:
                    spec_err = validate_value_against_spec(val, sl.get("spec", ""))
                    if spec_err:
                        self.logger.write(f"Spec warning pada fill '{lbl}': {spec_err}", "WARN")
                    do_erase = str(sl.get("erase", "yes")).lower() != "no"
                    f_exit = do_erase and (str(sl.get("field_exit", "no")).lower() == "yes")
                    s_no = max(1, resolve_int_coord(sl.get("slot", 1), self.vars, 1))
                    l_no = max(1, resolve_int_coord(sl.get("line", 1), self.vars, 1))
                    slot_kw = dict(extra_kw)
                    if not do_erase:
                        slot_kw["erase"] = False
                    ok, reason = self.bridge.fill_smart(
                        lbl, val,
                        dir_mode=sl.get("dir", "right"),
                        slot=s_no,
                        line=l_no,
                        field_exit=f_exit,
                        **slot_kw,
                    )
                    if not ok:
                        all_ok = False
                        reasons.append(f"{sl.get('dir', 'right')}#{s_no}:{reason}")
                return all_ok, ("OK" if all_ok else "; ".join(reasons))

            ok_m, reason_m = self._exec_auto_mark_fill(step, rects, _do_multi)
            self.vars["FILL_OK"] = ok_m
            self.vars["FILL_REASON"] = reason_m
            return

        val = interpolate_text(step.get("value", ""), self.vars)
        spec_err = validate_value_against_spec(val, step.get("spec", ""))
        if spec_err:
            self.logger.write(f"Spec warning pada fill '{lbl}': {spec_err}", "WARN")
        do_erase = str(step.get("erase", "yes")).lower() != "no"
        f_exit = do_erase and (str(step.get("field_exit", "no")).lower() == "yes")
        has_smart = any(step.get(k) for k in ("dir", "slot", "line", "rows", "occurrence")) or (
            bool(step.get("spec")) and hasattr(self.bridge, "fill_smart")
        )
        s_no = max(1, resolve_int_coord(step.get("slot", 1), self.vars, 1))
        l_no = max(1, resolve_int_coord(step.get("line", 1), self.vars, 1))
        d_mode = step.get("dir", "right")
        rect = None
        if mk_mode in ("after", "before_after", "yes", "true", "1"):
            rect = self._resolve_fill_label_rect(lbl, dir_mode=d_mode, slot=s_no, line_off=l_no, rows_spec=rows_s, occurrence=occ_s or "1")
            if rect:
                self.vars["FOUND_ROW"] = rect["row"]
                self.vars["FOUND_COL"] = rect["col"]

        if has_smart:
            call_kw = dict(extra_kw)
            if not do_erase:
                call_kw["erase"] = False

            def _do_smart():
                return self.bridge.fill_smart(
                    lbl, val,
                    dir_mode=d_mode,
                    slot=s_no,
                    line=l_no,
                    field_exit=f_exit,
                    **call_kw,
                )

            ok, reason = self._exec_auto_mark_fill(step, rect, _do_smart)
            self.vars["FILL_OK"] = ok
            self.vars["FILL_REASON"] = reason
        else:
            def _do_plain():
                if not do_erase:
                    return self.bridge.fill(lbl, val, field_exit=False, erase=False)
                return self.bridge.fill(lbl, val, field_exit=f_exit)

            ok = self._exec_auto_mark_fill(step, rect, _do_plain)
            self.vars["FILL_OK"] = ok
            self.vars["FILL_REASON"] = "OK" if ok else "LABEL_NOT_FOUND"

    def _exec_fill_row(self, s):
        m_txt = interpolate_text(s.get("match", ""), self.vars)
        cursor_only = str(s.get("cursor_only", "no") or "no").strip().lower() == "yes"
        val = "" if cursor_only else interpolate_text(s.get("value", ""), self.vars)
        spec_err = validate_value_against_spec(val, s.get("spec", ""))
        if spec_err:
            self.logger.write(f"Spec warning pada fill_row '{m_txt}': {spec_err}", "WARN")
        col_s = interpolate_text(str(s.get("col", "")), self.vars).strip()
        rows_s = interpolate_text(str(s.get("rows", "")), self.vars).strip()
        dir_m = s.get("dir", "left")
        slot_n = max(1, resolve_int_coord(s.get("slot", 1), self.vars, 1))
        do_erase = str(s.get("erase", "yes")).lower() != "no"
        f_exit = do_erase and (str(s.get("field_exit", "no")).lower() == "yes")
        scroll_m = str(s.get("scroll", "off") or "off").strip().lower()
        sk_mode = str(s.get("scroll_keys", "") or "").strip().lower()
        key_down_v = "PAGEDOWN" if sk_mode == "default" else (str(s.get("key_down", "") or "").strip().upper() or "PAGEDOWN")
        key_up_v = "PAGEUP" if sk_mode == "default" else (str(s.get("key_up", "") or "").strip().upper() or "PAGEUP")
        max_p = max(1, resolve_int_coord(s.get("max_pages", 50), self.vars, 50))
        end_raw = s.get("end", "Bottom") if "end" in s else "Bottom"
        end_t = interpolate_text(str(end_raw if end_raw is not None else "Bottom"), self.vars).strip()
        top_t = interpolate_text(str(s.get("top", "") or ""), self.vars).strip()
        as_mode = str(s.get("after_scroll", "") or "").strip().lower()
        scroll_sub_name = "" if as_mode == "off" else str(s.get("scroll_sub", "") or "").strip()
        exact_m = str(s.get("exact", "no") or "no").strip().lower() == "yes"
        mk_mode = str(s.get("mark", "off") or "off").strip().lower()

        if scroll_m == "off" and mk_mode in ("", "off") and slot_n == 1 and not exact_m and val != "":
            fr_kw = {}
            if not do_erase:
                fr_kw["erase"] = False
            ok, reason = self.bridge.fill_row(
                m_txt, val, col=col_s, dir_mode=dir_m,
                rows_spec=rows_s, field_exit=f_exit, **fr_kw,
            )
            self.vars["FILL_OK"] = ok
            self.vars["FILL_REASON"] = reason
            rect = getattr(self.bridge, "last_fill_rect", None)
            if ok and isinstance(rect, dict):
                self.vars["FOUND_ROW"] = int(rect.get("row", 0) or 0)
                self.vars["FOUND_COL"] = int(rect.get("col", 0) or 0)
            self._exec_optional_then_press(s, ok)
            return

        on_scroll_cb = None
        if scroll_m != "off" and scroll_sub_name:
            sub_steps = (self.cfg.get("subs") or {}).get(scroll_sub_name)
            if sub_steps is None:
                raise RuntimeError(f"Sub-routine [SUB: {scroll_sub_name}] tidak ditemukan (After Scroll pada fill_row).")
            active_subs = getattr(self, "_active_scroll_subs", None)
            if active_subs is None:
                active_subs = set()
                self._active_scroll_subs = active_subs

            def _run_scroll_sub(scroll_key_name):
                self._trace_record(
                    "AFTER",
                    f"fill_row scroll: {scroll_key_name} (cari '{m_txt}')",
                    section="SCROLL",
                    step_path="fill_row:scroll",
                )
                if scroll_sub_name in active_subs:
                    return
                active_subs.add(scroll_sub_name)
                try:
                    self.vars["SCROLL_KEY"] = str(scroll_key_name or "")
                    self.execute_steps(sub_steps, f"scroll_sub:{scroll_sub_name}")
                finally:
                    active_subs.discard(scroll_sub_name)

            on_scroll_cb = _run_scroll_sub
        elif scroll_m != "off" and getattr(self, "screen_trace", None):
            def _trace_only_scroll(scroll_key_name):
                self._trace_record(
                    "AFTER",
                    f"fill_row scroll: {scroll_key_name} (cari '{m_txt}')",
                    section="SCROLL",
                    step_path="fill_row:scroll",
                )

            on_scroll_cb = _trace_only_scroll

        ok, info, reason = self.bridge.resolve_fill_row_with_scroll(
            m_txt, col=col_s, dir_mode=dir_m, slot=slot_n, rows_spec=rows_s,
            exact_match=exact_m, scroll_mode=scroll_m, max_pages=max_p,
            end_text=end_t, top_text=top_t, key_down=key_down_v, key_up=key_up_v,
            safety=getattr(self, "safety", None), on_scroll=on_scroll_cb,
            log_fn=lambda msg: self.logger.write(msg, "SCROLL"),
        )
        if not ok or not info:
            self.vars["FILL_OK"] = False
            self.vars["FILL_REASON"] = reason
            self.vars["FOUND_ROW"] = 0
            self.vars["FOUND_COL"] = 0
            if reason == "SCROLL_ABORTED_BY_SUB":
                self.logger.write(f"Auto-Scroll dihentikan aman oleh perintah break pada [SUB: {scroll_sub_name}].", "SCROLL")
            return

        self.vars["FOUND_ROW"] = int(info["row"])
        self.vars["FOUND_COL"] = int(info["col"])

        def _do_row_fill():
            if val == "":
                self.bridge.set_cursor(info["row"], info["col"])
                return True, "OK"
            if not do_erase:
                self.bridge.fill_at(info["row"], info["col"], val, field_exit=False, field_len=info.get("len", 0), erase=False)
            else:
                self.bridge.fill_at(info["row"], info["col"], val, field_exit=f_exit, field_len=info.get("len", 0))
            return True, "OK"

        ok2, reason2 = self._exec_auto_mark_fill(s, info, _do_row_fill, row_rect=info.get("row_rect"))
        self.vars["FILL_OK"] = ok2
        self.vars["FILL_REASON"] = reason2
        self._exec_optional_then_press(s, ok2)

    def _exec_fill_at(self, s):
        r_val = resolve_int_coord(s.get("row", 1), self.vars, 1)
        c_val = resolve_int_coord(s.get("col", 1), self.vars, 1)
        val = interpolate_text(s.get("value", ""), self.vars)
        spec_err = validate_value_against_spec(val, s.get("spec", ""))
        if spec_err:
            self.logger.write(f"Spec warning pada fill_at ({r_val},{c_val}): {spec_err}", "WARN")
        do_erase = str(s.get("erase", "yes")).lower() != "no"
        f_exit = do_erase and (str(s.get("field_exit", "no")).lower() == "yes")
        if r_val < 1 or c_val < 1:
            self.vars["FILL_OK"] = False
            self.vars["FILL_REASON"] = f"INVALID_COORD({r_val},{c_val})"
            self.logger.write(f"fill_at dilewati: koordinat tidak valid ({r_val}, {c_val}).", "WARN")
            return

        mk_mode = str(s.get("mark", "off") or "off").strip().lower()
        rect = None
        if mk_mode in ("after", "before_after", "yes", "true", "1"):
            flen = max(1, len(val) if val else 8)
            try:
                _lns, flds = self.bridge.get_screen_with_fields()
                hit_f = next(
                    (f for f in (flds or []) if not (f.get("protected") or f.get("prot")) and int(f.get("row", 0)) == r_val and int(f.get("col", 0)) <= c_val <= int(f.get("col", 0)) + max(1, int(f.get("len", 1))) - 1),
                    None,
                )
                if hit_f:
                    flen = max(1, int(hit_f.get("len", flen)))
            except Exception:
                pass
            rect = {"row": r_val, "col": c_val, "len": flen}

        def _do_at():
            if not do_erase:
                self.bridge.fill_at(r_val, c_val, val, field_exit=False, erase=False)
            else:
                self.bridge.fill_at(r_val, c_val, val, field_exit=f_exit)
            return True

        self._exec_auto_mark_fill(s, rect, _do_at)
        self.vars["FOUND_ROW"] = r_val
        self.vars["FOUND_COL"] = c_val
        self.vars["FILL_OK"] = True
        self.vars["FILL_REASON"] = "OK"


    def _exec_loop_block(self, s, cur_path):
        t = s.get("type", "while")
        cond = s.get("cond", "False")
        wmode = str(s.get("mode", "fast")).strip().lower()
        is_mon = (wmode == "monitor")

        if not is_mon:
            def_ml = 10 if t == "do_while" else 5
            max_l = max(1, resolve_int_coord(s.get("max_loop", def_ml), self.vars, def_ml))
            for _ in range(max_l):
                self.safety.check_pause_and_stop(t)
                if t == "while":
                    scr = "\n".join(self.bridge.get_screen()) if ("exists(" in cond and getattr(self.bridge, "connected", True) is not False) else ""
                    if not eval_condition(cond, self.vars, self.tables, scr):
                        break
                try:
                    self.execute_steps(s.get("steps"), f"{cur_path}.steps")
                except ContinueSignal:
                    if t == "while":
                        continue
                except BreakSignal:
                    break
                if t == "do_while":
                    scr = "\n".join(self.bridge.get_screen()) if ("exists(" in cond and getattr(self.bridge, "connected", True) is not False) else ""
                    if not eval_condition(cond, self.vars, self.tables, scr):
                        break
            return

        # MODE MONITORING: interval lama + batas waktu max_wait + pelaporan ke Tab Monitoring
        interval_sec = max(0.5, parse_duration_sec(s.get("interval", "10s"), 10.0))
        max_wait_sec = parse_duration_sec(s.get("max_wait", "1h"), 0.0)
        max_l = max(0, resolve_int_coord(s.get("max_loop", 0), self.vars, 0))
        mon_start = time.time()
        paused_accum = 0.0
        iteration = 0
        self.logger.write(
            f"Mode MONITORING aktif ({t}: {cond}) | Interval: {s.get('interval', '10s')} | Batas waktu: {s.get('max_wait', '1h')} | Max putaran: {max_l or 'Tak terbatas'}",
            "MONITOR",
        )
        try:
            while True:
                paused_accum += self.safety.check_pause_and_stop(f"{t}:monitor")
                elapsed = max(0.0, time.time() - mon_start - paused_accum)
                if max_wait_sec > 0 and elapsed >= max_wait_sec:
                    self.logger.write(f"Monitoring berhenti: mencapai batas waktu {s.get('max_wait', '')} ({elapsed:.0f}s).", "MONITOR")
                    break
                if max_l > 0 and iteration >= max_l:
                    self.logger.write(f"Monitoring berhenti: mencapai batas {max_l} putaran.", "MONITOR")
                    break

                iteration += 1
                self.vars["MONITOR_LOOP"] = iteration
                self.vars["MONITOR_ELAPSED"] = round(elapsed, 1)

                lines_now = [] if getattr(self.bridge, "connected", True) is False else self.bridge.get_screen()
                self.vars["LAST_LINE24"] = lines_now[-1].strip() if lines_now else ""
                scr_now = "\n".join(lines_now)

                if t == "while":
                    if not eval_condition(cond, self.vars, self.tables, scr_now):
                        self.logger.write(f"Monitoring selesai pada putaran #{iteration} ({elapsed:.1f}s) — kondisi terpenuhi/berubah.", "MONITOR")
                        break

                self._update_monitor_state(
                    True,
                    loop_type=t,
                    cond=cond,
                    iteration=iteration,
                    interval_sec=interval_sec,
                    interval_label=str(s.get("interval", "10s")),
                    max_wait_sec=max_wait_sec,
                    max_wait_label=str(s.get("max_wait", "1h")),
                    max_loop=max_l,
                    elapsed_sec=round(elapsed, 1),
                    phase="executing",
                    next_check_epoch=0,
                )
                self.logger.write(f"Putaran #{iteration} | Elapsed {elapsed:.0f}s | Menjalankan langkah monitoring...", "MONITOR")

                try:
                    self.execute_steps(s.get("steps"), f"{cur_path}.steps")
                except ContinueSignal:
                    pass
                except BreakSignal:
                    self.logger.write(f"Monitoring dihentikan oleh perintah break pada putaran #{iteration}.", "MONITOR")
                    break

                if t == "do_while":
                    lines_after = [] if getattr(self.bridge, "connected", True) is False else self.bridge.get_screen()
                    self.vars["LAST_LINE24"] = lines_after[-1].strip() if lines_after else ""
                    if not eval_condition(cond, self.vars, self.tables, "\n".join(lines_after)):
                        self.logger.write(f"Monitoring (do_while) selesai pada putaran #{iteration}.", "MONITOR")
                        break

                elapsed_after = max(0.0, time.time() - mon_start - paused_accum)
                if max_wait_sec > 0 and elapsed_after >= max_wait_sec:
                    self.logger.write(f"Monitoring mencapai batas waktu {s.get('max_wait', '')}.", "MONITOR")
                    break
                if max_l > 0 and iteration >= max_l:
                    self.logger.write(f"Monitoring mencapai batas {max_l} putaran.", "MONITOR")
                    break

                wait_chunk = interval_sec
                if max_wait_sec > 0:
                    wait_chunk = min(interval_sec, max(0.2, max_wait_sec - elapsed_after))
                next_ep = time.time() + wait_chunk
                self._update_monitor_state(
                    True,
                    loop_type=t,
                    cond=cond,
                    iteration=iteration,
                    interval_sec=interval_sec,
                    interval_label=str(s.get("interval", "10s")),
                    max_wait_sec=max_wait_sec,
                    max_wait_label=str(s.get("max_wait", "1h")),
                    max_loop=max_l,
                    elapsed_sec=round(elapsed_after, 1),
                    phase="waiting",
                    next_check_epoch=next_ep,
                )
                paused_accum += self._sleep_interruptible(wait_chunk, f"{t}:monitor-interval")
        finally:
            self._update_monitor_state(False, loop_type=t, cond=cond, iteration=iteration, phase="done", next_check_epoch=0)

    def _exec_for_each(self, s, cur_path):
        raw_src = interpolate_text(s.get("source", ""), self.vars)
        fe_mode = str(s.get("mode", "auto") or "auto").strip().lower()
        json_path = interpolate_text(s.get("path", ""), self.vars).strip()
        split_mode = str(s.get("split", "none") or "none").strip().lower()
        delim_raw = str(s.get("delim", "|") or "|")
        cols_spec = str(s.get("cols", "") or "").strip()
        start_raw = interpolate_text(s.get("start", ""), self.vars).strip()
        end_raw = interpolate_text(s.get("end", ""), self.vars).strip()
        prefix = re.sub(r"[^A-Za-z0-9_]+", "", str(s.get("prefix") or "ITEM").strip()) or "ITEM"
        skip_empty = str(s.get("skip_empty", "yes") or "yes").strip().lower() not in ("no", "false", "0", "off")
        max_l = max(1, resolve_int_coord(s.get("max_loop", 1000), self.vars, 1000))

        # Auto-detect JSON array mode if path is given or source is a JSON array
        use_json = (fe_mode == "json")
        json_obj = None
        if fe_mode in ("auto", "json"):
            trimmed = str(raw_src or "").strip()
            if (fe_mode == "json") or json_path or (trimmed.startswith("[") and trimmed.endswith("]")):
                try:
                    parsed = json.loads(trimmed)
                    if fe_mode == "json" or json_path or isinstance(parsed, list):
                        json_obj = parsed
                        use_json = True
                except Exception:
                    if fe_mode == "json":
                        self.logger.write(f"for_each: sumber JSON tidak valid untuk '{s.get('source', '')}'.", "WARN")
                        return

        def _slice_by_range(seq):
            total_raw = len(seq)
            s_i = 0
            e_i = total_raw
            if start_raw:
                try:
                    s_i = max(0, int(start_raw) - 1)
                except Exception:
                    pass
            if end_raw and end_raw.lower() not in ("*", "end", "last"):
                try:
                    e_i = min(total_raw, max(s_i, int(end_raw)))
                except Exception:
                    pass
            return seq[s_i:e_i]

        if use_json and json_obj is not None:
            resolved = _resolve_json_raw(json_obj, json_path) if json_path else json_obj
            if isinstance(resolved, list):
                items = list(resolved)
            elif resolved is not None:
                items = [resolved]
            else:
                items = []
            items = _slice_by_range(items)[:max_l]
            tot = len(items)
            self.vars[f"{prefix}_TOTAL"] = tot
            for idx_i, item in enumerate(items, start=1):
                self.safety.check_pause_and_stop(f"for_each:{idx_i}/{tot}")
                self.vars[f"{prefix}_INDEX"] = idx_i
                self.vars[f"{prefix}_TOTAL"] = tot
                if isinstance(item, (dict, list)):
                    j_str = json.dumps(item, ensure_ascii=False)
                    self.vars[f"{prefix}_JSON"] = j_str
                    self.vars[f"{prefix}_LINE"] = j_str
                else:
                    s_val = "" if item is None else str(item)
                    self.vars[f"{prefix}_JSON"] = s_val
                    self.vars[f"{prefix}_LINE"] = s_val
                if isinstance(item, dict):
                    for k, v in item.items():
                        k_safe = re.sub(r"[^A-Za-z0-9_]+", "_", str(k).strip()).strip("_")
                        if not k_safe:
                            continue
                        if isinstance(v, (dict, list)):
                            self.vars[f"{prefix}_{k_safe}"] = json.dumps(v, ensure_ascii=False)
                        else:
                            self.vars[f"{prefix}_{k_safe}"] = "" if v is None else v
                try:
                    self.execute_steps(s.get("steps"), f"{cur_path}.steps")
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return

        # Text lines mode (supports user-defined start/end, fixed-width cols, and delimiters)
        raw_lines = str(raw_src or "").splitlines()
        sliced = _slice_by_range(raw_lines)
        if skip_empty:
            sliced = [ln for ln in sliced if ln.strip() != ""]
        sliced = sliced[:max_l]

        # Pre-parse fixed-width columns: supports "KOL5=5,2 | NO=1,4" or "KOL5=5-6; NO=1-4"
        fixed_defs = []
        if split_mode == "fixed" and cols_spec:
            for part in re.split(r"[|;\n]+", cols_spec):
                part = part.strip()
                if "=" not in part:
                    continue
                cname, cspec = part.split("=", 1)
                cname = re.sub(r"[^A-Za-z0-9_]+", "", cname.strip())
                cspec = cspec.strip()
                if not cname or not cspec:
                    continue
                if "," in cspec:
                    sp_p = [x.strip() for x in cspec.split(",")]
                    try:
                        sc = max(1, int(sp_p[0])) - 1
                        ln_len = max(0, int(sp_p[1]))
                        fixed_defs.append((cname, sc, (sc + ln_len) if ln_len > 0 else None))
                    except Exception:
                        pass
                elif "-" in cspec:
                    sp_p = [x.strip() for x in cspec.split("-", 1)]
                    try:
                        sc = max(1, int(sp_p[0])) - 1
                        ec = max(sc + 1, int(sp_p[1]))
                        fixed_defs.append((cname, sc, ec))
                    except Exception:
                        pass
                else:
                    try:
                        sc = max(1, int(cspec)) - 1
                        fixed_defs.append((cname, sc, sc + 1))
                    except Exception:
                        pass

        delim_names = []
        if split_mode == "delim" and cols_spec:
            delim_names = [
                re.sub(r"[^A-Za-z0-9_]+", "", p.strip())
                for p in re.split(r"[,|;\n]+", cols_spec)
                if p.strip()
            ]

        named_delims = {"PIPE": "|", "COMMA": ",", "SEMI": ";", "TAB": "\t", "SPACE": " "}
        eff_delim = named_delims.get(delim_raw.strip().upper(), delim_raw)

        tot = len(sliced)
        self.vars[f"{prefix}_TOTAL"] = tot
        for idx_i, line_txt in enumerate(sliced, start=1):
            self.safety.check_pause_and_stop(f"for_each:{idx_i}/{tot}")
            self.vars[f"{prefix}_INDEX"] = idx_i
            self.vars[f"{prefix}_TOTAL"] = tot
            self.vars[f"{prefix}_LINE"] = line_txt
            if split_mode == "fixed" and fixed_defs:
                for cname, sc, ec in fixed_defs:
                    seg = line_txt[sc:ec] if ec is not None else line_txt[sc:]
                    val = seg.strip()
                    self.vars[f"{prefix}_{cname}"] = val
                    self.vars[cname] = val
            elif split_mode == "delim" and eff_delim:
                cols_arr = line_txt.split() if eff_delim == " " else line_txt.split(eff_delim)
                self.vars[f"{prefix}_COL_COUNT"] = len(cols_arr)
                for ci, cv in enumerate(cols_arr, start=1):
                    val = cv.strip()
                    self.vars[f"{prefix}_COL_{ci}"] = val
                    self.vars[f"{prefix}_{ci}"] = val
                    if ci - 1 < len(delim_names) and delim_names[ci - 1]:
                        dname = delim_names[ci - 1]
                        self.vars[f"{prefix}_{dname}"] = val
                        self.vars[dname] = val
            try:
                self.execute_steps(s.get("steps"), f"{cur_path}.steps")
            except ContinueSignal:
                continue
            except BreakSignal:
                break

    def execute_steps(self, steps, path_prefix="root"):
        steps_list = steps or []
        active_total = sum(1 for x in steps_list if not x.get("disabled"))
        active_pos = 0
        for s_idx, s in enumerate(steps_list):
            if s.get("disabled"):
                continue
            active_pos += 1
            t = s.get("type", "")
            cur_path = f"{path_prefix}[{s_idx}]"
            self.executed_steps_total = int(getattr(self, "executed_steps_total", 0) or 0) + 1
            self.vars["EXECUTED_STEPS"] = self.executed_steps_total
            self._update_step_telemetry(path_prefix, active_pos, active_total, s)
            self.safety.check_pause_and_stop(f"{cur_path}:{t}")
            self._wait_debug_breakpoint(s, cur_path)
            self.vars["TIMESTAMP"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _tr_t0 = time.time()
            _tr_sec = str(path_prefix or "RUN").split("[")[0].split(".")[0].upper()
            _has_trace = bool(getattr(self, "screen_trace", None))
            _tr_desc = self._trace_step_desc(s) if _has_trace else ""
            if _has_trace and t == "press":
                self._trace_record("BEFORE", _tr_desc, section=_tr_sec, step_path=cur_path, status="READY", allow_dedup=True)

            if t == "fill":
                self._exec_fill(s)
            elif t == "fill_row":
                self._exec_fill_row(s)
            elif t == "read_near":
                vname = str(s.get("var", "VDATA")).strip()
                lbl = interpolate_text(s.get("label", ""), self.vars)
                rn_slot = max(1, resolve_int_coord(s.get("slot", 1), self.vars, 1))
                rn_len = max(1, resolve_int_coord(s.get("len", 20), self.vars, 20))
                rn_rows = interpolate_text(str(s.get("rows", "")), self.vars).strip()
                rn_occ = interpolate_text(str(s.get("occurrence", "")), self.vars).strip()
                rn_kw = {}
                if rn_rows:
                    rn_kw["rows_spec"] = rn_rows
                if rn_occ and rn_occ != "1":
                    rn_kw["occurrence"] = rn_occ
                ok, val, reason = self.bridge.read_near(
                    lbl, dir_mode=s.get("dir", "right"),
                    slot=rn_slot, length=rn_len, **rn_kw,
                )
                self.vars["READ_OK"] = ok
                self.vars["READ_REASON"] = reason
                self.vars[vname] = fn_clean_read(val, s.get("clean", ""))
            elif t == "fill_at":
                self._exec_fill_at(s)
            elif t == "focus":
                lbl = interpolate_text(s.get("label", ""), self.vars)
                f_rows = interpolate_text(str(s.get("rows", "")), self.vars).strip()
                f_occ = interpolate_text(str(s.get("occurrence", "")), self.vars).strip()
                if s.get("dir") or s.get("slot") or f_rows or (f_occ and f_occ != "1"):
                    f_slot = max(1, resolve_int_coord(s.get("slot", 1), self.vars, 1))
                    f_kw = {}
                    if f_rows:
                        f_kw["rows_spec"] = f_rows
                    if f_occ and f_occ != "1":
                        f_kw["occurrence"] = f_occ
                    ok, reason = self.bridge.focus_smart(lbl, dir_mode=s.get("dir", "right"), slot=f_slot, **f_kw)
                    self.vars["FILL_OK"] = ok
                    self.vars["FILL_REASON"] = reason
                else:
                    ok = self.bridge.focus(lbl)
                    self.vars["FILL_OK"] = ok
                    self.vars["FILL_REASON"] = "OK" if ok else "LABEL_NOT_FOUND"
                self._exec_optional_then_press(s, ok)
            elif t == "cursor_at":
                r_val = resolve_int_coord(s.get("row", "1"), self.vars, 1)
                c_val = resolve_int_coord(s.get("col", "1"), self.vars, 1)
                ok, cr, cc, reason = self.bridge.cursor_at(r_val, c_val)
                self.vars["CURSOR_OK"] = ok
                self.vars["CURSOR_ROW"] = cr
                self.vars["CURSOR_COL"] = cc
                self.vars["CURSOR_REASON"] = reason
                if not ok:
                    self.logger.write(f"cursor_at gagal ({r_val}, {c_val}): {reason}", "WARN")
                self._exec_optional_then_press(s, ok)
            elif t == "cursor_text":
                txt_val = interpolate_text(s.get("text", ""), self.vars)
                rows_val = interpolate_text(s.get("rows", ""), self.vars)
                occ_val = interpolate_text(s.get("occurrence", "1"), self.vars)
                off_val = interpolate_text(s.get("offset_col", "0"), self.vars)
                cs_val = str(s.get("case", "no")).strip().lower() == "yes"
                ok, cr, cc, reason, matched_tg = self.bridge.cursor_text(
                    txt_val, rows_spec=rows_val, occurrence=occ_val, offset_col=off_val, case_sensitive=cs_val
                )
                self.vars["CURSOR_OK"] = ok
                self.vars["CURSOR_ROW"] = cr
                self.vars["CURSOR_COL"] = cc
                self.vars["CURSOR_REASON"] = reason
                if ok:
                    self.logger.write(f"Kursor diarahkan ke '{matched_tg}' pada (Baris {cr}, Kolom {cc}).", "INFO")
                else:
                    self.logger.write(f"cursor_text '{txt_val}' tidak ditemukan ({reason}).", "WARN")
                self._exec_optional_then_press(s, ok)
            elif t == "type":
                val_t = interpolate_text(s.get("value", ""), self.vars)
                spec_err = validate_value_against_spec(val_t, s.get("spec", ""))
                if spec_err:
                    self.logger.write(f"Spec warning pada type: {spec_err}", "WARN")
                mk_mode = str(s.get("mark", "off") or "off").strip().lower()
                do_erase_t = str(s.get("erase", "no") or "no").strip().lower() == "yes"
                f_exit_t = str(s.get("field_exit", "no") or "no").strip().lower() == "yes"

                def _do_type_cur():
                    if do_erase_t:
                        self.bridge.press("ERASEFIELD")
                    self.bridge.type_text(val_t)
                    if f_exit_t:
                        self.bridge.press("FIELDEXIT")
                    return True

                if mk_mode in ("after", "before_after"):
                    cpos = None
                    try:
                        cdata_t = self.bridge.get_screen_color_data()
                        cpos = cdata_t.get("cursor_pos")
                    except Exception:
                        cpos = None
                    cr_t = int(cpos[0]) if (cpos and len(cpos) >= 2) else 1
                    cc_t = int(cpos[1]) if (cpos and len(cpos) >= 2) else 1
                    rect_t = {"row": cr_t, "col": cc_t, "len": max(1, len(val_t))}
                    self._exec_auto_mark_fill(s, rect_t, _do_type_cur)
                else:
                    self._auto_clear_consumed_marks()
                    _do_type_cur()
            elif t == "type_at":
                self._auto_clear_consumed_marks()
                r_val = resolve_int_coord(s.get("row", 1), self.vars, 1)
                c_val = resolve_int_coord(s.get("col", 1), self.vars, 1)
                if r_val < 1 or c_val < 1:
                    self.logger.write(f"type_at dilewati: koordinat tidak valid ({r_val}, {c_val}).", "WARN")
                else:
                    self.bridge.type_at(r_val, c_val, interpolate_text(s.get("value", ""), self.vars))
            elif t == "press":
                self._auto_clear_consumed_marks()
                rep_n = max(1, min(50, resolve_int_coord(s.get("repeat", 1), self.vars, 1)))
                k_name = str(s.get("key", "ENTER")).strip().upper() or "ENTER"
                for rep_i in range(rep_n):
                    if rep_i > 0:
                        self.safety.check_pause_and_stop(f"press:{k_name}#{rep_i + 1}")
                    oia, l24 = self.bridge.press(k_name)
                    self._update_oia(oia)
                    self.vars["LAST_LINE24"] = l24
                if str(s.get("wait_after", "") or "").strip():
                    self._exec_wait_text({
                        "text": s.get("wait_after", ""),
                        "timeout": s.get("wait_timeout") or "10s",
                        "mode": "appear",
                    })
            elif t == "read":
                vname = str(s.get("var", "VDATA")).strip()
                if str(s.get("mode", "") or "").strip().lower() == "line24":
                    lns = normalize_5250_lines(self.bridge.get_screen())
                    raw_v = lns[-1] if lns else ""
                    self.vars[vname] = fn_clean_read(raw_v, s.get("clean", "trim") or "trim")
                    self.vars["LAST_LINE24"] = raw_v.strip()
                    self.vars["READ_OK"] = True
                    self.vars["READ_REASON"] = "OK"
                else:
                    r_val = resolve_int_coord(s.get("row", 1), self.vars, 1)
                    c_val = resolve_int_coord(s.get("col", 1), self.vars, 1)
                    l_val = resolve_int_coord(s.get("len", 10), self.vars, 10)
                    if r_val < 1 or c_val < 1 or l_val < 1:
                        self.vars[vname] = ""
                        self.vars["READ_OK"] = False
                        self.vars["READ_REASON"] = f"INVALID_COORD({r_val},{c_val},{l_val})"
                        self.logger.write(f"read [{vname}] dilewati: koordinat tidak valid ({r_val}, {c_val}, {l_val}).", "WARN")
                    else:
                        raw_v = self.bridge.read(r_val, c_val, l_val)
                        self.vars[vname] = fn_clean_read(raw_v, s.get("clean", ""))
                        self.vars["READ_OK"] = True
                        self.vars["READ_REASON"] = "OK"
            elif t == "read_subfile":
                self._exec_read_subfile(s)
            elif t == "wait_text":
                self._exec_wait_text(s)
            elif t == "wait_ready":
                tmo_ms = parse_duration_ms(s.get("timeout"), self.bridge.default_timeout)
                self._update_oia(self.bridge.wait_ready(tmo_ms))
            elif t == "sleep":
                rem = max(0.0, parse_duration_sec(s.get("sec", "1"), 0.0))
                while rem > 0:
                    self.safety.check_pause_and_stop("sleep")
                    chunk = min(0.1, rem)
                    time.sleep(chunk)
                    rem -= chunk
            elif t == "use_auth":
                alias = interpolate_text(s.get("alias", ""), self.vars).strip().upper().replace(" ", "_")
                prof = self.auth_map.get(alias)
                if not prof:
                    raise RuntimeError(f"Profil auth '{alias}' tidak ditemukan di {self.headers.get('auth_path')}.")
                self.vars["AUTH_PROFILE"] = alias
                self.vars["AUTH_USER"] = prof.get("user", "")
                self.vars["AUTH_PASS"] = prof.get("pass", "")
                self.logger.write(f"Profil auth aktif: {alias} (User: {self.vars['AUTH_USER']})", "AUTH")
            elif t == "call":
                sname = str(s.get("sub", "")).strip()
                sub_steps = (self.cfg.get("subs") or {}).get(sname)
                if sub_steps is None:
                    raise RuntimeError(f"Sub-routine [SUB: {sname}] tidak ditemukan.")
                self.execute_steps(sub_steps, f"sub:{sname}")
            elif t == "var":
                vname = str(s.get("var", "HASIL")).strip()
                expr = build_var_expr(s)
                scr_txt = "\n".join(self.bridge.get_screen()) if "exists(" in expr else ""
                self.vars[vname] = eval_expr(expr, self.vars, self.tables, scr_txt)
            elif t == "lookup":
                tname = str(s.get("table", "")).strip()
                tbl = self.tables.get(tname)
                if not tbl:
                    raise RuntimeError(f"Tabel referensi [{tname}] belum didefinisikan di [TABLE: {tname}].")
                m_pairs = [(m.get("col", ""), interpolate_text(m.get("val", ""), self.vars)) for m in (s.get("matches") or [])]
                g_specs = [(g.get("col", ""), g.get("var") or g.get("col", ""), interpolate_text(g.get("defval", ""), self.vars)) for g in (s.get("gets") or [])]
                found, res_map = tbl.lookup(m_pairs, g_specs)
                self.vars["LOOKUP_OK"] = found
                self.vars.update(res_map)
            elif t == "save":
                col = str(s.get("col", "STATUS")).strip()
                val = interpolate_text(s.get("value", ""), self.vars)
                is_v = str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on")
                is_sp = str(s.get("split_lines", "")).strip().lower() in ("yes", "true", "1", "on")
                sh_t = interpolate_text(s.get("sheet", ""), self.vars).strip()
                cap_c = interpolate_text(s.get("caption_col", ""), self.vars).strip()
                cap_v = interpolate_text(s.get("caption", ""), self.vars)
                self.store.save_value(
                    self.current_row_ref, col, val,
                    vertical=is_v, split_lines=is_sp, sheet=sh_t, caption_col=cap_c, caption=cap_v,
                )
                val_up = val.strip().upper()
                if col.upper() == "STATUS" and (
                    any(tok in val_up for tok in ("GAGAL", "FAIL", "ERROR"))
                    or val_up.startswith("ERR")
                ):
                    self.vars["HAS_ERROR"] = True
            elif t == "save_img":
                col = str(s.get("col", "BUKTI")).strip()
                val = interpolate_text(s.get("value", "[LAST_SNAP_IMG]"), self.vars)
                is_v = str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on")
                sh_t = interpolate_text(s.get("sheet", ""), self.vars).strip()
                cap_c = interpolate_text(s.get("caption_col", ""), self.vars).strip()
                cap_v = interpolate_text(s.get("caption", ""), self.vars)
                self.store.save_image(
                    self.current_row_ref, col, val,
                    vertical=is_v, sheet=sh_t, caption_col=cap_c, caption=cap_v,
                )
            elif t == "mark":
                mm = str(s.get("mode", "field")).strip().lower()
                if mm == "clear":
                    self._active_marks.clear()
                    self._marks_consumed = False
                    self.vars["LAST_MARK_COUNT"] = 0
                    self.logger.write("Semua tanda mark merah dibersihkan.", "MARK")
                else:
                    self._active_marks.append(dict(s))
                    self._marks_consumed = False
                    self.logger.write(f"Mark #{len(self._active_marks)} ditambahkan: {self._step_brief_summary(s)} (style={s.get('style', 'fill')}).", "MARK")
            elif t == "snap":
                disp_p = self._capture_screen(is_error=False, mode_override=s.get("mode", ""))
                sc = interpolate_text(str(s.get("save_col", "") or ""), self.vars).strip()
                if sc and disp_p:
                    is_v = str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on")
                    sh_t = interpolate_text(s.get("sheet", ""), self.vars).strip()
                    cap_c = interpolate_text(s.get("caption_col", ""), self.vars).strip()
                    cap_v = interpolate_text(s.get("caption", ""), self.vars)
                    self.store.save_image(self.current_row_ref, sc, disp_p, vertical=is_v, sheet=sh_t, caption_col=cap_c, caption=cap_v)
            elif t == "snap_err":
                disp_p = self._capture_screen(is_error=True, mode_override=s.get("mode", ""))
                sc = interpolate_text(str(s.get("save_col", "") or ""), self.vars).strip()
                if sc and disp_p:
                    is_v = str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on")
                    sh_t = interpolate_text(s.get("sheet", ""), self.vars).strip()
                    cap_c = interpolate_text(s.get("caption_col", ""), self.vars).strip()
                    cap_v = interpolate_text(s.get("caption", ""), self.vars)
                    self.store.save_image(self.current_row_ref, sc, disp_p, vertical=is_v, sheet=sh_t, caption_col=cap_c, caption=cap_v)
            elif t == "dump":
                self._exec_dump(s)
            elif t == "zip_files":
                self._exec_zip_files(s)
            elif t == "send_email":
                self._exec_send_email(s)
            elif t == "tcp_send":
                self._exec_tcp_send(s)
            elif t == "http_req":
                self._exec_http_req(s)
            elif t == "mft_sftp":
                self._exec_mft_sftp(s)
            elif t == "sql_exec":
                self._exec_sql_exec(s)
            elif t == "cl_cmd":
                self._exec_cl_cmd(s)
            elif t == "find_data":
                self._exec_find_data(s)
            elif t == "log":
                self.logger.write(interpolate_text(s.get("msg", ""), self.vars), "SCRIPT")
            elif t == "popup":
                msg = interpolate_text(s.get("msg", ""), self.vars)
                ttl = interpolate_text(s.get("title", "Notifikasi RPA"), self.vars)
                self.logger.write(f"{ttl}: {msg}", "POPUP")
                show_popup_dialog(msg, ttl)
            elif t == "ask":
                vname = str(s.get("var", "PILIHAN")).strip()
                msg = interpolate_text(s.get("msg", ""), self.vars)
                am = str(s.get("mode", "choice") or "choice").strip().lower()
                if am == "input":
                    ttl = interpolate_text(s.get("title", "Input Operator"), self.vars)
                    df_v = interpolate_text(s.get("default", ""), self.vars)
                    self.logger.write(f"Menunggu input teks operator [{vname}]: {msg}", "ASK")
                    self.vars[vname] = show_input_dialog(msg, df_v, ttl)
                else:
                    ttl = interpolate_text(s.get("title", "Konfirmasi RPA"), self.vars)
                    btns = interpolate_text(s.get("buttons", "SKIP | STOP"), self.vars)
                    self.logger.write(f"Menunggu pilihan operator: {msg}", "ASK")
                    self.vars[vname] = show_ask_dialog(msg, btns, ttl)
            elif t == "pause":
                msg = interpolate_text(s.get("msg", ""), self.vars)
                self.safety.request_pause(msg or "BREAKPOINT")
                self.safety.check_pause_and_stop(msg or "breakpoint pause")
            elif t == "break":
                raise BreakSignal()
            elif t == "continue":
                raise ContinueSignal()
            elif t == "stop":
                self.logger.write("Perintah STOP dijalankan — menghentikan seluruh proses RPA.", "STOP")
                raise ScriptStopSignal()
            elif t == "close_session":
                self.bridge.close_session()
            elif t == "if":
                cond = s.get("cond", "False")
                scr = "\n".join(self.bridge.get_screen()) if "exists(" in cond else ""
                if eval_condition(cond, self.vars, self.tables, scr):
                    self.execute_steps(s.get("thenSteps"), f"{cur_path}.then")
                elif s.get("elseSteps"):
                    self.execute_steps(s.get("elseSteps"), f"{cur_path}.else")
            elif t in ("while", "do_while"):
                self._exec_loop_block(s, cur_path)
            elif t == "for_each":
                self._exec_for_each(s, cur_path)

            if _has_trace and t not in ("if", "while", "do_while", "for_each", "call", "break", "continue", "stop", "close_session", "sleep"):
                _tr_ms = int((time.time() - _tr_t0) * 1000)
                _tr_st = self._trace_step_status(s)
                _is_screen_step = t in (
                    "press", "fill", "fill_row", "fill_at", "type", "type_at",
                    "focus", "cursor_at", "cursor_text", "read", "read_near",
                    "wait_text", "wait_ready", "snap", "snap_err", "dump", "read_subfile",
                )
                self._trace_record(
                    "AFTER",
                    _tr_desc,
                    section=_tr_sec,
                    step_path=cur_path,
                    status=_tr_st,
                    elapsed_ms=_tr_ms,
                    allow_dedup=(not _is_screen_step),
                )

            if path_prefix in ("setup", "loop", "end"):
                g_tot = int(getattr(self, "global_step_total", 0) or 0)
                g_done = int(getattr(self, "global_step_done", 0) or 0) + 1
                self.global_step_done = min(g_tot, g_done) if g_tot > 0 else g_done
                self._sync_global_step_telemetry()

    def _create_audit_pack(self):
        if str(self.headers.get("audit_pack", "yes")).lower() != "yes":
            return
        adir = resolve_local_path(self.headers.get("audit_pack_dir", os.path.join("logs", "audit_pack")))
        os.makedirs(adir, exist_ok=True)
        rname = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(self.headers.get("run_name") or "RPA_Run"))
        zpath = os.path.join(adir, f"audit_{rname}_{time.strftime('%Y%m%d_%H%M%S')}.zip")
        with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            if os.path.isfile(self.logger.log_file):
                zf.write(self.logger.log_file, f"log/{os.path.basename(self.logger.log_file)}")
            if self.store.out_path and os.path.isfile(self.store.out_path):
                zf.write(self.store.out_path, f"output/{os.path.basename(self.store.out_path)}")
            if self.trace_file_path and os.path.isfile(self.trace_file_path):
                zf.write(self.trace_file_path, f"trace/{os.path.basename(self.trace_file_path)}")
            for art in set(self.artifacts):
                if self.trace_file_path and os.path.abspath(art) == os.path.abspath(self.trace_file_path):
                    continue
                if os.path.isfile(art):
                    zf.write(art, f"evidence/{os.path.basename(art)}")
        self.logger.write(f"Audit Pack selesai -> '{to_display_path(zpath)}'", "AUDIT PACK")

    def run(self):
        t0 = time.time()
        self._run_start_epoch = t0
        exit_code = 0
        try:
            self._load_debug_vars()
            self.tables = build_table_stores(self.cfg.get("tables"))
            for _tname, tbl in self.tables.items():
                if tbl.load_error:
                    self.logger.write(tbl.load_error, "WARN")
            auth_p = self.headers.get("auth_path", "")
            if auth_p:
                self.auth_map = load_auth_vault(auth_p)

            if workflow_requires_5250(self.cfg):
                self.bridge.start()
            else:
                self.bridge.connected = False
                self.logger.write(
                    "Workflow tanpa aksi layar 5250 — berjalan mandiri tanpa memerlukan emulator PCOMM / IBM ACS.",
                    "INFO",
                )
            if self.screen_trace:
                self.logger.write(
                    f"Screen Activity Trace aktif (max {self.screen_trace.max_frames or 'unlimited'} frame) -> '{to_display_path(self.trace_file_path)}'",
                    "TRACE",
                )
            self.store.load()
            total = len(self.store.rows)
            self._total_rows_loaded = total
            self.planned_setup_steps = self._count_active_steps(self.cfg.get("setup"))
            self.planned_loop_steps = self._count_active_steps(self.cfg.get("loop")) if self.store.mode != "none" else 0
            self.planned_end_steps = self._count_active_steps(self.cfg.get("end"))
            self.global_step_total = self.planned_setup_steps + (self.planned_loop_steps * total) + self.planned_end_steps
            self.global_step_done = 0
            self.executed_steps_total = 0
            self.vars["TOTAL_ROWS"] = total
            self.vars["TOTAL_STEPS"] = self.global_step_total
            self._sync_global_step_telemetry(sec_lbl="INIT", step_idx=0, step_total=self.global_step_total, label="Preparing steps...")
            if self.store.mode != "none":
                self.logger.write(f"Total baris data ditemukan: {total}", "INFO")

            try:
                self._sql_group_plan = self._build_sql_group_plan(self.cfg.get("setup"))
                self.execute_steps(self.cfg.get("setup"), "setup")
                self.sql_sessions.finalize_auto_groups(commit_unfailed=True)
            except (BreakSignal, ContinueSignal):
                self.sql_sessions.finalize_auto_groups(commit_unfailed=True)
            finally:
                self._sql_group_plan = {}
            self.global_step_done = max(self.global_step_done, self.planned_setup_steps)
            self._sync_global_step_telemetry()

            skip_done = str(self.headers.get("skip_if_done", "yes")).lower() == "yes"
            retry_failed_only = str(self.headers.get("retry_failed_only", "no")).lower() == "yes"
            err_skip = str(self.headers.get("error_skip", "yes")).lower() == "yes"

            if self.store.mode != "none" and self.cfg.get("loop"):
                for idx_0 in range(len(self.store.rows)):
                    idx = idx_0 + 1
                    row_ref, row_dict = self.store.rows[idx_0]
                    self.safety.check_pause_and_stop(f"Baris {idx}/{total}")
                    self.current_row_ref = row_ref
                    self.vars["ROW_INDEX"] = idx
                    self.vars["HAS_ERROR"] = False
                    self._active_marks.clear()
                    self._marks_consumed = False
                    row_status = self.store.get_retry_status_value(row_dict)
                    if retry_failed_only:
                        is_failed_row = (
                            "GAGAL" in row_status
                            or "FAIL" in row_status
                            or "ERROR" in row_status
                            or row_status.startswith("ERR")
                        )
                        if not is_failed_row:
                            self.skip_count += 1
                            self.global_step_done = min(self.global_step_total, self.planned_setup_steps + (idx * self.planned_loop_steps))
                            self._sync_global_step_telemetry(sec_lbl="LOOP", label=f"Skip row {idx}/{total}")
                            self.logger.write(f"[SKIP RETRY-ONLY {idx}/{total}] Status '{row_status or '(kosong)'}' bukan baris gagal, dilewati.", "INFO")
                            continue
                    elif skip_done:
                        is_done, skip_reason = self.store.is_row_completed(row_ref, row_dict)
                        if is_done:
                            self.skip_count += 1
                            self.global_step_done = min(self.global_step_total, self.planned_setup_steps + (idx * self.planned_loop_steps))
                            self._sync_global_step_telemetry(sec_lbl="LOOP", label=f"Skip row {idx}/{total}")
                            self.logger.write(f"[SKIP DONE {idx}/{total}] Baris sudah selesai ({skip_reason}), dilewati.", "INFO")
                            continue

                    for k, v in row_dict.items():
                        self.vars[k] = v
                    self.logger.write(f"[PROGRESS {idx}/{total}] Memproses baris ke-{idx}...", "INFO")
                    self.store.begin_loop_row(row_ref)
                    row_sql_ok = False
                    try:
                        self._sql_group_plan = self._build_sql_group_plan(self.cfg.get("loop"))
                        self.execute_steps(self.cfg.get("loop"), "loop")
                        row_sql_ok = not bool(self.vars.get("HAS_ERROR"))
                        if self.vars.get("HAS_ERROR"):
                            self.fail_count += 1
                        else:
                            self.success_count += 1
                    except ContinueSignal:
                        row_sql_ok = not bool(self.vars.get("HAS_ERROR"))
                        if self.vars.get("HAS_ERROR"):
                            self.fail_count += 1
                        else:
                            self.success_count += 1
                        self.global_step_done = min(self.global_step_total, self.planned_setup_steps + (idx * self.planned_loop_steps))
                        self._sync_global_step_telemetry()
                        continue
                    except BreakSignal:
                        row_sql_ok = not bool(self.vars.get("HAS_ERROR"))
                        self.global_step_done = min(self.global_step_total, self.planned_setup_steps + (total * self.planned_loop_steps))
                        self._sync_global_step_telemetry()
                        break
                    except (ScriptStopSignal, EmergencyStopError):
                        row_sql_ok = False
                        raise
                    except Exception as row_err:
                        row_sql_ok = False
                        self.fail_count += 1
                        self.vars["HAS_ERROR"] = True
                        self.logger.write(f"Error baris ke-{idx}: {row_err}", "ERROR")
                        self._trace_record("ERROR", f"ROW ERROR: {row_err}", section="LOOP", step_path=f"row:{idx}", status="ERROR")
                        self.store.save_value(row_ref, "STATUS", "GAGAL")
                        self.store.save_value(row_ref, "KETERANGAN", str(row_err))
                        if self.cfg.get("on_error"):
                            try:
                                self.execute_steps(self.cfg.get("on_error"), "on_error")
                            except Exception as oe:
                                self.logger.write(f"Error di blok [ON_ERROR]: {oe}", "WARN")
                        self.global_step_done = min(self.global_step_total, self.planned_setup_steps + (idx * self.planned_loop_steps))
                        self._sync_global_step_telemetry()
                        if not err_skip:
                            raise
                    finally:
                        try:
                            self.sql_sessions.finalize_auto_groups(commit_unfailed=row_sql_ok)
                        except Exception:
                            pass
                        self._sql_group_plan = {}
                        self.store.end_loop_row()

            self.current_row_ref = None
            self._refresh_summary_vars(t0, write_file=True)
            try:
                self._sql_group_plan = self._build_sql_group_plan(self.cfg.get("end"))
                self.execute_steps(self.cfg.get("end"), "end")
                self.sql_sessions.finalize_auto_groups(commit_unfailed=True)
            except (BreakSignal, ContinueSignal):
                self.sql_sessions.finalize_auto_groups(commit_unfailed=True)
            finally:
                self._sql_group_plan = {}
            if self.global_step_total > 0:
                self.global_step_done = self.global_step_total
                self._sync_global_step_telemetry()

        except ScriptStopSignal:
            exit_code = 0
        except EmergencyStopError as es:
            exit_code = 2
            self.logger.write(str(es), "EMERGENCY")
            self._trace_record("ERROR", f"EMERGENCY STOP: {es}", section="EMERGENCY", step_path="emergency", status="EMERGENCY")
            if self.safety.notify_mode == "popup":
                show_popup_dialog(str(es), "STOP DARURAT RPA")
        except Exception as exc:
            exit_code = 1
            self.logger.write(f"FATAL ERROR: {exc}", "FATAL")
            self._trace_record("ERROR", f"FATAL ERROR: {exc}", section="FATAL", step_path="fatal", status="FATAL")
        finally:
            self._save_debug_vars()
            if self.debug_mode and self.debug_state_path:
                end_lines = []
                try:
                    if self.bridge.connected:
                        end_lines = self._get_visible_screen_lines()
                except Exception:
                    end_lines = []
                safe_vars = {k: v for k, v in self.vars.items() if not str(k).upper().startswith("AUTH_")}
                self._write_json_atomic(self.debug_state_path, {
                    "paused": False, "done": True, "path": "",
                    "timestamp": time.strftime("%H:%M:%S"),
                    "screen_lines": end_lines, "vars": safe_vars,
                })
            dur = round(time.time() - t0, 1)
            processed = self.success_count + self.fail_count
            self._refresh_summary_vars(t0, write_file=True)
            if self.monitor_state_path:
                self._update_monitor_state(False, phase="done", next_check_epoch=0)
            try:
                self.store.flush({
                    "run_name": self.headers.get("run_name") or self.cfg.get("name", ""),
                    "session": self.bridge.session_name,
                    "processed": processed, "success": self.success_count,
                    "failed": self.fail_count, "skipped": self.skip_count,
                    "executed_steps": self.executed_steps_total,
                    "total_steps": self.global_step_total,
                    "duration_sec": dur,
                })
            except Exception as fe:
                self.logger.write(f"Gagal menyimpan file hasil: {fe}", "ERROR")
            self.store.close()
            if self.screen_trace:
                self.logger.write(
                    f"Screen Activity Trace selesai ({self.screen_trace.frame_count} frame) -> '{to_display_path(self.trace_file_path)}'",
                    "TRACE",
                )
            if getattr(self, "temp_store", None):
                try:
                    if str(self.headers.get("save_temp_db", "no")).strip().lower() == "yes":
                        ds_list = self.temp_store.list_datasets()
                        if ds_list:
                            rname_db = self.headers.get("run_name") or self.cfg.get("name") or "RPA_Run"
                            db_dir = self.headers.get("temp_db_dir") or os.path.join("logs", "temp_db")
                            db_path = self.temp_store.backup_to_file(out_dir=db_dir, run_name=rname_db)
                            self.vars["TEMP_DB_FILE"] = to_display_path(db_path)
                            if db_path and os.path.isfile(db_path) and db_path not in self.artifacts:
                                self.artifacts.append(db_path)
                            self.logger.write(
                                f"Temp Data Store ({len(ds_list)} dataset) disimpan ke '{to_display_path(db_path)}'",
                                "INFO",
                            )
                except Exception as dbe:
                    self.logger.write(f"Gagal menyimpan file Temp Data Store (.db): {dbe}", "WARN")
                finally:
                    try:
                        self.temp_store.close()
                    except Exception:
                        pass
            try:
                self._create_audit_pack()
            except Exception as ae:
                self.logger.write(f"Gagal membuat Audit Pack: {ae}", "WARN")
            if str(self.headers.get("auto_close", "no")).lower() == "yes" and getattr(self.bridge, "connected", True):
                self.bridge.close_session()
            try:
                rolled_info = self.sql_sessions.close_all(rollback_uncommitted=True)
                if rolled_info:
                    detail = (
                        f"{rolled_info} sesi"
                        if isinstance(rolled_info, int)
                        else ", ".join(str(x) for x in rolled_info)
                    )
                    self.logger.write(
                        f"[SQL ANTI-LOCK] Sesi SQL Group yang belum di-Commit otomatis di-Rollback & ditutup ({detail})",
                        "WARN",
                    )
            except Exception as sqe:
                self.logger.write(f"Gagal menutup sesi SQL: {sqe}", "WARN")
            self.bridge.close()
            self.safety.close()
            self.logger.write(
                f"SELESAI: {processed} Diproses ({self.success_count} Sukses, {self.fail_count} Gagal, {self.skip_count} Dilewati) dalam {dur}s | Step: {self.executed_steps_total}.",
                "INFO",
            )
        return exit_code


# ==============================================================================
# 8. ENTRY POINT ENGINE (DIPANGGIL OLEH rpa_studio.py --engine ATAU STANDALONE)
# ==============================================================================

def run_engine(
    config_path,
    debug_vars_path=None,
    debug_mode=False,
    debug_state_path=None,
    debug_cmd_path=None,
    monitor_state_path=None,
):
    for _st in (sys.stdout, sys.stderr):
        if _st is not None and hasattr(_st, "reconfigure"):
            try:
                _st.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    full = resolve_local_path(config_path)
    if not full or not os.path.isfile(full):
        print(f"[FATAL] File config tidak ditemukan: {config_path}", flush=True)
        return 1
    with open(full, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    name = os.path.splitext(os.path.basename(full))[0]
    cfg = parse_config(text, name=name, file_path=to_display_path(full))
    return RPAEngine(
        cfg,
        debug_vars_path=debug_vars_path,
        debug_mode=debug_mode,
        debug_state_path=debug_state_path,
        debug_cmd_path=debug_cmd_path,
        monitor_state_path=monitor_state_path,
    ).run()


def _cli_opt(argv, flag):
    if flag in argv:
        idx = argv.index(flag)
        if idx + 1 < len(argv):
            return argv[idx + 1]
    return None


if __name__ == "__main__":
    maybe_handle_ssh_askpass()
    if len(sys.argv) < 2:
        print("Pemakaian: rpa_engine_as400.py <config.txt> [--debug-vars <f>] [--debug-mode] [--debug-state <f>] [--debug-cmd <f>] [--monitor-state <f>]")
        sys.exit(1)
    cfg_arg = sys.argv[1]
    sys.exit(run_engine(
        cfg_arg,
        debug_vars_path=_cli_opt(sys.argv, "--debug-vars"),
        debug_mode=("--debug-mode" in sys.argv),
        debug_state_path=_cli_opt(sys.argv, "--debug-state"),
        debug_cmd_path=_cli_opt(sys.argv, "--debug-cmd"),
        monitor_state_path=_cli_opt(sys.argv, "--monitor-state"),
    ))