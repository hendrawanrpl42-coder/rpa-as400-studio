# ==============================================================================
# RPA AS/400 STUDIO - DUAL-MODE ENTRY POINT & LOCAL DESKTOP SERVER
# Single-EXE Ready (--engine mode + Studio Web UI) | Direct configs\ Storage
# 100% Local PC | DPAPI Write-Only Vault | Table Ruler | Debug Runner
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

import base64
import copy
import ctypes
import ctypes.wintypes
import datetime
import difflib
import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill
except ImportError:
    openpyxl = None

from rpa_table_core import (
    BASE_DIR,
    BUILTIN_VARS_SET,
    apply_header_overrides,
    collect_config_temp_sources,
    detect_label_candidate_fields,
    excel_com_read_workbook,
    find_first_text_pos_in_lines,
    find_flex_matches_in_line,
    normalize_5250_lines,
    extract_ast_variables,
    extract_field_spec_checks,
    is_builtin_var,
    open_workbook_resilient,
    parse_config,
    parse_duration_sec,
    parse_screen_trace_frames,
    preview_table_file_ruler,
    read_excel_preview_rows,
    resolve_local_path,
    scan_screen_form_fields,
    serialize_config,
    serialize_steps,
    synthesize_fields_from_screen,
    to_display_path,
    validate_value_against_spec,
    workflow_requires_5250,
)
from rpa_engine_as400 import (
    PS_EHLLAPI_COMMON,
    PS_PCOMM_WORKER,
    build_ps_launch_args,
    encode_screen_color_codes,
    strip_hidden_5250_chars,
    find_acs_exe,
    find_pcsws_exe,
    launch_emulator_profile,
    load_auth_vault,
    run_engine,
)
from rpa_integrations import (
    TempDataStore,
    delete_connection_profile,
    detect_dangerous_modify_sql,
    detect_sql_environment,
    execute_cl_cmd_step,
    execute_find_data_step,
    execute_http_request,
    execute_mft_sftp,
    execute_sql_group_steps,
    execute_sql_step,
    execute_tcp_send,
    find_sftp_binary,
    get_connection_profile,
    ingest_integration_result_to_temp_store,
    load_connection_profiles,
    maybe_handle_ssh_askpass,
    normalize_temp_dataset_name,
    save_connection_profile,
    test_connection_profile,
)
from rpa_mail_owa import (
    check_owa_session,
    delete_mail_profile,
    find_edge_exe,
    get_mail_profile,
    launch_owa_login_window,
    load_mail_profiles,
    save_mail_profile,
    send_email_owa,
)

CONFIGS_DIR = os.path.join(BASE_DIR, "configs")
RULES_DIR = os.path.join(BASE_DIR, "rules")
SNIPPETS_DIR = os.path.join(BASE_DIR, "snippets")
DATA_DIR = os.path.join(BASE_DIR, "data")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
STUDIO_SETTINGS_FILE = os.path.join(DATA_DIR, "studio_settings.json")
HISTORY_FILE = os.path.join(LOGS_DIR, "run_history.json")
SCHEDULES_FILE = os.path.join(LOGS_DIR, "schedules.json")
DEBUG_VARS_FILE = os.path.join(LOGS_DIR, "_debug_vars.json")
FLAGS_DIR = os.path.join(LOGS_DIR, "_flags")

PS32_PATH = r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe"
PS_WIN_PATH = PS32_PATH if os.path.exists(PS32_PATH) else "powershell.exe"
NO_WINDOW_FLAG = getattr(subprocess, "CREATE_NO_WINDOW", 0)

PCOMM_KEY_MAP = {
    **{f"F{i}": f"[pf{i}]" for i in range(1, 25)},
    "ENTER": "[enter]", "TAB": "[tab]", "BACKTAB": "[backtab]", "BACKSPACE": "[backspace]",
    "SPACE": " ", "DELETE": "[delete]", "HOME": "[home]", "END": "[end]",
    "RESET": "[reset]", "ERASEFIELD": "[eraseeof]", "PAGEUP": "[pageup]", "PAGEDOWN": "[pagedn]",
    "UP": "[up]", "DOWN": "[down]", "LEFT": "[left]", "RIGHT": "[right]",
    "FIELDEXIT": "[fldext]", "FIELD+": "[field+]", "FIELD-": "[field-]",
}


# ==============================================================================
# 1. ENKRIPSI BRANKAS WINDOWS DPAPI (READ/WRITE)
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
    _crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB), ctypes.wintypes.LPCWSTR, ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, ctypes.wintypes.DWORD, ctypes.POINTER(_DATA_BLOB),
    ]
    _crypt32.CryptProtectData.restype = ctypes.wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p


def _dpapi_encrypt(raw_bytes):
    in_buf = ctypes.create_string_buffer(raw_bytes, len(raw_bytes))
    ent_buf = ctypes.create_string_buffer(VAULT_ENTROPY, len(VAULT_ENTROPY))
    b_in = _DATA_BLOB(len(raw_bytes), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
    b_ent = _DATA_BLOB(len(VAULT_ENTROPY), ctypes.cast(ent_buf, ctypes.POINTER(ctypes.c_char)))
    b_out = _DATA_BLOB()
    if not _crypt32.CryptProtectData(ctypes.byref(b_in), "RPA_AS400_AUTH", ctypes.byref(b_ent), None, None, 0x01, ctypes.byref(b_out)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(b_out.pbData, b_out.cbData)
    finally:
        _kernel32.LocalFree(ctypes.cast(b_out.pbData, ctypes.c_void_p))


def normalize_alias(alias):
    return str(alias or "").strip().upper().replace(" ", "_")


def read_vault_meta(full_path):
    if not full_path or not os.path.isfile(full_path):
        return {}, "NONE", False
    with open(full_path, "r", encoding="utf-8") as f:
        raw = f.read().strip()
    if not raw:
        return {}, "NONE", True
    etype = "DPAPI_V1" if raw.startswith(VAULT_PREFIX) else "LEGACY_B64"
    dmap = load_auth_vault(full_path)
    return dmap, etype, True


def write_vault_file(full_path, data_map):
    parent = os.path.dirname(full_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    enc_b64 = base64.b64encode(_dpapi_encrypt(json.dumps(data_map, ensure_ascii=False).encode("utf-8"))).decode("ascii")
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(VAULT_PREFIX + enc_b64)


# ==============================================================================
# 2. BRIDGE POWERSHELL 32-BIT (NATIVE DIALOG + PCOMM SESSIONS + SCREEN GRAB)
# ==============================================================================

PS_BROWSE_SCRIPT = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$cfg = ([Console]::In.ReadToEnd()) | ConvertFrom-Json
$owner = New-Object System.Windows.Forms.Form
$owner.TopMost = $true; $owner.StartPosition = "CenterScreen"; $owner.Opacity = 0
$owner.Size = New-Object System.Drawing.Size(1, 1); $owner.ShowInTaskbar = $false
$owner.Show(); $owner.Activate()
if ($cfg.mode -eq "save") {
    $dlg = New-Object System.Windows.Forms.SaveFileDialog
    if ($cfg.default_name) { $dlg.FileName = [string]$cfg.default_name }
} else { $dlg = New-Object System.Windows.Forms.OpenFileDialog }
$dlg.Title = [string]$cfg.title; $dlg.Filter = [string]$cfg.filter
if ($cfg.initial_dir -and (Test-Path -LiteralPath $cfg.initial_dir)) { $dlg.InitialDirectory = [string]$cfg.initial_dir }
$result = ""
if ($dlg.ShowDialog($owner) -eq [System.Windows.Forms.DialogResult]::OK) { $result = $dlg.FileName }
$owner.Close(); $owner.Dispose()
Write-Output $result
"""

PS_LIST_SESSIONS_SCRIPT = r"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"
""" + PS_EHLLAPI_COMMON + r"""
$out = @()
$seen = @{}
$pcommErr = ""

# 1. Auto-detect IBM Personal Communications (PCOMM COM) ONLY when PCOMM is running (avoids 30s DCOM hang on ACS PCs!)
if (Test-PcommProcessRunning) {
    for ($att = 1; $att -le 3; $att++) {
        try {
            $cm = New-Object -ComObject PCOMM.autECLConnMgr
            $cm.autECLConnList.Refresh()
            foreach ($code in 65..90) {
                $nm = [string][char]$code
                $conn = $cm.autECLConnList.FindConnectionByName($nm)
                if ($null -eq $conn) { continue }
                $title = ""; $comm = $false; $rdy = $false
                try {
                    $s = New-Object -ComObject PCOMM.autECLSession
                    $s.SetConnectionByName($nm)
                    $comm = [bool]$s.CommStarted; $rdy = [bool]$s.Ready
                    $l1 = (([string]$s.autECLPS.GetText(1, 1, $s.autECLPS.NumCols)).Replace([char]0, ' ') -replace "\s+", " ").Trim()
                    $l2 = (([string]$s.autECLPS.GetText(2, 1, $s.autECLPS.NumCols)).Replace([char]0, ' ') -replace "\s+", " ").Trim()
                    $title = (@($l1, $l2) | Where-Object { $_ }) -join " | "
                    if ($title.Length -gt 70) { $title = $title.Substring(0, 70) }
                } catch {}
                $seen[$nm] = $true
                $out += @{name=$nm; comm=$comm; ready=$rdy; title=$title; backend="PCOMM"}
            }
            $pcommErr = ""
            break
        } catch {
            $pcommErr = $_.Exception.Message
            if ($pcommErr -match "80040154|Class not registered|Retrieving the COM class factory|Cannot create ActiveX|ProgID") { break }
            if ($att -lt 3) { Start-Sleep -Milliseconds 200 }
        }
    }
}

# 2. Auto-detect IBM i Access Client Solutions (ACS) / EHLLAPI sessions (stop after first working DLL)
$ehllDlls = @(Find-EhllapiDllCandidates "acs")
foreach ($dll in $ehllDlls) {
    $ehList = List-EhllapiSessionsForDll $dll
    foreach ($it in $ehList) {
        $nm = [string]$it.name
        if ($seen.ContainsKey($nm)) { continue }
        $title = ""; $rdy = $true; $comm = $true
        try {
            $t = Get-EhllapiTypeForDll $dll
            if ($null -ne $t) {
                $ch = [byte][char]$nm
                $sid = [byte[]]@($ch, 32, 32, 32)
                $f = [int]1; $ln = [int]1; $rc = [int]0
                $t::CallHllapi([ref]$f, $sid, [ref]$ln, [ref]$rc)
                if ($rc -eq 0 -or $rc -eq 4 -or $rc -eq 5) {
                    try {
                        # Fast 2-line title preview only (160/264 bytes, zero slow Wait/3564-byte probe!)
                        $cCols = if ([int]$it.cols -ge 80) { [int]$it.cols } else { 80 }
                        $takeBytes = $cCols * 2
                        $pSet = [System.Text.Encoding]::ASCII.GetBytes("NOEAB,NOATTRB,NOWAIT")
                        $f9 = [int]9; $l9 = [int]$pSet.Length; $r9 = [int]0
                        $t::CallHllapi([ref]$f9, $pSet, [ref]$l9, [ref]$r9)
                        $tbuf = New-Object byte[] ($takeBytes + 16)
                        $f8 = [int]8; $l8 = [int]$takeBytes; $r8 = [int]1
                        $t::CallHllapi([ref]$f8, $tbuf, [ref]$l8, [ref]$r8)
                        if ($r8 -eq 0 -or $r8 -eq 4 -or $r8 -eq 5) {
                            $enc = [System.Text.Encoding]::Default
                            $l1 = ($enc.GetString($tbuf, 0, $cCols).Replace([char]0, ' ') -replace "\s+", " ").Trim()
                            $l2 = ($enc.GetString($tbuf, $cCols, $cCols).Replace([char]0, ' ') -replace "\s+", " ").Trim()
                            $title = (@($l1, $l2) | Where-Object { $_ }) -join " | "
                            if ($title.Length -gt 70) { $title = $title.Substring(0, 70) }
                        }
                        $rdy = ($rc -eq 0)
                    } finally {
                        Disconnect-EhllapiPs $t
                    }
                }
            }
        } catch {}
        $seen[$nm] = $true
        $out += @{name=$nm; comm=$comm; ready=$rdy; title=$title; backend=[string]$it.backend}
    }
    if ($ehList.Count -gt 0) { break }
}

$out = @($out | Sort-Object { $_.name })
$diagHint = ""
if ($out.Count -eq 0) {
    if (Test-AcsProcessRunning) {
        if ($ehllDlls.Count -eq 0) {
            $diagHint = "IBM ACS terdeteksi aktif, tetapi EHLLAPI Bridge (pcshll32.dll) belum terpasang. Pasang IBM ACS EHLLAPI Enablement Tool (acshllapi.exe) lalu aktifkan Auto-start HLLAPI."
        } else {
            $diagHint = "IBM ACS terdeteksi aktif, tetapi belum ada sesi HLLAPI terhubung. Pastikan opsi 'Auto-start HLLAPI' aktif di ACS (Communication -> Configure -> Preferences -> Start Options)."
        }
    } elseif ($pcommErr -and $ehllDlls.Count -eq 0) {
        $diagHint = "Belum ada sesi PCOMM maupun IBM ACS yang terbuka."
    }
}
Write-Output (@{status="OK"; sessions=@($out); hint=$diagHint; acs_running=(Test-AcsProcessRunning); pcomm_running=(Test-PcommProcessRunning)} | ConvertTo-Json -Compress -Depth 4)
[Console]::Out.Flush()
"""

PS_GRAB_SCREEN_SCRIPT = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"
""" + PS_EHLLAPI_COMMON + r"""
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

$cm = $null; $cl = $null; $conn = $null; $s = $null; $ps = $null
try {
    $cfg = ([Console]::In.ReadLine()) | ConvertFrom-Json
    $sessName = ([string]$cfg.session).Trim().ToUpper()
    $pref = if ($cfg.emulator) { ([string]$cfg.emulator).Trim().ToLower() } else { "auto" }
    $done = $false
    $lastErr = ""

    # 1. Try PCOMM COM first ONLY if PCOMM is running (or forced to pcomm) dengan retry 3x
    if (($pref -ne "acs") -and (($pref -eq "pcomm") -or (Test-PcommProcessRunning))) {
        for ($att = 1; $att -le 3; $att++) {
            try {
                $cm = New-Object -ComObject PCOMM.autECLConnMgr
                $cl = $cm.autECLConnList
                $cl.Refresh()
                $conn = $cl.FindConnectionByName($sessName)
                if ($null -eq $conn) {
                    $lastErr = "Sesi PCOMM '$sessName' tidak ditemukan."
                    break
                }
                $s = New-Object -ComObject PCOMM.autECLSession
                $s.SetConnectionByName($sessName)
                $ps = $s.autECLPS
                $rows = [int]$ps.NumRows; $cols = [int]$ps.NumCols
                $lines = @()
                for ($r = 1; $r -le $rows; $r++) { $lines += ([string]$ps.GetText($r, 1, $cols)).Replace([char]0, ' ') }
                $fRes = Get-PcommUnprotectedFields $ps $rows $cols
                Write-Output (@{
                    status = "OK"
                    backend = "PCOMM"
                    rows = $rows
                    cols = $cols
                    lines = $lines
                    fields = @($fRes.fields)
                    fl_count = [int]$fRes.fl_count
                    fl_method = [string]$fRes.method
                    fl_err = [string]$fRes.err
                } | ConvertTo-Json -Compress -Depth 4)
                [Console]::Out.Flush()
                $done = $true
                break
            } catch {
                $lastErr = $_.Exception.Message
                if ($lastErr -match "80040154|Class not registered|Retrieving the COM class factory|Cannot create ActiveX|ProgID") { break }
                if ($att -lt 3) { Start-Sleep -Milliseconds 150 }
            }
        }
    }

    # 2. Auto-fallback to IBM i ACS / EHLLAPI Bridge (or direct when emulator=acs)
    if ((-not $done) -and ($pref -ne "pcomm")) {
        $ef = Find-EhllapiSessionAcrossDlls $sessName
        if ($ef.ok) {
            try {
                $lines = Read-EhllapiLines $ef.type $ef.rows $ef.cols
                $fields = Get-EhllapiFields $ef.type $ef.rows $ef.cols $lines $false
                Write-Output (@{
                    status = "OK"
                    backend = [string]$ef.backend
                    rows = [int]$ef.rows
                    cols = [int]$ef.cols
                    lines = $lines
                    fields = @($fields)
                    fl_count = $fields.Count
                    fl_method = "ehllapi"
                    fl_err = ""
                } | ConvertTo-Json -Compress -Depth 4)
                [Console]::Out.Flush()
                $done = $true
            } finally {
                Disconnect-EhllapiPs $ef.type
            }
        } elseif ($ef.err) {
            $lastErr = "EHLLAPI/ACS: $($ef.err)"
        }
    }

    if (-not $done) {
        $acsHint = if (Test-AcsProcessRunning) { " Pastikan IBM ACS EHLLAPI Bridge (acshllapi.exe) terpasang dan Auto-start HLLAPI aktif." } else { "" }
        throw "Sesi 5250 '$sessName' tidak ditemukan di PCOMM maupun IBM ACS.$acsHint Detail: $lastErr"
    }
} catch {
    Write-Output (@{status="ERROR"; msg=$_.Exception.Message} | ConvertTo-Json -Compress)
    [Console]::Out.Flush()
} finally {
    if ($null -ne $ps) { try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($ps) } catch {} }
    if ($null -ne $s) { try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($s) } catch {} }
    if ($null -ne $conn) { try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($conn) } catch {} }
    if ($null -ne $cl) { try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($cl) } catch {} }
    if ($null -ne $cm) { try { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($cm) } catch {} }
}
"""


def run_ps_json(script, payload_obj=None, timeout=25):
    """
    Menjalankan skrip PowerShell satu-kali secara aman terhadap DLL hang pada exit (mis. pcshll32.dll IBM ACS):
    - Membaca stdout per baris via Popen + thread pembaca dan LANGSUNG kembali begitu 1 baris JSON valid diterima,
      tanpa menunggu PowerShell teardown / DllMain(DLL_PROCESS_DETACH) / child-handle EOF!
    """
    inp = (json.dumps(payload_obj, ensure_ascii=False) + "\n") if payload_obj is not None else None
    if len(str(script or "")) > 8000:
        ps_cmd, ps_env = build_ps_launch_args(script, ps_exe=PS_WIN_PATH)
    else:
        ps_cmd, ps_env = [PS_WIN_PATH, "-NoProfile", "-Command", script], None

    proc = subprocess.Popen(
        ps_cmd, env=ps_env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace", bufsize=1, creationflags=NO_WINDOW_FLAG,
    )
    try:
        if inp is not None:
            proc.stdin.write(inp)
            proc.stdin.flush()
    except Exception:
        pass
    try:
        proc.stdin.close()
    except Exception:
        pass

    done_evt = threading.Event()
    res_box = {"obj": None, "last_line": "", "err": ""}

    def _read_stdout():
        try:
            while True:
                ln = proc.stdout.readline()
                if not ln:
                    break
                s = ln.strip()
                if not s:
                    continue
                res_box["last_line"] = s
                if s.startswith("{") and s.endswith("}"):
                    try:
                        parsed = json.loads(s)
                        if isinstance(parsed, dict):
                            res_box["obj"] = parsed
                            break
                    except Exception:
                        pass
        except Exception as e:
            res_box["err"] = str(e)
        finally:
            done_evt.set()

    def _cleanup_proc(p):
        try:
            if p.poll() is None:
                try:
                    p.wait(timeout=0.35)
                except Exception:
                    pass
            if p.poll() is None:
                p.kill()
        except Exception:
            pass
        for st in (p.stdout, p.stderr):
            try:
                if st:
                    st.close()
            except Exception:
                pass

    t = threading.Thread(target=_read_stdout, daemon=True)
    t.start()
    finished = done_evt.wait(timeout=max(3, float(timeout or 25)))

    if res_box["obj"] is not None:
        threading.Thread(target=_cleanup_proc, args=(proc,), daemon=True).start()
        return res_box["obj"]

    # Jika timeout atau keluar tanpa JSON valid -> hentikan proses & ambil pesan error bersih
    stderr_txt = ""
    try:
        if proc.poll() is None:
            proc.kill()
        try:
            _, err_out = proc.communicate(timeout=1.0)
            stderr_txt = (err_out or "").strip()
        except Exception:
            pass
    except Exception:
        pass

    if not finished:
        return {"status": "ERROR", "msg": f"Timeout ({int(timeout)}s) menunggu respon Emulator 5250 (PCOMM/IBM ACS). Pastikan sesi emulator aktif & tidak sedang membeku."}
    if res_box["last_line"]:
        try:
            return json.loads(res_box["last_line"])
        except Exception:
            pass
    return {"status": "ERROR", "msg": stderr_txt or res_box["err"] or "Tidak ada respon dari Emulator (PCOMM / IBM ACS)."}


def grab_screen_with_candidates(session_name, label="", row=0, col_start=0, col_end=0, scan_all=False, dir_filter="", emulator="auto"):
    sess = str(session_name or "A").strip().upper()
    emu = str(emulator or "auto").strip().lower()
    res = run_ps_json(PS_GRAB_SCREEN_SCRIPT, {"session": sess, "emulator": emu})
    if res.get("status") != "OK":
        return res
    lines = normalize_5250_lines(res.get("lines") or [])
    res["lines"] = lines
    fields = res.get("fields") or []
    if isinstance(fields, dict):
        fields = [fields]
    if not fields:
        fields = synthesize_fields_from_screen(lines)
    res["fields"] = fields

    candidates = []
    if label:
        r_target = int(row or 0)
        c1_target = int(col_start or 0)
        c2_target = int(col_end or 0)
        if r_target < 1:
            pos_res = find_first_text_pos_in_lines(lines, label, case_sensitive=False, try_stripped_label=True)
            if pos_res:
                r_target, c1_target, c2_target = pos_res
        if r_target >= 1:
            candidates = detect_label_candidate_fields(
                lines, fields, r_target, c1_target, c2_target,
                dir_filter=(dir_filter or None),
                include_multiline=False,
            )
            res["matched_label_pos"] = {"row": r_target, "col_start": c1_target, "col_end": c2_target}
    res["candidates"] = candidates

    if scan_all:
        res["form_groups"] = scan_screen_form_fields(lines, fields)
    return res


def browse_native_file(title="Pilih File", file_filter="All Files (*.*)|*.*", initial_dir="", mode="open", default_name=""):
    init_d = resolve_local_path(initial_dir) if initial_dir else BASE_DIR
    if os.path.isfile(init_d):
        init_d = os.path.dirname(init_d)
    if not os.path.isdir(init_d):
        init_d = BASE_DIR
    res = subprocess.run(
        [PS_WIN_PATH, "-NoProfile", "-STA", "-Command", PS_BROWSE_SCRIPT],
        input=json.dumps({"title": title, "filter": file_filter, "initial_dir": init_d, "mode": mode, "default_name": default_name}, ensure_ascii=False),
        capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW_FLAG,
    )
    selected = res.stdout.strip()
    return to_display_path(selected) if selected else ""


# ==============================================================================
# 3. CUSTOM SNIPPETS, EXCEL INSPECTOR, PRE-FLIGHT VALIDATOR & MAINTENANCE
# ==============================================================================

DEFAULT_SNIPPETS = {
    "Login_Dinamis_Anti_Blokir": (
        "Login otomatis + lewati broadcast + hentikan total (stop) jika gagal",
        """if: exists("Sign On") {
    use_auth: OPERATOR
    fill: "User" = [AUTH_USER]
    fill: "Password" = [AUTH_PASS]
    press: ENTER
    while: not exists("Selection"), max_loop: 40 {
        wait_ready: 2000
        if: exists("Password not correct") or exists("CPF1107") or exists("disabled") {
            snap_err:
            popup: "Login gagal! Cek user/password agar akun tidak terblokir.", title: "Fatal Login"
            stop
        }
        if: exists("Display Program Messages") or exists("Press Enter") {
            press: ENTER
        } else {
            sleep: 0.5
        }
    }
}""",
    ),
    "Cek_Error_Baris_24_KSM": (
        "Baca kode KSM baris 24, lookup tabel KSM, simpan gagal + bukti + reset menu",
        """read: [VKSM] = 24, 3, 7
lookup: KSM {
    match: KODE = [VKSM]
    get: SEV -> [VSEV], default: 0
    get: ARTI -> [VARTI], default: [LAST_LINE24]
}
if: [LOOKUP_OK] and [VSEV] >= 20 {
    save: STATUS = GAGAL
    save: KETERANGAN = [VKSM] - [VARTI]
    snap_err:
    save_img: BUKTI = [LAST_ERR_IMG]
    call: RESET_MENU
    continue
}""",
    ),
    "Loop_F24_Layar_Akhir": (
        "Tekan F24 berulang hingga kembali ke layar tujuan",
        """do {
    press: F24
    read: [VJUDUL] = 1, 1, 40
} while: [VJUDUL] not in [LAYAR_AKHIR], max_loop: 10""",
    ),
    "Reset_Menu_Selection": (
        "Tekan F3 hingga kembali ke layar Selection",
        """while: not exists("Selection"), max_loop: 6 {
    press: F3
}""",
    ),
    "Tarik_Subfile_Ke_Excel": (
        "Sapu halaman subfile sampai Bottom -> simpan ke sheet Subfile_Data",
        """read_subfile: rows: 8-18, cols: REK=5-18 | NAMA=20-45 | SALDO=48-65, end_text: "Bottom", max_pages: 50, out_sheet: Subfile_Data
log: Total baris subfile tertarik: [SUBFILE_COUNT]""",
    ),
    "Email_Rekap_Dump_ZIP": (
        "Kumpulkan seluruh file dump & error jadi 1 ZIP lalu kirim lewat Outlook Web (OWA)",
        """send_email: profile=MAIL_OPS | to="tim.ops@bank.co.id" | subject="Rekap Dump RPA ([TIMESTAMP])" | body="Proses selesai.\nTerlampir kumpulan dump dalam 1 file ZIP." | attach="@DUMPS; @ERRORS; @LOG" | zip=yes | max_mb=10 | only_if_files=yes | action=send
if: [MAIL_OK] == False {
    log: Gagal kirim email OWA: [MAIL_REASON]
}""",
    ),
    "Cek_Joblog_F10": (
        "Arahkan kursor ke nomor error terakhir di Joblog (area protected) lalu tekan F10/F1 & dump layar",
        """cursor_text: "CPF|MCH|RNQ" | rows=4-20 | occurrence=last
