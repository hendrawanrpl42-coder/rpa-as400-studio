# ==============================================================================
# RPA AS/400 OUTLOOK WEB (OWA) MULTI-PROFILE MAIL & AUTO-ZIP ENGINE
# Zero External Pip Dependencies | Native Edge CDP (RFC 6455 WebSocket)
# Supports Microsoft 365 OWA & Exchange On-Premise OWA | 1-EXE Standalone Ready
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

import base64
import glob
import hashlib
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import threading
import time
import urllib.request
import zipfile
from urllib.parse import urlparse

from rpa_table_core import BASE_DIR, resolve_local_path, to_display_path

MAIL_PROFILES_ROOT = os.path.join(BASE_DIR, "data", "mail_profiles")
MAIL_PROFILES_JSON = os.path.join(MAIL_PROFILES_ROOT, "profiles.json")
DEFAULT_OWA_URL = "https://outlook.cloud.microsoft/mail/"
NO_WINDOW_FLAG = getattr(subprocess, "CREATE_NO_WINDOW", 0)
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}

_PROFILE_LOCKS_GUARD = threading.Lock()
_PROFILE_LOCKS = {}


def _get_profile_lock(alias):
    key = normalize_mail_alias(alias) or "DEFAULT"
    with _PROFILE_LOCKS_GUARD:
        if key not in _PROFILE_LOCKS:
            _PROFILE_LOCKS[key] = threading.Lock()
        return _PROFILE_LOCKS[key]


def _get_cdp_meta_path(edge_dir):
    return os.path.join(edge_dir, ".rpa_cdp.json")


def _write_cdp_meta(edge_dir, port, pid):
    try:
        os.makedirs(edge_dir, exist_ok=True)
        with open(_get_cdp_meta_path(edge_dir), "w", encoding="utf-8") as f:
            json.dump({"port": int(port), "pid": int(pid), "ts": time.time()}, f)
    except Exception:
        pass


