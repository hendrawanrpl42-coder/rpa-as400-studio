# ==============================================================================
# RPA AS/400 CORE - TABLE ENGINE, DSL PARSER/SERIALIZER & EXPRESSION EVALUATOR
# Shared by rpa_engine_as400.py and rpa_studio.py (Single Source of Truth)
# 100% Offline | Python 3.14 Compatible | Clean Architecture
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

import csv
import datetime
import fnmatch
import io
import json
import os
import re
import struct
import subprocess
import sys
import zipfile

try:
    import openpyxl
except ImportError:
    openpyxl = None


# ==============================================================================
# 1. KONSTANTA GLOBAL, HEADER STANDAR & HELPER PATH
# ==============================================================================

def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = get_base_dir()

BUILTIN_VARS_SET = {
    "ROW_INDEX", "TIMESTAMP", "AUTH_PROFILE", "AUTH_USER", "AUTH_PASS",
    "FILL_OK", "FILL_REASON", "READ_OK", "READ_REASON",
    "WAIT_OK", "WAIT_MATCHED", "WAIT_REASON", "SCREEN_READY", "OIA_CODE", "OIA_STATUS",
    "LAST_LINE24", "LAST_SNAP_IMG", "LAST_ERR_IMG", "LAST_DUMP_FILE", "LAST_ZIP_FILE", "LAST_MARK_COUNT",
    "LOG_FILE", "OUTPUT_FILE", "SUBFILE_COUNT",
    "LOOKUP_OK", "HAS_ERROR", "MONITOR_LOOP", "MONITOR_ELAPSED",
    "MAIL_OK", "MAIL_REASON", "MAIL_ATTACH_COUNT",
    "CURSOR_OK", "CURSOR_REASON", "CURSOR_ROW", "CURSOR_COL",
    "SUMMARY_TEXT", "SUMMARY_FILE",
    "TOTAL_ROWS", "PROCESSED_COUNT", "SUCCESS_COUNT", "FAIL_COUNT", "SKIP_COUNT",
    "TOTAL_STEPS", "EXECUTED_STEPS", "DURATION_SEC",
    "FOUND_ROW", "FOUND_COL", "LAST_BEFORE_IMG", "LAST_AFTER_IMG",
    "SCROLL_KEY", "DUMP_PAGES", "DUMP_LINES", "DUMP_MATCH_COUNT",
    "LAST_TRACE_FILE", "TRACE_FRAME_COUNT",
    "TCP_OK", "TCP_RESP", "TCP_LEN", "TCP_MS", "TCP_ERR",
    "HTTP_OK", "HTTP_STATUS", "HTTP_BODY", "HTTP_HEADERS", "HTTP_MS", "HTTP_ERR",
    "MFT_OK", "MFT_UPLOADED_FILE", "MFT_OUT_NAME", "MFT_OUT_FILE", "MFT_READY_FILE", "MFT_READY_PATH", "MFT_CONTENT", "MFT_LINES", "MFT_ERR",
    "SQL_OK", "SQL_MS", "SQL_STATE", "SQL_CODE", "SQL_ERR", "SQL_TX_STATUS",
    "SQL_ROW_COUNT", "SQL_COL_COUNT", "SQL_COLS", "SQL_JSON", "SQL_EXPORT_FILE", "SQL_AFFECTED",
    "SQL_CLEAN_OUT", "SQL_CLEAN_JSON", "SQL_CLEAN_ROW_COUNT",
    "CL_OK", "CL_CMD", "CL_MS", "CL_OUT", "CL_LINES", "CL_SPOOL_COUNT",
    "CL_IS_TABLE", "CL_TABLE_SOURCE", "CL_ROW_COUNT", "CL_COL_COUNT", "CL_COLS", "CL_JSON",
    "CL_CLEAN_OUT", "CL_CLEAN_JSON", "CL_CLEAN_ROW_COUNT",
    "CL_JOBLOG", "CL_JOBLOG_JSON", "CL_JOBLOG_COUNT", "CL_MSG_ID", "CL_MSG", "CL_ERR", "CL_EXPORT_FILE",
    "CL_TEMP", "SQL_TEMP", "MFT_TEMP", "HTTP_TEMP", "TCP_TEMP",
    "FIND_OK", "FIND_COUNT", "FIND_SOURCE", "FIND_MS", "FIND_ROW_NUM",
    "FIND_LINE", "FIND_PREV_LINE", "FIND_NEXT_LINE", "FIND_ALL_LINES", "FIND_JSON", "FIND_ERR",
    "TEMP_DB_FILE",
    "ITEM_INDEX", "ITEM_TOTAL", "ITEM_LINE", "ITEM_JSON",
}

BUILTIN_VAR_PREFIXES = (
    "TCP_XML_", "TCP_JSON_",
    "HTTP_JSON_", "HTTP_XML_", "HTTP_HDR_",
    "MFT_XML_", "MFT_JSON_", "MFT_CSV_",
    "SQL_COL_", "CL_COL_",
    "FIND_COL_", "FIND_ROW_", "FIND_LINE_",
    "ITEM_",
)

_SQL_ROW_COL_RE = re.compile(r"^(?:SQL|CL|FIND)_R\d+_[A-Za-z0-9_]+$")


def is_builtin_var(name):
    nm = str(name or "").strip()
    return (nm in BUILTIN_VARS_SET) or nm.startswith(BUILTIN_VAR_PREFIXES) or bool(_SQL_ROW_COL_RE.match(nm))

DEFAULT_HEADERS = {
    "mode": "excel",
    "session": "A",
    "emulator": "auto",
    "auto_launch": "no",
    "ws_profile": "",
    "window_state": "MIN",
    "launch_timeout": "20",
    "auto_close": "no",
    "source_path": "data\\data.xlsx",
    "source_sheet": "",
    "output_path": "data\\data.xlsx",
    "output_sheet": "",
    "auth_path": "spv\\auth.enc",
    "log_dir": "logs\\activity",
    "capture_log_dir": "logs\\captures",
    "error_log_dir": "logs\\errors",
    "dump_log_dir": "logs\\dumps",
    "screen_trace": "no",
    "screen_trace_dir": "logs\\screen_trace",
    "screen_trace_max_frames": "5000",
    "capture_mode": "render_color",
    "emergency_mouse": "no",
    "emergency_mouse_threshold": "60",
    "emergency_hotkey": "SHIFT+ESC",
    "emergency_flag_file": "STOP.txt",
    "emergency_notify": "popup",
    "pause_hotkey": "SHIFT+F9",
    "pause_flag_file": "PAUSE.txt",
    "auto_wait_ready": "yes",
    "auto_reset_inhibit": "yes",
    "default_timeout": "15000",
    "settle_ms": "200",
    "max_reset_retry": "3",
    "dump_text_on_error": "yes",
    "generate_summary_sheet": "yes",
    "summary_position": "last",
    "skip_if_done": "yes",
    "skip_check_cols": "STATUS",
    "skip_condition": "value",
    "skip_done_values": "BERHASIL, OK, DONE, SUKSES",
    "retry_failed_only": "no",
    "error_skip": "yes",
    "auto_backup_excel": "yes",
    "backup_dir": "data\\backups",
    "start_row": "1",
    "end_row": "0",
    "audit_pack": "yes",
    "audit_pack_dir": "logs\\audit_pack",
    "audit_pack_zip": "yes",
    "mail_profile": "",
    "mail_pack_dir": "logs\\mail_pack",
    "save_temp_db": "no",
    "temp_db_dir": "logs\\temp_db",
    "run_name": "",
}


def resolve_local_path(path_str, base_dir=None):
    if not path_str:
        return ""
    p = str(path_str).strip().strip('"').strip("'")
    if not p:
        return ""
    if os.path.isabs(p):
        return p
    return os.path.join(base_dir or BASE_DIR, p)


def to_display_path(abs_path, base_dir=None):
    if not abs_path:
        return ""
    try:
        rel = os.path.relpath(abs_path, base_dir or BASE_DIR)
        if not rel.startswith(".."):
            return rel
    except Exception:
        pass
    return abs_path


def parse_duration_sec(val, default_sec=0.0):
    """Mengurai durasi seperti '500ms', '10s', '5m', '2h', '1d', atau angka detik."""
    s = str("" if val is None else val).strip().lower()
    if not s:
        return float(default_sec)
    try:
        if s.endswith("ms"):
            return max(0.0, float(s[:-2].strip() or 0) / 1000.0)
        if s.endswith("s"):
            return max(0.0, float(s[:-1].strip() or 0))
        if s.endswith("m"):
            return max(0.0, float(s[:-1].strip() or 0) * 60.0)
        if s.endswith("h"):
            return max(0.0, float(s[:-1].strip() or 0) * 3600.0)
        if s.endswith("d"):
            return max(0.0, float(s[:-1].strip() or 0) * 86400.0)
        return max(0.0, float(s))
    except Exception:
        return float(default_sec)


def parse_duration_ms(val, default_ms=15000):
    """Mengurai durasi ke milidetik: angka polos (mis. 15000) dianggap ms, sedangkan 15s/1m/500ms dikonversi otomatis."""
    s = str("" if val is None else val).strip().lower()
    if not s:
        return int(default_ms)
    try:
        if any(s.endswith(suf) for suf in ("ms", "s", "m", "h", "d")):
            return max(100, int(round(parse_duration_sec(s, default_ms / 1000.0) * 1000.0)))
        return max(100, int(round(float(s))))
    except Exception:
        return int(default_ms)


# ==============================================================================
# 1B. UNIVERSAL EXCEL ENGINE (OPENPYXL -> ZIP-EOCD REPAIR -> MICROSOFT EXCEL COM)
# ==============================================================================

_PS32_EXE = r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe"
_PS_EXE = _PS32_EXE if os.path.exists(_PS32_EXE) else "powershell.exe"
_NO_WIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)

_PS_EXCEL_READ_SCRIPT = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"
$cfg = ([Console]::In.ReadToEnd()) | ConvertFrom-Json
$absPath = [string]$cfg.path
$maxRows = [int]$cfg.max_rows

$excel = $null; $wb = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    try { $excel.ScreenUpdating = $false } catch {}
    try { $excel.AskToUpdateLinks = $false } catch {}
    # Open(Filename, UpdateLinks=0, ReadOnly=$true, Format, Password, WriteResPassword, IgnoreReadOnlyRecommended=$true)
    $wb = $excel.Workbooks.Open($absPath, 0, $true)
    $sheets = @()
    $dataMap = @{}
    $imgMap = @{}
    foreach ($ws in $wb.Worksheets) {
        $shName = [string]$ws.Name
        $sheets += $shName
        $used = $ws.UsedRange
        $rowsOut = @()
        if ($null -ne $used) {
            $lastR = [int]($used.Row + $used.Rows.Count - 1)
            $lastC = [int]($used.Column + $used.Columns.Count - 1)
            if ($maxRows -gt 0 -and $lastR -gt $maxRows) { $lastR = $maxRows }
            if ($lastR -ge 1 -and $lastC -ge 1) {
                $rng = $ws.Range($ws.Cells.Item(1, 1), $ws.Cells.Item($lastR, $lastC))
                $vals = $rng.Value
                if ($lastR -eq 1 -and $lastC -eq 1) {
                    if ($vals -is [DateTime]) {
                        $rowsOut += ,(@($vals.ToString("yyyy-MM-dd")))
                    } else {
                        $rowsOut += ,(@($vals))
                    }
                } else {
                    for ($r = 1; $r -le $lastR; $r++) {
                        $rowArr = @()
                        for ($c = 1; $c -le $lastC; $c++) {
                            $v = $vals.GetValue($r, $c)
                            if ($null -eq $v) {
                                $rowArr += $null
                            } elseif ($v -is [DateTime]) {
                                $rowArr += $v.ToString("yyyy-MM-dd")
                            } else {
                                $rowArr += $v
                            }
                        }
                        $rowsOut += ,($rowArr)
                    }
                }
            }
        }
        $dataMap[$shName] = $rowsOut
        $shImgs = @()
        try {
            foreach ($shp in $ws.Shapes) {
                try {
                    $tl = $shp.TopLeftCell
                    if ($null -ne $tl) { $shImgs += ,@([int]$tl.Row, [int]$tl.Column) }
                } catch {}
            }
        } catch {}
        $imgMap[$shName] = $shImgs
    }
    Write-Output (@{status="OK"; sheets=@($sheets); data=$dataMap; images=$imgMap} | ConvertTo-Json -Compress -Depth 6)
} catch {
    Write-Output (@{status="ERROR"; msg=$_.Exception.Message} | ConvertTo-Json -Compress)
} finally {
    if ($null -ne $wb) {
        try { $wb.Close($false) } catch {}
        try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($wb) } catch {}
    }
    if ($null -ne $excel) {
        try { $excel.Quit() } catch {}
        try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) } catch {}
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
"""

_PS_EXCEL_WRITE_SCRIPT = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"
$cfg = ([Console]::In.ReadToEnd()) | ConvertFrom-Json
$srcPath = [string]$cfg.src_path
$outPath = [string]$cfg.out_path
$sheetName = [string]$cfg.sheet_name

$excel = $null; $wb = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    try { $excel.ScreenUpdating = $false } catch {}
    try { $excel.AskToUpdateLinks = $false } catch {}

    $wb = $excel.Workbooks.Open($srcPath, 0, $false)
    $ws = $null
    if ($sheetName) {
        try { $ws = $wb.Worksheets.Item($sheetName) } catch { $ws = $wb.Worksheets.Item(1) }
    } else {
        $ws = $wb.Worksheets.Item(1)
    }

    # 1. Tambah kolom header baru bila ada
    if ($cfg.new_headers) {
        foreach ($nh in $cfg.new_headers) {
            $cell = $ws.Cells.Item(1, [int]$nh.col)
            $cell.Value2 = [string]$nh.name
            try {
                $cell.Font.Bold = $true
                $cell.Font.Color = 0xFFFFFF
                $cell.Interior.Color = 0x5F3A1E
            } catch {}
        }
    }

    # 2. Tulis nilai sel hasil loop (jaga teks angka/leading-zero agar tidak dipotong Excel)
    if ($cfg.cell_writes) {
        foreach ($cw in $cfg.cell_writes) {
            $cObj = $ws.Cells.Item([int]$cw.row, [int]$cw.col)
            if ($cw.value -is [string]) {
                try { $cObj.NumberFormat = "@" } catch {}
            }
            $cObj.Value2 = $cw.value
        }
    }

    # 3. Sematkan gambar bukti screenshot bila ada
    if ($cfg.img_writes) {
        foreach ($iw in $cfg.img_writes) {
            $imgP = [string]$iw.path
            if ($imgP -and (Test-Path -LiteralPath $imgP)) {
                $r = [int]$iw.row; $c = [int]$iw.col
                $cell = $ws.Cells.Item($r, $c)
                try {
                    if ($ws.Rows.Item($r).RowHeight -lt 112) { $ws.Rows.Item($r).RowHeight = 112 }
                    if ($ws.Columns.Item($c).ColumnWidth -lt 34) { $ws.Columns.Item($c).ColumnWidth = 34 }
                    [void]$ws.Shapes.AddPicture($imgP, 0, 1, [single]$cell.Left + 2, [single]$cell.Top + 2, 180, 108)
                } catch {
                    $cell.Value2 = $imgP
                }
            }
        }
    }

    # 4. Tulis sheet subfile bila ada
    if ($cfg.subfile_sheets) {
        foreach ($sf in $cfg.subfile_sheets) {
            $sfn = [string]$sf.name
            $wsSf = $null
            try { $wsSf = $wb.Worksheets.Item($sfn) } catch {
                $wsSf = $wb.Worksheets.Add([Type]::Missing, $wb.Worksheets.Item($wb.Worksheets.Count))
                $wsSf.Name = $sfn
            }
            $startR = 1
            if ($wsSf.UsedRange.Rows.Count -gt 1 -or $null -ne $wsSf.Cells.Item(1, 1).Value2) {
                $startR = $wsSf.UsedRange.Row + $wsSf.UsedRange.Rows.Count
            } else {
                $ci = 1
                foreach ($cn in $sf.cols) {
                    $hc = $wsSf.Cells.Item(1, $ci)
                    $hc.Value2 = [string]$cn
                    try { $hc.Font.Bold = $true; $hc.Font.Color = 0xFFFFFF; $hc.Interior.Color = 0x6E760F } catch {}
                    $ci++
                }
                $startR = 2
            }
            $rr = $startR
            foreach ($rowVals in $sf.rows) {
                $ci = 1
                foreach ($rv in $rowVals) {
                    $sfCell = $wsSf.Cells.Item($rr, $ci)
                    if ($rv -is [string]) {
                        try { $sfCell.NumberFormat = "@" } catch {}
                    }
                    $sfCell.Value2 = $rv
                    $ci++
                }
                $rr++
            }
        }
    }

    # 5. Tulis sheet Summary bila diminta
    if ($cfg.summary_rows -and $cfg.summary_rows.Count -gt 0) {
        try {
            $oldSum = $wb.Worksheets.Item("Summary")
            $oldSum.Delete()
        } catch {}
        if ([string]$cfg.summary_position -eq "first") {
            $wsSum = $wb.Worksheets.Add($wb.Worksheets.Item(1))
        } else {
            $wsSum = $wb.Worksheets.Add([Type]::Missing, $wb.Worksheets.Item($wb.Worksheets.Count))
        }
        $wsSum.Name = "Summary"
        $ri = 1
        foreach ($pair in $cfg.summary_rows) {
            $wsSum.Cells.Item($ri, 1).Value2 = [string]$pair[0]
            $wsSum.Cells.Item($ri, 2).Value2 = $pair[1]
            if ($ri -eq 1) {
                try {
                    $wsSum.Cells.Item(1, 1).Font.Bold = $true
                    $wsSum.Cells.Item(1, 1).Font.Color = 0xFFFFFF
                    $wsSum.Cells.Item(1, 1).Interior.Color = 0x5F3A1E
                    $wsSum.Cells.Item(1, 2).Interior.Color = 0x5F3A1E
                } catch {}
            } else {
                try { $wsSum.Cells.Item($ri, 1).Font.Bold = $true } catch {}
            }
            $ri++
        }
        try { $wsSum.Columns.Item(1).ColumnWidth = 24; $wsSum.Columns.Item(2).ColumnWidth = 34 } catch {}
    }

    if ($outPath -and ($outPath.ToLower() -ne $srcPath.ToLower())) {
        $parent = Split-Path -Parent $outPath
        if ($parent -and -not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
        $wb.SaveAs($outPath)
    } else {
        $wb.Save()
    }
    Write-Output (@{status="OK"} | ConvertTo-Json -Compress)
} catch {
    Write-Output (@{status="ERROR"; msg=$_.Exception.Message} | ConvertTo-Json -Compress)
} finally {
    if ($null -ne $wb) {
        try { $wb.Close($false) } catch {}
        try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($wb) } catch {}
    }
    if ($null -ne $excel) {
        try { $excel.Quit() } catch {}
        try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel) } catch {}
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
"""


def _extract_clean_zip_bytes(full_path):
    """Memperbaiki file .xlsx yang memiliki trailing bytes (mis. tag DLP/metadata) di akhir arsip ZIP."""
    with open(full_path, "rb") as f:
        raw = f.read()
    pk_start = raw.find(b"PK\x03\x04")
    if pk_start < 0:
        return None
    search_pos = len(raw)
    while True:
        eocd = raw.rfind(b"PK\x05\x06", pk_start, search_pos)
        if eocd < 0:
            return None
        if eocd + 22 <= len(raw):
            comment_len = struct.unpack_from("<H", raw, eocd + 20)[0]
            end_pos = eocd + 22 + comment_len
            if end_pos <= len(raw):
                cand = raw[pk_start:end_pos]
                try:
                    with zipfile.ZipFile(io.BytesIO(cand), "r") as zf:
                        if zf.namelist():
                            return cand
                except Exception:
                    pass
        search_pos = eocd


def open_workbook_resilient(full_path, read_only=True, data_only=True):
    """Membuka .xlsx dengan openpyxl; otomatis repair ZIP-EOCD di memori bila ada trailing bytes."""
    if openpyxl is None:
        raise RuntimeError("Library openpyxl belum terpasang.")
    try:
        return openpyxl.load_workbook(full_path, read_only=read_only, data_only=data_only), "openpyxl"
    except Exception as first_err:
        try:
            repaired = _extract_clean_zip_bytes(full_path)
            if repaired:
                wb = openpyxl.load_workbook(io.BytesIO(repaired), read_only=read_only, data_only=data_only)
                return wb, "openpyxl_repaired"
        except Exception:
            pass
        raise first_err


def excel_com_read_workbook(full_path, max_rows=0, timeout=45):
    """Fallback native Microsoft Excel COM (mendukung Sensitivity Label / RMS / DLP / .xls / .xlsb / .xlsm)."""
    abs_p = os.path.abspath(full_path)
    if not os.path.isfile(abs_p):
        return {"status": "ERROR", "msg": f"File tidak ditemukan: {full_path}"}
    try:
        res = subprocess.run(
            [_PS_EXE, "-NoProfile", "-Command", _PS_EXCEL_READ_SCRIPT],
            input=json.dumps({"path": abs_p, "max_rows": int(max_rows or 0)}, ensure_ascii=False),
            capture_output=True, text=True, encoding="utf-8", timeout=timeout, creationflags=_NO_WIN,
        )
        lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
        if not lines:
            return {"status": "ERROR", "msg": res.stderr.strip() or "Microsoft Excel COM tidak merespons."}
        return json.loads(lines[-1])
    except Exception as e:
        return {"status": "ERROR", "msg": f"Excel COM gagal membaca file: {e}"}


def excel_com_write_workbook(src_path, out_path, payload, timeout=60):
    """Menyimpan hasil update sel, gambar, subfile & summary langsung lewat Microsoft Excel COM."""
    req = dict(payload or {})
    req["src_path"] = os.path.abspath(src_path)
    req["out_path"] = os.path.abspath(out_path or src_path)
    try:
        res = subprocess.run(
            [_PS_EXE, "-NoProfile", "-Command", _PS_EXCEL_WRITE_SCRIPT],
            input=json.dumps(req, ensure_ascii=False, default=str),
            capture_output=True, text=True, encoding="utf-8", timeout=timeout, creationflags=_NO_WIN,
        )
        lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
        if not lines:
            return {"status": "ERROR", "msg": res.stderr.strip() or "Microsoft Excel COM gagal menyimpan."}
        return json.loads(lines[-1])
    except Exception as e:
        return {"status": "ERROR", "msg": f"Excel COM gagal menyimpan file: {e}"}


# ==============================================================================
# 2. FUNGSI HELPER DATA (DIPAKAI DI var:, if:, while:, lookup:)
# ==============================================================================

def fn_pad0(val, width):
    s = str("" if val is None else val).strip()
    if re.fullmatch(r"\d+\.0+", s):
        s = s.split(".", 1)[0]
    try:
        w = max(0, int(width))
    except Exception:
        w = 0
    return s.zfill(w)


def fn_clean_num(val, allow_decimal=False):
    s = str("" if val is None else val).strip()
    if not s:
        return ""
    if allow_decimal:
        s = s.replace(",", ".")
        cleaned = re.sub(r"[^0-9.\-]", "", s)
        # Sisakan hanya 1 titik desimal & tanda minus di awal
        if cleaned.count(".") > 1:
            parts = cleaned.split(".")
            cleaned = "".join(parts[:-1]) + "." + parts[-1]
        return cleaned
    if re.fullmatch(r"-?\d+\.0+", s):
        s = s.split(".", 1)[0]
    neg = "-" if s.startswith("-") else ""
    digits = re.sub(r"[^0-9]", "", s)
    return (neg + digits) if digits else ""


