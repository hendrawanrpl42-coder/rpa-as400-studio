# ==============================================================================
# RPA AS/400 STUDIO — INTEGRATION ENGINE (TCP, HTTP & MFT/SFTP IFS)
# 100% Offline | Python Stdlib Only | AppLocker-Safe | Windows 10/11 Corporate
# Shared by rpa_engine_as400.py and rpa_studio.py (Single Source of Truth)
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

import base64
import csv
import fnmatch
import ftplib
import io
import json
import os
import posixpath
import re
import select
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from rpa_table_core import BASE_DIR, interpolate_text, resolve_local_path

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
    """Validates and normalizes a TCP, HTTP, or SFTP connection profile."""
    if not isinstance(data, dict):
        raise ValueError("Data profil koneksi tidak valid.")
    alias = _norm_alias(data.get("alias", ""))
    if not alias:
        raise ValueError("Alias profil koneksi wajib diisi (huruf/angka/underscore).")
    kind = str(data.get("kind", "tcp") or "tcp").strip().lower()
    if kind not in ("tcp", "http", "sftp"):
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


def test_connection_profile(data_or_alias):
    """Performs lightweight network reachability check for a TCP, HTTP, or SFTP profile."""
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
        if lo.startswith("json_find:"):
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
# 7. SSH_ASKPASS ENTRYPOINT (WHEN INVOKED BY WINDOWS OPENSSH sftp.exe)
# ==============================================================================

def maybe_handle_ssh_askpass():
    """If invoked as SSH_ASKPASS helper by OpenSSH sftp.exe, emits token from env and exits 0."""
    if os.environ.get("RPA_SFTP_ASKPASS_MODE") == "1":
        sys.stdout.write(os.environ.get("RPA_SFTP_ASKPASS_TOKEN", "") + "\n")
        sys.stdout.flush()
        sys.exit(0)


if __name__ == "__main__":
    maybe_handle_ssh_askpass()