def _read_cdp_meta(edge_dir):
    p = _get_cdp_meta_path(edge_dir)
    if not os.path.isfile(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def _probe_cdp_version(port, timeout=1.2):
    if not port:
        return None
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{int(port)}/json/version", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        if isinstance(data, dict) and data.get("webSocketDebuggerUrl"):
            return data
    except Exception:
        pass
    return None


_PS_INSPECT_EDGE_DIR = r"""
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$cfg = ([Console]::In.ReadToEnd()) | ConvertFrom-Json
$needle = ([string]$cfg.edge_dir).ToLower().TrimEnd('\')
$killHidden = [bool]$cfg.kill_hidden
$procs = @()
try {
    $all = Get-CimInstance Win32_Process -Filter "Name='msedge.exe' OR Name='chrome.exe'" -ErrorAction SilentlyContinue
    foreach ($p in $all) {
        $cmd = [string]$p.CommandLine
        if (-not $cmd) { continue }
        $escNeedle = [regex]::Escape($needle)
        if ($cmd.ToLower() -match "(?:^|[\s""'=])" + $escNeedle + "(?:\\)?(?:$|[\s""'])") {
            $hasWin = $false
            try {
                $gp = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
                if ($null -ne $gp -and $gp.MainWindowHandle -ne 0) { $hasWin = $true }
            } catch {}
            $cdpPort = 0
            if ($cmd -match '--remote-debugging-port=(\d+)') { $cdpPort = [int]$Matches[1] }
            $procs += @{ pid = [int]$p.ProcessId; has_win = $hasWin; cdp_port = $cdpPort }
        }
    }
} catch {}
$anyVis = ($procs | Where-Object { $_.has_win }).Count -gt 0
$killed = 0
if ($killHidden -and (-not $anyVis) -and $procs.Count -gt 0) {
    foreach ($it in $procs) {
        try { Stop-Process -Id $it.pid -Force -ErrorAction SilentlyContinue; $killed++ } catch {}
    }
}
Write-Output (@{ count = $procs.Count; any_visible = $anyVis; killed = $killed; procs = @($procs) } | ConvertTo-Json -Compress -Depth 4)
"""


def _inspect_edge_profile_procs(edge_dir, kill_if_all_hidden=False):
    ps_exe = r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe"
    if not os.path.exists(ps_exe):
        ps_exe = "powershell.exe"
    try:
        res = subprocess.run(
            [ps_exe, "-NoProfile", "-Command", _PS_INSPECT_EDGE_DIR],
            input=json.dumps({"edge_dir": os.path.abspath(edge_dir), "kill_hidden": bool(kill_if_all_hidden)}, ensure_ascii=False),
            capture_output=True, text=True, encoding="utf-8", timeout=8, creationflags=NO_WINDOW_FLAG,
        )
        lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
        if lines:
            return json.loads(lines[-1])
    except Exception:
        pass
    return {"count": 0, "any_visible": False, "killed": 0, "procs": []}



# ==============================================================================
# 1. MULTI-PROFILE MANAGEMENT (data\mail_profiles\profiles.json)
# ==============================================================================

def normalize_mail_alias(alias):
    return re.sub(r"[^A-Za-z0-9_\-]+", "_", str(alias or "").strip().upper()).strip("_")


def get_profile_edge_dir(alias):
    safe = normalize_mail_alias(alias) or "DEFAULT"
    return os.path.join(MAIL_PROFILES_ROOT, f"edge_{safe}")


def has_profile_session_data(alias):
    d = get_profile_edge_dir(alias)
    if not os.path.isdir(d):
        return False
    for rel in (
        os.path.join("Default", "Network", "Cookies"),
        os.path.join("Default", "Cookies"),
        os.path.join("Default", "Local Storage", "leveldb"),
    ):
        if os.path.exists(os.path.join(d, rel)):
            return True
    return False


def load_mail_profiles():
    if not os.path.isfile(MAIL_PROFILES_JSON):
        return []
    try:
        with open(MAIL_PROFILES_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        out = []
        for item in data:
            if not isinstance(item, dict):
                continue
            al = normalize_mail_alias(item.get("alias", ""))
            if not al:
                continue
            out.append({
                "alias": al,
                "owa_url": str(item.get("owa_url") or DEFAULT_OWA_URL).strip() or DEFAULT_OWA_URL,
                "default_cc": str(item.get("default_cc") or "").strip(),
                "default_bcc": str(item.get("default_bcc") or "").strip(),
                "signature": str(item.get("signature") or ""),
                "max_mb": max(1, int(float(item.get("max_mb") or 10))),
                "timeout_sec": max(15, int(float(item.get("timeout_sec") or 45))),
                "has_session": has_profile_session_data(al),
                "edge_dir": to_display_path(get_profile_edge_dir(al)),
            })
        return out
    except Exception:
        return []


def get_mail_profile(alias):
    al = normalize_mail_alias(alias)
    profiles = load_mail_profiles()
    if not profiles:
        return None
    if not al:
        return profiles[0]
    for p in profiles:
        if p["alias"] == al:
            return p
    return None


def save_mail_profile(payload):
    alias = normalize_mail_alias(payload.get("alias", ""))
    orig_alias = normalize_mail_alias(payload.get("orig_alias", "") or alias)
    if not alias:
        return {"status": "ERROR", "msg": "Alias profil email wajib diisi (contoh: MAIL_OPS)."}
    owa_url = str(payload.get("owa_url") or DEFAULT_OWA_URL).strip() or DEFAULT_OWA_URL
    if not re.match(r"^https?://", owa_url, re.I):
        owa_url = "https://" + owa_url

    profiles = load_mail_profiles()
    # Rename edge folder if alias changed
    if orig_alias and orig_alias != alias:
        old_dir = get_profile_edge_dir(orig_alias)
        new_dir = get_profile_edge_dir(alias)
        if os.path.isdir(old_dir) and not os.path.exists(new_dir):
            try:
                os.rename(old_dir, new_dir)
            except Exception:
                pass

    new_rec = {
        "alias": alias,
        "owa_url": owa_url,
        "default_cc": str(payload.get("default_cc") or "").strip(),
        "default_bcc": str(payload.get("default_bcc") or "").strip(),
        "signature": str(payload.get("signature") or ""),
        "max_mb": max(1, int(float(payload.get("max_mb") or 10))),
        "timeout_sec": max(15, int(float(payload.get("timeout_sec") or 45))),
    }

    updated = False
    clean_list = []
    for p in profiles:
        if p["alias"] == orig_alias or p["alias"] == alias:
            if not updated:
                clean_list.append(new_rec)
                updated = True
        else:
            clean_list.append({k: p[k] for k in ("alias", "owa_url", "default_cc", "default_bcc", "signature", "max_mb", "timeout_sec")})
    if not updated:
        clean_list.append(new_rec)

    os.makedirs(MAIL_PROFILES_ROOT, exist_ok=True)
    with open(MAIL_PROFILES_JSON, "w", encoding="utf-8") as f:
        json.dump(clean_list, f, indent=2, ensure_ascii=False)
    os.makedirs(get_profile_edge_dir(alias), exist_ok=True)
    return {"status": "OK", "alias": alias, "profiles": load_mail_profiles()}


def delete_mail_profile(alias, wipe_session=False):
    al = normalize_mail_alias(alias)
    if not al:
        return {"status": "ERROR", "msg": "Alias profil tidak valid."}
    profiles = load_mail_profiles()
    remain = [
        {k: p[k] for k in ("alias", "owa_url", "default_cc", "default_bcc", "signature", "max_mb", "timeout_sec")}
        for p in profiles if p["alias"] != al
    ]
    os.makedirs(MAIL_PROFILES_ROOT, exist_ok=True)
    with open(MAIL_PROFILES_JSON, "w", encoding="utf-8") as f:
        json.dump(remain, f, indent=2, ensure_ascii=False)
    if wipe_session:
        ed = get_profile_edge_dir(al)
        if os.path.isdir(ed):
            try:
                shutil.rmtree(ed, ignore_errors=True)
            except Exception:
                pass
    return {"status": "OK", "profiles": load_mail_profiles()}


def find_edge_exe():
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Microsoft\Edge\Application\msedge.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return ""


def launch_owa_login_window(alias):
    prof = get_mail_profile(alias)
    if not prof:
        return {"status": "ERROR", "msg": f"Profil email '{alias}' tidak ditemukan. Simpan profil dahulu."}
    edge = find_edge_exe()
    if not edge:
        return {"status": "ERROR", "msg": "Microsoft Edge / Chrome tidak ditemukan di PC ini."}
    ed = get_profile_edge_dir(prof["alias"])
    os.makedirs(ed, exist_ok=True)

    # Bersihkan proses zombie/background (tanpa jendela terlihat) yang mungkin mengunci folder profil
    info = _inspect_edge_profile_procs(ed, kill_if_all_hidden=True)
    if info.get("killed", 0) > 0:
        time.sleep(0.5)

    # Jika sudah ada jendela Login OWA aktif dengan CDP, gunakan port yang ada agar tidak bentrok
    meta = _read_cdp_meta(ed)
    if meta and _probe_cdp_version(meta.get("port")):
        try:
            ver = _probe_cdp_version(meta.get("port"))
            b_cdp = SimpleCDPClient(ver["webSocketDebuggerUrl"], timeout=10.0)
            try:
                b_cdp.send("Target.createTarget", {"url": prof["owa_url"]})
            finally:
                b_cdp.close()
            return {
                "status": "OK",
                "msg": f"Jendela Login OWA '{prof['alias']}' sudah terbuka & terhubung CDP. Anda boleh membiarkannya terbuka atau menutupnya — bot tetap bisa kirim email di background.",
            }
        except Exception:
            pass

    port = _find_free_local_port()
    cmd = [
        edge,
        f"--user-data-dir={ed}",
        f"--remote-debugging-port={port}",
        "--remote-debugging-allow-origins=*",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-mode",
        "--new-window",
        prof["owa_url"],
    ]
    proc = subprocess.Popen(cmd)
    _write_cdp_meta(ed, port, proc.pid)
    return {
        "status": "OK",
        "msg": f"Jendela Login OWA untuk '{prof['alias']}' dibuka. Selesaikan login + MFA; jendela boleh dibiarkan terbuka ataupun ditutup — pengiriman email tetap berjalan otomatis tanpa jendela baru.",
    }


# ==============================================================================
# 2. ATTACHMENT COLLECTOR & AUTO-ZIP ENGINE (WITH MAX_MB SIZE GUARD)
# ==============================================================================

def _split_attach_tokens(spec):
    raw = str(spec or "").strip()
    if not raw:
        return []
    parts = [p.strip().strip('"').strip("'") for p in re.split(r"[;\r\n]+", raw)]
    return [p for p in parts if p]


def collect_runtime_files(attach_spec, runtime_ctx=None, base_dir=None):
    """
    Resolves dynamic tokens (@DUMPS, @ERRORS, @SNAPS, @ARTIFACTS, @LOG, @EXCEL/@OUTPUT),
    wildcards (*.txt), and direct file paths into a deduplicated list of existing absolute paths.
    """
    ctx = runtime_ctx or {}
    bdir = base_dir or BASE_DIR
    found = []
    seen = set()

    def _add(p):
        if not p:
            return
        ap = os.path.abspath(resolve_local_path(p, bdir))
        if os.path.isfile(ap):
            key = ap.lower()
            if key not in seen:
                seen.add(key)
                found.append(ap)

    for tok in _split_attach_tokens(attach_spec):
        up = tok.upper()
        if up == "@DUMPS":
            for fp in (ctx.get("dump_files") or []):
                _add(fp)
        elif up == "@ERRORS":
            for fp in (ctx.get("error_files") or []):
                _add(fp)
        elif up == "@SNAPS":
            for fp in (ctx.get("snap_files") or []):
                _add(fp)
        elif up == "@LOG":
            _add(ctx.get("log_file", ""))
        elif up in ("@EXCEL", "@OUTPUT"):
            _add(ctx.get("output_file", ""))
        elif up == "@ARTIFACTS":
            for key_name in ("dump_files", "error_files", "snap_files", "artifacts"):
                for fp in (ctx.get(key_name) or []):
                    _add(fp)
            _add(ctx.get("log_file", ""))
            _add(ctx.get("output_file", ""))
        elif "*" in tok or "?" in tok:
            pat = resolve_local_path(tok, bdir)
            for match_p in sorted(glob.glob(pat)):
                _add(match_p)
        else:
            _add(tok)
    return found


def _write_zip_from_files(file_paths, out_zip_path):
    os.makedirs(os.path.dirname(out_zip_path) or ".", exist_ok=True)
    used_arcnames = {}
    with zipfile.ZipFile(out_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in file_paths:
            base = os.path.basename(fp)
            key = base.lower()
            if key in used_arcnames:
                used_arcnames[key] += 1
                stem, ext = os.path.splitext(base)
                arc = f"{stem}_{used_arcnames[key]}{ext}"
            else:
                used_arcnames[key] = 1
                arc = base
            zf.write(fp, arcname=arc)
    return os.path.getsize(out_zip_path)


def prepare_attachments(
    attach_spec,
    runtime_ctx=None,
    zip_mode=False,
    zip_name="",
    max_mb=10.0,
    mail_pack_dir="",
    base_dir=None,
):
    """
    Mengumpulkan file runtime, opsional membungkus jadi 1 file .zip, dan menerapkan batas max_mb.
    Jika ukuran > max_mb, file gambar besar (.png/.jpg) otomatis dipangkas dahulu agar dump/log tetap terkirim.
    """
    bdir = base_dir or BASE_DIR
    raw_files = collect_runtime_files(attach_spec, runtime_ctx=runtime_ctx, base_dir=bdir)
    if not raw_files:
        return {
            "files": [],
            "zip_path": "",
            "raw_count": 0,
            "included_count": 0,
            "stripped_images": False,
            "warning": "",
        }

    max_bytes = max(0, int(float(max_mb or 0) * 1024 * 1024))
    warn_parts = []
    stripped_images = False

    if zip_mode:
        pack_dir = resolve_local_path(mail_pack_dir or os.path.join("logs", "mail_pack"), bdir)
        os.makedirs(pack_dir, exist_ok=True)
        zn = str(zip_name or "").strip()
        if zn:
            if os.path.isabs(zn) or ("\\" in zn) or ("/" in zn):
                out_zip = resolve_local_path(zn, bdir)
            else:
                out_zip = os.path.join(pack_dir, zn)
        else:
            rname = re.sub(r"[^A-Za-z0-9_\-]+", "_", str((runtime_ctx or {}).get("run_name") or "RPA_Mail"))
            out_zip = os.path.join(pack_dir, f"mail_pack_{rname}_{time.strftime('%Y%m%d_%H%M%S')}.zip")
        if not out_zip.lower().endswith(".zip"):
            out_zip += ".zip"

        work_files = list(raw_files)
        z_size = _write_zip_from_files(work_files, out_zip)

        if max_bytes > 0 and z_size > max_bytes:
            non_imgs = [fp for fp in work_files if os.path.splitext(fp)[1].lower() not in IMAGE_EXTS]
            if non_imgs and len(non_imgs) < len(work_files):
                stripped_images = True
                work_files = non_imgs
                z_size = _write_zip_from_files(work_files, out_zip)
                warn_parts.append(
                    f"Ukuran ZIP awal melebihi batas {max_mb} MB; lampiran gambar otomatis dilepas dan hanya menyertakan {len(work_files)} file dump/log/data."
                )

        if max_bytes > 0 and z_size > max_bytes:
            # Drop largest files until within max_mb
            sorted_small = sorted(work_files, key=lambda p: os.path.getsize(p))
            kept = []
            for fp in sorted_small:
                trial = kept + [fp]
                if _write_zip_from_files(trial, out_zip) <= max_bytes:
                    kept = trial
                else:
                    break
            if kept:
                work_files = kept
                _write_zip_from_files(work_files, out_zip)
                warn_parts.append(f"Sebagian file besar dipangkas agar ZIP tetap <= {max_mb} MB ({len(work_files)} file disertakan).")
            else:
                try:
                    os.remove(out_zip)
                except Exception:
                    pass
                return {
                    "files": [],
                    "zip_path": "",
                    "raw_count": len(raw_files),
                    "included_count": 0,
                    "stripped_images": stripped_images,
                    "warning": f"Semua file melebihi batas max_mb={max_mb} MB sehingga lampiran dilewati.",
                }

        return {
            "files": [os.path.abspath(out_zip)],
            "zip_path": os.path.abspath(out_zip),
            "raw_count": len(raw_files),
            "included_count": len(work_files),
            "stripped_images": stripped_images,
            "warning": " ".join(warn_parts),
        }

    # Non-ZIP mode: attach individual files with max_mb guard
    work_files = list(raw_files)
    total_sz = sum(os.path.getsize(fp) for fp in work_files)
    if max_bytes > 0 and total_sz > max_bytes:
        non_imgs = [fp for fp in work_files if os.path.splitext(fp)[1].lower() not in IMAGE_EXTS]
        if non_imgs and len(non_imgs) < len(work_files):
            stripped_images = True
            work_files = non_imgs
            total_sz = sum(os.path.getsize(fp) for fp in work_files)
            warn_parts.append(f"Total lampiran > {max_mb} MB; file gambar dilepas agar dump/log tetap terkirim.")
    if max_bytes > 0 and total_sz > max_bytes:
        kept, acc = [], 0
        for fp in sorted(work_files, key=lambda p: os.path.getsize(p)):
            sz = os.path.getsize(fp)
            if acc + sz <= max_bytes:
                kept.append(fp)
                acc += sz
        work_files = kept
        warn_parts.append(f"Sebagian file dipangkas agar total <= {max_mb} MB.")

    return {
        "files": work_files,
        "zip_path": "",
        "raw_count": len(raw_files),
        "included_count": len(work_files),
        "stripped_images": stripped_images,
        "warning": " ".join(warn_parts),
    }


# ==============================================================================
# 3. PURE-PYTHON RFC 6455 WEBSOCKET & CHROME DEVTOOLS PROTOCOL (CDP) CLIENT
# ==============================================================================

def _find_free_local_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class SimpleCDPClient:
    def __init__(self, ws_url, timeout=20.0):
        self.ws_url = ws_url
        self.timeout = float(timeout)
        self.sock = None
        self._msg_id = 0
        self._events = []
        self._connect()

    def _connect(self):
        u = urlparse(self.ws_url)
        host = u.hostname or "127.0.0.1"
        port = u.port or 80
        path = u.path or "/"
        if u.query:
            path += "?" + u.query

        self.sock = socket.create_connection((host, port), timeout=self.timeout)
        self.sock.settimeout(self.timeout)

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode("ascii"))

        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("CDP WebSocket handshake ditutup server.")
            resp += chunk
        header_part = resp.split(b"\r\n\r\n", 1)[0].decode("latin1", errors="replace")
        if " 101 " not in header_part.splitlines()[0]:
            raise RuntimeError(f"CDP WebSocket handshake gagal: {header_part.splitlines()[0]}")
        self._leftover = resp.split(b"\r\n\r\n", 1)[1]

    def _recv_exact(self, n):
        buf = bytearray()
        if self._leftover:
            take = min(n, len(self._leftover))
            buf.extend(self._leftover[:take])
            self._leftover = self._leftover[take:]
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise RuntimeError("Koneksi CDP terputus saat membaca frame.")
            buf.extend(chunk)
        return bytes(buf)

    def _send_frame(self, opcode, payload_bytes):
        mask = os.urandom(4)
        length = len(payload_bytes)
        header = bytearray([0x80 | (opcode & 0x0F)])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload_bytes))
        self.sock.sendall(bytes(header) + masked)

    def _recv_message(self, timeout=None):
        old_to = self.sock.gettimeout()
        if timeout is not None:
            self.sock.settimeout(timeout)
        try:
            chunks = []
            while True:
                b1, b2 = self._recv_exact(2)
                fin = (b1 & 0x80) != 0
                opcode = b1 & 0x0F
                masked = (b2 & 0x80) != 0
                length = b2 & 0x7F
                if length == 126:
                    length = struct.unpack("!H", self._recv_exact(2))[0]
                elif length == 127:
                    length = struct.unpack("!Q", self._recv_exact(8))[0]
                mask_key = self._recv_exact(4) if masked else b""
                payload = self._recv_exact(length) if length > 0 else b""
                if masked:
                    payload = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))

                if opcode == 0x9:  # Ping -> Pong
                    self._send_frame(0xA, payload)
                    continue
                if opcode == 0xA:  # Pong
                    continue
                if opcode == 0x8:  # Close
                    raise RuntimeError("CDP WebSocket ditutup oleh browser.")
                chunks.append(payload)
                if fin:
                    return b"".join(chunks).decode("utf-8", errors="replace")
        finally:
            self.sock.settimeout(old_to)

    def send(self, method, params=None, timeout=18.0):
        self._msg_id += 1
        req_id = self._msg_id
        body = {"id": req_id, "method": method}
        if params:
            body["params"] = params
        self._send_frame(0x1, json.dumps(body, ensure_ascii=False).encode("utf-8"))

        deadline = time.time() + float(timeout)
        while time.time() < deadline:
            rem = max(0.2, deadline - time.time())
            raw = self._recv_message(timeout=rem)
            msg = json.loads(raw)
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} error: {msg['error']}")
                return msg.get("result") or {}
            elif "method" in msg:
                self._events.append(msg)
                if len(self._events) > 200:
                    self._events = self._events[-200:]
        raise TimeoutError(f"Timeout menunggu respon CDP {method}.")

    def pop_event(self, method_name):
        for i, ev in enumerate(self._events):
            if ev.get("method") == method_name:
                return self._events.pop(i)
        return None

    def wait_event(self, method_name, timeout=8.0):
        found = self.pop_event(method_name)
        if found:
            return found
        deadline = time.time() + float(timeout)
        while time.time() < deadline:
            rem = max(0.15, deadline - time.time())
            try:
                raw = self._recv_message(timeout=min(0.6, rem))
                msg = json.loads(raw)
                if msg.get("method") == method_name:
                    return msg
                elif "method" in msg:
                    self._events.append(msg)
            except socket.timeout:
                continue
        return None

    def eval_js(self, js_code, timeout=15.0):
        res = self.send(
            "Runtime.evaluate",
            {
                "expression": f"(function(){{ {js_code} }})()",
                "returnByValue": True,
                "awaitPromise": True,
            },
            timeout=timeout,
        )
        if "exceptionDetails" in res:
            desc = res["exceptionDetails"].get("exception", {}).get("description") or str(res["exceptionDetails"])
            raise RuntimeError(f"JS error di OWA: {desc}")
        return (res.get("result") or {}).get("value")

    def insert_text(self, text):
        self.send("Input.insertText", {"text": str(text)})

    def press_key(self, key_name, code_name=None, vk=0, modifiers=0):
        c_name = code_name or key_name
        base = {"key": key_name, "code": c_name, "windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk, "modifiers": modifiers}
        self.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", **base})
        self.send("Input.dispatchKeyEvent", {"type": "keyUp", **base})

    def close(self):
        if self.sock:
            try:
                self._send_frame(0x8, b"")
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
            self.sock = None


# ==============================================================================
# 4. ADAPTIVE OUTLOOK WEB (outlook.cloud.microsoft / M365 / EXCHANGE ON-PREMISE)
# ==============================================================================

_JS_DETECT_OWA_STATE = r"""
const href = (location.href || "").toLowerCase();
const title = (document.title || "").trim();
const titleLow = title.toLowerCase();
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  if (r.width <= 0 || r.height <= 0) return false;
  const st = window.getComputedStyle(el);
  return st.visibility !== "hidden" && st.display !== "none" && st.opacity !== "0";
};
const getAttrs = (el) => [
  (el.getAttribute("aria-label") || "").trim().toLowerCase(),
  (el.getAttribute("title") || "").trim().toLowerCase(),
  (el.innerText || "").trim().toLowerCase(),
  (el.textContent || "").trim().toLowerCase()
].filter(Boolean);

// 1. Detect login / MFA / account picker screens
const pwd = Array.from(document.querySelectorAll('input[type="password"]')).find(isVisible);
const emailLogin = Array.from(document.querySelectorAll('input[name="loginfmt"], input[type="email"][name*="login" i], input#i0116')).find(isVisible);
const loginHost = href.includes("login.microsoftonline.com") || href.includes("login.live.com") ||
                  href.includes("/adfs/") || href.includes("logon.aspx") || href.includes("/auth/logon") ||
                  href.includes("microsoftonline.com/");
const bodyHead = ((document.body && document.body.innerText) || "").slice(0, 500).toLowerCase();
const isPromptScreen = bodyHead.includes("pick an account") || bodyHead.includes("pilih akun") ||
                       bodyHead.includes("stay signed in") || bodyHead.includes("tetap masuk") ||
                       bodyHead.includes("enter password") || bodyHead.includes("masukkan sandi") ||
                       bodyHead.includes("approve sign in") || bodyHead.includes("sign in to your account");
if (loginHost || pwd || emailLogin || isPromptScreen) {
  return { state: "LOGIN", href: location.href, title };
}

// 2. Detect if Compose form is already open
const subj = Array.from(document.querySelectorAll(
  'input[aria-label*="subject" i], input[aria-label*="subjek" i], input[aria-label*="judul" i], input[placeholder*="subject" i], input[placeholder*="subjek" i]'
)).find(isVisible);
const bodyEd = Array.from(document.querySelectorAll(
  'div[role="textbox"][contenteditable="true"], div[aria-label*="Message body" i][contenteditable="true"], div[aria-label*="Isi pesan" i][contenteditable="true"]'
)).find(isVisible);
if (subj && bodyEd) {
  return { state: "COMPOSE_READY", href: location.href, title };
}

// 3. Detect New Mail / Compose button (check each attribute individually, never concatenate!)
const NEW_MAIL_EXACT = new Set(["new mail", "email baru", "new message", "pesan baru", "new", "baru", "compose", "tulis"]);
const NEW_MAIL_SUB = [
  "new mail", "email baru", "new message", "pesan baru",
  "create a new email", "write a new message", "tulis email", "buat email", "pesan email baru"
];
const allBtns = Array.from(document.querySelectorAll('button, a, [role="button"], [role="menuitem"]')).filter(isVisible);
const matchedNewBtn = allBtns.find(el => {
  const tid = (el.getAttribute("data-testid") || "").toLowerCase();
  if (tid.includes("newmail") || tid.includes("new-mail") || tid.includes("compose")) return true;
  const attrs = getAttrs(el);
  return attrs.some(a => NEW_MAIL_EXACT.has(a) || NEW_MAIL_SUB.some(k => a.includes(k)));
});
if (matchedNewBtn || document.querySelector('[data-icon-name="MailCompose"], [data-testid="NewMailButton"]')) {
  return { state: "READY", href: location.href, title, via: "new_btn" };
}

// 4. Detect loaded OWA Mailbox Shell (outlook.cloud.microsoft / Fluent UI v9 / Exchange OWA)
const hasMailShell = !!(
  document.querySelector('#MainModule, [data-app-section="MailModule"], [role="tree"], [aria-label*="Navigation pane" i], [aria-label*="Panel navigasi" i]') &&
  document.querySelector('[role="listbox"], [role="grid"], [role="main"], [aria-label*="Message list" i], [aria-label*="Daftar pesan" i], [aria-label*="Search" i], [aria-label*="Cari" i]')
);
if (hasMailShell) {
  return { state: "READY", href: location.href, title, via: "mail_shell" };
}

const sampleBtns = allBtns.slice(0, 8).map(el => (el.getAttribute("aria-label") || el.innerText || "").trim().slice(0, 32)).filter(Boolean);
return { state: "LOADING", href: location.href, title, btns: sampleBtns };
"""

_JS_CLICK_NEW_MAIL = r"""
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  if (r.width <= 0 || r.height <= 0) return false;
  const st = window.getComputedStyle(el);
  return st.visibility !== "hidden" && st.display !== "none";
};
const getAttrs = (el) => [
  (el.getAttribute("aria-label") || "").trim().toLowerCase(),
  (el.getAttribute("title") || "").trim().toLowerCase(),
  (el.innerText || "").trim().toLowerCase(),
  (el.textContent || "").trim().toLowerCase()
].filter(Boolean);

const selectors = [
  'button[aria-label="New mail"]',
  'button[aria-label="Email baru"]',
  'button[aria-label="New message"]',
  'button[aria-label="Pesan baru"]',
  'button[aria-label^="New mail" i]',
  'button[aria-label^="Email baru" i]',
  'button[aria-label*="new email" i]',
  'button[aria-label*="email baru" i]',
  'button[data-testid="NewMailButton"]',
  'button[title*="New mail" i]',
  'button[title*="Email baru" i]',
  'button[title*="Create a new email" i]',
  'button[title*="Write a new message" i]',
  'button[title*="New message" i]'
];
for (const sel of selectors) {
  const el = document.querySelector(sel);
  if (el && isVisible(el)) { el.click(); return "CLICKED_SEL:" + sel; }
}

const EXACT = new Set(["new mail", "email baru", "new message", "pesan baru", "new", "baru", "compose"]);
const SUB = ["new mail", "email baru", "new message", "pesan baru", "create a new email", "write a new message", "tulis email", "buat email"];
const allBtns = Array.from(document.querySelectorAll('button, [role="button"], [role="menuitem"]')).filter(isVisible);
for (const el of allBtns) {
  const attrs = getAttrs(el);
  const hit = attrs.find(a => EXACT.has(a) || SUB.some(k => a.includes(k)));
  if (hit) {
    el.click();
    return "CLICKED_ATTR:" + hit;
  }
}
const icon = document.querySelector('[data-icon-name="MailCompose"]');
if (icon && icon.closest('button')) { icon.closest('button').click(); return "CLICKED_ICON"; }
return "";
"""

_JS_CHECK_COMPOSE_OPEN = r"""
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  return r.width > 20 && r.height > 12;
};
const subj = Array.from(document.querySelectorAll(
  'input[aria-label*="subject" i], input[aria-label*="subjek" i], input[aria-label*="judul" i], input[placeholder*="subject" i], input[placeholder*="subjek" i]'
)).find(isVisible);
const body = Array.from(document.querySelectorAll(
  'div[role="textbox"][contenteditable="true"], div[aria-label*="Message body" i][contenteditable="true"], div[aria-label*="Isi pesan" i][contenteditable="true"], div[aria-label*="Tulis pesan" i][contenteditable="true"]'
)).find(isVisible);
return !!(subj && body);
"""

_JS_FOCUS_RECIPIENT_TPL = r"""
const targetKind = %KIND%; // "to" | "cc" | "bcc"
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  if (r.width <= 8 || r.height <= 8) return false;
  const st = window.getComputedStyle(el);
  return st.visibility !== "hidden" && st.display !== "none";
};
const mapLabels = {
  to: ["to", "kepada"],
  cc: ["cc"],
  bcc: ["bcc"]
};
const wanted = mapLabels[targetKind] || ["to"];
const matchesWord = (str, w) => {
  if (!str) return false;
  const s = str.trim().toLowerCase();
  if (s === w) return true;
  const rx = new RegExp("(^|[\\s,(])" + w + "([\\s,:.)]|$)", "i");
  return rx.test(s);
};

const findInput = () => {
  const cands = Array.from(document.querySelectorAll('div[contenteditable="true"], input[type="text"], input:not([type])')).filter(isVisible);
  for (const el of cands) {
    const al = (el.getAttribute("aria-label") || "").trim().toLowerCase();
    const tid = (el.getAttribute("data-testid") || "").toLowerCase();
    const ph = (el.getAttribute("placeholder") || "").trim().toLowerCase();
    if (al.includes("message body") || al.includes("isi pesan") || al.includes("subject") || al.includes("subjek")) continue;
    if (wanted.some(w => matchesWord(al, w) || matchesWord(ph, w) || tid.includes("compose-" + w) || tid.includes(w + "-input"))) {
      return el;
    }
  }
  // Fallback: locate the "To"/"Cc"/"Bcc" pill button & grab the editable input in its row container
  const rowBtns = Array.from(document.querySelectorAll('button, [role="button"], span, label')).filter(isVisible);
  for (const b of rowBtns) {
    const txt = (b.innerText || "").trim().toLowerCase();
    if (!wanted.includes(txt)) continue;
    let p = b.parentElement;
    for (let depth = 0; p && depth < 4; depth++, p = p.parentElement) {
      const ed = Array.from(p.querySelectorAll('div[contenteditable="true"], input[type="text"], input:not([type])')).find(el => {
        if (!isVisible(el)) return false;
        const r = el.getBoundingClientRect();
        return r.height < 140;
      });
      if (ed) return ed;
    }
  }
  return null;
};

let inp = findInput();
if (!inp && (targetKind === "cc" || targetKind === "bcc")) {
  const btns = Array.from(document.querySelectorAll('button, [role="button"]')).filter(isVisible);
  for (const b of btns) {
    const t1 = (b.innerText || "").trim().toLowerCase();
    const t2 = (b.getAttribute("aria-label") || "").trim().toLowerCase();
    if (t1 === targetKind || matchesWord(t2, targetKind) || t2.includes("show " + targetKind)) {
      b.click();
      return "REVEALED";
    }
  }
}
if (inp) {
  inp.focus();
  inp.click();
  return "FOCUSED";
}
return "NOT_FOUND";
"""

_JS_FOCUS_SUBJECT = r"""
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  return r.width > 20 && r.height > 10;
};
const el = Array.from(document.querySelectorAll(
  'input[aria-label*="subject" i], input[aria-label*="subjek" i], input[aria-label*="judul" i], input[placeholder*="subject" i], input[placeholder*="subjek" i]'
)).find(isVisible);
if (!el) return false;
el.focus();
el.click();
el.select && el.select();
return true;
"""

_JS_FOCUS_BODY = r"""
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  return r.width > 40 && r.height > 20;
};
const preferred = [
  'div[aria-label*="Message body" i][contenteditable="true"]',
  'div[aria-label*="Isi pesan" i][contenteditable="true"]',
  'div[aria-label*="Tulis pesan" i][contenteditable="true"]',
  'div[role="textbox"][aria-multiline="true"][contenteditable="true"]',
  'div[role="textbox"][contenteditable="true"]'
];
for (const sel of preferred) {
  const list = Array.from(document.querySelectorAll(sel)).filter(el => {
    if (!isVisible(el)) return false;
    const al = (el.getAttribute("aria-label") || "").trim().toLowerCase();
    if (al === "to" || al === "cc" || al === "bcc" || al === "kepada") return false;
    return true;
  });
  list.sort((a, b) => (b.getBoundingClientRect().height * b.getBoundingClientRect().width) - (a.getBoundingClientRect().height * a.getBoundingClientRect().width));
  if (list.length) {
    const el = list[0];
    el.focus();
    el.click();
    return true;
  }
}
return false;
"""

_JS_CLICK_ATTACH_BROWSE = r"""
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  if (r.width <= 0 || r.height <= 0) return false;
  const st = window.getComputedStyle(el);
  return st.visibility !== "hidden" && st.display !== "none";
};
const menuItems = Array.from(document.querySelectorAll('[role="menuitem"], button, li')).filter(isVisible);
for (const mi of menuItems) {
  const t = ((mi.innerText || "") + " " + (mi.getAttribute("aria-label") || "")).toLowerCase();
  if (t.includes("browse this computer") || t.includes("telusuri komputer ini") || t.includes("this computer") || t.includes("komputer ini")) {
    mi.click();
    return "CLICKED_BROWSE";
  }
}
const attBtns = Array.from(document.querySelectorAll('button, [role="button"]')).filter(isVisible);
for (const b of attBtns) {
  const a1 = (b.getAttribute("aria-label") || "").toLowerCase();
  const a2 = (b.getAttribute("title") || "").toLowerCase();
  const a3 = (b.innerText || "").toLowerCase();
  if ([a1, a2, a3].some(t => t.includes("attach") || t.includes("lampir"))) {
    b.click();
    return "CLICKED_ATTACH_BTN";
  }
}
return "NOT_FOUND";
"""

_JS_CHECK_ATTACH_UPLOADED_TPL = r"""
const names = %NAMES%;
const txt = (document.body.innerText || "").toLowerCase();
const matched = names.filter(n => txt.includes(n.toLowerCase())).length;
const busy = Array.from(document.querySelectorAll('[role="progressbar"]')).some(el => {
  const r = el.getBoundingClientRect();
  return r.width > 0 && r.height > 0;
});
return { matched, total: names.length, busy };
"""

_JS_CLICK_SEND = r"""
const isVisible = (el) => {
  if (!el) return false;
  const r = el.getBoundingClientRect();
  if (r.width <= 0 || r.height <= 0) return false;
  const st = window.getComputedStyle(el);
  return st.visibility !== "hidden" && st.display !== "none" && !el.disabled && el.getAttribute("aria-disabled") !== "true";
};
const selectors = [
  'button[aria-label="Send"]',
  'button[aria-label="Kirim"]',
  'button[data-testid="compose-send-button"]',
  'button[title="Send (Ctrl+Enter)"]',
  'button[title="Kirim (Ctrl+Enter)"]',
  'button[aria-label^="Send "]',
  'button[aria-label^="Kirim "]',
  'button[title^="Send"]',
  'button[title^="Kirim"]'
];
for (const sel of selectors) {
  const el = document.querySelector(sel);
  if (el && isVisible(el)) { el.click(); return "SENT_CLICK:" + sel; }
}
const allBtns = Array.from(document.querySelectorAll('button, [role="button"]')).filter(isVisible);
for (const el of allBtns) {
  const a1 = (el.innerText || "").trim().toLowerCase();
  const a2 = (el.getAttribute("aria-label") || "").trim().toLowerCase();
  if (a1 === "send" || a1 === "kirim" || a2 === "send" || a2 === "kirim") {
    el.click();
    return "SENT_TXT:" + (a1 || a2);
  }
}
return "";
"""


def _split_recipients(raw_str):
    if not raw_str:
        return []
    return [x.strip() for x in re.split(r"[;,\r\n]+", str(raw_str)) if x.strip()]


def _terminate_edge_proc(proc):
    if not proc:
        return
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3.0)
            except Exception:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW_FLAG)
    except Exception:
        pass