def fn_replace(val, old="", new=""):
    return str("" if val is None else val).replace(
        str("" if old is None else old),
        str("" if new is None else new),
    )


def fn_clean_read(val, mode=""):
    s = "" if val is None else str(val)
    m = str(mode or "").strip().lower()
    if not m or m == "none":
        return s
    if m == "trim":
        return s.strip()
    if m == "digits":
        return re.sub(r"[^0-9]", "", s)
    if m in ("no_comma", "nocomma", "remove_commas"):
        return s.replace(",", "").strip()
    return s


def fn_datefmt(val, fmt="DDMMYY"):
    if isinstance(val, (datetime.datetime, datetime.date)):
        dt = val
    else:
        raw = str("" if val is None else val).strip()
        if not raw:
            return ""
        dt = None
        for pat in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%Y%m%d", "%d%m%Y", "%d/%m/%y", "%d-%m-%y"):
            try:
                dt = datetime.datetime.strptime(raw[:10], pat)
                break
            except ValueError:
                continue
        if dt is None:
            return raw
    out = str(fmt or "DDMMYY").upper()
    if "CYY" in out:
        century = "1" if dt.year >= 2000 else "0"
        out = out.replace("CYY", century + dt.strftime("%y"))
    return (
        out.replace("YYYY", dt.strftime("%Y"))
           .replace("YY", dt.strftime("%y"))
           .replace("MM", dt.strftime("%m"))
           .replace("DD", dt.strftime("%d"))
    )


def fn_substr(val, start, length=None):
    s = str("" if val is None else val)
    st = max(0, int(start) - 1)
    if length is None or str(length).strip() == "":
        return s[st:]
    return s[st:st + max(0, int(length))]


def fn_upper(val):
    return str("" if val is None else val).upper()


def fn_lower(val):
    return str("" if val is None else val).lower()


def fn_trim(val):
    return str("" if val is None else val).strip()


def convert_type(val, col_type="str"):
    t = str(col_type or "str").strip().lower()
    if t in ("int", "integer", "angka"):
        if isinstance(val, bool):
            return int(val)
        if isinstance(val, int):
            return val
        if isinstance(val, float):
            return int(round(val))
        cleaned = fn_clean_num(val, allow_decimal=False)
        try:
            return int(cleaned) if cleaned not in ("", "-") else 0
        except Exception:
            return 0
    if t in ("float", "num", "decimal", "desimal"):
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return float(val)
        cleaned = fn_clean_num(val, allow_decimal=True)
        try:
            return float(cleaned) if cleaned not in ("", "-", ".", "-.") else 0.0
        except Exception:
            return 0.0
    if val is None:
        return ""
    if isinstance(val, (datetime.datetime, datetime.date)):
        return val.strftime("%Y-%m-%d")
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip()


# ==============================================================================
# 3. MESIN TABEL REFERENSI ([TABLE: NAMA]) — FIXED / DELIMITED / EXCEL / PLAIN
# ==============================================================================

def _normalize_sep(sep_str):
    s = str(sep_str or ",").strip()
    if s.upper() in ("TAB", "\\T", "T"):
        return "\t"
    return s if s else ","


class TableStore:
    """Memuat 1 definisi [TABLE: NAMA] dan menyediakan operasi `in` serta `lookup` multi-kolom."""

    def __init__(self, spec, base_dir=None):
        self.name = str(spec.get("name", "")).strip()
        self.file = str(spec.get("file", "")).strip()
        self.format = str(spec.get("format", "fixed")).strip().lower()
        self.skip_lines = max(0, int(spec.get("skip_lines") or 0))
        self.sep = _normalize_sep(spec.get("sep", ","))
        self.sheet = str(spec.get("sheet", "")).strip()
        self.has_header = str(spec.get("has_header", "yes")).strip().lower() in ("yes", "true", "1")
        self.case_sensitive = str(spec.get("case_sensitive", "no")).strip().lower() in ("yes", "true", "1")
        self.cols = list(spec.get("cols") or [])
        self.col_types = {str(c.get("name", "")).strip().upper(): str(c.get("type", "str")).strip().lower() for c in self.cols if c.get("name")}
        self.col_order = [str(c.get("name", "")).strip().upper() for c in self.cols if c.get("name")]
        self.rows = []
        self._plain_exact = set()
        self._plain_wild = []
        self.load_error = ""
        self._load(base_dir or BASE_DIR)

    def _load(self, base_dir):
        full = resolve_local_path(self.file, base_dir)
        if not full or not os.path.isfile(full):
            self.load_error = f"File tabel [{self.name}] tidak ditemukan: {self.file}"
            return
        try:
            if self.format == "plain":
                self._load_plain(full)
            elif self.format == "fixed":
                self._load_fixed(full)
            elif self.format == "delimited":
                self._load_delimited(full)
            elif self.format == "excel":
                self._load_excel(full)
            else:
                self._load_plain(full)
        except Exception as e:
            self.load_error = f"Gagal memuat tabel [{self.name}]: {e}"

    def _index_first_col(self, raw_val):
        s = str("" if raw_val is None else raw_val).strip()
        if not s:
            return
        ns = s if self.case_sensitive else s.upper()
        if "*" in ns or "?" in ns:
            self._plain_wild.append(ns)
        else:
            self._plain_exact.add(ns)

    def _load_plain(self, full):
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
        for ln in lines[self.skip_lines:]:
            st = ln.strip()
            if not st or st.startswith("#"):
                continue
            self.rows.append({"VALUE": st})
            self._index_first_col(st)
        if not self.col_order:
            self.col_order = ["VALUE"]
            self.col_types["VALUE"] = "str"

    def _load_fixed(self, full):
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
        parsed_cols = []
        for c in self.cols:
            cname = str(c.get("name", "")).strip().upper()
            if not cname:
                continue
            st = max(1, int(c.get("start") or 1)) - 1
            ln = max(1, int(c.get("len") or 1))
            ct = str(c.get("type", "str")).strip().lower()
            parsed_cols.append((cname, st, st + ln, ct))

        for raw in lines[self.skip_lines:]:
            if not raw.strip():
                continue
            row_dict = {}
            for cname, s_idx, e_idx, ct in parsed_cols:
                piece = raw[s_idx:e_idx].strip()
                row_dict[cname] = convert_type(piece, ct)
            self.rows.append(row_dict)
            if parsed_cols:
                self._index_first_col(row_dict[parsed_cols[0][0]])

    def _load_delimited(self, full):
        with open(full, "r", encoding="utf-8", errors="replace", newline="") as f:
            all_rows = list(csv.reader(f, delimiter=self.sep))
        data_rows = all_rows[self.skip_lines:]
        if not data_rows:
            return
        headers = []
        if self.has_header:
            headers = [str(h).strip().upper() for h in data_rows[0]]
            data_rows = data_rows[1:]
        else:
            max_c = max((len(r) for r in data_rows), default=0)
            headers = [f"COL{i + 1}" for i in range(max_c)]

        # Map custom column index overrides (start = 1-based column index)
        idx_map = {}
        for c in self.cols:
            cname = str(c.get("name", "")).strip().upper()
            if not cname:
                continue
            c_idx_raw = c.get("start")
            if c_idx_raw is not None and str(c_idx_raw).strip().isdigit():
                idx_map[cname] = max(0, int(c_idx_raw) - 1)
            elif cname in headers:
                idx_map[cname] = headers.index(cname)

        if not idx_map:
            for idx, hname in enumerate(headers):
                if hname:
                    idx_map[hname] = idx
                    if hname not in self.col_order:
                        self.col_order.append(hname)
                        self.col_types.setdefault(hname, "str")
        else:
            # Tetap sertakan header lain dari file agar tetap bisa di-get
            for idx, hname in enumerate(headers):
                if hname and hname not in idx_map:
                    idx_map[hname] = idx
                    if hname not in self.col_order:
                        self.col_order.append(hname)
                        self.col_types.setdefault(hname, "str")

        first_col = self.col_order[0] if self.col_order else (headers[0] if headers else "")
        for r in data_rows:
            if not any(str(x).strip() for x in r):
                continue
            row_dict = {}
            for cname, cidx in idx_map.items():
                raw_v = r[cidx] if cidx < len(r) else ""
                row_dict[cname] = convert_type(raw_v, self.col_types.get(cname, "str"))
            self.rows.append(row_dict)
            if first_col and first_col in row_dict:
                self._index_first_col(row_dict[first_col])

    def _load_excel(self, full):
        raw_rows = None
        try:
            wb, _ = open_workbook_resilient(full, read_only=True, data_only=True)
            try:
                sh = self.sheet if (self.sheet and self.sheet in wb.sheetnames) else wb.sheetnames[0]
                ws = wb[sh]
                raw_rows = list(ws.iter_rows(values_only=True))
            finally:
                wb.close()
        except Exception:
            com_res = excel_com_read_workbook(full)
            if com_res.get("status") != "OK":
                self.load_error = f"Gagal memuat tabel Excel [{self.name}]: {com_res.get('msg')}"
                return
            sheets = com_res.get("sheets") or []
            if not sheets:
                return
            sh = self.sheet if (self.sheet and self.sheet in sheets) else sheets[0]
            raw_rows = (com_res.get("data") or {}).get(sh) or []
        data_rows = raw_rows[self.skip_lines:]
        if not data_rows:
            return
        headers = [str(c).strip().upper() if c is not None else "" for c in data_rows[0]]
        for h in headers:
            if h and h not in self.col_order:
                self.col_order.append(h)
                self.col_types.setdefault(h, "str")
        first_col = self.col_order[0] if self.col_order else ""
        for r in data_rows[1:]:
            if not any(c is not None and str(c).strip() != "" for c in r):
                continue
            row_dict = {}
            for idx, h in enumerate(headers):
                if not h:
                    continue
                raw_v = r[idx] if idx < len(r) else ""
                row_dict[h] = convert_type(raw_v, self.col_types.get(h, "str"))
            self.rows.append(row_dict)
            if first_col and first_col in row_dict:
                self._index_first_col(row_dict[first_col])

    def __contains__(self, item):
        t = str("" if item is None else item).strip()
        if not t:
            return False
        nt = t if self.case_sensitive else t.upper()
        if nt in self._plain_exact:
            return True
        return any(fnmatch.fnmatchcase(nt, pat) for pat in self._plain_wild)

    def _val_matches(self, cell_val, target_val, col_type):
        if col_type in ("int", "float"):
            try:
                return float(cell_val) == float(convert_type(target_val, col_type))
            except Exception:
                return False
        c_str = str("" if cell_val is None else cell_val).strip()
        t_str = str("" if target_val is None else target_val).strip()
        if not self.case_sensitive:
            c_str, t_str = c_str.upper(), t_str.upper()
        if "*" in c_str or "?" in c_str:
            return fnmatch.fnmatchcase(t_str, c_str)
        if "*" in t_str or "?" in t_str:
            return fnmatch.fnmatchcase(c_str, t_str)
        return c_str == t_str

    def lookup(self, match_pairs, get_specs):
        """
        match_pairs: list[(col_name, resolved_val)]
        get_specs:   list[(col_name, target_var, resolved_default)]
        Returns: (found_bool, {target_var: typed_value})
        """
        matched_row = None
        for row in self.rows:
            ok = True
            for m_col, m_val in match_pairs:
                ck = str(m_col or "").strip().upper()
                if ck not in row:
                    ok = False
                    break
                if not self._val_matches(row[ck], m_val, self.col_types.get(ck, "str")):
                    ok = False
                    break
            if ok:
                matched_row = row
                break

        out = {}
        for g_col, target_var, def_val in get_specs:
            ck = str(g_col or "").strip().upper()
            vname = str(target_var or ck).strip().replace("[", "").replace("]", "")
            ctype = self.col_types.get(ck, "str")
            if matched_row is not None and ck in matched_row:
                out[vname] = matched_row[ck]
            else:
                if def_val is not None and str(def_val) != "":
                    out[vname] = convert_type(def_val, ctype)
                else:
                    out[vname] = 0 if ctype == "int" else (0.0 if ctype == "float" else "")
        return (matched_row is not None), out


def build_table_stores(table_specs, base_dir=None):
    stores = {}
    for spec in (table_specs or []):
        nm = str(spec.get("name", "")).strip()
        if nm:
            stores[nm] = TableStore(spec, base_dir=base_dir)
    return stores


def preview_table_file_ruler(filepath, max_lines=18, base_dir=None):
    """Membaca beberapa baris pertama file teks untuk Penggaris Posisi (Table Ruler) di Studio."""
    full = resolve_local_path(filepath, base_dir)
    if not full or not os.path.isfile(full):
        return {"status": "ERROR", "msg": f"File tidak ditemukan: {filepath}"}
    ext = os.path.splitext(full)[1].lower()
    if ext in (".xlsx", ".xls", ".xlsm", ".xlsb"):
        try:
            wb, _ = open_workbook_resilient(full, read_only=True, data_only=True)
            try:
                sheets = list(wb.sheetnames)
                preview = {}
                for sh in sheets:
                    ws = wb[sh]
                    rows = []
                    for idx, r in enumerate(ws.iter_rows(values_only=True)):
                        if idx >= max_lines:
                            break
                        rows.append([convert_type(c, "str") for c in r])
                    preview[sh] = rows
                return {"status": "OK", "kind": "excel", "sheets": sheets, "preview": preview}
            finally:
                wb.close()
        except Exception:
            com_res = excel_com_read_workbook(full, max_rows=max_lines)
            if com_res.get("status") != "OK":
                return {"status": "ERROR", "msg": com_res.get("msg", "Gagal membaca Excel.")}
            sheets = com_res.get("sheets") or []
            preview = {}
            for sh in sheets:
                raw_r = (com_res.get("data") or {}).get(sh) or []
                preview[sh] = [[convert_type(c, "str") for c in r] for r in raw_r[:max_lines]]
            return {"status": "OK", "kind": "excel", "sheets": sheets, "preview": preview}
    try:
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            lines = []
            for _ in range(max_lines):
                ln = f.readline()
                if not ln:
                    break
                lines.append(ln.rstrip("\r\n"))
        max_len = max((len(x) for x in lines), default=80)
        return {"status": "OK", "kind": "text", "lines": lines, "max_len": max(80, max_len)}
    except Exception as e:
        return {"status": "ERROR", "msg": str(e)}


# ==============================================================================
# 4. EVALUATOR EKSPRESI & SUBSTITUSI VARIABEL (SHARED ENGINE + STUDIO)
# ==============================================================================

def normalize_5250_text(s):
    """Mengganti karakter NULL (\x00) bawaan buffer field 5250 menjadi spasi biasa tanpa mengubah lebar kolom."""
    return str("" if s is None else s).replace("\x00", " ")


def normalize_5250_lines(lines):
    """Menormalisasi seluruh baris layar 5250 agar bebas karakter NULL (\x00)."""
    return [normalize_5250_text(ln) for ln in (lines or [])]


def compile_flex_search_pattern(needle, case_sensitive=False):
    """
    Menyusun regex pencarian fleksibel khusus layar 5250:
    - Jika teks terdiri dari >= 2 token (mis. hasil blok 2 field input "0001 123456"),
      spasi antar-token dicocokkan sebagai `[ \t]+` (1 atau lebih spasi pada baris yang sama)
      sehingga tidak gagal oleh sisa spasi/atribut pemisah antar-field 5250.
    - Jika hanya 1 token, mencocokkan teks literal secara eksak.
    """
    raw = normalize_5250_text(needle)
    if not raw:
        return None
    flags = 0 if case_sensitive else re.IGNORECASE
    tokens = raw.strip().split()
    if len(tokens) >= 2:
        pat_str = r"[ \t]+".join(re.escape(t) for t in tokens)
        return re.compile(pat_str, flags)
    return re.compile(re.escape(raw), flags)


def find_flex_matches_in_line(line, needle, case_sensitive=False, exact_match=False):
    """
    Mencari seluruh kemunculan `needle` pada satu baris layar 5250.
    Mengembalikan list tuple 1-based `(col_start, col_end)` sesuai posisi aktual di layar.
    Jika `exact_match=True`, kiri dan kanan kecocokan harus batas spasi/non-alfanumerik.
    """
    clean_ln = normalize_5250_text(line)
    pat = compile_flex_search_pattern(needle, case_sensitive=case_sensitive)
    if pat is None or not clean_ln:
        return []
    hits = []
    ln_len = len(clean_ln)
    for m in pat.finditer(clean_ln):
        if m.end() > m.start():
            if exact_match:
                if m.start() > 0 and (clean_ln[m.start() - 1].isalnum() or clean_ln[m.start() - 1] == "_"):
                    continue
                if m.end() < ln_len and (clean_ln[m.end()].isalnum() or clean_ln[m.end()] == "_"):
                    continue
            hits.append((m.start() + 1, m.end()))
    return hits


def find_first_text_pos_in_lines(lines, needle, case_sensitive=False, r1=1, r2=None, try_stripped_label=False):
    """
    Mencari posisi pertama `needle` di layar 5250 pada rentang baris `r1..r2` (1-based).
    Mendukung pencocokan spasi fleksibel antar-field dan mengembalikan `(row, col_start, col_end)`.
    """
    clean_lines = normalize_5250_lines(lines)
    if not clean_lines:
        return None
    lbl = normalize_5250_text(needle).strip()
    if not lbl:
        return None
    max_r = len(clean_lines)
    rr1 = max(1, int(r1 or 1))
    rr2 = min(max_r, int(r2)) if r2 is not None else max_r
    if rr2 < rr1:
        rr1, rr2 = rr2, rr1

    variants = [lbl]
    if try_stripped_label:
        stripped = re.sub(r"[\s.:=\-]+$", "", lbl).strip()
        if stripped and stripped != lbl:
            variants.append(stripped)

    case_passes = [True] if case_sensitive else [True, False]
    for cand_lbl in variants:
        for cs_flag in case_passes:
            pat = compile_flex_search_pattern(cand_lbl, case_sensitive=cs_flag)
            if pat is None:
                continue
            for r_idx in range(rr1, rr2 + 1):
                m = pat.search(clean_lines[r_idx - 1])
                if m and m.end() > m.start():
                    return r_idx, m.start() + 1, m.end()
    return None


def _parse_rows_spec_bounds(rows_spec, max_rows):
    max_r = max(1, int(max_rows or 24))
    raw = str(rows_spec or "").strip()
    if not raw:
        return 1, max_r
    m = re.match(r"^(\d+)\s*-\s*(\d+)$", raw)
    if m:
        r1 = max(1, min(max_r, int(m.group(1))))
        r2 = max(1, min(max_r, int(m.group(2))))
        return (r1, r2) if r1 <= r2 else (r2, r1)
    if raw.isdigit():
        rv = max(1, min(max_r, int(raw)))
        return rv, rv
    return 1, max_r


def find_text_pos_in_lines(
    lines, needle, case_sensitive=False, rows_spec="", occurrence="1", try_stripped_label=False
):
    """
    Mencari posisi `needle` di layar 5250 dengan dukungan filter `rows_spec` ("10" atau "6-15")
    dan `occurrence` ("1", "2", "last", atau indeks negatif "-1").
    Mengembalikan tuple 1-based `(row, col_start, col_end)` atau `None`.
    """
    clean_lines = normalize_5250_lines(lines)
    if not clean_lines:
        return None
    lbl = normalize_5250_text(needle).strip()
    if not lbl:
        return None
    rr1, rr2 = _parse_rows_spec_bounds(rows_spec, len(clean_lines))

    variants = [lbl]
    if try_stripped_label:
        stripped = re.sub(r"[\s.:=\-]+$", "", lbl).strip()
        if stripped and stripped != lbl:
            variants.append(stripped)

    case_passes = [True] if case_sensitive else [True, False]
    occ_str = str(occurrence or "1").strip().lower()

    for cand_lbl in variants:
        for cs_flag in case_passes:
            pat = compile_flex_search_pattern(cand_lbl, case_sensitive=cs_flag)
            if pat is None:
                continue
            hits = []
            for r_idx in range(rr1, rr2 + 1):
                for m in pat.finditer(clean_lines[r_idx - 1]):
                    if m.end() > m.start():
                        hits.append((r_idx, m.start() + 1, m.end()))
            if not hits:
                continue
            if occ_str == "last":
                return hits[-1]
            try:
                occ_i = int(occ_str)
            except Exception:
                occ_i = 1
            if occ_i < 0:
                idx = len(hits) + occ_i
                if 0 <= idx < len(hits):
                    return hits[idx]
                return None
            idx = max(1, occ_i) - 1
            if 0 <= idx < len(hits):
                return hits[idx]
            return None
    return None


def _safe_eval_env(vars_dict, tables_dict, screen_text=""):
    scr_clean = normalize_5250_text(screen_text)
    scr_lower = scr_clean.lower()

    def _exists(txt, cs=False):
        s = normalize_5250_text(txt)
        if not s:
            return False
        if (s in scr_clean) if cs else (s.lower() in scr_lower):
            return True
        if len(s.strip().split()) >= 2:
            pat = compile_flex_search_pattern(s, case_sensitive=cs)
            return bool(pat and pat.search(scr_clean))
        return False

    def _split_nonempty_lines(txt):
        s = "" if txt is None else str(txt)
        return [ln.strip() for ln in s.splitlines() if ln.strip() != ""]

    def _any_line_eq(txt, target):
        tgt = "" if target is None else str(target).strip()
        return any(ln == tgt for ln in _split_nonempty_lines(txt))

    def _all_lines_eq(txt, target):
        lines_ne = _split_nonempty_lines(txt)
        if not lines_ne:
            return False
        tgt = "" if target is None else str(target).strip()
        return all(ln == tgt for ln in lines_ne)

    def _any_line_contains(txt, needle):
        ndl = "" if needle is None else str(needle).strip().lower()
        if not ndl:
            return False
        return any(ndl in ln.lower() for ln in _split_nonempty_lines(txt))

    def _line_count(txt):
        return len(_split_nonempty_lines(txt))

    return {
        "_vars": vars_dict,
        "_tables": tables_dict,
        "exists": _exists,
        "any_line_eq": _any_line_eq,
        "all_lines_eq": _all_lines_eq,
        "any_line_contains": _any_line_contains,
        "line_count": _line_count,
        "pad0": fn_pad0,
        "clean_num": fn_clean_num,
        "datefmt": fn_datefmt,
        "substr": fn_substr,
        "upper": fn_upper,
        "lower": fn_lower,
        "trim": fn_trim,
        "replace": fn_replace,
        "clean_read": fn_clean_read,
        "sql_cell": lambda data, row_idx, col_key: _expr_sql_cell(data, row_idx, col_key),
        "len": len,
        "int": lambda x: convert_type(x, "int"),
        "float": lambda x: convert_type(x, "float"),
        "str": lambda x: "" if x is None else str(x),
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "True": True,
        "False": False,
    }


def _expr_sql_cell(rows_or_json, row_idx, col_key):
    """Helper ekspresi sql_cell([SQL_JSON], row_1based, 'COL_NAME') -> str."""
    rows = rows_or_json
    if isinstance(rows, str):
        s = rows.strip()
        if not s:
            return ""
        try:
            rows = json.loads(s)
        except Exception:
            return ""
    if not isinstance(rows, list) or not rows:
        return ""
    try:
        r_idx = int(str(row_idx).strip())
    except Exception:
        return ""
    if r_idx < 1 or r_idx > len(rows):
        return ""
    rec = rows[r_idx - 1]
    if not isinstance(rec, dict):
        return ""
    ck = str(col_key or "").strip()
    if ck in rec:
        v = rec[ck]
        return "" if v is None else str(v)
    ck_u = ck.upper()
    for k, v in rec.items():
        if str(k).upper() == ck_u:
            return "" if v is None else str(v)
    if ck.isdigit():
        c_i = int(ck) - 1
        vals = list(rec.values())
        if 0 <= c_i < len(vals):
            v = vals[c_i]
            return "" if v is None else str(v)
    return ""


