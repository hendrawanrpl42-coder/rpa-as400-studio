# ==============================================================================
# RPA AS/400 STUDIO — INTEGRATION ENGINE (TCP, HTTP & MFT/SFTP IFS)
# 100% Offline | Python Stdlib Only | AppLocker-Safe | Windows 10/11 Corporate
# Shared by rpa_engine_as400.py and rpa_studio.py (Single Source of Truth)
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

import base64
import csv
import ctypes
import fnmatch
import ftplib
import hashlib
import io
import json
import os
import posixpath
import re
import select
import shutil
import socket
import sqlite3
import ssl
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from rpa_table_core import BASE_DIR, interpolate_text, resolve_local_path

try:
    import pyodbc as _pyodbc
except Exception:
    _pyodbc = None

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
CONN_PROFILES_REL = os.path.join("data", "connection_profiles.json")
MAX_RESP_BYTES = 2 * 1024 * 1024       # 2 MB cap for TCP/HTTP response safety
MAX_CONTENT_VAR_CHARS = 200_000        # 200 KB cap for [MFT_CONTENT] / [HTTP_BODY]
MAX_AUTO_VARS = 80
MAX_FLATTEN_DEPTH = 6


# ==============================================================================
# 1. CONNECTION PROFILES STORAGE (data/connection_profiles.json)
#    Non-secret config only; passwords/tokens ALWAYS reference auth.enc aliases.
# ==============================================================================

def _conn_profiles_path():
    return resolve_local_path(CONN_PROFILES_REL, BASE_DIR)


def _norm_alias(raw):
    s = re.sub(r"[^A-Za-z0-9_]+", "_", str(raw or "").strip().upper()).strip("_")
    return s


def parse_headers_input(raw_headers):
    """Normalizes headers from list[{key,value}], dict, or 'Key: Value\\n...' string into list[{key,value}]."""
    out = []
    if not raw_headers:
        return out
    if isinstance(raw_headers, dict):
        for k, v in raw_headers.items():
            ks = str(k or "").strip()
            if ks:
                out.append({"key": ks, "value": str(v if v is not None else "")})
        return out
    if isinstance(raw_headers, list):
        for item in raw_headers:
            if isinstance(item, dict):
                ks = str(item.get("key", "") or "").strip()
                if ks:
                    out.append({"key": ks, "value": str(item.get("value", "") if item.get("value") is not None else "")})
            elif isinstance(item, (list, tuple)) and len(item) >= 2:
                ks = str(item[0] or "").strip()
                if ks:
                    out.append({"key": ks, "value": str(item[1] if item[1] is not None else "")})
        return out
    s = str(raw_headers or "").strip()
    if not s:
        return out
    if s.startswith("[") or s.startswith("{"):
        try:
            parsed = json.loads(s)
            return parse_headers_input(parsed)
        except Exception:
            pass
    # Unescape literal \n sequences stored in single-line DSL
    s = s.replace("\\r\\n", "\n").replace("\\n", "\n").replace("{NL}", "\n")
    for ln in s.splitlines():
        ln = ln.strip()
        if not ln or ":" not in ln:
            continue
        k, v = ln.split(":", 1)
        ks = k.strip()
        if ks:
            out.append({"key": ks, "value": v.strip()})
    return out


def serialize_headers_to_dsl(headers_list):
    """Serializes header rows to compact 'Key: Value\\nKey2: Value2' string for DSL storage."""
    rows = parse_headers_input(headers_list)
    parts = []
    for r in rows:
        k = str(r.get("key", "")).replace("\r", "").replace("\n", "").strip()
        v = str(r.get("value", "")).replace("\r", "").replace("\n", "").strip()
        if k:
            parts.append(f"{k}: {v}")
    return "\\n".join(parts)


def normalize_connection_profile(data):
    """Validates and normalizes a TCP, HTTP, SFTP, or SQL connection profile."""
    if not isinstance(data, dict):
        raise ValueError("Data profil koneksi tidak valid.")
    alias = _norm_alias(data.get("alias", ""))
    if not alias:
        raise ValueError("Alias profil koneksi wajib diisi (huruf/angka/underscore).")
    kind = str(data.get("kind", "tcp") or "tcp").strip().lower()
    if kind not in ("tcp", "http", "sftp", "sql"):
        raise ValueError(f"Tipe profil tidak dikenal: {kind}")

    base = {
        "alias": alias,
        "kind": kind,
        "notes": str(data.get("notes", "") or "").strip(),
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }

    if kind == "tcp":
        host = str(data.get("host", "") or "").strip()
        if not host:
            raise ValueError("Host / IP TCP wajib diisi.")
        try:
            port = int(str(data.get("port", "8583") or "8583").strip())
        except Exception:
            raise ValueError("Port TCP harus berupa angka 1-65535.")
        if not (1 <= port <= 65535):
            raise ValueError("Port TCP harus di antara 1 sampai 65535.")
        framing = str(data.get("framing", "raw") or "raw").strip().lower()
        if framing not in ("raw", "len2_be", "len4_ascii", "crlf", "etx"):
            framing = "raw"
        resp_type = str(data.get("resp_type", "auto") or "auto").strip().lower()
        if resp_type not in ("auto", "xml", "json", "text"):
            resp_type = "auto"
        base.update({
            "host": host,
            "port": port,
            "timeout": max(1, min(600, int(str(data.get("timeout", "15") or "15").strip() or "15"))),
            "framing": framing,
            "encoding": str(data.get("encoding", "utf-8") or "utf-8").strip().lower(),
            "tls": "yes" if str(data.get("tls", "no")).strip().lower() in ("yes", "true", "1") else "no",
            "ignore_ssl": "yes" if str(data.get("ignore_ssl", "no")).strip().lower() in ("yes", "true", "1") else "no",
            "resp_type": resp_type,
        })

    elif kind == "http":
        base_url = str(data.get("base_url", "") or "").strip()
        if not base_url:
            raise ValueError("Base URL HTTP wajib diisi (mis. https://10.20.1.8:8443).")
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
            raise ValueError("Base URL HTTP harus diawali http:// atau https:// dengan host yang valid.")
        auth_type = str(data.get("auth_type", "none") or "none").strip().lower()
        if auth_type not in ("none", "bearer", "basic", "apikey"):
            auth_type = "none"
        base.update({
            "base_url": base_url.rstrip("/"),
            "auth_type": auth_type,
            "auth_alias": _norm_alias(data.get("auth_alias", "")),
            "api_key_header": str(data.get("api_key_header", "X-API-Key") or "X-API-Key").strip(),
            "default_headers": parse_headers_input(data.get("default_headers", [])),
            "timeout": max(1, min(600, int(str(data.get("timeout", "30") or "30").strip() or "30"))),
            "ignore_ssl": "yes" if str(data.get("ignore_ssl", "no")).strip().lower() in ("yes", "true", "1") else "no",
        })

    elif kind == "sftp":
        protocol = str(data.get("protocol", "sftp") or "sftp").strip().lower()
        if protocol not in ("sftp", "ftps"):
            protocol = "sftp"
        host = str(data.get("host", "") or "").strip()
        if not host:
            raise ValueError("Host / IP SFTP IFS wajib diisi.")
        def_port = 21 if protocol == "ftps" else 22
        try:
            port = int(str(data.get("port", def_port) or def_port).strip())
        except Exception:
            raise ValueError("Port SFTP/FTPS harus berupa angka 1-65535.")
        if not (1 <= port <= 65535):
            raise ValueError("Port SFTP/FTPS harus di antara 1 sampai 65535.")
        auth_type = str(data.get("auth_type", "auth_vault") or "auth_vault").strip().lower()
        if auth_type not in ("auth_vault", "ssh_key"):
            auth_type = "auth_vault"
        engine = str(data.get("engine", "auto") or "auto").strip().lower()
        if engine not in ("auto", "openssh", "ftps", "winscp"):
            engine = "auto"
        base.update({
            "protocol": protocol,
            "host": host,
            "port": port,
            "username": str(data.get("username", "") or "").strip(),
            "auth_type": auth_type,
            "auth_alias": _norm_alias(data.get("auth_alias", "")),
            "key_path": str(data.get("key_path", "") or "").strip(),
            "remote_in_dir": str(data.get("remote_in_dir", "/home/ifs/in") or "/home/ifs/in").strip(),
            "remote_out_dir": str(data.get("remote_out_dir", "/home/ifs/out") or "/home/ifs/out").strip(),
            "local_out_dir": str(data.get("local_out_dir", os.path.join("data", "mft_out")) or os.path.join("data", "mft_out")).strip(),
            "timeout": max(1, min(600, int(str(data.get("timeout", "30") or "30").strip() or "30"))),
            "ignore_host_key": "yes" if str(data.get("ignore_host_key", "yes")).strip().lower() in ("yes", "true", "1") else "no",
            "engine": engine,
        })

    elif kind == "sql":
        driver = str(data.get("driver", "auto") or "auto").strip().lower()
        if driver not in ("auto", "pyodbc", "jt400", "acs_jdbc", "odbc_native", "odbc_dsnless", "odbc_dsn", "sqlite"):
            driver = "auto"
        host = str(data.get("host", "") or "").strip()
        dsn = str(data.get("dsn", "") or "").strip()
        db_path = str(data.get("db_path", "") or "").strip()
        custom_conn_str = str(data.get("custom_conn_str", "") or "").strip()
        if driver == "sqlite":
            if not db_path:
                raise ValueError("Path file SQLite wajib diisi (mis. data\\local.db atau :memory:).")
        elif driver == "odbc_dsn":
            if not dsn and not custom_conn_str:
                raise ValueError("Nama Windows ODBC DSN wajib diisi untuk mode ODBC DSN.")
        else:
            if not host and not dsn and not custom_conn_str:
                raise ValueError("Host / IP IBM i DB2 wajib diisi (atau isi DSN / Custom Connection String).")
        naming = str(data.get("naming", "sql") or "sql").strip().lower()
        if naming not in ("sql", "system"):
            naming = "sql"
        commit_mode = str(data.get("commit_mode", "chg") or "chg").strip().lower()
        if commit_mode not in ("chg", "cs", "none", "all"):
            commit_mode = "chg"
        try:
            timeout_v = max(1, min(600, int(str(data.get("timeout", "30") or "30").strip() or "30")))
        except Exception:
            timeout_v = 30
        base.update({
            "driver": driver,
            "host": host,
            "dsn": dsn,
            "odbc_driver": str(data.get("odbc_driver", "") or "").strip(),
            "default_schema": str(data.get("default_schema", "") or "").strip(),
            "naming": naming,
            "commit_mode": commit_mode,
            "username": str(data.get("username", "") or "").strip(),
            "auth_alias": _norm_alias(data.get("auth_alias", "")),
            "db_path": db_path,
            "acs_jar": str(data.get("acs_jar", "") or data.get("jt400_jar", "") or "").strip(),
            "jt400_jar": str(data.get("jt400_jar", "") or data.get("acs_jar", "") or "").strip(),
            "java_exe": str(data.get("java_exe", "") or "").strip(),
            "use_ssl": "yes" if str(data.get("use_ssl", "no")).strip().lower() in ("yes", "true", "1") else "no",
            "custom_conn_str": custom_conn_str,
            "timeout": timeout_v,
        })

    return base


def load_connection_profiles(kind=None):
    """Loads all saved connection profiles from data/connection_profiles.json."""
    p = _conn_profiles_path()
    if not os.path.isfile(p):
        return []
    try:
        with open(p, "r", encoding="utf-8") as f:
            raw = json.load(f)
        items = raw if isinstance(raw, list) else (raw.get("profiles", []) if isinstance(raw, dict) else [])
        out = []
        for it in items:
            if not isinstance(it, dict) or not it.get("alias"):
                continue
            if kind and str(it.get("kind", "")).lower() != str(kind).lower():
                continue
            out.append(it)
        out.sort(key=lambda x: (str(x.get("kind", "")), str(x.get("alias", ""))))
        return out
    except Exception:
        return []


def _write_connection_profiles(items):
    p = _conn_profiles_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"profiles": items}, f, indent=2, ensure_ascii=False)
    os.replace(tmp, p)


def get_connection_profile(alias, kind=None):
    al = _norm_alias(alias)
    if not al:
        return None
    for it in load_connection_profiles(kind=kind):
        if _norm_alias(it.get("alias", "")) == al:
            return it
    return None


def save_connection_profile(data):
    prof = normalize_connection_profile(data)
    items = load_connection_profiles()
    replaced = False
    for idx, it in enumerate(items):
        if _norm_alias(it.get("alias", "")) == prof["alias"]:
            items[idx] = prof
            replaced = True
            break
    if not replaced:
        items.append(prof)
    items.sort(key=lambda x: (str(x.get("kind", "")), str(x.get("alias", ""))))
    _write_connection_profiles(items)
    return {"status": "OK", "profile": prof, "profiles": items}


def delete_connection_profile(alias):
    al = _norm_alias(alias)
    if not al:
        return {"status": "ERROR", "msg": "Alias profil kosong."}
    items = [it for it in load_connection_profiles() if _norm_alias(it.get("alias", "")) != al]
    _write_connection_profiles(items)
    return {"status": "OK", "profiles": items}


def test_connection_profile(data_or_alias, auth_vault=None):
    """Performs lightweight reachability / ping check for a TCP, HTTP, SFTP, or SQL profile."""
    prof = None
    if isinstance(data_or_alias, str):
        prof = get_connection_profile(data_or_alias)
        if not prof:
            return {"status": "ERROR", "ok": False, "msg": f"Profil '{data_or_alias}' tidak ditemukan."}
    elif isinstance(data_or_alias, dict):
        try:
            prof = normalize_connection_profile(data_or_alias)
        except Exception as e:
            return {"status": "ERROR", "ok": False, "msg": str(e)}
    else:
        return {"status": "ERROR", "ok": False, "msg": "Parameter profil tidak valid."}

    kind = prof["kind"]
    t0 = time.time()
    try:
        if kind == "tcp":
            host, port = prof["host"], int(prof["port"])
            to = min(8.0, float(prof.get("timeout", 15)))
            sock = socket.create_connection((host, port), timeout=to)
            dropped, drop_reason = False, ""
            try:
                if prof.get("tls") == "yes":
                    ctx = ssl.create_default_context()
                    if prof.get("ignore_ssl") == "yes":
                        ctx.check_hostname = False
                        ctx.verify_mode = ssl.CERT_NONE
                    sock = ctx.wrap_socket(sock, server_hostname=host)
                dropped, drop_reason = _check_tcp_peer_dropped(sock, probe_sec=0.25)
            finally:
                try:
                    sock.close()
                except Exception:
                    pass
            ms = int((time.time() - t0) * 1000)
            if dropped:
                return {
                    "status": "ERROR",
                    "ok": False,
                    "ms": ms,
                    "msg": f"Koneksi TCP {host}:{port} gagal ({ms} ms): {drop_reason} Periksa status listener, whitelist IP, atau port target.",
                }
            return {"status": "OK", "ok": True, "ms": ms, "msg": f"TCP {host}:{port} terhubung & sesi aktif ({ms} ms)."}

        if kind == "http":
            parsed = urllib.parse.urlparse(prof["base_url"])
            host = parsed.hostname
            port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
            to = min(8.0, float(prof.get("timeout", 30)))
            sock = socket.create_connection((host, port), timeout=to)
            try:
                if parsed.scheme.lower() == "https":
                    ctx = ssl.create_default_context()
                    if prof.get("ignore_ssl") == "yes":
                        ctx.check_hostname = False
                        ctx.verify_mode = ssl.CERT_NONE
                    sock = ctx.wrap_socket(sock, server_hostname=host)
            finally:
                try:
                    sock.close()
                except Exception:
                    pass
            ms = int((time.time() - t0) * 1000)
            return {"status": "OK", "ok": True, "ms": ms, "msg": f"HTTP endpoint {parsed.scheme}://{host}:{port} dapat dijangkau ({ms} ms)."}

        if kind == "sftp":
            host, port = prof["host"], int(prof["port"])
            to = min(8.0, float(prof.get("timeout", 30)))
            sock = socket.create_connection((host, port), timeout=to)
            banner = ""
            try:
                sock.settimeout(2.0)
                try:
                    banner = sock.recv(128).decode("utf-8", errors="ignore").strip().splitlines()[0]
                except Exception:
                    banner = ""
            finally:
                try:
                    sock.close()
                except Exception:
                    pass
            ms = int((time.time() - t0) * 1000)
            sftp_bin = find_sftp_binary()
            cli_info = f"sftp ready ({os.path.basename(sftp_bin)})" if sftp_bin else "FTPS stdlib mode (sftp binary tidak ditemukan)"
            b_txt = f" · {banner[:48]}" if banner else ""
            return {"status": "OK", "ok": True, "ms": ms, "msg": f"{prof['protocol'].upper()} {host}:{port} terhubung ({ms} ms · {cli_info}{b_txt})."}

        if kind == "sql":
            drv = str(prof.get("driver", "auto") or "auto").lower()
            if drv == "sqlite":
                ping_res = execute_sql_step(
                    {"type": "sql_exec", "mode": "query", "sql": "SELECT 1 AS PING", "max_rows": "1", "_inline_profile": prof},
                    {},
                    auth_vault=auth_vault,
                    is_live_test=True,
                )
                ms = int((time.time() - t0) * 1000)
                if ping_res.get("ok"):
                    return {"status": "OK", "ok": True, "ms": ms, "msg": f"SQLite ({prof.get('db_path')}) terhubung ({ms} ms)."}
                return {"status": "ERROR", "ok": False, "ms": ms, "msg": f"SQLite gagal: {ping_res.get('vars', {}).get('SQL_ERR', ping_res.get('summary'))}"}

            # For DB2: try live SELECT 1 FROM SYSIBM.SYSDUMMY1 via auto-detected pyodbc / Native ODBC DLL / JT400 ACS JDBC (Zero Shell)
            env_info = detect_sql_environment(prof)
            if os.name == "nt" or env_info.get("ready"):
                ping_res = execute_sql_step(
                    {"type": "sql_exec", "mode": "query", "sql": "SELECT 1 AS PING FROM SYSIBM.SYSDUMMY1", "max_rows": "1", "_inline_profile": prof},
                    {},
                    auth_vault=auth_vault,
                    is_live_test=True,
                )
                ms = int((time.time() - t0) * 1000)
                if ping_res.get("ok"):
                    eng = str(ping_res.get("engine") or env_info.get("preferred_label") or "DB2").strip()
                    return {"status": "OK", "ok": True, "ms": ms, "msg": f"DB2 SQL ({prof.get('host') or prof.get('dsn')}) terhubung via {eng} & SELECT 1 OK ({ms} ms)."}
                return {"status": "ERROR", "ok": False, "ms": ms, "msg": f"DB2 SQL gagal ({ms} ms): {ping_res.get('vars', {}).get('SQL_ERR', ping_res.get('summary'))}"}

            # Non-Windows host reachability check on IBM i Database Host Server port (8471 / 446)
            host = prof.get("host", "")
            if host:
                to = min(6.0, float(prof.get("timeout", 30)))
                last_err = None
                for p_try in (8471, 446):
                    try:
                        s = socket.create_connection((host, p_try), timeout=to)
                        s.close()
                        ms = int((time.time() - t0) * 1000)
                        return {"status": "OK", "ok": True, "ms": ms, "msg": f"Host DB2 {host}:{p_try} dapat dijangkau ({ms} ms)."}
                    except Exception as e_p:
                        last_err = e_p
                raise last_err or RuntimeError("Host DB2 tidak dapat dijangkau.")
            return {"status": "OK", "ok": True, "ms": int((time.time() - t0) * 1000), "msg": f"Profil SQL '{prof['alias']}' valid."}

    except Exception as e:
        ms = int((time.time() - t0) * 1000)
        return {"status": "ERROR", "ok": False, "ms": ms, "msg": f"Koneksi gagal ({ms} ms): {e}"}
    return {"status": "ERROR", "ok": False, "msg": "Tipe profil tidak dikenal."}


# ==============================================================================
# 2. AUTO-PARSE & CUSTOM EXTRACT UTILITIES (JSON / XML / CSV / REGEX / SLICE)
# ==============================================================================

def _safe_var_token(part):
    t = re.sub(r"[^A-Za-z0-9]+", "_", str(part or "").strip()).strip("_").upper()
    return t or "VAL"


def flatten_json_vars(data, prefix):
    """Flattens parsed JSON dict/list into uppercase [PREFIX_KEY] variables."""
    out = {}
    pfx = _safe_var_token(prefix)

    def _walk(obj, path_parts, depth):
        if len(out) >= MAX_AUTO_VARS or depth > MAX_FLATTEN_DEPTH:
            return
        if isinstance(obj, dict):
            for k, v in obj.items():
                if len(out) >= MAX_AUTO_VARS:
                    break
                kp = _safe_var_token(k)
                _walk(v, path_parts + [kp], depth + 1)
        elif isinstance(obj, list):
            if path_parts:
                cnt_key = f"{pfx}_{'_'.join(path_parts)}_COUNT"
                if cnt_key not in out and len(out) < MAX_AUTO_VARS:
                    out[cnt_key] = len(obj)
            for idx, item in enumerate(obj[:10]):
                if len(out) >= MAX_AUTO_VARS:
                    break
                _walk(item, path_parts + [str(idx)], depth + 1)
        else:
            if not path_parts:
                return
            full_key = f"{pfx}_{'_'.join(path_parts)}"
            val = "" if obj is None else (obj if isinstance(obj, (bool, int, float)) else str(obj)[:10000])
            out[full_key] = val

    _walk(data, [], 0)
    return out


def _strip_xml_ns(tag):
    t = str(tag or "")
    if "}" in t:
        t = t.split("}", 1)[1]
    if ":" in t:
        t = t.split(":", 1)[1]
    return t


def flatten_xml_vars(xml_text, prefix):
    """Flattens XML document into [PREFIX_TAG] and [PREFIX_PARENT_TAG] variables."""
    out = {}
    pfx = _safe_var_token(prefix)
    txt = str(xml_text or "").strip()
    if not txt or not txt.startswith("<"):
        return out
    try:
        root = ET.fromstring(txt)
    except Exception:
        return out

    def _walk(elem, path_parts, depth):
        if len(out) >= MAX_AUTO_VARS or depth > MAX_FLATTEN_DEPTH:
            return
        tag = _safe_var_token(_strip_xml_ns(elem.tag))
        cur_path = path_parts + [tag]
        for ak, av in (elem.attrib or {}).items():
            if len(out) >= MAX_AUTO_VARS:
                break
            ak_t = _safe_var_token(_strip_xml_ns(ak))
            short_a = f"{pfx}_{tag}_{ak_t}"
            if short_a not in out:
                out[short_a] = str(av)[:10000]
        children = list(elem)
        text_val = (elem.text or "").strip()
        if not children:
            short_k = f"{pfx}_{tag}"
            path_k = f"{pfx}_{'_'.join(cur_path)}"
            if short_k not in out and len(out) < MAX_AUTO_VARS:
                out[short_k] = text_val[:10000]
            if path_k != short_k and path_k not in out and len(out) < MAX_AUTO_VARS:
                out[path_k] = text_val[:10000]
        else:
            for ch in children:
                _walk(ch, cur_path, depth + 1)

    _walk(root, [], 0)
    return out


def flatten_csv_vars(csv_text, prefix):
    """Parses CSV text and sets ROW count + first data row columns as [PREFIX_<COL>]."""
    out = {}
    pfx = _safe_var_token(prefix)
    txt = str(csv_text or "").strip()
    if not txt:
        return out
    try:
        sample = txt[:2048]
        delim = ";" if sample.count(";") > sample.count(",") else ("," if "," in sample else "|")
        rows = list(csv.reader(io.StringIO(txt), delimiter=delim))
        rows = [r for r in rows if any(str(c).strip() for c in r)]
        if not rows:
            return out
        out[f"{pfx}_ROWS"] = max(0, len(rows) - 1) if len(rows) > 1 else len(rows)
        if len(rows) >= 2:
            headers = [_safe_var_token(h) for h in rows[0]]
            first_row = rows[1]
            for idx, h in enumerate(headers[:30]):
                if idx < len(first_row):
                    out[f"{pfx}_{h}"] = str(first_row[idx]).strip()[:10000]
    except Exception:
        pass
    return out


def auto_parse_response(raw_text, resp_type="auto", prefix_base="HTTP"):
    """Auto-detects and flattens JSON, XML, or CSV response text into variables."""
    txt = str(raw_text or "").strip()
    rt = str(resp_type or "auto").strip().lower()
    if not txt or rt in ("none", "text", "raw"):
        return {}

    if rt in ("auto", "json"):
        if txt.startswith("{") or txt.startswith("["):
            try:
                parsed = json.loads(txt)
                return flatten_json_vars(parsed, f"{prefix_base}_JSON")
            except Exception:
                if rt == "json":
                    return {}

    if rt in ("auto", "xml"):
        if txt.startswith("<"):
            xvars = flatten_xml_vars(txt, f"{prefix_base}_XML")
            if xvars or rt == "xml":
                return xvars

    if rt == "csv":
        return flatten_csv_vars(txt, f"{prefix_base}_CSV")

    return {}


def _resolve_json_raw(obj, path_expr):
    """Navigates JSON object/array with dot notation, [idx], and [*], returning raw Python object or _MISSING."""
    _MISSING = object()
    p = str(path_expr or "").strip()
    if p in ("", "$", "."):
        return obj
    if p.startswith("$."):
        p = p[2:]
    elif p.startswith("$"):
        p = p[1:]
    tokens = re.findall(r"[^.\[\]]+|\[\*\]|\[\d+\]", p)
    if not tokens:
        return obj

    def _walk(cur, idx):
        if idx >= len(tokens):
            return cur
        tok = tokens[idx]
        if tok == "[*]":
            if not isinstance(cur, list):
                return _MISSING
            collected = []
            for item in cur:
                sub = _walk(item, idx + 1)
                if sub is not _MISSING:
                    if isinstance(sub, list):
                        collected.extend(sub)
                    else:
                        collected.append(sub)
            return collected
        if tok.startswith("[") and tok.endswith("]"):
            n = int(tok[1:-1])
            if isinstance(cur, list) and 0 <= n < len(cur):
                return _walk(cur[n], idx + 1)
            return _MISSING
        if isinstance(cur, dict):
            if tok in cur:
                return _walk(cur[tok], idx + 1)
            tl = tok.lower()
            for k, v in cur.items():
                if str(k).lower() == tl:
                    return _walk(v, idx + 1)
            return _MISSING
        return _MISSING

    res = _walk(obj, 0)
    return None if res is _MISSING else res


def _format_json_leaf(val):
    if val is None:
        return ""
    if isinstance(val, (bool, int, float)):
        return val
    if isinstance(val, list):
        return ", ".join(
            json.dumps(x, ensure_ascii=False) if isinstance(x, (dict, list)) else ("" if x is None else str(x))
            for x in val
        )
    if isinstance(val, dict):
        return json.dumps(val, ensure_ascii=False)
    return str(val)


def _extract_json_path(obj, path_expr):
    p = str(path_expr or "").strip()
    if not p:
        return ""
    want_count = False
    want_lines = False
    if p.lower().endswith("#count"):
        want_count = True
        p = p[:-6].strip()
    elif p.lower().endswith(".length"):
        want_count = True
        p = p[:-7].strip()
    elif p.lower().endswith("#lines"):
        want_lines = True
        p = p[:-6].strip()
    val = _resolve_json_raw(obj, p)
    if want_count:
        if isinstance(val, (list, dict)):
            return len(val)
        return 0 if val in (None, "") else 1
    if want_lines:
        if isinstance(val, list):
            return "\n".join(
                json.dumps(x, ensure_ascii=False) if isinstance(x, (dict, list)) else ("" if x is None else str(x))
                for x in val
            )
        return "" if val is None else str(_format_json_leaf(val))
    return _format_json_leaf(val)


def _compare_json_op(actual, op, expected):
    op_l = str(op or "eq").strip().lower()
    a_str = "" if actual is None else str(actual).strip()
    e_str = "" if expected is None else str(expected).strip()
    if op_l in ("eq", "=", "=="):
        return a_str.lower() == e_str.lower()
    if op_l in ("neq", "!=", "<>"):
        return a_str.lower() != e_str.lower()
    if op_l == "contains":
        return e_str.lower() in a_str.lower()
    if op_l == "starts":
        return a_str.lower().startswith(e_str.lower())
    if op_l == "ends":
        return a_str.lower().endswith(e_str.lower())
    try:
        af = float(a_str.replace(",", ""))
        ef = float(e_str.replace(",", ""))
        if op_l in ("gt", ">"):
            return af > ef
        if op_l in ("lt", "<"):
            return af < ef
        if op_l in ("gte", ">="):
            return af >= ef
        if op_l in ("lte", "<="):
            return af <= ef
    except Exception:
        return False
    return False


def _extract_json_find(obj, spec_expr, vars_dict=None):
    """Finds element(s) in JSON array (including nested [*]) where match_key <op> match_val and returns return_key.
    Syntax: array_path|match_key|op|match_val|return_key[|all] (supports $ root arrays and [VAR] interpolation)."""
    parts = str(spec_expr or "").split("|")
    if len(parts) < 4:
        return ""
    arr_path = parts[0].strip() or "$"
    match_key = parts[1].strip()
    op = parts[2].strip() or "eq"
    match_val = parts[3].strip()
    ret_key = parts[4].strip() if len(parts) >= 5 else ""
    want_all = len(parts) >= 6 and parts[5].strip().lower() in ("all", "lines", "multi", "yes", "true", "1")
    if vars_dict:
        match_val = interpolate_text(match_val, vars_dict)
    arr = _resolve_json_raw(obj, arr_path)
    if not isinstance(arr, list):
        return ""
    found_vals = []
    for item in arr:
        cand = _resolve_json_raw(item, match_key) if match_key else item
        if _compare_json_op(cand, op, match_val):
            if not ret_key or ret_key == "$":
                res = _format_json_leaf(item)
            else:
                res = _format_json_leaf(_resolve_json_raw(item, ret_key))
            if not want_all:
                return res
            found_vals.append("" if res is None else str(res))
    return "\n".join(found_vals) if want_all else ""


def _extract_xml_path(xml_text, path_expr):
    """Extracts XML tag/path with optional occurrence selector: Tag, A/B/C, Tag#2, Tag#last, Tag#count, Tag#all."""
    raw = str(xml_text or "").strip()
    expr = str(path_expr or "").strip()
    if not raw or not expr:
        return ""
    occ = "1"
    if "#" in expr:
        expr, occ = expr.rsplit("#", 1)
        expr = expr.strip()
        occ = occ.strip().lower() or "1"

    root = None
    try:
        root = ET.fromstring(raw)
    except Exception:
        # Fragment fallback (e.g., TCP payload with prefix before <...>)
        lt = raw.find("<")
        gt = raw.rfind(">")
        if lt >= 0 and gt > lt:
            frag = raw[lt:gt + 1]
            try:
                root = ET.fromstring(frag)
            except Exception:
                try:
                    root = ET.fromstring(f"<_root_>{frag}</_root_>")
                except Exception:
                    root = None

    parts = [p.strip() for p in expr.split("/") if p.strip()]
    if not parts:
        return ""

    matches = []
    if root is not None:
        if len(parts) == 1:
            target = parts[0].lower()
            for elem in root.iter():
                if _strip_xml_ns(elem.tag).lower() == target:
                    matches.append((elem.text or "").strip())
        else:
            cur_list = [root]
            start_idx = 1 if _strip_xml_ns(root.tag).lower() == parts[0].lower() else 0
            for seg in parts[start_idx:]:
                nxt = []
                for node in cur_list:
                    for ch in list(node):
                        if _strip_xml_ns(ch.tag).lower() == seg.lower():
                            nxt.append(ch)
                cur_list = nxt
                if not cur_list:
                    break
            matches = [(n.text or "").strip() for n in cur_list]
    elif len(parts) == 1:
        # Regex fallback for malformed/partial XML fragments in TCP
        tag_esc = re.escape(parts[0])
        matches = [m.strip() for m in re.findall(rf"<(?:[A-Za-z0-9_]+:)?{tag_esc}(?:\s[^>]*)?>(.*?)</(?:[A-Za-z0-9_]+:)?{tag_esc}>", raw, re.I | re.S)]

    if occ == "count":
        return len(matches)
    if not matches:
        return ""
    if occ == "all":
        return ", ".join(matches)
    if occ == "lines":
        return "\n".join(matches)
    if occ == "last":
        return matches[-1]
    try:
        idx = max(1, int(occ)) - 1
        return matches[idx] if idx < len(matches) else ""
    except Exception:
        return matches[0]


def _parse_pos_line_range(line_tok, total_lines):
    """Parses line range token for pos: (e.g. '*', '1-*', '2-*', '1-5', '2-last', '2-last-1').
    Returns (start_idx_0based, end_idx_exclusive) or None if not a multi-line range."""
    lt = str(line_tok or "").strip().lower()
    if lt == "*":
        return (0, total_lines)
    if "-" not in lt:
        return None
    left, right = lt.split("-", 1)
    left = left.strip()
    right = right.strip()
    try:
        s_num = 1 if left in ("", "*") else max(1, int(left))
    except Exception:
        return None
    if right in ("", "*", "end", "last"):
        e_num = total_lines
    elif right.startswith("last-"):
        try:
            off = max(0, int(right[5:].strip()))
            e_num = max(0, total_lines - off)
        except Exception:
            return None
    else:
        try:
            e_num = min(total_lines, max(1, int(right)))
        except Exception:
            return None
    s_idx = max(0, s_num - 1)
    e_idx = max(s_idx, min(total_lines, e_num))
    return (s_idx, e_idx)


def _extract_fixed_pos(raw_s, spec_expr):
    """Fixed-width coordinate extractor: pos:line_or_range,start,len[,raw].
    line=0/stream -> full stream; line>=1 -> single 1-based line; line='last' -> last line;
    range: '*' | '1-*' | '2-*' | '1-5' | '2-last' -> newline-joined vertical slice across rows.
    Default trims spaces unless ',raw'."""
    parts = [p.strip() for p in str(spec_expr or "").split(",")]
    if len(parts) < 3:
        return ""
    line_tok = parts[0].lower()
    try:
        start_col = max(1, int(parts[1])) - 1
        length = max(0, int(parts[2]))
    except Exception:
        return ""
    keep_raw = len(parts) >= 4 and parts[3].lower() in ("raw", "yes", "1", "true")
    if line_tok in ("0", "all", "stream"):
        target = raw_s
        seg = target[start_col:start_col + length] if length > 0 else target[start_col:]
        return seg if keep_raw else seg.strip()

    lines = raw_s.splitlines()
    if not lines:
        return ""

    rng = _parse_pos_line_range(line_tok, len(lines))
    if rng is not None:
        s_idx, e_idx = rng
        extracted = []
        for ln in lines[s_idx:e_idx]:
            seg = ln[start_col:start_col + length] if length > 0 else ln[start_col:]
            extracted.append(seg if keep_raw else seg.strip())
        return "\n".join(extracted)

    if line_tok == "last":
        target = lines[-1]
    else:
        try:
            li = max(1, int(line_tok)) - 1
            target = lines[li] if li < len(lines) else ""
        except Exception:
            return ""
    seg = target[start_col:start_col + length] if length > 0 else target[start_col:]
    return seg if keep_raw else seg.strip()


def _extract_between_text(raw_s, spec_expr, vars_dict=None):
    """Extracts text between start and end markers: between:start_marker|end_marker[|#N].
    Supports escaped pipe (\\|) when a marker itself contains '|'."""
    parts = re.split(r"(?<!\\)\|", str(spec_expr or ""))
    if len(parts) < 2:
        return ""
    if len(parts) == 3 and parts[1] == "" and parts[2] == "":
        left_m, right_m, occ = parts[0], "|", "1"
    else:
        left_m = parts[0].replace("\\|", "|")
        right_m = parts[1].replace("\\|", "|")
        occ = parts[2].strip().lower() if len(parts) >= 3 else "1"
    if occ.startswith("#"):
        occ = occ[1:]
    if vars_dict:
        left_m = interpolate_text(left_m, vars_dict)
        right_m = interpolate_text(right_m, vars_dict)
    if not left_m:
        return ""
    found = []
    pos = 0
    while pos <= len(raw_s):
        i = raw_s.find(left_m, pos)
        if i < 0:
            break
        s_idx = i + len(left_m)
        if right_m:
            j = raw_s.find(right_m, s_idx)
            if j < 0:
                break
            found.append(raw_s[s_idx:j].strip())
            pos = j + len(right_m)
        else:
            found.append(raw_s[s_idx:].strip())
            break
    if not found:
        return ""
    if occ == "last":
        return found[-1]
    if occ == "all":
        return ", ".join(found)
    try:
        idx = max(1, int(occ or "1")) - 1
        return found[idx] if idx < len(found) else ""
    except Exception:
        return found[0]


def _extract_split_delim(raw_s, spec_expr):
    """Splits text by delimiter and picks 1-based column: split:delim|col_idx[|line_num].
    Supports named delimiters: PIPE, COMMA, SEMI, TAB, SPACE."""
    parts = str(spec_expr or "").split("|")
    if len(parts) < 2:
        return ""
    delim_tok = parts[0]
    col_tok = parts[1].strip().lower()
    line_tok = parts[2].strip().lower() if len(parts) >= 3 else ""
    named = {"PIPE": "|", "COMMA": ",", "SEMI": ";", "TAB": "\t", "SPACE": " "}
    delim = named.get(delim_tok.strip().upper(), delim_tok)
    if not delim:
        return ""
    target = raw_s
    if line_tok and line_tok not in ("0", "all"):
        lines = raw_s.splitlines()
        if not lines:
            return ""
        if line_tok == "last":
            target = lines[-1]
        else:
            try:
                li = max(1, int(line_tok)) - 1
                target = lines[li] if li < len(lines) else ""
            except Exception:
                return ""
    cols = target.split() if delim == " " else target.split(delim)
    if not cols:
        return ""
    if col_tok == "last":
        return cols[-1].strip()
    if col_tok == "count":
        return len(cols)
    try:
        ci = max(1, int(col_tok)) - 1
        return cols[ci].strip() if ci < len(cols) else ""
    except Exception:
        return ""


def apply_custom_extracts(raw_text, extract_spec, vars_dict=None):
    """Applies extract rules:
    - VAR = pos:line,start,len[,raw]
    - VAR = xml:Tag/Path[#1|#2|#last|#count|#all]
    - VAR = json:path.to.field (supports [0], [*], #count)
    - VAR = json_find:array_path|match_key|op|match_val|return_key
    - VAR = between:start|end[|#N]
    - VAR = split:delim|index[|line]
    - VAR = regex:pattern
    - Legacy compatible: slice:start,len | line:N
    """
    out = {}
    spec = str(extract_spec or "").strip()
    if not spec:
        return out
    spec = spec.replace("\\n", "\n").replace("{NL}", "\n")
    raw_s = str(raw_text or "")
    json_cache = None
    json_loaded = False

    def _ensure_json():
        nonlocal json_loaded, json_cache
        if not json_loaded:
            json_loaded = True
            try:
                json_cache = json.loads(raw_s)
            except Exception:
                json_cache = None
        return json_cache

    chunks = []
    for ln in spec.splitlines():
        for part in re.split(r";(?=\s*\[?[A-Za-z_][A-Za-z0-9_]*\]?\s*=)", ln):
            p = part.strip()
            if p:
                chunks.append(p)

    for rule in chunks:
        if "=" not in rule:
            continue
        lhs, rhs = rule.split("=", 1)
        vname = _safe_var_token(lhs.replace("[", "").replace("]", ""))
        expr = rhs.strip()
        if not vname or not expr:
            continue
        lo = expr.lower()
        val = ""
        is_multi = False
        if lo.startswith("sql_cell:"):
            spec_sc = expr[9:].strip()
            jc = _ensure_json()
            if jc is not None:
                val, is_multi = _extract_sql_cell_spec(jc, spec_sc)
        elif lo.startswith("json_find:"):
            spec_jf = expr[10:].strip()
            jc = _ensure_json()
            if jc is not None:
                val = _extract_json_find(jc, spec_jf, vars_dict=vars_dict)
                jf_parts = spec_jf.split("|")
                if len(jf_parts) >= 6 and jf_parts[5].strip().lower() in ("all", "lines", "multi", "yes", "true", "1"):
                    is_multi = True
        elif lo.startswith("json:"):
            spec_jp = expr[5:].strip()
            jc = _ensure_json()
            if jc is not None:
                val = _extract_json_path(jc, spec_jp)
                if spec_jp.lower().endswith("#lines"):
                    is_multi = True
        elif lo.startswith("xml:"):
            spec_xp = expr[4:].strip()
            val = _extract_xml_path(raw_s, spec_xp)
            if spec_xp.lower().endswith("#lines"):
                is_multi = True
        elif lo.startswith("pos:"):
            spec_pp = expr[4:].strip()
            val = _extract_fixed_pos(raw_s, spec_pp)
            p0 = spec_pp.split(",", 1)[0].strip().lower()
            if p0 == "*" or "-" in p0:
                is_multi = True
        elif lo.startswith("between:"):
            val = _extract_between_text(raw_s, expr[8:], vars_dict=vars_dict)
        elif lo.startswith("split:"):
            val = _extract_split_delim(raw_s, expr[6:])
        elif lo.startswith("regex:"):
            pat = expr[6:].strip()
            try:
                m = re.search(pat, raw_s, re.S)
                if m:
                    val = m.group(1) if m.groups() else m.group(0)
            except Exception:
                val = ""
        elif lo.startswith("slice:"):
            nums = [x.strip() for x in re.split(r"[,:]", expr[6:]) if x.strip()]
            try:
                st = max(1, int(nums[0])) - 1
                ln_c = int(nums[1]) if len(nums) > 1 else len(raw_s)
                val = raw_s[st:st + ln_c]
            except Exception:
                val = ""
        elif lo.startswith("line:"):
            try:
                ln_idx = max(1, int(expr[5:].strip())) - 1
                lines = raw_s.splitlines()
                val = lines[ln_idx] if ln_idx < len(lines) else ""
            except Exception:
                val = ""
        out[vname] = val
        if is_multi:
            s_val = "" if val is None else str(val)
            items = s_val.split("\n") if s_val != "" else []
            out[f"{vname}_COUNT"] = len(items)
            for idx_item, it_val in enumerate(items[:500], start=1):
                out[f"{vname}_{idx_item}"] = it_val
    return out


# ==============================================================================
# 3. AUTH VAULT SECRET RESOLVER HELPER (NEVER LOGS PLAINTEXT SECRETS)
# ==============================================================================

def _resolve_auth_secret(auth_alias, auth_vault=None):
    """Returns (username, password_or_token) from auth_vault dict (already decrypted in memory)."""
    al = _norm_alias(auth_alias)
    if not al or not isinstance(auth_vault, dict):
        return "", ""
    entry = auth_vault.get(al)
    if not isinstance(entry, dict):
        return "", ""
    return str(entry.get("user", "") or ""), str(entry.get("pass", "") or "")


def mask_sensitive_headers(headers_dict):
    """Returns a copy of headers with Authorization / Token / API-Key values masked."""
    masked = {}
    for k, v in (headers_dict or {}).items():
        kl = str(k).lower()
        if any(tok in kl for tok in ("authorization", "token", "api-key", "apikey", "secret", "password", "cookie")):
            masked[k] = "***"
        else:
            masked[k] = v
    return masked


# ==============================================================================
# 4. TCP SEND ENGINE (XML / ISO 8583 / FREE TEXT)
# ==============================================================================

def _check_tcp_peer_dropped(sock, probe_sec=0.25):
    """Detects whether a remote TCP host/proxy immediately drops (FIN/RST) the socket right after connect."""
    if isinstance(sock, ssl.SSLSocket):
        return False, ""
    try:
        rlist, _, _ = select.select([sock], [], [], max(0.05, float(probe_sec)))
        if not rlist:
            return False, ""
        peek = sock.recv(1, socket.MSG_PEEK)
        if not peek:
            return True, "Koneksi langsung diputus/ditolak oleh host (FIN/EOF, 0 bytes)."
        return False, ""
    except ConnectionResetError as e:
        return True, f"Koneksi di-reset/ditolak oleh host (RST: {e})."
    except OSError as e:
        return True, f"Koneksi terputus oleh host ({e})."


def _recv_exact(sock, n_bytes):
    buf = bytearray()
    while len(buf) < n_bytes:
        chunk = sock.recv(min(65536, n_bytes - len(buf)))
        if not chunk:
            break
        buf.extend(chunk)
    return bytes(buf)


def _recv_raw_stream(sock, total_timeout, idle_gap=0.25):
    """Reads raw TCP response cleanly whether server closes socket or keeps connection alive."""
    buf = bytearray()
    deadline = time.time() + max(0.5, float(total_timeout))
    sock.settimeout(max(0.2, min(float(total_timeout), 5.0)))
    while len(buf) < MAX_RESP_BYTES:
        rem = deadline - time.time()
        if rem <= 0:
            break
        sock.settimeout(min(rem, idle_gap if buf else rem))
        try:
            chunk = sock.recv(min(65536, MAX_RESP_BYTES - len(buf)))
            if not chunk:
                break
            buf.extend(chunk)
        except socket.timeout:
            if buf:
                break
            raise
    return bytes(buf)


def execute_tcp_send(step, vars_dict, logger=None):
    """Executes `tcp_send:` step and returns dict of auto-populated [TCP_*] variables."""
    prof_alias = interpolate_text(str(step.get("profile", "") or ""), vars_dict).strip()
    prof = get_connection_profile(prof_alias, kind="tcp") if prof_alias else None

    host = interpolate_text(str(step.get("host", "") or ""), vars_dict).strip() or (prof.get("host", "") if prof else "")
    port_raw = interpolate_text(str(step.get("port", "") or ""), vars_dict).strip() or (str(prof.get("port", "")) if prof else "")
    framing = str(step.get("framing", "") or "").strip().lower() or (prof.get("framing", "raw") if prof else "raw")
    encoding = str(step.get("encoding", "") or "").strip().lower() or (prof.get("encoding", "utf-8") if prof else "utf-8")
    resp_type = str(step.get("resp_type", "") or "").strip().lower() or (prof.get("resp_type", "auto") if prof else "auto")
    tls_raw = str(step.get("tls", "") or "").strip().lower()
    use_tls = (tls_raw == "yes") if tls_raw in ("yes", "no") else (prof.get("tls", "no") == "yes" if prof else False)
    ign_raw = str(step.get("ignore_ssl", "") or "").strip().lower()
    ignore_ssl = (ign_raw == "yes") if ign_raw in ("yes", "no") else (prof.get("ignore_ssl", "no") == "yes" if prof else False)
    expect_reply = str(step.get("expect_reply", "yes") or "yes").strip().lower() != "no"

    timeout_raw = interpolate_text(str(step.get("timeout", "") or ""), vars_dict).strip()
    try:
        timeout_sec = float(timeout_raw) if timeout_raw else float(prof.get("timeout", 15) if prof else 15)
    except Exception:
        timeout_sec = 15.0
    timeout_sec = max(1.0, min(600.0, timeout_sec))

    raw_payload = str(step.get("payload", "") or "")
    raw_payload = raw_payload.replace("\\r\\n", "\r\n").replace("\\n", "\n").replace("{NL}", "\n")
    payload_str = interpolate_text(raw_payload, vars_dict)

    out_vars = {
        "TCP_OK": False,
        "TCP_RESP": "",
        "TCP_LEN": 0,
        "TCP_MS": 0,
        "TCP_ERR": "",
    }

    if not host or not port_raw:
        out_vars["TCP_ERR"] = "Host/IP dan Port TCP wajib diisi (atau pilih Connection Profile)."
        if logger:
            logger.write(f"[TCP] GAGAL: {out_vars['TCP_ERR']}", "ERROR")
        return {"ok": False, "vars": out_vars, "summary": out_vars["TCP_ERR"]}

    try:
        port = int(port_raw)
        if not (1 <= port <= 65535):
            raise ValueError("Port di luar jangkauan 1-65535")
    except Exception as e:
        out_vars["TCP_ERR"] = f"Port TCP tidak valid: {port_raw} ({e})"
        if logger:
            logger.write(f"[TCP] GAGAL: {out_vars['TCP_ERR']}", "ERROR")
        return {"ok": False, "vars": out_vars, "summary": out_vars["TCP_ERR"]}

    t0 = time.time()
    sock = None
    try:
        payload_bytes = payload_str.encode(encoding, errors="replace")
        if framing == "len2_be":
            wire_out = struct.pack("!H", len(payload_bytes)) + payload_bytes
        elif framing == "len4_ascii":
            wire_out = f"{len(payload_bytes):04d}".encode("ascii") + payload_bytes
        elif framing == "crlf":
            wire_out = payload_bytes + (b"" if payload_bytes.endswith(b"\r\n") else b"\r\n")
        elif framing == "etx":
            wire_out = (b"" if payload_bytes.startswith(b"\x02") else b"\x02") + payload_bytes + (b"" if payload_bytes.endswith(b"\x03") else b"\x03")
        else:
            wire_out = payload_bytes

        sock = socket.create_connection((host, port), timeout=timeout_sec)
        sock.settimeout(timeout_sec)
        if use_tls:
            ctx = ssl.create_default_context()
            if ignore_ssl:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
            sock = ctx.wrap_socket(sock, server_hostname=host)

        if wire_out:
            sock.sendall(wire_out)

        resp_bytes = b""
        if expect_reply:
            if framing == "len2_be":
                hdr = _recv_exact(sock, 2)
                if len(hdr) < 2:
                    ms_now = int((time.time() - t0) * 1000)
                    raise ConnectionError(
                        f"Koneksi diputus host {host}:{port} tanpa header balasan 2-byte ({len(hdr)} bytes dalam {ms_now} ms) — kemungkinan koneksi ditolak atau framing tidak cocok."
                    )
                exp_len = struct.unpack("!H", hdr)[0]
                resp_bytes = _recv_exact(sock, min(exp_len, MAX_RESP_BYTES))
                if exp_len > 0 and not resp_bytes:
                    raise ConnectionError(f"Koneksi diputus host {host}:{port} sebelum mengirim isi balasan ({exp_len} bytes diharapkan).")
            elif framing == "len4_ascii":
                hdr = _recv_exact(sock, 4)
                if not hdr:
                    ms_now = int((time.time() - t0) * 1000)
                    raise ConnectionError(
                        f"Koneksi diputus host {host}:{port} tanpa balasan (0 bytes / EOF dalam {ms_now} ms) — kemungkinan koneksi ditolak atau framing tidak cocok."
                    )
                if len(hdr) == 4 and hdr.isdigit():
                    exp_len = int(hdr.decode("ascii"))
                    resp_bytes = _recv_exact(sock, min(exp_len, MAX_RESP_BYTES))
                    if exp_len > 0 and not resp_bytes:
                        raise ConnectionError(f"Koneksi diputus host {host}:{port} sebelum mengirim isi balasan ({exp_len} bytes diharapkan).")
                else:
                    resp_bytes = hdr + _recv_raw_stream(sock, min(timeout_sec, 2.0))
            elif framing == "crlf":
                buf = bytearray()
                while len(buf) < MAX_RESP_BYTES:
                    ch = sock.recv(4096)
                    if not ch:
                        break
                    buf.extend(ch)
                    if b"\n" in ch:
                        break
                resp_bytes = bytes(buf).rstrip(b"\r\n")
            elif framing == "etx":
                buf = bytearray()
                while len(buf) < MAX_RESP_BYTES:
                    ch = sock.recv(4096)
                    if not ch:
                        break
                    buf.extend(ch)
                    if b"\x03" in ch:
                        break
                resp_bytes = bytes(buf).lstrip(b"\x02").split(b"\x03", 1)[0]
            else:
                resp_bytes = _recv_raw_stream(sock, timeout_sec)

            if not resp_bytes:
                ms_now = int((time.time() - t0) * 1000)
                raise ConnectionError(
                    f"Koneksi diputus host {host}:{port} tanpa mengirim balasan (0 bytes / EOF dalam {ms_now} ms) — kemungkinan koneksi ditolak simulator/host, IP belum di-whitelist, atau format/framing payload tidak sesuai."
                )

        ms = int((time.time() - t0) * 1000)
        resp_text = resp_bytes.decode(encoding, errors="replace")
        out_vars["TCP_OK"] = True
        out_vars["TCP_RESP"] = resp_text[:MAX_CONTENT_VAR_CHARS]
        out_vars["TCP_LEN"] = len(resp_bytes)
        out_vars["TCP_MS"] = ms
        out_vars["TCP_ERR"] = ""

        # Auto-parse XML / JSON
        parsed_vars = auto_parse_response(resp_text, resp_type=resp_type, prefix_base="TCP")
        out_vars.update(parsed_vars)
        # Custom extracts
        custom_vars = apply_custom_extracts(resp_text, step.get("extract", ""), vars_dict=vars_dict)
        out_vars.update(custom_vars)

        summary = f"TCP {host}:{port} OK ({len(resp_bytes)} bytes, {ms} ms)"
        if logger:
            logger.write(f"[TCP] {summary} | auto_vars={len(parsed_vars) + len(custom_vars)}", "INFO")
        return {"ok": True, "vars": out_vars, "summary": summary, "resp": resp_text}

    except Exception as e:
        ms = int((time.time() - t0) * 1000)
        out_vars["TCP_OK"] = False
        out_vars["TCP_MS"] = ms
        out_vars["TCP_ERR"] = str(e)
        if logger:
            logger.write(f"[TCP] GAGAL ke {host}:{port} ({ms} ms): {e}", "ERROR")
        return {"ok": False, "vars": out_vars, "summary": f"TCP Error: {e}", "resp": ""}
    finally:
        if sock:
            try:
                sock.close()
            except Exception:
                pass


# ==============================================================================
# 5. HTTP REQUEST ENGINE (POSTMAN-STYLE WITH HEADER SETUP + SEPARATE STATUS/BODY)
# ==============================================================================

def execute_http_request(step, vars_dict, auth_vault=None, logger=None):
    """Executes `http_req:` step with full Header Setup, Auth Vault, separate Status/Body & Auto-Parse."""
    prof_alias = interpolate_text(str(step.get("profile", "") or ""), vars_dict).strip()
    prof = get_connection_profile(prof_alias, kind="http") if prof_alias else None

    method = str(step.get("method", "GET") or "GET").strip().upper()
    if method not in ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"):
        method = "GET"

    raw_url = interpolate_text(str(step.get("url", "") or ""), vars_dict).strip()
    base_url = (prof.get("base_url", "") if prof else "").rstrip("/")
    if raw_url.lower().startswith(("http://", "https://")):
        final_url = raw_url
    elif base_url:
        if raw_url.startswith("/") or raw_url.startswith("?"):
            final_url = base_url + raw_url
        elif raw_url:
            final_url = base_url + "/" + raw_url
        else:
            final_url = base_url
    else:
        final_url = raw_url

    out_vars = {
        "HTTP_OK": False,
        "HTTP_STATUS": 0,
        "HTTP_BODY": "",
        "HTTP_HEADERS": "{}",
        "HTTP_MS": 0,
        "HTTP_ERR": "",
    }

    parsed_u = urllib.parse.urlparse(final_url)
    if parsed_u.scheme.lower() not in ("http", "https") or not parsed_u.netloc:
        out_vars["HTTP_ERR"] = f"URL HTTP tidak valid (harus http:// atau https://): '{final_url}'"
        if logger:
            logger.write(f"[HTTP] GAGAL: {out_vars['HTTP_ERR']}", "ERROR")
        return {"ok": False, "vars": out_vars, "summary": out_vars["HTTP_ERR"], "status_code": 0, "body": "", "resp_headers": {}}

    # Merge headers: 1) Profile default_headers, 2) Body-type Content-Type default, 3) Card headers (override)
    merged_headers = {}
    ci_key_map = {}

    def _set_hdr(k, v):
        ks = str(k or "").replace("\r", "").replace("\n", "").strip()
        vs = str(v if v is not None else "").replace("\r", "").replace("\n", "").strip()
        if not ks:
            return
        kl = ks.lower()
        if kl in ci_key_map:
            del merged_headers[ci_key_map[kl]]
        ci_key_map[kl] = ks
        merged_headers[ks] = vs

    if prof and prof.get("default_headers"):
        for h in parse_headers_input(prof.get("default_headers")):
            _set_hdr(interpolate_text(h["key"], vars_dict), interpolate_text(h["value"], vars_dict))

    body_type = str(step.get("body_type", "json") or "json").strip().lower()
    raw_body = str(step.get("body", "") or "")
    raw_body = raw_body.replace("\\r\\n", "\r\n").replace("\\n", "\n").replace("{NL}", "\n")
    body_str = interpolate_text(raw_body, vars_dict) if method not in ("GET", "HEAD") else ""

    if body_str and "content-type" not in ci_key_map:
        if body_type == "json":
            _set_hdr("Content-Type", "application/json; charset=utf-8")
        elif body_type == "xml":
            _set_hdr("Content-Type", "application/xml; charset=utf-8")
        elif body_type == "form":
            _set_hdr("Content-Type", "application/x-www-form-urlencoded")
        elif body_type == "raw":
            _set_hdr("Content-Type", "text/plain; charset=utf-8")

    # Apply per-card headers (overrides profile defaults cleanly)
    for h in parse_headers_input(step.get("headers", [])):
        _set_hdr(interpolate_text(h["key"], vars_dict), interpolate_text(h["value"], vars_dict))

    # Resolve Auth (from step override or profile)
    auth_type = str(step.get("auth_type", "") or "").strip().lower()
    if not auth_type or auth_type == "inherit":
        auth_type = str(prof.get("auth_type", "none") if prof else "none").lower()
    auth_alias = interpolate_text(str(step.get("auth_alias", "") or ""), vars_dict).strip() or (prof.get("auth_alias", "") if prof else "")
    api_key_hdr = str(step.get("api_key_header", "") or "").strip() or (prof.get("api_key_header", "X-API-Key") if prof else "X-API-Key")

    if auth_type in ("bearer", "basic", "apikey") and auth_alias:
        a_user, a_secret = _resolve_auth_secret(auth_alias, auth_vault)
        if not a_secret and not a_user:
            out_vars["HTTP_ERR"] = f"Alias Auth Vault '{auth_alias}' tidak ditemukan di auth.enc."
            if logger:
                logger.write(f"[HTTP] GAGAL: {out_vars['HTTP_ERR']}", "ERROR")
            return {"ok": False, "vars": out_vars, "summary": out_vars["HTTP_ERR"], "status_code": 0, "body": "", "resp_headers": {}}
        if auth_type == "bearer":
            _set_hdr("Authorization", f"Bearer {a_secret or a_user}")
        elif auth_type == "basic":
            tok = base64.b64encode(f"{a_user}:{a_secret}".encode("utf-8")).decode("ascii")
            _set_hdr("Authorization", f"Basic {tok}")
        elif auth_type == "apikey":
            _set_hdr(api_key_hdr, a_secret or a_user)

    timeout_raw = interpolate_text(str(step.get("timeout", "") or ""), vars_dict).strip()
    try:
        timeout_sec = float(timeout_raw) if timeout_raw else float(prof.get("timeout", 30) if prof else 30)
    except Exception:
        timeout_sec = 30.0
    timeout_sec = max(1.0, min(600.0, timeout_sec))

    ign_raw = str(step.get("ignore_ssl", "") or "").strip().lower()
    ignore_ssl = (ign_raw == "yes") if ign_raw in ("yes", "no") else (prof.get("ignore_ssl", "no") == "yes" if prof else False)

    ctx = None
    if parsed_u.scheme.lower() == "https":
        ctx = ssl.create_default_context()
        if ignore_ssl:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE

    data_bytes = body_str.encode("utf-8") if (body_str and method not in ("GET", "HEAD")) else None
    req = urllib.request.Request(final_url, data=data_bytes, headers=merged_headers, method=method)

    t0 = time.time()
    status_code = 0
    resp_headers = {}
    resp_body = ""
    err_msg = ""

    try:
        with urllib.request.urlopen(req, timeout=timeout_sec, context=ctx) as resp:
            status_code = int(getattr(resp, "status", None) or resp.getcode() or 200)
            resp_headers = dict(resp.headers.items())
            raw_b = resp.read(MAX_RESP_BYTES)
            charset = resp.headers.get_content_charset() or "utf-8"
            resp_body = raw_b.decode(charset, errors="replace")
    except urllib.error.HTTPError as he:
        status_code = int(he.code or 0)
        try:
            resp_headers = dict(he.headers.items()) if he.headers else {}
        except Exception:
            resp_headers = {}
        try:
            raw_b = he.read(MAX_RESP_BYTES)
            resp_body = raw_b.decode("utf-8", errors="replace")
        except Exception:
            resp_body = ""
        err_msg = f"HTTP {status_code} {he.reason}"
    except Exception as e:
        err_msg = str(e)

    ms = int((time.time() - t0) * 1000)
    is_ok = (200 <= status_code < 300)

    out_vars["HTTP_OK"] = is_ok
    out_vars["HTTP_STATUS"] = status_code
    out_vars["HTTP_BODY"] = resp_body[:MAX_CONTENT_VAR_CHARS]
    out_vars["HTTP_HEADERS"] = json.dumps(resp_headers, ensure_ascii=False)
    out_vars["HTTP_MS"] = ms
    out_vars["HTTP_ERR"] = "" if is_ok else err_msg

    # Individual response header vars (up to 25)
    for idx, (hk, hv) in enumerate(resp_headers.items()):
        if idx >= 25:
            break
        out_vars[f"HTTP_HDR_{_safe_var_token(hk)}"] = str(hv)[:2000]

    # Auto-parse response JSON / XML
    parsed_vars = auto_parse_response(resp_body, resp_type="auto", prefix_base="HTTP")
    out_vars.update(parsed_vars)
    custom_vars = apply_custom_extracts(resp_body, step.get("extract", ""), vars_dict=vars_dict)
    out_vars.update(custom_vars)

    safe_req_hdrs = mask_sensitive_headers(merged_headers)
    summary = f"HTTP {method} {final_url} -> {status_code} ({ms} ms, {len(resp_body)} chars)"
    if logger:
        lvl = "INFO" if is_ok else "WARN"
        logger.write(f"[HTTP] {summary} | hdrs={len(safe_req_hdrs)} | auto_vars={len(parsed_vars) + len(custom_vars)}", lvl)
        if not is_ok and err_msg:
            logger.write(f"[HTTP] Detail: {err_msg}", "WARN")
    return {
        "ok": is_ok,
        "vars": out_vars,
        "summary": summary,
        "status_code": status_code,
        "body": resp_body,
        "resp_headers": resp_headers,
        "req_headers_masked": safe_req_hdrs,
    }


# ==============================================================================
# 6. MFT / SFTP (IFS) BACKGROUND ENGINE (WINDOWS OPENSSH + FTPS + WILDCARD *)
# ==============================================================================

def find_sftp_binary():
    """Locates built-in Windows OpenSSH sftp.exe or system sftp binary."""
    if os.name == "nt":
        candidates = [
            os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "OpenSSH", "sftp.exe"),
            shutil.which("sftp.exe") or "",
            shutil.which("sftp") or "",
        ]
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        return ""
    return shutil.which("sftp") or ""


def _sanitize_remote_path(path_str):
    p = str(path_str or "").strip().replace("\\", "/")
    if any(ch in p for ch in ("\r", "\n", "\x00", ";", "`", "$(")):
        raise ValueError(f"Karakter tidak aman pada path remote IFS: {p!r}")
    return p or "/"


def _safe_local_dest(local_out_dir, remote_filename):
    """Confines downloaded filename strictly inside local_out_dir (blocks path traversal)."""
    base_dir = os.path.abspath(resolve_local_path(local_out_dir))
    os.makedirs(base_dir, exist_ok=True)
    clean_name = os.path.basename(str(remote_filename or "").replace("\\", "/")).strip()
    if not clean_name or clean_name in (".", ".."):
        raise ValueError(f"Nama file output tidak valid: {remote_filename!r}")
    dest = os.path.abspath(os.path.join(base_dir, clean_name))
    if not dest.startswith(base_dir + os.sep):
        raise ValueError(f"Akses path keluar folder output diblokir: {remote_filename!r}")
    return dest, clean_name


_ANSI_ESC_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _clean_ls_line(raw_ln):
    return _ANSI_ESC_RE.sub("", str(raw_ln or "").replace("\r", "")).strip()


def _parse_ls_la_entries(ls_output):
    """Resilient parser for POSIX / OpenSSH / IBM i IFS / ACL / ISO-date / DOS-FTP `ls -la` or `LIST` output."""
    entries = []
    seen = set()
    for raw_ln in str(ls_output or "").splitlines():
        ln = _clean_ls_line(raw_ln)
        if not ln:
            continue
        low = ln.lower()
        if (
            low.startswith("total ")
            or low.startswith("sftp>")
            or low.startswith("changing to")
            or low.startswith("connected to")
            or low.startswith("directory of ")
            or low in ("bye", "quit")
        ):
            continue

        perms = ""
        size_i = 0
        dt_s = ""
        fname = ""

        # Format 1: POSIX / OpenSSH / IBM i / ACL (10 or 11-char perms, spaced owner/group allowed), Mon DD HH:MM or YYYY
        m = re.match(
            r"^([\-dlcbps][rwxstST\-]{9}[+@.]?)\s+\d+\s+.+?\s+(\d+)\s+([A-Za-z]{3}\s+\d{1,2}\s+(?:\d{1,2}:\d{2}(?::\d{2})?|\d{4}))\s+(.+)$",
            ln,
        )
        if m:
            perms, size_i, dt_s, fname = m.group(1), int(m.group(2)), m.group(3), m.group(4).strip()
        else:
            # Format 2: POSIX with ISO date (YYYY-MM-DD HH:MM[:SS] or YYYY-MM-DD)
            m = re.match(
                r"^([\-dlcbps][rwxstST\-]{9}[+@.]?)\s+\d+\s+.+?\s+(\d+)\s+(\d{4}-\d{2}-\d{2}(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?)\s+(.+)$",
                ln,
            )
            if m:
                perms, size_i, dt_s, fname = m.group(1), int(m.group(2)), m.group(3), m.group(4).strip()
            else:
                # Format 3: POSIX with day-first date (DD Mon YYYY or DD Mon HH:MM)
                m = re.match(
                    r"^([\-dlcbps][rwxstST\-]{9}[+@.]?)\s+\d+\s+.+?\s+(\d+)\s+(\d{1,2}\s+[A-Za-z]{3}\s+(?:\d{1,2}:\d{2}(?::\d{2})?|\d{4}))\s+(.+)$",
                    ln,
                )
                if m:
                    perms, size_i, dt_s, fname = m.group(1), int(m.group(2)), m.group(3), m.group(4).strip()
                else:
                    # Format 4: Windows / DOS FTP LIST (MM-DD-YY HH:MMAM <DIR>|size name)
                    m = re.match(
                        r"^(\d{2}-\d{2}-\d{2,4}\s+\d{1,2}:\d{2}(?:AM|PM)?)\s+(<DIR>|\d+)\s+(.+)$",
                        ln,
                        re.IGNORECASE,
                    )
                    if m:
                        dt_s = m.group(1).strip()
                        sz_tok = m.group(2).strip().upper()
                        if sz_tok == "<DIR>":
                            continue
                        perms = "-rw-r--r--"
                        size_i = int(sz_tok)
                        fname = m.group(3).strip()
                    else:
                        continue

        if perms.startswith("d"):
            continue
        if perms.startswith("l") and " -> " in fname:
            fname = fname.split(" -> ", 1)[0].strip()
        fname = os.path.basename(fname.replace("\\", "/").rstrip("/"))
        if not fname or fname in (".", "..") or fname in seen:
            continue
        seen.add(fname)
        entries.append({"name": fname, "size": size_i, "mtime_str": dt_s, "mtime": 0.0})
    return entries


def _parse_ls_1_entries(ls_output):
    """Fallback parser for plain `ls -1` / FTP `NLST` output (one filename per line)."""
    entries = []
    seen = set()
    skip_prefixes = (
        "sftp>", "total ", "changing to", "connected to", "cd ", "ls ",
        "warning:", "couldn't ", "can't ", "invalid command", "permission denied",
        "remote working directory", "directory of ",
    )
    for raw_ln in str(ls_output or "").splitlines():
        ln = _clean_ls_line(raw_ln)
        if not ln:
            continue
        low = ln.lower()
        if low in (".", "..", "bye", "quit") or any(low.startswith(p) for p in skip_prefixes):
            continue
        if ln.endswith("/") or ln.endswith("\\"):
            continue
        # Ignore lines that look like a directory permission entry
        if re.match(r"^d[rwxstST\-]{9}", ln):
            continue
        # If line looks like full ls -la that somehow slipped through, extract last field
        if re.match(r"^[\-lcbps][rwxstST\-]{9}[+@.]?\s+\d+\s+", ln):
            parsed = _parse_ls_la_entries(ln)
            for pe in parsed:
                if pe["name"] not in seen:
                    seen.add(pe["name"])
                    entries.append(pe)
            continue
        fname = os.path.basename(ln.replace("\\", "/").strip())
        if not fname or fname in (".", "..") or fname in seen:
            continue
        seen.add(fname)
        entries.append({"name": fname, "size": -1, "mtime_str": "", "mtime": 0.0})
    return entries


class OpenSshSftpTransport:
    """Runs Windows built-in OpenSSH sftp.exe silently in background (zero WinSCP needed)."""

    def __init__(self, host, port, username, password="", key_path="", timeout=30, ignore_host_key=True, sftp_bin=None):
        self.host = host
        self.port = int(port or 22)
        self.username = username
        self.password = password or ""
        self.key_path = resolve_local_path(key_path) if key_path else ""
        self.timeout = max(5, int(timeout or 30))
        self.ignore_host_key = bool(ignore_host_key)
        self.last_raw_ls_sample = ""
        self.sftp_bin = sftp_bin or find_sftp_binary()
        if not self.sftp_bin:
            raise RuntimeError("OpenSSH sftp tidak ditemukan di sistem. Pastikan fitur Windows OpenSSH Client aktif atau pilih protokol FTPS.")

    def _run_batch(self, batch_cmds):
        args = [
            self.sftp_bin,
            "-P", str(self.port),
            "-o", f"ConnectTimeout={min(self.timeout, 30)}",
            "-o", "NumberOfPasswordPrompts=1",
        ]
        if self.ignore_host_key:
            args.extend(["-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=" + ("NUL" if os.name == "nt" else "/dev/null")])
        else:
            args.extend(["-o", "StrictHostKeyChecking=accept-new"])

        env = dict(os.environ)
        if self.key_path and os.path.isfile(self.key_path):
            args.extend(["-i", self.key_path, "-o", "BatchMode=yes"])
        elif self.password:
            args.extend(["-o", "BatchMode=no", "-o", "PubkeyAuthentication=no"])
            # In frozen 1-EXE mode, sys.executable itself handles RPA_SFTP_ASKPASS_MODE=1 with zero disk files!
            env["SSH_ASKPASS_REQUIRE"] = "force"
            env["DISPLAY"] = env.get("DISPLAY") or "rpa:0"
            env["RPA_SFTP_ASKPASS_MODE"] = "1"
            env["RPA_SFTP_ASKPASS_TOKEN"] = self.password
            if getattr(sys, "frozen", False):
                env["SSH_ASKPASS"] = sys.executable
            else:
                helper_py = os.path.join(BASE_DIR, "rpa_integrations.py")
                env["SSH_ASKPASS"] = helper_py
        else:
            args.extend(["-o", "BatchMode=yes"])

        args.extend(["-b", "-", f"{self.username}@{self.host}"])
        stdin_text = "\n".join(batch_cmds) + "\nbye\n"
        proc = subprocess.run(
            args,
            input=stdin_text,
            capture_output=True,
            text=True,
            timeout=self.timeout + 15,
            env=env,
            shell=False,
            creationflags=CREATE_NO_WINDOW,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(f"SFTP exit {proc.returncode}: {err[:300]}")
        return proc.stdout or ""

    def upload(self, local_file, remote_dir):
        rdir = _sanitize_remote_path(remote_dir)
        lf = os.path.abspath(local_file)
        if not os.path.isfile(lf):
            raise FileNotFoundError(f"File input lokal tidak ditemukan: {lf}")
        q_lf = lf.replace('"', '\\"')
        q_rd = rdir.replace('"', '\\"')
        self._run_batch([f'cd "{q_rd}"', f'put "{q_lf}"'])
        return os.path.basename(lf)

    def list_dir(self, remote_dir):
        rdir = _sanitize_remote_path(remote_dir)
        q_rd = rdir.replace('"', '\\"')
        out = self._run_batch([f'cd "{q_rd}"', "ls -la"])
        self.last_raw_ls_sample = (out or "").strip()[:600]
        entries = _parse_ls_la_entries(out)
        if not entries:
            try:
                out1 = self._run_batch([f'cd "{q_rd}"', "ls -1"])
                if out1 and out1.strip():
                    self.last_raw_ls_sample = (self.last_raw_ls_sample + "\n--- ls -1 ---\n" + out1.strip())[:800]
                entries = _parse_ls_1_entries(out1)
            except Exception:
                pass
        return entries

    def download(self, remote_dir, remote_name, local_dest):
        rdir = _sanitize_remote_path(remote_dir)
        rname = _sanitize_remote_path(remote_name)
        q_rd = rdir.replace('"', '\\"')
        q_rn = rname.replace('"', '\\"')
        q_ld = os.path.abspath(local_dest).replace('"', '\\"')
        self._run_batch([f'cd "{q_rd}"', f'get "{q_rn}" "{q_ld}"'])

    def delete(self, remote_dir, remote_name):
        rdir = _sanitize_remote_path(remote_dir)
        rname = _sanitize_remote_path(remote_name)
        self._run_batch([f'cd "{rdir}"', f'rm "{rname}"'])

    def move(self, remote_dir, remote_name, dest_dir):
        rdir = _sanitize_remote_path(remote_dir)
        ddir = _sanitize_remote_path(dest_dir)
        rname = _sanitize_remote_path(remote_name)
        src = posixpath.join(rdir, rname)
        dst = posixpath.join(ddir, rname)
        self._run_batch([f'rename "{src}" "{dst}"'])


class FtpsTransport:
    """100% Python stdlib FTPS (FTP over TLS) transport fallback for IBM i IFS."""

    def __init__(self, host, port, username, password="", timeout=30, ignore_ssl=True):
        self.host = host
        self.port = int(port or 21)
        self.username = username
        self.password = password or ""
        self.timeout = max(5, int(timeout or 30))
        self.ignore_ssl = bool(ignore_ssl)
        self.last_raw_ls_sample = ""

    def _connect(self):
        ctx = ssl.create_default_context()
        if self.ignore_ssl:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        ftps = ftplib.FTP_TLS(context=ctx, timeout=self.timeout)
        ftps.connect(self.host, self.port, timeout=self.timeout)
        ftps.login(self.username, self.password)
        ftps.prot_p()
        return ftps

    def upload(self, local_file, remote_dir):
        rdir = _sanitize_remote_path(remote_dir)
        lf = os.path.abspath(local_file)
        if not os.path.isfile(lf):
            raise FileNotFoundError(f"File input lokal tidak ditemukan: {lf}")
        bname = os.path.basename(lf)
        with self._connect() as ftps:
            ftps.cwd(rdir)
            with open(lf, "rb") as fp:
                ftps.storbinary(f"STOR {bname}", fp)
        return bname

    def list_dir(self, remote_dir):
        rdir = _sanitize_remote_path(remote_dir)
        lines = []
        nlst_lines = []
        with self._connect() as ftps:
            ftps.cwd(rdir)
            ftps.retrlines("LIST", lines.append)
            raw_list = "\n".join(lines)
            self.last_raw_ls_sample = raw_list.strip()[:600]
            entries = _parse_ls_la_entries(raw_list)
            if not entries:
                try:
                    ftps.retrlines("NLST", nlst_lines.append)
                    raw_nlst = "\n".join(nlst_lines)
                    if raw_nlst.strip():
                        self.last_raw_ls_sample = (self.last_raw_ls_sample + "\n--- NLST ---\n" + raw_nlst.strip())[:800]
                    entries = _parse_ls_1_entries(raw_nlst)
                except Exception:
                    pass
        return entries

    def download(self, remote_dir, remote_name, local_dest):
        rdir = _sanitize_remote_path(remote_dir)
        rname = _sanitize_remote_path(remote_name)
        with self._connect() as ftps:
            ftps.cwd(rdir)
            with open(local_dest, "wb") as fp:
                ftps.retrbinary(f"RETR {rname}", fp.write)

    def delete(self, remote_dir, remote_name):
        rdir = _sanitize_remote_path(remote_dir)
        with self._connect() as ftps:
            ftps.cwd(rdir)
            ftps.delete(_sanitize_remote_path(remote_name))

    def move(self, remote_dir, remote_name, dest_dir):
        rdir = _sanitize_remote_path(remote_dir)
        ddir = _sanitize_remote_path(dest_dir)
        rname = _sanitize_remote_path(remote_name)
        with self._connect() as ftps:
            ftps.rename(posixpath.join(rdir, rname), posixpath.join(ddir, rname))


def _resolve_local_upload_files(local_in_spec):
    """Resolves a single file, folder, or wildcard pattern into a sorted list of local file paths."""
    raw = str(local_in_spec or "").strip()
    if not raw:
        return []
    full = resolve_local_path(raw)
    if os.path.isfile(full):
        return [full]
    if os.path.isdir(full):
        return sorted([
            os.path.join(full, f)
            for f in os.listdir(full)
            if os.path.isfile(os.path.join(full, f))
        ])
    parent = os.path.dirname(full) or BASE_DIR
    pat = os.path.basename(full)
    if os.path.isdir(parent) and ("*" in pat or "?" in pat):
        return sorted([
            os.path.join(parent, f)
            for f in os.listdir(parent)
            if os.path.isfile(os.path.join(parent, f)) and fnmatch.fnmatch(f.lower(), pat.lower())
        ])
    return []


_MFT_TEMP_SUFFIXES = (
    ".tmp",
    ".part",
    ".crdownload",
    ".filepart",
    ".writing",
    ".inprogress",
    ".partial",
)


def _is_temp_inprogress_name(filename, pattern):
    """Returns True if filename has a temporary/in-progress suffix not explicitly requested by pattern."""
    fn_low = str(filename or "").strip().lower()
    pat_low = str(pattern or "").strip().lower()
    for suf in _MFT_TEMP_SUFFIXES:
        if fn_low.endswith(suf) and not pat_low.endswith(suf):
            return True
    return False


def _split_ready_pattern(ready_pattern, default_dir):
    """Splits optional ready_pattern into (remote_dir, filename_pattern).
    Supports plain wildcard names (e.g. 'DONE_*.ok') or full remote paths ('/ifs/flag/DONE_*.ok').
    """
    rp = str(ready_pattern or "").strip().replace("\\", "/")
    if not rp:
        return None, ""
    if "/" in rp:
        rdir, rpat = rp.rsplit("/", 1)
        rdir = rdir.strip() or "/"
        return rdir, rpat.strip()
    return default_dir, rp


def execute_mft_sftp(step, vars_dict, auth_vault=None, safety=None, logger=None, transport_override=None):
    """Executes `mft_sftp:` (send_wait | upload | wait_download) with optional Ready/Trigger file pattern (*),
    strict anti-partial stability wait, 0-byte protection, wildcard `*` polling, auto-read & step trace logs.
    """
    prof_alias = interpolate_text(str(step.get("profile", "") or ""), vars_dict).strip()
    prof = get_connection_profile(prof_alias, kind="sftp") if prof_alias else None

    mode = str(step.get("mode", "send_wait") or "send_wait").strip().lower()
    if mode not in ("send_wait", "upload", "wait_download"):
        mode = "send_wait"

    protocol = str(step.get("protocol", "") or "").strip().lower()
    if not protocol or protocol == "inherit":
        protocol = str(prof.get("protocol", "sftp") if prof else "sftp").lower()

    host = interpolate_text(str(step.get("host", "") or ""), vars_dict).strip() or (prof.get("host", "") if prof else "")
    port_raw = interpolate_text(str(step.get("port", "") or ""), vars_dict).strip() or (str(prof.get("port", "")) if prof else ("21" if protocol == "ftps" else "22"))
    username = interpolate_text(str(step.get("username", "") or ""), vars_dict).strip() or (prof.get("username", "") if prof else "")
    auth_alias = interpolate_text(str(step.get("auth_alias", "") or ""), vars_dict).strip() or (prof.get("auth_alias", "") if prof else "")
    key_path = interpolate_text(str(step.get("key_path", "") or ""), vars_dict).strip() or (prof.get("key_path", "") if prof else "")

    local_in = interpolate_text(str(step.get("local_in", "") or ""), vars_dict).strip()
    remote_in_dir = interpolate_text(str(step.get("remote_in_dir", "") or ""), vars_dict).strip() or (prof.get("remote_in_dir", "/home/ifs/in") if prof else "/home/ifs/in")
    remote_out_dir = interpolate_text(str(step.get("remote_out_dir", "") or ""), vars_dict).strip() or (prof.get("remote_out_dir", "/home/ifs/out") if prof else "/home/ifs/out")
    wait_pattern = interpolate_text(str(step.get("wait_pattern", "") or ""), vars_dict).strip()
    ready_pattern = interpolate_text(str(step.get("ready_pattern", "") or ""), vars_dict).strip()
    ready_dir, ready_pat = _split_ready_pattern(ready_pattern, remote_out_dir)
    ready_cleanup = str(step.get("ready_cleanup", "same") or "same").strip().lower()
    if ready_cleanup not in ("same", "keep", "delete", "move"):
        ready_cleanup = "same"
    allow_empty = str(step.get("allow_empty", "no") or "no").strip().lower() == "yes"
    local_out_dir = interpolate_text(str(step.get("local_out_dir", "") or ""), vars_dict).strip() or (prof.get("local_out_dir", os.path.join("data", "mft_out")) if prof else os.path.join("data", "mft_out"))
    read_as = str(step.get("read_as", "auto") or "auto").strip().lower()
    only_newer = str(step.get("only_newer", "yes") or "yes").strip().lower() != "no"
    after_dl = str(step.get("after_download", "keep") or "keep").strip().lower()
    move_dir = interpolate_text(str(step.get("move_dir", "") or ""), vars_dict).strip()

    wt_raw = interpolate_text(str(step.get("wait_timeout", "120") or "120"), vars_dict).strip()
    try:
        wt_num = float(wt_raw)
        wait_timeout = 0.0 if wt_num <= 0 else max(1.0, wt_num)
    except Exception:
        wait_timeout = 120.0
    try:
        poll_interval = max(0.1, float(interpolate_text(str(step.get("poll_interval", "3") or "3"), vars_dict)))
    except Exception:
        poll_interval = 3.0

    stable_raw = interpolate_text(str(step.get("stable_sec", "") or ""), vars_dict).strip()
    auto_cap = min(3.0, wait_timeout * 0.4) if wait_timeout > 0 else 3.0
    if not stable_raw or stable_raw.lower() == "auto":
        # Auto stability window: up to 3.0s for standard 3s+ poll intervals, never exceeding 40% of wait_timeout
        stable_sec = min(auto_cap, max(0.2, poll_interval))
    else:
        try:
            stable_sec = max(0.0, float(stable_raw))
        except Exception:
            stable_sec = min(auto_cap, max(0.2, poll_interval))

    out_vars = {
        "MFT_OK": False,
        "MFT_UPLOADED_FILE": "",
        "MFT_OUT_NAME": "",
        "MFT_OUT_FILE": "",
        "MFT_READY_FILE": "",
        "MFT_READY_PATH": "",
        "MFT_CONTENT": "",
        "MFT_LINES": 0,
        "MFT_ERR": "",
    }
    trace_logs = []

    def _trace(msg, level="INFO"):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] [{level}] {msg}"
        trace_logs.append(line)
        if logger:
            logger.write(f"[MFT] {msg}", level)

    password = ""
    if auth_alias:
        a_user, a_pass = _resolve_auth_secret(auth_alias, auth_vault)
        if not username and a_user:
            username = a_user
        password = a_pass

    transport = None
    try:
        _trace(
            f"Mulai MFT mode={mode} | proto={protocol.upper()} | host={host or '(override)'}:{port_raw} | "
            f"user={username or '(override)'} | only_newer={'yes' if only_newer else 'no'}"
            + (f" | ready_pattern='{ready_pattern}'" if ready_pat else "")
            + f" | stable_wait={stable_sec:.1f}s"
        )
        if transport_override is not None:
            transport = transport_override
            _trace("Menggunakan transport override (mode simulasi/test).")
        else:
            if not host:
                raise ValueError("Host / IP SFTP IFS wajib diisi (atau pilih Connection Profile).")
            if not username:
                raise ValueError("Username SFTP wajib diisi (atau pastikan alias Auth Vault memiliki username).")
            port = int(port_raw or (21 if protocol == "ftps" else 22))
            ign_hk = (prof.get("ignore_host_key", "yes") == "yes") if prof else True
            to_sec = int(prof.get("timeout", 30) if prof else 30)
            if protocol == "ftps":
                transport = FtpsTransport(host, port, username, password=password, timeout=to_sec, ignore_ssl=ign_hk)
            else:
                transport = OpenSshSftpTransport(host, port, username, password=password, key_path=key_path, timeout=to_sec, ignore_host_key=ign_hk)
            _trace(f"Transport {protocol.upper()} siap -> {username}@{host}:{port}")

        # Snapshot pre-existing files in remote_out_dir (and ready_dir if different) BEFORE upload
        pre_existing = {}
        pre_existing_ready = {}
        if mode == "send_wait" and only_newer and wait_pattern:
            try:
                _trace(f"Snapshot awal folder output '{remote_out_dir}' sebelum upload (Only Newer = Yes)...")
                for ent in transport.list_dir(remote_out_dir):
                    pre_existing[ent["name"]] = (ent.get("size", 0), ent.get("mtime_str", ""), ent.get("mtime", 0.0))
                _trace(f"Snapshot awal selesai: {len(pre_existing)} file lama dicatat.")
            except Exception as se:
                pre_existing = {}
                _trace(f"Snapshot awal dilewati: {se}", "WARN")
            if ready_pat:
                if ready_dir == remote_out_dir:
                    pre_existing_ready = pre_existing
                else:
                    try:
                        _trace(f"Snapshot awal folder penanda '{ready_dir}' sebelum upload...")
                        for ent in transport.list_dir(ready_dir):
                            pre_existing_ready[ent["name"]] = (ent.get("size", 0), ent.get("mtime_str", ""), ent.get("mtime", 0.0))
                        _trace(f"Snapshot folder penanda selesai: {len(pre_existing_ready)} file lama dicatat.")
                    except Exception as rse:
                        pre_existing_ready = {}
                        _trace(f"Snapshot folder penanda dilewati: {rse}", "WARN")

        # Step 1: Upload (for send_wait and upload)
        uploaded_names = []
        if mode in ("send_wait", "upload"):
            files_to_send = _resolve_local_upload_files(local_in)
            if not files_to_send:
                raise FileNotFoundError(f"File input lokal tidak ditemukan: '{local_in}'")
            _trace(f"Menyiapkan upload {len(files_to_send)} file ke '{remote_in_dir}'...")
            for lf in files_to_send:
                if safety:
                    safety.check_pause_and_stop("MFT upload")
                _trace(f"Mengunggah '{os.path.basename(lf)}' -> {remote_in_dir}")
                uname = transport.upload(lf, remote_in_dir)
                uploaded_names.append(uname)
                _trace(f"Upload sukses: {uname} -> {remote_in_dir}")
            out_vars["MFT_UPLOADED_FILE"] = ", ".join(uploaded_names)
            if mode == "upload":
                out_vars["MFT_OK"] = True
                _trace(f"Selesai mode Upload Only ({len(uploaded_names)} file).")
                return {"ok": True, "vars": out_vars, "summary": f"MFT Upload OK ({len(uploaded_names)} file)", "logs": trace_logs}

        # Step 2: Poll for optional Ready/Trigger File + Target Output File (`*`) with strict anti-partial check
        if not wait_pattern:
            raise ValueError("Wait Output Pattern (*) wajib diisi untuk menunggu file balasan IFS.")
        if ready_pattern and not ready_pat:
            raise ValueError(f"Ready / Trigger File Pattern '{ready_pattern}' belum menyertakan nama file atau wildcard (*).")

        tmo_lbl = "tanpa batas (hingga Stop)" if wait_timeout <= 0 else f"{int(wait_timeout)}s"
        if ready_pat:
            _trace(
                f"Menunggu file penanda '{ready_pat}' di '{ready_dir}' sebelum mengambil '{wait_pattern}' di '{remote_out_dir}' "
                f"(timeout {tmo_lbl}, interval {poll_interval}s, stable {stable_sec:.1f}s)..."
            )
        else:
            _trace(
                f"Menunggu file output pola '{wait_pattern}' di '{remote_out_dir}' "
                f"(timeout {tmo_lbl}, interval {poll_interval}s, stable {stable_sec:.1f}s)..."
            )

        deadline = None if wait_timeout <= 0 else (time.time() + wait_timeout)
        matched_entry = None
        ready_matched = None
        stable_tracker = {}
        poll_count = 0

        def _is_expired():
            return deadline is not None and time.time() >= deadline

        def _sleep_bounded(sec):
            if deadline is not None:
                rem = max(0.0, deadline - time.time())
                sec = min(sec, rem)
            if sec > 0:
                time.sleep(max(0.05, sec))

        while True:
            if safety:
                safety.check_pause_and_stop("MFT wait output")
            poll_count += 1
            cached_out_entries = None

            # Phase A: Optional Ready / Trigger File Gate
            if ready_pat and ready_matched is None:
                if ready_dir == remote_out_dir:
                    cached_out_entries = transport.list_dir(remote_out_dir)
                    r_entries = cached_out_entries
                else:
                    r_entries = transport.list_dir(ready_dir)
                r_cands = []
                r_skipped_old = 0
                for ent in r_entries:
                    nm = ent.get("name", "")
                    if not fnmatch.fnmatch(nm.lower(), ready_pat.lower()):
                        continue
                    if _is_temp_inprogress_name(nm, ready_pat):
                        continue
                    if mode == "send_wait" and only_newer and nm in pre_existing_ready:
                        prev_sig = pre_existing_ready[nm]
                        cur_sig = (ent.get("size", 0), ent.get("mtime_str", ""), ent.get("mtime", 0.0))
                        if cur_sig == prev_sig:
                            r_skipped_old += 1
                            continue
                    r_cands.append(ent)

                if r_cands:
                    r_cands.sort(key=lambda e: (e.get("mtime", 0.0), e.get("name", "")))
                    ready_matched = r_cands[-1]
                    ready_dest_path, ready_clean_name = _safe_local_dest(local_out_dir, ready_matched["name"])
                    _trace(
                        f"File anchor (Ready File) ditemukan: '{ready_clean_name}' di '{ready_dir}' "
                        f"-> mengunduh file anchor terlebih dahulu ke '{ready_dest_path}'..."
                    )
                    transport.download(ready_dir, ready_matched["name"], ready_dest_path)
                    rdl_size = os.path.getsize(ready_dest_path) if os.path.isfile(ready_dest_path) else 0
                    out_vars["MFT_READY_FILE"] = ready_clean_name
                    out_vars["MFT_READY_PATH"] = ready_dest_path
                    _trace(
                        f"File anchor berhasil diunduh: {ready_clean_name} -> {ready_dest_path} ({rdl_size} bytes) "
                        f"-> lanjut unduh file output utama '{wait_pattern}'."
                    )
                else:
                    if poll_count == 1 or poll_count % 5 == 0:
                        extra_r = f" | dilewati_lama={r_skipped_old}" if r_skipped_old else ""
                        _trace(
                            f"Scan #{poll_count} '{ready_dir}': menunggu file penanda '{ready_pat}' "
                            f"({len(r_entries)} file terdeteksi{extra_r})..."
                        )
                    if _is_expired():
                        raise TimeoutError(
                            f"Timeout {int(wait_timeout)}s: file penanda (Ready File) '{ready_pattern}' "
                            f"belum ditemukan di '{ready_dir}' (file data belum diambil demi keamanan)."
                        )
                    _sleep_bounded(poll_interval)
                    continue

            # Phase B: Target Output File Match & Strict Stability Verification
            entries = cached_out_entries if cached_out_entries is not None else transport.list_dir(remote_out_dir)
            candidates = []
            skipped_old = 0
            skipped_temp = 0
            exclude_ready_same_dir = bool(
                ready_pat
                and ready_dir == remote_out_dir
                and ready_pat.lower() != wait_pattern.lower()
            )
            for ent in entries:
                nm = ent.get("name", "")
                if not fnmatch.fnmatch(nm.lower(), wait_pattern.lower()):
                    continue
                if exclude_ready_same_dir and fnmatch.fnmatch(nm.lower(), ready_pat.lower()):
                    continue
                if _is_temp_inprogress_name(nm, wait_pattern):
                    skipped_temp += 1
                    continue
                if mode == "send_wait" and only_newer and nm in pre_existing:
                    prev_sig = pre_existing[nm]
                    cur_sig = (ent.get("size", 0), ent.get("mtime_str", ""), ent.get("mtime", 0.0))
                    if cur_sig == prev_sig:
                        skipped_old += 1
                        continue
                candidates.append(ent)

            if poll_count == 1 or poll_count % 5 == 0 or candidates:
                sample_names = ", ".join(e.get("name", "") for e in entries[:6])
                if len(entries) > 6:
                    sample_names += f", ... (+{len(entries) - 6})"
                extra_skip = f" | dilewati_lama={skipped_old}" if skipped_old else ""
                if skipped_temp:
                    extra_skip += f" | dilewati_temp={skipped_temp}"
                _trace(
                    f"Scan #{poll_count} '{remote_out_dir}': {len(entries)} file terdeteksi"
                    + (f" [{sample_names}]" if sample_names else "")
                    + f" | cocok='{wait_pattern}': {len(candidates)}{extra_skip}"
                )
                if not entries:
                    raw_smpl = getattr(transport, "last_raw_ls_sample", "") or ""
                    if raw_smpl and poll_count == 1:
                        _trace(f"Raw listing sample server:\n{raw_smpl[:350]}", "WARN")

            if candidates:
                # Pick newest/lexicographically last matching file
                candidates.sort(key=lambda e: (e.get("mtime", 0.0), e.get("name", "")))
                cand = candidates[-1]
                cname = cand["name"]
                csize = cand.get("size", 0)
                cmtime = str(cand.get("mtime_str", "") or "")

                # Reject 0-byte files by default (server likely still writing/allocating)
                if csize == 0 and not allow_empty:
                    stable_tracker.pop(cname, None)
                    _trace(f"Kandidat '{cname}' masih 0 byte (kemungkinan masih diproses server) — menunggu isi file...")
                    if _is_expired():
                        raise TimeoutError(
                            f"Timeout {int(wait_timeout)}s: file '{cname}' masih 0 byte hingga batas waktu habis "
                            f"(dibatalkan agar tidak mengambil file kosong/setengah jadi)."
                        )
                    _sleep_bounded(poll_interval)
                    continue

                now_ts = time.time()
                prev = stable_tracker.get(cname)
                if prev is not None and prev["size"] == csize and (not cmtime or not prev["mtime_str"] or prev["mtime_str"] == cmtime):
                    prev["checks"] += 1
                    held = now_ts - prev["first_seen"]
                    if (stable_sec <= 0 and prev["checks"] >= 2) or (stable_sec > 0 and prev["checks"] >= 2 and held >= stable_sec):
                        _trace(
                            f"File '{cname}' stabil (size={csize} bytes, tetap {held:.1f}s / {prev['checks']}x cek), siap diunduh."
                        )
                        matched_entry = cand
                        break
                    _trace(
                        f"File '{cname}' tetap {csize} bytes ({held:.1f}s/{stable_sec:.1f}s) — menunggu konfirmasi stabil..."
                    )
                else:
                    if prev is not None and prev["size"] != csize:
                        _trace(
                            f"Ukuran '{cname}' masih bertambah ({prev['size']} -> {csize} bytes) — reset hitung stabilitas ({stable_sec:.1f}s)..."
                        )
                    else:
                        _trace(
                            f"Kandidat cocok ditemukan: '{cname}' (size={csize} bytes) — cek stabilitas ukuran (target {stable_sec:.1f}s)..."
                        )
                    stable_tracker[cname] = {
                        "size": csize,
                        "mtime_str": cmtime,
                        "first_seen": now_ts,
                        "checks": 1,
                    }

                if _is_expired():
                    raise TimeoutError(
                        f"Timeout {int(wait_timeout)}s: file '{cname}' (size={csize} bytes) belum stabil / masih ditulis server "
                        f"(dibatalkan agar tidak mengambil file setengah jadi)."
                    )
                if stable_sec > 0:
                    rem_stable = max(0.1, stable_sec - (time.time() - stable_tracker[cname]["first_seen"]))
                    _sleep_bounded(min(poll_interval, rem_stable))
                else:
                    _sleep_bounded(min(0.4, poll_interval))
                continue

            if _is_expired():
                raw_smpl = getattr(transport, "last_raw_ls_sample", "") or ""
                diag = f" | Sample raw ls: {raw_smpl[:240]}" if (not entries and raw_smpl) else ""
                ready_note = f" (file penanda '{ready_matched['name']}' sudah ditemukan)" if ready_matched else ""
                raise TimeoutError(f"Timeout {int(wait_timeout)}s menunggu file '{wait_pattern}' di '{remote_out_dir}'{ready_note}.{diag}")
            _sleep_bounded(poll_interval)

        # Step 3: Download strictly into local_out_dir (path traversal protected)
        dest_path, clean_name = _safe_local_dest(local_out_dir, matched_entry["name"])
        _trace(f"Mengunduh '{clean_name}' dari '{remote_out_dir}' -> '{dest_path}'...")
        transport.download(remote_out_dir, matched_entry["name"], dest_path)
        dl_size = os.path.getsize(dest_path) if os.path.isfile(dest_path) else 0
        _trace(f"Output ditemukan & diunduh: {clean_name} -> {dest_path} ({dl_size} bytes)")

        # Optional post-download cleanup on IFS (Output file + Anchor file)
        if after_dl == "delete":
            try:
                transport.delete(remote_out_dir, matched_entry["name"])
                _trace(f"Post-download: file remote '{clean_name}' dihapus dari '{remote_out_dir}'.")
            except Exception as de:
                _trace(f"Peringatan hapus file remote gagal: {de}", "WARN")
        elif after_dl == "move" and move_dir:
            try:
                transport.move(remote_out_dir, matched_entry["name"], move_dir)
                _trace(f"Post-download: file remote '{clean_name}' dipindah ke '{move_dir}'.")
            except Exception as me:
                _trace(f"Peringatan pindah file remote gagal: {me}", "WARN")

        if ready_matched:
            anchor_action = after_dl if ready_cleanup == "same" else ready_cleanup
            if anchor_action == "delete":
                try:
                    transport.delete(ready_dir, ready_matched["name"])
                    _trace(f"Post-download: file anchor '{ready_matched['name']}' dihapus dari '{ready_dir}'.")
                except Exception as rde:
                    _trace(f"Peringatan hapus file anchor gagal: {rde}", "WARN")
            elif anchor_action == "move" and move_dir:
                try:
                    transport.move(ready_dir, ready_matched["name"], move_dir)
                    _trace(f"Post-download: file anchor '{ready_matched['name']}' dipindah ke '{move_dir}'.")
                except Exception as rme:
                    _trace(f"Peringatan pindah file anchor gagal: {rme}", "WARN")

        # Step 4: Read content & auto-parse
        content_txt = ""
        line_cnt = 0
        if read_as != "none" and os.path.isfile(dest_path):
            with open(dest_path, "rb") as fp:
                raw_b = fp.read(MAX_RESP_BYTES)
            content_txt = raw_b.decode("utf-8", errors="replace")
            line_cnt = len(content_txt.splitlines())
            _trace(f"Isi file dibaca (mode={read_as}): {len(content_txt)} chars, {line_cnt} baris.")
        else:
            _trace("Mode Download File Only (read_as=none): melewati pembacaan & extract isi file.")

        out_vars["MFT_OK"] = True
        out_vars["MFT_OUT_NAME"] = clean_name
        out_vars["MFT_OUT_FILE"] = dest_path
        if ready_matched:
            out_vars["MFT_READY_FILE"] = ready_matched["name"]
        out_vars["MFT_CONTENT"] = content_txt[:MAX_CONTENT_VAR_CHARS]
        out_vars["MFT_LINES"] = line_cnt
        out_vars["MFT_ERR"] = ""

        parsed_vars = auto_parse_response(content_txt, resp_type=read_as, prefix_base="MFT") if read_as != "none" else {}
        out_vars.update(parsed_vars)
        custom_vars = apply_custom_extracts(content_txt, step.get("extract", ""), vars_dict=vars_dict) if read_as != "none" else {}
        out_vars.update(custom_vars)
        if read_as != "none":
            _trace(f"Parsing selesai: {len(parsed_vars)} auto-vars + {len(custom_vars)} custom extract vars.")

        summary = f"MFT {mode} OK -> {clean_name} ({line_cnt} lines)"
        if ready_matched:
            summary += f" [ready: {ready_matched['name']}]"
        _trace(f"Selesai: {summary}")
        return {"ok": True, "vars": out_vars, "summary": summary, "content": content_txt, "logs": trace_logs}

    except Exception as e:
        out_vars["MFT_OK"] = False
        out_vars["MFT_ERR"] = str(e)
        _trace(f"GAGAL: {e}", "ERROR")
        return {"ok": False, "vars": out_vars, "summary": f"MFT Error: {e}", "content": "", "logs": trace_logs}


# ==============================================================================
# 6B. SQL ENGINE — IBM i / AS400 DB2 (ODBC IN-MEMORY / IBM ACS JDBC) & SQLITE
#     Supports: Query (SELECT), Modify (DML/DDL), Persistent Multi-Card
#     Transactions (Begin / Commit / Rollback), Safe ? Parameter Binding,
#     Direct Cell Access, and 4-Format File Export (XLSX / CSV / TXT / JSON)
# ==============================================================================

MAX_SQL_JSON_CHARS = 500_000
MAX_SQL_INDEXED_ROWS = 20
MAX_SQL_INDEXED_COLS = 30

_SQL_READONLY_ALLOWED = {"SELECT", "WITH", "VALUES", "SHOW", "EXPLAIN", "PRAGMA"}
_SQL_MUTATING_KEYWORDS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "TRUNCATE", "ALTER",
    "CREATE", "MERGE", "GRANT", "REVOKE", "CALL", "REPLACE", "RENAME",
}


def extract_sql_cell(rows_or_json, row_idx, col_key):
    """Extracts a single cell (1-based row_idx, or 'last') by column name (case-insensitive) or 1-based col index."""
    data = rows_or_json
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except Exception:
            return ""
    if not isinstance(data, list) or not data:
        return ""
    rt = str(row_idx or "1").strip().lower()
    if rt == "last":
        r_i = len(data) - 1
    else:
        try:
            r_i = int(rt) - 1
        except Exception:
            return ""
    if r_i < 0 or r_i >= len(data):
        return ""
    row = data[r_i]
    if not isinstance(row, dict):
        return ""
    ck = str(col_key or "").strip()
    if not ck:
        return ""
    if ck in row:
        return "" if row[ck] is None else str(row[ck])
    ck_low = ck.lower()
    for k, v in row.items():
        if str(k).lower() == ck_low or _safe_var_token(k).lower() == ck_low:
            return "" if v is None else str(v)
    if ck.isdigit():
        ci = int(ck) - 1
        vals = list(row.values())
        if 0 <= ci < len(vals):
            return "" if vals[ci] is None else str(vals[ci])
    return ""


def _extract_sql_cell_spec(json_rows, spec_expr):
    """Parses sql_cell:row,col (supports row=1..N | last | * for vertical column extraction)."""
    parts = [p.strip() for p in str(spec_expr or "").split(",", 1)]
    if len(parts) < 2 or not isinstance(json_rows, list):
        return "", False
    row_tok, col_tok = parts[0], parts[1]
    if row_tok in ("*", "all", "1-*"):
        vals = [extract_sql_cell(json_rows, idx + 1, col_tok) for idx in range(len(json_rows))]
        return "\n".join(vals), True
    return extract_sql_cell(json_rows, row_tok, col_tok), False


def strip_sql_leading_comments(sql_text):
    """Strips leading whitespace, -- line comments, and /* ... */ block comments."""
    s = str(sql_text or "")
    i = 0
    n = len(s)
    while i < n:
        while i < n and s[i].isspace():
            i += 1
        if i + 1 < n and s[i:i + 2] == "--":
            nl = s.find("\n", i + 2)
            i = n if nl < 0 else nl + 1
            continue
        if i + 1 < n and s[i:i + 2] == "/*":
            end = s.find("*/", i + 2)
            i = n if end < 0 else end + 2
            continue
        break
    return s[i:]


def split_sql_statements(sql_text):
    """Splits a SQL script by ';' while respecting single/double quotes and -- or /* */ comments."""
    s = str(sql_text or "")
    stmts = []
    buf = []
    in_sq = False
    in_dq = False
    in_line_c = False
    in_blk_c = False
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        nxt = s[i + 1] if i + 1 < n else ""
        if in_line_c:
            buf.append(ch)
            if ch == "\n":
                in_line_c = False
            i += 1
            continue
        if in_blk_c:
            buf.append(ch)
            if ch == "*" and nxt == "/":
                buf.append(nxt)
                in_blk_c = False
                i += 2
                continue
            i += 1
            continue
        if in_sq:
            buf.append(ch)
            if ch == "'" and nxt == "'":
                buf.append(nxt)
                i += 2
                continue
            if ch == "'":
                in_sq = False
            i += 1
            continue
        if in_dq:
            buf.append(ch)
            if ch == '"' and nxt == '"':
                buf.append(nxt)
                i += 2
                continue
            if ch == '"':
                in_dq = False
            i += 1
            continue
        if ch == "-" and nxt == "-":
            in_line_c = True
            buf.append(ch)
            buf.append(nxt)
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_blk_c = True
            buf.append(ch)
            buf.append(nxt)
            i += 2
            continue
        if ch == "'":
            in_sq = True
            buf.append(ch)
            i += 1
            continue
        if ch == '"':
            in_dq = True
            buf.append(ch)
            i += 1
            continue
        if ch == ";":
            part = "".join(buf).strip()
            if strip_sql_leading_comments(part):
                stmts.append(part)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if strip_sql_leading_comments(tail):
        stmts.append(tail)
    return stmts


def validate_query_readonly(sql_text):
    """Ensures Query mode only executes read-only statements (SELECT / WITH / VALUES / SHOW / EXPLAIN / PRAGMA)."""
    stmts = split_sql_statements(sql_text)
    if not stmts:
        return False, "SQL Statement masih kosong."
    if len(stmts) > 1:
        return False, "Mode Query (SELECT) hanya mendukung 1 statement baca. Gunakan mode Modify untuk multi-statement."
    clean = strip_sql_leading_comments(stmts[0])
    m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)", clean)
    kw = (m.group(1).upper() if m else "")
    if kw in _SQL_MUTATING_KEYWORDS or kw not in _SQL_READONLY_ALLOWED:
        return (
            False,
            f"Mode Query (SELECT) menolak perintah '{kw or 'UNKNOWN'}' demi keamanan read-only. "
            "Ubah mode kartu ke 'Modify (DML/DDL)' untuk menjalankan perintah perubahan data.",
        )
    # Also guard CTEs like WITH x AS (...) DELETE/UPDATE/INSERT
    if kw == "WITH":
        if re.search(r"\b(INSERT|UPDATE|DELETE|MERGE)\b", clean, re.I):
            return False, "CTE dengan operasi perubahan data ditolak di mode Query. Gunakan mode Modify."
    return True, ""


def detect_dangerous_modify_sql(sql_text):
    """Returns a list of warning strings if Modify SQL contains DROP/TRUNCATE or UPDATE/DELETE without WHERE."""
    warnings = []
    for idx, stmt in enumerate(split_sql_statements(sql_text), start=1):
        clean = strip_sql_leading_comments(stmt)
        m = re.match(r"^([A-Za-z_]+)", clean)
        kw = m.group(1).upper() if m else ""
        if kw in ("DROP", "TRUNCATE"):
            warnings.append(f"Statement #{idx}: mengandung {kw} (berpotensi menghapus struktur/seluruh isi tabel).")
        elif kw in ("UPDATE", "DELETE"):
            if not re.search(r"\bWHERE\b", clean, re.I):
                warnings.append(f"Statement #{idx}: {kw} tanpa klausa WHERE (akan mengubah SEMUA baris tabel!).")
    return warnings


def bind_sql_params(sql_text, vars_dict, bind_mode="safe"):
    """Resolves [VAR] tokens into either ODBC/SQLite '?' positional parameters (safe) or raw text (raw).
    In 'safe' mode:
      - Standalone '[VAR]' or unquoted [VAR] -> '?' + param value (apostrophe-safe!)
      - [VAR] embedded inside a larger string literal like '%[KEY]%' -> escaped single quotes (' -> '')
    Returns (bound_sql, params_list).
    """
    src = str(sql_text or "")
    vmap = vars_dict or {}
    if str(bind_mode or "safe").strip().lower() == "raw":
        return interpolate_text(src, vmap), []

    params = []
    out = []
    i = 0
    n = len(src)
    in_line_c = False
    in_blk_c = False
    var_pat = re.compile(r"\[([A-Za-z0-9_]+)\]")

    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if in_line_c:
            out.append(ch)
            if ch == "\n":
                in_line_c = False
            i += 1
            continue
        if in_blk_c:
            out.append(ch)
            if ch == "*" and nxt == "/":
                out.append(nxt)
                in_blk_c = False
                i += 2
                continue
            i += 1
            continue
        if ch == "-" and nxt == "-":
            in_line_c = True
            out.append("--")
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_blk_c = True
            out.append("/*")
            i += 2
            continue
        if ch == "'":
            # Read complete single-quoted literal
            j = i + 1
            lit_chars = []
            while j < n:
                if src[j] == "'" and j + 1 < n and src[j + 1] == "'":
                    lit_chars.append("''")
                    j += 2
                    continue
                if src[j] == "'":
                    j += 1
                    break
                lit_chars.append(src[j])
                j += 1
            inner = "".join(lit_chars)
            m_exact = re.fullmatch(r"\[([A-Za-z0-9_]+)\]", inner)
            if m_exact:
                vkey = m_exact.group(1)
                val = vmap.get(vkey, "")
                out.append("?")
                params.append("" if val is None else str(val))
            elif var_pat.search(inner):
                def _esc_repl(mm):
                    vk = mm.group(1)
                    vv = vmap.get(vk, "")
                    return ("" if vv is None else str(vv)).replace("'", "''")
                out.append("'" + var_pat.sub(_esc_repl, inner) + "'")
            else:
                out.append("'" + inner + "'")
            i = j
            continue
        if ch == "[":
            m_tok = var_pat.match(src, i)
            if m_tok:
                vkey = m_tok.group(1)
                val = vmap.get(vkey, "")
                out.append("?")
                params.append("" if val is None else (val if isinstance(val, (int, float)) and not isinstance(val, bool) else str(val)))
                i = m_tok.end()
                continue
        out.append(ch)
        i += 1

    return "".join(out), params


def _extract_sql_error_codes(err_msg):
    """Parses SQLSTATE and SQLCODE (e.g. DB2 SQL0204N / [SQL7008] / -204 / -7008 / [42704]) from an error string."""
    s = str(err_msg or "")
    sqlstate = ""
    sqlcode = ""
    m_st = re.search(r"SQLSTATE[=:\s\[]*([0-9A-Z]{5})", s, re.I)
    if not m_st:
        m_st = re.search(r"\[([0-9A-Z]{5})\]", s)
    if m_st:
        sqlstate = m_st.group(1).upper()
    m_cd = re.search(r"SQLCODE[=:\s]*(-?\d+)", s, re.I)
    if not m_cd:
        m_cd = re.search(r"SQL0*(\d{3,4})N?\b", s, re.I)
        if m_cd:
            sqlcode = "-" + m_cd.group(1)
    else:
        sqlcode = m_cd.group(1)
    return sqlstate, sqlcode


_IBMI_DML_NC_VERBS = ("INSERT", "UPDATE", "DELETE", "MERGE")
_IBMI_ISOLATION_TAIL_RE = re.compile(r"\bWITH\s+(?:NC|NONE|UR|CHG|CS|RS|ALL|RR)\s*$", re.I)


def append_ibmi_with_nc(sql_text):
    """Appends IBM i DB2 `WITH NC` (No Commit / Non-Journaled) to DML statements (INSERT/UPDATE/DELETE/MERGE)
    when not already carrying an isolation clause. Safe against trailing semicolons and comments."""
    raw = str(sql_text or "").strip()
    if not raw:
        return raw
    while raw.endswith(";"):
        raw = raw[:-1].rstrip()
    clean = strip_sql_leading_comments(raw)
    m = re.match(r"^([A-Za-z_]+)", clean)
    kw = (m.group(1).upper() if m else "")
    if kw not in _IBMI_DML_NC_VERBS:
        return raw
    if _IBMI_ISOLATION_TAIL_RE.search(raw):
        return raw
    return raw + " WITH NC"


def _is_db2_not_journaled_error(sqlstate="", sqlcode="", err_msg=""):
    """Returns True when an IBM i DB2 error is SQL7008 / SQLSTATE 55019 reason code 3 (table/PF not journaled)."""
    st = str(sqlstate or "").strip().upper()
    cd = str(sqlcode or "").strip()
    low = str(err_msg or "").lower()
    is_7008 = (st == "55019") or (cd == "-7008") or ("sql7008" in low)
    if not is_7008:
        return False
    # Check specifically for reason code 3 (not journaled) — avoid masking reason codes 1, 2, 4..17
    if "not journaled" in low or "belum di-journal" in low:
        return True
    m_rc = re.search(r"reason\s+code\s*(?:is|=|:)?\s*(\d+)", low)
    if m_rc:
        return m_rc.group(1) == "3"
    return True


_SQL_TABLE_INTRO_KW = {
    "FROM", "JOIN", "INTO", "UPDATE", "USING",
    "TABLE", "VIEW", "INDEX", "ALIAS", "SEQUENCE",
    "PROCEDURE", "FUNCTION", "TRIGGER", "CALL",
    "DESCRIBE", "TRUNCATE", "REFERENCES",
}
_SQL_TABLE_MOD_KW = {
    "ONLY", "TABLE", "VIEW", "INDEX", "ALIAS", "SEQUENCE",
    "IF", "EXISTS", "OR", "REPLACE", "GLOBAL", "TEMPORARY", "TEMP",
    "PUBLIC", "UNIQUE", "ENCODED", "VECTOR",
}
_SQL_FROM_END_KW = {
    "WHERE", "GROUP", "ORDER", "HAVING", "FETCH", "LIMIT", "OFFSET",
    "UNION", "INTERSECT", "EXCEPT", "SET", "VALUES", "ON", "USING",
    "SELECT", "FOR", "WITH", "QUALIFY", "WHEN", "INTO", "OPTIMIZE",
}
_SQL_IDENT_RE = re.compile(r"[A-Za-z_$@#][A-Za-z0-9_$@#]*")


def normalize_ibmi_sql_naming(sql_text, target_naming="sql"):
    """Normalizes IBM i library/object qualifiers so BOTH `LIB.OBJ` AND `LIB/OBJ` work seamlessly!
    - target_naming == 'sql' (default): converts `LIB/OBJ` -> `LIB.OBJ` ONLY in SQL table/object positions.
    - target_naming == 'system': converts `LIB.OBJ` -> `LIB/OBJ` ONLY in SQL table/object positions.
    String literals ('A/B'), comments (-- / /* */), and arithmetic division (AMT / 100) are NEVER modified."""
    src = str(sql_text or "")
    if not src:
        return src
    tgt = "system" if str(target_naming or "sql").strip().lower() == "system" else "sql"
    src_sep = "/" if tgt == "sql" else "."
    dst_sep = "." if tgt == "sql" else "/"
    if src_sep not in src:
        return src

    # Tokenize preserving exact source slices
    tokens = []
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        nxt = src[i + 1] if i + 1 < n else ""
        if ch.isspace():
            j = i + 1
            while j < n and src[j].isspace():
                j += 1
            tokens.append(("WS", src[i:j]))
            i = j
        elif ch == "-" and nxt == "-":
            j = src.find("\n", i + 2)
            j = n if j < 0 else (j + 1)
            tokens.append(("CMT", src[i:j]))
            i = j
        elif ch == "/" and nxt == "*":
            j = src.find("*/", i + 2)
            j = n if j < 0 else (j + 2)
            tokens.append(("CMT", src[i:j]))
            i = j
        elif ch == "'":
            j = i + 1
            while j < n:
                if src[j] == "'" and j + 1 < n and src[j + 1] == "'":
                    j += 2
                    continue
                if src[j] == "'":
                    j += 1
                    break
                j += 1
            tokens.append(("STR", src[i:j]))
            i = j
        elif ch == '"':
            j = i + 1
            while j < n:
                if src[j] == '"' and j + 1 < n and src[j + 1] == '"':
                    j += 2
                    continue
                if src[j] == '"':
                    j += 1
                    break
                j += 1
            tokens.append(("QIDENT", src[i:j]))
            i = j
        elif ch in ("/", ".", ",", "(", ")", ";"):
            tokens.append(("SYM", ch))
            i += 1
        else:
            m = _SQL_IDENT_RE.match(src, i)
            if m:
                tokens.append(("IDENT", m.group(0)))
                i = m.end()
            else:
                tokens.append(("OTHER", ch))
                i += 1

    # Indices of significant (non-whitespace, non-comment) tokens
    sig = [idx for idx, tk in enumerate(tokens) if tk[0] not in ("WS", "CMT")]
    out_vals = [tk[1] for tk in tokens]

    expect_table = False
    in_from_list = False
    create_index_pending_on = False
    paren_stack = []

    si = 0
    nsig = len(sig)
    while si < nsig:
        ti = sig[si]
        kind, val = tokens[ti]
        up = val.upper() if kind == "IDENT" else ""

        if kind == "SYM":
            if val == "(":
                paren_stack.append((in_from_list, create_index_pending_on))
                in_from_list = False
                expect_table = False
                create_index_pending_on = False
            elif val == ")":
                expect_table = False
                if paren_stack:
                    in_from_list, create_index_pending_on = paren_stack.pop()
                else:
                    in_from_list = False
                    create_index_pending_on = False
            elif val == ",":
                if in_from_list:
                    expect_table = True
            elif val == ";":
                expect_table = False
                in_from_list = False
                create_index_pending_on = False
            si += 1
            continue

        if expect_table:
            if kind == "IDENT" and up in _SQL_TABLE_MOD_KW:
                if up == "INDEX":
                    create_index_pending_on = True
                si += 1
                continue
            if kind in ("IDENT", "QIDENT"):
                # Check pattern: IDENT (src_sep) IDENT
                if si + 2 < nsig:
                    t_sep = sig[si + 1]
                    t_obj = sig[si + 2]
                    if tokens[t_sep] == ("SYM", src_sep) and tokens[t_obj][0] in ("IDENT", "QIDENT"):
                        out_vals[t_sep] = dst_sep
                        expect_table = False
                        si += 3
                        continue
                expect_table = False
                si += 1
                continue
            expect_table = False
            si += 1
            continue

        if kind == "IDENT":
            if up == "FROM":
                in_from_list = True
                expect_table = True
            elif up == "INDEX":
                expect_table = True
                create_index_pending_on = True
            elif up == "ON" and create_index_pending_on:
                expect_table = True
                create_index_pending_on = False
            elif up in _SQL_TABLE_INTRO_KW:
                expect_table = True
                if up in ("JOIN", "USING"):
                    pass
                elif up in ("INTO", "UPDATE", "CALL", "TRUNCATE"):
                    in_from_list = False
            elif up in _SQL_FROM_END_KW:
                in_from_list = False
                expect_table = False
        si += 1

    return "".join(out_vals)



# ==============================================================================
# SAFE CORPORATE SQL DRIVERS (ZERO SHELL, ZERO BINARY DROPS, ZERO PATH CRAWL)
#   1) Native In-Process Windows ODBC (`ctypes.WinDLL("odbc32")` — 0 subprocess,
#      dynamically auto-detects both PCOMM & IBM ACS ODBC drivers via winreg)
#   2) JT400 / IBM ACS JDBC (`jt400.jar` / `acsbundle.jar` via plain-text Java)
#   3) Built-in SQLite (`sqlite3`)
# ==============================================================================

_JT400_BRIDGE_JAVA_SRC = r"""import java.io.*;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.sql.*;
import java.util.*;

public class RpaJt400Bridge {
    private static Connection conn = null;
    private static boolean inTx = false;
    private static URLClassLoader cachedLoader = null;
    private static String cachedLoaderKey = "";

    private static String b64Dec(String s) {
        if (s == null || s.isEmpty()) return "";
        return new String(Base64.getDecoder().decode(s), StandardCharsets.UTF_8);
    }

    private static String jEsc(String s) {
        if (s == null) return "";
        StringBuilder sb = new StringBuilder(s.length() + 16);
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '"': sb.append("\\\""); break;
                case '\\': sb.append("\\\\"); break;
                case '\b': sb.append("\\b"); break;
                case '\f': sb.append("\\f"); break;
                case '\n': sb.append("\\n"); break;
                case '\r': sb.append("\\r"); break;
                case '\t': sb.append("\\t"); break;
                default:
                    if (c < 0x20) sb.append(String.format("\\u%04x", (int) c));
                    else sb.append(c);
            }
        }
        return sb.toString();
    }

    private static String trimRight(String s) {
        if (s == null) return "";
        int end = s.length();
        while (end > 0 && s.charAt(end - 1) == ' ') end--;
        return s.substring(0, end);
    }

    private static void emit(PrintWriter out, String json) {
        out.println(json);
        out.flush();
    }

    private static void emitErr(PrintWriter out, Throwable t, int failedStmt, String txStatus) {
        String state = "";
        String code = "";
        String msg = t.getMessage();
        Throwable cur = t;
        while (cur != null) {
            if (cur instanceof SQLException) {
                SQLException se = (SQLException) cur;
                if (se.getSQLState() != null && !se.getSQLState().isEmpty()) state = se.getSQLState();
                code = String.valueOf(se.getErrorCode());
                if (se.getMessage() != null && !se.getMessage().isEmpty()) msg = se.getMessage();
                break;
            }
            cur = cur.getCause();
        }
        if (msg == null || msg.isEmpty()) msg = t.getClass().getName();
        StringBuilder sb = new StringBuilder();
        sb.append("{\"ok\":false,\"sqlstate\":\"").append(jEsc(state))
          .append("\",\"sqlcode\":\"").append(jEsc(code))
          .append("\",\"error\":\"").append(jEsc(msg)).append("\"");
        if (failedStmt > 0) sb.append(",\"failed_stmt\":").append(failedStmt);
        if (txStatus != null && !txStatus.isEmpty()) sb.append(",\"tx_status\":\"").append(jEsc(txStatus)).append("\"");
        sb.append("}");
        emit(out, sb.toString());
    }

    private static Map<String, String> parseArgs(String line) {
        Map<String, String> map = new HashMap<String, String>();
        String[] parts = line.split("\t");
        if (parts.length > 0) map.put("_CMD", parts[0].trim());
        for (int i = 1; i < parts.length; i++) {
            int eq = parts[i].indexOf('=');
            if (eq > 0) map.put(parts[i].substring(0, eq), parts[i].substring(eq + 1));
        }
        return map;
    }

    private static void safeClose(boolean rb) {
        if (conn != null) {
            if (rb && inTx) {
                try { conn.rollback(); } catch (Throwable ignored) {}
            }
            try { conn.close(); } catch (Throwable ignored) {}
            conn = null;
            inTx = false;
        }
    }

    public static void main(String[] args) throws Exception {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        PrintWriter out = new PrintWriter(new OutputStreamWriter(System.out, StandardCharsets.UTF_8), true);
        try {
            String line;
            while ((line = in.readLine()) != null) {
                line = line.trim();
                if (line.isEmpty()) continue;
                Map<String, String> req = parseArgs(line);
                String cmd = req.getOrDefault("_CMD", "").toUpperCase(Locale.ROOT);
                try {
                    if ("PING".equals(cmd)) {
                        emit(out, "{\"ok\":true,\"java\":\"" + jEsc(System.getProperty("java.version", "")) + "\"}");
                    } else if ("CONNECT".equals(cmd)) {
                        safeClose(true);
                        String url = b64Dec(req.get("URL"));
                        String user = b64Dec(req.get("USER"));
                        String drv = b64Dec(req.get("DRIVER"));
                        String jarList = b64Dec(req.get("JAR"));
                        if (jarList.isEmpty()) {
                            String envJar = System.getenv("_RPA_SQL_JAR");
                            if (envJar != null) jarList = envJar;
                        }
                        if (drv.isEmpty()) drv = "com.ibm.as400.access.AS400JDBCDriver";
                        int timeout = Integer.parseInt(req.getOrDefault("TIMEOUT", "30"));
                        Class<?> drvCls = null;
                        ClassLoader useCl = null;
                        if (!jarList.isEmpty()) {
                            if (cachedLoader != null && cachedLoaderKey.equals(jarList)) {
                                useCl = cachedLoader;
                            } else {
                                List<URL> urls = new ArrayList<>();
                                for (String jp : jarList.split(java.util.regex.Pattern.quote(File.pathSeparator))) {
                                    String jt = jp.trim();
                                    if (!jt.isEmpty()) {
                                        File jf = new File(jt);
                                        if (jf.isFile()) urls.add(jf.toURI().toURL());
                                    }
                                }
                                if (!urls.isEmpty()) {
                                    cachedLoader = new URLClassLoader(urls.toArray(new URL[0]), ClassLoader.getSystemClassLoader());
                                    cachedLoaderKey = jarList;
                                    useCl = cachedLoader;
                                }
                            }
                        }
                        Throwable loadErr = null;
                        ClassLoader[] loaders = new ClassLoader[] { useCl, ClassLoader.getSystemClassLoader(), Thread.currentThread().getContextClassLoader() };
                        for (ClassLoader cl : loaders) {
                            if (cl == null) continue;
                            try {
                                Thread.currentThread().setContextClassLoader(cl);
                                drvCls = Class.forName(drv, true, cl);
                                if (drvCls != null) break;
                            } catch (Throwable te) {
                                loadErr = te;
                            }
                        }
                        if (drvCls == null) {
                            try { drvCls = Class.forName(drv); }
                            catch (Throwable te) { throw (loadErr != null ? loadErr : te); }
                        }
                        DriverManager.setLoginTimeout(Math.max(1, timeout));
                        Properties props = new Properties();
                        if (!user.isEmpty()) props.setProperty("user", user);
                        String pwd = System.getenv("_RPA_SQL_PWD");
                        if (pwd != null && !pwd.isEmpty()) props.setProperty("password", pwd);
                        if (url.toLowerCase(Locale.ROOT).startsWith("jdbc:as400:")) {
                            props.setProperty("prompt", "false");
                            props.setProperty("errors", "full");
                            props.setProperty("translate binary", "true");
                        }
                        if (timeout > 0) props.setProperty("login timeout", String.valueOf(timeout));
                        Object drvObj = drvCls.getDeclaredConstructor().newInstance();
                        if (drvObj instanceof Driver) {
                            conn = ((Driver) drvObj).connect(url, props);
                        }
                        if (conn == null) {
                            conn = DriverManager.getConnection(url, props);
                        }
                        conn.setAutoCommit(true);
                        inTx = false;
                        String prod = "";
                        try {
                            DatabaseMetaData md = conn.getMetaData();
                            prod = md.getDatabaseProductName() + " " + md.getDatabaseProductVersion();
                        } catch (Throwable ignored) {}
                        emit(out, "{\"ok\":true,\"driver\":\"" + jEsc(drv) + "\",\"server_ver\":\"" + jEsc(prod.trim()) + "\"}");
                    } else if ("BEGIN".equals(cmd)) {
                        if (conn == null) throw new SQLException("Koneksi DB2 belum dibuka.", "08003", -99999);
                        if (!inTx) { conn.setAutoCommit(false); inTx = true; }
                        emit(out, "{\"ok\":true,\"tx_status\":\"IN_GROUP\"}");
                    } else if ("COMMIT".equals(cmd)) {
                        if (conn != null && inTx) { conn.commit(); conn.setAutoCommit(true); inTx = false; }
                        emit(out, "{\"ok\":true,\"tx_status\":\"COMMITTED\"}");
                    } else if ("ROLLBACK".equals(cmd)) {
                        if (conn != null && inTx) { conn.rollback(); conn.setAutoCommit(true); inTx = false; }
                        emit(out, "{\"ok\":true,\"tx_status\":\"ROLLED_BACK\"}");
                    } else if ("QUERY".equals(cmd)) {
                        if (conn == null) throw new SQLException("Koneksi DB2 belum dibuka.", "08003", -99999);
                        String sql = b64Dec(req.get("SQL"));
                        int maxR = Integer.parseInt(req.getOrDefault("MAX", "500"));
                        int timeout = Integer.parseInt(req.getOrDefault("TIMEOUT", "30"));
                        int pCount = Integer.parseInt(req.getOrDefault("PCOUNT", "0"));
                        PreparedStatement ps = conn.prepareStatement(sql);
                        try {
                            try { ps.setQueryTimeout(Math.max(1, timeout)); } catch (Throwable ignored) {}
                            for (int i = 0; i < pCount; i++) ps.setString(i + 1, b64Dec(req.get("P" + i)));
                            ResultSet rs = ps.executeQuery();
                            try {
                                ResultSetMetaData md = rs.getMetaData();
                                int cc = md.getColumnCount();
                                String[] cols = new String[cc];
                                for (int i = 0; i < cc; i++) {
                                    String cn = md.getColumnLabel(i + 1);
                                    if (cn == null || cn.trim().isEmpty()) cn = md.getColumnName(i + 1);
                                    if (cn == null || cn.trim().isEmpty()) cn = "COL_" + (i + 1);
                                    cols[i] = cn.trim();
                                }
                                StringBuilder sb = new StringBuilder();
                                sb.append("{\"ok\":true,\"columns\":[");
                                for (int i = 0; i < cc; i++) {
                                    if (i > 0) sb.append(',');
                                    sb.append('"').append(jEsc(cols[i])).append('"');
                                }
                                sb.append("],\"rows\":[");
                                int count = 0;
                                boolean trunc = false;
                                while (rs.next()) {
                                    if (maxR > 0 && count >= maxR) { trunc = true; break; }
                                    if (count > 0) sb.append(',');
                                    sb.append('{');
                                    for (int i = 0; i < cc; i++) {
                                        if (i > 0) sb.append(',');
                                        Object val = rs.getObject(i + 1);
                                        String sv = (val == null) ? "" : trimRight(String.valueOf(val));
                                        sb.append('"').append(jEsc(cols[i])).append("\":\"").append(jEsc(sv)).append('"');
                                    }
                                    sb.append('}');
                                    count++;
                                }
                                sb.append("],\"row_count\":").append(count)
                                  .append(",\"truncated\":").append(trunc ? "true" : "false").append("}");
                                emit(out, sb.toString());
                            } finally { try { rs.close(); } catch (Throwable ignored) {} }
                        } finally { try { ps.close(); } catch (Throwable ignored) {} }
                    } else if ("MODIFY".equals(cmd)) {
                        if (conn == null) throw new SQLException("Koneksi DB2 belum dibuka.", "08003", -99999);
                        boolean useTx = "1".equals(req.get("USE_TX"));
                        boolean dryRun = "1".equals(req.get("DRY_RUN"));
                        int timeout = Integer.parseInt(req.getOrDefault("TIMEOUT", "30"));
                        int sCount = Integer.parseInt(req.getOrDefault("SCOUNT", "0"));
                        boolean localTx = (!inTx) && (useTx || dryRun);
                        if (localTx) conn.setAutoCommit(false);
                        int totalAff = 0;
                        int stmtIdx = 0;
                        try {
                            for (int s = 0; s < sCount; s++) {
                                stmtIdx = s + 1;
                                String sql = b64Dec(req.get("S" + s));
                                int pc = Integer.parseInt(req.getOrDefault("S" + s + "_PC", "0"));
                                PreparedStatement ps = conn.prepareStatement(sql);
                                try {
                                    try { ps.setQueryTimeout(Math.max(1, timeout)); } catch (Throwable ignored) {}
                                    for (int i = 0; i < pc; i++) ps.setString(i + 1, b64Dec(req.get("S" + s + "_P" + i)));
                                    int aff = ps.executeUpdate();
                                    if (aff > 0) totalAff += aff;
                                } finally { try { ps.close(); } catch (Throwable ignored) {} }
                            }
                            if (dryRun) {
                                if (localTx) { conn.rollback(); conn.setAutoCommit(true); }
                                emit(out, "{\"ok\":true,\"affected\":" + totalAff + ",\"tx_status\":\"DRY_RUN_ROLLED_BACK\"}");
                            } else {
                                if (localTx) { conn.commit(); conn.setAutoCommit(true); }
                                String stLabel = inTx ? "IN_GROUP" : (useTx ? "COMMITTED" : "NO_JOURNAL");
                                emit(out, "{\"ok\":true,\"affected\":" + totalAff + ",\"tx_status\":\"" + stLabel + "\"}");
                            }
                        } catch (Throwable ex) {
                            if (localTx) {
                                try { conn.rollback(); } catch (Throwable ignored) {}
                                try { conn.setAutoCommit(true); } catch (Throwable ignored) {}
                            }
                            emitErr(out, ex, stmtIdx, inTx ? "IN_GROUP" : "ROLLED_BACK");
                        }
                    } else if ("CLOSE".equals(cmd)) {
                        boolean rb = !"0".equals(req.get("RB"));
                        safeClose(rb);
                        emit(out, "{\"ok\":true}");
                        break;
                    } else {
                        emit(out, "{\"ok\":false,\"error\":\"Unknown command: " + jEsc(cmd) + "\"}");
                    }
                } catch (Throwable ex) {
                    emitErr(out, ex, 0, "");
                }
            }
        } finally {
            safeClose(true);
        }
    }
}
"""


_JT400_BRIDGE_NASHORN_JS = r"""// Plain-text Java 8 JRE fallback bridge (Nashorn) for jt400.jar / IBM ACS acsbundle.jar
// Uses explicit URLClassLoader + Driver.connect(url, props) to bypass Java 8 Nashorn ExtClassLoader & DriverManager restrictions.
var BufferedReader = Java.type("java.io.BufferedReader");
var InputStreamReader = Java.type("java.io.InputStreamReader");
var PrintWriter = Java.type("java.io.PrintWriter");
var File = Java.type("java.io.File");
var URLArr = Java.type("java.net.URL[]");
var URLClassLoader = Java.type("java.net.URLClassLoader");
var ClassLoader = Java.type("java.lang.ClassLoader");
var Thread = Java.type("java.lang.Thread");
var Base64 = Java.type("java.util.Base64");
var Properties = Java.type("java.util.Properties");
var ArrayList = Java.type("java.util.ArrayList");
var StandardCharsets = Java.type("java.nio.charset.StandardCharsets");
var DriverManager = Java.type("java.sql.DriverManager");
var SQLException = Java.type("java.sql.SQLException");
var System = Java.type("java.lang.System");
var Class = Java.type("java.lang.Class");
var JString = Java.type("java.lang.String");

var conn = null;
var inTx = false;
var cachedDriverLoader = null;
var cachedDriverKey = "";

function b64Dec(s) {
    if (!s) return "";
    return String(new JString(Base64.getDecoder().decode(s), StandardCharsets.UTF_8));
}
function trimRight(s) {
    if (s === null || s === undefined) return "";
    return String(s).replace(/ +$/, "");
}
function emit(out, obj) {
    out.println(JSON.stringify(obj));
    out.flush();
}
function emitErr(out, ex, failedStmt, txStatus) {
    var st = "", cd = "", msg = String(ex);
    var cur = ex;
    while (cur) {
        if (cur instanceof SQLException) {
            st = cur.getSQLState() ? String(cur.getSQLState()) : "";
            cd = String(cur.getErrorCode());
            if (cur.getMessage()) msg = String(cur.getMessage());
            break;
        }
        cur = cur.getCause ? cur.getCause() : null;
    }
    var o = { ok: false, sqlstate: st, sqlcode: cd, error: msg };
    if (failedStmt > 0) o.failed_stmt = failedStmt;
    if (txStatus) o.tx_status = txStatus;
    emit(out, o);
}
function safeClose(rb) {
    if (conn) {
        try { if (rb && inTx) conn.rollback(); } catch (e) {}
        try { conn.close(); } catch (e) {}
        conn = null;
        inTx = false;
    }
}
function loadDriverAndConnect(drvName, jarListStr, url, usr, pwd, timeoutSec) {
    var cl = null;
    if (jarListStr) {
        if (cachedDriverLoader && cachedDriverKey === jarListStr) {
            cl = cachedDriverLoader;
        } else {
            var sep = String(File.pathSeparator);
            var rawItems = String(jarListStr).split(sep);
            var urls = new ArrayList();
            for (var k = 0; k < rawItems.length; k++) {
                var p = String(rawItems[k] || "").trim();
                if (!p) continue;
                var f = new File(p);
                if (f.isFile()) urls.add(f.toURI().toURL());
            }
            if (urls.size() > 0) {
                var arr = new URLArr(urls.size());
                for (var u = 0; u < urls.size(); u++) arr[u] = urls.get(u);
                cl = new URLClassLoader(arr, ClassLoader.getSystemClassLoader());
                cachedDriverLoader = cl;
                cachedDriverKey = jarListStr;
            }
        }
    }
    var drvClass = null;
    var lastErr = null;
    var loaders = [];
    if (cl) loaders.push(cl);
    try { var scl = ClassLoader.getSystemClassLoader(); if (scl) loaders.push(scl); } catch (e) {}
    try { var tcl = Thread.currentThread().getContextClassLoader(); if (tcl) loaders.push(tcl); } catch (e) {}

    for (var li = 0; li < loaders.length; li++) {
        try {
            Thread.currentThread().setContextClassLoader(loaders[li]);
            drvClass = Class.forName(drvName, true, loaders[li]);
            if (drvClass) break;
        } catch (e) {
            lastErr = e;
        }
    }
    if (!drvClass) {
        try {
            drvClass = Class.forName(drvName);
        } catch (e) {
            throw (lastErr || e);
        }
    }

    var props = new Properties();
    if (usr) props.setProperty("user", usr);
    if (pwd) props.setProperty("password", pwd);
    if (String(url).toLowerCase().indexOf("jdbc:as400:") === 0) {
        props.setProperty("prompt", "false");
        props.setProperty("errors", "full");
        props.setProperty("translate binary", "true");
    }
    if (timeoutSec > 0) {
        props.setProperty("login timeout", String(timeoutSec));
        try { DriverManager.setLoginTimeout(timeoutSec); } catch (e) {}
    }

    var drvObj = drvClass.newInstance();
    var c = drvObj.connect(url, props);
    if (!c) {
        c = DriverManager.getConnection(url, props);
    }
    return c;
}

var br = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
var out = new PrintWriter(System.out, true);
try {
    var line;
    while ((line = br.readLine()) !== null) {
        if (!line.trim()) continue;
        var parts = line.split("\t");
        var cmd = parts[0];
        var req = {};
        for (var i = 1; i < parts.length; i++) {
            var eq = parts[i].indexOf("=");
            if (eq > 0) req[parts[i].substring(0, eq)] = parts[i].substring(eq + 1);
        }
        try {
            if (cmd === "PING") {
                emit(out, { ok: true, pong: true, java: String(System.getProperty("java.version") || "") });
            } else if (cmd === "CONNECT") {
                safeClose(false);
                var drv = b64Dec(req.DRIVER || "") || "com.ibm.as400.access.AS400JDBCDriver";
                var url = b64Dec(req.URL || "");
                var usr = b64Dec(req.USER || "");
                var jarList = b64Dec(req.JAR || "") || String(System.getenv("_RPA_SQL_JAR") || "");
                var pwd = System.getenv("_RPA_SQL_PWD") || "";
                var to = parseInt(req.TIMEOUT || "30", 10);
                conn = loadDriverAndConnect(drv, jarList, url, usr, pwd, to);
                conn.setAutoCommit(true);
                inTx = false;
                emit(out, { ok: true, connected: true });
            } else if (cmd === "BEGIN") {
                if (!conn) throw new Error("Not connected");
                if (!inTx) { conn.setAutoCommit(false); inTx = true; }
                emit(out, { ok: true, tx_status: "IN_GROUP" });
            } else if (cmd === "COMMIT") {
                if (conn && inTx) { conn.commit(); conn.setAutoCommit(true); inTx = false; }
                emit(out, { ok: true, tx_status: "COMMITTED" });
            } else if (cmd === "ROLLBACK") {
                if (conn && inTx) { conn.rollback(); conn.setAutoCommit(true); inTx = false; }
                emit(out, { ok: true, tx_status: "ROLLED_BACK" });
            } else if (cmd === "QUERY") {
                if (!conn) throw new Error("Not connected");
                var sql = b64Dec(req.SQL || "");
                var maxR = parseInt(req.MAX || "5000", 10);
                var toQ = parseInt(req.TIMEOUT || "30", 10);
                var pc = parseInt(req.PCOUNT || "0", 10);
                var ps = conn.prepareStatement(sql);
                try {
                    try { ps.setQueryTimeout(Math.max(1, toQ)); } catch (e) {}
                    for (var pi = 0; pi < pc; pi++) ps.setString(pi + 1, b64Dec(req["P" + pi] || ""));
                    var rs = ps.executeQuery();
                    try {
                        var md = rs.getMetaData();
                        var cc = md.getColumnCount();
                        var cols = [], used = {};
                        for (var ci = 1; ci <= cc; ci++) {
                            var nm = md.getColumnLabel(ci);
                            if (!nm) nm = md.getColumnName(ci);
                            nm = nm ? String(nm).trim() : ("COL_" + ci);
                            var cn = nm, suf = 2;
                            while (used[cn]) { cn = nm + "_" + suf; suf++; }
                            used[cn] = true;
                            cols.push(cn);
                        }
                        var rows = [], trunc = false;
                        while (rs.next()) {
                            if (maxR > 0 && rows.length >= maxR) { trunc = true; break; }
                            var rowObj = {};
                            for (var ri = 1; ri <= cc; ri++) {
                                var v = rs.getString(ri);
                                rowObj[cols[ri - 1]] = v === null ? "" : trimRight(v);
                            }
                            rows.push(rowObj);
                        }
                        emit(out, { ok: true, columns: cols, rows: rows, row_count: rows.length, truncated: trunc });
                    } finally { try { rs.close(); } catch (e) {} }
                } finally { try { ps.close(); } catch (e) {} }
            } else if (cmd === "MODIFY") {
                if (!conn) throw new Error("Not connected");
                var useTx = req.USE_TX !== "0";
                var dryRun = req.DRY_RUN === "1";
                var toM = parseInt(req.TIMEOUT || "30", 10);
                var sc = parseInt(req.SCOUNT || "0", 10);
                var localTx = (!inTx) && (useTx || dryRun);
                var totalAff = 0, sIdx = 0;
                try {
                    if (localTx) conn.setAutoCommit(false);
                    for (var si = 0; si < sc; si++) {
                        sIdx = si + 1;
                        var stSql = b64Dec(req["S" + si] || "");
                        var spc = parseInt(req["S" + si + "_PC"] || "0", 10);
                        var psm = conn.prepareStatement(stSql);
                        try {
                            try { psm.setQueryTimeout(Math.max(1, toM)); } catch (e) {}
                            for (var pj = 0; pj < spc; pj++) psm.setString(pj + 1, b64Dec(req["S" + si + "_P" + pj] || ""));
                            var aff = psm.executeUpdate();
                            if (aff > 0) totalAff += aff;
                        } finally { try { psm.close(); } catch (e) {} }
                    }
                    if (dryRun) {
                        if (localTx) { conn.rollback(); conn.setAutoCommit(true); }
                        emit(out, { ok: true, affected: totalAff, tx_status: "DRY_RUN_ROLLED_BACK" });
                    } else {
                        if (localTx) { conn.commit(); conn.setAutoCommit(true); }
                        var stLbl = inTx ? "IN_GROUP" : (useTx ? "COMMITTED" : "NO_JOURNAL");
                        emit(out, { ok: true, affected: totalAff, tx_status: stLbl });
                    }
                } catch (exm) {
                    if (localTx) {
                        try { conn.rollback(); } catch (e) {}
                        try { conn.setAutoCommit(true); } catch (e) {}
                    }
                    emitErr(out, exm, sIdx, inTx ? "IN_GROUP" : "ROLLED_BACK");
                }
            } else if (cmd === "CLOSE") {
                safeClose(req.RB !== "0");
                emit(out, { ok: true });
                break;
            } else {
                emit(out, { ok: false, error: "Unknown command: " + cmd });
            }
        } catch (ex) {
            emitErr(out, ex, 0, "");
        }
    }
} finally {
    safeClose(true);
}
"""

_JAVA_VERSION_CACHE = {}


def _b64_utf8(val):
    return base64.b64encode(str(val or "").encode("utf-8")).decode("ascii")


def _python_bits():
    return 64 if struct.calcsize("P") >= 8 else 32


def _extract_win_paths_from_blob(raw_bytes):
    """Extracts Windows file paths (ASCII + UTF-16LE) from a .lnk shortcut or registry command string."""
    found = []
    seen = set()
    for pat in (
        re.compile(rb"[A-Za-z]:\\[^\x00\"<>|*?\r\n]{3,240}"),
    ):
        for m in pat.findall(raw_bytes):
            try:
                p = m.decode("latin-1", errors="ignore").strip().rstrip("\\/")
                if p and p.lower() not in seen:
                    seen.add(p.lower())
                    found.append(p)
            except Exception:
                pass
    try:
        u16 = raw_bytes.decode("utf-16le", errors="ignore")
        for m in re.findall(r"[A-Za-z]:\\[^\x00\"<>|*?\r\n]{3,240}", u16):
            p = m.strip().rstrip("\\/")
            if p and p.lower() not in seen:
                seen.add(p.lower())
                found.append(p)
    except Exception:
        pass
    return found


def _derive_jar_candidates_from_path(raw_path):
    """Given any IBM ACS or PCOMM path (exe, dir, or jar), yields exact acsbundle.jar / jt400.jar candidates."""
    import ntpath as _ntpath
    out = []
    if not raw_path:
        return out
    p = str(raw_path).strip().strip('"').strip()
    # Extract path if wrapped inside command line like '"C:\...\acslaunch_win-64.exe" "%1"'
    m = re.search(r'([A-Za-z]:\\[^"<>|*?\r\n]+?\.(?:jar|exe))', p, re.I)
    if m:
        p = m.group(1)
    pm = _ntpath if ("\\" in p or re.match(r"^[A-Za-z]:", p)) else os.path
    low = p.lower()
    if low.endswith(".jar"):
        out.append(p)
        base = pm.dirname(p)
    elif pm.splitext(low)[1] in (".exe", ".dll", ".hod", ".ws"):
        base = pm.dirname(p)
    else:
        base = p
    cur = base
    for _ in range(4):
        if not cur or cur == pm.dirname(cur):
            break
        out.extend([
            pm.join(cur, "acsbundle.jar"),
            pm.join(cur, "jt400.jar"),
            pm.join(cur, "lib", "jt400.jar"),
            pm.join(cur, "jt400", "lib", "jt400.jar"),
        ])
        cur = pm.dirname(cur)
    return out


def _discover_acs_and_pcomm_paths_from_registry():
    """Reads read-only HKCU/HKLM registry keys for IBM ACS & PCOMM paths (0 subprocess, 0 disk crawl)."""
    if os.name != "nt":
        return []
    paths = []
    try:
        import winreg
        views = [winreg.KEY_READ]
        if hasattr(winreg, "KEY_WOW64_64KEY"):
            views.append(winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
        if hasattr(winreg, "KEY_WOW64_32KEY"):
            views.append(winreg.KEY_READ | winreg.KEY_WOW64_32KEY)

        # 1) Direct IBM ACS / PCOMM / Client Access keys
        direct_keys = [
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\IBM\ClientSolutions"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\IBM\ClientSolutions"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\IBM\ClientSolutions\EHLLAPI"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\IBM\Client Access Express\CurrentVersion"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\IBM\Client Access\CurrentVersion"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\pcsws.exe"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\pcsws.exe"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Classes\IBM.ACS.HOD\shell\open\command"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Classes\IBM.ACS.HOD\shell\open\command"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Classes\IBM.ACS.SQL\shell\open\command"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Classes\IBM.ACS.SQL\shell\open\command"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Classes\IBM.ACS.BCHX\shell\open\command"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Classes\IBM.ACS.BCHX\shell\open\command"),
        ]
        for root, sub in direct_keys:
            for flg in views:
                try:
                    with winreg.OpenKey(root, sub, 0, flg) as k:
                        idx = 0
                        while idx < 64:
                            try:
                                _vn, vv, _vt = winreg.EnumValue(k, idx)
                                idx += 1
                                if isinstance(vv, str) and (":\\" in vv):
                                    paths.append(vv)
                            except OSError:
                                break
                except OSError:
                    continue

        # 2) HKCU MuiCache — records exact path of acslaunch_win-*.exe / pcsws.exe the user has already opened
        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache",
                0,
                winreg.KEY_READ,
            ) as mk:
                idx = 0
                while idx < 512:
                    try:
                        vn, _vv, _vt = winreg.EnumValue(mk, idx)
                        idx += 1
                        low = str(vn or "").lower()
                        if any(tok in low for tok in ("acslaunch", "acsbundle", "clientsolutions", "pcsws.exe", "client access")):
                            clean = re.sub(r"\.(FriendlyAppName|ApplicationCompany)$", "", str(vn), flags=re.I)
                            if ":\\" in clean:
                                paths.append(clean)
                    except OSError:
                        break
        except OSError:
            pass

        # 3) Uninstall keys mentioning ClientSolutions / IBM i Access / Client Access
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for flg in views:
                try:
                    with winreg.OpenKey(root, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", 0, flg) as uk:
                        idx = 0
                        while idx < 512:
                            try:
                                sub_name = winreg.EnumKey(uk, idx)
                                idx += 1
                            except OSError:
                                break
                            try:
                                with winreg.OpenKey(uk, sub_name, 0, flg) as sk:
                                    dn = ""
                                    try:
                                        dn = str(winreg.QueryValueEx(sk, "DisplayName")[0] or "")
                                    except OSError:
                                        pass
                                    if any(tok in (sub_name + " " + dn).lower() for tok in ("client solutions", "clientsolutions", "ibm i access", "iseries access", "client access")):
                                        for val_name in ("InstallLocation", "DisplayIcon", "UninstallString"):
                                            try:
                                                v = str(winreg.QueryValueEx(sk, val_name)[0] or "")
                                                if ":\\" in v:
                                                    paths.append(v)
                                            except OSError:
                                                pass
                            except OSError:
                                continue
                except OSError:
                    continue
    except Exception:
        pass
    return paths


def _discover_acs_paths_from_shortcuts():
    """Reads user Desktop & Start Menu .lnk shortcuts mentioning IBM/ACS/AS400 (max depth 2, 0 subprocess)."""
    if os.name != "nt":
        return []
    userprofile = os.environ.get("USERPROFILE", "")
    appdata = os.environ.get("APPDATA", "")
    programdata = os.environ.get("ProgramData", r"C:\ProgramData")
    roots = [
        os.path.join(userprofile, "Desktop") if userprofile else "",
        r"C:\Users\Public\Desktop",
        os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs") if appdata else "",
        os.path.join(programdata, "Microsoft", "Windows", "Start Menu", "Programs") if programdata else "",
    ]
    keywords = ("acs", "ibm", "client", "as400", "5250", "iseries", "pcomm", "access")
    paths = []
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        dirs_to_check = [root]
        try:
            for ent in os.listdir(root):
                sub = os.path.join(root, ent)
                if os.path.isdir(sub) and any(k in ent.lower() for k in keywords):
                    dirs_to_check.append(sub)
        except OSError:
            pass
        for d in dirs_to_check:
            try:
                for fn in os.listdir(d):
                    low = fn.lower()
                    if not low.endswith(".lnk"):
                        continue
                    if not any(k in low for k in keywords):
                        continue
                    full_lnk = os.path.join(d, fn)
                    try:
                        with open(full_lnk, "rb") as fp:
                            blob = fp.read(65536)
                        for p in _extract_win_paths_from_blob(blob):
                            pl = p.lower()
                            if any(t in pl for t in ("acs", "clientsolutions", "jt400", "client access", "pcsws")):
                                paths.append(p)
                    except OSError:
                        continue
            except OSError:
                continue
    return paths


def find_jt400_jar(explicit_path=""):
    """Auto-discovers jt400.jar or IBM ACS acsbundle.jar from app dirs, IBM ACS, PCOMM/Client Access, Registry & shortcuts."""
    exp = str(explicit_path or "").strip().strip('"')
    if exp:
        p = resolve_local_path(exp, BASE_DIR)
        if os.path.isfile(p):
            return p
        if os.path.isfile(exp):
            return exp

    userprofile = os.environ.get("USERPROFILE", "")
    localappdata = os.environ.get("LOCALAPPDATA", "")
    appdata = os.environ.get("APPDATA", "")

    exact_candidates = [
        os.path.join(BASE_DIR, "jt400.jar"),
        os.path.join(BASE_DIR, "lib", "jt400.jar"),
        os.path.join(BASE_DIR, "drivers", "jt400.jar"),
        os.path.join(BASE_DIR, "data", "jdbc", "jt400.jar"),
        os.path.join(BASE_DIR, "acsbundle.jar"),
        os.path.join(BASE_DIR, "lib", "acsbundle.jar"),
        os.path.join(BASE_DIR, "drivers", "acsbundle.jar"),
    ]
    # Check 1-2 parent folders of BASE_DIR (e.g. shared RPA folder holding acsbundle.jar / jt400.jar)
    cur_p = os.path.abspath(BASE_DIR)
    for _ in range(2):
        parent_p = os.path.dirname(cur_p)
        if not parent_p or parent_p == cur_p:
            break
        exact_candidates.extend([
            os.path.join(parent_p, "jt400.jar"),
            os.path.join(parent_p, "acsbundle.jar"),
            os.path.join(parent_p, "IBM", "ClientSolutions", "acsbundle.jar"),
        ])
        cur_p = parent_p

    # Exact standard IBM ACS & PCOMM / Client Access locations
    acs_bases = [
        os.path.join(userprofile, "IBM", "ClientSolutions") if userprofile else "",
        os.path.join(userprofile, "Documents", "IBM", "ClientSolutions") if userprofile else "",
        os.path.join(userprofile, "Downloads", "IBM", "ClientSolutions") if userprofile else "",
        os.path.join(userprofile, "Desktop", "IBM", "ClientSolutions") if userprofile else "",
        os.path.join(localappdata, "IBM", "ClientSolutions") if localappdata else "",
        os.path.join(appdata, "IBM", "ClientSolutions") if appdata else "",
        r"C:\Users\Public\IBM\ClientSolutions",
        r"C:\Program Files\IBM\ClientSolutions",
        r"C:\Program Files (x86)\IBM\ClientSolutions",
        r"C:\IBM\ClientSolutions",
        r"C:\IBM\ACS",
        r"D:\IBM\ClientSolutions",
        r"D:\IBM\ACS",
    ]
    for b in acs_bases:
        if b:
            exact_candidates.append(os.path.join(b, "acsbundle.jar"))
            exact_candidates.append(os.path.join(b, "jt400.jar"))

    # IBM Client Access / PCOMM bundled jt400.jar
    exact_candidates.extend([
        r"C:\Program Files (x86)\IBM\Client Access\jt400\lib\jt400.jar",
        r"C:\Program Files\IBM\Client Access\jt400\lib\jt400.jar",
        r"C:\Program Files (x86)\IBM\Client Access\jt400\lib\jt400Native.jar",
        r"C:\Program Files\IBM\Client Access\jt400\lib\jt400Native.jar",
    ])

    seen = set()
    for cand in exact_candidates:
        if not cand:
            continue
        key = cand.lower()
        if key in seen:
            continue
        seen.add(key)
        if os.path.isfile(cand):
            return cand

    # Registry & Desktop/Start Menu shortcut discovery (Windows, 0 subprocess, 0 recursive crawl)
    if os.name == "nt":
        for raw_p in _discover_acs_and_pcomm_paths_from_registry() + _discover_acs_paths_from_shortcuts():
            for cand in _derive_jar_candidates_from_path(raw_p):
                key = cand.lower()
                if key in seen:
                    continue
                seen.add(key)
                if os.path.isfile(cand):
                    return cand

    return ""


def _detect_java_major_version(java_exe):
    """Detects Java major version (e.g. 8, 11, 17, 21) via `java -version` (cached)."""
    if not java_exe:
        return 0
    key = os.path.abspath(java_exe).lower()
    if key in _JAVA_VERSION_CACHE:
        return _JAVA_VERSION_CACHE[key]
    ver = 0
    try:
        r = subprocess.run(
            [java_exe, "-version"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=CREATE_NO_WINDOW,
        )
        out = (r.stderr or "") + "\n" + (r.stdout or "")
        m = re.search(r'version\s+"(\d+)(?:\.(\d+))?', out, re.I)
        if m:
            maj = int(m.group(1))
            ver = int(m.group(2)) if (maj == 1 and m.group(2)) else maj
    except Exception:
        ver = 0
    _JAVA_VERSION_CACHE[key] = ver
    return ver


def find_java_exe(explicit_path="", jar_path=""):
    """Auto-discovers java / java.exe from explicit path, JAVA_HOME, ACS bundled JRE, PATH, Registry & standard Java roots."""
    exp = str(explicit_path or "").strip().strip('"')
    if exp:
        p = resolve_local_path(exp, BASE_DIR)
        if os.path.isfile(p):
            return p
        if os.path.isfile(exp):
            return exp

    exe_name = "java.exe" if os.name == "nt" else "java"
    candidates = []

    for env_k in ("JAVA_HOME", "JRE_HOME"):
        jh = os.environ.get(env_k, "").strip().strip('"')
        if jh:
            candidates.append(os.path.join(jh, "bin", exe_name))

    # Bundled JRE inside IBM ACS folder (right next to acsbundle.jar)
    if jar_path:
        jdir = os.path.dirname(os.path.abspath(jar_path))
        candidates.extend([
            os.path.join(jdir, "jre", "bin", exe_name),
            os.path.join(jdir, "java", "bin", exe_name),
            os.path.join(jdir, "Start_Programs", "Windows_x86-64", "jre", "bin", exe_name),
            os.path.join(jdir, "Start_Programs", "Windows_i386-32", "jre", "bin", exe_name),
        ])
        try:
            for ent in os.listdir(jdir):
                low = ent.lower()
                if low.startswith(("jre", "jdk", "java", "semeru", "temurin")):
                    candidates.append(os.path.join(jdir, ent, "bin", exe_name))
        except OSError:
            pass

    found_path = shutil.which(exe_name) or shutil.which("java")
    if found_path:
        candidates.append(found_path)

    if os.name == "nt":
        try:
            import winreg
            views = [winreg.KEY_READ]
            if hasattr(winreg, "KEY_WOW64_64KEY"):
                views.append(winreg.KEY_READ | winreg.KEY_WOW64_64KEY)
            if hasattr(winreg, "KEY_WOW64_32KEY"):
                views.append(winreg.KEY_READ | winreg.KEY_WOW64_32KEY)
            reg_bases = [
                r"SOFTWARE\JavaSoft\JDK",
                r"SOFTWARE\JavaSoft\JRE",
                r"SOFTWARE\JavaSoft\Java Runtime Environment",
                r"SOFTWARE\JavaSoft\Java Development Kit",
                r"SOFTWARE\Eclipse Adoptium\JDK",
                r"SOFTWARE\Eclipse Adoptium\JRE",
                r"SOFTWARE\Semeru\JDK",
                r"SOFTWARE\Semeru\JRE",
                r"SOFTWARE\IBM\Semeru\JDK",
                r"SOFTWARE\IBM\Semeru\JRE",
                r"SOFTWARE\IBM\Java2 Runtime Environment",
                r"SOFTWARE\AdoptOpenJDK\JDK",
                r"SOFTWARE\AdoptOpenJDK\JRE",
                r"SOFTWARE\Azul Systems\Zulu",
                r"SOFTWARE\Microsoft\JDK",
            ]
            for rb in reg_bases:
                for flg in views:
                    try:
                        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rb, 0, flg) as k:
                            idx = 0
                            while idx < 32:
                                try:
                                    sub = winreg.EnumKey(k, idx)
                                    idx += 1
                                except OSError:
                                    break
                                for sub_path in (sub, sub + r"\hotspot\MSI"):
                                    try:
                                        with winreg.OpenKey(k, sub_path, 0, flg) as sk:
                                            for vn in ("JavaHome", "Path", "InstallationPath"):
                                                try:
                                                    jh = str(winreg.QueryValueEx(sk, vn)[0] or "").strip().strip('"')
                                                    if jh:
                                                        candidates.append(os.path.join(jh, "bin", exe_name))
                                                except OSError:
                                                    pass
                                    except OSError:
                                        continue
                    except OSError:
                        continue

            # MuiCache entries for java.exe / javaw.exe
            try:
                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"SOFTWARE\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache",
                    0,
                    winreg.KEY_READ,
                ) as mk:
                    idx = 0
                    while idx < 512:
                        try:
                            vn, _vv, _vt = winreg.EnumValue(mk, idx)
                            idx += 1
                            clean = re.sub(r"\.(FriendlyAppName|ApplicationCompany)$", "", str(vn), flags=re.I)
                            low = clean.lower()
                            if low.endswith(r"\java.exe"):
                                candidates.append(clean)
                            elif low.endswith(r"\javaw.exe"):
                                candidates.append(clean[:-9] + "java.exe")
                        except OSError:
                            break
            except OSError:
                pass
        except Exception:
            pass

        # 1-level direct children of standard Java installation roots (NO recursive crawling)
        localapp = os.environ.get("LOCALAPPDATA", "")
        java_roots = [
            r"C:\Program Files\Java",
            r"C:\Program Files\Eclipse Adoptium",
            r"C:\Program Files\IBM",
            r"C:\Program Files\Semeru",
            r"C:\Program Files\Microsoft",
            r"C:\Program Files\Zulu",
            r"C:\Program Files (x86)\Java",
            os.path.join(localapp, "Programs", "Eclipse Adoptium") if localapp else "",
        ]
        for jr in java_roots:
            if not jr or not os.path.isdir(jr):
                continue
            try:
                for ent in sorted(os.listdir(jr), reverse=True):
                    candidates.append(os.path.join(jr, ent, "bin", exe_name))
            except OSError:
                continue

    valid = []
    seen = set()
    for c in candidates:
        if not c:
            continue
        key = c.lower()
        if key in seen:
            continue
        seen.add(key)
        if os.path.isfile(c):
            valid.append(c)

    if not valid:
        return ""
    if len(valid) == 1:
        return valid[0]
    # Prefer Java 11+ (supports direct JEP 330 .java launch) over Java 8 when multiple exist
    for c in valid:
        if _detect_java_major_version(c) >= 11:
            return c
    return valid[0]


def _ensure_jt400_bridge_source(target_dir=None):
    """Writes plain-text RpaJt400Bridge.java inside data/jdbc/ (zero compiled binary blob in EXE)."""
    bdir = target_dir or resolve_local_path(os.path.join("data", "jdbc"), BASE_DIR)
    os.makedirs(bdir, exist_ok=True)
    src_path = os.path.join(bdir, "RpaJt400Bridge.java")
    expected_sha = hashlib.sha256(_JT400_BRIDGE_JAVA_SRC.encode("utf-8")).hexdigest()
    if os.path.isfile(src_path):
        try:
            with open(src_path, "rb") as _rfp:
                if hashlib.sha256(_rfp.read()).hexdigest() == expected_sha:
                    return src_path
        except Exception:
            pass
    with open(src_path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(_JT400_BRIDGE_JAVA_SRC)
    return src_path


def _ensure_jt400_nashorn_script(target_dir=None):
    """Writes plain-text RpaJt400Bridge.js for Java 8 JRE-only systems (zero binary blob in EXE)."""
    bdir = target_dir or resolve_local_path(os.path.join("data", "jdbc"), BASE_DIR)
    os.makedirs(bdir, exist_ok=True)
    js_path = os.path.join(bdir, "RpaJt400Bridge.js")
    expected_sha = hashlib.sha256(_JT400_BRIDGE_NASHORN_JS.encode("utf-8")).hexdigest()
    if os.path.isfile(js_path):
        try:
            with open(js_path, "rb") as _rfp:
                if hashlib.sha256(_rfp.read()).hexdigest() == expected_sha:
                    return js_path
        except Exception:
            pass
    with open(js_path, "w", encoding="utf-8", newline="\n") as fp:
        fp.write(_JT400_BRIDGE_NASHORN_JS)
    return js_path


def build_jt400_jdbc_url(prof):
    """Builds a clean IBM i JT400 JDBC URL (jdbc:as400://HOST[/LIB];naming=...;prompt=false;errors=full)."""
    custom = str(prof.get("custom_conn_str", "") or "").strip()
    if custom.lower().startswith("jdbc:"):
        return custom
    host = str(prof.get("host", "") or "").strip()
    schema = str(prof.get("default_schema", "") or "").strip()
    naming = "system" if str(prof.get("naming", "sql") or "sql").strip().lower() == "system" else "sql"
    cmt_map = {"none": "none", "chg": "read uncommitted", "cs": "read committed", "all": "repeatable read"}
    iso = cmt_map.get(str(prof.get("commit_mode", "chg") or "chg").strip().lower(), "read uncommitted")
    use_ssl = str(prof.get("use_ssl", "no") or "no").strip().lower() in ("yes", "true", "1")

    base_url = f"jdbc:as400://{host}" + (f"/{schema}" if schema else "")
    props = [
        f"naming={naming}",
        "errors=full",
        "prompt=false",
        "translate binary=true",
        f"transaction isolation={iso}",
    ]
    if schema:
        props.append(f"libraries={schema}")
    if use_ssl:
        props.append("secure=true")
    return base_url + ";" + ";".join(props)


def _rank_ibm_odbc_drivers(raw_drivers, is_64bit=True):
    """Filters and ranks IBM i / IBM ACS / PCOMM ODBC drivers matching the process bitness."""
    if is_64bit:
        preferred = (
            "IBM i Access ODBC Driver 64-bit",
            "IBM i Access ODBC Driver",
            "iSeries Access ODBC Driver",
            "IBM DB2 ODBC DRIVER",
        )
    else:
        preferred = (
            "IBM i Access ODBC Driver",
            "iSeries Access ODBC Driver",
            "Client Access ODBC Driver (32-bit)",
            "IBM DB2 ODBC DRIVER",
        )
    installed = [str(d).strip() for d in (raw_drivers or []) if str(d).strip()]
    inst_set = set(installed)
    found = []
    for p in preferred:
        if p in inst_set and p not in found:
            found.append(p)
    for name in sorted(inst_set):
        low = name.lower()
        if name not in found and any(k in low for k in ("ibm i", "iseries", "client access", "as400", "as/400", "db2")):
            found.append(name)
    return found


def _enum_odbc_drivers_via_dll():
    """Calls Windows odbc32.dll SQLDriversW directly to list EXACT drivers loadable by this process bitness."""
    if os.name != "nt":
        return []
    drivers = []
    henv = ctypes.c_void_p()
    lib = None
    try:
        lib = ctypes.WinDLL("odbc32")
        c_h = ctypes.c_void_p
        c_sm = ctypes.c_short
        c_usm = ctypes.c_ushort
        c_int = ctypes.c_long
        lib.SQLAllocHandle.argtypes = [c_sm, c_h, ctypes.POINTER(c_h)]
        lib.SQLAllocHandle.restype = c_sm
        lib.SQLFreeHandle.argtypes = [c_sm, c_h]
        lib.SQLFreeHandle.restype = c_sm
        lib.SQLSetEnvAttr.argtypes = [c_h, c_int, c_h, c_int]
        lib.SQLSetEnvAttr.restype = c_sm
        lib.SQLDriversW.argtypes = [c_h, c_usm, ctypes.c_wchar_p, c_sm, ctypes.POINTER(c_sm), ctypes.c_wchar_p, c_sm, ctypes.POINTER(c_sm)]
        lib.SQLDriversW.restype = c_sm

        if lib.SQLAllocHandle(_SQL_HANDLE_ENV, _SQL_NULL_HANDLE, ctypes.byref(henv)) not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
            return []
        lib.SQLSetEnvAttr(henv, _SQL_ATTR_ODBC_VERSION, ctypes.c_void_p(_SQL_OV_ODBC3), 0)
        direction = 2  # SQL_FETCH_FIRST
        desc_buf = ctypes.create_unicode_buffer(512)
        desc_len = ctypes.c_short(0)
        attr_buf = ctypes.create_unicode_buffer(1024)
        attr_len = ctypes.c_short(0)
        for _ in range(256):
            rc = lib.SQLDriversW(henv, direction, desc_buf, 512, ctypes.byref(desc_len), attr_buf, 1024, ctypes.byref(attr_len))
            if rc not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
                break
            nm = desc_buf.value.strip()
            if nm:
                drivers.append(nm)
            direction = 1  # SQL_FETCH_NEXT
    except Exception:
        pass
    finally:
        if lib is not None and henv.value:
            try:
                lib.SQLFreeHandle(_SQL_HANDLE_ENV, henv)
            except Exception:
                pass
    return drivers


def _enum_odbc_drivers_via_winreg(arch="current"):
    """Reads ODBCINST.INI strictly for the requested architecture ('current' or 'other') via in-process winreg."""
    if os.name != "nt":
        return []
    is_64 = (_python_bits() == 64)
    want_64 = is_64 if arch == "current" else (not is_64)
    out = []
    try:
        import winreg
        flag = winreg.KEY_READ
        if want_64 and hasattr(winreg, "KEY_WOW64_64KEY"):
            flag |= winreg.KEY_WOW64_64KEY
        elif (not want_64) and hasattr(winreg, "KEY_WOW64_32KEY"):
            flag |= winreg.KEY_WOW64_32KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\ODBC\ODBCINST.INI\ODBC Drivers", 0, flag) as k:
            idx = 0
            while idx < 256:
                try:
                    name, _val, _typ = winreg.EnumValue(k, idx)
                    idx += 1
                    if name:
                        out.append(str(name))
                except OSError:
                    break
    except Exception:
        pass
    return out


def list_installed_ibm_odbc_drivers(arch="current"):
    """Lists installed IBM ACS / PCOMM ODBC drivers strictly matching architecture ('current' or 'other')."""
    if os.name != "nt" and not (_pyodbc is not None and arch == "current"):
        return []
    is_64 = (_python_bits() == 64)
    target_64 = is_64 if arch == "current" else (not is_64)
    raw = []
    if arch == "current":
        if _pyodbc is not None:
            try:
                raw.extend(list(_pyodbc.drivers()))
            except Exception:
                pass
        if os.name == "nt":
            raw.extend(_enum_odbc_drivers_via_dll())
            raw.extend(_enum_odbc_drivers_via_winreg("current"))
    else:
        if os.name == "nt":
            raw.extend(_enum_odbc_drivers_via_winreg("other"))
    return _rank_ibm_odbc_drivers(raw, is_64bit=target_64)


def detect_ibm_odbc_driver():
    """Returns best installed architecture-matching IBM ACS / PCOMM ODBC driver name."""
    drivers = list_installed_ibm_odbc_drivers("current")
    if drivers:
        return drivers[0]
    return "IBM i Access ODBC Driver 64-bit" if _python_bits() == 64 else "IBM i Access ODBC Driver"


def _odbc_quote_pwd(pwd):
    s = str(pwd or "")
    if any(ch in s for ch in (";", "{", "}", " ")):
        return "{" + s.replace("}", "}}") + "}"
    return s


def build_odbc_connection_string(prof, username="", password=""):
    """Builds an IBM i Access / PCOMM ODBC connection string (DSN-less, DSN, or custom). Password is NOT embedded here."""
    custom = str(prof.get("custom_conn_str", "") or "").strip()
    if custom and not custom.lower().startswith("jdbc:"):
        cs = custom
        if username and not re.search(r"(?i)UID=", cs):
            cs = cs.rstrip(";") + f";UID={username};"
        return cs, False

    drv_mode = str(prof.get("driver", "auto") or "auto").strip().lower()
    dsn = str(prof.get("dsn", "") or "").strip()
    host = str(prof.get("host", "") or "").strip()
    odbc_driver = str(prof.get("odbc_driver", "") or "").strip()
    schema = str(prof.get("default_schema", "") or "").strip()
    naming = "1" if str(prof.get("naming", "sql") or "sql").strip().lower() == "system" else "0"
    cmt_map = {"none": "0", "chg": "1", "cs": "2", "all": "3"}
    cmt = cmt_map.get(str(prof.get("commit_mode", "chg") or "chg").strip().lower(), "1")

    parts = []
    auto_detect = False
    if drv_mode == "odbc_dsn" or (dsn and not host):
        parts.append(f"DSN={dsn}")
    else:
        if not odbc_driver or odbc_driver.lower() == "auto":
            parts.append("DRIVER={AUTO_IBM_ODBC}")
            auto_detect = True
        else:
            d_clean = odbc_driver.strip("{}")
            parts.append(f"DRIVER={{{d_clean}}}")
        if host:
            parts.append(f"SYSTEM={host}")
    if schema:
        parts.append(f"DBQ={schema}")
    parts.append(f"NAM={naming}")
    parts.append(f"CMT={cmt}")
    if username:
        parts.append(f"UID={username}")
    return ";".join(parts) + ";", auto_detect


class SqliteSqlSession:
    """Persistent SQLite session supporting explicit multi-card BEGIN / COMMIT / ROLLBACK and Dry-Run."""

    def __init__(self, db_path, timeout=30):
        self.db_path = db_path
        self.timeout = max(1, int(timeout or 30))
        self.conn = None
        self.in_tx = False

    def connect(self):
        if self.conn is not None:
            return
        target = self.db_path
        if target != ":memory:":
            target = resolve_local_path(target, BASE_DIR)
            parent = os.path.dirname(target)
            if parent:
                os.makedirs(parent, exist_ok=True)
        self.conn = sqlite3.connect(target, timeout=self.timeout, isolation_level=None)
        self.conn.row_factory = sqlite3.Row

    def begin(self):
        self.connect()
        if not self.in_tx:
            self.conn.execute("BEGIN")
            self.in_tx = True
        return {"ok": True, "tx_status": "IN_GROUP"}

    def commit(self):
        if self.conn is not None and self.in_tx:
            self.conn.execute("COMMIT")
            self.in_tx = False
        return {"ok": True, "tx_status": "COMMITTED"}

    def rollback(self):
        if self.conn is not None and self.in_tx:
            self.conn.execute("ROLLBACK")
            self.in_tx = False
        return {"ok": True, "tx_status": "ROLLED_BACK"}

    def query(self, sql, params=None, max_rows=5000):
        self.connect()
        cur = self.conn.cursor()
        try:
            cur.execute(sql, tuple(params or ()))
            cols = [d[0] for d in (cur.description or [])]
            rows = []
            truncated = False
            max_r = int(max_rows or 0)
            while True:
                rec = cur.fetchone()
                if rec is None:
                    break
                if max_r > 0 and len(rows) >= max_r:
                    truncated = True
                    break
                row_obj = {}
                for idx, cn in enumerate(cols):
                    v = rec[idx]
                    row_obj[cn] = "" if v is None else str(v)
                rows.append(row_obj)
            return {"ok": True, "columns": cols, "rows": rows, "row_count": len(rows), "truncated": truncated}
        except sqlite3.Error as e:
            return {
                "ok": False,
                "sqlstate": "HY000",
                "sqlcode": str(getattr(e, "sqlite_errorcode", "")),
                "error": str(e),
            }
        finally:
            try:
                cur.close()
            except Exception:
                pass

    def modify(self, statements, use_tx=True, dry_run=False):
        self.connect()
        use_local_tx = (not self.in_tx) and (bool(use_tx) or bool(dry_run))
        cur = self.conn.cursor()
        total_aff = 0
        stmt_idx = 0
        try:
            if use_local_tx:
                self.conn.execute("BEGIN")
            for st in statements:
                stmt_idx += 1
                cur.execute(st["sql"], tuple(st.get("params") or ()))
                if cur.rowcount and cur.rowcount > 0:
                    total_aff += int(cur.rowcount)
            if dry_run:
                if use_local_tx:
                    self.conn.execute("ROLLBACK")
                return {"ok": True, "affected": total_aff, "tx_status": "DRY_RUN_ROLLED_BACK"}
            if use_local_tx:
                self.conn.execute("COMMIT")
            return {"ok": True, "affected": total_aff, "tx_status": "IN_TRANSACTION" if self.in_tx else "COMMITTED"}
        except sqlite3.Error as e:
            if use_local_tx:
                try:
                    self.conn.execute("ROLLBACK")
                except Exception:
                    pass
            return {
                "ok": False,
                "affected": 0,
                "failed_stmt": stmt_idx,
                "sqlstate": "23000" if "constraint" in str(e).lower() or "unique" in str(e).lower() else "HY000",
                "sqlcode": str(getattr(e, "sqlite_errorcode", "")),
                "error": str(e),
                "tx_status": "IN_TRANSACTION" if self.in_tx else "ROLLED_BACK",
            }
        finally:
            try:
                cur.close()
            except Exception:
                pass

    def close(self, rollback_uncommitted=True):
        if self.conn is not None:
            if rollback_uncommitted and self.in_tx:
                try:
                    self.conn.execute("ROLLBACK")
                except Exception:
                    pass
                self.in_tx = False
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None


_AS400_DRIVER_CLASS_ENTRY = "com/ibm/as400/access/AS400JDBCDriver.class"


def _jar_contains_driver_class(jar_file, class_entry=_AS400_DRIVER_CLASS_ENTRY):
    """Returns True if jar_file directly contains the JDBC driver .class entry."""
    if not jar_file or not os.path.isfile(jar_file):
        return False
    try:
        import zipfile as _zf
        with _zf.ZipFile(jar_file, "r") as z:
            return class_entry in z.namelist()
    except Exception:
        return False


def _resolve_jdbc_driver_jars(jar_path, bdir=None, class_entry=_AS400_DRIVER_CLASS_ENTRY):
    """Resolves usable classpath JAR(s) containing AS400JDBCDriver.class.
    Handles:
      1) Standard flat jt400.jar or flat acsbundle.jar (AS400JDBCDriver.class at root)
      2) IBM ACS One-JAR / nested-JAR acsbundle.jar (extracts ONLY the embedded jt400 JAR once into data/jdbc)
      3) Sibling jt400*.jar beside acsbundle.jar or in lib/ / jt400/lib/."""
    if not jar_path or not os.path.isfile(jar_path):
        return []
    jar_abs = os.path.abspath(jar_path)
    out_dir = bdir or resolve_local_path(os.path.join("data", "jdbc"), BASE_DIR)

    # 1) Direct root class inside JAR (fastest, zero extraction)
    if _jar_contains_driver_class(jar_abs, class_entry):
        return [jar_abs]

    # 2) Nested JAR inside IBM ACS acsbundle.jar (e.g., lib/jt400.jar, jt400.jar, jt400_jdk8.jar)
    try:
        import zipfile as _zf
        with _zf.ZipFile(jar_abs, "r") as z:
            nested_jars = [n for n in z.namelist() if n.lower().endswith(".jar")]
            # Prioritize entries with jt400/toolbox/driver in name
            nested_jars.sort(key=lambda n: (
                0 if "jt400" in n.lower() else (1 if ("toolbox" in n.lower() or "driver" in n.lower()) else 2),
                len(n),
            ))
            for entry in nested_jars:
                try:
                    raw_nested = z.read(entry)
                    with _zf.ZipFile(io.BytesIO(raw_nested), "r") as nz:
                        if class_entry in nz.namelist():
                            os.makedirs(out_dir, exist_ok=True)
                            ext_jar = os.path.join(out_dir, "acs_jt400_driver.jar")
                            stamp_p = os.path.join(out_dir, "acs_jt400_driver.stamp")
                            st = os.stat(jar_abs)
                            want_stamp = f"{jar_abs}|{st.st_size}|{int(st.st_mtime)}|{entry}"
                            need_write = not os.path.isfile(ext_jar)
                            if not need_write and os.path.isfile(stamp_p):
                                try:
                                    with open(stamp_p, "r", encoding="utf-8") as sf:
                                        if sf.read().strip() != want_stamp:
                                            need_write = True
                                except Exception:
                                    need_write = True
                            if need_write:
                                with open(ext_jar, "wb") as ef:
                                    ef.write(raw_nested)
                                with open(stamp_p, "w", encoding="utf-8") as sf:
                                    sf.write(want_stamp)
                            return [ext_jar, jar_abs]
                except Exception:
                    continue
    except Exception:
        pass

    # 3) Sibling jt400*.jar near acsbundle.jar or in app folder
    jdir = os.path.dirname(jar_abs)
    parent_dir = os.path.dirname(jdir)
    search_dirs = [jdir, os.path.join(jdir, "lib"), os.path.join(jdir, "jt400", "lib"), parent_dir, os.path.join(parent_dir, "lib"), BASE_DIR, os.path.join(BASE_DIR, "lib")]
    seen_d = set()
    for d in search_dirs:
        if not d or d.lower() in seen_d or not os.path.isdir(d):
            continue
        seen_d.add(d.lower())
        try:
            for fn in sorted(os.listdir(d)):
                if fn.lower().endswith(".jar") and ("jt400" in fn.lower() or "as400" in fn.lower()):
                    cand = os.path.join(d, fn)
                    if cand.lower() != jar_abs.lower() and _jar_contains_driver_class(cand, class_entry):
                        return [cand, jar_abs]
        except Exception:
            continue

    return [jar_abs]


class Jt400JdbcSqlSession:
    """Persistent IBM i DB2 JDBC session via jt400.jar / IBM ACS acsbundle.jar + java.exe.
    Uses plain-text Java source (Java 11+ single-file source launch) or Java 8 Nashorn URLClassLoader bridge;
    zero binary blobs, zero Windows shell."""

    def __init__(self, jdbc_url, jar_path, java_exe, username="", password="", driver_class="com.ibm.as400.access.AS400JDBCDriver", timeout=30, bridge_dir=None):
        self.jdbc_url = jdbc_url
        self.jar_path = jar_path
        self.java_exe = java_exe
        self.username = username or ""
        self.password = password or ""
        self.driver_class = driver_class or "com.ibm.as400.access.AS400JDBCDriver"
        self.timeout = max(1, int(timeout or 30))
        self.bridge_dir = bridge_dir
        self.proc = None
        self.in_tx = False
        self._resolved_jars = []
        self.engine_label = f"IBM ACS / JT400 ({os.path.basename(jar_path) if jar_path else 'JDBC'})"

    def _get_effective_cp(self, bdir):
        cp_sep = ";" if os.name == "nt" else ":"
        if not self._resolved_jars and self.jar_path:
            self._resolved_jars = _resolve_jdbc_driver_jars(self.jar_path, bdir=bdir)
        return cp_sep.join(self._resolved_jars) if self._resolved_jars else (self.jar_path or "")

    def _build_java_launch_cmd(self):
        """Builds Java 8-25 compatible launch command (Java 11+ JEP 330, Java 8 JDK javac, or Java 8 JRE Nashorn)."""
        maj = _detect_java_major_version(self.java_exe)
        bdir = self.bridge_dir or resolve_local_path(os.path.join("data", "jdbc"), BASE_DIR)
        os.makedirs(bdir, exist_ok=True)
        cp_sep = ";" if os.name == "nt" else ":"
        eff_cp = self._get_effective_cp(bdir)

        if maj == 0 or maj >= 11:
            src_path = _ensure_jt400_bridge_source(bdir)
            args = [self.java_exe, "-Xms16m", "-Xmx256m"]
            if eff_cp:
                args.extend(["-cp", eff_cp])
            args.append(src_path)
            return args

        # Java 8-10: prefer javac right beside java.exe if JDK is installed
        jbin = os.path.dirname(os.path.abspath(self.java_exe))
        javac_exe = os.path.join(jbin, "javac.exe" if os.name == "nt" else "javac")
        if os.path.isfile(javac_exe):
            src_path = _ensure_jt400_bridge_source(bdir)
            cls_path = os.path.join(bdir, "RpaJt400Bridge.class")
            stamp_path = os.path.join(bdir, "RpaJt400Bridge.sha")
            want_sha = hashlib.sha256(_JT400_BRIDGE_JAVA_SRC.encode("utf-8")).hexdigest()
            need_compile = not os.path.isfile(cls_path)
            if not need_compile and os.path.isfile(stamp_path):
                try:
                    with open(stamp_path, "r", encoding="utf-8") as sf:
                        if sf.read().strip() != want_sha:
                            need_compile = True
                except Exception:
                    need_compile = True
            if need_compile:
                r_comp = subprocess.run(
                    [javac_exe, "-encoding", "UTF-8", "-d", bdir, src_path],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    creationflags=CREATE_NO_WINDOW,
                )
                if r_comp.returncode == 0 and os.path.isfile(cls_path):
                    with open(stamp_path, "w", encoding="utf-8") as sf:
                        sf.write(want_sha)
            if os.path.isfile(cls_path):
                cp = bdir + (cp_sep + eff_cp if eff_cp else "")
                return [self.java_exe, "-Xms16m", "-Xmx256m", "-cp", cp, "RpaJt400Bridge"]

        # Java 8-10 JRE-only (no javac): plain-text Nashorn script with URLClassLoader + Driver.connect()
        js_path = _ensure_jt400_nashorn_script(bdir)
        args = [self.java_exe, "-Xms16m", "-Xmx256m"]
        if eff_cp:
            args.extend(["-cp", eff_cp])
        args.extend(["jdk.nashorn.tools.Shell", js_path])
        return args

    def _ensure_proc(self):
        if self.proc is not None and self.proc.poll() is None:
            return
        bdir = self.bridge_dir or resolve_local_path(os.path.join("data", "jdbc"), BASE_DIR)
        args = self._build_java_launch_cmd()
        eff_cp = self._get_effective_cp(bdir)
        env = os.environ.copy()
        env["_RPA_SQL_PWD"] = self.password
        if eff_cp:
            env["_RPA_SQL_JAR"] = eff_cp
        self.proc = subprocess.Popen(
            args,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            creationflags=CREATE_NO_WINDOW,
        )

    def _rpc_line(self, line):
        self._ensure_proc()
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()
        resp_line = self.proc.stdout.readline()
        if not resp_line:
            err_txt = ""
            try:
                err_txt = self.proc.stderr.read().strip()
            except Exception:
                pass
            raise RuntimeError(f"JT400 JDBC Worker berhenti tak terduga: {err_txt or 'EOF'}")
        return json.loads(resp_line)

    def connect(self):
        if self.proc is not None and self.proc.poll() is None:
            return
        bdir = self.bridge_dir or resolve_local_path(os.path.join("data", "jdbc"), BASE_DIR)
        eff_cp = self._get_effective_cp(bdir)
        line = "\t".join([
            "CONNECT",
            f"URL={_b64_utf8(self.jdbc_url)}",
            f"USER={_b64_utf8(self.username)}",
            f"DRIVER={_b64_utf8(self.driver_class)}",
            f"JAR={_b64_utf8(eff_cp)}",
            f"TIMEOUT={self.timeout}",
        ])
        res = self._rpc_line(line)
        if not res.get("ok"):
            self.close(rollback_uncommitted=False)
            st = res.get("sqlstate") or ""
            cd = res.get("sqlcode") or ""
            msg = res.get("error") or "Gagal terhubung ke IBM i DB2 via JT400 JDBC."
            raise RuntimeError(f"[{st}/{cd}] {msg}" if st else msg)

    def begin(self):
        self.connect()
        res = self._rpc_line("BEGIN")
        if res.get("ok"):
            self.in_tx = True
        return res

    def commit(self):
        if self.proc is None or self.proc.poll() is not None:
            self.in_tx = False
            return {"ok": True, "tx_status": "COMMITTED"}
        res = self._rpc_line("COMMIT")
        if res.get("ok"):
            self.in_tx = False
        return res

    def rollback(self):
        if self.proc is None or self.proc.poll() is not None:
            self.in_tx = False
            return {"ok": True, "tx_status": "ROLLED_BACK"}
        res = self._rpc_line("ROLLBACK")
        self.in_tx = False
        return res

    def query(self, sql, params=None, max_rows=5000):
        self.connect()
        p_list = list(params or [])
        parts = [
            "QUERY",
            f"SQL={_b64_utf8(sql)}",
            f"MAX={int(max_rows or 0)}",
            f"TIMEOUT={self.timeout}",
            f"PCOUNT={len(p_list)}",
        ]
        for idx, pv in enumerate(p_list):
            parts.append(f"P{idx}={_b64_utf8(pv)}")
        return self._rpc_line("\t".join(parts))

    def modify(self, statements, use_tx=True, dry_run=False):
        self.connect()
        parts = [
            "MODIFY",
            f"USE_TX={1 if use_tx else 0}",
            f"DRY_RUN={1 if dry_run else 0}",
            f"TIMEOUT={self.timeout}",
            f"SCOUNT={len(statements)}",
        ]
        for s_idx, st in enumerate(statements):
            parts.append(f"S{s_idx}={_b64_utf8(st.get('sql', ''))}")
            p_list = list(st.get("params") or [])
            parts.append(f"S{s_idx}_PC={len(p_list)}")
            for p_idx, pv in enumerate(p_list):
                parts.append(f"S{s_idx}_P{p_idx}={_b64_utf8(pv)}")
        return self._rpc_line("\t".join(parts))

    def close(self, rollback_uncommitted=True):
        if self.proc is not None:
            try:
                if self.proc.poll() is None:
                    self._rpc_line(f"CLOSE\tRB={1 if rollback_uncommitted else 0}")
                    self.proc.wait(timeout=3)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            for pipe in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except Exception:
                        pass
            self.proc = None
            self.in_tx = False


# --- Native In-Process Windows ODBC 3.x constants (0 subprocess, 0 temp files!) ---
_SQL_HANDLE_ENV = 1
_SQL_HANDLE_DBC = 2
_SQL_HANDLE_STMT = 3
_SQL_NULL_HANDLE = 0
_SQL_SUCCESS = 0
_SQL_SUCCESS_WITH_INFO = 1
_SQL_NO_DATA = 100
_SQL_ATTR_ODBC_VERSION = 200
_SQL_OV_ODBC3 = 3
_SQL_ATTR_AUTOCOMMIT = 102
_SQL_AUTOCOMMIT_OFF = 0
_SQL_AUTOCOMMIT_ON = 1
_SQL_ATTR_LOGIN_TIMEOUT = 103
_SQL_ATTR_QUERY_TIMEOUT = 0
_SQL_DRIVER_NOPROMPT = 0
_SQL_COMMIT = 0
_SQL_ROLLBACK = 1
_SQL_PARAM_INPUT = 1
_SQL_C_WCHAR = -8
_SQL_WVARCHAR = -9
_SQL_NTS = -3
_SQL_NULL_DATA = -1


class NativeOdbcSqlSession:
    """100% In-Process Windows ODBC session via ctypes.WinDLL('odbc32').
    Dynamically supports BOTH PCOMM (Client Access / iSeries Access) AND IBM ACS ODBC drivers.
    Spawns ZERO child processes and writes ZERO files to disk."""

    def __init__(self, conn_str, auto_detect_driver=False, password="", timeout=30):
        self.conn_str = conn_str
        self.auto_detect_driver = auto_detect_driver
        self.password = password or ""
        self.timeout = max(1, int(timeout or 30))
        self._odbc = None
        self._henv = None
        self._hdbc = None
        self.in_tx = False

    def _load_odbc(self):
        if self._odbc is not None:
            return self._odbc
        if os.name != "nt":
            raise RuntimeError("Native ODBC (odbc32.dll) hanya tersedia di Windows. Gunakan JT400 (jt400.jar / acsbundle.jar) atau SQLite.")
        lib = ctypes.WinDLL("odbc32")
        c_h = ctypes.c_void_p
        c_sm = ctypes.c_short
        c_usm = ctypes.c_ushort
        c_int = ctypes.c_long
        c_len = ctypes.c_ssize_t

        lib.SQLAllocHandle.argtypes = [c_sm, c_h, ctypes.POINTER(c_h)]
        lib.SQLAllocHandle.restype = c_sm
        lib.SQLFreeHandle.argtypes = [c_sm, c_h]
        lib.SQLFreeHandle.restype = c_sm
        lib.SQLSetEnvAttr.argtypes = [c_h, c_int, c_h, c_int]
        lib.SQLSetEnvAttr.restype = c_sm
        lib.SQLSetConnectAttrW.argtypes = [c_h, c_int, c_h, c_int]
        lib.SQLSetConnectAttrW.restype = c_sm
        lib.SQLSetStmtAttrW.argtypes = [c_h, c_int, c_h, c_int]
        lib.SQLSetStmtAttrW.restype = c_sm
        lib.SQLDriverConnectW.argtypes = [c_h, c_h, ctypes.c_wchar_p, c_sm, ctypes.c_wchar_p, c_sm, ctypes.POINTER(c_sm), c_usm]
        lib.SQLDriverConnectW.restype = c_sm
        lib.SQLDisconnect.argtypes = [c_h]
        lib.SQLDisconnect.restype = c_sm
        lib.SQLEndTran.argtypes = [c_sm, c_h, c_sm]
        lib.SQLEndTran.restype = c_sm
        lib.SQLPrepareW.argtypes = [c_h, ctypes.c_wchar_p, c_int]
        lib.SQLPrepareW.restype = c_sm
        lib.SQLBindParameter.argtypes = [c_h, c_usm, c_sm, c_sm, c_sm, ctypes.c_size_t, c_sm, ctypes.c_void_p, c_len, ctypes.POINTER(c_len)]
        lib.SQLBindParameter.restype = c_sm
        lib.SQLExecute.argtypes = [c_h]
        lib.SQLExecute.restype = c_sm
        lib.SQLNumResultCols.argtypes = [c_h, ctypes.POINTER(c_sm)]
        lib.SQLNumResultCols.restype = c_sm
        lib.SQLDescribeColW.argtypes = [c_h, c_usm, ctypes.c_wchar_p, c_sm, ctypes.POINTER(c_sm), ctypes.POINTER(c_sm), ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(c_sm), ctypes.POINTER(c_sm)]
        lib.SQLDescribeColW.restype = c_sm
        lib.SQLFetch.argtypes = [c_h]
        lib.SQLFetch.restype = c_sm
        lib.SQLGetData.argtypes = [c_h, c_usm, c_sm, ctypes.c_void_p, c_len, ctypes.POINTER(c_len)]
        lib.SQLGetData.restype = c_sm
        lib.SQLRowCount.argtypes = [c_h, ctypes.POINTER(c_len)]
        lib.SQLRowCount.restype = c_sm
        lib.SQLGetDiagRecW.argtypes = [c_sm, c_h, c_sm, ctypes.c_wchar_p, ctypes.POINTER(c_int), ctypes.c_wchar_p, c_sm, ctypes.POINTER(c_sm)]
        lib.SQLGetDiagRecW.restype = c_sm
        self._odbc = lib
        return lib

    def _get_diag(self, handle_type, handle):
        if self._odbc is None or not handle:
            return "", "", "ODBC error"
        state_buf = ctypes.create_unicode_buffer(16)
        native_err = ctypes.c_long(0)
        msg_buf = ctypes.create_unicode_buffer(2048)
        msg_len = ctypes.c_short(0)
        rc = self._odbc.SQLGetDiagRecW(handle_type, handle, 1, state_buf, ctypes.byref(native_err), msg_buf, 2048, ctypes.byref(msg_len))
        if rc in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
            return state_buf.value.strip(), str(native_err.value), msg_buf.value.strip()
        return "", "", "ODBC operation failed"

    def _check_ok(self, rc, handle_type, handle, ctx=""):
        if rc in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
            return
        st, cd, msg = self._get_diag(handle_type, handle)
        detail = f"[{st}/{cd}] {msg}" if st else (msg or f"ODBC error rc={rc}")
        raise RuntimeError(f"{ctx}: {detail}" if ctx else detail)

    def connect(self):
        if self._hdbc is not None:
            return
        lib = self._load_odbc()
        base_cs = self.conn_str
        if self.password and not re.search(r"(?i)PWD=", base_cs):
            base_cs = base_cs.rstrip(";") + ";PWD=" + _odbc_quote_pwd(self.password) + ";"

        if self.auto_detect_driver and "{AUTO_IBM_ODBC}" in base_cs:
            drv_candidates = list_installed_ibm_odbc_drivers("current")
            if not drv_candidates:
                drv_candidates = [detect_ibm_odbc_driver()]
            cs_candidates = [(d, base_cs.replace("{AUTO_IBM_ODBC}", "{" + d + "}")) for d in drv_candidates]
        else:
            cs_candidates = [("", base_cs)]
            m_drv = re.search(r"(?i)DRIVER=\{([^}]+)\}", base_cs)
            if m_drv:
                orig_d = m_drv.group(1).strip()
                for alt_d in list_installed_ibm_odbc_drivers("current"):
                    if alt_d.lower() != orig_d.lower():
                        cs_candidates.append((alt_d, re.sub(r"(?i)DRIVER=\{[^}]+\}", "DRIVER={" + alt_d + "}", base_cs, count=1)))

        last_err = None
        for drv_label, cs in cs_candidates:
            henv = ctypes.c_void_p()
            rc = lib.SQLAllocHandle(_SQL_HANDLE_ENV, _SQL_NULL_HANDLE, ctypes.byref(henv))
            if rc not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
                raise RuntimeError(f"SQLAllocHandle(ENV) gagal (rc={rc}).")
            self._henv = henv
            try:
                self._check_ok(lib.SQLSetEnvAttr(henv, _SQL_ATTR_ODBC_VERSION, ctypes.c_void_p(_SQL_OV_ODBC3), 0), _SQL_HANDLE_ENV, henv)
                hdbc = ctypes.c_void_p()
                self._check_ok(lib.SQLAllocHandle(_SQL_HANDLE_DBC, henv, ctypes.byref(hdbc)), _SQL_HANDLE_ENV, henv)
                self._hdbc = hdbc
                lib.SQLSetConnectAttrW(hdbc, _SQL_ATTR_LOGIN_TIMEOUT, ctypes.c_void_p(self.timeout), 0)

                out_buf = ctypes.create_unicode_buffer(2048)
                out_len = ctypes.c_short(0)
                rc_conn = lib.SQLDriverConnectW(hdbc, None, cs, _SQL_NTS, out_buf, 2048, ctypes.byref(out_len), _SQL_DRIVER_NOPROMPT)
                self._check_ok(rc_conn, _SQL_HANDLE_DBC, hdbc, "Koneksi ODBC DB2 gagal")
                self.in_tx = False
                self.engine_label = f"Native ODBC DLL ({drv_label or 'ODBC'})"
                return
            except Exception as exc:
                self.close(rollback_uncommitted=False)
                last_err = exc
                low_e = str(exc).lower()
                if any(tok in low_e for tok in ("im002", "im003", "im014", "data source name not found", "specified driver could not be loaded")):
                    continue
                raise
        if last_err is not None:
            raise last_err

    def begin(self):
        self.connect()
        if not self.in_tx:
            rc = self._odbc.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_OFF), 0)
            self._check_ok(rc, _SQL_HANDLE_DBC, self._hdbc, "Gagal memulai Group ODBC")
            self.in_tx = True
        return {"ok": True, "tx_status": "IN_GROUP"}

    def commit(self):
        if self._hdbc is not None and self.in_tx:
            rc = self._odbc.SQLEndTran(_SQL_HANDLE_DBC, self._hdbc, _SQL_COMMIT)
            self._check_ok(rc, _SQL_HANDLE_DBC, self._hdbc, "Gagal COMMIT Group ODBC")
            self._odbc.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_ON), 0)
            self.in_tx = False
        return {"ok": True, "tx_status": "COMMITTED"}

    def rollback(self):
        if self._hdbc is not None and self.in_tx:
            self._odbc.SQLEndTran(_SQL_HANDLE_DBC, self._hdbc, _SQL_ROLLBACK)
            self._odbc.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_ON), 0)
            self.in_tx = False
        return {"ok": True, "tx_status": "ROLLED_BACK"}

    def _prepare_and_exec(self, hstmt, sql, params):
        lib = self._odbc
        lib.SQLSetStmtAttrW(hstmt, _SQL_ATTR_QUERY_TIMEOUT, ctypes.c_void_p(self.timeout), 0)
        rc = lib.SQLPrepareW(hstmt, sql, _SQL_NTS)
        if rc not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
            return rc
        keep_alive = []
        for idx, pv in enumerate(params or (), start=1):
            s_val = "" if pv is None else str(pv)
            buf = ctypes.create_unicode_buffer(s_val)
            ind = ctypes.c_ssize_t(_SQL_NTS)
            keep_alive.append((buf, ind))
            col_sz = max(1, len(s_val))
            rc_b = lib.SQLBindParameter(
                hstmt, idx, _SQL_PARAM_INPUT, _SQL_C_WCHAR, _SQL_WVARCHAR,
                col_sz, 0, ctypes.cast(buf, ctypes.c_void_p), ctypes.sizeof(buf), ctypes.byref(ind),
            )
            if rc_b not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
                return rc_b
        return lib.SQLExecute(hstmt)

    def _read_cell_str(self, hstmt, col_idx):
        lib = self._odbc
        chunks = []
        buf = ctypes.create_unicode_buffer(1024)
        ind = ctypes.c_ssize_t(0)
        while True:
            rc = lib.SQLGetData(hstmt, col_idx, _SQL_C_WCHAR, ctypes.cast(buf, ctypes.c_void_p), ctypes.sizeof(buf), ctypes.byref(ind))
            if rc == _SQL_NO_DATA:
                break
            if rc not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
                break
            if ind.value == _SQL_NULL_DATA:
                return ""
            chunks.append(buf.value)
            if rc == _SQL_SUCCESS:
                break
        return "".join(chunks).rstrip(" ")

    def query(self, sql, params=None, max_rows=5000):
        self.connect()
        lib = self._odbc
        hstmt = ctypes.c_void_p()
        rc = lib.SQLAllocHandle(_SQL_HANDLE_STMT, self._hdbc, ctypes.byref(hstmt))
        if rc not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
            st, cd, msg = self._get_diag(_SQL_HANDLE_DBC, self._hdbc)
            return {"ok": False, "sqlstate": st, "sqlcode": cd, "error": msg}
        try:
            rc_ex = self._prepare_and_exec(hstmt, sql, params)
            if rc_ex not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
                st, cd, msg = self._get_diag(_SQL_HANDLE_STMT, hstmt)
                return {"ok": False, "sqlstate": st, "sqlcode": cd, "error": msg}

            n_cols = ctypes.c_short(0)
            lib.SQLNumResultCols(hstmt, ctypes.byref(n_cols))
            cols = []
            for ci in range(1, int(n_cols.value) + 1):
                nbuf = ctypes.create_unicode_buffer(256)
                nlen = ctypes.c_short(0)
                dt = ctypes.c_short(0)
                csz = ctypes.c_size_t(0)
                dd = ctypes.c_short(0)
                nul = ctypes.c_short(0)
                lib.SQLDescribeColW(hstmt, ci, nbuf, 256, ctypes.byref(nlen), ctypes.byref(dt), ctypes.byref(csz), ctypes.byref(dd), ctypes.byref(nul))
                cn = nbuf.value.strip() or f"COL_{ci}"
                cols.append(cn)

            rows = []
            truncated = False
            max_r = int(max_rows or 0)
            while True:
                rc_f = lib.SQLFetch(hstmt)
                if rc_f == _SQL_NO_DATA:
                    break
                if rc_f not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO):
                    st, cd, msg = self._get_diag(_SQL_HANDLE_STMT, hstmt)
                    return {"ok": False, "sqlstate": st, "sqlcode": cd, "error": msg}
                if max_r > 0 and len(rows) >= max_r:
                    truncated = True
                    break
                row_obj = {}
                for ci, cn in enumerate(cols, start=1):
                    row_obj[cn] = self._read_cell_str(hstmt, ci)
                rows.append(row_obj)
            return {"ok": True, "columns": cols, "rows": rows, "row_count": len(rows), "truncated": truncated}
        finally:
            lib.SQLFreeHandle(_SQL_HANDLE_STMT, hstmt)

    def modify(self, statements, use_tx=True, dry_run=False):
        self.connect()
        lib = self._odbc
        use_local_tx = (not self.in_tx) and (bool(use_tx) or bool(dry_run))
        if use_local_tx:
            lib.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_OFF), 0)
        total_aff = 0
        stmt_idx = 0
        try:
            for st_obj in statements:
                stmt_idx += 1
                hstmt = ctypes.c_void_p()
                self._check_ok(lib.SQLAllocHandle(_SQL_HANDLE_STMT, self._hdbc, ctypes.byref(hstmt)), _SQL_HANDLE_DBC, self._hdbc)
                try:
                    rc_ex = self._prepare_and_exec(hstmt, st_obj.get("sql", ""), st_obj.get("params") or ())
                    if rc_ex not in (_SQL_SUCCESS, _SQL_SUCCESS_WITH_INFO, _SQL_NO_DATA):
                        st, cd, msg = self._get_diag(_SQL_HANDLE_STMT, hstmt)
                        if use_local_tx:
                            lib.SQLEndTran(_SQL_HANDLE_DBC, self._hdbc, _SQL_ROLLBACK)
                            lib.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_ON), 0)
                        return {
                            "ok": False, "affected": 0, "failed_stmt": stmt_idx,
                            "sqlstate": st, "sqlcode": cd, "error": msg,
                            "tx_status": "IN_GROUP" if self.in_tx else "ROLLED_BACK",
                        }
                    rcnt = ctypes.c_ssize_t(0)
                    lib.SQLRowCount(hstmt, ctypes.byref(rcnt))
                    if rcnt.value > 0:
                        total_aff += int(rcnt.value)
                finally:
                    lib.SQLFreeHandle(_SQL_HANDLE_STMT, hstmt)
            if dry_run:
                if use_local_tx:
                    lib.SQLEndTran(_SQL_HANDLE_DBC, self._hdbc, _SQL_ROLLBACK)
                    lib.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_ON), 0)
                return {"ok": True, "affected": total_aff, "tx_status": "DRY_RUN_ROLLED_BACK"}
            if use_local_tx:
                lib.SQLEndTran(_SQL_HANDLE_DBC, self._hdbc, _SQL_COMMIT)
                lib.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_ON), 0)
            return {"ok": True, "affected": total_aff, "tx_status": "IN_GROUP" if self.in_tx else "COMMITTED"}
        except Exception as e:
            if use_local_tx:
                try:
                    lib.SQLEndTran(_SQL_HANDLE_DBC, self._hdbc, _SQL_ROLLBACK)
                    lib.SQLSetConnectAttrW(self._hdbc, _SQL_ATTR_AUTOCOMMIT, ctypes.c_void_p(_SQL_AUTOCOMMIT_ON), 0)
                except Exception:
                    pass
            return {"ok": False, "affected": 0, "failed_stmt": stmt_idx, "sqlstate": "HY000", "sqlcode": "", "error": str(e), "tx_status": "IN_GROUP" if self.in_tx else "ROLLED_BACK"}

    def close(self, rollback_uncommitted=True):
        if self._hdbc is not None:
            if rollback_uncommitted and self.in_tx:
                try:
                    self._odbc.SQLEndTran(_SQL_HANDLE_DBC, self._hdbc, _SQL_ROLLBACK)
                except Exception:
                    pass
                self.in_tx = False
            try:
                self._odbc.SQLDisconnect(self._hdbc)
            except Exception:
                pass
            try:
                self._odbc.SQLFreeHandle(_SQL_HANDLE_DBC, self._hdbc)
            except Exception:
                pass
            self._hdbc = None
        if self._henv is not None:
            try:
                self._odbc.SQLFreeHandle(_SQL_HANDLE_ENV, self._henv)
            except Exception:
                pass
            self._henv = None


class PyodbcSqlSession:
    """Optional in-process pyodbc session (used automatically if pyodbc is installed in Python Embedded)."""

    def __init__(self, conn_str, auto_detect_driver=False, password="", timeout=30):
        self.conn_str = conn_str
        self.auto_detect_driver = auto_detect_driver
        self.password = password or ""
        self.timeout = max(1, int(timeout or 30))
        self.conn = None
        self.in_tx = False
        self.engine_label = "pyodbc"

    def connect(self):
        if self.conn is not None:
            return
        if _pyodbc is None:
            raise RuntimeError("Modul pyodbc belum terpasang di runtime Python ini.")
        base_cs = self.conn_str
        if self.password and not re.search(r"(?i)PWD=", base_cs):
            base_cs = base_cs.rstrip(";") + ";PWD=" + _odbc_quote_pwd(self.password) + ";"

        if self.auto_detect_driver and "{AUTO_IBM_ODBC}" in base_cs:
            drv_candidates = list_installed_ibm_odbc_drivers("current")
            if not drv_candidates:
                drv_candidates = [detect_ibm_odbc_driver()]
            cs_candidates = [(d, base_cs.replace("{AUTO_IBM_ODBC}", "{" + d + "}")) for d in drv_candidates]
        else:
            cs_candidates = [("", base_cs)]
            m_drv = re.search(r"(?i)DRIVER=\{([^}]+)\}", base_cs)
            if m_drv:
                orig_d = m_drv.group(1).strip()
                for alt_d in list_installed_ibm_odbc_drivers("current"):
                    if alt_d.lower() != orig_d.lower():
                        cs_candidates.append((alt_d, re.sub(r"(?i)DRIVER=\{[^}]+\}", "DRIVER={" + alt_d + "}", base_cs, count=1)))

        last_err = None
        for drv_label, cs in cs_candidates:
            try:
                self.conn = _pyodbc.connect(cs, autocommit=True, timeout=self.timeout)
                try:
                    self.conn.timeout = self.timeout
                except Exception:
                    pass
                self.in_tx = False
                self.engine_label = f"pyodbc ({drv_label or 'ODBC'})"
                return
            except Exception as exc:
                last_err = exc
                low_e = str(exc).lower()
                if any(tok in low_e for tok in ("im002", "im003", "im014", "data source name not found", "specified driver could not be loaded")):
                    continue
                raise RuntimeError(f"Koneksi pyodbc DB2 gagal: {exc}")
        if last_err is not None:
            raise RuntimeError(f"Koneksi pyodbc DB2 gagal: {last_err}")

    def begin(self):
        self.connect()
        if not self.in_tx:
            self.conn.autocommit = False
            self.in_tx = True
        return {"ok": True, "tx_status": "IN_GROUP"}

    def commit(self):
        if self.conn is not None and self.in_tx:
            self.conn.commit()
            self.conn.autocommit = True
            self.in_tx = False
        return {"ok": True, "tx_status": "COMMITTED"}

    def rollback(self):
        if self.conn is not None and self.in_tx:
            self.conn.rollback()
            self.conn.autocommit = True
            self.in_tx = False
        return {"ok": True, "tx_status": "ROLLED_BACK"}

    def query(self, sql, params=None, max_rows=5000):
        self.connect()
        cur = self.conn.cursor()
        try:
            cur.execute(sql, tuple(params or ()))
            desc = cur.description or []
            cols = []
            used = set()
            for idx, d in enumerate(desc, start=1):
                nm = str(d[0] or "").strip() or f"COL_{idx}"
                cn = nm
                suf = 2
                while cn in used:
                    cn = f"{nm}_{suf}"
                    suf += 1
                used.add(cn)
                cols.append(cn)
            rows = []
            truncated = False
            max_r = int(max_rows or 0)
            while True:
                rec = cur.fetchone()
                if rec is None:
                    break
                if max_r > 0 and len(rows) >= max_r:
                    truncated = True
                    break
                row_obj = {}
                for idx, cn in enumerate(cols):
                    v = rec[idx]
                    row_obj[cn] = "" if v is None else str(v).rstrip(" ")
                rows.append(row_obj)
            return {"ok": True, "columns": cols, "rows": rows, "row_count": len(rows), "truncated": truncated}
        except Exception as e:
            st, cd = _extract_sql_error_codes(str(e))
            return {"ok": False, "sqlstate": st or "HY000", "sqlcode": cd, "error": str(e)}
        finally:
            try:
                cur.close()
            except Exception:
                pass

    def modify(self, statements, use_tx=True, dry_run=False):
        self.connect()
        use_local_tx = (not self.in_tx) and (bool(use_tx) or bool(dry_run))
        cur = self.conn.cursor()
        total_aff = 0
        stmt_idx = 0
        try:
            if use_local_tx:
                self.conn.autocommit = False
            for st in statements:
                stmt_idx += 1
                cur.execute(st["sql"], tuple(st.get("params") or ()))
                if cur.rowcount and cur.rowcount > 0:
                    total_aff += int(cur.rowcount)
            if dry_run:
                if use_local_tx:
                    self.conn.rollback()
                    self.conn.autocommit = True
                return {"ok": True, "affected": total_aff, "tx_status": "DRY_RUN_ROLLED_BACK"}
            if use_local_tx:
                self.conn.commit()
                self.conn.autocommit = True
            return {"ok": True, "affected": total_aff, "tx_status": "IN_GROUP" if self.in_tx else "COMMITTED"}
        except Exception as e:
            if use_local_tx:
                try:
                    self.conn.rollback()
                    self.conn.autocommit = True
                except Exception:
                    pass
            st_code, cd = _extract_sql_error_codes(str(e))
            return {
                "ok": False,
                "affected": 0,
                "failed_stmt": stmt_idx,
                "sqlstate": st_code or "HY000",
                "sqlcode": cd,
                "error": str(e),
                "tx_status": "IN_GROUP" if self.in_tx else "ROLLED_BACK",
            }
        finally:
            try:
                cur.close()
            except Exception:
                pass

    def close(self, rollback_uncommitted=True):
        if self.conn is not None:
            if rollback_uncommitted and self.in_tx:
                try:
                    self.conn.rollback()
                except Exception:
                    pass
                self.in_tx = False
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None


class AutoFallbackSqlSession:
    """Automatically connects using the first working DB2 engine (pyodbc / Native ODBC DLL -> IBM ACS JT400 JAR)."""

    def __init__(self, candidates):
        self._candidates = list(candidates or [])
        self._active = None

    @property
    def in_tx(self):
        return bool(self._active.in_tx) if self._active is not None else False

    @property
    def engine_label(self):
        return getattr(self._active, "engine_label", "Auto") if self._active is not None else "Auto"

    def connect(self):
        if self._active is not None:
            return
        last_err = None
        for idx, cand in enumerate(self._candidates):
            try:
                cand.connect()
                self._active = cand
                return
            except Exception as exc:
                try:
                    cand.close(rollback_uncommitted=False)
                except Exception:
                    pass
                last_err = exc
                low_e = str(exc).lower()
                is_driver_err = any(
                    tok in low_e
                    for tok in ("im002", "im003", "im014", "data source name not found", "specified driver could not be loaded", "architecture mismatch", "tidak ditemukan")
                )
                if is_driver_err and (idx + 1) < len(self._candidates):
                    continue
                raise
        if last_err is not None:
            raise last_err

    def begin(self):
        self.connect()
        return self._active.begin()

    def commit(self):
        if self._active is None:
            return {"ok": True, "tx_status": "COMMITTED"}
        return self._active.commit()

    def rollback(self):
        if self._active is None:
            return {"ok": True, "tx_status": "ROLLED_BACK"}
        return self._active.rollback()

    def query(self, sql, params=None, max_rows=5000):
        self.connect()
        return self._active.query(sql, params=params, max_rows=max_rows)

    def modify(self, statements, use_tx=True, dry_run=False):
        self.connect()
        return self._active.modify(statements, use_tx=use_tx, dry_run=dry_run)

    def close(self, rollback_uncommitted=True):
        if self._active is not None:
            self._active.close(rollback_uncommitted=rollback_uncommitted)
            self._active = None


OdbcSqlSession = NativeOdbcSqlSession


def detect_sql_environment(prof=None):
    """Inspects installed PCOMM / IBM ACS DB2 drivers (matching-arch ODBC, pyodbc, acsbundle.jar/jt400.jar, Java)."""
    p = prof or {}
    bits = _python_bits()
    has_pyodbc = (_pyodbc is not None)
    odbc_cur = list_installed_ibm_odbc_drivers("current")
    odbc_other = list_installed_ibm_odbc_drivers("other")
    jar_hint = str(p.get("jt400_jar", "") or p.get("acs_jar", "") or "").strip()
    java_hint = str(p.get("java_exe", "") or "").strip()
    jar_path = find_jt400_jar(jar_hint)
    java_exe = find_java_exe(java_hint, jar_path=jar_path)
    java_major = _detect_java_major_version(java_exe) if java_exe else 0

    preferred_engine = "none"
    preferred_label = ""
    if odbc_cur:
        preferred_engine = "pyodbc" if has_pyodbc else "odbc_native"
        preferred_label = f"{odbc_cur[0]} ({'pyodbc' if has_pyodbc else 'Native ODBC DLL'})"
    elif jar_path and java_exe:
        preferred_engine = "jt400"
        preferred_label = f"IBM ACS / JT400 ({os.path.basename(jar_path)} + Java {java_major or ''})".strip()

    ready = preferred_engine != "none"
    if ready:
        summary = f"Otomatis terdeteksi: {preferred_label}"
    elif odbc_other and not odbc_cur:
        summary = (
            f"Terdeteksi driver ODBC {32 if bits == 64 else 64}-bit ({odbc_other[0]}), "
            f"tetapi RPA berjalan di Python {bits}-bit & acsbundle.jar/jt400.jar belum ditemukan. "
            f"Solusi cepat: salin acsbundle.jar (IBM ACS) atau jt400.jar ke folder RPA Studio, "
            f"atau pasang IBM i Access ODBC Driver {bits}-bit."
        )
    elif jar_path and not java_exe:
        summary = (
            f"Ditemukan {os.path.basename(jar_path)} di '{jar_path}', namun java.exe belum ditemukan "
            f"di PATH / JAVA_HOME / Registry."
        )
    else:
        summary = (
            f"Belum ditemukan driver DB2 {bits}-bit (PCOMM/IBM ACS ODBC) maupun acsbundle.jar / jt400.jar. "
            f"Salin acsbundle.jar (dari folder IBM ACS) atau jt400.jar ke folder RPA Studio agar langsung terdeteksi otomatis."
        )

    return {
        "python_bits": bits,
        "has_pyodbc": has_pyodbc,
        "odbc_drivers": odbc_cur,
        "odbc_other_arch": odbc_other,
        "jt400_jar": jar_path,
        "java_exe": java_exe,
        "java_major": java_major,
        "preferred_engine": preferred_engine,
        "preferred_label": preferred_label,
        "ready": ready,
        "summary": summary,
    }


class SqlSessionManager:
    """Manages persistent SQL sessions across multiple steps / [LOOP] iterations for All-or-Nothing Commit/Rollback.
    Supports BOTH named SQL Groups (`sql_group="GROUP_1"`) AND legacy unnamed Begin/Commit/Rollback sessions."""

    def __init__(self):
        self._sessions = {}
        self._group_meta = {}
        self._aborted_groups = set()

    def _norm_group(self, group_name=""):
        return str(group_name or "").strip().upper()

    def _key(self, prof, group_name=""):
        al = _norm_alias(prof.get("alias", ""))
        base = f"ALIAS:{al}" if al else f"INLINE:{prof.get('driver')}:{prof.get('host')}:{prof.get('dsn')}:{prof.get('db_path')}"
        g = self._norm_group(group_name)
        return f"GRP:{g}|{base}" if g else base

    def get_active(self, prof, group_name=""):
        return self._sessions.get(self._key(prof, group_name))

    def is_group_aborted(self, prof, group_name=""):
        g = self._norm_group(group_name)
        if not g:
            return False
        return self._key(prof, g) in self._aborted_groups

    def mark_group_aborted(self, prof, group_name=""):
        g = self._norm_group(group_name)
        if g:
            self._aborted_groups.add(self._key(prof, g))

    def clear_group_aborted(self, prof, group_name=""):
        g = self._norm_group(group_name)
        if g:
            self._aborted_groups.discard(self._key(prof, g))

    def open_session(self, prof, username="", password="", group_name="", auto_managed=False):
        k = self._key(prof, group_name)
        sess = self._sessions.get(k)
        if sess is not None:
            return sess
        sess = _create_sql_session(prof, username=username, password=password)
        sess.connect()
        self._sessions[k] = sess
        self._group_meta[k] = {"group": self._norm_group(group_name), "auto_managed": bool(auto_managed)}
        return sess

    def close_session(self, prof, rollback_uncommitted=True, group_name=""):
        k = self._key(prof, group_name)
        self._group_meta.pop(k, None)
        sess = self._sessions.pop(k, None)
        if sess is not None:
            sess.close(rollback_uncommitted=rollback_uncommitted)

    def finalize_auto_groups(self, commit_unfailed=True):
        """Finalizes open auto-managed named SQL groups at end of a block/row iteration and resets aborted flags."""
        committed = []
        rolled = []
        for k in list(self._sessions.keys()):
            meta = self._group_meta.get(k) or {}
            if not meta.get("auto_managed"):
                continue
            sess = self._sessions.pop(k, None)
            self._group_meta.pop(k, None)
            if sess is None:
                continue
            grp_lbl = meta.get("group") or k
            try:
                if commit_unfailed and k not in self._aborted_groups and getattr(sess, "in_tx", False):
                    sess.commit()
                    committed.append(grp_lbl)
                    sess.close(rollback_uncommitted=False)
                else:
                    if getattr(sess, "in_tx", False):
                        rolled.append(grp_lbl)
                    sess.close(rollback_uncommitted=True)
            except Exception:
                try:
                    sess.close(rollback_uncommitted=True)
                except Exception:
                    pass
                rolled.append(grp_lbl)
        self._aborted_groups.clear()
        return {"committed": committed, "rolled_back": rolled}

    def close_all(self, rollback_uncommitted=True):
        """Guaranteed cleanup called in RPAEngine finally: — rolls back any uncommitted group to prevent DB2 record locks."""
        rolled = 0
        for k in list(self._sessions.keys()):
            sess = self._sessions.pop(k, None)
            self._group_meta.pop(k, None)
            if sess is not None:
                if rollback_uncommitted and getattr(sess, "in_tx", False):
                    rolled += 1
                try:
                    sess.close(rollback_uncommitted=rollback_uncommitted)
                except Exception:
                    pass
        self._aborted_groups.clear()
        return rolled


def _create_sql_session(prof, username="", password=""):
    """Zero-config DB2 engine selector (ZERO shell, ZERO binary drops, auto-detects PCOMM & IBM ACS):
      - sqlite -> built-in sqlite3
      - jt400 / acs_jdbc -> direct java + jt400.jar / IBM ACS acsbundle.jar (Java 8-25)
      - odbc_native / odbc_dsn / odbc_dsnless / pyodbc -> pyodbc (if installed) or in-process ctypes odbc32.dll
      - auto -> builds ordered chain of actually-installed matching-arch engines (pyodbc/Native ODBC DLL -> IBM ACS JT400 JAR)
                with automatic fallback and crystal-clear diagnostics if nothing compatible is installed."""
    drv = str(prof.get("driver", "auto") or "auto").strip().lower()
    timeout = int(prof.get("timeout", 30) or 30)
    if drv == "sqlite":
        return SqliteSqlSession(prof.get("db_path", ":memory:"), timeout=timeout)

    jar_hint = str(prof.get("jt400_jar", "") or prof.get("acs_jar", "") or "").strip()
    java_hint = str(prof.get("java_exe", "") or "").strip()
    dsn = str(prof.get("dsn", "") or "").strip()
    custom = str(prof.get("custom_conn_str", "") or "").strip()

    if drv in ("jt400", "acs_jdbc") or custom.lower().startswith("jdbc:"):
        jar_path = find_jt400_jar(jar_hint)
        if not jar_path:
            raise RuntimeError(
                "File acsbundle.jar (IBM ACS) atau jt400.jar belum ditemukan otomatis di laptop ini. "
                "Salin acsbundle.jar atau jt400.jar ke folder RPA Studio agar langsung terdeteksi otomatis."
            )
        java_exe = find_java_exe(java_hint, jar_path=jar_path)
        if not java_exe:
            raise RuntimeError(
                f"Ditemukan {os.path.basename(jar_path)} ({jar_path}), tetapi Runtime Java (java.exe) belum ditemukan "
                "di JAVA_HOME, PATH, Registry, maupun folder IBM ACS."
            )
        jdbc_url = build_jt400_jdbc_url(prof)
        return Jt400JdbcSqlSession(jdbc_url, jar_path=jar_path, java_exe=java_exe, username=username, password=password, timeout=timeout)

    if drv in ("pyodbc", "odbc_native", "odbc_dsn", "odbc_dsnless"):
        cs, auto_det = build_odbc_connection_string(prof, username=username, password=password)
        if _pyodbc is not None and drv != "odbc_native":
            return PyodbcSqlSession(cs, auto_detect_driver=auto_det, password=password, timeout=timeout)
        return NativeOdbcSqlSession(cs, auto_detect_driver=auto_det, password=password, timeout=timeout)

    # drv == "auto": zero-config auto-detection across pyodbc / Native ODBC DLL / IBM ACS JT400 JAR
    candidates = []

    # 1) Explicit JAR hint prioritized if user explicitly set one
    if jar_hint:
        jar_path = find_jt400_jar(jar_hint)
        java_exe = find_java_exe(java_hint, jar_path=jar_path) if jar_path else ""
        if jar_path and java_exe:
            candidates.append(
                Jt400JdbcSqlSession(build_jt400_jdbc_url(prof), jar_path=jar_path, java_exe=java_exe, username=username, password=password, timeout=timeout)
            )

    # 2) Matching-architecture IBM ACS / PCOMM ODBC driver (or explicit DSN)
    odbc_cur = list_installed_ibm_odbc_drivers("current")
    if dsn or odbc_cur:
        cs, auto_det = build_odbc_connection_string(prof, username=username, password=password)
        if _pyodbc is not None:
            candidates.append(PyodbcSqlSession(cs, auto_detect_driver=auto_det, password=password, timeout=timeout))
        if os.name == "nt":
            candidates.append(NativeOdbcSqlSession(cs, auto_detect_driver=auto_det, password=password, timeout=timeout))

    # 3) Auto-discovered IBM ACS (acsbundle.jar) or Client Access / PCOMM (jt400.jar) + Java 8-25
    if not jar_hint:
        jar_path = find_jt400_jar("")
        java_exe = find_java_exe(java_hint, jar_path=jar_path) if jar_path else ""
        if jar_path and java_exe:
            candidates.append(
                Jt400JdbcSqlSession(build_jt400_jdbc_url(prof), jar_path=jar_path, java_exe=java_exe, username=username, password=password, timeout=timeout)
            )

    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        return AutoFallbackSqlSession(candidates)

    # Neither matching-arch ODBC nor JT400/ACS JAR+Java found -> give clear diagnostic instead of cryptic IM002!
    env_info = detect_sql_environment(prof)
    raise RuntimeError(env_info["summary"])


def _format_fixed_width_text_dump(cols, rows):
    """Formats tabular columns & rows into a clean AS/400-style space-aligned plain text dump (no pipe/weird delimiters)."""
    col_list = [str(c) for c in (cols or [])]
    if not col_list:
        return ""
    norm_rows = []
    widths = [len(c) for c in col_list]
    for r in (rows or []):
        vals = []
        for idx, c in enumerate(col_list):
            v = "" if (not isinstance(r, dict) or r.get(c) is None) else str(r.get(c, ""))
            v = " ".join(v.replace("\r\n", " ").replace("\n", " ").replace("\r", " ").split())
            vals.append(v)
            if len(v) > widths[idx]:
                widths[idx] = len(v)
        norm_rows.append(vals)

    def _fmt_line(items):
        parts = [str(items[i]).ljust(widths[i]) for i in range(len(col_list))]
        return "  ".join(parts).rstrip()

    lines = [
        _fmt_line(col_list),
        "  ".join("-" * max(1, w) for w in widths).rstrip(),
    ]
    for vals in norm_rows:
        lines.append(_fmt_line(vals))
    return "\n".join(lines) + "\n"


def export_sql_result(
    columns,
    rows,
    fmt,
    dest_path,
    sheet_name="SQL_Result",
    delim=None,
    raw_text=None,
    clean_pages=False,
    clean_stats=None,
):
    """Exports integration query/command output to xlsx (leading-zero safe), csv (UTF-8 BOM), txt (verbatim dump or fixed-width plain text), or json.
    When fmt == 'xlsx' and clean_pages is True, conservatively removes AS/400 spool page-break headers/footers for Excel only."""
    fmt_l = str(fmt or "").strip().lower()
    if fmt_l not in ("xlsx", "csv", "txt", "json"):
        raise ValueError(f"Format ekspor tidak dikenal: {fmt}")
    full_path = resolve_local_path(dest_path, BASE_DIR)
    parent = os.path.dirname(full_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    cols = list(columns or [])
    if not cols and rows and isinstance(rows[0], dict):
        cols = list(rows[0].keys())

    if fmt_l == "xlsx" and clean_pages and rows:
        rows, cleaned_cnt = clean_as400_excel_rows(cols, rows)
        if isinstance(clean_stats, dict):
            clean_stats["removed_rows"] = int(clean_stats.get("removed_rows", 0) or 0) + int(cleaned_cnt)

    if fmt_l == "json":
        with open(full_path, "w", encoding="utf-8") as fp:
            json.dump(rows, fp, indent=2, ensure_ascii=False)
        return full_path

    if fmt_l == "csv":
        d_raw = "" if delim is None else str(delim)
        d_ch = "\t" if d_raw.strip().upper() in ("TAB", "\\T") else ((d_raw or ",")[:1] or ",")
        with open(full_path, "w", encoding="utf-8-sig", newline="") as fp:
            w = csv.writer(fp, delimiter=d_ch)
            if cols:
                w.writerow(cols)
            for r in rows:
                w.writerow(["" if r.get(c) is None else str(r.get(c, "")) for c in cols])
        return full_path

    if fmt_l == "txt":
        # 1) Exact screen / spool dump mode (e.g. AS/400 CL Command) -> 100% verbatim like `dump:`, zero delimiters!
        if raw_text is not None:
            txt_clean = str(raw_text).replace("\r\n", "\n").replace("\r", "\n")
            if txt_clean and not txt_clean.endswith("\n"):
                txt_clean += "\n"
            with open(full_path, "w", encoding="utf-8", newline="\n") as fp:
                fp.write(txt_clean)
            return full_path
        # 2) Tabular SQL export: empty delimiter (default) -> clean space-aligned AS/400-style text dump (zero `|`),
        #    explicit delimiter (legacy DSL) -> honor requested delimiter for backward compatibility.
        d_raw = "" if delim is None else str(delim).strip()
        if not d_raw:
            with open(full_path, "w", encoding="utf-8", newline="\n") as fp:
                fp.write(_format_fixed_width_text_dump(cols, rows))
            return full_path
        d_ch = "\t" if d_raw.upper() in ("TAB", "\\T") else d_raw
        with open(full_path, "w", encoding="utf-8", newline="\n") as fp:
            if cols:
                fp.write(d_ch.join(str(c) for c in cols) + "\n")
            for r in rows:
                fp.write(d_ch.join("" if r.get(c) is None else str(r.get(c, "")) for c in cols) + "\n")
        return full_path

    # fmt_l == "xlsx" (leading-zero safe text formatting!)
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    ws = wb.active
    safe_sheet = re.sub(r"[\\/*?:\[\]]+", "_", str(sheet_name or "SQL_Result").strip())[:31] or "SQL_Result"
    ws.title = safe_sheet

    hdr_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    hdr_font = Font(bold=True, color="FFFFFF")
    max_widths = [len(str(c)) for c in cols]

    for ci, col_name in enumerate(cols, start=1):
        cell = ws.cell(row=1, column=ci, value=str(col_name))
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for ri, r in enumerate(rows, start=2):
        for ci, col_name in enumerate(cols, start=1):
            v = "" if r.get(col_name) is None else str(r.get(col_name, ""))
            cell = ws.cell(row=ri, column=ci, value=v)
            cell.number_format = "@"
            if len(v) > max_widths[ci - 1]:
                max_widths[ci - 1] = min(48, len(v))

    ws.freeze_panes = "A2"
    for ci, wlen in enumerate(max_widths, start=1):
        ws.column_dimensions[get_column_letter(ci)].width = max(10, min(50, wlen + 3))

    wb.save(full_path)
    wb.close()
    return full_path


def _resolve_sql_profile(step, vars_dict, auth_vault=None):
    inline = step.get("_inline_profile")
    if isinstance(inline, dict):
        prof = dict(inline)
    else:
        prof_alias = interpolate_text(step.get("profile", ""), vars_dict).strip()
        prof = dict(get_connection_profile(prof_alias, kind="sql") or {}) if prof_alias else {}
        if prof_alias and not prof:
            raise ValueError(f"Profil koneksi SQL '{prof_alias}' tidak ditemukan. Buat dulu di Assets -> Connection Profiles.")

    # Step-level overrides
    for k in ("driver", "host", "dsn", "odbc_driver", "default_schema", "naming", "commit_mode", "db_path", "custom_conn_str", "jt400_jar", "acs_jar", "java_exe", "use_ssl", "username", "auth_alias", "timeout"):
        ov = interpolate_text(step.get(k, ""), vars_dict).strip()
        if ov and ov.lower() != "inherit":
            prof[k] = ov

    if not prof.get("driver"):
        prof["driver"] = "sqlite" if prof.get("db_path") else "auto"

    username = str(prof.get("username", "") or "").strip()
    password = ""
    auth_alias = _norm_alias(prof.get("auth_alias", ""))
    if auth_alias and isinstance(auth_vault, dict):
        cred = auth_vault.get(auth_alias)
        if cred:
            if not username:
                username = str(cred.get("user", "") or "").strip()
            password = str(cred.get("pass", "") or "")
    return prof, username, password


def execute_sql_step(
    step,
    vars_dict,
    auth_vault=None,
    session_mgr=None,
    dry_run=False,
    is_live_test=False,
    logger=None,
    session_override=None,
    group_meta=None,
):
    """Executes sql_exec step in Query (SELECT), Execute/Modify (DML/DDL), or Group Control (Begin/Commit/Rollback) mode.
    v22.23:
      - Normalizes IBM i LIB/OBJ <-> LIB.OBJ automatically (both dot and slash work seamlessly)
      - Supports Non-Journaled (`no_journal` / `none` / `no_tx`) with `WITH NC` + `isolation=none` in Play & Run
      - Auto-fallback to `WITH NC` when IBM i returns SQL7008 reason code 3 (unjournaled PF) during live Execute/Run
      - Supports Named SQL Commit/Rollback Groups (`sql_group`) with atomic multi-card Commit/Rollback while Standalone cards also support Commit/Rollback."""
    t0 = time.time()
    mode = str(step.get("mode", "query") or "query").strip().lower()
    if mode in ("group", "transaction", "trans"):
        mode = "tx"
    elif mode == "execute":
        mode = "modify"
    tx_action = str(step.get("tx_action", "begin") or "begin").strip().lower()
    bind_mode = str(step.get("bind_mode", "safe") or "safe").strip().lower()
    tx_mode = str(step.get("tx_mode", "auto") or "auto").strip().lower()
    is_no_journal = tx_mode in ("none", "no_tx", "no_journal", "nc")
    sql_group = interpolate_text(step.get("sql_group", ""), vars_dict).strip()
    gmeta = dict(group_meta) if isinstance(group_meta, dict) else {}
    if not sql_group and gmeta.get("name"):
        sql_group = str(gmeta.get("name") or "").strip()
    raw_sql = str(step.get("sql", "") or "").replace("{NL}", "\n")
    try:
        max_rows = int(str(interpolate_text(step.get("max_rows", "5000"), vars_dict) or "5000").strip())
    except Exception:
        max_rows = 5000
    if max_rows < 0:
        max_rows = 0

    out_vars = {
        "SQL_OK": False,
        "SQL_MS": 0,
        "SQL_STATE": "",
        "SQL_CODE": "",
        "SQL_ERR": "",
        "SQL_TX_STATUS": "",
        "SQL_GROUP": sql_group,
        "SQL_GROUP_STATUS": "",
    }
    if mode == "query":
        out_vars.update({
            "SQL_ROW_COUNT": 0,
            "SQL_COL_COUNT": 0,
            "SQL_COLS": "",
            "SQL_JSON": "[]",
            "SQL_CLEAN_OUT": "",
            "SQL_CLEAN_JSON": "[]",
            "SQL_CLEAN_ROW_COUNT": 0,
            "SQL_EXPORT_FILE": "",
        })
    elif mode == "modify":
        out_vars["SQL_AFFECTED"] = 0

    trace_logs = []

    def _trace(msg, level="INFO"):
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] [{level}] {msg}"
        trace_logs.append(line)
        if logger:
            try:
                if hasattr(logger, "log"):
                    logger.log(f"[SQL] {msg}", level)
                elif hasattr(logger, "write"):
                    logger.write(f"[SQL] {msg}", level)
            except Exception:
                pass

    ephemeral_sess = None
    try:
        prof, username, password = _resolve_sql_profile(step, vars_dict, auth_vault=auth_vault)
        prof_label = prof.get("alias") or prof.get("host") or prof.get("dsn") or prof.get("db_path") or "SQL"
        drv_eff = str(prof.get("driver", "auto") or "auto").strip().lower()
        is_sqlite = (drv_eff == "sqlite")
        target_naming = "system" if str(prof.get("naming", "sql") or "sql").strip().lower() == "system" else "sql"
        grp_tag = f" | Group={sql_group}" if sql_group else " | Standalone"
        _trace(f"Mode={mode.upper()} | Target={prof_label} | Driver={drv_eff}{grp_tag}")

        # Pre-run Host & Login validation BEFORE opening JT400 JDBC / Native ODBC DLL session
        if session_override is None and not is_sqlite:
            has_host = bool(str(prof.get("host") or "").strip())
            has_dsn = bool(str(prof.get("dsn") or "").strip())
            has_custom = bool(str(prof.get("custom_conn_str") or "").strip())
            if not (has_host or has_dsn or has_custom):
                msg_req = "Profil koneksi SQL belum dipilih. Pilih Connection Profile SQL di kartu (buat/kelola login DB2 di tab 4. Assets -> Connections)."
                out_vars["SQL_STATE"] = "LOGIN_REQ"
                out_vars["SQL_ERR"] = msg_req
                out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                _trace(msg_req, "ERROR")
                return {"ok": False, "vars": out_vars, "summary": msg_req, "columns": [], "rows": [], "body": "", "logs": trace_logs, "sqlstate": "LOGIN_REQ", "sqlcode": ""}
            if not username and not has_dsn and "uid=" not in str(prof.get("custom_conn_str") or "").lower() and "trusted_connection" not in str(prof.get("custom_conn_str") or "").lower():
                msg_usr = "Login DB2 (Auth Vault User & Password) belum diatur pada profil koneksi SQL ini. Periksa profil di tab 4. Assets -> Connections."
                out_vars["SQL_STATE"] = "LOGIN_REQ"
                out_vars["SQL_ERR"] = msg_usr
                out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                _trace(msg_usr, "ERROR")
                return {"ok": False, "vars": out_vars, "summary": msg_usr, "columns": [], "rows": [], "body": "", "logs": trace_logs, "sqlstate": "LOGIN_REQ", "sqlcode": ""}

        # --- MODE 3: GROUP CONTROL (Begin / Commit / Rollback) ---
        if mode == "tx":
            grp_disp = f" [{sql_group}]" if sql_group else ""
            if session_override is not None:
                sess = session_override
            elif session_mgr is not None:
                if tx_action == "begin":
                    session_mgr.clear_group_aborted(prof, group_name=sql_group)
                    sess = session_mgr.open_session(prof, username=username, password=password, group_name=sql_group, auto_managed=False)
                else:
                    sess = session_mgr.get_active(prof, group_name=sql_group)
            else:
                if is_live_test:
                    out_vars["SQL_OK"] = True
                    out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                    out_vars["SQL_TX_STATUS"] = {"begin": "IN_GROUP", "commit": "COMMITTED", "rollback": "ROLLED_BACK"}.get(tx_action, "OK")
                    out_vars["SQL_GROUP_STATUS"] = out_vars["SQL_TX_STATUS"]
                    msg = f"Group Control '{tx_action.upper()}'{grp_disp} siap dijalankan pada '{prof_label}' saat eksekusi workflow penuh."
                    _trace(msg)
                    return {"ok": True, "vars": out_vars, "summary": msg, "columns": [], "rows": [], "body": "", "logs": trace_logs, "tx_status": out_vars["SQL_TX_STATUS"]}
                raise RuntimeError("SqlSessionManager tidak tersedia untuk kontrol sesi Group SQL.")

            if tx_action == "begin":
                r_tx = sess.begin()
                if not r_tx.get("ok"):
                    raise RuntimeError(r_tx.get("error") or "Gagal memulai sesi Group SQL.")
                out_vars["SQL_OK"] = True
                out_vars["SQL_TX_STATUS"] = "IN_GROUP"
                out_vars["SQL_GROUP_STATUS"] = "IN_GROUP"
                out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                _trace(f"BEGIN GROUP{grp_disp} aktif pada '{prof_label}'. Semua kartu SQL dalam group berbagi 1 sesi hingga Commit/Rollback.")
                return {"ok": True, "vars": out_vars, "summary": f"SQL BEGIN GROUP{grp_disp} ({prof_label})", "columns": [], "rows": [], "body": "", "logs": trace_logs, "tx_status": "IN_GROUP"}

            if tx_action == "commit":
                if sess is None:
                    out_vars["SQL_OK"] = True
                    out_vars["SQL_TX_STATUS"] = "NO_ACTIVE_GROUP"
                    out_vars["SQL_GROUP_STATUS"] = "NO_ACTIVE_GROUP"
                    _trace(f"Tidak ada sesi Group{grp_disp} aktif untuk di-commit (dilewati aman).")
                else:
                    r_tx = sess.commit()
                    if not r_tx.get("ok"):
                        raise RuntimeError(r_tx.get("error") or "Gagal COMMIT sesi Group SQL.")
                    if session_mgr is not None:
                        session_mgr.close_session(prof, rollback_uncommitted=False, group_name=sql_group)
                    out_vars["SQL_OK"] = True
                    out_vars["SQL_TX_STATUS"] = "COMMITTED"
                    out_vars["SQL_GROUP_STATUS"] = "COMMITTED"
                    _trace(f"COMMIT berhasil pada '{prof_label}'{grp_disp} — seluruh perubahan group tersimpan permanen.")
                out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                return {"ok": True, "vars": out_vars, "summary": f"SQL COMMIT{grp_disp} ({prof_label})", "columns": [], "rows": [], "body": "", "logs": trace_logs, "tx_status": out_vars["SQL_TX_STATUS"]}

            if tx_action == "rollback":
                if sess is None:
                    out_vars["SQL_OK"] = True
                    out_vars["SQL_TX_STATUS"] = "NO_ACTIVE_GROUP"
                    out_vars["SQL_GROUP_STATUS"] = "NO_ACTIVE_GROUP"
                    _trace(f"Tidak ada sesi Group{grp_disp} aktif untuk di-rollback.")
                else:
                    r_tx = sess.rollback()
                    if session_mgr is not None:
                        session_mgr.close_session(prof, rollback_uncommitted=False, group_name=sql_group)
                    out_vars["SQL_OK"] = True
                    out_vars["SQL_TX_STATUS"] = "ROLLED_BACK"
                    out_vars["SQL_GROUP_STATUS"] = "ROLLED_BACK"
                    _trace(f"ROLLBACK berhasil pada '{prof_label}'{grp_disp} — seluruh perubahan group dibatalkan.")
                out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                return {"ok": True, "vars": out_vars, "summary": f"SQL ROLLBACK{grp_disp} ({prof_label})", "columns": [], "rows": [], "body": "", "logs": trace_logs, "tx_status": out_vars["SQL_TX_STATUS"]}

            raise ValueError(f"Aksi Group SQL tidak dikenal: {tx_action}")

        # --- NAMED SQL GROUP AUTO-LIFECYCLE (when sql_group is set and session_mgr is active) ---
        auto_group_active = bool(sql_group and session_mgr is not None and session_override is None)
        if auto_group_active and session_mgr.is_group_aborted(prof, group_name=sql_group):
            msg_skip = f"Group '{sql_group}' sudah di-Rollback karena kartu sebelumnya gagal; kartu ini dilewati agar konsisten."
            out_vars["SQL_OK"] = False
            out_vars["SQL_ERR"] = msg_skip
            out_vars["SQL_TX_STATUS"] = "GROUP_ROLLED_BACK"
            out_vars["SQL_GROUP_STATUS"] = "ROLLED_BACK"
            out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
            _trace(msg_skip, "WARN")
            return {"ok": False, "vars": out_vars, "summary": msg_skip, "columns": [], "rows": [], "body": "", "logs": trace_logs, "tx_status": "GROUP_ROLLED_BACK"}

        # Resolve active persistent session (Named Group or legacy Begin Group) or open ephemeral session
        sess = session_override
        if sess is None and session_mgr is not None:
            if sql_group:
                sess = session_mgr.get_active(prof, group_name=sql_group)
                if sess is None:
                    has_exp = bool(gmeta.get("has_explicit_control", False))
                    sess = session_mgr.open_session(prof, username=username, password=password, group_name=sql_group, auto_managed=(not has_exp))
                    r_bg = sess.begin()
                    if not r_bg.get("ok"):
                        session_mgr.close_session(prof, rollback_uncommitted=False, group_name=sql_group)
                        raise RuntimeError(r_bg.get("error") or f"Gagal memulai sesi Group '{sql_group}'.")
                    g_tot = int(gmeta.get("total") or 0)
                    tot_txt = f" ({g_tot} kartu)" if g_tot else ""
                    _trace(f"Group '{sql_group}'{tot_txt} dimulai otomatis (Auto-Begin sesi bersama).")
            else:
                sess = session_mgr.get_active(prof, group_name="")

        if sess is None:
            prof_open = dict(prof)
            if mode == "modify" and is_no_journal and not is_sqlite:
                prof_open["commit_mode"] = "none"
            ephemeral_sess = _create_sql_session(prof_open, username=username, password=password)
            ephemeral_sess.connect()
            sess = ephemeral_sess
            eng_lbl = getattr(sess, "engine_label", "")
            if eng_lbl:
                _trace(f"Terhubung via {eng_lbl}")
        else:
            _trace(f"Menggunakan sesi Group DB2 persisten{f' [{sql_group}]' if sql_group else ''}.")

        def _rollback_named_group_on_fail():
            if auto_group_active and session_mgr is not None:
                try:
                    sess.rollback()
                except Exception:
                    pass
                session_mgr.close_session(prof, rollback_uncommitted=False, group_name=sql_group)
                session_mgr.mark_group_aborted(prof, group_name=sql_group)
                out_vars["SQL_TX_STATUS"] = "GROUP_ROLLED_BACK"
                out_vars["SQL_GROUP_STATUS"] = "ROLLED_BACK"
                _trace(f"Group '{sql_group}' otomatis di-ROLLBACK karena error — seluruh kartu dalam group dibatalkan.", "WARN")

        def _maybe_autocommit_named_group():
            if auto_group_active and session_mgr is not None and gmeta.get("is_last") and not gmeta.get("has_explicit_control"):
                if dry_run:
                    try:
                        sess.rollback()
                    except Exception:
                        pass
                    session_mgr.close_session(prof, rollback_uncommitted=False, group_name=sql_group)
                    out_vars["SQL_TX_STATUS"] = "DRY_RUN_ROLLED_BACK"
                    out_vars["SQL_GROUP_STATUS"] = "DRY_RUN_ROLLED_BACK"
                    _trace(f"Group '{sql_group}' selesai (Dry-Run) -> seluruh perubahan di-ROLLBACK aman.")
                else:
                    r_cm = sess.commit()
                    if not r_cm.get("ok"):
                        _rollback_named_group_on_fail()
                        raise RuntimeError(r_cm.get("error") or f"Gagal COMMIT Group '{sql_group}'.")
                    session_mgr.close_session(prof, rollback_uncommitted=False, group_name=sql_group)
                    out_vars["SQL_TX_STATUS"] = "GROUP_COMMITTED"
                    out_vars["SQL_GROUP_STATUS"] = "COMMITTED"
                    _trace(f"Kartu terakhir Group '{sql_group}' sukses -> COMMIT seluruh kartu dalam group berhasil!")

        # --- MODE 1: QUERY (SELECT) ---
        if mode == "query":
            ok_ro, ro_err = validate_query_readonly(raw_sql)
            if not ok_ro:
                out_vars["SQL_ERR"] = ro_err
                out_vars["SQL_STATE"] = "READONLY"
                out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                _trace(ro_err, "ERROR")
                _rollback_named_group_on_fail()
                return {"ok": False, "vars": out_vars, "summary": ro_err, "columns": [], "rows": [], "body": "", "logs": trace_logs, "sqlstate": "READONLY", "sqlcode": ""}

            bound_sql, params = bind_sql_params(raw_sql, vars_dict, bind_mode=bind_mode)
            if not is_sqlite:
                bound_sql = normalize_ibmi_sql_naming(bound_sql, target_naming=target_naming)
            _trace(f"Menjalankan Query (bind={bind_mode}, params={len(params)}, max_rows={max_rows})...")
            res = sess.query(bound_sql, params=params, max_rows=max_rows)
            ms = int((time.time() - t0) * 1000)
            out_vars["SQL_MS"] = ms

            if not res.get("ok"):
                err_msg = str(res.get("error") or "SQL Query gagal.")
                st = str(res.get("sqlstate") or "")
                cd = str(res.get("sqlcode") or "")
                if not st or not cd:
                    p_st, p_cd = _extract_sql_error_codes(err_msg)
                    st = st or p_st
                    cd = cd or p_cd
                out_vars["SQL_STATE"] = st
                out_vars["SQL_CODE"] = cd
                out_vars["SQL_ERR"] = err_msg
                _trace(f"Query GAGAL [{st}/{cd}]: {err_msg}", "ERROR")
                _rollback_named_group_on_fail()
                return {"ok": False, "vars": out_vars, "summary": f"SQL Error [{st or cd or 'ERR'}]: {err_msg}", "columns": [], "rows": [], "body": "", "logs": trace_logs, "sqlstate": st, "sqlcode": cd}

            cols = list(res.get("columns") or [])
            rows = list(res.get("rows") or [])
            row_cnt = len(rows)
            col_cnt = len(cols)
            json_str = json.dumps(rows, ensure_ascii=False)

            # Excel-equivalent clean variables (exact structure preserved; normal DB2 tables pass through 100% untouched)
            clean_sql_rows, _sql_clean_removed = clean_as400_excel_rows(cols, rows)
            clean_sql_json = json.dumps(clean_sql_rows, ensure_ascii=False)
            clean_sql_out = _format_fixed_width_text_dump(cols, clean_sql_rows) if cols else ""
            clean_sql_row_nos = None
            if _sql_clean_removed > 0:
                clean_ids = {id(r) for r in clean_sql_rows}
                clean_sql_row_nos = {ri for ri, r in enumerate(rows, start=1) if id(r) in clean_ids}

            out_vars["SQL_OK"] = True
            out_vars["SQL_STATE"] = "00000"
            out_vars["SQL_ROW_COUNT"] = row_cnt
            out_vars["SQL_COL_COUNT"] = col_cnt
            out_vars["SQL_COLS"] = ",".join(cols)
            out_vars["SQL_JSON"] = json_str[:MAX_SQL_JSON_CHARS]
            out_vars["SQL_CLEAN_OUT"] = clean_sql_out[:MAX_CONTENT_VAR_CHARS]
            out_vars["SQL_CLEAN_JSON"] = clean_sql_json[:MAX_SQL_JSON_CHARS]
            out_vars["SQL_CLEAN_ROW_COUNT"] = len(clean_sql_rows)
            out_vars["SQL_TX_STATUS"] = "IN_GROUP" if getattr(sess, "in_tx", False) else "AUTO"
            if sql_group:
                out_vars["SQL_GROUP_STATUS"] = "IN_GROUP"

            # 1) Row 1 auto-vars: [SQL_COL_<COLNAME>]
            if rows:
                r0 = rows[0]
                for c in cols:
                    tok = _safe_var_token(c)
                    out_vars[f"SQL_COL_{tok}"] = "" if r0.get(c) is None else str(r0.get(c, ""))

            # 2) Direct cell access for top N rows: [SQL_R<1..20>_<COLNAME>]
            for ri, rdata in enumerate(rows[:MAX_SQL_INDEXED_ROWS], start=1):
                for c in cols[:MAX_SQL_INDEXED_COLS]:
                    tok = _safe_var_token(c)
                    out_vars[f"SQL_R{ri}_{tok}"] = "" if rdata.get(c) is None else str(rdata.get(c, ""))

            # 3) Custom extract rules (supports sql_cell:row,col, json:, json_find:)
            ext_spec = step.get("extract", "")
            if ext_spec:
                ext_vars = apply_custom_extracts(json_str, ext_spec, vars_dict=vars_dict)
                out_vars.update(ext_vars)
                _trace(f"Custom extract selesai: {len(ext_vars)} variabel terbentuk.")

            # 4) Optional Export to File (xlsx / csv / txt / json)
            exp_fmt = str(step.get("export_fmt", "") or "").strip().lower()
            exp_path_raw = interpolate_text(step.get("export_path", ""), vars_dict).strip()
            exp_file = ""
            exp_cleaned_rows = 0
            if exp_fmt and exp_fmt != "none":
                if not exp_path_raw:
                    ts_tag = time.strftime("%Y%m%d_%H%M%S")
                    exp_path_raw = os.path.join("data", "sql_export", f"sql_result_{ts_tag}.{exp_fmt}")
                exp_sheet = interpolate_text(step.get("export_sheet", "SQL_Result"), vars_dict).strip() or "SQL_Result"
                raw_delim = interpolate_text(step.get("export_delim", ""), vars_dict)
                exp_delim = (raw_delim.strip() or ",") if exp_fmt == "csv" else raw_delim.strip()
                raw_cp = str(step.get("export_clean_pages", "yes") or "yes").strip().lower()
                do_clean_pages = (exp_fmt == "xlsx") and (raw_cp not in ("no", "false", "0", "off"))
                c_stats = {"removed_rows": 0}
                exp_file = export_sql_result(
                    cols,
                    rows,
                    exp_fmt,
                    exp_path_raw,
                    sheet_name=exp_sheet,
                    delim=exp_delim,
                    clean_pages=do_clean_pages,
                    clean_stats=c_stats,
                )
                exp_cleaned_rows = int(c_stats.get("removed_rows", 0) or 0)
                out_vars["SQL_EXPORT_FILE"] = exp_file
                if exp_cleaned_rows > 0:
                    _trace(f"Clean AS/400 Page Breaks (Excel): {exp_cleaned_rows} baris pembatas halaman dibersihkan sebelum ekspor .xlsx.")
                _trace(f"Hasil query diekspor ({exp_fmt.upper()}) -> {exp_file}")

            _maybe_autocommit_named_group()
            trunc_note = " (truncated at max_rows)" if res.get("truncated") else ""
            summary = f"SQL Query OK: {row_cnt} rows x {col_cnt} cols ({ms} ms){trunc_note}"
            _trace(summary)
            return {
                "ok": True,
                "vars": out_vars,
                "summary": summary,
                "columns": cols,
                "rows": rows[:500] if is_live_test else rows,
                "clean_row_nos": clean_sql_row_nos,
                "body": json_str[:MAX_SQL_JSON_CHARS],
                "export_file": exp_file,
                "export_cleaned_rows": exp_cleaned_rows,
                "logs": trace_logs,
                "sqlstate": "00000",
                "sqlcode": "0",
                "tx_status": out_vars["SQL_TX_STATUS"],
                "engine": getattr(sess, "engine_label", ""),
            }

        # --- MODE 2: MODIFY (INSERT / UPDATE / DELETE / CREATE / DDL) ---
        if mode == "modify":
            raw_stmts = split_sql_statements(raw_sql)
            if not raw_stmts:
                err_m = "SQL Statement masih kosong."
                out_vars["SQL_ERR"] = err_m
                _rollback_named_group_on_fail()
                return {"ok": False, "vars": out_vars, "summary": err_m, "columns": [], "rows": [], "body": "", "logs": trace_logs}

            if dry_run and is_no_journal and not is_sqlite:
                err_dr = "Mode Tanpa Jurnal (WITH NC) tidak dapat menjalankan Dry-Run Rollback karena tabel non-jurnal tidak mendukung Rollback di DB2. Klik tombol 'Execute Now' untuk langsung menjalankan."
                out_vars["SQL_STATE"] = "NO_JRN_DRY"
                out_vars["SQL_ERR"] = err_dr
                out_vars["SQL_MS"] = int((time.time() - t0) * 1000)
                _trace(err_dr, "WARN")
                return {"ok": False, "vars": out_vars, "summary": err_dr, "columns": [], "rows": [], "body": "", "logs": trace_logs, "sqlstate": "NO_JRN_DRY", "sqlcode": ""}

            bound_stmts = []
            for st_txt in raw_stmts:
                bsql, bpar = bind_sql_params(st_txt, vars_dict, bind_mode=bind_mode)
                if not is_sqlite:
                    bsql = normalize_ibmi_sql_naming(bsql, target_naming=target_naming)
                bound_stmts.append({"sql": bsql, "params": bpar})

            use_tx = (not is_no_journal)
            exec_stmts = bound_stmts
            if is_no_journal and not is_sqlite:
                exec_stmts = [{"sql": append_ibmi_with_nc(st["sql"]), "params": st["params"]} for st in bound_stmts]

            _trace(f"Menjalankan Execute ({len(exec_stmts)} statement, mode={'NO_JOURNAL(WITH NC)' if is_no_journal else 'COMMIT/ROLLBACK'}, dry_run={dry_run})...")
            res = sess.modify(exec_stmts, use_tx=use_tx, dry_run=bool(dry_run))

            # Automatic non-journaled fallback (SQL7008 reason code 3) for live Execute / Run!
            if (not res.get("ok")) and (not dry_run) and (not is_sqlite):
                r_err = str(res.get("error") or "")
                r_st = str(res.get("sqlstate") or "")
                r_cd = str(res.get("sqlcode") or "")
                if not r_st or not r_cd:
                    p_st, p_cd = _extract_sql_error_codes(r_err)
                    r_st = r_st or p_st
                    r_cd = r_cd or p_cd

                if _is_db2_not_journaled_error(r_st, r_cd, r_err):
                    if not getattr(sess, "in_tx", False):
                        # Standalone card: Attempt 1 already rolled back all earlier statements (0 rows mutated!)
                        nc_stmts = [{"sql": append_ibmi_with_nc(st["sql"]), "params": st["params"]} for st in bound_stmts]
                        _trace("Tabel/PF belum di-journal (SQL7008 reason 3) -> otomatis menjalankan ulang dengan WITH NC (tanpa jurnal).", "WARN")
                        res = sess.modify(nc_stmts, use_tx=False, dry_run=False)
                        if res.get("ok"):
                            res["tx_status"] = "NO_JOURNAL_AUTO"
                        elif ephemeral_sess is not None:
                            # Double safety net: if existing *CHG handle still rejects WITH NC, open a clean *NONE session!
                            r2_st, r2_cd = _extract_sql_error_codes(str(res.get("error") or ""))
                            if _is_db2_not_journaled_error(res.get("sqlstate") or r2_st, res.get("sqlcode") or r2_cd, str(res.get("error") or "")):
                                _trace("Membuka koneksi DB2 isolation=*NONE untuk tabel tanpa jurnal...", "WARN")
                                nc_prof = dict(prof)
                                nc_prof["commit_mode"] = "none"
                                nc_sess = _create_sql_session(nc_prof, username=username, password=password)
                                try:
                                    nc_sess.connect()
                                    res = nc_sess.modify(nc_stmts, use_tx=False, dry_run=False)
                                    if res.get("ok"):
                                        res["tx_status"] = "NO_JOURNAL_AUTO"
                                finally:
                                    nc_sess.close(rollback_uncommitted=False)
                    else:
                        # Inside an active Group: statements before failed_stmt already ran once; ONLY retry remaining slice!
                        acc_aff = int(res.get("affected") or 0)
                        cur_start = max(0, int(res.get("failed_stmt") or 1) - 1)
                        rem_stmts = [dict(st) for st in bound_stmts]
                        max_passes = min(len(rem_stmts) + 1, 12)
                        for _pass in range(max_passes):
                            if cur_start >= len(rem_stmts):
                                break
                            rem_stmts[cur_start]["sql"] = append_ibmi_with_nc(rem_stmts[cur_start]["sql"])
                            _trace(f"Statement #{cur_start + 1} menargetkan tabel non-jurnal (SQL7008 reason 3) -> otomatis dijalankan dengan WITH NC di dalam sesi Group.", "WARN")
                            sub_res = sess.modify(rem_stmts[cur_start:], use_tx=True, dry_run=False)
                            acc_aff += int(sub_res.get("affected") or 0)
                            if sub_res.get("ok"):
                                res = dict(sub_res)
                                res["affected"] = acc_aff
                                res["tx_status"] = "IN_GROUP_WITH_NC"
                                break
                            sub_err = str(sub_res.get("error") or "")
                            sub_st = str(sub_res.get("sqlstate") or "")
                            sub_cd = str(sub_res.get("sqlcode") or "")
                            if not sub_st or not sub_cd:
                                ps2, pc2 = _extract_sql_error_codes(sub_err)
                                sub_st = sub_st or ps2
                                sub_cd = sub_cd or pc2
                            sub_fail_rel = max(1, int(sub_res.get("failed_stmt") or 1))
                            abs_fail = cur_start + sub_fail_rel
                            if _is_db2_not_journaled_error(sub_st, sub_cd, sub_err) and abs_fail > (cur_start + 1):
                                cur_start = abs_fail - 1
                                continue
                            res = dict(sub_res)
                            res["failed_stmt"] = abs_fail
                            break

            ms = int((time.time() - t0) * 1000)
            out_vars["SQL_MS"] = ms
            out_vars["SQL_TX_STATUS"] = str(res.get("tx_status") or ("NO_JOURNAL" if is_no_journal else ""))

            if not res.get("ok"):
                err_msg = str(res.get("error") or "SQL Modify gagal.")
                st = str(res.get("sqlstate") or "")
                cd = str(res.get("sqlcode") or "")
                f_idx = res.get("failed_stmt")
                if not st or not cd:
                    p_st, p_cd = _extract_sql_error_codes(err_msg)
                    st = st or p_st
                    cd = cd or p_cd
                if _is_db2_not_journaled_error(st, cd, err_msg):
                    if dry_run:
                        err_msg += " (Info DB2: tabel ini tidak di-journal sehingga Dry-Run Rollback tidak tersedia. Klik 'Execute Now' atau jalankan Run penuh untuk mengeksekusi langsung tanpa jurnal.)"
                    else:
                        err_msg += " (Info DB2: tabel belum di-journal. Pilih Commit Mode = 'No Journal (WITH NC)' atau periksa otorisasi tabel di AS/400.)"
                if f_idx:
                    err_msg = f"Statement #{f_idx} gagal: {err_msg}"
                out_vars["SQL_STATE"] = st
                out_vars["SQL_CODE"] = cd
                out_vars["SQL_ERR"] = err_msg
                out_vars["SQL_AFFECTED"] = 0
                _trace(f"Execute GAGAL [{st}/{cd}] ({out_vars['SQL_TX_STATUS']}): {err_msg}", "ERROR")
                _rollback_named_group_on_fail()
                return {
                    "ok": False,
                    "vars": out_vars,
                    "summary": f"SQL Execute Error [{st or cd or 'ERR'}]: {err_msg}",
                    "columns": [],
                    "rows": [],
                    "body": "",
                    "logs": trace_logs,
                    "sqlstate": st,
                    "sqlcode": cd,
                    "failed_stmt": f_idx or 0,
                    "tx_status": out_vars["SQL_TX_STATUS"],
                }

            aff = int(res.get("affected") or 0)
            out_vars["SQL_OK"] = True
            out_vars["SQL_STATE"] = "00000"
            out_vars["SQL_AFFECTED"] = aff
            if sql_group:
                out_vars["SQL_GROUP_STATUS"] = "IN_GROUP"
            _maybe_autocommit_named_group()
            dry_tag = " [DRY-RUN ROLLED BACK — DB TIDAK BERUBAH]" if dry_run else ""
            summary = f"SQL Execute OK: {aff} row(s) affected ({ms} ms · {out_vars['SQL_TX_STATUS']}){dry_tag}"
            _trace(summary)
            return {
                "ok": True,
                "vars": out_vars,
                "summary": summary,
                "columns": [],
                "rows": [],
                "body": json.dumps({"affected": aff, "statements": len(bound_stmts), "tx_status": out_vars["SQL_TX_STATUS"], "sql_group": sql_group, "dry_run": bool(dry_run)}, indent=2),
                "logs": trace_logs,
                "sqlstate": "00000",
                "sqlcode": "0",
                "affected": aff,
                "tx_status": out_vars["SQL_TX_STATUS"],
                "engine": getattr(sess, "engine_label", ""),
            }

        raise ValueError(f"Mode SQL tidak dikenal: {mode}")

    except Exception as e:
        ms = int((time.time() - t0) * 1000)
        err_msg = str(e)
        st, cd = _extract_sql_error_codes(err_msg)
        out_vars["SQL_OK"] = False
        out_vars["SQL_MS"] = ms
        out_vars["SQL_STATE"] = st
        out_vars["SQL_CODE"] = cd
        out_vars["SQL_ERR"] = err_msg
        _trace(f"ERROR: {err_msg}", "ERROR")
        return {
            "ok": False,
            "vars": out_vars,
            "summary": f"SQL Error: {err_msg}",
            "columns": [],
            "rows": [],
            "body": "",
            "logs": trace_logs,
            "sqlstate": st,
            "sqlcode": cd,
            "tx_status": out_vars.get("SQL_TX_STATUS", ""),
        }
    finally:
        if ephemeral_sess is not None:
            ephemeral_sess.close(rollback_uncommitted=True)


def execute_sql_group_steps(steps_list, vars_dict, auth_vault=None, dry_run=False, is_live_test=True, logger=None, group_name=""):
    """Executes all SQL cards belonging to a named SQL Group atomically in sequence (used by Play Group in Designer).
    Commits all cards together if every card succeeds (or rolls back all cards if dry_run=True or any card fails)."""
    t0 = time.time()
    active_steps = [s for s in (steps_list or []) if isinstance(s, dict) and not s.get("disabled")]
    if not active_steps:
        return {"ok": False, "summary": "Tidak ada kartu SQL aktif di dalam group ini.", "vars": {"SQL_OK": False}, "columns": [], "rows": [], "body": "", "logs": []}

    grp_nm = str(group_name or active_steps[0].get("sql_group") or "SQL_GROUP").strip()
    has_explicit = any(str(s.get("mode", "")).strip().lower() in ("tx", "group", "transaction", "trans") for s in active_steps)
    mgr = SqlSessionManager()
    work_vars = dict(vars_dict or {})
    all_logs = []
    total_aff = 0
    last_cols = []
    last_rows = []
    last_tx_status = ""
    per_card = []

    try:
        total_n = len(active_steps)
        for idx, st in enumerate(active_steps, start=1):
            st_copy = dict(st)
            st_copy["sql_group"] = grp_nm
            gmeta = {
                "name": grp_nm,
                "index": idx,
                "total": total_n,
                "is_first": (idx == 1),
                "is_last": (idx == total_n),
                "has_explicit_control": has_explicit,
            }
            all_logs.append(f"--- Group '{grp_nm}' Card {idx}/{total_n} ({st_copy.get('mode', 'query').upper()}) ---")
            res = execute_sql_step(
                st_copy,
                work_vars,
                auth_vault=auth_vault,
                session_mgr=mgr,
                dry_run=bool(dry_run),
                is_live_test=is_live_test,
                logger=logger,
                group_meta=gmeta,
            )
            all_logs.extend(res.get("logs") or [])
            work_vars.update(res.get("vars") or {})
            total_aff += int(res.get("affected") or 0)
            last_tx_status = str(res.get("tx_status") or last_tx_status)
            if res.get("columns"):
                last_cols = res.get("columns")
                last_rows = res.get("rows") or []
            per_card.append({"card": idx, "ok": bool(res.get("ok")), "summary": res.get("summary", ""), "tx_status": res.get("tx_status", "")})
            if not res.get("ok"):
                mgr.close_all(rollback_uncommitted=True)
                ms = int((time.time() - t0) * 1000)
                return {
                    "ok": False,
                    "vars": work_vars,
                    "summary": f"Group '{grp_nm}' GAGAL di Kartu #{idx}/{total_n} -> SEMUA {total_n} kartu di-ROLLBACK ({ms} ms): {res.get('summary', '')}",
                    "columns": last_cols,
                    "rows": last_rows,
                    "body": json.dumps({"group": grp_nm, "cards": per_card, "rolled_back": True}, indent=2),
                    "logs": all_logs,
                    "sqlstate": res.get("sqlstate", ""),
                    "sqlcode": res.get("sqlcode", ""),
                    "tx_status": "GROUP_ROLLED_BACK",
                    "affected": 0,
                }

        mgr.finalize_auto_groups(commit_unfailed=(not dry_run))
        ms = int((time.time() - t0) * 1000)
        final_st = "DRY_RUN_ROLLED_BACK" if dry_run else (last_tx_status or "GROUP_COMMITTED")
        dry_lbl = " [DRY-RUN ROLLED BACK]" if dry_run else " [ALL COMMITTED]"
        return {
            "ok": True,
            "vars": work_vars,
            "summary": f"Group '{grp_nm}' OK ({total_n} kartu, {total_aff} row affected, {ms} ms){dry_lbl}",
            "columns": last_cols,
            "rows": last_rows,
            "body": json.dumps({"group": grp_nm, "cards": per_card, "affected": total_aff, "tx_status": final_st, "dry_run": bool(dry_run)}, indent=2),
            "logs": all_logs,
            "sqlstate": "00000",
            "sqlcode": "0",
            "tx_status": final_st,
            "affected": total_aff,
        }
    finally:
        mgr.close_all(rollback_uncommitted=True)



# ==============================================================================
# 6B. AS/400 CL COMMAND ENGINE (QCMDEXC + AUTO SPOOL/JOBLOG + AUTO TABLE PARSER)
# ==============================================================================

_CL_NON_PRINT_VERBS = frozenset({
    "DSPLY", "DSPPFM", "STRSQL", "STRPDM", "UPDDTA",
})

_CL_OUTPUT_KW_RE = re.compile(r"\bOUTPUT\s*\(", re.I)
_CL_PAGE_BANNER_RE = re.compile(
    r"^\s*(?:\d{4}[A-Z0-9]{2,4}\s+V\d+R\d+M\d+|(?:\*\s*){3,}E\s*N\s*D\s+O\s*F\s+(?:L\s*I\s*S\s*T\s*I\s*N\s*G|D\s*A\s*T\s*A|R\s*E\s*P\s*O\s*R\s*T|J\s*O\s*B\s+L\s*O\s*G)|Page\s+\d+\b)",
    re.I,
)
_CL_KV_META_RE = re.compile(
    r"^\s*(?:[A-Za-z][A-Za-z0-9 _/\-]{1,35}(?:\s*\.\s*){2,}\s*:|[A-Za-z][A-Za-z0-9 _/\-]{1,35}\s+\.(?:\s+\.){1,}\s{2,}\S)"
)
_CL_SEP_LINE_RE = re.compile(r"^\s*[-_=]{2,}(?:\s+[-_=]{2,})+\s*$")
_CL_MSG_ID_RE = re.compile(r"\b([A-Z]{3}[0-9A-F]{4})\b")
_CL_SAFE_SPLF_NAME_RE = re.compile(r"^[A-Z0-9_$#@]{1,10}$")
_CL_SAFE_QUAL_JOB_RE = re.compile(r"^\d{6}/[A-Z0-9_$#@]{1,10}/[A-Z0-9_$#@]{1,10}$")

# Excel-only AS/400 spool page-break detection patterns (strictly scoped to Excel export cleaning)
_EXCEL_OS_BANNER_RE = re.compile(r"^\s*\d{4}[A-Z0-9]{2,4}\s+V\d+R\d+M\d+\b", re.I)
_EXCEL_END_OF_LISTING_RE = re.compile(
    r"^\s*(?:\*\s*){2,}(?:E\s*N\s*D\s+O\s*F\s+(?:L\s*I\s*S\s*T\s*I\s*N\s*G|D\s*A\s*T\s*A|R\s*E\s*P\s*O\s*R\s*T|J\s*O\s*B\s+L\s*O\s*G|F\s*I\s*L\s*E|O\s*U\s*T\s*P\s*U\s*T)|A\s*K\s*H\s*I\s*R\s+L\s*A\s*P\s*O\s*R\s*A\s*N)(?:\s*\*)*\s*$",
    re.I,
)
_EXCEL_PAGE_NUM_END_RE = re.compile(
    r"(?:^\s*|\s{2,})(?:Page|Pag\.?|Hal(?:aman)?)\s*[:.#]?\s*\d+(?:\s*(?:/|of|dari)\s*\d+)?\s*$",
    re.I,
)
_EXCEL_PAGE_NUM_TAIL_RE = re.compile(
    r"(?:\b(?:Page|Pag\.?|Hal(?:aman)?)\s*[:.#]?\s*\d+(?:\s*(?:/|of|dari)\s*\d+)?)\s*$",
    re.I,
)
_EXCEL_FULL_RULE_RE = re.compile(r"^\s*[-_=*+]{5,}(?:\s+[-_=*+]{2,})*\s*$")
_EXCEL_SUPER_HDR_RE = re.compile(r"^\s*(?:[-_=]{2,}[A-Za-z0-9 %/#._-]{1,24}[-_=]{2,}\s*)+$")
_EXCEL_FOOTER_ONLY_RE = re.compile(
    r"^\s*(?:More\.\.\.|Bottom|Press\s+Enter\s+to\s+continue\.?|F3=Exit\b.*F12=Cancel\b.*)\s*$",
    re.I,
)
_EXCEL_DATE_TOKEN_RE = re.compile(r"\b\d{1,4}[/-]\d{1,2}[/-]\d{1,4}\b")
_EXCEL_TIME_TOKEN_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
_EXCEL_PAGE_TOKEN_RE = re.compile(
    r"\b(?:page|pag\.?|hal(?:aman)?)\s*[:.#]?\s*\d+(?:\s*(?:/|of|dari)\s*\d+)?\b",
    re.I,
)
_EXCEL_NUM_TOKEN_RE = re.compile(r"\b\d+\b")
_EXCEL_LINE_NO_COL_RE = re.compile(r"^(?:LINE_NO|LINE_NUM|ORDINAL_POSITION|ROW_NO|ROW_NUM|NO|SEQ)$", re.I)


def _normalize_as400_header_sig(line):
    """Builds a normalized adaptive kop/header signature from an AS/400 spool line,
    ignoring page numbers, dates, timestamps, and numeric counters. Returns '' if too short/generic."""
    s = str(line or "").strip()
    if not s:
        return ""
    s = _EXCEL_DATE_TOKEN_RE.sub("#DATE#", s)
    s = _EXCEL_TIME_TOKEN_RE.sub("#TIME#", s)
    s = _EXCEL_PAGE_TOKEN_RE.sub("#PAGE#", s)
    s = _EXCEL_NUM_TOKEN_RE.sub("#", s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    alpha_only = re.sub(r"#(?:date|time|page)#", "", s)
    if sum(1 for ch in alpha_only if ch.isalpha()) < 4:
        return ""
    return s


def _is_strong_as400_page_anchor(line):
    """Returns True if a line is an unmistakable IBM i spool page-break banner or footer."""
    ln = str(line or "")
    st = ln.strip()
    if not st:
        return False
    if _EXCEL_OS_BANNER_RE.match(ln) or _EXCEL_END_OF_LISTING_RE.match(ln):
        return True
    if _EXCEL_PAGE_NUM_END_RE.search(ln):
        return True
    return False


def _split_raw_lines_with_formfeed(raw_text, with_line_nos=False):
    """Splits raw spool text into [(line_rstrip, preceded_by_formfeed), ...] (or 3-tuples with 1-based orig_line_no)
    preserving \\f page-break boundaries and exact leading/internal spacing."""
    if not raw_text:
        return []
    txt = str(raw_text).replace("\r\n", "\n").replace("\r", "\n")
    if txt.endswith("\n"):
        txt = txt[:-1]
    out = []
    next_ff = False
    for line_no, raw_part in enumerate(txt.split("\n"), start=1):
        if "\f" in raw_part:
            segs = raw_part.split("\f")
            for idx, seg in enumerate(segs):
                had_ff = next_ff or (idx > 0)
                next_ff = False
                if idx == 0 and not seg.strip() and len(segs) > 1:
                    next_ff = True
                    continue
                if idx == len(segs) - 1 and not seg.strip() and len(segs) > 1:
                    next_ff = True
                    continue
                out.append((seg.rstrip(), had_ff, line_no) if with_line_nos else (seg.rstrip(), had_ff))
        else:
            out.append((raw_part.rstrip(), next_ff, line_no) if with_line_nos else (raw_part.rstrip(), next_ff))
            if raw_part.strip():
                next_ff = False
    return out


def clean_as400_excel_rows(columns, rows):
    """Conservatively cleans AS/400 spool page-break headers/footers from tabular rows ONLY for Excel (.xlsx) export.
    Normal database tables (SQL queries without AS/400 spool markers) pass through 100% untouched.
    Returns (cleaned_rows, removed_count)."""
    if not rows:
        return [], 0
    cols = list(columns or [])
    if not cols and isinstance(rows[0], dict):
        cols = list(rows[0].keys())
    if not cols:
        return list(rows), 0

    # Case 1: Single-line spool table (e.g. [TEXT] or [LINE_NO, TEXT] / [ORDINAL_POSITION, SPOOLED_DATA])
    text_col = None
    if len(cols) == 1:
        text_col = cols[0]
    elif len(cols) == 2 and _EXCEL_LINE_NO_COL_RE.match(str(cols[0]).strip()):
        text_col = cols[1]

    if text_col is not None:
        raw_lines = [("" if r.get(text_col) is None else str(r.get(text_col, ""))) for r in rows]
        has_anchor = any(("\f" in ln) or _is_strong_as400_page_anchor(ln) for ln in raw_lines)
        if not has_anchor:
            return list(rows), 0

        # Learn Page-1 kop/header signatures before the first body data block (up to first 15 non-empty lines)
        preamble_sigs = set()
        seen_first_anchor = False
        first_body_idx = 0
        non_empty_seen = 0
        for idx, ln in enumerate(raw_lines):
            st = ln.strip()
            if not st:
                continue
            non_empty_seen += 1
            if _is_strong_as400_page_anchor(ln) or _CL_KV_META_RE.match(ln) or _EXCEL_FULL_RULE_RE.match(ln) or _EXCEL_SUPER_HDR_RE.match(ln):
                seen_first_anchor = True
                sig = _normalize_as400_header_sig(ln)
                if sig:
                    preamble_sigs.add(sig)
                first_body_idx = idx + 1
            elif non_empty_seen <= 12 and not seen_first_anchor:
                sig = _normalize_as400_header_sig(ln)
                if sig:
                    preamble_sigs.add(sig)
                first_body_idx = idx + 1
            else:
                if non_empty_seen <= 14 and len(re.findall(r" {2,}", ln.strip())) >= 1 and not re.search(r"\d{4,}", st):
                    sig = _normalize_as400_header_sig(ln)
                    if sig:
                        preamble_sigs.add(sig)
                    first_body_idx = idx + 1
                break

        cleaned = []
        removed = 0
        pb_window = 0
        for idx, (r, raw_ln) in enumerate(zip(rows, raw_lines)):
            had_ff = "\f" in raw_ln
            ln = raw_ln.replace("\f", "").rstrip()
            st = ln.strip()
            if idx < first_body_idx:
                cleaned.append(r)
                continue
            if not st:
                if pb_window > 0:
                    removed += 1
                    continue
                cleaned.append(r)
                continue
            if _EXCEL_END_OF_LISTING_RE.match(ln) or _EXCEL_FOOTER_ONLY_RE.match(ln):
                removed += 1
                continue
            if _EXCEL_OS_BANNER_RE.match(ln):
                removed += 1
                pb_window = 7
                continue
            sig = _normalize_as400_header_sig(ln)
            if sig and sig in preamble_sigs:
                removed += 1
                if _EXCEL_PAGE_NUM_END_RE.search(ln) or had_ff:
                    pb_window = 7
                continue
            if _EXCEL_PAGE_NUM_END_RE.search(ln):
                lead_sp = len(ln) - len(ln.lstrip(" "))
                look_ahead_hit = any(
                    _EXCEL_OS_BANNER_RE.match(raw_lines[k].replace("\f", ""))
                    or _CL_KV_META_RE.match(raw_lines[k].replace("\f", ""))
                    or (_normalize_as400_header_sig(raw_lines[k].replace("\f", "")) in preamble_sigs)
                    for k in range(idx + 1, min(len(raw_lines), idx + 7))
                )
                if had_ff or pb_window > 0 or lead_sp >= 3 or look_ahead_hit:
                    removed += 1
                    pb_window = 7
                    continue
            if pb_window > 0:
                if _CL_KV_META_RE.match(ln) or _EXCEL_FULL_RULE_RE.match(ln) or _EXCEL_SUPER_HDR_RE.match(ln):
                    removed += 1
                    pb_window -= 1
                    continue
                pb_window = 0
            cleaned.append(r)
        return cleaned, removed

    # Case 2: Multi-column tabular rows (e.g. sliced CL table or SQL query result)
    norm_col_names = [re.sub(r"[^a-z0-9]+", "", str(c).lower()) for c in cols]
    cleaned = []
    removed = 0
    for r in rows:
        vals = [("" if r.get(c) is None else str(r.get(c, "")).strip()) for c in cols]
        non_empty = [v for v in vals if v]
        if not non_empty:
            cleaned.append(r)
            continue
        joined_sp = " ".join(non_empty)
        joined_tight = "".join(vals)

        # Rule 1: IBM i OS product/release banner (e.g. 5770SS1 V7R5M0 ...)
        if _EXCEL_OS_BANNER_RE.match(joined_sp) or _EXCEL_OS_BANNER_RE.match(joined_tight):
            removed += 1
            continue
        # Rule 2: End of listing / report footer (* * * END OF LISTING * * *)
        if _EXCEL_END_OF_LISTING_RE.match(joined_sp) or _EXCEL_END_OF_LISTING_RE.match(joined_tight):
            removed += 1
            continue
        # Rule 3: Pure separator row (all populated cells are dashes/equals/stars)
        if all(re.match(r"^[-_=*+]{2,}$", v) for v in non_empty):
            removed += 1
            continue
        # Rule 4: Repeated column header row inside data
        if len(cols) >= 2:
            hdr_matches = 0
            for ci, v in enumerate(vals):
                nv = re.sub(r"[^a-z0-9]+", "", v.lower())
                if nv and nv == norm_col_names[ci]:
                    hdr_matches += 1
            if hdr_matches >= max(2, int(len(cols) * 0.7 + 0.99)):
                removed += 1
                continue
        # Rule 5: Centered/sliced page-title banner (Col 1 empty & joined line ends with Page N / Hal N)
        # Example from DSPOBJD Page 2: ["", "", "Display Obj", "ect Descript", "ion - Basic Page 2"]
        if (not vals[0]) and (
            _EXCEL_PAGE_NUM_TAIL_RE.search(joined_sp) or _EXCEL_PAGE_NUM_TAIL_RE.search(joined_tight)
        ):
            removed += 1
            continue
        # Rule 6: Key-value dotted metadata banner spanning row (e.g. "Library . . . : LIBGTWDM3")
        if _CL_KV_META_RE.match(joined_sp) and (not vals[0] or " . . " in joined_sp or "..." in joined_sp):
            removed += 1
            continue
        # Rule 7: Standalone paging footer ("More...", "Bottom") when only 1 non-empty cell
        if len(non_empty) == 1 and _EXCEL_FOOTER_ONLY_RE.match(non_empty[0]):
            removed += 1
            continue
        cleaned.append(r)

    return cleaned, removed


def clean_as400_spool_text_lines(raw_text):
    """Removes AS/400 page-break kop/header/footer lines from free-text spool output while preserving 100%
    exact original leading & internal spacing on every remaining line.
    Returns (clean_text, clean_line_nos_set, removed_count)."""
    if not raw_text:
        return "", set(), 0
    txt = str(raw_text).replace("\r\n", "\n").replace("\r", "\n")
    if txt.endswith("\n"):
        txt = txt[:-1]
    raw_lines = txt.split("\n")
    rows_in = [{"LINE_NO": str(i), "TEXT": ln} for i, ln in enumerate(raw_lines, start=1)]
    cleaned_rows, removed = clean_as400_excel_rows(["LINE_NO", "TEXT"], rows_in)
    keep_nos = {int(r["LINE_NO"]) for r in cleaned_rows if str(r.get("LINE_NO", "")).isdigit()}
    clean_lines = [r["TEXT"].replace("\f", "") for r in cleaned_rows]
    return "\n".join(clean_lines), keep_nos, int(removed or 0)


def _extract_cl_kw_and_pos_args(args_str):
    """Parses IBM i CL command arguments into (keyword_dict_upper, positional_list) while respecting parentheses and quotes."""
    s = str(args_str or "").strip()
    tokens = []
    buf = []
    depth = 0
    in_quote = False
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == "'":
            buf.append(ch)
            if in_quote and i + 1 < n and s[i + 1] == "'":
                buf.append("'")
                i += 2
                continue
            in_quote = not in_quote
        elif not in_quote and ch == "(":
            depth += 1
            buf.append(ch)
        elif not in_quote and ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif not in_quote and depth == 0 and ch.isspace():
            if buf:
                tokens.append("".join(buf))
                buf = []
        else:
            buf.append(ch)
        i += 1
    if buf:
        tokens.append("".join(buf))

    kw_map = {}
    pos_args = []
    kw_re = re.compile(r"^([A-Za-z][A-Za-z0-9_]*)\((.*)\)$")
    for tok in tokens:
        m = kw_re.match(tok)
        if m:
            kw_map[m.group(1).upper()] = m.group(2).strip()
        else:
            pos_args.append(tok.strip())
    return kw_map, pos_args


def translate_interactive_cl_to_batch(cleaned_cmd, verb):
    """Translates IBM i interactive-only (*INTERACT) WRK* commands that IBM i blocks in SQL/batch QCMDEXC (CPD0031)
    into their official IBM i batch-safe printable equivalents so users can type WRKOBJ/WRKLIB/WRKUSRPRF/PDM/etc. directly."""
    v = str(verb or "").strip().upper()
    if v not in (
        "WRKOBJ", "WRKLIB", "WRKUSRPRF", "WRKOBJPDM", "WRKMBRPDM",
        "WRKLIBPDM", "WRKJOBD", "WRKMSGQ", "WRKDTAARA", "WRKAUTL",
    ):
        return None
    parts = str(cleaned_cmd or "").strip().split(None, 1)
    rest = parts[1] if len(parts) > 1 else ""
    kw, pos = _extract_cl_kw_and_pos_args(rest)

    if v == "WRKOBJ":
        obj = kw.get("OBJ") or (pos[0] if len(pos) >= 1 else "*LIBL/*ALL")
        objtype = kw.get("OBJTYPE") or (pos[1] if len(pos) >= 2 else "*ALL")
        detail = kw.get("DETAIL") or "*BASIC"
        output = kw.get("OUTPUT") or "*PRINT"
        return f"DSPOBJD OBJ({obj}) OBJTYPE({objtype}) DETAIL({detail}) OUTPUT({output})"

    if v in ("WRKLIB", "WRKLIBPDM"):
        lib = kw.get("LIB") or (pos[0] if len(pos) >= 1 else "*ALL")
        lib_u = lib.strip().upper()
        if lib_u in ("*LIBL", "*USRLIBL"):
            return "DSPLIBL OUTPUT(*PRINT)"
        return f"DSPOBJD OBJ(QSYS/{lib}) OBJTYPE(*LIB) DETAIL(*BASIC) OUTPUT(*PRINT)"

    if v == "WRKUSRPRF":
        usr = kw.get("USRPRF") or (pos[0] if len(pos) >= 1 else "*ALL")
        usr_u = usr.strip().upper()
        if "*" in usr_u:
            return f"DSPOBJD OBJ(QSYS/{usr}) OBJTYPE(*USRPRF) DETAIL(*BASIC) OUTPUT(*PRINT)"
        return f"DSPUSRPRF USRPRF({usr}) TYPE(*BASIC) OUTPUT(*PRINT)"

    if v == "WRKOBJPDM":
        lib = kw.get("LIB") or (pos[0] if len(pos) >= 1 else "*LIBL")
        obj = kw.get("OBJ") or (pos[1] if len(pos) >= 2 else "*ALL")
        objtype = kw.get("OBJTYPE") or (pos[2] if len(pos) >= 3 else "*ALL")
        obj_spec = obj if "/" in obj else f"{lib}/{obj}"
        return f"DSPOBJD OBJ({obj_spec}) OBJTYPE({objtype}) DETAIL(*BASIC) OUTPUT(*PRINT)"

    if v == "WRKMBRPDM":
        fspec = kw.get("FILE") or (pos[0] if len(pos) >= 1 else "")
        if fspec:
            return f"DSPFD FILE({fspec}) TYPE(*MBRLIST) OUTPUT(*PRINT)"

    if v == "WRKJOBD":
        jobd = kw.get("JOBD") or (pos[0] if len(pos) >= 1 else "*LIBL/*ALL")
        jobd_obj = jobd.rsplit("/", 1)[-1].strip().upper()
        if "*" in jobd_obj:
            return f"DSPOBJD OBJ({jobd}) OBJTYPE(*JOBD) DETAIL(*BASIC) OUTPUT(*PRINT)"
        return f"DSPJOBD JOBD({jobd}) OUTPUT(*PRINT)"

    if v == "WRKMSGQ":
        msgq = kw.get("MSGQ") or (pos[0] if len(pos) >= 1 else "*LIBL/*ALL")
        return f"DSPOBJD OBJ({msgq}) OBJTYPE(*MSGQ) DETAIL(*BASIC) OUTPUT(*PRINT)"

    if v == "WRKDTAARA":
        da = kw.get("DTAARA") or (pos[0] if len(pos) >= 1 else "*LIBL/*ALL")
        da_obj = da.rsplit("/", 1)[-1].strip().upper()
        if "*" in da_obj:
            return f"DSPOBJD OBJ({da}) OBJTYPE(*DTAARA) DETAIL(*BASIC) OUTPUT(*PRINT)"
        return f"DSPDTAARA DTAARA({da}) OUTPUT(*PRINT)"

    if v == "WRKAUTL":
        autl = kw.get("AUTL") or (pos[0] if len(pos) >= 1 else "*ALL")
        autl_u = autl.strip().upper()
        if "*" in autl_u:
            return f"DSPOBJD OBJ(QSYS/{autl}) OBJTYPE(*AUTL) DETAIL(*BASIC) OUTPUT(*PRINT)"
        return f"DSPAUTL AUTL({autl}) OUTPUT(*PRINT)"

    return None


def prepare_ibmi_cl_command(raw_cmd, vars_dict=None):
    """Interpolates variables, translates interactive-only commands (WRKOBJ/WRKLIB/WRKUSRPRF/PDM/WRKJOBD/WRKMSGQ/WRKDTAARA/WRKAUTL)
    to IBM i batch equivalents, and auto-appends OUTPUT(*PRINT) for batch-safe WRK*/DSP*/PRT* commands.
    Returns (cmd_to_run, orig_cmd, auto_print_added, verb)."""
    interp = interpolate_text(str(raw_cmd or ""), vars_dict or {})
    cleaned = " ".join(interp.replace("\r\n", " ").replace("\n", " ").split()).strip()
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    if not cleaned:
        return "", "", False, ""

    first_tok = cleaned.split()[0].strip()
    if "/" in first_tok and not first_tok.startswith("/"):
        verb = first_tok.rsplit("/", 1)[-1].upper()
    else:
        verb = first_tok.upper()
    verb = re.sub(r"[^A-Z0-9_$#@]", "", verb)

    translated = translate_interactive_cl_to_batch(cleaned, verb)
    if translated:
        return translated, cleaned, False, verb

    auto_print = False
    cmd_run = cleaned
    if (
        verb
        and verb[:3] in ("WRK", "DSP", "PRT")
        and verb not in _CL_NON_PRINT_VERBS
        and not _CL_OUTPUT_KW_RE.search(cleaned)
    ):
        cmd_run = f"{cleaned} OUTPUT(*PRINT)"
        auto_print = True

    return cmd_run, cleaned, auto_print, verb


def _normalize_cl_col_name(raw_hdr, used_names, idx):
    s = str(raw_hdr or "").strip()
    s = s.replace("%", "_PCT").replace("#", "_NO").replace("/", "_")
    s = re.sub(r"[^A-Za-z0-9_]+", "_", s).strip("_").upper()
    if not s or s[0].isdigit():
        s = f"COL_{idx}"
    base = s
    n = 2
    while s in used_names:
        s = f"{base}_{n}"
        n += 1
    used_names.add(s)
    return s


def _strip_cl_spool_chrome(raw_text):
    """Strips IBM i page banners, formfeeds, and END OF LISTING footers while preserving exact column alignment."""
    if not raw_text:
        return []
    out = []
    for raw_ln in str(raw_text).replace("\r\n", "\n").replace("\r", "\n").replace("\f", "\n").split("\n"):
        ln = raw_ln.rstrip()
        if not ln.strip():
            out.append("")
            continue
        if _CL_PAGE_BANNER_RE.match(ln):
            continue
        out.append(ln)
    return out


def _detect_header_slices_from_dashes(lines):
    """Strategy 1: Detects table header right above a dashed/underlined separator line."""
    for idx in range(1, len(lines)):
        sep = lines[idx]
        if not _CL_SEP_LINE_RE.match(sep):
            continue
        hdr = lines[idx - 1]
        if not hdr.strip() or _CL_KV_META_RE.match(hdr):
            continue
        spans = [(m.start(), m.end()) for m in re.finditer(r"[-_=]{2,}", sep)]
        if len(spans) < 2:
            continue
        cols_meta = []
        used = set()
        for ci, (s0, s1) in enumerate(spans):
            nxt_start = spans[ci + 1][0] if ci + 1 < len(spans) else None
            raw_h = hdr[s0:nxt_start].strip() if nxt_start is not None else hdr[s0:].strip()
            if not raw_h:
                raw_h = hdr[s0:s1].strip()
            cn = _normalize_cl_col_name(raw_h, used, ci + 1)
            cols_meta.append((cn, s0, nxt_start))
        return idx, idx - 1, cols_meta
    return None


def _detect_header_slices_fixed_width(lines):
    """Strategy 2: Detects classic IBM i fixed-width headers (DSPOBJD, WRKSBSJOB, WRKACTJOB, DSPLIB, WRKSPLF, etc.)."""
    best = None
    scan_limit = min(len(lines), 45)
    for idx in range(scan_limit):
        ln = lines[idx]
        st = ln.strip()
        if not st or len(st) < 10:
            continue
        if _CL_KV_META_RE.match(ln) or _CL_SEP_LINE_RE.match(ln):
            continue
        # Find non-empty header chunks separated by >= 2 spaces
        chunks = []
        pos = 0
        for m in re.finditer(r" {2,}", ln):
            seg = ln[pos:m.start()]
            if seg.strip():
                lead_sp = len(seg) - len(seg.lstrip(" "))
                chunks.append((pos + lead_sp, pos + len(seg.rstrip(" ")), seg.strip()))
            pos = m.end()
        tail = ln[pos:]
        if tail.strip():
            lead_sp = len(tail) - len(tail.lstrip(" "))
            chunks.append((pos + lead_sp, pos + len(tail.rstrip(" ")), tail.strip()))
        if len(chunks) < 2 or len(chunks) > 16:
            continue
        # Reject lines that look like data rows (mostly numbers/dates or colon key-value pairs)
        if any(":" in c[2] and not c[2].endswith(":") for c in chunks):
            continue
        alpha_chunks = sum(1 for c in chunks if re.search(r"[A-Za-z]", c[2]))
        if alpha_chunks < len(chunks):
            continue
        if any(len(c[2]) > 32 for c in chunks):
            continue
        # Reject lines with typical data values like *FILE, *PGM, *LIB, *USRPRF, *ALL
        if any(c[2].startswith("*") for c in chunks):
            continue

        # Build initial column slices and test alignment on following non-empty lines
        data_sample = []
        for j in range(idx + 1, min(len(lines), idx + 35)):
            dl = lines[j]
            if not dl.strip():
                continue
            if dl.strip() == st:
                continue
            if _CL_KV_META_RE.match(dl):
                continue
            if _CL_SEP_LINE_RE.match(dl):
                continue
            data_sample.append(dl)
            if len(data_sample) >= 12:
                break
        if not data_sample:
            continue

        # Compute column boundaries: start at chunk start (with right-align slack for numeric headers like CPU % / Size)
        bounds = []
        for ci, (c0, c1, label) in enumerate(chunks):
            s_col = 0 if ci == 0 else c0
            if ci > 0:
                prev_end = chunks[ci - 1][1]
                # If a right-aligned column's values extend slightly left into the gutter between prev_end and c0,
                # pick the cleanest whitespace gutter column between prev_end and c0
                if c0 - prev_end >= 2:
                    gutter_best = c0
                    min_nonsp = 999999
                    for col_pos in range(prev_end + 1, c0 + 1):
                        nonsp = sum(1 for dl in data_sample if col_pos < len(dl) and dl[col_pos] != " ")
                        if nonsp < min_nonsp or (nonsp == min_nonsp and col_pos > gutter_best):
                            min_nonsp = nonsp
                            gutter_best = col_pos
                    s_col = gutter_best
            bounds.append(s_col)

        cols_meta = []
        used = set()
        for ci, (c0, c1, label) in enumerate(chunks):
            s0 = bounds[ci]
            s1 = bounds[ci + 1] if ci + 1 < len(bounds) else None
            cn = _normalize_cl_col_name(label, used, ci + 1)
            cols_meta.append((cn, s0, s1))

        # Score how cleanly data_sample fills >= 2 columns without cutting words mid-token
        multi_col_rows = 0
        cut_penalties = 0
        for dl in data_sample:
            filled = 0
            for ci, (cn, s0, s1) in enumerate(cols_meta):
                val = (dl[s0:s1] if s1 is not None else dl[s0:]).strip()
                if val:
                    filled += 1
                if ci > 0 and s0 > 0 and s0 < len(dl) and dl[s0 - 1] != " " and dl[s0] != " ":
                    cut_penalties += 1
            if filled >= 2:
                multi_col_rows += 1

        ratio = multi_col_rows / max(1, len(data_sample))
        if ratio < 0.6:
            continue
        score = (multi_col_rows * 10) + (len(chunks) * 4) - (cut_penalties * 6) - (idx * 0.2)
        if best is None or score > best[0]:
            best = (score, idx, idx, cols_meta)

    if best is None:
        return None
    return best[1], best[2], best[3]


def parse_ibmi_cl_output_table(raw_text, max_rows=5000, clean_page_breaks=False):
    """Automatically detects if IBM i CL spool/text output is a structured fixed-width table.
    When clean_page_breaks=True (used for Excel .xlsx export and CL_CLEAN_* variables), learns Page-1 kop/header
    signatures and strips all IBM i mid-report page-break blocks (titles ending in Page N, OS banners,
    formfeed header blocks, dotted metadata with or without colon, super-headers, separators, repeated headers,
    and footers) while preserving 100% exact verbatim fixed-width spacing on every kept line.
    Returns dict: {is_table, columns, rows, row_count, header_text, header_raw_line, row_raw_lines,
                   row_line_nos, clean_text, clean_line_nos, cleaned_page_rows}."""
    empty_res = {
        "is_table": False,
        "columns": [],
        "rows": [],
        "row_count": 0,
        "header_text": "",
        "header_raw_line": "",
        "row_raw_lines": [],
        "row_line_nos": [],
        "clean_text": "",
        "clean_line_nos": set(),
        "cleaned_page_rows": 0,
    }
    lines = _strip_cl_spool_chrome(raw_text)
    if not any(ln.strip() for ln in lines):
        return empty_res

    det = _detect_header_slices_from_dashes(lines)
    if det is None:
        det = _detect_header_slices_fixed_width(lines)
    if det is None:
        return empty_res

    data_start_anchor, hdr_idx, cols_meta = det
    hdr_norm = lines[hdr_idx].strip()
    col_names = [c[0] for c in cols_meta]
    rows = []
    row_raw_lines = []
    row_line_nos = []
    multi_rows = 0
    max_r = int(max_rows or 0)
    cleaned_page_rows = 0

    raw_triples = _split_raw_lines_with_formfeed(raw_text, with_line_nos=True)
    raw_hdr_idx = -1
    for ri, (rln, _ff, _lno) in enumerate(raw_triples):
        if rln.strip() == hdr_norm:
            raw_hdr_idx = ri
            break
    if raw_hdr_idx < 0:
        raw_triples = [(ln, False, i + 1) for i, ln in enumerate(lines)]
        raw_hdr_idx = hdr_idx
        raw_anchor_idx = data_start_anchor
    else:
        raw_anchor_idx = raw_hdr_idx
        if data_start_anchor > hdr_idx:
            for ri in range(raw_hdr_idx + 1, min(len(raw_triples), raw_hdr_idx + 4)):
                if _CL_SEP_LINE_RE.match(raw_triples[ri][0]) or _EXCEL_FULL_RULE_RE.match(raw_triples[ri][0]):
                    raw_anchor_idx = ri
                    break

    hdr_raw_line = raw_triples[raw_hdr_idx][0] if 0 <= raw_hdr_idx < len(raw_triples) else lines[hdr_idx]
    hdr_orig_line_no = raw_triples[raw_hdr_idx][2] if 0 <= raw_hdr_idx < len(raw_triples) else (hdr_idx + 1)
    body_triples = raw_triples[raw_anchor_idx + 1:]

    if not clean_page_breaks:
        for ln, _ff, orig_lno in body_triples:
            st = ln.strip()
            if not st:
                continue
            if st == hdr_norm or _CL_SEP_LINE_RE.match(ln) or _CL_PAGE_BANNER_RE.match(ln):
                continue
            if _CL_KV_META_RE.match(ln):
                continue
            # Stop or skip summary footer lines like "Total . . . :"
            if re.match(r"^(?:Total|More\.\.\.|Bottom)\b", st, re.I) and len(st.split()) <= 3:
                continue
            row_obj = {}
            filled = 0
            for cn, s0, s1 in cols_meta:
                seg = ln[s0:s1] if s1 is not None else ln[s0:]
                val = seg.strip()
                row_obj[cn] = val
                if val:
                    filled += 1
            if filled == 0:
                continue
            if filled >= 2:
                multi_rows += 1
            rows.append(row_obj)
            row_raw_lines.append(ln)
            row_line_nos.append(int(orig_lno))
            if max_r > 0 and len(rows) >= max_r:
                break
    else:
        # Deep AS/400 page-break cleaner using full raw spool structure (preserving \f & Page-1 kop)
        # 1) Adaptive Page-1 kop/preamble learning: collect normalized signatures of ALL lines above Page-1 header
        preamble_sigs = set()
        for rln, _ff, _lno in raw_triples[:raw_hdr_idx]:
            sig = _normalize_as400_header_sig(rln)
            if sig:
                preamble_sigs.add(sig)
        hdr_sig = _normalize_as400_header_sig(hdr_norm)

        n_body = len(body_triples)
        skip_until_idx = -1
        pb_window = 0

        def _find_upcoming_hdr_idx(start_i, max_non_empty=8):
            seen_ne = 0
            for k in range(start_i, n_body):
                kst = body_triples[k][0].strip()
                if not kst:
                    continue
                seen_ne += 1
                if kst == hdr_norm or (hdr_sig and _normalize_as400_header_sig(kst) == hdr_sig):
                    return k
                if seen_ne >= max_non_empty:
                    break
            return -1

        def _has_upcoming_pb_marker(start_i, max_non_empty=6):
            seen_ne = 0
            for k in range(start_i, n_body):
                kln = body_triples[k][0]
                kst = kln.strip()
                if not kst:
                    continue
                seen_ne += 1
                if (
                    kst == hdr_norm
                    or _EXCEL_OS_BANNER_RE.match(kln)
                    or _CL_KV_META_RE.match(kln)
                    or _CL_SEP_LINE_RE.match(kln)
                    or _EXCEL_FULL_RULE_RE.match(kln)
                    or _EXCEL_SUPER_HDR_RE.match(kln)
                    or (_normalize_as400_header_sig(kln) in preamble_sigs)
                ):
                    return True
                if seen_ne >= max_non_empty:
                    break
            return False

        for bi, (ln, had_ff, orig_lno) in enumerate(body_triples):
            if bi <= skip_until_idx:
                if ln.strip():
                    cleaned_page_rows += 1
                continue
            st = ln.strip()
            if not st:
                continue

            # Formfeed (\f) followed within <= 8 non-empty lines by repeated column header -> skip entire page kop block!
            if had_ff:
                uh = _find_upcoming_hdr_idx(bi, max_non_empty=8)
                if uh >= bi:
                    skip_until_idx = uh
                    if uh + 1 < n_body and (_CL_SEP_LINE_RE.match(body_triples[uh + 1][0]) or _EXCEL_FULL_RULE_RE.match(body_triples[uh + 1][0])):
                        skip_until_idx = uh + 1
                    cleaned_page_rows += 1
                    pb_window = 0
                    continue

            # Exact repeated column header or separator or super-header
            if st == hdr_norm or (hdr_sig and _normalize_as400_header_sig(st) == hdr_sig):
                cleaned_page_rows += 1
                pb_window = 0
                continue
            if _CL_SEP_LINE_RE.match(ln) or _EXCEL_FULL_RULE_RE.match(ln) or _EXCEL_SUPER_HDR_RE.match(ln):
                cleaned_page_rows += 1
                continue

            # Official IBM i OS banner / End of Listing / paging footers
            if _EXCEL_OS_BANNER_RE.match(ln):
                cleaned_page_rows += 1
                uh = _find_upcoming_hdr_idx(bi + 1, max_non_empty=8)
                if uh > bi:
                    skip_until_idx = uh
                    if uh + 1 < n_body and (_CL_SEP_LINE_RE.match(body_triples[uh + 1][0]) or _EXCEL_FULL_RULE_RE.match(body_triples[uh + 1][0])):
                        skip_until_idx = uh + 1
                else:
                    pb_window = 6
                continue
            if _CL_PAGE_BANNER_RE.match(ln) or _EXCEL_END_OF_LISTING_RE.match(ln) or _EXCEL_FOOTER_ONLY_RE.match(ln):
                cleaned_page_rows += 1
                continue
            if _CL_KV_META_RE.match(ln):
                cleaned_page_rows += 1
                continue
            if re.match(r"^(?:Total|More\.\.\.|Bottom)\b", st, re.I) and len(st.split()) <= 3:
                cleaned_page_rows += 1
                continue

            # Adaptive Page-1 kop/preamble signature match (catches custom RPG/COBOL/IBM i report titles on Page 2+)
            sig = _normalize_as400_header_sig(ln)
            if sig and sig in preamble_sigs:
                cleaned_page_rows += 1
                uh = _find_upcoming_hdr_idx(bi + 1, max_non_empty=8)
                if uh > bi:
                    skip_until_idx = uh
                    if uh + 1 < n_body and (_CL_SEP_LINE_RE.match(body_triples[uh + 1][0]) or _EXCEL_FULL_RULE_RE.match(body_triples[uh + 1][0])):
                        skip_until_idx = uh + 1
                elif _EXCEL_PAGE_NUM_END_RE.search(ln):
                    pb_window = 6
                continue

            # Right-aligned "Page N" / "Hal N" banner with conservative structural safety guard
            if _EXCEL_PAGE_NUM_END_RE.search(ln):
                lead_sp = len(ln) - len(ln.lstrip(" "))
                first_col_empty = not (ln[cols_meta[0][1]:cols_meta[0][2]].strip() if cols_meta[0][2] is not None else ln[cols_meta[0][1]:].strip())
                if had_ff or pb_window > 0 or lead_sp >= 3 or first_col_empty or _has_upcoming_pb_marker(bi + 1, max_non_empty=6):
                    cleaned_page_rows += 1
                    uh = _find_upcoming_hdr_idx(bi + 1, max_non_empty=8)
                    if uh > bi:
                        skip_until_idx = uh
                        if uh + 1 < n_body and (_CL_SEP_LINE_RE.match(body_triples[uh + 1][0]) or _EXCEL_FULL_RULE_RE.match(body_triples[uh + 1][0])):
                            skip_until_idx = uh + 1
                    else:
                        pb_window = 6
                    continue

            # Active post-banner kop window (only skips metadata/centered sub-titles, never full data rows)
            if pb_window > 0:
                pb_window -= 1
                first_col_val = (ln[cols_meta[0][1]:cols_meta[0][2]].strip() if cols_meta[0][2] is not None else ln[cols_meta[0][1]:].strip())
                if not first_col_val and _has_upcoming_pb_marker(bi + 1, max_non_empty=4):
                    cleaned_page_rows += 1
                    continue
                pb_window = 0

            row_obj = {}
            filled = 0
            for cn, s0, s1 in cols_meta:
                seg = ln[s0:s1] if s1 is not None else ln[s0:]
                val = seg.strip()
                row_obj[cn] = val
                if val:
                    filled += 1
            if filled == 0:
                continue
            if filled >= 2:
                multi_rows += 1
            rows.append(row_obj)
            row_raw_lines.append(ln)
            row_line_nos.append(int(orig_lno))
            if max_r > 0 and len(rows) >= max_r:
                break

    if not rows or (multi_rows / len(rows)) < 0.55:
        return empty_res

    clean_line_nos = {int(hdr_orig_line_no)} | set(row_line_nos)
    clean_text = "\n".join([hdr_raw_line] + row_raw_lines)

    return {
        "is_table": True,
        "columns": col_names,
        "rows": rows,
        "row_count": len(rows),
        "header_text": hdr_norm,
        "header_raw_line": hdr_raw_line,
        "row_raw_lines": row_raw_lines,
        "row_line_nos": row_line_nos,
        "clean_text": clean_text,
        "clean_line_nos": clean_line_nos,
        "cleaned_page_rows": cleaned_page_rows,
    }


def parse_ibmi_joblog_table(joblog_rows=None, raw_text=""):
    """Normalizes IBM i Job Log (either from QSYS2.JOBLOG_INFO rows or DSPJOBLOG/error text) into structured table + plain text.
    Returns (columns, rows, plain_text, last_msg_id, last_msg_text)."""
    cols = ["MSG_ID", "TYPE", "SEV", "TIME", "FROM_PGM", "MESSAGE", "DETAIL"]
    norm_rows = []
    _internal_markers = (
        "RPACMDTMP", "RPASPLLS", "QPDSPJOB",
        "SPOOLED_FILE_DATA", "SPOOLED_FILE_INFO", "JOBLOG_INFO",
    )
    if isinstance(joblog_rows, list) and joblog_rows:
        for r in joblog_rows:
            if not isinstance(r, dict):
                continue
            mid = str(r.get("MESSAGE_ID") or r.get("MSG_ID") or "").strip()
            mtype = str(r.get("MESSAGE_TYPE") or r.get("TYPE") or "").strip()
            sev = str(r.get("SEVERITY") if r.get("SEVERITY") is not None else (r.get("SEV") or "")).strip()
            ts = str(r.get("MSG_TIME") or r.get("MESSAGE_TIMESTAMP") or r.get("TIME") or "").strip()
            pgm = str(r.get("FROM_PROGRAM") or r.get("FROM_PGM") or "").strip()
            txt = str(r.get("MESSAGE_TEXT") or r.get("MESSAGE") or "").strip()
            dtl = str(r.get("MESSAGE_SECOND_LEVEL_TEXT") or r.get("DETAIL") or "").strip()
            combo_u = f"{txt} {dtl}".upper()
            if any(mk in combo_u for mk in _internal_markers):
                continue
            if not (mid or txt):
                continue
            norm_rows.append({
                "MSG_ID": mid,
                "TYPE": mtype,
                "SEV": sev,
                "TIME": ts,
                "FROM_PGM": pgm,
                "MESSAGE": txt,
                "DETAIL": dtl,
            })

    if not norm_rows and raw_text:
        dsp_re = re.compile(
            r"^\s*([A-Z]{3}[0-9A-F]{4})\s+(Escape|Diagnostic|Completion|Information|Informational|Request|Inquiry|Notify|Reply)\s+(\d{1,2})\s+(\S+\s+\S+)\s+(\S+)(.*)$",
            re.I,
        )
        cur = None
        for ln in _strip_cl_spool_chrome(raw_text):
            st = ln.strip()
            if not st:
                continue
            m_dsp = dsp_re.match(ln)
            if m_dsp:
                cur = {
                    "MSG_ID": m_dsp.group(1).upper(),
                    "TYPE": m_dsp.group(2).upper(),
                    "SEV": m_dsp.group(3),
                    "TIME": m_dsp.group(4).strip(),
                    "FROM_PGM": m_dsp.group(5).strip(),
                    "MESSAGE": "",
                    "DETAIL": "",
                }
                norm_rows.append(cur)
                continue
            if cur is not None:
                if re.match(r"^Message\s*\.\s*\.\s*\.\s*:", st, re.I):
                    cur["MESSAGE"] = re.sub(r"^Message\s*\.\s*\.\s*\.\s*:\s*", "", st, flags=re.I).strip()
                elif re.match(r"^(?:Cause|Recovery)\s*\.\s*\.\s*\.\s*:", st, re.I):
                    cur["DETAIL"] = (cur["DETAIL"] + " " + st).strip()
                elif not cur["MESSAGE"] and not re.match(r"^(?:From|To)\s+(?:module|procedure|statement|program)", st, re.I):
                    cur["MESSAGE"] = st
                continue
            m_id = _CL_MSG_ID_RE.search(st)
            if m_id:
                norm_rows.append({
                    "MSG_ID": m_id.group(1).upper(),
                    "TYPE": "DIAGNOSTIC",
                    "SEV": "",
                    "TIME": "",
                    "FROM_PGM": "",
                    "MESSAGE": st,
                    "DETAIL": "",
                })

    text_lines = []
    for r in norm_rows:
        tag = f"[{r['MSG_ID']}]" if r["MSG_ID"] else "[LOG]"
        t_part = f" ({r['TYPE']}" + (f" SEV={r['SEV']}" if r["SEV"] else "") + ")" if r["TYPE"] else ""
        msg_part = r["MESSAGE"] or r["DETAIL"]
        text_lines.append(f"{tag}{t_part} {msg_part}".strip())
    plain_text = "\n".join(text_lines) if text_lines else str(raw_text or "").strip()

    # Pick the most informative message (prefer Escape/Diagnostic/Completion over Request)
    last_id, last_msg = "", ""
    for r in reversed(norm_rows):
        if r["TYPE"].upper() in ("ESCAPE", "DIAGNOSTIC", "COMPLETION", "INFORMATIONAL", "INFORMATION"):
            last_id = r["MSG_ID"]
            last_msg = r["MESSAGE"] or r["DETAIL"]
            break
    if not last_msg and norm_rows:
        last_id = norm_rows[-1]["MSG_ID"]
        last_msg = norm_rows[-1]["MESSAGE"] or norm_rows[-1]["DETAIL"]
    if not last_id and raw_text:
        m_fb = _CL_MSG_ID_RE.search(str(raw_text))
        if m_fb:
            last_id = m_fb.group(1).upper()
        last_msg = str(raw_text).strip().splitlines()[0] if str(raw_text).strip() else ""

    return cols, norm_rows, plain_text, last_id, last_msg


def _run_qcmdexc_on_session(sess, cmd_str):
    """Runs a CL command safely via parameterized QSYS2.QCMDEXC(?) with universal QSYS.QCMDEXC(?, len) fallback."""
    cmd_s = str(cmd_str or "")
    res = sess.modify([{"sql": "CALL QSYS2.QCMDEXC(?)", "params": [cmd_s]}], use_tx=False, dry_run=False)
    if res.get("ok"):
        return res
    err_u = str(res.get("err") or res.get("error") or "").upper()
    st_u = str(res.get("sqlstate") or "").upper()
    if any(tok in err_u for tok in ("SQL0204", "SQL0440", "QCMDEXC IN QSYS2 NOT FOUND")) or st_u in ("42704", "42884"):
        # Pure integer length literal avoids SQL0104/SQL0440 on older DB2 drivers that reject CAST(? AS DECIMAL) in CALL
        cmd_len_lit = f"{len(cmd_s):010d}.00000"
        res2 = sess.modify(
            [{"sql": f"CALL QSYS.QCMDEXC(?, {cmd_len_lit})", "params": [cmd_s]}],
            use_tx=False,
            dry_run=False,
        )
        return res2
    return res


def _parse_dspjob_splf_lines(lines):
    """Parses IBM i DSPJOB JOB(*) OPTION(*SPLF) OUTPUT(*PRINT) (QPDSPJOB) listing into [{name, num, job}]
    while ignoring QPDSPJOB itself."""
    out = []
    seen = set()
    clean_lines = _strip_cl_spool_chrome("\n".join(lines or []))

    # Strategy A: Use fixed-width table parser when QPDSPJOB has clear headers (File ... File Nbr / Seq / Number)
    tbl = parse_ibmi_cl_output_table("\n".join(clean_lines), max_rows=500)
    if tbl.get("is_table") and tbl.get("rows"):
        cols_u = [c.upper() for c in (tbl.get("columns") or [])]
        file_col = next((c for c in cols_u if c in ("FILE", "SPOOLED_FILE", "SPOOLED_FILE_NAME")), "")
        num_col = next(
            (c for c in cols_u if c in ("FILE_NBR", "SPLF_NBR", "SPOOLED_FILE_NUMBER", "FILE_NUMBER", "NBR", "SEQ")),
            "",
        )
        if file_col and num_col:
            for rw in tbl["rows"]:
                nm = str(rw.get(file_col, "") or "").strip().upper()
                fnum = str(rw.get(num_col, "") or "").strip()
                if nm and nm != "QPDSPJOB" and _CL_SAFE_SPLF_NAME_RE.match(nm) and fnum.isdigit():
                    key = (nm, fnum)
                    if key not in seen:
                        seen.add(key)
                        out.append({"name": nm, "num": fnum, "job": "*"})
            if out:
                return out

    # Strategy B: Direct line regex fallback for standard IBM i QPDSPJOB lines
    # Format examples:
    #   QPRTOBJD   HEND       QPRINT     ...  RDY     1        1      *STD      5      2
    #   QPJOBLOG   MYUSER     123456     1    QEZJOBLOG ...
    splf_line_re = re.compile(
        r"^\s*([A-Z@#$][A-Z0-9_$#@]{0,9})\s+([A-Z@#$][A-Z0-9_$#@]{0,9})\s+(.+)$"
    )
    skip_words = {"FILE", "OPT", "JOB", "USER", "DEVICE", "QUEUE", "TOTAL", "STATUS", "DISPLAY", "SPOOLED"}
    for ln in clean_lines:
        st = ln.strip()
        if not st or _CL_KV_META_RE.match(ln) or _CL_SEP_LINE_RE.match(ln):
            continue
        m = splf_line_re.match(ln)
        if not m:
            continue
        nm = m.group(1).upper()
        if nm in skip_words or nm == "QPDSPJOB":
            continue
        toks = m.group(3).split()
        # Look for an IBM i spool status token (RDY/OPN/CLO/HLD/SAV/WRT/PRT/PND/SND/DFR/MSW) to confirm this is a spool row
        has_status = any(t.upper() in ("RDY", "OPN", "CLO", "HLD", "SAV", "WRT", "PRT", "PND", "SND", "DFR", "MSW") for t in toks)
        if not has_status:
            continue
        # File Number is typically the last pure-integer token on classic DSPJOB OPTION(*SPLF) lines
        # (skipping any trailing Creation Date/Time tokens containing '/' or ':'), or the seq integer right after a 6-digit job number
        fnum = ""
        for ti, tk in enumerate(toks):
            if len(tk) == 6 and tk.isdigit() and ti + 1 < len(toks) and toks[ti + 1].isdigit():
                fnum = toks[ti + 1]
                break
        if not fnum:
            for tk in reversed(toks):
                if tk.isdigit() and 1 <= len(tk) <= 6:
                    fnum = tk
                    break
        if fnum and fnum.isdigit():
            key = (nm, fnum)
            if key not in seen:
                seen.add(key)
                out.append({"name": nm, "num": fnum, "job": "*"})
    return out


def _list_current_job_spools_via_dspjob(sess):
    """Universal instant fallback (<50ms, strictly current JOB(*) only, ZERO system-wide scan) for IBM i 7.3 and earlier
    that do not have QSYS2.SPOOLED_FILE_INFO. Uses DSPJOB JOB(*) OPTION(*SPLF) OUTPUT(*PRINT) -> CPYSPLF -> QTEMP."""
    r_dsp = _run_qcmdexc_on_session(sess, "DSPJOB JOB(*) OPTION(*SPLF) OUTPUT(*PRINT)")
    if not r_dsp.get("ok"):
        return False, []
    _run_qcmdexc_on_session(sess, "CRTPF FILE(QTEMP/RPASPLLS) RCDLEN(160) MAXMBRS(*NOMAX) SIZE(*NOMAX)")
    r_cpy = _run_qcmdexc_on_session(
        sess,
        "CPYSPLF FILE(QPDSPJOB) TOFILE(QTEMP/RPASPLLS) JOB(*) SPLNBR(*LAST) MBROPT(*REPLACE)",
    )
    lines = []
    if r_cpy.get("ok"):
        for sel_q in ("SELECT RPASPLLS FROM QTEMP.RPASPLLS", "SELECT RPASPLLS FROM QTEMP/RPASPLLS"):
            rq = sess.query(sel_q, max_rows=1000)
            if rq.get("ok"):
                cols_q = rq.get("columns") or []
                ck = cols_q[0] if cols_q else "RPASPLLS"
                lines = [str(rw.get(ck, "") or "") for rw in (rq.get("rows") or [])]
                break
    # Always delete the temporary QPDSPJOB spool and clear QTEMP/RPASPLLS so the job stays clean
    try:
        _run_qcmdexc_on_session(sess, "DLTSPLF FILE(QPDSPJOB) JOB(*) SPLNBR(*LAST)")
    except Exception:
        pass
    try:
        _run_qcmdexc_on_session(sess, "CLRPFM FILE(QTEMP/RPASPLLS)")
    except Exception:
        pass
    if not r_cpy.get("ok"):
        return False, []
    return True, _parse_dspjob_splf_lines(lines)


def _list_current_job_spools(sess):
    """Lists recent spool files owned by the current IBM i user (captures BOTH <job>/USER/QPRTJOB spools created by
    swapped-user QZDASOINIT ODBC/JDBC sessions AND direct current-job spools) with ZERO system-wide output queue scans.
    Method 1A: QSYS2.SPOOLED_FILE_INFO(USER_NAME => '*CURRENT', STARTING_TIMESTAMP => CURRENT_TIMESTAMP - 10 MINUTES)
    Method 1B: QSYS2.SPOOLED_FILE_INFO(USER_NAME => '*CURRENT') FETCH FIRST 200 ROWS ONLY (fallback if STARTING_TIMESTAMP unsupported)
    Method 1C: QSYS2.SPOOLED_FILE_INFO(JOB_NAME => '*')
    Method 2: Universal instant DSPJOB JOB(*) OPTION(*SPLF) OUTPUT(*PRINT) -> QTEMP/RPASPLLS fallback (IBM i V5R4-7.3)."""
    queries = (
        (
            "SELECT SPOOLED_FILE_NAME, SPOOLED_FILE_NUMBER, QUALIFIED_JOB_NAME "
            "FROM TABLE(QSYS2.SPOOLED_FILE_INFO("
            "USER_NAME => '*CURRENT', "
            "STARTING_TIMESTAMP => CURRENT_TIMESTAMP - 10 MINUTES"
            ")) ORDER BY CREATION_TIMESTAMP, SPOOLED_FILE_NUMBER",
            500,
        ),
        (
            "SELECT SPOOLED_FILE_NAME, SPOOLED_FILE_NUMBER, QUALIFIED_JOB_NAME "
            "FROM TABLE(QSYS2.SPOOLED_FILE_INFO(USER_NAME => '*CURRENT')) "
            "ORDER BY CREATION_TIMESTAMP DESC FETCH FIRST 200 ROWS ONLY",
            200,
        ),
        (
            "SELECT SPOOLED_FILE_NAME, SPOOLED_FILE_NUMBER, QUALIFIED_JOB_NAME "
            "FROM TABLE(QSYS2.SPOOLED_FILE_INFO(JOB_NAME => '*')) "
            "ORDER BY SPOOLED_FILE_NUMBER",
            500,
        ),
    )
    for sql_q, m_rows in queries:
        r1 = sess.query(sql_q, max_rows=m_rows)
        if r1.get("ok"):
            out = []
            for row in (r1.get("rows") or []):
                nm = str(row.get("SPOOLED_FILE_NAME") or "").strip().upper()
                fnum = str(row.get("SPOOLED_FILE_NUMBER") or row.get("FILE_NUMBER") or "").strip()
                jnm = str(row.get("QUALIFIED_JOB_NAME") or row.get("JOB_NAME") or "*").strip()
                if nm and nm != "QPDSPJOB" and fnum:
                    out.append({"name": nm, "num": fnum, "job": jnm or "*"})
            return True, out
        # If SPOOLED_FILE_INFO table function does not exist on this IBM i (SQL0204), skip directly to DSPJOB fallback
        err_u = str(r1.get("error") or r1.get("err") or "").upper()
        if "SQL0204" in err_u or str(r1.get("sqlstate") or "").strip() == "42704":
            break

    # Instant strictly-job-scoped fallback (NEVER performs a system-wide output queue scan!)
    return _list_current_job_spools_via_dspjob(sess)


def _read_single_spool_lines(sess, splf_info, max_lines=5000, diag_errors=None):
    """Reads all lines of an IBM i spool file via SYSTOOLS.SPOOLED_FILE_DATA with CPYSPLF->QTEMP fallback.
    Supports qualified QPRTJOB names (e.g. 123456/HEND/QPRTJOB) with strict regex validation."""
    splf_name = str(splf_info.get("name") or "").strip().upper()
    splf_num_raw = str(splf_info.get("num") or "").strip()
    job_raw = str(splf_info.get("job") or "*").strip().upper() or "*"
    if not _CL_SAFE_SPLF_NAME_RE.match(splf_name) or not splf_num_raw.isdigit():
        if diag_errors is not None:
            diag_errors.append(f"Invalid spool identifier: name={splf_name!r}, num={splf_num_raw!r}")
        return []
    splf_num = int(splf_num_raw)
    safe_job = job_raw if _CL_SAFE_QUAL_JOB_RE.match(job_raw) else "*"

    # Method 1: SYSTOOLS.SPOOLED_FILE_DATA (IBM i 7.3 TR6+ / 7.4+ / 7.5+)
    # Explicit CAST on string params + validated integer literal for SPOOLED_FILE_NUMBER prevents SQL0418 on older ODBC drivers
    r1 = sess.query(
        f"SELECT SPOOLED_DATA FROM TABLE(SYSTOOLS.SPOOLED_FILE_DATA("
        f"JOB_NAME => CAST(? AS VARCHAR(28)), SPOOLED_FILE_NAME => CAST(? AS VARCHAR(10)), SPOOLED_FILE_NUMBER => {splf_num}"
        f")) ORDER BY ORDINAL_POSITION",
        params=[safe_job, splf_name],
        max_rows=max_lines,
    )
    if r1.get("ok"):
        cols1 = r1.get("columns") or []
        c_key = cols1[0] if cols1 else "SPOOLED_DATA"
        return [str(rw.get(c_key, "") or "") for rw in (r1.get("rows") or [])]
    if diag_errors is not None:
        diag_errors.append(f"SYSTOOLS.SPOOLED_FILE_DATA: {str(r1.get('error') or r1.get('err') or 'failed').strip()}")

    # Method 2: Universal CPYSPLF into QTEMP/RPACMDTMP (works on all IBM i versions V5R1-V7R5, including QPRTJOB!)
    _run_qcmdexc_on_session(sess, "CRTPF FILE(QTEMP/RPACMDTMP) RCDLEN(240) MAXMBRS(*NOMAX) SIZE(*NOMAX)")
    cp_res = _run_qcmdexc_on_session(
        sess,
        f"CPYSPLF FILE({splf_name}) TOFILE(QTEMP/RPACMDTMP) JOB({safe_job}) SPLNBR({splf_num}) MBROPT(*REPLACE)",
    )
    if not cp_res.get("ok"):
        if diag_errors is not None:
            diag_errors.append(f"CPYSPLF({splf_name} JOB={safe_job} #{splf_num}): {str(cp_res.get('err') or cp_res.get('error') or 'failed').strip()}")
        return []
    lines_out = []
    last_sel_err = ""
    for sel_q in ("SELECT RPACMDTMP FROM QTEMP.RPACMDTMP", "SELECT RPACMDTMP FROM QTEMP/RPACMDTMP"):
        rq = sess.query(sel_q, max_rows=max_lines)
        if rq.get("ok"):
            cols_q = rq.get("columns") or []
            ck = cols_q[0] if cols_q else "RPACMDTMP"
            lines_out = [str(rw.get(ck, "") or "") for rw in (rq.get("rows") or [])]
            break
        last_sel_err = str(rq.get("error") or rq.get("err") or "").strip()
    if not lines_out and last_sel_err and diag_errors is not None:
        diag_errors.append(f"QTEMP/RPACMDTMP read: {last_sel_err}")
    try:
        _run_qcmdexc_on_session(sess, "CLRPFM FILE(QTEMP/RPACMDTMP)")
    except Exception:
        pass
    return lines_out


def _get_joblog_last_ordinal(sess):
    """Returns (supported_bool, last_ordinal_int) for the current job's QSYS2.JOBLOG_INFO('*')."""
    r_ord = sess.query(
        "SELECT COALESCE(MAX(ORDINAL_POSITION), 0) AS LAST_ORD FROM TABLE(QSYS2.JOBLOG_INFO('*'))",
        max_rows=1,
    )
    if r_ord.get("ok") and (r_ord.get("rows") or []):
        try:
            return True, int(str(r_ord["rows"][0].get("LAST_ORD") or "0").strip())
        except Exception:
            return True, 0
    return False, 0


def _query_joblog_since(sess, base_ordinal=0, max_rows=500):
    """Reads IBM i Job Log entries created after base_ordinal via QSYS2.JOBLOG_INFO('*')."""
    ord_int = max(0, int(base_ordinal or 0))
    queries = (
        (
            "SELECT ORDINAL_POSITION, MESSAGE_ID, MESSAGE_TYPE, SEVERITY, "
            "VARCHAR_FORMAT(MESSAGE_TIMESTAMP, 'YYYY-MM-DD HH24:MI:SS') AS MSG_TIME, "
            "FROM_PROGRAM, MESSAGE_TEXT, MESSAGE_SECOND_LEVEL_TEXT "
            "FROM TABLE(QSYS2.JOBLOG_INFO('*')) "
            "WHERE ORDINAL_POSITION > CAST(? AS INTEGER) ORDER BY ORDINAL_POSITION",
            [str(ord_int)],
        ),
        (
            "SELECT ORDINAL_POSITION, MESSAGE_ID, MESSAGE_TYPE, SEVERITY, "
            "CAST(MESSAGE_TIMESTAMP AS VARCHAR(32)) AS MSG_TIME, "
            "FROM_PROGRAM, MESSAGE_TEXT, MESSAGE_SECOND_LEVEL_TEXT "
            "FROM TABLE(QSYS2.JOBLOG_INFO('*')) "
            "WHERE ORDINAL_POSITION > CAST(? AS INTEGER) ORDER BY ORDINAL_POSITION",
            [str(ord_int)],
        ),
    )
    for sql_q, params in queries:
        r = sess.query(sql_q, params=params, max_rows=max_rows)
        if r.get("ok"):
            return True, (r.get("rows") or [])
    return False, []


def execute_cl_cmd_step(
    step,
    vars_dict,
    auth_vault=None,
    is_live_test=False,
    logger=None,
    session_override=None,
):
    """Executes an IBM i (AS/400) CL Command directly over the existing SQL/DB2 Connection Profile (no 5250 needed).
    Features:
      - Automatically translates interactive-only WRK* commands (WRKOBJ->DSPOBJD, WRKLIB, WRKUSRPRF, WRKOBJPDM, WRKMBRPDM)
        to IBM i batch-safe printable equivalents
      - Auto-appends OUTPUT(*PRINT) for batch-safe WRK*/DSP*/PRT* commands if OUTPUT(...) is not specified, with automatic
        CPD0043/CPD0044 fallback retry without OUTPUT(*PRINT)
      - Strictly current-job spool detection (QSYS2.SPOOLED_FILE_INFO with SPOOLED_FILE_NUMBER/QUALIFIED_JOB_NAME + instant
        DSPJOB JOB(*) OPTION(*SPLF) fallback — ZERO full-system output queue scan!)
      - Captures BOTH Job Log messages (immediately post-command, zero internal SQL leakage) AND Spool File output (all pages)
      - Auto-detects structured table data in Spool Output and Job Log (populating CL_IS_TABLE, CL_JSON, CL_COLS,
        CL_COL_*, CL_R1_*)
      - Supports Visual Extract rules and optional Export (xlsx/csv/txt/json)."""
    t0 = time.time()
    raw_cmd = str(step.get("cmd", "") or "").replace("{NL}", "\n")
    try:
        max_lines = int(str(interpolate_text(step.get("max_lines", "5000"), vars_dict) or "5000").strip())
    except Exception:
        max_lines = 5000
    if max_lines <= 0:
        max_lines = 5000

    out_vars = {
        "CL_OK": False,
        "CL_CMD": "",
        "CL_MS": 0,
        "CL_OUT": "",
        "CL_LINES": 0,
        "CL_SPOOL_COUNT": 0,
        "CL_IS_TABLE": False,
        "CL_TABLE_SOURCE": "raw",
        "CL_ROW_COUNT": 0,
        "CL_COL_COUNT": 0,
        "CL_COLS": "",
        "CL_JSON": "[]",
        "CL_CLEAN_OUT": "",
        "CL_CLEAN_JSON": "[]",
        "CL_CLEAN_ROW_COUNT": 0,
        "CL_JOBLOG": "",
        "CL_JOBLOG_JSON": "[]",
        "CL_JOBLOG_COUNT": 0,
        "CL_MSG_ID": "",
        "CL_MSG": "",
        "CL_ERR": "",
        "CL_EXPORT_FILE": "",
    }
    trace_logs = []

    def _trace(msg, level="INFO"):
        ts = time.strftime("%H:%M:%S")
        trace_logs.append(f"[{ts}] [{level}] {msg}")
        if logger:
            try:
                if hasattr(logger, "log"):
                    logger.log(f"[CL_CMD] {msg}", level)
                elif hasattr(logger, "write"):
                    logger.write(f"[CL_CMD] {msg}", level)
            except Exception:
                pass

    ephemeral_sess = None
    try:
        cmd_run, orig_cmd, auto_print_added, verb = prepare_ibmi_cl_command(raw_cmd, vars_dict)
        was_translated = bool(orig_cmd and translate_interactive_cl_to_batch(orig_cmd, verb))
        if not orig_cmd:
            msg_empty = "Perintah AS/400 CL Command masih kosong."
            out_vars["CL_ERR"] = msg_empty
            out_vars["CL_MS"] = int((time.time() - t0) * 1000)
            _trace(msg_empty, "ERROR")
            return {
                "ok": False, "vars": out_vars, "summary": msg_empty,
                "columns": [], "rows": [], "body": "",
                "joblog_columns": [], "joblog_rows": [], "joblog_text": "",
                "is_table": False, "table_source": "raw", "logs": trace_logs,
            }

        out_vars["CL_CMD"] = orig_cmd

        if session_override is not None:
            prof = {"alias": str(step.get("profile") or "MOCK_AS400"), "driver": "auto"}
            username, password = "", ""
        else:
            prof, username, password = _resolve_sql_profile(step, vars_dict, auth_vault=auth_vault)
        prof_label = prof.get("alias") or prof.get("host") or prof.get("dsn") or "AS400"
        drv_eff = str(prof.get("driver", "auto") or "auto").strip().lower()
        is_sqlite = (drv_eff == "sqlite")

        if session_override is None and not is_sqlite:
            has_host = bool(str(prof.get("host") or "").strip())
            has_dsn = bool(str(prof.get("dsn") or "").strip())
            has_custom = bool(str(prof.get("custom_conn_str") or "").strip())
            if not (has_host or has_dsn or has_custom):
                msg_req = "Profil koneksi AS/400 belum dipilih. Pilih Connection Profile SQL/DB2 di kartu (buat di tab 4. Assets -> Connections)."
                out_vars["CL_ERR"] = msg_req
                out_vars["CL_MS"] = int((time.time() - t0) * 1000)
                _trace(msg_req, "ERROR")
                return {
                    "ok": False, "vars": out_vars, "summary": msg_req,
                    "columns": [], "rows": [], "body": "",
                    "joblog_columns": [], "joblog_rows": [], "joblog_text": "",
                    "is_table": False, "table_source": "raw", "logs": trace_logs,
                }
            if not username and not has_dsn and "uid=" not in str(prof.get("custom_conn_str") or "").lower():
                msg_usr = "Login AS/400 (Username & Password) belum diatur pada profil koneksi ini di tab 4. Assets -> Connections."
                out_vars["CL_ERR"] = msg_usr
                out_vars["CL_MS"] = int((time.time() - t0) * 1000)
                _trace(msg_usr, "ERROR")
                return {
                    "ok": False, "vars": out_vars, "summary": msg_usr,
                    "columns": [], "rows": [], "body": "",
                    "joblog_columns": [], "joblog_rows": [], "joblog_text": "",
                    "is_table": False, "table_source": "raw", "logs": trace_logs,
                }

        sess = session_override
        if sess is None:
            prof_open = dict(prof)
            prof_open["commit_mode"] = "none"
            raw_tmo = str(interpolate_text(step.get("timeout", ""), vars_dict) or "").strip()
            if raw_tmo:
                try:
                    tmo_val = int(float(re.sub(r"[^0-9.]", "", raw_tmo) or "0"))
                    if tmo_val > 0:
                        prof_open["timeout"] = max(5, min(600, tmo_val))
                except Exception:
                    pass
            ephemeral_sess = _create_sql_session(prof_open, username=username, password=password)
            ephemeral_sess.connect()
            sess = ephemeral_sess
            eng_lbl = getattr(sess, "engine_label", "")
            if eng_lbl:
                _trace(f"Terhubung ke '{prof_label}' via {eng_lbl}")

        # 1) Baseline existing spool files FIRST (current user / QPRTJOB + current job, instant), THEN baseline Job Log ordinal
        #    so internal spool baseline queries NEVER pollute the user's Job Log!
        spool_svc_ok, base_spools = _list_current_job_spools(sess)
        base_spool_keys = {(s["name"], s["num"], s["job"]) for s in base_spools}
        jl_svc_ok, base_ord = _get_joblog_last_ordinal(sess)

        # 2) Execute CL Command (with interactive-to-batch info + automatic OUTPUT(*PRINT) / CPD0043 fallback)
        if was_translated:
            _trace(f"Perintah '{verb}' khusus layar interaktif 5250 (*INTERACT) -> otomatis dialihkan ke batch equivalent: {cmd_run}")
        _trace(f"Menjalankan CL Command: {cmd_run}")
        exec_res = _run_qcmdexc_on_session(sess, cmd_run)
        executed_cmd = cmd_run

        if not exec_res.get("ok") and auto_print_added:
            err_chk = str(exec_res.get("err") or exec_res.get("error") or "").upper()
            jl_ok_chk, jl_rows_chk = _query_joblog_since(sess, base_ordinal=base_ord, max_rows=50) if jl_svc_ok else (False, [])
            jl_ids_chk = " ".join(str(x.get("MESSAGE_ID") or "") for x in jl_rows_chk).upper()
            if any(code in err_chk or code in jl_ids_chk for code in ("CPD0043", "CPD0044", "KEYWORD OUTPUT NOT VALID")):
                _trace("Command tidak memiliki parameter OUTPUT(*PRINT) (CPD0043) -> menjalankan ulang tanpa OUTPUT(*PRINT)...", "INFO")
                if jl_svc_ok:
                    _, base_ord2 = _get_joblog_last_ordinal(sess)
                    if base_ord2 >= base_ord:
                        base_ord = base_ord2
                exec_res = _run_qcmdexc_on_session(sess, orig_cmd)
                executed_cmd = orig_cmd

        out_vars["CL_CMD"] = executed_cmd
        cmd_ok = bool(exec_res.get("ok"))
        exec_err = str(exec_res.get("err") or exec_res.get("error") or "").strip() if not cmd_ok else ""

        # 3) Capture Job Log entries RIGHT AFTER user command (before post-command spool queries -> zero SQL leakage!)
        jl_ok, jl_raw_rows = _query_joblog_since(sess, base_ordinal=base_ord, max_rows=500) if jl_svc_ok else (False, [])

        # 4) Capture newly created Spool Files from THIS command (includes QPRTJOB spools for swapped-user QZDASOINIT!)
        spool_blocks = []
        new_spools = []
        if spool_svc_ok:
            ok_sp2, after_spools = _list_current_job_spools(sess)
            if ok_sp2:
                new_spools = [s for s in after_spools if (s["name"], s["num"], s["job"]) not in base_spool_keys]
                for sp in new_spools[:5]:
                    sp_diag = []
                    sp_lines = _read_single_spool_lines(sess, sp, max_lines=max_lines, diag_errors=sp_diag)
                    if sp_lines:
                        spool_blocks.append("\n".join(sp_lines))
                        _trace(f"Spool tertangkap: {sp['name']} (#{sp['num']}, job={sp['job']}) -> {len(sp_lines)} baris.")
                    elif sp_diag:
                        _trace(
                            f"Spool terdeteksi ({sp['name']} #{sp['num']}, job={sp['job']}) namun gagal dibaca: {' | '.join(sp_diag)}",
                            "WARN",
                        )

        spool_text = "\n\n".join(spool_blocks).strip("\r\n")
        out_vars["CL_SPOOL_COUNT"] = len(new_spools)

        # 4B) Older IBM i fallback when QSYS2.JOBLOG_INFO('*') is unavailable: DSPJOBLOG OUTPUT(*PRINT)
        jl_fallback_text = exec_err
        if not jl_ok and not jl_raw_rows and spool_svc_ok:
            ok_sp_pre, pre_sp = _list_current_job_spools(sess)
            pre_keys = {(s["name"], s["num"], s["job"]) for s in pre_sp} if ok_sp_pre else set()
            if _run_qcmdexc_on_session(sess, "DSPJOBLOG OUTPUT(*PRINT)").get("ok"):
                ok_sp_post, post_sp = _list_current_job_spools(sess)
                if ok_sp_post:
                    jl_sps = [s for s in post_sp if (s["name"], s["num"], s["job"]) not in pre_keys]
                    if jl_sps:
                        jl_lines = _read_single_spool_lines(sess, jl_sps[-1], max_lines=400)
                        if jl_lines:
                            jl_fallback_text = "\n".join(jl_lines)

        jl_cols, jl_rows, jl_text, last_msg_id, last_msg_text = parse_ibmi_joblog_table(
            joblog_rows=jl_raw_rows if jl_ok else None,
            raw_text=jl_fallback_text,
        )

        # 5) Auto-Detect Table structure (Spool Output first, then Job Log table)
        spool_tbl = parse_ibmi_cl_output_table(spool_text, max_rows=max_lines) if spool_text else {
            "is_table": False, "columns": [], "rows": [], "row_count": 0, "header_text": "",
            "row_raw_lines": [], "row_line_nos": [], "clean_text": "", "clean_line_nos": set(),
        }
        clean_spool_tbl = parse_ibmi_cl_output_table(spool_text, max_rows=max_lines, clean_page_breaks=True) if spool_text else None

        row_raw_lines = []
        row_line_nos = []
        clean_line_nos = None
        clean_row_nos = None
        if spool_tbl["is_table"]:
            is_table = True
            table_source = "spool"
            tbl_cols = spool_tbl["columns"]
            tbl_rows = spool_tbl["rows"]
            row_raw_lines = list(spool_tbl.get("row_raw_lines") or [])
            row_line_nos = list(spool_tbl.get("row_line_nos") or [])
            _trace(f"Auto Table Detector: Spool Output terdeteksi sebagai TABEL ({len(tbl_cols)} kolom, {len(tbl_rows)} baris).")
        elif (not spool_text) and jl_rows:
            is_table = True
            table_source = "joblog"
            tbl_cols = jl_cols
            tbl_rows = jl_rows
            _trace(f"Auto Table Detector: Job Log terdeteksi sebagai TABEL ({len(tbl_cols)} kolom, {len(tbl_rows)} baris).")
        else:
            is_table = False
            table_source = "raw"
            tbl_cols = []
            tbl_rows = []
            if spool_text:
                _trace("Auto Table Detector: Spool Output berbentuk teks bebas (non-tabel).")

        primary_out = spool_text if spool_text else (jl_text or exec_err)
        out_lines_cnt = len(primary_out.splitlines()) if primary_out else 0

        # Build Excel-equivalent clean output variables (preserving 100% exact fixed-width spacing & structure)
        if clean_spool_tbl and clean_spool_tbl.get("is_table"):
            cl_clean_rows = clean_spool_tbl["rows"]
            cl_clean_out = clean_spool_tbl.get("clean_text") or primary_out
            clean_line_nos = set(clean_spool_tbl.get("clean_line_nos") or set())
            if row_line_nos:
                clean_row_nos = {
                    ri for ri, lno in enumerate(row_line_nos, start=1) if lno in clean_line_nos
                }
        elif is_table and tbl_cols:
            cl_clean_rows, _cl_rm = clean_as400_excel_rows(tbl_cols, tbl_rows)
            cl_clean_out = _format_fixed_width_text_dump(tbl_cols, cl_clean_rows)
        elif primary_out:
            cl_clean_out, clean_line_nos, _cl_rm_txt = clean_as400_spool_text_lines(primary_out)
            cl_clean_rows = [{"LINE_NO": str(i), "TEXT": ln} for i, ln in enumerate(cl_clean_out.splitlines(), start=1)] if cl_clean_out else []
        else:
            cl_clean_out = ""
            cl_clean_rows = []

        ms = int((time.time() - t0) * 1000)

        out_vars["CL_OK"] = cmd_ok
        out_vars["CL_MS"] = ms
        out_vars["CL_OUT"] = primary_out
        out_vars["CL_LINES"] = out_lines_cnt
        out_vars["CL_IS_TABLE"] = is_table
        out_vars["CL_TABLE_SOURCE"] = table_source
        out_vars["CL_ROW_COUNT"] = len(tbl_rows)
        out_vars["CL_COL_COUNT"] = len(tbl_cols)
        out_vars["CL_COLS"] = ",".join(tbl_cols)
        out_vars["CL_JSON"] = json.dumps(tbl_rows, ensure_ascii=False)
        out_vars["CL_CLEAN_OUT"] = cl_clean_out[:MAX_CONTENT_VAR_CHARS]
        out_vars["CL_CLEAN_JSON"] = json.dumps(cl_clean_rows, ensure_ascii=False)[:MAX_SQL_JSON_CHARS]
        out_vars["CL_CLEAN_ROW_COUNT"] = len(cl_clean_rows)
        out_vars["CL_JOBLOG"] = jl_text
        out_vars["CL_JOBLOG_JSON"] = json.dumps(jl_rows, ensure_ascii=False)
        out_vars["CL_JOBLOG_COUNT"] = len(jl_rows)
        out_vars["CL_MSG_ID"] = last_msg_id
        out_vars["CL_MSG"] = last_msg_text or (exec_err if not cmd_ok else "Command completed normally.")
        if not cmd_ok:
            base_err = f"[{last_msg_id}] {last_msg_text}" if last_msg_id and last_msg_text else (exec_err or "CL Command gagal.")
            if "CPD0031" in f"{last_msg_id} {jl_text} {exec_err}".upper():
                base_err += f" (Perintah '{verb or 'CL'}' khusus layar interaktif 5250 /*INTERACT/ — gunakan perintah versi DSP... atau jalankan di layar 5250.)"
            out_vars["CL_ERR"] = base_err

        # Convenience first-row & indexed-row variables when table is detected (matches SQL_COL_* / SQL_R1_*)
        if tbl_rows:
            for k, v in tbl_rows[0].items():
                sk = re.sub(r"[^A-Za-z0-9_]", "_", str(k)).upper()
                out_vars[f"CL_COL_{sk}"] = v
            for r_idx, r_obj in enumerate(tbl_rows[:20], start=1):
                for k, v in r_obj.items():
                    sk = re.sub(r"[^A-Za-z0-9_]", "_", str(k)).upper()
                    out_vars[f"CL_R{r_idx}_{sk}"] = v

        # Optional Export (xlsx / csv / txt / json)
        exp_fmt = str(step.get("export_fmt", "") or "").strip().lower()
        exp_path = interpolate_text(step.get("export_path", ""), vars_dict).strip()
        exp_cleaned_rows = 0
        if cmd_ok and exp_fmt and exp_fmt != "none":
            if not exp_path:
                ts_tag = time.strftime("%Y%m%d_%H%M%S")
                exp_path = os.path.join("data", "cl_export", f"cl_output_{ts_tag}.{exp_fmt}")
            raw_cp = str(step.get("export_clean_pages", "yes") or "yes").strip().lower()
            do_clean_pages = (exp_fmt == "xlsx") and (raw_cp not in ("no", "false", "0", "off"))
            if is_table and tbl_cols:
                exp_cols, exp_rows = tbl_cols, tbl_rows
                if do_clean_pages and table_source == "spool" and clean_spool_tbl and clean_spool_tbl.get("is_table") and clean_spool_tbl.get("columns"):
                    exp_cols = clean_spool_tbl["columns"]
                    exp_rows = clean_spool_tbl["rows"]
                    exp_cleaned_rows += max(0, len(tbl_rows) - len(exp_rows))
            elif jl_rows:
                exp_cols, exp_rows = jl_cols, jl_rows
            else:
                exp_cols = ["LINE_NO", "TEXT"]
                exp_rows = [{"LINE_NO": str(i), "TEXT": ln} for i, ln in enumerate(primary_out.splitlines(), start=1)]
            exp_sheet = interpolate_text(step.get("export_sheet", "CL_Output"), vars_dict).strip() or "CL_Output"
            raw_delim = interpolate_text(step.get("export_delim", ""), vars_dict)
            exp_delim = (raw_delim.strip() or ",") if exp_fmt == "csv" else ""
            c_stats = {"removed_rows": 0}
            saved_p = export_sql_result(
                exp_cols,
                exp_rows,
                exp_fmt,
                exp_path,
                sheet_name=exp_sheet,
                delim=exp_delim,
                raw_text=(primary_out if exp_fmt == "txt" else None),
                clean_pages=do_clean_pages,
                clean_stats=c_stats,
            )
            exp_cleaned_rows += int(c_stats.get("removed_rows", 0) or 0)
            out_vars["CL_EXPORT_FILE"] = saved_p
            if exp_cleaned_rows > 0:
                _trace(f"Clean AS/400 Page Breaks (Excel): {exp_cleaned_rows} baris pembatas halaman dibersihkan sebelum ekspor .xlsx.")
            _trace(f"Export {exp_fmt.upper()} tersimpan ke: {saved_p}")

        # Apply Visual Extract rules if configured (routes json/sql_cell rules to CL_JSON and text/pos/regex rules to CL_OUT)
        extract_spec = str(step.get("extract", "") or "").strip()
        if extract_spec:
            json_rules, text_rules = [], []
            for raw_ln in extract_spec.replace("\\n", "\n").replace("{NL}", "\n").splitlines():
                for part in re.split(r";(?=\s*\[?[A-Za-z_][A-Za-z0-9_]*\]?\s*=)", raw_ln):
                    p_s = part.strip()
                    if not p_s or "=" not in p_s:
                        continue
                    rhs_l = p_s.split("=", 1)[1].strip().lower()
                    if is_table and any(rhs_l.startswith(pfx) for pfx in ("sql_cell:", "json:", "json_find:")):
                        json_rules.append(p_s)
                    else:
                        text_rules.append(p_s)
            if json_rules:
                out_vars.update(apply_custom_extracts(out_vars["CL_JSON"], "\n".join(json_rules), vars_dict=vars_dict))
            if text_rules:
                out_vars.update(apply_custom_extracts(primary_out, "\n".join(text_rules), vars_dict=vars_dict))
            _trace("Custom extract selesai diterapkan.")

        if cmd_ok:
            tbl_tag = f" | Table ({table_source}: {len(tbl_rows)} rows x {len(tbl_cols)} cols)" if is_table else f" | {out_lines_cnt} lines"
            summary = f"CL OK: {verb or 'CMD'} ({prof_label}){tbl_tag} · JobLog: {len(jl_rows)} · {ms} ms"
            _trace(summary)
        else:
            summary = f"CL ERROR: {out_vars['CL_ERR']} ({ms} ms)"
            _trace(summary, "ERROR")

        return {
            "ok": cmd_ok,
            "vars": out_vars,
            "summary": summary,
            "cmd_executed": executed_cmd,
            "columns": tbl_cols,
            "rows": tbl_rows,
            "row_raw_lines": row_raw_lines,
            "row_line_nos": row_line_nos,
            "clean_line_nos": clean_line_nos,
            "clean_row_nos": clean_row_nos,
            "body": primary_out,
            "spool_text": spool_text,
            "spool_count": len(new_spools),
            "joblog_columns": jl_cols,
            "joblog_rows": jl_rows,
            "joblog_text": jl_text,
            "is_table": is_table,
            "table_source": table_source,
            "export_cleaned_rows": exp_cleaned_rows,
            "msg_id": last_msg_id,
            "msg_text": out_vars["CL_MSG"],
            "logs": trace_logs,
        }
    except Exception as e:
        ms = int((time.time() - t0) * 1000)
        err_s = str(e)
        m_id = _CL_MSG_ID_RE.search(err_s)
        out_vars["CL_OK"] = False
        out_vars["CL_MS"] = ms
        out_vars["CL_ERR"] = err_s
        out_vars["CL_MSG"] = err_s
        if m_id:
            out_vars["CL_MSG_ID"] = m_id.group(1).upper()
        _trace(f"CL Exception: {err_s}", "ERROR")
        return {
            "ok": False,
            "vars": out_vars,
            "summary": f"CL Error: {err_s}",
            "columns": [],
            "rows": [],
            "body": "",
            "spool_text": "",
            "spool_count": 0,
            "joblog_columns": [],
            "joblog_rows": [],
            "joblog_text": err_s,
            "is_table": False,
            "table_source": "raw",
            "logs": trace_logs,
        }
    finally:
        if ephemeral_sess is not None:
            try:
                ephemeral_sess.close(rollback_uncommitted=False)
            except Exception:
                pass


# ==============================================================================
# 7. SHARED TEMPORARY SQLITE OUTPUT STORE & FIND DATA ENGINE (v22.29)
#    1x In-Memory SQLite per Run (Zero Disk Junk, O(1) Loop RAM, < 5ms Search)
#    Optional atomic sqlite3.backup() to logs\temp_db\*.db when user enables it.
# ==============================================================================

TEMP_DATASET_PREFIXES = {
    "cl_cmd": "CL",
    "sql_exec": "SQL",
    "mft_sftp": "MFT",
    "http_req": "HTTP",
    "tcp_send": "TCP",
}
TEMP_DB_DEFAULT_DIR = os.path.join("logs", "temp_db")
_SAFE_TEMP_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,47}$")


def normalize_temp_dataset_name(raw_name):
    """Normalizes a temporary dataset name into a safe uppercase SQLite-key identifier."""
    s = str(raw_name or "").strip()
    if not s:
        return ""
    s = re.sub(r"[^A-Za-z0-9_]+", "_", s).strip("_").upper()
    if not s:
        return ""
    if s[0].isdigit():
        s = "T_" + s
    return s[:48]


def _extract_rule_var_names(extract_spec):
    """Returns ordered list of target variable names declared in an Extract Data Rules spec."""
    names = []
    raw = str(extract_spec or "").replace("\\n", "\n").replace("{NL}", "\n").strip()
    if not raw:
        return names
    for raw_ln in raw.splitlines():
        for part in re.split(r";(?=\s*\[?[A-Za-z_][A-Za-z0-9_]*\]?\s*=)", raw_ln):
            p_s = part.strip()
            if "=" not in p_s:
                continue
            lhs = p_s.split("=", 1)[0].replace("[", "").replace("]", "").strip()
            v = re.sub(r"[^A-Za-z0-9_]+", "", lhs)
            if v and v not in names:
                names.append(v)
    return names


def _promote_single_pos_rules_to_all_lines(extract_spec):
    """When Extract Target is 'all', upgrades single-line pos:1,col,len rules to pos:1-*,col,len."""
    raw = str(extract_spec or "").replace("\\n", "\n").replace("{NL}", "\n").strip()
    if not raw:
        return ""
    out_parts = []
    for raw_ln in raw.splitlines():
        for part in re.split(r";(?=\s*\[?[A-Za-z_][A-Za-z0-9_]*\]?\s*=)", raw_ln):
            p_s = part.strip()
            if not p_s or "=" not in p_s:
                continue
            lhs, rhs = p_s.split("=", 1)
            rhs_s = rhs.strip()
            m_pos3 = re.match(r"^pos\s*:\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*$", rhs_s, re.I)
            m_pos2 = re.match(r"^pos\s*:\s*(\d+)\s*,\s*(\d+)\s*$", rhs_s, re.I)
            if m_pos3 and m_pos3.group(1) == "1":
                rhs_s = f"pos:1-*,{m_pos3.group(2)},{m_pos3.group(3)}"
            elif m_pos2:
                rhs_s = f"pos:1-*,{m_pos2.group(1)},{m_pos2.group(2)}"
            out_parts.append(f"{lhs.strip()} = {rhs_s}")
    return "\n".join(out_parts)


class TempDataStore:
    """1x Shared In-Memory SQLite temporary output store per Run (or bounded LRU cache in Designer).

    Guarantees:
    - Zero temp files on disk unless backup_to_file() is explicitly requested.
    - Replace-in-place per dataset_name (DELETE + single-transaction executemany) -> O(1) RAM inside [LOOP].
    - 100% parameterized SQLite queries (?) and strict identifier normalization.
    - Clean idempotent close() safe in finally: blocks.
    """

    def __init__(self, max_datasets=0, max_lines_per_dataset=250000):
        self._lock = threading.RLock()
        self._max_datasets = max(0, int(max_datasets or 0))
        self._max_lines_per_dataset = max(100, int(max_lines_per_dataset or 250000))
        self._closed = False
        self._seq_counter = 0
        self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._conn.execute("PRAGMA synchronous = OFF")
        self._conn.execute("PRAGMA journal_mode = MEMORY")
        self._conn.execute("PRAGMA temp_store = MEMORY")
        self._init_schema()

    def _init_schema(self):
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS _datasets (
                    dataset_name TEXT PRIMARY KEY,
                    source_type  TEXT NOT NULL,
                    columns_json TEXT NOT NULL,
                    line_count   INTEGER NOT NULL DEFAULT 0,
                    row_count    INTEGER NOT NULL DEFAULT 0,
                    updated_at   TEXT NOT NULL,
                    seq_order    INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS _lines (
                    dataset_name TEXT NOT NULL,
                    line_no      INTEGER NOT NULL,
                    raw_text     TEXT NOT NULL,
                    lower_text   TEXT NOT NULL,
                    is_clean     INTEGER NOT NULL DEFAULT 1,
                    PRIMARY KEY (dataset_name, line_no)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS _rows (
                    dataset_name   TEXT NOT NULL,
                    row_no         INTEGER NOT NULL,
                    row_json       TEXT NOT NULL,
                    raw_line       TEXT NOT NULL,
                    lower_line     TEXT NOT NULL,
                    source_line_no INTEGER NOT NULL DEFAULT 0,
                    is_clean       INTEGER NOT NULL DEFAULT 1,
                    PRIMARY KEY (dataset_name, row_no)
                )
                """
            )

    def is_closed(self):
        return self._closed

    def put_dataset(
        self,
        name,
        raw_text="",
        columns=None,
        rows=None,
        source_type="",
        row_raw_lines=None,
        row_line_nos=None,
        clean_line_nos=None,
        clean_row_nos=None,
    ):
        """Stores/replaces a dataset atomically in 1 SQLite transaction (zero RAM leak on loop overwrite).
        Preserves 100% exact verbatim fixed-width spacing in both _lines.raw_text and _rows.raw_line."""
        ds = normalize_temp_dataset_name(name)
        if not ds or not _SAFE_TEMP_NAME_RE.match(ds):
            raise ValueError(f"Nama Temp Dataset tidak valid: {name!r}")
        cols_list = [str(c) for c in (columns or []) if str(c).strip()]
        rows_list = rows if isinstance(rows, list) else []
        raw_lines_hint = list(row_raw_lines) if isinstance(row_raw_lines, list) else []
        line_nos_hint = list(row_line_nos) if isinstance(row_line_nos, list) else []
        clean_lno_set = set(clean_line_nos) if clean_line_nos is not None else None
        clean_rno_set = set(clean_row_nos) if clean_row_nos is not None else None

        raw_s = str(raw_text or "").replace("\r\n", "\n").replace("\r", "\n")
        if raw_s.endswith("\n"):
            raw_s = raw_s[:-1]
        text_lines = raw_s.split("\n") if raw_s != "" else []

        # If structured rows exist but raw_text is empty, build readable uniform fixed-width lines so line search also works
        fw_generated = False
        if not text_lines and rows_list and cols_list:
            fw = _format_fixed_width_text_dump(cols_list, rows_list)
            text_lines = fw.split("\n") if fw else []
            fw_generated = True

        cap = self._max_lines_per_dataset
        if len(text_lines) > cap:
            text_lines = text_lines[:cap]
        if len(rows_list) > cap:
            rows_list = rows_list[:cap]

        st_l = str(source_type or "").strip().lower()
        # For sql_exec with clean_row_nos, map clean line numbers (header + separator + clean data rows)
        if clean_lno_set is None and clean_rno_set is not None and (st_l == "sql_exec" or fw_generated):
            clean_lno_set = {1, 2} | {int(rn) + 2 for rn in clean_rno_set}

        line_tuples = [
            (ds, idx, ln, ln.lower(), 1 if (clean_lno_set is None or idx in clean_lno_set) else 0)
            for idx, ln in enumerate(text_lines, start=1)
        ]

        # Build uniform fixed-width fallback lines ONCE when needed (never jagged "  ".join!)
        fw_fallback_lines = None
        def _get_fw_fallback_line(r_i):
            nonlocal fw_fallback_lines
            if fw_fallback_lines is None and cols_list and rows_list:
                fw_s = _format_fixed_width_text_dump(cols_list, rows_list)
                fw_fallback_lines = fw_s.split("\n") if fw_s else []
            if fw_fallback_lines and (r_i + 1) < len(fw_fallback_lines):
                return fw_fallback_lines[r_i + 1]
            return None

        row_tuples = []
        for r_idx, r_obj in enumerate(rows_list, start=1):
            if isinstance(r_obj, dict):
                rj = json.dumps(r_obj, ensure_ascii=False, default=str)
            elif isinstance(r_obj, (list, tuple)):
                if cols_list:
                    mapped = {
                        cols_list[ci]: ("" if ci >= len(r_obj) or r_obj[ci] is None else r_obj[ci])
                        for ci in range(len(cols_list))
                    }
                else:
                    mapped = {f"COL{ci + 1}": ("" if v is None else v) for ci, v in enumerate(r_obj)}
                rj = json.dumps(mapped, ensure_ascii=False, default=str)
            else:
                rj = json.dumps({"VALUE": str(r_obj)}, ensure_ascii=False)

            src_lno = 0
            if (r_idx - 1) < len(line_nos_hint):
                try:
                    src_lno = int(line_nos_hint[r_idx - 1] or 0)
                except Exception:
                    src_lno = 0
            elif (st_l == "sql_exec" or fw_generated) and (r_idx + 2) <= len(text_lines):
                src_lno = r_idx + 2

            # Preserve 100% verbatim fixed-width spacing for _rows.raw_line!
            r_line = None
            if (r_idx - 1) < len(raw_lines_hint) and raw_lines_hint[r_idx - 1] is not None and raw_lines_hint[r_idx - 1] != "":
                r_line = str(raw_lines_hint[r_idx - 1])
            elif src_lno > 0 and src_lno <= len(text_lines):
                r_line = text_lines[src_lno - 1]
            else:
                fw_ln = _get_fw_fallback_line(r_idx)
                if fw_ln is not None:
                    r_line = fw_ln
                elif isinstance(r_obj, dict):
                    if cols_list:
                        r_line = "  ".join(str(r_obj.get(c, "") or "") for c in cols_list)
                    else:
                        r_line = "  ".join(str(v or "") for v in r_obj.values())
                elif isinstance(r_obj, (list, tuple)):
                    r_line = "  ".join("" if v is None else str(v) for v in r_obj)
                else:
                    r_line = str(r_obj)

            is_cln = 1
            if clean_rno_set is not None:
                is_cln = 1 if r_idx in clean_rno_set else 0
            elif clean_lno_set is not None and src_lno > 0:
                is_cln = 1 if src_lno in clean_lno_set else 0

            row_tuples.append((ds, r_idx, rj, r_line, r_line.lower(), src_lno, is_cln))

        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        with self._lock:
            if self._closed:
                raise RuntimeError("TempDataStore sudah ditutup.")
            self._seq_counter += 1
            seq_ord = self._seq_counter
            with self._conn:
                self._conn.execute("DELETE FROM _lines WHERE dataset_name = ?", (ds,))
                self._conn.execute("DELETE FROM _rows WHERE dataset_name = ?", (ds,))
                if line_tuples:
                    self._conn.executemany(
                        "INSERT INTO _lines (dataset_name, line_no, raw_text, lower_text, is_clean) VALUES (?, ?, ?, ?, ?)",
                        line_tuples,
                    )
                if row_tuples:
                    self._conn.executemany(
                        "INSERT INTO _rows (dataset_name, row_no, row_json, raw_line, lower_line, source_line_no, is_clean) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        row_tuples,
                    )
                self._conn.execute(
                    """
                    INSERT OR REPLACE INTO _datasets
                        (dataset_name, source_type, columns_json, line_count, row_count, updated_at, seq_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ds,
                        str(source_type or ""),
                        json.dumps(cols_list, ensure_ascii=False),
                        len(line_tuples),
                        len(row_tuples),
                        ts,
                        seq_ord,
                    ),
                )
                # Bounded LRU eviction for Designer Live Test cache
                if self._max_datasets > 0:
                    cur = self._conn.execute(
                        "SELECT dataset_name FROM _datasets ORDER BY seq_order DESC LIMIT -1 OFFSET ?",
                        (self._max_datasets,),
                    )
                    evict_names = [row[0] for row in cur.fetchall()]
                    for ev in evict_names:
                        self._conn.execute("DELETE FROM _lines WHERE dataset_name = ?", (ev,))
                        self._conn.execute("DELETE FROM _rows WHERE dataset_name = ?", (ev,))
                        self._conn.execute("DELETE FROM _datasets WHERE dataset_name = ?", (ev,))
        return {
            "dataset_name": ds,
            "line_count": len(line_tuples),
            "row_count": len(row_tuples),
            "columns": cols_list,
        }

    def get_dataset_info(self, name):
        ds = normalize_temp_dataset_name(name)
        if not ds:
            return None
        with self._lock:
            if self._closed:
                return None
            cur = self._conn.execute(
                "SELECT dataset_name, source_type, columns_json, line_count, row_count, updated_at FROM _datasets WHERE dataset_name = ?",
                (ds,),
            )
            row = cur.fetchone()
            if not row:
                return None
            try:
                cols = json.loads(row[2] or "[]")
            except Exception:
                cols = []
            return {
                "dataset_name": row[0],
                "source_type": row[1],
                "columns": cols,
                "line_count": int(row[3] or 0),
                "row_count": int(row[4] or 0),
                "updated_at": row[5],
            }

    def list_datasets(self):
        with self._lock:
            if self._closed:
                return []
            cur = self._conn.execute(
                "SELECT dataset_name, source_type, columns_json, line_count, row_count, updated_at FROM _datasets ORDER BY seq_order DESC"
            )
            out = []
            for row in cur.fetchall():
                try:
                    cols = json.loads(row[2] or "[]")
                except Exception:
                    cols = []
                out.append({
                    "dataset_name": row[0],
                    "source_type": row[1],
                    "columns": cols,
                    "line_count": int(row[3] or 0),
                    "row_count": int(row[4] or 0),
                    "updated_at": row[5],
                })
            return out

    def get_line(self, name, line_no):
        ds = normalize_temp_dataset_name(name)
        if not ds or int(line_no or 0) < 1:
            return ""
        with self._lock:
            if self._closed:
                return ""
            cur = self._conn.execute(
                "SELECT raw_text FROM _lines WHERE dataset_name = ? AND line_no = ?",
                (ds, int(line_no)),
            )
            r = cur.fetchone()
            return r[0] if r else ""

    def find_in_dataset(
        self,
        name,
        query,
        match_mode="contains",
        col_name="",
        occurrence="first",
        row_start=0,
        row_end=0,
        case_sensitive=False,
        max_matches=500,
        data_view="raw",
    ):
        """Fast parameterized SQLite lookup across raw lines or structured table columns.
        Preserves 100% exact verbatim fixed-width spacing in all match modes (raw & clean)."""
        ds = normalize_temp_dataset_name(name)
        info = self.get_dataset_info(ds)
        if not info:
            return {"found_dataset": False, "matches": [], "primary": None, "prev_line": "", "next_line": "", "columns": []}

        mm = str(match_mode or "contains").strip().lower()
        dv = str(data_view or "raw").strip().lower()
        only_clean = dv in ("clean", "excel", "clean_pages")
        q_raw = str(query if query is not None else "")
        q_cmp = q_raw if case_sensitive else q_raw.lower()
        r_start = max(0, int(row_start or 0))
        r_end = max(0, int(row_end or 0))
        lim = max(1, min(5000, int(max_matches or 500)))
        cols = list(info.get("columns") or [])
        matches = []

        with self._lock:
            if self._closed:
                raise RuntimeError("TempDataStore sudah ditutup.")

            # Column-based lookup against structured _rows
            if mm in ("col_eq", "col_contains"):
                target_col = str(col_name or "").strip()
                if not target_col:
                    raise ValueError("Column Name wajib diisi untuk mode Column Equals / Column Contains.")
                # Resolve actual column name case-insensitively
                resolved_col = target_col
                for c in cols:
                    if c.lower() == target_col.lower():
                        resolved_col = c
                        break
                sql = "SELECT row_no, row_json, raw_line FROM _rows WHERE dataset_name = ?"
                params = [ds]
                if only_clean:
                    sql += " AND is_clean = 1"
                if r_start > 0:
                    sql += " AND row_no >= ?"
                    params.append(r_start)
                if r_end > 0:
                    sql += " AND row_no <= ?"
                    params.append(r_end)
                sql += " ORDER BY row_no ASC"
                cur = self._conn.execute(sql, params)
                for row_no, rj, r_line in cur:
                    try:
                        obj = json.loads(rj or "{}")
                    except Exception:
                        obj = {}
                    val = obj.get(resolved_col)
                    if val is None:
                        for k, v in obj.items():
                            if str(k).lower() == target_col.lower():
                                val = v
                                break
                    val_s = "" if val is None else str(val)
                    val_cmp = val_s if case_sensitive else val_s.lower()
                    hit = (val_cmp.strip() == q_cmp.strip()) if mm == "col_eq" else (q_cmp in val_cmp)
                    if hit:
                        matches.append({"row_num": int(row_no), "line": r_line, "row": obj})
                        if len(matches) >= lim:
                            break
            else:
                # Raw-line indexed SQLite search against _lines
                col_expr = "raw_text" if case_sensitive else "lower_text"
                sql = f"SELECT line_no, raw_text FROM _lines WHERE dataset_name = ?"
                params = [ds]
                if only_clean:
                    sql += " AND is_clean = 1"
                if r_start > 0:
                    sql += " AND line_no >= ?"
                    params.append(r_start)
                if r_end > 0:
                    sql += " AND line_no <= ?"
                    params.append(r_end)

                if mm == "contains":
                    if q_cmp != "":
                        sql += f" AND INSTR({col_expr}, ?) > 0"
                        params.append(q_cmp)
                    sql += " ORDER BY line_no ASC LIMIT ?"
                    params.append(lim)
                    cur = self._conn.execute(sql, params)
                    for lno, rtxt in cur.fetchall():
                        matches.append({"row_num": int(lno), "line": rtxt, "row": None})
                elif mm == "exact":
                    sql += f" AND ({col_expr} = ? OR TRIM({col_expr}) = ?)"
                    params.extend([q_cmp, q_cmp.strip()])
                    sql += " ORDER BY line_no ASC LIMIT ?"
                    params.append(lim)
                    cur = self._conn.execute(sql, params)
                    for lno, rtxt in cur.fetchall():
                        matches.append({"row_num": int(lno), "line": rtxt, "row": None})
                elif mm == "starts_with":
                    q_len = len(q_cmp)
                    if q_len > 0:
                        sql += f" AND (SUBSTR({col_expr}, 1, ?) = ? OR SUBSTR(LTRIM({col_expr}), 1, ?) = ?)"
                        params.extend([q_len, q_cmp, q_len, q_cmp])
                    sql += " ORDER BY line_no ASC LIMIT ?"
                    params.append(lim)
                    cur = self._conn.execute(sql, params)
                    for lno, rtxt in cur.fetchall():
                        matches.append({"row_num": int(lno), "line": rtxt, "row": None})
                elif mm == "ends_with":
                    q_len = len(q_cmp)
                    if q_len > 0:
                        sql += f" AND (SUBSTR({col_expr}, -?) = ? OR SUBSTR(RTRIM({col_expr}), -?) = ?)"
                        params.extend([q_len, q_cmp, q_len, q_cmp])
                    sql += " ORDER BY line_no ASC LIMIT ?"
                    params.append(lim)
                    cur = self._conn.execute(sql, params)
                    for lno, rtxt in cur.fetchall():
                        matches.append({"row_num": int(lno), "line": rtxt, "row": None})
                elif mm == "regex":
                    flags = 0 if case_sensitive else re.IGNORECASE
                    try:
                        rx = re.compile(q_raw, flags)
                    except re.error as re_err:
                        raise ValueError(f"Pola Regex tidak valid: {re_err}")
                    sql += " ORDER BY line_no ASC"
                    cur = self._conn.execute(sql, params)
                    for lno, rtxt in cur:
                        if rx.search(rtxt):
                            matches.append({"row_num": int(lno), "line": rtxt, "row": None})
                            if len(matches) >= lim:
                                break
                else:
                    raise ValueError(f"Match Mode tidak dikenali: {match_mode}")

            # Enrich raw-line matches with structured row object via exact source_line_no (works for cl_cmd & sql_exec!)
            if matches and info.get("row_count", 0) > 0:
                lnos_needed = [m["row_num"] for m in matches if m.get("row") is None][:500]
                if lnos_needed:
                    q_marks = ",".join("?" for _ in lnos_needed)
                    cur_s = self._conn.execute(
                        f"SELECT source_line_no, row_json FROM _rows WHERE dataset_name = ? AND source_line_no IN ({q_marks})",
                        [ds] + lnos_needed,
                    )
                    smap = {}
                    for slno, rj in cur_s.fetchall():
                        try:
                            smap[int(slno)] = json.loads(rj or "{}")
                        except Exception:
                            pass
                    for m in matches:
                        if m.get("row") is None and m["row_num"] in smap:
                            m["row"] = smap[m["row_num"]]

                # Backward-compatible SQL fallback when source_line_no == 0
                if info.get("source_type") == "sql_exec":
                    row_nums_needed = [m["row_num"] - 2 for m in matches if m.get("row") is None and m["row_num"] > 2][:500]
                    if row_nums_needed:
                        q_marks = ",".join("?" for _ in row_nums_needed)
                        cur_r = self._conn.execute(
                            f"SELECT row_no, row_json FROM _rows WHERE dataset_name = ? AND row_no IN ({q_marks})",
                            [ds] + row_nums_needed,
                        )
                        rmap = {}
                        for rno, rj in cur_r.fetchall():
                            try:
                                rmap[int(rno)] = json.loads(rj or "{}")
                            except Exception:
                                pass
                        for m in matches:
                            if m.get("row") is None and (m["row_num"] - 2) in rmap:
                                m["row"] = rmap[m["row_num"] - 2]

            # Select primary match according to occurrence
            occ = str(occurrence or "first").strip().lower()
            primary = None
            if matches:
                if occ in ("first", "1", "all"):
                    primary = matches[0]
                elif occ == "last":
                    primary = matches[-1]
                elif occ.isdigit():
                    idx_n = int(occ)
                    if 1 <= idx_n <= len(matches):
                        primary = matches[idx_n - 1]
                else:
                    primary = matches[0]

            prev_line = ""
            next_line = ""
            if primary is not None:
                p_no = int(primary["row_num"])
                if mm in ("col_eq", "col_contains"):
                    cur_p = self._conn.execute(
                        "SELECT raw_line FROM _rows WHERE dataset_name = ? AND row_no = ?", (ds, p_no - 1)
                    ).fetchone()
                    cur_n = self._conn.execute(
                        "SELECT raw_line FROM _rows WHERE dataset_name = ? AND row_no = ?", (ds, p_no + 1)
                    ).fetchone()
                    prev_line = cur_p[0] if cur_p else ""
                    next_line = cur_n[0] if cur_n else ""
                else:
                    prev_line = self.get_line(ds, p_no - 1)
                    next_line = self.get_line(ds, p_no + 1)

        return {
            "found_dataset": True,
            "dataset_info": info,
            "matches": matches,
            "primary": primary,
            "prev_line": prev_line,
            "next_line": next_line,
            "columns": cols,
        }

    def backup_to_file(self, dest_path="", out_dir="", run_name=""):
        """Atomically copies the in-memory SQLite store to a .db file (default inside logs\\temp_db\\)."""
        with self._lock:
            if self._closed:
                raise RuntimeError("TempDataStore sudah ditutup.")
            ts = time.strftime("%Y%m%d_%H%M%S")
            safe_run = re.sub(r"[^A-Za-z0-9_\-]+", "_", str(run_name or "run")).strip("_") or "run"
            raw_dest = str(dest_path or "").strip()
            raw_dir = str(out_dir or "").strip()
            if not raw_dest:
                base_folder = raw_dir or TEMP_DB_DEFAULT_DIR
                raw_dest = os.path.join(base_folder, f"temp_{safe_run}_{ts}.db")
            abs_base = os.path.abspath(BASE_DIR)
            if os.path.isabs(raw_dest):
                abs_dest = os.path.abspath(raw_dest)
            else:
                abs_dest = os.path.abspath(resolve_local_path(raw_dest, BASE_DIR))
                # Prevent relative path traversal (../) escaping BASE_DIR
                if not (abs_dest.startswith(abs_base + os.sep) or abs_dest == abs_base):
                    safe_name = re.sub(r"[^A-Za-z0-9_.\-]+", "_", os.path.basename(abs_dest)) or f"temp_{safe_run}_{ts}.db"
                    if not safe_name.lower().endswith(".db"):
                        safe_name += ".db"
                    abs_dest = os.path.abspath(os.path.join(abs_base, TEMP_DB_DEFAULT_DIR, safe_name))
            if not abs_dest.lower().endswith(".db"):
                abs_dest += ".db"
            os.makedirs(os.path.dirname(abs_dest), exist_ok=True)
            dst_conn = sqlite3.connect(abs_dest)
            try:
                self._conn.backup(dst_conn)
            finally:
                dst_conn.close()
            return abs_dest

    def close(self):
        with self._lock:
            if not self._closed:
                self._closed = True
                try:
                    self._conn.close()
                except Exception:
                    pass


def ingest_integration_result_to_temp_store(temp_store, step_type, dataset_name, result_dict, logger=None):
    """Ingests the output of any integration card (cl_cmd, sql_exec, mft_sftp, http_req, tcp_send) into TempDataStore."""
    if temp_store is None or not isinstance(result_dict, dict):
        return None
    st = str(step_type or "").strip().lower()
    pfx = TEMP_DATASET_PREFIXES.get(st, "DATA")
    ds = normalize_temp_dataset_name(dataset_name) or f"{pfx}_1"
    vars_d = result_dict.get("vars") if isinstance(result_dict.get("vars"), dict) else {}

    raw_text = ""
    cols = list(result_dict.get("columns") or [])
    rows = list(result_dict.get("rows") or [])

    if st == "cl_cmd":
        raw_text = str(result_dict.get("body") or result_dict.get("spool_text") or result_dict.get("joblog_text") or vars_d.get("CL_OUT") or "")
    elif st == "sql_exec":
        if cols and rows:
            raw_text = _format_fixed_width_text_dump(cols, rows)
        else:
            raw_text = str(result_dict.get("body") or vars_d.get("SQL_JSON") or "")
    elif st == "mft_sftp":
        raw_text = str(result_dict.get("body") or vars_d.get("MFT_CONTENT") or "")
    elif st == "http_req":
        raw_text = str(result_dict.get("body") or vars_d.get("HTTP_BODY") or "")
    elif st == "tcp_send":
        raw_text = str(result_dict.get("body") or vars_d.get("TCP_RESP") or "")
    else:
        raw_text = str(result_dict.get("body") or "")

    # Auto-parse JSON array rows for HTTP/MFT/TCP when no structured table was already provided
    if not rows and raw_text.lstrip().startswith("["):
        try:
            parsed = json.loads(raw_text)
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict):
                cols = list(parsed[0].keys())
                rows = parsed
        except Exception:
            pass

    meta = temp_store.put_dataset(
        ds,
        raw_text=raw_text,
        columns=cols,
        rows=rows,
        source_type=st,
        row_raw_lines=result_dict.get("row_raw_lines"),
        row_line_nos=result_dict.get("row_line_nos"),
        clean_line_nos=result_dict.get("clean_line_nos"),
        clean_row_nos=result_dict.get("clean_row_nos"),
    )
    # Expose pointer variable on result_dict["vars"] (e.g. CL_TEMP = "CL_1")
    vars_d[f"{pfx}_TEMP"] = ds
    result_dict["temp_dataset"] = ds
    result_dict["temp_meta"] = meta
    if logger is not None:
        try:
            logger.info(
                f"[TEMP STORE] Dataset '{ds}' ({st}) diperbarui: "
                f"{meta.get('line_count', 0)} lines"
                + (f", {meta.get('row_count', 0)} structured rows" if meta.get("row_count") else "")
            )
        except Exception:
            pass
    return meta


def execute_find_data_step(step, vars_dict, temp_store=None, logger=None):
    """Executes a `find_data:` step against the shared TempDataStore (zero loops, < 5ms, built-in Extract)."""
    t0 = time.time()
    trace_logs = []

    def _trace(msg, level="INFO"):
        ts = time.strftime("%H:%M:%S")
        trace_logs.append(f"[{ts}] [{level}] {msg}")
        if logger is not None:
            try:
                fn = getattr(logger, level.lower(), None) or getattr(logger, "info", None)
                if callable(fn):
                    fn(f"[FIND] {msg}")
            except Exception:
                pass

    source_raw = interpolate_text(step.get("source", ""), vars_dict).strip()
    ds = normalize_temp_dataset_name(source_raw)
    search_val = interpolate_text(step.get("search", ""), vars_dict)
    match_mode = str(step.get("match_mode", "contains") or "contains").strip().lower()
    col_name = interpolate_text(step.get("col_name", ""), vars_dict).strip()
    occurrence = str(step.get("occurrence", "first") or "first").strip().lower()
    if occurrence == "custom":
        occurrence = interpolate_text(step.get("occurrence_n", "1"), vars_dict).strip() or "1"
    row_start_s = interpolate_text(step.get("row_start", ""), vars_dict).strip()
    row_end_s = interpolate_text(step.get("row_end", ""), vars_dict).strip()
    row_start = int(row_start_s) if row_start_s.isdigit() else 0
    row_end = int(row_end_s) if row_end_s.isdigit() else 0
    case_sens = str(step.get("case_sensitive", "no") or "no").strip().lower() in ("yes", "true", "1")
    data_view = str(step.get("data_view", "raw") or "raw").strip().lower()
    extract_target = str(step.get("extract_target", "single") or "single").strip().lower()
    extract_spec = str(step.get("extract", "") or "").strip()

    out_vars = {
        "FIND_OK": False,
        "FIND_COUNT": 0,
        "FIND_SOURCE": ds or source_raw,
        "FIND_MS": 0,
        "FIND_ROW_NUM": 0,
        "FIND_LINE": "",
        "FIND_PREV_LINE": "",
        "FIND_NEXT_LINE": "",
        "FIND_ALL_LINES": "",
        "FIND_JSON": "[]",
        "FIND_ERR": "",
    }
    for _ev in _extract_rule_var_names(extract_spec):
        out_vars[_ev] = ""
        out_vars[f"{_ev}_COUNT"] = 0

    try:
        if not ds:
            raise ValueError("Data Source belum dipilih pada kartu Find Data.")
        if temp_store is None:
            raise ValueError("TempDataStore belum aktif pada sesi ini.")

        _trace(
            f"Mencari di Temp Store '{ds}' | mode={match_mode}"
            + (f" view={data_view}" if data_view != "raw" else "")
            + (f" col={col_name}" if match_mode in ("col_eq", "col_contains") else "")
            + f" | query={search_val!r} | occ={occurrence}"
            + (f" | rows={row_start or 1}-{row_end or 'end'}" if (row_start or row_end) else "")
        )

        res = temp_store.find_in_dataset(
            ds,
            search_val,
            match_mode=match_mode,
            col_name=col_name,
            occurrence=occurrence,
            row_start=row_start,
            row_end=row_end,
            case_sensitive=case_sens,
            data_view=data_view,
        )

        if not res.get("found_dataset"):
            avail = [d["dataset_name"] for d in temp_store.list_datasets()]
            hint = f" (Tersedia saat ini: {', '.join(avail)})" if avail else " (Belum ada kartu integrasi sumber yang dijalankan)"
            raise ValueError(
                f"Data sumber '{ds}' belum terisi di Temp Store.{hint}. Jalankan kartu sumbernya dulu (klik Play pada kartu tersebut)."
            )

        matches = res["matches"]
        primary = res["primary"]
        ds_info = res["dataset_info"]
        found_ok = primary is not None
        all_lines_str = "\n".join(m["line"] for m in matches)
        if len(all_lines_str) > MAX_CONTENT_VAR_CHARS:
            all_lines_str = all_lines_str[:MAX_CONTENT_VAR_CHARS]

        json_rows = []
        grid_cols = ["ROW_NUM", "LINE"]
        extra_cols = []
        for m in matches[:500]:
            rec = {"ROW_NUM": m["row_num"], "LINE": m["line"]}
            if isinstance(m.get("row"), dict):
                for k, v in m["row"].items():
                    if k not in rec:
                        rec[k] = v
                    if k not in extra_cols:
                        extra_cols.append(k)
            json_rows.append(rec)
        grid_cols.extend(extra_cols)

        out_vars["FIND_OK"] = found_ok
        out_vars["FIND_COUNT"] = len(matches)
        out_vars["FIND_ALL_LINES"] = all_lines_str
        out_vars["FIND_JSON"] = json.dumps(json_rows, ensure_ascii=False, default=str)

        if primary is not None:
            out_vars["FIND_ROW_NUM"] = int(primary["row_num"])
            out_vars["FIND_LINE"] = primary["line"]
            out_vars["FIND_PREV_LINE"] = res.get("prev_line", "")
            out_vars["FIND_NEXT_LINE"] = res.get("next_line", "")
            if isinstance(primary.get("row"), dict):
                for k, v in primary["row"].items():
                    sk = re.sub(r"[^A-Za-z0-9_]", "_", str(k)).upper()
                    out_vars[f"FIND_COL_{sk}"] = v

        # Direct multi-row indexed vars (1..20) -> Zero Loop!
        for idx_m, m in enumerate(matches[:20], start=1):
            out_vars[f"FIND_ROW_{idx_m}"] = int(m["row_num"])
            out_vars[f"FIND_LINE_{idx_m}"] = m["line"]
            if isinstance(m.get("row"), dict):
                for k, v in m["row"].items():
                    sk = re.sub(r"[^A-Za-z0-9_]", "_", str(k)).upper()
                    out_vars[f"FIND_R{idx_m}_{sk}"] = v

        # Apply Extract Data Rules directly on matched line(s)
        if found_ok and extract_spec:
            is_all_target = extract_target == "all"
            eff_spec = _promote_single_pos_rules_to_all_lines(extract_spec) if is_all_target else extract_spec
            target_text = all_lines_str if is_all_target else out_vars["FIND_LINE"]
            target_json = out_vars["FIND_JSON"] if is_all_target else json.dumps([json_rows[0]] if json_rows else [], ensure_ascii=False, default=str)

            json_rules, text_rules = [], []
            for raw_ln in eff_spec.replace("\\n", "\n").replace("{NL}", "\n").splitlines():
                for part in re.split(r";(?=\s*\[?[A-Za-z_][A-Za-z0-9_]*\]?\s*=)", raw_ln):
                    p_s = part.strip()
                    if not p_s or "=" not in p_s:
                        continue
                    rhs_l = p_s.split("=", 1)[1].strip().lower()
                    if any(rhs_l.startswith(pfx) for pfx in ("sql_cell:", "json:", "json_find:")):
                        json_rules.append(p_s)
                    else:
                        text_rules.append(p_s)

            if json_rules:
                out_vars.update(apply_custom_extracts(target_json, "\n".join(json_rules), vars_dict=vars_dict))
            if text_rules:
                if is_all_target:
                    pos_rules = [r for r in text_rules if r.split("=", 1)[1].strip().lower().startswith("pos:")]
                    other_rules = [r for r in text_rules if r not in pos_rules]
                    if pos_rules:
                        out_vars.update(apply_custom_extracts(target_text, "\n".join(pos_rules), vars_dict=vars_dict))
                    if other_rules:
                        other_spec = "\n".join(other_rules)
                        per_var_vals = {}
                        for m in matches[:200]:
                            row_ext = apply_custom_extracts(m["line"], other_spec, vars_dict=vars_dict)
                            for k_ext, v_ext in row_ext.items():
                                if k_ext.endswith("_COUNT") or re.search(r"_\d+$", k_ext):
                                    continue
                                per_var_vals.setdefault(k_ext, []).append(str(v_ext if v_ext is not None else ""))
                        for k_ext, vals_list in per_var_vals.items():
                            non_empty = [v for v in vals_list if v != ""]
                            out_vars[k_ext] = "\n".join(vals_list)
                            out_vars[f"{k_ext}_COUNT"] = len(non_empty) if non_empty else 0
                            for vi, vv in enumerate(vals_list, start=1):
                                out_vars[f"{k_ext}_{vi}"] = vv
                else:
                    out_vars.update(apply_custom_extracts(target_text, "\n".join(text_rules), vars_dict=vars_dict))
            _trace(f"Extract Data Rules diterapkan pada {'All Matched Lines' if is_all_target else 'Matched Line (Single Row)'}.")

        ms = int((time.time() - t0) * 1000)
        out_vars["FIND_MS"] = ms
        total_src = ds_info.get("line_count", 0) or ds_info.get("row_count", 0)
        if found_ok:
            summary = f"FIND OK ({ds}): {len(matches)} cocok dari {total_src} baris · Row #{out_vars['FIND_ROW_NUM']} · {ms} ms"
            _trace(summary)
        else:
            summary = f"FIND NOT FOUND ({ds}): 0 cocok dari {total_src} baris · {ms} ms"
            _trace(summary, "WARN")

        # Body exposed to Visual Pick & Extract modal reflects extract_target so dragging ruler matches runtime 1:1
        picker_body = all_lines_str if (extract_target == "all" and all_lines_str) else (out_vars["FIND_LINE"] or all_lines_str)

        return {
            "ok": True,
            "found": found_ok,
            "vars": out_vars,
            "summary": summary,
            "body": picker_body,
            "columns": grid_cols if json_rows else [],
            "rows": json_rows,
            "is_table": bool(json_rows),
            "logs": trace_logs,
        }
    except Exception as e:
        ms = int((time.time() - t0) * 1000)
        err_s = str(e)
        out_vars["FIND_OK"] = False
        out_vars["FIND_MS"] = ms
        out_vars["FIND_ERR"] = err_s
        _trace(f"Find Data Error: {err_s}", "ERROR")
        return {
            "ok": False,
            "found": False,
            "vars": out_vars,
            "summary": f"FIND ERROR: {err_s}",
            "body": "",
            "columns": [],
            "rows": [],
            "is_table": False,
            "logs": trace_logs,
        }


# ==============================================================================
# 8. SSH_ASKPASS ENTRYPOINT (WHEN INVOKED BY WINDOWS OPENSSH sftp.exe)
# ==============================================================================

def maybe_handle_ssh_askpass():
    """If invoked as SSH_ASKPASS helper by OpenSSH sftp.exe, emits token from env and exits 0."""
    if os.environ.get("RPA_SFTP_ASKPASS_MODE") == "1":
        sys.stdout.write(os.environ.get("RPA_SFTP_ASKPASS_TOKEN", "") + "\n")
        sys.stdout.flush()
        sys.exit(0)


if __name__ == "__main__":
    maybe_handle_ssh_askpass()