def _clone_edge_profile_snapshot(src_edge_dir):
    """Mencoba menyalin sesi login profil ke folder temp agar headless Edge bisa berjalan paralel dengan jendela lama."""
    tmp_dir = tempfile.mkdtemp(prefix="rpa_owa_clone_")
    cookies_ok = False
    try:
        # Local State berisi kunci DPAPI untuk dekripsi cookies
        ls_src = os.path.join(src_edge_dir, "Local State")
        if os.path.isfile(ls_src):
            shutil.copy2(ls_src, os.path.join(tmp_dir, "Local State"))

        src_def = os.path.join(src_edge_dir, "Default")
        dst_def = os.path.join(tmp_dir, "Default")
        os.makedirs(dst_def, exist_ok=True)

        for rel_file in (
            os.path.join("Network", "Cookies"),
            "Cookies",
            "Preferences",
            "Secure Preferences",
        ):
            sf = os.path.join(src_def, rel_file)
            if os.path.isfile(sf):
                df = os.path.join(dst_def, rel_file)
                os.makedirs(os.path.dirname(df), exist_ok=True)
                try:
                    shutil.copy2(sf, df)
                    if rel_file.endswith("Cookies"):
                        cookies_ok = True
                except Exception:
                    pass

        for rel_dir in ("Local Storage", "Session Storage", "IndexedDB"):
            sd = os.path.join(src_def, rel_dir)
            if os.path.isdir(sd):
                dd = os.path.join(dst_def, rel_dir)
                try:
                    shutil.copytree(sd, dd, dirs_exist_ok=True, ignore_dangling_symlinks=True)
                except Exception:
                    pass
    except Exception:
        pass
    return tmp_dir, cookies_ok