def interpolate_text(template, vars_dict):
    """Mengganti [NAMA_VAR] pada teks biasa (fill, log, save, popup, dll.)."""
    s = str("" if template is None else template)
    if "[" not in s:
        return s

    def _repl(m):
        k = m.group(1)
        if k in vars_dict:
            v = vars_dict[k]
            return "" if v is None else str(v)
        return m.group(0)

    return re.sub(r"\[([A-Za-z0-9_]+)\]", _repl, s)


def compile_expr_tokens(expr, vars_dict, tables_dict):
    """Mengubah [VAR] menjadi akses Python aman dengan tetap menjaga tipe asli (int/float/bool/str)."""
    text = str(expr or "").strip()
    out, i, in_q = [], 0, None
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in ('"', "'"):
            if in_q == ch and (i == 0 or text[i - 1] != "\\"):
                in_q = None
            elif in_q is None:
                in_q = ch
            out.append(ch)
            i += 1
        elif ch == "[":
            e = text.find("]", i + 1)
            if e != -1:
                tok = text[i + 1:e].strip()
                if re.fullmatch(r"[A-Za-z0-9_]+", tok):
                    if in_q:
                        val = "" if vars_dict.get(tok) is None else str(vars_dict.get(tok))
                        out.append(
                            val.replace("\\", "\\\\")
                               .replace("\r", "\\r")
                               .replace("\n", "\\n")
                               .replace("\t", "\\t")
                               .replace(in_q, "\\" + in_q)
                        )
                    else:
                        if tok in tables_dict:
                            out.append(f'_tables["{tok}"]')
                        else:
                            out.append(f'_vars.get("{tok}", "")')
                    i = e + 1
                    continue
            out.append(ch)
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def eval_expr(expr, vars_dict, tables_dict, screen_text=""):
    """Mengevaluasi ekspresi `var:` (mengembalikan nilai asli int/float/str/bool)."""
    py_expr = compile_expr_tokens(expr, vars_dict, tables_dict)
    if not py_expr:
        return ""
    env = _safe_eval_env(vars_dict, tables_dict, screen_text)
    return eval(py_expr, {"__builtins__": {}}, env)


def eval_condition(cond_expr, vars_dict, tables_dict, screen_text=""):
    """Mengevaluasi ekspresi kondisi `if:` / `while:` / `do_while:` -> bool."""
    return bool(eval_expr(cond_expr, vars_dict, tables_dict, screen_text))



# ==============================================================================
# 4B. 5250 SMART FIELD MATCHER, BOUNDARY GUARD & SPEC VALIDATOR
# ==============================================================================

_SEP_STRIP_RE = re.compile(r"[\s:.\-/_|()\[\],]+")
_PIPE_OPT_KEYS = {
    "dir", "slot", "line", "spec", "field_exit", "erase", "val", "value",
    "col", "row", "rows", "len", "occurrence", "offset_col", "case",
    "style", "label", "color", "width", "end_row",
    "pages", "end", "end_text", "key", "max_pages", "keep_header", "dedup", "filter",
    "scroll", "key_down", "key_up", "top", "top_text", "start", "start_text", "scroll_sub", "on_scroll",
    "exact", "mark", "mark_target", "mark_style", "mark_label", "label_before", "label_after", "save_before", "save_after",
    "repeat", "wait_after", "wait_timeout", "timeout", "then_press", "clean", "mode", "save_col", "cursor_only",
    "vertical", "split_lines", "sheet", "caption_col", "caption",
    "split", "delim", "cols", "path", "prefix", "skip_empty", "max_loop",
}


def parse_field_spec(spec_str):
    s = str(spec_str or "").strip().upper()
    if not s:
        return None
    m = re.fullmatch(r"(ALPHA|NUM|NUMERIC|SIGNED|PASS|PASSWORD)\s*\(\s*(\d+)\s*\)", s)
    if not m:
        return None
    raw_t = m.group(1)
    max_len = int(m.group(2))
    norm_t = "NUM" if raw_t in ("NUM", "NUMERIC") else ("PASS" if raw_t in ("PASS", "PASSWORD") else raw_t)
    return {"type": norm_t, "max_len": max_len, "raw": f"{norm_t}({max_len})"}


def validate_value_against_spec(val, spec_str):
    sp = parse_field_spec(spec_str)
    if not sp:
        return ""
    s = str("" if val is None else val).strip()
    if not s:
        return ""
    if len(s) > sp["max_len"]:
        return f"panjang {len(s)} melebihi batas {sp['raw']}"
    if sp["type"] == "NUM":
        if not re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?", s):
            return f"nilai '{s}' bukan angka valid untuk {sp['raw']}"
    elif sp["type"] == "SIGNED":
        if not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", s):
            return f"nilai '{s}' bukan angka bertanda valid untuk {sp['raw']}"
    return ""


def synthesize_fields_from_screen(lines):
    """Cadangan otomatis bila COM autECLFieldList kosong: mendeteksi slot input dari garis bawah/titik/spasi setelah ':'."""
    out = []
    idx = 0
    for r_i, raw_ln in enumerate(lines or [], start=1):
        ln = str(raw_ln)
        for m in re.finditer(r"(?:_{2,}|\.{3,}|:\s{2,})", ln):
            start_pos = m.start()
            span_txt = m.group(0)
            if span_txt.startswith(":"):
                col_1b = start_pos + 2
                rem = ln[col_1b - 1:]
                sp_m = re.match(r"^\s{2,}", rem)
                if sp_m:
                    idx += 1
                    out.append({
                        "idx": idx, "row": r_i, "col": col_1b,
                        "len": max(1, len(sp_m.group(0))),
                        "type": "ALPHA", "hidden": False, "protected": False,
                        "value": "", "synthetic": True,
                    })
            else:
                idx += 1
                out.append({
                    "idx": idx, "row": r_i, "col": start_pos + 1,
                    "len": max(1, len(span_txt)),
                    "type": "NUM" if span_txt.startswith(".") else "ALPHA",
                    "hidden": False, "protected": False,
                    "value": "", "synthetic": True,
                })
    return out


def _protected_text_between(lines, fields, row_1b, col_start_1b, col_end_1b):
    if row_1b < 1 or row_1b > len(lines) or col_end_1b < col_start_1b:
        return ""
    line = lines[row_1b - 1]
    buf = list(line[max(0, col_start_1b - 1):max(0, col_end_1b)])
    for f in (fields or []):
        if f.get("protected") or int(f.get("row", 0)) != row_1b:
            continue
        fc1 = int(f.get("col", 1))
        fc2 = fc1 + max(1, int(f.get("len", 1))) - 1
        ov1 = max(col_start_1b, fc1)
        ov2 = min(col_end_1b, fc2)
        for c in range(ov1, ov2 + 1):
            idx = c - col_start_1b
            if 0 <= idx < len(buf):
                buf[idx] = " "
    return "".join(buf)


def _has_label_boundary(lines, fields, row_1b, col_start_1b, col_end_1b):
    raw = _protected_text_between(lines, fields, row_1b, col_start_1b, col_end_1b)
    return bool(re.search(r"[A-Za-z0-9]{3,}|[A-Za-z]{2,}\s*(?:[:=]|\.\s*\.)", raw))


def _make_field_spec_str(f):
    ft = str(f.get("type", "ALPHA")).upper()
    if f.get("hidden"):
        ft = "PASS"
    elif ft in ("NUMERIC", "NUM"):
        ft = "NUM"
    elif ft not in ("ALPHA", "SIGNED", "PASS"):
        ft = "ALPHA"
    flen = max(1, int(f.get("len", 1)))
    return f"{ft}({flen})"


def detect_label_candidate_fields(
    lines, fields, label_row, label_col_start, label_col_end,
    dir_filter=None, include_multiline=False,
):
    """
    Mengambil field input (unprotected) yang terhubung ke label pilihan (dengan Boundary Guard).
    - Untuk arah `right` dan `left`, pencarian STRICT hanya pada baris yang sama (`label_row`)
      agar tidak pernah menyeret field dari baris lain (termasuk saat auto-scan dari Screen Picker / + SMART FILL).
    - Jika `dir_filter` diisi ("right" | "left" | "below"), pencarian STRICT hanya pada arah &
      baris yang diminta (tidak pernah bocor ke arah berlawanan maupun baris lain).
    - Baris lanjutan (`line > 1`) HANYA aktif jika `include_multiline=True` diminta secara eksplisit
      (untuk kompatibilitas mundur config DSL lama yang menulis `line=2` dst.).
    - Untuk `dir_filter="left"`, tetap mencari di kiri pada baris yang sama meskipun ada field di kanan.
    """
    eff_fields = [f for f in (fields or []) if not f.get("protected") and not f.get("prot")]
    if not eff_fields:
        eff_fields = synthesize_fields_from_screen(lines)
    if not eff_fields:
        return []

    d_flt = str(dir_filter or "").strip().lower()
    if d_flt not in ("right", "left", "below"):
        d_flt = ""
    want_ml = bool(include_multiline) and d_flt in ("", "right")

    r_lbl = int(label_row)
    c1_lbl = int(label_col_start)
    c2_lbl = int(label_col_end)
    same_row = [f for f in eff_fields if int(f.get("row", 0)) == r_lbl]
    candidates = []

    # 1. Arah Kanan pada baris yang sama (Label -> Field di kanan)
    right_found = []
    if d_flt in ("", "right"):
        right_pool = [f for f in same_row if int(f["col"]) > c2_lbl]
        right_pool.sort(key=lambda f: int(f["col"]))
        prev_end = c2_lbl
        for rf in right_pool:
            rc = int(rf["col"])
            if _has_label_boundary(lines, eff_fields, r_lbl, prev_end + 1, rc - 1):
                break
            slot_no = len(right_found) + 1
            cand = {
                "dir": "right", "slot": slot_no, "line": 1,
                "row": int(rf["row"]), "col": rc, "len": max(1, int(rf["len"])),
                "spec": _make_field_spec_str(rf),
                "field_exit": "yes" if str(rf.get("type", "")).upper() in ("NUM", "NUMERIC", "SIGNED") else "no",
                "screen_val": str(rf.get("value", "")).strip(),
                "idx": int(rf.get("idx", 0)),
            }
            right_found.append(cand)
            candidates.append(cand)
            prev_end = rc + max(1, int(rf["len"])) - 1

    # 2. Arah Kiri pada baris yang sama (STRICT saat dir_filter="left", atau fallback auto-scan saat right_found kosong)
    if d_flt == "left" or (d_flt == "" and not right_found):
        left_pool = [f for f in same_row if (int(f["col"]) + max(1, int(f["len"])) - 1) < c1_lbl]
        left_pool.sort(key=lambda f: int(f["col"]), reverse=True)
        left_picked = []
        cur_right_edge = c1_lbl
        for lf in left_pool:
            lf_c1 = int(lf["col"])
            lf_c2 = lf_c1 + max(1, int(lf["len"])) - 1
            if _has_label_boundary(lines, eff_fields, r_lbl, lf_c2 + 1, cur_right_edge - 1):
                break
            left_picked.append(lf)
            cur_right_edge = lf_c1

        # Konsisten untuk Picker maupun Runtime: slot #1 adalah field TERDEKAT di sebelah kiri label (kanan->kiri)
        for l_idx, lf in enumerate(left_picked, start=1):
            candidates.append({
                "dir": "left", "slot": l_idx, "line": 1,
                "row": int(lf["row"]), "col": int(lf["col"]), "len": max(1, int(lf["len"])),
                "spec": _make_field_spec_str(lf),
                "field_exit": "yes" if str(lf.get("type", "")).upper() in ("NUM", "NUMERIC", "SIGNED") else "no",
                "screen_val": str(lf.get("value", "")).strip(),
                "idx": int(lf.get("idx", 0)),
            })

    # 3. Baris Lanjutan (multiline di bawah Kanan #1) — HANYA jika diminta eksplisit (include_multiline=True)
    if right_found and want_ml:
        anchor_col = right_found[0]["col"]
        max_rows = len(lines)
        for next_r in range(r_lbl + 1, max_rows + 1):
            row_flds = [f for f in eff_fields if int(f.get("row", 0)) == next_r]
            row_flds.sort(key=lambda f: int(f["col"]))
            aligned = [f for f in row_flds if abs(int(f["col"]) - anchor_col) <= 2]
            if not aligned:
                break
            af = aligned[0]
            if _has_label_boundary(lines, eff_fields, next_r, 1, int(af["col"]) - 1):
                break
            candidates.append({
                "dir": "right", "slot": 1, "line": next_r - r_lbl + 1,
                "row": int(af["row"]), "col": int(af["col"]), "len": max(1, int(af["len"])),
                "spec": _make_field_spec_str(af),
                "field_exit": "yes" if str(af.get("type", "")).upper() in ("NUM", "NUMERIC", "SIGNED") else "no",
                "screen_val": str(af.get("value", "")).strip(),
                "idx": int(af.get("idx", 0)),
            })

    # 4. Arah Bawah — STRICT hanya saat dir_filter="below", atau fallback auto-scan saat belum ada kandidat
    if (d_flt == "below" or (d_flt == "" and not candidates)) and r_lbl < len(lines):
        below_r = r_lbl + 1
        below_pool = [
            f for f in eff_fields
            if int(f.get("row", 0)) == below_r
            and not ((int(f["col"]) + max(1, int(f["len"])) - 1) < (c1_lbl - 4) or int(f["col"]) > (c2_lbl + 8))
        ]
        below_pool.sort(key=lambda f: int(f["col"]))
        for b_idx, bf in enumerate(below_pool, start=1):
            candidates.append({
                "dir": "below", "slot": b_idx, "line": 1,
                "row": int(bf["row"]), "col": int(bf["col"]), "len": max(1, int(bf["len"])),
                "spec": _make_field_spec_str(bf),
                "field_exit": "yes" if str(bf.get("type", "")).upper() in ("NUM", "NUMERIC", "SIGNED") else "no",
                "screen_val": str(bf.get("value", "")).strip(),
                "idx": int(bf.get("idx", 0)),
            })

    return candidates


def scan_screen_form_fields(lines, fields):
    """Memindai semua pasangan Label + Unprotected Input Field pada 1 layar 24x80."""
    eff_fields = [f for f in (fields or []) if not f.get("protected")]
    if not eff_fields:
        eff_fields = synthesize_fields_from_screen(lines)
    eff_fields.sort(key=lambda f: (int(f["row"]), int(f["col"])))
    claimed = set()
    groups = []

    for f in eff_fields:
        key = (int(f["row"]), int(f["col"]))
        if key in claimed:
            continue
        r = int(f["row"])
        fc = int(f["col"])
        if r < 1 or r > len(lines):
            continue
        prev_right = 0
        for pf in eff_fields:
            if int(pf["row"]) == r:
                pe = int(pf["col"]) + max(1, int(pf["len"])) - 1
                if pe < fc and pe > prev_right:
                    prev_right = pe
        raw_seg = lines[r - 1][prev_right:max(0, fc - 1)]
        # v22.24: Pertahankan seluruh karakter label hingga karakter terakhir tepat sebelum field
        # (jangan buang ':', '.', '=', '-', dll.) agar label seperti "Kode   :" tidak bertabrakan
        # dengan "Kode Cabang :" atau teks lain di layar yang sama saat runtime.
        full_lbl = raw_seg.strip()
        short_lbl = re.sub(r"[\s.:=\-]+$", "", full_lbl).strip()
        if not full_lbl or len(_SEP_STRIP_RE.sub("", full_lbl)) < 1:
            continue
        pos_in_seg = raw_seg.find(full_lbl)
        lbl_c1 = prev_right + pos_in_seg + 1
        lbl_c2 = lbl_c1 + len(full_lbl) - 1
        cands = detect_label_candidate_fields(lines, eff_fields, r, lbl_c1, lbl_c2, include_multiline=False)
        if not cands:
            continue
        for c in cands:
            claimed.add((c["row"], c["col"]))
        groups.append({
            "label": full_lbl,
            "short_label": short_lbl or full_lbl,
            "row": r,
            "col_start": lbl_c1,
            "col_end": lbl_c2,
            "candidates": cands,
        })
    return groups


def _extract_trailing_pipe_opts(text):
    raw = str(text or "")
    # Pisahkan hanya pada single '|' top-level agar operator SQL '||' tetap utuh
    spans = []
    q, depth, start, i, n = None, 0, 0, 0, len(raw)
    while i < n:
        ch = raw[i]
        if ch in ('"', "'") and (i == 0 or raw[i - 1] != "\\"):
            q = None if q == ch else (q or ch)
        elif q is None and ch in "([":
            depth += 1
        elif q is None and ch in ")]":
            depth = max(0, depth - 1)
        elif q is None and depth == 0 and ch == "|":
            if i + 1 < n and raw[i + 1] == "|":
                i += 2
                continue
            spans.append((start, i))
            start = i + 1
        i += 1
    spans.append((start, n))
    if len(spans) <= 1:
        return raw.strip(), {}

    opts = {}
    opt_indices = set()
    for idx in range(1, len(spans)):
        seg = raw[spans[idx][0]:spans[idx][1]].strip()
        m = re.match(r"^([A-Za-z_]+)\s*=\s*(.*)$", seg)
        if m and m.group(1).lower() in _PIPE_OPT_KEYS:
            opts[m.group(1).lower()] = _unesc_dsl_quoted(m.group(2).strip())
            opt_indices.add(idx)
    if not opts:
        return raw.strip(), {}
    kept = [raw[a:b].strip() for idx, (a, b) in enumerate(spans) if idx not in opt_indices]
    return " | ".join(kept).strip(), opts


def _parse_fill_slot_line(raw_line):
    work = strip_inline_comment(raw_line).strip()
    if not work:
        return None
    disabled = False
    if work.lower().startswith("@disabled "):
        disabled = True
        work = work[10:].strip()
    elif work.startswith("- "):
        disabled = True
        work = work[2:].strip()

    slot_obj = {
        "slot": "1", "dir": "right", "line": "1",
        "spec": "", "value": "", "field_exit": "no", "erase": "yes", "disabled": disabled,
    }
    for part in _split_top_level(work, "|"):
        seg = part.strip()
        if not seg:
            continue
        m_spec_eq = re.match(r"^spec\s*=\s*([A-Za-z]+\s*\(\s*\d+\s*\))\s*=\s*(.*)$", seg, re.I)
        if m_spec_eq:
            slot_obj["spec"] = m_spec_eq.group(1).strip().upper()
            slot_obj["value"] = m_spec_eq.group(2).strip()
            continue
        m_kv_eq = re.match(r"^(slot|dir|line|field_exit|erase)\s*=\s*([A-Za-z0-9_]+)\s*=\s*(.*)$", seg, re.I)
        if m_kv_eq:
            slot_obj[m_kv_eq.group(1).lower()] = m_kv_eq.group(2).strip()
            slot_obj["value"] = m_kv_eq.group(3).strip()
            continue
        m_kv = re.match(r"^([A-Za-z_]+)\s*=\s*(.*)$", seg)
        if m_kv:
            k = m_kv.group(1).lower()
            v = m_kv.group(2).strip()
            if k in ("val", "value"):
                slot_obj["value"] = v
            elif k in ("slot", "dir", "line", "field_exit", "erase"):
                slot_obj[k] = _unquote(v).lower() if k in ("dir", "field_exit", "erase") else _unquote(v)
            elif k == "spec":
                slot_obj["spec"] = _unquote(v).upper()
    return slot_obj


def _apply_automark_opts(obj, opts):
    mk = str(opts.get("mark", "")).strip().lower()
    if mk in ("after", "before_after"):
        obj["mark"] = mk
    elif mk in ("yes", "true", "1"):
        obj["mark"] = "after"
    mt = str(opts.get("mark_target", "")).strip().lower()
    if mt in ("field", "row"):
        obj["mark_target"] = mt
    ms = str(opts.get("mark_style", "")).strip().lower()
    if ms in ("fill", "box", "underline", "double", "arrow"):
        obj["mark_style"] = ms
    if "mark_label" in opts:
        obj["mark_label"] = str(opts["mark_label"])
    if "label_before" in opts:
        obj["label_before"] = str(opts["label_before"])
    if "label_after" in opts:
        obj["label_after"] = str(opts["label_after"])
    if opts.get("save_before"):
        obj["save_before"] = str(opts["save_before"]).strip()
    if opts.get("save_after"):
        obj["save_after"] = str(opts["save_after"]).strip()


def _append_automark_opts(d, opts):
    mk = str(d.get("mark", "off") or "off").strip().lower()
    if mk in ("after", "before_after"):
        opts.append(f"mark={mk}")
        mt = str(d.get("mark_target", "field") or "field").strip().lower()
        if mt == "row":
            opts.append("mark_target=row")
        ms = str(d.get("mark_style", "fill") or "fill").strip().lower()
        if ms and ms != "fill":
            opts.append(f"mark_style={ms}")
        if mk == "after":
            if "mark_label" in d and str(d.get("mark_label")) != "after":
                opts.append(f'mark_label="{_esc_dsl_quoted(str(d.get("mark_label") or ""))}"')
        elif mk == "before_after":
            if "label_before" in d and str(d.get("label_before")) != "before":
                opts.append(f'label_before="{_esc_dsl_quoted(str(d.get("label_before") or ""))}"')
            if "label_after" in d and str(d.get("label_after")) != "after":
                opts.append(f'label_after="{_esc_dsl_quoted(str(d.get("label_after") or ""))}"')
            sb = str(d.get("save_before", "") or "").strip()
            sa = str(d.get("save_after", "") or "").strip()
            if sb:
                opts.append(f"save_before={sb}")
            if sa:
                opts.append(f"save_after={sa}")


def _format_fill_opts(d):
    opts = []
    if d.get("dir") and str(d.get("dir")).lower() != "right":
        opts.append(f'dir={str(d["dir"]).lower()}')
    if d.get("slot") and str(d.get("slot")) not in ("", "1"):
        opts.append(f'slot={d["slot"]}')
    if d.get("line") and str(d.get("line")) not in ("", "1"):
        opts.append(f'line={d["line"]}')
    if str(d.get("rows", "")).strip():
        opts.append(f'rows={str(d["rows"]).strip()}')
    if str(d.get("occurrence", "")).strip().lower() not in ("", "1"):
        opts.append(f'occurrence={str(d["occurrence"]).strip()}')
    if d.get("spec"):
        opts.append(f'spec={str(d["spec"]).upper()}')
    if str(d.get("erase", "yes")).lower() == "no":
        opts.append("erase=no")
    elif str(d.get("field_exit", "no")).lower() == "yes":
        opts.append("field_exit=yes")
    _append_automark_opts(d, opts)
    return (" | " + " | ".join(opts)) if opts else ""