if: [CURSOR_OK] == True {
    log: Error ditemukan di Baris [CURSOR_ROW], Kolom [CURSOR_COL] -> tekan F10
    press: F10
    dump: dump_joblog_row_[ROW_INDEX].txt
} else {
    log: Tidak ada pesan error CPF/MCH/RNQ di layar Joblog ([CURSOR_REASON])
}""",
    ),
}


def ensure_default_snippets():
    os.makedirs(SNIPPETS_DIR, exist_ok=True)
    try:
        st = load_studio_settings()
        if not bool((st.get("snippets_policy") or {}).get("show_builtin_defaults", True)):
            return
    except Exception:
        pass
    if any(f.lower().endswith(".txt") for f in os.listdir(SNIPPETS_DIR)):
        return
    for name, (desc, code) in DEFAULT_SNIPPETS.items():
        with open(os.path.join(SNIPPETS_DIR, f"{name}.txt"), "w", encoding="utf-8") as f:
            f.write(f"# Deskripsi: {desc}\n{code.strip()}\n")


def list_snippets(include_hidden=False):
    ensure_default_snippets()
    show_builtin = True
    try:
        st = load_studio_settings()
        show_builtin = bool((st.get("snippets_policy") or {}).get("show_builtin_defaults", True))
    except Exception:
        show_builtin = True
    items = []
    for fn in sorted(os.listdir(SNIPPETS_DIR)):
        if not fn.lower().endswith(".txt"):
            continue
        base_nm = os.path.splitext(fn)[0]
        is_builtin = base_nm in DEFAULT_SNIPPETS
        if is_builtin and not show_builtin and not include_hidden:
            continue
        fp = os.path.join(SNIPPETS_DIR, fn)
        try:
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
            desc, code_lines = "", []
            for idx, ln in enumerate(lines):
                if idx == 0 and ln.strip().lower().startswith("# deskripsi:"):
                    desc = ln.split(":", 1)[1].strip()
                else:
                    code_lines.append(ln)
            items.append({
                "name": base_nm,
                "path": to_display_path(fp),
                "desc": desc or "Snippet kustom DSL",
                "code": "\n".join(code_lines).strip(),
                "is_builtin": is_builtin,
            })
        except Exception:
            pass
    return items


def save_snippet_file(name, desc, code, old_path=""):
    safe = re.sub(r"[^A-Za-z0-9_\- ]+", "_", re.sub(r"\.txt$", "", str(name or ""), flags=re.I)).strip(" _")
    if not safe:
        return {"status": "ERROR", "msg": "Nama snippet wajib diisi."}
    if not str(code or "").strip():
        return {"status": "ERROR", "msg": "Kode DSL snippet tidak boleh kosong."}
    os.makedirs(SNIPPETS_DIR, exist_ok=True)
    new_full = os.path.abspath(os.path.join(SNIPPETS_DIR, f"{safe}.txt"))
    snip_root = os.path.abspath(SNIPPETS_DIR)
    if not new_full.startswith(snip_root + os.sep):
        return {"status": "ERROR", "msg": "Nama file snippet tidak valid."}
    if old_path:
        old_full = resolve_local_path(old_path)
        if os.path.abspath(old_full).lower() != new_full.lower() and os.path.isfile(old_full):
            if os.path.dirname(os.path.abspath(old_full)).lower() == snip_root.lower():
                try:
                    os.remove(old_full)
                except Exception:
                    pass
    clean_desc = str(desc or "").replace("\r", " ").replace("\n", " ").strip()
    with open(new_full, "w", encoding="utf-8") as f:
        f.write(f"# Deskripsi: {clean_desc or 'Snippet kustom DSL'}\n{str(code).strip()}\n")
    return {"status": "OK", "path": to_display_path(new_full), "name": safe}


def delete_snippet_file(path_str):
    full = resolve_local_path(path_str)
    if not os.path.isfile(full):
        return {"status": "ERROR", "msg": "File snippet tidak ditemukan."}
    if os.path.dirname(os.path.abspath(full)).lower() != os.path.abspath(SNIPPETS_DIR).lower():
        return {"status": "ERROR", "msg": "Hanya file di folder snippets\\ yang boleh dihapus."}
    os.remove(full)
    return {"status": "OK"}


# ==============================================================================
# 3B. STUDIO SETTINGS, PER-USER-ID UI CUSTOMIZATION, ADMIN LOCK & JSON TRANSFER
# ==============================================================================

_STUDIO_SETTINGS_LOCK = threading.Lock()
_ADMIN_UNLOCKED_TOKENS = {}
_ADMIN_FORCE_LOCKED_USERS = set()
_PBKDF2_ITERATIONS = 120000

DEFAULT_CONFIG_HEADERS = {
    "mode": "none",
    "emulator": "auto",
    "session": "A",
    "ws_profile": "",
    "source_path": "",
    "source_sheet": "",
    "output_path": "",
    "auth_path": r"spv\auth.enc",
    "default_timeout": "15",
    "settle_ms": "150",
    "capture_mode": "render_color",
    "skip_if_done": "yes",
    "skip_done_values": "SUKSES,BERHASIL,DONE",
    "skip_done_column": "STATUS",
    "auto_backup_excel": "yes",
    "audit_pack": "yes",
    "screen_trace": "yes",
    "screen_trace_max": "40",
    "auto_save_every": "10",
    "auto_relogin": "no",
    "mail_profile": "",
    "auto_mail_on_finish": "no",
    "auto_mail_to": "",
    "auto_mail_cc": "",
    "auto_mail_subject": "",
    "auto_mail_attach": "@OUTPUT; @AUDIT; @ERRORS; @DUMPS",
    "auto_mail_zip": "yes",
    "auto_mail_action": "send",
}

DEFAULT_STUDIO_SUBS = {
    "RESET_MENU": {
        "enabled": True,
        "desc": "Return to Selection menu by pressing F3 up to 6 times",
        "dsl": 'while: not exists("Selection"), max_loop: 6 {\n    press: F3\n}',
    }
}

DEFAULT_USER_PROFILE = {
    "display_name": "Default Studio User",
    "role_preset": "developer",
    "allowed_configs": [],
    "ui_theme": {
        "theme": "light",
        "accent": "",
        "accent_hover": "",
        "bg": "",
        "surface": "",
        "panel": "",
        "text": "",
        "app_title": "RPA Studio",
        "app_subtitle": "Automation Workspace",
        "density": "normal",
        "radius": "normal",
        "ui_font_px": 13,
        "code_font_px": 12,
    },
    "workspace_prefs": {
        "default_tab": "run",
        "default_card_state": "expanded",
        "picker_color": True,
        "picker_field_lines": True,
        "picker_red_marks": True,
        "picker_mode": "pick",
    },
    "ui_visibility": {
        "tabs": {
            "run": True,
            "designer": True,
            "monitor": True,
            "assets": True,
            "settings": True,
        },
        "run_subtabs": {
            "single": True,
            "batch": True,
            "schedule": True,
        },
        "designer_tools": {
            "add_step": True,
            "snippets": True,
            "data_preview": True,
            "script": True,
            "debug": True,
            "picker": True,
            "record": True,
            "config_settings": True,
            "subflows": True,
            "tables": True,
        },
        "action_groups": {
            "input": True,
            "read_wait": True,
            "data_file": True,
            "flow_logic": True,
            "integrations": True,
        },
        "assets_subtabs": {
            "auth": True,
            "connections": True,
            "mail": True,
            "rules": True,
        },
        "topbar": {
            "command_palette": True,
            "theme_toggle": True,
        },
    },
}

DEFAULT_STUDIO_SETTINGS = {
    "version": 1,
    "security": {
        "lock_enabled": False,
        "admin_users": [],
        "passcode_hash": "",
        "passcode_salt": "",
        "allow_profile_switch": True,
    },
    "default_config": {
        "headers": copy.deepcopy(DEFAULT_CONFIG_HEADERS),
        "setup_dsl": "",
        "loop_dsl": "",
        "end_dsl": "",
        "on_error_dsl": "",
        "presets": [],
    },
    "default_subs": copy.deepcopy(DEFAULT_STUDIO_SUBS),
    "snippets_policy": {
        "show_builtin_defaults": True,
    },
    "user_profiles": {
        "DEFAULT": copy.deepcopy(DEFAULT_USER_PROFILE),
    },
}


def get_current_windows_user_id():
    raw = str(os.environ.get("USERNAME") or os.environ.get("USER") or "").strip()
    if not raw:
        try:
            raw = str(getpass.getuser() or "").strip()
        except Exception:
            raw = ""
    raw = re.sub(r"[^A-Za-z0-9._\-]", "", raw)
    return raw.upper() if raw else "LOCAL_USER"


def get_current_windows_user_info():
    uid = get_current_windows_user_id()
    dom = str(os.environ.get("USERDOMAIN") or "").strip()
    comp = str(os.environ.get("COMPUTERNAME") or "").strip()
    if not comp:
        try:
            comp = socket.gethostname()
        except Exception:
            comp = ""
    return {
        "user_id": uid,
        "domain": dom,
        "computer": comp,
        "display": f"{dom}\\{uid}" if dom else uid,
    }


def _normalize_user_key(uid):
    s = re.sub(r"[^A-Za-z0-9._\-]", "", str(uid or "").strip()).upper()
    return s or "DEFAULT"


def _hash_admin_passcode(passcode, salt_hex=None):
    salt = str(salt_hex or "").strip()
    if not salt:
        salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        str(passcode or "").encode("utf-8"),
        bytes.fromhex(salt),
        _PBKDF2_ITERATIONS,
    )
    return dk.hex(), salt


def _verify_admin_passcode(passcode, hash_hex, salt_hex):
    if not passcode or not hash_hex or not salt_hex:
        return False
    try:
        cand_hex, _ = _hash_admin_passcode(passcode, salt_hex)
        return hmac.compare_digest(cand_hex, str(hash_hex))
    except Exception:
        return False


def _deep_merge_bool_map(base_map, raw_map):
    out = copy.deepcopy(base_map)
    if isinstance(raw_map, dict):
        for k in list(out.keys()):
            if k in raw_map:
                out[k] = bool(raw_map[k])
    return out


def _clean_hex_color(val):
    s = str(val or "").strip()
    if not s:
        return ""
    if re.fullmatch(r"#[0-9A-Fa-f]{3}|#[0-9A-Fa-f]{6}", s):
        return s.lower()
    return ""


def normalize_user_profile(raw_prof, key_name="DEFAULT"):
    out = copy.deepcopy(DEFAULT_USER_PROFILE)
    if not isinstance(raw_prof, dict):
        return out
    out["display_name"] = str(raw_prof.get("display_name") or (key_name if key_name != "DEFAULT" else "Default Studio User")).strip()[:64]
    rp = str(raw_prof.get("role_preset") or "developer").strip().lower()
    out["role_preset"] = rp if rp in ("developer", "operator", "supervisor", "custom") else "custom"
    ac = raw_prof.get("allowed_configs")
    if isinstance(ac, list):
        out["allowed_configs"] = [str(x).strip() for x in ac if str(x).strip()]
    elif isinstance(ac, str):
        out["allowed_configs"] = [x.strip() for x in re.split(r"[,;\n]+", ac) if x.strip()]

    rt = raw_prof.get("ui_theme") if isinstance(raw_prof.get("ui_theme"), dict) else {}
    th = str(rt.get("theme") or "light").strip().lower()
    out["ui_theme"]["theme"] = th if th in ("light", "dark") else "light"
    for ck in ("accent", "accent_hover", "bg", "surface", "panel", "text"):
        out["ui_theme"][ck] = _clean_hex_color(rt.get(ck, ""))
    out["ui_theme"]["app_title"] = str(rt.get("app_title") or "RPA Studio").strip()[:48] or "RPA Studio"
    out["ui_theme"]["app_subtitle"] = str(rt.get("app_subtitle") or "Automation Workspace").strip()[:64]
    den = str(rt.get("density") or "normal").strip().lower()
    out["ui_theme"]["density"] = den if den in ("compact", "normal", "comfortable") else "normal"
    rad = str(rt.get("radius") or "normal").strip().lower()
    out["ui_theme"]["radius"] = rad if rad in ("sharp", "normal", "rounded") else "normal"
    try:
        out["ui_theme"]["ui_font_px"] = max(11, min(18, int(rt.get("ui_font_px") or 13)))
    except Exception:
        out["ui_theme"]["ui_font_px"] = 13
    try:
        out["ui_theme"]["code_font_px"] = max(10, min(18, int(rt.get("code_font_px") or 12)))
    except Exception:
        out["ui_theme"]["code_font_px"] = 12

    wp = raw_prof.get("workspace_prefs") if isinstance(raw_prof.get("workspace_prefs"), dict) else {}
    dt = str(wp.get("default_tab") or "run").strip().lower()
    out["workspace_prefs"]["default_tab"] = dt if dt in ("run", "designer", "monitor", "assets", "settings") else "run"
    dcs = str(wp.get("default_card_state") or "expanded").strip().lower()
    out["workspace_prefs"]["default_card_state"] = dcs if dcs in ("expanded", "collapsed") else "expanded"
    out["workspace_prefs"]["picker_color"] = bool(wp.get("picker_color", True))
    out["workspace_prefs"]["picker_field_lines"] = bool(wp.get("picker_field_lines", True))
    out["workspace_prefs"]["picker_red_marks"] = bool(wp.get("picker_red_marks", True))
    pm = str(wp.get("picker_mode") or "pick").strip().lower()
    out["workspace_prefs"]["picker_mode"] = pm if pm in ("pick", "control") else "pick"

    vis = raw_prof.get("ui_visibility") if isinstance(raw_prof.get("ui_visibility"), dict) else {}
    for sec_k in ("tabs", "run_subtabs", "designer_tools", "action_groups", "assets_subtabs", "topbar"):
        out["ui_visibility"][sec_k] = _deep_merge_bool_map(DEFAULT_USER_PROFILE["ui_visibility"][sec_k], vis.get(sec_k))
    return out


def normalize_studio_settings(raw):
    out = copy.deepcopy(DEFAULT_STUDIO_SETTINGS)
    if not isinstance(raw, dict):
        return out

    sec = raw.get("security") if isinstance(raw.get("security"), dict) else {}
    out["security"]["lock_enabled"] = bool(sec.get("lock_enabled", False))
    admins_raw = sec.get("admin_users") or []
    if isinstance(admins_raw, str):
        admins_raw = [x.strip() for x in re.split(r"[,;\n]+", admins_raw) if x.strip()]
    clean_admins = []
    seen_a = set()
    for a in admins_raw:
        ak = _normalize_user_key(a)
        if ak and ak != "DEFAULT" and ak not in seen_a:
            seen_a.add(ak)
            clean_admins.append(ak)
    out["security"]["admin_users"] = clean_admins
    out["security"]["passcode_hash"] = str(sec.get("passcode_hash") or "").strip()
    out["security"]["passcode_salt"] = str(sec.get("passcode_salt") or "").strip()
    out["security"]["allow_profile_switch"] = bool(sec.get("allow_profile_switch", True))

    dc = raw.get("default_config") if isinstance(raw.get("default_config"), dict) else {}
    raw_hdrs = dc.get("headers") if isinstance(dc.get("headers"), dict) else {}
    hdrs = copy.deepcopy(DEFAULT_CONFIG_HEADERS)
    for k, v in raw_hdrs.items():
        ks = str(k or "").strip()
        if ks:
            hdrs[ks] = str(v if v is not None else "")
    if str(hdrs.get("capture_mode") or "").strip().lower() not in ("render_color", "render"):
        hdrs["capture_mode"] = "render_color"
    out["default_config"]["headers"] = hdrs
    for dk in ("setup_dsl", "loop_dsl", "end_dsl", "on_error_dsl"):
        out["default_config"][dk] = str(dc.get(dk) or "")
    presets = []
    for p_item in (dc.get("presets") or []):
        if isinstance(p_item, dict) and str(p_item.get("name") or "").strip():
            presets.append({
                "id": str(p_item.get("id") or re.sub(r"[^A-Za-z0-9_]+", "_", str(p_item.get("name")))).strip("_")[:40],
                "name": str(p_item.get("name")).strip()[:64],
                "desc": str(p_item.get("desc") or "").strip()[:160],
                "headers": dict(p_item.get("headers") or {}),
                "setup_dsl": str(p_item.get("setup_dsl") or ""),
                "loop_dsl": str(p_item.get("loop_dsl") or ""),
                "end_dsl": str(p_item.get("end_dsl") or ""),
                "on_error_dsl": str(p_item.get("on_error_dsl") or ""),
            })
    out["default_config"]["presets"] = presets

    if "default_subs" in raw and isinstance(raw.get("default_subs"), dict):
        subs_out = {}
        for sk, sv in raw["default_subs"].items():
            sn = re.sub(r"[^A-Za-z0-9_]+", "_", str(sk or "").strip()).strip("_").upper()
            if not sn:
                continue
            if isinstance(sv, dict):
                subs_out[sn] = {
                    "enabled": bool(sv.get("enabled", True)),
                    "desc": str(sv.get("desc") or "").strip()[:160],
                    "dsl": str(sv.get("dsl") or ""),
                }
            elif isinstance(sv, str):
                subs_out[sn] = {"enabled": True, "desc": "", "dsl": sv}
        out["default_subs"] = subs_out

    sp = raw.get("snippets_policy") if isinstance(raw.get("snippets_policy"), dict) else {}
    out["snippets_policy"]["show_builtin_defaults"] = bool(sp.get("show_builtin_defaults", True))

    profs_raw = raw.get("user_profiles") if isinstance(raw.get("user_profiles"), dict) else {}
    profs_out = {}
    for pk, pv in profs_raw.items():
        uk = _normalize_user_key(pk)
        profs_out[uk] = normalize_user_profile(pv, uk)
    if "DEFAULT" not in profs_out:
        profs_out["DEFAULT"] = copy.deepcopy(DEFAULT_USER_PROFILE)
    out["user_profiles"] = profs_out
    return out


def load_studio_settings():
    with _STUDIO_SETTINGS_LOCK:
        if not os.path.isfile(STUDIO_SETTINGS_FILE):
            return copy.deepcopy(DEFAULT_STUDIO_SETTINGS)
        try:
            with open(STUDIO_SETTINGS_FILE, "r", encoding="utf-8", errors="replace") as f:
                raw = json.load(f)
            return normalize_studio_settings(raw)
        except Exception:
            return copy.deepcopy(DEFAULT_STUDIO_SETTINGS)


def save_studio_settings(settings_obj, preserve_security_secrets=True):
    with _STUDIO_SETTINGS_LOCK:
        prev = copy.deepcopy(DEFAULT_STUDIO_SETTINGS)
        if os.path.isfile(STUDIO_SETTINGS_FILE):
            try:
                with open(STUDIO_SETTINGS_FILE, "r", encoding="utf-8", errors="replace") as f:
                    prev = normalize_studio_settings(json.load(f))
            except Exception:
                pass
        norm = normalize_studio_settings(settings_obj)
        if preserve_security_secrets:
            norm["security"]["passcode_hash"] = prev["security"].get("passcode_hash", "")
            norm["security"]["passcode_salt"] = prev["security"].get("passcode_salt", "")
        os.makedirs(os.path.dirname(STUDIO_SETTINGS_FILE), exist_ok=True)
        tmp = STUDIO_SETTINGS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(norm, f, indent=2, ensure_ascii=False)
        os.replace(tmp, STUDIO_SETTINGS_FILE)
        return norm


def is_studio_admin(settings=None, user_id=None, admin_token=""):
    st = settings if isinstance(settings, dict) else load_studio_settings()
    sec = st.get("security") or {}
    if not bool(sec.get("lock_enabled", False)):
        return True
    tok = str(admin_token or "").strip()
    if tok and tok in _ADMIN_UNLOCKED_TOKENS:
        return True
    uid = _normalize_user_key(user_id or get_current_windows_user_id())
    if uid in _ADMIN_FORCE_LOCKED_USERS:
        return False
    admins = [str(x).upper() for x in (sec.get("admin_users") or [])]
    if uid in admins:
        return True
    return False


def force_lock_admin_session(user_id=None, admin_token=""):
    """Immediately locks the current session (even if the Windows User ID is listed in admin_users).
    Requires an Admin Passcode to be configured first so the user can never be permanently locked out."""
    cur_st = load_studio_settings()
    sec = cur_st.get("security") or {}
    has_pw = bool(sec.get("passcode_hash") and sec.get("passcode_salt"))
    uid = _normalize_user_key(user_id or get_current_windows_user_id())
    if not has_pw:
        return False, "Buat Sandi Admin (min 4 karakter) terlebih dahulu sebelum mengunci sesi secara langsung.", cur_st
    tok = str(admin_token or "").strip()
    if tok:
        _ADMIN_UNLOCKED_TOKENS.pop(tok, None)
    else:
        _ADMIN_UNLOCKED_TOKENS.clear()
    if not bool(sec.get("lock_enabled", False)):
        sec["lock_enabled"] = True
        cur_st = save_studio_settings(cur_st, preserve_security_secrets=True)
    _ADMIN_FORCE_LOCKED_USERS.add(uid)
    return True, "Sesi Admin berhasil dikunci langsung. Masukkan Sandi Admin (Ctrl+Shift+A) untuk membuka kembali.", cur_st


def sanitize_studio_settings_for_client(settings):
    st = copy.deepcopy(normalize_studio_settings(settings))
    sec = st["security"]
    has_pw = bool(sec.get("passcode_hash") and sec.get("passcode_salt"))
    sec.pop("passcode_hash", None)
    sec.pop("passcode_salt", None)
    sec["has_passcode"] = has_pw
    return st


def resolve_effective_studio_profile(settings=None, user_id=None, preview_user=None, admin_token=""):
    st = normalize_studio_settings(settings) if isinstance(settings, dict) else load_studio_settings()
    win_info = get_current_windows_user_info()
    actual_uid = _normalize_user_key(user_id or win_info["user_id"])
    admin_ok = is_studio_admin(st, user_id=actual_uid, admin_token=admin_token)
    profs = st.get("user_profiles") or {}

    target_key = actual_uid if actual_uid in profs else "DEFAULT"
    previewing = ""
    if preview_user:
        pk = _normalize_user_key(preview_user)
        can_switch = admin_ok or bool((st.get("security") or {}).get("allow_profile_switch", True))
        if can_switch and pk in profs:
            target_key = pk
            previewing = pk

    eff_prof = copy.deepcopy(profs.get(target_key) or profs.get("DEFAULT") or DEFAULT_USER_PROFILE)
    sec = st.get("security") or {}
    lock_on = bool(sec.get("lock_enabled", False))
    if lock_on and not admin_ok and not previewing:
        eff_prof["ui_visibility"]["tabs"]["settings"] = False
    return {
        "windows_user": win_info,
        "active_user_id": actual_uid,
        "matched_profile_key": target_key,
        "previewing_user": previewing,
        "is_admin": admin_ok,
        "lock_enabled": lock_on,
        "force_locked": (actual_uid in _ADMIN_FORCE_LOCKED_USERS),
        "admin_unlocked": bool(admin_token and str(admin_token).strip() in _ADMIN_UNLOCKED_TOKENS),
        "has_passcode": bool(sec.get("passcode_hash") and sec.get("passcode_salt")),
        "effective_profile": eff_prof,
    }


def _strip_secret_fields(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            kl = str(k).lower()
            if any(tok in kl for tok in ("password", "passwd", "passcode", "secret", "api_key", "private_key", "token")):
                continue
            out[k] = _strip_secret_fields(v)
        return out
    if isinstance(obj, list):
        return [_strip_secret_fields(x) for x in obj]
    return obj


def export_studio_settings_bundle(sections=None):
    st = sanitize_studio_settings_for_client(load_studio_settings())
    wanted = set(sections) if isinstance(sections, (list, set, tuple)) and sections else {
        "user_profiles", "default_config", "default_subs", "snippets"
    }
    bundle = {
        "bundle_type": "rpa_studio_settings_bundle",
        "schema_version": 1,
        "exported_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "exported_by": get_current_windows_user_id(),
        "included_sections": sorted(wanted),
        "sections": {},
    }
    if "user_profiles" in wanted:
        bundle["sections"]["user_profiles"] = st.get("user_profiles") or {}
        bundle["sections"]["security_meta"] = {
            "admin_users": (st.get("security") or {}).get("admin_users") or [],
            "allow_profile_switch": bool((st.get("security") or {}).get("allow_profile_switch", True)),
        }
    if "default_config" in wanted:
        bundle["sections"]["default_config"] = st.get("default_config") or {}
    if "default_subs" in wanted:
        bundle["sections"]["default_subs"] = st.get("default_subs") or {}
    if "snippets" in wanted:
        bundle["sections"]["snippets_policy"] = st.get("snippets_policy") or {"show_builtin_defaults": True}
        bundle["sections"]["snippets"] = [
            {"name": x["name"], "desc": x["desc"], "code": x["code"]}
            for x in list_snippets(include_hidden=True)
        ]
    if "connections" in wanted:
        bundle["sections"]["connections"] = _strip_secret_fields(load_connection_profiles())
    if "mail_profiles" in wanted:
        bundle["sections"]["mail_profiles"] = _strip_secret_fields(load_mail_profiles())
    return bundle


def import_studio_settings_bundle(bundle_data, mode="merge"):
    if isinstance(bundle_data, str):
        try:
            bundle_data = json.loads(bundle_data)
        except Exception as e:
            return {"status": "ERROR", "msg": f"JSON tidak valid: {e}"}
    if not isinstance(bundle_data, dict):
        return {"status": "ERROR", "msg": "Format bundle JSON tidak valid (harus object JSON)."}

    sec_map = bundle_data.get("sections") if isinstance(bundle_data.get("sections"), dict) else bundle_data
    valid_keys = {"user_profiles", "default_config", "default_subs", "snippets", "snippets_policy", "connections", "mail_profiles", "security_meta"}
    if not any(k in sec_map for k in valid_keys):
        return {"status": "ERROR", "msg": "JSON tidak mengandung section pengaturan RPA Studio yang dikenali."}

    replace_mode = str(mode or "merge").strip().lower() == "replace"
    cur = load_studio_settings()
    summary = []

    if "user_profiles" in sec_map and isinstance(sec_map["user_profiles"], dict):
        if replace_mode:
            new_profs = {}
        else:
            new_profs = copy.deepcopy(cur.get("user_profiles") or {})
        cnt_p = 0
        for pk, pv in sec_map["user_profiles"].items():
            uk = _normalize_user_key(pk)
            new_profs[uk] = normalize_user_profile(pv, uk)
            cnt_p += 1
        if "DEFAULT" not in new_profs:
            new_profs["DEFAULT"] = copy.deepcopy(DEFAULT_USER_PROFILE)
        cur["user_profiles"] = new_profs
        summary.append(f"User Profiles ({cnt_p})")

    if "security_meta" in sec_map and isinstance(sec_map["security_meta"], dict):
        sm = sec_map["security_meta"]
        if isinstance(sm.get("admin_users"), list):
            merged_admins = [] if replace_mode else list(cur["security"].get("admin_users") or [])
            for a in sm["admin_users"]:
                ak = _normalize_user_key(a)
                if ak and ak != "DEFAULT" and ak not in merged_admins:
                    merged_admins.append(ak)
            cur["security"]["admin_users"] = merged_admins
        if "allow_profile_switch" in sm:
            cur["security"]["allow_profile_switch"] = bool(sm["allow_profile_switch"])

    if "default_config" in sec_map and isinstance(sec_map["default_config"], dict):
        dc_in = sec_map["default_config"]
        if replace_mode:
            cur["default_config"] = copy.deepcopy(DEFAULT_STUDIO_SETTINGS["default_config"])
        if isinstance(dc_in.get("headers"), dict):
            cur["default_config"]["headers"].update({str(k): str(v if v is not None else "") for k, v in dc_in["headers"].items()})
        for dk in ("setup_dsl", "loop_dsl", "end_dsl", "on_error_dsl"):
            if dk in dc_in:
                cur["default_config"][dk] = str(dc_in.get(dk) or "")
        if isinstance(dc_in.get("presets"), list):
            if replace_mode:
                cur["default_config"]["presets"] = dc_in["presets"]
            else:
                existing_ids = {p.get("id") for p in cur["default_config"].get("presets") or []}
                for p in dc_in["presets"]:
                    if isinstance(p, dict) and p.get("name"):
                        if p.get("id") not in existing_ids:
                            cur["default_config"]["presets"].append(p)
        summary.append("Default Config")

    if "default_subs" in sec_map and isinstance(sec_map["default_subs"], dict):
        if replace_mode:
            cur["default_subs"] = {}
        cnt_s = 0
        for sk, sv in sec_map["default_subs"].items():
            sn = re.sub(r"[^A-Za-z0-9_]+", "_", str(sk or "").strip()).strip("_").upper()
            if not sn:
                continue
            if isinstance(sv, dict):
                cur["default_subs"][sn] = {
                    "enabled": bool(sv.get("enabled", True)),
                    "desc": str(sv.get("desc") or "").strip()[:160],
                    "dsl": str(sv.get("dsl") or ""),
                }
            else:
                cur["default_subs"][sn] = {"enabled": True, "desc": "", "dsl": str(sv or "")}
            cnt_s += 1
        summary.append(f"Default Subs ({cnt_s})")

    if "snippets_policy" in sec_map and isinstance(sec_map["snippets_policy"], dict):
        cur["snippets_policy"]["show_builtin_defaults"] = bool(sec_map["snippets_policy"].get("show_builtin_defaults", True))

    save_studio_settings(cur, preserve_security_secrets=True)

    if "snippets" in sec_map and isinstance(sec_map["snippets"], list):
        os.makedirs(SNIPPETS_DIR, exist_ok=True)
        snip_root = os.path.abspath(SNIPPETS_DIR)
        if replace_mode:
            for fn in os.listdir(SNIPPETS_DIR):
                if fn.lower().endswith(".txt"):
                    fp = os.path.abspath(os.path.join(SNIPPETS_DIR, fn))
                    if fp.startswith(snip_root + os.sep):
                        try:
                            os.remove(fp)
                        except Exception:
                            pass
        cnt_sn = 0
        for sn_item in sec_map["snippets"]:
            if not isinstance(sn_item, dict):
                continue
            raw_nm = str(sn_item.get("name") or "").strip()
            raw_code = str(sn_item.get("code") or "").strip()
            if not raw_nm or not raw_code:
                continue
            # Reject obvious path traversal attempts explicitly
            if ".." in raw_nm or "/" in raw_nm or "\\" in raw_nm:
                continue
            r_sn = save_snippet_file(raw_nm, sn_item.get("desc", ""), raw_code)
            if r_sn.get("status") == "OK":
                cnt_sn += 1
        summary.append(f"Snippets ({cnt_sn})")

    if "connections" in sec_map and isinstance(sec_map["connections"], (list, dict)):
        conns = sec_map["connections"]
        items_c = list(conns.values()) if isinstance(conns, dict) else list(conns)
        cnt_c = 0
        for c_item in items_c:
            if isinstance(c_item, dict) and str(c_item.get("alias") or "").strip():
                r_c = save_connection_profile(_strip_secret_fields(c_item))
                if isinstance(r_c, dict) and r_c.get("status") == "OK":
                    cnt_c += 1
        summary.append(f"Connections ({cnt_c})")

    if "mail_profiles" in sec_map and isinstance(sec_map["mail_profiles"], (list, dict)):
        mps = sec_map["mail_profiles"]
        items_m = list(mps.values()) if isinstance(mps, dict) else list(mps)
        cnt_m = 0
        for m_item in items_m:
            if isinstance(m_item, dict) and str(m_item.get("alias") or "").strip():
                r_m = save_mail_profile(_strip_secret_fields(m_item))
                if isinstance(r_m, dict) and r_m.get("status") == "OK":
                    cnt_m += 1
        summary.append(f"Mail Profiles ({cnt_m})")

    return {
        "status": "OK",
        "mode": "replace" if replace_mode else "merge",
        "imported": summary,
        "msg": "Import pengaturan berhasil: " + (", ".join(summary) if summary else "tidak ada perubahan"),
    }


def reset_studio_settings_section(section="all"):
    cur = load_studio_settings()
    sec_l = str(section or "all").strip().lower()
    if sec_l == "all":
        fresh = copy.deepcopy(DEFAULT_STUDIO_SETTINGS)
        fresh["security"] = copy.deepcopy(cur["security"])
        return save_studio_settings(fresh, preserve_security_secrets=True)
    if sec_l == "default_config":
        cur["default_config"] = copy.deepcopy(DEFAULT_STUDIO_SETTINGS["default_config"])
    elif sec_l == "default_subs":
        cur["default_subs"] = copy.deepcopy(DEFAULT_STUDIO_SETTINGS["default_subs"])
    elif sec_l == "user_profiles":
        cur["user_profiles"] = copy.deepcopy(DEFAULT_STUDIO_SETTINGS["user_profiles"])
    elif sec_l == "snippets":
        cur["snippets_policy"] = copy.deepcopy(DEFAULT_STUDIO_SETTINGS["snippets_policy"])
        os.makedirs(SNIPPETS_DIR, exist_ok=True)
        for name, (desc, code) in DEFAULT_SNIPPETS.items():
            with open(os.path.join(SNIPPETS_DIR, f"{name}.txt"), "w", encoding="utf-8") as f:
                f.write(f"# Deskripsi: {desc}\n{code.strip()}\n")
    return save_studio_settings(cur, preserve_security_secrets=True)


def _format_preview_cell(val):
    if val is None:
        return "", None
    if isinstance(val, (datetime.datetime, datetime.date)):
        return val.strftime("%Y-%m-%d"), "date"
    if isinstance(val, float) and val.is_integer():
        return str(int(val)), "float_int"
    return str(val), None


def _build_excel_meta_from_sheet_rows(sheets, sheet_rows_map, engine_label="openpyxl"):
    columns_by_sheet, rows_by_sheet, preview_by_sheet, hints_by_sheet = {}, {}, {}, {}
    for name in sheets:
        raw_rows = sheet_rows_map.get(name) or []
        hdr, prev_rows, row_count, hints = [], [], 0, set()
        for idx, row in enumerate(raw_rows, start=1):
            if idx == 1:
                hdr = [str(c).strip() for c in row if c is not None and str(c).strip() != ""]
            else:
                if any(c is not None and str(c).strip() != "" for c in row):
                    row_count += 1
                    if len(prev_rows) < 5:
                        fmt_row = []
                        for c_i in range(len(hdr)):
                            raw_v = row[c_i] if c_i < len(row) else None
                            txt, flag = _format_preview_cell(raw_v)
                            if flag == "date":
                                hints.add(f"Kolom '{hdr[c_i]}' bertipe Tanggal Excel (gunakan datefmt() jika butuh DDMMYY/CYYMMDD).")
                            elif flag == "float_int":
                                hints.add(f"Kolom '{hdr[c_i]}' bertipe Angka Excel (gunakan pad0() jika butuh 0 di depan).")
                            fmt_row.append(txt)
                        prev_rows.append(fmt_row)
                else:
                    continue
        columns_by_sheet[name] = hdr
        rows_by_sheet[name] = row_count
        preview_by_sheet[name] = prev_rows
        hints_by_sheet[name] = sorted(hints)
    default_sheet = next((n for n in sheets if n.strip().lower() != "summary"), sheets[0] if sheets else "")
    return {
        "status": "OK",
        "engine": engine_label,
        "sheets": sheets,
        "default_sheet": default_sheet,
        "columns_by_sheet": columns_by_sheet,
        "rows_by_sheet": rows_by_sheet,
        "preview_by_sheet": preview_by_sheet,
        "hints_by_sheet": hints_by_sheet,
    }


def read_excel_metadata(path_str):
    full_path = resolve_local_path(path_str)
    if not os.path.exists(full_path):
        return {"status": "ERROR", "msg": f"File tidak ditemukan: {path_str}"}
    try:
        if os.path.getsize(full_path) == 0:
            return {"status": "ERROR", "msg": f"File Excel '{path_str}' kosong (0 byte)."}
    except Exception:
        pass

    # Layer 1 & 2: openpyxl langsung atau auto ZIP-EOCD repair di memori
    ox_err = None
    if openpyxl is not None:
        try:
            wb, xl_mode = open_workbook_resilient(full_path, read_only=True, data_only=True)
            try:
                sheets = list(wb.sheetnames)
                sheet_rows_map = {}
                for name in sheets:
                    sheet_rows_map[name] = list(wb[name].iter_rows(values_only=True))
                return _build_excel_meta_from_sheet_rows(sheets, sheet_rows_map, engine_label=xl_mode)
            finally:
                wb.close()
        except PermissionError:
            return {"status": "ERROR", "msg": f"File Excel '{path_str}' sedang terbuka/terkunci. Tutup dulu di Excel."}
        except Exception as e:
            ox_err = e

    # Layer 3: Fallback otomatis ke Microsoft Excel COM (Sensitivity Label / Purview / DLP / .xls / .xlsb / .xlsm)
    com_res = excel_com_read_workbook(full_path, max_rows=0)
    if com_res.get("status") == "OK":
        sheets = com_res.get("sheets") or []
        if not sheets:
            return {"status": "ERROR", "msg": f"File Excel '{path_str}' tidak memiliki worksheet."}
        return _build_excel_meta_from_sheet_rows(sheets, com_res.get("data") or {}, engine_label="excel_com")

    return {
        "status": "ERROR",
        "msg": f"File '{path_str}' tidak bisa dibaca ({ox_err or 'format tidak didukung'} | Excel COM: {com_res.get('msg')}).",
    }


def _validate_excel_field_specs(abs_excel_path, sheet_name, cfg):
    spec_checks = extract_field_spec_checks(cfg)
    if not spec_checks or openpyxl is None or not os.path.isfile(abs_excel_path):
        return []
    issues = []
    try:
        wb, _ = open_workbook_resilient(abs_excel_path, read_only=True, data_only=True)
        try:
            sh = sheet_name if (sheet_name and sheet_name in wb.sheetnames) else next(
                (n for n in wb.sheetnames if n.strip().lower() != "summary"), wb.sheetnames[0]
            )
            ws = wb[sh]
            col_to_idx = {}
            data_rows = []
            for r_i, row in enumerate(ws.iter_rows(values_only=True), start=1):
                if r_i == 1:
                    for c_i, val in enumerate(row):
                        if val is not None and str(val).strip():
                            col_to_idx[str(val).strip()] = c_i
                else:
                    if not any(v is not None and str(v).strip() != "" for v in row):
                        continue
                    data_rows.append((r_i, row))
            for chk in spec_checks:
                vname = chk["var"]
                if vname not in col_to_idx:
                    continue
                c_idx = col_to_idx[vname]
                for r_num, row in data_rows:
                    raw_v = row[c_idx] if c_idx < len(row) else None
                    txt, _ = _format_preview_cell(raw_v)
                    err = validate_value_against_spec(txt, chk["spec"])
                    if err:
                        issues.append(f"Baris Excel #{r_num} kolom [{vname}] ({chk['label']}): {err}.")
                        if len(issues) >= 15:
                            return issues
        finally:
            wb.close()
    except Exception:
        pass
    return issues


def validate_config_preflight(config_text, overrides=None):
    eff_cfg_text = apply_header_overrides(config_text, overrides or {})
    cfg = parse_config(eff_cfg_text)
    errors, warnings, infos = [], [], []
    headers = cfg.get("headers") or {}
    tables = cfg.get("tables") or []
    subs = cfg.get("subs") or {}

    calls_used, uses_auth, uses_mail, lookups_used, uses_integ = [], [], [], [], []
    table_names = {str(t.get("name", "")).strip() for t in tables if str(t.get("name", "")).strip()}

    def _scan_steps(steps, loc):
        nonlocal calls_used, uses_auth, uses_mail, lookups_used, uses_integ
        for s in (steps or []):
            if s.get("disabled"):
                continue
            t = s.get("type", "")
            if t == "call":
                calls_used.append((loc, str(s.get("sub", "")).strip()))
            elif t == "use_auth":
                uses_auth.append((loc, str(s.get("alias", "")).strip().upper().replace(" ", "_")))
            elif t == "send_email":
                uses_mail.append((loc, str(s.get("profile", "") or headers.get("mail_profile", "")).strip(), str(s.get("to", "")).strip()))
            elif t == "lookup":
                lookups_used.append((loc, str(s.get("table", "")).strip()))
            elif t in ("tcp_send", "http_req", "mft_sftp", "sql_exec", "cl_cmd"):
                uses_integ.append((loc, t, s))
            if t == "if":
                _scan_steps(s.get("thenSteps"), loc + " > if")
                _scan_steps(s.get("elseSteps"), loc + " > else")
            elif t in ("while", "do_while", "for_each"):
                _scan_steps(s.get("steps"), loc + f" > {t}")

    _scan_steps(cfg.get("setup"), "SETUP")
    _scan_steps(cfg.get("loop"), "LOOP")
    _scan_steps(cfg.get("end"), "END")
    _scan_steps(cfg.get("on_error"), "ON_ERROR")
    for sn, st in subs.items():
        _scan_steps(st, f"SUB:{sn}")

    for loc, sname in calls_used:
        if not sname or sname not in subs:
            errors.append(f"[{loc}] call: '{sname or '(kosong)'}' merujuk ke [SUB] yang tidak ditemukan.")

    for loc, tname in lookups_used:
        if not tname or tname not in table_names:
            errors.append(f"[{loc}] lookup: tabel referensi '[{tname or '(kosong)'}]' belum didefinisikan di [TABLE].")

    for tbl in tables:
        tname = tbl.get("name", "")
        tf = tbl.get("file", "")
        if not tf:
            errors.append(f"Tabel [{tname}] belum memiliki file sumber.")
        elif not os.path.isfile(resolve_local_path(tf)):
            errors.append(f"File tabel [{tname}] tidak ditemukan: '{tf}'.")

    auth_map = {}
    if uses_auth:
        ap = headers.get("auth_path", "")
        full_ap = resolve_local_path(ap)
        if not ap or not os.path.isfile(full_ap):
            errors.append(f"Config memakai use_auth:, tapi file auth_path '{ap or '(kosong)'}' tidak ditemukan.")
        else:
            auth_map = load_auth_vault(full_ap)
            for loc, al in uses_auth:
                if al and al not in auth_map:
                    warnings.append(f"[{loc}] Profil auth '{al}' belum terdaftar di {ap}.")

    if uses_mail:
        if not find_edge_exe():
            errors.append("Config memakai send_email:, tetapi Microsoft Edge / Chrome tidak ditemukan di PC ini.")
        mprofs = load_mail_profiles()
        if not mprofs:
            errors.append("Config memakai send_email:, tetapi belum ada profil di Tab 4. Assets -> Email Profiles (OWA).")
        else:
            for loc, palias, to_addr in uses_mail:
                if not to_addr:
                    errors.append(f"[{loc}] send_email: penerima 'To' masih kosong.")
                prof = get_mail_profile(palias)
                if not prof:
                    errors.append(f"[{loc}] Profil email OWA '{palias}' tidak ditemukan di Tab 4. Assets -> Email Profiles.")
                elif not prof.get("has_session"):
                    warnings.append(f"[{loc}] Profil email OWA '{prof['alias']}' belum memiliki sesi login tersimpan. Klik 'Login OWA' di Tab 4. Assets -> Email Profiles.")

    if uses_integ:
        for loc, itype, istep in uses_integ:
            palias = str(istep.get("profile", "") or "").strip()
            kind_map = {"tcp_send": "tcp", "http_req": "http", "mft_sftp": "sftp", "sql_exec": "sql", "cl_cmd": "sql"}
            prof = get_connection_profile(palias, kind=kind_map[itype]) if palias else None
            if palias and not prof:
                errors.append(f"[{loc}] {itype}: Connection Profile '{palias}' tidak ditemukan di Tab 4. Assets -> Connections.")
            if itype == "tcp_send":
                h = str(istep.get("host", "") or "").strip() or (prof.get("host", "") if prof else "")
                pt = str(istep.get("port", "") or "").strip() or (str(prof.get("port", "")) if prof else "")
                if not h or not pt:
                    errors.append(f"[{loc}] tcp_send: Host/IP dan Port wajib diisi (atau pilih Connection Profile TCP).")
            elif itype == "http_req":
                u = str(istep.get("url", "") or "").strip()
                bu = (prof.get("base_url", "") if prof else "")
                if not u and not bu:
                    errors.append(f"[{loc}] http_req: URL wajib diisi (atau pilih Connection Profile HTTP).")
            elif itype == "mft_sftp":
                h = str(istep.get("host", "") or "").strip() or (prof.get("host", "") if prof else "")
                if not h:
                    errors.append(f"[{loc}] mft_sftp: Host/IP SFTP IFS wajib diisi (atau pilih Connection Profile SFTP).")
                md = str(istep.get("mode", "send_wait") or "send_wait").lower()
                if md in ("send_wait", "upload") and not str(istep.get("local_in", "") or "").strip():
                    warnings.append(f"[{loc}] mft_sftp: Local Input File/Folder masih kosong.")
                if md in ("send_wait", "wait_download") and not str(istep.get("wait_pattern", "") or "").strip():
                    warnings.append(f"[{loc}] mft_sftp: Wait Output Pattern (*) masih kosong.")
            elif itype == "sql_exec":
                drv = str(istep.get("driver", "") or (prof.get("driver", "") if prof else "") or "auto").strip().lower()
                has_conn = any(
                    str(istep.get(k, "") or (prof.get(k, "") if prof else "")).strip()
                    for k in ("host", "dsn", "db_path", "custom_conn_str")
                )
                if not has_conn and drv != "sqlite":
                    errors.append(f"[{loc}] sql_exec: Pilih Connection Profile SQL dari tab 4. Assets -> Connections.")
                sm = str(istep.get("mode", "query") or "query").strip().lower()
                if sm not in ("tx", "transaction", "group"):
                    sq_t = str(istep.get("sql", "") or "").strip()
                    if not sq_t:
                        warnings.append(f"[{loc}] sql_exec ({sm}): Perintah SQL masih kosong.")
                    elif sm == "modify":
                        d_warns = detect_dangerous_modify_sql(sq_t)
                        for dw in d_warns:
                            warnings.append(f"[{loc}] sql_exec (modify): {dw}")
            elif itype == "cl_cmd":
                drv = str(istep.get("driver", "") or (prof.get("driver", "") if prof else "") or "auto").strip().lower()
                has_conn = any(
                    str(istep.get(k, "") or (prof.get(k, "") if prof else "")).strip()
                    for k in ("host", "dsn", "db_path", "custom_conn_str")
                )
                if not has_conn and drv != "sqlite":
                    errors.append(f"[{loc}] cl_cmd: Pilih Connection Profile SQL/AS400 dari tab 4. Assets -> Connections.")
                if not str(istep.get("cmd", "") or "").strip():
                    errors.append(f"[{loc}] cl_cmd: Perintah AS/400 CL Command masih kosong.")

    mode = str(headers.get("mode", "none")).lower()
    src_path = str(headers.get("source_path", "") or "").strip()
    out_path = str(headers.get("output_path", "") or "").strip()
    req_cols, _, assigned_vars = extract_ast_variables(cfg)
    if mode in ("excel", "csv", "txt"):
        if not src_path:
            if mode == "excel" and out_path:
                infos.append(f"Mode Excel Output-Only aktif (tanpa file sumber): hasil save:/save_img:/subfile akan ditulis ke '{out_path}'.")
            else:
                errors.append(f"Mode '{mode}' aktif tetapi source_path masih kosong.")
        elif not os.path.isfile(resolve_local_path(src_path)):
            errors.append(f"File sumber data tidak ditemukan: '{src_path}'.")
        elif mode == "excel":
            meta = read_excel_metadata(src_path)
            if meta.get("status") != "OK":
                errors.append(f"Gagal membaca Excel: {meta.get('msg')}")
            else:
                sh = headers.get("source_sheet") or meta["default_sheet"]
                if sh not in meta["sheets"]:
                    errors.append(f"Sheet '{sh}' tidak ditemukan di Excel (tersedia: {', '.join(meta['sheets'])}).")
                else:
                    excel_cols = list(meta["columns_by_sheet"].get(sh, []))
                    excel_col_set = set(excel_cols)
                    known_pool = sorted(excel_col_set | set(assigned_vars or []) | set(BUILTIN_VARS_SET))
                    missing = [c for c in req_cols if c not in excel_col_set]
                    if missing:
                        hints = []
                        for mc in missing:
                            sugg = difflib.get_close_matches(mc, known_pool, n=1, cutoff=0.65)
                            hints.append(f"[{mc}] (mungkin: '{sugg[0]}'?)" if sugg else f"[{mc}]")
                        warnings.append(f"Kolom/variabel belum ada di header sheet '{sh}': {', '.join(hints)}")
                    spec_warns = _validate_excel_field_specs(resolve_local_path(src_path), sh, cfg)
                    warnings.extend(spec_warns)
                    eng_note = " via Microsoft Excel COM (kompatibel Sensitivity Label / .xls)" if meta.get("engine") == "excel_com" else ""
                    infos.append(f"Excel siap{eng_note}: {meta['rows_by_sheet'].get(sh, 0)} baris di sheet '{sh}'.")
    else:
        if out_path:
            infos.append(f"Mode NONE dengan Output Excel aktif -> hasil save:/save_img:/subfile akan ditulis ke '{out_path}'.")
        else:
            infos.append("Mode NONE (tanpa looping data — menjalankan [SETUP] & [END]).")
        none_used = list(req_cols)
        known_set = set(assigned_vars or []) | set(BUILTIN_VARS_SET) | table_names
        none_fe_prefixes = set()
        none_ex_bases = set()
        def _collect_none_prefixes(steps):
            for st in (steps or []):
                if st.get("disabled"):
                    continue
                stt = st.get("type", "")
                if stt == "for_each":
                    px = re.sub(r"[^A-Za-z0-9_]+", "", str(st.get("prefix") or "ITEM").strip()) or "ITEM"
                    none_fe_prefixes.add(px)
                elif stt in ("tcp_send", "http_req", "mft_sftp", "sql_exec", "cl_cmd"):
                    ex_s = str(st.get("extract") or "").replace("\\n", "\n").replace("{NL}", "\n")
                    for ex_l in ex_s.splitlines():
                        for ex_p in re.split(r";(?=\s*\[?[A-Za-z_][A-Za-z0-9_]*\]?\s*=)", ex_l):
                            if "=" in ex_p:
                                ev = re.sub(r"[^A-Za-z0-9_]+", "", ex_p.split("=", 1)[0].replace("[", "").replace("]", "").strip())
                                if ev:
                                    none_ex_bases.add(ev)
                if stt == "if":
                    _collect_none_prefixes(st.get("thenSteps"))
                    _collect_none_prefixes(st.get("elseSteps"))
                elif stt in ("while", "do_while", "for_each"):
                    _collect_none_prefixes(st.get("steps"))
        _collect_none_prefixes(cfg.get("setup"))
        _collect_none_prefixes(cfg.get("end"))
        for _sv in (cfg.get("subs") or {}).values():
            _collect_none_prefixes(_sv)

        def _is_known_none_tok(tok):
            if tok in known_set or is_builtin_var(tok):
                return True
            if any(tok.startswith(f"{px}_") for px in none_fe_prefixes):
                return True
            if any(tok.startswith(f"{eb}_") and tok[len(eb) + 1:].isdigit() for eb in none_ex_bases):
                return True
            return False

        def _collect_none_vars(steps):
            for st in (steps or []):
                if st.get("disabled"):
                    continue
                for k, v in st.items():
                    if k in ("type", "var", "disabled", "breakpoint", "mode", "interval", "max_wait", "thenSteps", "elseSteps", "steps", "matches", "gets", "slots", "condTree", "headers", "prefix"):
                        continue
                    for tok in re.findall(r"\[([A-Za-z0-9_]+)\]", str(v or "")):
                        if not _is_known_none_tok(tok) and tok not in none_used:
                            none_used.append(tok)
                if st.get("type") == "http_req" and isinstance(st.get("headers"), list):
                    for h in st["headers"]:
                        if isinstance(h, dict):
                            for hv_t in (h.get("key", ""), h.get("value", "")):
                                for tok in re.findall(r"\[([A-Za-z0-9_]+)\]", str(hv_t or "")):
                                    if not _is_known_none_tok(tok) and tok not in none_used:
                                        none_used.append(tok)
                if st.get("type") == "fill" and isinstance(st.get("slots"), list):
                    for sl in st["slots"]:
                        if not sl.get("disabled"):
                            for tok in re.findall(r"\[([A-Za-z0-9_]+)\]", str(sl.get("value", ""))):
                                if not _is_known_none_tok(tok) and tok not in none_used:
                                    none_used.append(tok)
                if st.get("type") == "if":
                    _collect_none_vars(st.get("thenSteps"))
                    _collect_none_vars(st.get("elseSteps"))
                elif st.get("type") in ("while", "do_while", "for_each"):
                    _collect_none_vars(st.get("steps"))
        _collect_none_vars(cfg.get("setup"))
        _collect_none_vars(cfg.get("end"))
        if none_used:
            known_pool = sorted(known_set)
            hints = []
            for mc in none_used:
                sugg = difflib.get_close_matches(mc, known_pool, n=1, cutoff=0.65)
                hints.append(f"[{mc}] (mungkin: '{sugg[0]}'?)" if sugg else f"[{mc}]")
            warnings.append(f"Variabel dipakai tapi belum pernah didefinisikan (cek kemungkinan typo): {', '.join(hints)}")

    if not errors and not warnings:
        infos.append("Semua validasi Pre-Flight AST lolos sempurna.")
    return {"status": "OK", "ok": len(errors) == 0, "errors": errors, "warnings": warnings, "infos": infos}


def _config_history_dir_for(full_path):
    base_dir = os.path.dirname(os.path.abspath(full_path)) if full_path else CONFIGS_DIR
    return os.path.join(base_dir, ".history")


def _config_history_stem(full_path):
    stem = os.path.splitext(os.path.basename(full_path))[0]
    return re.sub(r"[^A-Za-z0-9_\- ]+", "_", stem).strip(" _") or "config"


def save_config_history_snapshot(full_path, new_content=None, max_versions=15):
    """Simpan snapshot versi lama config sebelum ditimpa agar user bisa 1-klik rollback."""
    if not full_path or not os.path.isfile(full_path):
        return None
    try:
        with open(full_path, "r", encoding="utf-8", errors="replace") as f:
            old_text = f.read()
        if new_content is not None and old_text == new_content:
            return None
        hdir = _config_history_dir_for(full_path)
        os.makedirs(hdir, exist_ok=True)
        stem = _config_history_stem(full_path)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        fname = f"{stem}__{ts}.txt"
        hpath = os.path.join(hdir, fname)
        seq = 1
        while os.path.exists(hpath):
            fname = f"{stem}__{ts}_{seq:02d}.txt"
            hpath = os.path.join(hdir, fname)
            seq += 1
        with open(hpath, "w", encoding="utf-8") as f:
            f.write(old_text)
        prefix = f"{stem}__"
        existing = sorted(
            [fn for fn in os.listdir(hdir) if fn.startswith(prefix) and fn.endswith(".txt")],
            reverse=True,
        )
        for old_fn in existing[max(1, int(max_versions)):]:
            try:
                os.remove(os.path.join(hdir, old_fn))
            except Exception:
                pass
        return fname
    except Exception:
        return None


def list_config_history(rel_path):
    full = resolve_local_path(rel_path)
    if not full:
        return {"status": "ERROR", "msg": "Path config tidak valid.", "items": []}
    hdir = _config_history_dir_for(full)
    if not os.path.isdir(hdir):
        return {"status": "OK", "items": []}
    stem = _config_history_stem(full)
    prefix = f"{stem}__"
    items = []
    for fn in sorted(os.listdir(hdir), reverse=True):
        if not (fn.startswith(prefix) and fn.endswith(".txt")):
            continue
        fp = os.path.join(hdir, fn)
        try:
            st = os.stat(fp)
            ts_raw = fn[len(prefix):-4]
            ts_disp = ts_raw
            if len(ts_raw) >= 15 and ts_raw[8] == "_":
                ts_disp = f"{ts_raw[0:4]}-{ts_raw[4:6]}-{ts_raw[6:8]} {ts_raw[9:11]}:{ts_raw[11:13]}:{ts_raw[13:15]}"
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                lines = [ln.strip() for ln in f.readlines() if ln.strip()]
            items.append({
                "id": fn,
                "timestamp": ts_disp,
                "size": st.st_size,
                "lines": len(lines),
                "preview": " | ".join(lines[:3])[:140],
            })
        except Exception:
            pass
    return {"status": "OK", "items": items}


def restore_config_history(rel_path, hist_id):
    full = resolve_local_path(rel_path)
    if not full:
        return {"status": "ERROR", "msg": "Path config tidak valid."}
    safe_id = os.path.basename(str(hist_id or "").strip())
    stem = _config_history_stem(full)
    if not safe_id or not safe_id.startswith(f"{stem}__") or not safe_id.endswith(".txt"):
        return {"status": "ERROR", "msg": "ID riwayat config tidak valid."}
    hpath = os.path.join(_config_history_dir_for(full), safe_id)
    if not os.path.isfile(hpath):
        return {"status": "ERROR", "msg": "File riwayat tidak ditemukan."}
    with open(hpath, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    # Simpan versi aktif saat ini ke history dulu supaya restore pun bisa di-undo
    save_config_history_snapshot(full, new_content=text)
    if os.path.dirname(full):
        os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    nm = os.path.splitext(os.path.basename(full))[0]
    cfg_obj = parse_config(text, name=nm, file_path=to_display_path(full))
    return {"status": "OK", "text": text, "cfg": cfg_obj, "restored_from": safe_id}


def generate_excel_template(config_text, out_path):
    if openpyxl is None:
        return {"status": "ERROR", "msg": "Library openpyxl belum terpasang."}
    cfg = parse_config(config_text)
    req_cols, table_names, assigned_vars = extract_ast_variables(cfg)

    cols = []
    seen_lower = set()

    def _add_col(name):
        cn = str(name or "").strip()
        if not cn:
            return
        kl = cn.lower()
        if kl not in seen_lower:
            seen_lower.add(kl)
            cols.append(cn)

    # 1. Kolom input [NAMA_KOLOM] dari [LOOP] / [ON_ERROR] / [SUB]
    for c in req_cols:
        _add_col(c)

    # 2. Pindai juga [NAMA_KOLOM] di [SETUP]/[END] + kolom output dari save: & save_img: di seluruh blok
    skip_vars = set(BUILTIN_VARS_SET) | set(table_names or []) | set(assigned_vars or [])

    def _scan_steps(steps, scan_input_tokens=False):
        for s in (steps or []):
            if not isinstance(s, dict) or s.get("disabled"):
                continue
            t = s.get("type", "")
            if scan_input_tokens:
                for k, val in s.items():
                    if k in ("type", "var", "disabled", "breakpoint", "mode", "interval", "max_wait", "thenSteps", "elseSteps", "steps", "matches", "gets", "slots", "condTree", "headers"):
                        continue
                    for tok in re.findall(r"\[([A-Za-z0-9_]+)\]", str(val or "")):
                        if tok not in skip_vars and not is_builtin_var(tok) and not tok.upper().startswith("AUTH_"):
                            _add_col(tok)
                if t == "http_req" and isinstance(s.get("headers"), list):
                    for h in s["headers"]:
                        if isinstance(h, dict):
                            for hv_t in (h.get("key", ""), h.get("value", "")):
                                for tok in re.findall(r"\[([A-Za-z0-9_]+)\]", str(hv_t or "")):
                                    if tok not in skip_vars and not is_builtin_var(tok) and not tok.upper().startswith("AUTH_"):
                                        _add_col(tok)
                if t == "fill" and isinstance(s.get("slots"), list):
                    for sl in s["slots"]:
                        if not sl.get("disabled"):
                            for tok in re.findall(r"\[([A-Za-z0-9_]+)\]", str(sl.get("value") or "")):
                                if tok not in skip_vars and not is_builtin_var(tok) and not tok.upper().startswith("AUTH_"):
                                    _add_col(tok)
            if t in ("save", "save_img"):
                col_nm = str(s.get("col", "")).strip()
                if col_nm and not col_nm.startswith("["):
                    _add_col(col_nm)
            if t in ("fill", "fill_row", "fill_at", "type") and str(s.get("mark", "")).strip().lower() == "before_after":
                for mk_col_k in ("save_before", "save_after"):
                    col_nm = str(s.get(mk_col_k, "")).strip()
                    if col_nm and not col_nm.startswith("["):
                        _add_col(col_nm)
            if t in ("snap", "snap_err"):
                sc_nm = str(s.get("save_col", "") or "").strip()
                if sc_nm and not sc_nm.startswith("["):
                    _add_col(sc_nm)
            if t == "if":
                _scan_steps(s.get("thenSteps"), scan_input_tokens)
                _scan_steps(s.get("elseSteps"), scan_input_tokens)
            elif t in ("while", "do_while", "for_each"):
                _scan_steps(s.get("steps"), scan_input_tokens)

    _scan_steps(cfg.get("setup"), scan_input_tokens=True)
    _scan_steps(cfg.get("loop"), scan_input_tokens=False)
    _scan_steps(cfg.get("end"), scan_input_tokens=True)
    _scan_steps(cfg.get("on_error"), scan_input_tokens=False)
    for sub_steps in (cfg.get("subs") or {}).values():
        _scan_steps(sub_steps, scan_input_tokens=False)

    if not cols:
        return {
            "status": "ERROR",
            "msg": "Belum ada kolom data ([NAMA_KOLOM], save:, atau save_img:) di workflow ini. Tambahkan minimal 1 variabel kolom atau perintah save:/save_img: terlebih dahulu.",
        }

    full = resolve_local_path(out_path)
    if os.path.dirname(full):
        os.makedirs(os.path.dirname(full), exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data"
    fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
    font = Font(bold=True, color="FFFFFF")
    for idx, col in enumerate(cols, start=1):
        c = ws.cell(row=1, column=idx, value=col)
        c.fill = fill
        c.font = font
        ws.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = max(16, len(col) + 4)
    wb.save(full)
    wb.close()
    return {"status": "OK", "path": to_display_path(full), "columns": cols}


def load_run_history():
    if not os.path.isfile(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def append_run_history(entry):
    os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
    hist = load_run_history()
    hist.insert(0, entry)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(hist[:100], f, indent=2, ensure_ascii=False)


def cleanup_old_files(days=30):
    cutoff = time.time() - (max(1, int(days)) * 86400)
    targets = [
        os.path.join(BASE_DIR, "logs", sub) for sub in ("captures", "errors", "dumps", "audit_pack", "screen_trace")
    ] + [os.path.join(BASE_DIR, "data", "backups")]
    deleted_files, freed_bytes = 0, 0
    for root_dir in targets:
        if not os.path.isdir(root_dir):
            continue
        for cur, dirs, files in os.walk(root_dir, topdown=False):
            for fn in files:
                fp = os.path.join(cur, fn)
                try:
                    st = os.stat(fp)
                    if st.st_mtime < cutoff:
                        freed_bytes += st.st_size
                        os.remove(fp)
                        deleted_files += 1
                except Exception:
                    pass
            for d in dirs:
                dp = os.path.join(cur, d)
                try:
                    if not os.listdir(dp):
                        os.rmdir(dp)
                except Exception:
                    pass
    return {"status": "OK", "deleted": deleted_files, "freed_mb": round(freed_bytes / (1024 * 1024), 2)}


def export_module_package(config_name, config_text, zip_out_path):
    full_zip = resolve_local_path(zip_out_path)
    if os.path.dirname(full_zip):
        os.makedirs(os.path.dirname(full_zip), exist_ok=True)
    safe_name = re.sub(r"[^A-Za-z0-9_\- ]+", "_", config_name.replace(".txt", "")).strip(" _") or "modul"
    cfg = parse_config(config_text)
    included_files = []
    with zipfile.ZipFile(full_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"configs/{safe_name}.txt", config_text)
        for tbl in (cfg.get("tables") or []):
            tf = str(tbl.get("file", "")).strip()
            if not tf or tf.lower().endswith(".enc"):
                continue
            abs_t = resolve_local_path(tf)
            if os.path.isfile(abs_t):
                zf.write(abs_t, tf.replace("\\", "/").lstrip("./"))
                included_files.append(tf)
        zf.writestr("package_manifest.json", json.dumps({"name": safe_name, "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"), "files": included_files, "auth_excluded": True}, indent=2))
    return {"status": "OK", "path": to_display_path(full_zip), "files_count": len(included_files)}


def import_module_package(zip_in_path):
    full_zip = resolve_local_path(zip_in_path)
    if not os.path.isfile(full_zip):
        return {"status": "ERROR", "msg": "File paket .zip tidak ditemukan."}
    cfg_imported, files_imported = "", 0
    base_abs = os.path.abspath(BASE_DIR)
    with zipfile.ZipFile(full_zip, "r") as zf:
        for info in zf.infolist():
            member = info.filename
            norm = member.replace("\\", "/").lstrip("./")
            if info.is_dir() or not norm or norm.endswith("/"):
                continue
            if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
                continue
            parts = [p for p in norm.split("/") if p]
            if not parts or any(p in ("..", ".") for p in parts):
                continue
            if norm.lower().endswith(".enc") or norm.lower() == "package_manifest.json":
                continue
            dest = os.path.abspath(os.path.join(base_abs, *parts))
            if not (dest.startswith(base_abs + os.sep)):
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with zf.open(info) as src, open(dest, "wb") as dst:
                shutil.copyfileobj(src, dst)
            if norm.lower().startswith("configs/") and norm.lower().endswith(".txt"):
                cfg_imported = to_display_path(dest)
            else:
                files_imported += 1
    return {"status": "OK", "config_path": cfg_imported, "files_count": files_imported}
# ==============================================================================
# 4. PRE-FLIGHT SAFETY GATE (CEK EXCEL TERBUKA, SINTAKS, MAX_LOOP & SESI COM)
# ==============================================================================

def sanitize_empty_max_loop(cfg_text):
    """Pengaman tambahan: isi otomatis max_loop kosong menjadi 5 agar tidak memicu invalid syntax."""
    txt = str(cfg_text or "")
    txt = re.sub(r"(max_loop:\s*)(?=\{)", r"\g<1>5 ", txt)
    txt = re.sub(r"(max_loop:\s*)(?=\r?\n|$)", r"\g<1>5", txt)
    return txt


def check_excel_file_locked(abs_path):
    """Cek apakah file sedang dibuka di Microsoft Excel (lock file ~$ atau terkunci eksklusif Windows)."""
    if not abs_path or not os.path.isfile(abs_path):
        return False, ""
    disp = to_display_path(abs_path)
    folder = os.path.dirname(abs_path)
    base = os.path.basename(abs_path)
    ext = os.path.splitext(base)[1].lower()

    if ext in (".xlsx", ".xls", ".xlsm"):
        lock_file = os.path.join(folder, "~$" + base)
        if os.path.exists(lock_file):
            return True, f"File Excel '{disp}' sedang dibuka di Microsoft Excel! Tutup file Excel tersebut dahulu sebelum menjalankan program."

    try:
        with open(abs_path, "r+b"):
            pass
    except PermissionError:
        return True, f"File '{disp}' sedang dibuka/terkunci oleh aplikasi lain (Excel) atau bersifat Read-Only! Tutup file tersebut dahulu sebelum menjalankan program."
    except OSError as e:
        if getattr(e, "winerror", None) in (32, 33) or getattr(e, "errno", None) == 13:
            return True, f"File '{disp}' sedang digunakan oleh aplikasi lain (Excel). Tutup file tersebut dahulu sebelum menjalankan program."
    return False, ""


_DESIGNER_TEMP_STORE = TempDataStore(max_datasets=20)


def _validate_steps_safety(steps, sec_label, sub_names, errors, valid_temp_sources=None):
    for idx, s in enumerate(steps or [], start=1):
        if not isinstance(s, dict) or s.get("disabled"):
            continue
        stype = str(s.get("type") or "").strip().lower()
        loc = f"{sec_label} langkah #{idx} ({stype})"

        if stype in ("while", "do_while"):
            wmode = str(s.get("mode") or "fast").strip().lower()
            ml_raw = str(s.get("max_loop") if s.get("max_loop") is not None else "").strip()
            if wmode == "monitor":
                iv_sec = parse_duration_sec(s.get("interval", "10s"), 0.0)
                if iv_sec <= 0:
                    errors.append(f"{loc}: interval monitoring tidak valid ('{s.get('interval', '')}'). Gunakan contoh: 10s, 30s, atau 1m.")
                if ml_raw and (not ml_raw.isdigit()):
                    errors.append(f"{loc}: max_loop harus angka >= 0 (0 = tak terbatas).")
            else:
                if not ml_raw.isdigit() or int(ml_raw) < 1:
                    errors.append(f"{loc}: nilai max_loop kosong atau tidak valid ('{ml_raw}'). Isi angka minimal 1 (contoh: 5).")

        if stype == "for_each":
            if not str(s.get("source") or "").strip():
                errors.append(f"{loc}: sumber data (source) untuk for_each kosong.")

        if stype == "find_data":
            f_src = str(s.get("source") or "").strip()
            if not f_src:
                errors.append(f"{loc}: sumber data (Data Source) belum dipilih. Pilih salah satu kartu integrasi di config ini.")
            elif valid_temp_sources is not None:
                norm_src = normalize_temp_dataset_name(f_src)
                if norm_src not in valid_temp_sources:
                    errors.append(f"{loc}: sumber data '{f_src}' tidak ada di config ini. Pilih dataset yang tersedia dari dropdown Data Source.")
            f_mm = str(s.get("match_mode") or "contains").strip().lower()
            if f_mm in ("col_eq", "col_contains") and not str(s.get("col_name") or "").strip():
                errors.append(f"{loc}: Match Mode '{f_mm}' membutuhkan Column Name.")

        if stype in ("if", "while", "do_while"):
            cond = str(s.get("cond") or "").strip()
            if not cond:
                errors.append(f"{loc}: kondisi kosong.")
            else:
                test_expr = re.sub(r"\[[A-Za-z0-9_]+\]", "0", cond)
                try:
                    compile(test_expr, "<kondisi>", "eval")
                except SyntaxError as se:
                    errors.append(f"{loc}: sintaks kondisi tidak valid -> '{cond}' ({se.msg}).")

        if stype == "call":
            target_sub = str(s.get("sub") or "").strip()
            if not target_sub:
                errors.append(f"{loc}: target [SUB] belum dipilih.")
            elif target_sub not in sub_names:
                errors.append(f"{loc}: [SUB: {target_sub}] tidak ditemukan di config.")

        if stype == "fill_row":
            sc_mode = str(s.get("scroll") or "off").strip().lower()
            as_mode = str(s.get("after_scroll") or "").strip().lower()
            sc_sub = str(s.get("scroll_sub") or "").strip()
            if sc_mode != "off" and (as_mode == "sub" or (as_mode != "off" and sc_sub)):
                if not sc_sub:
                    errors.append(f"{loc}: After Scroll aktif tetapi target [SUB] belum dipilih.")
                elif sc_sub not in sub_names:
                    errors.append(f"{loc}: After Scroll [SUB: {sc_sub}] tidak ditemukan di config.")

        if s.get("thenSteps"):
            _validate_steps_safety(s.get("thenSteps"), f"{loc}>THEN", sub_names, errors, valid_temp_sources=valid_temp_sources)
        if s.get("elseSteps"):
            _validate_steps_safety(s.get("elseSteps"), f"{loc}>ELSE", sub_names, errors, valid_temp_sources=valid_temp_sources)
        if s.get("steps"):
            _validate_steps_safety(s.get("steps"), f"{loc}>LOOP", sub_names, errors, valid_temp_sources=valid_temp_sources)


def run_full_preflight_gate(cfg_text, overrides=None, check_session=True):
    """Gerbang validasi ketat: cek Excel terkunci, sintaks kondisi, max_loop/monitoring, tabel, dan sesi PC5250."""
    raw_cfg = apply_header_overrides(cfg_text or "", overrides or {})
    base = validate_config_preflight(raw_cfg, None) or {}
    errors = list(base.get("errors") or [])
    warnings = list(base.get("warnings") or [])
    infos = list(base.get("infos") or [])
    excel_locked = False

    parsed = parse_config(raw_cfg)
    headers = parsed.get("headers") or {}
    mode = str(headers.get("mode") or "none").strip().lower()
    src_p = str(headers.get("source_path") or "").strip()
    out_p = str(headers.get("output_path") or "").strip()
    sess_val = str(headers.get("session") or "A").strip().upper()
    auto_launch = str(headers.get("auto_launch") or "no").strip().lower()

    # 1. Cek file sumber & output (termasuk apakah Excel sedang dibuka/terkunci)
    checked_paths = set()
    if mode in ("excel", "csv", "txt"):
        if not src_p:
            if not (mode == "excel" and out_p):
                errors.append(f"Mode '{mode.upper()}' aktif tetapi File Sumber (source_path) masih kosong.")
        else:
            abs_src = resolve_local_path(src_p)
            if not os.path.isfile(abs_src):
                errors.append(f"File sumber data tidak ditemukan: '{src_p}'.")
            else:
                checked_paths.add(abs_src.lower())
                locked, lmsg = check_excel_file_locked(abs_src)
                if locked:
                    excel_locked = True
                    errors.insert(0, lmsg)
    if out_p and (mode in ("excel", "csv", "txt") or out_p.lower().endswith((".xlsx", ".xlsm"))):
        abs_out = resolve_local_path(out_p)
        if os.path.isfile(abs_out) and abs_out.lower() not in checked_paths:
            locked, lmsg = check_excel_file_locked(abs_out)
            if locked:
                excel_locked = True
                errors.insert(0, lmsg)

    # 2. Cek file [TABLE]
    for tbl in (parsed.get("tables") or []):
        tf = str(tbl.get("file") or "").strip()
        tn = str(tbl.get("name") or "TABLE").strip()
        if not tf:
            errors.append(f"[TABLE: {tn}] belum memiliki path file.")
        elif not os.path.isfile(resolve_local_path(tf)):
            errors.append(f"File tabel [TABLE: {tn}] tidak ditemukan: '{tf}'.")

    # 3. Cek max_loop/monitoring, sintaks kondisi IF/WHILE/DO_WHILE, target CALL, dan sumber Find Data
    sub_names = set((parsed.get("subs") or {}).keys())
    valid_temp_sources = {x["name"] for x in collect_config_temp_sources(parsed)}
    _validate_steps_safety(parsed.get("setup"), "[SETUP]", sub_names, errors, valid_temp_sources=valid_temp_sources)
    _validate_steps_safety(parsed.get("loop"), "[LOOP]", sub_names, errors, valid_temp_sources=valid_temp_sources)
    _validate_steps_safety(parsed.get("end"), "[END]", sub_names, errors, valid_temp_sources=valid_temp_sources)
    _validate_steps_safety(parsed.get("on_error"), "[ON_ERROR]", sub_names, errors, valid_temp_sources=valid_temp_sources)
    for sname, slist in (parsed.get("subs") or {}).items():
        _validate_steps_safety(slist, f"[SUB:{sname}]", sub_names, errors, valid_temp_sources=valid_temp_sources)

    # 4. Cek bentrok sesi & ketersediaan sesi 5250 PCOMM / IBM ACS (hanya bila workflow memerlukan aksi layar 5250)
    needs_5250 = workflow_requires_5250(parsed)
    ws_prof = str(headers.get("ws_profile") or "").strip()
    emu_pref = str(headers.get("emulator") or "auto").strip().lower()
    if not needs_5250:
        infos.append("Workflow tidak menggunakan aksi layar 5250 — berjalan mandiri tanpa wajib membuka emulator PCOMM / IBM ACS.")
    elif sess_val == "AUTO":
        if not ws_prof:
            errors.append("Session AUTO memerlukan file profil emulator (.ws / .hod) di Settings -> Emulator Profile (ws_profile).")
        elif not os.path.isfile(resolve_local_path(ws_prof)):
            errors.append(f"File profil emulator (.ws / .hod) tidak ditemukan: '{ws_prof}'.")
        else:
            infos.append(f"Session AUTO siap meluncurkan emulator baru dari '{ws_prof}' (auto-detect PCOMM/ACS & huruf sesi).")
    else:
        busy_job = runner_mgr.get_busy_job_for_session(sess_val)
        if busy_job is not None:
            errors.append(f"Sesi 5250 '{sess_val}' sedang dipakai oleh job '{busy_job.name}' ({busy_job.job_id}). Pilih sesi lain (misal B/C/D atau AUTO) atau hentikan job tersebut dahulu.")
        elif auto_launch == "yes":
            if not ws_prof:
                warnings.append("Launch Emulator (.ws / .hod) aktif tetapi ws_profile kosong — pastikan sesi sudah terbuka manual.")
            elif not os.path.isfile(resolve_local_path(ws_prof)):
                errors.append(f"Launch Emulator (.ws / .hod) aktif tetapi file tidak ditemukan: '{ws_prof}'.")
            else:
                infos.append(f"Sesi '{sess_val}' akan otomatis diluncurkan dari '{ws_prof}' bila belum terbuka.")
        elif check_session:
            # Lepas dulu koneksi Live Terminal (terutama EHLLAPI IBM ACS yang eksklusif per sesi) agar pre-flight & run tidak bentrok!
            term_mgr.release_if_session(sess_val)
            ps = run_ps_json(PS_LIST_SESSIONS_SCRIPT)
            if ps.get("status") != "OK":
                errors.append(f"Gagal memeriksa sesi 5250 (PCOMM/ACS): {ps.get('msg') or 'Emulator tidak merespons'}. Buka ulang PCOMM atau IBM ACS lalu coba lagi.")
            else:
                raw_s = ps.get("sessions") or []
                if isinstance(raw_s, dict):
                    raw_s = [raw_s]
                active_map = {}
                for x in raw_s:
                    if isinstance(x, dict):
                        sn = str(x.get("name") or "").strip().upper()
                        if sn:
                            active_map[sn] = str(x.get("backend") or "PCOMM").upper()
                if sess_val not in active_map:
                    hint_msg = f" {ps.get('hint')}" if ps.get("hint") else ""
                    errors.append(f"Sesi 5250 '{sess_val}' tidak terdeteksi aktif di PCOMM maupun IBM ACS! Buka sesi '{sess_val}' atau gunakan mode AUTO + profil .ws/.hod.{hint_msg}")
                else:
                    bk = active_map[sess_val]
                    if emu_pref in ("pcomm", "acs") and bk.lower() != emu_pref:
                        warnings.append(f"Sesi '{sess_val}' terdeteksi pada {bk}, sedangkan header emulator diset '{emu_pref.upper()}'.")
                    infos.append(f"Sesi 5250 '{sess_val}' [{bk}] terdeteksi aktif dan siap.")

    def _dedup(seq):
        seen, out = set(), []
        for item in seq:
            if item and item not in seen:
                seen.add(item)
                out.append(item)
        return out

    errors = _dedup(errors)
    warnings = _dedup(warnings)
    infos = _dedup(infos)
    if not errors:
        if needs_5250:
            infos.append("Semua pemeriksaan keamanan (Excel, sintaks kondisi, monitoring, tabel, dan sesi PC5250) LULUS.")
        else:
            infos.append("Semua pemeriksaan keamanan (Excel, sintaks kondisi, monitoring, dan tabel) LULUS (mode mandiri non-5250).")

    return {
        "status": "OK",
        "ok": len(errors) == 0,
        "excel_locked": excel_locked,
        "errors": errors,
        "warnings": warnings,
        "infos": infos,
    }


# ==============================================================================
# 5. MULTI-JOB RUNNER MANAGER (PARALEL PER SESI + MONITORING + MULTI-BP DEBUG)
# ==============================================================================

class JobInstance:
    PROGRESS_RE = re.compile(r"\[PROGRESS\s+(\d+)/(\d+)\]")
    SKIP_RE = re.compile(r"\[SKIP DONE\s+(\d+)/(\d+)\]")
    TOTAL_RE = re.compile(r"Total baris data ditemukan:\s*(\d+)")
    DONE_RE = re.compile(r"SELESAI:\s*(\d+)\s+Diproses\s+\((\d+)\s+Sukses,\s*(\d+)\s+Gagal,\s*(\d+)\s+Dilewati\)")
    AUDIT_RE = re.compile(r"\[AUDIT PACK\].*->\s*'([^']+)'")
    TRACE_RE = re.compile(r"\[TRACE\].*->\s*'([^']+)'")
    SESSION_BOUND_RE = re.compile(r"\[SESSION_BOUND\].*?:\s*([A-Z])\b")

    def __init__(self, job_id, name, session, mode, scope="main", debug_mode=False):
        os.makedirs(FLAGS_DIR, exist_ok=True)
        self.lock = threading.Lock()
        self.job_id = job_id
        self.name = name
        self.session = str(session or "A").strip().upper()
        self.mode = str(mode or "none").strip().lower()
        self.scope = scope
        self.debug_mode = bool(debug_mode)
        self.proc = None
        self.temp_cfg_path = None
        self.running = True
        self.paused = False
        self.stop_requested = False
        self.exit_code = None
        self.total_rows = 0
        self.current_row = 0
        self.success_count = 0
        self.fail_count = 0
        self.skip_count = 0
        self.logs = []
        self.started_at = time.strftime("%H:%M:%S")
        self.finished_at = ""
        self.start_epoch = time.time()
        self.duration_sec = 0.0
        self.queue_total = 1
        self.queue_index = 1
        self.queue_current_name = name
        self.last_output_path = ""
        self.last_audit_pack = ""
        self.last_trace_file = ""
        self.last_trace_frames = 0
        self.last_summary_text = ""
        self.last_summary_file = ""
        self.last_executed_steps = 0
        self.last_global_step_done = 0
        self.last_global_step_total = 0
        self.last_alert_seq = 0
        self.last_alert_kind = ""
        self.engine_log_files = []
        self._log_offsets = {}
        self._stdout_seen = []
        self._row_in_flight = False
        self._row_had_err = False
        self._stop_tail_event = threading.Event()
        self.stop_flag_path = os.path.join(FLAGS_DIR, f"STOP_{job_id}.txt")
        self.pause_flag_path = os.path.join(FLAGS_DIR, f"PAUSE_{job_id}.txt")
        self.monitor_state_path = os.path.join(FLAGS_DIR, f"MON_{job_id}.json")
        self.debug_state_path = os.path.join(FLAGS_DIR, f"DBG_STATE_{job_id}.json")
        self.debug_cmd_path = os.path.join(FLAGS_DIR, f"DBG_CMD_{job_id}.json")
        self._debug_cmd_seq = 0
        self.last_line24 = ""
        self._session_bound_event = threading.Event()

    def _build_engine_cmd(self, cfg_path, debug_vars_path=None):
        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "--engine", cfg_path]
        else:
            cmd = [sys.executable, "-u", os.path.abspath(__file__), "--engine", cfg_path]
        if debug_vars_path:
            cmd.extend(["--debug-vars", debug_vars_path])
        if self.monitor_state_path:
            cmd.extend(["--monitor-state", self.monitor_state_path])
        if self.debug_mode:
            cmd.extend(["--debug-mode", "--debug-state", self.debug_state_path, "--debug-cmd", self.debug_cmd_path])
        return cmd

    def _ingest_log_line(self, line, source="stdout"):
        line = line.rstrip("\r\n")
        if not line:
            return
        with self.lock:
            if source == "tail":
                if line in self._stdout_seen:
                    self._stdout_seen.remove(line)
                    return
                if line in self.logs[-10:]:
                    return
            else:
                self._stdout_seen.append(line)
                if len(self._stdout_seen) > 200:
                    self._stdout_seen = self._stdout_seen[-200:]
            self.logs.append(line)
            if len(self.logs) > 900:
                self.logs = self.logs[-900:]
            m_tot = self.TOTAL_RE.search(line)
            if m_tot:
                self.total_rows = int(m_tot.group(1))
            m_prog = self.PROGRESS_RE.search(line)
            if m_prog:
                if self._row_in_flight and not self._row_had_err:
                    self.success_count += 1
                self.current_row, self.total_rows = int(m_prog.group(1)), int(m_prog.group(2))
                self._row_in_flight = True
                self._row_had_err = False
            m_skip = self.SKIP_RE.search(line)
            if m_skip:
                if self._row_in_flight and not self._row_had_err:
                    self.success_count += 1
                self._row_in_flight = False
                self._row_had_err = False
                self.current_row, self.total_rows = int(m_skip.group(1)), int(m_skip.group(2))
                self.skip_count += 1
            if "[SNAP ERROR]" in line or "[GAGAL]" in line or "[ERROR]" in line:
                if not self._row_had_err:
                    self.fail_count += 1
                    self._row_had_err = True
            m_done = self.DONE_RE.search(line)
            if m_done:
                self._row_in_flight = False
                self._row_had_err = False
                self.success_count, self.fail_count, self.skip_count = int(m_done.group(2)), int(m_done.group(3)), int(m_done.group(4))
            m_aud = self.AUDIT_RE.search(line)
            if m_aud:
                self.last_audit_pack = to_display_path(resolve_local_path(m_aud.group(1)))
            m_tr = self.TRACE_RE.search(line)
            if m_tr:
                self.last_trace_file = to_display_path(resolve_local_path(m_tr.group(1)))
            m_sb = self.SESSION_BOUND_RE.search(line)
            if m_sb:
                self.session = m_sb.group(1).upper()
                self._session_bound_event.set()
            if "[ASK]" in line or "[POPUP]" in line or "[PAUSE]" in line or "[BREAKPOINT]" in line:
                self.last_alert_seq += 1
                self.last_alert_kind = "attention"
            elif "[FATAL" in line or "[EMERGENCY" in line:
                self.last_alert_seq += 1
                self.last_alert_kind = "error"

    def _read_new_log_file_lines(self):
        for fpath in self.engine_log_files:
            if not fpath or not os.path.exists(fpath):
                continue
            try:
                fsize = os.path.getsize(fpath)
                offset = self._log_offsets.get(fpath, 0)
                if fsize < offset:
                    offset = 0
                if fsize <= offset:
                    continue
                with open(fpath, "rb") as lf:
                    lf.seek(offset)
                    chunk = lf.read(fsize - offset)
                last_nl = chunk.rfind(b"\n")
                if last_nl == -1:
                    continue
                complete = chunk[: last_nl + 1]
                self._log_offsets[fpath] = offset + len(complete)
                for ln in complete.decode("utf-8", errors="replace").splitlines():
                    self._ingest_log_line(ln, source="tail")
            except Exception:
                pass

    def _tail_log_thread(self):
        while not self._stop_tail_event.is_set():
            self._read_new_log_file_lines()
            time.sleep(0.2)
        self._read_new_log_file_lines()

    def _cleanup_flags(self):
        for fp in (self.stop_flag_path, self.pause_flag_path, self.debug_cmd_path):
            if fp and os.path.exists(fp):
                try:
                    os.remove(fp)
                except Exception:
                    pass

    def run_sequence(self, jobs, stop_on_error=True, record_history=True, debug_vars_path=None):
        try:
            self.queue_total = len(jobs)
            for idx, job in enumerate(jobs, start=1):
                if self.stop_requested:
                    break
                cfg_text = job.get("config_text", "")
                if not cfg_text and job.get("config_path"):
                    full = resolve_local_path(job["config_path"])
                    if not os.path.isfile(full):
                        self._ingest_log_line(f"[FATAL] Config tidak ditemukan: {job['config_path']}")
                        self.exit_code = 1
                        break
                    with open(full, "r", encoding="utf-8", errors="replace") as f:
                        cfg_text = f.read()

                overrides = dict(job.get("overrides") or {})
                run_name = job.get("name") or os.path.splitext(os.path.basename(job.get("config_path", "RPA_Run")))[0]
                overrides.setdefault("run_name", run_name)
                # Isolasi flag PAUSE/STOP per-job agar Multi-Job tidak saling ganggu
                overrides["emergency_flag_file"] = self.stop_flag_path
                overrides["pause_flag_file"] = self.pause_flag_path

                final_cfg = sanitize_empty_max_loop(apply_header_overrides(cfg_text, overrides))
                parsed_h = parse_config(final_cfg).get("headers") or {}

                log_dir_val = parsed_h.get("log_dir") or os.path.join("logs", "activity")
                out_path_val = parsed_h.get("output_path") or ""
                sess_val = str(parsed_h.get("session") or self.session or "A").strip().upper()
                mode_val = str(parsed_h.get("mode") or "none").strip().lower()

                self._cleanup_flags()
                for sf in (self.monitor_state_path, self.debug_state_path):
                    if sf and os.path.exists(sf):
                        try:
                            os.remove(sf)
                        except Exception:
                            pass

                log_dir_abs = resolve_local_path(log_dir_val)
                log_files = [
                    os.path.join(log_dir_abs, f"log_{time.strftime('%Y%m%d')}.txt"),
                    os.path.join(log_dir_abs, "log.txt"),
                ]
                os.makedirs(LOGS_DIR, exist_ok=True)
                fd, tmp_path = tempfile.mkstemp(prefix=f"rpa_{self.job_id}_", suffix=".txt", dir=LOGS_DIR)
                with os.fdopen(fd, "w", encoding="utf-8") as tf:
                    tf.write(final_cfg)

                cmd_args = self._build_engine_cmd(tmp_path, debug_vars_path=debug_vars_path)
                job_start = time.time()

                with self.lock:
                    self.session = sess_val
                    self.mode = mode_val
                    self.paused = False
                    self.temp_cfg_path = tmp_path
                    self.engine_log_files = log_files
                    self._log_offsets = {fp: (os.path.getsize(fp) if os.path.exists(fp) else 0) for fp in log_files}
                    self._stdout_seen = []
                    self._row_in_flight = False
                    self._row_had_err = False
                    self._stop_tail_event.clear()
                    self.queue_index = idx
                    self.queue_current_name = run_name
                    self.total_rows = 0
                    self.current_row = 0
                    self.success_count = 0
                    self.fail_count = 0
                    self.skip_count = 0
                    self.started_at = time.strftime("%H:%M:%S")
                    self.start_epoch = job_start
                    self.last_output_path = out_path_val
                    self.last_audit_pack = ""
                    self.last_trace_file = ""
                    self.last_trace_frames = 0
                    q_lbl = f" [Antrean {idx}/{len(jobs)}]" if len(jobs) > 1 else ""
                    dbg_lbl = " [DEBUG MULTI-BP]" if self.debug_mode else ""
                    self.logs.append(f"[{self.started_at}] [STUDIO]{q_lbl}{dbg_lbl} Menjalankan '{run_name}' (Mode: {mode_val.upper()}, Sesi: {sess_val})")

                env = os.environ.copy()
                env["PYTHONUNBUFFERED"] = "1"
                env["PYTHONIOENCODING"] = "utf-8"
                env["PYTHONUTF8"] = "1"
                proc = subprocess.Popen(
                    cmd_args, cwd=BASE_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, encoding="utf-8", errors="replace", env=env, bufsize=1, creationflags=NO_WINDOW_FLAG,
                )
                with self.lock:
                    self.proc = proc

                tail_t = threading.Thread(target=self._tail_log_thread, daemon=True)
                tail_t.start()
                for raw_ln in proc.stdout:
                    self._ingest_log_line(raw_ln)
                code = proc.wait()
                self._stop_tail_event.set()
                tail_t.join(timeout=1.0)
                self._read_new_log_file_lines()

                dur_sec = round(time.time() - job_start, 1)
                mon_end = self._read_json_safe(self.monitor_state_path) or {}
                with self.lock:
                    self.exit_code = code
                    self.duration_sec = dur_sec
                    if mon_end.get("summary_text"):
                        self.last_summary_text = str(mon_end.get("summary_text") or "")
                    if mon_end.get("summary_file"):
                        self.last_summary_file = str(mon_end.get("summary_file") or "")
                    if mon_end.get("trace_file"):
                        self.last_trace_file = str(mon_end.get("trace_file") or "")
                    if mon_end.get("trace_frames"):
                        self.last_trace_frames = int(mon_end.get("trace_frames") or 0)
                    self.last_executed_steps = int(mon_end.get("executed_steps") or self.last_executed_steps or 0)
                    self.last_global_step_done = int(mon_end.get("global_step_done") or self.last_global_step_done or 0)
                    self.last_global_step_total = int(mon_end.get("global_step_total") or self.last_global_step_total or 0)
                    self.logs.append(f"[{time.strftime('%H:%M:%S')}] [STUDIO] '{run_name}' selesai ({dur_sec}s, exit: {code}).")
                    if record_history:
                        append_run_history({
                            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "name": run_name,
                            "session": sess_val,
                            "mode": mode_val,
                            "processed": self.success_count + self.fail_count,
                            "success": self.success_count,
                            "failed": self.fail_count,
                            "skipped": self.skip_count,
                            "executed_steps": self.last_executed_steps,
                            "total_steps": self.last_global_step_total,
                            "duration_sec": dur_sec,
                            "exit_code": code,
                            "output_path": self.last_output_path,
                            "audit_pack": self.last_audit_pack,
                            "trace_file": self.last_trace_file,
                            "summary_file": self.last_summary_file,
                        })
                    if os.path.exists(tmp_path):
                        try:
                            os.remove(tmp_path)
                        except Exception:
                            pass
                    self.temp_cfg_path = None
                    self.proc = None

                if stop_on_error and code != 0 and idx < len(jobs):
                    self._ingest_log_line("[STUDIO] Antrean dihentikan karena job sebelumnya exit != 0.")
                    break
        finally:
            self._session_bound_event.set()
            with self.lock:
                self.running = False
                self.paused = False
                self.finished_at = time.strftime("%H:%M:%S")
                self.duration_sec = round(time.time() - self.start_epoch, 1)
                self._cleanup_flags()
                self.last_alert_seq += 1
                self.last_alert_kind = "done"

    def set_pause(self, pause_state):
        with self.lock:
            if not self.running or (self.proc is not None and self.proc.poll() is not None):
                self.paused = False
                return {"status": "ERROR", "msg": "Job tidak sedang berjalan."}
            try:
                os.makedirs(os.path.dirname(self.pause_flag_path) or ".", exist_ok=True)
                if pause_state:
                    with open(self.pause_flag_path, "w", encoding="utf-8") as f:
                        f.write("PAUSE")
                    self.paused = True
                    self.logs.append(f"[{time.strftime('%H:%M:%S')}] [STUDIO] PAUSE diminta untuk '{self.name}'...")
                else:
                    if os.path.exists(self.pause_flag_path):
                        os.remove(self.pause_flag_path)
                    self.paused = False
                    self.logs.append(f"[{time.strftime('%H:%M:%S')}] [STUDIO] RESUME dikirim untuk '{self.name}'.")
                return {"status": "OK", "paused": self.paused, "job_id": self.job_id}
            except Exception as e:
                return {"status": "ERROR", "msg": str(e)}

    def stop(self):
        with self.lock:
            self.stop_requested = True
            if not self.running or not self.proc:
                return {"status": "OK"}
            if os.path.exists(self.pause_flag_path):
                try:
                    os.remove(self.pause_flag_path)
                except Exception:
                    pass
            try:
                os.makedirs(os.path.dirname(self.stop_flag_path) or ".", exist_ok=True)
                with open(self.stop_flag_path, "w", encoding="utf-8") as f:
                    f.write("STOP")
            except Exception:
                pass
            if self.debug_mode:
                self._write_debug_cmd_unlocked("stop")
            self.paused = False
            self.logs.append(f"[{time.strftime('%H:%M:%S')}] [STUDIO] Sinyal STOP DARURAT dikirim untuk '{self.name}'...")
            proc_ref = self.proc

        def _kill():
            time.sleep(1.5)
            if proc_ref.poll() is None:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc_ref.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW_FLAG)

        threading.Thread(target=_kill, daemon=True).start()
        return {"status": "OK", "job_id": self.job_id}

    def _write_debug_cmd_unlocked(self, action):
        self._debug_cmd_seq += 1
        os.makedirs(os.path.dirname(self.debug_cmd_path) or ".", exist_ok=True)
        tmp = self.debug_cmd_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"action": str(action).lower(), "seq": self._debug_cmd_seq}, f)
        os.replace(tmp, self.debug_cmd_path)

    def send_debug_action(self, action):
        with self.lock:
            if not self.running or not self.debug_mode:
                return {"status": "ERROR", "msg": "Tidak ada sesi Debug aktif."}
            self._write_debug_cmd_unlocked(action)
            return {"status": "OK", "action": action, "job_id": self.job_id}

    def _read_json_safe(self, path):
        if not path or not os.path.isfile(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def snapshot(self, include_logs=True, log_tail=250):
        mon = self._read_json_safe(self.monitor_state_path) or {}
        dbg = self._read_json_safe(self.debug_state_path) if self.debug_mode else None
        with self.lock:
            elapsed = max(0.0, time.time() - self.start_epoch) if self.running else self.duration_sec
            done_n = self.current_row
            speed_rpm = round((done_n / elapsed) * 60.0, 1) if (self.running and elapsed > 3 and done_n > 0) else 0.0
            eta_sec = int(((self.total_rows - done_n) / (done_n / elapsed))) if (speed_rpm > 0 and self.total_rows > done_n) else 0
            next_ep = float(mon.get("next_check_epoch") or 0)
            mon_countdown = max(0, int(round(next_ep - time.time()))) if (mon.get("active") and next_ep > 0) else 0
            if mon.get("active"):
                mon = dict(mon)
                mon["countdown_sec"] = mon_countdown

            status_badge = "DONE"
            if self.running:
                if dbg and dbg.get("paused"):
                    status_badge = "DEBUG_BP"
                elif self.paused:
                    status_badge = "PAUSED"
                elif mon.get("active"):
                    status_badge = "MONITORING"
                else:
                    status_badge = "RUNNING"
            elif self.exit_code not in (None, 0):
                status_badge = "ERROR"

            g_done = int(mon.get("global_step_done") if "global_step_done" in mon else self.last_global_step_done)
            g_tot = int(mon.get("global_step_total") if "global_step_total" in mon else self.last_global_step_total)
            g_exec = int(mon.get("executed_steps") if "executed_steps" in mon else self.last_executed_steps)
            if "global_step_pct" in mon:
                g_pct = int(mon.get("global_step_pct") or 0)
            else:
                g_pct = min(100, int(round((g_done / g_tot) * 100))) if g_tot > 0 else (100 if g_exec > 0 else 0)
            sum_txt = str(mon.get("summary_text") or self.last_summary_text or "")
            sum_file = str(mon.get("summary_file") or self.last_summary_file or "")
            tr_file = str(mon.get("trace_file") or self.last_trace_file or "")
            tr_frames = int(mon.get("trace_frames") if "trace_frames" in mon else self.last_trace_frames)

            data = {
                "job_id": self.job_id,
                "name": self.name,
                "session": self.session,
                "mode": self.mode,
                "scope": self.scope,
                "status_badge": status_badge,
                "running": self.running,
                "paused": self.paused,
                "debug_mode": self.debug_mode,
                "debug_state": dbg or {"paused": False, "done": not self.running, "path": ""},
                "monitor_state": mon if mon else {"active": False},
                "step_section": str(mon.get("step_section") or ""),
                "step_index": int(mon.get("step_index") or 0),
                "step_total": int(mon.get("step_total") or 0),
                "step_label": str(mon.get("step_label") or ""),
                "global_step_done": g_done,
                "global_step_total": g_tot,
                "global_step_pct": g_pct,
                "executed_steps": g_exec,
                "summary_text": sum_txt,
                "summary_file": sum_file,
                "last_trace_file": tr_file,
                "last_trace_frames": tr_frames,
                "exit_code": self.exit_code,
                "total_rows": self.total_rows,
                "current_row": self.current_row,
                "success_count": self.success_count,
                "fail_count": self.fail_count,
                "skip_count": self.skip_count,
                "started_at": self.started_at,
                "finished_at": self.finished_at,
                "elapsed_sec": round(elapsed, 1),
                "speed_rpm": speed_rpm,
                "eta_sec": eta_sec,
                "queue_total": self.queue_total,
                "queue_index": self.queue_index,
                "queue_name": self.queue_current_name,
                "last_output_path": self.last_output_path,
                "last_audit_pack": self.last_audit_pack,
                "alert_seq": self.last_alert_seq,
                "alert_kind": self.last_alert_kind,
                "last_log": self.logs[-1] if self.logs else "",
            }
            if include_logs:
                data["logs"] = self.logs[-log_tail:]
            return data


class MultiJobManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.launch_lock = threading.Lock()
        self.jobs = {}
        self.job_order = []
        self._seq = 0
        self.primary_job_id = None
        self.active_debug_job_id = None

    @property
    def running(self):
        with self.lock:
            return any(j.running for j in self.jobs.values())

    def get_busy_job_for_session(self, session_name):
        s = str(session_name or "A").strip().upper()
        if s in ("AUTO", "NONE"):
            return None
        with self.lock:
            for j in self.jobs.values():
                if j.running and j.session == s:
                    return j
        return None

    def is_session_busy(self, session_name):
        return self.get_busy_job_for_session(session_name) is not None

    def _infer_job_meta(self, first_job):
        ov = first_job.get("overrides") or {}
        sess = str(ov.get("session") or "").strip().upper()
        mode = str(ov.get("mode") or "").strip().lower()
        name = first_job.get("name") or os.path.splitext(os.path.basename(first_job.get("config_path", "RPA_Job")))[0]
        ct = first_job.get("config_text", "")
        if not ct and first_job.get("config_path"):
            fp = resolve_local_path(first_job["config_path"])
            if os.path.isfile(fp):
                with open(fp, "r", encoding="utf-8", errors="replace") as f:
                    ct = f.read()
        if ct:
            eff_ct = apply_header_overrides(ct, ov) if ov else ct
            parsed_cfg = parse_config(eff_ct)
            h = parsed_cfg.get("headers") or {}
            mode = mode or str(h.get("mode") or "none").strip().lower()
            if not workflow_requires_5250(parsed_cfg):
                sess = "NONE"
            else:
                sess = sess or str(h.get("session") or "A").strip().upper()
        return name, (sess or "A"), (mode or "none")

    def start_jobs(self, jobs, stop_on_error=True, record_history=True, scope="main", debug_vars_path=None, debug_mode=False):
        if not jobs:
            return {"status": "ERROR", "msg": "Daftar eksekusi kosong."}
        name, sess, mode = self._infer_job_meta(jobs[0])
        if len(jobs) > 1:
            name = f"{name} (+{len(jobs) - 1} config)"

        with self.lock:
            if sess not in ("AUTO", "NONE"):
                for existing in self.jobs.values():
                    if existing.running and existing.session == sess:
                        return {
                            "status": "ERROR",
                            "msg": f"Sesi PC5250 '{sess}' sedang digunakan oleh job '{existing.name}'. Pilih sesi lain (B/C/D atau AUTO) untuk jalan paralel.",
                        }
            self._seq += 1
            job_id = f"job_{self._seq}_{time.strftime('%H%M%S')}"
            ji = JobInstance(job_id, name, sess, mode, scope=scope, debug_mode=debug_mode)
            self.jobs[job_id] = ji
            self.job_order.insert(0, job_id)
            if len(self.job_order) > 40:
                for old_id in list(self.job_order[40:]):
                    if old_id in self.jobs and not self.jobs[old_id].running:
                        del self.jobs[old_id]
                        self.job_order.remove(old_id)
            if scope == "debug":
                self.active_debug_job_id = job_id
            else:
                self.primary_job_id = job_id

        if sess not in ("AUTO", "NONE"):
            term_mgr.release_if_session(sess)
        threading.Thread(
            target=ji.run_sequence,
            args=(jobs, stop_on_error, record_history, debug_vars_path),
            daemon=True,
        ).start()
        return {"status": "OK", "job_id": job_id, "session": sess, "name": name}

    def start_parallel_jobs(self, jobs, scope="parallel"):
        if not jobs:
            return {"status": "ERROR", "msg": "Daftar job paralel kosong."}
        seen_sessions = {}
        auto_jobs = []
        fixed_jobs = []
        for _idx, jb in enumerate(jobs, start=1):
            nm, sess, _ = self._infer_job_meta(jb)
            if sess == "AUTO":
                auto_jobs.append(jb)
                continue
            if sess == "NONE":
                fixed_jobs.append(jb)
                continue
            if sess in seen_sessions:
                return {
                    "status": "ERROR",
                    "msg": f"Bentrok sesi paralel: '{seen_sessions[sess]}' dan '{nm}' sama-sama memakai Sesi {sess}. Gunakan sesi berbeda (misal A & B / AUTO) atau mode Sequential.",
                }
            if self.is_session_busy(sess):
                busy = self.get_busy_job_for_session(sess)
                return {"status": "ERROR", "msg": f"Sesi {sess} sedang dipakai oleh '{busy.name}'."}
            seen_sessions[sess] = nm
            fixed_jobs.append(jb)

        started = []
        for jb in fixed_jobs:
            r = self.start_jobs([jb], stop_on_error=True, record_history=True, scope=scope)
            if r.get("status") == "OK":
                started.append(r["job_id"])
            else:
                return r

        if auto_jobs:
            # Stagger peluncuran job AUTO melalui Server-Side Launch Lock agar Snapshot Diff tidak saling berebut sesi baru
            def _stagger_auto_launcher(pending_auto):
                with self.launch_lock:
                    for jb in pending_auto:
                        r = self.start_jobs([jb], stop_on_error=True, record_history=True, scope=scope)
                        if r.get("status") == "OK":
                            ji = self._resolve_job(r.get("job_id"))
                            if ji is not None:
                                ji._session_bound_event.wait(timeout=25.0)
                                time.sleep(1.0)
            if len(auto_jobs) == 1:
                r = self.start_jobs([auto_jobs[0]], stop_on_error=True, record_history=True, scope=scope)
                if r.get("status") == "OK":
                    started.append(r["job_id"])
                else:
                    return r
            else:
                threading.Thread(target=_stagger_auto_launcher, args=(list(auto_jobs),), daemon=True).start()
                started.extend([f"auto_pending_{i}" for i in range(1, len(auto_jobs) + 1)])

        return {"status": "OK", "job_ids": started, "count": len(started)}

    def _resolve_job(self, job_id=None, prefer_debug=False):
        with self.lock:
            if job_id and job_id in self.jobs:
                return self.jobs[job_id]
            if prefer_debug and self.active_debug_job_id in self.jobs:
                return self.jobs[self.active_debug_job_id]
            if self.primary_job_id in self.jobs:
                return self.jobs[self.primary_job_id]
            for jid in self.job_order:
                if jid in self.jobs:
                    return self.jobs[jid]
            return None

    def set_pause(self, pause_state, job_id=None):
        j = self._resolve_job(job_id)
        if not j:
            return {"status": "ERROR", "msg": "Tidak ada job RPA yang sedang berjalan."}
        return j.set_pause(pause_state)

    def stop(self, job_id=None, stop_all=False):
        if stop_all:
            with self.lock:
                active = [j for j in self.jobs.values() if j.running]
            for j in active:
                j.stop()
            return {"status": "OK", "stopped": len(active)}
        j = self._resolve_job(job_id)
        if not j:
            return {"status": "OK"}
        return j.stop()

    def send_debug_action(self, action, job_id=None):
        j = self._resolve_job(job_id, prefer_debug=True)
        if not j:
            return {"status": "ERROR", "msg": "Tidak ada sesi Debug aktif."}
        return j.send_debug_action(action)

    def clear_finished(self):
        with self.lock:
            removed = 0
            for jid in list(self.job_order):
                if jid in self.jobs and not self.jobs[jid].running:
                    del self.jobs[jid]
                    self.job_order.remove(jid)
                    removed += 1
            return {"status": "OK", "removed": removed}

    def status(self, job_id=None):
        j = self._resolve_job(job_id)
        with self.lock:
            all_snaps = [self.jobs[jid].snapshot(include_logs=False) for jid in self.job_order if jid in self.jobs]
            dbg_j = self.jobs.get(self.active_debug_job_id)
        dbg_snap = dbg_j.snapshot(include_logs=True, log_tail=120) if dbg_j else None
        active_cnt = sum(1 for x in all_snaps if x["running"])
        mon_cnt = sum(1 for x in all_snaps if x["running"] and x["monitor_state"].get("active"))
        busy_map = {}
        for x in all_snaps:
            if x["running"] and x.get("session") and x["session"] != "AUTO":
                busy_map[x["session"]] = {"job_id": x["job_id"], "name": x["name"]}

        if not j:
            return {
                "running": False, "paused": False, "exit_code": None, "scope": "main",
                "total_rows": 0, "current_row": 0, "success_count": 0, "fail_count": 0, "skip_count": 0,
                "step_section": "", "step_index": 0, "step_total": 0, "step_label": "",
                "global_step_done": 0, "global_step_total": 0, "global_step_pct": 0, "executed_steps": 0,
                "summary_text": "", "summary_file": "",
                "last_trace_file": "", "last_trace_frames": 0,
                "started_at": "", "speed_rpm": 0.0, "eta_sec": 0, "queue_total": 0, "queue_index": 0,
                "queue_name": "", "last_output_path": "", "last_audit_pack": "", "alert_seq": 0,
                "alert_kind": "", "logs": [], "active_count": active_cnt, "monitor_count": mon_cnt,
                "busy_sessions_map": busy_map, "jobs": all_snaps, "debug_job": dbg_snap,
            }
        snap = j.snapshot(include_logs=True, log_tail=400)
        snap["active_count"] = active_cnt
        snap["monitor_count"] = mon_cnt
        snap["busy_sessions_map"] = busy_map
        snap["jobs"] = all_snaps
        snap["debug_job"] = dbg_snap
        return snap

    def get_job_logs(self, job_id):
        j = self._resolve_job(job_id)
        if not j:
            return {"status": "ERROR", "msg": "Job tidak ditemukan.", "logs": []}
        snap = j.snapshot(include_logs=True, log_tail=400)
        snap["status"] = "OK"
        return snap


# ==============================================================================
# 6. MULTI-SCHEDULER MANAGER (PERSISTEN DI logs/schedules.json)
# ==============================================================================

class SchedulerManager:
    def __init__(self, job_mgr):
        self.job_mgr = job_mgr
        self.lock = threading.Lock()
        self.schedules = []
        self._alive = True
        self._load()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _load(self):
        if not os.path.isfile(SCHEDULES_FILE):
            self.schedules = []
            return
        try:
            with open(SCHEDULES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.schedules = data if isinstance(data, list) else []
        except Exception:
            self.schedules = []

    def _save(self):
        os.makedirs(os.path.dirname(SCHEDULES_FILE), exist_ok=True)
        with open(SCHEDULES_FILE, "w", encoding="utf-8") as f:
            json.dump(self.schedules, f, indent=2, ensure_ascii=False)

    def _compute_next_run(self, sch, now=None):
        if not sch.get("enabled"):
            return "Nonaktif"
        now = now or datetime.datetime.now()
        stype = str(sch.get("schedule_type") or "daily").lower()
        if stype == "interval":
            mins = max(1, int(sch.get("interval_min") or 30))
            last_ep = float(sch.get("last_run_epoch") or 0)
            if last_ep <= 0:
                nxt = now + datetime.timedelta(minutes=mins)
            else:
                nxt = datetime.datetime.fromtimestamp(last_ep + mins * 60)
                if nxt < now:
                    nxt = now + datetime.timedelta(seconds=5)
            return nxt.strftime("%Y-%m-%d %H:%M")
        if stype == "once":
            raw = str(sch.get("once_dt") or "").strip().replace("T", " ")
            return raw or "-"
        hm = str(sch.get("time_hm") or "08:00").strip()
        try:
            hh, mm = [int(x) for x in hm.split(":", 1)]
        except Exception:
            return "-"
        cand = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if cand <= now:
            cand += datetime.timedelta(days=1)
        if stype == "weekdays":
            while cand.weekday() >= 5:
                cand += datetime.timedelta(days=1)
        return cand.strftime("%Y-%m-%d %H:%M")

    def list_items(self):
        with self.lock:
            now = datetime.datetime.now()
            out = []
            for s in self.schedules:
                item = dict(s)
                item["next_run"] = self._compute_next_run(item, now)
                out.append(item)
            return out

    def save_schedule(self, payload):
        name = str(payload.get("name") or "").strip()
        entries = payload.get("entries") or []
        clean_entries = []
        for e in entries:
            cp = str(e.get("config_path") or "").strip()
            if cp:
                clean_entries.append({
                    "config_path": cp,
                    "session": str(e.get("session") or payload.get("session") or "A").strip().upper(),
                })
        if not name:
            return {"status": "ERROR", "msg": "Nama jadwal wajib diisi."}
        if not clean_entries:
            return {"status": "ERROR", "msg": "Pilih minimal 1 file config untuk jadwal ini."}

        stype = str(payload.get("schedule_type") or "daily").lower()
        exec_mode = str(payload.get("exec_mode") or "sequential").lower()
        sch_id = str(payload.get("id") or "").strip() or f"sch_{int(time.time() * 1000)}"

        with self.lock:
            existing = next((x for x in self.schedules if x.get("id") == sch_id), None)
            obj = {
                "id": sch_id,
                "name": name,
                "enabled": bool(payload.get("enabled", True)),
                "schedule_type": stype,
                "time_hm": str(payload.get("time_hm") or "08:00").strip(),
                "once_dt": str(payload.get("once_dt") or "").strip().replace("T", " "),
                "interval_min": max(1, int(payload.get("interval_min") or 30)),
                "exec_mode": exec_mode,
                "entries": clean_entries,
                "last_run": existing.get("last_run", "") if existing else "",
                "last_run_epoch": existing.get("last_run_epoch", 0) if existing else 0,
                "last_status": existing.get("last_status", "Belum pernah jalan") if existing else "Belum pernah jalan",
                "last_trigger_key": existing.get("last_trigger_key", "") if existing else "",
            }
            if existing:
                self.schedules[self.schedules.index(existing)] = obj
            else:
                self.schedules.insert(0, obj)
            self._save()
            obj["next_run"] = self._compute_next_run(obj)
            return {"status": "OK", "item": obj}

    def toggle_schedule(self, sch_id, enabled):
        with self.lock:
            for s in self.schedules:
                if s.get("id") == sch_id:
                    s["enabled"] = bool(enabled)
                    self._save()
                    return {"status": "OK", "enabled": s["enabled"]}
        return {"status": "ERROR", "msg": "Jadwal tidak ditemukan."}

    def delete_schedule(self, sch_id):
        with self.lock:
            before = len(self.schedules)
            self.schedules = [s for s in self.schedules if s.get("id") != sch_id]
            if len(self.schedules) < before:
                self._save()
                return {"status": "OK"}
        return {"status": "ERROR", "msg": "Jadwal tidak ditemukan."}

    def trigger_schedule(self, sch_id, manual=False):
        with self.lock:
            sch = next((s for s in self.schedules if s.get("id") == sch_id), None)
            if not sch:
                return {"status": "ERROR", "msg": "Jadwal tidak ditemukan."}
            entries = list(sch.get("entries") or [])
            exec_mode = str(sch.get("exec_mode") or "sequential").lower()
            sch_name = sch.get("name", "Schedule")

        jobs = []
        for ent in entries:
            cp = ent.get("config_path", "")
            fp = resolve_local_path(cp)
            if not os.path.isfile(fp):
                status_msg = f"Gagal: file tidak ditemukan ({cp})"
                self._mark_run(sch_id, status_msg)
                return {"status": "ERROR", "msg": status_msg}
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                ct = f.read()
            ov = {"session": ent.get("session", "A")}
            gate = run_full_preflight_gate(ct, ov, check_session=True)
            if not gate["ok"]:
                status_msg = f"Dilewati Safety Gate: {gate['errors'][0]}"
                self._mark_run(sch_id, status_msg)
                return {"status": "ERROR", "msg": status_msg, "errors": gate["errors"], "excel_locked": gate.get("excel_locked", False)}
            jobs.append({
                "name": f"[SCH] {os.path.splitext(os.path.basename(cp))[0]}",
                "config_path": cp,
                "config_text": ct,
                "overrides": ov,
            })

        if exec_mode == "parallel" and len(jobs) > 1:
            res = self.job_mgr.start_parallel_jobs(jobs, scope="schedule")
        else:
            res = self.job_mgr.start_jobs(jobs, stop_on_error=True, record_history=True, scope="schedule")

        if res.get("status") == "OK":
            self._mark_run(sch_id, f"Berjalan ({len(jobs)} config, {'Manual' if manual else 'Otomatis'})")
        else:
            self._mark_run(sch_id, f"Gagal: {res.get('msg', '')}")
        return res

    def _mark_run(self, sch_id, status_msg):
        with self.lock:
            for s in self.schedules:
                if s.get("id") == sch_id:
                    s["last_run"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    s["last_run_epoch"] = time.time()
                    s["last_status"] = status_msg
                    self._save()
                    break

    def _loop(self):
        while self._alive:
            try:
                now = datetime.datetime.now()
                cur_hm = now.strftime("%H:%M")
                cur_day = now.strftime("%Y-%m-%d")
                cur_dt_hm = now.strftime("%Y-%m-%d %H:%M")
                due_ids = []
                with self.lock:
                    for s in self.schedules:
                        if not s.get("enabled"):
                            continue
                        stype = str(s.get("schedule_type") or "daily").lower()
                        if stype == "daily":
                            tkey = f"{cur_day}_{cur_hm}"
                            if s.get("time_hm") == cur_hm and s.get("last_trigger_key") != tkey:
                                s["last_trigger_key"] = tkey
                                due_ids.append(s["id"])
                        elif stype == "weekdays":
                            tkey = f"{cur_day}_{cur_hm}"
                            if now.weekday() < 5 and s.get("time_hm") == cur_hm and s.get("last_trigger_key") != tkey:
                                s["last_trigger_key"] = tkey
                                due_ids.append(s["id"])
                        elif stype == "once":
                            target_dt = str(s.get("once_dt") or "").strip().replace("T", " ")[:16]
                            if target_dt and cur_dt_hm >= target_dt and s.get("last_trigger_key") != target_dt:
                                s["last_trigger_key"] = target_dt
                                s["enabled"] = False
                                due_ids.append(s["id"])
                        elif stype == "interval":
                            mins = max(1, int(s.get("interval_min") or 30))
                            last_ep = float(s.get("last_run_epoch") or 0)
                            if last_ep <= 0:
                                s["last_run_epoch"] = time.time()
                            elif (time.time() - last_ep) >= (mins * 60):
                                s["last_run_epoch"] = time.time()
                                due_ids.append(s["id"])
                    if due_ids:
                        self._save()

                for sid in due_ids:
                    threading.Thread(target=self.trigger_schedule, args=(sid, False), daemon=True).start()
            except Exception:
                pass
            time.sleep(2.0)

    def close(self):
        self._alive = False


HOST_WAIT_KEYS = {
    "ENTER", "PAGEUP", "PAGEDOWN", "RESET",
    *{f"F{i}" for i in range(1, 25)},
}


def _extract_subfile_row_anchor(lines, fields, fr, fc, flen):
    """Mengekstrak teks kunci (anchor) di baris subfile yang sama tanpa menyertakan isi kotak input."""
    if not lines or fr < 1 or fr > len(lines):
        return "", "left", 1
    raw_line = str(lines[fr - 1] or "")
    chars = list(raw_line)
    row_fields = sorted(
        [f for f in (fields or []) if int(f.get("row", 0)) == fr],
        key=lambda x: int(x.get("col", 1)),
    )
    # Masking seluruh span kotak input di baris yang sama agar anchor hanya dari teks display (protected)
    for f in row_fields:
        c0 = max(0, int(f.get("col", 1)) - 1)
        c1 = min(len(chars), c0 + max(1, int(f.get("len", 1))))
        for i in range(c0, c1):
            chars[i] = " "
    masked = "".join(chars)

    f_end = fc + max(1, flen) - 1
    right_part = masked[f_end:] if f_end < len(masked) else ""
    # Untuk sisi kiri (teks tepat SEBELUM field), batasi setelah akhir field input sebelumnya
    # agar seluruh karakter label sebelum field ikut tertangkap utuh (termasuk ':', '.', '-', '=', dll.)
    prev_right = 0
    for f in row_fields:
        pe = int(f.get("col", 1)) + max(1, int(f.get("len", 1))) - 1
        if pe < fc and pe > prev_right:
            prev_right = pe
    left_part_raw = raw_line[prev_right : max(0, fc - 1)]

    def _clean_segments(segment_str):
        segs = []
        for m in re.finditer(r"[^\s]+(?:\s[^\s]+)*", segment_str):
            tok = re.sub(r"\s+", " ", m.group(0)).strip()
            if tok and re.search(r"[A-Za-z0-9]", tok):
                segs.append((m.start(), m.end(), tok))
        return segs

    right_segs = _clean_segments(right_part)

    def _count_rows_matching(cand_txt):
        if not cand_txt:
            return 0
        cnt = 0
        for ln in (lines or []):
            if find_flex_matches_in_line(str(ln or ""), cand_txt):
                cnt += 1
        return cnt

    def _pick_right_anchor(segs):
        if not segs:
            return "", 0, 0
        first = segs[0]
        if len(segs) >= 2 and len(first[2]) <= 3 and (segs[1][0] - first[1]) <= 6:
            comb = right_part[first[0] : segs[1][1]].strip()
            end_pos = segs[1][1]
            idx_next = 2
        else:
            comb = right_part[first[0] : first[1]].strip()
            end_pos = first[1]
            idx_next = 1
        # Jika segmen pertama duplikat di beberapa baris layar, perluas sampai unik pada baris ini
        while _count_rows_matching(comb) > 1 and idx_next < len(segs):
            next_end = segs[idx_next][1]
            expanded = right_part[first[0] : next_end].strip()
            if len(expanded) > 78:
                break
            comb = expanded
            end_pos = next_end
            idx_next += 1
        return comb[:78].strip(), first[0], end_pos

    # Untuk sisi kiri (teks sebelum field): ambil SELURUH karakter hingga karakter non-spasi terakhir sebelum field
    l_full = left_part_raw.strip()
    l_text = l_full if (l_full and re.search(r"[A-Za-z0-9]", l_full)) else ""
    l_s = prev_right + left_part_raw.find(l_text) if l_text else 0
    l_e = (l_s + len(l_text)) if l_text else 0

    # Tentukan sisi anchor terbaik: umumnya kolom Opt subfile berada di kiri teks (dir="left")
    r_text, r_s, _ = _pick_right_anchor(right_segs)

    if r_text and (fc <= 20 or not l_text):
        anchor_text = r_text
        anchor_dir = "left"
        anchor_col_1 = f_end + r_s + 1
        # Slot urutan dari anchor ke kiri (terdekat ke anchor = slot 1)
        left_fields = [f for f in row_fields if int(f.get("col", 1)) < anchor_col_1]
        left_fields.sort(key=lambda x: int(x.get("col", 1)), reverse=True)
        slot = 1
        for idx, f in enumerate(left_fields, 1):
            if int(f.get("col", 1)) == fc:
                slot = idx
                break
        return anchor_text, anchor_dir, slot

    if l_text:
        anchor_text = l_text
        anchor_dir = "right"
        anchor_end_col_1 = l_e
        right_fields = [f for f in row_fields if int(f.get("col", 1)) > anchor_end_col_1]
        right_fields.sort(key=lambda x: int(x.get("col", 1)))
        slot = 1
        for idx, f in enumerate(right_fields, 1):
            if int(f.get("col", 1)) == fc:
                slot = idx
                break
        return anchor_text, anchor_dir, slot

    return "", "left", 1


def detect_subfile_field_context(lines, fields, hit_field, force_fill_row=False):
    """Mendeteksi apakah field aktif merupakan baris Subfile (pola kolom berulang >= 3 baris atau force_fill_row)."""
    if not hit_field:
        return None
    fr = int(hit_field.get("row", 1))
    fc = int(hit_field.get("col", 1))
    flen = max(1, int(hit_field.get("len", 1)))
    ft = str(hit_field.get("type", "ALPHA")).upper()
    is_pass = bool(hit_field.get("hidden")) or ft == "PASS"
    if is_pass:
        return None

    total_rows = len(lines or []) or 24
    # Cari semua field peer pada kolom & panjang serupa di area konten (hindari baris judul 1-2 & pesan terakhir)
    peer_rows = []
    for f in (fields or []):
        r_f = int(f.get("row", 0))
        c_f = int(f.get("col", 0))
        l_f = max(1, int(f.get("len", 1)))
        f_pass = bool(f.get("hidden")) or str(f.get("type", "")).upper() == "PASS"
        if f_pass or r_f <= 2 or r_f >= total_rows:
            continue
        if abs(c_f - fc) <= 1 and abs(l_f - flen) <= 2:
            if r_f not in peer_rows:
                peer_rows.append(r_f)
    peer_rows.sort()

    # Kelompokkan rentang baris subfile kontinu yang memuat fr (toleransi jeda <= 2 baris)
    cluster = [fr] if fr in peer_rows else []
    if cluster:
        idx = peer_rows.index(fr)
        lo = idx
        while lo > 0 and (peer_rows[lo] - peer_rows[lo - 1]) <= 2:
            lo -= 1
        hi = idx
        while hi + 1 < len(peer_rows) and (peer_rows[hi + 1] - peer_rows[hi]) <= 2:
            hi += 1
        cluster = peer_rows[lo : hi + 1]

    is_subfile = len(cluster) >= 3 and (3 <= fr < total_rows)
    anchor_text, anchor_dir, anchor_slot = _extract_subfile_row_anchor(lines or [], fields or [], fr, fc, flen)

    if len(cluster) >= 2:
        row_span = f"{cluster[0]}-{cluster[-1]}"
    else:
        r_lo = max(3, fr)
        r_hi = min(max(fr, total_rows - 2), 21)
        row_span = f"{r_lo}-{r_hi}" if r_hi > r_lo else str(fr)

    # Deteksi petunjuk batas halaman Top/Bottom di layar
    joined_tail = "\n".join(str(x or "") for x in (lines or [])[-4:])
    det_end = "Bottom"
    det_top = "Top" if re.search(r"\bTop\b", joined_tail, re.I) else ""

    if not anchor_text:
        return None
    if (not is_subfile) and (not force_fill_row):
        # Kembalikan metadata anchor ringan agar UI bisa menyediakan konversi 1-klik ke fill_row
        return {
            "is_subfile": False,
            "match": anchor_text,
            "dir": anchor_dir,
            "slot": str(anchor_slot),
            "rows": row_span,
            "end": det_end,
            "top": det_top,
        }

    return {
        "is_subfile": bool(is_subfile),
        "match": anchor_text,
        "dir": anchor_dir,
        "slot": str(anchor_slot),
        "rows": row_span,
        "scroll": "auto",
        "end": det_end,
        "top": det_top,
    }


def resolve_field_record_hint(lines, fields, row, col, force_fill_row=False):
    """Mendeteksi apakah posisi (row, col) berada di Subfile (fill_row + scroll=auto), Form berlabel (Smart Fill), atau koordinat bebas (fill_at) + status PASS."""
    r_i, c_i = int(row or 1), int(col or 1)
    hit_field = None
    for f in (fields or []):
        if int(f.get("row", 0)) == r_i:
            fc1 = int(f.get("col", 1))
            fc2 = fc1 + max(1, int(f.get("len", 1))) - 1
            if fc1 <= c_i <= fc2:
                hit_field = f
                break

    if hit_field is not None:
        fr, fc = int(hit_field["row"]), int(hit_field["col"])
        flen = max(1, int(hit_field.get("len", 1)))
        ft = str(hit_field.get("type", "ALPHA")).upper()
        is_pass = bool(hit_field.get("hidden")) or ft == "PASS"
        spec_str = f"{'PASS' if is_pass else ft}({flen})"
        fe = "yes" if ft in ("NUM", "NUMERIC", "SIGNED") else "no"

        # v22.7: Deteksi otomatis Subfile -> fill_row: + scroll=auto (atau Force fill_row)
        sf_ctx = detect_subfile_field_context(lines or [], fields or [], hit_field, force_fill_row=bool(force_fill_row))

        # Cari juga kandidat Form label (berguna untuk fallback / konversi 1-klik)
        form_match = None
        groups = scan_screen_form_fields(lines or [], fields or [])
        for g in groups:
            for cand in (g.get("candidates") or []):
                if int(cand.get("row", 0)) == fr and int(cand.get("col", 0)) == fc:
                    lbl_txt = str(g.get("label", "") or "")
                    lbl_c1 = int(g.get("col_start", 1) or 1)
                    lbl_c2 = int(g.get("col_end", lbl_c1 + max(0, len(lbl_txt) - 1)) or lbl_c1)
                    # Hitung occurrence bila label identik tetap muncul lebih dari 1x pada layar
                    occ_no = 1
                    total_occ = 0
                    for r_idx, scr_ln in enumerate(lines or [], start=1):
                        for m_c1, m_c2 in find_flex_matches_in_line(str(scr_ln or ""), lbl_txt):
                            total_occ += 1
                            if r_idx == fr and m_c1 <= lbl_c1 <= m_c2:
                                occ_no = total_occ
                    form_match = {
                        "kind": "fill",
                        "label": lbl_txt,
                        "dir": cand.get("dir", "right"),
                        "slot": str(cand.get("slot", 1)),
                        "line": str(cand.get("line", 1)),
                        "occurrence": str(occ_no),
                        "duplicate_count": int(total_occ),
                        "spec": cand.get("spec", spec_str),
                        "field_exit": cand.get("field_exit", fe),
                        "is_pass": is_pass,
                        "row": fr,
                        "col": fc,
                        "len": flen,
                    }
                    break
            if form_match is not None:
                break

        # Fallback langsung bila field punya teks label tepat di kirinya namun belum tertangkap scan_screen_form_fields
        if form_match is None and lines and 1 <= fr <= len(lines):
            row_flds = [f for f in (fields or []) if int(f.get("row", 0)) == fr and not f.get("protected")]
            prev_r = 0
            for pf in row_flds:
                pe = int(pf.get("col", 1)) + max(1, int(pf.get("len", 1))) - 1
                if pe < fc and pe > prev_r:
                    prev_r = pe
            raw_before = str(lines[fr - 1] or "")[prev_r : max(0, fc - 1)]
            direct_lbl = raw_before.strip()
            if direct_lbl and re.search(r"[A-Za-z0-9]", direct_lbl):
                pos_s = raw_before.find(direct_lbl)
                lbl_c1 = prev_r + pos_s + 1
                occ_no, total_occ = 1, 0
                for r_idx, scr_ln in enumerate(lines or [], start=1):
                    for m_c1, m_c2 in find_flex_matches_in_line(str(scr_ln or ""), direct_lbl):
                        total_occ += 1
                        if r_idx == fr and m_c1 <= lbl_c1 <= m_c2:
                            occ_no = total_occ
                form_match = {
                    "kind": "fill",
                    "label": direct_lbl,
                    "dir": "right",
                    "slot": "1",
                    "line": "1",
                    "occurrence": str(occ_no),
                    "duplicate_count": int(total_occ),
                    "spec": spec_str,
                    "field_exit": fe,
                    "is_pass": is_pass,
                    "row": fr,
                    "col": fc,
                    "len": flen,
                }

        if sf_ctx and (sf_ctx.get("is_subfile") or force_fill_row) and not is_pass:
            out_fr = {
                "kind": "fill_row",
                "match": sf_ctx["match"],
                "dir": sf_ctx["dir"],
                "slot": sf_ctx["slot"],
                "rows": sf_ctx["rows"],
                "scroll": sf_ctx.get("scroll", "auto"),
                "end": sf_ctx.get("end", "Bottom"),
                "top": sf_ctx.get("top", ""),
                "spec": spec_str,
                "field_exit": fe,
                "is_pass": False,
                "row": fr,
                "col": fc,
                "len": flen,
                "subfile_detected": bool(sf_ctx.get("is_subfile")),
            }
            if form_match:
                out_fr["fallback_label"] = form_match.get("label", "")
                out_fr["fallback_dir"] = form_match.get("dir", "right")
            return out_fr

        if form_match is not None:
            if sf_ctx:
                form_match["row_anchor"] = sf_ctx.get("match", "")
                form_match["row_dir"] = sf_ctx.get("dir", "left")
                form_match["row_slot"] = sf_ctx.get("slot", "1")
                form_match["row_span"] = sf_ctx.get("rows", "")
            return form_match

        out_at = {
            "kind": "fill_at",
            "label": "",
            "row": fr,
            "col": fc,
            "len": flen,
            "spec": spec_str,
            "field_exit": fe,
            "is_pass": is_pass,
        }
        if sf_ctx:
            out_at["row_anchor"] = sf_ctx.get("match", "")
            out_at["row_dir"] = sf_ctx.get("dir", "left")
            out_at["row_slot"] = sf_ctx.get("slot", "1")
            out_at["row_span"] = sf_ctx.get("rows", "")
        return out_at

    return {
        "kind": "fill_at",
        "label": "",
        "row": r_i,
        "col": c_i,
        "len": 1,
        "spec": "",
        "field_exit": "no",
        "is_pass": False,
    }


class InteractiveTerminalManager:
    """Persistent 32-bit dual-backend (PCOMM COM + IBM ACS EHLLAPI) worker khusus Live Interactive Terminal di Screen Picker Designer (~10ms fast local snap)."""

    LOCAL_FAST_KEYS = {
        "UP", "DOWN", "LEFT", "RIGHT", "TAB", "BACKTAB",
        "BACKSPACE", "DELETE", "HOME", "END", "ERASEFIELD", "FIELDEXIT", "NEWLINE", "SPACE",
    }

    def __init__(self):
        self.lock = threading.Lock()
        self.proc = None
        self.session = ""
        self.emulator = "auto"
        self.backend = ""
        self.last_used = 0.0
        self._reset_snap_cache()

    def _reset_snap_cache(self):
        self._cached_fields = None
        self._cached_color_rows = None
        self._cached_all_fields = None
        self._cached_eab_bytes = None
        self._cached_attr_bytes = None
        self._cached_dims = None
        self._snap_rev = int(getattr(self, "_snap_rev", 0)) + 1
        self._record_hint_cache = {}

    def _ensure_proc(self):
        if self.proc is not None and self.proc.poll() is None:
            return
        ps_cmd, ps_env = build_ps_launch_args(PS_PCOMM_WORKER, ps_exe=PS_WIN_PATH)
        self.proc = subprocess.Popen(
            ps_cmd, env=ps_env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1, creationflags=NO_WINDOW_FLAG,
        )
        ready = self.proc.stdout.readline().strip()
        if not ready:
            err = self.proc.stderr.read().strip()
            self.proc = None
            raise RuntimeError(f"Gagal memulai Interactive 5250 worker (PCOMM/ACS): {err or 'tidak ada respon'}")
        self.session = ""
        self.backend = ""
        self._reset_snap_cache()

    def _call(self, payload):
        self._ensure_proc()
        self.proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline().strip()
        if not line:
            self.disconnect()
            raise RuntimeError("Interactive 5250 worker (PCOMM/ACS) terputus.")
        self.last_used = time.time()
        return json.loads(line)

    def disconnect(self):
        if self.proc is not None:
            try:
                if self.proc.poll() is None:
                    self.proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n")
                    self.proc.stdin.flush()
                    self.proc.wait(timeout=0.6)
            except Exception:
                pass
            try:
                if self.proc.poll() is None:
                    self.proc.terminate()
                    self.proc.wait(timeout=0.4)
            except Exception:
                pass
        self.proc = None
        self.session = ""
        self.backend = ""
        self._reset_snap_cache()

    def release_if_session(self, session_name):
        s = str(session_name or "").strip().upper()
        with self.lock:
            if self.proc is not None and (not s or s == "AUTO" or self.session == s):
                self.disconnect()

    def _ensure_connected(self, session_name, emulator=None):
        s = str(session_name or "A").strip().upper()
        emu = str((emulator if emulator is not None else getattr(self, "_want_emulator", self.emulator)) or "auto").strip().lower()
        if emu not in ("auto", "pcomm", "acs"):
            emu = "auto"
        if s == "AUTO":
            raise RuntimeError("Pilih sesi aktif (A-H) atau klik 'Launch .ws' untuk membuka emulator baru (.ws / .hod).")
        if self.proc is None or self.proc.poll() is not None or self.session != s or self.emulator != emu:
            r = self._call({"cmd": "connect", "session": s, "emulator": emu})
            if r.get("status") != "OK":
                raise RuntimeError(r.get("msg", f"Sesi 5250 '{s}' tidak ditemukan di PCOMM maupun IBM ACS."))
            self.session = s
            self.emulator = emu
            self.backend = str(r.get("backend") or "PCOMM").upper()
            self._reset_snap_cache()

    def _format_snapshot(self, raw_res, want_color=False, is_fast=False):
        lines = raw_res.get("lines") or []
        rows_n = int(raw_res.get("rows") or len(lines) or 24)
        cols_n = int(raw_res.get("cols") or (len(lines[0]) if lines else 80))
        fast_hit = bool(is_fast and raw_res.get("fast") and self._cached_fields is not None and self._cached_dims == (rows_n, cols_n))

        if fast_hit:
            fields = self._cached_fields
        else:
            fields = raw_res.get("fields") or []
            if isinstance(fields, dict):
                fields = [fields]
            if not fields:
                fields = synthesize_fields_from_screen(lines)
            self._cached_fields = fields
            self._cached_dims = (rows_n, cols_n)
            self._snap_rev = int(getattr(self, "_snap_rev", 0)) + 1
            self._record_hint_cache = {}

        out = {
            "status": "OK",
            "fast": fast_hit,
            "session": self.session,
            "backend": str(raw_res.get("backend") or self.backend or "PCOMM").upper(),
            "rows": rows_n,
            "cols": cols_n,
            "lines": lines,
            "fields": fields,
            "cursor_row": int(raw_res.get("cursor_row") or 1),
            "cursor_col": int(raw_res.get("cursor_col") or 1),
            "oia": raw_res.get("oia") or {"ready": True, "code": 0, "status": "READY"},
        }
        if want_color:
            if fast_hit and self._cached_color_rows is not None:
                out["color_rows"] = self._cached_color_rows
                out["lines"] = strip_hidden_5250_chars(
                    lines,
                    all_fields=self._cached_all_fields or [],
                    eab_bytes=self._cached_eab_bytes,
                    attr_bytes=self._cached_attr_bytes,
                )
            else:
                all_f = raw_res.get("all_fields") or []
                if isinstance(all_f, dict):
                    all_f = [all_f]
                eab_b = None
                if raw_res.get("eab_b64"):
                    try:
                        eab_b = base64.b64decode(raw_res["eab_b64"])
                    except Exception:
                        eab_b = None
                attr_b = None
                if raw_res.get("attr_b64"):
                    try:
                        attr_b = base64.b64decode(raw_res["attr_b64"])
                    except Exception:
                        attr_b = None
                c_rows = encode_screen_color_codes(lines, all_fields=all_f, eab_bytes=eab_b, attr_bytes=attr_b)
                self._cached_all_fields = all_f
                self._cached_eab_bytes = eab_b
                self._cached_attr_bytes = attr_b
                self._cached_color_rows = c_rows
                out["color_rows"] = c_rows
                out["lines"] = strip_hidden_5250_chars(lines, all_fields=all_f, eab_bytes=eab_b, attr_bytes=attr_b)
        return out

    def interact(self, session_name, act="refresh", row=0, col=0, text="", key="", want_color=False, record=False, emulator="auto", force_cursor=False, force_fill_row=False):
        with self.lock:
            try:
                self._want_emulator = str(emulator or "auto").strip().lower()
                self._ensure_connected(session_name)
                act_l = str(act or "refresh").strip().lower()
                has_cache = (self._cached_fields is not None and self._cached_dims is not None and ((not want_color) or (self._cached_color_rows is not None)))
                use_fast = False
                req = {
                    "cmd": "term_interact",
                    "session": self.session,
                    "want_color": bool(want_color),
                }
                if act_l == "click":
                    req["set_cursor"] = True
                    req["row"] = max(1, int(row or 1))
                    req["col"] = max(1, int(col or 1))
                    use_fast = has_cache
                elif act_l == "type":
                    # Penting: jangan paksa set_cursor mundur saat mengetik cepat (cegah karakter pertama tertimpa terus).
                    # Hanya set_cursor jika pemanggil eksplisit meminta force_cursor=True.
                    if force_cursor and int(row or 0) > 0 and int(col or 0) > 0:
                        req["set_cursor"] = True
                        req["row"] = int(row)
                        req["col"] = int(col)
                    req["text"] = str(text or "")
                    use_fast = has_cache
                elif act_l == "key":
                    k_up = str(key or "ENTER").strip().upper()
                    req["pcomm_key"] = PCOMM_KEY_MAP.get(k_up, k_up.lower())
                    req["wait_ready"] = k_up in HOST_WAIT_KEYS
                    req["timeout"] = 8000
                    req["settle"] = 30
                    use_fast = has_cache and (k_up in self.LOCAL_FAST_KEYS) and (not req["wait_ready"])
                elif act_l == "refresh":
                    use_fast = False
                req["fast_snap"] = bool(use_fast)

                r = self._call(req)
                if r.get("status") != "OK":
                    # Retry once after reconnecting in case COM/EHLLAPI handle became stale
                    self.disconnect()
                    self._ensure_connected(session_name)
                    req["fast_snap"] = False
                    use_fast = False
                    r = self._call(req)
                if r.get("status") != "OK":
                    return {"status": "ERROR", "msg": r.get("msg", "Gagal berkomunikasi dengan sesi 5250 (PCOMM/ACS).")}
                snap = self._format_snapshot(r, want_color=want_color, is_fast=use_fast)
                if record and act_l in ("click", "type"):
                    hr = int(row or snap["cursor_row"])
                    hc = int(col or snap["cursor_col"])
                    # Cache hint per (screen_rev, field_start_row, field_start_col, force_fill_row) agar ketikan cepat di field sama <0.05ms
                    anchor_r, anchor_c = hr, hc
                    for fld in (snap["fields"] or []):
                        if int(fld.get("row", 0)) == hr:
                            fc1 = int(fld.get("col", 1))
                            fc2 = fc1 + max(1, int(fld.get("len", 1))) - 1
                            if fc1 <= hc <= fc2:
                                anchor_r, anchor_c = hr, fc1
                                break
                    ckey = (int(getattr(self, "_snap_rev", 0)), anchor_r, anchor_c, bool(force_fill_row))
                    cached_hint = self._record_hint_cache.get(ckey)
                    if cached_hint is None:
                        cached_hint = resolve_field_record_hint(
                            snap["lines"], snap["fields"], anchor_r, anchor_c, force_fill_row=bool(force_fill_row)
                        )
                        self._record_hint_cache[ckey] = cached_hint
                    snap["record_hint"] = dict(cached_hint)
                return snap
            except Exception as e:
                return {"status": "ERROR", "msg": str(e)}

    def launch_ws(self, ws_path, want_color=False, timeout_sec=20, emulator="auto"):
        full_ws = resolve_local_path(ws_path)
        if not full_ws or not os.path.isfile(full_ws):
            return {"status": "ERROR", "msg": f"File profil emulator (.ws / .hod) tidak ditemukan: '{ws_path}'."}
        emu = str(emulator or "auto").strip().lower()
        with self.lock:
            try:
                r0 = self._call({"cmd": "list_sessions", "emulator": emu})
                before = set(r0.get("sessions") or []) if r0.get("status") == "OK" else set()
                via_l = launch_emulator_profile(full_ws, emulator_pref=emu)

                t_start = time.time()
                deadline = t_start + max(8, int(timeout_sec or 20))
                fallback_tried = False
                picked = ""
                while time.time() < deadline:
                    time.sleep(0.8)
                    r_now = self._call({"cmd": "list_sessions", "emulator": emu})
                    now_set = set(r_now.get("sessions") or []) if r_now.get("status") == "OK" else set()
                    diff = sorted(now_set - before)
                    if diff:
                        picked = diff[0]
                        time.sleep(0.6)
                        break
                    if (not fallback_tried) and (time.time() - t_start >= 5.0):
                        fallback_tried = True
                        if full_ws.lower().endswith(".hod"):
                            acs_exe = find_acs_exe()
                            if acs_exe:
                                try:
                                    subprocess.Popen([acs_exe, "/plugin=5250", full_ws])
                                except Exception:
                                    pass
                        else:
                            pcsws = find_pcsws_exe()
                            if pcsws:
                                try:
                                    subprocess.Popen([pcsws, full_ws])
                                except Exception:
                                    pass
                            else:
                                acs_exe = find_acs_exe()
                                if acs_exe:
                                    try:
                                        subprocess.Popen([acs_exe, "/plugin=5250", full_ws])
                                    except Exception:
                                        pass
                if not picked:
                    return {"status": "ERROR", "msg": f"Timeout menunggu sesi 5250 baru (PCOMM/ACS) dari '{to_display_path(full_ws)}'."}
                self._want_emulator = emu
                self._ensure_connected(picked)
                r_snap = self._call({"cmd": "term_interact", "session": picked, "want_color": bool(want_color)})
                if r_snap.get("status") != "OK":
                    return {"status": "ERROR", "msg": r_snap.get("msg", "Sesi terbuka tetapi gagal membaca layar.")}
                snap = self._format_snapshot(r_snap, want_color=want_color)
                snap["launched_session"] = picked
                snap["launched_via"] = via_l
                return snap
            except Exception as e:
                return {"status": "ERROR", "msg": str(e)}


term_mgr = InteractiveTerminalManager()
runner_mgr = MultiJobManager()
scheduler_mgr = SchedulerManager(runner_mgr)
server_ref = None


def list_screen_trace_files(limit=60, custom_dir=""):
    """Mengembalikan daftar file trace_*.txt terbaru untuk Screen Trace Replay Viewer."""
    tdir = resolve_local_path(custom_dir or os.path.join("logs", "screen_trace"))
    if not tdir or not os.path.isdir(tdir):
        return []
    items = []
    try:
        for fn in os.listdir(tdir):
            if not fn.lower().endswith(".txt"):
                continue
            full = os.path.join(tdir, fn)
            if not os.path.isfile(full):
                continue
            st = os.stat(full)
            items.append({
                "name": fn,
                "path": to_display_path(full),
                "size_bytes": int(st.st_size),
                "mtime": st.st_mtime,
                "modified_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
            })
        items.sort(key=lambda x: x["mtime"], reverse=True)
    except Exception:
        return []
    return items[: max(1, int(limit or 60))]


def read_screen_trace_file(path_str):
    """Membaca & mem-parsing file Screen Trace (.txt) dengan validasi path aman di dalam BASE_DIR."""
    raw_p = str(path_str or "").strip()
    if not raw_p:
        return {"status": "ERROR", "msg": "Path file trace kosong."}
    full = os.path.abspath(resolve_local_path(raw_p))
    base_abs = os.path.abspath(BASE_DIR)
    try:
        inside = os.path.commonpath([base_abs, full]) == base_abs
    except ValueError:
        inside = False
    if not inside or not full.lower().endswith(".txt"):
        return {"status": "ERROR", "msg": "Akses file trace ditolak (harus file .txt di dalam folder aplikasi)."}
    if not os.path.isfile(full):
        return {"status": "ERROR", "msg": f"File trace tidak ditemukan: {raw_p}"}
    try:
        fsize = os.path.getsize(full)
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            txt = f.read()
        parsed = parse_screen_trace_frames(txt)
        return {
            "status": "OK",
            "path": to_display_path(full),
            "file_name": os.path.basename(full),
            "size_bytes": int(fsize),
            "meta": parsed.get("meta") or {},
            "total_frames": parsed.get("total_frames", 0),
            "frames": parsed.get("frames") or [],
        }
    except Exception as exc:
        return {"status": "ERROR", "msg": f"Gagal membaca file trace: {exc}"}


def build_debug_runner_config(cfg_obj, steps_to_run=None, session_name="A", sample_vars=None, debug_scope="step", active_section="setup", use_real_data=False):
    """Membungkus 1 langkah, 1 blok section, atau full config untuk Mode Debug Multi-Breakpoint di Designer."""
    headers = dict(cfg_obj.get("headers") or {})
    if not use_real_data:
        out_only_path = str(headers.get("output_path") or "").strip()
        src_path_val = str(headers.get("source_path") or "").strip()
        out_sheet_val = str(headers.get("output_sheet") or "").strip()
        if not out_sheet_val and out_only_path and src_path_val and out_only_path.lower() == src_path_val.lower():
            out_sheet_val = str(headers.get("source_sheet") or "").strip()
        skip_keys = {
            "mode", "source_path", "source_sheet", "output_path", "output_sheet",
            "auto_backup_excel", "audit_pack", "generate_summary_sheet", "auto_close",
            "start_row", "end_row", "run_name",
        }
        clean_headers = {k: v for k, v in headers.items() if k not in skip_keys}
        clean_headers.update({
            "mode": "none",
            "session": str(session_name or headers.get("session") or "A").strip().upper(),
            "output_path": out_only_path,
            "output_sheet": out_sheet_val if out_only_path else "",
            "auto_backup_excel": "no",
            "audit_pack": "no",
            "generate_summary_sheet": "no",
            "auto_close": "no",
            "run_name": "Designer_Debug",
        })
    else:
        clean_headers = dict(headers)
        clean_headers.update({
            "session": str(session_name or headers.get("session") or "A").strip().upper(),
            "auto_backup_excel": "no",
            "audit_pack": "no",
            "auto_close": "no",
            "start_row": "1",
            "end_row": "1",
            "run_name": "Designer_Debug",
        })

    if debug_scope == "full":
        temp_cfg = {
            "name": "Designer_Debug_Full",
            "headers": clean_headers,
            "tables": cfg_obj.get("tables") or [],
            "subs": cfg_obj.get("subs") or {},
            "setup": cfg_obj.get("setup") or [],
            "loop": cfg_obj.get("loop") or [],
            "end": cfg_obj.get("end") or [],
            "on_error": cfg_obj.get("on_error") or [],
        }
        return sanitize_empty_max_loop(serialize_config(temp_cfg))

    if debug_scope == "section":
        # Pertahankan path indeks section asli (setup[0], loop[1], sub:X[0]) agar highlight kartu tepat!
        sec = str(active_section or "setup")
        if sec == "setup":
            setup_s = cfg_obj.get("setup") or []
            subs_map = cfg_obj.get("subs") or {}
        elif sec == "end":
            setup_s = [{"type": "call", "sub": "__DBG_END__"}]
            subs_map = dict(cfg_obj.get("subs") or {})
            subs_map["__DBG_END__"] = cfg_obj.get("end") or []
        elif sec == "loop":
            setup_s = [{"type": "call", "sub": "__DBG_LOOP__"}]
            subs_map = dict(cfg_obj.get("subs") or {})
            subs_map["__DBG_LOOP__"] = cfg_obj.get("loop") or []
        elif sec == "on_error":
            setup_s = [{"type": "call", "sub": "__DBG_ONERR__"}]
            subs_map = dict(cfg_obj.get("subs") or {})
            subs_map["__DBG_ONERR__"] = cfg_obj.get("on_error") or []
        elif sec.startswith("sub:"):
            sn = sec[4:]
            setup_s = [{"type": "call", "sub": sn}]
            subs_map = cfg_obj.get("subs") or {}
        else:
            setup_s = steps_to_run or []
            subs_map = cfg_obj.get("subs") or {}

        pre_vars = []
        for k, v in (sample_vars or {}).items():
            if re.fullmatch(r"[A-Za-z0-9_]+", str(k)) and str(k) not in BUILTIN_VARS_SET and not str(k).upper().startswith("AUTH_"):
                pre_vars.append({"type": "var", "var": str(k), "op": "expr", "expr": json.dumps("" if v is None else str(v))})

        if sec == "setup" and pre_vars:
            subs_map = dict(subs_map)
            subs_map["__DBG_SETUP__"] = setup_s
            setup_s = pre_vars + [{"type": "call", "sub": "__DBG_SETUP__"}]
        elif pre_vars:
            setup_s = pre_vars + setup_s

        temp_cfg = {
            "name": f"Designer_Debug_{sec}",
            "headers": clean_headers,
            "tables": cfg_obj.get("tables") or [],
            "subs": subs_map,
            "setup": setup_s,
            "loop": [],
            "end": [],
            "on_error": cfg_obj.get("on_error") or [],
        }
        return sanitize_empty_max_loop(serialize_config(temp_cfg))

    setup_steps = [{"type": "log", "msg": "[DEBUG] Menjalankan aksi di Visual Designer..."}]
    for k, v in (sample_vars or {}).items():
        if re.fullmatch(r"[A-Za-z0-9_]+", str(k)) and str(k) not in BUILTIN_VARS_SET and not str(k).upper().startswith("AUTH_"):
            setup_steps.append({"type": "var", "var": str(k), "op": "expr", "expr": json.dumps("" if v is None else str(v))})

    setup_steps.extend(steps_to_run or [])
    setup_steps.append({"type": "log", "msg": "[DEBUG] Eksekusi aksi selesai."})

    temp_cfg = {
        "name": "Designer_Debug",
        "headers": clean_headers,
        "tables": cfg_obj.get("tables") or [],
        "subs": cfg_obj.get("subs") or {},
        "setup": setup_steps,
        "loop": [],
        "end": [],
        "on_error": cfg_obj.get("on_error") or [],
    }
    return sanitize_empty_max_loop(serialize_config(temp_cfg))


def read_debug_vars():
    if not os.path.isfile(DEBUG_VARS_FILE):
        return {}
    try:
        with open(DEBUG_VARS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if not str(k).upper().startswith("AUTH_")} if isinstance(data, dict) else {}
    except Exception:
        return {}


def reset_debug_vars():
    if os.path.exists(DEBUG_VARS_FILE):
        try:
            os.remove(DEBUG_VARS_FILE)
        except Exception:
            pass


def merge_debug_vars(new_vars):
    """Merges auto-populated integration vars into Designer debug session vars (excluding AUTH_*)."""
    if not isinstance(new_vars, dict) or not new_vars:
        return
    cur = read_debug_vars()
    for k, v in new_vars.items():
        ks = str(k or "").strip()
        if ks and not ks.upper().startswith("AUTH_"):
            cur[ks] = v
    try:
        os.makedirs(os.path.dirname(DEBUG_VARS_FILE), exist_ok=True)
        tmp = DEBUG_VARS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cur, f, indent=2, ensure_ascii=False)
        os.replace(tmp, DEBUG_VARS_FILE)
    except Exception:
        pass


# ==============================================================================
# 7. SERVER HTTP LOKAL (127.0.0.1) & ENDPOINT API
# ==============================================================================

class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

    def do_GET(self):
        parsed_u = urlparse(self.path)
        p = parsed_u.path
        if p == "/":
            from studio_ui import HTML_APP
            hb = HTML_APP.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(hb)))
            self.end_headers()
            self.wfile.write(hb)
        elif p == "/api/configs":
            os.makedirs(CONFIGS_DIR, exist_ok=True)
            items = []
            for fn in sorted(os.listdir(CONFIGS_DIR)):
                if fn.lower().endswith(".txt"):
                    fp = os.path.join(CONFIGS_DIR, fn)
                    meta_mode, meta_sess, meta_src, meta_sh = "none", "A", "", ""
                    try:
                        with open(fp, "r", encoding="utf-8", errors="replace") as cf:
                            raw_hdr = cf.read(4096)
                        h = parse_config(raw_hdr).get("headers") or {}
                        meta_mode = str(h.get("mode") or "none").strip().lower()
                        meta_sess = str(h.get("session") or "A").strip().upper()
                        meta_src = str(h.get("source_path") or "").strip()
                        meta_sh = str(h.get("source_sheet") or "").strip()
                    except Exception:
                        pass
                    items.append({
                        "label": f"configs\\{fn}",
                        "name": os.path.splitext(fn)[0],
                        "path": os.path.join("configs", fn),
                        "mode": meta_mode,
                        "session": meta_sess,
                        "source_path": meta_src,
                        "source_sheet": meta_sh,
                    })
            self._send_json({"status": "OK", "configs": items})
        elif p == "/api/pcomm/sessions":
            term_mgr.release_if_session("")
            self._send_json(run_ps_json(PS_LIST_SESSIONS_SCRIPT))
        elif p == "/api/rules/list":
            os.makedirs(RULES_DIR, exist_ok=True)
            files = [os.path.join("rules", fn) for fn in sorted(os.listdir(RULES_DIR)) if fn.lower().endswith((".txt", ".csv", ".xlsx"))]
            self._send_json({"status": "OK", "files": files})
        elif p == "/api/snippets/list":
            qs = parse_qs(parsed_u.query)
            inc_h = str((qs.get("include_hidden") or ["0"])[0]).strip().lower() in ("1", "true", "yes")
            self._send_json({"status": "OK", "items": list_snippets(include_hidden=inc_h)})
        elif p == "/api/studio_settings":
            qs = parse_qs(parsed_u.query)
            preview_u = str((qs.get("preview_user") or [""])[0]).strip()
            adm_tok = str(self.headers.get("X-RPA-Admin-Token") or "").strip()
            st = load_studio_settings()
            eff = resolve_effective_studio_profile(st, preview_user=preview_u, admin_token=adm_tok)
            safe_st = sanitize_studio_settings_for_client(st)
            payload = {
                "status": "OK",
                **eff,
                "default_config": safe_st["default_config"],
                "default_subs": safe_st["default_subs"],
                "snippets_policy": safe_st["snippets_policy"],
                "allow_profile_switch": bool(safe_st["security"].get("allow_profile_switch", True)),
                "profile_keys": sorted(list((safe_st.get("user_profiles") or {}).keys())),
            }
            if eff["is_admin"] or not eff["lock_enabled"]:
                payload["settings"] = safe_st
            self._send_json(payload)
        elif p == "/api/history":
            self._send_json({"status": "OK", "items": load_run_history()})
        elif p == "/api/runner/status":
            self._send_json(runner_mgr.status())
        elif p == "/api/monitor/overview":
            st = runner_mgr.status()
            schs = scheduler_mgr.list_items()
            self._send_json({
                "status": "OK",
                "active_count": st.get("active_count", 0),
                "monitor_count": st.get("monitor_count", 0),
                "schedule_active_count": sum(1 for x in schs if x.get("enabled")),
                "jobs": st.get("jobs", []),
                "schedules": schs,
            })
        elif p == "/api/monitor/trace_list":
            self._send_json({"status": "OK", "items": list_screen_trace_files()})
        elif p == "/api/schedules/list":
            self._send_json({"status": "OK", "items": scheduler_mgr.list_items()})
        elif p == "/api/debug/vars":
            self._send_json({"status": "OK", "vars": read_debug_vars()})
        elif p == "/api/mail/profiles":
            self._send_json({"status": "OK", "profiles": load_mail_profiles(), "edge_ok": bool(find_edge_exe())})
        elif p == "/api/connections/list":
            self._send_json({"status": "OK", "profiles": load_connection_profiles(), "sftp_ok": bool(find_sftp_binary())})
        elif p == "/api/connections/sql_env":
            self._send_json({"status": "OK", **detect_sql_environment()})
        elif p == "/api/integration/temp_datasets":
            self._send_json({"status": "OK", "datasets": _DESIGNER_TEMP_STORE.list_datasets()})
        else:
            self._send_json({"status": "ERROR", "msg": "Not Found"}, 404)

    def do_POST(self):
        p = urlparse(self.path).path
        try:
            body = self._read_json()

            if p == "/api/browse":
                filters = {
                    "excel": "File Excel (*.xlsx;*.xls;*.xlsm;*.xlsb)|*.xlsx;*.xls;*.xlsm;*.xlsb|All Files (*.*)|*.*",
                    "csv": "File CSV (*.csv)|*.csv|All Files (*.*)|*.*",
                    "txt": "File Teks (*.txt)|*.txt|All Files (*.*)|*.*",
                    "json": "File JSON (*.json)|*.json|All Files (*.*)|*.*",
                    "data": "Data (*.xlsx;*.xls;*.xlsm;*.xlsb;*.csv;*.txt)|*.xlsx;*.xls;*.xlsm;*.xlsb;*.csv;*.txt|All Files (*.*)|*.*",
                    "table": "File Tabel (*.txt;*.csv;*.xlsx)|*.txt;*.csv;*.xlsx|All Files (*.*)|*.*",
                    "config": "File Config (*.txt)|*.txt|All Files (*.*)|*.*",
                    "auth": "Brankas Auth (*.enc)|*.enc|All Files (*.*)|*.*",
                    "ws": "Emulator Profile (*.ws;*.hod)|*.ws;*.hod|PCOMM (*.ws)|*.ws|IBM ACS (*.hod)|*.hod|All Files (*.*)|*.*",
                    "zip": "Paket Modul RPA (*.zip)|*.zip|All Files (*.*)|*.*",
                    "all": "All Files (*.*)|*.*",
                }
                path = browse_native_file(
                    title=body.get("title", "Pilih File"),
                    file_filter=filters.get(body.get("type", "all"), filters["all"]),
                    initial_dir=body.get("initial_dir", ""),
                    mode=body.get("mode", "open"),
                    default_name=body.get("default_name", ""),
                )
                self._send_json({"status": "OK", "path": path})

            elif p == "/api/open_path":
                target = resolve_local_path(body.get("path", ""))
                if not target or not os.path.exists(target):
                    self._send_json({"status": "ERROR", "msg": f"Path tidak ditemukan: {body.get('path')}"})
                    return
                os.startfile(target)
                self._send_json({"status": "OK"})

            elif p == "/api/excel/info":
                self._send_json(read_excel_metadata(body.get("path", "")))

            elif p == "/api/excel/preview":
                self._send_json(read_excel_preview_rows(body.get("path", ""), sheet_name=body.get("sheet", ""), max_rows=int(body.get("max_rows") or 5)))

            elif p == "/api/table/ruler":
                self._send_json(preview_table_file_ruler(body.get("path", ""), max_lines=int(body.get("max_lines") or 18)))

            elif p == "/api/excel/template":
                out_p = body.get("path", "").strip()
                if not out_p:
                    out_p = browse_native_file("Simpan Template Excel", "File Excel (*.xlsx)|*.xlsx", "data", "save", body.get("default_name", "template_data.xlsx"))
                if not out_p:
                    self._send_json({"status": "CANCEL"})
                    return
                self._send_json(generate_excel_template(body.get("config_text", ""), out_p))

            elif p == "/api/validate":
                cfg_text = body.get("config_text", "")
                if not cfg_text and body.get("config_path"):
                    full = resolve_local_path(body["config_path"])
                    if os.path.isfile(full):
                        with open(full, "r", encoding="utf-8", errors="replace") as f:
                            cfg_text = f.read()
                self._send_json(run_full_preflight_gate(cfg_text, body.get("overrides"), check_session=bool(body.get("check_session", True))))

            elif p == "/api/configs/read":
                full = resolve_local_path(body.get("path", ""))
                if not os.path.isfile(full):
                    self._send_json({"status": "ERROR", "msg": f"File tidak ditemukan: {body.get('path')}"})
                    return
                with open(full, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
                nm = os.path.splitext(os.path.basename(full))[0]
                cfg_obj = parse_config(text, name=nm, file_path=to_display_path(full))
                self._send_json({"status": "OK", "text": text, "cfg": cfg_obj})

            elif p == "/api/configs/parse_text":
                nm = str(body.get("name", "")).strip()
                fp = str(body.get("filePath", "")).strip()
                self._send_json({"status": "OK", "cfg": parse_config(body.get("text", ""), name=nm, file_path=fp)})

            elif p == "/api/configs/serialize":
                self._send_json({"status": "OK", "text": sanitize_empty_max_loop(serialize_config(body.get("cfg") or {}))})

            elif p == "/api/configs/save":
                rel = str(body.get("path", "")).strip()
                raw_name = str(body.get("name", "")).strip()
                if not rel:
                    if not raw_name:
                        self._send_json({"status": "ERROR", "msg": "Nama file config wajib diisi sebelum menyimpan!"})
                        return
                    safe = re.sub(r"[^A-Za-z0-9_\- ]+", "_", re.sub(r"\.txt$", "", raw_name, flags=re.I)).strip(" _")
                    if not safe:
                        self._send_json({"status": "ERROR", "msg": "Nama config tidak valid."})
                        return
                    os.makedirs(CONFIGS_DIR, exist_ok=True)
                    rel = os.path.join("configs", f"{safe}.txt")
                full = resolve_local_path(rel)
                existed = os.path.exists(full)
                if os.path.dirname(full):
                    os.makedirs(os.path.dirname(full), exist_ok=True)
                content = body.get("text")
                if content is None and body.get("cfg") is not None:
                    content = serialize_config(body.get("cfg"))
                content = sanitize_empty_max_loop(content or "")
                hist_id = save_config_history_snapshot(full, new_content=content) if existed else None
                with open(full, "w", encoding="utf-8") as f:
                    f.write(content)
                self._send_json({"status": "OK", "path": to_display_path(full), "name": os.path.splitext(os.path.basename(full))[0], "replaced": existed, "history_saved": bool(hist_id)})

            elif p == "/api/configs/history":
                self._send_json(list_config_history(body.get("path", "")))

            elif p == "/api/configs/restore":
                self._send_json(restore_config_history(body.get("path", ""), body.get("hist_id", "")))

            elif p == "/api/configs/delete":
                full = resolve_local_path(body.get("path", ""))
                if not full or not os.path.isfile(full):
                    self._send_json({"status": "ERROR", "msg": "File config tidak ditemukan."})
                    return
                os.remove(full)
                self._send_json({"status": "OK"})

            elif p == "/api/rules/save":
                rel = str(body.get("path", "")).strip()
                if not rel:
                    self._send_json({"status": "ERROR", "msg": "Nama file rules wajib diisi."})
                    return
                if not rel.lower().startswith("rules"):
                    rel = os.path.join("rules", os.path.basename(rel))
                if not rel.lower().endswith((".txt", ".csv")):
                    rel += ".txt"
                full = resolve_local_path(rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as f:
                    f.write(body.get("text", ""))
                self._send_json({"status": "OK", "path": to_display_path(full)})

            elif p == "/api/snippets/save":
                self._send_json(save_snippet_file(body.get("name", ""), body.get("desc", ""), body.get("code", ""), body.get("old_path", "")))

            elif p == "/api/snippets/delete":
                self._send_json(delete_snippet_file(body.get("path", "")))

            elif p == "/api/pcomm/screen":
                target_sess = str(body.get("session", "A")).strip().upper()
                if runner_mgr.is_session_busy(target_sess):
                    self._send_json({"status": "ERROR", "msg": f"Sesi 5250 '{target_sess}' sedang dipakai oleh job RPA aktif. Pilih sesi lain atau hentikan job tersebut dahulu."})
                    return
                term_mgr.release_if_session(target_sess)
                self._send_json(grab_screen_with_candidates(
                    session_name=target_sess,
                    label=body.get("label", ""),
                    row=int(body.get("row") or 0),
                    col_start=int(body.get("col_start") or 0),
                    col_end=int(body.get("col_end") or 0),
                    scan_all=bool(body.get("scan_all", False)),
                    dir_filter=str(body.get("dir_filter", "") or "").strip().lower(),
                    emulator=str(body.get("emulator", "auto") or "auto").strip().lower(),
                ))

            elif p == "/api/pcomm/term/connect":
                target_sess = str(body.get("session", "A")).strip().upper()
                if runner_mgr.is_session_busy(target_sess):
                    self._send_json({"status": "ERROR", "msg": f"Session {target_sess} sedang dipakai oleh job RPA aktif."})
                    return
                self._send_json(term_mgr.interact(
                    target_sess, act="refresh", want_color=bool(body.get("want_color", False)),
                    emulator=str(body.get("emulator", "auto") or "auto").strip().lower(),
                ))

            elif p == "/api/pcomm/term/action":
                target_sess = str(body.get("session", "A")).strip().upper()
                if runner_mgr.is_session_busy(target_sess):
                    self._send_json({"status": "ERROR", "msg": f"Session {target_sess} sedang dipakai oleh job RPA aktif."})
                    return
                self._send_json(term_mgr.interact(
                    target_sess,
                    act=body.get("action", "refresh"),
                    row=int(body.get("row") or 0),
                    col=int(body.get("col") or 0),
                    text=body.get("text", ""),
                    key=body.get("key", ""),
                    want_color=bool(body.get("want_color", False)),
                    record=bool(body.get("record", False)),
                    emulator=str(body.get("emulator", "auto") or "auto").strip().lower(),
                    force_fill_row=bool(body.get("force_fill_row", False)),
                ))

            elif p == "/api/pcomm/term/launch_ws":
                ws_p = str(body.get("ws_profile") or "").strip()
                if not ws_p:
                    ws_p = browse_native_file("Select Emulator Profile (.ws / .hod)", "Emulator Profile (*.ws;*.hod)|*.ws;*.hod|PCOMM (*.ws)|*.ws|IBM ACS (*.hod)|*.hod|All Files (*.*)|*.*", BASE_DIR, "open")
                if not ws_p:
                    self._send_json({"status": "CANCEL"})
                    return
                self._send_json(term_mgr.launch_ws(
                    ws_p,
                    want_color=bool(body.get("want_color", False)),
                    emulator=str(body.get("emulator", "auto") or "auto").strip().lower(),
                ))

            elif p == "/api/pcomm/term/disconnect":
                term_mgr.release_if_session("")
                self._send_json({"status": "OK"})

            elif p == "/api/debug/run":
                cfg_obj = body.get("cfg") or parse_config(body.get("config_text", ""))
                steps = body.get("steps")
                if steps is None and body.get("step_dsl"):
                    steps = parse_config("[SETUP]\n" + str(body.get("step_dsl"))).get("setup") or []
                dbg_mode = bool(body.get("debug_mode", False))
                dbg_scope = str(body.get("debug_scope") or ("section" if dbg_mode else "step"))
                dbg_cfg_text = build_debug_runner_config(
                    cfg_obj, steps_to_run=steps or [],
                    session_name=body.get("session", "A"),
                    sample_vars=body.get("sample_vars") or {},
                    debug_scope=dbg_scope,
                    active_section=body.get("active_section", "setup"),
                    use_real_data=bool(body.get("use_real_data", False)),
                )
                if workflow_requires_5250(parse_config(dbg_cfg_text)):
                    term_mgr.release_if_session(body.get("session", "A"))
                gate = run_full_preflight_gate(dbg_cfg_text, {}, check_session=True)
                if not gate["ok"]:
                    self._send_json({"status": "ERROR", "msg": gate["errors"][0], "errors": gate["errors"], "warnings": gate["warnings"]})
                    return
                res = runner_mgr.start_jobs(
                    [{"name": f"DBG_{body.get('label', 'STEP')}", "config_text": dbg_cfg_text, "overrides": {}}],
                    stop_on_error=True, record_history=False, scope="debug",
                    debug_vars_path=DEBUG_VARS_FILE, debug_mode=dbg_mode,
                )
                self._send_json(res)

            elif p == "/api/debug/action":
                self._send_json(runner_mgr.send_debug_action(body.get("action", "continue"), job_id=body.get("job_id")))

            elif p == "/api/debug/reset_vars":
                reset_debug_vars()
                self._send_json({"status": "OK"})

            elif p == "/api/monitor/job_logs":
                self._send_json(runner_mgr.get_job_logs(body.get("job_id")))

            elif p == "/api/monitor/trace_view":
                self._send_json(read_screen_trace_file(body.get("path", "")))

            elif p == "/api/monitor/clear_finished":
                self._send_json(runner_mgr.clear_finished())

            elif p == "/api/schedules/save":
                self._send_json(scheduler_mgr.save_schedule(body))

            elif p == "/api/schedules/toggle":
                self._send_json(scheduler_mgr.toggle_schedule(body.get("id", ""), bool(body.get("enabled", True))))

            elif p == "/api/schedules/delete":
                self._send_json(scheduler_mgr.delete_schedule(body.get("id", "")))

            elif p == "/api/schedules/run_now":
                self._send_json(scheduler_mgr.trigger_schedule(body.get("id", ""), manual=True))

            elif p == "/api/package/export":
                name = str(body.get("name", "modul")).strip() or "modul"
                out_z = browse_native_file("Export Paket Modul RPA (.zip)", "Paket Modul (*.zip)|*.zip", BASE_DIR, "save", f"paket_{name}.zip")
                if not out_z:
                    self._send_json({"status": "CANCEL"})
                    return
                self._send_json(export_module_package(name, body.get("config_text", ""), out_z))

            elif p == "/api/package/import":
                in_z = browse_native_file("Import Paket Modul RPA (.zip)", "Paket Modul (*.zip)|*.zip", BASE_DIR, "open")
                if not in_z:
                    self._send_json({"status": "CANCEL"})
                    return
                self._send_json(import_module_package(in_z))

            elif p == "/api/maintenance/cleanup":
                self._send_json(cleanup_old_files(body.get("days", 30)))

            elif p == "/api/auth/load":
                full = resolve_local_path(body.get("path", "spv\\auth.enc"))
                dmap, etype, exists = read_vault_meta(full)
                self._send_json({
                    "status": "OK", "exists": exists, "encryption": etype,
                    "profiles": [{"orig_alias": k, "alias": k, "user": v.get("user", ""), "has_password": bool(v.get("pass", ""))} for k, v in dmap.items()],
                })

            elif p == "/api/auth/verify":
                full = resolve_local_path(body.get("path", "spv\\auth.enc"))
                alias, cand = normalize_alias(body.get("alias", "")), str(body.get("password", ""))
                dmap, _, _ = read_vault_meta(full)
                if alias not in dmap:
                    self._send_json({"status": "ERROR", "msg": f"Profil '{alias}' tidak ditemukan."})
                    return
                saved = str(dmap[alias].get("pass", ""))
                ok = bool(saved) and hmac.compare_digest(saved.encode("utf-8"), cand.encode("utf-8"))
                if not ok:
                    time.sleep(0.15)
                self._send_json({"status": "OK", "valid": ok})

            elif p == "/api/auth/set_profile":
                full = resolve_local_path(body.get("path", "spv\\auth.enc"))
                mode = str(body.get("mode", "add")).lower()
                alias, orig = normalize_alias(body.get("alias", "")), normalize_alias(body.get("orig_alias", "") or body.get("alias", ""))
                user, pwd, conf = str(body.get("user", "")).strip(), str(body.get("password", "")), str(body.get("confirm_password", ""))
                if not pwd or not hmac.compare_digest(pwd.encode("utf-8"), conf.encode("utf-8")):
                    self._send_json({"status": "ERROR", "msg": "Password kosong atau konfirmasi tidak cocok."})
                    return
                dmap, _, _ = read_vault_meta(full)
                if mode == "add":
                    if not alias or not user:
                        self._send_json({"status": "ERROR", "msg": "Alias dan User ID wajib diisi."})
                        return
                    if alias in dmap:
                        self._send_json({"status": "ERROR", "msg": f"Profil '{alias}' sudah ada."})
                        return
                    dmap[alias] = {"user": user, "pass": pwd}
                else:
                    if orig not in dmap:
                        self._send_json({"status": "ERROR", "msg": f"Profil '{orig}' tidak ditemukan."})
                        return
                    dmap[orig]["pass"] = pwd
                write_vault_file(full, dmap)
                self._send_json({"status": "OK", "count": len(dmap), "path": to_display_path(full)})

            elif p == "/api/auth/save_meta":
                full = resolve_local_path(body.get("path", "spv\\auth.enc"))
                old_map, _, _ = read_vault_meta(full)
                new_map = {}
                for r in (body.get("profiles") or []):
                    na, oa = normalize_alias(r.get("alias", "")), normalize_alias(r.get("orig_alias", "") or r.get("alias", ""))
                    if not na or na in new_map or oa not in old_map:
                        self._send_json({"status": "ERROR", "msg": f"Data profil '{na or oa}' tidak valid/duplikat."})
                        return
                    new_map[na] = {"user": str(r.get("user", "")).strip(), "pass": old_map[oa].get("pass", "")}
                write_vault_file(full, new_map)
                self._send_json({"status": "OK", "count": len(new_map), "path": to_display_path(full)})

            elif p == "/api/runner/start":
                term_mgr.release_if_session("")
                jobs = body.get("jobs") or [{
                    "name": body.get("name", ""), "config_path": body.get("config_path", ""),
                    "config_text": body.get("config_text", ""), "overrides": body.get("overrides", {}),
                }]
                is_parallel = bool(body.get("parallel", False))
                all_errs, all_warns, any_excel_locked = [], [], False
                seen_parallel_sessions = {}
                seen_parallel_outputs = {}
                for j_idx, jb in enumerate(jobs, start=1):
                    ct = jb.get("config_text", "")
                    if not ct and jb.get("config_path"):
                        fp = resolve_local_path(jb["config_path"])
                        if not os.path.isfile(fp):
                            all_errs.append(f"Job #{j_idx}: Config tidak ditemukan ({jb['config_path']}).")
                            continue
                        with open(fp, "r", encoding="utf-8", errors="replace") as f:
                            ct = f.read()
                    gate = run_full_preflight_gate(ct, jb.get("overrides"), check_session=True)
                    if gate.get("excel_locked"):
                        any_excel_locked = True
                    j_label = jb.get("name") or f"Job #{j_idx}"
                    if not gate["ok"]:
                        prefix = f"[{j_label}] " if len(jobs) > 1 else ""
                        all_errs.extend(prefix + e for e in gate["errors"])
                    all_warns.extend(gate.get("warnings") or [])
                    if is_parallel and len(jobs) > 1 and ct:
                        eff_h = (parse_config(apply_header_overrides(ct, jb.get("overrides") or {})).get("headers") or {})
                        eff_sess = str(eff_h.get("session") or "A").strip().upper()
                        if eff_sess and eff_sess != "AUTO":
                            if eff_sess in seen_parallel_sessions:
                                all_errs.append(
                                    f"Konflik Sesi Paralel: '{seen_parallel_sessions[eff_sess]}' dan '{j_label}' sama-sama memakai Sesi {eff_sess}. Pilih sesi berbeda atau AUTO."
                                )
                            else:
                                seen_parallel_sessions[eff_sess] = j_label
                        eff_mode = str(eff_h.get("mode") or "none").strip().lower()
                        eff_out = str(eff_h.get("output_path") or (eff_h.get("source_path") if eff_mode != "none" else "") or "").strip()
                        if eff_out:
                            norm_out = os.path.normcase(os.path.abspath(resolve_local_path(eff_out)))
                            if norm_out in seen_parallel_outputs:
                                all_errs.append(
                                    f"Konflik File Output Paralel: '{seen_parallel_outputs[norm_out]}' dan '{j_label}' sama-sama menulis ke '{eff_out}'."
                                )
                            else:
                                seen_parallel_outputs[norm_out] = j_label
                if all_errs:
                    self._send_json({
                        "status": "ERROR",
                        "msg": all_errs[0],
                        "excel_locked": any_excel_locked,
                        "errors": all_errs,
                        "warnings": all_warns,
                    })
                    return
                if is_parallel and len(jobs) > 1:
                    self._send_json(runner_mgr.start_parallel_jobs(jobs, scope="parallel"))
                else:
                    self._send_json(runner_mgr.start_jobs(jobs, stop_on_error=bool(body.get("stop_on_error", True)), scope="main"))

            elif p == "/api/runner/pause":
                self._send_json(runner_mgr.set_pause(bool(body.get("pause", True)), job_id=body.get("job_id")))

            elif p == "/api/runner/stop":
                self._send_json(runner_mgr.stop(job_id=body.get("job_id"), stop_all=bool(body.get("all", False))))

            elif p == "/api/mail/profiles/save":
                self._send_json(save_mail_profile(body))

            elif p == "/api/mail/profiles/delete":
                self._send_json(delete_mail_profile(body.get("alias", ""), wipe_session=bool(body.get("wipe_session", False))))

            elif p == "/api/mail/login":
                self._send_json(launch_owa_login_window(body.get("alias", "")))

            elif p == "/api/mail/check":
                self._send_json(check_owa_session(body.get("alias", "")))

            elif p == "/api/mail/test_send":
                ok, reason = send_email_owa(
                    profile_alias=body.get("alias", ""),
                    to_addrs=body.get("to", ""),
                    subject=body.get("subject", "Test RPA AS/400 Studio (OWA)"),
                    body=body.get("body", "Halo,\n\nIni adalah email uji coba otomatis dari RPA AS/400 Studio via Outlook Web (OWA)."),
                    cc_addrs=body.get("cc", ""),
                    bcc_addrs=body.get("bcc", ""),
                    attachments=[],
                    action=body.get("action", "draft"),
                )
                self._send_json({"status": "OK" if ok else "ERROR", "ok": ok, "reason": reason, "msg": f"Sukses ({reason})" if ok else f"Gagal: {reason}"})

            elif p == "/api/connections/save":
                self._send_json(save_connection_profile(body))

            elif p == "/api/connections/delete":
                self._send_json(delete_connection_profile(body.get("alias", "")))

            elif p == "/api/connections/test":
                ap_t = str(body.get("auth_path", "") or os.path.join("spv", "auth.enc")).strip()
                full_ap_t = resolve_local_path(ap_t)
                auth_v_t = load_auth_vault(full_ap_t) if (full_ap_t and os.path.isfile(full_ap_t)) else {}
                self._send_json(test_connection_profile(body.get("profile") or body.get("alias") or body, auth_vault=auth_v_t))

            elif p == "/api/integration/test_step":
                step = body.get("step") if isinstance(body.get("step"), dict) else {}
                st_type = str(step.get("type", "") or "").strip().lower()
                vars_ctx = read_debug_vars()
                if isinstance(body.get("sample_vars"), dict):
                    vars_ctx.update(body.get("sample_vars"))
                ap = str(body.get("auth_path", "") or os.path.join("spv", "auth.enc")).strip()
                full_ap = resolve_local_path(ap)
                auth_v = load_auth_vault(full_ap) if (full_ap and os.path.isfile(full_ap)) else {}
                req_temp_ds = str(body.get("temp_dataset") or step.get("temp_name") or "").strip()
                if st_type == "tcp_send":
                    res = execute_tcp_send(step, vars_ctx)
                    ingest_integration_result_to_temp_store(_DESIGNER_TEMP_STORE, "tcp_send", req_temp_ds, res)
                elif st_type == "http_req":
                    res = execute_http_request(step, vars_ctx, auth_vault=auth_v)
                    ingest_integration_result_to_temp_store(_DESIGNER_TEMP_STORE, "http_req", req_temp_ds, res)
                elif st_type == "mft_sftp":
                    mft_test_step = dict(step)
                    wt_note = None
                    try:
                        wt_chk = str(mft_test_step.get("wait_timeout", "120") or "120").strip()
                        if wt_chk and float(wt_chk) <= 0:
                            mft_test_step["wait_timeout"] = "60"
                            wt_note = "[LIVE TEST] Wait Timeout = 0 (tanpa batas) dibatasi otomatis 60s saat uji coba agar browser tidak menggantung; saat Run/Debug penuh tetap menunggu hingga selesai/Stop."
                    except Exception:
                        pass
                    res = execute_mft_sftp(mft_test_step, vars_ctx, auth_vault=auth_v)
                    if wt_note and isinstance(res, dict):
                        res["logs"] = [wt_note] + list(res.get("logs") or [])
                    ingest_integration_result_to_temp_store(_DESIGNER_TEMP_STORE, "mft_sftp", req_temp_ds, res)
                elif st_type == "sql_exec":
                    grp_steps = body.get("group_steps")
                    if isinstance(grp_steps, list) and grp_steps:
                        res = execute_sql_group_steps(
                            grp_steps,
                            vars_ctx,
                            auth_vault=auth_v,
                            dry_run=bool(body.get("dry_run", False)),
                            is_live_test=True,
                            group_name=str(body.get("group_name", "") or step.get("sql_group", "") or ""),
                        )
                    else:
                        res = execute_sql_step(
                            step,
                            vars_ctx,
                            auth_vault=auth_v,
                            dry_run=bool(body.get("dry_run", False)),
                            is_live_test=True,
                        )
                    sm_test = str(step.get("mode", "query") or "query").strip().lower()
                    if sm_test not in ("tx", "transaction", "group"):
                        ingest_integration_result_to_temp_store(_DESIGNER_TEMP_STORE, "sql_exec", req_temp_ds, res)
                elif st_type == "cl_cmd":
                    res = execute_cl_cmd_step(
                        step,
                        vars_ctx,
                        auth_vault=auth_v,
                        is_live_test=True,
                    )
                    ingest_integration_result_to_temp_store(_DESIGNER_TEMP_STORE, "cl_cmd", req_temp_ds, res)
                elif st_type == "find_data":
                    res = execute_find_data_step(
                        step,
                        vars_ctx,
                        temp_store=_DESIGNER_TEMP_STORE,
                    )
                else:
                    self._send_json({"status": "ERROR", "ok": False, "msg": f"Tipe step integrasi tidak dikenal: {st_type}"})
                    return
                merge_debug_vars(res.get("vars") or {})
                self._send_json({
                    "status": "OK" if res.get("ok") else "ERROR",
                    "ok": bool(res.get("ok")),
                    "summary": res.get("summary", ""),
                    "vars": res.get("vars") or {},
                    "status_code": res.get("status_code", 0),
                    "body": res.get("body", res.get("resp", res.get("content", ""))),
                    "resp_headers": res.get("resp_headers") or {},
                    "req_headers_masked": res.get("req_headers_masked") or {},
                    "columns": res.get("columns") or [],
                    "rows": res.get("rows") or [],
                    "sqlstate": res.get("sqlstate", ""),
                    "sqlcode": res.get("sqlcode", ""),
                    "tx_status": res.get("tx_status", ""),
                    "affected": res.get("affected", 0),
                    "export_file": res.get("export_file", (res.get("vars") or {}).get("CL_EXPORT_FILE", "")),
                    "cmd_executed": res.get("cmd_executed", ""),
                    "spool_text": res.get("spool_text", ""),
                    "spool_count": res.get("spool_count", 0),
                    "joblog_columns": res.get("joblog_columns") or [],
                    "joblog_rows": res.get("joblog_rows") or [],
                    "joblog_text": res.get("joblog_text", ""),
                    "is_table": bool(res.get("is_table", False)),
                    "table_source": res.get("table_source", "raw"),
                    "msg_id": res.get("msg_id", ""),
                    "msg_text": res.get("msg_text", ""),
                    "temp_dataset": res.get("temp_dataset", ""),
                    "found": bool(res.get("found", False)),
                    "row_num": res.get("row_num", 0),
                    "match_count": res.get("match_count", 0),
                    "logs": res.get("logs") or [],
                })

            elif p == "/api/studio_settings/save":
                adm_tok = str(self.headers.get("X-RPA-Admin-Token") or body.get("admin_token") or "").strip()
                cur_st = load_studio_settings()
                if not is_studio_admin(cur_st, admin_token=adm_tok):
                    self._send_json({"status": "ERROR", "msg": "Akses ditolak: buka kunci Admin terlebih dahulu untuk mengubah Studio Settings."}, 403)
                    return
                new_st = body.get("settings") if isinstance(body.get("settings"), dict) else body
                saved = save_studio_settings(new_st, preserve_security_secrets=True)
                self._send_json({
                    "status": "OK",
                    "settings": sanitize_studio_settings_for_client(saved),
                    **resolve_effective_studio_profile(saved, admin_token=adm_tok),
                })

            elif p == "/api/studio_settings/reset":
                adm_tok = str(self.headers.get("X-RPA-Admin-Token") or body.get("admin_token") or "").strip()
                cur_st = load_studio_settings()
                if not is_studio_admin(cur_st, admin_token=adm_tok):
                    self._send_json({"status": "ERROR", "msg": "Akses ditolak: buka kunci Admin terlebih dahulu."}, 403)
                    return
                sec_name = str(body.get("section") or "all").strip().lower()
                saved = reset_studio_settings_section(sec_name)
                self._send_json({
                    "status": "OK",
                    "settings": sanitize_studio_settings_for_client(saved),
                    **resolve_effective_studio_profile(saved, admin_token=adm_tok),
                })

            elif p == "/api/studio_settings/admin/set_passcode":
                adm_tok = str(self.headers.get("X-RPA-Admin-Token") or body.get("admin_token") or "").strip()
                cur_st = load_studio_settings()
                if not is_studio_admin(cur_st, admin_token=adm_tok):
                    self._send_json({"status": "ERROR", "msg": "Akses ditolak: buka kunci Admin terlebih dahulu."}, 403)
                    return
                sec = cur_st["security"]
                has_existing = bool(sec.get("passcode_hash") and sec.get("passcode_salt"))
                cur_pw = str(body.get("current_passcode") or "")
                new_pw = str(body.get("new_passcode") or "")
                clear_pw = bool(body.get("clear_passcode", False))
                if has_existing and (new_pw or clear_pw):
                    if not cur_pw and not (adm_tok and adm_tok in _ADMIN_UNLOCKED_TOKENS):
                        if get_current_windows_user_id() not in [str(x).upper() for x in (sec.get("admin_users") or [])]:
                            self._send_json({"status": "ERROR", "msg": "Sandi Admin saat ini wajib diisi."})
                            return
                    if cur_pw and not _verify_admin_passcode(cur_pw, sec.get("passcode_hash"), sec.get("passcode_salt")):
                        self._send_json({"status": "ERROR", "msg": "Sandi Admin saat ini salah."})
                        return
                if clear_pw:
                    sec["passcode_hash"] = ""
                    sec["passcode_salt"] = ""
                elif new_pw:
                    if len(new_pw) < 4:
                        self._send_json({"status": "ERROR", "msg": "Sandi Admin minimal 4 karakter."})
                        return
                    h_hex, s_hex = _hash_admin_passcode(new_pw)
                    sec["passcode_hash"] = h_hex
                    sec["passcode_salt"] = s_hex
                if "admin_users" in body:
                    raw_au = body.get("admin_users") or []
                    if isinstance(raw_au, str):
                        raw_au = [x.strip() for x in re.split(r"[,;\n]+", raw_au) if x.strip()]
                    sec["admin_users"] = [_normalize_user_key(x) for x in raw_au if _normalize_user_key(x) != "DEFAULT"]
                if "allow_profile_switch" in body:
                    sec["allow_profile_switch"] = bool(body.get("allow_profile_switch"))
                if "lock_enabled" in body:
                    want_lock = bool(body.get("lock_enabled"))
                    if want_lock and not (sec.get("passcode_hash") or sec.get("admin_users")):
                        self._send_json({"status": "ERROR", "msg": "Tambahkan minimal 1 Admin User ID atau buat Sandi Admin sebelum mengaktifkan kunci."})
                        return
                    sec["lock_enabled"] = want_lock
                saved = save_studio_settings(cur_st, preserve_security_secrets=False)
                self._send_json({
                    "status": "OK",
                    "settings": sanitize_studio_settings_for_client(saved),
                    **resolve_effective_studio_profile(saved, admin_token=adm_tok),
                })

            elif p == "/api/studio_settings/admin/unlock":
                pw = str(body.get("passcode") or "")
                cur_st = load_studio_settings()
                sec = cur_st.get("security") or {}
                if not sec.get("passcode_hash") or not sec.get("passcode_salt"):
                    self._send_json({"status": "ERROR", "msg": "Sandi Admin belum dibuat."})
                    return
                if not _verify_admin_passcode(pw, sec.get("passcode_hash"), sec.get("passcode_salt")):
                    self._send_json({"status": "ERROR", "msg": "Sandi Admin tidak cocok."}, 401)
                    return
                tok = secrets.token_urlsafe(24)
                uid_now = _normalize_user_key(get_current_windows_user_id())
                _ADMIN_FORCE_LOCKED_USERS.discard(uid_now)
                _ADMIN_UNLOCKED_TOKENS[tok] = {
                    "unlocked_at": time.time(),
                    "user_id": uid_now,
                }
                self._send_json({
                    "status": "OK",
                    "admin_token": tok,
                    "settings": sanitize_studio_settings_for_client(cur_st),
                    **resolve_effective_studio_profile(cur_st, admin_token=tok),
                })

            elif p == "/api/studio_settings/admin/lock":
                adm_tok = str(self.headers.get("X-RPA-Admin-Token") or body.get("admin_token") or "").strip()
                ok_lk, msg_lk, cur_st = force_lock_admin_session(admin_token=adm_tok)
                if not ok_lk:
                    self._send_json({"status": "ERROR", "msg": msg_lk})
                    return
                self._send_json({
                    "status": "OK",
                    "msg": msg_lk,
                    **resolve_effective_studio_profile(cur_st, admin_token=""),
                })

            elif p == "/api/studio_settings/export":
                adm_tok = str(self.headers.get("X-RPA-Admin-Token") or body.get("admin_token") or "").strip()
                cur_st = load_studio_settings()
                if not is_studio_admin(cur_st, admin_token=adm_tok):
                    self._send_json({"status": "ERROR", "msg": "Akses ditolak: buka kunci Admin terlebih dahulu."}, 403)
                    return
                sections = body.get("sections")
                bundle = export_studio_settings_bundle(sections=sections)
                ts_tag = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                self._send_json({
                    "status": "OK",
                    "filename": f"rpa_studio_settings_{ts_tag}.json",
                    "bundle": bundle,
                    "json_text": json.dumps(bundle, indent=2, ensure_ascii=False),
                })

            elif p == "/api/studio_settings/import":
                adm_tok = str(self.headers.get("X-RPA-Admin-Token") or body.get("admin_token") or "").strip()
                cur_st = load_studio_settings()
                if not is_studio_admin(cur_st, admin_token=adm_tok):
                    self._send_json({"status": "ERROR", "msg": "Akses ditolak: buka kunci Admin terlebih dahulu."}, 403)
                    return
                raw_b = body.get("bundle") if body.get("bundle") is not None else body.get("json_text", "")
                res_imp = import_studio_settings_bundle(raw_b, mode=body.get("mode", "merge"))
                if res_imp.get("status") == "OK":
                    st_after = load_studio_settings()
                    res_imp["settings"] = sanitize_studio_settings_for_client(st_after)
                    res_imp.update(resolve_effective_studio_profile(st_after, admin_token=adm_tok))
                self._send_json(res_imp)

            elif p == "/api/shutdown":
                self._send_json({"status": "OK"})
                threading.Thread(target=lambda: (time.sleep(0.3), server_ref.shutdown() if server_ref else None), daemon=True).start()

            else:
                self._send_json({"status": "ERROR", "msg": "Endpoint tidak dikenal."}, 404)
        except Exception as e:
            self._send_json({"status": "ERROR", "msg": str(e)}, 500)


# ==============================================================================
# 8. LAUNCHER DUAL-MODE (--engine FOR 1-EXE SUBPROCESS OR STUDIO UI)
# ==============================================================================

def find_free_port(preferred=8765):
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue
    return 8765


def launch_desktop_window(url):
    for exe in (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ):
        if os.path.exists(exe):
            subprocess.Popen([exe, f"--app={url}", "--window-size=1440,900"])
            return
    webbrowser.open(url)


def run_studio_ui():
    global server_ref
    os.makedirs(CONFIGS_DIR, exist_ok=True)
    os.makedirs(RULES_DIR, exist_ok=True)
    os.makedirs(FLAGS_DIR, exist_ok=True)
    ensure_default_snippets()
    port = find_free_port(8765)
    url = f"http://127.0.0.1:{port}"
    server_ref = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    if sys.stdout is not None:
        print("=" * 64, flush=True)
        print(f"  RPA AS/400 STUDIO berjalan di {url}", flush=True)
        print("  Copyright (c) Hendrawan CBS 2026. All Rights Reserved.", flush=True)
        print("=" * 64, flush=True)
    threading.Thread(target=lambda: (time.sleep(0.4), launch_desktop_window(url)), daemon=True).start()
    try:
        server_ref.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        scheduler_mgr.close()
        term_mgr.release_if_session("")
        runner_mgr.stop(stop_all=True)
        server_ref.server_close()


def _cli_opt(argv, flag):
    if flag in argv:
        idx = argv.index(flag)
        if idx + 1 < len(argv):
            return argv[idx + 1]
    return None


def main():
    maybe_handle_ssh_askpass()
    if "--engine" in sys.argv:
        idx = sys.argv.index("--engine")
        cfg_path = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else ""
        sys.exit(run_engine(
            cfg_path,
            debug_vars_path=_cli_opt(sys.argv, "--debug-vars"),
            debug_mode=("--debug-mode" in sys.argv),
            debug_state_path=_cli_opt(sys.argv, "--debug-state"),
            debug_cmd_path=_cli_opt(sys.argv, "--debug-cmd"),
            monitor_state_path=_cli_opt(sys.argv, "--monitor-state"),
        ))
    run_studio_ui()


if __name__ == "__main__":
    main()