class _OWABrowserHandle:
    """Mengelola koneksi CDP baik lewat Edge headless (--headless=new) maupun tab background pada jendela OWA terbuka."""

    def __init__(self, page_cdp, proc=None, browser_cdp=None, target_id="", temp_clone_dir="", mode_label="headless"):
        self.cdp = page_cdp
        self.proc = proc
        self.browser_cdp = browser_cdp
        self.target_id = target_id
        self.temp_clone_dir = temp_clone_dir
        self.mode_label = mode_label

    def prepare_viewport(self):
        try:
            self.cdp.send("Emulation.setDeviceMetricsOverride", {
                "width": 1366, "height": 900, "deviceScaleFactor": 1, "mobile": False,
            })
        except Exception:
            pass
        try:
            self.cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        except Exception:
            pass

    def close(self):
        if self.cdp:
            try:
                self.cdp.close()
            except Exception:
                pass
            self.cdp = None
        if self.browser_cdp and self.target_id:
            try:
                self.browser_cdp.send("Target.closeTarget", {"targetId": self.target_id}, timeout=5.0)
            except Exception:
                pass
        if self.browser_cdp:
            try:
                self.browser_cdp.close()
            except Exception:
                pass
            self.browser_cdp = None
        if self.proc:
            _terminate_edge_proc(self.proc)
            self.proc = None
        if self.temp_clone_dir and os.path.isdir(self.temp_clone_dir):
            try:
                shutil.rmtree(self.temp_clone_dir, ignore_errors=True)
            except Exception:
                pass
            self.temp_clone_dir = ""