def extract_field_spec_checks(cfg):
    checks = []

    def _maybe_add(val_expr, spec_str, label):
        if not spec_str or not parse_field_spec(spec_str):
            return
        m = re.fullmatch(r"\[([A-Za-z0-9_]+)\]", str(val_expr or "").strip())
        if m and m.group(1) not in BUILTIN_VARS_SET:
            checks.append({"var": m.group(1), "spec": str(spec_str).upper(), "label": label})

    def _walk(steps):
        for s in (steps or []):
            if s.get("disabled"):
                continue
            t = s.get("type", "")
            if t == "fill":
                lbl = s.get("label", "")
                if isinstance(s.get("slots"), list) and s["slots"]:
                    for sl in s["slots"]:
                        if not sl.get("disabled"):
                            _maybe_add(sl.get("value"), sl.get("spec"), f"{lbl} ({sl.get('dir', 'right')} #{sl.get('slot', 1)})")
                else:
                    _maybe_add(s.get("value"), s.get("spec"), lbl)
            elif t == "fill_row":
                _maybe_add(s.get("value"), s.get("spec"), f"fill_row:{s.get('match', '')}")
            elif t == "fill_at":
                _maybe_add(s.get("value"), s.get("spec"), f"fill_at({s.get('row')},{s.get('col')})")
            if t == "if":
                _walk(s.get("thenSteps"))
                _walk(s.get("elseSteps"))
            elif t in ("while", "do_while"):
                _walk(s.get("steps"))

    _walk(cfg.get("loop"))
    for st in (cfg.get("subs") or {}).values():
        _walk(st)
    return checks


# ==============================================================================
# 5. PARSER & SERIALIZER DSL BARU (SINGLE SOURCE OF TRUTH ENGINE + STUDIO)
# ==============================================================================

def strip_inline_comment(s):
    q = None
    for i, ch in enumerate(s):
        if ch in ('"', "'") and (i == 0 or s[i - 1] != "\\"):
            q = None if q == ch else (q or ch)
        elif ch == "#" and q is None:
            return s[:i].strip()
    return s.strip()


def _unquote(s):
    t = str(s or "").strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in ('"', "'"):
        return t[1:-1]
    return t


def _split_top_level(text, sep=","):
    parts, buf, q, depth = [], [], None, 0
    for i, ch in enumerate(text):
        if ch in ('"', "'") and (i == 0 or text[i - 1] != "\\"):
            q = None if q == ch else (q or ch)
            buf.append(ch)
        elif q is None and ch in "([":
            depth += 1
            buf.append(ch)
        elif q is None and ch in ")]":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif q is None and depth == 0 and ch == sep:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if buf or parts:
        parts.append("".join(buf).strip())
    return parts


def _find_unquoted(text, target_char):
    q = None
    for i, ch in enumerate(text):
        if ch in ('"', "'") and (i == 0 or text[i - 1] != "\\"):
            q = None if q == ch else (q or ch)
        elif q is None and ch == target_char:
            return i
    return -1


def parse_var_structured(expr_str):
    """Mendeteksi apakah ekspresi `var:` cocok dengan operasi dropdown di UI."""
    s = str(expr_str or "").strip()
    m = re.fullmatch(r"pad0\((.+),\s*(\d+)\)", s)
    if m:
        return {"op": "pad0", "arg1": m.group(1).strip(), "arg2": m.group(2).strip(), "arg3": "", "expr": s}
    m = re.fullmatch(r"datefmt\((.+),\s*[\"']([^\"']+)[\"']\)", s)
    if m:
        return {"op": "datefmt", "arg1": m.group(1).strip(), "arg2": m.group(2).strip(), "arg3": "", "expr": s}
    m = re.fullmatch(r"clean_num\((.+)\)", s)
    if m:
        args = _split_top_level(m.group(1), ",")
        return {"op": "clean_num", "arg1": args[0] if args else "", "arg2": args[1] if len(args) > 1 else "False", "arg3": "", "expr": s}
    m = re.fullmatch(r"substr\((.+)\)", s)
    if m:
        args = _split_top_level(m.group(1), ",")
        return {"op": "substr", "arg1": args[0] if args else "", "arg2": args[1] if len(args) > 1 else "1", "arg3": args[2] if len(args) > 2 else "", "expr": s}
    m = re.fullmatch(r"replace\((.+)\)", s)
    if m:
        args = _split_top_level(m.group(1), ",")
        return {
            "op": "replace",
            "arg1": args[0].strip() if len(args) > 0 else "",
            "arg2": _unquote(args[1]) if len(args) > 1 else "",
            "arg3": _unquote(args[2]) if len(args) > 2 else "",
            "expr": s,
        }
    m = re.fullmatch(r"(upper|lower|trim|int|float)\((.+)\)", s)
    if m:
        return {"op": m.group(1), "arg1": m.group(2).strip(), "arg2": "", "arg3": "", "expr": s}
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"' and '"' not in s[1:-1].replace('\\"', ''):
        return {"op": "set", "arg1": _unquote(s), "arg2": "", "arg3": "", "expr": s}
    return {"op": "expr", "arg1": "", "arg2": "", "arg3": "", "expr": s}


def build_var_expr(step):
    op = str(step.get("op", "expr")).strip().lower()
    a1 = str(step.get("arg1", "")).strip()
    a2 = str(step.get("arg2", "")).strip()
    a3 = str(step.get("arg3", "")).strip()
    if op == "set":
        if not a1:
            return '""'
        if (a1.startswith('"') and a1.endswith('"')) or (a1.startswith("'") and a1.endswith("'")):
            return a1
        return f'"{_esc_dsl_quoted(a1)}"'
    if op == "pad0":
        return f"pad0({a1 or '[VAR]'}, {a2 or '4'})"
    if op == "datefmt":
        return f'datefmt({a1 or "[TANGGAL]"}, "{a2 or "DDMMYY"}")'
    if op == "clean_num":
        return f"clean_num({a1 or '[VAR]'}, True)" if a2.lower() in ("true", "yes", "1") else f"clean_num({a1 or '[VAR]'})"
    if op == "substr":
        return f"substr({a1 or '[VAR]'}, {a2 or '1'}, {a3})" if a3 else f"substr({a1 or '[VAR]'}, {a2 or '1'})"
    if op == "replace":
        return f'replace({a1 or "[VAR]"}, "{_esc_dsl_quoted(a2)}", "{_esc_dsl_quoted(a3)}")'
    if op in ("upper", "lower", "trim", "int", "float"):
        return f"{op}({a1 or '[VAR]'})"
    return str(step.get("expr", "")).strip()


def _strip_step_prefixes(line):
    work = str(line or "").strip()
    disabled = False
    breakpoint = False
    while True:
        lo = work.lower()
        if lo.startswith("@disabled "):
            disabled = True
            work = work[10:].strip()
        elif lo.startswith("@bp "):
            breakpoint = True
            work = work[4:].strip()
        else:
            break
    return work, disabled, breakpoint


def _parse_while_clause(raw_clause, default_max_loop="5"):
    """Mengurai klausa while: `<cond>, mode: monitor, interval: 10s, max_wait: 1h` (max_loop opsional)."""
    work = str(raw_clause or "").strip()
    opts = {
        "mode": "fast",
        "max_loop": str(default_max_loop),
        "interval": "10s",
        "max_wait": "1h",
    }
    has_ml = False
    parts = _split_top_level(work, ",")
    cond_parts = []
    for p in parts:
        m = re.match(r"^(mode|max_loop|interval|max_wait)\s*:\s*(.+)$", p.strip(), re.I)
        if m:
            k = m.group(1).lower()
            v = _unquote(m.group(2).strip())
            if k == "mode":
                opts["mode"] = "monitor" if v.lower().startswith("mon") else "fast"
            elif k == "max_loop":
                opts["max_loop"] = v
                has_ml = True
            elif k == "interval":
                opts["interval"] = v
            elif k == "max_wait":
                opts["max_wait"] = v
        else:
            cond_parts.append(p)
    if opts["mode"] == "monitor" and not has_ml:
        opts["max_loop"] = "0"
    cond = ", ".join(cond_parts).strip()
    return cond, opts



def _esc_dsl_quoted(s):
    return (
        str("" if s is None else s)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r\n", "\\n")
        .replace("\r", "\\n")
        .replace("\n", "\\n")
    )


def _unesc_dsl_quoted(s):
    t = str("" if s is None else s).strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in ('"', "'"):
        t = t[1:-1]
    out, i, n = [], 0, len(t)
    while i < n:
        ch = t[i]
        if ch == "\\" and i + 1 < n:
            nxt = t[i + 1]
            if nxt == "n":
                out.append("\n")
                i += 2
                continue
            if nxt == "t":
                out.append("\t")
                i += 2
                continue
            if nxt in ('"', "'", "\\"):
                out.append(nxt)
                i += 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _parse_pipe_kv_map(body):
    kv = {}
    for seg in _split_top_level(body, "|"):
        part = seg.strip()
        if not part:
            continue
        eq = _find_unquoted(part, "=")
        if eq > -1:
            k = part[:eq].strip().lower()
            v = _unesc_dsl_quoted(part[eq + 1:].strip())
            kv[k] = v
    return kv