def _find_live_cdp_port_for_dir(edge_dir, proc_info=None):
    cand_ports = []
    meta = _read_cdp_meta(edge_dir)
    if meta and meta.get("port"):
        cand_ports.append(int(meta["port"]))
    for p in ((proc_info or {}).get("procs") or []):
        cp = int(p.get("cdp_port") or 0)
        if cp > 0 and cp not in cand_ports:
            cand_ports.append(cp)
    for port in cand_ports:
        ver = _probe_cdp_version(port, timeout=1.2)
        if ver:
            return port, ver
    return 0, None


def _attach_background_tab_to_live_cdp(port, ver_info, start_url):
    browser_ws = ver_info["webSocketDebuggerUrl"]
    browser_cdp = SimpleCDPClient(browser_ws, timeout=15.0)
    target_id = ""
    try:
        try:
            res = browser_cdp.send("Target.createTarget", {"url": start_url, "background": True}, timeout=10.0)
        except Exception:
            res = browser_cdp.send("Target.createTarget", {"url": start_url}, timeout=10.0)
        target_id = str(res.get("targetId") or "")
        if not target_id:
            raise RuntimeError("Gagal membuat background tab di sesi OWA terbuka.")

        page_ws = ""
        deadline = time.time() + 8.0
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{int(port)}/json", timeout=1.5) as resp:
                    targets = json.loads(resp.read().decode("utf-8", errors="replace"))
                for t in targets:
                    if t.get("id") == target_id and t.get("webSocketDebuggerUrl"):
                        page_ws = t["webSocketDebuggerUrl"]
                        break
                if page_ws:
                    break
            except Exception:
                pass
            time.sleep(0.25)
        if not page_ws:
            raise RuntimeError("Timeout menunggu WebSocket background tab OWA.")

        page_cdp = SimpleCDPClient(page_ws, timeout=20.0)
        handle = _OWABrowserHandle(
            page_cdp=page_cdp,
            proc=None,
            browser_cdp=browser_cdp,
            target_id=target_id,
            mode_label="bg_tab_reuse",
        )
        handle.prepare_viewport()
        return handle
    except Exception:
        if target_id:
            try:
                browser_cdp.send("Target.closeTarget", {"targetId": target_id}, timeout=4.0)
            except Exception:
                pass
        browser_cdp.close()
        raise


def _launch_headless_edge_cdp(edge_exe, edge_dir, start_url, temp_clone_dir=""):
    os.makedirs(edge_dir, exist_ok=True)
    port = _find_free_local_port()
    cmd = [
        edge_exe,
        "--headless=new",
        f"--remote-debugging-port={port}",
        "--remote-debugging-allow-origins=*",
        f"--user-data-dir={edge_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-mode",
        "--disable-extensions",
        "--disable-popup-blocking",
        "--disable-gpu",
        "--window-size=1366,900",
        start_url,
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW_FLAG)
    deadline = time.time() + 16.0
    ws_url = ""
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("EDGE_PROFILE_LOCKED")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1.5) as resp:
                targets = json.loads(resp.read().decode("utf-8", errors="replace"))
            for t in targets:
                if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                    ws_url = t["webSocketDebuggerUrl"]
                    break
            if ws_url:
                page_cdp = SimpleCDPClient(ws_url, timeout=20.0)
                handle = _OWABrowserHandle(
                    page_cdp=page_cdp,
                    proc=proc,
                    temp_clone_dir=temp_clone_dir,
                    mode_label="headless_clone" if temp_clone_dir else "headless",
                )
                handle.prepare_viewport()
                return handle
        except Exception:
            time.sleep(0.35)
    _terminate_edge_proc(proc)
    raise RuntimeError("EDGE_CDP_TIMEOUT: Gagal terhubung ke Microsoft Edge Headless CDP.")