def parse_single_command(line):
    raw, disabled, breakpoint = _strip_step_prefixes(line)

    lo = raw.lower()
    tok = strip_inline_comment(lo).rstrip(":").strip()

    def _wrap(obj):
        if disabled:
            obj["disabled"] = True
        if breakpoint:
            obj["breakpoint"] = True
        return obj

    if tok in ("break", "continue", "stop", "close_session"):
        return _wrap({"type": tok})
    if tok == "pause" or lo.startswith("pause:"):
        msg = _unquote(raw.split(":", 1)[1].strip()) if ":" in raw else ""
        return _wrap({"type": "pause", "msg": msg})
    if lo.startswith("snap_err:"):
        raw_after = strip_inline_comment(raw.split(":", 1)[1]).strip()
        main_b, opts = _extract_trailing_pipe_opts(raw_after)
        m_val = _unquote(main_b).strip().lower()
        if m_val not in ("render_color", "render"):
            m_val = ""
        if not m_val and opts.get("mode"):
            cand = _unquote(opts.get("mode")).strip().lower()
            if cand in ("render_color", "render"):
                m_val = cand
        obj = {"type": "snap_err"}
        if m_val:
            obj["mode"] = m_val
        if opts.get("save_col"):
            obj["save_col"] = str(opts["save_col"]).strip()
        if str(opts.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on"):
            obj["vertical"] = "yes"
        if opts.get("sheet"):
            obj["sheet"] = str(opts["sheet"]).strip()
        if opts.get("caption_col"):
            obj["caption_col"] = str(opts["caption_col"]).strip()
        if opts.get("caption"):
            obj["caption"] = str(opts["caption"])
        return _wrap(obj)
    if lo.startswith("snap:"):
        raw_after = strip_inline_comment(raw.split(":", 1)[1]).strip()
        main_b, opts = _extract_trailing_pipe_opts(raw_after)
        m_val = _unquote(main_b).strip().lower()
        if m_val not in ("render_color", "render"):
            m_val = ""
        if not m_val and opts.get("mode"):
            cand = _unquote(opts.get("mode")).strip().lower()
            if cand in ("render_color", "render"):
                m_val = cand
        obj = {"type": "snap"}
        if m_val:
            obj["mode"] = m_val
        if opts.get("save_col"):
            obj["save_col"] = str(opts["save_col"]).strip()
        if str(opts.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on"):
            obj["vertical"] = "yes"
        if opts.get("sheet"):
            obj["sheet"] = str(opts["sheet"]).strip()
        if opts.get("caption_col"):
            obj["caption_col"] = str(opts["caption_col"]).strip()
        if opts.get("caption"):
            obj["caption"] = str(opts["caption"])
        return _wrap(obj)

    if ":" not in raw:
        return _wrap({"type": "raw", "raw": raw})

    cmd, body = raw.split(":", 1)
    cmd = cmd.strip().lower()
    body = body.strip()

    if cmd == "focus":
        main_b, opts = _extract_trailing_pipe_opts(body)
        obj = {"type": "focus", "label": _unquote(main_b)}
        if opts.get("dir"):
            obj["dir"] = opts["dir"]
        if opts.get("slot"):
            obj["slot"] = opts["slot"]
        if opts.get("rows"):
            obj["rows"] = opts["rows"].strip()
        if opts.get("occurrence"):
            obj["occurrence"] = opts["occurrence"].strip()
        if opts.get("then_press"):
            obj["then_press"] = str(opts["then_press"]).strip().upper()
        return _wrap(obj)
    if cmd == "cursor_at":
        main_b, opts = _extract_trailing_pipe_opts(strip_inline_comment(body))
        coords = [x.strip() for x in main_b.split(",")]
        obj = {
            "type": "cursor_at",
            "row": coords[0] if len(coords) > 0 and coords[0] else "1",
            "col": coords[1] if len(coords) > 1 and coords[1] else "1",
        }
        if opts.get("then_press"):
            obj["then_press"] = str(opts["then_press"]).strip().upper()
        return _wrap(obj)
    if cmd == "cursor_text":
        main_b, opts = _extract_trailing_pipe_opts(body)
        obj = {
            "type": "cursor_text",
            "text": _unquote(main_b),
            "rows": opts.get("rows", ""),
            "occurrence": opts.get("occurrence", "1"),
            "offset_col": opts.get("offset_col", "0"),
            "case": opts.get("case", "no").lower(),
        }
        if opts.get("then_press"):
            obj["then_press"] = str(opts["then_press"]).strip().upper()
        return _wrap(obj)
    if cmd == "press":
        main_b, opts = _extract_trailing_pipe_opts(strip_inline_comment(body))
        obj = {"type": "press", "key": main_b.strip().upper()}
        if opts.get("repeat") and str(opts["repeat"]).strip() not in ("", "1"):
            obj["repeat"] = str(opts["repeat"]).strip()
        if opts.get("wait_after"):
            obj["wait_after"] = str(opts["wait_after"]).strip()
        if opts.get("wait_timeout"):
            obj["wait_timeout"] = str(opts["wait_timeout"]).strip()
        return _wrap(obj)
    if cmd == "type":
        val_part, opts = _extract_trailing_pipe_opts(body)
        obj = {"type": "type", "value": val_part}
        if opts.get("spec"):
            obj["spec"] = opts["spec"].upper()
        if opts.get("field_exit"):
            obj["field_exit"] = opts["field_exit"].lower()
        if opts.get("erase"):
            obj["erase"] = opts["erase"].lower()
        _apply_automark_opts(obj, opts)
        return _wrap(obj)
    if cmd == "use_auth":
        return _wrap({"type": "use_auth", "alias": _unquote(strip_inline_comment(body))})
    if cmd == "call":
        return _wrap({"type": "call", "sub": strip_inline_comment(body)})
    if cmd == "sleep":
        return _wrap({"type": "sleep", "sec": strip_inline_comment(body)})
    if cmd == "wait_ready":
        return _wrap({"type": "wait_ready", "timeout": strip_inline_comment(body)})
    if cmd == "mark":
        safe_body = re.sub(r'(color\s*=\s*)(#[0-9A-Fa-f]{3,6})\b', r'\1"\2"', body)
        clean_body = strip_inline_comment(safe_body).strip()
        main_b, opts = _extract_trailing_pipe_opts(clean_body)
        m_low = main_b.strip().lower()
        if m_low in ("clear", "reset", "none"):
            return _wrap({"type": "mark", "mode": "clear"})
        st = str(opts.get("style", "fill") or "fill").strip().lower()
        if st not in ("fill", "box", "underline", "double", "arrow"):
            st = "fill"
        lbl = str(opts.get("label", "")).strip()
        col_hex = str(opts.get("color", "")).strip()
        wid = str(opts.get("width", "")).strip()

        def _attach_mark_common(o):
            o["style"] = st
            if lbl:
                o["label"] = lbl
            if col_hex:
                o["color"] = col_hex
            if wid:
                o["width"] = wid
            return o

        if m_low.startswith("coord"):
            rest = main_b[5:].strip().lstrip(":").strip()
            parts = [x.strip() for x in rest.split(",")]
            r_raw = parts[0] if len(parts) > 0 and parts[0] else "1"
            end_r = str(opts.get("end_row", "")).strip()
            mr = re.fullmatch(r"R?(\d+)\s*-\s*R?(\d+)", r_raw, re.I)
            if mr:
                r_start = mr.group(1)
                if not end_r:
                    end_r = mr.group(2)
            else:
                r_start = re.sub(r"^[Rr](?=\d)", "", r_raw).strip() or "1"
            c_val = re.sub(r"^[Cc](?=\d)", "", parts[1]).strip() if len(parts) > 1 and parts[1] else "1"
            l_val = re.sub(r"^[Ll](?=\d)", "", parts[2]).strip() if len(parts) > 2 and parts[2] else "10"
            obj = {"type": "mark", "mode": "coord", "row": r_start, "col": c_val, "len": l_val}
            if end_r and end_r != r_start:
                obj["end_row"] = end_r
            return _wrap(_attach_mark_common(obj))

        if m_low.startswith("field"):
            rest = main_b[5:].strip().lstrip(":").strip()
            obj = {
                "type": "mark",
                "mode": "field",
                "target": _unquote(rest),
                "dir": str(opts.get("dir", "right") or "right").strip().lower(),
                "slot": str(opts.get("slot", "1") or "1").strip().lower(),
                "line": str(opts.get("line", "1") or "1").strip(),
            }
            if str(opts.get("rows", "")).strip():
                obj["rows"] = str(opts["rows"]).strip()
            if str(opts.get("occurrence", "")).strip().lower() not in ("", "1"):
                obj["occurrence"] = str(opts["occurrence"]).strip().lower()
            return _wrap(_attach_mark_common(obj))

        # Default: text mode (mark: text "..." | rows=... | occurrence=... | case=...)
        rest = main_b[4:].strip().lstrip(":").strip() if m_low.startswith("text") else main_b.strip()
        obj = {
            "type": "mark",
            "mode": "text",
            "text": _unquote(rest),
            "rows": str(opts.get("rows", "")).strip(),
            "occurrence": str(opts.get("occurrence", "1") or "1").strip().lower(),
            "case": str(opts.get("case", "no") or "no").strip().lower(),
        }
        return _wrap(_attach_mark_common(obj))
    if cmd == "dump":
        file_part, opts = _extract_trailing_pipe_opts(body)
        obj = {"type": "dump", "file": _unquote(file_part) or "dump_row_[ROW_INDEX].txt"}
        pages_v = str(opts.get("pages", "")).strip().lower()
        if pages_v in ("all", "multi", "multi-page", "multipage"):
            obj["pages"] = "all"
            if opts.get("rows"):
                obj["rows"] = str(opts["rows"]).strip()
            if "end" in opts:
                obj["end"] = str(opts["end"])
            elif "end_text" in opts:
                obj["end"] = str(opts["end_text"])
            else:
                obj["end"] = "Bottom"
            key_v = str(opts.get("key", "PAGEDOWN") or "PAGEDOWN").strip().upper()
            obj["key"] = key_v if key_v in ("PAGEDOWN", "PAGEUP", "ENTER") else "PAGEDOWN"
            obj["max_pages"] = str(opts.get("max_pages", "100") or "100").strip()
            obj["keep_header"] = "no" if str(opts.get("keep_header", "yes")).strip().lower() == "no" else "yes"
            obj["dedup"] = "no" if str(opts.get("dedup", "yes")).strip().lower() == "no" else "yes"
            if opts.get("filter"):
                obj["filter"] = str(opts["filter"])
        return _wrap(obj)
    if cmd == "log":
        return _wrap({"type": "log", "msg": body})
    if cmd == "fill":
        eq = _find_unquoted(body, "=")
        if eq > -1:
            lbl = _unquote(body[:eq])
            val_part, opts = _extract_trailing_pipe_opts(body[eq + 1:].strip())
            obj = {"type": "fill", "label": lbl, "value": val_part}
            if opts.get("dir"):
                obj["dir"] = opts["dir"]
            if opts.get("slot"):
                obj["slot"] = opts["slot"]
            if opts.get("line"):
                obj["line"] = opts["line"]
            if opts.get("rows"):
                obj["rows"] = opts["rows"].strip()
            if opts.get("occurrence"):
                obj["occurrence"] = opts["occurrence"].strip()
            if opts.get("spec"):
                obj["spec"] = opts["spec"].upper()
            if opts.get("field_exit"):
                obj["field_exit"] = opts["field_exit"].lower()
            if opts.get("erase"):
                obj["erase"] = opts["erase"].lower()
            _apply_automark_opts(obj, opts)
            return _wrap(obj)
    if cmd == "fill_row":
        main_b, opts = _extract_trailing_pipe_opts(body)
        eq = _find_unquoted(main_b, "=")
        if eq > -1:
            match_expr = _unquote(main_b[:eq])
            val_expr = main_b[eq + 1:].strip()
        else:
            match_expr = _unquote(main_b)
            val_expr = opts.get("val", opts.get("value", ""))
        fr_obj = {
            "type": "fill_row", "match": match_expr, "value": val_expr,
            "col": opts.get("col", ""), "dir": opts.get("dir", "left"),
            "rows": opts.get("rows", ""), "spec": opts.get("spec", "").upper(),
            "field_exit": opts.get("field_exit", "no").lower(),
        }
        if opts.get("slot"):
            fr_obj["slot"] = str(opts["slot"]).strip()
        if opts.get("erase"):
            fr_obj["erase"] = opts["erase"].lower()
        sc = str(opts.get("scroll", "")).strip().lower()
        if sc in ("auto", "down", "up", "top_down", "off"):
            fr_obj["scroll"] = sc
        if opts.get("key_down"):
            fr_obj["key_down"] = str(opts["key_down"]).strip().upper()
            fr_obj["scroll_keys"] = "custom"
        if opts.get("key_up"):
            fr_obj["key_up"] = str(opts["key_up"]).strip().upper()
            fr_obj["scroll_keys"] = "custom"
        if opts.get("max_pages"):
            fr_obj["max_pages"] = str(opts["max_pages"]).strip()
        if "end" in opts or "end_text" in opts:
            fr_obj["end"] = opts["end"] if "end" in opts else opts["end_text"]
        if opts.get("top") or opts.get("top_text") or opts.get("start") or opts.get("start_text"):
            fr_obj["top"] = opts.get("top") or opts.get("top_text") or opts.get("start") or opts.get("start_text")
        if opts.get("scroll_sub") or opts.get("on_scroll"):
            fr_obj["scroll_sub"] = str(opts.get("scroll_sub") or opts.get("on_scroll")).strip()
            if fr_obj["scroll_sub"]:
                fr_obj["after_scroll"] = "sub"
        if str(opts.get("exact", "")).strip().lower() in ("yes", "true", "1"):
            fr_obj["exact"] = "yes"
        if str(opts.get("cursor_only", "")).strip().lower() in ("yes", "true", "1"):
            fr_obj["cursor_only"] = "yes"
        if opts.get("then_press"):
            fr_obj["then_press"] = str(opts["then_press"]).strip().upper()
        _apply_automark_opts(fr_obj, opts)
        return _wrap(fr_obj)
    if cmd == "read_near":
        eq = _find_unquoted(body, "=")
        if eq > -1:
            v = body[:eq].replace("[", "").replace("]", "").strip()
            lbl_part, opts = _extract_trailing_pipe_opts(body[eq + 1:].strip())
            rn_obj = {
                "type": "read_near", "var": v, "label": _unquote(lbl_part),
                "dir": opts.get("dir", "right"), "slot": opts.get("slot", "1"),
                "len": opts.get("len", "20"),
            }
            if opts.get("rows"):
                rn_obj["rows"] = opts["rows"].strip()
            if opts.get("occurrence"):
                rn_obj["occurrence"] = opts["occurrence"].strip()
            if opts.get("clean"):
                rn_obj["clean"] = str(opts["clean"]).strip().lower()
            return _wrap(rn_obj)
    if cmd in ("fill_at", "type_at"):
        eq = _find_unquoted(body, "=")
        if eq > -1:
            coords = [x.strip() for x in body[:eq].split(",")]
            r = coords[0] if len(coords) > 0 else "1"
            c = coords[1] if len(coords) > 1 else "1"
            val_part, opts = _extract_trailing_pipe_opts(body[eq + 1:].strip())
            obj = {"type": cmd, "row": r, "col": c, "value": val_part}
            if opts.get("spec"):
                obj["spec"] = opts["spec"].upper()
            if opts.get("field_exit"):
                obj["field_exit"] = opts["field_exit"].lower()
            if opts.get("erase"):
                obj["erase"] = opts["erase"].lower()
            if cmd == "fill_at":
                _apply_automark_opts(obj, opts)
            return _wrap(obj)
    if cmd == "read":
        eq = _find_unquoted(body, "=")
        if eq > -1:
            v = body[:eq].replace("[", "").replace("]", "").strip()
            rhs_main, opts = _extract_trailing_pipe_opts(strip_inline_comment(body[eq + 1:]).strip())
            if rhs_main.strip().lower() == "line24" or str(opts.get("mode", "")).strip().lower() == "line24":
                obj = {"type": "read", "var": v, "mode": "line24", "row": "24", "col": "1", "len": "80"}
            else:
                parts = [x.strip() for x in rhs_main.split(",")]
                obj = {
                    "type": "read", "var": v,
                    "row": parts[0] if len(parts) > 0 and parts[0] else "1",
                    "col": parts[1] if len(parts) > 1 and parts[1] else "1",
                    "len": parts[2] if len(parts) > 2 and parts[2] else "10",
                }
            if opts.get("clean"):
                obj["clean"] = str(opts["clean"]).strip().lower()
            return _wrap(obj)
    if cmd == "read_subfile":
        obj = {"type": "read_subfile", "rows": "8-18", "cols": "", "end_text": "Bottom", "max_pages": "50", "out_sheet": "Subfile_Data", "tag": "", "out_file": ""}
        for part in _split_top_level(body, ","):
            if ":" in part:
                k, v = part.split(":", 1)
                kl = k.strip().lower()
                if kl in obj:
                    obj[kl] = _unquote(v)
        return _wrap(obj)
    if cmd == "wait_text":
        main_b, opts = _extract_trailing_pipe_opts(body)
        parts = _split_top_level(main_b, ",")
        txt = _unquote(parts[0]) if parts else ""
        tmo = (parts[1].strip() if len(parts) > 1 and parts[1].strip() else "") or str(opts.get("timeout", "") or "").strip() or "10s"
        obj = {"type": "wait_text", "text": txt, "timeout": tmo}
        wm = str(opts.get("mode", "")).strip().lower()
        if wm in ("disappear", "gone", "hide"):
            obj["mode"] = "disappear"
        return _wrap(obj)
    if cmd in ("save", "save_img"):
        eq = _find_unquoted(body, "=")
        if eq > -1:
            col_s = body[:eq].strip()
            rhs_raw = body[eq + 1:].strip()
            val_main, s_opts = _extract_trailing_pipe_opts(rhs_raw)
            obj = {"type": cmd, "col": col_s, "value": val_main.strip()}
            if str(s_opts.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on"):
                obj["vertical"] = "yes"
            if str(s_opts.get("split_lines", "")).strip().lower() in ("yes", "true", "1", "on"):
                obj["split_lines"] = "yes"
            if s_opts.get("sheet"):
                obj["sheet"] = str(s_opts["sheet"]).strip()
            if s_opts.get("caption_col"):
                obj["caption_col"] = str(s_opts["caption_col"]).strip()
            if s_opts.get("caption"):
                obj["caption"] = str(s_opts["caption"])
            return _wrap(obj)
    if cmd == "var":
        eq = _find_unquoted(body, "=")
        if eq > -1:
            v = body[:eq].replace("[", "").replace("]", "").strip()
            ex = body[eq + 1:].strip()
            info = parse_var_structured(ex)
            return _wrap({"type": "var", "var": v, **info})
    if cmd == "popup":
        mt = re.search(r",\s*title\s*:\s*(.*)$", body, re.I)
        msg = _unquote(body[:mt.start()]) if mt else _unquote(body)
        title = _unquote(mt.group(1)) if mt else "Notifikasi RPA"
        return _wrap({"type": "popup", "msg": msg, "title": title})
    if cmd == "ask":
        eq = _find_unquoted(body, "=")
        if eq > -1:
            v = body[:eq].replace("[", "").replace("]", "").strip()
            rhs = body[eq + 1:].strip()
            title, buttons, ask_mode, def_val = "Konfirmasi RPA", "SKIP | STOP", "choice", ""
            parts = _split_top_level(rhs, ",")
            msg_parts = []
            for p in parts:
                ps = p.strip()
                mk = re.match(r"^(title|buttons|mode|default)\s*:\s*(.*)$", ps, re.I)
                if mk:
                    kk = mk.group(1).lower()
                    vv = _unquote(mk.group(2))
                    if kk == "title":
                        title = vv
                    elif kk == "buttons":
                        buttons = vv
                    elif kk == "mode":
                        ask_mode = vv.strip().lower() or "choice"
                    elif kk == "default":
                        def_val = vv
                else:
                    msg_parts.append(p)
            obj = {"type": "ask", "var": v, "msg": _unquote(",".join(msg_parts)), "buttons": buttons, "title": title}
            if ask_mode == "input":
                obj["mode"] = "input"
                if def_val:
                    obj["default"] = def_val
            return _wrap(obj)
    if cmd == "send_email":
        kv = _parse_pipe_kv_map(body)
        return _wrap({
            "type": "send_email",
            "profile": kv.get("profile", ""),
            "to": kv.get("to", ""),
            "cc": kv.get("cc", ""),
            "bcc": kv.get("bcc", ""),
            "subject": kv.get("subject", ""),
            "body": kv.get("body", ""),
            "attach": kv.get("attach", ""),
            "zip": kv.get("zip", "yes").lower(),
            "zip_name": kv.get("zip_name", ""),
            "max_mb": kv.get("max_mb", "10"),
            "only_if_files": kv.get("only_if_files", "no").lower(),
            "action": kv.get("action", "send").lower(),
        })
    if cmd == "zip_files":
        kv = _parse_pipe_kv_map(body)
        return _wrap({
            "type": "zip_files",
            "files": kv.get("files", "@DUMPS"),
            "out": kv.get("out", ""),
            "max_mb": kv.get("max_mb", "10"),
        })
    if cmd == "tcp_send":
        kv = _parse_pipe_kv_map(body)
        return _wrap({
            "type": "tcp_send",
            "profile": kv.get("profile", ""),
            "host": kv.get("host", ""),
            "port": kv.get("port", ""),
            "payload": kv.get("payload", ""),
            "resp_type": kv.get("resp_type", "auto"),
            "framing": kv.get("framing", "raw"),
            "encoding": kv.get("encoding", "utf-8"),
            "timeout": kv.get("timeout", "15"),
            "tls": kv.get("tls", ""),
            "ignore_ssl": kv.get("ignore_ssl", ""),
            "expect_reply": kv.get("expect_reply", "yes"),
            "temp_name": kv.get("temp_name", "").strip(),
            "extract": kv.get("extract", ""),
        })
    if cmd == "http_req":
        kv = _parse_pipe_kv_map(body)
        hdrs_raw = kv.get("headers", "")
        hdrs_list = []
        if hdrs_raw:
            un = hdrs_raw.replace("\\r\\n", "\n").replace("\\n", "\n").replace("{NL}", "\n")
            for hln in un.splitlines():
                hln = hln.strip()
                if hln and ":" in hln:
                    hk, hv = hln.split(":", 1)
                    if hk.strip():
                        hdrs_list.append({"key": hk.strip(), "value": hv.strip()})
        return _wrap({
            "type": "http_req",
            "profile": kv.get("profile", ""),
            "method": (kv.get("method", "GET") or "GET").upper(),
            "url": kv.get("url", ""),
            "auth_type": kv.get("auth_type", "inherit"),
            "auth_alias": kv.get("auth_alias", ""),
            "api_key_header": kv.get("api_key_header", "X-API-Key"),
            "headers": hdrs_list,
            "body_type": kv.get("body_type", "json"),
            "body": kv.get("body", ""),
            "timeout": kv.get("timeout", "30"),
            "ignore_ssl": kv.get("ignore_ssl", "inherit"),
            "temp_name": kv.get("temp_name", "").strip(),
            "extract": kv.get("extract", ""),
        })
    if cmd == "mft_sftp":
        kv = _parse_pipe_kv_map(body)
        return _wrap({
            "type": "mft_sftp",
            "profile": kv.get("profile", ""),
            "mode": kv.get("mode", "send_wait"),
            "protocol": kv.get("protocol", "inherit"),
            "local_in": kv.get("local_in", ""),
            "remote_in_dir": kv.get("remote_in_dir", ""),
            "remote_out_dir": kv.get("remote_out_dir", ""),
            "wait_pattern": kv.get("wait_pattern", ""),
            "ready_pattern": kv.get("ready_pattern", ""),
            "ready_cleanup": kv.get("ready_cleanup", "same"),
            "stable_sec": kv.get("stable_sec", ""),
            "allow_empty": kv.get("allow_empty", "no"),
            "local_out_dir": kv.get("local_out_dir", ""),
            "wait_timeout": kv.get("wait_timeout", "120"),
            "poll_interval": kv.get("poll_interval", "3"),
            "read_as": kv.get("read_as", "auto"),
            "only_newer": kv.get("only_newer", "yes"),
            "after_download": kv.get("after_download", "keep"),
            "move_dir": kv.get("move_dir", ""),
            "host": kv.get("host", ""),
            "port": kv.get("port", ""),
            "username": kv.get("username", ""),
            "auth_alias": kv.get("auth_alias", ""),
            "key_path": kv.get("key_path", ""),
            "temp_name": kv.get("temp_name", "").strip(),
            "extract": kv.get("extract", ""),
        })
    if cmd == "sql_exec":
        kv = _parse_pipe_kv_map(body)
        sql_raw = str(kv.get("sql", "") or "").replace("{NL}", "\n")
        return _wrap({
            "type": "sql_exec",
            "profile": kv.get("profile", ""),
            "mode": (kv.get("mode", "query") or "query").strip().lower(),
            "sql_group": str(kv.get("sql_group", "") or "").strip(),
            "tx_action": (kv.get("tx_action", "begin") or "begin").strip().lower(),
            "tx_mode": (kv.get("tx_mode", "auto") or "auto").strip().lower(),
            "bind_mode": (kv.get("bind_mode", "safe") or "safe").strip().lower(),
            "max_rows": kv.get("max_rows", "500"),
            "sql": sql_raw,
            "export_fmt": (kv.get("export_fmt", "") or "").strip().lower(),
            "export_path": kv.get("export_path", ""),
            "export_sheet": kv.get("export_sheet", ""),
            "export_delim": kv.get("export_delim", ""),
            "export_clean_pages": ("no" if (kv.get("export_clean_pages", "yes") or "yes").strip().lower() in ("no", "false", "0", "off") else "yes"),
            "temp_name": kv.get("temp_name", "").strip(),
            "extract": kv.get("extract", ""),
            "driver": kv.get("driver", ""),
            "host": kv.get("host", ""),
            "dsn": kv.get("dsn", ""),
            "odbc_driver": kv.get("odbc_driver", ""),
            "default_schema": kv.get("default_schema", ""),
            "naming": kv.get("naming", ""),
            "commit_mode": kv.get("commit_mode", ""),
            "username": kv.get("username", ""),
            "auth_alias": kv.get("auth_alias", ""),
            "db_path": kv.get("db_path", ""),
            "acs_jar": kv.get("acs_jar", ""),
            "custom_conn_str": kv.get("custom_conn_str", ""),
            "timeout": kv.get("timeout", ""),
        })
    if cmd == "cl_cmd":
        kv = _parse_pipe_kv_map(body)
        cmd_raw = str(kv.get("cmd", "") or "").replace("{NL}", "\n")
        return _wrap({
            "type": "cl_cmd",
            "profile": kv.get("profile", ""),
            "cmd": cmd_raw,
            "max_lines": kv.get("max_lines", "5000"),
            "export_fmt": (kv.get("export_fmt", "") or "").strip().lower(),
            "export_path": kv.get("export_path", ""),
            "export_sheet": kv.get("export_sheet", ""),
            "export_delim": kv.get("export_delim", ""),
            "export_clean_pages": ("no" if (kv.get("export_clean_pages", "yes") or "yes").strip().lower() in ("no", "false", "0", "off") else "yes"),
            "temp_name": kv.get("temp_name", "").strip(),
            "extract": kv.get("extract", ""),
            "timeout": kv.get("timeout", ""),
        })
    if cmd == "find_data":
        kv = _parse_pipe_kv_map(body)
        return _wrap({
            "type": "find_data",
            "source": str(kv.get("source", "") or "").strip(),
            "search": str(kv.get("search", "") or ""),
            "match_mode": (kv.get("match_mode", "contains") or "contains").strip().lower(),
            "col_name": str(kv.get("col_name", "") or "").strip(),
            "occurrence": (kv.get("occurrence", "first") or "first").strip().lower(),
            "occurrence_n": str(kv.get("occurrence_n", "1") or "1").strip(),
            "row_start": str(kv.get("row_start", "") or "").strip(),
            "row_end": str(kv.get("row_end", "") or "").strip(),
            "case_sensitive": (kv.get("case_sensitive", "no") or "no").strip().lower(),
            "data_view": (kv.get("data_view", "raw") or "raw").strip().lower(),
            "extract_target": (kv.get("extract_target", "single") or "single").strip().lower(),
            "extract": kv.get("extract", ""),
        })

    return _wrap({"type": "raw", "raw": raw})


def _parse_lookup_body(table_name, body_lines, disabled=False, breakpoint=False):
    matches, gets = [], []
    for raw in body_lines:
        l = strip_inline_comment(raw).strip()
        if not l:
            continue
        lo = l.lower()
        if lo.startswith("match:"):
            b = l.split(":", 1)[1].strip()
            eq = _find_unquoted(b, "=")
            if eq > -1:
                matches.append({"col": b[:eq].strip(), "val": b[eq + 1:].strip()})
        elif lo.startswith("get:"):
            b = l.split(":", 1)[1].strip()
            defval = ""
            md = re.search(r",\s*default\s*:\s*(.*)$", b, re.I)
            if md:
                defval = md.group(1).strip()
                b = b[:md.start()].strip()
            if "->" in b:
                col_p, var_p = b.split("->", 1)
                col_nm = col_p.strip()
                var_nm = var_p.replace("[", "").replace("]", "").strip() or col_nm
            else:
                col_nm = b.strip()
                var_nm = col_nm
            gets.append({"col": col_nm, "var": var_nm, "defval": defval})
    obj = {"type": "lookup", "table": table_name.strip().replace("[", "").replace("]", ""), "matches": matches, "gets": gets}
    if disabled:
        obj["disabled"] = True
    if breakpoint:
        obj["breakpoint"] = True
    return obj


def _extract_brace_block(lines, start_idx, init_text=""):
    """Mengekstrak isi di dalam `{ ... }` secara akurat (abaikan kurung di dalam tanda kutip)."""
    body = []
    depth = 1
    k = start_idx
    trailing = ""

    def _feed(s):
        nonlocal depth, trailing
        buf = []
        q = None
        for idx, ch in enumerate(s):
            if ch in ('"', "'") and (idx == 0 or s[idx - 1] != "\\"):
                q = None if q == ch else (q or ch)
                buf.append(ch)
            elif q is None and ch == "{":
                depth += 1
                buf.append(ch)
            elif q is None and ch == "}":
                depth -= 1
                if depth == 0:
                    trailing = s[idx + 1:].strip()
                    break
                buf.append(ch)
            else:
                buf.append(ch)
        joined = "".join(buf).strip()
        if joined:
            body.append(joined)

    if init_text:
        _feed(init_text)
    while k < len(lines) and depth > 0:
        _feed(lines[k])
        k += 1
    return body, k, trailing


def parse_block_lines(lines):
    out = []
    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i].strip()
        if not raw or raw.startswith("#"):
            i += 1
            continue

        work, disabled, breakpoint = _strip_step_prefixes(raw)
        lo = work.lower()

        if lo.startswith("fill:") and _find_unquoted(work, "{") > -1:
            b_idx = _find_unquoted(work, "{")
            head_raw = work[:b_idx].split(":", 1)[1].strip()
            lbl_main, head_opts = _extract_trailing_pipe_opts(head_raw)
            lbl = _unquote(lbl_main)
            after = work[b_idx + 1:].strip()
            i += 1
            body, i, _ = _extract_brace_block(lines, i, after)
            slots = [sl for sl in (_parse_fill_slot_line(ln) for ln in body) if sl is not None]
            node = {"type": "fill", "label": lbl, "value": "", "slots": slots}
            if head_opts.get("rows"):
                node["rows"] = head_opts["rows"].strip()
            if head_opts.get("occurrence"):
                node["occurrence"] = head_opts["occurrence"].strip()
            _apply_automark_opts(node, head_opts)
            if disabled:
                node["disabled"] = True
            if breakpoint:
                node["breakpoint"] = True
            out.append(node)
            continue

        if lo.startswith("lookup:") and _find_unquoted(work, "{") > -1:
            b_idx = _find_unquoted(work, "{")
            tbl = work[:b_idx].split(":", 1)[1].strip()
            after = work[b_idx + 1:].strip()
            i += 1
            body, i, _ = _extract_brace_block(lines, i, after)
            out.append(_parse_lookup_body(tbl, body, disabled=disabled, breakpoint=breakpoint))
            continue

        if lo == "do" or lo.startswith("do ") or lo.startswith("do{"):
            b_idx = _find_unquoted(work, "{")
            while b_idx == -1 and i + 1 < n:
                i += 1
                work = lines[i].strip()
                b_idx = _find_unquoted(work, "{")
            after = work[b_idx + 1:].strip() if b_idx > -1 else ""
            i += 1
            body, i, trailing = _extract_brace_block(lines, i, after)
            wh = trailing if trailing.lower().startswith("while:") else ""
            if not wh and i < n and lines[i].strip().lower().startswith("while:"):
                wh = lines[i].strip()
                i += 1
            raw_w = re.sub(r"^while\s*:\s*", "", wh, flags=re.I)
            cond, wopts = _parse_while_clause(raw_w, default_max_loop="10")
            node = {
                "type": "do_while", "cond": cond, "mode": wopts["mode"],
                "max_loop": wopts["max_loop"], "interval": wopts["interval"], "max_wait": wopts["max_wait"],
                "steps": parse_block_lines(body),
            }
            if disabled:
                node["disabled"] = True
            if breakpoint:
                node["breakpoint"] = True
            out.append(node)
            continue

        if lo.startswith("while:"):
            b_idx = _find_unquoted(work, "{")
            before = work[:b_idx] if b_idx > -1 else work
            after = work[b_idx + 1:].strip() if b_idx > -1 else ""
            i += 1
            body, i, _ = _extract_brace_block(lines, i, after)
            raw_w = re.sub(r"^while\s*:\s*", "", before, flags=re.I)
            cond, wopts = _parse_while_clause(raw_w, default_max_loop="5")
            node = {
                "type": "while", "cond": cond, "mode": wopts["mode"],
                "max_loop": wopts["max_loop"], "interval": wopts["interval"], "max_wait": wopts["max_wait"],
                "steps": parse_block_lines(body),
            }
            if disabled:
                node["disabled"] = True
            if breakpoint:
                node["breakpoint"] = True
            out.append(node)
            continue

        if lo.startswith("for_each:"):
            b_idx = _find_unquoted(work, "{")
            before = work[:b_idx] if b_idx > -1 else work
            after = work[b_idx + 1:].strip() if b_idx > -1 else ""
            i += 1
            body, i, _ = _extract_brace_block(lines, i, after)
            raw_fe = re.sub(r"^for_each\s*:\s*", "", before, flags=re.I).strip()
            src_main, fe_opts = _extract_trailing_pipe_opts(raw_fe)
            src_val = _unesc_dsl_quoted(src_main)
            fe_mode = str(fe_opts.get("mode") or "auto").strip().lower()
            if fe_mode not in ("auto", "lines", "json"):
                fe_mode = "auto"
            fe_split = str(fe_opts.get("split") or "none").strip().lower()
            if fe_split not in ("none", "fixed", "delim"):
                fe_split = "none"
            fe_prefix = re.sub(r"[^A-Za-z0-9_]+", "", str(fe_opts.get("prefix") or "ITEM").strip()) or "ITEM"
            fe_skip = "no" if str(fe_opts.get("skip_empty") or "yes").strip().lower() in ("no", "false", "0", "off") else "yes"
            node = {
                "type": "for_each",
                "source": src_val,
                "mode": fe_mode,
                "path": str(fe_opts.get("path") or "").strip(),
                "split": fe_split,
                "delim": str(fe_opts.get("delim") or "|"),
                "cols": str(fe_opts.get("cols") or "").strip(),
                "start": str(fe_opts.get("start") or "").strip(),
                "end": str(fe_opts.get("end") or "").strip(),
                "prefix": fe_prefix,
                "skip_empty": fe_skip,
                "max_loop": str(fe_opts.get("max_loop") or "1000").strip() or "1000",
                "steps": parse_block_lines(body),
            }
            if disabled:
                node["disabled"] = True
            if breakpoint:
                node["breakpoint"] = True
            out.append(node)
            continue

        if lo.startswith("if:"):
            b_idx = _find_unquoted(work, "{")
            before = work[:b_idx] if b_idx > -1 else work
            after = work[b_idx + 1:].strip() if b_idx > -1 else ""
            i += 1
            then_body, i, trailing = _extract_brace_block(lines, i, after)
            else_steps = []
            has_else = False
            e_after = ""
            if trailing.lower().startswith("else"):
                has_else = True
                eb = _find_unquoted(trailing, "{")
                if eb > -1:
                    e_after = trailing[eb + 1:].strip()
                else:
                    while i < n and _find_unquoted(lines[i], "{") == -1:
                        i += 1
                    if i < n:
                        eb2 = _find_unquoted(lines[i], "{")
                        e_after = lines[i][eb2 + 1:].strip()
                        i += 1
            elif i < n and lines[i].strip().lower().startswith("else"):
                has_else = True
                while i < n and _find_unquoted(lines[i], "{") == -1:
                    i += 1
                if i < n:
                    eb2 = _find_unquoted(lines[i], "{")
                    e_after = lines[i][eb2 + 1:].strip()
                    i += 1
            if has_else:
                else_body, i, _ = _extract_brace_block(lines, i, e_after)
                else_steps = parse_block_lines(else_body)
            cond = re.sub(r"^if\s*:\s*", "", before, flags=re.I).strip()
            node = {"type": "if", "cond": cond, "thenSteps": parse_block_lines(then_body), "elseSteps": else_steps}
            if disabled:
                node["disabled"] = True
            if breakpoint:
                node["breakpoint"] = True
            out.append(node)
            continue

        out.append(parse_single_command(raw))
        i += 1
    return out


def _parse_table_block(name, lines):
    tbl = {
        "name": name.strip(),
        "file": "",
        "format": "fixed",
        "skip_lines": "0",
        "sep": ",",
        "sheet": "",
        "has_header": "yes",
        "case_sensitive": "no",
        "cols": [],
    }
    for raw in lines:
        l = strip_inline_comment(raw).strip()
        if not l or ":" not in l:
            continue
        k, v = l.split(":", 1)
        kl = k.strip().lower()
        val = v.strip()
        if kl == "col":
            parts = _split_top_level(val, ",")
            if not parts:
                continue
            cobj = {"name": parts[0].strip(), "start": "1", "len": "10", "type": "str"}
            for p in parts[1:]:
                if ":" in p:
                    pk, pv = p.split(":", 1)
                    pkl = pk.strip().lower()
                    if pkl in ("start", "pos", "col_index"):
                        cobj["start"] = pv.strip()
                    elif pkl in ("len", "length"):
                        cobj["len"] = pv.strip()
                    elif pkl == "type":
                        cobj["type"] = pv.strip().lower()
            tbl["cols"].append(cobj)
        elif kl in tbl:
            tbl[kl] = _unquote(val)
    return tbl


def parse_config(text, name="", file_path=""):
    """Mengurai teks `config.txt` baru menjadi struktur dict/JSON standar untuk Engine & Studio."""
    cfg = {
        "name": name,
        "filePath": file_path,
        "headers": dict(DEFAULT_HEADERS),
        "tables": [],
        "subs": {},
        "setup": [],
        "loop": [],
        "end": [],
        "on_error": [],
    }
    sec = "global"
    cur_name = ""
    raw_buckets = {"setup": [], "loop": [], "end": [], "on_error": [], "subs": {}, "tables": []}
    cur_table_lines = None

    for raw in str(text or "").splitlines():
        l = raw.strip()
        if not l or l.startswith("#"):
            continue
        lo = l.lower()
        if lo.startswith("[table:") and l.endswith("]"):
            sec = "table"
            cur_name = l.split(":", 1)[1][:-1].strip()
            cur_table_lines = []
            continue
        if lo == "[end_table]":
            if cur_table_lines is not None:
                raw_buckets["tables"].append((cur_name, cur_table_lines))
            cur_table_lines = None
            sec = "global"
            cur_name = ""
            continue
        if lo.startswith("[sub:") and l.endswith("]"):
            sec = "sub"
            cur_name = l.split(":", 1)[1][:-1].strip()
            raw_buckets["subs"][cur_name] = []
            continue
        if lo == "[end_sub]":
            sec = "global"
            cur_name = ""
            continue
        if lo == "[setup]":
            sec = "setup"
            continue
        if lo == "[loop]":
            sec = "loop"
            continue
        if lo == "[end]":
            sec = "end"
            continue
        if lo == "[on_error]":
            sec = "on_error"
            continue

        if sec == "global":
            if ":" in l:
                k, v = l.split(":", 1)
                kl = k.strip().lower()
                if kl in cfg["headers"]:
                    val_h = _unquote(strip_inline_comment(v))
                    if kl == "capture_mode" and val_h.strip().lower() not in ("render_color", "render"):
                        val_h = "render_color"
                    elif kl == "emulator":
                        em_l = val_h.strip().lower()
                        if em_l in ("acs", "ehllapi", "hllapi", "ibm_acs", "ibm acs"):
                            val_h = "acs"
                        elif em_l in ("pcomm", "pc5250", "com"):
                            val_h = "pcomm"
                        else:
                            val_h = "auto"
                    cfg["headers"][kl] = val_h
        elif sec == "table":
            cur_table_lines.append(l)
        elif sec == "sub":
            raw_buckets["subs"][cur_name].append(l)
        else:
            raw_buckets[sec].append(l)

    for tname, tlines in raw_buckets["tables"]:
        cfg["tables"].append(_parse_table_block(tname, tlines))
    for sname, slines in raw_buckets["subs"].items():
        cfg["subs"][sname] = parse_block_lines(slines)
    cfg["setup"] = parse_block_lines(raw_buckets["setup"])
    cfg["loop"] = parse_block_lines(raw_buckets["loop"])
    cfg["end"] = parse_block_lines(raw_buckets["end"])
    cfg["on_error"] = parse_block_lines(raw_buckets["on_error"])
    return cfg


def serialize_steps(steps, indent=""):
    out = []
    for s in (steps or []):
        t = s.get("type", "")
        pfx = indent + ("@disabled " if s.get("disabled") else "") + ("@bp " if s.get("breakpoint") else "")

        if t == "fill":
            slots = s.get("slots")
            if isinstance(slots, list) and len(slots) >= 2:
                h_opts = []
                if str(s.get("rows", "")).strip():
                    h_opts.append(f'rows={str(s["rows"]).strip()}')
                if str(s.get("occurrence", "")).strip().lower() not in ("", "1"):
                    h_opts.append(f'occurrence={str(s["occurrence"]).strip()}')
                _append_automark_opts(s, h_opts)
                h_tail = (" | " + " | ".join(h_opts)) if h_opts else ""
                out.append(f'{pfx}fill: "{s.get("label", "")}"{h_tail} {{')
                for sl in slots:
                    spfx = f"{indent}    @disabled " if sl.get("disabled") else f"{indent}    "
                    parts = [f'slot={sl.get("slot", "1")}', f'dir={str(sl.get("dir", "right")).lower()}']
                    if str(sl.get("line", "1")) not in ("", "1"):
                        parts.append(f'line={sl.get("line")}')
                    if sl.get("spec"):
                        parts.append(f'spec={str(sl.get("spec")).upper()}')
                    if str(sl.get("erase", "yes")).lower() == "no":
                        parts.append("erase=no")
                    elif str(sl.get("field_exit", "no")).lower() == "yes":
                        parts.append("field_exit=yes")
                    parts.append(f'val={sl.get("value", "")}')
                    out.append(spfx + " | ".join(parts))
                out.append(f"{indent}}}")
            elif isinstance(slots, list) and len(slots) == 1:
                sl = dict(slots[0])
                for ck in ("rows", "occurrence", "mark", "mark_target", "mark_style", "mark_label", "label_before", "label_after", "save_before", "save_after"):
                    if ck in s and ck not in sl:
                        sl[ck] = s[ck]
                tail = _format_fill_opts(sl)
                out.append(f'{pfx}fill: "{s.get("label", "")}" = {sl.get("value", "")}{tail}')
            else:
                tail = _format_fill_opts(s)
                out.append(f'{pfx}fill: "{s.get("label", "")}" = {s.get("value", "")}{tail}')
        elif t == "fill_row":
            opts = []
            if s.get("col"):
                opts.append(f'col={s["col"]}')
            if s.get("dir") and str(s.get("dir")).lower() != "left":
                opts.append(f'dir={str(s["dir"]).lower()}')
            if s.get("slot") and str(s.get("slot")).strip() not in ("", "1"):
                opts.append(f'slot={str(s["slot"]).strip()}')
            if s.get("rows"):
                opts.append(f'rows={s["rows"]}')
            if s.get("spec"):
                opts.append(f'spec={str(s["spec"]).upper()}')
            if str(s.get("erase", "yes")).lower() == "no":
                opts.append("erase=no")
            elif str(s.get("field_exit", "no")).lower() == "yes":
                opts.append("field_exit=yes")
            sc = str(s.get("scroll", "off") or "off").strip().lower()
            if sc in ("auto", "down", "up", "top_down"):
                opts.append(f"scroll={sc}")
                if str(s.get("scroll_keys", "") or "").strip().lower() != "default":
                    kd = str(s.get("key_down", "") or "").strip().upper()
                    ku = str(s.get("key_up", "") or "").strip().upper()
                    if kd and kd != "PAGEDOWN" and sc in ("auto", "down", "top_down"):
                        opts.append(f"key_down={kd}")
                    if ku and ku != "PAGEUP" and sc in ("auto", "up", "top_down"):
                        opts.append(f"key_up={ku}")
                mp = str(s.get("max_pages", "50") or "50").strip()
                if mp and mp != "50":
                    opts.append(f"max_pages={mp}")
                if "end" in s and s.get("end") is not None and sc in ("auto", "down", "top_down"):
                    end_v = str(s.get("end")).strip()
                    if end_v.lower() != "bottom":
                        opts.append(f'end="{_esc_dsl_quoted(end_v)}"')
                top_v = str(s.get("top", "") or "").strip()
                if top_v and sc in ("auto", "up", "top_down"):
                    opts.append(f'top="{_esc_dsl_quoted(top_v)}"')
                if str(s.get("after_scroll", "") or "").strip().lower() != "off":
                    ssub = str(s.get("scroll_sub", "") or "").strip()
                    if ssub:
                        opts.append(f'scroll_sub="{_esc_dsl_quoted(ssub)}"')
            if str(s.get("exact", "no") or "no").strip().lower() == "yes":
                opts.append("exact=yes")
            if str(s.get("cursor_only", "no") or "no").strip().lower() == "yes":
                opts.append("cursor_only=yes")
            if str(s.get("then_press", "") or "").strip():
                opts.append(f'then_press={str(s["then_press"]).strip().upper()}')
            _append_automark_opts(s, opts)
            tail = (" | " + " | ".join(opts)) if opts else ""
            out.append(f'{pfx}fill_row: "{s.get("match", "")}" = {s.get("value", "")}{tail}')
        elif t == "read_near":
            opts = []
            if s.get("dir") and str(s.get("dir")).lower() != "right":
                opts.append(f'dir={str(s["dir"]).lower()}')
            if s.get("slot") and str(s.get("slot")) not in ("", "1"):
                opts.append(f'slot={s["slot"]}')
            if str(s.get("rows", "")).strip():
                opts.append(f'rows={str(s["rows"]).strip()}')
            if str(s.get("occurrence", "")).strip().lower() not in ("", "1"):
                opts.append(f'occurrence={str(s["occurrence"]).strip()}')
            if s.get("len"):
                opts.append(f'len={s["len"]}')
            if str(s.get("clean", "") or "").strip().lower() in ("trim", "digits", "no_comma"):
                opts.append(f'clean={str(s["clean"]).strip().lower()}')
            tail = (" | " + " | ".join(opts)) if opts else ""
            out.append(f'{pfx}read_near: [{s.get("var", "VDATA")}] = "{s.get("label", "")}"{tail}')
        elif t == "fill_at":
            opts = []
            if s.get("spec"):
                opts.append(f'spec={str(s["spec"]).upper()}')
            if str(s.get("erase", "yes")).lower() == "no":
                opts.append("erase=no")
            elif str(s.get("field_exit", "no")).lower() == "yes":
                opts.append("field_exit=yes")
            _append_automark_opts(s, opts)
            tail = (" | " + " | ".join(opts)) if opts else ""
            out.append(f'{pfx}fill_at: {s.get("row", "1")}, {s.get("col", "1")} = {s.get("value", "")}{tail}')
        elif t == "focus":
            tail = _format_fill_opts(s)
            tp = str(s.get("then_press", "") or "").strip().upper()
            if tp:
                tail = (tail + f" | then_press={tp}") if tail else f" | then_press={tp}"
            out.append(f'{pfx}focus: "{s.get("label", "")}"{tail}')
        elif t == "cursor_at":
            tp = str(s.get("then_press", "") or "").strip().upper()
            tp_s = f" | then_press={tp}" if tp else ""
            out.append(f'{pfx}cursor_at: {s.get("row", "1")}, {s.get("col", "1")}{tp_s}')
        elif t == "cursor_text":
            opts = []
            if s.get("rows"):
                opts.append(f'rows={s["rows"]}')
            if s.get("occurrence") and str(s.get("occurrence")).strip() not in ("", "1"):
                opts.append(f'occurrence={s["occurrence"]}')
            if s.get("offset_col") and str(s.get("offset_col")).strip() not in ("", "0"):
                opts.append(f'offset_col={s["offset_col"]}')
            if str(s.get("case", "no")).strip().lower() == "yes":
                opts.append("case=yes")
            if str(s.get("then_press", "") or "").strip():
                opts.append(f'then_press={str(s["then_press"]).strip().upper()}')
            tail = (" | " + " | ".join(opts)) if opts else ""
            out.append(f'{pfx}cursor_text: "{_esc_dsl_quoted(s.get("text", ""))}"{tail}')
        elif t == "type":
            opts = []
            if s.get("spec"):
                opts.append(f'spec={str(s["spec"]).upper()}')
            if str(s.get("erase", "") or "").strip().lower() == "yes":
                opts.append("erase=yes")
            elif str(s.get("erase", "") or "").strip().lower() == "no":
                opts.append("erase=no")
            if str(s.get("field_exit", "no") or "no").strip().lower() == "yes":
                opts.append("field_exit=yes")
            _append_automark_opts(s, opts)
            tail = (" | " + " | ".join(opts)) if opts else ""
            out.append(f'{pfx}type: {s.get("value", "")}{tail}')
        elif t == "type_at":
            out.append(f'{pfx}type_at: {s.get("row", "1")}, {s.get("col", "1")} = {s.get("value", "")}')
        elif t == "press":
            opts = []
            rep = str(s.get("repeat", "") or "").strip()
            if rep and rep != "1":
                opts.append(f"repeat={rep}")
            wa = str(s.get("wait_after", "") or "").strip()
            if wa:
                opts.append(f'wait_after="{_esc_dsl_quoted(wa)}"')
                wt = str(s.get("wait_timeout", "") or "").strip()
                if wt and wt != "10s":
                    opts.append(f"wait_timeout={wt}")
            tail = (" | " + " | ".join(opts)) if opts else ""
            out.append(f'{pfx}press: {str(s.get("key", "ENTER")).upper()}{tail}')
        elif t == "read":
            cl = str(s.get("clean", "") or "").strip().lower()
            cl_s = f" | clean={cl}" if cl in ("trim", "digits", "no_comma") else ""
            if str(s.get("mode", "") or "").strip().lower() == "line24":
                out.append(f'{pfx}read: [{s.get("var", "VDATA")}] = line24{cl_s}')
            else:
                out.append(f'{pfx}read: [{s.get("var", "VDATA")}] = {s.get("row", "1")}, {s.get("col", "1")}, {s.get("len", "10")}{cl_s}')
        elif t == "read_subfile":
            parts = [
                f'rows: {s.get("rows", "8-18")}',
                f'cols: {s.get("cols", "DATA=1-80")}',
                f'end_text: "{s.get("end_text", "Bottom")}"',
                f'max_pages: {s.get("max_pages", "50")}',
                f'out_sheet: {s.get("out_sheet", "Subfile_Data")}',
            ]
            if s.get("tag"):
                parts.append(f'tag: {s.get("tag")}')
            if s.get("out_file"):
                parts.append(f'out_file: {s.get("out_file")}')
            out.append(f'{pfx}read_subfile: {", ".join(parts)}')
        elif t == "wait_text":
            wm = str(s.get("mode", "") or "").strip().lower()
            wm_s = " | mode=disappear" if wm == "disappear" else ""
            out.append(f'{pfx}wait_text: "{s.get("text", "")}", {s.get("timeout", "10s")}{wm_s}')
        elif t == "wait_ready":
            out.append(f'{pfx}wait_ready: {s.get("timeout", "15000")}')
        elif t == "sleep":
            out.append(f'{pfx}sleep: {s.get("sec", "1")}')
        elif t == "use_auth":
            out.append(f'{pfx}use_auth: {s.get("alias", "OPERATOR")}')
        elif t == "call":
            out.append(f'{pfx}call: {s.get("sub", "")}')
        elif t == "var":
            expr = build_var_expr(s)
            out.append(f'{pfx}var: [{s.get("var", "HASIL")}] = {expr}')
        elif t == "save":
            s_opts = []
            if str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on"):
                s_opts.append("vertical=yes")
            if str(s.get("split_lines", "")).strip().lower() in ("yes", "true", "1", "on"):
                s_opts.append("split_lines=yes")
            if str(s.get("sheet", "") or "").strip():
                s_opts.append(f'sheet="{_esc_dsl_quoted(s.get("sheet"))}"')
            if str(s.get("caption_col", "") or "").strip():
                s_opts.append(f'caption_col="{_esc_dsl_quoted(s.get("caption_col"))}"')
            if str(s.get("caption", "") or "").strip():
                s_opts.append(f'caption="{_esc_dsl_quoted(s.get("caption"))}"')
            tail_s = (" | " + " | ".join(s_opts)) if s_opts else ""
            out.append(f'{pfx}save: {s.get("col", "STATUS")} = {s.get("value", "")}{tail_s}')
        elif t == "save_img":
            s_opts = []
            if str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on"):
                s_opts.append("vertical=yes")
            if str(s.get("sheet", "") or "").strip():
                s_opts.append(f'sheet="{_esc_dsl_quoted(s.get("sheet"))}"')
            if str(s.get("caption_col", "") or "").strip():
                s_opts.append(f'caption_col="{_esc_dsl_quoted(s.get("caption_col"))}"')
            if str(s.get("caption", "") or "").strip():
                s_opts.append(f'caption="{_esc_dsl_quoted(s.get("caption"))}"')
            tail_s = (" | " + " | ".join(s_opts)) if s_opts else ""
            out.append(f'{pfx}save_img: {s.get("col", "BUKTI")} = {s.get("value", "[LAST_SNAP_IMG]")}{tail_s}')
        elif t == "snap":
            cm = str(s.get("mode", "")).strip().lower()
            sc = str(s.get("save_col", "") or "").strip()
            base_s = f"{pfx}snap: {cm}" if cm in ("render_color", "render") else f"{pfx}snap:"
            sn_opts = []
            if sc:
                sn_opts.append(f"save_col={sc}")
                if str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on"):
                    sn_opts.append("vertical=yes")
                if str(s.get("sheet", "") or "").strip():
                    sn_opts.append(f'sheet="{_esc_dsl_quoted(s.get("sheet"))}"')
                if str(s.get("caption_col", "") or "").strip():
                    sn_opts.append(f'caption_col="{_esc_dsl_quoted(s.get("caption_col"))}"')
                if str(s.get("caption", "") or "").strip():
                    sn_opts.append(f'caption="{_esc_dsl_quoted(s.get("caption"))}"')
            out.append(f"{base_s} | {' | '.join(sn_opts)}" if sn_opts else base_s)
        elif t == "snap_err":
            cm = str(s.get("mode", "")).strip().lower()
            sc = str(s.get("save_col", "") or "").strip()
            base_s = f"{pfx}snap_err: {cm}" if cm in ("render_color", "render") else f"{pfx}snap_err:"
            sn_opts = []
            if sc:
                sn_opts.append(f"save_col={sc}")
                if str(s.get("vertical", "")).strip().lower() in ("yes", "true", "1", "on"):
                    sn_opts.append("vertical=yes")
                if str(s.get("sheet", "") or "").strip():
                    sn_opts.append(f'sheet="{_esc_dsl_quoted(s.get("sheet"))}"')
                if str(s.get("caption_col", "") or "").strip():
                    sn_opts.append(f'caption_col="{_esc_dsl_quoted(s.get("caption_col"))}"')
                if str(s.get("caption", "") or "").strip():
                    sn_opts.append(f'caption="{_esc_dsl_quoted(s.get("caption"))}"')
            out.append(f"{base_s} | {' | '.join(sn_opts)}" if sn_opts else base_s)
        elif t == "mark":
            mm = str(s.get("mode", "field")).strip().lower()
            if mm == "clear":
                out.append(f"{pfx}mark: clear")
            else:
                opts = []
                if mm == "coord":
                    r1 = str(s.get("row", "1")).strip() or "1"
                    r2 = str(s.get("end_row", "")).strip()
                    r_spec = f"{r1}-{r2}" if (r2 and r2 != r1) else r1
                    c1 = str(s.get("col", "1")).strip() or "1"
                    ln = str(s.get("len", "10")).strip() or "10"
                    head = f"{pfx}mark: coord {r_spec}, {c1}, {ln}"
                elif mm == "field":
                    tgt = _esc_dsl_quoted(s.get("target", ""))
                    head = f'{pfx}mark: field "{tgt}"'
                    d_v = str(s.get("dir", "right") or "right").strip().lower()
                    s_v = str(s.get("slot", "1") or "1").strip().lower()
                    l_v = str(s.get("line", "1") or "1").strip()
                    if d_v and d_v != "right":
                        opts.append(f"dir={d_v}")
                    if s_v and s_v != "1":
                        opts.append(f"slot={s_v}")
                    if l_v and l_v != "1":
                        opts.append(f"line={l_v}")
                    if str(s.get("rows", "")).strip():
                        opts.append(f'rows={str(s["rows"]).strip()}')
                    occ_f = str(s.get("occurrence", "1") or "1").strip().lower()
                    if occ_f and occ_f != "1":
                        opts.append(f"occurrence={occ_f}")
                else:
                    txt = _esc_dsl_quoted(s.get("text", ""))
                    head = f'{pfx}mark: text "{txt}"'
                    if str(s.get("rows", "")).strip():
                        opts.append(f'rows={str(s["rows"]).strip()}')
                    occ_v = str(s.get("occurrence", "1") or "1").strip().lower()
                    if occ_v and occ_v != "1":
                        opts.append(f"occurrence={occ_v}")
                    if str(s.get("case", "no")).strip().lower() == "yes":
                        opts.append("case=yes")
                st_v = str(s.get("style", "fill") or "fill").strip().lower()
                if st_v in ("fill", "box", "underline", "double", "arrow") and st_v != "fill":
                    opts.append(f"style={st_v}")
                if str(s.get("label", "")).strip():
                    opts.append(f'label="{_esc_dsl_quoted(str(s["label"]).strip())}"')
                col_v = str(s.get("color", "")).strip()
                if col_v and col_v.upper() != "#FF1E1E":
                    opts.append(f'color="{_esc_dsl_quoted(col_v)}"')
                w_v = str(s.get("width", "")).strip()
                if w_v and w_v != "3":
                    opts.append(f"width={w_v}")
                out.append(head + (" | " + " | ".join(opts) if opts else ""))
        elif t == "dump":
            fname = str(s.get("file", "dump_row_[ROW_INDEX].txt") or "dump_row_[ROW_INDEX].txt").strip()
            pages_v = str(s.get("pages", "") or "").strip().lower()
            if pages_v in ("all", "multi", "multi-page", "multipage"):
                parts = [fname, "pages=all"]
                rows_v = str(s.get("rows", "") or "").strip()
                if rows_v:
                    parts.append(f"rows={rows_v}")
                end_v = str(s.get("end", "Bottom") if s.get("end") is not None else "Bottom").strip()
                if end_v:
                    parts.append(f'end="{_esc_dsl_quoted(end_v)}"')
                key_v = str(s.get("key", "PAGEDOWN") or "PAGEDOWN").strip().upper()
                if key_v in ("PAGEUP", "ENTER"):
                    parts.append(f"key={key_v}")
                max_v = str(s.get("max_pages", "100") or "100").strip()
                if max_v and max_v != "100":
                    parts.append(f"max_pages={max_v}")
                if str(s.get("keep_header", "yes")).strip().lower() == "no":
                    parts.append("keep_header=no")
                if str(s.get("dedup", "yes")).strip().lower() == "no":
                    parts.append("dedup=no")
                flt_v = str(s.get("filter", "") or "").strip()
                if flt_v:
                    parts.append(f'filter="{_esc_dsl_quoted(flt_v)}"')
                out.append(f"{pfx}dump: " + " | ".join(parts))
            else:
                out.append(f"{pfx}dump: {fname}")
        elif t == "zip_files":
            parts = [f'files="{_esc_dsl_quoted(s.get("files", "@DUMPS"))}"']
            if s.get("out"):
                parts.append(f'out="{_esc_dsl_quoted(s.get("out"))}"')
            if s.get("max_mb"):
                parts.append(f'max_mb={s.get("max_mb")}')
            out.append(f'{pfx}zip_files: ' + " | ".join(parts))
        elif t == "send_email":
            parts = []
            if s.get("profile"):
                parts.append(f'profile={s.get("profile")}')
            parts.append(f'to="{_esc_dsl_quoted(s.get("to", ""))}"')
            if s.get("cc"):
                parts.append(f'cc="{_esc_dsl_quoted(s.get("cc"))}"')
            if s.get("bcc"):
                parts.append(f'bcc="{_esc_dsl_quoted(s.get("bcc"))}"')
            parts.append(f'subject="{_esc_dsl_quoted(s.get("subject", ""))}"')
            parts.append(f'body="{_esc_dsl_quoted(s.get("body", ""))}"')
            if s.get("attach"):
                parts.append(f'attach="{_esc_dsl_quoted(s.get("attach"))}"')
            parts.append(f'zip={str(s.get("zip", "yes")).lower()}')
            if s.get("zip_name"):
                parts.append(f'zip_name="{_esc_dsl_quoted(s.get("zip_name"))}"')
            if s.get("max_mb"):
                parts.append(f'max_mb={s.get("max_mb")}')
            if str(s.get("only_if_files", "no")).lower() == "yes":
                parts.append("only_if_files=yes")
            parts.append(f'action={str(s.get("action", "send")).lower()}')
            out.append(f'{pfx}send_email: ' + " | ".join(parts))
        elif t == "tcp_send":
            parts = []
            if s.get("profile"):
                parts.append(f'profile={s.get("profile")}')
            if s.get("host"):
                parts.append(f'host="{_esc_dsl_quoted(s.get("host"))}"')
            if str(s.get("port", "")).strip():
                parts.append(f'port={str(s.get("port")).strip()}')
            pl_s = str(s.get("payload", "") or "").replace("\r\n", "\\n").replace("\n", "\\n")
            parts.append(f'payload="{_esc_dsl_quoted(pl_s)}"')
            rt = str(s.get("resp_type", "auto") or "auto").strip().lower()
            if rt and rt != "auto":
                parts.append(f'resp_type={rt}')
            fr = str(s.get("framing", "raw") or "raw").strip().lower()
            if fr and fr != "raw":
                parts.append(f'framing={fr}')
            enc = str(s.get("encoding", "utf-8") or "utf-8").strip().lower()
            if enc and enc != "utf-8":
                parts.append(f'encoding={enc}')
            to_v = str(s.get("timeout", "15") or "15").strip()
            if to_v and to_v != "15":
                parts.append(f'timeout={to_v}')
            if str(s.get("tls", "")).strip().lower() in ("yes", "no"):
                parts.append(f'tls={str(s.get("tls")).strip().lower()}')
            if str(s.get("ignore_ssl", "")).strip().lower() in ("yes", "no"):
                parts.append(f'ignore_ssl={str(s.get("ignore_ssl")).strip().lower()}')
            if str(s.get("expect_reply", "yes")).strip().lower() == "no":
                parts.append("expect_reply=no")
            if str(s.get("temp_name", "") or "").strip():
                parts.append(f'temp_name="{_esc_dsl_quoted(str(s.get("temp_name")).strip())}"')
            if s.get("extract"):
                parts.append(f'extract="{_esc_dsl_quoted(s.get("extract"))}"')
            out.append(f'{pfx}tcp_send: ' + " | ".join(parts))
        elif t == "http_req":
            parts = []
            if s.get("profile"):
                parts.append(f'profile={s.get("profile")}')
            parts.append(f'method={str(s.get("method", "GET") or "GET").strip().upper()}')
            parts.append(f'url="{_esc_dsl_quoted(s.get("url", ""))}"')
            at = str(s.get("auth_type", "inherit") or "inherit").strip().lower()
            if at and at != "inherit":
                parts.append(f'auth_type={at}')
            if s.get("auth_alias"):
                parts.append(f'auth_alias={s.get("auth_alias")}')
            if s.get("api_key_header") and str(s.get("api_key_header")).strip() != "X-API-Key":
                parts.append(f'api_key_header="{_esc_dsl_quoted(s.get("api_key_header"))}"')
            raw_hdrs = s.get("headers") or []
            if isinstance(raw_hdrs, list):
                hp = []
                for h in raw_hdrs:
                    if isinstance(h, dict) and str(h.get("key", "")).strip():
                        hk = str(h.get("key", "")).replace("\r", "").replace("\n", "").strip()
                        hv = str(h.get("value", "") if h.get("value") is not None else "").replace("\r", "").replace("\n", "").strip()
                        hp.append(f"{hk}: {hv}")
                hdrs_str = "\\n".join(hp)
            else:
                hdrs_str = str(raw_hdrs).replace("\r\n", "\\n").replace("\n", "\\n")
            if hdrs_str:
                parts.append(f'headers="{_esc_dsl_quoted(hdrs_str)}"')
            bt = str(s.get("body_type", "json") or "json").strip().lower()
            if bt and bt != "json":
                parts.append(f'body_type={bt}')
            bd_s = str(s.get("body", "") or "").replace("\r\n", "\\n").replace("\n", "\\n")
            if bd_s:
                parts.append(f'body="{_esc_dsl_quoted(bd_s)}"')
            to_v = str(s.get("timeout", "30") or "30").strip()
            if to_v and to_v != "30":
                parts.append(f'timeout={to_v}')
            ign_v = str(s.get("ignore_ssl", "inherit") or "inherit").strip().lower()
            if ign_v in ("yes", "no"):
                parts.append(f'ignore_ssl={ign_v}')
            if str(s.get("temp_name", "") or "").strip():
                parts.append(f'temp_name="{_esc_dsl_quoted(str(s.get("temp_name")).strip())}"')
            if s.get("extract"):
                parts.append(f'extract="{_esc_dsl_quoted(s.get("extract"))}"')
            out.append(f'{pfx}http_req: ' + " | ".join(parts))
        elif t == "mft_sftp":
            parts = []
            if s.get("profile"):
                parts.append(f'profile={s.get("profile")}')
            md = str(s.get("mode", "send_wait") or "send_wait").strip().lower()
            parts.append(f'mode={md}')
            pr = str(s.get("protocol", "inherit") or "inherit").strip().lower()
            if pr and pr != "inherit":
                parts.append(f'protocol={pr}')
            if s.get("local_in"):
                parts.append(f'local_in="{_esc_dsl_quoted(s.get("local_in"))}"')
            if s.get("remote_in_dir"):
                parts.append(f'remote_in_dir="{_esc_dsl_quoted(s.get("remote_in_dir"))}"')
            if s.get("remote_out_dir"):
                parts.append(f'remote_out_dir="{_esc_dsl_quoted(s.get("remote_out_dir"))}"')
            if s.get("wait_pattern"):
                parts.append(f'wait_pattern="{_esc_dsl_quoted(s.get("wait_pattern"))}"')
            if str(s.get("ready_pattern", "") or "").strip():
                parts.append(f'ready_pattern="{_esc_dsl_quoted(s.get("ready_pattern"))}"')
            rc = str(s.get("ready_cleanup", "same") or "same").strip().lower()
            if rc and rc != "same":
                parts.append(f'ready_cleanup={rc}')
            ss = str(s.get("stable_sec", "") or "").strip()
            if ss and ss.lower() != "auto":
                parts.append(f'stable_sec={ss}')
            if str(s.get("allow_empty", "no") or "no").strip().lower() == "yes":
                parts.append("allow_empty=yes")
            if s.get("local_out_dir"):
                parts.append(f'local_out_dir="{_esc_dsl_quoted(s.get("local_out_dir"))}"')
            wt = str(s.get("wait_timeout", "120") or "120").strip()
            if wt and wt != "120":
                parts.append(f'wait_timeout={wt}')
            pi = str(s.get("poll_interval", "3") or "3").strip()
            if pi and pi != "3":
                parts.append(f'poll_interval={pi}')
            ra = str(s.get("read_as", "auto") or "auto").strip().lower()
            if ra and ra != "auto":
                parts.append(f'read_as={ra}')
            if str(s.get("only_newer", "yes")).strip().lower() == "no":
                parts.append("only_newer=no")
            ad = str(s.get("after_download", "keep") or "keep").strip().lower()
            if ad and ad != "keep":
                parts.append(f'after_download={ad}')
            if s.get("move_dir"):
                parts.append(f'move_dir="{_esc_dsl_quoted(s.get("move_dir"))}"')
            for ok_k in ("host", "port", "username", "auth_alias", "key_path"):
                if str(s.get(ok_k, "") or "").strip():
                    parts.append(f'{ok_k}="{_esc_dsl_quoted(s.get(ok_k))}"')
            if str(s.get("temp_name", "") or "").strip():
                parts.append(f'temp_name="{_esc_dsl_quoted(str(s.get("temp_name")).strip())}"')
            if s.get("extract"):
                parts.append(f'extract="{_esc_dsl_quoted(s.get("extract"))}"')
            out.append(f'{pfx}mft_sftp: ' + " | ".join(parts))
        elif t == "sql_exec":
            parts = []
            if s.get("profile"):
                parts.append(f'profile={s.get("profile")}')
            md = str(s.get("mode", "query") or "query").strip().lower()
            parts.append(f'mode={md}')
            sg = str(s.get("sql_group", "") or "").strip()
            if sg:
                parts.append(f'sql_group="{_esc_dsl_quoted(sg)}"')
            if md in ("tx", "transaction", "group"):
                txa = str(s.get("tx_action", "begin") or "begin").strip().lower()
                parts.append(f'tx_action={txa}')
            else:
                sql_s = str(s.get("sql", "") or "").replace("\r\n", "{NL}").replace("\n", "{NL}")
                if sql_s:
                    parts.append(f'sql="{_esc_dsl_quoted(sql_s)}"')
                if md == "modify":
                    txm = str(s.get("tx_mode", "auto") or "auto").strip().lower()
                    if txm and txm != "auto":
                        parts.append(f'tx_mode={txm}')
                bm = str(s.get("bind_mode", "safe") or "safe").strip().lower()
                if bm and bm != "safe":
                    parts.append(f'bind_mode={bm}')
                if md == "query":
                    mr = str(s.get("max_rows", "500") or "500").strip()
                    if mr and mr != "500":
                        parts.append(f'max_rows={mr}')
                    ef = str(s.get("export_fmt", "") or "").strip().lower()
                    if ef:
                        parts.append(f'export_fmt={ef}')
                        if s.get("export_path"):
                            parts.append(f'export_path="{_esc_dsl_quoted(s.get("export_path"))}"')
                        if s.get("export_sheet"):
                            parts.append(f'export_sheet="{_esc_dsl_quoted(s.get("export_sheet"))}"')
                        if s.get("export_delim"):
                            parts.append(f'export_delim="{_esc_dsl_quoted(s.get("export_delim"))}"')
                        if ef == "xlsx" and str(s.get("export_clean_pages", "yes") or "yes").strip().lower() in ("no", "false", "0", "off"):
                            parts.append("export_clean_pages=no")
            for ok_k in ("driver", "host", "dsn", "odbc_driver", "default_schema", "naming", "commit_mode", "username", "auth_alias", "db_path", "acs_jar", "custom_conn_str", "timeout"):
                if str(s.get(ok_k, "") or "").strip():
                    parts.append(f'{ok_k}="{_esc_dsl_quoted(s.get(ok_k))}"')
            if str(s.get("temp_name", "") or "").strip():
                parts.append(f'temp_name="{_esc_dsl_quoted(str(s.get("temp_name")).strip())}"')
            if s.get("extract"):
                parts.append(f'extract="{_esc_dsl_quoted(s.get("extract"))}"')
            out.append(f'{pfx}sql_exec: ' + " | ".join(parts))
        elif t == "cl_cmd":
            parts = []
            if s.get("profile"):
                parts.append(f'profile={s.get("profile")}')
            cmd_s = str(s.get("cmd", "") or "").replace("\r\n", "{NL}").replace("\n", "{NL}")
            if cmd_s:
                parts.append(f'cmd="{_esc_dsl_quoted(cmd_s)}"')
            ml = str(s.get("max_lines", "5000") or "5000").strip()
            if ml and ml != "5000":
                parts.append(f'max_lines={ml}')
            ef = str(s.get("export_fmt", "") or "").strip().lower()
            if ef:
                parts.append(f'export_fmt={ef}')
                if s.get("export_path"):
                    parts.append(f'export_path="{_esc_dsl_quoted(s.get("export_path"))}"')
                if s.get("export_sheet"):
                    parts.append(f'export_sheet="{_esc_dsl_quoted(s.get("export_sheet"))}"')
                if s.get("export_delim"):
                    parts.append(f'export_delim="{_esc_dsl_quoted(s.get("export_delim"))}"')
                if ef == "xlsx" and str(s.get("export_clean_pages", "yes") or "yes").strip().lower() in ("no", "false", "0", "off"):
                    parts.append("export_clean_pages=no")
            if str(s.get("timeout", "") or "").strip():
                parts.append(f'timeout="{_esc_dsl_quoted(s.get("timeout"))}"')
            if str(s.get("temp_name", "") or "").strip():
                parts.append(f'temp_name="{_esc_dsl_quoted(str(s.get("temp_name")).strip())}"')
            if s.get("extract"):
                parts.append(f'extract="{_esc_dsl_quoted(s.get("extract"))}"')
            out.append(f'{pfx}cl_cmd: ' + " | ".join(parts))
        elif t == "find_data":
            parts = []
            src_s = str(s.get("source", "") or "").strip()
            if src_s:
                parts.append(f'source="{_esc_dsl_quoted(src_s)}"')
            parts.append(f'search="{_esc_dsl_quoted(s.get("search", ""))}"')
            mm = str(s.get("match_mode", "contains") or "contains").strip().lower()
            if mm and mm != "contains":
                parts.append(f'match_mode={mm}')
            cn = str(s.get("col_name", "") or "").strip()
            if cn:
                parts.append(f'col_name="{_esc_dsl_quoted(cn)}"')
            occ = str(s.get("occurrence", "first") or "first").strip().lower()
            if occ and occ != "first":
                parts.append(f'occurrence={occ}')
            if occ == "nth":
                on_v = str(s.get("occurrence_n", "1") or "1").strip()
                if on_v:
                    parts.append(f'occurrence_n={on_v}')
            rs = str(s.get("row_start", "") or "").strip()
            if rs:
                parts.append(f'row_start={rs}')
            re_v = str(s.get("row_end", "") or "").strip()
            if re_v:
                parts.append(f'row_end={re_v}')
            cs = str(s.get("case_sensitive", "no") or "no").strip().lower()
            if cs in ("yes", "true", "1"):
                parts.append("case_sensitive=yes")
            dv = str(s.get("data_view", "raw") or "raw").strip().lower()
            if dv and dv != "raw":
                parts.append(f'data_view={dv}')
            et = str(s.get("extract_target", "single") or "single").strip().lower()
            if et and et != "single":
                parts.append(f'extract_target={et}')
            if s.get("extract"):
                parts.append(f'extract="{_esc_dsl_quoted(s.get("extract"))}"')
            out.append(f'{pfx}find_data: ' + " | ".join(parts))
        elif t == "log":
            out.append(f'{pfx}log: {s.get("msg", "")}')
        elif t == "popup":
            out.append(f'{pfx}popup: "{s.get("msg", "")}", title: "{s.get("title", "Notifikasi RPA")}"')
        elif t == "ask":
            am = str(s.get("mode", "choice") or "choice").strip().lower()
            if am == "input":
                df = str(s.get("default", "") or "")
                df_s = f', default: "{_esc_dsl_quoted(df)}"' if df else ""
                out.append(f'{pfx}ask: [{s.get("var", "INPUT_OP")}] = "{_esc_dsl_quoted(s.get("msg", ""))}", mode: input{df_s}, title: "{_esc_dsl_quoted(s.get("title", "Input Operator"))}"')
            else:
                out.append(f'{pfx}ask: [{s.get("var", "PILIHAN")}] = "{s.get("msg", "")}", buttons: {s.get("buttons", "SKIP | STOP")}, title: "{s.get("title", "Konfirmasi RPA")}"')
        elif t == "pause":
            msg = str(s.get("msg", "")).strip()
            out.append(f'{pfx}pause: "{msg}"' if msg else f"{pfx}pause")
        elif t in ("break", "continue", "stop", "close_session"):
            out.append(f"{pfx}{t}")
        elif t == "lookup":
            out.append(f'{pfx}lookup: {s.get("table", "TABEL")} {{')
            for m in (s.get("matches") or []):
                out.append(f'{indent}    match: {m.get("col", "KODE")} = {m.get("val", "")}')
            for g in (s.get("gets") or []):
                col_n = g.get("col", "")
                var_n = g.get("var", col_n)
                dv = str(g.get("defval", "")).strip()
                out.append(f'{indent}    get: {col_n} -> [{var_n}]{f", default: {dv}" if dv != "" else ""}')
            out.append(f"{indent}}}")
        elif t == "while":
            wmode = str(s.get("mode", "fast")).strip().lower()
            if wmode == "monitor":
                iv = str(s.get("interval", "10s") or "10s").strip()
                mw = str(s.get("max_wait", "1h") if s.get("max_wait") is not None else "1h").strip() or "0"
                ml = str(s.get("max_loop", "0") if s.get("max_loop") is not None else "0").strip() or "0"
                ml_part = f", max_loop: {ml}" if (ml.isdigit() and int(ml) > 0) else ""
                out.append(f'{pfx}while: {s.get("cond", "True")}, mode: monitor, interval: {iv}, max_wait: {mw}{ml_part} {{')
            else:
                out.append(f'{pfx}while: {s.get("cond", "True")}, max_loop: {s.get("max_loop", "5")} {{')
            out.extend(serialize_steps(s.get("steps"), indent + "    "))
            out.append(f"{indent}}}")
        elif t == "do_while":
            wmode = str(s.get("mode", "fast")).strip().lower()
            out.append(f"{pfx}do {{")
            out.extend(serialize_steps(s.get("steps"), indent + "    "))
            if wmode == "monitor":
                iv = str(s.get("interval", "10s") or "10s").strip()
                mw = str(s.get("max_wait", "1h") if s.get("max_wait") is not None else "1h").strip() or "0"
                ml = str(s.get("max_loop", "0") if s.get("max_loop") is not None else "0").strip() or "0"
                ml_part = f", max_loop: {ml}" if (ml.isdigit() and int(ml) > 0) else ""
                out.append(f'{indent}}} while: {s.get("cond", "False")}, mode: monitor, interval: {iv}, max_wait: {mw}{ml_part}')
            else:
                out.append(f'{indent}}} while: {s.get("cond", "False")}, max_loop: {s.get("max_loop", "10")}')
        elif t == "for_each":
            fe_src = _esc_dsl_quoted(s.get("source", "[MFT_CONTENT]"))
            fe_opts = []
            fe_mode = str(s.get("mode", "auto") or "auto").strip().lower()
            if fe_mode and fe_mode != "auto":
                fe_opts.append(f"mode={fe_mode}")
            if str(s.get("path", "") or "").strip():
                fe_opts.append(f'path="{_esc_dsl_quoted(s.get("path"))}"')
            fe_split = str(s.get("split", "none") or "none").strip().lower()
            if fe_split and fe_split != "none":
                fe_opts.append(f"split={fe_split}")
            if fe_split == "delim" and str(s.get("delim", "") or ""):
                fe_opts.append(f'delim="{_esc_dsl_quoted(s.get("delim"))}"')
            if fe_split == "fixed" and str(s.get("cols", "") or "").strip():
                fe_opts.append(f'cols="{_esc_dsl_quoted(s.get("cols"))}"')
            if str(s.get("start", "") or "").strip():
                fe_opts.append(f'start={str(s.get("start")).strip()}')
            if str(s.get("end", "") or "").strip():
                fe_opts.append(f'end={str(s.get("end")).strip()}')
            fe_pfx = str(s.get("prefix", "ITEM") or "ITEM").strip()
            if fe_pfx and fe_pfx != "ITEM":
                fe_opts.append(f"prefix={fe_pfx}")
            if str(s.get("skip_empty", "yes") or "yes").strip().lower() in ("no", "false", "0", "off"):
                fe_opts.append("skip_empty=no")
            fe_ml = str(s.get("max_loop", "1000") or "1000").strip()
            if fe_ml and fe_ml != "1000":
                fe_opts.append(f"max_loop={fe_ml}")
            tail_fe = (" | " + " | ".join(fe_opts)) if fe_opts else ""
            out.append(f'{pfx}for_each: "{fe_src}"{tail_fe} {{')
            out.extend(serialize_steps(s.get("steps"), indent + "    "))
            out.append(f"{indent}}}")
        elif t == "if":
            out.append(f'{pfx}if: {s.get("cond", "True")} {{')
            out.extend(serialize_steps(s.get("thenSteps"), indent + "    "))
            if s.get("elseSteps"):
                out.append(f"{indent}}} else {{")
                out.extend(serialize_steps(s.get("elseSteps"), indent + "    "))
            out.append(f"{indent}}}")
        elif t == "raw":
            out.append(f'{pfx}{s.get("raw", "")}')
    return out


def serialize_config(cfg):
    """Mengubah dict/JSON config menjadi teks `config.txt` rapi siap simpan/eksekusi."""
    nm = str(cfg.get("name", "")).strip() or "RPA_Config"
    lines = [
        "# ==============================================================================",
        f"# CONFIG RPA AS/400 - MODUL: {nm}",
        "# Generated by RPA AS/400 Studio | Copyright (c) Hendrawan CBS 2026",
        "# ==============================================================================",
        "",
    ]
    headers = cfg.get("headers") or {}
    for k, default_v in DEFAULT_HEADERS.items():
        if k == "run_name" and not headers.get(k):
            continue
        lines.append(f"{k}: {headers.get(k, default_v)}")

    for tbl in (cfg.get("tables") or []):
        tname = str(tbl.get("name", "")).strip()
        if not tname:
            continue
        fmt = str(tbl.get("format", "fixed")).strip().lower()
        lines.extend([
            "",
            f"[TABLE: {tname}]",
            f'    file: {tbl.get("file", "")}',
            f"    format: {fmt}",
            f'    skip_lines: {tbl.get("skip_lines", "0")}',
        ])
        if fmt == "delimited":
            lines.append(f'    sep: {tbl.get("sep", ",")}')
            lines.append(f'    has_header: {tbl.get("has_header", "yes")}')
        elif fmt == "excel" and tbl.get("sheet"):
            lines.append(f'    sheet: {tbl.get("sheet", "")}')
        if str(tbl.get("case_sensitive", "no")).lower() == "yes":
            lines.append("    case_sensitive: yes")
        for c in (tbl.get("cols") or []):
            cn = str(c.get("name", "")).strip()
            if not cn:
                continue
            if fmt == "fixed":
                lines.append(f'    col: {cn}, start: {c.get("start", "1")}, len: {c.get("len", "10")}, type: {c.get("type", "str")}')
            elif fmt == "delimited":
                lines.append(f'    col: {cn}, start: {c.get("start", "1")}, type: {c.get("type", "str")}')
            elif fmt == "excel":
                lines.append(f'    col: {cn}, type: {c.get("type", "str")}')
        lines.append("[END_TABLE]")

    for sname, ssteps in (cfg.get("subs") or {}).items():
        lines.extend(["", f"[SUB: {sname}]", *serialize_steps(ssteps), "[END_SUB]"])

    lines.extend(["", "[SETUP]", *serialize_steps(cfg.get("setup"))])
    lines.extend(["", "[LOOP]", *serialize_steps(cfg.get("loop"))])
    lines.extend(["", "[END]", *serialize_steps(cfg.get("end"))])
    if cfg.get("on_error"):
        lines.extend(["", "[ON_ERROR]", *serialize_steps(cfg.get("on_error"))])
    return "\n".join(lines) + "\n"


def apply_header_overrides(config_text, overrides):
    if not overrides:
        return config_text
    lines, out, in_header, seen = str(config_text or "").splitlines(), [], True, set()
    for line in lines:
        st = line.strip()
        lo = st.lower()
        if in_header and (lo.startswith("[table:") or lo.startswith("[sub:") or lo in ("[setup]", "[loop]", "[end]", "[on_error]")):
            for k, v in overrides.items():
                if k not in seen and v is not None:
                    out.append(f"{k}: {v}")
            in_header = False
            out.append(line)
            continue
        if in_header and ":" in st and not st.startswith("#"):
            key = st.split(":", 1)[0].strip().lower()
            if key in overrides and overrides[key] is not None:
                out.append(f"{key}: {overrides[key]}")
                seen.add(key)
                continue
        out.append(line)
    if in_header:
        for k, v in overrides.items():
            if k not in seen and v is not None:
                out.append(f"{k}: {v}")
    return "\n".join(out) + "\n"


def extract_ast_variables(cfg):
    """Mengumpulkan (required_excel_cols, table_names, assigned_vars) langsung dari AST."""
    table_names = {t.get("name", "").strip() for t in (cfg.get("tables") or []) if t.get("name")}
    assigned, used = set(), []
    extract_bases = set()
    foreach_prefixes = set()

    def _clean_var_name(raw_v):
        return re.sub(r"[^A-Za-z0-9_]+", "", str(raw_v or "").replace("[", "").replace("]", "").strip())

    def _scan_text(txt):
        for tok in re.findall(r"\[([A-Za-z0-9_]+)\]", str(txt or "")):
            if tok not in used:
                used.append(tok)

    def _walk(steps, record_usage=True):
        for s in (steps or []):
            if not isinstance(s, dict) or s.get("disabled"):
                continue
            t = s.get("type", "")
            if t in ("read", "read_near", "var", "ask"):
                v = _clean_var_name(s.get("var", ""))
                if v:
                    assigned.add(v)
            elif t == "lookup":
                for g in (s.get("gets") or []):
                    v = _clean_var_name(g.get("var") or g.get("col") or "")
                    if v:
                        assigned.add(v)
                tgt = _clean_var_name(s.get("target") or "")
                if tgt:
                    assigned.add(tgt)
            elif t in ("tcp_send", "http_req", "mft_sftp", "sql_exec", "cl_cmd", "find_data"):
                if t == "mft_sftp" and str(s.get("ready_pattern", "") or "").strip():
                    assigned.add("MFT_READY_FILE")
                    assigned.add("MFT_READY_PATH")
                if t == "sql_exec" and str(s.get("export_fmt", "") or "").strip():
                    assigned.add("SQL_EXPORT_FILE")
                if t == "cl_cmd" and str(s.get("export_fmt", "") or "").strip():
                    assigned.add("CL_EXPORT_FILE")
                ex_spec = str(s.get("extract", "") or "").replace("\\n", "\n").replace("{NL}", "\n")
                for ex_ln in ex_spec.splitlines():
                    for ex_p in re.split(r";(?=\s*\[?[A-Za-z_][A-Za-z0-9_]*\]?\s*=)", ex_ln):
                        if "=" in ex_p:
                            lhs_e, rhs_e = ex_p.split("=", 1)
                            ev = _clean_var_name(lhs_e)
                            if ev:
                                assigned.add(ev)
                                assigned.add(f"{ev}_COUNT")
                                assigned.add(f"{ev}_1")
                                extract_bases.add(ev)
            elif t == "for_each":
                fpfx = _clean_var_name(s.get("prefix") or "ITEM") or "ITEM"
                foreach_prefixes.add(fpfx)
                assigned.update({
                    f"{fpfx}_INDEX", f"{fpfx}_TOTAL", f"{fpfx}_LINE",
                    f"{fpfx}_JSON", f"{fpfx}_COL_COUNT",
                })
                sp_mode = str(s.get("split") or "none").strip().lower()
                cols_s = str(s.get("cols") or "").strip()
                if cols_s:
                    if sp_mode == "delim" and "=" not in cols_s:
                        d_idx = 0
                        for cp in re.split(r"[,|;\n]+", cols_s):
                            cv = _clean_var_name(cp)
                            if cv:
                                d_idx += 1
                                assigned.add(cv)
                                assigned.add(f"{fpfx}_{cv}")
                                assigned.add(f"{fpfx}_{d_idx}")
                                assigned.add(f"{fpfx}_COL_{d_idx}")
                    else:
                        for cp in re.split(r"[|;\n]+", cols_s):
                            if "=" in cp:
                                cv = _clean_var_name(cp.split("=", 1)[0])
                                if cv:
                                    assigned.add(cv)
                                    assigned.add(f"{fpfx}_{cv}")
                            elif sp_mode == "delim":
                                cv = _clean_var_name(cp)
                                if cv:
                                    assigned.add(cv)
                                    assigned.add(f"{fpfx}_{cv}")
                if sp_mode == "delim":
                    for ci in range(1, 6):
                        assigned.add(f"{fpfx}_{ci}")
                        assigned.add(f"{fpfx}_COL_{ci}")
            elif t == "raw":
                raw_ln = str(s.get("raw") or "").strip()
                m_rv = re.match(r"^(?:read|read_near|var|ask)\s*:\s*\[?([A-Za-z_][A-Za-z0-9_]*)\]?\s*=", raw_ln, re.I)
                if m_rv:
                    assigned.add(m_rv.group(1))
            if record_usage:
                for k, val in s.items():
                    if k in ("type", "var", "disabled", "breakpoint", "mode", "interval", "max_wait", "thenSteps", "elseSteps", "steps", "matches", "gets", "slots", "condTree", "headers", "prefix"):
                        continue
                    _scan_text(val)
                if t == "http_req" and isinstance(s.get("headers"), list):
                    for h in s["headers"]:
                        if isinstance(h, dict):
                            _scan_text(h.get("key"))
                            _scan_text(h.get("value"))
                if t == "fill" and isinstance(s.get("slots"), list):
                    for sl in s["slots"]:
                        if not sl.get("disabled"):
                            _scan_text(sl.get("value"))
                if t == "lookup":
                    for m in (s.get("matches") or []):
                        _scan_text(m.get("val"))
                    for g in (s.get("gets") or []):
                        _scan_text(g.get("defval"))
            if t == "if":
                _walk(s.get("thenSteps"), record_usage)
                _walk(s.get("elseSteps"), record_usage)
            elif t in ("while", "do_while", "for_each"):
                _walk(s.get("steps"), record_usage)

    _walk(cfg.get("setup"), record_usage=False)
    _walk(cfg.get("loop"), record_usage=True)
    _walk(cfg.get("end"), record_usage=False)
    _walk(cfg.get("on_error"), record_usage=True)
    for st in (cfg.get("subs") or {}).values():
        _walk(st, record_usage=True)

    # Recognize dynamic runtime vars like [CUST_name] (for_each prefix) or [KOL5_2] (multi-row extract index)
    for tok in used:
        if tok in assigned:
            continue
        if any(tok.startswith(f"{pfx}_") for pfx in foreach_prefixes):
            assigned.add(tok)
        elif any(tok.startswith(f"{eb}_") and tok[len(eb) + 1:].isdigit() for eb in extract_bases):
            assigned.add(tok)

    req_cols = [v for v in used if not is_builtin_var(v) and v not in table_names and v not in assigned]
    return req_cols, table_names, assigned


TEMP_PRODUCER_PREFIXES = {
    "cl_cmd": "CL",
    "sql_exec": "SQL",
    "mft_sftp": "MFT",
    "http_req": "HTTP",
    "tcp_send": "TCP",
}


def normalize_temp_name_core(raw_name, fallback=""):
    """Normalisasi nama dataset temporary menjadi identifier aman huruf kapital."""
    raw = str(raw_name or "").strip().replace("[", "").replace("]", "")
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", raw).strip("_").upper()
    if cleaned and cleaned[0].isdigit():
        cleaned = "D_" + cleaned
    if len(cleaned) > 48:
        cleaned = cleaned[:48].rstrip("_")
    return cleaned or str(fallback or "").strip().upper()


def _step_temp_preview_label(step):
    t = str(step.get("type", "") or "").strip().lower()
    if t == "cl_cmd":
        return str(step.get("cmd", "") or "").strip().splitlines()[0][:44] if str(step.get("cmd", "") or "").strip() else "AS/400 CL Command"
    if t == "sql_exec":
        sql_line = " ".join(str(step.get("sql", "") or "").split())
        return sql_line[:44] if sql_line else "SQL DB2 / Database"
    if t == "mft_sftp":
        return str(step.get("wait_pattern") or step.get("local_in") or step.get("mode") or "MFT / SFTP").strip()[:44]
    if t == "http_req":
        m = str(step.get("method", "GET") or "GET").upper()
        u = str(step.get("url", "") or "").strip()
        return f"{m} {u}".strip()[:44] if u else "HTTP / REST API"
    if t == "tcp_send":
        h = str(step.get("host") or step.get("profile") or "").strip()
        return f"TCP {h}".strip()[:44] if h else "TCP Socket"
    return t.upper()


def collect_config_temp_sources(cfg):
    """Kumpulkan daftar sumber Temp Data Store deterministik dari AST config.

    Urutan traversal tetap: setup -> loop -> end -> subs -> on_error.
    Semua kartu integrasi dihitung (termasuk disabled) agar nomor urut CL_1/CL_2
    stabil dan tidak bergeser saat user menonaktifkan kartu sementara.
    """
    counters = {}
    sources = []
    seen_names = set()
    if not isinstance(cfg, dict):
        return sources

    def _walk(steps, section_name):
        for s in (steps or []):
            if not isinstance(s, dict):
                continue
            t = str(s.get("type", "") or "").strip().lower()
            pfx = TEMP_PRODUCER_PREFIXES.get(t)
            is_tx_ctrl = (t == "sql_exec" and str(s.get("mode", "query") or "query").strip().lower() in ("tx", "transaction", "group"))
            if pfx and not is_tx_ctrl:
                counters[pfx] = counters.get(pfx, 0) + 1
                auto_name = f"{pfx}_{counters[pfx]}"
                custom_raw = str(s.get("temp_name", "") or "").strip()
                eff_name = normalize_temp_name_core(custom_raw, auto_name) if custom_raw else auto_name
                item = {
                    "name": eff_name,
                    "auto_name": auto_name,
                    "is_custom": bool(custom_raw),
                    "type": t,
                    "section": section_name,
                    "disabled": bool(s.get("disabled")),
                    "preview": _step_temp_preview_label(s),
                    "step_id": id(s),
                }
                if eff_name not in seen_names:
                    seen_names.add(eff_name)
                    sources.append(item)
            if t == "if":
                _walk(s.get("thenSteps"), section_name)
                _walk(s.get("elseSteps"), section_name)
            elif t in ("while", "do_while", "for_each"):
                _walk(s.get("steps"), section_name)

    _walk(cfg.get("setup"), "SETUP")
    _walk(cfg.get("loop"), "LOOP")
    _walk(cfg.get("end"), "END")
    for sub_k, sub_steps in (cfg.get("subs") or {}).items():
        _walk(sub_steps, f"SUB:{sub_k}")
    _walk(cfg.get("on_error"), "ON_ERROR")
    return sources


def assign_step_temp_names(cfg):
    """Peta deterministik id(step_dict) -> effective dataset name (CL_1 / DATA_LOCK / dst.)."""
    counters = {}
    mapping = {}
    if not isinstance(cfg, dict):
        return mapping

    def _walk(steps):
        for s in (steps or []):
            if not isinstance(s, dict):
                continue
            t = str(s.get("type", "") or "").strip().lower()
            pfx = TEMP_PRODUCER_PREFIXES.get(t)
            is_tx_ctrl = (t == "sql_exec" and str(s.get("mode", "query") or "query").strip().lower() in ("tx", "transaction", "group"))
            if pfx and not is_tx_ctrl:
                counters[pfx] = counters.get(pfx, 0) + 1
                auto_name = f"{pfx}_{counters[pfx]}"
                custom_raw = str(s.get("temp_name", "") or "").strip()
                mapping[id(s)] = normalize_temp_name_core(custom_raw, auto_name) if custom_raw else auto_name
            if t == "if":
                _walk(s.get("thenSteps"))
                _walk(s.get("elseSteps"))
            elif t in ("while", "do_while", "for_each"):
                _walk(s.get("steps"))

    _walk(cfg.get("setup"))
    _walk(cfg.get("loop"))
    _walk(cfg.get("end"))
    for sub_steps in (cfg.get("subs") or {}).values():
        _walk(sub_steps)
    _walk(cfg.get("on_error"))
    return mapping


AS400_5250_STEP_TYPES = frozenset({
    "fill", "fill_row", "fill_at", "type", "type_at", "focus",
    "cursor_at", "cursor_text", "press",
    "read", "read_near", "read_subfile",
    "wait_text", "wait_ready",
    "snap", "snap_err", "mark", "dump_screen",
    "close_session",
})

_SCREEN_EXPR_RE = re.compile(r"\b(?:exists|not_exists|screen_contains)\s*\(", re.I)


def workflow_requires_5250(cfg):
    """Returns True ONLY if the workflow has at least one active, reachable 5250 screen step or screen condition."""
    if not isinstance(cfg, dict):
        return False
    subs_map = cfg.get("subs") or {}
    visited_subs = set()

    def _check_steps(steps):
        for s in (steps or []):
            if not isinstance(s, dict) or s.get("disabled"):
                continue
            t = str(s.get("type", "") or "").strip().lower()
            if t in AS400_5250_STEP_TYPES:
                return True
            if t == "raw":
                raw_cmd = str(s.get("raw", "") or "").strip().split(":", 1)[0].strip().lower()
                if raw_cmd in AS400_5250_STEP_TYPES:
                    return True
            if t == "call":
                sub_name = str(s.get("sub") or s.get("target") or "").strip()
                if sub_name and sub_name not in visited_subs and sub_name in subs_map:
                    visited_subs.add(sub_name)
                    if _check_steps(subs_map.get(sub_name)):
                        return True
            elif t == "if":
                if _SCREEN_EXPR_RE.search(str(s.get("cond", "") or "")):
                    return True
                if _check_steps(s.get("thenSteps")) or _check_steps(s.get("elseSteps")):
                    return True
            elif t in ("while", "do_while", "for_each"):
                if _SCREEN_EXPR_RE.search(str(s.get("cond", "") or "")):
                    return True
                if _check_steps(s.get("steps")):
                    return True
        return False

    headers = cfg.get("headers") or {}
    mode = str(headers.get("mode") or "none").strip().lower()
    if _check_steps(cfg.get("setup")):
        return True
    if mode != "none" and _check_steps(cfg.get("loop")):
        return True
    if _check_steps(cfg.get("end")):
        return True
    if _check_steps(cfg.get("on_error")):
        return True
    return False


def read_excel_preview_rows(path_str, sheet_name="", max_rows=5, base_dir=None):
    """Read headers + first N rows from Excel/CSV/TXT for the collapsible Live Data Strip in v18.2."""
    full = resolve_local_path(path_str, base_dir=base_dir)
    if not full or not os.path.isfile(full):
        return {"status": "ERROR", "msg": f"File tidak ditemukan: {path_str}"}
    ext = os.path.splitext(full)[1].lower()
    if ext == ".csv":
        with open(full, "r", encoding="utf-8-sig", errors="replace", newline="") as f:
            rows = list(csv.reader(f))
        if not rows:
            return {"status": "OK", "sheets": [], "sheet": "", "columns": [], "rows": [], "total_rows": 0}
        cols = [str(c or "").strip() for c in rows[0]]
        data = [[str(v or "") for v in r[:len(cols)]] for r in rows[1:1 + max_rows]]
        return {"status": "OK", "sheets": [], "sheet": "", "columns": cols, "rows": data, "total_rows": max(0, len(rows) - 1)}
    if ext == ".txt":
        with open(full, "r", encoding="utf-8-sig", errors="replace") as f:
            lines = [ln.rstrip("\r\n") for ln in f if ln.strip()]
        if not lines:
            return {"status": "OK", "sheets": [], "sheet": "", "columns": [], "rows": [], "total_rows": 0}
        sep = "\t" if "\t" in lines[0] else ("|" if "|" in lines[0] else ",")
        cols = [c.strip() for c in lines[0].split(sep)]
        data = [[v.strip() for v in ln.split(sep)[:len(cols)]] for ln in lines[1:1 + max_rows]]
        return {"status": "OK", "sheets": [], "sheet": "", "columns": cols, "rows": data, "total_rows": max(0, len(lines) - 1)}
    def _preview_from_com():
        com_res = excel_com_read_workbook(full, max_rows=0)
        if com_res.get("status") != "OK":
            return {"status": "ERROR", "msg": com_res.get("msg", "Excel COM gagal membaca file.")}
        sheets = list(com_res.get("sheets") or [])
        sh = sheet_name if (sheet_name and sheet_name in sheets) else next(
            (n for n in sheets if str(n).strip().lower() != "summary"), (sheets[0] if sheets else "")
        )
        if not sh:
            return {"status": "OK", "sheets": [], "sheet": "", "columns": [], "rows": [], "total_rows": 0}
        raw_rows = (com_res.get("data") or {}).get(sh) or []
        cols, data, total = [], [], 0
        for ri, row in enumerate(raw_rows):
            if ri == 0:
                cols = [str(c).strip() if c is not None else "" for c in (row or [])]
                while cols and not cols[-1]:
                    cols.pop()
            else:
                if not any(v is not None and str(v).strip() != "" for v in (row or [])):
                    continue
                total += 1
                if len(data) < max_rows:
                    vals = ["" if v is None else str(v) for v in (row or [])[:len(cols)]]
                    while len(vals) < len(cols):
                        vals.append("")
                    data.append(vals)
        return {"status": "OK", "sheets": sheets, "sheet": sh, "columns": cols, "rows": data, "total_rows": total, "engine": "excel_com"}

    if ext in (".xls", ".xlsb") or openpyxl is None:
        return _preview_from_com()
    try:
        wb, _xl_mode = open_workbook_resilient(full, read_only=True, data_only=True)
        sheets = list(wb.sheetnames)
        sh = sheet_name if (sheet_name and sheet_name in sheets) else next(
            (n for n in sheets if n.strip().lower() != "summary"), (sheets[0] if sheets else "")
        )
        if not sh:
            wb.close()
            return {"status": "OK", "sheets": [], "sheet": "", "columns": [], "rows": [], "total_rows": 0}
        ws = wb[sh]
        cols, data, total = [], [], 0
        for ri, row in enumerate(ws.iter_rows(values_only=True)):
            if ri == 0:
                cols = [str(c).strip() if c is not None else "" for c in row]
                while cols and not cols[-1]:
                    cols.pop()
            else:
                if not any(v is not None and str(v).strip() != "" for v in row):
                    continue
                total += 1
                if len(data) < max_rows:
                    vals = ["" if v is None else str(v) for v in row[:len(cols)]]
                    while len(vals) < len(cols):
                        vals.append("")
                    data.append(vals)
        wb.close()
        return {"status": "OK", "sheets": sheets, "sheet": sh, "columns": cols, "rows": data, "total_rows": total}
    except Exception as e:
        com_fb = _preview_from_com()
        if com_fb.get("status") == "OK":
            return com_fb
        return {"status": "ERROR", "msg": str(e)}


# ==============================================================================
# v22.6 SCREEN ACTIVITY TRACE HELPERS (PURE PARSER & DIFF ENGINE)
# ==============================================================================

def is_screen_trace_enabled(headers):
    """Mengembalikan True bila opsi screen_trace pada header aktif (yes/on/true/1)."""
    val = str((headers or {}).get("screen_trace", "no")).strip().lower()
    return val in ("yes", "on", "true", "1")


def compute_screen_diff_rows(prev_lines, curr_lines):
    """Mengembalikan daftar nomor baris (1-based) yang teksnya berubah dibanding frame sebelumnya."""
    if not prev_lines:
        return []
    curr = list(curr_lines or [])
    prev = list(prev_lines or [])
    max_n = max(len(prev), len(curr))
    changed = []
    for i in range(max_n):
        a = (prev[i] if i < len(prev) else "").rstrip()
        b = (curr[i] if i < len(curr) else "").rstrip()
        if a != b:
            changed.append(i + 1)
    return changed


_TRACE_HDR_RE = re.compile(
    r"^#(\d+)\s*\|\s*([0-9:.]+)\s*\|\s*Row\s+(\d+)\s*\|\s*\[([^\]]+)\]\s*([^|]*?)\s*\|\s*(.*?)\s*\|\s*(BEFORE|AFTER|ERROR|INFO)\s*\|\s*([^|]+?)\s*\|\s*(\d+)ms\s*\|\s*Sesi\s+(.+?)\s*$"
)
_TRACE_LINE_RE = re.compile(r"^(\d{2})\|(.*)$")
_TRACE_DIFF_RE = re.compile(r"^(?:Δ|Delta)\s+Baris\s+berubah\s*:\s*(.*)$", re.IGNORECASE)
_TRACE_SAME_RE = re.compile(r"^\(Layar identik dengan frame #(\d+)\)", re.IGNORECASE)


def parse_screen_trace_frames(text):
    """Mem-parsing file trace_*.txt v22.6 menjadi daftar frame terstruktur + diff baris."""
    meta = {"module": "", "session": "", "started": "", "max_frames": 0}
    frames = []
    cur = None
    last_lines = []

    def _finalize(frame_obj):
        nonlocal last_lines
        if not frame_obj:
            return
        if frame_obj.get("unchanged") and not frame_obj.get("lines") and last_lines:
            frame_obj["lines"] = list(last_lines)
            frame_obj["changed_rows"] = []
        else:
            if not frame_obj.get("changed_rows") and last_lines and frame_obj.get("lines"):
                frame_obj["changed_rows"] = compute_screen_diff_rows(last_lines, frame_obj["lines"])
            if frame_obj.get("lines"):
                last_lines = list(frame_obj["lines"])
        frames.append(frame_obj)

    for raw in str(text or "").splitlines():
        ln = raw.rstrip("\r\n")
        if cur is None and ln.startswith("# "):
            body = ln[2:].strip()
            if ":" in body:
                k, v = body.split(":", 1)
                kl = k.strip().lower()
                if kl == "module":
                    meta["module"] = v.strip()
                elif kl == "session":
                    meta["session"] = v.strip()
                elif kl == "started":
                    meta["started"] = v.strip()
                elif kl == "max frames":
                    try:
                        meta["max_frames"] = int(v.strip())
                    except Exception:
                        meta["max_frames"] = 0
            continue

        m_hdr = _TRACE_HDR_RE.match(ln)
        if m_hdr:
            _finalize(cur)
            cur = {
                "seq": int(m_hdr.group(1)),
                "timestamp": m_hdr.group(2).strip(),
                "row": int(m_hdr.group(3)),
                "section": m_hdr.group(4).strip(),
                "step_path": m_hdr.group(5).strip(),
                "action": m_hdr.group(6).strip(),
                "phase": m_hdr.group(7).strip().upper(),
                "status": m_hdr.group(8).strip(),
                "elapsed_ms": int(m_hdr.group(9)),
                "session": m_hdr.group(10).strip(),
                "unchanged": False,
                "same_as_seq": 0,
                "changed_rows": [],
                "lines": [],
            }
            continue

        if cur is None:
            continue

        if ln.startswith("====") or ln.startswith("----"):
            continue

        m_same = _TRACE_SAME_RE.match(ln.strip())
        if m_same:
            cur["unchanged"] = True
            cur["same_as_seq"] = int(m_same.group(1))
            continue

        m_diff = _TRACE_DIFF_RE.match(ln.strip())
        if m_diff:
            nums = []
            for tok in re.findall(r"\d+", m_diff.group(1)):
                try:
                    nums.append(int(tok))
                except Exception:
                    pass
            cur["changed_rows"] = nums
            continue

        m_row = _TRACE_LINE_RE.match(ln)
        if m_row:
            cur["lines"].append(m_row.group(2))

    _finalize(cur)
    return {"meta": meta, "frames": frames, "total_frames": len(frames)}