def _open_owa_browser_handle(edge_exe, edge_dir, start_url, logger=None):
    """
    Membuka koneksi OWA secara tak terlihat (background) TANPA mengganggu jendela email lain yang terbuka:
    1. Jika jendela Login OWA profil ini sedang terbuka & memiliki port CDP -> pakai background tab tak mencuri fokus lalu tutup tab saja.
    2. Jika hanya ada proses zombie/background tak terlihat mengunci profil ini -> bersihkan otomatis lalu jalankan Edge --headless=new.
    3. Jika jendela Login OWA lama (tanpa CDP) terbuka -> coba kloning profil ke temp untuk --headless=new.
    4. Kondisi normal (termasuk saat Edge/Outlook Web reguler terbuka) -> jalankan Edge --headless=new (100% tanpa jendela terlihat).
    """
    os.makedirs(edge_dir, exist_ok=True)
    proc_info = _inspect_edge_profile_procs(edge_dir, kill_if_all_hidden=False)

    # Tier 1: Live CDP Reuse (jendela Login OWA sedang dibiarkan terbuka oleh user)
    live_port, live_ver = _find_live_cdp_port_for_dir(edge_dir, proc_info)
    if live_port and live_ver:
        if logger:
            logger.write(f"Menyambung ke sesi OWA terbuka via background tab (CDP port {live_port})...", "MAIL")
        return _attach_background_tab_to_live_cdp(live_port, live_ver, start_url)

    # Tier 2: Bersihkan proses background/zombie (tanpa jendela terlihat) yang masih mengunci folder edge_dir ini
    if proc_info.get("count", 0) > 0 and not proc_info.get("any_visible", False):
        _inspect_edge_profile_procs(edge_dir, kill_if_all_hidden=True)
        time.sleep(0.6)
        proc_info = _inspect_edge_profile_procs(edge_dir, kill_if_all_hidden=False)

    # Tier 3: Jika ada jendela Login OWA lama terbuka tanpa CDP -> coba snapshot clone ke temp dir
    if proc_info.get("any_visible", False):
        tmp_dir, cookies_ok = _clone_edge_profile_snapshot(edge_dir)
        if cookies_ok:
            if logger:
                logger.write("Menjalankan Edge headless menggunakan snapshot sesi profil (jendela OWA tetap aman terbuka)...", "MAIL")
            try:
                return _launch_headless_edge_cdp(edge_exe, tmp_dir, start_url, temp_clone_dir=tmp_dir)
            except Exception:
                shutil.rmtree(tmp_dir, ignore_errors=True)
                raise
        else:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            raise RuntimeError(
                "OLD_LOGIN_WINDOW_LOCK: Jendela Login OWA versi lama masih terbuka tanpa mode background. "
                "Tutup jendela Login OWA tersebut 1 kali saja (jendela Edge/Outlook biasa Anda boleh tetap terbuka). "
                "Jika ingin membukanya lagi nanti, klik 'Login OWA' dari Studio v15 agar mendukung kirim background sambil terbuka."
            )

    # Tier 4: Jalankan Edge 100% Headless (tanpa jendela terlihat)
    try:
        return _launch_headless_edge_cdp(edge_exe, edge_dir, start_url)
    except RuntimeError as e:
        if "EDGE_PROFILE_LOCKED" in str(e):
            # Retry 1x setelah pembersihan paksa proses tersembunyi pada edge_dir ini
            _inspect_edge_profile_procs(edge_dir, kill_if_all_hidden=True)
            time.sleep(0.8)
            try:
                return _launch_headless_edge_cdp(edge_exe, edge_dir, start_url)
            except RuntimeError:
                raise RuntimeError(
                    "EDGE_PROFILE_IN_USE: Folder profil OWA ini masih terkunci oleh jendela Login OWA versi lama. "
                    "Tutup jendela Login OWA profil ini 1 kali saja (jendela Outlook Web biasa Anda boleh tetap terbuka)."
                )
        raise


def _safe_eval_owa_state(cdp):
    try:
        res = cdp.eval_js(_JS_DETECT_OWA_STATE, timeout=10.0)
        return res if isinstance(res, dict) else {"state": "LOADING", "href": ""}
    except Exception:
        return {"state": "LOADING", "href": ""}


def _get_m365_compose_deeplink(current_href):
    try:
        u = urlparse(str(current_href or ""))
        host = (u.hostname or "").lower()
        if any(d in host for d in ("outlook.cloud.microsoft", "outlook.office.com", "outlook.office365.com", "outlook.live.com")):
            return f"{u.scheme or 'https'}://{u.netloc}/mail/deeplink/compose"
    except Exception:
        pass
    return ""


def _wait_compose_open(cdp, wait_sec=10.0):
    deadline = time.time() + float(wait_sec)
    while time.time() < deadline:
        try:
            if cdp.eval_js(_JS_CHECK_COMPOSE_OPEN, timeout=8.0):
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def _attach_files_via_cdp(cdp, abs_files, timeout_sec=35.0):
    if not abs_files:
        return True, "NO_FILES"
    cdp.send("Page.enable")
    cdp.send("DOM.enable")
    cdp.send("Page.setInterceptFileChooserDialog", {"enabled": True})

    attached = False
    try:
        doc = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})
        root_id = (doc.get("root") or {}).get("nodeId")
        if root_id:
            q = cdp.send("DOM.querySelectorAll", {"nodeId": root_id, "selector": 'input[type="file"]'})
            node_ids = q.get("nodeIds") or []
            chosen_nid = None
            for nid in node_ids:
                attrs_res = cdp.send("DOM.getAttributes", {"nodeId": nid})
                attrs = attrs_res.get("attributes") or []
                amap = {attrs[i].lower(): attrs[i + 1] for i in range(0, len(attrs) - 1, 2)}
                acc = (amap.get("accept") or "").lower()
                if "image" not in acc:
                    chosen_nid = nid
                    break
            if chosen_nid is None and node_ids:
                chosen_nid = node_ids[-1]
            if chosen_nid:
                cdp.send("DOM.setFileInputFiles", {"nodeId": chosen_nid, "files": abs_files})
                attached = True
    except Exception:
        attached = False

    if not attached:
        for _ in range(3):
            res_click = cdp.eval_js(_JS_CLICK_ATTACH_BROWSE)
            if res_click == "CLICKED_BROWSE":
                ev = cdp.wait_event("Page.fileChooserOpened", timeout=6.0)
                if ev and (ev.get("params") or {}).get("backendNodeId"):
                    cdp.send("DOM.setFileInputFiles", {
                        "backendNodeId": ev["params"]["backendNodeId"],
                        "files": abs_files,
                    })
                    attached = True
                    break
            elif res_click == "CLICKED_ATTACH_BTN":
                time.sleep(0.8)
            else:
                time.sleep(0.6)

    if not attached:
        return False, "ATTACH_INPUT_NOT_FOUND"

    basenames = [os.path.basename(p) for p in abs_files]
    check_js = _JS_CHECK_ATTACH_UPLOADED_TPL.replace("%NAMES%", json.dumps(basenames))
    deadline = time.time() + float(timeout_sec)
    while time.time() < deadline:
        time.sleep(0.9)
        try:
            st = cdp.eval_js(check_js) or {}
            if st.get("matched", 0) >= len(basenames) and not st.get("busy"):
                time.sleep(0.8)
                return True, "ATTACHED"
        except Exception:
            pass
    return False, "ATTACH_UPLOAD_TIMEOUT"


def check_owa_session(alias):
    prof = get_mail_profile(alias)
    if not prof:
        return {"status": "ERROR", "msg": f"Profil email '{alias}' tidak ditemukan."}
    edge = find_edge_exe()
    if not edge:
        return {"status": "ERROR", "msg": "Microsoft Edge / Chrome tidak ditemukan."}
    lock = _get_profile_lock(prof["alias"])
    with lock:
        handle = None
        try:
            handle = _open_owa_browser_handle(edge, get_profile_edge_dir(prof["alias"]), prof["owa_url"])
            cdp = handle.cdp
            deadline = time.time() + min(35.0, float(prof["timeout_sec"]))
            last_st = {"state": "LOADING"}
            while time.time() < deadline:
                last_st = _safe_eval_owa_state(cdp)
                if last_st.get("state") in ("READY", "COMPOSE_READY", "LOGIN"):
                    break
                time.sleep(0.8)
            if last_st.get("state") in ("READY", "COMPOSE_READY"):
                return {"status": "OK", "logged_in": True, "msg": f"Sesi OWA '{prof['alias']}' AKTIF ({handle.mode_label}) & siap kirim email tanpa jendela terlihat."}
            if last_st.get("state") == "LOGIN":
                return {"status": "OK", "logged_in": False, "msg": f"Sesi OWA '{prof['alias']}' belum login / expired. Klik 'Login OWA' untuk masuk sekali."}
            return {"status": "OK", "logged_in": False, "msg": f"Halaman OWA belum siap ({last_st.get('href', '')} | title: {last_st.get('title', '')})."}
        except Exception as e:
            return {"status": "ERROR", "msg": str(e)}
        finally:
            if handle:
                handle.close()


def send_email_owa(
    profile_alias,
    to_addrs,
    subject,
    body,
    cc_addrs="",
    bcc_addrs="",
    attachments=None,
    action="send",
    logger=None,
):
    """
    Mengirim email (atau menyimpan ke Drafts) lewat Outlook Web secara tak terlihat (headless / background tab)
    tanpa mengganggu jendela email lain yang sedang terbuka.
    Returns: (ok: bool, reason: str)
    """
    def _log(msg, tag="MAIL"):
        if logger:
            logger.write(msg, tag)

    prof = get_mail_profile(profile_alias)
    if not prof:
        return False, f"MAIL_PROFILE_NOT_FOUND({profile_alias or 'DEFAULT'})"
    edge = find_edge_exe()
    if not edge:
        return False, "EDGE_NOT_FOUND"

    to_list = _split_recipients(to_addrs)
    if not to_list:
        return False, "EMPTY_RECIPIENT_TO"
    cc_list = _split_recipients(cc_addrs or prof.get("default_cc", ""))
    bcc_list = _split_recipients(bcc_addrs or prof.get("default_bcc", ""))
    files = [os.path.abspath(p) for p in (attachments or []) if p and os.path.isfile(p)]
    act = str(action or "send").strip().lower()
    if act not in ("send", "draft"):
        act = "send"

    full_body = str(body or "")
    sig = str(prof.get("signature") or "").strip()
    if sig:
        full_body = (full_body.rstrip() + "\n\n" + sig) if full_body.strip() else sig

    tmo = float(prof.get("timeout_sec") or 45)
    lock = _get_profile_lock(prof["alias"])
    with lock:
        handle = None
        try:
            start_url = prof["owa_url"]
            direct_compose_url = _get_m365_compose_deeplink(start_url)
            if direct_compose_url:
                start_url = direct_compose_url

            _log(f"Menyiapkan Outlook Web background untuk profil '{prof['alias']}'...", "MAIL")
            handle = _open_owa_browser_handle(edge, get_profile_edge_dir(prof["alias"]), start_url, logger=logger)
            cdp = handle.cdp

            # 1. Tunggu compose siap, inbox siap, atau deteksi layar login
            deadline = time.time() + tmo
            st = {"state": "LOADING", "href": start_url}
            while time.time() < deadline:
                st = _safe_eval_owa_state(cdp)
                if st.get("state") in ("COMPOSE_READY", "READY", "LOGIN"):
                    break
                time.sleep(0.8)

            if st.get("state") == "LOGIN":
                return False, "OWA_LOGIN_REQUIRED"
            if st.get("state") not in ("COMPOSE_READY", "READY"):
                diag = f"{st.get('href', '')} | title={st.get('title', '')}"
                if st.get("btns"):
                    diag += f" | btns={','.join(st['btns'][:5])}"
                return False, f"OWA_NOT_READY({diag})"

            # 2. Pastikan form Compose terbuka
            comp_ok = (st.get("state") == "COMPOSE_READY")
            if not comp_ok:
                clicked = cdp.eval_js(_JS_CLICK_NEW_MAIL)
                if clicked:
                    comp_ok = _wait_compose_open(cdp, wait_sec=10.0)
            if not comp_ok:
                try:
                    cdp.press_key("n", "KeyN", 78)
                    comp_ok = _wait_compose_open(cdp, wait_sec=6.0)
                except Exception:
                    pass
            if not comp_ok:
                dl = _get_m365_compose_deeplink(st.get("href") or prof["owa_url"])
                if dl:
                    _log(f"Membuka compose langsung via {dl}...", "MAIL")
                    cdp.send("Page.navigate", {"url": dl})
                    comp_ok = _wait_compose_open(cdp, wait_sec=18.0)
            if not comp_ok:
                return False, "COMPOSE_FORM_TIMEOUT"

            # 3. Isi penerima (To, CC, BCC)
            for kind, rec_list in (("to", to_list), ("cc", cc_list), ("bcc", bcc_list)):
                if not rec_list:
                    continue
                js_f = _JS_FOCUS_RECIPIENT_TPL.replace("%KIND%", json.dumps(kind))
                res_f = cdp.eval_js(js_f)
                if res_f == "REVEALED":
                    time.sleep(0.6)
                    res_f = cdp.eval_js(js_f)
                if res_f != "FOCUSED":
                    if kind == "to":
                        return False, "TO_INPUT_NOT_FOUND"
                    continue
                for addr in rec_list:
                    cdp.insert_text(addr)
                    time.sleep(0.2)
                    cdp.press_key("Enter", "Enter", 13)
                    time.sleep(0.25)

            # 4. Isi Subject
            if not cdp.eval_js(_JS_FOCUS_SUBJECT):
                return False, "SUBJECT_INPUT_NOT_FOUND"
            cdp.insert_text(str(subject or ""))
            time.sleep(0.2)

            # 5. Isi Body (baris demi baris agar newline utuh di RoosterJS / OWA)
            if not cdp.eval_js(_JS_FOCUS_BODY):
                return False, "BODY_INPUT_NOT_FOUND"
            body_lines = full_body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
            for idx, ln in enumerate(body_lines):
                if ln:
                    cdp.insert_text(ln)
                if idx < len(body_lines) - 1:
                    cdp.press_key("Enter", "Enter", 13)
            time.sleep(0.3)

            # 6. Lampirkan file (jika ada)
            if files:
                _log(f"Melampirkan {len(files)} file ({', '.join(os.path.basename(f) for f in files)})...", "MAIL")
                att_ok, att_reason = _attach_files_via_cdp(cdp, files, timeout_sec=max(25.0, tmo))
                if not att_ok:
                    return False, att_reason

            # 7. Kirim atau Simpan Draft
            if act == "draft":
                cdp.press_key("s", "KeyS", 83, modifiers=2)
                time.sleep(3.0)
                _log(f"Email disimpan ke Drafts OWA ({handle.mode_label} | To: {', '.join(to_list)}, Subject: {subject}).", "MAIL")
                return True, "DRAFT_SAVED"

            sent_click = cdp.eval_js(_JS_CLICK_SEND)
            if not sent_click:
                cdp.press_key("Enter", "Enter", 13, modifiers=2)
            compose_closed = False
            s_dead = time.time() + 18.0
            while time.time() < s_dead:
                time.sleep(0.6)
                try:
                    if not cdp.eval_js(_JS_CHECK_COMPOSE_OPEN):
                        compose_closed = True
                        break
                except Exception:
                    compose_closed = True
                    break
            if not compose_closed:
                return False, "SEND_VERIFY_TIMEOUT_COMPOSE_STILL_OPEN"
            time.sleep(2.2)
            _log(f"Email berhasil dikirim via OWA '{prof['alias']}' ({handle.mode_label}) -> {', '.join(to_list)} ({len(files)} lampiran).", "MAIL")
            return True, "SENT"
        except Exception as e:
            return False, str(e)
        finally:
            if handle:
                handle.close()
