# ==============================================================================
# RPA AS/400 STUDIO v22.29 FINAL — COMPREHENSIVE UNIT TEST SUITE
# Jalankan langsung (kompatibel Python Embedded maupun Python standar):
#   python test_rpa_v22_29_suite.py
# Copyright (c) Hendrawan CBS 2026. All Rights Reserved.
# ==============================================================================

import ast
import ctypes
import json
import os
import py_compile
import re
import shutil
import sys
import tempfile
import types
import subprocess
import unittest
from unittest import mock
import zipfile
from collections import Counter

if not hasattr(ctypes, "windll"):
    class _DummyWinFunc:
        def __init__(self, name=""):
            self.name = name
            self.argtypes = None
            self.restype = None
        def __call__(self, *a, **kw):
            return 0
    class _DummyWinDll:
        def __getattr__(self, item):
            return _DummyWinFunc(item)
    class _DummyWinDllContainer:
        def __getattr__(self, item):
            return _DummyWinDll()
    ctypes.windll = _DummyWinDllContainer()

if not hasattr(ctypes, "wintypes"):
    _wt = types.SimpleNamespace(
        DWORD=ctypes.c_uint32, LONG=ctypes.c_int32, WORD=ctypes.c_uint16,
        BOOL=ctypes.c_int, LPCWSTR=ctypes.c_wchar_p, LPWSTR=ctypes.c_wchar_p,
        HWND=ctypes.c_void_p,
    )
    ctypes.wintypes = _wt
    sys.modules["ctypes.wintypes"] = _wt

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import openpyxl
from PIL import Image

import rpa_table_core as core
import rpa_integrations as integ
import rpa_mail_owa as mail
import rpa_engine_as400 as engine
import rpa_studio as studio
import studio_ui as ui_mod


class Test01CaptureModeV15(unittest.TestCase):
    """Uji Capture Mode v15: hanya 2 opsi (render_color default & render klasik)."""

    def test_default_and_legacy_normalization(self):
        self.assertEqual(core.DEFAULT_HEADERS["capture_mode"], "render_color")
        cfg = core.parse_config("capture_mode: window\n[SETUP]\nsnap: window\nsnap_err: window\n")
        self.assertEqual(cfg["headers"]["capture_mode"], "render_color")
        self.assertEqual(cfg["setup"], [{"type": "snap"}, {"type": "snap_err"}])

    def test_two_modes_roundtrip_and_clean_engine(self):
        dsl = (
            "capture_mode: render_color\n[SETUP]\n"
            "snap:\nsnap: render_color\nsnap: render\n"
            "snap_err:\nsnap_err: render_color\nsnap_err: render\n"
        )
        cfg = core.parse_config(dsl)
        expected = [
            {"type": "snap"},
            {"type": "snap", "mode": "render_color"},
            {"type": "snap", "mode": "render"},
            {"type": "snap_err"},
            {"type": "snap_err", "mode": "render_color"},
            {"type": "snap_err", "mode": "render"},
        ]
        self.assertEqual(cfg["setup"], expected)
        ser = core.serialize_config(cfg)
        self.assertEqual(core.parse_config(ser)["setup"], expected)
        self.assertNotIn("snap: window", ser)
        self.assertFalse(hasattr(engine, "capture_window_to_png"))
        self.assertFalse(hasattr(engine.PcommBridge, "get_window_hwnd"))
        self.assertNotIn("window_hwnd", engine.PS_PCOMM_WORKER)
        self.assertNotIn('value="window"', ui_mod.HTML_APP)


class Test02SyntaxAndBytecode(unittest.TestCase):
    """Uji AST & py_compile seluruh 5 modul utama."""

    def test_all_modules_compile_cleanly(self):
        for fn in ("rpa_table_core.py", "rpa_integrations.py", "rpa_mail_owa.py", "rpa_engine_as400.py", "rpa_studio.py", "studio_ui.py"):
            fp = os.path.join(HERE, fn)
            self.assertTrue(os.path.isfile(fp), f"File hilang: {fn}")
            with open(fp, "r", encoding="utf-8") as f:
                ast.parse(f.read(), filename=fn)
            py_compile.compile(fp, doraise=True)


class Test03DslParserAndSerializer(unittest.TestCase):
    """Uji Parser & Serializer DSL lengkap + monitor mode tanpa max_loop."""

    def test_full_dsl_roundtrip_and_monitor_clean_syntax(self):
        dsl = r"""
mode: excel
session: AUTO
auto_launch: yes
ws_profile: session_a.ws
capture_mode: render_color
source_path: data\sample.xlsx
output_path: data\sample.xlsx

[TABLE: KSM]
    file: rules\ksm.txt
    format: fixed
    skip_lines: 1
    col: KODE, start: 1, len: 7, type: str
    col: SEV, start: 9, len: 2, type: int
    col: ARTI, start: 12, len: 30, type: str
[END_TABLE]

[SUB: RESET_MENU]
    while: not exists("Selection"), max_loop: 6 {
        press: F3
    }
[END_SUB]

[SETUP]
@bp use_auth: OPERATOR
fill: "User" = [AUTH_USER]
fill: "Account" {
    slot=1 | dir=right | spec=NUM(4) | field_exit=yes | val=[BRNM]
    slot=2 | dir=right | spec=ALPHA(6) | val=[CUS]
}
fill_row: "IDR" = X | dir=left | rows=8-18 | field_exit=no
fill_at: 10, 5 = 99 | spec=NUM(2) | field_exit=yes
focus: "Branch" | dir=left | slot=2
cursor_at: 12, 5
cursor_text: "CPF|MCH" | rows=4-20 | occurrence=last | offset_col=2 | case=yes
type: ABC
type_at: 2, 10 = XYZ
press: ENTER
read: [VKSM] = 24, 3, 7
read_near: [VSTAT] = "Status" | dir=right | slot=1 | len=15
read_subfile: rows: 8-18, cols: REK=5-18 | NAMA=20-45, end_text: "Bottom", max_pages: 20, out_sheet: Subfile_Data, tag: CIF=[CIF]
wait_text: "Selection|===>", 15s
wait_ready: 15s
sleep: 500ms
var: [VCAB] = pad0([CAB], 4)
var: [VTGL] = datefmt([TGL], "DDMMYY")
var: [VNUM] = clean_num([SALDO], True)
var: [VSUB] = substr([TEKS], 1, 5)
var: [VUP] = upper([TEKS])
var: [VLO] = lower([TEKS])
var: [VTR] = trim([TEKS])
var: [VINT] = int([SEV])
var: [VFLT] = float([RATE])
var: [VEXP] = [VINT] + 10
lookup: KSM {
    match: KODE = [VKSM]
    get: SEV -> [VSEV], default: 0
    get: ARTI -> [VARTI], default: [LAST_LINE24]
}
if: [LOOKUP_OK] and [VSEV] >= 20 {
    snap_err: render_color
    dump: dump_err_[ROW_INDEX].txt
    call: RESET_MENU
    continue
} else {
    snap: render
}
while: exists("PROCESSING"), mode: monitor, interval: 10s, max_wait: 0 {
    press: F5
}
do {
    press: F24
} while: not exists("Selection"), max_loop: 5
@disabled log: Baris nonaktif
zip_files: files="@DUMPS; @ERRORS" | out="rekap.zip" | max_mb=10
send_email: profile=MAIL_OPS | to="ops@bank.co.id" | cc="spv@bank.co.id" | subject="Rekap [TIMESTAMP]" | body="Selesai\nBaris 2" | attach="@DUMPS; @LOG" | zip=yes | max_mb=10 | only_if_files=yes | action=draft
save: STATUS = BERHASIL
save_img: BUKTI = [LAST_SNAP_IMG]
popup: "Selesai", title: "Info"
ask: [PIL] = "Lanjut?", buttons: CONTINUE | STOP, title: "Confirm"
pause: "Cek"
close_session

[LOOP]
log: Row [ROW_INDEX]
break

[END]
stop

[ON_ERROR]
snap_err:
"""
        parsed = core.parse_config(dsl, name="FullTestV15")
        ser1 = core.serialize_config(parsed)
        self.assertIn("while: exists(\"PROCESSING\"), mode: monitor, interval: 10s, max_wait: 0 {", ser1)
        self.assertNotIn("max_loop: 0", ser1)
        reparsed = core.parse_config(ser1, name="FullTestV15")
        ser2 = core.serialize_config(reparsed)
        self.assertEqual(ser1, ser2)
        self.assertEqual(parsed["setup"], reparsed["setup"])
        self.assertEqual(parsed["headers"]["session"], "AUTO")


class Test04TableStoreAndRuler(unittest.TestCase):
    """Uji mesin [TABLE] (Fixed, CSV, Excel, Plain) & Table Ruler."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_tbl_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_all_table_formats_and_ruler(self):
        fp_fix = os.path.join(self.tmp, "ksm.txt")
        with open(fp_fix, "w", encoding="utf-8") as f:
            f.write("HEADER\nKSM2010 30 Customer Type does not exist\nKSM0001 10 Minor warning\n")
        fp_csv = os.path.join(self.tmp, "kurs.csv")
        with open(fp_csv, "w", encoding="utf-8") as f:
            f.write("KODE,RATE,KET\nUSD,15500.5,Dolar\nIDR,1.0,Rupiah\n")
        fp_pln = os.path.join(self.tmp, "layar.txt")
        with open(fp_pln, "w", encoding="utf-8") as f:
            f.write("# list\nSelection*\nAdd New Customer\n")
        fp_xl = os.path.join(self.tmp, "cabang.xlsx")
        wb = openpyxl.Workbook()
        ws = wb.active; ws.title = "Ref"
        ws.append(["BRNM", "NAMA", "LIMIT"])
        ws.append(["0010", "Jakarta Pusat", 500000])
        wb.save(fp_xl); wb.close()

        stores = core.build_table_stores([
            {"name": "KSM", "file": fp_fix, "format": "fixed", "skip_lines": "1",
             "cols": [{"name": "KODE", "start": "1", "len": "7", "type": "str"},
                      {"name": "SEV", "start": "9", "len": "2", "type": "int"},
                      {"name": "ARTI", "start": "12", "len": "40", "type": "str"}]},
            {"name": "KURS", "file": fp_csv, "format": "delimited", "sep": ",", "has_header": "yes",
             "cols": [{"name": "KODE", "start": "1", "type": "str"}, {"name": "RATE", "start": "2", "type": "float"}]},
            {"name": "LAYAR", "file": fp_pln, "format": "plain"},
            {"name": "CAB", "file": fp_xl, "format": "excel", "sheet": "Ref",
             "cols": [{"name": "BRNM", "type": "str"}, {"name": "LIMIT", "type": "int"}]},
        ])
        ok, out = stores["KSM"].lookup([("KODE", "ksm2010")], [("SEV", "VSEV", "0"), ("ARTI", "VARTI", "")])
        self.assertTrue(ok and out["VSEV"] == 30 and "Customer Type" in out["VARTI"])
        ok2, out2 = stores["KURS"].lookup([("KODE", "USD")], [("RATE", "VRATE", "0")])
        self.assertTrue(ok2 and abs(out2["VRATE"] - 15500.5) < 1e-4)
        self.assertIn("Selection Menu", stores["LAYAR"])
        ok3, out3 = stores["CAB"].lookup([("BRNM", "0010")], [("NAMA", "VNAMA", ""), ("LIMIT", "VLIM", "0")])
        self.assertTrue(ok3 and out3["VNAMA"] == "Jakarta Pusat" and out3["VLIM"] == 500000)
        self.assertEqual(core.preview_table_file_ruler(fp_fix, max_lines=5)["kind"], "text")
        self.assertEqual(core.preview_table_file_ruler(fp_xl, max_lines=5)["kind"], "excel")


class Test05ExpressionsAndDurations(unittest.TestCase):
    """Uji evaluator ekspresi, helper data, dan parser durasi ms/s/m/h/d."""

    def test_helpers_and_durations(self):
        v = {"CAB": "12", "TGL": "2026-12-01", "SALDO": "Rp 1.250.000,50", "TEKS": "ABCDEF", "SEV": 25}
        self.assertEqual(core.eval_expr("pad0([CAB], 4)", v, {}), "0012")
        self.assertEqual(core.eval_expr('datefmt([TGL], "DDMMYY")', v, {}), "011226")
        self.assertEqual(core.eval_expr('datefmt([TGL], "CYYMMDD")', v, {}), "1261201")
        self.assertEqual(core.eval_expr("clean_num([SALDO])", v, {}), "125000050")
        self.assertEqual(core.eval_expr("substr([TEKS], 2, 3)", v, {}), "BCD")
        self.assertTrue(core.eval_condition('exists("Add New") and [SEV] >= 20', v, {}, "G01AMR Add New Customer"))
        self.assertEqual(core.parse_duration_sec("500ms"), 0.5)
        self.assertEqual(core.parse_duration_sec("15s"), 15.0)
        self.assertEqual(core.parse_duration_sec("2m"), 120.0)
        self.assertEqual(core.parse_duration_sec("1h"), 3600.0)
        self.assertEqual(core.parse_duration_sec("1d"), 86400.0)
        self.assertEqual(core.parse_duration_ms("15000"), 15000)
        self.assertEqual(core.parse_duration_ms("15s"), 15000)
        self.assertEqual(core.parse_duration_ms("500ms"), 500)
        self.assertEqual(core.parse_duration_ms("1m"), 60000)


class Test06SmartFieldMatcher5250(unittest.TestCase):
    """Uji Smart Field Matcher, Boundary Guard, multiline, dan Spec Validator."""

    def test_boundary_guard_and_spec(self):
        lines = [
            " Account . . . :  ____ ______ ___     Currency : ___                            ",
            " Amount  . . . :  __________                                                    ",
            "                  __________                                                    ",
        ]
        fields = [
            {"idx": 1, "row": 1, "col": 19, "len": 4, "type": "NUM", "hidden": False, "protected": False, "value": ""},
            {"idx": 2, "row": 1, "col": 24, "len": 6, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 3, "row": 1, "col": 31, "len": 3, "type": "NUM", "hidden": False, "protected": False, "value": ""},
            {"idx": 4, "row": 1, "col": 50, "len": 3, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 5, "row": 2, "col": 19, "len": 10, "type": "NUM", "hidden": False, "protected": False, "value": ""},
            {"idx": 6, "row": 3, "col": 19, "len": 10, "type": "NUM", "hidden": False, "protected": False, "value": ""},
        ]
        self.assertEqual([c["col"] for c in core.detect_label_candidate_fields(lines, fields, 1, 2, 8)], [19, 24, 31])
        self.assertEqual([(c["row"], c["col"]) for c in core.detect_label_candidate_fields(lines, fields, 2, 2, 7)], [(2, 19)])
        self.assertEqual(len(core.detect_label_candidate_fields(lines, fields, 2, 2, 7, include_multiline=True)), 2)
        self.assertEqual(len(core.scan_screen_form_fields(lines, fields)), 3)
        self.assertEqual(core.validate_value_against_spec("1234", "NUM(4)"), "")
        self.assertNotEqual(core.validate_value_against_spec("12345", "NUM(4)"), "")


class Test07RenderColorAndClassic(unittest.TestCase):
    """Uji renderer render_color (EAB, ATTRB, FIELDS) & render klasik."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_rnd_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_render_color_and_classic(self):
        scr = [" " * 80 for _ in range(24)]
        scr[0] = " G01AMR E4309AG ENTRY            Add New Customer                  01 DEC 2026  "
        scr[3] = " Customer type . . . . . .  11         NOT FOUND                                "
        scr[23] = "  KSM2010  Customer Type does not exist on the database                      +  "
        flds = [{"row": 4, "col": 29, "len": 2, "prot": False, "disp": True, "hi": False, "num": False, "attr": -1}]

        p_cls = os.path.join(self.tmp, "classic.png")
        engine.render_screen_to_png(scr, p_cls, "Classic")
        self.assertTrue(os.path.isfile(p_cls) and os.path.getsize(p_cls) > 2000)

        eab = bytearray([0x02] * (24 * 80))
        for c in range(28, 36): eab[3 * 80 + c] = 0x40
        for c in range(2, 56): eab[23 * 80 + c] = 0x70
        p_eab = os.path.join(self.tmp, "color_eab.png")
        engine.render_screen_color_to_png(scr, p_eab, all_fields=flds, eab_bytes=bytes(eab), cursor_pos=(4, 29), session_name="B")
        with Image.open(p_eab) as im:
            px = list(im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata())
            self.assertGreater(sum(1 for r, g, b in px if r > 200 and g < 50 and b < 50), 1000)
            self.assertGreater(sum(1 for r, g, b in px if r > 230 and g > 230 and b > 230), 4000)

        attrb = bytearray([0x20] * (24 * 80))
        attrb[3 * 80 + 27] = 0x2D
        attrb[3 * 80 + 30] = 0x20
        attrb[23 * 80 + 1] = 0x23
        attrb[23 * 80 + 56] = 0x20
        p_att = os.path.join(self.tmp, "color_attrb.png")
        engine.render_screen_color_to_png(scr, p_att, all_fields=flds, eab_bytes=None, attr_bytes=bytes(attrb), cursor_pos=(4, 29), session_name="B")
        with Image.open(p_att) as im2:
            px2 = list(im2.get_flattened_data() if hasattr(im2, "get_flattened_data") else im2.getdata())
            self.assertGreater(sum(1 for r, g, b in px2 if r > 200 and g < 50 and b < 50), 200)
            self.assertGreater(sum(1 for r, g, b in px2 if r > 230 and g > 230 and b > 230), 4000)


class Test08EngineE2EAndAtomicSave(unittest.TestCase):
    """Uji eksekusi E2E RPAEngine + Atomic Save Excel/CSV + Duration sleep/wait_ready + Monitor tanpa max_loop."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_e2e_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _make_mock_bridge(self):
        class _MockBridge:
            session_name = "B"
            connected = True
            default_timeout = 5000
            def __init__(self):
                self.calls = []
                self.page = 0
                self.mon_ticks = 0
                self.cursor = (1, 1)
            def start(self): self.calls.append("start")
            def close(self): self.calls.append("close")
            def close_session(self): self.calls.append("close_session")
            def get_screen(self):
                scr = [" " * 80 for _ in range(24)]
                scr[0] = " G01AMR Add New Customer".ljust(80)
                if self.mon_ticks < 1:
                    scr[2] = "   PROCESSING JOB...".ljust(80)
                scr[4] = "   CPF1234 Joblog error sample".ljust(80)
                scr[7] = "    1234567890 BUDI SANTOSO".ljust(80)
                scr[8] = "    9876543210 SITI AMINAH".ljust(80)
                scr[10] = ("   Bottom" if self.page >= 1 else "   More...").ljust(80)
                scr[23] = "  KSM0000 OK".ljust(80)
                return scr
            def get_screen_color_data(self):
                eab = bytearray([0x02] * (24 * 80))
                for c in range(2, 12): eab[23 * 80 + c] = 0x70
                return {"lines": self.get_screen(), "all_fields": [], "eab_bytes": bytes(eab), "attr_bytes": None, "eab_diag": "MOCK", "cursor_pos": self.cursor}
            def set_cursor(self, r, c): self.cursor = (int(r), int(c))
            def cursor_at(self, r, c): self.set_cursor(r, c); return True, int(r), int(c), "OK"
            def cursor_text(self, text_spec, rows_spec="", occurrence="1", offset_col=0, case_sensitive=False):
                return engine.PcommBridge.cursor_text(self, text_spec, rows_spec, occurrence, offset_col, case_sensitive)
            def fill(self, lbl, val, field_exit=False): self.calls.append(("fill", lbl, val)); return True
            def press(self, key):
                self.calls.append(("press", key))
                if key == "PAGEDOWN": self.page += 1
                if key == "F5": self.mon_ticks += 1
                return {"ready": True, "code": 0, "status": "READY"}, "KSM0000 OK"
            def read(self, r, c, ln): return self.get_screen()[int(r) - 1][int(c) - 1:int(c) - 1 + int(ln)].strip()
            def wait_ready(self, tmo=None):
                self.calls.append(("wait_ready", tmo))
                return {"ready": True, "code": 0, "status": "READY"}
        return _MockBridge()

    def test_excel_e2e_atomic_save_and_durations(self):
        xl_in = os.path.join(self.tmp, "data.xlsx")
        wb = openpyxl.Workbook()
        ws = wb.active; ws.title = "Data"
        ws.append(["CIF", "CAB", "STATUS"])
        ws.append(["100001", "10", ""])
        ws.append(["100002", "20", "BERHASIL"])
        wb.save(xl_in); wb.close()

        mon_path = os.path.join(self.tmp, "mon_state.json")
        cfg_text = f"""
mode: excel
session: B
capture_mode: render_color
source_path: {xl_in}
output_path: {xl_in}
log_dir: {os.path.join(self.tmp, "logs")}
capture_log_dir: {os.path.join(self.tmp, "caps")}
error_log_dir: {os.path.join(self.tmp, "errs")}
dump_log_dir: {os.path.join(self.tmp, "dumps")}
backup_dir: {os.path.join(self.tmp, "bak")}
audit_pack_dir: {os.path.join(self.tmp, "audit")}
mail_pack_dir: {os.path.join(self.tmp, "mailpack")}
skip_if_done: yes
audit_pack: yes
generate_summary_sheet: yes

[SUB: CHECK_JOBLOG]
cursor_text: "CPF|MCH" | rows=1-24 | occurrence=last
if: [CURSOR_OK] == True {{
    dump: joblog_[ROW_INDEX].txt
}}
[END_SUB]

[SETUP]
wait_ready: 5s
sleep: 50ms
snap:
snap: render
cursor_at: 4, 29
while: exists("PROCESSING"), mode: monitor, interval: 0.5s, max_wait: 0 {{
    press: F5
}}

[LOOP]
var: [CAB4] = pad0([CAB], 4)
fill: "Account" = [CIF]
press: ENTER
read: [VMSG] = 24, 3, 7
call: CHECK_JOBLOG
read_subfile: rows: 8-10, cols: REK=5-14 | NAMA=16-30, end_text: "Bottom", max_pages: 3, out_sheet: Subfile_Data, tag: CIF=[CIF]
snap: render_color
save: CAB_FMT = [CAB4]
save: STATUS = BERHASIL
save_img: BUKTI = [LAST_SNAP_IMG]

[END]
zip_files: files="@DUMPS; @SNAPS" | out="hasil_pack.zip" | max_mb=10
"""
        cfg = core.parse_config(cfg_text, name="E2E_V15")
        eng = engine.RPAEngine(cfg, monitor_state_path=mon_path)
        mock_b = self._make_mock_bridge()
        eng.bridge = mock_b
        rc = eng.run()

        self.assertEqual(rc, 0)
        self.assertIn(("wait_ready", 5000), mock_b.calls)
        self.assertEqual(eng.success_count, 1)
        self.assertEqual(eng.skip_count, 1)
        self.assertEqual(eng.vars["SUBFILE_COUNT"], 4)
        self.assertGreaterEqual(eng.vars["MONITOR_LOOP"], 1)
        # Verify Atomic Save left zero .tmp files behind
        leftover_tmps = [f for f in os.listdir(self.tmp) if ".tmp" in f]
        self.assertEqual(leftover_tmps, [])
        wb_out = openpyxl.load_workbook(xl_in)
        self.assertIn("Subfile_Data", wb_out.sheetnames)
        self.assertIn("Summary", wb_out.sheetnames)
        wb_out.close()


class Test09AutoLaunchAndGracefulRetry(unittest.TestCase):
    """Uji Session AUTO Snapshot Diff, Pre-Flight AUTO, Parallel AUTO Launch Lock & Graceful COM Retry."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_auto_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_snapshot_diff_binds_new_session(self):
        ws_dummy = os.path.join(self.tmp, "dummy.ws")
        with open(ws_dummy, "w", encoding="utf-8") as f:
            f.write("[Profile]\nID=WS\n")
        logger = engine.EngineLogger(os.path.join(self.tmp, "logs"))
        bridge = engine.PcommBridge({"session": "AUTO", "auto_launch": "yes", "ws_profile": ws_dummy, "launch_timeout": "8"}, logger)

        # Mock list_sessions (before=['A'], after=['A','C']) and connect
        polls = [0]
        def fake_call(payload):
            cmd = payload.get("cmd")
            if cmd == "list_sessions":
                polls[0] += 1
                return {"status": "OK", "sessions": ["A"] if polls[0] == 1 else ["A", "C"]}
            if cmd == "connect":
                return {"status": "OK", "rows": 24, "cols": 80}
            return {"status": "OK"}

        bridge._call = fake_call
        orig_startfile = getattr(os, "startfile", None)
        orig_find = engine.find_pcsws_exe
        orig_popen = engine.subprocess.Popen
        try:
            os.startfile = lambda p: None
            engine.find_pcsws_exe = lambda: ""
            bridge._auto_launch_ws(force_new=True)
        finally:
            if orig_startfile is None:
                delattr(os, "startfile")
            else:
                os.startfile = orig_startfile
            engine.find_pcsws_exe = orig_find
            engine.subprocess.Popen = orig_popen

        self.assertEqual(bridge.session_name, "C")
        self.assertTrue(bridge._launched_by_me)

    def test_preflight_auto_and_parallel_manager(self):
        # Missing ws_profile must fail Pre-Flight (workflow with 5250 step)
        gate_bad = studio.run_full_preflight_gate("mode: none\nsession: AUTO\n[SETUP]\nwait_ready: 5s\n", {}, check_session=True)
        self.assertFalse(gate_bad["ok"])
        self.assertTrue(any("ws_profile" in e or ".ws" in e for e in gate_bad["errors"]))

        # Valid ws_profile must pass Pre-Flight without requiring existing open session
        ws_ok = os.path.join(self.tmp, "ok.ws")
        with open(ws_ok, "w", encoding="utf-8") as f:
            f.write("[Profile]\nID=WS\n")
        gate_ok = studio.run_full_preflight_gate(f"mode: none\nsession: AUTO\nws_profile: {ws_ok}\n[SETUP]\nwait_ready: 5s\n", {}, check_session=True)
        self.assertTrue(gate_ok["ok"], f"Unexpected errors: {gate_ok['errors']}")

        # MultiJobManager: AUTO is never considered busy, and SESSION_BOUND updates job.session
        mgr = studio.MultiJobManager()
        self.assertFalse(mgr.is_session_busy("AUTO"))
        ji = studio.JobInstance("j1", "TestAuto", "AUTO", "none")
        ji._ingest_log_line("[10:00:00] [SESSION_BOUND] Sesi PC5250 terikat ke: D")
        self.assertEqual(ji.session, "D")
        self.assertTrue(ji._session_bound_event.is_set())

        # Graceful COM retry loops present in PowerShell workers
        self.assertIn("for ($att = 1; $att -le 3; $att++)", engine.PS_PCOMM_WORKER)
        self.assertIn("for ($att = 1; $att -le 3; $att++)", studio.PS_LIST_SESSIONS_SCRIPT)
        self.assertIn("for ($att = 1; $att -le 3; $att++)", studio.PS_GRAB_SCREEN_SCRIPT)


class Test10MailOwaProfilesAndAutoZip(unittest.TestCase):
    """Uji Outlook Web Mail: Profil CRUD, Token Dinamis & Auto-ZIP max_mb guard."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_mail_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_tokens_autozip_and_profile_crud(self):
        f_dump = os.path.join(self.tmp, "dump1.txt")
        with open(f_dump, "w", encoding="utf-8") as f: f.write("ERR\n" * 60)
        f_big_png = os.path.join(self.tmp, "big.png")
        with open(f_big_png, "wb") as f: f.write(os.urandom(1400 * 1024))
        f_log = os.path.join(self.tmp, "log.txt")
        with open(f_log, "w", encoding="utf-8") as f: f.write("LOG\n")

        ctx = {"dump_files": [f_dump], "error_files": [f_big_png], "snap_files": [], "artifacts": [], "log_file": f_log, "output_file": "", "run_name": "UT"}
        att = mail.prepare_attachments("@DUMPS; @ERRORS; @LOG", runtime_ctx=ctx, zip_mode=True, max_mb=1.0, mail_pack_dir=os.path.join(self.tmp, "pack"), base_dir=self.tmp)
        self.assertTrue(att["stripped_images"] and att["included_count"] == 2)
        self.assertLessEqual(os.path.getsize(att["zip_path"]), 1024 * 1024)

        orig_root, orig_json = mail.MAIL_PROFILES_ROOT, mail.MAIL_PROFILES_JSON
        try:
            mail.MAIL_PROFILES_ROOT = os.path.join(self.tmp, "profiles")
            mail.MAIL_PROFILES_JSON = os.path.join(mail.MAIL_PROFILES_ROOT, "profiles.json")
            self.assertEqual(mail.save_mail_profile({"alias": "MAIL_OPS", "owa_url": "https://outlook.cloud.microsoft/mail/", "max_mb": 10})["status"], "OK")
            self.assertEqual(mail.get_mail_profile("MAIL_OPS")["alias"], "MAIL_OPS")
            self.assertEqual(mail.delete_mail_profile("MAIL_OPS", wipe_session=True)["status"], "OK")
        finally:
            mail.MAIL_PROFILES_ROOT, mail.MAIL_PROFILES_JSON = orig_root, orig_json


class Test11StudioHelpersAndScheduler(unittest.TestCase):
    """Uji Pre-Flight AST, Excel Template, Debug Wrapper, Export ZIP & Scheduler."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_stu_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_helpers(self):
        tpl_path = os.path.join(self.tmp, "template.xlsx")
        rtpl = studio.generate_excel_template('mode: excel\nsession: A\n[LOOP]\nfill: "CIF" = [NO_CIF]\nsave: STATUS = OK\n', tpl_path)
        self.assertEqual(rtpl["status"], "OK")
        self.assertIn("NO_CIF", rtpl["columns"])
        self.assertFalse(studio.validate_config_preflight("mode: none\n[SETUP]\ncall: MISSING\n")["ok"])
        z_pkg = os.path.join(self.tmp, "pkg.zip")
        self.assertEqual(studio.export_module_package("TestMod", "mode: none\n[SETUP]\nsnap:\n", z_pkg)["status"], "OK")
        with zipfile.ZipFile(z_pkg, "r") as zf:
            self.assertIn("configs/TestMod.txt", zf.namelist())
            self.assertFalse(any(n.endswith(".enc") for n in zf.namelist()))
        sch_mgr = studio.SchedulerManager.__new__(studio.SchedulerManager)
        self.assertRegex(sch_mgr._compute_next_run({"enabled": True, "schedule_type": "daily", "time_hm": "08:00"}), r"^\d{4}-\d{2}-\d{2} 08:00$")


class Test12StudioUiV181QualityGate(unittest.TestCase):
    """Uji kualitas UI v18.1: 100% English controls (dropdown/label/button/table), Indonesian hover/hints, Smart Disabled Buttons, HTML/JS Integrity."""

    def test_ui_v18_1_standards(self):
        html = ui_mod.HTML_APP
        self.assertIn("5250 Desktop Automation", html)
        self.assertIn("syncAllButtonStates()", html)
        self.assertIn("renderDurationPickerHTML", html)
        self.assertIn("AUTO (.ws / .hod)", html)
        self.assertIn("session-busy-banner", html)
        self.assertIn("setPickerInteractMode", html)
        self.assertIn("toggleTermRecord", html)
        self.assertIn("openSubfileMapperModal", html)
        self.assertIn("quickInsertWaitScreen", html)
        self.assertIn("quickInsertReadLine24", html)
        self.assertIn("showVarAutocomplete", html)
        self.assertIn("autoLoadDesignerExcelCols", html)
        self.assertIn('id="term-keypad"', html)
        self.assertIn('id="subfile-modal"', html)
        self.assertIn('id="var-ac-menu"', html)
        self.assertIn("picker-fullscreen", html)
        self.assertNotIn("RUN CONFIG", html)

        # Verify Stop, Pause, Start, Test 1 Row, Undo, Redo, Save, Stop All start disabled
        for bid in ("btn-start-run", "btn-test-1row", "btn-pause-run", "btn-stop-run", "btn-undo", "btn-redo", "btn-save-mod", "btn-mon-stop-all", "btn-wb-clear-bp"):
            m = re.search(rf'<button[^>]*id="{bid}"[^>]*>', html)
            self.assertIsNotNone(m, f"Button {bid} not found")
            self.assertIn("disabled", m.group(0), f"Button {bid} must start disabled!")

        # Verify ZERO Indonesian dropdowns across all <select> elements
        selects = re.findall(r"<select[^>]*>[\s\S]*?</select>", html)
        id_words = re.compile(r"\b(sama|tidak|lebih|layar|benar|salah|mengandung|diawali|kosong|ada|tabel|ekspresi|bebas|cepat|lama|pad nol|tanggal|bersihkan|angka|potong|teks|huruf|besar|kecil|hapus|spasi|bilangan|bulat|desimal|rumus|ya|ikuti|warna|klasik|sesi|pilih|kirim|simpan|draf|gabung|lampirkan|asli|otomatis|profil|pertama|jam|mnt|hari|menit|detik|baru|daftar|polos|pemisah|kiri|kanan|bawah|tanpa|belum)\b", re.I)
        for sel in selects:
            opts = re.findall(r"<option[^>]*>([\s\S]*?)</option>", sel)
            for o in opts:
                clean = re.sub(r"\$\{[^}]+\}", "...", re.sub(r"\s+", " ", o)).strip()
                self.assertIsNone(id_words.search(clean), f"Indonesian text in dropdown option: {clean}")

        # Verify HTML div balance, 0 duplicate IDs, 0 missing JS functions
        html_only = html.split("<script>")[0]
        js_code = re.search(r"<script>([\s\S]*)</script>", html).group(1)
        self.assertEqual(len(re.findall(r"<div\b", html_only)), len(re.findall(r"</div>", html_only)))
        dups = {k: v for k, v in Counter(re.findall(r'id="([^"]+)"', html_only)).items() if v > 1}
        self.assertEqual(dups, {})
        defined_fns = set(re.findall(r"(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*\(", js_code))
        called_fns = set(re.findall(r'(?:onclick|onchange|oninput|onkeydown)="[^"]*?\b([A-Za-z_][A-Za-z0-9_]*)\(', html_only))
        js_builtins = {"if", "confirm", "prompt", "event", "api", "closeModal", "openModal", "getElementById", "stopPropagation", "showPicker", "then"}
        missing = [fn for fn in sorted(called_fns) if fn not in defined_fns and fn not in js_builtins]
        self.assertEqual(missing, [])

        # v18.0 Strict Gate: ZERO Indonesian control labels across static <label>/<button>/<th> and dynamic mk()/<label>/<th>
        ctrl_id_words = re.compile(r"\b(baris|kolom|arah|nilai|simpan|variabel|pencocok|rentang|opsional|kosong|semua|contoh|daftar|kotak|layar|pilih|tambah|hapus|batal|tutup|ubah|aktifkan|lewati|kanan|kiri|bawah|teks|panjang|tujuan|kirim|tombol|jeda|perintah|mentah|sumber|berkas|hasil|ulang|jalankan|hentikan|mulai|cari|sesi|sandi|profil|lampiran|subyek|isi|catatan|pesan|judul|syarat|ambil|hitung|olahan|huruf|angka|potong|bersihkan|pakai|buat|salin|tampilkan|sembunyikan|selesai|gagal|berhasil|baru|lama|otomatis|aktif|nonaktif|kembali|lanjut|eksekusi|berjalan|berhenti|batas|ukuran|detik|menit|jam|hari|uji|coba|konfirmasi|ketik|dicek|penerima|tanpa|spasi|pisah|sisipkan)\b", re.I)
        for tag in ("label", "button", "th"):
            for m in re.finditer(rf"<{tag}[^>]*>([\s\S]*?)</{tag}>", html_only):
                inner = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).strip()
                if inner:
                    self.assertIsNone(ctrl_id_words.search(inner), f"Indonesian text in static <{tag}>: {inner}")
        for m in re.finditer(r'mk\(\s*"([^"]+)"', js_code):
            self.assertIsNone(ctrl_id_words.search(m.group(1)), f"Indonesian text in dynamic mk(): {m.group(1)}")
        for tag in ("label", "th"):
            for m in re.finditer(rf"<{tag}[^>]*>([^<]+)</{tag}>", js_code):
                txt = re.sub(r"\$\{[^}]+\}", "", m.group(1)).strip()
                if txt:
                    self.assertIsNone(ctrl_id_words.search(txt), f"Indonesian text in dynamic <{tag}>: {txt}")




class Test13InteractiveTerminalAndRecorder(unittest.TestCase):
    """Uji Live Interactive Terminal (Persistent Worker), 5250 Color Codes, Smart Recorder & Auto-Release."""

    def test_encode_5250_color_codes(self):
        scr = [" " * 80 for _ in range(24)]
        scr[0] = " G01AMR Add New Customer".ljust(80)
        scr[3] = " Password . . : SECRET".ljust(80)
        scr[23] = "  KSM2010 Customer Type does not exist".ljust(80)
        eab = bytearray([0x02] * (24 * 80))
        for c in range(16, 22): eab[3 * 80 + c] = 0x40   # Red reverse block
        for c in range(2, 30): eab[23 * 80 + c] = 0x70   # White reverse bar
        flds = [{"row": 4, "col": 17, "len": 6, "prot": False, "disp": False, "hi": False, "num": False, "attr": 0x27}]
        codes = engine.encode_screen_color_codes(scr, all_fields=flds, eab_bytes=bytes(eab))
        self.assertEqual(len(codes), 24)
        self.assertEqual(len(codes[0]), 80)
        self.assertEqual(codes[3][16], "h")   # Non-display password masked
        self.assertEqual(codes[23][5], "W")   # White reverse bar on line 24
        self.assertEqual(codes[0][1], "g")    # Green normal text

    def test_resolve_field_record_hint_and_pass_masking(self):
        lines = [
            " Sign On                                                                        ",
            " User . . . . . : __________                                                    ",
            " Password . . . : __________                                                    ",
        ]
        fields = [
            {"idx": 1, "row": 2, "col": 19, "len": 10, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 2, "row": 3, "col": 19, "len": 10, "type": "PASS", "hidden": True, "protected": False, "value": ""},
        ]
        h_user = studio.resolve_field_record_hint(lines, fields, 2, 19)
        self.assertEqual(h_user["kind"], "fill")
        self.assertEqual(h_user["label"], "User . . . . . :")
        self.assertFalse(h_user["is_pass"])

        h_pass = studio.resolve_field_record_hint(lines, fields, 3, 20)
        self.assertEqual(h_pass["kind"], "fill")
        self.assertEqual(h_pass["label"], "Password . . . :")
        self.assertTrue(h_pass["is_pass"])

        h_raw = studio.resolve_field_record_hint(lines, fields, 1, 5)
        self.assertEqual(h_raw["kind"], "fill_at")
        self.assertFalse(h_raw["is_pass"])

    def test_interactive_terminal_manager_and_worker_command(self):
        self.assertIn('elseif ($cmd -eq "term_interact")', engine.PS_PCOMM_WORKER)
        tm = studio.InteractiveTerminalManager()
        calls = []

        def fake_ensure(sess):
            tm.session = sess

        def fake_call(payload):
            calls.append(payload)
            lines = [" " * 80 for _ in range(24)]
            lines[1] = " User . . . . . : USR01".ljust(80)
            return {
                "status": "OK", "rows": 24, "cols": 80, "lines": lines,
                "fields": [{"idx": 1, "row": 2, "col": 19, "len": 10, "type": "ALPHA", "hidden": False, "protected": False, "value": "USR01"}],
                "cursor_row": 2, "cursor_col": 24,
                "oia": {"ready": True, "code": 0, "status": "READY"},
                "all_fields": [], "eab_b64": "", "attr_b64": "",
            }

        tm._ensure_connected = fake_ensure
        tm._call = fake_call
        res = tm.interact("A", act="type", row=2, col=19, text="USR01", want_color=True, record=True)
        self.assertEqual(res["status"], "OK")
        self.assertEqual(res["cursor_row"], 2)
        self.assertEqual(len(res["color_rows"]), 24)
        self.assertEqual(res["record_hint"]["kind"], "fill")
        self.assertEqual(res["record_hint"]["label"], "User . . . . . :")

        res_key = tm.interact("A", act="key", key="F3", want_color=False)
        self.assertEqual(res_key["status"], "OK")
        self.assertEqual(calls[-1]["pcomm_key"], "[pf3]")
        self.assertTrue(calls[-1]["wait_ready"])



class Test14StandaloneMarkAndHiddenStripV16(unittest.TestCase):
    """Uji v16: perintah `mark:` terpisah (coord / text / field / clear) khusus snap/snap_err, dump polos tanpa mark, & penyembunyian DSPATR(ND)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_v16_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_dsl_roundtrip_mark_and_clean_snap(self):
        dsl = (
            "capture_mode: render_color\n[SETUP]\n"
            'mark: field "Alamat 1" | dir=right | slot=1 | style=fill | label="ALAMAT"\n'
            'mark: field "Account" | dir=right | slot=all | style=box\n'
            'mark: text "[VKSM]" | rows=4-20 | occurrence=all | case=yes | style=underline | label="KEY"\n'
            'mark: coord 4-5, 19, 10 | style=double | label="CIF" | color="#FF6B00" | width=4\n'
            "snap:\n"
            "snap_err: render\n"
            "dump: bukti_1.txt\n"
            "mark: clear\n"
        )
        cfg = core.parse_config(dsl)
        self.assertEqual(len(cfg["setup"]), 8)
        self.assertEqual(cfg["setup"][0], {
            "type": "mark", "mode": "field", "target": "Alamat 1",
            "dir": "right", "slot": "1", "line": "1", "style": "fill", "label": "ALAMAT",
        })
        self.assertEqual(cfg["setup"][1]["slot"], "all")
        self.assertEqual(cfg["setup"][2]["mode"], "text")
        self.assertEqual(cfg["setup"][2]["text"], "[VKSM]")
        self.assertEqual(cfg["setup"][3]["mode"], "coord")
        self.assertEqual(cfg["setup"][3]["end_row"], "5")
        self.assertEqual(cfg["setup"][4], {"type": "snap"})
        self.assertEqual(cfg["setup"][5], {"type": "snap_err", "mode": "render"})
        self.assertEqual(cfg["setup"][7], {"type": "mark", "mode": "clear"})

        ser = core.serialize_config(cfg)
        self.assertEqual(core.parse_config(ser)["setup"], cfg["setup"])

    def test_resolve_marks_and_png_rendering(self):
        scr = [" " * 80 for _ in range(24)]
        scr[3] = "  CIF Number  : 0009845120           VKSM : VKSM9021".ljust(80)
        scr[4] = "  Account     : 0012  123456  001".ljust(80)
        scr[7] = "  Alamat 1    : JL. SUDIRMAN KAV. 88".ljust(80)

        all_fields = [
            {"row": 5, "col": 17, "len": 4, "prot": False, "protected": False, "type": "NUM"},
            {"row": 5, "col": 23, "len": 6, "prot": False, "protected": False, "type": "NUM"},
            {"row": 5, "col": 31, "len": 3, "prot": False, "protected": False, "type": "NUM"},
            {"row": 8, "col": 17, "len": 25, "prot": False, "protected": False, "type": "ALPHA"},
        ]
        mark_steps = [
            {"type": "mark", "mode": "field", "target": "Alamat 1", "dir": "right", "slot": "1", "style": "fill", "label": "ALAMAT"},
            {"type": "mark", "mode": "field", "target": "Account", "dir": "right", "slot": "all", "style": "box"},
            {"type": "mark", "mode": "text", "text": "[VKSM]", "occurrence": "1", "style": "underline", "label": "KEY"},
            {"type": "mark", "mode": "coord", "row": "4", "col": "17", "len": "10", "style": "fill", "label": "CIF"},
        ]

        resolved = engine.resolve_mark_steps(mark_steps, scr, all_fields=all_fields, vars_dict={"VKSM": "VKSM9021"})
        self.assertEqual(len(resolved), 6)
        self.assertEqual((resolved[0]["row"], resolved[0]["col"], resolved[0]["len"]), (8, 17, 25))
        self.assertEqual((resolved[4]["row"], resolved[4]["col"], resolved[4]["len"]), (4, 45, 8))

        p_col = os.path.join(self.tmp, "m_color.png")
        p_cls = os.path.join(self.tmp, "m_classic.png")
        engine.render_screen_color_to_png(scr, p_col, all_fields=all_fields, marks=resolved)
        engine.render_screen_to_png(scr, p_cls, marks=resolved)
        for p in (p_col, p_cls):
            with Image.open(p) as im:
                rgb_im = im.convert("RGB")
                px_m = rgb_im.get_flattened_data() if hasattr(rgb_im, "get_flattened_data") else rgb_im.getdata()
                red_px = sum(1 for r, g, b in px_m if r >= 220 and g <= 70 and b <= 70)
                self.assertGreater(red_px, 250)

    def test_strip_hidden_nd_and_dump_without_marks(self):
        # Simulasi layar H15AMR dengan field Non-Display (DSPATR(ND) -> 0x27) di baris 02: "qQ T3;203;29"
        scr = [" " * 80 for _ in range(24)]
        scr[0] = " H15AMR E4309AH ENTRY           Add Sundry Item                29 SEP 2026".ljust(80)
        scr[1] = " qQ T3;203;29".ljust(80)
        scr[2] = " Account . . . . . . . . .  0001".ljust(80)
        scr[3] = " Transaction code  . . . .  ".ljust(80)

        # Tandai baris 02 kolom 2..13 sebagai Non-Display (disp=False & attr 0x27)
        all_fields = [
            {"row": 2, "col": 2, "len": 12, "prot": True, "protected": True, "disp": False, "attr": 0x27},
            {"row": 3, "col": 29, "len": 4, "prot": False, "protected": False, "disp": True, "type": "NUM"},
        ]

        # 1. Uji strip_hidden_5250_chars langsung
        cleaned = engine.strip_hidden_5250_chars(scr, all_fields=all_fields)
        self.assertEqual(cleaned[1].strip(), "")
        self.assertIn("H15AMR", cleaned[0])
        self.assertIn("0001", cleaned[2])

        # 2. Uji E2E: mark -> dump -> snap -> snap_err
        #    - dump: HARUS polos tanpa [RED MARK ANNOTATIONS], HARUS sembunyikan "qQ T3;203;29",
        #            dan TIDAK boleh menghabiskan antrean mark sebelum snap!
        #    - snap: & snap_err: HARUS tetap kena mark & dump error juga bebas "qQ T3;203;29"
        class _FakeBridge:
            session_name = "A"
            def get_screen(self):
                return list(scr)
            def get_screen_with_fields(self):
                return list(scr), list(all_fields)
            def get_screen_color_data(self):
                return {
                    "lines": list(scr), "all_fields": list(all_fields),
                    "eab_bytes": None, "attr_bytes": None, "cursor_pos": (3, 29),
                }
            def press(self, key):
                return {"ready": True, "code": 0, "status": "READY"}, ""

        out_dir = os.path.join(self.tmp, "out")
        os.makedirs(out_dir, exist_ok=True)
        eng = engine.RPAEngine.__new__(engine.RPAEngine)
        eng.headers = {
            "capture_log_dir": out_dir, "error_log_dir": out_dir, "dump_log_dir": out_dir,
            "capture_mode": "render_color", "dump_text_on_error": "yes",
        }
        eng.bridge = _FakeBridge()
        eng.logger = types.SimpleNamespace(write=lambda msg, lvl="INFO": None)
        eng.safety = types.SimpleNamespace(check_pause_and_stop=lambda lbl="": 0.0)
        eng.debug_mode = False
        eng.step_over_mode = False
        eng.cfg = {"subs": {}}
        eng.vars = {"ROW_INDEX": 1, "LAST_MARK_COUNT": 0}
        eng.artifacts = []
        eng.snap_files = []
        eng.error_files = []
        eng.dump_files = []
        eng._active_marks = []
        eng._marks_consumed = False
        eng._step_telemetry = {}
        eng.live_state_path = ""
        eng.monitor_state_path = ""
        eng._mon_state_cache = {"active": False}

        steps = core.parse_config(
            "[SETUP]\n"
            'mark: field "Account" | dir=right | slot=1 | style=fill | label="BRNM"\n'
            'mark: coord 1, 2, 6 | style=box\n'
            "dump: bukti_polos.txt\n"
            "snap:\n"
            "snap_err: render\n"
            "press: ENTER\n"
        )["setup"]

        eng.execute_steps(steps, "setup")

        # Mark TIDAK dihabiskan oleh dump:, melainkan kena di snap: & snap_err:, lalu bersih setelah press: ENTER
        self.assertEqual(eng.vars["LAST_MARK_COUNT"], 2)
        self.assertEqual(len(eng._active_marks), 0)
        self.assertEqual(len(eng.snap_files), 1)
        self.assertEqual(len(eng.error_files), 2)

        # Cek file dump: bersih dari qQ T3;203;29 DAN tanpa blok RED MARK ANNOTATIONS
        with open(os.path.join(out_dir, "bukti_polos.txt"), "r", encoding="utf-8") as f:
            dump_txt = f.read()
        self.assertNotIn("qQ T3;203;29", dump_txt)
        self.assertNotIn("RED MARK ANNOTATIONS", dump_txt)
        self.assertIn("Add Sundry Item", dump_txt)
        self.assertIn("0001", dump_txt)

        # Cek file dump_err dari snap_err: juga bersih dari qQ T3;203;29 & tanpa anotasi mark
        err_dumps = [p for p in eng.error_files if p.endswith(".txt")]
        self.assertEqual(len(err_dumps), 1)
        with open(err_dumps[0], "r", encoding="utf-8") as f:
            err_dump_txt = f.read()
        self.assertNotIn("qQ T3;203;29", err_dump_txt)
        self.assertNotIn("RED MARK ANNOTATIONS", err_dump_txt)

        # Pastikan fungsi format_dump_mark_annotations sudah dibersihkan
        self.assertFalse(hasattr(engine, "format_dump_mark_annotations"))

        # Cek UI v16 Live Preview & 3 tombol mark
        self.assertIn("chk-preview-marks", ui_mod.HTML_APP)
        self.assertIn("resolveMarksForPickerPreview", ui_mod.HTML_APP)
        self.assertIn("applyPicked('mark_field')", ui_mod.HTML_APP)
        self.assertIn("applyPicked('mark_text')", ui_mod.HTML_APP)
        self.assertIn("applyPicked('mark_coord')", ui_mod.HTML_APP)



class Test15DynamicCoordVariablesV161(unittest.TestCase):
    """Uji v16.1: dukungan variabel & ekspresi koordinat dinamis ([CURSOR_ROW], [CURSOR_COL], [CURSOR_ROW]+1) pada read, fill_at, type_at, cursor_at, dan mark: coord."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rpa_ut_v161_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_resolve_int_coord_and_dsl_roundtrip(self):
        v = {"CURSOR_ROW": 9, "CURSOR_COL": 12, "LEN_BARIS": "80"}
        self.assertEqual(engine.resolve_int_coord("5", v), 5)
        self.assertEqual(engine.resolve_int_coord("[CURSOR_ROW]", v), 9)
        self.assertEqual(engine.resolve_int_coord("[CURSOR_ROW]+1", v), 10)
        self.assertEqual(engine.resolve_int_coord("[CURSOR_COL] - 2", v), 10)
        self.assertEqual(engine.resolve_int_coord("[CURSOR_COL] + 3 - 1", v), 14)
        self.assertEqual(engine.resolve_int_coord("[LEN_BARIS]", v), 80)
        self.assertEqual(engine.resolve_int_coord("", v, default=7), 7)

        dsl = (
            "mode: none\n[SETUP]\n"
            'cursor_text: "A" | rows=5-20 | occurrence=1\n'
            "read: [VBARIS] = [CURSOR_ROW], 1, 80\n"
            "read: [VKOL] = [CURSOR_ROW], [CURSOR_COL]+3, 10\n"
            "fill_at: [CURSOR_ROW], 2 = X | field_exit=yes\n"
            "type_at: [CURSOR_ROW]+1, [CURSOR_COL] = OK\n"
            "cursor_at: [CURSOR_ROW]+1, 1\n"
            'mark: coord [CURSOR_ROW], 1, 80 | style=fill | label="KETEMU"\n'
            "snap:\n"
        )
        cfg = core.parse_config(dsl)
        self.assertEqual(cfg["setup"][1], {"type": "read", "var": "VBARIS", "row": "[CURSOR_ROW]", "col": "1", "len": "80"})
        self.assertEqual(cfg["setup"][2], {"type": "read", "var": "VKOL", "row": "[CURSOR_ROW]", "col": "[CURSOR_COL]+3", "len": "10"})
        self.assertEqual(cfg["setup"][3]["row"], "[CURSOR_ROW]")
        self.assertEqual(cfg["setup"][4]["row"], "[CURSOR_ROW]+1")
        self.assertEqual(cfg["setup"][4]["col"], "[CURSOR_COL]")
        self.assertEqual(cfg["setup"][6]["row"], "[CURSOR_ROW]")
        ser = core.serialize_config(cfg)
        self.assertEqual(core.parse_config(ser)["setup"], cfg["setup"])

    def test_e2e_cursor_text_then_read_full_row_and_actions(self):
        scr = [" " * 80 for _ in range(24)]
        scr[0] = " SUBFILE LIST ACCOUNT".ljust(80)
        scr[8] = "  _  0001-123456   A   HENDRAWAN PRATAMA           ACTIVE".ljust(80)
        scr[9] = "  _  0001-999999   B   NASABAH LAIN                ACTIVE".ljust(80)

        recorded = {"fill_at": [], "type_at": [], "cursor_at": []}

        class _FakeBridge:
            session_name = "A"
            def get_screen(self):
                return list(scr)
            def get_screen_color_data(self):
                return {"lines": list(scr), "all_fields": [], "eab_bytes": None, "attr_bytes": None, "cursor_pos": (9, 20)}
            def set_cursor(self, r, c):
                pass
            def cursor_text(self, text_spec, rows_spec="", occurrence="1", offset_col=0, case_sensitive=False):
                # Gunakan logika asli PcommBridge.cursor_text
                return engine.PcommBridge.cursor_text(self, text_spec, rows_spec, occurrence, offset_col, case_sensitive)
            def cursor_at(self, r, c):
                recorded["cursor_at"].append((int(r), int(c)))
                return True, int(r), int(c), "OK"
            def read(self, row, col, length):
                ln = scr[int(row) - 1]
                return ln[int(col) - 1 : int(col) - 1 + int(length)].strip()
            def fill_at(self, row, col, val, field_exit=False):
                recorded["fill_at"].append((int(row), int(col), str(val), bool(field_exit)))
            def type_at(self, row, col, val):
                recorded["type_at"].append((int(row), int(col), str(val)))

        out_dir = os.path.join(self.tmp, "out")
        os.makedirs(out_dir, exist_ok=True)
        eng = engine.RPAEngine.__new__(engine.RPAEngine)
        eng.headers = {
            "capture_log_dir": out_dir, "error_log_dir": out_dir, "dump_log_dir": out_dir,
            "capture_mode": "render_color", "dump_text_on_error": "no",
        }
        eng.bridge = _FakeBridge()
        eng.logger = types.SimpleNamespace(write=lambda msg, lvl="INFO": None)
        eng.safety = types.SimpleNamespace(check_pause_and_stop=lambda lbl="": 0.0)
        eng.debug_mode = False
        eng.step_over_mode = False
        eng.cfg = {"subs": {}}
        eng.tables = {}
        eng.vars = {
            "ROW_INDEX": 1, "LAST_MARK_COUNT": 0,
            "CURSOR_OK": False, "CURSOR_ROW": 0, "CURSOR_COL": 0, "CURSOR_REASON": "",
            "READ_OK": True, "READ_REASON": "OK",
        }
        eng.artifacts = []
        eng.snap_files = []
        eng.error_files = []
        eng.dump_files = []
        eng._active_marks = []
        eng._marks_consumed = False
        eng._step_telemetry = {}
        eng.live_state_path = ""
        eng.monitor_state_path = ""
        eng._mon_state_cache = {"active": False}

        steps = core.parse_config(
            "[SETUP]\n"
            'cursor_text: "A" | rows=5-20 | occurrence=1\n'
            "if: [CURSOR_OK] == True {\n"
            "    read: [VBARIS] = [CURSOR_ROW], 1, 80\n"
            "    read: [VNAMA] = [CURSOR_ROW], [CURSOR_COL]+4, 17\n"
            "    fill_at: [CURSOR_ROW], 3 = X | field_exit=yes\n"
            '    mark: coord [CURSOR_ROW], 1, 80 | style=fill | label="ROW9"\n'
            "    snap:\n"
            "    type_at: [CURSOR_ROW]+1, 3 = Y\n"
            "    cursor_at: [CURSOR_ROW]+1, 6\n"
            "}\n"
            'cursor_text: "TIDAK_ADA" | rows=5-20\n'
            "read: [VGAGAL] = [CURSOR_ROW], 1, 80\n"
        )["setup"]

        eng.execute_steps(steps, "setup")

        self.assertEqual(eng.vars["VBARIS"], "_  0001-123456   A   HENDRAWAN PRATAMA           ACTIVE")
        self.assertEqual(eng.vars["VNAMA"], "HENDRAWAN PRATAMA")
        self.assertEqual(recorded["fill_at"], [(9, 3, "X", True)])
        self.assertEqual(recorded["type_at"], [(10, 3, "Y")])
        self.assertEqual(recorded["cursor_at"], [(10, 6)])
        self.assertEqual(eng.vars["LAST_MARK_COUNT"], 1)
        self.assertEqual(len(eng.snap_files), 1)
        # Saat cursor_text tidak ketemu (CURSOR_ROW == 0), read tidak crash melainkan set READ_OK = False
        self.assertFalse(eng.vars["READ_OK"])
        self.assertEqual(eng.vars["VGAGAL"], "")
        self.assertIn("INVALID_COORD(0,1,80)", eng.vars["READ_REASON"])



class Test16StrictSingleRowAndDirectionV162(unittest.TestCase):
    """Uji v16.2: fokus ketat 1 baris & 1 arah (anti-bocor) pada fill_row, fill_smart, focus_smart, fill, dan mark: field."""

    def test_fill_row_strict_direction_single_row_and_stop(self):
        scr = [" " * 80 for _ in range(24)]
        scr[7] = "  _   IDR   ACTIVE    ____".ljust(80)   # Row 8: field kiri (col 3) & kanan (col 23)
        scr[8] = "      USD   ACTIVE    ____".ljust(80)   # Row 9: HANYA field kanan (col 23), TIDAK ada field kiri
        scr[9] = "  _   EUR   ACTIVE        ".ljust(80)   # Row 10: HANYA field kiri (col 3), TIDAK ada field kanan
        scr[10] = "  _   IDR   PENDING   ____".ljust(80)  # Row 11: duplikat "IDR" (tidak boleh ikut terisi!)
        fields = [
            {"idx": 1, "row": 8, "col": 3, "len": 1, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 2, "row": 8, "col": 23, "len": 4, "type": "NUM", "protected": False, "value": ""},
            {"idx": 3, "row": 9, "col": 23, "len": 4, "type": "NUM", "protected": False, "value": ""},
            {"idx": 4, "row": 10, "col": 3, "len": 1, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 5, "row": 11, "col": 3, "len": 1, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 6, "row": 11, "col": 23, "len": 4, "type": "NUM", "protected": False, "value": ""},
        ]

        filled = []
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.logger = types.SimpleNamespace(write=lambda msg, lvl="INFO": None)
        br.get_screen_with_fields = lambda: (list(scr), list(fields))
        br.fill_at = lambda r, c, v, field_exit=False, field_len=0: filled.append((int(r), int(c), str(v)))

        # 1. Row 8 "IDR" dir=left -> HANYA isi (8, 3), berhenti dan TIDAK bocor ke Row 11!
        ok, rsn = br.fill_row("IDR", "X", dir_mode="left", rows_spec="8-12")
        self.assertTrue(ok)
        self.assertEqual(rsn, "OK")
        self.assertEqual(filled, [(8, 3, "X")])

        # 2. Row 8 "IDR" dir=right -> HANYA isi (8, 23)
        filled.clear()
        ok, rsn = br.fill_row("IDR", "99", dir_mode="right", rows_spec="8-12")
        self.assertTrue(ok)
        self.assertEqual(filled, [(8, 23, "99")])

        # 3. Row 9 "USD" dir=left (tidak ada field di kiri) -> WAJIB GAGAL, TIDAK bocor ke kanan (9, 23)!
        filled.clear()
        ok, rsn = br.fill_row("USD", "X", dir_mode="left", rows_spec="8-12")
        self.assertFalse(ok)
        self.assertEqual(rsn, "FIELD_NOT_FOUND_LEFT_IN_ROW")
        self.assertEqual(filled, [])

        # 4. Row 10 "EUR" dir=right (tidak ada field di kanan) -> WAJIB GAGAL, TIDAK bocor ke kiri (10, 3)!
        filled.clear()
        ok, rsn = br.fill_row("EUR", "99", dir_mode="right", rows_spec="8-12")
        self.assertFalse(ok)
        self.assertEqual(rsn, "FIELD_NOT_FOUND_RIGHT_IN_ROW")
        self.assertEqual(filled, [])

        # 5. Single-row rows_spec="11" -> hanya memindai baris 11, TIDAK nyangkut di baris 8!
        filled.clear()
        ok, rsn = br.fill_row("IDR", "Z", dir_mode="left", rows_spec="11")
        self.assertTrue(ok)
        self.assertEqual(filled, [(11, 3, "Z")])

    def test_fill_smart_and_focus_smart_no_cross_row_leak(self):
        scr = [" " * 80 for _ in range(24)]
        scr[3] = "  ___   Status   ____".ljust(80)    # Row 4: field kiri (3) & kanan (18)
        scr[4] = "                 ____".ljust(80)    # Row 5: multiline di bawah kanan #1
        scr[6] = "  ReadOnlyLabel".ljust(80)          # Row 7: TIDAK ada field input sama sekali
        scr[7] = "  NextRowField : ____".ljust(80)    # Row 8: field milik baris berikutnya
        fields = [
            {"idx": 1, "row": 4, "col": 3, "len": 3, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 2, "row": 4, "col": 18, "len": 4, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 3, "row": 5, "col": 18, "len": 4, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 4, "row": 8, "col": 18, "len": 4, "type": "ALPHA", "protected": False, "value": ""},
        ]

        filled = []
        tab_fallback_called = []
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.logger = types.SimpleNamespace(write=lambda msg, lvl="INFO": None)
        br.get_screen_with_fields = lambda: (list(scr), list(fields))
        br.fill_at = lambda r, c, v, field_exit=False, field_len=0: filled.append((int(r), int(c), str(v)))
        br.fill = lambda lbl, val, field_exit=False: (tab_fallback_called.append(lbl) or True)
        br.focus = lambda lbl: (tab_fallback_called.append(lbl) or True)
        br.set_cursor = lambda r, c: filled.append(("CUR", int(r), int(c)))

        # 1. dir=left pada baris yang punya field kanan+kiri -> WAJIB temukan field kiri (4, 3)!
        ok, rsn = br.fill_smart("Status", "ABC", dir_mode="left", slot=1)
        self.assertTrue(ok)
        self.assertEqual(filled, [(4, 3, "ABC")])

        # 2. dir=right pada baris tanpa field (Row 7) -> WAJIB GAGAL, TIDAK fallback [tab] ke Row 8!
        filled.clear()
        ok, rsn = br.fill_smart("ReadOnlyLabel", "BAD", dir_mode="right", slot=1)
        self.assertFalse(ok)
        self.assertEqual(rsn, "FIELD_NOT_FOUND_RIGHT_IN_ROW")
        self.assertEqual(filled, [])
        self.assertEqual(tab_fallback_called, [])

        # 3. focus_smart pada baris tanpa field -> WAJIB GAGAL tanpa fallback [tab]
        ok, rsn = br.focus_smart("ReadOnlyLabel", dir_mode="right", slot=1)
        self.assertFalse(ok)
        self.assertEqual(tab_fallback_called, [])

        # 4. detect_label_candidate_fields(dir_filter="right") fokus 1 baris (tidak seret Row 5)
        r_only = core.detect_label_candidate_fields(scr, fields, 4, 9, 14, dir_filter="right")
        self.assertEqual([(c["row"], c["col"]) for c in r_only], [(4, 18)])

        # 5. Guard [tab] 1 baris hadir di PS_PCOMM_WORKER
        self.assertIn("$cr -ne $r -or $cc -le $endCol", engine.PS_PCOMM_WORKER)

    def test_mark_field_strict_single_row_and_direction(self):
        scr = [" " * 80 for _ in range(24)]
        scr[3] = "  ___   Status   ____  ____".ljust(80)  # Row 4: kiri (3), kanan (18, 24)
        scr[4] = "                 ____".ljust(80)        # Row 5: multiline (tidak boleh ikut saat slot=all line=1)
        scr[6] = "  OnlyRight   :  ____".ljust(80)        # Row 7: hanya ada field kanan
        scr[7] = "  ____".ljust(80)                       # Row 8: bawah Row 7
        fields = [
            {"idx": 1, "row": 4, "col": 3, "len": 3, "type": "ALPHA", "prot": False, "protected": False},
            {"idx": 2, "row": 4, "col": 18, "len": 4, "type": "ALPHA", "prot": False, "protected": False},
            {"idx": 3, "row": 4, "col": 24, "len": 4, "type": "ALPHA", "prot": False, "protected": False},
            {"idx": 4, "row": 5, "col": 18, "len": 4, "type": "ALPHA", "prot": False, "protected": False},
            {"idx": 5, "row": 7, "col": 18, "len": 4, "type": "ALPHA", "prot": False, "protected": False},
            {"idx": 6, "row": 8, "col": 3, "len": 4, "type": "ALPHA", "prot": False, "protected": False},
        ]

        # 1. mark: field "Status" | dir=right | slot=all -> HANYA Row 4 (col 18 & 24), TIDAK bocor ke Row 5!
        res_r = engine.resolve_mark_steps(
            [{"type": "mark", "mode": "field", "target": "Status", "dir": "right", "slot": "all", "style": "fill"}],
            scr, all_fields=fields,
        )
        self.assertEqual([(m["row"], m["col"]) for m in res_r], [(4, 18), (4, 24)])

        # 2. mark: field "Status" | dir=left | slot=1 -> HANYA Row 4 col 3!
        res_l = engine.resolve_mark_steps(
            [{"type": "mark", "mode": "field", "target": "Status", "dir": "left", "slot": "1", "style": "fill"}],
            scr, all_fields=fields,
        )
        self.assertEqual([(m["row"], m["col"]) for m in res_l], [(4, 3)])

        # 3. mark: field "OnlyRight" | dir=left -> 0 mark (TIDAK bocor ke kanan atau Row 8!)
        res_none = engine.resolve_mark_steps(
            [{"type": "mark", "mode": "field", "target": "OnlyRight", "dir": "left", "slot": "1", "style": "fill"}],
            scr, all_fields=fields,
        )
        self.assertEqual(res_none, [])

        # 4. Verifikasi Picker UI JS menggunakan dirFilter ketat
        self.assertIn("computeLocalCandidatesForSelection(foundPos, dWant)", ui_mod.HTML_APP)



class Test17MultiFieldFlexMatchAndNullSanitizeV163(unittest.TestCase):
    """Uji v16.3: normalisasi karakter NULL (\\x00) & pencocokan spasi fleksibel antar-field (blok 2 field input -> isi/mark field ke-3)."""

    def test_null_sanitize_and_flex_whitespace_helpers(self):
        # Baris 5250 dengan byte NULL (\x00) di sisa Field 1 + 3 spasi antar Field 1 & Field 2
        raw_lines = [
            "  0001\x00\x00 123456   ________",
            "  0001   999999   ________",
        ]
        clean = core.normalize_5250_lines(raw_lines)
        self.assertNotIn("\x00", clean[0])
        self.assertEqual(len(clean[0]), len(raw_lines[0]))

        # Pencarian 1 spasi "0001 123456" HARUS cocok dengan "0001\x00\x00 123456" dan mengembalikan col_end aktual (15)
        pos = core.find_first_text_pos_in_lines(raw_lines, "0001 123456")
        self.assertEqual(pos, (1, 3, 15))

        # Pencarian dengan banyak spasi pun tetap cocok di baris 2
        pos2 = core.find_first_text_pos_in_lines(raw_lines, "0001    999999")
        self.assertEqual(pos2, (2, 3, 15))

        # exists() cocok pada baris sama meski beda jumlah spasi/NULL, tapi TIDAK boleh cocok lintas baris!
        scr_txt = "\n".join(raw_lines)
        self.assertTrue(core.eval_condition('exists("0001 123456")', {}, {}, scr_txt))
        self.assertFalse(core.eval_condition('exists("123456 0001")', {}, {}, scr_txt))

    def test_block_two_input_fields_then_fill_cursor_and_mark_field3(self):
        # Kasus nyata: 3 field input sejajar di baris 8 (Field 1: col 3 len 6, Field 2: col 10 len 6, Field 3: col 19 len 8)
        # Field 1 terisi "0001" + 2 karakter NULL (\x00\x00) + 1 spasi atribut -> total 3 jarak ke Field 2 "123456"
        scr = [" " * 80 for _ in range(24)]
        scr[7] = ("  0001\x00\x00 123456   ________").ljust(80)
        scr[8] = ("  0001   777777   ________").ljust(80)
        fields = [
            {"idx": 1, "row": 8, "col": 3, "len": 6, "type": "NUM", "prot": False, "protected": False, "value": "0001"},
            {"idx": 2, "row": 8, "col": 10, "len": 6, "type": "NUM", "prot": False, "protected": False, "value": "123456"},
            {"idx": 3, "row": 8, "col": 19, "len": 8, "type": "ALPHA", "prot": False, "protected": False, "value": ""},
            {"idx": 4, "row": 9, "col": 3, "len": 6, "type": "NUM", "prot": False, "protected": False, "value": "0001"},
            {"idx": 5, "row": 9, "col": 10, "len": 6, "type": "NUM", "prot": False, "protected": False, "value": "777777"},
            {"idx": 6, "row": 9, "col": 19, "len": 8, "type": "ALPHA", "prot": False, "protected": False, "value": ""},
        ]

        filled = []
        cursor_moves = []
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.logger = types.SimpleNamespace(write=lambda msg, lvl="INFO": None)
        br.get_screen = lambda: list(scr)
        br.get_screen_with_fields = lambda: (list(scr), list(fields))
        br.fill_at = lambda r, c, v, field_exit=False, field_len=0: filled.append((int(r), int(c), str(v)))
        br.set_cursor = lambda r, c: cursor_moves.append((int(r), int(c)))

        # 1. cursor_text dengan teks gabungan 2 field ("0001 123456") -> KETEMU di Row 8, Col 3!
        ok, cr, cc, rsn, _tg = br.cursor_text("0001 123456", rows_spec="5-15")
        self.assertTrue(ok, f"cursor_text failed: {rsn}")
        self.assertEqual((cr, cc), (8, 3))

        # 2. fill_row dir=right dengan teks gabungan 2 field -> LANGSUNG isi Field ke-3 (Row 8, Col 19)!
        ok, rsn = br.fill_row("0001 123456", "VAL3", dir_mode="right", rows_spec="5-15")
        self.assertTrue(ok, f"fill_row failed: {rsn}")
        self.assertEqual(filled, [(8, 19, "VAL3")])

        # 3. fill_smart dir=right slot=1 dengan teks gabungan 2 field -> LANGSUNG isi Field ke-3 (Row 8, Col 19)!
        filled.clear()
        ok, rsn = br.fill_smart("0001 123456", "SMART3", dir_mode="right", slot=1)
        self.assertTrue(ok, f"fill_smart failed: {rsn}")
        self.assertEqual(filled, [(8, 19, "SMART3")])

        # 4. fill_row pada baris kedua ("0001 777777") -> isi Field ke-3 di Row 9, Col 19!
        filled.clear()
        ok, rsn = br.fill_row("0001 777777", "ROW9", dir_mode="right", rows_spec="5-15")
        self.assertTrue(ok)
        self.assertEqual(filled, [(9, 19, "ROW9")])

        # 5. mark: field "0001 123456" | dir=right | slot=1 -> menandai Field ke-3 (Row 8, Col 19, Len 8)!
        m_fld = engine.resolve_mark_steps(
            [{"type": "mark", "mode": "field", "target": "0001 123456", "dir": "right", "slot": "1", "style": "fill"}],
            scr, all_fields=fields,
        )
        self.assertEqual([(m["row"], m["col"], m["len"]) for m in m_fld], [(8, 19, 8)])

        # 6. mark: text "0001 123456" -> menandai bentangan penuh Field 1 + spasi + Field 2 (Row 8, Col 3, Len 13)!
        m_txt = engine.resolve_mark_steps(
            [{"type": "mark", "mode": "text", "text": "0001 123456", "style": "box"}],
            scr, all_fields=fields,
        )
        self.assertEqual([(m["row"], m["col"], m["len"]) for m in m_txt], [(8, 3, 13)])

        # 7. Verifikasi worker PowerShell & UI Picker sudah memakai sanitasi NULL & flex match
        self.assertIn(".Replace([char]0, ' ')", engine.PS_PCOMM_WORKER)
        self.assertIn("$flexPat", engine.PS_PCOMM_WORKER)
        self.assertIn(".Replace([char]0, ' ')", studio.PS_GRAB_SCREEN_SCRIPT)
        self.assertIn("findFlexMatchesInLine", ui_mod.HTML_APP)



class Test18PsWorkerCmdlineLimitGuardV164(unittest.TestCase):
    """Uji v16.4: proteksi permanen anti [WinError 206] (CreateProcessW > 32.767 char) lewat GZip+Base64 env chunking + -EncodedCommand."""

    def test_ps_pcomm_worker_launch_under_windows_limit_and_lossless(self):
        import base64 as _b64
        import gzip as _gz
        import subprocess as _sp

        cmd, env = engine.build_ps_launch_args(engine.PS_PCOMM_WORKER, ps_exe=r"C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe")
        cmdline = _sp.list2cmdline(cmd)
        # Batas keras Windows CreateProcessW adalah 32.767 karakter — bootstrap baru hanya ~1.500 karakter!
        self.assertLess(len(cmdline), 4000, f"Command line terlalu panjang: {len(cmdline)}")
        self.assertIn("-EncodedCommand", cmd)

        # Verifikasi isi bootstrap UTF-16LE dapat di-decode dan tidak mengandung tanda petik ganda rawan strip
        dec_boot = _b64.b64decode(cmd[-1]).decode("utf-16le")
        self.assertIn("_RPA_PS_GZ_", dec_boot)
        self.assertIn("GZipStream", dec_boot)
        self.assertIn("[scriptblock]::Create($code)", dec_boot)

        # Rekonstruksi payload dari env _RPA_PS_GZ_0..N harus 100% identik dengan PS_PCOMM_WORKER asli
        parts = []
        i = 0
        while f"_RPA_PS_GZ_{i}" in env:
            chunk = env[f"_RPA_PS_GZ_{i}"]
            self.assertLessEqual(len(chunk), 16000)
            parts.append(chunk)
            i += 1
        self.assertGreaterEqual(len(parts), 1)
        recovered = _gz.decompress(_b64.b64decode("".join(parts))).decode("utf-8")
        self.assertEqual(recovered, engine.PS_PCOMM_WORKER)

    def test_multichunk_and_no_raw_worker_on_cmdline(self):
        import base64 as _b64
        import gzip as _gz

        # Uji skrip raksasa acak yang memaksa lebih dari 1 chunk env
        big_script = "\n".join(f"# line {n} {n * 1234567:x}" for n in range(2500))
        cmd, env = engine.build_ps_launch_args(big_script, chunk_size=4096)
        parts = []
        i = 0
        while f"_RPA_PS_GZ_{i}" in env:
            self.assertLessEqual(len(env[f"_RPA_PS_GZ_{i}"]), 4096)
            parts.append(env[f"_RPA_PS_GZ_{i}"])
            i += 1
        self.assertGreater(len(parts), 1)
        self.assertEqual(_gz.decompress(_b64.b64decode("".join(parts))).decode("utf-8"), big_script)

        # Pastikan tidak ada lagi pemanggilan langsung `[PS_WIN_PATH, "-NoProfile", "-Command", PS_PCOMM_WORKER]`
        for fn in ("rpa_engine_as400.py", "rpa_studio.py"):
            with open(os.path.join(HERE, fn), "r", encoding="utf-8") as f:
                src_txt = f.read()
            self.assertNotIn('"-Command", PS_PCOMM_WORKER', src_txt, f"Masih ada raw -Command PS_PCOMM_WORKER di {fn}!")
            self.assertIn("build_ps_launch_args(PS_PCOMM_WORKER", src_txt)


class Test19StrictSameRowSmartFill(unittest.TestCase):
    """Uji ketat Smart Fill: arah right & left WAJIB hanya mengambil field pada baris yang sama (Picker, Scan Form, dan Runtime)."""

    def test_smart_fill_picker_and_scan_never_leak_cross_row(self):
        scr = [" " * 80 for _ in range(24)]
        scr[7] = "  Nama   :        __________  ____".ljust(80)   # Row 8: 2 field kanan (col 19 & 31)
        scr[8] = "  ID     :        __________".ljust(80)         # Row 9: label 2 huruf + field sejajar (TIDAK boleh terseret!)
        scr[9] = "                  __________".ljust(80)         # Row 10: tanpa label + field sejajar (TIDAK boleh terseret!)
        scr[10] = "  No     :        __________".ljust(80)        # Row 11: label 2 huruf + field sejajar (TIDAK boleh terseret!)
        fields = [
            {"idx": 1, "row": 8, "col": 19, "len": 10, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 2, "row": 8, "col": 31, "len": 4, "type": "NUM", "protected": False, "value": ""},
            {"idx": 3, "row": 9, "col": 19, "len": 10, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 4, "row": 10, "col": 19, "len": 10, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 5, "row": 11, "col": 19, "len": 10, "type": "ALPHA", "protected": False, "value": ""},
        ]

        # 1. Default detect_label_candidate_fields (dipakai Picker + SMART FILL): HANYA Row 8!
        cands = core.detect_label_candidate_fields(scr, fields, 8, 3, 6)
        self.assertEqual([(c["dir"], c["slot"], c["row"], c["col"]) for c in cands], [
            ("right", 1, 8, 19),
            ("right", 2, 8, 31),
        ])

        # 2. scan_screen_form_fields: grup "Nama   :" (short_label="Nama") HANYA boleh punya kandidat Row 8!
        groups = core.scan_screen_form_fields(scr, fields)
        nama_grp = next((g for g in groups if g.get("short_label") == "Nama" or g["label"].startswith("Nama")), None)
        self.assertIsNotNone(nama_grp)
        self.assertTrue(nama_grp["label"].endswith(":"))
        self.assertTrue(all(c["row"] == 8 for c in nama_grp["candidates"]))
        self.assertEqual([c["col"] for c in nama_grp["candidates"]], [19, 31])

        # 3. grab_screen_with_candidates (backend API /api/pcomm/screen): HANYA Row 8!
        orig_run = studio.run_ps_json
        try:
            studio.run_ps_json = lambda script, payload_obj=None, timeout=12: {
                "status": "OK", "rows": 24, "cols": 80, "lines": list(scr), "fields": list(fields),
            }
            res = studio.grab_screen_with_candidates("A", label="Nama", row=8, col_start=3, col_end=6)
            self.assertEqual(res["status"], "OK")
            self.assertEqual([(c["row"], c["col"], c["dir"]) for c in res["candidates"]], [
                (8, 19, "right"),
                (8, 31, "right"),
            ])
        finally:
            studio.run_ps_json = orig_run

    def test_left_slot_consistency_and_runtime_strict_single_row(self):
        scr = [" " * 80 for _ in range(24)]
        scr[9] = "  ___  ____   CIF 1234567".ljust(80)    # Row 10: 2 field kiri (col 3 & col 8)
        scr[10] = "  ___  ____   CIF 7654321".ljust(80)   # Row 11: baris lain (TIDAK boleh terseret!)
        fields = [
            {"idx": 1, "row": 10, "col": 3, "len": 3, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 2, "row": 10, "col": 8, "len": 4, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 3, "row": 11, "col": 3, "len": 3, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 4, "row": 11, "col": 8, "len": 4, "type": "ALPHA", "protected": False, "value": ""},
        ]

        # 1. Picker auto-scan & explicit dir_filter="left" WAJIB konsisten (slot #1 = terdekat di kiri = col 8, slot #2 = col 3) & hanya Row 10
        auto_c = core.detect_label_candidate_fields(scr, fields, 10, 15, 25)
        filt_c = core.detect_label_candidate_fields(scr, fields, 10, 15, 25, dir_filter="left")
        self.assertEqual([(c["slot"], c["row"], c["col"]) for c in auto_c], [(1, 10, 8), (2, 10, 3)])
        self.assertEqual([(c["slot"], c["row"], c["col"]) for c in filt_c], [(1, 10, 8), (2, 10, 3)])

        # 2. Runtime fill_smart: slot #1 -> (10, 8), slot #2 -> (10, 3), slot #3 -> gagal tanpa bocor ke Row 11
        filled = []
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.logger = types.SimpleNamespace(write=lambda msg, lvl="INFO": None)
        br.get_screen_with_fields = lambda: (list(scr), list(fields))
        br.fill_at = lambda r, c, v, field_exit=False, field_len=0: filled.append((int(r), int(c), str(v)))

        ok1, _ = br.fill_smart("CIF 1234567", "AA", dir_mode="left", slot=1)
        ok2, _ = br.fill_smart("CIF 1234567", "BB", dir_mode="left", slot=2)
        ok3, rsn3 = br.fill_smart("CIF 1234567", "CC", dir_mode="left", slot=3)
        ok4, _ = br.fill_smart("CIF 1234567", "DD", dir_mode="right", slot=1)
        self.assertTrue(ok1)
        self.assertTrue(ok2)
        self.assertFalse(ok3)
        self.assertIn("SLOT_NOT_FOUND", rsn3)
        self.assertFalse(ok4)
        self.assertEqual(filled, [(10, 8, "AA"), (10, 3, "BB")])

        # 3. Verifikasi studio_ui.py JS tidak lagi menyeret baris bawah untuk right/left
        html = ui_mod.HTML_APP
        self.assertNotIn("Multiline below Right #1", html)
        self.assertIn('if (d === "right" || d === "left") return Number(cd.row) === info.r;', html)

    def test_short_label_boundary_spec_smart_routing_and_ps_hardening_v165(self):
        # 1. Boundary Guard untuk label pendek 2 huruf pada baris yang sama (ID:, No:, RW:)
        lines = [
            "  Account : ____   ID : ______   No : ___                                       ",
            "  RT : ___   RW : ___                                                           ",
        ]
        fields = [
            {"idx": 1, "row": 1, "col": 13, "len": 4, "type": "NUM", "protected": False, "value": ""},
            {"idx": 2, "row": 1, "col": 25, "len": 6, "type": "ALPHA", "protected": False, "value": ""},
            {"idx": 3, "row": 1, "col": 39, "len": 3, "type": "NUM", "protected": False, "value": ""},
            {"idx": 4, "row": 2, "col": 8, "len": 3, "type": "NUM", "protected": False, "value": ""},
            {"idx": 5, "row": 2, "col": 19, "len": 3, "type": "NUM", "protected": False, "value": ""},
        ]
        # Account hanya boleh ambil col 13, berhenti di "ID :" (TIDAK mencuri col 25 & 39!)
        self.assertEqual([c["col"] for c in core.detect_label_candidate_fields(lines, fields, 1, 3, 9)], [13])
        # RT hanya boleh ambil col 8, berhenti di "RW :" (TIDAK mencuri col 19!)
        self.assertEqual([c["col"] for c in core.detect_label_candidate_fields(lines, fields, 2, 3, 4)], [8])

        # 2. Single-field + SMART FILL (hasil roundtrip DSL dengan spec=NUM(4) tanpa dir/slot eksplisit)
        #    WAJIB tetap mengeksekusi fill_smart (bukan fallback [tab] mentah) & mendukung slot variabel!
        tmp_d = tempfile.mkdtemp(prefix="rpa_ut_v165_")
        try:
            dsl = (
                f'mode: none\nlog_dir: {tmp_d}\naudit_pack: no\n'
                '[SETUP]\nvar: [SL] = 1\n'
                'fill: "Account" = 1234 | spec=NUM(4) | field_exit=yes\n'
                'read_near: [VOUT] = "Account" | slot=[SL] | len= 10 \n'
            )
            cfg = core.parse_config(dsl, name="SMART_SPEC_V165")
            eng = engine.RPAEngine(cfg)
            smart_calls = []
            raw_fill_calls = []
            rn_calls = []

            class _SmartMockBridge:
                session_name = "A"
                def start(self): pass
                def close(self): pass
                def fill(self, lbl, val, field_exit=False):
                    raw_fill_calls.append((lbl, val))
                    return True
                def fill_smart(self, lbl, val, dir_mode="right", slot=1, line=1, field_exit=False):
                    smart_calls.append((lbl, val, dir_mode, slot, line, field_exit))
                    return True, "OK"
                def read_near(self, lbl, dir_mode="right", slot=1, length=20):
                    rn_calls.append((lbl, dir_mode, slot, length))
                    return True, "1234", "OK"

            eng.bridge = _SmartMockBridge()
            rc = eng.run()
            self.assertEqual(rc, 0)
            self.assertEqual(smart_calls, [("Account", "1234", "right", 1, 1, True)])
            self.assertEqual(raw_fill_calls, [])
            self.assertEqual(rn_calls, [("Account", "right", 1, 10)])
            self.assertEqual(eng.vars.get("VOUT"), "1234")
        finally:
            shutil.rmtree(tmp_d, ignore_errors=True)

        # 3. Verifikasi PowerShell hardening: NULL sanitize di press line24 & list_sessions, case-insensitive fill, safe fldext
        self.assertIn("OrdinalIgnoreCase", engine.PS_PCOMM_WORKER)
        self.assertIn("$sameRowAfter", engine.PS_PCOMM_WORKER)
        self.assertIn('GetText([int]$script:ps.NumRows, 1, [int]$script:ps.NumCols)).Replace([char]0', engine.PS_PCOMM_WORKER)
        self.assertIn('GetText(1, 1, $s.autECLPS.NumCols)).Replace([char]0', studio.PS_LIST_SESSIONS_SCRIPT)

        # 4. Verifikasi UI PASS masking pada Raw Field List & regex boundary sinkron dengan backend
        self.assertIn('const valTxt = isPass ? (rawVal ? "****" : "") : rawVal;', ui_mod.HTML_APP)
        self.assertIn(r'/[A-Za-z0-9]{3,}|[A-Za-z]{2,}\s*(?:[:=]|\.\s*\.)/', ui_mod.HTML_APP)


class Test20V17RowsOccRetryAndUiRevamp(unittest.TestCase):
    """Uji v17.0: rows=/occurrence= pada fill/read_near/focus/mark:field, Retry Failed Rows Only E2E, serta UI/UX Revamp."""

    def test_duplicate_label_rows_and_occurrence_roundtrip_and_runtime(self):
        # Layar dengan label kembar "Date" pada Row 6 & Row 14
        scr = [" " * 80 for _ in range(24)]
        scr[5] = "  Date   :  ________".ljust(80)     # Row 6, col 13..20
        scr[13] = "  Date   :  ________".ljust(80)    # Row 14, col 13..20
        fields = [
            {"idx": 1, "row": 6, "col": 13, "len": 8, "type": "NUM", "protected": False, "prot": False, "value": "01012026"},
            {"idx": 2, "row": 14, "col": 13, "len": 8, "type": "NUM", "protected": False, "prot": False, "value": "31122026"},
        ]

        # 1. DSL roundtrip rows= & occurrence= pada fill, read_near, focus, mark: field
        dsl = """mode: none
audit_pack: no
[SETUP]
fill: "Date" = 15062026 | dir=right | rows=12-16 | occurrence=1 | field_exit=yes
fill: "Date" = 20062026 | occurrence=2
read_near: [VDT] = "Date" | occurrence=last | len=8
focus: "Date" | rows=14
mark: field "Date" | dir=right | slot=1 | rows=12-16 | style=box
"""
        cfg = core.parse_config(dsl, name="V17_ROWS_OCC")
        out_dsl = core.serialize_config(cfg)
        self.assertIn("rows=12-16", out_dsl)
        self.assertIn("occurrence=2", out_dsl)
        self.assertIn("occurrence=last", out_dsl)
        cfg2 = core.parse_config(out_dsl, name="V17_ROWS_OCC_2")
        self.assertEqual(len(cfg2["setup"]), 5)
        self.assertEqual(cfg2["setup"][0].get("rows"), "12-16")
        self.assertEqual(cfg2["setup"][1].get("occurrence"), "2")
        self.assertEqual(cfg2["setup"][2].get("occurrence"), "last")
        self.assertEqual(cfg2["setup"][3].get("rows"), "14")
        self.assertEqual(cfg2["setup"][4].get("rows"), "12-16")

        # 2. Runtime PcommBridge fill_smart, read_near, focus_smart, dan resolve_mark_steps
        actions = []
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.logger = types.SimpleNamespace(write=lambda msg, lvl="INFO": None)
        br.get_screen_with_fields = lambda: (list(scr), list(fields))
        br.fill_at = lambda r, c, v, field_exit=False, field_len=0: actions.append(("fill_at", int(r), int(c), str(v)))
        br.set_cursor = lambda r, c: actions.append(("cursor", int(r), int(c)))
        br.read = lambda r, c, ln: "01012026" if int(r) == 6 else "31122026"

        ok1, _ = br.fill_smart("Date", "15062026", dir_mode="right", slot=1, rows_spec="12-16")
        ok2, _ = br.fill_smart("Date", "20062026", dir_mode="right", slot=1, occurrence="2")
        ok3, val3, _ = br.read_near("Date", dir_mode="right", slot=1, length=8, occurrence="last")
        ok4, _ = br.focus_smart("Date", dir_mode="right", slot=1, rows_spec="14")
        self.assertTrue(ok1 and ok2 and ok3 and ok4)
        self.assertEqual(val3, "31122026")
        self.assertEqual(actions, [
            ("fill_at", 14, 13, "15062026"),
            ("fill_at", 14, 13, "20062026"),
            ("cursor", 14, 13),
        ])

        marks = engine.resolve_mark_steps([cfg2["setup"][4]], scr, all_fields=fields)
        self.assertEqual([(m["row"], m["col"], m["len"]) for m in marks], [(14, 13, 8)])

    def test_retry_failed_only_e2e_excel(self):
        tmp = tempfile.mkdtemp(prefix="rpa_ut_retry_")
        try:
            xl_in = os.path.join(tmp, "retry_data.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Data"
            ws.append(["CIF", "STATUS"])
            ws.append(["100001", "BERHASIL"])
            ws.append(["100002", "GAGAL"])
            ws.append(["100003", ""])
            ws.append(["100004", "ERROR_TIMEOUT"])
            wb.save(xl_in)
            wb.close()

            cfg_txt = f"""mode: excel
session: A
source_path: {xl_in}
output_path: {xl_in}
log_dir: {tmp}
audit_pack: no
auto_backup_excel: no
retry_failed_only: yes

[LOOP]
fill: "CIF" = [CIF]
save: STATUS = BERHASIL
"""
            cfg = core.parse_config(cfg_txt, name="RETRY_FAILED_E2E")
            eng = engine.RPAEngine(cfg)
            processed = []

            class _RetryBridge:
                session_name = "A"
                def start(self): pass
                def close(self): pass
                def fill(self, lbl, val, field_exit=False):
                    processed.append(val)
                    return True

            eng.bridge = _RetryBridge()
            rc = eng.run()
            self.assertEqual(rc, 0)
            # Hanya baris GAGAL (100002) dan ERROR_TIMEOUT (100004) yang diproses ulang!
            self.assertEqual(processed, ["100002", "100004"])
            self.assertEqual(eng.success_count, 2)
            self.assertEqual(eng.skip_count, 2)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_ui_v17_revamp_controls_and_theme(self):
        html = ui_mod.HTML_APP
        for marker in (
            'data-theme="light"',
            'id="btn-theme-toggle"',
            'id="btn-cmdk"',
            'id="cmdk-modal"',
            'id="picker-dir-switch"',
            'id="picker-float-bar"',
            'id="btn-retry-failed"',
            'id="run-retry-failed-only"',
            'class="adv-accordion"',
            'class="picker-act-tabs"',
            'function setPickerDirMode(',
            'function switchPickerActionTab(',
            'function renderPickerFloatBar(',
            'function previewStepOnScreen(',
            'function updateSidebarCounts(',
            'function toggleTheme(',
            'function openCmdK(',
        ):
            self.assertIn(marker, html, f"Missing v17.0 UI feature: {marker}")


class Test21FillClearAndOverwriteMode(unittest.TestCase):
    """Uji v17.1: Mode hapus karakter kanan (Clear Right / Field Exit / Overwrite Only erase=no) pada semua perintah fill."""

    def test_dsl_erase_roundtrip_all_fill_commands(self):
        dsl = """
session: A
input_file: dummy.xlsx

[LOOP]
fill: Account = "X" | dir=right | slot=1 | erase=no
fill: Amount = "500" | dir=right | slot=1 | field_exit=yes
fill: Code = "A" | dir=right | slot=1
fill: "MultiField" {
  slot=1 | dir=right | spec=ALPHA(7) | val="1" | erase=no
  slot=2 | dir=right | spec=NUM(5) | val="99" | field_exit=yes
  slot=3 | dir=right | spec=ALPHA(4) | val="AB"
}
fill_at: 10, 15 = "1" | erase=no
fill_at: 11, 15 = "2" | field_exit=yes
fill_row: "CIF123" = "1" | dir=left | rows=8-18 | erase=no
fill_row: "CIF456" = "5" | dir=right | rows=8-18 | field_exit=yes
"""
        parsed = core.parse_config(dsl)
        steps = parsed["loop"]
        self.assertEqual(len(steps), 8)
        # 1. single fill erase=no
        self.assertEqual(steps[0].get("erase", "yes"), "no")
        self.assertEqual(steps[0].get("field_exit", "no"), "no")
        # 2. single fill field_exit=yes
        self.assertEqual(steps[1].get("erase", "yes"), "yes")
        self.assertEqual(steps[1].get("field_exit", "no"), "yes")
        # 3. single fill default
        self.assertEqual(steps[2].get("erase", "yes"), "yes")
        self.assertEqual(steps[2].get("field_exit", "no"), "no")
        # 4. multi-slot fill
        self.assertEqual(steps[3]["slots"][0].get("erase", "yes"), "no")
        self.assertEqual(steps[3]["slots"][1].get("field_exit", "no"), "yes")
        self.assertEqual(steps[3]["slots"][1].get("erase", "yes"), "yes")
        self.assertEqual(steps[3]["slots"][2].get("erase", "yes"), "yes")
        # 5. fill_at erase=no & field_exit=yes
        self.assertEqual(steps[4].get("erase", "yes"), "no")
        self.assertEqual(steps[5].get("field_exit", "no"), "yes")
        # 6. fill_row erase=no & field_exit=yes
        self.assertEqual(steps[6].get("erase", "yes"), "no")
        self.assertEqual(steps[7].get("field_exit", "no"), "yes")

        # Roundtrip serialize -> re-parse
        ser = core.serialize_config(parsed)
        self.assertIn("erase=no", ser)
        self.assertNotIn("erase=yes", ser)  # default tidak mengotori DSL
        parsed2 = core.parse_config(ser)
        self.assertEqual(parsed2["loop"][0].get("erase", "yes"), "no")
        self.assertEqual(parsed2["loop"][3]["slots"][0].get("erase", "yes"), "no")
        self.assertEqual(parsed2["loop"][3]["slots"][1].get("field_exit", "no"), "yes")
        self.assertEqual(parsed2["loop"][4].get("erase", "yes"), "no")
        self.assertEqual(parsed2["loop"][6].get("erase", "yes"), "no")

    def test_pcomm_bridge_and_engine_forward_erase_flag(self):
        # 1. Uji PcommBridge payload ke PS worker
        calls = []
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.logger = types.SimpleNamespace(write=lambda *a, **k: None)
        br._call = lambda req: (calls.append(req) or {"status": "OK", "found": True})
        br.get_screen_with_fields = lambda: (
            ["  Code:  ABCDEFG   ", "  CIF123   STATUS  "],
            [
                {"row": 1, "col": 10, "len": 7, "protected": False, "type": "ALPHA"},
                {"row": 2, "col": 1, "len": 1, "protected": False, "type": "ALPHA"},
            ],
        )

        br.fill("Code:", "1", field_exit=True, erase=False)
        self.assertEqual(calls[-1]["cmd"], "fill")
        self.assertFalse(calls[-1]["erase"])
        self.assertFalse(calls[-1]["field_exit"])  # erase=False selalu matikan field_exit

        br.fill_at(5, 10, "1", field_exit=True, erase=False)
        self.assertEqual(calls[-1]["cmd"], "fill_at")
        self.assertFalse(calls[-1]["erase"])
        self.assertFalse(calls[-1]["field_exit"])

        ok, _ = br.fill_smart("Code:", "1", dir_mode="right", slot=1, field_exit=False, erase=False)
        self.assertTrue(ok)
        self.assertEqual(calls[-1]["cmd"], "fill_at")
        self.assertFalse(calls[-1]["erase"])

        ok_r, _ = br.fill_row("CIF123", "1", dir_mode="left", erase=False)
        self.assertTrue(ok_r)
        self.assertEqual(calls[-1]["cmd"], "fill_at")
        self.assertFalse(calls[-1]["erase"])

        # Default erase=True
        br.fill_at(5, 10, "1", field_exit=False)
        self.assertTrue(calls[-1]["erase"])
        self.assertFalse(calls[-1]["field_exit"])

        # 2. Uji RPAEngine forwarding erase=False untuk semua varian fill
        rec = []
        class _TrackBridge:
            session_name = "A"
            def fill(self, label, value, field_exit=False, erase=True):
                rec.append(("fill", label, value, field_exit, erase))
                return True
            def fill_smart(self, label, value, dir_mode="right", slot=1, line=1, field_exit=False, erase=True, **kw):
                rec.append(("fill_smart", label, value, slot, field_exit, erase))
                return True, "OK"
            def fill_row(self, match_text, value, col="", dir_mode="left", rows_spec="", field_exit=False, erase=True):
                rec.append(("fill_row", match_text, value, field_exit, erase))
                return True, "OK"
            def fill_at(self, row, col, value, field_exit=False, erase=True):
                rec.append(("fill_at", row, col, value, field_exit, erase))

        eng_inst = engine.RPAEngine.__new__(engine.RPAEngine)
        eng_inst.bridge = _TrackBridge()
        eng_inst.vars = {}
        eng_inst.logger = types.SimpleNamespace(write=lambda *a, **k: None)
        eng_inst.safety = types.SimpleNamespace(check_pause_and_stop=lambda *a, **k: None)
        eng_inst._wait_debug_breakpoint = lambda *a, **k: None
        eng_inst._update_step_telemetry = lambda *a, **k: None

        steps = [
            {"type": "fill", "label": "Plain", "value": "1", "erase": "no", "field_exit": "yes"},
            {"type": "fill", "label": "Smart", "value": "1", "dir": "right", "slot": "1", "erase": "no", "field_exit": "no"},
            {"type": "fill", "label": "Multi", "slots": [
                {"slot": "1", "dir": "right", "line": "1", "value": "1", "erase": "no", "field_exit": "no"},
                {"slot": "2", "dir": "right", "line": "1", "value": "2", "erase": "yes", "field_exit": "yes"},
            ]},
            {"type": "fill_row", "match": "CIF1", "value": "X", "dir": "left", "erase": "no"},
            {"type": "fill_at", "row": "10", "col": "5", "value": "Z", "erase": "no"},
        ]
        eng_inst.execute_steps(steps, "LOOP")
        self.assertEqual(rec[0], ("fill", "Plain", "1", False, False))
        self.assertEqual(rec[1], ("fill_smart", "Smart", "1", 1, False, False))
        self.assertEqual(rec[2], ("fill_smart", "Multi", "1", 1, False, False))
        self.assertEqual(rec[3], ("fill_smart", "Multi", "2", 2, True, True))
        self.assertEqual(rec[4], ("fill_row", "CIF1", "X", False, False))
        self.assertEqual(rec[5], ("fill_at", 10, 5, "Z", False, False))

    def test_ps_worker_guards_eraseeof_and_fldext(self):
        ps = engine.PS_PCOMM_WORKER
        self.assertEqual(ps.count('if ($doErase) { $script:ps.SendKeys("[eraseeof]") }'), 2)
        self.assertEqual(ps.count('if ($doErase -and [bool]$req.field_exit)'), 2)

    def test_studio_ui_three_mode_clear_right_dropdown(self):
        html = ui_mod.HTML_APP
        for token in (
            "function getFillClearMode(",
            "function applyFillClearMode(",
            "function renderFillClearSelectHTML(",
            ">Clear &amp; Type</option>",
            ">Clear + FldExit</option>",
            ">Overwrite</option>",
            "Input Mode",
            'data-fill-mode="1"',
            'data-sf="mode"',
        ):
            self.assertIn(token, html, f"Missing v17.1/v18.0 3-mode Input Mode UI token: {token}")
        # Pastikan tidak ada lagi select lama data-k="field_exit" atau checkbox data-sf="fe" yang ambigu
        self.assertNotIn('data-k="field_exit"', html)
        self.assertNotIn('data-sf="fe"', html)


class Test22V18PolishHistoryValidatorAndBulkOps(unittest.TestCase):
    """Uji v18.0: read_near/focus rows+occ engine, Smart Typo/Table Validator, Config Auto-History & Rollback, Clean Cards + Multi-Select Bulk Ops + Number Reorder."""

    def test_engine_forwards_rows_and_occurrence_for_read_near_and_focus(self):
        rec = []
        class _TrackBridge:
            session_name = "A"
            def read_near(self, label, dir_mode="right", slot=1, length=20, rows_spec="", occurrence="1"):
                rec.append(("read_near", label, dir_mode, slot, length, rows_spec, occurrence))
                return True, "VAL_OK", "OK"
            def focus_smart(self, label, dir_mode="right", slot=1, line=1, rows_spec="", occurrence="1"):
                rec.append(("focus_smart", label, dir_mode, slot, rows_spec, occurrence))
                return True, "OK"

        eng_inst = engine.RPAEngine.__new__(engine.RPAEngine)
        eng_inst.bridge = _TrackBridge()
        eng_inst.vars = {}
        eng_inst.logger = types.SimpleNamespace(write=lambda *a, **k: None)
        eng_inst.safety = types.SimpleNamespace(check_pause_and_stop=lambda *a, **k: None)
        eng_inst._wait_debug_breakpoint = lambda *a, **k: None
        eng_inst._update_step_telemetry = lambda *a, **k: None

        steps = [
            {"type": "read_near", "var": "VDATE", "label": "Date", "dir": "right", "slot": "1", "len": "10", "rows": "12-16", "occurrence": "2"},
            {"type": "focus", "label": "Date", "dir": "right", "slot": "1", "rows": "12-16", "occurrence": "last"},
        ]
        eng_inst.execute_steps(steps, "LOOP")
        self.assertEqual(rec[0], ("read_near", "Date", "right", 1, 10, "12-16", "2"))
        self.assertEqual(rec[1], ("focus_smart", "Date", "right", 1, "12-16", "last"))
        self.assertEqual(eng_inst.vars["VDATE"], "VAL_OK")

    def test_smart_preflight_validator_typo_and_missing_table(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_val18_")
        try:
            xlsx = os.path.join(td, "in.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Sheet1"
            ws.append(["NO_REK", "NAMA"])
            ws.append(["12345", "BUDI"])
            wb.save(xlsx)

            dsl = f"""
mode: excel
source_path: {xlsx}
source_sheet: Sheet1

[LOOP]
fill: Account = [NO_REKK] | dir=right | slot=1
lookup: MISSING_TBL {{
    match: KODE = [NO_REK]
    get: KET -> [VKET], default: ""
}}
"""
            res = studio.validate_config_preflight(dsl)
            self.assertFalse(res["ok"])
            self.assertTrue(any("MISSING_TBL" in e for e in res["errors"]), res["errors"])
            self.assertTrue(any("NO_REKK" in w and "NO_REK" in w for w in res["warnings"]), res["warnings"])

            # Mode NONE typo detection
            dsl_none = """
mode: none

[SETUP]
read: [VSTATUS] = 1, 1, 10
log: Hasil = [VSTATUSS]
"""
            res_n = studio.validate_config_preflight(dsl_none)
            self.assertTrue(res_n["ok"])
            self.assertTrue(any("VSTATUSS" in w and "VSTATUS" in w for w in res_n["warnings"]), res_n["warnings"])
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_config_auto_history_snapshot_list_and_restore(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_hist18_")
        try:
            cfg_p = os.path.join(td, "Sample_Bot.txt")
            v1 = "session: A\nmode: none\n[SETUP]\nlog: Versi 1\n"
            v2 = "session: A\nmode: none\n[SETUP]\nlog: Versi 2\n"
            v3 = "session: A\nmode: none\n[SETUP]\nlog: Versi 3\n"
            with open(cfg_p, "w", encoding="utf-8") as f:
                f.write(v1)
            # Save identical -> no snapshot
            self.assertIsNone(studio.save_config_history_snapshot(cfg_p, new_content=v1))
            # Overwrite with v2 -> snapshots v1
            h1 = studio.save_config_history_snapshot(cfg_p, new_content=v2)
            self.assertIsNotNone(h1)
            with open(cfg_p, "w", encoding="utf-8") as f:
                f.write(v2)
            # Overwrite with v3 -> snapshots v2
            h2 = studio.save_config_history_snapshot(cfg_p, new_content=v3)
            self.assertIsNotNone(h2)
            with open(cfg_p, "w", encoding="utf-8") as f:
                f.write(v3)

            hist = studio.list_config_history(cfg_p)
            self.assertEqual(hist["status"], "OK")
            self.assertEqual(len(hist["items"]), 2)

            # Restore back to v1 (h1) -> file becomes v1 AND v3 is backed up automatically
            rest = studio.restore_config_history(cfg_p, h1)
            self.assertEqual(rest["status"], "OK")
            self.assertIn("Versi 1", rest["text"])
            with open(cfg_p, "r", encoding="utf-8") as f:
                self.assertIn("Versi 1", f.read())
            hist_after = studio.list_config_history(cfg_p)
            self.assertEqual(len(hist_after["items"]), 3)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v18_clean_cards_bulk_ops_number_reorder_and_inspect_ui(self):
        html = ui_mod.HTML_APP
        for marker in (
            'id="bulk-action-bar"',
            'id="btn-sel-all-steps"',
            'id="btn-paste-steps"',
            'id="btn-cfg-history"',
            'id="history-modal"',
            'selChk.className = "step-sel-chk"',
            'class="step-popover"',
            "data-drop-hint",
            "const CMD_TITLES =",
            "function renderOccPickerHTML(",
            "function reorderStepToNumber(",
            "function onStepSelectToggle(",
            "function copySelectedSteps(",
            "function pasteClipboardSteps(",
            "function deleteSelectedSteps(",
            "function moveSelectedStepsToNumber(",
            "function runSelectedStepsInDesigner(",
            "function inspectStepMatchOnScreen(",
            "function openConfigHistoryModal(",
            "function restoreConfigVersion(",
        ):
            self.assertIn(marker, html, f"Missing v18.0 UI feature: {marker}")


class Test23V181QuickCardButtonsCleanSidebarAndSmartRecorder(unittest.TestCase):
    """Uji v18.1: Tombol cepat Play/Duplicate/Delete langsung di kartu, sidebar bebas [ON_ERROR] membingungkan (auto-show legacy), & Smart Recorder HUD + Auto-Wait."""

    def test_quick_card_buttons_and_clean_sidebar_on_error(self):
        html = ui_mod.HTML_APP
        # 1. Tombol Play, Duplicate, dan Delete langsung ada di header kartu (1-klik, tidak disembunyikan di popover)
        self.assertIn('step-icon-btn" data-act="play"', html)
        self.assertIn('data-act="toggle-en"', html)
        self.assertIn('data-act="dup"', html)
        self.assertIn('step-icon-btn del-quick" data-act="del"', html)
        # 2. [ON_ERROR] tersembunyi by default di sidebar (tampil hanya jika config legacy punya isi on_error)
        self.assertIn('id="sec-item-on_error" data-sec="on_error" style="display:none;"', html)
        self.assertIn('if (errEl) errEl.style.display = (errCnt > 0 || activeSection === "on_error") ? "inline-flex" : "none";', html)
        # Backward-compat: parser DSL tetap bisa membaca [ON_ERROR] dari config lama
        legacy = core.parse_config("mode: none\n[SETUP]\nlog: ok\n[ON_ERROR]\nsnap_err:\n")
        self.assertEqual(len(legacy["on_error"]), 1)

    def test_smart_recorder_v18_1_one_click_autowait_and_hud(self):
        html = ui_mod.HTML_APP
        # Tombol Record bisa diklik langsung dari Pick Mode (tidak di-disable di HTML awal)
        m_rec = re.search(r'<button[^>]*id="btn-term-record"[^>]*>', html)
        self.assertIsNotNone(m_rec)
        self.assertNotIn("disabled", m_rec.group(0))
        for marker in (
            'id="rec-hud-bar"',
            'id="rec-hud-badge"',
            'id="chk-rec-autowait"',
            'id="rec-bind-var-sel"',
            "function detectScreenTitleFromLines(",
            "function syncRecHudBar(",
            "function quickInsertSnapProof(",
            "function bindLastRecordedStepToVar(",
            "function undoLastRecordedStep(",
            'if (k === "BACKSPACE")',
            'if (k === "FIELDEXIT"',
        ):
            self.assertIn(marker, html, f"Missing v18.1 Smart Recorder feature: {marker}")




class Test24V182MultiKeyExcelStripAndCliAudit(unittest.TestCase):
    """v18.2: Multi-Key Row Match (&&), Live Excel 5-Row Preview, Cross-Module AST Audit, CLI --engine Subprocess & Copyright Gate."""

    def test_multi_key_fill_row_runtime_and_dsl_roundtrip(self):
        import rpa_table_core as tc
        import rpa_engine_as400 as eng

        cfg_txt = """mode: none
session: A
[SETUP]
fill_row: "ACC001 && USD" = 2 | dir=left | rows=8-12
"""
        parsed = tc.parse_config(cfg_txt)
        steps = parsed["setup"]
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["type"], "fill_row")
        self.assertEqual(steps[0]["match"], "ACC001 && USD")
        re_ser = tc.serialize_config(parsed)
        self.assertIn('ACC001 && USD', re_ser)

        lines = [" " * 80 for _ in range(24)]
        lines[7] = "  __  ACC001   IDR   ACTIVE                                                     "[:80]
        lines[8] = "  __  ACC001   USD   ACTIVE                                                     "[:80]
        fields = [
            {"row": 8, "col": 3, "len": 2, "type": "ALPHA", "prot": False},
            {"row": 9, "col": 3, "len": 2, "type": "ALPHA", "prot": False},
        ]
        written = []

        class _StubBridge:
            def get_screen_with_fields(self):
                return list(lines), list(fields)

            def fill_at(self, r, c, v, field_exit=False, field_len=0, erase=True):
                written.append((r, c, v, field_exit, erase))

        sb = _StubBridge()
        ok, reason = eng.PcommBridge.fill_row(sb, "ACC001 && USD", "2", dir_mode="left", rows_spec="8-12")
        self.assertTrue(ok, f"Multi-key match failed: {reason}")
        self.assertEqual(len(written), 1)
        self.assertEqual(written[0][0], 9)
        self.assertEqual(written[0][1], 3)
        self.assertEqual(written[0][2], "2")

        ok2, reason2 = eng.PcommBridge.fill_row(sb, "ACC001 && EUR", "2", dir_mode="left", rows_spec="8-12")
        self.assertFalse(ok2)
        self.assertEqual(reason2, "ROW_NOT_FOUND")

    def test_read_excel_preview_rows_and_http_endpoint(self):
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        import rpa_table_core as tc

        td = tempfile.mkdtemp(prefix="rpa_v182_xl_")
        try:
            xlsx = os.path.join(td, "preview.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "MainData"
            ws.append(["NO_REK", "VALUTA", "NOMINAL"])
            for i in range(1, 8):
                ws.append([f"ACC{i:03d}", "USD" if i % 2 else "IDR", i * 1000])
            wb.save(xlsx)

            res = tc.read_excel_preview_rows(xlsx, sheet_name="MainData", max_rows=5)
            self.assertEqual(res["status"], "OK")
            self.assertEqual(res["columns"], ["NO_REK", "VALUTA", "NOMINAL"])
            self.assertEqual(len(res["rows"]), 5)
            self.assertEqual(res["total_rows"], 7)

            srv = ThreadingHTTPServer(("127.0.0.1", 0), studio.StudioHandler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/excel/preview",
                    data=json.dumps({"path": xlsx, "sheet": "MainData", "max_rows": 5}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(payload["status"], "OK")
                self.assertEqual(len(payload["rows"]), 5)
            finally:
                srv.shutdown()
                srv.server_close()
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_cross_module_ast_signature_audit(self):
        import ast
        import inspect
        import rpa_table_core as tc
        import rpa_engine_as400 as eng
        import rpa_mail_owa as owa_mod

        mods = {
            "rpa_table_core": tc,
            "rpa_mail_owa": owa_mod,
            "rpa_engine_as400": eng,
            "rpa_studio": studio,
        }
        sym_map = {}
        for mname, mod in mods.items():
            for attr in dir(mod):
                obj = getattr(mod, attr)
                if callable(obj) and getattr(obj, "__module__", "") in mods:
                    sym_map[attr] = (mname, obj)

        base_dir = os.path.dirname(os.path.abspath(__file__))
        issues = []
        for fn in ("rpa_table_core.py", "rpa_mail_owa.py", "rpa_engine_as400.py", "rpa_studio.py"):
            with open(os.path.join(base_dir, fn), "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=fn)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    name = node.func.id
                    if name in sym_map:
                        _m, obj = sym_map[name]
                        try:
                            sig = inspect.signature(obj)
                        except Exception:
                            continue
                        params = sig.parameters
                        has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
                        for kw in node.keywords:
                            if kw.arg is not None and not has_var_kw and kw.arg not in params:
                                issues.append(f"{fn}:{node.lineno}: {name}() unexpected kwarg '{kw.arg}'")
        self.assertEqual(issues, [], f"Cross-module signature mismatch: {issues}")

    def test_cli_engine_subprocess_all_flags_no_typeerror(self):
        import subprocess

        td = tempfile.mkdtemp(prefix="rpa_v182_cli_")
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            p = subprocess.run(
                [
                    sys.executable, os.path.join(base_dir, "rpa_studio.py"),
                    "--engine", os.path.join(td, "missing_probe.txt"),
                    "--debug-vars", os.path.join(td, "dv.json"),
                    "--debug-mode",
                    "--debug-state", os.path.join(td, "ds.json"),
                    "--debug-cmd", os.path.join(td, "dc.json"),
                    "--monitor-state", os.path.join(td, "ms.json"),
                ],
                capture_output=True, text=True, timeout=15,
            )
            self.assertNotIn("TypeError", p.stderr + p.stdout)
            self.assertNotIn("Traceback", p.stderr + p.stdout)
            self.assertIn("tidak ditemukan", p.stdout)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_ui_v18_2_multi_key_excel_strip_and_copyright(self):
        import studio_ui

        html = studio_ui.HTML_APP
        # Copyright Hendrawan CBS 2026 MUST stay intact in title & footer!
        self.assertIn("RPA AS/400 Studio — Hendrawan CBS 2026", html)
        self.assertIn("Copyright &copy; Hendrawan CBS 2026.", html)
        self.assertIn("5250 Desktop Automation", html)
        # Multi-Key, Live Excel Strip, Studio 2.0 Visual Design System & Open 38-Action Toolbox
        for marker in [
            "guessSubfileRowRange", "Subfile Scroll", "Auto-Mark", "Before &amp; After (Auto Snap)",
            "live-excel-strip", "Live Data Preview", "loadLiveExcelStrip", "dropExcelColOnField",
            "Test Row #1", "text/x-rpa-col",
            "brand-logo", "#0d1117", "#131922",
            'id="app-left-rail"', 'id="des-subnav-bar"', 'id="palette-search"', 'id="palette-grid"',
            'class="pal-modal-box"', 'id="palette-cat-pills"', 'data-pact="all"',
        ]:
            self.assertIn(marker, html, f"Missing v18.2/Studio2 UI marker: {marker}")
        # Ensure all 38 individual v18.2 CMD_DEFS actions remain open (zero super-action grouping)
        cmd_count = len(re.findall(r'\{\s*type:\s*"[a-z_]+",\s*cat:\s*"(?:input|read|flow|out|ui)"', html))
        self.assertEqual(cmd_count, 20, f"Expected 20 unified core actions in 4 groups, got {cmd_count}")
        # Compact IF operator symbols & clean dropdown options (zero verbose clutter)
        for sym in (">==</option>", ">!=</option>", ">&lt;</option>", ">&le;</option>", ">&gt;</option>", ">&ge;</option>", ">Screen Has</option>"):
            self.assertIn(sym, html, f"Missing compact IF symbol operator: {sym}")
        self.assertNotIn(">Yes (yes)</option>", html)
        self.assertNotIn(">No (no)</option>", html)




class Test25V183MultiPageDumpAndScrollKeys(unittest.TestCase):
    """v18.3: Multi-Page Full Dump (Joblog/Spool -> 1 .txt) dengan PAGEDOWN/PAGEUP/ENTER, Overlap Dedup, Keep Header, & Filter."""

    def test_dump_single_and_multipage_dsl_roundtrip(self):
        dsl_single = "session: A\nmode: none\n[SETUP]\ndump: one_page.txt\n"
        cfg_s = core.parse_config(dsl_single)
        st_s = cfg_s["setup"][0]
        self.assertEqual(st_s["type"], "dump")
        self.assertEqual(st_s["file"], "one_page.txt")
        self.assertNotIn("pages", st_s)
        self.assertIn("dump: one_page.txt", core.serialize_config(cfg_s))

        dsl_multi = (
            'session: A\nmode: none\n[SETUP]\n'
            'dump: joblog_[ROW_INDEX].txt | pages=all | rows=4-20 | end="Bottom|End of report" '
            '| key=ENTER | max_pages=50 | keep_header=no | dedup=yes | filter="CPF|MCH"\n'
        )
        cfg_m = core.parse_config(dsl_multi)
        st_m = cfg_m["setup"][0]
        self.assertEqual(st_m["type"], "dump")
        self.assertEqual(st_m["file"], "joblog_[ROW_INDEX].txt")
        self.assertEqual(st_m["pages"], "all")
        self.assertEqual(st_m["rows"], "4-20")
        self.assertEqual(st_m["end"], "Bottom|End of report")
        self.assertEqual(st_m["key"], "ENTER")
        self.assertEqual(st_m["max_pages"], "50")
        self.assertEqual(st_m["keep_header"], "no")
        self.assertEqual(st_m["dedup"], "yes")
        self.assertEqual(st_m["filter"], "CPF|MCH")

        ser = core.serialize_config(cfg_m)
        cfg_m2 = core.parse_config(ser)
        self.assertEqual(cfg_m2["setup"][0], st_m)

    def test_dump_multipage_pagedown_header_dedup_and_bottom(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_dump183_")
        try:
            def mk_page(body_lines, footer_txt="More..."):
                lines = [
                    "  DSPJOBLOG               Display Job Log                  ",
                    "  Job: CBSBATCH           User: HENDRA                     ",
                    "  ---------------------------------------------------------",
                ]
                padded = list(body_lines) + [""] * max(0, 17 - len(body_lines))
                lines.extend(padded[:17])
                lines.extend([
                    f"                                                   {footer_txt}",
                    "  F3=Exit   F10=Display detailed messages   F12=Cancel     ",
                    "  ---------------------------------------------------------",
                    "  Ready                                                    ",
                ])
                return lines

            pages = [
                mk_page(["  LINE 01: Job started", "  LINE 02: Reading CIF", "  LINE 03: Overlap A", "  LINE 04: Overlap B"], "More..."),
                mk_page(["  LINE 03: Overlap A", "  LINE 04: Overlap B", "  LINE 05: CPF9801 Not found", "  LINE 06: Retrying..."], "More..."),
                mk_page(["  LINE 06: Retrying...", "  LINE 07: Completed cleanly"], "Bottom"),
            ]

            class FakeBridge:
                def __init__(self):
                    self.idx = 0
                    self.keys = []
                def connect(self): return True
                def close(self): pass
                def get_screen(self): return pages[self.idx]
                def get_screen_with_colors(self): return pages[self.idx], [""] * len(pages[self.idx])
                def press(self, k):
                    self.keys.append(k)
                    if self.idx < len(pages) - 1:
                        self.idx += 1
                    return {"ready": True, "code": "0", "status": "READY"}, "Ready"

            dsl = (
                f"session: A\nmode: none\ndump_log_dir: {td}\nlog_dir: {td}\n"
                '[SETUP]\n'
                'dump: full_joblog.txt | pages=all | rows=4-20 | end="Bottom" | key=PAGEDOWN | max_pages=10 | keep_header=yes | dedup=yes\n'
            )
            cfg = core.parse_config(dsl)
            eng = engine.RPAEngine(cfg)
            eng.bridge = FakeBridge()
            eng._exec_dump(cfg["setup"][0])

            self.assertEqual(eng.bridge.keys, ["PAGEDOWN", "PAGEDOWN"])
            self.assertEqual(eng.vars["DUMP_PAGES"], 3)
            out_path = os.path.join(td, "full_joblog.txt")
            self.assertTrue(os.path.isfile(out_path))
            self.assertIn(out_path, eng.dump_files)
            with open(out_path, "r", encoding="utf-8") as f:
                txt = f.read()
            # Header appears once
            self.assertEqual(txt.count("DSPJOBLOG"), 1)
            # Footer excluded
            self.assertNotIn("F3=Exit", txt)
            # Overlap lines appear exactly once (not duplicated!)
            self.assertEqual(txt.count("LINE 03: Overlap A"), 1)
            self.assertEqual(txt.count("LINE 04: Overlap B"), 1)
            self.assertEqual(txt.count("LINE 06: Retrying..."), 1)
            self.assertIn("LINE 07: Completed cleanly", txt)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_dump_multipage_enter_key_filter_and_static_stop(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_dumpent_")
        try:
            pages = [
                ["HDR1", "  INFO: Start job", "  CPF4101 File missing", "  INFO: Continue"],
                ["HDR1", "  INFO: Step 2", "  MCH1202 Decimal data error", "  INFO: End"],
            ]

            class FakeEnterBridge:
                def __init__(self):
                    self.idx = 0
                    self.keys = []
                def get_screen(self): return pages[self.idx]
                def get_screen_with_colors(self): return pages[self.idx], [""] * len(pages[self.idx])
                def press(self, k):
                    self.keys.append(k)
                    if self.idx < len(pages) - 1:
                        self.idx += 1
                    return {"ready": True, "code": "0", "status": "READY"}, ""

            # No "Bottom" marker on page 2 -> engine presses ENTER again, sees identical screen, stops cleanly!
            dsl = (
                f"session: A\nmode: none\ndump_log_dir: {td}\nlog_dir: {td}\n"
                '[SETUP]\n'
                'dump: errors_only.txt | pages=all | rows=2-4 | end="NEVER_SEEN" | key=ENTER | max_pages=10 | keep_header=no | dedup=yes | filter="CPF|MCH"\n'
            )
            cfg = core.parse_config(dsl)
            eng = engine.RPAEngine(cfg)
            eng.bridge = FakeEnterBridge()
            eng._exec_dump(cfg["setup"][0])

            self.assertEqual(eng.bridge.keys, ["ENTER", "ENTER"])
            self.assertEqual(eng.vars["DUMP_PAGES"], 2)
            self.assertEqual(eng.vars["DUMP_MATCH_COUNT"], 2)
            self.assertEqual(eng.vars["DUMP_LINES"], 2)
            with open(os.path.join(td, "errors_only.txt"), "r", encoding="utf-8") as f:
                txt = f.read()
            self.assertIn("CPF4101 File missing", txt)
            self.assertIn("MCH1202 Decimal data error", txt)
            self.assertNotIn("INFO: Start job", txt)
            self.assertNotIn("HDR1", txt)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_ui_v18_3_multipage_dump_and_copyright(self):
        import studio_ui
        html = studio_ui.HTML_APP
        self.assertIn("RPA AS/400 Studio — Hendrawan CBS 2026", html)
        self.assertIn("Copyright &copy; Hendrawan CBS 2026.", html)
        self.assertIn("5250 Desktop Automation", html)
        for marker in (
            ">Single</option>",
            ">Multi-Page</option>",
            "Scroll Key",
            ">PAGEDOWN</option>",
            ">PAGEUP</option>",
            ">ENTER</option>",
            "Keep Header",
            "Remove Overlap",
            "Filter (opt)",
            '"DUMP_PAGES"',
            '"DUMP_LINES"',
            '"DUMP_MATCH_COUNT"',
        ):
            self.assertIn(marker, html, f"Missing v18.3 Multi-Page Dump UI marker: {marker}")
        # v19.0 Enterprise Minimalist Light Default + Decluttered UI checks
        self.assertIn('<html lang="id" data-theme="light">', html)
        self.assertIn('let saved = "light";', html)
        self.assertIn("chipsCollapsed = true", html)
        self.assertIn(".step-card.is-collapsed .step-hint { display: none !important; }", html)
        self.assertIn("v19.0 ENTERPRISE MINIMALIST", html)



class Test26V196AutoDetectPcommAndAcsFast(unittest.TestCase):
    """v19.6 Final: Restored v19.0 UI + Fast Auto-Detect Dual-Backend (PCOMM COM + IBM i ACS EHLLAPI) & Zero-Timeout Guards."""

    def test_emulator_header_parse_normalize_and_roundtrip(self):
        self.assertEqual(core.DEFAULT_HEADERS.get("emulator"), "auto")
        c_def = core.parse_config("session: A\n[SETUP]\nlog: hi\n")
        self.assertEqual(c_def["headers"]["emulator"], "auto")
        for raw, expected in [
            ("auto", "auto"), ("AUTO", "auto"),
            ("pcomm", "pcomm"), ("PC5250", "pcomm"), ("com", "pcomm"),
            ("acs", "acs"), ("IBM ACS", "acs"), ("ibm_acs", "acs"), ("ehllapi", "acs"),
            ("unknown_val", "auto"),
        ]:
            parsed = core.parse_config(f"emulator: {raw}\nsession: A\n[SETUP]\nlog: ok\n")
            self.assertEqual(parsed["headers"]["emulator"], expected, f"emulator={raw}")

        c_acs = core.parse_config("emulator: acs\nsession: B\nws_profile: prod.hod\n[SETUP]\npress: ENTER\n")
        ser = core.serialize_config(c_acs)
        self.assertIn("emulator: acs", ser)
        self.assertIn("ws_profile: prod.hod", ser)
        c_acs2 = core.parse_config(ser)
        self.assertEqual(c_acs2["headers"]["emulator"], "acs")
        self.assertEqual(c_acs2["headers"]["ws_profile"], "prod.hod")

    def test_ehllapi_5250_key_mapping_and_at_escaping(self):
        expected_keys = {
            "ENTER": "@E", "TAB": "@T", "BACKTAB": "@B", "ERASEEOF": "@F",
            "FIELDEXIT": "@A@E", "RESET": "@R", "CLEAR": "@C",
            "PAGEUP": "@u", "PAGEDOWN": "@v", "UP": "@U", "DOWN": "@V",
            "LEFT": "@L", "RIGHT": "@Z", "HOME": "@0", "ATTN": "@A@Q", "SYSREQ": "@A@H",
            "F1": "@1", "F3": "@3", "F9": "@9", "F10": "@a", "F12": "@c", "F13": "@d", "F24": "@o",
        }
        for key_name, expected_mnem in expected_keys.items():
            self.assertEqual(engine.pcomm_key_to_ehllapi(key_name, is_key_token=True), expected_mnem, key_name)
            pcomm_tok = engine.PCOMM_KEY_MAP.get(key_name)
            if pcomm_tok:
                self.assertEqual(engine.pcomm_key_to_ehllapi(pcomm_tok, is_key_token=True), expected_mnem, pcomm_tok)
        self.assertEqual(engine.pcomm_key_to_ehllapi("user@bank.co.id", is_key_token=False), "user@@bank.co.id")

    def test_acs_anti_timeout_and_lock_release_guards(self):
        # 1. Zero slow Get-CimInstance calls & zero 26-letter Func 22 brute-force!
        for name, script in [
            ("PS_EHLLAPI_COMMON", engine.PS_EHLLAPI_COMMON),
            ("PS_PCOMM_WORKER", engine.PS_PCOMM_WORKER),
            ("PS_LIST_SESSIONS_SCRIPT", studio.PS_LIST_SESSIONS_SCRIPT),
            ("PS_GRAB_SCREEN_SCRIPT", studio.PS_GRAB_SCREEN_SCRIPT),
        ]:
            self.assertNotIn("Get-CimInstance", script, f"{name} must not use slow Get-CimInstance")
            self.assertNotIn("Add-Type -TypeDefinition", script, f"{name} must stay pure Reflection.Emit")
            self.assertIn("Reflection.Emit", script, f"{name} missing Reflection.Emit")

        self.assertIn("if ($found.Count -eq 0)", engine.PS_EHLLAPI_COMMON)
        self.assertIn("foreach ($code in 65..72)", engine.PS_EHLLAPI_COMMON)
        self.assertNotIn("foreach ($code in 65..90)", engine.PS_EHLLAPI_COMMON)

        # 2. Instant COM-not-registered short-circuit on ACS-only PCs + GZip env launch safety
        for name, script in [
            ("PS_PCOMM_WORKER", engine.PS_PCOMM_WORKER),
            ("PS_LIST_SESSIONS_SCRIPT", studio.PS_LIST_SESSIONS_SCRIPT),
            ("PS_GRAB_SCREEN_SCRIPT", studio.PS_GRAB_SCREEN_SCRIPT),
        ]:
            self.assertIn("80040154|Class not registered", script, f"{name} missing instant COM short-circuit")
            cmd, env = engine.build_ps_launch_args(script)
            self.assertLess(sum(len(str(a)) + 3 for a in cmd), 4096)
            self.assertIn("_RPA_PS_GZ_0", env)

        # 3. run_ps_json default timeout >= 25s
        import inspect
        sig = inspect.signature(studio.run_ps_json)
        self.assertGreaterEqual(sig.parameters["timeout"].default, 25)

        # 4. Preflight MUST release term_mgr BEFORE calling PS_LIST_SESSIONS_SCRIPT (prevents ACS EHLLAPI deadlock!)
        events = []
        orig_release = studio.term_mgr.release_if_session
        orig_run_ps = studio.run_ps_json
        try:
            studio.term_mgr.release_if_session = lambda s: events.append(("release", s))
            def fake_ps(script, *a, **k):
                events.append(("ps_list", True))
                return {"status": "OK", "sessions": [{"name": "A", "comm": True, "ready": True, "title": "PUB400", "backend": "ACS"}], "hint": ""}
            studio.run_ps_json = fake_ps
            pf = studio.run_full_preflight_gate("mode: none\nemulator: auto\nsession: A\n[SETUP]\nwait_ready: 5s\n", check_session=True)
            self.assertTrue(pf["ok"], pf)
            self.assertEqual(events, [("release", "A"), ("ps_list", True)])
            self.assertTrue(any("[ACS]" in info for info in pf["infos"]), pf["infos"])
        finally:
            studio.term_mgr.release_if_session = orig_release
            studio.run_ps_json = orig_run_ps

    def test_launch_emulator_profile_hod_and_ws_routing(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_emu195_")
        try:
            hod_path = os.path.join(td, "as400_prod.hod")
            ws_path = os.path.join(td, "as400_prod.ws")
            with open(hod_path, "w", encoding="utf-8") as fh:
                fh.write("[Profile]\nID=HOD\n")
            with open(ws_path, "w", encoding="utf-8") as fw:
                fw.write("[Profile]\nID=WS\n")
            launched = []
            orig_popen = engine.subprocess.Popen
            orig_find_acs = engine.find_acs_exe
            orig_find_pcsws = engine.find_pcsws_exe
            orig_startfile = getattr(engine.os, "startfile", None)
            try:
                engine.subprocess.Popen = lambda args, **kw: launched.append(list(args))
                engine.find_acs_exe = lambda: r"C:\IBM\ACS\acslaunch_win-64.exe"
                engine.find_pcsws_exe = lambda: r"C:\IBM\PCOMM\pcsws.exe"
                if hasattr(engine.os, "startfile"):
                    delattr(engine.os, "startfile")

                via_hod = engine.launch_emulator_profile(hod_path, emulator_pref="auto")
                self.assertIn("ACS", via_hod)
                self.assertEqual(launched[-1], [r"C:\IBM\ACS\acslaunch_win-64.exe", "/plugin=5250", hod_path])

                via_ws = engine.launch_emulator_profile(ws_path, emulator_pref="auto")
                self.assertIn("PCOMM", via_ws)
                self.assertEqual(launched[-1], [r"C:\IBM\PCOMM\pcsws.exe", ws_path])

                via_ws_acs = engine.launch_emulator_profile(ws_path, emulator_pref="acs")
                self.assertIn("ACS", via_ws_acs)
                self.assertEqual(launched[-1], [r"C:\IBM\ACS\acslaunch_win-64.exe", "/plugin=5250", ws_path])
            finally:
                engine.subprocess.Popen = orig_popen
                engine.find_acs_exe = orig_find_acs
                engine.find_pcsws_exe = orig_find_pcsws
                if orig_startfile is not None:
                    engine.os.startfile = orig_startfile
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v19_6_restored_v19_0_ui_and_dual_emulator_controls(self):
        html = ui_mod.HTML_APP
        # v20.0 Clean Dynamic Left Rail Layout (NO left action toolbox, NO floating dock)
        self.assertIn('id="app-left-rail"', html)
        self.assertNotIn('id="designer-sidebar"', html)
        self.assertNotIn('id="sidebar-action-toolbox"', html)
        self.assertNotIn('id="floating-dock"', html)
        self.assertIn("v20.1 CLEAN DYNAMIC LEFT-NAV", html)
        self.assertIn('<html lang="id" data-theme="light">', html)

        # v19.6 Version, Copyright & Dual Emulator UI controls
        for marker in (
            "RPA AS/400 Studio — Hendrawan CBS 2026",
            "5250 Desktop Automation",
            "Copyright &copy; Hendrawan CBS 2026.",
            "Auto (PCOMM/ACS)",
            ">PCOMM</option>",
            ">IBM ACS</option>",
            "function getActiveEmulatorPref(",
            "session_a.hod",
            "lastSessionScanHint",
        ):
            self.assertIn(marker, html, f"Missing v19.6 UI marker: {marker}")

    def test_run_ps_json_returns_instantly_even_if_child_hangs_on_dll_exit(self):
        # Simulates IBM ACS pcshll32.dll printing JSON immediately then hanging 60s in DllMain(DLL_PROCESS_DETACH)!
        import time
        orig_ps = studio.PS_WIN_PATH
        orig_build = studio.build_ps_launch_args
        try:
            # Intercept build_ps_launch_args to run a real Python child that prints JSON then sleeps 60s
            hang_py = (
                "import sys, time; "
                "print('{\"status\":\"OK\",\"sessions\":[{\"name\":\"A\",\"backend\":\"ACS\"}]}', flush=True); "
                "time.sleep(60)"
            )
            studio.build_ps_launch_args = lambda script, ps_exe=None: ([sys.executable, "-c", hang_py], os.environ.copy())
            t0 = time.time()
            res = studio.run_ps_json("X" * 9000, timeout=15)
            elapsed = time.time() - t0
            self.assertEqual(res.get("status"), "OK", res)
            self.assertEqual(res["sessions"][0]["backend"], "ACS")
            self.assertLess(elapsed, 2.0, f"run_ps_json hung for {elapsed:.2f}s instead of returning immediately!")
        finally:
            studio.PS_WIN_PATH = orig_ps
            studio.build_ps_launch_args = orig_build

        # Verify PCOMM COM is guarded by Test-PcommProcessRunning & stdout flush is present
        self.assertIn("if (Test-PcommProcessRunning)", studio.PS_LIST_SESSIONS_SCRIPT)
        self.assertIn("[Console]::Out.Flush()", studio.PS_LIST_SESSIONS_SCRIPT)
        self.assertIn("[Console]::Out.Flush()", studio.PS_GRAB_SCREEN_SCRIPT)
        self.assertIn("Find-EhllapiDllCandidates \"acs\"", studio.PS_LIST_SESSIONS_SCRIPT)
        self.assertIn("Test-PcommProcessRunning", engine.PS_PCOMM_WORKER)


class Test27V200CleanDynamicLeftNavAndDebugUX(unittest.TestCase):
    """v20.0 Final: Simple Left Navigation Rail, 100% Dynamic Visibility, Clean 4-Action Step Cards, Comfortable Debug Workbench, .ws/.hod Launch & Play Auto-Refresh."""

    def test_v20_left_rail_clean_header_and_no_left_action_bar(self):
        html = ui_mod.HTML_APP
        # Left navigation rail with Run / Designer / Monitor / Assets
        for marker in (
            'class="app-shell"',
            'id="app-left-rail"',
            'id="tab-btn-run"',
            'id="tab-btn-designer"',
            'id="tab-btn-monitor"',
            'id="tab-btn-assets"',
            'class="des-file-bar"',
            'id="btn-new-mod"',
            'id="mod-more-menu"',
            'id="des-subnav-bar"',
            'id="rail-designer-tools"',
            'id="btn-rail-add-action"',
            'id="rail-sec-header"',
            'id="sec-active-sub-pill"',
            'openPaletteFromRail()',
            'id="btn-rail-snippet"',
            'openSnippetFromRail()',
            'function reconcileUseAuthSteps(',
            '(Not in auth.enc)',
            'id="sec-tools-menu"',
            'promptRenameWorkflow()',
        ):
            self.assertIn(marker, html, f"Missing v20.0 left-nav/header marker: {marker}")

        # Left action toolbox MUST be completely gone!
        self.assertNotIn('id="designer-sidebar"', html)
        self.assertNotIn('id="sidebar-action-toolbox"', html)
        self.assertNotIn('id="resizer-left"', html)

    def test_v20_dynamic_visibility_engine_and_zero_clutter_nodata(self):
        html = ui_mod.HTML_APP
        # Live Data Preview starts hidden by default and controlled by syncDynamicVisibility()
        self.assertIn('id="live-excel-strip" class="excel-strip collapsed" style="display:none;"', html)
        for marker in (
            "function syncDynamicVisibility()",
            "const showStrip = hasModeData && hasSourcePath",
            'id="sec-tab-loop"',
            'id="sec-tab-tables"',
            'id="dbg-opt-row1"',
            'id="run-stat-grid"',
            'id="run-progress-wrap"',
            "if (statGrid) statGrid.style.display = useData",
            "if (bTest1) bTest1.style.display = useData",
            "if (bRetry) bRetry.style.display = (useData && isExcel)",
        ):
            self.assertIn(marker, html, f"Missing dynamic visibility marker: {marker}")

    def test_v20_card_four_core_actions_ws_hod_launch_and_play_auto_refresh(self):
        html = ui_mod.HTML_APP
        # 1. Step card 4 core actions: Select (step-sel-chk), Play, Disable/Enable, Delete
        for marker in (
            'selChk.className = "step-sel-chk"',
            'data-act="play"',
            'data-act="toggle-en"',
            'data-act="del"',
            'data-act="dup"',
            'step-icon-btn[data-act="toggle-en"].is-off',
            '<svg width="13" height="13"',
            'class="rail-mode-switch"',
        ):
            self.assertIn(marker, html, f"Missing card 4-action marker: {marker}")

        # 2. Both .ws (PCOMM) and .hod (IBM ACS) clearly supported in Picker & Settings & Runner
        self.assertIn("Launch .ws/.hod", html)
        self.assertIn("AUTO (.ws / .hod)", html)
        self.assertIn("Emulator Profile (<code>.ws / .hod</code>)", html)
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rpa_studio.py"), encoding="utf-8") as f:
            self.assertIn("*.ws;*.hod", f.read())

        # 3. Screen Picker auto-refresh after Play (fixes fast-step race condition!)
        for marker in (
            "lastRefreshedDebugJobId",
            "async function refreshScreenAfterPlay()",
            "if (!screenLines.length) {",
            "await grabLiveScreen({ silent: true });",
            "await termRefresh(true);",
            "refreshScreenAfterPlay();",
        ):
            self.assertIn(marker, html, f"Missing Play auto-refresh marker: {marker}")

        # 4. Comfortable Debug Workbench (spacious Light/Dark-native toolbar + overflow menu)
        for marker in (
            'id="wb-opts-menu"',
            "function toggleWbOptsMenu()",
            "function togglePickerOptionsDrawer()",
            "dbg-status-strip",
            ".dbg-row .step-tag",
            "Start Debug",
            "Continue (F5)",
            "Step Over (F10)",
        ):
            self.assertIn(marker, html, f"Missing comfortable Debug Workbench marker: {marker}")

    def test_v20_3_ibm_acs_eab_fab_no_phantom_red_blocks_in_png_and_codes(self):
        # Reproduces IBM ACS EHLLAPI EAB putting 0x42 (bit 6 SOF flag) at FAB pos0-1 before input fields
        rows, cols = 24, 80
        lines = [" " * cols for _ in range(rows)]
        lines[4] = ("  Menu . . . . . . . . . . . . . . MENU      " + "          ").ljust(cols)
        lines[5] = ("    Library  . . . . . . . . . . .            *LIBL     ").ljust(cols)
        lines[6] = ("  Return point . . . . . . . . . . RTNPNT    *YES       ").ljust(cols)
        lines[23] = ("  ERR_BANNER").ljust(cols)

        all_fields = [
            {"row": 5, "col": 46, "len": 10, "prot": False, "disp": True, "hi": False, "num": False},
            {"row": 6, "col": 47, "len": 10, "prot": False, "disp": True, "hi": False, "num": False},
            {"row": 7, "col": 46, "len": 4, "prot": False, "disp": True, "hi": False, "num": False},
        ]
        eab = bytearray([0x02] * (rows * cols))
        # IBM ACS sets 0x42 at FAB cell (col-1, 0-based col-2) before every input field
        for f in all_fields:
            p0 = (f["row"] - 1) * cols + (f["col"] - 1)
            eab[p0 - 1] = 0x42
        # Real Reverse-Image red banner on row 24 (non-FAB text cells) MUST stay red!
        for c in range(2, 12):
            eab[23 * cols + c] = 0x4F

        # 1. Color codes for Screen Picker must have ZERO phantom 'R' at FAB positions, and keep 'R' on row 24 banner!
        codes = engine.encode_screen_color_codes(lines, all_fields=all_fields, eab_bytes=bytes(eab))
        for f in all_fields:
            rr, cc = f["row"] - 1, f["col"] - 2
            self.assertNotEqual(codes[rr][cc], "R", f"Phantom red FAB leaked at R{f['row']}C{cc+1}!")
        self.assertEqual(codes[23][2:12], "R" * 10)

        # 2. Rendered PNG must have ZERO red pixels at FAB cells before *LIBL (row 6) & *YES (row 7) when only row 5 has a mark!
        td = tempfile.mkdtemp(prefix="rpa_ut_fab203_")
        try:
            out_png = os.path.join(td, "acs_clean.png")
            marks = [{"row": 5, "end_row": 5, "col": 46, "len": 10, "style": "box", "color": "#FF1E1E", "width": 3, "label": ""}]
            engine.render_screen_color_to_png(lines, out_png, all_fields=all_fields, eab_bytes=bytes(eab), marks=marks)
            self.assertTrue(os.path.isfile(out_png))
            from PIL import Image as PILImage
            im = PILImage.open(out_png).convert("RGB")
            # Sample row 6 & row 7 FAB column (col 46 / col 45) — must be dark background, NOT (220,38,38)!
            hdr_h, pad_y, pad_x, char_h = 26, 10, 14, 20
            char_w = (im.width - pad_x * 2) / cols
            for rr, fab_c in [(5, 45), (6, 44)]:
                px = int(pad_x + (fab_c + 0.5) * char_w)
                py = int(hdr_h + pad_y + (rr + 0.5) * char_h)
                r_v, g_v, b_v = im.getpixel((px, py))
                self.assertLess(r_v, 60, f"Phantom red pixel ({r_v},{g_v},{b_v}) at FAB row {rr+1}, col {fab_c+1}!")
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v20_4_dynamic_top_right_play_bar_and_hide_disabled_toggle(self):
        html = ui_mod.HTML_APP
        # 1. Play status bar relocated inside Row 1 (.des-file-bar) with zero-overlap flex classes
        i_filebar = html.find('<div class="des-file-bar">')
        i_subnav = html.find('<div id="des-subnav-bar"')
        i_playbar = html.find('<div id="bottom-debug-bar" class="des-play-bar"')
        i_logdrawer = html.find('<div id="dbg-log-drawer" class="des-log-drawer"')
        self.assertGreater(i_filebar, 0)
        self.assertGreater(i_playbar, i_filebar)
        self.assertLess(i_playbar, i_subnav, "#bottom-debug-bar must be inside Row 1 (.des-file-bar) before #des-subnav-bar")
        self.assertGreater(i_logdrawer, i_playbar)
        self.assertLess(i_logdrawer, i_subnav, "#dbg-log-drawer must be right below Row 1 before #des-subnav-bar")

        # 2. Dynamic button visibility & Hide Disabled (OFF) toggle in Design + Debug
        for marker in (
            'id="btn-hide-disabled"',
            'onclick="toggleHideDisabledSteps()"',
            'let hideDisabledSteps = false;',
            'function countDisabledStepsRecursive(',
            'function syncHideDisabledUI()',
            'function toggleHideDisabledSteps()',
            'if (hideDisabledSteps && s.disabled) return;',
            'id="btn-dbg-hide-disabled"',
            'dbgCont.style.display = isBpPaused ? "inline-flex" : "none"',
            'dbgStep.style.display = isBpPaused ? "inline-flex" : "none"',
            'dbgPause.style.display = dj.running ? "inline-flex" : "none"',
            'dbgStop.style.display = dj.running ? "inline-flex" : "none"',
            'btnDbgReset.style.display = varCount > 0 ? "inline-flex" : "none"',
            'dbgDrawer.dataset.fromDebug',
        ):
            self.assertIn(marker, html, f"Missing v20.4 marker: {marker}")

    def test_v20_5_output_only_excel_mode_none_and_excel_no_source_and_dll_c_fix(self):
        # 1. PowerShell single-element array unrolling guard (fixes Unable to load DLL 'C')
        self.assertIn("return ,([string[]]$out.ToArray())", engine.PS_EHLLAPI_COMMON)
        self.assertIn("$cands = @(Find-EhllapiDllCandidates $prefer)", engine.PS_EHLLAPI_COMMON)
        self.assertIn('$ehllDlls = @(Find-EhllapiDllCandidates "acs")', studio.PS_LIST_SESSIONS_SCRIPT)

        # 2. Preflight allows mode: excel Output-Only (empty source_path + filled output_path)
        #    AND mode: none with output_path; still rejects mode: excel when BOTH are empty!
        cfg_excel_out_only = "mode: excel\nsession: A\nsource_path: \noutput_path: data\\hasil_only.xlsx\n[SETUP]\nlog: hi\n"
        pf1 = studio.validate_config_preflight(cfg_excel_out_only)
        self.assertTrue(pf1["ok"], f"Expected Output-Only Excel to pass preflight, got: {pf1}")
        gate1 = studio.run_full_preflight_gate(cfg_excel_out_only, {}, check_session=False)
        self.assertTrue(gate1["ok"], f"Expected Output-Only Excel to pass gate, got: {gate1}")

        cfg_none_out_only = "mode: none\nsession: A\noutput_path: data\\none_only.xlsx\n[SETUP]\nlog: hi\n"
        pf2 = studio.validate_config_preflight(cfg_none_out_only)
        self.assertTrue(pf2["ok"], f"Expected mode: none + output_path to pass preflight, got: {pf2}")

        cfg_excel_both_empty = "mode: excel\nsession: A\nsource_path: \noutput_path: \n[SETUP]\nlog: hi\n"
        pf3 = studio.validate_config_preflight(cfg_excel_both_empty)
        self.assertFalse(pf3["ok"], "Expected mode: excel with empty source_path AND output_path to fail")

        # 3. build_debug_runner_config preserves output_path ONLY for Output-Only workflows
        dbg_out_only = studio.build_debug_runner_config(
            {"headers": {"mode": "excel", "source_path": "", "output_path": "data\\data.xlsx", "output_sheet": "Bukti"}, "setup": []},
            steps_to_run=[], session_name="A", debug_scope="section", active_section="setup", use_real_data=False
        )
        self.assertIn("output_path: data\\data.xlsx", dbg_out_only)
        self.assertIn("output_sheet: Bukti", dbg_out_only)
        # v22.14: build_debug_runner_config preserves output_path even when source_path is filled
        # (so Designer Play [SETUP] / Save Data works out of the box), while still using mode: none
        dbg_with_src = studio.build_debug_runner_config(
            {"headers": {"mode": "excel", "source_path": "data\\prod.xlsx", "output_path": "data\\prod.xlsx"}, "setup": []},
            steps_to_run=[], session_name="A", debug_scope="section", active_section="setup", use_real_data=False
        )
        self.assertIn("mode: none", dbg_with_src)
        self.assertIn("output_path: data\\prod.xlsx", dbg_with_src)

        # 4. E2E DataStore Output-Only Excel: creates real .xlsx with Col A headers + Row 2 values + 2 embedded PNGs!
        td = tempfile.mkdtemp(prefix="rpa_ut_outonly_")
        try:
            from PIL import Image as PILImage
            img1 = os.path.join(td, "before.png")
            img2 = os.path.join(td, "after.png")
            PILImage.new("RGB", (120, 80), (10, 80, 30)).save(img1)
            PILImage.new("RGB", (120, 80), (20, 40, 120)).save(img2)

            for m_mode, fn in (("none", "out_none.xlsx"), ("excel", "out_excel.xlsx")):
                out_xlsx = os.path.join(td, fn)
                logger = engine.EngineLogger(os.path.join(td, "logs"))
                st = engine.DataStore({
                    "mode": m_mode, "source_path": "", "output_path": out_xlsx,
                    "output_sheet": "Bukti", "generate_summary_sheet": "yes"
                }, logger)
                st.load()
                self.assertTrue(st._output_only)
                st.save_value(None, "STATUS", "BERHASIL")
                st.save_image(None, "before", img1)
                st.save_image(None, "after", img2)
                st.flush({"run_name": "UT", "session": "A", "processed": 1, "success": 1, "failed": 0, "skipped": 0, "duration_sec": 1.2})
                st.close()

                self.assertTrue(os.path.isfile(out_xlsx), f"Output Excel not created for mode={m_mode}")
                wb = openpyxl.load_workbook(out_xlsx)
                self.assertIn("Bukti", wb.sheetnames)
                self.assertIn("Summary", wb.sheetnames)
                ws = wb["Bukti"]
                # Column A must be STATUS (NOT empty Column A!)
                self.assertEqual(ws.cell(1, 1).value, "STATUS")
                self.assertEqual(ws.cell(1, 2).value, "before")
                self.assertEqual(ws.cell(1, 3).value, "after")
                self.assertEqual(ws.cell(2, 1).value, "BERHASIL")
                self.assertEqual(len(ws._images), 2, f"Expected 2 embedded images in {fn}, got {len(ws._images)}")
                wb.close()
        finally:
            shutil.rmtree(td, ignore_errors=True)

        # 5. UI markers for Output Excel (Optional) in Settings & Run tab
        html = ui_mod.HTML_APP
        for marker in (
            'id="run-none-out-wrap"',
            'id="run-none-out-path"',
            'browseRunnerNoneOutput()',
            'Output Excel (Optional)',
            'Output Excel File (optional)',
        ):
            self.assertIn(marker, html, f"Missing v20.5 UI marker: {marker}")

    def test_v20_6_clean_excel_template_live_preview_and_zindex_layering(self):
        # 1. Clean Excel Template: ONLY user-defined columns (NO forced STATUS/KETERANGAN/BUKTI!)
        td = tempfile.mkdtemp(prefix="rpa_ut_tpl206_")
        try:
            tpl = os.path.join(td, "user_only.xlsx")
            cfg = (
                "mode: excel\nsession: A\n"
                "[SETUP]\nlog: Start\n"
                "[LOOP]\n"
                'fill: "No Rek" = [NO_REK]\n'
                'fill: "Nominal" = [NOMINAL]\n'
                "snap:\n"
                "save_img: BEFORE = [LAST_SNAP_IMG]\n"
                "save_img: AFTER = [LAST_SNAP_IMG]\n"
            )
            r = studio.generate_excel_template(cfg, tpl)
            self.assertEqual(r["status"], "OK", r)
            self.assertEqual(r["columns"], ["NO_REK", "NOMINAL", "BEFORE", "AFTER"])
            self.assertNotIn("STATUS", r["columns"])
            self.assertNotIn("KETERANGAN", r["columns"])
            self.assertNotIn("BUKTI", r["columns"])
            wb = openpyxl.load_workbook(tpl)
            ws = wb["Data"]
            hdrs = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
            wb.close()
            self.assertEqual(hdrs, ["NO_REK", "NOMINAL", "BEFORE", "AFTER"])

            # Empty workflow with 0 user columns must return clear error (not junk STATUS/KETERANGAN/BUKTI)
            r_empty = studio.generate_excel_template("mode: excel\nsession: A\n[LOOP]\nlog: hi\n", os.path.join(td, "empty.xlsx"))
            self.assertEqual(r_empty["status"], "ERROR")
        finally:
            shutil.rmtree(td, ignore_errors=True)

        # 2. UI markers for z-index fix, [VAR] Chips button, and vertical Live Data Preview
        html = ui_mod.HTML_APP
        for marker in (
            'position: relative; z-index: 60 !important;',
            '.dd-menu { z-index: 120 !important; }',
            'z-index: 15 !important;',
            'flex-direction: column !important;',
            'id="btn-var-chips"',
            'excelStripUserCollapsed',
            'setLiveExcelStripCollapsed(',
            'loadLiveExcelStrip(true, true)',
        ):
            self.assertIn(marker, html, f"Missing v20.6 UI marker: {marker}")

    def test_v20_7_by_click_rail_data_preview_card_dup_and_bulk_cancel(self):
        html = ui_mod.HTML_APP
        for marker in (
            'id="btn-rail-data-preview"',
            'onclick="toggleDataPreviewFromRail()"',
            'let dataPreviewOpen = false;',
            'function toggleDataPreviewFromRail()',
            'function closeDataPreviewPanel()',
            'id="btn-excel-strip-close"',
            'id="btn-bulk-sel-all"',
            'id="btn-bulk-cancel"',
            '&#10005; Cancel',
            'data-act="dup" title="Gandakan kartu langkah ini tepat di bawahnya (1-klik)"',
        ):
            self.assertIn(marker, html, f"Missing v20.7 marker: {marker}")

    def test_v20_8_zero_browser_autofill_and_palette_keyboard_navigation(self):
        html = ui_mod.HTML_APP
        for marker in (
            'type="search" id="palette-search" autocomplete="off"',
            'type="search" id="cmdk-input" autocomplete="off"',
            'type="search" id="step-search-input" autocomplete="off"',
            'type="search" id="wb-var-filter" autocomplete="off"',
            'type="search" id="log-search-input" autocomplete="off"',
            'function suppressBrowserAutofill(el)',
            'document.addEventListener("focusin", (e) => suppressBrowserAutofill(e.target), true);',
            'let paletteSelIdx = 0;',
            'function setPaletteSelIdx(idx)',
            '.pal-card:hover, .pal-card.is-active',
            'ev.key === "ArrowRight"',
            'ev.key === "ArrowDown"',
        ):
            self.assertIn(marker, html, f"Missing v20.8 marker: {marker}")

    def test_v20_9_custom_skip_completed_value_not_empty_and_embedded_images(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_skip209_")
        try:
            from PIL import Image as PILImage
            img_p = os.path.join(td, "cap.png")
            PILImage.new("RGB", (80, 50), (0, 120, 60)).save(img_p)

            # Build real Excel file: 3 rows with columns NO_REK, BEFORE, AFTER, KET
            xlsx_p = os.path.join(td, "skip_test.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Data"
            ws.append(["NO_REK", "BEFORE", "AFTER", "KET"])
            ws.append(["001", "", "", "DONE"])       # Row 2: has BEFORE + AFTER images + KET=DONE
            ws.append(["002", "", "", "GAGAL: err"]) # Row 3: has ONLY BEFORE image (half-finished!) + KET=GAGAL
            ws.append(["003", "", "", ""])           # Row 4: no images, empty KET
            # Anchor images: Row 2 -> B2 & C2; Row 3 -> B3 only!
            ws.add_image(engine.XLImage(img_p), "B2")
            ws.add_image(engine.XLImage(img_p), "C2")
            ws.add_image(engine.XLImage(img_p), "B3")
            wb.save(xlsx_p)
            wb.close()

            logger = engine.EngineLogger(os.path.join(td, "logs"))

            # Case A: has_image on "BEFORE, AFTER" -> ONLY Row 2 skipped (Row 3 has only BEFORE so NOT skipped!)
            st_img = engine.DataStore({
                "mode": "excel", "source_path": xlsx_p, "output_path": xlsx_p,
                "auto_backup_excel": "no", "skip_if_done": "yes",
                "skip_check_cols": "BEFORE, AFTER", "skip_condition": "has_image",
            }, logger)
            st_img.load()
            self.assertEqual(len(st_img.rows), 3)
            self.assertTrue(st_img.is_row_completed(st_img.rows[0][0], st_img.rows[0][1])[0])
            self.assertFalse(st_img.is_row_completed(st_img.rows[1][0], st_img.rows[1][1])[0])
            self.assertFalse(st_img.is_row_completed(st_img.rows[2][0], st_img.rows[2][1])[0])
            st_img.close()

            # Case B: not_empty on "KET" -> Row 2 ("DONE") skipped; Row 3 ("GAGAL: err") NOT skipped; Row 4 ("") NOT skipped!
            st_ne = engine.DataStore({
                "mode": "excel", "source_path": xlsx_p, "output_path": xlsx_p,
                "auto_backup_excel": "no", "skip_if_done": "yes",
                "skip_check_cols": "KET", "skip_condition": "not_empty",
            }, logger)
            st_ne.load()
            self.assertTrue(st_ne.is_row_completed(st_ne.rows[0][0], st_ne.rows[0][1])[0])
            self.assertFalse(st_ne.is_row_completed(st_ne.rows[1][0], st_ne.rows[1][1])[0])
            self.assertFalse(st_ne.is_row_completed(st_ne.rows[2][0], st_ne.rows[2][1])[0])
            st_ne.close()

            # Case C: value on "KET" with custom values "OK, DONE"
            st_val = engine.DataStore({
                "mode": "excel", "source_path": xlsx_p, "output_path": xlsx_p,
                "auto_backup_excel": "no", "skip_if_done": "yes",
                "skip_check_cols": "KET", "skip_condition": "value", "skip_done_values": "OK, DONE",
            }, logger)
            st_val.load()
            self.assertTrue(st_val.is_row_completed(st_val.rows[0][0], st_val.rows[0][1])[0])
            self.assertFalse(st_val.is_row_completed(st_val.rows[1][0], st_val.rows[1][1])[0])
            self.assertEqual(st_val.get_retry_status_value(st_val.rows[1][1]), "GAGAL: ERR")
            st_val.close()

            # Case D: not_empty_or_image on "AFTER" -> Row 2 (image in C2) skipped, Row 3 & Row 4 NOT skipped!
            st_both = engine.DataStore({
                "mode": "excel", "source_path": xlsx_p, "output_path": xlsx_p,
                "auto_backup_excel": "no", "skip_if_done": "yes",
                "skip_check_cols": "AFTER", "skip_condition": "not_empty_or_image",
            }, logger)
            st_both.load()
            self.assertTrue(st_both.is_row_completed(st_both.rows[0][0], st_both.rows[0][1])[0])
            self.assertFalse(st_both.is_row_completed(st_both.rows[1][0], st_both.rows[1][1])[0])
            self.assertFalse(st_both.is_row_completed(st_both.rows[2][0], st_both.rows[2][1])[0])
            st_both.close()
        finally:
            shutil.rmtree(td, ignore_errors=True)

        # UI & defaults check
        html = ui_mod.HTML_APP
        for marker in (
            'id="run-skip-custom-wrap"',
            'id="run-skip-cols"',
            'id="run-skip-cond"',
            'id="run-skip-vals"',
            'function toggleSkipCustomUI()',
            'Not Empty or Image',
            'Has Image',
            'skip_check_cols',
            'skip_condition',
            'skip_done_values',
        ):
            self.assertIn(marker, html, f"Missing v22.3 marker: {marker}")



class Test36V210StepProgressSummaryTextAndMultilineSql(unittest.TestCase):
    def test_v21_0_opsi_b_step_progress_summary_text_email_and_multiline_sql(self):
        import json, os, shutil, tempfile, zipfile
        from unittest.mock import patch
        import openpyxl
        import rpa_table_core as core
        import rpa_engine_as400 as engine
        import rpa_studio as studio
        import studio_ui as ui_mod

        # 1. BUILTIN_VARS_SET includes all summary & step vars and excludes them from template columns
        for v in (
            "SUMMARY_TEXT", "SUMMARY_FILE", "TOTAL_ROWS", "PROCESSED_COUNT",
            "SUCCESS_COUNT", "FAIL_COUNT", "SKIP_COUNT",
            "TOTAL_STEPS", "EXECUTED_STEPS", "DURATION_SEC",
        ):
            self.assertIn(v, core.BUILTIN_VARS_SET)

        # 2. Multi-line 5250 SQL / newline normalization + PowerShell Send-ActiveText + NEWLINE key
        self.assertEqual(engine.PCOMM_KEY_MAP.get("NEWLINE"), "[newline]")
        sql_lines = engine.split_multiline_5250_text(
            "SELECT * FROM LIB/FILE\\nWHERE STATUS = 'A'{NL}FETCH FIRST 10 ROWS ONLY"
        )
        self.assertEqual(
            sql_lines,
            ["SELECT * FROM LIB/FILE", "WHERE STATUS = 'A'", "FETCH FIRST 10 ROWS ONLY"],
        )
        # Real CRLF + Windows drive path safety
        self.assertEqual(engine.split_multiline_5250_text("LINE1\r\nLINE2"), ["LINE1", "LINE2"])
        self.assertEqual(engine.split_multiline_5250_text("C:\\new_folder\\data.xlsx"), ["C:\\new_folder\\data.xlsx"])
        self.assertIn("Send-ActiveKey \"[newline]\"", engine.PS_PCOMM_WORKER)
        self.assertIn("Set-ActiveCursor ([int]$req.row) ([int]$req.col)", engine.PS_PCOMM_WORKER)

        # 3. End-to-End Opsi B global step progress + [SUMMARY_TEXT] available inside [END] send_email + summary_*.txt in Audit Pack
        td = tempfile.mkdtemp(prefix="rpa_ut_v21_")
        try:
            xlsx_p = os.path.join(td, "data.xlsx")
            log_d = os.path.join(td, "logs")
            aud_d = os.path.join(td, "audit")
            mon_p = os.path.join(td, "mon_state.json")

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(["KODE", "STATUS"])
            ws.append(["A01", "BERHASIL"])   # skipped!
            ws.append(["A02", ""])           # processed!
            wb.save(xlsx_p)

            cfg_txt = f"""
mode: excel
session: A
source_path: {xlsx_p}
output_path: {xlsx_p}
log_dir: {log_d}
audit_pack: yes
audit_pack_dir: {aud_d}
auto_backup_excel: no
generate_summary_sheet: yes
skip_if_done: yes

[SETUP]
log: Setup 1
# disabled step should NOT count in planned total
# ~log: Disabled step
var: [FLAG] = "OK"

[LOOP]
if: [FLAG] == "OK" {{
    log: Nested step inside IF for [KODE]
}}
save: STATUS = BERHASIL

[END]
send_email: to="ops@corp.local" | subject="Laporan ([SUCCESS_COUNT]/[TOTAL_ROWS])" | body="Halo Tim,\\n\\n[SUMMARY_TEXT]" | attach=""
"""
            cfg = core.parse_config(cfg_txt, name="MOD_V21_TEST")
            # Mark one disabled step in setup to verify exclusion
            cfg["setup"].append({"type": "log", "msg": "skip me", "disabled": True})

            sent_emails = []
            def fake_send_email_owa(**kwargs):
                sent_emails.append(kwargs)
                return True, "OK"

            eng = engine.RPAEngine(cfg, monitor_state_path=mon_p)
            eng.bridge.start = lambda: None
            eng.bridge.close = lambda: None
            eng.bridge.connected = True
            eng.bridge.session_name = "A"

            with patch.object(engine, "send_email_owa", side_effect=fake_send_email_owa):
                rc = eng.run()

            self.assertEqual(rc, 0)
            # Planned: setup(2 active) + loop(2 active * 2 rows) + end(1 active) = 7
            self.assertEqual(eng.global_step_total, 7)
            self.assertEqual(eng.global_step_done, 7)
            # Executed: setup(2) + row1 skipped(0) + row2 loop(2 top + 1 nested if = 3) + end(1) = 6
            self.assertEqual(eng.executed_steps_total, 6)
            self.assertEqual(eng.success_count, 1)
            self.assertEqual(eng.skip_count, 1)

            # [SUMMARY_TEXT] was already populated when send_email ran inside [END]!
            self.assertEqual(len(sent_emails), 1)
            self.assertIn("Laporan (1/2)", sent_emails[0]["subject"])
            body = sent_emails[0]["body"]
            self.assertIn("Halo Tim,\n\n", body)
            self.assertIn("RPA AS/400 EXECUTION SUMMARY", body)
            self.assertIn("Total Data       : 2 baris", body)
            self.assertIn("Sukses       : 1", body)
            self.assertIn("Dilewati     : 1", body)
            self.assertIn("Total Step       : 6 dijalankan", body)

            # summary_*.txt created in log_dir and bundled in Audit Pack ZIP
            self.assertTrue(os.path.isfile(eng.summary_file_path))
            zips = [os.path.join(aud_d, z) for z in os.listdir(aud_d) if z.endswith(".zip")]
            self.assertEqual(len(zips), 1)
            with zipfile.ZipFile(zips[0], "r") as zf:
                names = zf.namelist()
                self.assertTrue(any(os.path.basename(eng.summary_file_path) in n for n in names), names)

            # Excel Summary sheet contains Total Step Dijalankan
            wb2 = openpyxl.load_workbook(xlsx_p)
            self.assertIn("Summary", wb2.sheetnames)
            sum_vals = {str(r[0]): str(r[1]) for r in wb2["Summary"].iter_rows(values_only=True) if r and r[0]}
            self.assertIn("Total Step Dijalankan", sum_vals)
            self.assertIn("6 (Planned: 7)", sum_vals["Total Step Dijalankan"])
            wb2.close()

            # Monitor state JSON & JobInstance.snapshot() expose Opsi B step progress + summary_text
            with open(mon_p, "r", encoding="utf-8") as mf:
                mon_data = json.load(mf)
            self.assertEqual(mon_data["global_step_done"], 7)
            self.assertEqual(mon_data["global_step_total"], 7)
            self.assertEqual(mon_data["executed_steps"], 6)
            self.assertIn("RPA AS/400 EXECUTION SUMMARY", mon_data["summary_text"])

            ji = studio.JobInstance("j_v21_test", "MOD_V21_TEST", "A", "excel")
            ji.monitor_state_path = mon_p
            ji.running = False
            snap = ji.snapshot(include_logs=False)
            self.assertEqual(snap["global_step_done"], 7)
            self.assertEqual(snap["global_step_total"], 7)
            self.assertEqual(snap["global_step_pct"], 100)
            self.assertEqual(snap["executed_steps"], 6)
            self.assertIn("RPA AS/400 EXECUTION SUMMARY", snap["summary_text"])
        finally:
            shutil.rmtree(td, ignore_errors=True)

        # 4. UI v22.3 markers check
        html = ui_mod.HTML_APP
        for marker in (
            'id="run-step-progress-card"',
            'id="st-step-prog"',
            'id="st-step-exec"',
            'id="st-step-bar"',
            'id="btn-copy-summary"',
            "copyLastSummaryText",
            "SUMMARY_TEXT",
            "NEWLINE",
        ):
            self.assertIn(marker, html, f"Missing v22.3 UI marker: {marker}")




class Test37V211FastControlPickerAndFifoQueue(unittest.TestCase):
    def test_v21_1_fast_snap_no_stale_cursor_overwrite_and_fifo_ui(self):
        import rpa_engine_as400 as engine
        import rpa_studio as studio
        import studio_ui as ui_mod

        # 1. PowerShell worker fast_snap skips heavy COM/EHLLAPI scans
        self.assertIn("$fastSnap = [bool]$req.fast_snap", engine.PS_PCOMM_WORKER)
        self.assertIn("if (-not $fastSnap)", engine.PS_PCOMM_WORKER)

        # 2. InteractiveTerminalManager caches fields/colors & NEVER forces set_cursor on type
        tm = studio.InteractiveTerminalManager()
        tm.session = "A"
        tm.emulator = "auto"
        tm.backend = "PCOMM"
        sent_reqs = []

        class _DummyProc:
            def poll(self):
                return None

        tm.proc = _DummyProc()
        base_lines = [" " * 80 for _ in range(24)]
        base_lines[4] = ("USER  " + " " * 10).ljust(80)

        def fake_call(req):
            sent_reqs.append(dict(req))
            is_fast = bool(req.get("fast_snap"))
            lines = list(base_lines)
            if req.get("text"):
                lines[4] = ("USER  " + req["text"]).ljust(80)
            resp = {
                "status": "OK",
                "fast": is_fast,
                "rows": 24,
                "cols": 80,
                "lines": lines,
                "cursor_row": 5,
                "cursor_col": 7 + len(req.get("text", "")),
                "oia": {"ready": True, "code": 0, "status": "READY"},
                "backend": "PCOMM",
            }
            if not is_fast:
                resp["fields"] = [{"idx": 1, "row": 5, "col": 7, "len": 10, "type": "ALPHA", "hidden": False}]
                resp["all_fields"] = [{"row": 5, "col": 7, "len": 10, "protected": False, "hidden": False}]
            return resp

        tm._call = fake_call

        # Step A: Initial refresh -> full snap (fast_snap=False) populates cache
        s0 = tm.interact("A", act="refresh", want_color=True)
        self.assertEqual(s0["status"], "OK")
        self.assertFalse(s0["fast"])
        self.assertFalse(sent_reqs[-1]["fast_snap"])
        self.assertEqual(len(s0["fields"]), 1)

        # Step B: Click -> fast_snap=True, sets cursor
        s1 = tm.interact("A", act="click", row=5, col=7, want_color=True)
        self.assertTrue(s1["fast"])
        self.assertTrue(sent_reqs[-1]["fast_snap"])
        self.assertTrue(sent_reqs[-1].get("set_cursor"))

        # Step C: Rapid typing -> fast_snap=True AND NO set_cursor (prevents char #1 overwrite!)
        s2 = tm.interact("A", act="type", row=5, col=7, text="HELLO", want_color=True, record=True)
        self.assertTrue(s2["fast"])
        self.assertTrue(sent_reqs[-1]["fast_snap"])
        self.assertNotIn("set_cursor", sent_reqs[-1])
        self.assertEqual(s2["cursor_col"], 12)
        self.assertIn("color_rows", s2)

        # Step D: Local nav key (LEFT / BACKSPACE) -> fast_snap=True
        s3 = tm.interact("A", act="key", key="BACKSPACE", want_color=True)
        self.assertTrue(s3["fast"])
        self.assertTrue(sent_reqs[-1]["fast_snap"])

        # Step E: Host AID key (ENTER) -> full snap (fast_snap=False) refreshes fields & colors
        s4 = tm.interact("A", act="key", key="ENTER", want_color=True)
        self.assertFalse(s4["fast"])
        self.assertFalse(sent_reqs[-1]["fast_snap"])
        self.assertTrue(sent_reqs[-1]["wait_ready"])

        # 3. UI FIFO queue, optimistic local echo, O(1) cell patcher, and paste support
        html = ui_mod.HTML_APP
        for marker in (
            "function enqueueTermAction(",
            "async function pumpTermActionQueue()",
            "function optimisticTermEchoChar(",
            "function optimisticTermMoveOrEdit(",
            "function patchTerminalSnapshotFast(",
            "function setTermVisualCursor(",
            "termGridCellEls",
            "TERM_LOCAL_FAST_KEYS",
            'addEventListener("paste"',
        ):
            self.assertIn(marker, html, f"Missing v22.3 Control Picker marker: {marker}")




class Test38V220SubfileAutoScrollAndAutoMarkBeforeAfter(unittest.TestCase):
    def test_v22_0_dsl_exact_match_2way_autoscroll_and_automark_before_after(self):
        import os, shutil, tempfile
        import openpyxl
        import rpa_table_core as core
        import rpa_engine_as400 as engine
        import rpa_studio as studio
        import studio_ui as ui_mod

        # 1. Built-in vars + Exact Match boundary guard
        for v in ("FOUND_ROW", "FOUND_COL", "LAST_BEFORE_IMG", "LAST_AFTER_IMG"):
            self.assertIn(v, core.BUILTIN_VARS_SET)

        hits_flex = core.find_flex_matches_in_line("105  10  210", "10", exact_match=False)
        hits_exact = core.find_flex_matches_in_line("105  10  210", "10", exact_match=True)
        self.assertEqual(len(hits_flex), 3)
        self.assertEqual(hits_exact, [(6, 7)])

        # 2. DSL parse + serialize roundtrip for fill_row (Auto-Scroll + Auto-Mark) + fill + fill_at
        dsl_in = """
mode: excel
session: A
source_path: data\\data.xlsx
output_path: data\\data.xlsx

[LOOP]
fill_row: "[CIF] [CCY]" = [RATE] | dir=right | slot=2 | rows=6-10 | scroll=auto | max_pages=25 | end="Akhir" | exact=yes | mark=before_after | mark_target=row | mark_style=box | save_before=before | save_after=after
fill: "Limit" = [LIM] | mark=before_after | save_before=lim_bef | save_after=lim_aft
fill_at: 10, 20 = 99 | mark=after | mark_style=underline
"""
        cfg = core.parse_config(dsl_in, name="MOD_V22")
        s_fr, s_f, s_fa = cfg["loop"][0], cfg["loop"][1], cfg["loop"][2]
        self.assertEqual(s_fr["scroll"], "auto")
        self.assertEqual(s_fr["slot"], "2")
        self.assertEqual(s_fr["max_pages"], "25")
        self.assertEqual(s_fr["end"], "Akhir")
        self.assertEqual(s_fr["exact"], "yes")
        self.assertEqual(s_fr["mark"], "before_after")
        self.assertEqual(s_fr["mark_target"], "row")
        self.assertEqual(s_fr["mark_style"], "box")
        self.assertEqual(s_fr["save_before"], "before")
        self.assertEqual(s_fr["save_after"], "after")
        self.assertEqual(s_f["mark"], "before_after")
        self.assertEqual(s_fa["mark"], "after")
        self.assertEqual(s_fa["mark_style"], "underline")

        dsl_out = core.serialize_config(cfg)
        for tok in (
            "scroll=auto", "slot=2", "max_pages=25", "end=\"Akhir\"", "exact=yes",
            "mark=before_after", "mark_target=row", "mark_style=box",
            "save_before=before", "save_after=after", "mark=after", "mark_style=underline",
        ):
            self.assertIn(tok, dsl_out, f"Missing serialized v22.3 token: {tok}")

        # 3. 2-Way Subfile Auto-Scroll (start Page 3 -> PageDown to Page 4 Bottom -> auto-RESET -> PageUp to Page 1!) + Auto-Mark Before/After + Excel save_img!
        td = tempfile.mkdtemp(prefix="rpa_ut_v22_")
        try:
            # Template generator picks up save_before & save_after automatically!
            tmpl_p = os.path.join(td, "tmpl.xlsx")
            res_t = studio.generate_excel_template(dsl_out, tmpl_p)
            self.assertEqual(res_t["status"], "OK")
            for col_n in ("CIF", "CCY", "RATE", "before", "after", "lim_bef", "lim_aft"):
                self.assertIn(col_n, res_t["columns"])

            xlsx_p = os.path.join(td, "subfile_data.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(["CIF", "CCY", "RATE"])
            ws.append(["CIF-002", "USD", "5.90"])
            wb.save(xlsx_p)

            def make_page(p_no, rows_data, tag="More..."):
                lns = [" " * 80 for _ in range(24)]
                lns[0] = f"01  CLOCK 08:00:0{p_no}  SUBFILE".ljust(80)
                flds = [{"row": 3, "col": 15, "len": 10, "protected": False}]  # header filter field!
                for r_idx, (cif, ccy, s1, s2) in enumerate(rows_data, start=6):
                    lns[r_idx - 1] = f"  [ ]  {cif}   {ccy}      {s1:<6}   {s2:<6}".ljust(80)
                    flds.append({"row": r_idx, "col": 3, "len": 2, "protected": False})
                    flds.append({"row": r_idx, "col": 27, "len": 6, "protected": False})
                    flds.append({"row": r_idx, "col": 36, "len": 6, "protected": False})
                lns[11] = (" " * 55 + tag).ljust(80)
                return lns, flds

            pages = {
                1: make_page(1, [("CIF-001", "IDR", "1.10", "4.25"), ("CIF-002", "USD", "2.20", "4.50")]),
                2: make_page(2, [("CIF-005", "IDR", "1.00", "4.00"), ("CIF-006", "USD", "2.00", "4.75")]),
                3: make_page(3, [("CIF-009", "IDR", "1.00", "4.30"), ("CIF-010", "USD", "2.00", "4.85")]),
                4: make_page(4, [("CIF-013", "IDR", "1.00", "4.15"), ("CIF-014", "USD", "2.00", "4.90")], tag="Bottom"),
            }
            state = {"page": 3, "cursor": (3, 15), "pressed": [], "filled": [], "snap_n": 0}

            cfg_run = core.parse_config(f"""
mode: excel
session: A
source_path: {xlsx_p}
output_path: {xlsx_p}
log_dir: {os.path.join(td, "logs")}
capture_log_dir: {os.path.join(td, "caps")}
audit_pack: no
auto_backup_excel: no

[LOOP]
fill_row: "[CIF] [CCY]" = [RATE] | dir=right | slot=2 | rows=6-10 | scroll=auto | exact=yes | mark=before_after | save_before=before | save_after=after
""", name="SUBFILE_V22")

            eng = engine.RPAEngine(cfg_run)
            eng.bridge.start = lambda: None
            eng.bridge.close = lambda: None
            eng.bridge.connected = True
            eng.bridge.session_name = "A"

            def fake_get_screen_with_fields():
                return pages[state["page"]]

            def fake_set_cursor(r, c):
                state["cursor"] = (int(r), int(c))

            def fake_press(key):
                k = str(key).upper()
                state["pressed"].append((k, state["cursor"][0]))
                if k == "PAGEDOWN":
                    if state["page"] < 4:
                        state["page"] += 1
                        return {"ready": True, "code": 0}, ""
                    return {"ready": False, "code": 4}, "Roll up or down past the last record"
                if k == "PAGEUP":
                    if state["page"] > 1:
                        state["page"] -= 1
                        return {"ready": True, "code": 0}, ""
                    return {"ready": False, "code": 4}, "Roll up or down past the first record"
                return {"ready": True, "code": 0}, ""

            def fake_fill_at(r, c, val, **kw):
                state["filled"].append((state["page"], r, c, val))

            def fake_capture(is_error=False, mode_override=""):
                state["snap_n"] += 1
                img_p = os.path.join(td, f"snap_{state['snap_n']}.png")
                from PIL import Image
                Image.new("RGB", (60, 30), (10, 40, 20)).save(img_p)
                lbls = [m.get("label", "") for m in eng._active_marks]
                state.setdefault("snap_marks", []).append(lbls)
                eng.vars["LAST_SNAP_IMG"] = img_p
                return img_p

            eng.bridge.get_screen_with_fields = fake_get_screen_with_fields
            eng.bridge.set_cursor = fake_set_cursor
            eng.bridge.press = fake_press
            eng.bridge.fill_at = fake_fill_at
            eng._capture_screen = fake_capture

            rc = eng.run()
            self.assertEqual(rc, 0)
            self.assertTrue(eng.vars["FILL_OK"])
            self.assertEqual(eng.vars["FOUND_ROW"], 7)
            self.assertEqual(eng.vars["FOUND_COL"], 36)  # Right Slot #2!
            # Cursor moved into subfile (row >= 6) BEFORE first PAGEDOWN!
            self.assertGreaterEqual(state["pressed"][0][1], 6)
            # Went down to Page 4, then reversed PageUp to Page 1!
            keys_seq = [k for k, _ in state["pressed"]]
            self.assertIn("PAGEDOWN", keys_seq)
            self.assertIn("PAGEUP", keys_seq)
            self.assertEqual(state["filled"], [(1, 7, 36, "5.90")])
            # Auto-Mark Before & After captured 2 snaps with labels ["before"] and ["after"]!
            self.assertEqual(state["snap_marks"], [["before"], ["after"]])
            self.assertTrue(os.path.isfile(eng.vars["LAST_BEFORE_IMG"]))
            self.assertTrue(os.path.isfile(eng.vars["LAST_AFTER_IMG"]))
            self.assertEqual(eng._active_marks, [])

            # Both images saved cleanly to Excel columns "before" & "after"!
            wb2 = openpyxl.load_workbook(xlsx_p)
            ws2 = wb2.active
            hdrs = [ws2.cell(1, ci).value for ci in range(1, ws2.max_column + 1)]
            self.assertIn("before", hdrs)
            self.assertIn("after", hdrs)
            self.assertEqual(len(ws2._images), 2)
            wb2.close()

            # Test not-found across all pages stops cleanly with ROW_NOT_FOUND_ALL_PAGES
            state["page"] = 3
            ok_nf, info_nf, rsn_nf = eng.bridge.resolve_fill_row_with_scroll(
                "CIF-999 EUR", dir_mode="right", slot=2, rows_spec="6-10", scroll_mode="auto", max_pages=10,
            )
            self.assertFalse(ok_nf)
            self.assertEqual(rsn_nf, "ROW_NOT_FOUND_ALL_PAGES")

            # Test empty value = focus only (no fill_at call!)
            state["page"] = 1
            state["filled"].clear()
            eng._exec_fill_row({"type": "fill_row", "match": "CIF-002 USD", "value": "", "dir": "right", "slot": "2", "rows": "6-10", "scroll": "off"})
            self.assertTrue(eng.vars["FILL_OK"])
            self.assertEqual(state["filled"], [])
            self.assertEqual(state["cursor"], (7, 36))
        finally:
            shutil.rmtree(td, ignore_errors=True)

        # 4. UI v22.3 clean Picker (no + Add Key) & dynamic Auto-Scroll / Auto-Mark markers
        html = ui_mod.HTML_APP
        self.assertNotIn("btn-pick-add-key", html)
        self.assertNotIn("pinCurrentPickerSelection", html)
        for marker in (
            "guessSubfileRowRange",
            "Subfile Scroll",
            "Auto (Down &rarr; Up)",
            "Exact Match",
            "Auto-Mark",
            "After Only (Mark Field)",
            "Before &amp; After (Auto Snap)",
            "Excel Col Before (opt)",
            "Excel Col After (opt)",
            "FOUND_ROW",
            "LAST_BEFORE_IMG",
            "LAST_AFTER_IMG",
        ):
            self.assertIn(marker, html, f"Missing v22.3 UI marker: {marker}")




class Test39V221UniqueSnapFilenameNoOverwrite(unittest.TestCase):
    def test_v22_1_rapid_before_after_and_manual_snap_never_overwrite(self):
        import os, shutil, tempfile
        import rpa_table_core as core
        import rpa_engine_as400 as engine

        td = tempfile.mkdtemp(prefix="rpa_ut_v221_")
        try:
            cap_d = os.path.join(td, "caps")
            cfg = core.parse_config(f"""
mode: none
session: A
log_dir: {os.path.join(td, "logs")}
capture_log_dir: {cap_d}
capture_mode: render
audit_pack: no
""", name="SNAP_UNIQ_V221")
            eng = engine.RPAEngine(cfg)
            eng.bridge.session_name = "A"
            eng.bridge.get_screen = lambda: [" " * 80 for _ in range(24)]
            eng.vars["ROW_INDEX"] = 1

            eng._capture_screen(is_error=False, tag="before")
            p1 = eng.vars["LAST_SNAP_IMG"]
            eng._capture_screen(is_error=False, tag="after")
            p2 = eng.vars["LAST_SNAP_IMG"]
            eng._capture_screen(is_error=False)
            p3 = eng.vars["LAST_SNAP_IMG"]
            eng._capture_screen(is_error=False)
            p4 = eng.vars["LAST_SNAP_IMG"]

            paths = [p1, p2, p3, p4]
            self.assertEqual(len(set(paths)), 4, f"Expected 4 distinct files, got: {paths}")
            for p in paths:
                self.assertTrue(os.path.isfile(p), f"Missing captured PNG: {p}")
            self.assertIn("_before_", os.path.basename(p1))
            self.assertIn("_after_", os.path.basename(p2))
        finally:
            shutil.rmtree(td, ignore_errors=True)




class Test40V222CustomScrollKeysDynamicUI(unittest.TestCase):
    def test_v22_2_custom_scroll_keys_f8_f7_dsl_runtime_and_dynamic_ui(self):
        import rpa_table_core as core
        import rpa_engine_as400 as engine
        import studio_ui as ui_mod

        # 1. DSL roundtrip: custom F8/F7 serialized; default PAGEDOWN/PAGEUP omitted cleanly
        cfg = core.parse_config("""
mode: none
session: A

[SETUP]
fill_row: "CIF-001" = 2 | dir=left | rows=6-10 | scroll=auto | key_down=F8 | key_up=F7
fill_row: "CIF-002" = 2 | dir=left | rows=6-10 | scroll=auto
""", name="CUSTOM_KEYS_V222")
        s1, s2 = cfg["setup"][0], cfg["setup"][1]
        self.assertEqual(s1["key_down"], "F8")
        self.assertEqual(s1["key_up"], "F7")
        self.assertEqual(s1.get("scroll_keys"), "custom")
        self.assertNotIn("key_down", s2)

        dsl_out = core.serialize_config(cfg)
        self.assertIn("key_down=F8", dsl_out)
        self.assertIn("key_up=F7", dsl_out)
        self.assertNotIn("key_down=PAGEDOWN", dsl_out)

        # 2. Runtime 2-way Auto-Scroll presses F8 (down) -> Bottom -> F7 (up) -> finds CIF-001 on Page 1!
        def mk_pg(code, tag="More..."):
            lns = [" " * 80 for _ in range(24)]
            lns[6] = f"  [ ]  {code}".ljust(80)
            lns[11] = (" " * 50 + tag).ljust(80)
            flds = [{"row": 7, "col": 3, "len": 2, "protected": False}]
            return lns, flds

        pages = {1: mk_pg("CIF-001"), 2: mk_pg("CIF-002"), 3: mk_pg("CIF-003", tag="Bottom")}
        st = {"p": 2, "pressed": [], "filled": []}

        eng = engine.RPAEngine(cfg)
        eng.bridge.get_screen_with_fields = lambda: pages[st["p"]]
        eng.bridge.set_cursor = lambda r, c: None

        def fake_press(k):
            ku = str(k).upper()
            st["pressed"].append(ku)
            if ku == "F8" and st["p"] < 3:
                st["p"] += 1
            elif ku == "F7" and st["p"] > 1:
                st["p"] -= 1
            return {"ready": True, "code": 0}, ""

        eng.bridge.press = fake_press
        eng.bridge.fill_at = lambda r, c, v, **kw: st["filled"].append((st["p"], r, c, v))

        eng._exec_fill_row(s1)
        self.assertTrue(eng.vars["FILL_OK"])
        self.assertEqual(st["pressed"], ["F8", "F7", "F7"])
        self.assertEqual(st["filled"], [(1, 7, 3, "2")])

        # 3. Dynamic UI markers check
        html = ui_mod.HTML_APP
        for marker in (
            "Scroll Keys",
            "Default (PageDown / PageUp)",
            "Custom Keys",
            "Next / Down Key",
            "Prev / Up Key",
            'data-k="scroll_keys"',
            'data-k="key_down"',
            'data-k="key_up"',
        ):
            self.assertIn(marker, html, f"Missing v22.3 UI marker: {marker}")




class Test41V223FillAutoMarkCaptureFixAndCustomLabels(unittest.TestCase):
    def test_v22_3_fill_before_after_auto_capture_multi_slot_and_custom_labels(self):
        import os, shutil, tempfile
        import rpa_table_core as core
        import rpa_engine_as400 as engine
        import studio_ui as ui_mod

        # 1. DSL roundtrip for custom labels (including explicit empty label and multi-slot fill)
        cfg = core.parse_config("""
mode: none
session: A

[SETUP]
fill: "Rate" = 5.90 | dir=right | slot=1 | mark=before_after | label_before="LAMA" | label_after="BARU"
fill: "Limit" = 999 | mark=after | mark_label="CEK"
fill: "Memo" = OK | mark=after | mark_label=""
fill: "Multi" | mark=before_after | label_before="PRE" | label_after="POST" {
    slot=1 | dir=right | val=100
    slot=2 | dir=right | val=200
}
""", name="FILL_MARK_V223")
        s_rate, s_lim, s_memo, s_multi = cfg["setup"]
        self.assertEqual(s_rate["label_before"], "LAMA")
        self.assertEqual(s_rate["label_after"], "BARU")
        self.assertEqual(s_lim["mark_label"], "CEK")
        self.assertEqual(s_memo["mark_label"], "")
        self.assertEqual(s_multi["mark"], "before_after")
        self.assertEqual(s_multi["label_before"], "PRE")
        self.assertEqual(s_multi["label_after"], "POST")

        dsl_out = core.serialize_config(cfg)
        for tok in (
            "label_before=\"LAMA\"", "label_after=\"BARU\"",
            "mark_label=\"CEK\"", "mark_label=\"\"",
            "label_before=\"PRE\"", "label_after=\"POST\"",
        ):
            self.assertIn(tok, dsl_out, f"Missing v22.3 label token: {tok}")

        # 2. Runtime: fill: single-field AND multi-slot with mark=before_after ACTUALLY auto-capture 2 distinct PNGs!
        td = tempfile.mkdtemp(prefix="rpa_ut_v223_")
        try:
            cap_d = os.path.join(td, "caps")
            cfg["headers"]["log_dir"] = os.path.join(td, "logs")
            cfg["headers"]["capture_log_dir"] = cap_d
            cfg["headers"]["capture_mode"] = "render"
            cfg["headers"]["audit_pack"] = "no"

            lns = [" " * 80 for _ in range(24)]
            lns[4] = "  Rate  : 4.50".ljust(80)
            lns[6] = "  Limit : 500".ljust(80)
            lns[8] = "  Multi : 010    020".ljust(80)
            flds = [
                {"row": 5, "col": 11, "len": 8, "protected": False},
                {"row": 7, "col": 11, "len": 8, "protected": False},
                {"row": 9, "col": 11, "len": 5, "protected": False},
                {"row": 9, "col": 18, "len": 5, "protected": False},
            ]

            eng = engine.RPAEngine(cfg)
            eng.bridge.session_name = "A"
            eng.bridge.get_screen = lambda: lns
            eng.bridge.get_screen_with_fields = lambda: (lns, flds)
            eng.bridge.fill_smart = lambda *a, **kw: (True, "OK")
            eng.bridge.fill = lambda *a, **kw: True

            # Verify _resolve_fill_label_rect no longer raises TypeError on line=
            rect = eng._resolve_fill_label_rect("Rate", dir_mode="right", slot=1, line_off=1)
            self.assertEqual(rect, {"row": 5, "col": 11, "len": 8})

            # Execute single-field fill with mark=before_after + custom labels LAMA / BARU
            eng._exec_fill(s_rate)
            self.assertTrue(eng.vars["FILL_OK"])
            bef_p = eng.vars["LAST_BEFORE_IMG"]
            aft_p = eng.vars["LAST_AFTER_IMG"]
            self.assertTrue(os.path.isfile(bef_p), f"Before snap missing: {bef_p}")
            self.assertTrue(os.path.isfile(aft_p), f"After snap missing: {aft_p}")
            self.assertNotEqual(bef_p, aft_p)
            self.assertIn("_lama_", os.path.basename(bef_p))
            self.assertIn("_baru_", os.path.basename(aft_p))

            # Execute multi-slot fill with mark=before_after + custom labels PRE / POST
            eng._exec_fill(s_multi)
            self.assertTrue(eng.vars["FILL_OK"])
            self.assertIn("_pre_", os.path.basename(eng.vars["LAST_BEFORE_IMG"]))
            self.assertIn("_post_", os.path.basename(eng.vars["LAST_AFTER_IMG"]))
            self.assertTrue(os.path.isfile(eng.vars["LAST_BEFORE_IMG"]))
            self.assertTrue(os.path.isfile(eng.vars["LAST_AFTER_IMG"]))

            # Execute mark=after with custom label CEK and empty label ""
            eng._active_marks.clear()
            eng._exec_fill(s_lim)
            eng._exec_fill(s_memo)
            self.assertEqual([m["label"] for m in eng._active_marks], ["CEK"])  # Memo not on screen -> no bogus mark
        finally:
            shutil.rmtree(td, ignore_errors=True)

        # 3. UI v22.3 markers
        html = ui_mod.HTML_APP
        for marker in (
            "Mark Label",
            "Label Before",
            "Label After",
            'data-k="mark_label"',
            'data-k="label_before"',
            'data-k="label_after"',
        ):
            self.assertIn(marker, html, f"Missing v22.3 UI marker: {marker}")




class Test42V224ScrollTopMarkerAndAfterScrollSub(unittest.TestCase):
    def test_v22_4_top_text_boundary_and_after_scroll_sub_break_continue(self):
        import os, shutil, tempfile
        import rpa_table_core as core
        import rpa_engine_as400 as engine
        import studio_ui as ui_mod

        # 1. DSL roundtrip for top boundary text + scroll_sub hook
        dsl = """
mode: none
session: A

[SUB: HANDLE_SCROLL]
if: exists("INPUT USER SPV") {
    press: ENTER
}
if: exists("FATAL ERR") {
    press: F3
    break
}
[END_SUB]

[SETUP]
fill_row: "ACC999" = 2 | dir=left | rows=6-10 | scroll=auto | key_down=F8 | key_up=F7 | end="Akhir" | top="Page 1" | scroll_sub="HANDLE_SCROLL"
"""
        cfg = core.parse_config(dsl, name="V224_SCROLL_SUB")
        s0 = cfg["setup"][0]
        self.assertEqual(s0["end"], "Akhir")
        self.assertEqual(s0["top"], "Page 1")
        self.assertEqual(s0["scroll_sub"], "HANDLE_SCROLL")
        self.assertEqual(s0["after_scroll"], "sub")

        ser = core.serialize_config(cfg)
        for tok in ('end="Akhir"', 'top="Page 1"', 'scroll_sub="HANDLE_SCROLL"'):
            self.assertIn(tok, ser, f"Missing v22.4 DSL token: {tok}")
        cfg2 = core.parse_config(ser, name="V224_SCROLL_SUB")
        self.assertEqual(cfg2["setup"][0]["top"], "Page 1")
        self.assertEqual(cfg2["setup"][0]["scroll_sub"], "HANDLE_SCROLL")

        # 2. Runtime Test A: Popup trap ("INPUT USER SPV") handled mid-scroll by [SUB], then finds target on Page 2!
        td = tempfile.mkdtemp(prefix="rpa_ut_v224_")
        try:
            cfg["headers"]["log_dir"] = os.path.join(td, "logs")
            cfg["headers"]["audit_pack"] = "no"

            def _mk_screen(body_row6, footer_row22=""):
                lns = [" " * 80 for _ in range(24)]
                lns[1] = "  SUBFILE MENU".ljust(80)
                lns[6] = body_row6.ljust(80)
                lns[21] = footer_row22.ljust(80)
                flds = [{"row": 7, "col": 3, "len": 2, "protected": False}]
                return lns, flds

            state = {"screen": "P1", "pressed": [], "filled": []}
            screens = {
                "P1": _mk_screen("  __  ACC111  USD", "Page 1"),
                "SPV": _mk_screen("  INPUT USER SPV OVERRIDE", "Popup"),
                "P2": _mk_screen("  __  ACC999  USD", "Akhir"),
                "ERR": _mk_screen("  FATAL ERR MENU LOCKED", "Error"),
                "MAIN": _mk_screen("  MAIN MENU ===>", ""),
            }

            eng = engine.RPAEngine(cfg)
            eng.bridge.session_name = "A"
            eng.bridge.get_screen = lambda: screens[state["screen"]][0]
            eng.bridge.get_screen_with_fields = lambda: screens[state["screen"]]
            eng.bridge.set_cursor = lambda r, c: None

            def _press_a(k):
                state["pressed"].append(k)
                if k == "F8" and state["screen"] == "P1":
                    state["screen"] = "SPV"
                elif k == "ENTER" and state["screen"] == "SPV":
                    state["screen"] = "P2"
                elif k == "F3":
                    state["screen"] = "MAIN"
                return {"code": 0}, ""

            eng.bridge.press = _press_a
            eng.bridge.fill_at = lambda r, c, v, **kw: state["filled"].append((state["screen"], r, c, v))

            eng._exec_fill_row(s0)
            self.assertTrue(eng.vars["FILL_OK"])
            self.assertEqual(eng.vars["SCROLL_KEY"], "F8")
            self.assertEqual(state["pressed"], ["F8", "ENTER"])
            self.assertEqual(state["filled"], [("P2", 7, 3, "2")])

            # 3. Runtime Test B: Error trap -> [SUB] resets to Main Menu (F3) + break -> IMMEDIATELY aborts scroll, NEVER scrolls again!
            state["screen"] = "P1"
            state["pressed"].clear()
            state["filled"].clear()

            def _press_b(k):
                state["pressed"].append(k)
                if k == "F8" and state["screen"] == "P1":
                    state["screen"] = "ERR"
                elif k == "F3":
                    state["screen"] = "MAIN"
                return {"code": 0}, ""

            eng.bridge.press = _press_b
            eng._exec_fill_row(s0)
            self.assertFalse(eng.vars["FILL_OK"])
            self.assertEqual(eng.vars["FILL_REASON"], "SCROLL_ABORTED_BY_SUB")
            self.assertEqual(state["screen"], "MAIN")
            # Must press F8 (triggers ERR) -> F3 (reset menu in SUB) -> STOP! Zero extra F8/F7!
            self.assertEqual(state["pressed"], ["F8", "F3"])

            # 4. Runtime Test C: Top Text boundary ("Page 1") stops Up scroll immediately without pressing F7 past Page 1!
            state["screen"] = "P2"
            state["pressed"].clear()
            s_up = core.parse_config(
                'mode: none\nsession: A\n[SETUP]\nfill_row: "NOT_THERE" = 2 | dir=left | rows=6-10 | scroll=up | key_up=F7 | top="Page 1"\n',
                name="V224_TOP",
            )["setup"][0]

            def _press_c(k):
                state["pressed"].append(k)
                if k == "F7" and state["screen"] == "P2":
                    state["screen"] = "P1"
                return {"code": 0}, ""

            eng.bridge.press = _press_c
            eng._exec_fill_row(s_up)
            self.assertFalse(eng.vars["FILL_OK"])
            self.assertEqual(state["screen"], "P1")
            # Only 1 F7 (P2 -> P1); stops upon seeing "Page 1", never presses F7 again!
            self.assertEqual(state["pressed"], ["F7"])

            # 5. Runtime Test D: [SUB] executing `continue` aborts scroll AND skips remaining steps in [LOOP] to next row!
            dsl_cont = """
mode: none
session: A

[SUB: ERR_SKIP_ROW]
if: exists("FATAL ERR") {
    press: F3
    continue
}
[END_SUB]

[SETUP]
fill_row: "ACC999" = 2 | dir=left | rows=6-10 | scroll=down | key_down=F8 | scroll_sub="ERR_SKIP_ROW"
var: [AFTER_REACHED] = YES
"""
            cfg_c = core.parse_config(dsl_cont, name="V224_CONT")
            cfg_c["headers"]["log_dir"] = os.path.join(td, "logs")
            cfg_c["headers"]["audit_pack"] = "no"
            eng_c = engine.RPAEngine(cfg_c)
            eng_c.bridge.session_name = "A"
            state["screen"] = "P1"
            state["pressed"].clear()
            eng_c.bridge.get_screen = lambda: screens[state["screen"]][0]
            eng_c.bridge.get_screen_with_fields = lambda: screens[state["screen"]]
            eng_c.bridge.set_cursor = lambda r, c: None
            eng_c.bridge.press = _press_b
            with self.assertRaises(engine.ContinueSignal):
                eng_c.execute_steps(cfg_c["setup"], "loop")
            self.assertNotIn("AFTER_REACHED", eng_c.vars)
            self.assertEqual(state["pressed"], ["F8", "F3"])
        finally:
            shutil.rmtree(td, ignore_errors=True)

        # 6. UI v22.4 dynamic markers
        html = ui_mod.HTML_APP
        for marker in (
            "v22.6",
            "Bottom Text (opt)",
            "Top Text (opt)",
            "After Scroll",
            "Run [SUB]",
            "Subroutine ([SUB])",
            'mk("Top Text (opt)", "top"',
            'data-k="after_scroll"',
            'data-k="scroll_sub"',
        ):
            self.assertIn(marker, html, f"Missing v22.4 UI marker: {marker}")


    def test_v22_4_auto_scroll_reverses_from_bottom_to_pageup_even_when_cursor_resets_or_partial_page(self):
        import rpa_engine_as400 as engine

        def _mk_screen(body_row8, footer_row22=""):
            lns = [" " * 80 for _ in range(24)]
            lns[1] = "  INQUIRY SUBFILE".ljust(80)
            lns[3] = "  Filter: ________".ljust(80)
            lns[7] = body_row8.ljust(80)
            lns[21] = footer_row22.ljust(80)
            # Row 4 is a header filter field, Row 8..10 are subfile fields
            flds = [
                {"row": 4, "col": 11, "len": 8, "protected": False},
                {"row": 8, "col": 3, "len": 2, "protected": False},
                {"row": 9, "col": 3, "len": 2, "protected": False},
            ]
            return lns, flds

        pages = {
            1: _mk_screen("  __  ACC001  IDR", "More..."),
            2: _mk_screen("  __  ACC002  IDR", "More..."),
            3: _mk_screen("  __  ACC003  IDR", "Bottom"),
        }

        # Case A: Start on Page 2 -> PAGEDOWN to Page 3 (Bottom) -> AS/400 resets cursor to header row 2!
        # Phase 2 MUST re-seat cursor into subfile (>= row 8) BEFORE PAGEUP, otherwise PAGEUP is rejected!
        st = {"page": 2, "cursor": (2, 1), "pressed": []}
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.get_screen_with_fields = lambda: pages[st["page"]]
        br.set_cursor = lambda r, c: st.__setitem__("cursor", (r, c))

        def _press_strict(k):
            st["pressed"].append((k, st["cursor"]))
            # Reject PAGEDOWN/PAGEUP if cursor is NOT inside subfile rows 6..18!
            if k in ("PAGEDOWN", "PAGEUP") and not (6 <= st["cursor"][0] <= 18):
                return {"code": 5}, "Cursor not in subfile"
            if k == "PAGEDOWN":
                if st["page"] < 3:
                    st["page"] += 1
                # Simulate AS/400 snapping cursor back to header Row 2 after PAGEDOWN!
                st["cursor"] = (2, 1)
            elif k == "PAGEUP":
                if st["page"] > 1:
                    st["page"] -= 1
                st["cursor"] = (2, 1)
            return {"code": 0}, ""

        br.press = _press_strict
        ok, info, reason = br.resolve_fill_row_with_scroll(
            "ACC001", dir_mode="left", rows_spec="", scroll_mode="auto", end_text="Bottom",
        )
        self.assertTrue(ok, f"Should reverse from Bottom with PAGEUP and find ACC001: {reason}, pressed={st['pressed']}")
        self.assertEqual(st["page"], 1)
        self.assertEqual([p[0] for p in st["pressed"]], ["PAGEDOWN", "PAGEUP", "PAGEUP"])
        # Verify cursor was placed inside subfile (row 8, NOT header filter row 4!) before EVERY PAGEDOWN/PAGEUP
        for k, cur in st["pressed"]:
            self.assertGreaterEqual(cur[0], 8, f"Cursor for {k} landed on header {cur}")

        # Case B: Partial last page jump (PAGEDOWN P2->P3 Bottom, then 1st PAGEUP jumps straight to P1!)
        st["page"] = 2
        st["cursor"] = (2, 1)
        st["pressed"].clear()

        def _press_partial(k):
            st["pressed"].append(k)
            if k == "PAGEDOWN" and st["page"] == 2:
                st["page"] = 3
            elif k == "PAGEUP" and st["page"] == 3:
                st["page"] = 1  # Jumps straight to Page 1 in 1 step!
            return {"code": 0}, ""

        br.press = _press_partial
        ok2, info2, reason2 = br.resolve_fill_row_with_scroll(
            "ACC001", dir_mode="left", rows_spec="6-18", scroll_mode="auto", end_text="Bottom",
        )
        self.assertTrue(ok2, f"Should scan Page 1 on 1st PAGEUP (no up_steps <= down_steps skip): {reason2}")
        self.assertEqual(st["pressed"], ["PAGEDOWN", "PAGEUP"])

        # Case C: Already starting on Page 3 (Bottom) -> immediately rolls UP with PAGEUP to Page 1!
        st["page"] = 3
        st["cursor"] = (2, 1)
        st["pressed"].clear()
        br.press = _press_strict
        ok3, info3, reason3 = br.resolve_fill_row_with_scroll(
            "ACC001", dir_mode="left", rows_spec="6-18", scroll_mode="auto", end_text="Bottom",
        )
        self.assertTrue(ok3, f"Starting at Bottom should immediately roll UP: {reason3}")
        self.assertEqual([p[0] for p in st["pressed"]], ["PAGEUP", "PAGEUP"])


    def test_v22_4_top_text_word_boundary_and_no_premature_stop_on_bottom(self):
        import rpa_engine_as400 as engine

        def _mk(body, foot):
            lns = [" " * 80 for _ in range(24)]
            lns[1] = "  F12=Stop   Topup Menu".ljust(80)
            lns[7] = body.ljust(80)
            lns[21] = foot.ljust(80)
            flds = [{"row": 8, "col": 3, "len": 2, "protected": False}]
            return lns, flds

        # Case 1: Top Text = "Page 1" on a screen where Bottom is "Page 12" (must NOT match "Page 1" inside "Page 12"!)
        pages = {
            1: _mk("  __  ACC001  IDR", "Page 1"),
            2: _mk("  __  ACC011  IDR", "Page 11"),
            3: _mk("  __  ACC012  IDR", "Page 12  Bottom"),
        }
        st = {"p": 2, "keys": []}
        br = engine.PcommBridge.__new__(engine.PcommBridge)
        br.get_screen_with_fields = lambda: pages[st["p"]]
        br.set_cursor = lambda r, c: None

        def _press(k):
            st["keys"].append(k)
            if k == "PAGEDOWN" and st["p"] < 3:
                st["p"] += 1
            elif k == "PAGEUP" and st["p"] > 1:
                st["p"] -= 1
            return {"code": 0}, ""

        br.press = _press
        ok, info, reason = br.resolve_fill_row_with_scroll(
            "ACC001", dir_mode="left", rows_spec="6-18", scroll_mode="auto",
            end_text="Bottom", top_text="Page 1",
        )
        self.assertTrue(ok, f"Must not confuse Page 1 with Page 12: {reason}, keys={st['keys']}")
        self.assertEqual(st["p"], 1)
        self.assertEqual(st["keys"], ["PAGEDOWN", "PAGEUP", "PAGEUP"])

        # Case 2: Top Text = "Top" on a screen whose header has "Stop" and "Topup" (must NOT false-match!)
        st["p"] = 2
        st["keys"].clear()
        ok2, info2, reason2 = br.resolve_fill_row_with_scroll(
            "ACC001", dir_mode="left", rows_spec="6-18", scroll_mode="auto",
            end_text="Bottom", top_text="Top",
        )
        self.assertTrue(ok2, f"Must not confuse Top with Stop/Topup: {reason2}, keys={st['keys']}")
        self.assertEqual(st["p"], 1)
        self.assertEqual(st["keys"], ["PAGEDOWN", "PAGEUP", "PAGEUP"])

        # Case 3: When target doesn't exist, "Page 1" DOES stop Phase 2 cleanly at Page 1 (no extra PAGEUP past Page 1)
        st["p"] = 2
        st["keys"].clear()
        ok3, _, _ = br.resolve_fill_row_with_scroll(
            "NOT_EXIST", dir_mode="left", rows_spec="6-18", scroll_mode="auto",
            end_text="Bottom", top_text="Page 1",
        )
        self.assertFalse(ok3)
        self.assertEqual(st["p"], 1)
        self.assertEqual(st["keys"], ["PAGEDOWN", "PAGEUP", "PAGEUP"])


class Test43V225BugFixesAuditHardening(unittest.TestCase):
    """v22.5 Final: Verifikasi 20 perbaikan bug hasil audit mendalam (Excel, DSL, Engine 5250, OWA Mail, Studio & UI)."""

    def test_v22_5_excel_blank_rows_formulas_com_types_and_double_flush(self):
        import openpyxl
        from unittest.mock import patch
        import rpa_table_core as core
        import rpa_engine_as400 as engine
        import rpa_studio as studio

        td = tempfile.mkdtemp(prefix="rpa_ut_v225_xl_")
        try:
            xlsx_p = os.path.join(td, "sample.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Data"
            ws.append(["CIF", "AMOUNT", "STATUS"])
            ws.append(["000123", 100, ""])
            ws.append([None, None, None])  # Blank gap row!
            ws.append(["000456", "=B2*2", ""])
            wb.save(xlsx_p)
            wb.close()

            # Inject cached formula value in openpyxl read_only/data_only mock so we verify data_only=True path
            # 1. DataStore.load() skips blank row (does NOT break early) & reads rows after blank gap
            cfg = core.parse_config(f"mode: excel\nsource_path: {xlsx_p}\noutput_path: {xlsx_p}\nauto_backup_excel: no\nsession: A\n[SETUP]\nlog: ok\n")
            logger = engine.EngineLogger(os.path.join(td, "logs"))
            ds = engine.DataStore(cfg["headers"], logger)
            ds.load()
            self.assertEqual(len(ds.rows), 2, f"Blank row must not truncate Excel rows: {ds.rows}")
            self.assertEqual(ds.rows[0][1]["CIF"], "000123")
            self.assertEqual(ds.rows[1][1]["CIF"], "000456")

            # 2. Cached formula resolution via data_only=True while keeping wb writable (data_only=False)
            wb_cached = openpyxl.Workbook()
            ws_c = wb_cached.active
            ws_c.title = "Data"
            ws_c.append(["CIF", "AMOUNT", "STATUS"])
            ws_c.append(["000123", 100, ""])
            ws_c.append([None, None, None])
            ws_c.append(["000456", 200, ""])
            orig_open = engine.open_workbook_resilient

            def _fake_open(path, read_only=False, data_only=False):
                if data_only:
                    return wb_cached, "openpyxl"
                return orig_open(path, read_only=read_only, data_only=data_only)

            with patch.object(engine, "open_workbook_resilient", side_effect=_fake_open):
                ds2 = engine.DataStore(cfg["headers"], logger)
                ds2.load()
            self.assertEqual(ds2.rows[1][1]["AMOUNT"], "200")
            # Formula preserved in writable workbook!
            self.assertEqual(ds2.ws.cell(row=4, column=2).value, "=B2*2")

            # 3. Studio metadata & spec validator also continue past blank rows
            meta = studio.read_excel_metadata(xlsx_p)
            self.assertEqual(meta["status"], "OK")
            self.assertEqual(meta["rows_by_sheet"]["Data"], 2)

            cfg_spec = core.parse_config('mode: excel\n[LOOP]\nfill: "CIF" = [CIF] | spec=NUM(4)\n')
            spec_issues = studio._validate_excel_field_specs(xlsx_p, "Data", cfg_spec)
            self.assertTrue(any("#4" in x for x in spec_issues), f"Row 4 after blank row must be validated: {spec_issues}")

            # 4. Double-flush idempotency: subfile rows NOT duplicated when flushed twice (e.g. email auto-flush + finally)
            ds2.append_subfile_rows("SF_OUT", [{"ACC": "111"}, {"ACC": "222"}])
            ds2.flush()
            ds2.flush()
            wb_chk = openpyxl.load_workbook(xlsx_p)
            sf_rows = list(wb_chk["SF_OUT"].iter_rows(values_only=True))
            wb_chk.close()
            self.assertEqual(len(sf_rows), 3, f"Header + 2 rows expected, got duplicate on 2nd flush: {sf_rows}")

            # 5. COM scripts: Read uses .Value (DateTime preserved) and Write sets NumberFormat="@" for text
            self.assertIn("$rng.Value", core._PS_EXCEL_READ_SCRIPT)
            self.assertNotIn("$rng.Value2", core._PS_EXCEL_READ_SCRIPT)
            self.assertIn('$cObj.NumberFormat = "@"', core._PS_EXCEL_WRITE_SCRIPT)

            # 6. read_excel_preview_rows falls back to Excel COM when openpyxl fails
            with patch.object(core, "open_workbook_resilient", side_effect=RuntimeError("sensitivity_label")):
                with patch.object(core, "excel_com_read_workbook", return_value={
                    "status": "OK",
                    "sheets": ["Protected"],
                    "data": {"Protected": [["CIF", "NAMA"], ["001", "ANDI"], ["002", "BUDI"]]},
                }):
                    prev = core.read_excel_preview_rows(xlsx_p, max_rows=5)
            self.assertEqual(prev["status"], "OK", prev)
            self.assertEqual(prev["engine"], "excel_com")
            self.assertEqual(prev["sheet"], "Protected")
            self.assertEqual(prev["columns"], ["CIF", "NAMA"])
            self.assertEqual(len(prev["rows"]), 2)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_5_dsl_sql_concat_backslash_empty_end_multiline_expr_and_builtins(self):
        import rpa_table_core as core

        # 1. BUILTIN_VARS_SET includes SCROLL_KEY & DUMP_*
        for v in ("SCROLL_KEY", "DUMP_PAGES", "DUMP_LINES", "DUMP_MATCH_COUNT"):
            self.assertIn(v, core.BUILTIN_VARS_SET)

        # 2. SQL || concatenation preserved (not broken by pipe option splitter) + no backslash doubling on round-trip
        dsl = (
            'mode: none\nsession: A\n[SETUP]\n'
            'fill: "SQL" = SELECT A || B FROM LIB/FILE | erase=yes\n'
            'send_email: to="ops@bank.local" | subject="Audit" | body="Path C:\\\\data\\\\x \\"OK\\""\n'
            'fill_row: "ACC001" = 2 | dir=left | scroll=auto | end=""\n'
            '@disabled fill: "OFF_FIELD" = [ONLY_IN_DISABLED]\n'
        )
        cfg1 = core.parse_config(dsl)
        s_sql, s_mail, s_fr, s_off = cfg1["setup"]
        self.assertEqual(s_sql["value"], "SELECT A || B FROM LIB/FILE")
        self.assertEqual(s_mail["body"], 'Path C:\\data\\x "OK"')
        self.assertEqual(s_fr["end"], "")

        ser1 = core.serialize_config(cfg1)
        cfg2 = core.parse_config(ser1)
        self.assertEqual(cfg2["setup"][0]["value"], s_sql["value"])
        self.assertEqual(cfg2["setup"][1]["body"], s_mail["body"], "Backslashes/quotes must not double on roundtrip")
        self.assertEqual(cfg2["setup"][2]["end"], "", "Explicit empty end=\"\" must survive serialize/parse roundtrip")

        # 3. extract_ast_variables skips disabled steps
        used_vars = core.extract_ast_variables(cfg1)
        self.assertNotIn("ONLY_IN_DISABLED", used_vars)

        # 4. eval_expr safely handles multiline variables containing \n inside quoted literals
        res = core.eval_expr('"[TXT]" != ""', {"TXT": "Baris 1\nBaris 2\r\nBaris 3"}, {})
        self.assertTrue(res)

    def test_v22_5_owa_mail_profile_boundary_and_timeout_failures(self):
        from unittest.mock import patch
        import rpa_mail_owa as owa

        # 1. Profile boundary regex prevents prefix collision (edge_MAIL vs edge_MAIL_OPS)
        self.assertIn("[regex]::Escape($needle)", owa._PS_INSPECT_EDGE_DIR)
        self.assertNotIn(".Contains($needle)", owa._PS_INSPECT_EDGE_DIR)

        # 2. _attach_files_via_cdp returns False on timeout instead of silent True!
        td = tempfile.mkdtemp(prefix="rpa_ut_v225_owa_")
        try:
            dummy_f = os.path.join(td, "laporan.txt")
            with open(dummy_f, "w", encoding="utf-8") as f:
                f.write("data")

            class _FakeCDP:
                def send(self, method, params=None, timeout=10.0):
                    if method == "DOM.getDocument":
                        return {"root": {"nodeId": 1}}
                    if method == "DOM.querySelectorAll":
                        return {"nodeIds": [42]}
                    if method == "DOM.getAttributes":
                        return {"attributes": ["type", "file", "accept", "*/*"]}
                    if method == "DOM.setFileInputFiles":
                        return {}
                    return {}

                def eval_js(self, expr, timeout=10.0):
                    # Always report 0 matched / busy so upload never finishes
                    return {"matched": 0, "busy": True}

            t_clock = [1000.0]

            def _fast_time():
                t_clock[0] += 5.0
                return t_clock[0]

            with patch.object(owa.time, "sleep", side_effect=lambda _s: None):
                with patch.object(owa.time, "time", side_effect=_fast_time):
                    ok_att, msg_att = owa._attach_files_via_cdp(_FakeCDP(), [dummy_f])
            self.assertFalse(ok_att)
            self.assertEqual(msg_att, "ATTACH_UPLOAD_TIMEOUT")

            # 3. send_email_owa returns False when compose modal never closes after Send
            with open(owa.__file__, "r", encoding="utf-8") as of:
                self.assertIn("SEND_VERIFY_TIMEOUT_COMPOSE_STILL_OPEN", of.read())
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_5_engine_5250_paths_pcomm_bracket_fill_at_subfile_automark_and_status(self):
        from unittest.mock import patch
        import rpa_table_core as core
        import rpa_engine_as400 as engine

        # 1. Windows deep drive & UNC paths are NOT mangled into newlines, while SQL/email \n still works
        self.assertEqual(engine.expand_text_newlines(r"C:\data\new_file.txt"), r"C:\data\new_file.txt")
        self.assertEqual(engine.expand_text_newlines(r"\\srv\share\new\notes.txt"), r"\\srv\share\new\notes.txt")
        self.assertEqual(
            engine.expand_text_newlines(r"Halo,\nFile: C:\data\new_file.txt\nSelesai"),
            "Halo,\nFile: C:\\data\\new_file.txt\nSelesai",
        )
        # PowerShell worker guards: Send-PcommLiteralSegment (for '['), fill_at strict '<' boundary
        self.assertIn("function Send-PcommLiteralSegment", engine.PS_PCOMM_WORKER)
        self.assertIn('$seg.Contains("[")', engine.PS_PCOMM_WORKER)
        self.assertIn("$cp.col -lt ($sc + $flen)", engine.PS_PCOMM_WORKER)

        td = tempfile.mkdtemp(prefix="rpa_ut_v225_eng_")
        try:
            # 2. Output-Only mode=none flushes Excel before send_email AND [SUMMARY_FILE] exists inside [END]!
            out_xlsx = os.path.join(td, "out_only.xlsx")
            cfg_txt = f"""
mode: none
audit_pack: no
output_path: {out_xlsx}
session: A
log_dir: {os.path.join(td, 'logs')}
capture_log_dir: {os.path.join(td, 'caps')}
audit_pack: no

[SETUP]
save: HASIL = "OK_ONLY"

[END]
send_email: to="ops@bank.local" | subject="Done" | body="[SUMMARY_TEXT]" | attach="[SUMMARY_FILE];@EXCEL" | zip=no
"""
            cfg = core.parse_config(cfg_txt, name="OUT_ONLY_V225")
            captured_mail = []

            def _fake_mail(**kw):
                captured_mail.append(kw)
                return True, "OK"

            eng = engine.RPAEngine(cfg)
            eng.bridge.start = lambda: None
            eng.bridge.close = lambda: None
            eng.bridge.connected = True
            eng.bridge.session_name = "A"
            with patch.object(engine, "send_email_owa", side_effect=_fake_mail):
                rc = eng.run()
            self.assertEqual(rc, 0)
            self.assertEqual(len(captured_mail), 1)
            att_files = captured_mail[0]["attachments"]
            self.assertTrue(any(p.endswith(".txt") and "summary_" in os.path.basename(p) for p in att_files), att_files)
            self.assertTrue(any(os.path.abspath(p) == os.path.abspath(out_xlsx) for p in att_files), att_files)
            self.assertTrue(os.path.isfile(out_xlsx))

            # 3. read_subfile: single-row, single-col, static-screen guard (stops instead of 50x dup!), and out_file CSV
            sf_csv = os.path.join(td, "subfile.csv")
            static_scr = [" " * 80 for _ in range(24)]
            static_scr[7] = "  ACC001  A".ljust(80)
            press_cnt = [0]
            eng.bridge.get_screen = lambda: static_scr
            eng.bridge.press = lambda k: (press_cnt.__setitem__(0, press_cnt[0] + 1) or ({"ready": True, "code": 0}, ""))
            eng._exec_read_subfile({
                "type": "read_subfile", "rows": "8", "cols": "ACC=3-8 | FLAG=11",
                "end_text": "NEVER_APPEARS", "max_pages": "10", "out_sheet": "SF", "out_file": sf_csv,
            })
            self.assertEqual(eng.vars["SUBFILE_COUNT"], 1, "Static-screen guard must prevent 10x duplicate rows")
            self.assertEqual(press_cnt[0], 1)
            self.assertTrue(os.path.isfile(sf_csv))

            # 4. Auto-Mark before_after skips empty multi-slot & missing single-slot label (no bogus snaps)
            snaps_taken = []
            eng._capture_screen = lambda *a, **kw: snaps_taken.append((a, kw))
            eng.bridge.get_screen_with_fields = lambda: ([" " * 80 for _ in range(24)], [])
            eng.bridge.fill_smart = lambda *a, **kw: (False, "LABEL_NOT_FOUND")
            eng.bridge.fill = lambda *a, **kw: False
            eng._exec_fill({
                "type": "fill", "label": "Multi", "mark": "before_after",
                "slots": [{"slot": "1", "dir": "right", "value": "", "disabled": False}],
            })
            self.assertEqual(eng.vars["FILL_REASON"], "NO_ACTIVE_SLOTS")
            self.assertEqual(len(snaps_taken), 0)

            eng._exec_fill({"type": "fill", "label": "TIDAK_ADA", "value": "123", "mark": "before_after"})
            self.assertFalse(eng.vars["FILL_OK"])
            self.assertEqual(len(snaps_taken), 0)

            # 5. Descriptive STATUS error values ("GAGAL - Saldo Kurang", "ERROR_TIMEOUT") set HAS_ERROR=True
            for err_txt in ("GAGAL - Saldo Kurang", "FAIL: Timeout", "ERROR_99", "ERR01"):
                eng.vars["HAS_ERROR"] = False
                eng.execute_steps([{"type": "save", "col": "STATUS", "value": err_txt}], "loop")
                self.assertTrue(eng.vars["HAS_ERROR"], f"Expected HAS_ERROR=True for STATUS='{err_txt}'")
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_5_studio_zip_security_preflight_scroll_sub_log_counts_and_parallel_guard(self):
        import rpa_table_core as core
        import rpa_studio as studio

        td = tempfile.mkdtemp(prefix="rpa_ut_v225_st_")
        try:
            # 1. import_module_package skips directory entries & blocks traversal / absolute / .enc paths
            zpath = os.path.join(td, "pkg.zip")
            with zipfile.ZipFile(zpath, "w") as zf:
                zf.writestr("configs/", "")
                zf.writestr("configs/demo_v225.txt", "mode: none\nsession: A\n[SETUP]\nlog: hi\n")
                zf.writestr("../evil.txt", "pwn")
                zf.writestr("C:/Windows/evil2.txt", "pwn2")
                zf.writestr("auth.enc", "secret")

            orig_base = studio.BASE_DIR
            try:
                studio.BASE_DIR = os.path.join(td, "workspace")
                os.makedirs(studio.BASE_DIR, exist_ok=True)
                res = studio.import_module_package(zpath)
                self.assertEqual(res["status"], "OK")
                self.assertTrue(os.path.isfile(os.path.join(studio.BASE_DIR, "configs", "demo_v225.txt")))
                self.assertFalse(os.path.exists(os.path.join(td, "evil.txt")))
                self.assertFalse(os.path.exists(os.path.join(studio.BASE_DIR, "auth.enc")))
            finally:
                studio.BASE_DIR = orig_base

            # 2. Preflight validates fill_row scroll_sub existence
            cfg_bad_sub = core.parse_config(
                'mode: none\nsession: A\n[SETUP]\n'
                'fill_row: "ACC" = 2 | scroll=auto | after_scroll=sub | scroll_sub="TIDAK_ADA"\n'
            )
            errs = []
            studio._validate_steps_safety(cfg_bad_sub["setup"], "[SETUP]", set(cfg_bad_sub["subs"].keys()), errs)
            self.assertTrue(any("TIDAK_ADA" in e for e in errs), errs)

            # 3. JobInstance._ingest_log_line: repeated stdout lines NOT dropped & SNAP does NOT inflate success_count
            ji = studio.JobInstance("j_v225", "TEST", "A", "excel")
            ji._ingest_log_line("[10:00:01] [INFO] [PROGRESS 1/2] Memproses baris ke-1...", source="stdout")
            ji._ingest_log_line("[10:00:02] [SCRIPT] OK", source="stdout")
            ji._ingest_log_line("[10:00:02] [SCRIPT] OK", source="stdout")  # Identical stdout line must NOT be dropped
            ji._ingest_log_line("[10:00:02] [SCRIPT] OK", source="tail")    # Duplicate echo from tail IS deduplicated
            ji._ingest_log_line("[10:00:03] [SNAP] (Row 1) Bukti before disimpan -> a.png", source="stdout")
            ji._ingest_log_line("[10:00:04] [SNAP] (Row 1) Bukti after disimpan -> b.png", source="stdout")
            self.assertEqual(ji.logs.count("[10:00:02] [SCRIPT] OK"), 2)
            self.assertEqual(ji.success_count, 0, "Before/After snaps must not inflate success_count to 2 on row 1")
            ji._ingest_log_line("[10:00:05] [INFO] [PROGRESS 2/2] Memproses baris ke-2...", source="stdout")
            self.assertEqual(ji.success_count, 1)

            # 4. Studio parallel conflict check markers present in /api/runner/start
            with open(studio.__file__, "r", encoding="utf-8") as sf:
                studio_src = sf.read()
            self.assertIn("Konflik Sesi Paralel", studio_src)
            self.assertIn("Konflik File Output Paralel", studio_src)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_5_ui_subfile_mapper_runner_and_multijob_fixes(self):
        import studio_ui as ui_mod

        html = ui_mod.HTML_APP
        # 1. Subfile Mapper defaults sf-end-text to "Bottom" (never "More...")
        self.assertIn('document.getElementById("sf-end-text").value = "Bottom";', html)
        # 2. Batch Queue & Multi-Job checkProductionGate checks ALL unique sessions
        self.assertIn("uniqQueueSessions", html)
        self.assertIn("uniqMultiSessions", html)
        # 3. Multi-Job Runner preserves separate output_path when source_path unchanged & preserves Output-Only mode=none
        self.assertIn("if (nextSrc !== origSrc)", html)
        self.assertIn('if (r.mode_override === "none" && (meta?.mode || "none") !== "none")', html)
        # 4. Runner preserves output_sheet for separate output / Output-Only
        self.assertIn("if (!noneOut) overrides.output_sheet = \"\";", html)
        self.assertIn("if (inp && srcPath) overrides.output_sheet = sh;", html)


class Test44V226ScreenActivityTrace(unittest.TestCase):
    """v22.6 Final: Continuous 5250 Screen Activity Trace (24x80), 2-Layer Password Masking, Diff Parser, Audit Pack & Replay Viewer."""

    def test_v22_6_headers_roundtrip_and_diff_parser(self):
        import rpa_table_core as core

        self.assertIn("LAST_TRACE_FILE", core.BUILTIN_VARS_SET)
        self.assertIn("TRACE_FRAME_COUNT", core.BUILTIN_VARS_SET)
        self.assertEqual(core.DEFAULT_HEADERS.get("screen_trace"), "no")
        self.assertEqual(core.DEFAULT_HEADERS.get("screen_trace_dir"), "logs\\screen_trace")
        self.assertEqual(core.DEFAULT_HEADERS.get("screen_trace_max_frames"), "5000")

        self.assertTrue(core.is_screen_trace_enabled({"screen_trace": "yes"}))
        self.assertTrue(core.is_screen_trace_enabled({"screen_trace": "on"}))
        self.assertFalse(core.is_screen_trace_enabled({"screen_trace": "no"}))
        self.assertFalse(core.is_screen_trace_enabled({}))

        cfg = core.parse_config(
            "mode: none\nsession: A\nscreen_trace: yes\nscreen_trace_dir: logs\\my_trace\nscreen_trace_max_frames: 2500\n[SETUP]\npress: ENTER\n"
        )
        ser = core.serialize_config(cfg)
        cfg2 = core.parse_config(ser)
        self.assertEqual(cfg2["headers"]["screen_trace"], "yes")
        self.assertEqual(cfg2["headers"]["screen_trace_dir"], "logs\\my_trace")
        self.assertEqual(cfg2["headers"]["screen_trace_max_frames"], "2500")

        prev = ["LINE 1", "LINE 2", "LINE 3"]
        curr = ["LINE 1", "LINE 2 CHANGED", "LINE 3"]
        self.assertEqual(core.compute_screen_diff_rows(prev, curr), [2])

        sample_trace = (
            "# Module     : DemoMod\n"
            "# Session    : B\n"
            "# Started    : 2026-12-13 15:00:00\n"
            "# Max Frames : 5000\n"
            "================================================================================\n"
            "#0001 | 15:00:01.100 | Row 1 | [SETUP] setup[0] | fill: \"User\" = \"OPR01\" | AFTER | OK | 12ms | Sesi B\n"
            "--------------------------------------------------------------------------------\n"
            "01|SIGN ON SCREEN                                                                  \n"
            "02|User . . . OPR01                                                                \n"
            "================================================================================\n"
            "#0002 | 15:00:01.110 | Row 1 | [SETUP] setup[1] | press: ENTER | BEFORE | READY | 0ms | Sesi B\n"
            "(Layar identik dengan frame #0001)\n"
            "================================================================================\n"
            "#0003 | 15:00:01.420 | Row 1 | [SETUP] setup[1] | press: ENTER | AFTER | OK | 310ms | Sesi B\n"
            "Δ Baris berubah: 1, 2\n"
            "--------------------------------------------------------------------------------\n"
            "01|MAIN MENU                                                                       \n"
            "02|Selection ===>                                                                  \n"
        )
        parsed = core.parse_screen_trace_frames(sample_trace)
        self.assertEqual(parsed["meta"]["module"], "DemoMod")
        self.assertEqual(parsed["total_frames"], 3)
        self.assertTrue(parsed["frames"][1]["unchanged"])
        self.assertEqual(parsed["frames"][1]["same_as_seq"], 1)
        self.assertEqual(len(parsed["frames"][1]["lines"]), 2, "Unchanged frame must inherit previous screen lines")
        self.assertEqual(parsed["frames"][2]["changed_rows"], [1, 2])

    def test_v22_6_engine_continuous_trace_all_actions_and_password_masking(self):
        import rpa_engine_as400 as eng
        import rpa_table_core as core

        td = tempfile.mkdtemp(prefix="rpa_v226_trace_")
        try:
            trace_dir = os.path.join(td, "trace")
            audit_dir = os.path.join(td, "audit")
            log_dir = os.path.join(td, "logs")
            cfg = core.parse_config(
                f"mode: none\nsession: A\nrun_name: TraceTestMod\n"
                f"log_dir: {log_dir}\n"
                f"screen_trace: yes\n"
                f"screen_trace_dir: {trace_dir}\n"
                f"screen_trace_max_frames: 500\n"
                f"audit_pack: yes\n"
                f"audit_pack_dir: {audit_dir}\n"
                f"[SETUP]\n"
                f'fill: "User" = OPR01\n'
                f'fill: "Password" = [AUTH_PASS]\n'
                f"press: ENTER\n"
                f'read: [MENU_HDR] = 1, 1, 12\n'
            )
            e = eng.RPAEngine(cfg)
            e.vars["AUTH_PASS"] = "RahasiaBank99!"

            screen_state = {"page": 0, "user": "", "pwd": ""}

            def _mk_lines():
                lines = [" " * 80 for _ in range(24)]
                if screen_state["page"] == 0:
                    lines[0] = "SIGN ON AS/400".ljust(80)
                    lines[5] = f"User . . . . : {screen_state['user']}".ljust(80)
                    lines[6] = f"Password . . : {screen_state['pwd']}".ljust(80)
                else:
                    lines[0] = "MAIN MENU CBS BANK".ljust(80)
                    lines[5] = "Welcome OPR01".ljust(80)
                    lines[23] = "Sign-on successful.".ljust(80)
                return lines

            class _TraceMockBridge:
                session_name = "A"
                connected = True
                default_timeout = 5000
                last_fill_rect = None

                def start(self):
                    return True

                def close(self):
                    pass

                def close_session(self):
                    pass

                def get_screen(self):
                    return _mk_lines()

                def get_screen_color_data(self):
                    all_fields = []
                    if screen_state["page"] == 0:
                        all_fields = [
                            {"row": 6, "col": 16, "len": 10, "prot": False, "disp": True},
                            {"row": 7, "col": 16, "len": 20, "prot": False, "disp": False},
                        ]
                    return {"lines": _mk_lines(), "all_fields": all_fields, "eab_bytes": None, "attr_bytes": None, "cursor_pos": (1, 1)}

                def fill(self, label, val, **kw):
                    if "user" in label.lower():
                        screen_state["user"] = val
                    elif "pass" in label.lower():
                        screen_state["pwd"] = val
                    return True, "OK"

                def press(self, key):
                    if key.upper() == "ENTER":
                        screen_state["page"] = 1
                    return {"code": 0, "status": "READY"}, "Sign-on successful."

                def read(self, r, c, length):
                    return _mk_lines()[r - 1][c - 1: c - 1 + length].strip()

            e.bridge = _TraceMockBridge()
            rc = e.run()
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(e.trace_file_path))
            self.assertGreaterEqual(int(e.vars.get("TRACE_FRAME_COUNT", 0)), 5)

            with open(e.trace_file_path, "r", encoding="utf-8") as tf:
                raw_trace = tf.read()

            # 1. Password MUST NOT appear anywhere in plain text (both action header and 24x80 screen)
            self.assertNotIn("RahasiaBank99!", raw_trace)
            self.assertIn('fill: "Password" = "***"', raw_trace)
            self.assertIn('fill: "User" = "OPR01"', raw_trace)

            # 2. Parsed frames contain BEFORE + AFTER for press: ENTER and accurate diff rows
            parsed = core.parse_screen_trace_frames(raw_trace)
            phases = [(f["action"], f["phase"]) for f in parsed["frames"]]
            self.assertIn(("press: ENTER", "BEFORE"), phases)
            self.assertIn(("press: ENTER", "AFTER"), phases)
            after_enter = [f for f in parsed["frames"] if f["action"] == "press: ENTER" and f["phase"] == "AFTER"][0]
            self.assertIn(1, after_enter["changed_rows"])
            self.assertIn(24, after_enter["changed_rows"])
            self.assertIn("MAIN MENU CBS BANK", after_enter["lines"][0])

            # 3. Audit Pack ZIP automatically includes trace/trace_*.txt
            zips = [fn for fn in os.listdir(audit_dir) if fn.endswith(".zip")]
            self.assertEqual(len(zips), 1)
            with zipfile.ZipFile(os.path.join(audit_dir, zips[0]), "r") as zf:
                names = zf.namelist()
            self.assertTrue(any(n.startswith("trace/trace_TraceTestMod_") and n.endswith(".txt") for n in names), names)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_6_trace_safe_max_frames_cap(self):
        import rpa_engine_as400 as eng

        td = tempfile.mkdtemp(prefix="rpa_v226_cap_")
        try:
            tl = eng.ScreenTraceLogger(td, module_name="CapTest", session_name="A", max_frames=3)
            for i in range(6):
                tl.record([f"SCREEN PAGE {i}"] + [""] * 23, action=f"press: F{i+1}", phase="AFTER")
            self.assertEqual(tl.frame_count, 3)
            self.assertTrue(tl.limit_reached)
            with open(tl.trace_file, "r", encoding="utf-8") as f:
                txt = f.read()
            self.assertIn("[TRACE LIMIT REACHED]", txt)
            self.assertNotIn("#0004 |", txt)
        finally:
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_6_studio_trace_api_and_security_traversal_guard(self):
        import rpa_studio as studio
        import rpa_engine_as400 as eng

        td = tempfile.mkdtemp(prefix="rpa_v226_st_")
        orig_base = studio.BASE_DIR
        try:
            studio.BASE_DIR = td
            tdir = os.path.join(td, "logs", "screen_trace")
            tl = eng.ScreenTraceLogger(tdir, module_name="ApiDemo", session_name="C", max_frames=100)
            tl.record(["MENU A"] + [""] * 23, action="press: ENTER", phase="AFTER", row_index=1, section="LOOP")
            tl.record(["MENU B"] + [""] * 23, action="press: F3", phase="AFTER", row_index=1, section="LOOP")

            listed = studio.list_screen_trace_files(custom_dir=tdir)
            self.assertEqual(len(listed), 1)
            self.assertTrue(listed[0]["name"].startswith("trace_ApiDemo_"))

            view = studio.read_screen_trace_file(listed[0]["path"])
            self.assertEqual(view["status"], "OK")
            self.assertEqual(view["total_frames"], 2)
            self.assertEqual(view["frames"][1]["changed_rows"], [1])

            # Security: block traversal outside BASE_DIR and non-.txt files
            bad_trav = studio.read_screen_trace_file(os.path.join("..", "..", "etc", "passwd"))
            self.assertEqual(bad_trav["status"], "ERROR")
            bad_ext = studio.read_screen_trace_file(os.path.join("spv", "auth.enc"))
            self.assertEqual(bad_ext["status"], "ERROR")

            # JobInstance TRACE_RE parsing
            ji = studio.JobInstance("j_tr", "TRACE_JOB", "A", "none")
            ji._ingest_log_line("[15:01:02] [TRACE] Screen Activity Trace selesai (12 frame) -> 'logs\\screen_trace\\trace_ApiDemo.txt'", source="stdout")
            self.assertIn("trace_ApiDemo.txt", ji.last_trace_file)
        finally:
            studio.BASE_DIR = orig_base
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_6_ui_screen_trace_controls_and_replay_viewer_gate(self):
        import studio_ui as ui_mod

        html = ui_mod.HTML_APP
        for token in (
            "5250 Desktop Automation",
            'id="run-screen-trace"',
            'id="btn-view-trace"',
            'id="trace-viewer-modal"',
            'id="trace-hl-diff"',
            'id="trace-only-err"',
            "openScreenTraceModal",
            "/api/monitor/trace_list",
            "/api/monitor/trace_view",
            "Copyright &copy; Hendrawan CBS 2026.",
        ):
            self.assertIn(token, html, f"Missing UI token: {token}")

        # Verify balanced <div> tags and zero duplicate IDs in studio_ui.py HTML_APP
        body = html.split("<script>", 1)[0]
        opens = len(re.findall(r"<div\b", body, re.IGNORECASE))
        closes = len(re.findall(r"</div\s*>", body, re.IGNORECASE))
        self.assertEqual(opens, closes, f"Unbalanced div tags: open={opens} close={closes}")
        ids = re.findall(r'\bid="([^"]+)"', body)
        self.assertEqual(len(ids), len(set(ids)), "Duplicate HTML IDs found in studio_ui.py")


class Test45V227SmartRecordMode(unittest.TestCase):
    """v22.7 Final: Clean Smart Record Mode, Subfile Auto-Detection (fill_row + scroll=auto), F1-F24, Scroll Collapse, & Live Record Marking."""

    def _pad(self, text):
        return str(text or "").ljust(80)[:80]

    def test_v22_7_auto_detect_subfile_fill_row_and_anchor(self):
        import rpa_studio as studio

        lines = [self._pad("")] * 24
        lines[0] = self._pad("  WORK WITH CUSTOMER ACCOUNTS                      13/12/26  10:00:00")
        lines[4] = self._pad("  Opt  Account      Customer Name                 Status")
        lines[5] = self._pad("   _   00123456     BUDI SANTOSO                  ACTIVE")
        lines[6] = self._pad("   _   00234567     SITI RAHMAWATI                ACTIVE")
        lines[7] = self._pad("   _   00345678     AGUS PRATAMA                  DORMANT")
        lines[8] = self._pad("   _   00456789     DEWI LESTARI                  ACTIVE")
        lines[9] = self._pad("   _   00567890     HENDRA WIJAYA                 ACTIVE")
        lines[21] = self._pad("                                                              More...")
        fields = [
            {"row": 6, "col": 4, "len": 1, "type": "ALPHA", "hidden": False},
            {"row": 7, "col": 4, "len": 1, "type": "ALPHA", "hidden": False},
            {"row": 8, "col": 4, "len": 1, "type": "ALPHA", "hidden": False},
            {"row": 9, "col": 4, "len": 1, "type": "ALPHA", "hidden": False},
            {"row": 10, "col": 4, "len": 1, "type": "ALPHA", "hidden": False},
        ]
        hint = studio.resolve_field_record_hint(lines, fields, 7, 4)
        self.assertEqual(hint["kind"], "fill_row")
        self.assertTrue(hint["subfile_detected"])
        self.assertEqual(hint["match"], "00234567")
        self.assertEqual(hint["dir"], "left")
        self.assertEqual(hint["slot"], "1")
        self.assertEqual(hint["rows"], "6-10")
        self.assertEqual(hint["scroll"], "auto")
        self.assertEqual(hint["end"], "Bottom")
        self.assertFalse(hint["is_pass"])

    def test_v22_7_smart_auto_form_vs_force_fill_row_and_password_guard(self):
        import rpa_studio as studio

        lines = [self._pad("")] * 24
        lines[0] = self._pad("                      Sign On")
        lines[5] = self._pad("     User  . . . . . . . . . . . . . .   __________")
        lines[6] = self._pad("     Password  . . . . . . . . . . . .   __________")
        lines[10] = self._pad("   _   CIF90001   SINGLE ITEM ROW")
        fields = [
            {"row": 6, "col": 42, "len": 10, "type": "ALPHA", "hidden": False},
            {"row": 7, "col": 42, "len": 10, "type": "PASS", "hidden": True},
            {"row": 11, "col": 4, "len": 1, "type": "ALPHA", "hidden": False},
        ]

        # Smart Auto: Form field stays Smart Fill
        h_user = studio.resolve_field_record_hint(lines, fields, 6, 42, force_fill_row=False)
        self.assertEqual(h_user["kind"], "fill")
        self.assertIn("User", h_user["label"])
        self.assertFalse(h_user["is_pass"])

        # Password field NEVER becomes fill_row even when force_fill_row=True
        h_pass = studio.resolve_field_record_hint(lines, fields, 7, 42, force_fill_row=True)
        self.assertTrue(h_pass["is_pass"])
        self.assertNotEqual(h_pass["kind"], "fill_row")

        # 1-row item: Smart Auto does not falsely treat as subfile, but Force fill_row overrides cleanly
        h_single_auto = studio.resolve_field_record_hint(lines, fields, 11, 4, force_fill_row=False)
        self.assertNotEqual(h_single_auto["kind"], "fill_row")
        self.assertEqual(h_single_auto.get("row_anchor"), "CIF90001")

        h_single_force = studio.resolve_field_record_hint(lines, fields, 11, 4, force_fill_row=True)
        self.assertEqual(h_single_force["kind"], "fill_row")
        self.assertEqual(h_single_force["match"], "CIF90001")
        self.assertEqual(h_single_force["scroll"], "auto")

    def test_v22_7_subfile_right_dir_and_short_seq_anchor(self):
        import rpa_studio as studio

        lines = [self._pad("")] * 24
        lines[0] = self._pad("  UPDATE LIMIT PER ACCOUNT                         Top")
        lines[5] = self._pad("  01  ACC-88001   BUDI                  ___________")
        lines[6] = self._pad("  02  ACC-88002   SITI                  ___________")
        lines[7] = self._pad("  03  ACC-88003   ANDI                  ___________")
        fields = [
            {"row": 6, "col": 41, "len": 11, "type": "NUM", "hidden": False},
            {"row": 7, "col": 41, "len": 11, "type": "NUM", "hidden": False},
            {"row": 8, "col": 41, "len": 11, "type": "NUM", "hidden": False},
        ]
        hint = studio.resolve_field_record_hint(lines, fields, 7, 41)
        self.assertEqual(hint["kind"], "fill_row")
        self.assertEqual(hint["dir"], "right")
        self.assertEqual(hint["slot"], "1")
        self.assertEqual(hint["rows"], "6-8")
        self.assertEqual(hint["field_exit"], "yes")
        self.assertIn("SITI", hint["match"])

    def test_v22_7_clean_record_ui_f1_f24_marking_and_quality_gate(self):
        import studio_ui as ui_mod

        html = ui_mod.HTML_APP
        for token in (
            "5250 Desktop Automation",
            "#pane-picker.rec-active #picker-manual-card",
            "#pane-picker.rec-active #term-f13-row",
            'id="picker-manual-card"',
            'id="picker-mode-switch"',
            'id="btn-rec-pause"',
            'id="rec-fill-mode"',
            'id="rec-mark-mode"',
            'id="btn-rec-mark-area"',
            'id="rec-mark-banner"',
            'id="rec-last-step-bar"',
            "toggleTermRecordPause",
            "onRecFillModeChange",
            "onRecMarkModeChange",
            "toggleRecMarkAreaPick",
            "completeRecMarkAreaDrag",
            "quickInsertDumpScreen",
            "collapseTrailingScrollKeysForFillRow",
            "applyMarkToLastRecordedStep",
            "convertLastRecordedStepKind",
            "findMatchingExcelColForText",
            "termSendKey('F24')",
            "Copyright &copy; Hendrawan CBS 2026.",
        ):
            self.assertIn(token, html, f"Missing v22.7 UI token: {token}")

        body = html.split("<script>", 1)[0]
        opens = len(re.findall(r"<div\b", body, re.IGNORECASE))
        closes = len(re.findall(r"</div\s*>", body, re.IGNORECASE))
        self.assertEqual(opens, closes, f"Unbalanced div tags: open={opens} close={closes}")
        ids = re.findall(r'\bid="([^"]+)"', body)
        self.assertEqual(len(ids), len(set(ids)), "Duplicate HTML IDs found in studio_ui.py")

    def test_v22_7_js_scroll_collapse_runtime_behavior(self):
        import subprocess
        import studio_ui as ui_mod

        js_src = ui_mod.HTML_APP.split("<script>", 1)[1].rsplit("</script>", 1)[0]
        m = re.search(r"function collapseTrailingScrollKeysForFillRow\(target\)\s*\{.*?\n\}", js_src, re.S)
        self.assertIsNotNone(m, "collapseTrailingScrollKeysForFillRow not found in JS")
        fn_code = m.group(0)
        harness = f"""
        let termRecSessionSteps = [];
        {fn_code}
        // Case 1: Standard PageDown + auto wait_text collapsed cleanly
        const s1 = {{ type: "fill", label: "Menu", value: "1" }};
        const s2 = {{ type: "press", key: "PAGEDOWN" }};
        const s3 = {{ type: "wait_text", text: "WORK WITH" }};
        const s4 = {{ type: "press", key: "PAGEDOWN" }};
        const s5 = {{ type: "press", key: "PAGEUP" }};
        const t1 = [s1, s2, s3, s4, s5];
        termRecSessionSteps = [s1, s2, s3, s4, s5];
        const r1 = collapseTrailingScrollKeysForFillRow(t1);
        if (r1.collapsedCount !== 3 || r1.keyDown !== "" || t1.length !== 1 || t1[0] !== s1) {{
          throw new Error("Case 1 failed: " + JSON.stringify({{ r1, t1 }}));
        }}

        // Case 2: Custom F8/F7 scroll keys collapsed and mapped to key_down=F8 / key_up=F7
        const k1 = {{ type: "press", key: "ENTER" }};
        const k2 = {{ type: "press", key: "F8" }};
        const k3 = {{ type: "press", key: "F8" }};
        const t2 = [k1, k2, k3];
        termRecSessionSteps = [k1, k2, k3];
        const r2 = collapseTrailingScrollKeysForFillRow(t2);
        if (r2.collapsedCount !== 2 || r2.keyDown !== "F8" || r2.keyUp !== "F7" || t2.length !== 1 || t2[0] !== k1) {{
          throw new Error("Case 2 failed: " + JSON.stringify({{ r2, t2 }}));
        }}
        console.log("JS_COLLAPSE_OK");
        """
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Node harness failed: {res.stderr}")
        self.assertIn("JS_COLLAPSE_OK", res.stdout)


class Test46V227RecordSyncAndUniversalSearch(unittest.TestCase):
    """v22.7 Hotfix + Full Search: Zero-Delay Record Instant Render, Drain-on-Stop, Hint Cache, & Ctrl+K Universal Search."""

    def test_v22_7_backend_record_hint_cache_and_fast_settle(self):
        import rpa_studio as studio
        from unittest.mock import patch

        tm = studio.InteractiveTerminalManager()
        tm.session = "A"
        tm.emulator = "auto"
        tm.backend = "PCOMM"

        class _DummyProc:
            def poll(self):
                return None

        tm.proc = _DummyProc()
        sent_reqs = []
        base_lines = [" " * 80 for _ in range(24)]
        base_lines[5] = ("  User . . . . . .   " + " " * 10).ljust(80)

        def fake_call(req):
            sent_reqs.append(dict(req))
            is_fast = bool(req.get("fast_snap"))
            resp = {
                "status": "OK",
                "fast": is_fast,
                "rows": 24,
                "cols": 80,
                "lines": list(base_lines),
                "cursor_row": 6,
                "cursor_col": 22 + len(req.get("text", "")),
                "oia": {"ready": True, "code": 0, "status": "READY"},
                "backend": "PCOMM",
            }
            if not is_fast:
                resp["fields"] = [{"idx": 1, "row": 6, "col": 22, "len": 10, "type": "ALPHA", "hidden": False}]
                resp["all_fields"] = [{"row": 6, "col": 22, "len": 10, "protected": False, "hidden": False}]
            return resp

        tm._call = fake_call

        # 1. Full refresh populates snap_rev=1 and clears hint cache
        s0 = tm.interact("A", act="refresh", want_color=True)
        self.assertEqual(s0["status"], "OK")
        rev1 = tm._snap_rev
        self.assertGreaterEqual(rev1, 1)

        # 2. Two rapid typing bursts inside the same field MUST compute resolve_field_record_hint ONLY ONCE!
        call_count = [0]
        orig_resolve = studio.resolve_field_record_hint

        def counting_resolve(*args, **kwargs):
            call_count[0] += 1
            return orig_resolve(*args, **kwargs)

        with patch.object(studio, "resolve_field_record_hint", side_effect=counting_resolve):
            r1 = tm.interact("A", act="type", text="HE", row=6, col=22, record=True)
            r2 = tm.interact("A", act="type", text="ND", row=6, col=24, record=True)
            self.assertEqual(r1["status"], "OK")
            self.assertEqual(r2["status"], "OK")
            self.assertEqual(call_count[0], 1, f"Expected 1 cached hint resolution, got {call_count[0]}")
            self.assertEqual(r1["record_hint"]["kind"], "fill")
            self.assertEqual(r2["record_hint"]["kind"], "fill")

            # 3. Host key (ENTER) uses fast 30ms settle and bumps snap_rev -> invalidates cache
            r3 = tm.interact("A", act="key", key="ENTER", record=True)
            self.assertEqual(r3["status"], "OK")
            self.assertEqual(sent_reqs[-1].get("settle"), 30)
            self.assertGreater(tm._snap_rev, rev1)

            # Next typing burst after screen change resolves fresh hint
            r4 = tm.interact("A", act="type", text="X", row=6, col=22, record=True)
            self.assertEqual(r4["status"], "OK")
            self.assertEqual(call_count[0], 2)

    def test_v22_7_js_record_stop_drain_and_instant_render(self):
        import subprocess
        import studio_ui as ui_mod

        js_src = ui_mod.HTML_APP.split("<script>", 1)[1].rsplit("</script>", 1)[0]

        def _extract_fn(pattern, name):
            m = re.search(pattern, js_src, re.S)
            self.assertIsNotNone(m, f"{name} not found in studio_ui.py")
            return m.group(0)

        fn_attached = _extract_fn(r"function isListAttachedInStepTree\(rootList, candidate\)\s*\{.*?\n\}", "isListAttachedInStepTree")
        fn_ensure = _extract_fn(r"function ensureValidRecordTargetSection\(\)\s*\{.*?\n\}", "ensureValidRecordTargetSection")
        fn_flush = _extract_fn(r"function flushAndDrainTermQueue\(timeoutMs = 6000\)\s*\{.*?\n\}", "flushAndDrainTermQueue")
        fn_stop = _extract_fn(r"async function stopTermRecordCleanly\(opts = \{\}\)\s*\{.*?\n\}", "stopTermRecordCleanly")

        harness = f"""
        let cfgObj = {{ headers: {{ mode: "excel" }}, setup: [], loop: [], end: [], on_error: [], subs: {{}} }};
        let activeSection = "header";
        let designerWorkspaceMode = "debug";
        let stepSearchQuery = "stale_filter";
        let activePickerTarget = {{ listRef: [], label: "Old Detached Block" }};
        let pickerFullscreen = true;
        let pickerInteractMode = "control";
        let termRecordMode = true;
        let termRecordPaused = false;
        let recMarkPickActive = true;
        let recMarkMode = "after";
        let termRecLastStep = null;
        let termRecFieldKey = "F1";
        let termRecLastHint = {{ kind: "fill" }};
        let termRecSessionSteps = [];
        let termRecRenderRaf = null;
        let termTypeTimer = null;
        let termTypeBuf = "ABC";
        let termCursorRow = 6;
        let termCursorCol = 22;
        let termActionQueue = [];
        let termQueueRunning = false;
        let termQueueDrainResolvers = [];

        const events = [];
        const domEls = {{
          "step-search-input": {{ value: "stale_filter" }},
          "picker-target-lbl": {{ textContent: "Old Detached Block" }},
          "btn-term-record": {{ classList: {{ remove: (c) => events.push("rm:" + c) }}, innerHTML: "" }},
        }};
        const document = {{ getElementById: (id) => domEls[id] || null }};
        function getActiveStepList() {{ return activeSection === "loop" ? cfgObj.loop : (activeSection === "setup" ? cfgObj.setup : null); }}
        function getEffectiveTargetList() {{ return activePickerTarget ? activePickerTarget.listRef : getActiveStepList(); }}
        function setDesignerWorkspaceMode(m) {{ designerWorkspaceMode = m; events.push("ws:" + m); }}
        function selectSection(s) {{ activeSection = s; events.push("sec:" + s); }}
        function togglePickerFullscreen() {{ pickerFullscreen = !pickerFullscreen; events.push("fs:" + pickerFullscreen); }}
        function syncRecHudBar() {{ events.push("hud"); }}
        function renderSubList() {{ events.push("sublist"); }}
        function renderEditor() {{ events.push("editor"); }}
        function renderDebugWorkbench() {{ events.push("dbgwb"); }}
        function syncDynamicVisibility() {{ events.push("dyn"); }}
        function updateTargetPathHint() {{ events.push("path"); }}
        function renderChips() {{ events.push("chips"); }}
        function renderScreenGrid() {{ events.push("grid"); }}
        function highlightSelection() {{ events.push("hl"); }}
        function syncAllButtonStates() {{ events.push("btns"); }}
        function scrollRecordedStepIntoView(st, fl) {{ events.push("scroll:" + (st ? st.value : "none") + ":" + fl); }}
        function toast(m) {{ events.push("toast:" + m); }}
        async function syncCodePreviewNow() {{ events.push("preview"); }}
        function cancelAnimationFrame() {{}}

        function enqueueTermAction(item) {{
          termActionQueue.push({{ ...item, rec: termRecordMode && !termRecordPaused }});
          if (!termQueueRunning) pumpTermActionQueue();
        }}
        async function pumpTermActionQueue() {{
          if (termQueueRunning) return;
          termQueueRunning = true;
          try {{
            while (termActionQueue.length > 0) {{
              const it = termActionQueue.shift();
              await new Promise(r => setTimeout(r, 25));
              if (it.rec) {{
                const st = {{ type: "fill", label: "User", value: it.text }};
                cfgObj.loop.push(st);
                termRecSessionSteps.push(st);
                termRecLastStep = st;
                events.push("recorded:" + it.text);
              }}
            }}
          }} finally {{
            termQueueRunning = false;
            const rs = termQueueDrainResolvers.splice(0, termQueueDrainResolvers.length);
            rs.forEach(fn => fn());
          }}
        }}

        {fn_attached}
        {fn_ensure}
        {fn_flush}
        {fn_stop}

        (async () => {{
          // 1. Ensure starting from header + debug + stale filter + detached target recovers cleanly
          const targetList = ensureValidRecordTargetSection();
          if (designerWorkspaceMode !== "design") throw new Error("Did not exit debug mode");
          if (activeSection !== "loop") throw new Error("Did not switch to loop: " + activeSection);
          if (stepSearchQuery !== "") throw new Error("Did not clear stepSearchQuery");
          if (activePickerTarget !== null) throw new Error("Did not clear detached activePickerTarget");
          if (targetList !== cfgObj.loop) throw new Error("Wrong targetList");

          // 2. Stop while buffered typing is still pending -> MUST flush, drain, record step, exit fullscreen, render editor & preview
          stepSearchQuery = "nonmatch";
          await stopTermRecordCleanly();
          if (termRecordMode !== false) throw new Error("termRecordMode still true");
          if (pickerFullscreen !== false) throw new Error("pickerFullscreen did not close on Stop");
          if (stepSearchQuery !== "") throw new Error("stepSearchQuery was not cleared after recording");
          if (cfgObj.loop.length !== 1 || cfgObj.loop[0].value !== "ABC") throw new Error("Buffered step was dropped: " + JSON.stringify(cfgObj.loop));
          for (const reqEv of ["recorded:ABC", "fs:false", "sublist", "editor", "scroll:ABC:true", "preview"]) {{
            if (!events.includes(reqEv)) throw new Error("Missing event " + reqEv + " in " + JSON.stringify(events));
          }}
          if (events.indexOf("recorded:ABC") > events.indexOf("editor")) {{
            throw new Error("Editor rendered BEFORE pending recorded step drained: " + JSON.stringify(events));
          }}
          console.log("JS_RECORD_DRAIN_OK");
        }})().catch(err => {{ console.error(err); process.exit(1); }});
        """
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Node record drain harness failed: {res.stderr}")
        self.assertIn("JS_RECORD_DRAIN_OK", res.stdout)

    def test_v22_7_js_ctrlk_universal_search_settings_and_prefixes(self):
        import subprocess
        import studio_ui as ui_mod

        html = ui_mod.HTML_APP
        for token in (
            'id="cmdk-cats"',
            'id="cmdk-count"',
            'class="cmdk-foot"',
            'function jumpToDesignerSetting(',
            'function jumpToWorkflowStep(',
            'function buildCmdKCatalog()',
            'function filterCmdKItems(',
            'function setCmdKCategory(',
            'const CMDK_STEP_SYNONYMS',
            'setting-jump-flash',
            'step-rec-flash',
            'skipGrid',
            'stopTermRecordCleanly',
            'flushAndDrainTermQueue',
            'scheduleRecEditorRefresh',
            'ensureValidRecordTargetSection',
            'Skip Completed Rows (Custom Skip / Has Image)',
            'Screen Activity Trace',
            'Smart Record Mode',
        ):
            self.assertIn(token, html, f"Missing v22.7 Record/Ctrl+K token: {token}")

        js_src = html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
        m = re.search(r"function filterCmdKItems\(allItems, rawQuery, activeCat\)\s*\{.*?\n\}", js_src, re.S)
        self.assertIsNotNone(m, "filterCmdKItems not found in studio_ui.py")
        fn_filter = m.group(0)

        harness = f"""
        {fn_filter}
        const catalog = [
          {{ group: "Settings", title: "Custom Skip Completed (Value / Has Image)", desc: "Skip baris sukses/gambar", kw: "skip_if_done skip_condition has_image selesai lewati" }},
          {{ group: "Settings", title: "Screen Activity Trace (Auto-Record 5250)", desc: "Rekam frame 5250 otomatis", kw: "screen_trace trace bukti audit" }},
          {{ group: "Action", title: "Open Screen Activity Trace Viewer", desc: "Buka replay layar 5250", kw: "trace replay monitor bukti" }},
          {{ group: "Add Step", title: "fill_row", desc: "Isi baris subfile + auto-scroll", kw: "subfile scroll tabel pagedown" }},
          {{ group: "Workflow", title: "[LOOP] #1 · fill_row", desc: "Cari NO_CIF di subfile", kw: "loop fill_row no_cif" }},
          {{ group: "Module", title: "cek_limit_cif.rpa", desc: "Buka file modul workflow", kw: "module file config" }},
        ];

        // 1. Prefix ? restricts strictly to Settings
        const r1 = filterCmdKItems(catalog, "?skip image", "all");
        if (r1.forcedCat !== "Settings" || r1.items.length !== 1 || !r1.items[0].title.includes("Skip Completed")) {{
          throw new Error("Prefix ? failed: " + JSON.stringify(r1));
        }}

        // 2. Prefix @ restricts strictly to Module
        const r2 = filterCmdKItems(catalog, "@limit", "all");
        if (r2.forcedCat !== "Module" || r2.items.length !== 1) {{
          throw new Error("Prefix @ failed: " + JSON.stringify(r2));
        }}

        // 3. Prefix # restricts strictly to Workflow steps
        const r3 = filterCmdKItems(catalog, "#no_cif", "all");
        if (r3.forcedCat !== "Workflow" || r3.items.length !== 1) {{
          throw new Error("Prefix # failed: " + JSON.stringify(r3));
        }}

        // 4. Prefix + restricts strictly to Add Step
        const r4 = filterCmdKItems(catalog, "+subfile scroll", "all");
        if (r4.forcedCat !== "Add Step" || r4.items.length !== 1) {{
          throw new Error("Prefix + failed: " + JSON.stringify(r4));
        }}

        // 5. Cross-category Indonesian synonym query matches both Settings and Action
        const r5 = filterCmdKItems(catalog, "bukti trace", "all");
        if (r5.items.length !== 2) {{
          throw new Error("Synonym search failed: " + JSON.stringify(r5));
        }}

        console.log("JS_CMDK_SEARCH_OK");
        """
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Node Ctrl+K harness failed: {res.stderr}")
        self.assertIn("JS_CMDK_SEARCH_OK", res.stdout)




class _V228MockBridge:
    """Reusable mock 5250 bridge for v22.8 engine E2E tests."""
    session_name = "A"
    connected = True
    default_timeout = 5000
    last_fill_rect = None

    def __init__(self, lines_fn=None):
        self._lines_fn = lines_fn or (lambda: [" " * 80 for _ in range(24)])
        self.keys_sent = []
        self.cursor_hist = []
        self.typed_calls = []
        self.focus_calls = []
        self.fill_row_calls = []
        self.cursor = (1, 1)

    def start(self): return True
    def close(self): pass
    def close_session(self): pass
    def get_screen(self): return self._lines_fn()
    def get_screen_color_data(self):
        return {"lines": self._lines_fn(), "all_fields": [], "eab_bytes": None, "attr_bytes": None, "cursor_pos": self.cursor}
    def get_cursor(self): return self.cursor
    def set_cursor(self, r, c):
        self.cursor = (int(r), int(c))
        self.cursor_hist.append(self.cursor)
        return True
    def press(self, key):
        self.keys_sent.append(str(key).upper())
        return {"code": 0, "status": "READY"}, ""
    def wait_ready(self, timeout_ms=10000): return {"code": 0, "status": "READY"}
    def focus(self, label, **kw):
        self.focus_calls.append((label, kw))
        return True, "OK"
    def focus_smart(self, label, **kw):
        self.focus_calls.append((label, kw))
        return True, "OK"
    def cursor_at(self, r, c):
        self.cursor = (int(r), int(c))
        self.cursor_hist.append(self.cursor)
        return True, self.cursor[0], self.cursor[1], "OK"
    def cursor_text(self, text, **kw):
        self.cursor = (5, 4)
        self.cursor_hist.append(self.cursor)
        return True, 5, 4, "OK", str(text)
    def fill_row(self, match, value, **kw):
        self.fill_row_calls.append((match, value, kw))
        self.cursor = (8, 3)
        self.last_fill_rect = (8, 3, 2)
        return True, "OK"
    def resolve_fill_row_with_scroll(self, match, **kw):
        self.cursor = (8, 3)
        self.last_fill_rect = (8, 3, 2)
        return True, {"row": 8, "col": 3, "len": 2, "pages": 0}, "OK"
    def type_text(self, value, **kw):
        self.typed_calls.append((value, kw))
        return True, "OK"
    def read(self, r, c, length):
        lines = self._lines_fn()
        return lines[int(r) - 1][int(c) - 1: int(c) - 1 + int(length)]
    def read_near(self, label, **kw):
        return True, "  1,234,567.89  ", "OK"


class Test47V228EngineAndDslEnhancements(unittest.TestCase):
    """v22.8 Final: Unified Engine & DSL capabilities (press repeat/wait_after, cursor then_press/cursor_only, read line24/clean, wait disappear, snap save_col, var replace/set, ask input, type opts)."""

    def test_v22_8_press_repeat_and_wait_after_dsl_and_engine(self):
        cfg_txt = """
mode: none
audit_pack: no
[SETUP]
press: F3 | repeat=3 | wait_after="Main Menu" | wait_timeout=5s
"""
        obj = core.parse_config(cfg_txt)
        st = obj["setup"][0]
        self.assertEqual(st["type"], "press")
        self.assertEqual(st["key"], "F3")
        self.assertEqual(st["repeat"], "3")
        self.assertEqual(st["wait_after"], "Main Menu")
        self.assertEqual(st["wait_timeout"], "5s")

        ser = core.serialize_config(obj)
        self.assertIn('press: F3 | repeat=3 | wait_after="Main Menu" | wait_timeout=5s', ser)
        obj2 = core.parse_config(ser)
        self.assertEqual(obj2["setup"][0]["repeat"], "3")
        self.assertEqual(obj2["setup"][0]["wait_after"], "Main Menu")

        tmp = tempfile.mkdtemp(prefix="rpa_v228_press_")
        try:
            obj["headers"]["log_dir"] = tmp
            state = {"n": 0}
            class PressBridge(_V228MockBridge):
                def press(self, key):
                    self.keys_sent.append(str(key).upper())
                    if str(key).upper() == "F3":
                        state["n"] += 1
                    return {"code": 0, "status": "READY"}, ""
            br = PressBridge(lambda: [("Main Menu ===>" if state["n"] >= 3 else f"Sub {state['n']}").ljust(80)] + [" " * 80] * 23)
            e = engine.RPAEngine(obj)
            e.bridge = br
            rc = e.run()
            self.assertEqual(rc, 0)
            self.assertEqual(br.keys_sent, ["F3", "F3", "F3"])
            self.assertTrue(e.vars.get("WAIT_OK"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_v22_8_cursor_then_press_and_fill_row_cursor_only(self):
        cfg_txt = """
mode: none
audit_pack: no
[SETUP]
focus: "Branch" | dir=right | slot=1 | then_press=F4
cursor_at: 10, 5 | then_press=F1
cursor_text: "CPF001" | then_press=F10
fill_row: "ITEM_B" = "" | dir=left | rows=6-10 | scroll=off | cursor_only=yes | then_press=F12
"""
        obj = core.parse_config(cfg_txt)
        self.assertEqual(obj["setup"][0]["then_press"], "F4")
        self.assertEqual(obj["setup"][1]["then_press"], "F1")
        self.assertEqual(obj["setup"][2]["then_press"], "F10")
        self.assertEqual(obj["setup"][3]["cursor_only"], "yes")
        self.assertEqual(obj["setup"][3]["then_press"], "F12")

        ser = core.serialize_config(obj)
        self.assertIn("then_press=F4", ser)
        self.assertIn("cursor_only=yes", ser)
        self.assertIn("then_press=F12", ser)

        tmp = tempfile.mkdtemp(prefix="rpa_v228_cur_")
        try:
            obj["headers"]["log_dir"] = tmp
            lines = [" " * 80 for _ in range(24)]
            lines[2] = "  Branch : _____".ljust(80)
            lines[4] = "  CPF001 Error detail here".ljust(80)
            lines[7] = "  __  ITEM_B   Active Account".ljust(80)
            br = _V228MockBridge(lambda: lines)
            e = engine.RPAEngine(obj)
            e.bridge = br
            rc = e.run()
            self.assertEqual(rc, 0)
            self.assertEqual(br.keys_sent, ["F4", "F1", "F10", "F12"])
            self.assertIn((10, 5), br.cursor_hist)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_v22_8_read_line24_and_clean_output_modes(self):
        self.assertEqual(core.fn_clean_read("  Rp 1,250,000.00  ", "trim"), "Rp 1,250,000.00")
        self.assertEqual(core.fn_clean_read("  Rp 1,250,000  ", "digits"), "1250000")
        self.assertEqual(core.fn_clean_read("  1,250,000.50  ", "no_comma"), "1250000.50")

        cfg_txt = """
mode: none
audit_pack: no
[SETUP]
read: [VERR] = 24, 1, 80 | clean=trim
read: [VDIG] = 5, 10, 20 | clean=digits
read_near: [VAMT] = "Amount" | dir=right | slot=1 | len=20 | clean=no_comma
"""
        obj = core.parse_config(cfg_txt)
        ser = core.serialize_config(obj)
        self.assertIn("clean=trim", ser)
        self.assertIn("clean=digits", ser)
        self.assertIn("clean=no_comma", ser)

        tmp = tempfile.mkdtemp(prefix="rpa_v228_read_")
        try:
            obj["headers"]["log_dir"] = tmp
            lines = [" " * 80 for _ in range(24)]
            lines[4] = "         ID-9988-7766".ljust(80)
            lines[6] = "  Amount: 1,234,567.89".ljust(80)
            lines[23] = "   CPF1234 Record locked by user".ljust(80)
            br = _V228MockBridge(lambda: lines)
            e = engine.RPAEngine(obj)
            e.bridge = br
            rc = e.run()
            self.assertEqual(rc, 0)
            self.assertEqual(e.vars.get("VERR"), "CPF1234 Record locked by user")
            self.assertEqual(e.vars.get("VDIG"), "99887766")
            self.assertEqual(e.vars.get("VAMT"), "1234567.89")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_v22_8_wait_text_disappear_success_and_timeout(self):
        cfg_txt = """
mode: none
audit_pack: no
[SETUP]
wait_text: "Processing..." | timeout=3s | mode=disappear
"""
        obj = core.parse_config(cfg_txt)
        self.assertEqual(obj["setup"][0]["mode"], "disappear")
        ser = core.serialize_config(obj)
        self.assertIn("mode=disappear", ser)

        tmp = tempfile.mkdtemp(prefix="rpa_v228_wait_")
        try:
            obj["headers"]["log_dir"] = tmp
            calls = {"n": 0}
            def _dyn():
                calls["n"] += 1
                txt = "Processing..." if calls["n"] <= 2 else "Ready ==>"
                return [txt.ljust(80)] + [" " * 80] * 23
            e = engine.RPAEngine(obj)
            e.bridge = _V228MockBridge(_dyn)
            e.run()
            self.assertTrue(e.vars.get("WAIT_OK"))

            cfg_to = core.parse_config(f'mode: none\nlog_dir: {tmp}\n[SETUP]\nwait_text: "Stuck" | timeout=300ms | mode=disappear\n')
            e2 = engine.RPAEngine(cfg_to)
            e2.bridge = _V228MockBridge(lambda: ["Stuck forever".ljust(80)] + [" " * 80] * 23)
            e2.run()
            self.assertFalse(e2.vars.get("WAIT_OK"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_v22_8_snap_save_col_excel_embed_and_template(self):
        tmp = tempfile.mkdtemp(prefix="rpa_v228_snap_")
        try:
            out_xlsx = os.path.join(tmp, "out_snap.xlsx")
            cfg_txt = f"""
mode: none
audit_pack: no
output_path: {out_xlsx}
capture_log_dir: {tmp}
log_dir: {tmp}
[SETUP]
snap: | mode=render | save_col="BUKTI_CAP"
type: "TEST" | erase=yes | field_exit=no | mark=before_after | save_before="PRE_IMG" | save_after="POST_IMG"
"""
            obj = core.parse_config(cfg_txt)
            self.assertEqual(obj["setup"][0]["save_col"], "BUKTI_CAP")
            ser = core.serialize_config(obj)
            self.assertIn("snap: render | save_col=BUKTI_CAP", ser)

            # Template generator must pick up snap save_col AND type save_before/save_after!
            tpl_path = os.path.join(tmp, "tpl.xlsx")
            res = studio.generate_excel_template(ser, tpl_path)
            self.assertEqual(res.get("status"), "OK")
            cols = res.get("columns", [])
            self.assertIn("BUKTI_CAP", cols)
            self.assertIn("PRE_IMG", cols)
            self.assertIn("POST_IMG", cols)

            e = engine.RPAEngine(obj)
            e.bridge = _V228MockBridge(lambda: ["  DEMO SCREEN 5250".ljust(80)] + [" " * 80] * 23)
            rc = e.run()
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(out_xlsx), "Output Excel should be created by snap save_col")
            wb = openpyxl.load_workbook(out_xlsx)
            ws = wb.active
            headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
            self.assertIn("BUKTI_CAP", headers)
            self.assertGreaterEqual(len(getattr(ws, "_images", [])), 1, "Expected embedded PNG image in Excel")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_v22_8_var_replace_and_set_and_ask_input_mode(self):
        # Variable: replace & set structured round-trip + eval_expr
        self.assertEqual(core.fn_replace("12-34-56", "-", ""), "123456")
        expr_rep = core.build_var_expr({"op": "replace", "arg1": "[ACC]", "arg2": "-", "arg3": ""})
        self.assertEqual(expr_rep, 'replace([ACC], "-", "")')
        parsed_rep = core.parse_var_structured(expr_rep)
        self.assertEqual(parsed_rep["op"], "replace")
        self.assertEqual(parsed_rep["arg1"], "[ACC]")
        self.assertEqual(parsed_rep["arg2"], "-")
        self.assertEqual(parsed_rep["arg3"], "")
        val = core.eval_expr(expr_rep, {"ACC": "12-34-56"}, "")
        self.assertEqual(val, "123456")

        expr_set = core.build_var_expr({"op": "set", "arg1": "CABANG_[CODE]"})
        parsed_set = core.parse_var_structured(expr_set)
        self.assertEqual(parsed_set["op"], "set")
        self.assertEqual(parsed_set["arg1"], "CABANG_[CODE]")
        self.assertEqual(core.eval_expr(expr_set, {"CODE": "0010"}, ""), "CABANG_0010")

        # Operator Dialog: ask mode=input DSL round-trip + mocked engine execution
        cfg_txt = """
mode: none
audit_pack: no
[SETUP]
ask: [INPUT_CAB] = "Masukkan kode cabang:", mode: input, default: "0010", title: "Input Cabang"
"""
        obj = core.parse_config(cfg_txt)
        st = obj["setup"][0]
        self.assertEqual(st["type"], "ask")
        self.assertEqual(st["mode"], "input")
        self.assertEqual(st["default"], "0010")
        ser = core.serialize_config(obj)
        self.assertIn("mode: input", ser)
        self.assertIn('default: "0010"', ser)

        tmp = tempfile.mkdtemp(prefix="rpa_v228_ask_")
        try:
            obj["headers"]["log_dir"] = tmp
            with mock.patch.object(engine, "show_input_dialog", return_value="0099") as m_dlg:
                e = engine.RPAEngine(obj)
                e.bridge = _V228MockBridge()
                rc = e.run()
                self.assertEqual(rc, 0)
                m_dlg.assert_called_once()
                self.assertEqual(e.vars.get("INPUT_CAB"), "0099")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class Test48V228UnifiedUiAndZeroVersionGate(unittest.TestCase):
    """v22.8 Final: Mandatory Zero Version Strings in Visible UI, Copyright Integrity, 20 Unified Core Actions in 4 Groups, & Structural HTML/JS Gates."""

    def test_v22_8_zero_version_strings_in_visible_ui_and_copyright(self):
        html = ui_mod.HTML_APP
        html_no_js = re.sub(r"<script[^>]*>[\s\S]*?</script>", "", html)
        html_no_js = re.sub(r"<style[^>]*>[\s\S]*?</style>", "", html_no_js)
        vis_html = re.sub(r"<!--[\s\S]*?-->", "", html_no_js)

        found_vers = re.findall(r"\bv\d+\.\d+\b", vis_html, re.I)
        self.assertEqual(found_vers, [], f"Visible UI MUST NOT contain any version string, found: {found_vers}")
        self.assertIn("<title>RPA AS/400 Studio — Hendrawan CBS 2026</title>", vis_html)
        self.assertIn("Copyright &copy; Hendrawan CBS 2026.", vis_html)
        self.assertIn('id="global-topbar"', vis_html)
        self.assertIn('id="btn-global-cmdk"', vis_html)

    def test_v22_8_unified_20_core_actions_4_groups_and_quality_gates(self):
        html = ui_mod.HTML_APP
        m_defs = re.search(r"const CMD_DEFS = \[([\s\S]*?)\n\];", html)
        self.assertIsNotNone(m_defs, "CMD_DEFS block missing")
        cats = re.findall(r'cat:\s*"([a-z]+)"', m_defs.group(1))
        self.assertEqual(len(cats), 26, f"Expected 26 unified core actions (v22.29), got {len(cats)}")
        self.assertEqual(cats.count("input"), 3)
        self.assertEqual(cats.count("read"), 3)
        self.assertEqual(cats.count("out"), 8)
        self.assertEqual(cats.count("flow"), 6)
        self.assertEqual(cats.count("integ"), 6)

        html_no_js = re.sub(r"<script[^>]*>[\s\S]*?</script>", "", html)
        html_no_js = re.sub(r"<style[^>]*>[\s\S]*?</style>", "", html_no_js)
        opens = len(re.findall(r"<div\b", html_no_js, re.I))
        closes = len(re.findall(r"</div\s*>", html_no_js, re.I))
        self.assertEqual(opens, closes, f"Unbalanced <div> tags: open={opens}, close={closes}")

        ids = re.findall(r'\bid="([^"]+)"', html_no_js)
        self.assertEqual(len(ids), len(set(ids)), "Duplicate HTML IDs detected in studio_ui.py")

        scripts = re.findall(r"<script[^>]*>([\s\S]*?)</script>", html)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write("\n".join(scripts))
            js_path = tf.name
        try:
            res = subprocess.run(["node", "--check", js_path], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"node --check failed:\n{res.stderr}")
        finally:
            try: os.remove(js_path)
            except OSError: pass


class Test49V228JsUnifiedCardsAndFlowControlRuntime(unittest.TestCase):
    """v22.8 Final: Node.js runtime verification of Unified Cards, Bold Flow Control Badges (NEVER generic 'Flow Control'), Mode Switching, & Smart Record Repeat Collapse."""

    def _extract_fn(self, html, name):
        m = re.search(rf"(function {name}\s*\([^)]*\)\s*\{{)", html)
        self.assertIsNotNone(m, f"JS function {name} not found")
        start = m.start()
        depth = 0
        i = start
        in_str = None
        esc = False
        while i < len(html):
            ch = html[i]
            if in_str:
                if esc: esc = False
                elif ch == "\\": esc = True
                elif ch == in_str: in_str = None
            else:
                if ch in ('"', "'", "`"): in_str = ch
                elif ch == "{": depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return html[start:i+1]
            i += 1
        raise AssertionError(f"Unclosed function {name}")

    def test_v22_8_js_flow_control_badges_and_mode_switcher(self):
        html = ui_mod.HTML_APP
        fn_badge = self._extract_fn(html, "getUnifiedStepBadgeAndSummary")
        fn_switch = self._extract_fn(html, "switchStepUnifiedMode")
        harness = f"""
        const CMD_TITLES = {{}};
        {fn_badge}
        {fn_switch}

        const expectedFC = [
          ["stop", "STOP", "fc-stop", "fc-badge-stop"],
          ["break", "BREAK", "fc-break", "fc-badge-break"],
          ["continue", "NEXT ROW", "fc-continue", "fc-badge-continue"],
          ["pause", "PAUSE", "fc-pause", "fc-badge-pause"],
          ["close_session", "CLOSE 5250", "fc-close", "fc-badge-close"],
        ];
        for (const [t, expTitle, expCard, expBadge] of expectedFC) {{
          const m = getUnifiedStepBadgeAndSummary({{ type: t }});
          if (m.title !== expTitle || m.title === "Flow Control" || m.cardExtraClass !== expCard || m.badgeExtraClass !== expBadge) {{
            throw new Error("Bad Flow Control badge for " + t + ": " + JSON.stringify(m));
          }}
        }}

        const mp = getUnifiedStepBadgeAndSummary({{ type: "press", key: "F3", repeat: "3", wait_after: "Menu" }});
        if (!mp.summary.includes("F3 ×3") || !mp.summary.includes('Wait "Menu"')) {{
          throw new Error("Bad press summary: " + JSON.stringify(mp));
        }}

        const mr = getUnifiedStepBadgeAndSummary({{ type: "read", var: "VERR", row: "24", col: "1", len: "80", clean: "trim" }});
        if (mr.modeChip !== "Line 24 (Error)" || !mr.summary.includes("Line 24")) {{
          throw new Error("Bad read Line 24 badge: " + JSON.stringify(mr));
        }}

        const st1 = {{ type: "fill", label: "CIF", value: "[NO_CIF]" }};
        switchStepUnifiedMode(st1, "input", "fill_row");
        if (st1.type !== "fill_row" || st1.match !== "CIF" || st1.value !== "[NO_CIF]") throw new Error("input->fill_row failed");
        switchStepUnifiedMode(st1, "input", "type");
        if (st1.type !== "type" || st1.value !== "[NO_CIF]") throw new Error("input->type failed");

        const st2 = {{ type: "focus", label: "Branch", then_press: "F4" }};
        switchStepUnifiedMode(st2, "cursor", "fill_row_cursor");
        if (st2.type !== "fill_row" || st2.cursor_only !== "yes" || st2.then_press !== "F4") throw new Error("cursor->fill_row_cursor failed");

        const st3 = {{ type: "read_near", var: "V1", label: "Status" }};
        switchStepUnifiedMode(st3, "read", "read_line24");
        if (st3.type !== "read" || st3.row !== "24" || st3.len !== "80") throw new Error("read->line24 failed");

        const st4 = {{ type: "wait_text", text: "Loading", timeout: "10s" }};
        switchStepUnifiedMode(st4, "wait", "disappear");
        if (st4.type !== "wait_text" || st4.mode !== "disappear") throw new Error("wait->disappear failed");

        const st5 = {{ type: "snap", save_col: "BUKTI" }};
        switchStepUnifiedMode(st5, "capture", "snap_err");
        if (st5.type !== "snap_err" || st5.save_col !== "BUKTI") throw new Error("capture->snap_err failed");

        const st6 = {{ type: "save", col: "STATUS", value: "BERHASIL" }};
        switchStepUnifiedMode(st6, "save", "save_img");
        if (st6.type !== "save_img" || st6.value !== "[LAST_SNAP_IMG]") throw new Error("save->save_img failed");

        const st7 = {{ type: "while", cond: "True", max_loop: "5", steps: [] }};
        switchStepUnifiedMode(st7, "loop", "monitor");
        if (st7.mode !== "monitor" || st7.max_loop !== "0") throw new Error("loop->monitor failed");

        const st8 = {{ type: "continue" }};
        switchStepUnifiedMode(st8, "flow", "stop");
        if (st8.type !== "stop") throw new Error("flow->stop failed");

        const st9 = {{ type: "popup", msg: "Halo" }};
        switchStepUnifiedMode(st9, "dialog", "ask_input");
        if (st9.type !== "ask" || st9.mode !== "input" || st9.msg !== "Halo") throw new Error("dialog->ask_input failed");

        console.log("JS_UNIFIED_CARDS_OK");
        """
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Node unified cards harness failed:\n{res.stderr}")
        self.assertIn("JS_UNIFIED_CARDS_OK", res.stdout)

    def test_v22_8_js_record_key_repeat_collapse(self):
        html = ui_mod.HTML_APP
        fn_rec = self._extract_fn(html, "recordKeyAction")
        harness = f"""
        let termRecordMode = true, termRecordPaused = false, termRecLastStep = null, termRecFieldKey = "";
        let recMarkMode = "off", screenLines = [], termRecSessionSteps = [];
        const targetList = [];
        const document = {{ getElementById: () => ({{ checked: false }}) }};
        function getEffectiveTargetList() {{ return targetList; }}
        function ensureValidRecordTargetSection() {{ return targetList; }}
        function pushUndoSnapshot() {{}}
        function syncRecHudBar() {{}}
        function renderSubList() {{}}
        function renderEditor() {{}}
        function scrollRecordedStepIntoView() {{}}
        function onAfterStepChange() {{}}
        function toast() {{}}
        function detectScreenTitleFromLines() {{ return ""; }}

        {fn_rec}

        recordKeyAction("F3");
        recordKeyAction("F3");
        recordKeyAction("F3");
        if (targetList.length !== 1 || targetList[0].key !== "F3" || targetList[0].repeat !== "3") {{
          throw new Error("Expected 3x F3 to collapse to repeat=3, got: " + JSON.stringify(targetList));
        }}

        recordKeyAction("PAGEDOWN");
        recordKeyAction("PAGEDOWN");
        if (targetList.length !== 3 || targetList[1].key !== "PAGEDOWN" || targetList[2].key !== "PAGEDOWN") {{
          throw new Error("PAGEDOWN should remain separate steps, got: " + JSON.stringify(targetList));
        }}
        console.log("JS_RECORD_REPEAT_OK");
        """
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Node record repeat harness failed:\n{res.stderr}")
        self.assertIn("JS_RECORD_REPEAT_OK", res.stdout)


class Test50V228JsCtrlKAutoScanAndQuickToggle(unittest.TestCase):
    """v22.8 Final: Universal Ctrl+K 100% UI Auto-Scanner, Indonesian Synonym Matching ('suara' -> Alert Sound), Live Quick Toggle [ON/OFF], & openAllParentDetails."""

    def _extract_fn(self, html, name):
        m = re.search(rf"(function {name}\s*\([^)]*\)\s*\{{)", html)
        self.assertIsNotNone(m, f"JS function {name} not found")
        start = m.start()
        depth = 0
        i = start
        in_str = None
        esc = False
        while i < len(html):
            ch = html[i]
            if in_str:
                if esc: esc = False
                elif ch == "\\": esc = True
                elif ch == in_str: in_str = None
            else:
                if ch in ('"', "'", "`"): in_str = ch
                elif ch == "{": depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return html[start:i+1]
            i += 1
        raise AssertionError(f"Unclosed function {name}")

    def test_v22_8_ctrlk_autoscan_quick_toggle_and_open_details(self):
        html = ui_mod.HTML_APP
        m_syn = re.search(r"const CMDK_UI_SYNONYMS = \{[\s\S]*?\};", html)
        self.assertIsNotNone(m_syn, "CMDK_UI_SYNONYMS missing")
        fn_open = self._extract_fn(html, "openAllParentDetails")
        fn_crumb = self._extract_fn(html, "getUiControlBreadcrumb")
        fn_scan = self._extract_fn(html, "scanAllUiControlsForCmdK")
        fn_filt = self._extract_fn(html, "filterCmdKItems")
        fn_tog = self._extract_fn(html, "toggleCmdKBoolItem")

        harness = f"""
        const detailsAncestor = {{ tagName: "DETAILS", open: false, parentElement: null }};
        const labelParent = {{ tagName: "LABEL", textContent: " Alert Sound ", parentElement: detailsAncestor }};
        const soundChk = {{
          id: "run-sound",
          tagName: "INPUT",
          type: "checkbox",
          checked: true,
          parentElement: labelParent,
          closest: (sel) => sel === "label" ? labelParent : null,
          dispatchEvent: () => {{}}
        }};
        const viewRun = {{
          querySelectorAll: () => [soundChk]
        }};
        const document = {{
          body: {{}},
          getElementById: (id) => id === "view-run" ? viewRun : null,
          querySelector: () => null
        }};
        class Event {{ constructor(t) {{ this.type = t; }} }}
        let cfgObj = {{ headers: {{ screen_trace: "no", auto_backup_excel: "yes" }} }};
        let activeSection = "setup";
        let cmdkItemsCache = [];
        let renderCalls = 0;
        function renderCmdKList() {{ renderCalls++; }}
        function toast() {{}}
        function jumpToUiControl() {{}}
        function jumpToDesignerSetting() {{}}

        {m_syn.group(0)}
        {fn_open}
        {fn_crumb}
        {fn_scan}
        {fn_filt}
        {fn_tog}

        const scanned = scanAllUiControlsForCmdK();
        if (scanned.length < 6) throw new Error("Expected >= 6 scanned items, got " + scanned.length);

        for (const q of ["suara", "mute", "alert"]) {{
          const r = filterCmdKItems(scanned, q, "all");
          const hit = r.items.find(x => x.title === "Alert Sound");
          if (!hit || !hit.isBool || hit.breadcrumb !== "Run > Options") {{
            throw new Error("Synonym query '" + q + "' failed to find Alert Sound: " + JSON.stringify(r.items));
          }}
        }}

        const res = filterCmdKItems(scanned, "suara", "all");
        cmdkItemsCache = res.items;
        const idx = cmdkItemsCache.findIndex(x => x.title === "Alert Sound");
        if (!cmdkItemsCache[idx].getBool()) throw new Error("Expected initial Alert Sound ON");
        toggleCmdKBoolItem(idx);
        if (soundChk.checked !== false || cmdkItemsCache[idx].getBool() !== false) throw new Error("Toggle ON->OFF failed");
        toggleCmdKBoolItem(idx);
        if (soundChk.checked !== true || renderCalls !== 2) throw new Error("Toggle OFF->ON failed");

        const trRes = filterCmdKItems(scanned, "jejak layar", "all");
        const trHit = trRes.items.find(x => x.title.includes("Screen Activity Trace"));
        if (!trHit || trHit.getBool() !== false) throw new Error("Screen Trace toggle missing");
        trHit.toggleBool();
        if (cfgObj.headers.screen_trace !== "yes") throw new Error("Screen Trace header did not toggle to yes");

        openAllParentDetails(soundChk);
        if (detailsAncestor.open !== true) throw new Error("openAllParentDetails failed to open ancestor <details>");

        console.log("JS_CTRLK_AUTOSCAN_OK");
        """
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Node Ctrl+K auto-scan harness failed:\n{res.stderr}")
        self.assertIn("JS_CTRLK_AUTOSCAN_OK", res.stdout)


class Test51V229IntegrationTcpHttpMft(unittest.TestCase):
    """v22.9 Final: TCP Send (XML/ISO8583/FreeText), HTTP Request (+ Header Setup & Auth Vault), MFT/SFTP IFS (Wildcard + Stability Guard), Connection Profiles & Studio APIs."""

    def test_v22_9_dsl_roundtrip_and_excel_template_var_filtering(self):
        dsl = (
            "mode: excel\n"
            "source_path: data\\in.xlsx\n"
            "output_path: data\\out.xlsx\n"
            "[LOOP]\n"
            'tcp_send: host=10.1.2.3 | port=8583 | payload="<req><cif>[NO_CIF]</cif></req>" | framing=raw | resp_type=xml | extract="RC=xml://rc"\n'
            'http_req: method=POST | url="https://api.bank.local/v1/cif/[NO_CIF]" | headers="Content-Type: application/json\\nX-Trace-Id: [TRACE_ID]\\nX-Channel: CBS" | auth_type=bearer | auth_alias=API_TOKEN | body="{\\"cif\\":\\"[NO_CIF]\\"} " | extract="CUST_NAME=json:data.name"\n'
            'mft_sftp: mode=send_wait | profile=IFS_MFT | local_in="out/[BATCH_FILE]" | remote_in_dir="/ifs/in" | remote_out_dir="/ifs/out" | wait_pattern="RESP_[NO_CIF]*.xml" | only_newer=yes | poll_interval=2 | wait_timeout=60 | local_out_dir="data/mft_out" | after_download=move | move_dir="/ifs/arc" | read_as=xml\n'
            'if: "[HTTP_STATUS]" == "200" and "[TCP_XML_RC]" == "00" and "[MFT_OK]" == "True"\n'
            '    save: STATUS = "[RC]-[CUST_NAME]-[HTTP_JSON_CODE]-[MFT_OUT_NAME]"\n'
            "end_if:\n"
        )
        cfg = core.parse_config(dsl)
        steps = cfg["loop"]
        self.assertEqual(len(steps), 4)
        self.assertEqual(steps[0]["type"], "tcp_send")
        self.assertEqual(steps[0]["host"], "10.1.2.3")
        self.assertEqual(steps[0]["port"], "8583")
        self.assertEqual(steps[1]["type"], "http_req")
        self.assertEqual(steps[1]["method"], "POST")
        self.assertEqual(
            steps[1]["headers"],
            [
                {"key": "Content-Type", "value": "application/json"},
                {"key": "X-Trace-Id", "value": "[TRACE_ID]"},
                {"key": "X-Channel", "value": "CBS"},
            ],
        )
        self.assertEqual(steps[2]["type"], "mft_sftp")
        self.assertEqual(steps[2]["mode"], "send_wait")
        self.assertEqual(steps[2]["wait_pattern"], "RESP_[NO_CIF]*.xml")

        ser = core.serialize_config(cfg)
        cfg2 = core.parse_config(ser)
        self.assertEqual(cfg2["loop"][0], steps[0])
        self.assertEqual(cfg2["loop"][1], steps[1])
        self.assertEqual(cfg2["loop"][2], steps[2])

        self.assertTrue(core.is_builtin_var("HTTP_STATUS"))
        self.assertTrue(core.is_builtin_var("HTTP_BODY"))
        self.assertTrue(core.is_builtin_var("HTTP_JSON_DATA_CODE"))
        self.assertTrue(core.is_builtin_var("HTTP_HDR_CONTENT_TYPE"))
        self.assertTrue(core.is_builtin_var("TCP_XML_RC"))
        self.assertTrue(core.is_builtin_var("MFT_CONTENT"))
        self.assertTrue(core.is_builtin_var("MFT_CSV_ROW1_AMT"))
        self.assertFalse(core.is_builtin_var("NO_CIF"))
        self.assertFalse(core.is_builtin_var("TRACE_ID"))

        req_cols, table_names, assigned_vars = core.extract_ast_variables(cfg)
        self.assertIn("RC", assigned_vars)
        self.assertIn("CUST_NAME", assigned_vars)
        self.assertNotIn("HTTP_STATUS", req_cols)
        self.assertNotIn("HTTP_JSON_CODE", req_cols)
        self.assertNotIn("TCP_XML_RC", req_cols)
        self.assertNotIn("MFT_OUT_NAME", req_cols)
        self.assertNotIn("RC", req_cols)
        self.assertNotIn("CUST_NAME", req_cols)
        self.assertIn("NO_CIF", req_cols)
        self.assertIn("TRACE_ID", req_cols)
        self.assertIn("BATCH_FILE", req_cols)

    def test_v22_9_tcp_send_live_socket_raw_iso_xml_and_framing(self):
        import socket, threading, struct

        def _start_echo_server(mode="raw_xml"):
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("127.0.0.1", 0))
            port = srv.getsockname()[1]
            srv.listen(5)

            def _serve():
                try:
                    conn, _ = srv.accept()
                    with conn:
                        if mode == "raw_xml":
                            data = conn.recv(4096).decode("utf-8", errors="replace")
                            if "123456" in data:
                                resp = '<Response><RC>00</RC><Detail><Balance>5000000</Balance></Detail></Response>'
                            else:
                                resp = '<Response><RC>99</RC></Response>'
                            conn.sendall(resp.encode("utf-8"))
                        elif mode == "iso_raw":
                            data = conn.recv(4096).decode("ascii", errors="replace")
                            conn.sendall(("0210" + data[4:] + "RC00").encode("ascii"))
                        elif mode == "len2_be":
                            hdr = conn.recv(2)
                            n = struct.unpack(">H", hdr)[0]
                            body = conn.recv(n)
                            out = b"OK:" + body
                            conn.sendall(struct.pack(">H", len(out)) + out)
                        elif mode == "len4_ascii":
                            hdr = conn.recv(4).decode("ascii")
                            body = conn.recv(int(hdr))
                            out = b"L4:" + body
                            conn.sendall(f"{len(out):04d}".encode("ascii") + out)
                finally:
                    srv.close()

            th = threading.Thread(target=_serve, daemon=True)
            th.start()
            return port, th

        port, th = _start_echo_server("raw_xml")
        res = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(port),
            "payload": "<Req><Cif>[CIF]</Cif></Req>",
            "framing": "raw", "resp_type": "xml", "timeout": "5",
        }, {"CIF": "123456"})
        th.join(timeout=2)
        self.assertTrue(res["ok"], f"TCP raw_xml failed: {res}")
        rv = res["vars"]
        self.assertTrue(rv["TCP_OK"])
        self.assertEqual(rv["TCP_XML_RC"], "00")
        self.assertEqual(rv["TCP_XML_BALANCE"], "5000000")
        self.assertEqual(rv["TCP_XML_RESPONSE_DETAIL_BALANCE"], "5000000")
        self.assertEqual(rv["TCP_ERR"], "")

        port2, th2 = _start_echo_server("iso_raw")
        res2 = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(port2),
            "payload": "02007230000000000000100000",
            "framing": "raw", "resp_type": "text",
            "extract": "MTI=slice:1:4; ISO_RC=regex:RC(\\d{2})",
        }, {})
        th2.join(timeout=2)
        self.assertTrue(res2["ok"], f"TCP iso_raw failed: {res2}")
        self.assertEqual(res2["vars"]["MTI"], "0210")
        self.assertEqual(res2["vars"]["ISO_RC"], "00")

        port3, th3 = _start_echo_server("len2_be")
        res3 = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(port3),
            "payload": "ISO_PAYLOAD", "framing": "len2_be", "resp_type": "text",
        }, {})
        th3.join(timeout=2)
        self.assertTrue(res3["ok"], f"TCP len2_be failed: {res3}")
        self.assertEqual(res3["vars"]["TCP_RESP"], "OK:ISO_PAYLOAD")

        port4, th4 = _start_echo_server("len4_ascii")
        res4 = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(port4),
            "payload": "HELLO_CBS", "framing": "len4_ascii", "resp_type": "text",
        }, {})
        th4.join(timeout=2)
        self.assertTrue(res4["ok"], f"TCP len4_ascii failed: {res4}")
        self.assertEqual(res4["vars"]["TCP_RESP"], "L4:HELLO_CBS")

    def test_v22_9_http_request_headers_profile_merge_auth_and_error_status(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading

        captured = {}

        class _TestHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return
            def do_POST(self):
                ln = int(self.headers.get("Content-Length", "0"))
                raw_body = self.rfile.read(ln).decode("utf-8", errors="replace")
                captured["path"] = self.path
                captured["headers"] = {k.lower(): v for k, v in self.headers.items()}
                captured["body"] = raw_body
                if self.path.startswith("/ok"):
                    payload = json.dumps({"status": "APPROVED", "data": {"cif": "001234", "limit": 9500000}}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("X-Req-Echo", self.headers.get("X-Custom-Card", ""))
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                else:
                    payload = json.dumps({"error": "INVALID_TOKEN", "code": "E401"}).encode("utf-8")
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)

        srv = ThreadingHTTPServer(("127.0.0.1", 0), _TestHandler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()

        tmp_dir = tempfile.mkdtemp(prefix="rpa_v229_http_")
        orig_cwd = os.getcwd()
        orig_base = integ.BASE_DIR
        try:
            os.chdir(tmp_dir)
            integ.BASE_DIR = tmp_dir
            integ.save_connection_profile({
                "alias": "CBS_API",
                "kind": "http",
                "base_url": f"http://127.0.0.1:{port}",
                "auth_type": "bearer",
                "auth_alias": "VAULT_API",
                "default_headers": [
                    {"key": "Content-Type", "value": "application/json"},
                    {"key": "X-App-Source", "value": "PROFILE_SRC"},
                    {"key": "X-Override-Me", "value": "FROM_PROFILE"},
                ],
            })
            auth_vault = {"VAULT_API": {"user": "", "pass": "SUPER_SECRET_JWT_999"}}
            res = integ.execute_http_request({
                "profile": "CBS_API",
                "method": "POST",
                "url": "/ok/check",
                "headers": [
                    {"key": "X-Override-Me", "value": "FROM_CARD"},
                    {"key": "X-Custom-Card", "value": "[TRACE]"},
                ],
                "body": '{"trace":"[TRACE]"}',
                "extract": "LIM=json:data.limit",
            }, {"TRACE": "TRC-7788"}, auth_vault=auth_vault)
            self.assertTrue(res["ok"], f"HTTP OK request failed: {res}")
            rv = res["vars"]
            self.assertTrue(rv["HTTP_OK"])
            self.assertEqual(rv["HTTP_STATUS"], 200)
            self.assertIn("APPROVED", rv["HTTP_BODY"])
            self.assertEqual(rv["HTTP_JSON_STATUS"], "APPROVED")
            self.assertEqual(rv["HTTP_JSON_DATA_CIF"], "001234")
            self.assertEqual(rv["HTTP_HDR_X_REQ_ECHO"], "TRC-7788")
            self.assertEqual(rv["LIM"], 9500000)
            self.assertEqual(captured["headers"]["x-app-source"], "PROFILE_SRC")
            self.assertEqual(captured["headers"]["x-override-me"], "FROM_CARD")
            self.assertEqual(captured["headers"]["x-custom-card"], "TRC-7788")
            self.assertEqual(captured["headers"]["authorization"], "Bearer SUPER_SECRET_JWT_999")

            masked = integ.mask_sensitive_headers({"Authorization": "Bearer SUPER_SECRET_JWT_999", "X-Api-Key": "k123", "Accept": "*/*"})
            self.assertIn("*", masked["Authorization"])
            self.assertNotIn("SUPER_SECRET_JWT_999", masked["Authorization"])
            self.assertIn("*", masked["X-Api-Key"])
            self.assertEqual(masked["Accept"], "*/*")

            res_err = integ.execute_http_request({
                "profile": "CBS_API", "method": "POST", "url": "/bad", "body": "{}",
            }, {}, auth_vault=auth_vault)
            self.assertFalse(res_err["ok"])
            rve = res_err["vars"]
            self.assertFalse(rve["HTTP_OK"])
            self.assertEqual(rve["HTTP_STATUS"], 401)
            self.assertEqual(rve["HTTP_JSON_CODE"], "E401")
            self.assertIn("INVALID_TOKEN", rve["HTTP_BODY"])

            res_sec = integ.execute_http_request({"method": "GET", "url": "file:///etc/passwd"}, {})
            self.assertFalse(res_sec["ok"])
            self.assertIn("http://", res_sec["vars"]["HTTP_ERR"].lower())
        finally:
            srv.shutdown()
            srv.server_close()
            integ.BASE_DIR = orig_base
            os.chdir(orig_cwd)
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def test_v22_9_mft_sftp_send_wait_wildcard_stability_and_security(self):
        class _FakeSftpTransport:
            def __init__(self):
                self.uploaded = []
                self.deleted = []
                self.moved = []
                self.poll_count = 0
                self.remote_files = {
                    "/ifs/out": [
                        {"name": "RESP_001_OLD.xml", "size": 50},
                    ]
                }
                self.file_contents = {
                    "/ifs/out/RESP_001_OLD.xml": b"<Resp><Status>OLD</Status></Resp>",
                    "/ifs/out/RESP_001_NEW.xml": b"<Resp><Status>SUCCESS</Status><Batch>B99</Batch></Resp>",
                }

            def upload(self, local_path, remote_dir):
                self.uploaded.append((local_path, remote_dir))
                return os.path.basename(local_path)

            def list_dir(self, remote_dir):
                self.poll_count += 1
                if self.poll_count == 1:
                    return list(self.remote_files.get(remote_dir, []))
                if self.poll_count == 2:
                    return [
                        {"name": "RESP_001_OLD.xml", "size": 50},
                        {"name": "RESP_001_NEW.xml", "size": 12},
                    ]
                full_sz = len(self.file_contents["/ifs/out/RESP_001_NEW.xml"])
                return [
                    {"name": "RESP_001_OLD.xml", "size": 50},
                    {"name": "RESP_001_NEW.xml", "size": full_sz},
                ]

            def download(self, remote_dir, filename, local_path):
                data = self.file_contents[f"{remote_dir.rstrip('/')}/{filename}"]
                with open(local_path, "wb") as f:
                    f.write(data)

            def delete(self, remote_dir, filename):
                self.deleted.append(f"{remote_dir.rstrip('/')}/{filename}")

            def move(self, remote_dir, filename, move_dir):
                self.moved.append((f"{remote_dir.rstrip('/')}/{filename}", f"{move_dir.rstrip('/')}/{filename}"))

        tmp_dir = tempfile.mkdtemp(prefix="rpa_v229_mft_")
        try:
            in_file = os.path.join(tmp_dir, "PAY_001.txt")
            with open(in_file, "w", encoding="utf-8") as f:
                f.write("HDR|001|500000\n")
            out_dir = os.path.join(tmp_dir, "mft_downloads")

            tr = _FakeSftpTransport()
            res = integ.execute_mft_sftp({
                "mode": "send_wait",
                "host": "10.20.30.40",
                "port": "22",
                "local_in": in_file,
                "remote_in_dir": "/ifs/in",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "RESP_[BATCH]*.xml",
                "only_newer": "yes",
                "poll_interval": "0.1",
                "wait_timeout": "5",
                "local_out_dir": out_dir,
                "after_download": "move",
                "move_dir": "/ifs/archive",
                "read_as": "xml",
            }, {"BATCH": "001"}, transport_override=tr)

            self.assertTrue(res["ok"], f"MFT failed: {res}")
            rv = res["vars"]
            self.assertTrue(rv["MFT_OK"])
            self.assertEqual(rv["MFT_UPLOADED_FILE"], "PAY_001.txt")
            self.assertEqual(rv["MFT_OUT_NAME"], "RESP_001_NEW.xml")
            self.assertTrue(os.path.isfile(rv["MFT_OUT_FILE"]))
            self.assertEqual(rv["MFT_XML_STATUS"], "SUCCESS")
            self.assertEqual(rv["MFT_XML_BATCH"], "B99")
            self.assertGreaterEqual(tr.poll_count, 4)
            self.assertEqual(tr.moved, [("/ifs/out/RESP_001_NEW.xml", "/ifs/archive/RESP_001_NEW.xml")])

            # Strict local_out_dir path confinement (traversal stripped/confined to basename inside local_out_dir)
            safe_p1, clean1 = integ._safe_local_dest(out_dir, "../../etc/passwd")
            self.assertEqual(clean1, "passwd")
            self.assertTrue(safe_p1.startswith(os.path.abspath(out_dir) + os.sep))
            with self.assertRaises(ValueError):
                integ._safe_local_dest(out_dir, "..")

            tr_up = _FakeSftpTransport()
            res_up = integ.execute_mft_sftp({
                "mode": "upload", "host": "10.20.30.40", "local_in": in_file, "remote_in_dir": "/ifs/in",
            }, {}, transport_override=tr_up)
            self.assertTrue(res_up["ok"])
            self.assertEqual(res_up["vars"]["MFT_UPLOADED_FILE"], "PAY_001.txt")
            self.assertEqual(len(tr_up.uploaded), 1)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def test_v22_9_connection_profiles_crud_and_studio_api_endpoints(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading, urllib.request

        class _TargetApi(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return
            def do_GET(self):
                body = json.dumps({"ok": True, "echo_hdr": self.headers.get("X-Test-Hdr", "")}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        tgt = ThreadingHTTPServer(("127.0.0.1", 0), _TargetApi)
        tgt_port = tgt.server_address[1]
        th_tgt = threading.Thread(target=tgt.serve_forever, daemon=True)
        th_tgt.start()

        studio_srv = ThreadingHTTPServer(("127.0.0.1", 0), studio.StudioHandler)
        st_port = studio_srv.server_address[1]
        th_st = threading.Thread(target=studio_srv.serve_forever, daemon=True)
        th_st.start()

        tmp_dir = tempfile.mkdtemp(prefix="rpa_v229_api_")
        orig_cwd = os.getcwd()
        orig_base = integ.BASE_DIR
        try:
            os.chdir(tmp_dir)
            integ.BASE_DIR = tmp_dir
            base = f"http://127.0.0.1:{st_port}"

            def _req(path, payload=None):
                data = json.dumps(payload).encode("utf-8") if payload is not None else None
                req = urllib.request.Request(
                    base + path,
                    data=data,
                    headers={"Content-Type": "application/json"} if data is not None else {},
                    method="POST" if data is not None else "GET",
                )
                with urllib.request.urlopen(req, timeout=5) as r:
                    return json.loads(r.read().decode("utf-8"))

            r_save = _req("/api/connections/save", {
                "alias": "TEST_API",
                "kind": "http",
                "base_url": f"http://127.0.0.1:{tgt_port}",
                "default_headers": [{"key": "X-Test-Hdr", "value": "FROM_STUDIO_PROFILE"}],
            })
            self.assertEqual(r_save["status"], "OK")

            r_list = _req("/api/connections/list")
            self.assertEqual(r_list["status"], "OK")
            self.assertEqual(len(r_list["profiles"]), 1)
            self.assertEqual(r_list["profiles"][0]["alias"], "TEST_API")

            r_tst = _req("/api/connections/test", {"alias": "TEST_API"})
            self.assertTrue(r_tst["ok"])

            r_step = _req("/api/integration/test_step", {
                "step": {"type": "http_req", "profile": "TEST_API", "method": "GET", "url": "/ping"},
                "sample_vars": {},
            })
            self.assertTrue(r_step["ok"])
            self.assertEqual(r_step["status_code"], 200)
            self.assertEqual(r_step["vars"]["HTTP_JSON_ECHO_HDR"], "FROM_STUDIO_PROFILE")
            dbg_vars = studio.read_debug_vars()
            self.assertEqual(str(dbg_vars.get("HTTP_STATUS")), "200")
            self.assertEqual(dbg_vars.get("HTTP_JSON_ECHO_HDR"), "FROM_STUDIO_PROFILE")

            r_del = _req("/api/connections/delete", {"alias": "TEST_API"})
            self.assertEqual(r_del["status"], "OK")
            self.assertEqual(len(_req("/api/connections/list")["profiles"]), 0)
        finally:
            studio_srv.shutdown()
            studio_srv.server_close()
            tgt.shutdown()
            tgt.server_close()
            integ.BASE_DIR = orig_base
            os.chdir(orig_cwd)
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def test_v22_9_studio_ui_integration_cards_headers_and_js_runtime(self):
        html = ui_mod.HTML_APP
        self.assertIn('id="asub-btn-connections"', html)
        self.assertIn('id="asset-sub-connections"', html)
        self.assertIn('id="conn-prof-modal"', html)
        self.assertIn('id="integ-test-modal"', html)
        self.assertIn("5. Integration", html)
        self.assertIn("addConnDefaultHeaderRow", html)
        self.assertIn("runIntegrationTestStep", html)
        self.assertIn("openIntegTestResultModal", html)
        self.assertIn("Copyright &copy; Hendrawan CBS 2026.", html)

        m_badge = re.search(r"function getUnifiedStepBadgeAndSummary\s*\([^)]*\)\s*\{", html)
        m_switch = re.search(r"function switchStepUnifiedMode\s*\([^)]*\)\s*\{", html)
        self.assertIsNotNone(m_badge)
        self.assertIsNotNone(m_switch)

        def _extract(start_idx):
            depth, i, in_str, esc = 0, start_idx, None, False
            while i < len(html):
                ch = html[i]
                if in_str:
                    if esc: esc = False
                    elif ch == "\\": esc = True
                    elif ch == in_str: in_str = None
                else:
                    if ch in ('"', "'", "`"): in_str = ch
                    elif ch == "{": depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            return html[start_idx:i+1]
                i += 1
            raise AssertionError("Unclosed JS function")

        harness = f"""
        const CMD_TITLES = {{}};
        {_extract(m_badge.start())}
        {_extract(m_switch.start())}

        const bt = getUnifiedStepBadgeAndSummary({{ type: "tcp_send", host: "10.1.1.1", port: "8583", framing: "raw" }});
        if (bt.title !== "TCP Send" || !bt.summary.includes("10.1.1.1:8583")) throw new Error("Bad tcp_send badge: " + JSON.stringify(bt));

        const bh = getUnifiedStepBadgeAndSummary({{ type: "http_req", method: "POST", url: "/api/cif", headers: [{{key: "Content-Type", value: "application/json"}}, {{key: "X-Key", value: "1"}}] }});
        if (bh.title !== "HTTP Request" || bh.modeChip !== "POST" || !bh.summary.includes("2 hdr")) throw new Error("Bad http_req badge: " + JSON.stringify(bh));

        const bm = getUnifiedStepBadgeAndSummary({{ type: "mft_sftp", mode: "send_wait", wait_pattern: "RESP_*.xml" }});
        if (bm.title !== "MFT / SFTP" || bm.modeChip !== "Send & Wait" || !bm.summary.includes("RESP_*.xml")) throw new Error("Bad mft_sftp badge: " + JSON.stringify(bm));

        const sm = {{ type: "mft_sftp", mode: "send_wait" }};
        switchStepUnifiedMode(sm, "mft", "upload");
        if (sm.mode !== "upload") throw new Error("mft->upload failed");
        switchStepUnifiedMode(sm, "mft", "wait_download");
        if (sm.mode !== "wait_download") throw new Error("mft->wait_download failed");

        console.log("JS_V229_INTEG_OK");
        """
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, f"Node v22.9 harness failed:\n{res.stderr}")
        self.assertIn("JS_V229_INTEG_OK", res.stdout)


class Test52V2210TcpStrictConnectionAndEmptyReplyGuard(unittest.TestCase):
    """v22.10 Final: TCP empty response (0 bytes / EOF) and immediate peer drop MUST fail cleanly (TCP_OK=False, clear TCP_ERR) instead of false-positive success."""

    def test_v22_10_tcp_immediate_drop_and_empty_reply_must_fail(self):
        import socket, threading

        def _start_drop_server(n_accepts=4):
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("127.0.0.1", 0))
            port = srv.getsockname()[1]
            srv.listen(8)

            def _serve():
                try:
                    for _ in range(n_accepts):
                        conn, _ = srv.accept()
                        # Immediately close socket (FIN / 0 bytes) — simulates rejected simulator/firewall drop
                        conn.close()
                finally:
                    srv.close()

            th = threading.Thread(target=_serve, daemon=True)
            th.start()
            return port, th

        drop_port, th_drop = _start_drop_server(4)

        # 1. Raw free text expecting reply -> 0 bytes EOF MUST fail (TCP_OK=False)
        res_raw = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(drop_port),
            "payload": "<Ping/>", "framing": "raw", "expect_reply": "yes", "timeout": "3",
        }, {})
        self.assertFalse(res_raw["ok"])
        self.assertFalse(res_raw["vars"]["TCP_OK"])
        self.assertEqual(res_raw["vars"]["TCP_LEN"], 0)
        err_low = str(res_raw["vars"]["TCP_ERR"]).lower()
        self.assertTrue(
            any(k in err_low for k in ("0 bytes", "reset", "diputus", "broken pipe")),
            f"Unexpected TCP_ERR: {res_raw['vars']['TCP_ERR']}",
        )

        # 2. len2_be framing expecting reply -> 0 bytes EOF MUST fail
        res_l2 = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(drop_port),
            "payload": "0200ISO", "framing": "len2_be", "expect_reply": "yes", "timeout": "3",
        }, {})
        self.assertFalse(res_l2["ok"])
        self.assertFalse(res_l2["vars"]["TCP_OK"])
        self.assertTrue(bool(res_l2["vars"]["TCP_ERR"]))

        # 3. len4_ascii framing expecting reply -> 0 bytes EOF MUST fail
        res_l4 = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(drop_port),
            "payload": "0200ISO", "framing": "len4_ascii", "expect_reply": "yes", "timeout": "3",
        }, {})
        self.assertFalse(res_l4["ok"])
        self.assertFalse(res_l4["vars"]["TCP_OK"])
        self.assertTrue(bool(res_l4["vars"]["TCP_ERR"]))

        # 4. test_connection_profile on immediate-drop TCP listener MUST fail
        res_test_drop = integ.test_connection_profile({
            "alias": "DROP_SIM", "kind": "tcp", "host": "127.0.0.1", "port": str(drop_port),
        })
        self.assertFalse(res_test_drop["ok"])
        self.assertIn("gagal", res_test_drop["msg"].lower())
        th_drop.join(timeout=2)

        # 5. Genuinely open TCP listener (keeps session alive waiting for payload) -> test_connection_profile MUST succeed
        hold_evt = threading.Event()
        srv_ok = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv_ok.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv_ok.bind(("127.0.0.1", 0))
        ok_port = srv_ok.getsockname()[1]
        srv_ok.listen(4)

        def _serve_hold():
            try:
                for _ in range(2):
                    conn, _ = srv_ok.accept()
                    try:
                        conn.settimeout(1.5)
                        try:
                            conn.recv(1024)
                        except Exception:
                            pass
                        hold_evt.wait(0.6)
                    finally:
                        conn.close()
            finally:
                srv_ok.close()

        th_ok = threading.Thread(target=_serve_hold, daemon=True)
        th_ok.start()
        try:
            res_test_ok = integ.test_connection_profile({
                "alias": "ALIVE_SIM", "kind": "tcp", "host": "127.0.0.1", "port": str(ok_port),
            })
            self.assertTrue(res_test_ok["ok"], f"Alive TCP listener should succeed: {res_test_ok}")
            self.assertIn("aktif", res_test_ok["msg"].lower())

            # Fire-and-forget (expect_reply=no) on alive listener still succeeds with 0 reply bytes
            res_ff = integ.execute_tcp_send({
                "host": "127.0.0.1", "port": str(ok_port),
                "payload": "FIRE_ONLY", "framing": "raw", "expect_reply": "no", "timeout": "3",
            }, {})
            self.assertTrue(res_ff["ok"])
            self.assertTrue(res_ff["vars"]["TCP_OK"])
        finally:
            hold_evt.set()
            th_ok.join(timeout=2)

        # 6. Refused / closed port MUST fail with TCP_OK=False and non-empty TCP_ERR
        tmp_s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tmp_s.bind(("127.0.0.1", 0))
        closed_port = tmp_s.getsockname()[1]
        tmp_s.close()
        res_refused = integ.execute_tcp_send({
            "host": "127.0.0.1", "port": str(closed_port),
            "payload": "TEST", "framing": "raw", "timeout": "2",
        }, {})
        self.assertFalse(res_refused["ok"])
        self.assertFalse(res_refused["vars"]["TCP_OK"])
        self.assertTrue(bool(res_refused["vars"]["TCP_ERR"]))


class Test53V2211VisualExtractAndNo5250Execution(unittest.TestCase):
    """v22.11: 7-mode Visual Extract Builder, Visual Pick & Extract UI gate, and emulator-free non-5250 execution."""

    def test_v22_11_all_seven_extract_modes_and_dsl_roundtrip(self):
        import rpa_integrations as integ

        # 1. Fixed Pos (line & stream + raw) + Between + Split + Regex
        fixed_text = (
            "0210F238400108A0800000000000040000000012345678901234567890123400APPROVED  \n"
            "CUST=BUDI SANTOSO|CIF=00099123|SALDO=5500000\n"
            "HDR;VAL_A;VAL_B;FINAL_OK\n"
        )
        spec_txt = "\n".join([
            "ISO_MTI = pos:1,1,4",
            "ISO_RC = pos:1,63,2",
            "ISO_STAT_RAW = pos:1,65,10,raw",
            "STREAM_MTI = pos:0,1,4",
            "NAMA = between:CUST=| |",
            "CIF_NO = between:CIF=| |",
            "COL_SEMI = split:SEMI|last|3",
            "COL_PIPE = split:PIPE|2|2",
            "SALDO_RE = regex:SALDO=(\\d+)",
            "LEGACY_SL = slice:1,4",
            "LEGACY_LN = line:3",
        ]).replace("CUST=| |", "CUST=||").replace("CIF=| |", "CIF=||")
        ext_txt = integ.apply_custom_extracts(fixed_text, spec_txt, vars_dict={"TAG": "CIF"})
        self.assertEqual(ext_txt["ISO_MTI"], "0210")
        self.assertEqual(ext_txt["ISO_RC"], "00")
        self.assertEqual(ext_txt["ISO_STAT_RAW"], "APPROVED  ")
        self.assertEqual(ext_txt["STREAM_MTI"], "0210")
        self.assertEqual(ext_txt["NAMA"], "BUDI SANTOSO")
        self.assertEqual(ext_txt["CIF_NO"], "00099123")
        self.assertEqual(ext_txt["COL_SEMI"], "FINAL_OK")
        self.assertEqual(ext_txt["COL_PIPE"], "CIF=00099123")
        self.assertEqual(ext_txt["SALDO_RE"], "5500000")
        self.assertEqual(ext_txt["LEGACY_SL"], "0210")
        self.assertEqual(ext_txt["LEGACY_LN"], "HDR;VAL_A;VAL_B;FINAL_OK")

        # 2. JSON Field, Array [*], #count, and JSON Array Find Where (with [VAR] + root $)
        json_text = json.dumps({
            "rc": "00",
            "accounts": [
                {"id": "101", "type": "TABUNGAN", "balance": 1250000},
                {"id": "202", "type": "GIRO", "balance": 98750000},
                {"id": "303", "type": "DEPOSITO", "balance": 50000000},
            ],
        })
        spec_json = "\n".join([
            "RC = json:rc",
            "ACC_CNT = json:accounts#count",
            "ALL_IDS = json:accounts[*].id",
            "GIRO_BAL = json_find:accounts|type|eq|[TARGET_TYPE]|balance",
            "BIG_ID = json_find:accounts|balance|gt|60000000|id",
        ])
        ext_json = integ.apply_custom_extracts(json_text, spec_json, vars_dict={"TARGET_TYPE": "GIRO"})
        self.assertEqual(ext_json["RC"], "00")
        self.assertEqual(ext_json["ACC_CNT"], 3)
        self.assertEqual(ext_json["ALL_IDS"], "101, 202, 303")
        self.assertEqual(ext_json["GIRO_BAL"], 98750000)
        self.assertEqual(ext_json["BIG_ID"], "202")

        # Root JSON array with $
        root_arr = json.dumps([{"code": "A1", "name": "Alpha"}, {"code": "B2", "name": "Beta"}])
        ext_root = integ.apply_custom_extracts(root_arr, "FOUND_NM = json_find:$|code|eq|B2|name")
        self.assertEqual(ext_root["FOUND_NM"], "Beta")

        # 3. XML Tag with #1, #2, #last, #count, #all and TCP fragment prefix
        xml_frag = "HDR001<Resp><Item><Code>A10</Code></Item><Item><Code>B20</Code></Item><Item><Code>C30</Code></Item></Resp>"
        spec_xml = "C1 = xml:Code#1\nC2 = xml:Code#2\nCL = xml:Code#last\nCC = xml:Code#count\nCA = xml:Code#all"
        ext_xml = integ.apply_custom_extracts(xml_frag, spec_xml)
        self.assertEqual(ext_xml["C1"], "A10")
        self.assertEqual(ext_xml["C2"], "B20")
        self.assertEqual(ext_xml["CL"], "C30")
        self.assertEqual(ext_xml["CC"], 3)
        self.assertEqual(ext_xml["CA"], "A10, B20, C30")

        # 4. DSL round-trip preserves multi-line extract & assigned variable detection
        cfg_in = {
            "name": "ExtRoundtrip",
            "headers": {"mode": "none", "session": "A"},
            "setup": [{
                "type": "http_req",
                "method": "GET",
                "url": "http://127.0.0.1/test",
                "extract": "GIRO_BAL = json_find:accounts|type|eq|GIRO|balance\nCOL_SEMI = split:SEMI|last|3",
            }],
            "loop": [], "end": [], "on_error": [], "subs": {}, "tables": [],
        }
        dsl_txt = core.serialize_config(cfg_in)
        reparsed = core.parse_config(dsl_txt)
        ex_after = reparsed["setup"][0]["extract"]
        self.assertIn("GIRO_BAL = json_find:accounts|type|eq|GIRO|balance", ex_after)
        self.assertIn("COL_SEMI = split:SEMI|last|3", ex_after)
        _req, _tbls, assigned = core.extract_ast_variables(reparsed)
        self.assertIn("GIRO_BAL", assigned)
        self.assertIn("COL_SEMI", assigned)

    def test_v22_11_workflow_requires_5250_detection(self):
        # Pure integration / logic workflow -> False
        c_integ = core.parse_config(
            "mode: none\nsession: A\n[SETUP]\n"
            'http_req: method=GET | url="http://127.0.0.1/ping"\n'
            'if: [HTTP_OK] == True {\n    log: OK\n}\n'
        )
        self.assertFalse(core.workflow_requires_5250(c_integ))

        # Disabled 5250 step -> still False
        c_dis = core.parse_config("mode: none\nsession: A\n[SETUP]\n#DISABLED# press: ENTER\nlog: only_log\n")
        self.assertFalse(core.workflow_requires_5250(c_dis))

        # Unused [SUB] with 5250 step (not called) -> False
        c_unused_sub = core.parse_config(
            "mode: none\nsession: A\n"
            "[SUB: LOGIN_5250]\npress: ENTER\n[END_SUB]\n"
            "[SETUP]\nlog: standalone\n"
        )
        self.assertFalse(core.workflow_requires_5250(c_unused_sub))

        # Called [SUB] containing 5250 step -> True
        c_called_sub = core.parse_config(
            "mode: none\nsession: A\n"
            "[SUB: LOGIN_5250]\npress: ENTER\n[END_SUB]\n"
            "[SETUP]\ncall: LOGIN_5250\n"
        )
        self.assertTrue(core.workflow_requires_5250(c_called_sub))

        # Screen condition exists("MENU") inside IF -> True
        c_cond = core.parse_config('mode: none\nsession: A\n[SETUP]\nif: exists("MENU") {\n    log: yes\n}\n')
        self.assertTrue(core.workflow_requires_5250(c_cond))

        # mode: none ignores [LOOP] 5250 steps; mode: excel checks [LOOP]
        c_loop_none = core.parse_config("mode: none\nsession: A\n[SETUP]\nlog: hi\n[LOOP]\npress: ENTER\n")
        self.assertFalse(core.workflow_requires_5250(c_loop_none))
        c_loop_xl = core.parse_config("mode: excel\nsession: A\n[SETUP]\nlog: hi\n[LOOP]\npress: ENTER\n")
        self.assertTrue(core.workflow_requires_5250(c_loop_xl))

    def test_v22_11_non_5250_engine_run_and_preflight_without_emulator(self):
        from http.server import BaseHTTPRequestHandler, HTTPServer
        import threading

        payload = json.dumps({"rc": "00", "accounts": [{"type": "GIRO", "balance": 777000}]})

        class _H(BaseHTTPRequestHandler):
            def do_GET(self):
                b = payload.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), _H)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            cfg_text = (
                "mode: none\nsession: A\nauto_close: yes\n"
                "[SETUP]\n"
                f'http_req: method=GET | url="http://127.0.0.1:{port}/inquiry" | extract="GIRO_BAL = json_find:accounts|type|eq|GIRO|balance"\n'
                'if: [HTTP_OK] == True {\n'
                '    var: [RESULT_TAG] = "OK_" + str([GIRO_BAL])\n'
                '}\n'
            )
            # 1. Preflight MUST pass even if PS_LIST_SESSIONS_SCRIPT would fail / no emulator open
            orig_run_ps = studio.run_ps_json
            ps_called = []
            try:
                def _boom_ps(*a, **k):
                    ps_called.append(True)
                    return {"status": "ERROR", "msg": "No emulator"}
                studio.run_ps_json = _boom_ps
                pf = studio.run_full_preflight_gate(cfg_text, {}, check_session=True)
            finally:
                studio.run_ps_json = orig_run_ps
            self.assertTrue(pf["ok"], f"Non-5250 preflight should pass without emulator: {pf}")
            self.assertEqual(ps_called, [], "Preflight must NOT invoke PS_LIST_SESSIONS_SCRIPT for non-5250 workflow")

            # 2. MultiJobManager infers session NONE (non-exclusive)
            mgr = studio.MultiJobManager()
            _nm, sess, _md = mgr._infer_job_meta({"name": "PureAPI", "config_text": cfg_text, "overrides": {}})
            self.assertEqual(sess, "NONE")
            self.assertFalse(mgr.is_session_busy("NONE"))

            # 3. RPAEngine.run() executes end-to-end without EVER calling bridge.start()
            cfg_obj = core.parse_config(cfg_text, name="PureHttpRun")
            eng = engine.RPAEngine(cfg_obj)
            eng.bridge.start = mock.MagicMock(side_effect=AssertionError("bridge.start() must NOT be called!"))
            eng.bridge.close_session = mock.MagicMock(side_effect=AssertionError("bridge.close_session() must NOT be called!"))
            rc = eng.run()
            self.assertEqual(rc, 0)
            self.assertFalse(eng.bridge.connected)
            self.assertEqual(eng.vars.get("GIRO_BAL"), 777000)
            self.assertEqual(eng.vars.get("RESULT_TAG"), "OK_777000")
            eng.bridge.start.assert_not_called()
            eng.bridge.close_session.assert_not_called()
        finally:
            srv.shutdown()
            srv.server_close()
            th.join(timeout=2)

    def test_v22_11_js_extract_builder_roundtrip_and_visual_picker_ui_gate(self):
        import studio_ui as ui

        html = ui.HTML_APP
        # Required UI hooks present
        for tok in (
            'id="it-tab-resp"',
            'id="it-tab-pick"',
            'id="vp-sub-json"',
            'id="vp-sub-xml"',
            'id="vp-sub-pos"',
            'function parseExtractRulesToList',
            'function serializeExtractRulesList',
            'function renderExtractBuilderHTML',
            'function renderJsonVisualPicker',
            'function renderXmlVisualPicker',
            'function renderPosRulerVisualPicker',
            'function stepsRequire5250JS',
        ):
            self.assertIn(tok, html, f"Missing v22.11 UI symbol: {tok}")

        # Zero version strings in visible UI (outside style/script/comments)
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I), "Visible HTML UI must NOT show version numbers")
        self.assertIn("Copyright", vis)
        self.assertIn("Hendrawan CBS 2026", vis)

        # Verify JS parser/serializer roundtrip using Node.js (if available)
        if shutil.which("node"):
            m1 = re.search(r"const EXTRACT_MODE_OPTS = \[.*?\];", html, re.S)
            m2 = re.search(r"function parseExtractRulesToList\(specStr\) \{.*?\n\}\n\nfunction serializeExtractRulesList\(list\) \{.*?\n\}", html, re.S)
            self.assertIsNotNone(m1)
            self.assertIsNotNone(m2)
            js_test = (
                m1.group(0) + "\n" + m2.group(0) + "\n"
                + r"""
                const sample = [
                  'ISO_RC = pos:1,63,2',
                  'XML_CD = xml:ResponseCode#2',
                  'JSON_RC = json:data.rc',
                  'GIRO_BAL = json_find:accounts|type|eq|GIRO|balance',
                  'BTW_VAL = between:RC=||',
                  'SPL_VAL = split:SEMI|last|3',
                  'RE_VAL = regex:ID=(\\d+)',
                  'LEG_SL = slice:1,4'
                ].join('\n');
                const parsed = parseExtractRulesToList(sample);
                if (parsed.length !== 8) throw new Error('Expected 8 rules, got ' + parsed.length);
                if (parsed[3].mode !== 'json_find' || parsed[3].retKey !== 'balance') throw new Error('json_find parse fail');
                if (parsed[7].mode !== 'pos' || parsed[7].line !== '0' || parsed[7].len !== '4') throw new Error('legacy slice conversion fail');
                const ser = serializeExtractRulesList(parsed);
                const reparsed = parseExtractRulesToList(ser);
                if (reparsed.length !== 8) throw new Error('Roundtrip length mismatch');
                console.log('JS_EXTRACT_OK:' + reparsed.length);
                """
            )
            res = subprocess.run(["node", "-e", js_test], capture_output=True, text=True, timeout=10)
            self.assertEqual(res.returncode, 0, f"Node JS extract test failed: {res.stderr}")
            self.assertIn("JS_EXTRACT_OK:8", res.stdout)


class Test54V2212LargeTextRulerAndStreamlinedDropdown(unittest.TestCase):
    """v22.12 Final: 10,000+ char Fixed-Width Text Ruler (Wrap-100, Find & Jump, Auto-Scan, Space Dots) & streamlined 4-option Extract dropdown."""

    def test_v22_12_extract_pos_beyond_10000_chars(self):
        # Simulate 12,500-char banking fixed-width payload across 15 lines with sparse data
        lines = [(" " * 120) for _ in range(12)]
        # Line 13 has 10,500 chars with dates & CIF far past column 200
        l13 = [" "] * 10500
        def put(buf, col1, text):
            for idx, ch in enumerate(text):
                buf[col1 - 1 + idx] = ch
        put(l13, 46, "19900101")
        put(l13, 5200, "CIF0098765432")
        put(l13, 10240, "APPROVED99")
        lines.append("".join(l13))
        lines.append(" " * 50 + "TRAILER_END")
        raw = "\n".join(lines)
        self.assertGreater(len(raw), 11000)

        spec = "\n".join([
            "DOB = pos:13,46,8",
            "FAR_CIF = pos:13,5200,13",
            "FAR_STATUS = pos:13,10240,10",
            "TRL = pos:14,51,11",
        ])
        out = integ.apply_custom_extracts(raw, spec)
        self.assertEqual(out["DOB"], "19900101")
        self.assertEqual(out["FAR_CIF"], "CIF0098765432")
        self.assertEqual(out["FAR_STATUS"], "APPROVED99")
        self.assertEqual(out["TRL"], "TRAILER_END")

    def test_v22_12_ruler_wrap_find_and_autoscan_12k_chars_js(self):
        import studio_ui as ui
        html = ui.HTML_APP
        for tok in (
            "function _buildWrappedRulerBlocks",
            "function _findPosMatchesInText",
            "function _scanNonEmptyFieldsInText",
            'id="vp-pos-find"',
            'id="vp-pos-scan-btn"',
            'id="vp-pos-spaces"',
            'id="vp-pos-pg-next"',
        ):
            self.assertIn(tok, html, f"Missing v22.12 ruler token: {tok}")

        if shutil.which("node"):
            m_blk = re.search(r"function _buildWrappedRulerBlocks\(.*?\n\}", html, re.S)
            m_fnd = re.search(r"function _findPosMatchesInText\(.*?\n\}", html, re.S)
            m_scn = re.search(r"function _scanNonEmptyFieldsInText\(.*?\n\}", html, re.S)
            self.assertIsNotNone(m_blk)
            self.assertIsNotNone(m_fnd)
            self.assertIsNotNone(m_scn)
            js_code = (
                m_blk.group(0) + "\n" + m_fnd.group(0) + "\n" + m_scn.group(0) + "\n"
                + r"""
                const pad = n => " ".repeat(n);
                const line13 = pad(45) + "19900101" + pad(4947) + "CIF_MID_5001" + pad(4988) + "19900101" + pad(200);
                const lines = Array(12).fill(pad(80)).concat([line13, pad(30) + "TAIL_OK"]);
                const raw = lines.join("\n");
                if (raw.length < 10500) throw new Error("Raw too short: " + raw.length);

                const blocks = _buildWrappedRulerBlocks(raw, lines, "line", 100);
                // Line 13 is >10,200 chars -> must produce >100 wrapped blocks without truncating at 200!
                const l13Blocks = blocks.filter(b => b.line === 13);
                if (l13Blocks.length < 102) throw new Error("Line 13 truncated! blocks=" + l13Blocks.length);
                const lastL13 = l13Blocks[l13Blocks.length - 1];
                if (lastL13.startCol < 10000) throw new Error("Expected col >= 10000, got " + lastL13.startCol);

                // Find & Jump must locate BOTH occurrences of 19900101 (col 46 and col 10001)
                const matches = _findPosMatchesInText(raw, lines, "line", "19900101");
                if (matches.length !== 2) throw new Error("Expected 2 matches, got " + matches.length);
                if (matches[0].line !== 13 || matches[0].start !== 46) throw new Error("Match 1 wrong: " + JSON.stringify(matches[0]));
                if (matches[1].line !== 13 || matches[1].start !== 10001) throw new Error("Match 2 wrong: " + JSON.stringify(matches[1]));

                // Auto-Scan Non-Empty Fields must skip blank space ocean & find all 4 non-empty blocks
                const scanned = _scanNonEmptyFieldsInText(raw, lines, "line");
                if (scanned.length !== 4) throw new Error("Expected 4 non-empty fields, got " + scanned.length);
                if (scanned[1].sample !== "CIF_MID_5001" || scanned[1].start !== 5001) throw new Error("Scan mid wrong: " + JSON.stringify(scanned[1]));

                // Stream mode blocks should cover entire 11k+ stream
                const sBlocks = _buildWrappedRulerBlocks(raw, lines, "stream", 100);
                if (sBlocks.length < 110) throw new Error("Stream blocks truncated: " + sBlocks.length);

                console.log("JS_RULER_12K_OK:" + l13Blocks.length + ":" + matches[1].start);
                """
            )
            res = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, timeout=10)
            self.assertEqual(res.returncode, 0, f"Node 12k ruler test failed: {res.stderr}")
            self.assertIn("JS_RULER_12K_OK:", res.stdout)

    def test_v22_12_streamlined_extract_dropdown_and_legacy_compat(self):
        import studio_ui as ui
        html = ui.HTML_APP
        m_opts = re.search(r"const EXTRACT_MODE_OPTS = \[.*?\];", html, re.S)
        self.assertIsNotNone(m_opts)
        opts_block = m_opts.group(0)
        # Primary dropdown only keeps 4 focused options (Koordinat Text, Tag XML, Tag JSON, JSON Array Find Where)
        for keep in ('val: "pos"', 'val: "xml"', 'val: "json"', 'val: "json_find"'):
            self.assertIn(keep, opts_block)
        for removed in ('val: "between"', 'val: "split"', 'val: "regex"'):
            self.assertNotIn(removed, opts_block, f"Primary dropdown should not show {removed}")
        # Legacy labels still supported if old script is loaded
        self.assertIn("EXTRACT_LEGACY_LABELS", html)
        # Zero version numbers visible in UI
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Hendrawan CBS 2026", vis)


class Test55V2213SftpListingTraceLightModeAndExtractFix(unittest.TestCase):
    """v22.13 Final: Resilient SFTP ls -la + ls -1 fallback, MFT step trace logs, Light Mode & Debug Vars Inspector, Extract Rules anti-vanish/anti-clip, and conditional MFT Extract panel."""

    def test_v22_13_sftp_resilient_ls_la_and_ls_1_fallback(self):
        # 1. Multi-format ls -la / LIST parsing: 10/11-char ACL (+/@/.), spaced AD/IFS groups, ISO date, day-first date, DOS FTP, symlinks, ANSI escapes
        mixed_ls = "\n".join([
            "Connected to 10.20.2.10.",
            "sftp> cd \"/home/ifs/out\"",
            "Changing to: /home/ifs/out",
            "sftp> ls -la",
            "total 64",
            "drwxr-xr-x+  2 IFSUSER  DOMAIN\\Domain Users   4096 Apr 12 09:00 .",
            "drwxr-xr-x.  4 root     root                  4096 Apr 12 09:00 ..",
            "drwxr-xr-x   2 IFSUSER  IFSGRP                4096 Apr 12 09:00 archive",
            "-rw-r--r--+  1 IFSUSER  DOMAIN\\Domain Users   1234 Apr 12 09:30 test.txt",
            "-rw-r--r--@  1 1001     2002                  2048 2026-04-12 10:15:22 iso_report.xml",
            "-rw-rw-r--.  1 QSECOFR  *NONE                  512 12 Apr 2026 ibmi_dayfirst.csv",
            "lrwxrwxrwx   1 ops      ops                     18 Apr 12 09:45 link_out.json -> /tmp/real.json",
            "04-12-26  09:30AM       <DIR>          SUBDIR",
            "04-12-26  09:35AM                4096 dos_ftp_out.txt",
            "\x1b[32m-rw-r--r--   1 user     grp                    999 Apr 12 2026 ansi_clean.txt\x1b[0m",
        ])
        parsed = integ._parse_ls_la_entries(mixed_ls)
        names = [e["name"] for e in parsed]
        self.assertEqual(
            names,
            ["test.txt", "iso_report.xml", "ibmi_dayfirst.csv", "link_out.json", "dos_ftp_out.txt", "ansi_clean.txt"],
        )
        by_name = {e["name"]: e for e in parsed}
        self.assertEqual(by_name["test.txt"]["size"], 1234)
        self.assertEqual(by_name["iso_report.xml"]["size"], 2048)
        self.assertEqual(by_name["dos_ftp_out.txt"]["size"], 4096)

        # 2. _parse_ls_1_entries fallback parser
        raw_ls1 = "\n".join([
            "sftp> cd \"/home/ifs/out\"",
            "sftp> ls -1",
            ".",
            "..",
            "subdir/",
            "test.txt",
            "/home/ifs/out/RESP_001.xml",
            "sftp> bye",
        ])
        p1 = integ._parse_ls_1_entries(raw_ls1)
        self.assertEqual([e["name"] for e in p1], ["test.txt", "RESP_001.xml"])
        self.assertEqual(p1[0]["size"], -1)

        # 3. OpenSshSftpTransport.list_dir automatically falls back to `ls -1` when `ls -la` yields 0 parsed entries
        tr = integ.OpenSshSftpTransport("10.20.2.10", 22, "IFSUSER", password="secret", sftp_bin="/usr/bin/true")
        calls = []

        def _fake_batch(cmds):
            calls.append(list(cmds))
            if "ls -la" in cmds:
                return "sftp> ls -la\nCUSTOM_WEIRD_FORMAT_LINE test.txt\n"
            if "ls -1" in cmds:
                return "sftp> ls -1\ntest.txt\nRESP_OK.txt\n"
            return ""

        tr._run_batch = _fake_batch
        entries = tr.list_dir("/home/ifs/out")
        self.assertEqual(len(calls), 2, "Should invoke ls -la then fallback to ls -1")
        self.assertEqual([e["name"] for e in entries], ["test.txt", "RESP_OK.txt"])
        self.assertIn("CUSTOM_WEIRD_FORMAT_LINE", tr.last_raw_ls_sample)
        self.assertIn("ls -1", tr.last_raw_ls_sample)

    def test_v22_13_mft_step_by_step_trace_logs_and_studio_api(self):
        # Fake transport simulating ls -1 fallback (size=-1) & existing test.txt with only_newer=no
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, "mft_out")

            class _FakeMftTr:
                def __init__(self):
                    self.last_raw_ls_sample = ""
                def list_dir(self, remote_dir):
                    return [{"name": "test.txt", "size": -1, "mtime_str": "", "mtime": 0.0}]
                def download(self, remote_dir, remote_name, local_dest):
                    with open(local_dest, "w", encoding="utf-8") as fp:
                        fp.write("RC=00|STATUS=APPROVED\n")

            res = integ.execute_mft_sftp(
                {
                    "mode": "wait_download",
                    "remote_out_dir": "/home/ifs/out",
                    "wait_pattern": "test*.txt",
                    "local_out_dir": out_dir,
                    "wait_timeout": "5",
                    "poll_interval": "0.1",
                    "only_newer": "no",
                    "read_as": "text",
                },
                {},
                transport_override=_FakeMftTr(),
            )
            self.assertTrue(res["ok"], f"Expected MFT wait_download OK: {res}")
            self.assertEqual(res["vars"]["MFT_OUT_NAME"], "test.txt")
            self.assertIn("APPROVED", res["vars"]["MFT_CONTENT"])
            self.assertIsInstance(res.get("logs"), list)
            self.assertGreaterEqual(len(res["logs"]), 5)
            joined = "\n".join(res["logs"])
            self.assertIn("Scan #1", joined)
            self.assertIn("test.txt", joined)
            self.assertIn("Mengunduh", joined)

            # Timeout diagnostics should include last_raw_ls_sample when 0 files parsed
            class _EmptyTr:
                last_raw_ls_sample = "UNPARSED_SERVER_BANNER_LINE_XYZ"
                def list_dir(self, remote_dir):
                    return []

            res_tmo = integ.execute_mft_sftp(
                {
                    "mode": "wait_download",
                    "remote_out_dir": "/home/ifs/out",
                    "wait_pattern": "missing*.txt",
                    "local_out_dir": out_dir,
                    "wait_timeout": "1",
                    "poll_interval": "0.2",
                    "only_newer": "no",
                },
                {},
                transport_override=_EmptyTr(),
            )
            self.assertFalse(res_tmo["ok"])
            self.assertIn("UNPARSED_SERVER_BANNER_LINE_XYZ", res_tmo["vars"]["MFT_ERR"])
            self.assertTrue(any("UNPARSED_SERVER_BANNER_LINE_XYZ" in ln for ln in res_tmo.get("logs", [])))

        # Verify rpa_studio.py forwards `logs` and studio_ui.py renders Execution Trace panel
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rpa_studio.py"), "r", encoding="utf-8") as fp:
            studio_src = fp.read()
        self.assertIn('"logs": res.get("logs") or []', studio_src)
        import studio_ui as ui
        for tok in ('id="it-trace-wrap"', 'id="it-trace-pre"', 'id="it-trace-count"', "Execution Trace / Activity Log"):
            self.assertIn(tok, ui.HTML_APP, f"Missing Live Test Trace UI token: {tok}")

    def test_v22_13_light_mode_visibility_and_debug_vars_inspector_ui(self):
        import studio_ui as ui
        html = ui.HTML_APP
        # Debug Variable Inspector filter, count badge, theme tokens, click-to-copy, and (kosong) indicator
        for tok in (
            'id="dbg-vars-filter"',
            'id="dbg-vars-count"',
            "function renderDebugVarsTable()",
            "(kosong)",
            '[data-theme="light"] code',
        ):
            self.assertIn(tok, html, f"Missing Light Mode / Debug Vars Inspector token: {tok}")

        # Ensure renderDebugVarsTable does NOT use hardcoded invisible #fff or #6ee7b7
        m_dbg = re.search(r"function renderDebugVarsTable\(\) \{.*?\n\}", html, re.S)
        self.assertIsNotNone(m_dbg)
        dbg_fn = m_dbg.group(0)
        self.assertNotIn("color:#fff", dbg_fn)
        self.assertNotIn("color:#6ee7b7", dbg_fn)
        self.assertIn("color:var(--accent)", dbg_fn)
        self.assertIn("color:var(--text)", dbg_fn)

        # Ensure showSafetyGateModal uses CSS theme vars instead of pale dark-only hexes
        m_sg = re.search(r"function showSafetyGateModal\(.*?\n\}", html, re.S)
        self.assertIsNotNone(m_sg)
        sg_fn = m_sg.group(0)
        self.assertNotIn("#fca5a5", sg_fn)
        self.assertNotIn("#6ee7b7", sg_fn)
        self.assertNotIn("#fde68a", sg_fn)

        # Zero visible version numbers + mandatory copyright
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Copyright", vis)
        self.assertIn("Hendrawan CBS 2026", vis)

    def test_v22_13_extract_dropdown_switch_keep_row_css_grid_and_mft_hide_extract(self):
        import studio_ui as ui
        html = ui.HTML_APP

        # 1. CSS anti-clipping & 2-row cols-5 grid for JSON Array Find Where
        self.assertIn(".ex-rule-params > div { min-width: 0; }", html)
        self.assertIn(".ex-rule-params.cols-5 { grid-template-columns: repeat(3, minmax(0, 1fr)); }", html)
        self.assertIn("box-sizing: border-box", html)

        # 2. MFT card conditionally hides Extract Data Rules when Upload Only or Download File Only
        self.assertIn('const showExtract = showWait && ra !== "none";', html)
        self.assertIn('${showExtract ? renderExtractBuilderHTML(s) : ""}', html)

        # 3. Node.js runtime verification: empty xml/json/between/regex rows do NOT vanish on serialize/parse roundtrip
        if shutil.which("node"):
            m1 = re.search(r"function parseExtractRulesToList\(specStr\) \{.*?\n\}\n\nfunction serializeExtractRulesList\(list\) \{.*?\n\}", html, re.S)
            self.assertIsNotNone(m1)
            js_code = (
                m1.group(0) + "\n"
                + r"""
                const draft = [
                  { varName: "EXT_1", mode: "xml", tag: "", occ: "1" },
                  { varName: "EXT_2", mode: "json", path: "" },
                  { varName: "EXT_3", mode: "between", left: "", right: "", occ: "1" },
                  { varName: "EXT_4", mode: "regex", pattern: "" },
                  { varName: "EXT_5", mode: "json_find", arrPath: "accounts", matchKey: "type", op: "eq", matchVal: "GIRO", retKey: "balance" }
                ];
                const ser = serializeExtractRulesList(draft);
                const reparsed = parseExtractRulesToList(ser);
                if (reparsed.length !== 5) throw new Error("Empty draft extract rows vanished! got " + reparsed.length + " from:\n" + ser);
                if (reparsed[0].mode !== "xml" || reparsed[1].mode !== "json" || reparsed[2].mode !== "between" || reparsed[3].mode !== "regex") {
                  throw new Error("Mode mismatch after empty-row roundtrip: " + JSON.stringify(reparsed));
                }
                console.log("JS_V2213_EXTRACT_KEEP_OK:" + reparsed.length);
                """
            )
            res = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, timeout=10)
            self.assertEqual(res.returncode, 0, f"Node v22.13 extract test failed: {res.stderr}")
            self.assertIn("JS_V2213_EXTRACT_KEEP_OK:5", res.stdout)


class Test56V2214VerticalExcelMultiRowExtractNestedJsonAndForEach(unittest.TestCase):
    """v22.14 Final: Designer Play Excel Output & UTF-8 fix, Excel Vertical Save + Auto-Shift Insert Row, Multi-Row Fixed-Width Extract, Nested JSON Arrays, Multi-Row If Conditions, For Each Loop (Lines & Nested JSON), 2D Ruler & Nested JSON Picker."""

    def test_v22_14_designer_play_preserves_output_excel_and_utf8_logs(self):
        # 1. build_debug_runner_config preserves output_path & falls back output_sheet to source_sheet when output_path == source_path
        dbg_txt = studio.build_debug_runner_config(
            {
                "headers": {
                    "mode": "excel",
                    "source_path": "data\\data.xlsx",
                    "source_sheet": "Rekening",
                    "output_path": "data\\data.xlsx",
                    "output_sheet": "",
                },
                "setup": [],
            },
            steps_to_run=[{"type": "save", "col": "DATAHEN", "value": "OK"}],
            session_name="A",
            debug_scope="step",
            active_section="setup",
            use_real_data=False,
        )
        self.assertIn("mode: none", dbg_txt)
        self.assertIn("output_path: data\\data.xlsx", dbg_txt)
        self.assertIn("output_sheet: Rekening", dbg_txt)

        # 2. _init_output_only_workbook preserves existing Excel workbook & sheets (does NOT wipe existing data!)
        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2214_out_") as td:
            xlsx = os.path.join(td, "existing_data.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Rekening"
            ws.append(["ACCOUNT", "NAMA"])
            ws.append(["ACC-001", "BUDI"])
            ws.append(["ACC-002", "SARI"])
            wb.save(xlsx)
            wb.close()

            logger = engine.EngineLogger(os.path.join(td, "logs"))
            st = engine.DataStore({
                "mode": "none",
                "output_path": xlsx,
                "output_sheet": "Rekening",
                "auto_backup_excel": "no",
                "generate_summary_sheet": "no",
            }, logger)
            st.load()
            self.assertTrue(st._output_only)
            st.save_value(None, "DATAHEN", "TEST_PLAY")
            st.flush({"run_name": "PLAY", "session": "A", "processed": 0, "success": 0, "failed": 0, "skipped": 0, "duration_sec": 0.1})
            st.close()

            wb2 = openpyxl.load_workbook(xlsx)
            ws2 = wb2["Rekening"]
            # Original data rows MUST remain intact!
            self.assertEqual(ws2.cell(1, 1).value, "ACCOUNT")
            self.assertEqual(ws2.cell(2, 1).value, "ACC-001")
            self.assertEqual(ws2.cell(3, 1).value, "ACC-002")
            self.assertEqual(ws2.cell(1, 3).value, "DATAHEN")
            self.assertEqual(ws2.cell(2, 3).value, "TEST_PLAY")
            wb2.close()

        # 3. UTF-8 subprocess guard present in rpa_studio.py and rpa_engine_as400.py
        base_dir = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(base_dir, "rpa_studio.py"), encoding="utf-8") as fp:
            self.assertIn('env["PYTHONUTF8"] = "1"', fp.read())
        with open(os.path.join(base_dir, "rpa_engine_as400.py"), encoding="utf-8") as fp:
            self.assertIn('reconfigure(encoding="utf-8"', fp.read())

    def test_v22_14_multi_row_fixed_width_extract_and_line_conditions(self):
        mft_body = "\n".join([
            "HDR 20260414",
            "000100OK  1000",
            "000200OK  2000",
            "0003GGERR 3000",
            "000400OK  4000",
            "TRL 0004",
        ])
        # User controls exact start/end rows (no locked header/footer!)
        v_all = integ.apply_custom_extracts(
            mft_body,
            "KOL5_ALL = pos:1-*,5,2\nKOL5_BODY = pos:2-5,5,2\nKOL5_FROM2 = pos:2-*,5,2\nSINGLE1 = pos:2,5,2",
        )
        self.assertEqual(v_all["KOL5_ALL"].splitlines(), ["20", "00", "00", "GG", "00", "00"])
        self.assertEqual(v_all["KOL5_ALL_COUNT"], 6)
        self.assertEqual(v_all["KOL5_ALL_4"], "GG")
        self.assertEqual(v_all["KOL5_BODY"].splitlines(), ["00", "00", "GG", "00"])
        self.assertEqual(v_all["KOL5_BODY_COUNT"], 4)
        self.assertEqual(v_all["KOL5_BODY_3"], "GG")
        self.assertEqual(v_all["KOL5_FROM2"].splitlines(), ["00", "00", "GG", "00", "00"])
        self.assertEqual(v_all["SINGLE1"], "00")

        # Multi-row condition helpers in rpa_table_core
        env_vars = {
            "KOL5_BODY": v_all["KOL5_BODY"],
            "ALL_OK": "00\n00\n00",
            "MSGS": "OK 001\nERR TIMEOUT\nOK 003",
        }
        self.assertTrue(core.eval_condition('any_line_eq([KOL5_BODY], "GG")', env_vars, {}))
        self.assertFalse(core.eval_condition('all_lines_eq([KOL5_BODY], "00")', env_vars, {}))
        self.assertTrue(core.eval_condition('all_lines_eq([ALL_OK], "00")', env_vars, {}))
        self.assertTrue(core.eval_condition('any_line_contains([MSGS], "TIMEOUT")', env_vars, {}))
        self.assertTrue(core.eval_condition('line_count([KOL5_BODY]) == 4', env_vars, {}))

    def test_v22_14_nested_json_array_in_array_and_xml_lines(self):
        nested_json = json.dumps({
            "customers": [
                {
                    "cif": "1001",
                    "accounts": [
                        {"no": "111", "status": "00", "bal": 500},
                        {"no": "112", "status": "GG", "bal": 0},
                    ],
                },
                {
                    "cif": "1002",
                    "accounts": [
                        {"no": "221", "status": "00", "bal": 900},
                        {"no": "222", "status": "GG", "bal": 10},
                    ],
                },
            ]
        })
        res = integ.apply_custom_extracts(
            nested_json,
            "\n".join([
                "ALL_STATUS = json:customers[*].accounts[*].status#lines",
                "ALL_ACC_CNT = json:customers[*].accounts[*]#count",
                "FIRST_GG_NO = json_find:customers[*].accounts[*]|status|eq|GG|no",
                "ALL_GG_NO = json_find:customers[*].accounts[*]|status|eq|GG|no|all",
            ]),
        )
        self.assertEqual(res["ALL_STATUS"].splitlines(), ["00", "GG", "00", "GG"])
        self.assertEqual(res["ALL_STATUS_COUNT"], 4)
        self.assertEqual(res["ALL_STATUS_2"], "GG")
        self.assertEqual(res["ALL_ACC_CNT"], 4)
        self.assertEqual(res["FIRST_GG_NO"], "112")
        self.assertEqual(res["ALL_GG_NO"].splitlines(), ["112", "222"])
        self.assertEqual(res["ALL_GG_NO_COUNT"], 2)

        # XML #lines selector
        xml_body = "<Root><Item><Code>00</Code></Item><Item><Code>GG</Code></Item><Item><Code>00</Code></Item></Root>"
        xres = integ.apply_custom_extracts(xml_body, "CODES = xml:Code#lines")
        self.assertEqual(xres["CODES"].splitlines(), ["00", "GG", "00"])
        self.assertEqual(xres["CODES_COUNT"], 3)

    def test_v22_14_for_each_lines_and_nested_json_dsl_and_execution(self):
        dsl = "\n".join([
            "mode: none",
            "session: A",
            "[SETUP]",
            'for_each: [MFT_CONTENT] | mode=lines | start=2 | end=5 | split=fixed | cols="NO=1,4 | RC=5,2" | prefix=ROW {',
            '    if: [ROW_RC] == "GG" {',
            '        var: [BAD_NO] = [ROW_NO]',
            '        break',
            '    }',
            '}',
            'for_each: [HTTP_BODY] | mode=json | path="customers" | prefix=CUST {',
            '    for_each: [CUST_accounts] | mode=json | prefix=ACC {',
            '        if: [ACC_status] == "GG" {',
            '            var: [FOUND_PAIRS] = str([FOUND_PAIRS]) + str([CUST_cif]) + ":" + str([ACC_no]) + ";"',
            '        }',
            '    }',
            '}',
        ])
        cfg = core.parse_config(dsl)
        self.assertEqual(len(cfg["setup"]), 2)
        self.assertEqual(cfg["setup"][0]["type"], "for_each")
        self.assertEqual(cfg["setup"][0]["prefix"], "ROW")
        self.assertEqual(cfg["setup"][1]["type"], "for_each")
        self.assertEqual(cfg["setup"][1]["steps"][0]["type"], "for_each")
        self.assertFalse(core.workflow_requires_5250(cfg))

        # Round-trip serialize -> re-parse
        ser = core.serialize_config(cfg)
        cfg2 = core.parse_config(ser)
        self.assertEqual(cfg2["setup"][0]["cols"], "NO=1,4 | RC=5,2")
        self.assertEqual(cfg2["setup"][1]["steps"][0]["prefix"], "ACC")

        # Execute with engine
        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2214_fe_") as td:
            cfg2["headers"]["log_dir"] = os.path.join(td, "logs")
            ex = engine.RPAEngine(cfg2)
            ex.vars["MFT_CONTENT"] = "HDR\n000100OK\n000200OK\n0003GGERR\n000400OK\nTRL"
            ex.vars["HTTP_BODY"] = json.dumps({
                "customers": [
                    {"cif": "C1", "accounts": [{"no": "A1", "status": "00"}, {"no": "A2", "status": "GG"}]},
                    {"cif": "C2", "accounts": [{"no": "B1", "status": "GG"}]},
                ]
            })
            ex.vars["FOUND_PAIRS"] = ""
            ex.execute_steps(cfg2["setup"], None)
            self.assertEqual(ex.vars.get("BAD_NO"), "0003")
            self.assertEqual(ex.vars.get("FOUND_PAIRS"), "C1:A2;C2:B1;")

    def test_v22_14_excel_vertical_save_split_lines_images_and_loop_auto_shift(self):
        from PIL import Image as PILImage

        # 1. DSL parse & serialize round-trip for vertical/split_lines/sheet/caption options
        dsl_opts = "\n".join([
            "mode: none",
            "[SETUP]",
            'save: DATAHEN = [MFT_CONTENT] | split_lines=yes | sheet="LogMFT"',
            'save_img: BUKTI = [IMG1] | vertical=yes | caption_col="KET" | caption="Screen 1"',
            'snap: | save_col=BUKTI | vertical=yes | sheet=[ACC] | caption_col="KET" | caption="Cap"',
        ])
        cfg_o = core.parse_config(dsl_opts)
        self.assertEqual(cfg_o["setup"][0]["split_lines"], "yes")
        self.assertEqual(cfg_o["setup"][0]["sheet"], "LogMFT")
        self.assertEqual(cfg_o["setup"][1]["vertical"], "yes")
        self.assertEqual(cfg_o["setup"][1]["caption_col"], "KET")
        self.assertEqual(cfg_o["setup"][2]["vertical"], "yes")
        ser_o = core.serialize_config(cfg_o)
        self.assertIn("split_lines=yes", ser_o)
        self.assertIn("vertical=yes", ser_o)
        self.assertIn("caption_col=", ser_o)

        # 2. E2E Excel [LOOP] Auto-Shift Insert Row + Vertical Images + Split Lines + Dynamic Sheet
        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2214_vert_") as td:
            xlsx = os.path.join(td, "loop_vertical.xlsx")
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Data"
            ws.append(["ACCOUNT", "NAMA", "HASIL", "KET", "BUKTI"])
            ws.append(["ACC-001", "BUDI", "", "", ""])
            ws.append(["ACC-002", "SARI", "", "", ""])
            ws.append(["ACC-003", "JOKO", "", "", ""])
            wb.save(xlsx)
            wb.close()

            imgs = []
            for i, col_rgb in enumerate([(20, 120, 60), (30, 60, 160), (160, 50, 40)], start=1):
                p = os.path.join(td, f"cap_{i}.png")
                PILImage.new("RGB", (120, 80), col_rgb).save(p)
                imgs.append(p)

            logger = engine.EngineLogger(os.path.join(td, "logs"))
            st = engine.DataStore({
                "mode": "excel",
                "source_path": xlsx,
                "output_path": xlsx,
                "auto_backup_excel": "no",
                "generate_summary_sheet": "no",
            }, logger)
            st.load()
            self.assertEqual(len(st.rows), 3)

            # Simulate [LOOP] over all 3 accounts, writing 3 vertical lines + 2 vertical images for ACC-001,
            # 2 vertical lines for ACC-002, and 1 line + dynamic sheet for ACC-003!
            seen_accounts = []
            for idx_0 in range(len(st.rows)):
                row_ref, row_data = st.rows[idx_0]
                acc = row_data["ACCOUNT"]
                seen_accounts.append(acc)
                st.begin_loop_row(row_ref)
                try:
                    if acc == "ACC-001":
                        st.save_value(row_ref, "HASIL", "LINE1\nLINE2\nLINE3", split_lines=True)
                        st.save_image(row_ref, "BUKTI", imgs[0], vertical=True, caption_col="KET", caption="Screen A")
                        st.save_image(row_ref, "BUKTI", imgs[1], vertical=True, caption_col="KET", caption="Screen B")
                    elif acc == "ACC-002":
                        st.save_value(row_ref, "HASIL", "SARI-1\nSARI-2", split_lines=True)
                        st.save_image(row_ref, "BUKTI", imgs[2], vertical=True, caption_col="KET", caption="Screen C")
                    else:
                        st.save_value(row_ref, "HASIL", "JOKO-OK", vertical=True)
                        st.save_value(row_ref, "DETAIL", "INFO-1\nINFO-2", split_lines=True, sheet=acc)
                finally:
                    st.end_loop_row()

            st.flush({"run_name": "VERT", "session": "A", "processed": 3, "success": 3, "failed": 0, "skipped": 0, "duration_sec": 0.5})
            st.close()

            self.assertEqual(seen_accounts, ["ACC-001", "ACC-002", "ACC-003"])
            wb2 = openpyxl.load_workbook(xlsx)
            ws2 = wb2["Data"]
            # ACC-001 starts at row 2 and uses 3 rows (rows 2,3,4) -> ACC-002 MUST be cleanly shifted to row 5 (NOT overwritten!)
            self.assertEqual(ws2.cell(2, 1).value, "ACC-001")
            self.assertEqual(ws2.cell(2, 3).value, "LINE1")
            self.assertEqual(ws2.cell(3, 3).value, "LINE2")
            self.assertEqual(ws2.cell(4, 3).value, "LINE3")
            self.assertEqual(ws2.cell(2, 4).value, "Screen A")
            self.assertEqual(ws2.cell(3, 4).value, "Screen B")
            # ACC-002 starts at row 5 and uses 2 rows (rows 5,6) -> ACC-003 shifted to row 7!
            self.assertEqual(ws2.cell(5, 1).value, "ACC-002")
            self.assertEqual(ws2.cell(5, 2).value, "SARI")
            self.assertEqual(ws2.cell(5, 3).value, "SARI-1")
            self.assertEqual(ws2.cell(6, 3).value, "SARI-2")
            self.assertEqual(ws2.cell(5, 4).value, "Screen C")
            # ACC-003 intact at row 7
            self.assertEqual(ws2.cell(7, 1).value, "ACC-003")
            self.assertEqual(ws2.cell(7, 2).value, "JOKO")
            self.assertEqual(ws2.cell(7, 3).value, "JOKO-OK")
            # All 3 images embedded on distinct non-overlapping rows (rows 2, 3, 5 -> 0-based rows 1, 2, 4)
            self.assertEqual(len(ws2._images), 3)
            img_rows = sorted(im.anchor._from.row + 1 for im in ws2._images)
            self.assertEqual(img_rows, [2, 3, 5])
            # Dynamic sheet ACC-003 created cleanly
            self.assertIn("ACC-003", wb2.sheetnames)
            ws_acc = wb2["ACC-003"]
            self.assertEqual(ws_acc.cell(1, 1).value, "DETAIL")
            self.assertEqual(ws_acc.cell(2, 1).value, "INFO-1")
            self.assertEqual(ws_acc.cell(3, 1).value, "INFO-2")
            wb2.close()

    def test_v22_14_ui_quality_gates_2d_ruler_nested_json_picker_and_zero_version(self):
        import studio_ui as ui
        html = ui.HTML_APP

        # 1. Verify v22.14 UI markers exist
        for marker in (
            'val: "for_each"',
            'For Each (Multi-Row Text / JSON Array)',
            'data-k="vertical"',
            'data-k="split_lines"',
            '"caption_col"',
            'value="any_line_eq"',
            'value="all_lines_eq"',
            'value="any_line_contains"',
            'id="vp-pos-endline"',
            'id="vp-pos-toend"',
            'To Last Line (*)',
            'id="vp-jf-mm"',
            'data-vp-jall',
            '+ All Lines',
            'FOR EACH STEPS',
        ):
            self.assertIn(marker, html, f"Missing v22.14 UI marker: {marker}")

        # 2. Zero visible version numbers + mandatory copyright
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Copyright", vis)
        self.assertIn("Hendrawan CBS 2026", vis)

        # 3. Node.js runtime verification for v22.14 extract serializer/parser (pos range + json_find |all) and condition builder
        if shutil.which("node"):
            m_ex = re.search(r"function parseExtractRulesToList\(specStr\) \{.*?\n\}\n\nfunction serializeExtractRulesList\(list\) \{.*?\n\}", html, re.S)
            self.assertIsNotNone(m_ex)
            js_code = (
                m_ex.group(0) + "\n"
                + r"""
                const rules = [
                  { varName: "KOL5", mode: "pos", line: "1-*", start: "5", len: "2", keepRaw: false },
                  { varName: "GG_ACC", mode: "json_find", arrPath: "customers[*].accounts[*]", matchKey: "status", op: "eq", matchVal: "GG", retKey: "no", matchMode: "all" }
                ];
                const ser = serializeExtractRulesList(rules);
                if (!ser.includes("pos:1-*,5,2")) throw new Error("Missing pos:1-*,5,2 in " + ser);
                if (!ser.includes("|all")) throw new Error("Missing |all in " + ser);
                const parsed = parseExtractRulesToList(ser);
                if (parsed.length !== 2) throw new Error("Expected 2 rules, got " + parsed.length);
                if (parsed[0].line !== "1-*") throw new Error("line range lost: " + parsed[0].line);
                if (parsed[1].matchMode !== "all") throw new Error("matchMode lost: " + parsed[1].matchMode);
                console.log("JS_V2214_OK");
                """
            )
            res = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, timeout=10)
            self.assertEqual(res.returncode, 0, f"Node v22.14 test failed: {res.stderr}")
            self.assertIn("JS_V2214_OK", res.stdout)


class Test57V2215UniversalAutoVariableAutocomplete(unittest.TestCase):
    """v22.15 Final — Universal Auto-Detect Variable Autocomplete (Extract, For Each, Nested JSON, Lookup, Live Test & Preflight)."""

    def test_v22_15_ast_and_preflight_detect_extract_foreach_lookup_and_dynamic_vars(self):
        cfg = {
            "headers": {"mode": "none", "output_path": ""},
            "setup": [
                {
                    "type": "mft_sftp",
                    "mode": "wait_download",
                    "extract": "KOL5 = pos:1-*,5,2\nSINGLE_RC = pos:1,1,2",
                },
                {
                    "type": "for_each",
                    "source": "[MFT_CONTENT]",
                    "mode": "lines",
                    "prefix": "ROW",
                    "split": "fixed",
                    "cols": "NO=1,4 | STATUS=5,2",
                    "steps": [
                        {"type": "log", "msg": "No=[ROW_NO] Alt=[NO] St=[ROW_STATUS] First=[KOL5_1] Second=[KOL5_2] Cnt=[KOL5_COUNT]"},
                    ],
                },
                {
                    "type": "for_each",
                    "source": "[MFT_CONTENT]",
                    "mode": "lines",
                    "prefix": "CSV",
                    "split": "delim",
                    "delim": "|",
                    "cols": "CIF, NAMA",
                    "steps": [
                        {"type": "log", "msg": "Cif=[CSV_CIF] Alt=[CIF] Col2=[CSV_2] Cnt=[CSV_COL_COUNT]"},
                    ],
                },
                {
                    "type": "for_each",
                    "source": "[HTTP_BODY]",
                    "mode": "json",
                    "path": "customers",
                    "prefix": "CUST",
                    "steps": [
                        {"type": "log", "msg": "Cust=[CUST_name] Acc=[CUST_accounts]"},
                    ],
                },
                {
                    "type": "lookup",
                    "table": "REF1",
                    "key": "[SINGLE_RC]",
                    "target": "MAP_DESC",
                    "gets": [{"col": "CODE", "var": "MAP_CODE"}],
                },
                {"type": "raw", "raw": "var: [RAW_OUT] = set(\"OK\")"},
            ],
            "loop": [
                {"type": "log", "msg": "Use [KOL5] [KOL5_COUNT] [KOL5_3] [ROW_NO] [STATUS] [CSV_NAMA] [CUST_name] [MAP_DESC] [MAP_CODE] [RAW_OUT] [REAL_EXCEL_COL]"},
            ],
            "end": [
                {"type": "var", "var": "[END_VAR]", "op": "set", "arg1": "DONE"},
            ],
            "on_error": [],
            "subs": {},
            "tables": [{"name": "REF1"}],
        }
        req_cols, tbls, assigned = core.extract_ast_variables(cfg)
        self.assertIn("REF1", tbls)
        for expected_var in (
            "KOL5", "KOL5_COUNT", "KOL5_1", "KOL5_3", "SINGLE_RC",
            "ROW_INDEX", "ROW_TOTAL", "ROW_LINE", "ROW_NO", "NO", "ROW_STATUS", "STATUS",
            "CSV_CIF", "CIF", "CSV_NAMA", "NAMA", "CSV_1", "CSV_COL_1", "CSV_COL_COUNT",
            "CUST_INDEX", "CUST_JSON", "CUST_name",
            "MAP_DESC", "MAP_CODE", "RAW_OUT", "END_VAR",
        ):
            self.assertIn(expected_var, assigned, f"Missing assigned var: {expected_var}")
        self.assertEqual(req_cols, ["REAL_EXCEL_COL"])

    def test_v22_15_js_runtime_universal_var_suggestions_extract_foreach_and_nested_json(self):
        self.assertTrue(shutil.which("node"), "Node.js required for JS runtime gate")
        import studio_ui as ui
        html = ui.HTML_APP
        m_script = re.search(r"<script>(.*)</script>", html, re.S)
        self.assertIsNotNone(m_script)
        js_src = m_script.group(1)

        def _grab(pattern):
            m = re.search(pattern, js_src, re.S)
            self.assertIsNotNone(m, f"JS snippet not found: {pattern[:60]}")
            return m.group(0)

        snippet_builtin = _grab(r"const BUILTIN_VARS = \[.*?\];")
        snippet_extract = _grab(r"function parseExtractRulesToList\(specStr\) \{.*?\n\}\n\nfunction serializeExtractRulesList\(list\) \{.*?\n\}")
        snippet_select = _grab(r"function getVarChoicesForSelect\(\) \{.*?\n\}")
        snippet_collect = _grab(r"function _cleanVarNameJS\(raw\) \{.*?\nfunction hideVarAutocomplete\(\)")
        snippet_collect = snippet_collect[:snippet_collect.rfind("function hideVarAutocomplete()")]

        harness = (
            snippet_builtin + "\n"
            + "function escAttr(s){ return String(s||'').replace(/\"/g,'&quot;'); }\n"
            + "function escJsStr(s){ return String(s||''); }\n"
            + "let excelColsCache = ['REKENING', 'NOMINAL'];\n"
            + "const liveTestVarsCache = new Set(['HTTP_JSON_status', 'TCP_XML_RC']);\n"
            + "const liveTestBodiesCache = {\n"
            + "  HTTP_BODY: JSON.stringify({ customers: [{ id: 'C01', name: 'Budi', accounts: [{ no: '111', status: 'GG', balance: 500 }] }] })\n"
            + "};\n"
            + "let cfgObj = {\n"
            + "  setup: [\n"
            + "    { type: 'mft_sftp', extract: 'KOL5 = pos:1-*,5,2\\nHDR_ID = pos:1,1,4' },\n"
            + "    { type: 'http_req', extract: 'ALL_GG = json_find:customers[*].accounts[*]|status|eq|GG|no|all\\nALL_ST = json:customers[*].accounts[*].status#lines' },\n"
            + "    { type: 'for_each', source: '[MFT_CONTENT]', mode: 'lines', prefix: 'MFT', split: 'fixed', cols: 'KODE=5,2 | AMT=10,8', steps: [] },\n"
            + "    { type: 'for_each', source: '[HTTP_BODY]', mode: 'json', path: 'customers', prefix: 'CUST', steps: [\n"
            + "      { type: 'for_each', source: '[CUST_accounts]', mode: 'json', path: '', prefix: 'ACC', steps: [\n"
            + "        { type: 'read_near', var: '[SCREEN_MSG]' },\n"
            + "        { type: 'lookup', table: 'TBL_CAB', gets: [{ col: 'CAB_NAME', var: 'VCAB' }], target: 'VLEG' }\n"
            + "      ] }\n"
            + "    ] },\n"
            + "    { type: 'raw', raw: 'var: [RAW_FLAG] = set(\"1\")' },\n"
            + "    { type: 'var', var: 'DISABLED_VAR', disabled: true }\n"
            + "  ],\n"
            + "  loop: [], end: [], on_error: [], subs: {},\n"
            + "  tables: [{ name: 'TBL_CAB' }]\n"
            + "};\n"
            + snippet_extract + "\n"
            + snippet_select + "\n"
            + snippet_collect + "\n"
            + r"""
            const sugg = getCategorizedVarSuggestions();
            const mapCat = Object.fromEntries(sugg.map(x => [x.name, x.cat]));
            const mustHave = [
              ['KOL5', 'extract'], ['KOL5_COUNT', 'extract'], ['KOL5_1', 'extract'], ['HDR_ID', 'extract'],
              ['ALL_GG', 'extract'], ['ALL_GG_COUNT', 'extract'], ['ALL_GG_1', 'extract'],
              ['ALL_ST', 'extract'], ['ALL_ST_COUNT', 'extract'],
              ['MFT_INDEX', 'foreach'], ['MFT_TOTAL', 'foreach'], ['MFT_LINE', 'foreach'],
              ['MFT_KODE', 'foreach'], ['KODE', 'foreach'], ['MFT_AMT', 'foreach'], ['AMT', 'foreach'],
              ['CUST_id', 'foreach'], ['CUST_name', 'foreach'], ['CUST_accounts', 'foreach'],
              ['ACC_no', 'foreach'], ['ACC_status', 'foreach'], ['ACC_balance', 'foreach'],
              ['SCREEN_MSG', 'var'], ['VCAB', 'var'], ['VLEG', 'var'], ['RAW_FLAG', 'var'],
              ['HTTP_JSON_status', 'live'], ['TCP_XML_RC', 'live'],
              ['REKENING', 'excel'], ['TBL_CAB', 'table'], ['MFT_CONTENT', 'builtin']
            ];
            for (const [nm, cat] of mustHave) {
              if (mapCat[nm] !== cat) throw new Error(`Expected ${nm} -> ${cat}, got ${mapCat[nm]}`);
            }
            if ('DISABLED_VAR' in mapCat) throw new Error('Disabled step var leaked into suggestions');
            if ('HDR_ID_COUNT' in mapCat) throw new Error('Single-row pos should not create _COUNT');
            const idxKol5 = sugg.findIndex(x => x.name === 'KOL5');
            const idxAccStatus = sugg.findIndex(x => x.name === 'ACC_status');
            const idxBuiltin = sugg.findIndex(x => x.name === 'ROW_INDEX');
            if (!(idxKol5 >= 0 && idxKol5 < idxBuiltin)) throw new Error('Extract var should rank before builtin');
            if (!(idxAccStatus >= 0 && idxAccStatus < idxBuiltin)) throw new Error('ForEach var should rank before builtin');

            const selChoices = getVarChoicesForSelect();
            if (!selChoices.includes('KOL5') || !selChoices.includes('ACC_status')) throw new Error('getVarChoicesForSelect missing auto vars');
            if (selChoices.includes('TBL_CAB')) throw new Error('getVarChoicesForSelect should exclude table names');

            const nestedAccStep = cfgObj.setup[3].steps[0];
            const barHtml = renderStepAutoVarsBarHTML(nestedAccStep);
            if (!barHtml.includes('[ACC_status]') || !barHtml.includes('[ACC_balance]')) {
              throw new Error('Nested For Each Auto-Vars bar missing discovered JSON keys: ' + barHtml);
            }
            console.log('JS_V2215_AUTOVAR_OK');
            """
        )
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=10)
        self.assertEqual(res.returncode, 0, f"Node v22.15 test failed: {res.stderr}")
        self.assertIn("JS_V2215_AUTOVAR_OK", res.stdout)

    def test_v22_15_ui_markers_light_mode_and_ctrl_space_autocomplete(self):
        import studio_ui as ui
        html = ui.HTML_APP
        for marker in (
            ".var-ac-tag.t-extract",
            ".var-ac-tag.t-foreach",
            ".var-ac-tag.t-live",
            '[data-theme="light"] .var-ac-tag.t-extract',
            '[data-theme="light"] .var-ac-tag.t-foreach',
            ".step-autovar-bar",
            ".step-autovar-chip",
            'data-ex-autovars="1"',
            'data-fe-autovars="1"',
            "function collectStepProducedVars(",
            "function _findJsonScopeForStepJS(",
            "function renderStepAutoVarsBarHTML(",
            "function _isVarAcEligibleInput(",
            'e.code === "Space"',
        ):
            self.assertIn(marker, html, f"Missing v22.15 UI marker: {marker}")

        m_bi = re.search(r"const BUILTIN_VARS = \[(.*?)\];", html, re.S)
        self.assertIsNotNone(m_bi)
        bi_items = re.findall(r'"([A-Z0-9_]+)"', m_bi.group(1))
        self.assertEqual(len(bi_items), len(set(bi_items)), f"Duplicate entries in BUILTIN_VARS: {Counter(bi_items)}")

    def test_v22_15_zero_version_in_ui_and_copyright_gate(self):
        import studio_ui as ui
        html = ui.HTML_APP
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Copyright", vis)
        self.assertIn("Hendrawan CBS 2026", vis)


class Test58V2216MftReadyFileAndAntiPartialGuard(unittest.TestCase):
    """v22.16: Optional MFT Ready/Trigger File pattern (*), different name/folder,
    strict anti-partial stability wait, 0-byte & temp-file protection, and Studio UI card."""

    def test_v22_16_mft_ready_file_wildcard_different_name_and_cleanup(self):
        class _FakeReadyTransport:
            def __init__(self):
                self.polls = 0
                self.downloaded = []
                self.moved = []
                self.deleted = []

            def list_dir(self, remote_dir):
                self.polls += 1
                # Poll 1 & 2: DATA file exists, but READY trigger file has NOT arrived yet
                if self.polls <= 2:
                    return [
                        {"name": "DATA_001_BATCH.txt", "size": 22, "mtime_str": "Dec 17 10:00", "mtime": 100.0},
                    ]
                # Poll 3+: READY trigger file arrives (different name with wildcard *)
                return [
                    {"name": "DATA_001_BATCH.txt", "size": 22, "mtime_str": "Dec 17 10:00", "mtime": 100.0},
                    {"name": "DONE_SIG_20261217.ok", "size": 4, "mtime_str": "Dec 17 10:01", "mtime": 105.0},
                ]

            def download(self, remote_dir, filename, local_path):
                self.downloaded.append((remote_dir, filename))
                with open(local_path, "wb") as fp:
                    fp.write(b"001|APPROVED|500000\n")

            def move(self, remote_dir, filename, move_dir):
                self.moved.append((remote_dir, filename, move_dir))

            def delete(self, remote_dir, filename):
                self.deleted.append((remote_dir, filename))

        with tempfile.TemporaryDirectory() as td:
            tr = _FakeReadyTransport()
            res = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "*",
                "ready_pattern": "DONE_SIG_*.ok",
                "ready_cleanup": "same",
                "after_download": "move",
                "move_dir": "/ifs/arc",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "stable_sec": "0.2",
                "wait_timeout": "5",
                "only_newer": "no",
                "read_as": "text",
            }, {}, transport_override=tr)

            self.assertTrue(res["ok"], f"Expected ready_pattern wait_download OK: {res}")
            # v22.17: Download anchor FIRST, then actual output SECOND (anchor excluded from output match)
            self.assertEqual(res["vars"]["MFT_OUT_NAME"], "DATA_001_BATCH.txt")
            self.assertEqual(res["vars"]["MFT_READY_FILE"], "DONE_SIG_20261217.ok")
            self.assertTrue(os.path.isfile(res["vars"]["MFT_READY_PATH"]))
            self.assertEqual(tr.downloaded, [("/ifs/out", "DONE_SIG_20261217.ok"), ("/ifs/out", "DATA_001_BATCH.txt")])
            self.assertGreaterEqual(tr.polls, 4)
            # Both output file and ready file moved when ready_cleanup=same
            self.assertIn(("/ifs/out", "DATA_001_BATCH.txt", "/ifs/arc"), tr.moved)
            self.assertIn(("/ifs/out", "DONE_SIG_20261217.ok", "/ifs/arc"), tr.moved)

            # Separate folder for Ready File (/ifs/flags/FLAG_[BATCH]*.trg)
            class _CrossDirTransport:
                def __init__(self):
                    self.calls = []
                def list_dir(self, remote_dir):
                    self.calls.append(remote_dir)
                    if remote_dir == "/ifs/flags":
                        return [{"name": "FLAG_B77_OK.trg", "size": 2, "mtime_str": "", "mtime": 10.0}]
                    return [{"name": "OUT_B77_DATA.txt", "size": 16, "mtime_str": "", "mtime": 10.0}]
                def download(self, remote_dir, filename, local_path):
                    with open(local_path, "wb") as fp:
                        fp.write(b"OK_CROSS_DIR\n")

            ctr = _CrossDirTransport()
            res2 = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "OUT_[BATCH]*.txt",
                "ready_pattern": "/ifs/flags/FLAG_[BATCH]*.trg",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "stable_sec": "0.1",
                "wait_timeout": "5",
                "only_newer": "no",
                "read_as": "text",
            }, {"BATCH": "B77"}, transport_override=ctr)
            self.assertTrue(res2["ok"], f"Cross-dir ready_pattern failed: {res2}")
            self.assertEqual(res2["vars"]["MFT_READY_FILE"], "FLAG_B77_OK.trg")
            self.assertEqual(res2["vars"]["MFT_OUT_NAME"], "OUT_B77_DATA.txt")
            self.assertIn("/ifs/flags", ctr.calls)

    def test_v22_16_mft_ready_file_timeout_never_downloads_partial(self):
        class _NoReadyTransport:
            def __init__(self):
                self.download_calls = 0
            def list_dir(self, remote_dir):
                # Data file already exists, but Ready file NEVER arrives
                return [{"name": "DATA_001.txt", "size": 500, "mtime_str": "", "mtime": 1.0}]
            def download(self, remote_dir, filename, local_path):
                self.download_calls += 1

        with tempfile.TemporaryDirectory() as td:
            tr = _NoReadyTransport()
            res = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "DATA_*.txt",
                "ready_pattern": "DONE_*.ok",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "wait_timeout": "1",
                "only_newer": "no",
            }, {}, transport_override=tr)
            self.assertFalse(res["ok"])
            self.assertEqual(tr.download_calls, 0, "Must NEVER download data file before Ready File arrives")
            self.assertIn("file penanda", res["vars"]["MFT_ERR"].lower())

    def test_v22_16_mft_anti_partial_zero_byte_temp_suffix_and_strict_stability(self):
        # 1) Temp files (.tmp / .part) are ignored, 0-byte rejected until populated
        class _ZeroThenReadyTransport:
            def __init__(self):
                self.polls = 0
                self.downloaded = []
            def list_dir(self, remote_dir):
                self.polls += 1
                if self.polls == 1:
                    return [
                        {"name": "DATA_01.txt.tmp", "size": 200, "mtime_str": "", "mtime": 5.0},
                        {"name": "DATA_01.txt", "size": 0, "mtime_str": "", "mtime": 6.0},
                    ]
                return [
                    {"name": "DATA_01.txt.tmp", "size": 200, "mtime_str": "", "mtime": 5.0},
                    {"name": "DATA_01.txt", "size": 45, "mtime_str": "", "mtime": 7.0},
                ]
            def download(self, remote_dir, filename, local_path):
                self.downloaded.append(filename)
                with open(local_path, "wb") as fp:
                    fp.write(b"VALID_NON_EMPTY_DATA_LINE\n")

        with tempfile.TemporaryDirectory() as td:
            tr1 = _ZeroThenReadyTransport()
            r1 = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "*",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "stable_sec": "0.15",
                "wait_timeout": "5",
                "only_newer": "no",
            }, {}, transport_override=tr1)
            self.assertTrue(r1["ok"], f"Expected OK after 0-byte becomes non-empty: {r1}")
            self.assertEqual(r1["vars"]["MFT_OUT_NAME"], "DATA_01.txt")
            self.assertEqual(tr1.downloaded, ["DATA_01.txt"])

            # 2) Continuously growing file must FAIL on timeout (never download partial!)
            class _AlwaysGrowingTransport:
                def __init__(self):
                    self.sz = 100
                    self.dl_calls = 0
                def list_dir(self, remote_dir):
                    self.sz += 50
                    return [{"name": "BIG_BATCH.txt", "size": self.sz, "mtime_str": "", "mtime": 1.0}]
                def download(self, remote_dir, filename, local_path):
                    self.dl_calls += 1

            tr2 = _AlwaysGrowingTransport()
            r2 = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "BIG_*.txt",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "stable_sec": "0.5",
                "wait_timeout": "1",
                "only_newer": "no",
            }, {}, transport_override=tr2)
            self.assertFalse(r2["ok"])
            self.assertEqual(tr2.dl_calls, 0, "Must NEVER download still-growing file on timeout")
            self.assertIn("belum stabil", r2["vars"]["MFT_ERR"].lower())

            # 3) allow_empty=yes permits 0-byte file once stable
            class _EmptyAllowedTransport:
                def list_dir(self, remote_dir):
                    return [{"name": "EMPTY_OK.txt", "size": 0, "mtime_str": "", "mtime": 1.0}]
                def download(self, remote_dir, filename, local_path):
                    with open(local_path, "wb") as fp:
                        fp.write(b"")

            r3 = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "EMPTY_*.txt",
                "allow_empty": "yes",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "stable_sec": "0.1",
                "wait_timeout": "3",
                "only_newer": "no",
            }, {}, transport_override=_EmptyAllowedTransport())
            self.assertTrue(r3["ok"], f"allow_empty=yes should accept 0-byte file: {r3}")
            self.assertEqual(r3["vars"]["MFT_OUT_NAME"], "EMPTY_OK.txt")

    def test_v22_16_dsl_roundtrip_ast_and_mft_ready_file_var(self):
        dsl = (
            "[SETTINGS]\n"
            "name = MFT Ready Guard Test\n"
            "[SETUP]\n"
            'mft_sftp: mode=wait_download | profile=IFS_MFT | remote_out_dir="/ifs/out" | '
            'wait_pattern="DATA_[TGL]*.txt" | ready_pattern="DONE_[TGL]*.ok" | ready_cleanup=keep | '
            'stable_sec=4 | allow_empty=yes | wait_timeout=0 | poll_interval=2 | after_download=move | move_dir="/ifs/arc"\n'
            "[LOOP]\n"
            'log: Ready=[MFT_READY_FILE] Path=[MFT_READY_PATH] Out=[MFT_OUT_NAME]\n'
        )
        cfg1 = core.parse_config(dsl)
        st = cfg1["setup"][0]
        self.assertEqual(st["ready_pattern"], "DONE_[TGL]*.ok")
        self.assertEqual(st["ready_cleanup"], "keep")
        self.assertEqual(st["stable_sec"], "4")
        self.assertEqual(st["allow_empty"], "yes")
        self.assertEqual(st["wait_timeout"], "0")

        ser = core.serialize_config(cfg1)
        self.assertIn('ready_pattern="DONE_[TGL]*.ok"', ser)
        self.assertIn("ready_cleanup=keep", ser)
        self.assertIn("stable_sec=4", ser)
        self.assertIn("allow_empty=yes", ser)
        self.assertIn("wait_timeout=0", ser)

        cfg2 = core.parse_config(ser)
        self.assertEqual(cfg2["setup"][0]["ready_pattern"], "DONE_[TGL]*.ok")
        self.assertEqual(cfg2["setup"][0]["stable_sec"], "4")

        req_cols, tbls, assigned = core.extract_ast_variables(cfg2)
        self.assertIn("MFT_READY_FILE", assigned)
        self.assertIn("MFT_READY_PATH", assigned)
        self.assertTrue(core.is_builtin_var("MFT_READY_FILE"))
        self.assertTrue(core.is_builtin_var("MFT_READY_PATH"))

    def test_v22_16_studio_ui_mft_card_ready_box_autocomplete_and_gates(self):
        import studio_ui as ui
        html = ui.HTML_APP
        for marker in (
            ".mft-anchor-toggle-row",
            ".mft-ready-box",
            ".mft-ready-box.is-active",
            '[data-theme="light"] .mft-ready-box',
            'data-mft-anchor-toggle="1"',
            "Use Anchor / Ready File (Optional)",
            'Anchor / Ready File Pattern (*)',
            '"ready_pattern"',
            '"stable_sec"',
            'data-k="allow_empty"',
            'data-k="ready_cleanup"',
            '"MFT_READY_FILE"',
            '"MFT_READY_PATH"',
            "[MFT_READY_FILE]",
            "[MFT_READY_PATH]",
            'data-mft-ready-tag="1"',
        ):
            self.assertIn(marker, html, f"Missing v22.16/v22.17 UI marker: {marker}")

        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        self.assertIsNotNone(m_sc)
        js_src = m_sc.group(1)

        def _grab(pattern):
            m = re.search(pattern, js_src, re.S)
            self.assertIsNotNone(m, f"JS snippet not found: {pattern[:60]}")
            return m.group(0)

        snippet_badge = _grab(r"function getUnifiedStepBadgeAndSummary\(s\) \{.*?\n\}")
        snippet_extract = _grab(r"function parseExtractRulesToList\(specStr\) \{.*?\n\}\n\nfunction serializeExtractRulesList\(list\) \{.*?\n\}")
        snippet_collect = _grab(r"function _cleanVarNameJS\(raw\) \{.*?\nfunction hideVarAutocomplete\(\)")
        snippet_collect = snippet_collect[:snippet_collect.rfind("function hideVarAutocomplete()")]

        harness = (
            "const CMD_TITLES = { mft_sftp: 'MFT / SFTP' };\n"
            "const BUILTIN_VARS = ['MFT_READY_FILE', 'MFT_READY_PATH'];\n"
            "let excelColsCache = [];\n"
            "const liveTestVarsCache = new Set();\n"
            "const liveTestBodiesCache = {};\n"
            "let cfgObj = { setup: [], loop: [], end: [], on_error: [], subs: {}, tables: [] };\n"
            "function escAttr(s){ return String(s||''); }\n"
            "function escJsStr(s){ return String(s||''); }\n"
            + snippet_extract + "\n"
            + snippet_badge + "\n"
            + snippet_collect + "\n"
            + """
            const s1 = { type: 'mft_sftp', mode: 'wait_download', wait_pattern: 'xyz*', ready_pattern: 'xyzO*', extract: 'KOL1 = pos:1,1,5' };
            const badge = getUnifiedStepBadgeAndSummary(s1);
            if (!badge.summary.includes('(anchor xyzO* -> output)')) throw new Error('Summary missing anchor pattern: ' + JSON.stringify(badge));
            const prod = collectStepProducedVars(s1).vars.map(v => v.name);
            if (!prod.includes('MFT_READY_FILE') || !prod.includes('MFT_READY_PATH') || !prod.includes('KOL1')) throw new Error('Missing MFT_READY_FILE/PATH/KOL1: ' + JSON.stringify(prod));
            const s2 = { type: 'mft_sftp', mode: 'wait_download', wait_pattern: 'xyz*', ready_pattern: '' };
            const b2 = getUnifiedStepBadgeAndSummary(s2);
            if (b2.summary.includes('(anchor')) throw new Error('Empty ready_pattern should not show anchor: ' + JSON.stringify(b2));
            console.log('JS_V2216_MFT_READY_OK');
            """
        )
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=10)
        self.assertEqual(res.returncode, 0, f"Node v22.16 test failed: {res.stderr}")
        self.assertIn("JS_V2216_MFT_READY_OK", res.stdout)

        # Zero version in visible UI & Copyright check
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Hendrawan CBS 2026", vis)

    def test_v22_16_mft_edge_cases_tight_timeout_send_wait_ready_snapshot_and_nolimit(self):
        with tempfile.TemporaryDirectory() as td:
            # 1) Tight wait_timeout=2 with poll_interval=3 & Auto stable_sec must NOT self-timeout
            class _StaticFileTr:
                def list_dir(self, remote_dir):
                    return [{"name": "OK_TIGHT.txt", "size": 30, "mtime_str": "Dec 17 11:00", "mtime": 10.0}]
                def download(self, remote_dir, filename, local_path):
                    with open(local_path, "wb") as fp:
                        fp.write(b"TIGHT_TIMEOUT_OK\n")

            r_tight = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "OK_*.txt",
                "local_out_dir": td,
                "wait_timeout": "2",
                "poll_interval": "3",
                "stable_sec": "",
                "only_newer": "no",
            }, {}, transport_override=_StaticFileTr())
            self.assertTrue(r_tight["ok"], f"Tight wait_timeout with Auto stable_sec failed: {r_tight}")
            self.assertEqual(r_tight["vars"]["MFT_OUT_NAME"], "OK_TIGHT.txt")

            # 2) Trailing-slash ready_pattern returns clean ok=False (never uncaught exception)
            r_bad = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "*.txt",
                "ready_pattern": "/ifs/flags/",
                "local_out_dir": td,
                "wait_timeout": "2",
                "poll_interval": "0.1",
            }, {}, transport_override=_StaticFileTr())
            self.assertFalse(r_bad["ok"])
            self.assertIn("belum menyertakan nama file", r_bad["vars"]["MFT_ERR"].lower())

            # 3) send_wait + only_newer=yes snapshots old Ready File & waits for NEW Ready File
            in_file = os.path.join(td, "REQ_01.txt")
            with open(in_file, "w", encoding="utf-8") as fp:
                fp.write("SEND_DATA\n")

            class _SendWaitReadySnapTr:
                def __init__(self):
                    self.calls = 0
                def upload(self, lf, rdir):
                    return os.path.basename(lf)
                def list_dir(self, remote_dir):
                    self.calls += 1
                    # Call 1: pre-upload snapshot (old DATA & old DONE)
                    # Call 2: after upload, new DATA appears, but still only old DONE
                    if self.calls == 1:
                        return [
                            {"name": "DATA_OLD.txt", "size": 10, "mtime_str": "Dec 16 10:00", "mtime": 1.0},
                            {"name": "DONE_OLD.ok", "size": 0, "mtime_str": "Dec 16 10:00", "mtime": 1.0},
                        ]
                    if self.calls == 2:
                        return [
                            {"name": "DATA_OLD.txt", "size": 10, "mtime_str": "Dec 16 10:00", "mtime": 1.0},
                            {"name": "DONE_OLD.ok", "size": 0, "mtime_str": "Dec 16 10:00", "mtime": 1.0},
                            {"name": "DATA_NEW.txt", "size": 25, "mtime_str": "Dec 17 10:00", "mtime": 2.0},
                        ]
                    # Call 3+: new 0-byte trigger file DONE_NEW.ok arrives!
                    return [
                        {"name": "DATA_OLD.txt", "size": 10, "mtime_str": "Dec 16 10:00", "mtime": 1.0},
                        {"name": "DONE_OLD.ok", "size": 0, "mtime_str": "Dec 16 10:00", "mtime": 1.0},
                        {"name": "DATA_NEW.txt", "size": 25, "mtime_str": "Dec 17 10:00", "mtime": 2.0},
                        {"name": "DONE_NEW.ok", "size": 0, "mtime_str": "Dec 17 10:01", "mtime": 3.0},
                    ]
                def download(self, remote_dir, filename, local_path):
                    with open(local_path, "wb") as fp:
                        fp.write(b"FRESH_RESULT_AFTER_0BYTE_READY\n")

            tr_sw = _SendWaitReadySnapTr()
            r_sw = integ.execute_mft_sftp({
                "mode": "send_wait",
                "local_in": in_file,
                "remote_in_dir": "/ifs/in",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "DATA_*.txt",
                "ready_pattern": "DONE_*.ok",
                "only_newer": "yes",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "stable_sec": "0.1",
                "wait_timeout": "5",
            }, {}, transport_override=tr_sw)
            self.assertTrue(r_sw["ok"], f"send_wait ready snapshot failed: {r_sw}")
            self.assertEqual(r_sw["vars"]["MFT_READY_FILE"], "DONE_NEW.ok")
            self.assertEqual(r_sw["vars"]["MFT_OUT_NAME"], "DATA_NEW.txt")
            self.assertGreaterEqual(tr_sw.calls, 4)

            # 4) wait_timeout=0 (no limit) stops cleanly when safety signals Stop
            class _StopOnSecondPoll:
                def __init__(self):
                    self.n = 0
                def check_pause_and_stop(self, ctx=""):
                    self.n += 1
                    if self.n >= 2:
                        raise RuntimeError("USER_STOPPED_TEST")

            class _AlwaysEmptyTr:
                def list_dir(self, remote_dir):
                    return []

            r_nolim = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "NEVER_*.txt",
                "local_out_dir": td,
                "wait_timeout": "0",
                "poll_interval": "0.1",
                "only_newer": "no",
            }, {}, safety=_StopOnSecondPoll(), transport_override=_AlwaysEmptyTr())
            self.assertFalse(r_nolim["ok"])
            self.assertIn("USER_STOPPED_TEST", r_nolim["vars"]["MFT_ERR"])


class Test59V2217AnchorFirstDualDownloadAndDynamicCard(unittest.TestCase):
    """v22.17 Final: MFT Anchor-First Dual Download (xyzO* 1st -> xyz* 2nd), Flexible IFS Cleanup Matrix, and Dynamic Download-Only Anchor UI."""

    def test_v22_17_anchor_first_then_output_same_folder_xyz_xyzo(self):
        class _XyzAnchorTransport:
            def __init__(self):
                self.polls = 0
                self.downloaded = []

            def list_dir(self, remote_dir):
                self.polls += 1
                # Poll 1: data file still growing, no anchor yet
                if self.polls == 1:
                    return [{"name": "xyz20261217.txt", "size": 50, "mtime_str": "Dec 17 12:00", "mtime": 1.0}]
                # Poll 2+: anchor xyzO20261217.txt arrives alongside final xyz20261217.txt
                return [
                    {"name": "xyz20261217.txt", "size": 128, "mtime_str": "Dec 17 12:01", "mtime": 2.0},
                    {"name": "xyzO20261217.txt", "size": 12, "mtime_str": "Dec 17 12:01", "mtime": 3.0},
                ]

            def download(self, remote_dir, filename, local_path):
                self.downloaded.append((remote_dir, filename))
                payload = b"ANCHOR_OK\n" if filename.startswith("xyzO") else b"000100OK  REAL_OUTPUT\n"
                with open(local_path, "wb") as fp:
                    fp.write(payload)

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2217_xyzo_") as td:
            tr = _XyzAnchorTransport()
            res = integ.execute_mft_sftp({
                "mode": "wait_download",
                "remote_out_dir": "/ifs/out",
                "wait_pattern": "xyz*",
                "ready_pattern": "xyzO*",
                "local_out_dir": td,
                "poll_interval": "0.1",
                "stable_sec": "0.1",
                "wait_timeout": "5",
                "only_newer": "no",
                "read_as": "text",
            }, {}, transport_override=tr)

            self.assertTrue(res["ok"], f"Anchor-first dual download failed: {res}")
            # MUST download anchor xyzO* FIRST, then real output xyz* SECOND!
            self.assertEqual(tr.downloaded, [
                ("/ifs/out", "xyzO20261217.txt"),
                ("/ifs/out", "xyz20261217.txt"),
            ])
            self.assertEqual(res["vars"]["MFT_READY_FILE"], "xyzO20261217.txt")
            self.assertEqual(res["vars"]["MFT_OUT_NAME"], "xyz20261217.txt")
            anchor_local = res["vars"]["MFT_READY_PATH"]
            output_local = res["vars"]["MFT_OUT_FILE"]
            self.assertTrue(os.path.isfile(anchor_local), "Anchor file must be downloaded locally")
            self.assertTrue(os.path.isfile(output_local), "Output file must be downloaded locally")
            with open(anchor_local, encoding="utf-8") as fp:
                self.assertEqual(fp.read().strip(), "ANCHOR_OK")
            with open(output_local, encoding="utf-8") as fp:
                self.assertEqual(fp.read().strip(), "000100OK  REAL_OUTPUT")
            self.assertEqual(res["vars"]["MFT_CONTENT"].strip(), "000100OK  REAL_OUTPUT")

            # Runner _exec_mft_sftp must record BOTH anchor and output files in self.artifacts
            cfg = {"headers": {"mode": "none", "log_dir": os.path.join(td, "logs")}, "setup": []}
            ex = engine.RPAEngine(cfg)
            with mock.patch.object(engine, "execute_mft_sftp", return_value=res):
                ex._exec_mft_sftp({"type": "mft_sftp", "mode": "wait_download"})
            self.assertIn(anchor_local, ex.artifacts)
            self.assertIn(output_local, ex.artifacts)

    def test_v22_17_ifs_cleanup_matrix_same_keep_delete_move(self):
        def _run_case(after_dl, ready_cleanup, move_dir=""):
            class _CleanTr:
                def __init__(self):
                    self.downloaded = []
                    self.deleted = []
                    self.moved = []
                def list_dir(self, remote_dir):
                    return [
                        {"name": "xyzO_01.ok", "size": 5, "mtime_str": "", "mtime": 2.0},
                        {"name": "xyz_01.txt", "size": 20, "mtime_str": "", "mtime": 1.0},
                    ]
                def download(self, remote_dir, filename, local_path):
                    self.downloaded.append(filename)
                    with open(local_path, "wb") as fp:
                        fp.write(b"DATA_PAYLOAD\n")
                def delete(self, remote_dir, filename):
                    self.deleted.append((remote_dir, filename))
                def move(self, remote_dir, filename, target_dir):
                    self.moved.append((remote_dir, filename, target_dir))

            with tempfile.TemporaryDirectory(prefix="rpa_ut_v2217_clean_") as td:
                tr = _CleanTr()
                step = {
                    "mode": "wait_download",
                    "remote_out_dir": "/ifs/out",
                    "wait_pattern": "xyz*",
                    "ready_pattern": "xyzO*",
                    "local_out_dir": td,
                    "poll_interval": "0.05",
                    "stable_sec": "0.05",
                    "wait_timeout": "5",
                    "only_newer": "no",
                    "after_download": after_dl,
                    "ready_cleanup": ready_cleanup,
                    "move_dir": move_dir,
                }
                res = integ.execute_mft_sftp(step, {}, transport_override=tr)
                self.assertTrue(res["ok"], f"Case ({after_dl}, {ready_cleanup}) failed: {res}")
                self.assertEqual(tr.downloaded, ["xyzO_01.ok", "xyz_01.txt"])
                return tr.deleted, tr.moved

        # 1) Default ready_cleanup="same" + after_download="delete" -> deletes BOTH anchor & output
        d1, m1 = _run_case("delete", "same")
        self.assertEqual(set(d1), {("/ifs/out", "xyz_01.txt"), ("/ifs/out", "xyzO_01.ok")})
        self.assertEqual(m1, [])

        # 2) after_download="delete" + ready_cleanup="keep" -> deletes ONLY output, keeps anchor on IFS
        d2, m2 = _run_case("delete", "keep")
        self.assertEqual(d2, [("/ifs/out", "xyz_01.txt")])
        self.assertEqual(m2, [])

        # 3) after_download="keep" + ready_cleanup="delete" -> deletes ONLY anchor, keeps output on IFS
        d3, m3 = _run_case("keep", "delete")
        self.assertEqual(d3, [("/ifs/out", "xyzO_01.ok")])
        self.assertEqual(m3, [])

        # 4) after_download="keep" + ready_cleanup="move" -> moves ONLY anchor to archive dir
        d4, m4 = _run_case("keep", "move", move_dir="/ifs/arc")
        self.assertEqual(d4, [])
        self.assertEqual(m4, [("/ifs/out", "xyzO_01.ok", "/ifs/arc")])

    def test_v22_17_dynamic_card_toggle_download_only_and_autocomplete(self):
        import studio_ui as ui
        html = ui.HTML_APP

        # 1. Dynamic anchor toggle is gated inside showWait (download modes only), hidden by default when unchecked
        self.assertIn('const anchorOpen = showWait && Boolean(readyPatVal || s._show_anchor);', html)
        self.assertIn('<input type="checkbox" data-mft-anchor-toggle="1"', html)
        self.assertIn('${anchorOpen ? `<div class="mft-ready-box', html)
        self.assertIn('Same as Output (Keep / Delete / Move)', html)
        self.assertIn('Keep Anchor on IFS', html)
        self.assertIn('Delete Anchor from IFS', html)
        self.assertIn('Move Anchor to Archive Dir', html)

        # 2. Node.js runtime verification: upload mode ignores ready_pattern for summary & autocomplete, download mode exposes MFT_READY_FILE + MFT_READY_PATH
        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        self.assertIsNotNone(m_sc)
        js_src = m_sc.group(1)

        def _grab(pattern):
            m = re.search(pattern, js_src, re.S)
            self.assertIsNotNone(m, f"JS snippet not found: {pattern[:60]}")
            return m.group(0)

        snippet_badge = _grab(r"function getUnifiedStepBadgeAndSummary\(s\) \{.*?\n\}")
        snippet_extract = _grab(r"function parseExtractRulesToList\(specStr\) \{.*?\n\}\n\nfunction serializeExtractRulesList\(list\) \{.*?\n\}")
        snippet_collect = _grab(r"function _cleanVarNameJS\(raw\) \{.*?\nfunction hideVarAutocomplete\(\)")
        snippet_collect = snippet_collect[:snippet_collect.rfind("function hideVarAutocomplete()")]

        harness = (
            "const CMD_TITLES = { mft_sftp: 'MFT / SFTP' };\n"
            "const BUILTIN_VARS = ['MFT_READY_FILE', 'MFT_READY_PATH'];\n"
            "let excelColsCache = [];\n"
            "const liveTestVarsCache = new Set();\n"
            "const liveTestBodiesCache = {};\n"
            "let cfgObj = { setup: [], loop: [], end: [], on_error: [], subs: {}, tables: [] };\n"
            "function escAttr(s){ return String(s||''); }\n"
            "function escJsStr(s){ return String(s||''); }\n"
            + snippet_extract + "\n"
            + snippet_badge + "\n"
            + snippet_collect + "\n"
            + """
            const up = { type: 'mft_sftp', mode: 'upload', local_in: 'in.txt', wait_pattern: 'xyz*', ready_pattern: 'xyzO*' };
            const upBadge = getUnifiedStepBadgeAndSummary(up);
            if (upBadge.summary.includes('anchor')) throw new Error('Upload mode must NOT show anchor summary: ' + JSON.stringify(upBadge));
            const upVars = collectStepProducedVars(up).vars.map(v => v.name);
            if (upVars.includes('MFT_READY_FILE') || upVars.includes('MFT_READY_PATH')) throw new Error('Upload mode must NOT emit anchor vars: ' + JSON.stringify(upVars));

            const dl = { type: 'mft_sftp', mode: 'send_wait', wait_pattern: 'xyz*', ready_pattern: 'xyzO*' };
            const dlVars = collectStepProducedVars(dl).vars.map(v => v.name);
            if (!dlVars.includes('MFT_READY_FILE') || !dlVars.includes('MFT_READY_PATH')) throw new Error('Download mode missing anchor vars: ' + JSON.stringify(dlVars));
            console.log('JS_V2217_ANCHOR_DYNAMIC_OK');
            """
        )
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=10)
        self.assertEqual(res.returncode, 0, f"Node v22.17 test failed: {res.stderr}")
        self.assertIn("JS_V2217_ANCHOR_DYNAMIC_OK", res.stdout)

        # 3. Zero version in visible UI & Copyright check
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Hendrawan CBS 2026", vis)


class Test60V2218SqlDb2QueryModifyTransactionAndExport(unittest.TestCase):
    """v22.18: Unified SQL (DB2 / ODBC / ACS / SQLite) Query, Modify, 5-Card & 100-Row Transactions, 4-Format Export & Live Data Grid UI."""

    def _create_sample_sqlite(self, db_path):
        import sqlite3
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE MASTER_REK ("
            "ID INTEGER PRIMARY KEY, "
            "NO_REK TEXT UNIQUE NOT NULL, "
            "NAMA TEXT NOT NULL, "
            "CABANG TEXT NOT NULL, "
            "SALDO INTEGER NOT NULL, "
            "STATUS TEXT NOT NULL)"
        )
        rows = [
            (1, "00012345", "BUDI SANTOSO", "010", 5000000, "AKTIF"),
            (2, "00067890", "O'BRIEN KUSUMA", "010", 12500000, "AKTIF"),
            (3, "00099901", "SITI RAHMA", "020", 8750000, "PENDING"),
        ]
        conn.executemany("INSERT INTO MASTER_REK VALUES (?, ?, ?, ?, ?, ?)", rows)
        conn.commit()
        conn.close()

    def test_v22_18_sql_query_multi_row_col_access_foreach_and_4format_export(self):
        import csv
        import json
        import openpyxl
        import rpa_integrations as integ
        import rpa_table_core as core
        import rpa_engine_as400 as eng

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2218_q_") as td:
            db_path = os.path.join(td, "test_db2_sim.db")
            self._create_sample_sqlite(db_path)

            xlsx_out = os.path.join(td, "hasil_query.xlsx")
            step_q = {
                "type": "sql_exec",
                "mode": "query",
                "driver": "sqlite",
                "db_path": db_path,
                "sql": "SELECT NO_REK, NAMA, CABANG, SALDO, STATUS FROM MASTER_REK ORDER BY ID",
                "max_rows": "500",
                "export_fmt": "xlsx",
                "export_path": xlsx_out,
                "export_sheet": "Laporan_SQL",
                "extract": "NAMA_BARIS2 = sql_cell:2,NAMA\nSEMUA_REK = sql_cell:*,NO_REK",
            }
            res = integ.execute_sql_step(step_q, {})
            self.assertTrue(res["ok"], f"SQL query failed: {res}")
            v = res["vars"]
            self.assertTrue(v["SQL_OK"])
            self.assertEqual(v["SQL_ROW_COUNT"], 3)
            self.assertEqual(v["SQL_COL_COUNT"], 5)
            self.assertEqual(v["SQL_COL_NO_REK"], "00012345")
            self.assertEqual(v["SQL_COL_NAMA"], "BUDI SANTOSO")
            self.assertEqual(v["SQL_R2_NAMA"], "O'BRIEN KUSUMA")
            self.assertEqual(v["SQL_R3_SALDO"], "8750000")
            self.assertEqual(v["NAMA_BARIS2"], "O'BRIEN KUSUMA")
            self.assertEqual(v["SEMUA_REK_COUNT"], 3)
            self.assertEqual(v["SEMUA_REK_1"], "00012345")
            self.assertEqual(v["SEMUA_REK_3"], "00099901")

            self.assertEqual(core.eval_expr('sql_cell([SQL_JSON], 3, "NO_REK")', v, {}), "00099901")
            self.assertEqual(core.eval_expr('sql_cell([SQL_JSON], 2, "SALDO")', v, {}), "12500000")

            self.assertTrue(os.path.isfile(xlsx_out))
            wb = openpyxl.load_workbook(xlsx_out, data_only=True)
            self.assertIn("Laporan_SQL", wb.sheetnames)
            ws = wb["Laporan_SQL"]
            self.assertEqual(ws.cell(1, 1).value, "NO_REK")
            self.assertEqual(ws.cell(2, 1).value, "00012345")
            self.assertEqual(ws.cell(3, 2).value, "O'BRIEN KUSUMA")
            wb.close()

            for fmt, ext, delim in [("csv", ".csv", ","), ("txt", ".txt", "|"), ("json", ".json", "")]:
                out_p = os.path.join(td, f"exp{ext}")
                st_e = dict(step_q, export_fmt=fmt, export_path=out_p, export_delim=delim, extract="")
                r_e = integ.execute_sql_step(st_e, {})
                self.assertTrue(r_e["ok"], f"Export {fmt} failed: {r_e}")
                self.assertTrue(os.path.isfile(out_p))
                with open(out_p, "r", encoding="utf-8-sig") as fp:
                    txt = fp.read()
                self.assertIn("00012345", txt)
                if fmt == "json":
                    parsed = json.loads(txt)
                    self.assertEqual(len(parsed), 3)
                    self.assertEqual(parsed[0]["NO_REK"], "00012345")
                elif fmt == "csv":
                    rows_csv = list(csv.reader(txt.splitlines()))
                    self.assertEqual(rows_csv[1][0], "00012345")
                elif fmt == "txt":
                    self.assertIn("00012345|BUDI SANTOSO", txt)

            dsl = (
                "mode: none\n"
                f'log_dir: {os.path.join(td, "logs")}\n'
                "audit_pack: no\n"
                "[SETUP]\n"
                f'sql_exec: mode=query | driver="sqlite" | db_path="{db_path}" | sql="SELECT NO_REK, NAMA FROM MASTER_REK ORDER BY ID" | export_fmt=csv | export_path="{os.path.join(td, "auto_exp.csv")}"\n'
                'var: [JOINED] = ""\n'
                'for_each: [SQL_JSON] | mode=json | prefix=ROW {\n'
                '  var: [JOINED] = [JOINED] + [ROW_NO_REK] + ";"\n'
                "}\n"
            )
            cfg = core.parse_config(dsl, name="sql_foreach_test")
            self.assertFalse(core.workflow_requires_5250(cfg))
            runner = eng.RPAEngine(cfg)
            rc = runner.run()
            self.assertEqual(rc, 0)
            self.assertEqual(runner.vars.get("JOINED"), "00012345;00067890;00099901;")
            self.assertIn(os.path.join(td, "auto_exp.csv"), runner.artifacts)

    def test_v22_18_sql_5card_and_100row_all_or_nothing_commit_rollback_and_antilock(self):
        import sqlite3
        import rpa_table_core as core
        import rpa_engine_as400 as eng

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2218_tx_") as td:
            db_path = os.path.join(td, "tx_demo.db")
            self._create_sample_sqlite(db_path)

            def _read_statuses():
                c = sqlite3.connect(db_path)
                res = dict(c.execute("SELECT ID, STATUS FROM MASTER_REK ORDER BY ID").fetchall())
                cnt = c.execute("SELECT COUNT(*) FROM MASTER_REK").fetchone()[0]
                c.close()
                return res, cnt

            dsl_5_fail = (
                "mode: none\n"
                f'log_dir: {os.path.join(td, "logs1")}\n'
                "audit_pack: no\n"
                "[SETUP]\n"
                f'sql_exec: mode=tx | tx_action=begin | driver="sqlite" | db_path="{db_path}"\n'
                f'sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="UPDATE MASTER_REK SET STATUS = \'STEP1\' WHERE ID = 1"\n'
                f'sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="UPDATE MASTER_REK SET STATUS = \'STEP2\' WHERE ID = 2"\n'
                f'sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="UPDATE MASTER_REK SET STATUS = \'STEP3\' WHERE ID = 3"\n'
                f'sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="INSERT INTO MASTER_REK VALUES (4, \'00044444\', \'CARD 4\', \'030\', 1000, \'NEW\')"\n'
                f'sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="INSERT INTO MASTER_REK VALUES (5, \'00012345\', \'DUP FAIL\', \'030\', 1000, \'ERR\')"\n'
                "if: [SQL_OK] == True {\n"
                f'  sql_exec: mode=tx | tx_action=commit | driver="sqlite" | db_path="{db_path}"\n'
                "} else {\n"
                f'  sql_exec: mode=tx | tx_action=rollback | driver="sqlite" | db_path="{db_path}"\n'
                "}\n"
            )
            r1 = eng.RPAEngine(core.parse_config(dsl_5_fail, name="tx_5_fail"))
            self.assertEqual(r1.run(), 0)
            self.assertEqual(r1.vars.get("SQL_TX_STATUS"), "ROLLED_BACK")
            st_a, cnt_a = _read_statuses()
            self.assertEqual(cnt_a, 3, "Card #4 insert must be rolled back!")
            self.assertEqual(st_a, {1: "AKTIF", 2: "AKTIF", 3: "PENDING"})

            dsl_5_ok = dsl_5_fail.replace("'00012345', 'DUP FAIL'", "'00055555', 'CARD 5 OK'")
            r2 = eng.RPAEngine(core.parse_config(dsl_5_ok, name="tx_5_ok"))
            self.assertEqual(r2.run(), 0)
            self.assertEqual(r2.vars.get("SQL_TX_STATUS"), "COMMITTED")
            st_b, cnt_b = _read_statuses()
            self.assertEqual(cnt_b, 5)
            self.assertEqual(st_b[1], "STEP1")
            self.assertEqual(st_b[2], "STEP2")
            self.assertEqual(st_b[3], "STEP3")

            c_init = sqlite3.connect(db_path)
            c_init.execute("CREATE TABLE BATCH100 (SEQ INTEGER PRIMARY KEY, VAL TEXT NOT NULL)")
            c_init.commit()
            c_init.close()

            dsl_100_fail = (
                "mode: none\n"
                f'log_dir: {os.path.join(td, "logs3")}\n'
                "audit_pack: no\n"
                "[SETUP]\n"
                f'sql_exec: mode=tx | tx_action=begin | driver="sqlite" | db_path="{db_path}"\n'
                "var: [I] = 0\n"
                "var: [ALL_OK] = True\n"
                "while: [I] < 100, max_loop: 105 {\n"
                "  var: [I] = [I] + 1\n"
                "  if: [I] == 67 {\n"
                f'    sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="INSERT INTO BATCH100 (SEQ, VAL) VALUES (1, \'DUP_AT_67\')"\n'
                "  } else {\n"
                f'    sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="INSERT INTO BATCH100 (SEQ, VAL) VALUES ([I], \'OK\')"\n'
                "  }\n"
                "  if: [SQL_OK] == False {\n"
                "    var: [ALL_OK] = False\n"
                "    break\n"
                "  }\n"
                "}\n"
                "if: [ALL_OK] == True {\n"
                f'  sql_exec: mode=tx | tx_action=commit | driver="sqlite" | db_path="{db_path}"\n'
                "} else {\n"
                f'  sql_exec: mode=tx | tx_action=rollback | driver="sqlite" | db_path="{db_path}"\n'
                "}\n"
            )
            r3 = eng.RPAEngine(core.parse_config(dsl_100_fail, name="tx_100_fail"))
            self.assertEqual(r3.run(), 0)
            self.assertEqual(r3.vars.get("I"), 67)
            c_chk = sqlite3.connect(db_path)
            self.assertEqual(c_chk.execute("SELECT COUNT(*) FROM BATCH100").fetchone()[0], 0)
            c_chk.close()

            dsl_100_ok = dsl_100_fail.replace("if: [I] == 67 {", "if: [I] == 999 {")
            r4 = eng.RPAEngine(core.parse_config(dsl_100_ok, name="tx_100_ok"))
            self.assertEqual(r4.run(), 0)
            c_chk = sqlite3.connect(db_path)
            self.assertEqual(c_chk.execute("SELECT COUNT(*) FROM BATCH100").fetchone()[0], 100)
            c_chk.close()

            dsl_antilock = (
                "mode: none\n"
                f'log_dir: {os.path.join(td, "logs5")}\n'
                "audit_pack: no\n"
                "[SETUP]\n"
                f'sql_exec: mode=tx | tx_action=begin | driver="sqlite" | db_path="{db_path}"\n'
                f'sql_exec: mode=modify | driver="sqlite" | db_path="{db_path}" | sql="INSERT INTO BATCH100 (SEQ, VAL) VALUES (999, \'UNCOMMITTED\')"\n'
                "stop\n"
            )
            r5 = eng.RPAEngine(core.parse_config(dsl_antilock, name="tx_antilock"))
            self.assertEqual(r5.run(), 0)
            c_chk = sqlite3.connect(db_path)
            self.assertEqual(c_chk.execute("SELECT COUNT(*) FROM BATCH100 WHERE SEQ = 999").fetchone()[0], 0)
            c_chk.close()

    def test_v22_18_sql_modify_dry_run_readonly_guard_and_safe_param_binding(self):
        import sqlite3
        import rpa_integrations as integ

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2218_safe_") as td:
            db_path = os.path.join(td, "safe.db")
            self._create_sample_sqlite(db_path)

            st_dry = {
                "type": "sql_exec",
                "mode": "modify",
                "driver": "sqlite",
                "db_path": db_path,
                "sql": "UPDATE MASTER_REK SET STATUS = 'CLOSED' WHERE CABANG = '[CAB]'",
            }
            r_dry = integ.execute_sql_step(st_dry, {"CAB": "010"}, dry_run=True, is_live_test=True)
            self.assertTrue(r_dry["ok"], f"Dry-run failed: {r_dry}")
            self.assertEqual(r_dry["affected"], 2)
            self.assertEqual(r_dry["tx_status"], "DRY_RUN_ROLLED_BACK")
            c = sqlite3.connect(db_path)
            cnt_closed = c.execute("SELECT COUNT(*) FROM MASTER_REK WHERE STATUS = 'CLOSED'").fetchone()[0]
            c.close()
            self.assertEqual(cnt_closed, 0, "Dry-run MUST NOT persist changes!")

            st_bad_q = {
                "type": "sql_exec",
                "mode": "query",
                "driver": "sqlite",
                "db_path": db_path,
                "sql": "DELETE FROM MASTER_REK WHERE ID = 1",
            }
            r_ro = integ.execute_sql_step(st_bad_q, {})
            self.assertFalse(r_ro["ok"])
            self.assertIn("Modify", r_ro["vars"]["SQL_ERR"])

            st_apos = {
                "type": "sql_exec",
                "mode": "query",
                "driver": "sqlite",
                "db_path": db_path,
                "sql": "SELECT NO_REK, NAMA FROM MASTER_REK WHERE NAMA = '[NM]'",
            }
            r_ap = integ.execute_sql_step(st_apos, {"NM": "O'BRIEN KUSUMA"})
            self.assertTrue(r_ap["ok"], f"Apostrophe query failed: {r_ap}")
            self.assertEqual(r_ap["vars"]["SQL_ROW_COUNT"], 1)
            self.assertEqual(r_ap["vars"]["SQL_COL_NO_REK"], "00067890")

            r_inj = integ.execute_sql_step(st_apos, {"NM": "' OR '1'='1"})
            self.assertTrue(r_inj["ok"])
            self.assertEqual(r_inj["vars"]["SQL_ROW_COUNT"], 0, "Parameterized binding must neutralize SQL injection!")

            w1 = integ.detect_dangerous_modify_sql("UPDATE MASTER_REK SET STATUS = 'X'")
            self.assertTrue(any("WHERE" in x for x in w1))
            w2 = integ.detect_dangerous_modify_sql("DELETE FROM MASTER_REK")
            self.assertTrue(any("WHERE" in x for x in w2))
            w3 = integ.detect_dangerous_modify_sql("DROP TABLE MASTER_REK")
            self.assertTrue(any("DROP" in x for x in w3))
            self.assertEqual(integ.detect_dangerous_modify_sql("UPDATE MASTER_REK SET STATUS='X' WHERE ID=1"), [])

    def test_v22_18_db2_odbc_conn_string_inmem_ps_launcher_and_dsl_roundtrip(self):
        import rpa_integrations as integ
        import rpa_table_core as core

        cs_host, auto_drv = integ.build_odbc_connection_string(
            {"driver": "odbc_dsnless", "host": "10.20.2.10", "default_schema": "MYLIB", "naming": "sql", "commit_mode": "cs"},
            username="DBUSR",
            password="SEC",
        )
        self.assertTrue(auto_drv)
        self.assertIn("SYSTEM=10.20.2.10", cs_host)
        self.assertIn("DBQ=MYLIB", cs_host)
        self.assertIn("NAM=0", cs_host)
        self.assertIn("CMT=2", cs_host)
        self.assertIn("UID=DBUSR", cs_host)
        self.assertNotIn("SEC", cs_host, "Password must be passed via env var, never embedded in plaintext conn string")

        cs_dsn, auto_dsn = integ.build_odbc_connection_string({"driver": "odbc_dsn", "dsn": "AS400_PROD"})
        self.assertFalse(auto_dsn)
        self.assertIn("DSN=AS400_PROD", cs_dsn)

        # v22.20: SQL uses Zero-PowerShell JT400 JDBC + Native In-Process odbc32.dll
        jurl = integ.build_jt400_jdbc_url({"host": "10.20.2.10", "default_schema": "MYLIB", "naming": "sql", "commit_mode": "cs"})
        self.assertIn("jdbc:as400://10.20.2.10/MYLIB", jurl)
        self.assertIn("prompt=false", jurl)
        self.assertFalse(hasattr(integ, "PS_ODBC_SQL_WORKER"), "SQL module must NEVER contain PowerShell worker")

        self.assertTrue(core.is_builtin_var("SQL_OK"))
        self.assertTrue(core.is_builtin_var("SQL_JSON"))
        self.assertTrue(core.is_builtin_var("SQL_COL_NAMA"))
        self.assertTrue(core.is_builtin_var("SQL_R12_SALDO"))
        self.assertFalse(core.is_builtin_var("MY_CUSTOM_COL"))

        raw_dsl = (
            "mode: none\n"
            "[SETUP]\n"
            'sql_exec: profile=DB2_CORE | mode=tx | tx_action=begin\n'
            'sql_exec: profile=DB2_CORE | mode=query | sql="SELECT NO_REK, SALDO{NL}FROM MYLIB.MASTER{NL}WHERE CABANG = \'[CAB]\'" | max_rows=200 | export_fmt=xlsx | export_path="out.xlsx" | export_sheet="Data" | extract="S2 = sql_cell:2,SALDO"\n'
            'sql_exec: profile=DB2_CORE | mode=modify | sql="UPDATE MYLIB.MASTER SET STATUS = \'OK\' WHERE NO_REK = \'[NO_REK]\'" | tx_mode=auto | bind_mode=safe\n'
            'sql_exec: profile=DB2_CORE | mode=tx | tx_action=commit\n'
        )
        cfg1 = core.parse_config(raw_dsl, name="sql_rt")
        self.assertFalse(core.workflow_requires_5250(cfg1))
        self.assertEqual(len(cfg1["setup"]), 4)
        self.assertIn("\nFROM MYLIB.MASTER\n", cfg1["setup"][1]["sql"])
        ser = core.serialize_config(cfg1)
        cfg2 = core.parse_config(ser, name="sql_rt2")
        self.assertEqual(len(cfg2["setup"]), 4)
        self.assertEqual(cfg2["setup"][0]["tx_action"], "begin")
        self.assertEqual(cfg2["setup"][1]["export_fmt"], "xlsx")
        self.assertEqual(cfg2["setup"][1]["sql"], cfg1["setup"][1]["sql"])
        self.assertEqual(cfg2["setup"][2]["mode"], "modify")
        self.assertEqual(cfg2["setup"][3]["tx_action"], "commit")

    def test_v22_18_ui_sql_card_data_grid_modify_confirm_and_quality_gates(self):
        import studio_ui as ui
        html = ui.HTML_APP

        for tok in (
            'type: "sql_exec"',
            'id="cp-fields-sql"',
            'id="it-tab-grid"',
            'id="it-pane-grid"',
            'id="sql-modify-confirm-modal"',
            'id="sql-expand-modal"',
            "renderSqlDataGridPanel",
            "openSqlModifyConfirmModal",
            "detectDangerousModifySqlJS",
            "formatSqlBasicJS",
            "Export Result to File (Optional)",
            'val: "sql_cell"',
        ):
            self.assertIn(tok, html, f"Missing v22.18 UI token: {tok}")

        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        self.assertIsNotNone(m_sc)
        js_src = m_sc.group(1)

        def _grab(pattern):
            m = re.search(pattern, js_src, re.S)
            self.assertIsNotNone(m, f"JS snippet not found: {pattern[:60]}")
            return m.group(0)

        sn_badge = _grab(r"function getUnifiedStepBadgeAndSummary\(s\) \{.*?\n\}")
        sn_ext = _grab(r"function parseExtractRulesToList\(specStr\) \{.*?\n\}\n\nfunction serializeExtractRulesList\(list\) \{.*?\n\}")
        sn_danger = _grab(r"function detectDangerousModifySqlJS\(sqlText\) \{.*?\n\}")
        sn_fmt = _grab(r"function formatSqlBasicJS\(sqlText\) \{.*?\n\}")
        sn_col = _grab(r"function _cleanVarNameJS\(raw\) \{.*?\nfunction hideVarAutocomplete\(\)")
        sn_col = sn_col[:sn_col.rfind("function hideVarAutocomplete()")]

        harness = (
            "const CMD_TITLES = { sql_exec: 'SQL (DB2)' };\n"
            "const BUILTIN_VARS = ['SQL_OK', 'SQL_JSON', 'SQL_EXPORT_FILE'];\n"
            "let excelColsCache = [];\n"
            "const liveTestVarsCache = new Set();\n"
            "const liveTestBodiesCache = {};\n"
            "let cfgObj = { setup: [], loop: [], end: [], on_error: [], subs: {}, tables: [] };\n"
            "function escAttr(s){ return String(s||''); }\n"
            "function escJsStr(s){ return String(s||''); }\n"
            + sn_ext + "\n"
            + sn_badge + "\n"
            + sn_danger + "\n"
            + sn_fmt + "\n"
            + sn_col + "\n"
            + """
            const qStep = { type: 'sql_exec', profile: 'DB2_PROD', mode: 'query', sql: 'SELECT * FROM T', export_fmt: 'xlsx', extract: 'REK_ALL = sql_cell:*,NO_REK' };
            const qb = getUnifiedStepBadgeAndSummary(qStep);
            if (!qb.modeChip.includes('XLSX')) throw new Error('Expected XLSX chip: ' + JSON.stringify(qb));
            const qv = collectStepProducedVars(qStep).vars.map(v => v.name);
            if (!qv.includes('SQL_EXPORT_FILE') || !qv.includes('REK_ALL_COUNT')) throw new Error('Missing sql vars: ' + JSON.stringify(qv));
            const rules = parseExtractRulesToList('A = sql_cell:2,SALDO');
            if (rules.length !== 1 || rules[0].mode !== 'sql_cell' || rules[0].row !== '2' || rules[0].col !== 'SALDO') throw new Error('sql_cell parse fail');
            if (serializeExtractRulesList(rules) !== 'A = sql_cell:2,SALDO') throw new Error('sql_cell serialize fail');
            if (detectDangerousModifySqlJS('UPDATE T SET A=1').length !== 1) throw new Error('danger detect fail');
            if (!formatSqlBasicJS('SELECT A FROM T WHERE B=1').includes('\\nFROM')) throw new Error('format fail');
            console.log('JS_V2218_SQL_OK');
            """
        )
        res = subprocess.run(["node", "-e", harness], capture_output=True, text=True, timeout=10)
        self.assertEqual(res.returncode, 0, f"Node v22.18 test failed: {res.stderr}")
        self.assertIn("JS_V2218_SQL_OK", res.stdout)

        body = html.split("<script>", 1)[0]
        self.assertEqual(len(re.findall(r"<div\b", body, re.I)), len(re.findall(r"</div\s*>", body, re.I)))
        ids = re.findall(r'\bid="([^"]+)"', body)
        self.assertEqual(len(ids), len(set(ids)))
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Hendrawan CBS 2026", vis)


class Test61V2219SqlSimpleLoginGroupAndWinError5Fix(unittest.TestCase):
    """v22.19: Fix [WinError 5] PowerShell launcher, pre-run DB2 login validation,
    general Group/Execute mode aliases, and simplified SQL card with zero Transaction wording."""

    def test_v22_19_ps_inmem_launcher_no_executionpolicy_and_winerror5_fallback(self):
        import rpa_integrations as integ

        # Superseded cleanly in v22.20: PowerShell completely removed from SQL module
        # to guarantee zero [WinError 5] and zero corporate AV/EDR quarantine!
        self.assertFalse(hasattr(integ, "_build_ps_inmem_args"))
        self.assertFalse(hasattr(integ, "PS_ODBC_SQL_WORKER"))
        self.assertIs(integ.OdbcSqlSession, integ.NativeOdbcSqlSession)

    def test_v22_19_sql_pre_run_login_validation_before_powershell(self):
        import rpa_integrations as integ

        with mock.patch("subprocess.Popen") as mocked_popen:
            # 1. Missing Host/IP & Profile -> must fail cleanly with LOGIN_REQ before spawning PowerShell
            r_no_host = integ.execute_sql_step(
                {"type": "sql_exec", "mode": "query", "driver": "auto", "sql": "SELECT 1 FROM SYSIBM.SYSDUMMY1"},
                {},
            )
            self.assertFalse(r_no_host["ok"])
            self.assertEqual(r_no_host["sqlstate"], "LOGIN_REQ")
            self.assertIn("Assets", r_no_host["vars"]["SQL_ERR"])
            self.assertEqual(mocked_popen.call_count, 0, "Must NOT spawn PowerShell when Host/IP is empty")

            # 2. Host provided but Username/Auth Vault missing -> must also fail with LOGIN_REQ before PowerShell
            r_no_user = integ.execute_sql_step(
                {"type": "sql_exec", "mode": "query", "driver": "auto", "host": "10.20.2.10", "sql": "SELECT 1 FROM SYSIBM.SYSDUMMY1"},
                {},
            )
            self.assertFalse(r_no_user["ok"])
            self.assertEqual(r_no_user["sqlstate"], "LOGIN_REQ")
            self.assertIn("Login", r_no_user["vars"]["SQL_ERR"])
            self.assertEqual(mocked_popen.call_count, 0, "Must NOT spawn PowerShell when Login user is empty")

    def test_v22_19_sql_general_group_and_execute_mode_aliases(self):
        import sqlite3
        import rpa_integrations as integ

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2219_grp_") as td:
            db_path = os.path.join(td, "group.db")
            c = sqlite3.connect(db_path)
            c.execute("CREATE TABLE ITEMS (ID INTEGER PRIMARY KEY, VAL TEXT)")
            c.execute("INSERT INTO ITEMS VALUES (1, 'INIT')")
            c.commit()
            c.close()

            mgr = integ.SqlSessionManager()
            try:
                # Group mode + Execute mode -> Rollback leaves table unchanged
                r_b = integ.execute_sql_step({"type": "sql_exec", "mode": "group", "tx_action": "begin", "driver": "sqlite", "db_path": db_path}, {}, session_mgr=mgr)
                self.assertTrue(r_b["ok"], r_b)
                r_e1 = integ.execute_sql_step({"type": "sql_exec", "mode": "execute", "driver": "sqlite", "db_path": db_path, "sql": "INSERT INTO ITEMS VALUES (2, 'A')"}, {}, session_mgr=mgr)
                self.assertTrue(r_e1["ok"], r_e1)
                r_e2 = integ.execute_sql_step({"type": "sql_exec", "mode": "execute", "driver": "sqlite", "db_path": db_path, "sql": "UPDATE ITEMS SET VAL = 'CHANGED' WHERE ID = 1"}, {}, session_mgr=mgr)
                self.assertTrue(r_e2["ok"], r_e2)
                r_rb = integ.execute_sql_step({"type": "sql_exec", "mode": "group", "tx_action": "rollback", "driver": "sqlite", "db_path": db_path}, {}, session_mgr=mgr)
                self.assertTrue(r_rb["ok"], r_rb)

                c = sqlite3.connect(db_path)
                rows_after_rb = c.execute("SELECT ID, VAL FROM ITEMS ORDER BY ID").fetchall()
                c.close()
                self.assertEqual(rows_after_rb, [(1, "INIT")])

                # Group mode + Execute mode -> Commit persists all changes together
                integ.execute_sql_step({"type": "sql_exec", "mode": "group", "tx_action": "begin", "driver": "sqlite", "db_path": db_path}, {}, session_mgr=mgr)
                integ.execute_sql_step({"type": "sql_exec", "mode": "execute", "driver": "sqlite", "db_path": db_path, "sql": "INSERT INTO ITEMS VALUES (2, 'B')"}, {}, session_mgr=mgr)
                integ.execute_sql_step({"type": "sql_exec", "mode": "execute", "driver": "sqlite", "db_path": db_path, "sql": "UPDATE ITEMS SET VAL = 'SAVED' WHERE ID = 1"}, {}, session_mgr=mgr)
                r_cm = integ.execute_sql_step({"type": "sql_exec", "mode": "group", "tx_action": "commit", "driver": "sqlite", "db_path": db_path}, {}, session_mgr=mgr)
                self.assertTrue(r_cm["ok"], r_cm)

                c = sqlite3.connect(db_path)
                rows_after_cm = c.execute("SELECT ID, VAL FROM ITEMS ORDER BY ID").fetchall()
                c.close()
                self.assertEqual(rows_after_cm, [(1, "SAVED"), (2, "B")])
            finally:
                mgr.close_all(rollback_uncommitted=True)

    def test_v22_19_ui_simplified_sql_card_visible_login_and_zero_transaction_wording(self):
        import studio_ui as ui
        html = ui.HTML_APP

        for tok in (
            "Query (SELECT)",
            "Execute (INSERT / UPDATE / DELETE)",
            "Group Control (Begin / Commit / Rollback)",
            "Begin Group",
            "Commit Group",
            "Rollback Group",
            "+ Setup SQL Login",
            "data-asset-sql-login=\"1\"",
            "SQL Commit Group",
            "Standalone (Not in Group)",
        ):
            self.assertIn(tok, html, f"Missing simplified SQL UI token: {tok}")

        for forbidden in (
            "Transaction (Begin / Commit / Rollback)",
            "Begin Transaction",
            "Commit Transaction",
            "Rollback Transaction",
            "Insert Snippet...",
            "Variable Binding",
            "Driver Override",
            "Override ODBC DSN",
            "transaksi",
            "Transaksi",
        ):
            self.assertNotIn(forbidden, html, f"Forbidden bloated/transaction wording still in studio_ui.py: {forbidden}")

        # SQLite DB Path must not clutter the SQL card itself
        m_card = re.search(r'else if \(s\.type === "sql_exec"\) \{.*?\n    \}', html, flags=re.S)
        self.assertIsNotNone(m_card, "Could not locate sql_exec card renderer")
        self.assertNotIn("SQLite DB Path", m_card.group(0))

        # Verify zero JS syntax errors via node --check
        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        self.assertIsNotNone(m_sc)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(m_sc.group(1))
            js_path = tf.name
        try:
            chk = subprocess.run(["node", "--check", js_path], capture_output=True, text=True, timeout=15)
            self.assertEqual(chk.returncode, 0, f"studio_ui.py JS syntax error: {chk.stderr}")
        finally:
            if os.path.exists(js_path):
                os.remove(js_path)

        body = html.split("<script>", 1)[0]
        self.assertEqual(len(re.findall(r"<div\b", body, re.I)), len(re.findall(r"</div\s*>", body, re.I)))
        ids = re.findall(r'\bid="([^"]+)"', body)
        self.assertEqual(len(ids), len(set(ids)))
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Hendrawan CBS 2026", vis)


class Test62V2220SqlZeroPowerShellJt400AndNativeOdbcDll(unittest.TestCase):
    """v22.20: Zero-PowerShell, Zero-Binary-Drop, Zero-Path-Crawl SQL DB2 drivers:
    1) Native In-Process ctypes odbc32.dll (supports BOTH PCOMM & IBM ACS dynamically, 0 subprocess)
    2) JT400 / IBM ACS JDBC (jt400.jar / acsbundle.jar via plain-text Java source)."""

    def test_v22_20_zero_powershell_zero_shell_zero_binary_blob_in_sql_module(self):
        integ_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rpa_integrations.py")
        with open(integ_path, "r", encoding="utf-8") as _fp:
            src = _fp.read()
        for forbidden in (
            "powershell",
            "PowerShell",
            "-EncodedCommand",
            "-ExecutionPolicy",
            "cmd.exe",
            "wscript",
            "cscript",
            "SysWOW64",
            "PS_ODBC_SQL_WORKER",
            "recursive=True",
        ):
            self.assertNotIn(forbidden, src, f"Forbidden shell/EDR-trigger token found in rpa_integrations.py: {forbidden}")

    def test_v22_20_jt400_jdbc_url_discovery_and_real_java_bridge_ping(self):
        import rpa_integrations as integ

        url = integ.build_jt400_jdbc_url({
            "host": "10.20.2.10",
            "default_schema": "MYLIB",
            "naming": "sql",
            "commit_mode": "cs",
            "use_ssl": "yes",
        })
        self.assertIn("jdbc:as400://10.20.2.10/MYLIB", url)
        self.assertIn("naming=sql", url)
        self.assertIn("prompt=false", url)
        self.assertIn("errors=full", url)
        self.assertIn("transaction isolation=read committed", url)
        self.assertIn("secure=true", url)

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2220_jt400_") as td:
            fake_jar = os.path.join(td, "jt400.jar")
            open(fake_jar, "wb").write(b"PK\x05\x06" + b"\x00" * 18)
            self.assertEqual(integ.find_jt400_jar(fake_jar), fake_jar)

            src_path = integ._ensure_jt400_bridge_source(td)
            self.assertTrue(os.path.isfile(src_path))
            java_bin = integ.find_java_exe()
            if java_bin:
                sess = integ.Jt400JdbcSqlSession(url, jar_path="", java_exe=java_bin, username="USR", password="PWD", bridge_dir=td)
                try:
                    pong = sess._rpc_line("PING")
                    self.assertTrue(pong.get("ok"), f"Live Java bridge PING failed: {pong}")
                    self.assertTrue(bool(pong.get("java")))
                finally:
                    sess.close(rollback_uncommitted=True)

    def test_v22_20_native_odbc_dll_in_process_query_modify_group_mock(self):
        import rpa_integrations as integ

        class _FakeOdbcLib:
            def __init__(self):
                self.connected_cs = ""
                self.autocommit = True
                self.tran_ops = []
                self.exec_sqls = []
                self.bound_params = []
                self._fetch_idx = 0
                self._rows = [("00012345", "BUDI SANTOSO   "), ("00067890", "SITI AMINAH  ")]

            def SQLAllocHandle(self, htype, parent, out_ptr):
                out_ptr._obj.value = 100 + htype
                return 0

            def SQLFreeHandle(self, htype, handle):
                return 0

            def SQLSetEnvAttr(self, henv, attr, val, slen):
                return 0

            def SQLSetConnectAttrW(self, hdbc, attr, val, slen):
                if attr == integ._SQL_ATTR_AUTOCOMMIT:
                    self.autocommit = bool(val.value)
                return 0

            def SQLSetStmtAttrW(self, hstmt, attr, val, slen):
                return 0

            def SQLDriverConnectW(self, hdbc, hwnd, cs, clen, obuf, olen, outlen, prompt):
                self.connected_cs = cs
                return 0

            def SQLDisconnect(self, hdbc):
                return 0

            def SQLEndTran(self, htype, hdbc, comp):
                self.tran_ops.append("COMMIT" if comp == integ._SQL_COMMIT else "ROLLBACK")
                return 0

            def SQLPrepareW(self, hstmt, sql, slen):
                self.exec_sqls.append(sql)
                self._fetch_idx = 0
                return 0

            def SQLBindParameter(self, hstmt, idx, iotype, ctype, sqltype, colsz, dd, valptr, buflen, indptr):
                self.bound_params.append(ctypes.wstring_at(valptr))
                return 0

            def SQLExecute(self, hstmt):
                return 0

            def SQLNumResultCols(self, hstmt, out_cnt):
                out_cnt._obj.value = 2
                return 0

            def SQLDescribeColW(self, hstmt, ci, nbuf, buflen, nlen, dt, csz, dd, nul):
                nbuf.value = "NO_REK" if ci == 1 else "NAMA"
                return 0

            def SQLFetch(self, hstmt):
                if self._fetch_idx >= len(self._rows):
                    return integ._SQL_NO_DATA
                self._fetch_idx += 1
                return 0

            def SQLGetData(self, hstmt, ci, ctype, bufptr, buflen, indptr):
                val = self._rows[self._fetch_idx - 1][ci - 1]
                ctypes.memmove(bufptr, ctypes.create_unicode_buffer(val), (len(val) + 1) * ctypes.sizeof(ctypes.c_wchar))
                indptr._obj.value = len(val) * ctypes.sizeof(ctypes.c_wchar)
                return 0

            def SQLRowCount(self, hstmt, out_cnt):
                out_cnt._obj.value = 3
                return 0

            def SQLGetDiagRecW(self, htype, h, rec, sbuf, nerr, mbuf, mlen, outlen):
                return integ._SQL_NO_DATA

        fake_lib = _FakeOdbcLib()
        with mock.patch("subprocess.Popen") as mocked_popen:
            sess = integ.NativeOdbcSqlSession("DRIVER={AUTO_IBM_ODBC};SYSTEM=10.20.2.10;UID=DBUSR;", auto_detect_driver=True, password="SECRET", timeout=15)
            sess._odbc = fake_lib
            sess.connect()
            self.assertIn("SYSTEM=10.20.2.10", fake_lib.connected_cs)
            self.assertIn("PWD=SECRET", fake_lib.connected_cs)

            rq = sess.query("SELECT NO_REK, NAMA FROM MYLIB.MASTER WHERE CABANG = ?", params=["012"], max_rows=10)
            self.assertTrue(rq["ok"], rq)
            self.assertEqual(rq["columns"], ["NO_REK", "NAMA"])
            self.assertEqual(rq["row_count"], 2)
            self.assertEqual(rq["rows"][0]["NAMA"], "BUDI SANTOSO")
            self.assertEqual(fake_lib.bound_params, ["012"])

            # Dry-run modify must roll back
            rd = sess.modify([{"sql": "UPDATE MYLIB.MASTER SET STATUS = 'X' WHERE CABANG = ?", "params": ["012"]}], use_tx=True, dry_run=True)
            self.assertTrue(rd["ok"])
            self.assertEqual(rd["affected"], 3)
            self.assertEqual(rd["tx_status"], "DRY_RUN_ROLLED_BACK")
            self.assertEqual(fake_lib.tran_ops[-1], "ROLLBACK")

            # Group Begin -> Modify -> Commit
            sess.begin()
            self.assertFalse(fake_lib.autocommit)
            rm = sess.modify([{"sql": "INSERT INTO MYLIB.LOG VALUES (?)", "params": ["OK"]}], use_tx=True, dry_run=False)
            self.assertTrue(rm["ok"])
            self.assertEqual(rm["tx_status"], "IN_GROUP")
            sess.commit()
            self.assertTrue(fake_lib.autocommit)
            self.assertEqual(fake_lib.tran_ops[-1], "COMMIT")
            sess.close()
            self.assertEqual(mocked_popen.call_count, 0, "NativeOdbcSqlSession MUST spawn ZERO child processes!")

    def test_v22_20_dynamic_pcomm_acs_odbc_and_jt400_routing_plus_ui_gates(self):
        import rpa_integrations as integ
        import studio_ui as ui

        # 1. Explicit jt400 routing
        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2220_rt_") as td:
            fake_jar = os.path.join(td, "acsbundle.jar")
            fake_java = os.path.join(td, "java.exe")
            open(fake_jar, "wb").write(b"PK")
            open(fake_java, "wb").write(b"MZ")
            s_jt = integ._create_sql_session(
                {"driver": "jt400", "host": "10.20.2.10", "jt400_jar": fake_jar, "java_exe": fake_java},
                username="USR", password="PWD",
            )
            self.assertIsInstance(s_jt, integ.Jt400JdbcSqlSession)
            self.assertEqual(s_jt.jar_path, fake_jar)

            # 2. Explicit Native ODBC DLL routing (PCOMM or IBM ACS)
            s_odbc = integ._create_sql_session(
                {"driver": "odbc_dsnless", "host": "10.20.2.10"},
                username="USR", password="PWD",
            )
            self.assertIsInstance(s_odbc, integ.NativeOdbcSqlSession)

            # 3. Auto routing on Windows prefers NativeOdbcSqlSession when PCOMM/ACS ODBC driver installed
            with mock.patch("rpa_integrations.os.name", "nt"), \
                 mock.patch("rpa_integrations._pyodbc", None), \
                 mock.patch("rpa_integrations.find_jt400_jar", return_value=""), \
                 mock.patch("rpa_integrations.list_installed_ibm_odbc_drivers", return_value=["iSeries Access ODBC Driver"]):
                s_auto_win = integ._create_sql_session({"driver": "auto", "host": "10.20.2.10"}, username="USR", password="PWD")
                self.assertIsInstance(s_auto_win, integ.NativeOdbcSqlSession)

            # 4. Auto routing falls back dynamically to JT400 / ACS JAR when ODBC driver not installed
            with mock.patch("rpa_integrations.list_installed_ibm_odbc_drivers", return_value=[]), \
                 mock.patch("rpa_integrations.find_jt400_jar", return_value=fake_jar), \
                 mock.patch("rpa_integrations.find_java_exe", return_value=fake_java):
                s_auto_jt = integ._create_sql_session({"driver": "auto", "host": "10.20.2.10"}, username="USR", password="PWD")
                self.assertIsInstance(s_auto_jt, integ.Jt400JdbcSqlSession)

        # 5. UI quality gates in studio_ui.py (v22.22: SQL modal is 100% zero-choice IP + Auth Vault only)
        html = ui.HTML_APP
        for tok in (
            'id="cp-fields-sql"',
            'id="cp-sql-host"',
            'id="cp-sql-authalias"',
        ):
            self.assertIn(tok, html, f"Missing SQL modal UI token: {tok}")

        body = html.split("<script>", 1)[0]
        self.assertEqual(len(re.findall(r"<div\b", body, re.I)), len(re.findall(r"</div\s*>", body, re.I)))
        ids = re.findall(r'\bid="([^"]+)"', body)
        self.assertEqual(len(ids), len(set(ids)))
        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(m_sc.group(1))
            js_path = tf.name
        try:
            chk = subprocess.run(["node", "--check", js_path], capture_output=True, text=True, timeout=15)
            self.assertEqual(chk.returncode, 0, f"studio_ui.py JS syntax error: {chk.stderr}")
        finally:
            if os.path.exists(js_path):
                os.remove(js_path)


class Test63V2221SqlAutoDetectPyodbcPcommAcsAndFallback(unittest.TestCase):
    """v22.21: Zero-Config DB2 SQL Auto-Detection (PCOMM / IBM ACS / pyodbc / Native ODBC DLL / JT400 JAR):
    - Fixes IM002 root causes: blank odbc_driver stays blank (never hardcoded), arch-strict ODBC ranking (64-bit first),
      optional pyodbc engine with multi-driver fallback, AutoFallbackSqlSession, IBM ACS/PCOMM path & .lnk discovery,
      Java 8-25 compatibility (JEP 330 / javac / Nashorn), and simplified IP + Auth Vault UI modal + /api/connections/sql_env."""

    def test_v22_21_normalize_profile_keeps_odbc_driver_blank_for_auto_detect_and_supports_pyodbc(self):
        import rpa_integrations as integ

        prof = integ.normalize_connection_profile({
            "alias": "pub400",
            "kind": "sql",
            "host": "pub400.com",
            "auth_alias": "PUB400",
        })
        self.assertEqual(prof["driver"], "auto")
        self.assertEqual(prof["odbc_driver"], "", "odbc_driver MUST remain blank by default so auto-detect is never bypassed!")
        self.assertEqual(prof["host"], "pub400.com")
        self.assertEqual(prof["auth_alias"], "PUB400")

        cs, auto_det = integ.build_odbc_connection_string(prof, username="USR", password="P;W}D")
        self.assertTrue(auto_det, "Blank odbc_driver MUST produce auto_detect=True")
        self.assertIn("DRIVER={AUTO_IBM_ODBC}", cs)
        self.assertIn("SYSTEM=pub400.com", cs)
        self.assertEqual(integ._odbc_quote_pwd("P;W}D"), "{P;W}}D}")
        self.assertEqual(integ._odbc_quote_pwd("SIMPLE123"), "SIMPLE123")

        prof_pyodbc = integ.normalize_connection_profile({
            "alias": "db_pyodbc",
            "kind": "sql",
            "driver": "pyodbc",
            "host": "10.20.2.10",
            "commit_mode": "all",
        })
        self.assertEqual(prof_pyodbc["driver"], "pyodbc")
        self.assertEqual(prof_pyodbc["commit_mode"], "all")

    def test_v22_21_pyodbc_session_and_multi_driver_fallback_plus_auto_fallback_chain(self):
        import rpa_integrations as integ

        class _FakePyodbcCursor:
            def __init__(self, conn):
                self._conn = conn
                self.description = [("NO_REK",), ("NAMA",)]
                self.rowcount = 2
                self._rows = [("00012345", "BUDI SANTOSO   "), ("00067890", "SITI AMINAH  ")]
                self._idx = 0

            def execute(self, sql, params=()):
                self._conn.executed.append((sql, list(params)))
                self._idx = 0

            def fetchone(self):
                if self._idx >= len(self._rows):
                    return None
                row = self._rows[self._idx]
                self._idx += 1
                return row

            def fetchmany(self, n):
                if self._idx >= len(self._rows):
                    return []
                batch = self._rows[self._idx:self._idx + n]
                self._idx += len(batch)
                return batch

            def close(self):
                pass

        class _FakePyodbcConn:
            def __init__(self, cs):
                self.cs = cs
                self.autocommit = True
                self.timeout = 0
                self.executed = []
                self.ops = []

            def cursor(self):
                return _FakePyodbcCursor(self)

            def commit(self):
                self.ops.append("COMMIT")

            def rollback(self):
                self.ops.append("ROLLBACK")

            def close(self):
                self.ops.append("CLOSE")

        tried_cs = []

        class _FakePyodbcMod:
            def drivers(self):
                return ["IBM i Access ODBC Driver", "IBM i Access ODBC Driver 64-bit"]

            def connect(self, cs, autocommit=True, timeout=30):
                tried_cs.append(cs)
                if "IBM i Access ODBC Driver 64-bit" not in cs:
                    raise RuntimeError("[IM002] [Microsoft][ODBC Driver Manager] Data source name not found and no default driver specified")
                return _FakePyodbcConn(cs)

        fake_mod = _FakePyodbcMod()
        with mock.patch("rpa_integrations._pyodbc", fake_mod), \
             mock.patch("rpa_integrations.list_installed_ibm_odbc_drivers", return_value=["IBM i Access ODBC Driver", "IBM i Access ODBC Driver 64-bit"]):
            # Legacy saved profile had hardcoded 32-bit driver name -> PyodbcSqlSession MUST still fall back cleanly to 64-bit!
            sess = integ.PyodbcSqlSession(
                "DRIVER={IBM i Access ODBC Driver};SYSTEM=pub400.com;UID=USR;",
                auto_detect_driver=False,
                password="P;WD",
                timeout=15,
            )
            sess.connect()
            self.assertGreaterEqual(len(tried_cs), 2)
            self.assertIn("IBM i Access ODBC Driver 64-bit", sess.engine_label)
            self.assertIn("PWD={P;WD}", sess.conn.cs)

            rq = sess.query("SELECT NO_REK, NAMA FROM MYLIB.MASTER WHERE CAB = ?", params=["012"], max_rows=10)
            self.assertTrue(rq["ok"], rq)
            self.assertEqual(rq["row_count"], 2)
            self.assertEqual(rq["rows"][0]["NAMA"], "BUDI SANTOSO")

            sess.begin()
            self.assertFalse(sess.conn.autocommit)
            rm = sess.modify([{"sql": "INSERT INTO MYLIB.LOG VALUES (?)", "params": ["OK"]}], use_tx=True, dry_run=False)
            self.assertTrue(rm["ok"])
            self.assertEqual(rm["tx_status"], "IN_GROUP")
            sess.commit()
            self.assertTrue(sess.conn.autocommit)
            self.assertEqual(sess.conn.ops[-1], "COMMIT")
            sess.close()

        # AutoFallbackSqlSession: falls back on IM002, but MUST NOT swallow real auth error (28000)
        class _FailIm002Sess:
            in_tx = False
            engine_label = "BrokenODBC"
            def connect(self):
                raise RuntimeError("[IM002/0] Data source name not found")
            def close(self, rollback_uncommitted=True):
                pass

        class _OkBackupSess:
            in_tx = False
            engine_label = "IBM ACS JT400"
            def __init__(self):
                self.connected = False
            def connect(self):
                self.connected = True
            def query(self, sql, params=None, max_rows=5000):
                return {"ok": True, "columns": ["C1"], "rows": [{"C1": "OK"}], "row_count": 1, "truncated": False}
            def close(self, rollback_uncommitted=True):
                pass

        backup = _OkBackupSess()
        auto_s = integ.AutoFallbackSqlSession([_FailIm002Sess(), backup])
        res = auto_s.query("SELECT 1 FROM SYSIBM.SYSDUMMY1")
        self.assertTrue(res["ok"])
        self.assertTrue(backup.connected)
        self.assertEqual(auto_s.engine_label, "IBM ACS JT400")
        auto_s.close()

        class _FailAuthSess:
            in_tx = False
            def connect(self):
                raise RuntimeError("[28000/-30082] Password incorrect")
            def close(self, rollback_uncommitted=True):
                pass

        backup2 = _OkBackupSess()
        auto_auth = integ.AutoFallbackSqlSession([_FailAuthSess(), backup2])
        with self.assertRaises(RuntimeError) as ctx_auth:
            auto_auth.connect()
        self.assertIn("28000", str(ctx_auth.exception))
        self.assertFalse(backup2.connected, "Real auth error MUST NOT be swallowed by driver fallback!")

    def test_v22_21_acs_pcomm_path_derivation_lnk_extract_java8_nashorn_and_detect_sql_env(self):
        import rpa_integrations as integ

        # 1. Architecture-aware IBM ODBC driver ranking (64-bit prefers 64-bit name first!)
        raw_drvs = ["SQL Server", "IBM i Access ODBC Driver", "IBM i Access ODBC Driver 64-bit", "iSeries Access ODBC Driver"]
        ranked_64 = integ._rank_ibm_odbc_drivers(raw_drvs, is_64bit=True)
        self.assertEqual(ranked_64[0], "IBM i Access ODBC Driver 64-bit")
        self.assertNotIn("SQL Server", ranked_64)
        ranked_32 = integ._rank_ibm_odbc_drivers(raw_drvs, is_64bit=False)
        self.assertEqual(ranked_32[0], "IBM i Access ODBC Driver")

        # 2. Pure-Python Windows .lnk / registry path extraction + IBM ACS / PCOMM JAR derivation
        blob = b"\x00\x01C:\\IBM\\ClientSolutions\\Start_Programs\\Windows_x86-64\\acslaunch_win-64.exe\x00" + \
               "D:\\Apps\\IBM\\Client Access\\pcsws.exe".encode("utf-16le")
        extracted = integ._extract_win_paths_from_blob(blob)
        self.assertTrue(any("acslaunch_win-64.exe" in p for p in extracted), extracted)
        self.assertTrue(any("pcsws.exe" in p for p in extracted), extracted)

        acs_cands = integ._derive_jar_candidates_from_path(r"C:\IBM\ClientSolutions\Start_Programs\Windows_x86-64\acslaunch_win-64.exe")
        self.assertTrue(any(p.lower().replace("/", "\\").endswith(r"clientsolutions\acsbundle.jar") for p in acs_cands), acs_cands)
        pcomm_cands = integ._derive_jar_candidates_from_path(r"C:\Program Files (x86)\IBM\Client Access\pcsws.exe")
        self.assertTrue(any(p.lower().replace("/", "\\").endswith(r"jt400\lib\jt400.jar") for p in pcomm_cands), pcomm_cands)

        # 3. Java 8-25 bridge command selection (Java 17 JEP 330 vs Java 8 JRE Nashorn fallback)
        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2221_jcmd_") as td:
            fake_jar = os.path.join(td, "acsbundle.jar")
            fake_java = os.path.join(td, "java.exe")
            with open(fake_jar, "wb") as fp:
                fp.write(b"PK\x05\x06" + b"\x00" * 18)
            with open(fake_java, "wb") as fp:
                fp.write(b"MZ")
            sess_j = integ.Jt400JdbcSqlSession("jdbc:as400://pub400.com", jar_path=fake_jar, java_exe=fake_java, bridge_dir=td)
            with mock.patch("rpa_integrations._detect_java_major_version", return_value=17):
                cmd17 = sess_j._build_java_launch_cmd()
                self.assertTrue(cmd17[-1].endswith("RpaJt400Bridge.java"), cmd17)
            with mock.patch("rpa_integrations._detect_java_major_version", return_value=8):
                cmd8 = sess_j._build_java_launch_cmd()
                self.assertIn("jdk.nashorn.tools.Shell", cmd8)
                self.assertTrue(cmd8[-1].endswith("RpaJt400Bridge.js"), cmd8)
                self.assertTrue(os.path.isfile(cmd8[-1]))

        # 4. detect_sql_environment reports clear 32-bit vs 64-bit mismatch diagnostic
        with mock.patch("rpa_integrations._python_bits", return_value=64), \
             mock.patch("rpa_integrations._pyodbc", None), \
             mock.patch("rpa_integrations.list_installed_ibm_odbc_drivers", side_effect=lambda arch="current": [] if arch == "current" else ["IBM i Access ODBC Driver"]), \
             mock.patch("rpa_integrations.find_jt400_jar", return_value=""), \
             mock.patch("rpa_integrations.find_java_exe", return_value=""):
            env_mis = integ.detect_sql_environment({})
            self.assertFalse(env_mis["ready"])
            self.assertIn("32-bit", env_mis["summary"])
            self.assertIn("64-bit", env_mis["summary"])
            self.assertIn("acsbundle.jar", env_mis["summary"])

    def test_v22_21_studio_api_sql_env_and_simplified_ui_modal_zero_shell(self):
        import studio_ui as ui

        base = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(base, "rpa_studio.py"), "r", encoding="utf-8") as fp:
            studio_src = fp.read()
        self.assertIn("/api/connections/sql_env", studio_src)
        self.assertIn("detect_sql_environment", studio_src)

        with open(os.path.join(base, "rpa_integrations.py"), "r", encoding="utf-8") as fp:
            integ_src = fp.read()
        for forbidden in ("powershell", "PowerShell", "-EncodedCommand", "-ExecutionPolicy", "cmd.exe", "wscript", "cscript", "SysWOW64", "OpenProcess"):
            self.assertNotIn(forbidden, integ_src, f"Forbidden shell/EDR token in rpa_integrations.py: {forbidden}")

        html = ui.HTML_APP
        for tok in (
            'id="cp-fields-sql"',
            'id="cp-sql-host"',
            'id="cp-sql-authalias"',
            'payload.driver = "auto"',
        ):
            self.assertIn(tok, html, f"Missing v22.21/v22.22 UI token: {tok}")

        # Ensure ZERO "Transaction" / "transaksi" wording leaked into SQL modal
        m_cp = re.search(r'id="cp-fields-sql".*?id="cp-notes"', html, flags=re.S)
        self.assertIsNotNone(m_cp)
        self.assertNotIn("transaction", m_cp.group(0).lower())
        self.assertNotIn("transaksi", m_cp.group(0).lower())


class Test64V2222SqlJava8ClassLoaderNestedJarAndZeroChoiceUi(unittest.TestCase):
    """v22.22: Fixes java.lang.ClassNotFoundException: com.ibm.as400.access.AS400JDBCDriver on Java 8 + IBM ACS acsbundle.jar,
    adds nested-JAR auto-extraction from One-JAR acsbundle.jar, and strips ALL manual driver options from SQL modal & card."""

    def test_v22_22_resolve_jdbc_driver_jars_direct_nested_acsbundle_and_sibling(self):
        import rpa_integrations as integ

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2222_jar_") as td:
            bdir = os.path.join(td, "bridge")

            # 1) Direct flat jt400.jar containing AS400JDBCDriver.class -> zero extraction
            flat_jar = os.path.join(td, "jt400.jar")
            with zipfile.ZipFile(flat_jar, "w") as zf:
                zf.writestr(integ._AS400_DRIVER_CLASS_ENTRY, b"\xca\xfe\xba\xbe")
            res_flat = integ._resolve_jdbc_driver_jars(flat_jar, bdir=bdir)
            self.assertEqual(res_flat, [os.path.abspath(flat_jar)])
            self.assertFalse(os.path.exists(os.path.join(bdir, "acs_jt400_driver.jar")))

            # 2) Nested IBM ACS acsbundle.jar packing lib/jt400.jar -> extracts once & caches
            nested_buf = os.path.join(td, "tmp_inner.jar")
            with zipfile.ZipFile(nested_buf, "w") as izf:
                izf.writestr(integ._AS400_DRIVER_CLASS_ENTRY, b"\xca\xfe\xba\xbe")
            with open(nested_buf, "rb") as fp:
                inner_bytes = fp.read()
            os.remove(nested_buf)

            acs_dir = os.path.join(td, "acs_nested")
            os.makedirs(acs_dir, exist_ok=True)
            acs_jar = os.path.join(acs_dir, "acsbundle.jar")
            with zipfile.ZipFile(acs_jar, "w") as azf:
                azf.writestr("META-INF/MANIFEST.MF", "Main-Class: com.ibm.iaccess.launch.AcsLaunch\n")
                azf.writestr("lib/jt400.jar", inner_bytes)

            res_nested = integ._resolve_jdbc_driver_jars(acs_jar, bdir=bdir)
            self.assertEqual(len(res_nested), 2)
            self.assertTrue(res_nested[0].endswith("acs_jt400_driver.jar"))
            self.assertTrue(os.path.isfile(res_nested[0]))
            self.assertTrue(integ._jar_contains_driver_class(res_nested[0]))
            self.assertTrue(os.path.isfile(os.path.join(bdir, "acs_jt400_driver.stamp")))

            # Verify Jt400JdbcSqlSession puts extracted jar on -cp for Java 8 Nashorn
            fake_java = os.path.join(td, "java.exe")
            with open(fake_java, "wb") as fp:
                fp.write(b"MZ")
            sess = integ.Jt400JdbcSqlSession("jdbc:as400://pub400.com", jar_path=acs_jar, java_exe=fake_java, bridge_dir=bdir)
            with mock.patch("rpa_integrations._detect_java_major_version", return_value=8):
                cmd = sess._build_java_launch_cmd()
                self.assertIn("-cp", cmd)
                cp_val = cmd[cmd.index("-cp") + 1]
                self.assertIn("acs_jt400_driver.jar", cp_val)
                self.assertIn("jdk.nashorn.tools.Shell", cmd)

            # 3) Sibling jt400.jar next to bare acsbundle.jar
            sib_dir = os.path.join(td, "acs_sib")
            os.makedirs(sib_dir, exist_ok=True)
            bare_acs = os.path.join(sib_dir, "acsbundle.jar")
            sib_jt = os.path.join(sib_dir, "jt400_jdk8.jar")
            with zipfile.ZipFile(bare_acs, "w") as zf:
                zf.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\n")
            with zipfile.ZipFile(sib_jt, "w") as zf:
                zf.writestr(integ._AS400_DRIVER_CLASS_ENTRY, b"\xca\xfe\xba\xbe")
            res_sib = integ._resolve_jdbc_driver_jars(bare_acs, bdir=bdir)
            self.assertEqual(res_sib[0], os.path.abspath(sib_jt))

    def test_v22_22_nashorn_and_java_bridge_use_urlclassloader_and_direct_driver_connect(self):
        import rpa_integrations as integ

        # 1) Java 8 Nashorn JS bridge syntax check & URLClassLoader + Driver.connect() guarantees
        js_src = integ._JT400_BRIDGE_NASHORN_JS
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_src)
            jp = tf.name
        try:
            chk = subprocess.run(["node", "--check", jp], capture_output=True, text=True, timeout=15)
            self.assertEqual(chk.returncode, 0, f"Nashorn JS syntax error: {chk.stderr}")
        finally:
            if os.path.exists(jp):
                os.remove(jp)

        for tok in (
            'Java.type("java.net.URL[]")',
            'Java.type("java.net.URLClassLoader")',
            "ClassLoader.getSystemClassLoader()",
            "setContextClassLoader",
            "Class.forName(drvName, true,",
            "drvObj.connect(url, props)",
            "_RPA_SQL_JAR",
            "req.JAR",
        ):
            self.assertIn(tok, js_src, f"Missing Java 8 ClassLoader fix token in Nashorn bridge: {tok}")

        # 2) Java 11-25 source bridge ALSO uses URLClassLoader + Driver.connect()
        java_src = integ._JT400_BRIDGE_JAVA_SRC
        for tok in (
            "import java.net.URLClassLoader;",
            "new URLClassLoader(",
            "Class.forName(drv, true, cl)",
            "setContextClassLoader(cl)",
            "((Driver) drvObj).connect(url, props)",
            "_RPA_SQL_JAR",
        ):
            self.assertIn(tok, java_src, f"Missing URLClassLoader/Driver.connect token in Java bridge: {tok}")

    def test_v22_22_jt400_session_passes_resolved_jar_via_env_and_connect_rpc(self):
        import base64
        import rpa_integrations as integ

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2222_rpc_") as td:
            bdir = os.path.join(td, "bridge")
            acs_jar = os.path.join(td, "acsbundle.jar")
            fake_java = os.path.join(td, "java.exe")
            with zipfile.ZipFile(acs_jar, "w") as zf:
                zf.writestr(integ._AS400_DRIVER_CLASS_ENTRY, b"\xca\xfe\xba\xbe")
            with open(fake_java, "wb") as fp:
                fp.write(b"MZ")

            captured_env = {}
            captured_lines = []

            class _FakePipe:
                def __init__(self, store=None, responses=None):
                    self._store = store
                    self._responses = list(responses or [])
                def write(self, txt):
                    if self._store is not None:
                        self._store.append(txt)
                def flush(self):
                    pass
                def readline(self):
                    return self._responses.pop(0) if self._responses else ""
                def read(self):
                    return ""
                def close(self):
                    pass

            class _FakeProc:
                def __init__(self):
                    self.stdin = _FakePipe(store=captured_lines)
                    self.stdout = _FakePipe(responses=['{"ok":true,"connected":true}\n', '{"ok":true}\n'])
                    self.stderr = _FakePipe()
                def poll(self):
                    return None
                def wait(self, timeout=3):
                    return 0
                def kill(self):
                    pass

            def _fake_popen(args, **kwargs):
                captured_env.update(kwargs.get("env") or {})
                return _FakeProc()

            sess = integ.Jt400JdbcSqlSession("jdbc:as400://pub400.com", jar_path=acs_jar, java_exe=fake_java, username="HEND", password="SEC", bridge_dir=bdir)
            with mock.patch("rpa_integrations._detect_java_major_version", return_value=8), \
                 mock.patch("subprocess.Popen", side_effect=_fake_popen):
                sess.connect()
                sess.close(rollback_uncommitted=False)

            self.assertEqual(captured_env.get("_RPA_SQL_JAR"), os.path.abspath(acs_jar))
            self.assertEqual(captured_env.get("_RPA_SQL_PWD"), "SEC")
            conn_line = captured_lines[0].strip()
            self.assertTrue(conn_line.startswith("CONNECT\t"))
            kv = dict(part.split("=", 1) for part in conn_line.split("\t")[1:] if "=" in part)
            decoded_jar = base64.b64decode(kv["JAR"]).decode("utf-8")
            self.assertEqual(decoded_jar, os.path.abspath(acs_jar))

    def test_v22_22_ui_sql_modal_and_card_zero_manual_driver_options_only_ip_and_login(self):
        import studio_ui as ui

        html = ui.HTML_APP
        m_cp = re.search(r'<div id="cp-fields-sql".*?</div>\s*\n\s*<div class="mt-8"><label>Notes', html, flags=re.S)
        self.assertIsNotNone(m_cp, "Could not locate #cp-fields-sql block in studio_ui.py")
        sql_modal_block = m_cp.group(0)

        # Must contain ONLY Host/IP + Auth Vault Login
        self.assertIn('id="cp-sql-host"', sql_modal_block)
        self.assertIn('id="cp-sql-authalias"', sql_modal_block)

        # Must contain ZERO manual driver / DSN / JAR / Java / Commit / Naming / Library / Timeout / SQLite choices!
        for forbidden_ui in (
            "<details",
            "cp-sql-driver",
            "cp-sql-dsn",
            "cp-sql-schema",
            "cp-sql-naming",
            "cp-sql-commit",
            "cp-sql-user",
            "cp-sql-timeout",
            "cp-sql-odbcdrv",
            "cp-sql-jt400jar",
            "cp-sql-javaexe",
            "cp-sql-dbpath",
            "cp-sql-custom",
            "cp-sql-auto-env",
            "Driver Mode",
            "JT400 / IBM ACS JAR",
            "ODBC DSN",
            "transaction",
            "transaksi",
        ):
            self.assertNotIn(forbidden_ui, sql_modal_block, f"Manual/forbidden option must NOT appear in SQL modal: {forbidden_ui}")

        # SQL Step Card in v22.23 must NOT contain inline login inputs or + Setup Login — login setup lives strictly in Assets -> Connections
        m_card = re.search(r'else if \(s\.type === "sql_exec"\).*?else if \(s\.type === "log"\)', html, flags=re.S)
        self.assertIsNotNone(m_card)
        self.assertNotIn('mk("Library (Optional)"', m_card.group(0))
        self.assertNotIn('mk("Host / IP (AS400)", "host"', m_card.group(0))
        self.assertNotIn('data-sql-setup-login', m_card.group(0))
        self.assertIn('data-sql-group-sel="1"', m_card.group(0))


class Test65V2223SqlNonJournaledLibSlashNamingAssetsLoginAndGroups(unittest.TestCase):
    """v22.23: Fix SQL7008 (non-journaled PF) in both normal & no-journal modes across Play/Run,
    support both LIBRARY.OBJECT and LIBRARY/OBJECT IBM i naming, move SQL Login strictly to
    Assets -> Connections, and provide Named SQL Groups with card counts, atomic Commit/Rollback,
    and Standalone Commit/Rollback support."""

    def test_v22_23_normalize_ibmi_sql_naming_dot_and_slash(self):
        import rpa_integrations as integ

        # 1. Simple SELECT slash -> dot (SQL naming) & dot -> slash (SYS naming)
        q1 = "SELECT * FROM HENDRAONE1/CEKPF WHERE ID = 1"
        self.assertEqual(
            integ.normalize_ibmi_sql_naming(q1, "sql"),
            "SELECT * FROM HENDRAONE1.CEKPF WHERE ID = 1",
        )
        self.assertEqual(
            integ.normalize_ibmi_sql_naming("SELECT * FROM HENDRAONE1.CEKPF WHERE ID = 1", "system"),
            "SELECT * FROM HENDRAONE1/CEKPF WHERE ID = 1",
        )

        # 2. Preserve arithmetic division (AMT / 100), string literals ('A/B'), and comments (-- LIB9/IGN)
        q_complex = (
            "-- LIB9/IGN comment\n"
            "SELECT a.AMT / 100 AS PCT, 'HENDRA/TEST' AS TAG, /* LIB8/BLK */ b.VAL\n"
            "FROM LIB1/TBL_A a, LIB2/TBL_B b\n"
            "LEFT JOIN LIB3/TBL_C c ON a.ID = c.ID\n"
            "WHERE b.RATIO = a.X / 2"
        )
        norm_sql = integ.normalize_ibmi_sql_naming(q_complex, "sql")
        self.assertIn("a.AMT / 100", norm_sql)
        self.assertIn("'HENDRA/TEST'", norm_sql)
        self.assertIn("-- LIB9/IGN comment", norm_sql)
        self.assertIn("/* LIB8/BLK */", norm_sql)
        self.assertIn("a.X / 2", norm_sql)
        self.assertIn("FROM LIB1.TBL_A a, LIB2.TBL_B b", norm_sql)
        self.assertIn("LEFT JOIN LIB3.TBL_C c", norm_sql)

        # 3. DML statements: INSERT, UPDATE, DELETE, MERGE, CALL, CREATE INDEX, CTE + Subquery
        self.assertEqual(
            integ.normalize_ibmi_sql_naming("INSERT INTO HENDRAONE1/CEKPF (A, B) VALUES ('X/Y', 10 / 2)", "sql"),
            "INSERT INTO HENDRAONE1.CEKPF (A, B) VALUES ('X/Y', 10 / 2)",
        )
        self.assertEqual(
            integ.normalize_ibmi_sql_naming("UPDATE HENDRAONE1/CEKPF SET VAL = VAL / 2 WHERE ID = 1", "sql"),
            "UPDATE HENDRAONE1.CEKPF SET VAL = VAL / 2 WHERE ID = 1",
        )
        self.assertEqual(
            integ.normalize_ibmi_sql_naming("DELETE FROM HENDRAONE1/CEKPF WHERE STAT = 'A/B'", "sql"),
            "DELETE FROM HENDRAONE1.CEKPF WHERE STAT = 'A/B'",
        )
        self.assertEqual(
            integ.normalize_ibmi_sql_naming("MERGE INTO LIB1/DST d USING LIB2/SRC s ON d.ID = s.ID WHEN MATCHED THEN UPDATE SET d.V = s.V / 10", "sql"),
            "MERGE INTO LIB1.DST d USING LIB2.SRC s ON d.ID = s.ID WHEN MATCHED THEN UPDATE SET d.V = s.V / 10",
        )
        self.assertEqual(
            integ.normalize_ibmi_sql_naming("CALL MYLIB/MYPROC(100 / 4, 'P/Q')", "sql"),
            "CALL MYLIB.MYPROC(100 / 4, 'P/Q')",
        )
        self.assertEqual(
            integ.normalize_ibmi_sql_naming("WITH c AS (SELECT * FROM LIB1/T1) SELECT * FROM c JOIN LIB2/T2 ON c.ID = LIB2.T2.ID", "sql"),
            "WITH c AS (SELECT * FROM LIB1.T1) SELECT * FROM c JOIN LIB2.T2 ON c.ID = LIB2.T2.ID",
        )

    def test_v22_23_append_ibmi_with_nc_and_no_journal_play_and_run(self):
        import rpa_integrations as integ

        # 1. append_ibmi_with_nc behavior
        self.assertEqual(
            integ.append_ibmi_with_nc("INSERT INTO HENDRAONE1.CEKPF VALUES (1, 'A')"),
            "INSERT INTO HENDRAONE1.CEKPF VALUES (1, 'A') WITH NC",
        )
        self.assertEqual(
            integ.append_ibmi_with_nc("UPDATE HENDRAONE1.CEKPF SET A = 2 WHERE ID = 1;"),
            "UPDATE HENDRAONE1.CEKPF SET A = 2 WHERE ID = 1 WITH NC",
        )
        self.assertEqual(
            integ.append_ibmi_with_nc("DELETE FROM HENDRAONE1.CEKPF WHERE ID = 1 WITH NC"),
            "DELETE FROM HENDRAONE1.CEKPF WHERE ID = 1 WITH NC",
        )
        self.assertEqual(
            integ.append_ibmi_with_nc("SELECT * FROM HENDRAONE1.CEKPF"),
            "SELECT * FROM HENDRAONE1.CEKPF",
        )

        # 2. tx_mode = no_journal / none / no_tx / nc works in BOTH Play (is_live_test=True) & Run (is_live_test=False)
        for tx_mode in ("no_journal", "none", "no_tx", "nc"):
            for is_live in (True, False):
                captured = {}

                class _FakeDb2Session:
                    def __init__(self, prof):
                        captured["commit_mode"] = prof.get("commit_mode")
                        self.in_tx = False

                    def modify(self, stmts, use_tx=True, dry_run=False):
                        captured["stmts"] = list(stmts)
                        captured["use_tx"] = use_tx
                        captured["dry_run"] = dry_run
                        return {
                            "ok": True,
                            "affected": 1,
                            "results": [{"stmt": 1, "affected": 1}],
                            "tx_status": "NO_JOURNAL" if not use_tx else "COMMITTED",
                            "sqlstate": "",
                            "sqlcode": 0,
                            "err": "",
                        }

                    def connect(self, timeout_sec=30):
                        return {"ok": True}

                    def close(self, rollback_uncommitted=False):
                        pass

                with mock.patch.object(integ, "_create_sql_session", side_effect=lambda prof, **kw: _FakeDb2Session(prof)):
                    res = integ.execute_sql_step(
                        {
                            "type": "sql_exec",
                            "mode": "modify",
                            "driver": "jt400",
                            "host": "pub400.com",
                            "username": "HEND",
                            "password": "SECRET",
                            "tx_mode": tx_mode,
                            "sql": "INSERT INTO HENDRAONE1/CEKPF (KODE) VALUES ('TEST1')",
                        },
                        {},
                        is_live_test=is_live,
                        dry_run=False,
                    )
                self.assertTrue(res["ok"], f"Failed for tx_mode={tx_mode}, is_live={is_live}: {res}")
                self.assertEqual(captured["commit_mode"], "none")
                self.assertFalse(captured["use_tx"])
                self.assertEqual(captured["stmts"][0]["sql"], "INSERT INTO HENDRAONE1.CEKPF (KODE) VALUES ('TEST1') WITH NC")
                self.assertEqual(res["vars"]["SQL_TX_STATUS"], "NO_JOURNAL")

    def test_v22_23_auto_sql7008_reason3_fallback_standalone_and_active_group_zero_double_exec(self):
        import rpa_integrations as integ

        sql7008_msg = (
            "Statement #1 gagal: [SQL7008] CEKPF in HENDRAONE1 not valid for operation. "
            "Cause . . . . . : The reason code is 3. Reason codes are: 3 -- CEKPF not journaled."
        )
        self.assertTrue(integ._is_db2_not_journaled_error("55019", -7008, sql7008_msg))
        self.assertFalse(integ._is_db2_not_journaled_error("42704", -204, "[SQL0204] TABLE not found"))
        self.assertFalse(integ._is_db2_not_journaled_error("55019", -7008, "The reason code is 1. CEKPF has no members."))

        # 1. Normal mode (tx_mode='auto') -> auto-retries with WITH NC on SQL7008 reason code 3 (Play & Run)
        for is_live in (True, False):
            calls = []

            class _FakeUnjournaledSession:
                def __init__(self, prof):
                    self.prof = dict(prof)
                    self.in_tx = False

                def modify(self, stmts, use_tx=True, dry_run=False):
                    sql_strs = [x["sql"] if isinstance(x, dict) else str(x) for x in stmts]
                    calls.append((self.prof.get("commit_mode"), use_tx, sql_strs))
                    if any("WITH NC" not in s.upper() for s in sql_strs):
                        return {
                            "ok": False,
                            "affected": 0,
                            "results": [],
                            "tx_status": "ROLLED_BACK",
                            "sqlstate": "55019",
                            "sqlcode": -7008,
                            "err": sql7008_msg,
                        }
                    return {
                        "ok": True,
                        "affected": 1,
                        "results": [{"stmt": 1, "affected": 1}],
                        "tx_status": "NO_JOURNAL",
                        "sqlstate": "",
                        "sqlcode": 0,
                        "err": "",
                    }

                def connect(self, timeout_sec=30):
                    return {"ok": True}

                def close(self, rollback_uncommitted=False):
                    pass

            with mock.patch.object(integ, "_create_sql_session", side_effect=lambda prof, **kw: _FakeUnjournaledSession(prof)):
                res = integ.execute_sql_step(
                    {
                        "type": "sql_exec",
                        "mode": "modify",
                        "driver": "jt400",
                        "host": "pub400.com",
                        "username": "HEND",
                        "password": "SECRET",
                        "tx_mode": "auto",
                        "sql": "UPDATE HENDRAONE1/CEKPF SET NAMA = 'OK' WHERE ID = 1",
                    },
                    {},
                    is_live_test=is_live,
                    dry_run=False,
                )
            self.assertTrue(res["ok"], f"Auto SQL7008 fallback failed (is_live={is_live}): {res}")
            self.assertEqual(len(calls), 2)
            self.assertNotIn("WITH NC", calls[0][2][0])
            self.assertIn("WITH NC", calls[1][2][0])
            self.assertFalse(calls[1][1], "Retry must run with use_tx=False")
            self.assertEqual(res["vars"]["SQL_TX_STATUS"], "NO_JOURNAL_AUTO")

        # 2. Dry-Run must NEVER silently commit with WITH NC when table is unjournaled
        class _FakeDryRunFailSession:
            in_tx = False
            def modify(self, stmts, use_tx=True, dry_run=False):
                return {"ok": False, "affected": 0, "results": [], "tx_status": "ROLLED_BACK", "sqlstate": "55019", "sqlcode": -7008, "err": sql7008_msg}
            def connect(self, timeout_sec=30):
                return {"ok": True}
            def close(self, rollback_uncommitted=False):
                pass

        with mock.patch.object(integ, "_create_sql_session", return_value=_FakeDryRunFailSession()):
            r_dry = integ.execute_sql_step(
                {"type": "sql_exec", "mode": "modify", "driver": "jt400", "host": "pub400.com", "username": "HEND", "password": "S", "sql": "INSERT INTO HENDRAONE1/CEKPF VALUES (1)"},
                {},
                is_live_test=True,
                dry_run=True,
            )
        self.assertFalse(r_dry["ok"])
        self.assertIn("Dry-Run", r_dry["vars"]["SQL_ERR"])

        # 3. Active Group multi-statement: stmt #1 succeeds, stmt #2 hits SQL7008 -> retry ONLY stmt #2 (zero double-exec!)
        executed_batches = []

        class _FakeMixedGroupSession:
            def __init__(self):
                self.in_tx = True

            def modify(self, stmts, use_tx=True, dry_run=False):
                sql_strs = [x["sql"] if isinstance(x, dict) else str(x) for x in stmts]
                executed_batches.append(sql_strs)
                if len(sql_strs) == 2:
                    return {
                        "ok": False,
                        "affected": 1,
                        "results": [{"stmt": 1, "affected": 1}],
                        "failed_stmt": 2,
                        "tx_status": "IN_TRANSACTION",
                        "sqlstate": "55019",
                        "sqlcode": -7008,
                        "err": "Statement #2 gagal: [SQL7008] CEKPF not journaled (reason code is 3)",
                    }
                # Retry of statement #2 only with WITH NC
                assert len(sql_strs) == 1 and "WITH NC" in sql_strs[0] and "CEKPF" in sql_strs[0]
                return {
                    "ok": True,
                    "affected": 1,
                    "results": [{"stmt": 1, "affected": 1}],
                    "tx_status": "IN_TRANSACTION",
                    "sqlstate": "",
                    "sqlcode": 0,
                    "err": "",
                }

            def close(self, rollback_uncommitted=False):
                pass

        mgr = integ.SqlSessionManager()
        fake_sess = _FakeMixedGroupSession()
        prof_key = mgr._key({"driver": "jt400", "host": "pub400.com", "username": "HEND"}, "GRP_MIX")
        mgr._sessions[prof_key] = fake_sess
        res_mix = integ.execute_sql_step(
            {
                "type": "sql_exec",
                "mode": "modify",
                "driver": "jt400",
                "host": "pub400.com",
                "username": "HEND",
                "password": "S",
                "sql_group": "GRP_MIX",
                "sql": "INSERT INTO LIB1/JOURNALED VALUES (1); INSERT INTO HENDRAONE1/CEKPF VALUES (2)",
            },
            {},
            session_mgr=mgr,
            dry_run=False,
        )
        self.assertTrue(res_mix["ok"], res_mix)
        self.assertEqual(len(executed_batches), 2)
        self.assertEqual(len(executed_batches[0]), 2)
        self.assertEqual(len(executed_batches[1]), 1, "Statement #1 must NOT be executed a second time!")
        self.assertIn("HENDRAONE1.CEKPF", executed_batches[1][0])
        self.assertIn("WITH NC", executed_batches[1][0])
        self.assertEqual(res_mix["affected"], 2)

    def test_v22_23_named_sql_groups_atomic_commit_rollback_standalone_and_dsl_roundtrip(self):
        import sqlite3
        import rpa_integrations as integ
        import rpa_table_core as tc
        import rpa_engine_as400 as eng

        # 1. DSL parse & serialize round-trip preserves sql_group & tx_mode=no_journal
        step_orig = {
            "type": "sql_exec",
            "mode": "modify",
            "profile": "DB2_PUB400",
            "sql_group": "BATCH_GL",
            "tx_mode": "no_journal",
            "sql": "INSERT INTO HENDRAONE1/CEKPF VALUES ('1')",
        }
        dsl_lines = tc.serialize_steps([step_orig])
        dsl_line = dsl_lines[0] if isinstance(dsl_lines, list) else str(dsl_lines)
        self.assertIn('sql_group="BATCH_GL"', dsl_line)
        self.assertIn("tx_mode=no_journal", dsl_line)
        parsed = tc.parse_single_command(dsl_line.strip())
        self.assertEqual(parsed.get("sql_group"), "BATCH_GL")
        self.assertEqual(parsed.get("tx_mode"), "no_journal")

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2223_grp_") as td:
            db_path = os.path.join(td, "groups.db")
            c = sqlite3.connect(db_path)
            c.execute("CREATE TABLE LEDGER (ID INTEGER PRIMARY KEY, GRP TEXT, VAL TEXT)")
            c.commit()
            c.close()

            # 2. Play Group (execute_sql_group_steps): 3 cards all succeed -> all 3 committed
            ok_group_steps = [
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_1", "sql": "INSERT INTO LEDGER VALUES (1, 'G1', 'A')"},
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_1", "sql": "INSERT INTO LEDGER VALUES (2, 'G1', 'B')"},
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_1", "sql": "INSERT INTO LEDGER VALUES (3, 'G1', 'C')"},
            ]
            r_g1 = integ.execute_sql_group_steps(ok_group_steps, {}, group_name="GROUP_1")
            self.assertTrue(r_g1["ok"], r_g1)
            self.assertEqual(r_g1["affected"], 3)
            self.assertEqual(r_g1["vars"]["SQL_TX_STATUS"], "GROUP_COMMITTED")

            # 3. Play Group: 3 cards where card #3 violates PK -> cards #1 & #2 ROLLED BACK atomically!
            fail_group_steps = [
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_2", "sql": "INSERT INTO LEDGER VALUES (10, 'G2', 'X')"},
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_2", "sql": "INSERT INTO LEDGER VALUES (11, 'G2', 'Y')"},
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_2", "sql": "INSERT INTO LEDGER VALUES (1, 'G2', 'DUP_FAIL')"},
            ]
            r_g2 = integ.execute_sql_group_steps(fail_group_steps, {}, group_name="GROUP_2")
            self.assertFalse(r_g2["ok"])
            self.assertEqual(r_g2["vars"]["SQL_TX_STATUS"], "GROUP_ROLLED_BACK")

            c = sqlite3.connect(db_path)
            rows = c.execute("SELECT ID, GRP FROM LEDGER ORDER BY ID").fetchall()
            c.close()
            self.assertEqual(rows, [(1, "G1"), (2, "G1"), (3, "G1")], "Failed GROUP_2 must leave zero partial rows")

            # 4. Full RPAEngine Run: GROUP_OK commits, GROUP_BAD rolls back & skips card #3,
            #    AND Standalone (ungrouped) cards still commit/rollback & support no_journal!
            steps_run = [
                # GROUP_OK (2 cards) -> should commit together
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_OK", "sql": "INSERT INTO LEDGER VALUES (20, 'OK', '1')"},
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_OK", "sql": "INSERT INTO LEDGER VALUES (21, 'OK', '2')"},
                # GROUP_BAD (3 cards, card #2 fails) -> card #1 rolled back, card #3 skipped
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_BAD", "sql": "INSERT INTO LEDGER VALUES (30, 'BAD', '1')"},
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_BAD", "sql": "INSERT INTO LEDGER VALUES (20, 'BAD', 'DUP')"},
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql_group": "GROUP_BAD", "sql": "INSERT INTO LEDGER VALUES (32, 'BAD', 'SHOULD_SKIP')"},
                # Standalone card #1 (Commit/Rollback per card) -> commits independently
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql": "INSERT INTO LEDGER VALUES (40, 'STANDALONE', 'AUTO')"},
                # Standalone card #2 (No Journal mode) -> commits independently without tx
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "tx_mode": "no_journal", "sql": "INSERT INTO LEDGER VALUES (41, 'STANDALONE', 'NO_JRN')"},
                # Standalone card #3 (multi-stmt where 2nd fails) -> rolls back its own 1st stmt!
                {"type": "sql_exec", "mode": "modify", "driver": "sqlite", "db_path": db_path, "sql": "INSERT INTO LEDGER VALUES (42, 'STANDALONE_RB', '1'); INSERT INTO LEDGER VALUES (40, 'STANDALONE_RB', 'DUP')"},
            ]

            engine = eng.RPAEngine.__new__(eng.RPAEngine)
            engine.base_dir = td
            engine.headers = {}
            engine.vars = {}
            engine.artifacts = []
            engine.logger = None
            engine._get_auth_vault_for_integration = lambda: {}
            engine.sql_sessions = integ.SqlSessionManager()
            engine._sql_group_plan = engine._build_sql_group_plan(steps_run)
            try:
                for st in steps_run:
                    engine._exec_sql_exec(st)
                engine.sql_sessions.finalize_auto_groups(commit_unfailed=True)
            finally:
                engine.sql_sessions.close_all(rollback_uncommitted=True)

            c = sqlite3.connect(db_path)
            final_rows = c.execute("SELECT ID, GRP, VAL FROM LEDGER ORDER BY ID").fetchall()
            c.close()
            self.assertEqual(
                final_rows,
                [
                    (1, "G1", "A"),
                    (2, "G1", "B"),
                    (3, "G1", "C"),
                    (20, "OK", "1"),
                    (21, "OK", "2"),
                    (40, "STANDALONE", "AUTO"),
                    (41, "STANDALONE", "NO_JRN"),
                ],
            )

    def test_v22_23_ui_assets_only_sql_login_group_overview_and_standalone_badges(self):
        import studio_ui as ui
        html = ui.HTML_APP

        # 1. Assets -> Connections HAS + Setup SQL Login
        self.assertIn('data-asset-sql-login="1"', html)
        self.assertIn("+ Setup SQL Login", html)

        # 2. SQL Step Card has ZERO login setup buttons/inputs and HAS Group + Standalone + No Journal + LIB/OBJ hints
        m_card = re.search(r'else if \(s\.type === "sql_exec"\).*?else if \(s\.type === "log"\)', html, flags=re.S)
        self.assertIsNotNone(m_card, "Could not locate sql_exec card block")
        card_js = m_card.group(0)
        for forbidden_in_card in (
            "data-sql-setup-login",
            "+ Setup Login",
            "Direct Login",
            "Test Login",
            "testSqlCardLogin",
            'mk("Host / IP (AS400)", "host"',
            'data-k="auth_alias"',
        ):
            self.assertNotIn(forbidden_in_card, card_js, f"Login setup must NOT be inside SQL card: {forbidden_in_card}")

        for required_in_card in (
            'data-sql-group-sel="1"',
            "Standalone (Not in Group)",
            "no_journal",
            "No Journal (WITH NC)",
            "Commit / Rollback (Auto)",
            "LIB.OBJ",
            "LIB/OBJ",
            "4. Assets",
        ):
            self.assertIn(required_in_card, card_js, f"Missing v22.23 SQL card UI token: {required_in_card}")

        # 3. Group Overview bar, New Group modal (no window.prompt), and Play Whole Group button exist
        for tok in (
            "sql-grp-overview",
            "sql-new-group-modal",
            "btn-sql-mc-group",
            "analyzeSqlGroupsInList",
            "playSqlGroupByName",
            "runSqlGroupTest",
            "sql-standalone-pill",
        ):
            self.assertIn(tok, html, f"Missing v22.23 SQL group UI token: {tok}")

        self.assertNotIn("testSqlCardLogin", html, "Dead testSqlCardLogin function must be removed")
        self.assertNotIn("window.prompt(", html, "Must never use window.prompt in iframe")

        # 4. Zero JS syntax errors in studio_ui.py
        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        self.assertIsNotNone(m_sc)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(m_sc.group(1))
            js_path = tf.name
        try:
            chk = subprocess.run(["node", "--check", js_path], capture_output=True, text=True, timeout=15)
            self.assertEqual(chk.returncode, 0, f"studio_ui.py JS syntax error: {chk.stderr}")
        finally:
            if os.path.exists(js_path):
                os.remove(js_path)


class Test66V2224RecordFullLabelAndCustomStudioSettingsPerUser(unittest.TestCase):
    """Uji v22.24: Perbaikan Full Label Record AS/400 (tidak terpotong) + Custom Studio Settings, Per-User-ID UI/Menu, PBKDF2 Admin Lock & Portable JSON Export/Import."""

    def test_v22_24_record_full_label_preservation_disambiguation_and_flex_match(self):
        # 1. Screen with overlapping prefixes ("Kode Cabang :" vs "Kode   :") and symbols/punctuation right before field
        scr = [" " * 80 for _ in range(24)]
        scr[3] = "  Kode Cabang  : __________                                                     "[:80]
        scr[4] = "  Kode         : __________                                                     "[:80]
        scr[5] = "  1. Nominal (IDR) - = ____________                                             "[:80]
        scr[7] = "  Status . . . : ____                                                           "[:80]
        scr[8] = "  Status . . . : ____                                                           "[:80]
        fields = [
            {"idx": 1, "row": 4, "col": 18, "len": 10, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 2, "row": 5, "col": 18, "len": 10, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 3, "row": 6, "col": 24, "len": 12, "type": "NUM",   "hidden": False, "protected": False, "value": ""},
            {"idx": 4, "row": 8, "col": 18, "len": 4,  "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 5, "row": 9, "col": 18, "len": 4,  "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
        ]

        h_cab = studio.resolve_field_record_hint(scr, fields, 4, 18)
        h_kod = studio.resolve_field_record_hint(scr, fields, 5, 18)
        h_nom = studio.resolve_field_record_hint(scr, fields, 6, 24)
        self.assertEqual(h_cab["kind"], "fill")
        self.assertEqual(h_cab["label"], "Kode Cabang  :")
        self.assertEqual(h_kod["kind"], "fill")
        self.assertEqual(h_kod["label"], "Kode         :")
        self.assertEqual(h_nom["kind"], "fill")
        self.assertEqual(h_nom["label"], "1. Nominal (IDR) - =")

        # Verify flex matcher distinguishes "Kode         :" from "Kode Cabang  :"!
        self.assertEqual(core.find_flex_matches_in_line(scr[3], h_kod["label"]), [])
        self.assertTrue(len(core.find_flex_matches_in_line(scr[4], h_kod["label"])) == 1)

        # 2. Truly identical labels on two rows -> auto-compute 1-based occurrence & duplicate_count
        h_st1 = studio.resolve_field_record_hint(scr, fields, 8, 18)
        h_st2 = studio.resolve_field_record_hint(scr, fields, 9, 18)
        self.assertEqual(h_st1["label"], "Status . . . :")
        self.assertEqual(str(h_st1["occurrence"]), "1")
        self.assertEqual(str(h_st2["occurrence"]), "2")
        self.assertEqual(h_st2["duplicate_count"], 2)

        # 3. Subfile fill_row: full left label preserved AND right-anchor auto-expanded when first token repeats!
        sf_scr = [" " * 80 for _ in range(24)]
        sf_scr[7] = "  __  012  TABUNGAN REGULER  100001                                             "[:80]
        sf_scr[8] = "  __  012  GIRO KORPORASI    100002                                             "[:80]
        sf_scr[9] = "  __  012  DEPOSITO BERJANGK 100003                                             "[:80]
        sf_fields = [
            {"idx": 1, "row": 8, "col": 3, "len": 2, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 2, "row": 9, "col": 3, "len": 2, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 3, "row": 10, "col": 3, "len": 2, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
        ]
        h_sf = studio.resolve_field_record_hint(sf_scr, sf_fields, 9, 3, force_fill_row=True)
        self.assertEqual(h_sf["kind"], "fill_row")
        self.assertEqual(h_sf["dir"], "left")
        # "012" appears on all 3 rows, so anchor must auto-expand to include "GIRO KORPORASI" to be unique!
        self.assertIn("012", h_sf["match"])
        self.assertIn("GIRO", h_sf["match"])

        # Subfile with text BEFORE field (dir=right) preserves ALL trailing chars before field
        sf2 = [" " * 80 for _ in range(24)]
        sf2[7] = "  Item #1 - Cabang 012 :  ________                                              "[:80]
        sf2[8] = "  Item #2 - Cabang 013 :  ________                                              "[:80]
        sf2_f = [
            {"idx": 1, "row": 8, "col": 27, "len": 8, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
            {"idx": 2, "row": 9, "col": 27, "len": 8, "type": "ALPHA", "hidden": False, "protected": False, "value": ""},
        ]
        h_sf2 = studio.resolve_field_record_hint(sf2, sf2_f, 8, 27, force_fill_row=True)
        self.assertEqual(h_sf2["kind"], "fill_row")
        self.assertEqual(h_sf2["dir"], "right")
        self.assertEqual(h_sf2["match"], "Item #1 - Cabang 012 :")

    def test_v22_24_studio_settings_storage_per_user_id_profile_and_pbkdf2_admin_lock(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_v2224_st_")
        orig_file = studio.STUDIO_SETTINGS_FILE
        orig_tokens = dict(studio._ADMIN_UNLOCKED_TOKENS)
        try:
            studio.STUDIO_SETTINGS_FILE = os.path.join(td, "studio_settings.json")
            studio._ADMIN_UNLOCKED_TOKENS.clear()

            # 1. Windows User ID detection
            uid = studio.get_current_windows_user_id()
            self.assertTrue(len(uid) >= 1)
            info = studio.get_current_windows_user_info()
            self.assertEqual(info["user_id"], uid)

            # 2. Save custom profiles for OPR01 & SPV01 + custom default_config + default_subs
            st = studio.load_studio_settings()
            st["user_profiles"]["OPR01"] = studio.normalize_user_profile({
                "display_name": "Operator Cabang",
                "role_preset": "operator",
                "allowed_configs": ["open_account"],
                "ui_theme": {"theme": "dark", "accent": "#059669", "app_title": "Cabang Ops", "density": "compact"},
                "ui_visibility": {"tabs": {"run": True, "designer": False, "monitor": False, "assets": False, "settings": False}},
            }, "OPR01")
            st["default_config"]["headers"]["mode"] = "none"
            st["default_config"]["headers"]["session"] = "B"
            st["default_subs"]["CEK_KSM"] = {"enabled": True, "desc": "Check KSM", "dsl": "read: [VKSM] = 24, 3, 7"}
            studio.save_studio_settings(st)
            self.assertTrue(os.path.isfile(studio.STUDIO_SETTINGS_FILE))

            reloaded = studio.load_studio_settings()
            self.assertEqual(reloaded["default_config"]["headers"]["session"], "B")
            self.assertIn("CEK_KSM", reloaded["default_subs"])

            # 3. Per-User-ID resolution & fallback to DEFAULT
            eff_opr = studio.resolve_effective_studio_profile(reloaded, user_id="opr01")
            self.assertEqual(eff_opr["matched_profile_key"], "OPR01")
            self.assertEqual(eff_opr["effective_profile"]["ui_theme"]["accent"], "#059669")
            self.assertFalse(eff_opr["effective_profile"]["ui_visibility"]["tabs"]["designer"])
            self.assertEqual(eff_opr["effective_profile"]["allowed_configs"], ["open_account"])

            eff_unknown = studio.resolve_effective_studio_profile(reloaded, user_id="UNKNOWN_999")
            self.assertEqual(eff_unknown["matched_profile_key"], "DEFAULT")
            self.assertTrue(eff_unknown["effective_profile"]["ui_visibility"]["tabs"]["designer"])

            # 4. PBKDF2-HMAC-SHA256 Admin Passcode + Lock Enforcement + Zero Secret Leak
            h_hex, s_hex = studio._hash_admin_passcode("Admin#2026")
            self.assertTrue(len(h_hex) == 64 and len(s_hex) == 32)
            self.assertTrue(studio._verify_admin_passcode("Admin#2026", h_hex, s_hex))
            self.assertFalse(studio._verify_admin_passcode("WrongPass", h_hex, s_hex))

            reloaded["security"]["lock_enabled"] = True
            reloaded["security"]["admin_users"] = ["IT210301"]
            reloaded["security"]["passcode_hash"] = h_hex
            reloaded["security"]["passcode_salt"] = s_hex
            studio.save_studio_settings(reloaded, preserve_security_secrets=False)

            locked_st = studio.load_studio_settings()
            self.assertTrue(studio.is_studio_admin(locked_st, user_id="IT210301"))
            self.assertFalse(studio.is_studio_admin(locked_st, user_id="OPR01"))
            studio._ADMIN_UNLOCKED_TOKENS["tok_test_123"] = {"unlocked_at": 1.0, "user_id": "OPR01"}
            self.assertTrue(studio.is_studio_admin(locked_st, user_id="OPR01", admin_token="tok_test_123"))

            sanitized = studio.sanitize_studio_settings_for_client(locked_st)
            self.assertNotIn("passcode_hash", sanitized["security"])
            self.assertNotIn("passcode_salt", sanitized["security"])
            self.assertTrue(sanitized["security"]["has_passcode"])
        finally:
            studio.STUDIO_SETTINGS_FILE = orig_file
            studio._ADMIN_UNLOCKED_TOKENS.clear()
            studio._ADMIN_UNLOCKED_TOKENS.update(orig_tokens)
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_24_portable_json_export_import_merge_replace_and_security_guards(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_v2224_json_")
        orig_file = studio.STUDIO_SETTINGS_FILE
        orig_snip = studio.SNIPPETS_DIR
        try:
            studio.STUDIO_SETTINGS_FILE = os.path.join(td, "studio_settings.json")
            studio.SNIPPETS_DIR = os.path.join(td, "snippets")
            os.makedirs(studio.SNIPPETS_DIR, exist_ok=True)

            # Create custom settings & snippet
            st = studio.load_studio_settings()
            st["user_profiles"]["SPV01"] = studio.normalize_user_profile({
                "display_name": "Supervisor",
                "ui_theme": {"accent": "#4f46e5", "app_title": "SPV Monitor"},
            }, "SPV01")
            st["default_subs"]["AUDIT_LOG"] = {"enabled": True, "desc": "Audit helper", "dsl": "log: AUDIT"}
            st["security"]["passcode_hash"] = "deadbeef"
            st["security"]["passcode_salt"] = "cafebabe"
            studio.save_studio_settings(st, preserve_security_secrets=False)
            studio.save_snippet_file("My_Custom_Flow", "Custom desc", "log: custom")

            # Export bundle
            bundle = studio.export_studio_settings_bundle(["user_profiles", "default_config", "default_subs", "snippets", "connections", "mail_profiles"])
            raw_json = json.dumps(bundle)
            self.assertEqual(bundle["bundle_type"], "rpa_studio_settings_bundle")
            self.assertNotIn("deadbeef", raw_json)
            self.assertNotIn("cafebabe", raw_json)
            self.assertIn("SPV01", bundle["sections"]["user_profiles"])
            self.assertIn("AUDIT_LOG", bundle["sections"]["default_subs"])
            self.assertTrue(any(x["name"] == "My_Custom_Flow" for x in bundle["sections"]["snippets"]))

            # Secret stripper guard
            stripped = studio._strip_secret_fields({"alias": "DB1", "host": "10.0.0.1", "password": "P@SS", "api_key": "K", "nested": {"secret_token": "X", "port": 23}})
            self.assertNotIn("password", stripped)
            self.assertNotIn("api_key", stripped)
            self.assertNotIn("secret_token", stripped["nested"])
            self.assertEqual(stripped["host"], "10.0.0.1")

            # Import MERGE + path-traversal rejection
            imp_payload = {
                "bundle_type": "rpa_studio_settings_bundle",
                "sections": {
                    "user_profiles": {"OPR02": {"display_name": "Operator 2"}},
                    "snippets": [
                        {"name": "../../evil_escape", "desc": "bad", "code": "log: bad"},
                        {"name": "Safe_Team_Snip", "desc": "good", "code": "log: team"},
                    ],
                },
            }
            res_m = studio.import_studio_settings_bundle(imp_payload, mode="merge")
            self.assertEqual(res_m["status"], "OK")
            after_m = studio.load_studio_settings()
            self.assertIn("SPV01", after_m["user_profiles"])
            self.assertIn("OPR02", after_m["user_profiles"])
            # Security secrets must be preserved (never wiped by import)
            self.assertEqual(after_m["security"]["passcode_hash"], "deadbeef")
            self.assertTrue(os.path.isfile(os.path.join(studio.SNIPPETS_DIR, "Safe_Team_Snip.txt")))
            self.assertFalse(os.path.exists(os.path.join(td, "evil_escape.txt")))

            # Built-in snippet hiding policy
            after_m["snippets_policy"]["show_builtin_defaults"] = False
            studio.save_studio_settings(after_m)
            vis_snips = studio.list_snippets(include_hidden=False)
            self.assertTrue(all(not x.get("is_builtin") for x in vis_snips))
            self.assertTrue(any(x["name"] == "Safe_Team_Snip" for x in vis_snips))

            # Import REPLACE replaces user_profiles cleanly while preserving DEFAULT
            res_r = studio.import_studio_settings_bundle({"sections": {"user_profiles": {"ONLY_ME": {"display_name": "Only"}}}}, mode="replace")
            self.assertEqual(res_r["status"], "OK")
            after_r = studio.load_studio_settings()
            self.assertIn("DEFAULT", after_r["user_profiles"])
            self.assertIn("ONLY_ME", after_r["user_profiles"])
            self.assertNotIn("SPV01", after_r["user_profiles"])
        finally:
            studio.STUDIO_SETTINGS_FILE = orig_file
            studio.SNIPPETS_DIR = orig_snip
            shutil.rmtree(td, ignore_errors=True)

    def test_v22_24_ui_studio_settings_custom_theme_admin_lock_and_quality_gates(self):
        from collections import Counter
        import studio_ui as _ui_mod
        html = _ui_mod.HTML_APP
        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        self.assertIsNotNone(m_sc)
        html_no_js = html[:m_sc.start()]

        # 1. Required v22.24 Studio Settings UI tokens & Copyright preservation
        for tok in (
            'id="tab-btn-settings"',
            'id="view-settings"',
            'id="settings-sub-profiles"',
            'id="settings-sub-appearance"',
            'id="settings-sub-defaults"',
            'id="settings-sub-transfer"',
            'id="settings-sub-security"',
            'id="admin-unlock-modal"',
            'id="preview-user-banner"',
            "applyStudioUserProfile",
            "exportStudioSettingsJson",
            "importStudioSettingsJson",
            "saveSubToStudioDefaults",
            "initAdminUnlockShortcut",
            "Ctrl+Shift+A",
            "Copyright &copy; Hendrawan CBS 2026.",
        ):
            self.assertIn(tok, html, f"Missing v22.24 Studio Settings UI token: {tok}")

        # 2. Balanced <div> tags & zero duplicate static IDs
        self.assertEqual(
            len(re.findall(r"<div\b", html_no_js, re.I)),
            len(re.findall(r"</div\s*>", html_no_js, re.I)),
            "Unbalanced <div> tags in studio_ui.py",
        )
        ids = re.findall(r'\bid="([^"]+)"', html_no_js)
        dups = {k: v for k, v in Counter(ids).items() if v > 1}
        self.assertEqual(dups, {}, f"Duplicate static IDs found: {dups}")

        # 3. Valid JS syntax via node --check
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(m_sc.group(1))
            js_path = tf.name
        try:
            chk = subprocess.run(["node", "--check", js_path], capture_output=True, text=True, timeout=15)
            self.assertEqual(chk.returncode, 0, f"studio_ui.py JS syntax error: {chk.stderr}")
        finally:
            if os.path.exists(js_path):
                os.remove(js_path)


class Test67V2225ClCommandAutoTableJobLogAndAdminForceLock(unittest.TestCase):
    """v22.25 Final: AS/400 CL Command Card (cl_cmd:) via SQL/DB2 Profile, Auto-Table Spool & JobLog Detection,
    CPYSPLF Fallback, CPD0043 Retry, Mandatory Play Confirmation (Zero Run Warnings & Zero Presets),
    and Immediate Admin Force-Lock (even when Windows User ID is in admin_users)."""

    def test_v22_25_prepare_cl_cmd_and_auto_table_parsers_spool_and_joblog(self):
        # 1. prepare_ibmi_cl_command: interactive-only WRKOBJ translates to batch DSPOBJD; batch WRK*/DSP*/PRT* get auto OUTPUT(*PRINT)
        c1, orig1, a1, v1 = integ.prepare_ibmi_cl_command("WRKOBJ OBJ([LIB]/CUST*)", {"LIB": "MYLIB"})
        self.assertEqual(c1, "DSPOBJD OBJ(MYLIB/CUST*) OBJTYPE(*ALL) DETAIL(*BASIC) OUTPUT(*PRINT)")
        self.assertEqual(orig1, "WRKOBJ OBJ(MYLIB/CUST*)")
        self.assertFalse(a1)
        self.assertEqual(v1, "WRKOBJ")

        c2, orig2, a2, v2 = integ.prepare_ibmi_cl_command("WRKSBSJOB SBS(QBATCH)")
        self.assertEqual(c2, "WRKSBSJOB SBS(QBATCH) OUTPUT(*PRINT)")
        self.assertTrue(a2)
        self.assertEqual(v2, "WRKSBSJOB")

        # Already has OUTPUT(...) -> preserve as-is
        c3, orig3, a3, v3 = integ.prepare_ibmi_cl_command("DSPLIB LIB(QGPL) OUTPUT(*OUTFILE)")
        self.assertEqual(c3, "DSPLIB LIB(QGPL) OUTPUT(*OUTFILE)")
        self.assertFalse(a3)

        # Non-report commands (CLRPFM, CALL, CPYF, DSPPFM) -> do NOT auto-append OUTPUT(*PRINT)
        for raw_c in ("CLRPFM FILE(MYLIB/TMPPF)", "CALL PGM(MYLIB/MYPGM)", "CPYF FROMFILE(A) TOFILE(B)", "DSPPFM FILE(MYLIB/PF1)"):
            cx, _, ax, _ = integ.prepare_ibmi_cl_command(raw_c)
            self.assertEqual(cx, raw_c)
            self.assertFalse(ax, f"Should not auto-append OUTPUT(*PRINT) to: {raw_c}")

        # 2. parse_ibmi_cl_output_table: multi-page WRKOBJ spool with IBM i banner, repeated header, and footer
        wrkobj_spool = "\n".join([
            "5770SS1 V7R4M0  190621                        Work with Objects                       12/20/26  14:05:00  Page    1",
            "  Library . . . . . . . :   MYLIB",
            "",
            "  Object      Type      Library     Attribute   Text",
            "  CUSTMAST    *FILE     MYLIB       PF          Customer Master File",
            "  CUSTIDX1    *FILE     MYLIB       LF          Customer Index by CIF",
            "  CUSTRPT     *PGM      MYLIB       RPGLE       Customer Daily Report",
            "5770SS1 V7R4M0  190621                        Work with Objects                       12/20/26  14:05:00  Page    2",
            "  Object      Type      Library     Attribute   Text",
            "  CUSTTMP     *FILE     MYLIB       PF          Customer Staging Table",
            "                          * * * * *   E N D   O F   L I S T I N G   * * * * *",
        ])
        tbl = integ.parse_ibmi_cl_output_table(wrkobj_spool)
        self.assertTrue(tbl["is_table"], tbl)
        self.assertEqual(tbl["row_count"], 4)
        self.assertEqual(tbl["columns"], ["OBJECT", "TYPE", "LIBRARY", "ATTRIBUTE", "TEXT"])
        self.assertEqual(tbl["rows"][0]["OBJECT"], "CUSTMAST")
        self.assertEqual(tbl["rows"][0]["TYPE"], "*FILE")
        self.assertEqual(tbl["rows"][0]["TEXT"], "Customer Master File")
        self.assertEqual(tbl["rows"][3]["OBJECT"], "CUSTTMP")

        # 3. parse_ibmi_cl_output_table: dashed table & rejection of free-form non-table text
        dashed = "\n".join([
            "JOB_NAME     USER        STATUS   FUNCTION",
            "-----------  ----------  -------  ----------",
            "BATCH01      OPR01       ACTIVE   PGM-GLPOST",
            "BATCH02      OPR02       MSGW     PGM-EODRUN",
        ])
        t_dash = integ.parse_ibmi_cl_output_table(dashed)
        self.assertTrue(t_dash["is_table"], t_dash)
        self.assertEqual(t_dash["row_count"], 2)
        self.assertEqual(t_dash["rows"][1]["STATUS"], "MSGW")

        plain_text = "Command completed successfully.\nNo spooled output was generated by this operation."
        t_plain = integ.parse_ibmi_cl_output_table(plain_text)
        self.assertFalse(t_plain["is_table"])
        self.assertEqual(t_plain["row_count"], 0)

        # 4. parse_ibmi_joblog_table: structured QSYS2.JOBLOG_INFO rows AND raw DSPJOBLOG text fallback
        jl_rows = [
            {"ORDINAL_POSITION": 101, "MESSAGE_ID": "CPC2196", "MESSAGE_TYPE": "COMPLETION", "SEVERITY": 0, "MESSAGE_TIMESTAMP": "2026-12-20 14:05:01", "MESSAGE_TEXT": "Library MYLIB added to library list."},
            {"ORDINAL_POSITION": 102, "MESSAGE_ID": "CPC3101", "MESSAGE_TYPE": "COMPLETION", "SEVERITY": 0, "MESSAGE_TIMESTAMP": "2026-12-20 14:05:02", "MESSAGE_TEXT": "Member TMPPF file TMPPF in MYLIB cleared."},
        ]
        jl_cols, jl_parsed_rows, jl_txt, jl_last_id, jl_last_msg = integ.parse_ibmi_joblog_table(joblog_rows=jl_rows)
        self.assertEqual(jl_cols[0], "MSG_ID")
        self.assertEqual(len(jl_parsed_rows), 2)
        self.assertEqual(jl_parsed_rows[1]["MSG_ID"], "CPC3101")
        self.assertEqual(jl_last_id, "CPC3101")
        self.assertIn("cleared", jl_last_msg)
        self.assertIn("CPC2196", jl_txt)

        dspjoblog_txt = "\n".join([
            "5770SS1 V7R4M0  190621                           Display Job Log",
            "CPC2196    Completion              00   12/20/26  14:05:01.100  QLICHLLE     QSYS        01A2     QCMD         QSYS        01C8",
            "                                     Message . . . . :   Library MYLIB added to library list.",
            "CPF2105    Escape                  40   12/20/26  14:05:02.250  QLIDLOBJ     QSYS        0455     QCMD         QSYS        01C8",
            "                                     Message . . . . :   Object TESTX in MYLIB type *FILE not found.",
        ])
        jl2_cols, jl2_rows, _, jl2_last_id, jl2_last_msg = integ.parse_ibmi_joblog_table(joblog_rows=None, raw_text=dspjoblog_txt)
        self.assertEqual(len(jl2_rows), 2, jl2_rows)
        self.assertEqual(jl2_rows[0]["MSG_ID"], "CPC2196")
        self.assertEqual(jl2_rows[1]["MSG_ID"], "CPF2105")
        self.assertEqual(jl2_last_id, "CPF2105")
        self.assertIn("not found", jl2_last_msg)

    def test_v22_25_execute_cl_cmd_spool_cpysplf_fallback_cpd0043_retry_and_joblog_table(self):
        # (A) WRKOBJ with Spool Table + JobLog + Visual Extract (sql_cell & regex) + Excel Export
        class _FakeClSpoolSession:
            engine_label = "MockDB2"
            def __init__(self, fail_spooled_fn=False):
                self.fail_spooled_fn = fail_spooled_fn
                self.qcmd_calls = []
                self.spool_created = False
                self.closed = False

            def connect(self):
                return {"ok": True}

            def close(self, rollback_uncommitted=False):
                self.closed = True

            def query(self, sql, params=None, max_rows=5000):
                su = sql.upper()
                if "MAX(ORDINAL_POSITION)" in su:
                    return {"ok": True, "columns": ["M"], "rows": [{"M": 50}], "row_count": 1}
                if "QSYS2.SPOOLED_FILE_INFO" in su:
                    if not self.spool_created:
                        return {"ok": True, "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"], "rows": [], "row_count": 0}
                    return {
                        "ok": True,
                        "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"],
                        "rows": [{"SPOOLED_FILE_NAME": "QPRTOBJD", "SPOOLED_FILE_NUMBER": 1, "QUALIFIED_JOB_NAME": "123456/HEND/QZDASOINIT"}],
                        "row_count": 1,
                    }
                if "SYSTOOLS.SPOOLED_FILE_DATA" in su:
                    if self.fail_spooled_fn:
                        return {"ok": False, "err": "[SQL0204] SPOOLED_FILE_DATA in SYSTOOLS type *N not found."}
                    return {
                        "ok": True,
                        "columns": ["SPOOLED_DATA"],
                        "rows": [
                            {"SPOOLED_DATA": "5770SS1 V7R4M0  Work with Objects  Page 1"},
                            {"SPOOLED_DATA": "  Object      Type      Library     Attribute   Text"},
                            {"SPOOLED_DATA": "  OBJ001      *FILE     MYLIB       PF          Account Master"},
                            {"SPOOLED_DATA": "  OBJ002      *PGM      MYLIB       RPGLE       Account Inquiry"},
                        ],
                        "row_count": 4,
                    }
                if "QTEMP.RPACMDTMP" in su:
                    return {
                        "ok": True,
                        "columns": ["RPACMDTMP"],
                        "rows": [
                            {"RPACMDTMP": "  Object      Type      Library     Attribute   Text"},
                            {"RPACMDTMP": "  FALLBK1     *FILE     MYLIB       PF          CPYSPLF Fallback Row"},
                        ],
                        "row_count": 2,
                    }
                if "QSYS2.JOBLOG_INFO" in su:
                    return {
                        "ok": True,
                        "columns": ["ORDINAL_POSITION", "MESSAGE_ID", "MESSAGE_TYPE", "SEVERITY", "MESSAGE_TIMESTAMP", "MESSAGE_TEXT"],
                        "rows": [
                            {"ORDINAL_POSITION": 51, "MESSAGE_ID": "CPC2101", "MESSAGE_TYPE": "COMPLETION", "SEVERITY": 0, "MESSAGE_TIMESTAMP": "2026-12-20 14:10:01", "MESSAGE_TEXT": "WRKOBJ completed normally."},
                        ],
                        "row_count": 1,
                    }
                return {"ok": True, "columns": [], "rows": [], "row_count": 0}

            def modify(self, statements, use_tx=False, dry_run=False):
                for st in statements:
                    params = st.get("params") or []
                    cmd_txt = str(params[0]) if params else str(st.get("sql") or "")
                    self.qcmd_calls.append(cmd_txt)
                    if cmd_txt.upper().startswith(("WRKOBJ", "DSPOBJD")):
                        self.spool_created = True
                return {"ok": True, "affected": 1, "err": ""}

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2225_cl_") as td:
            xlsx_out = os.path.join(td, "wrkobj_export.xlsx")
            sess_a = _FakeClSpoolSession(fail_spooled_fn=False)
            vars_a = {"PAT": "OBJ*"}
            res_a = integ.execute_cl_cmd_step(
                {
                    "type": "cl_cmd",
                    "profile": "DB2_PUB400",
                    "cmd": "WRKOBJ OBJ(MYLIB/[PAT])",
                    "extract": "FIRST_OBJ=sql_cell:1,OBJECT; FIRST_ATTR=regex:OBJ001\\s+\\*FILE\\s+MYLIB\\s+(\\S+)",
                    "export_path": xlsx_out,
                    "export_fmt": "xlsx",
                },
                vars_a,
                session_override=sess_a,
            )
            self.assertTrue(res_a["ok"], res_a)
            self.assertEqual(res_a["cmd_executed"], "DSPOBJD OBJ(MYLIB/OBJ*) OBJTYPE(*ALL) DETAIL(*BASIC) OUTPUT(*PRINT)")
            self.assertTrue(res_a["is_table"])
            self.assertEqual(res_a["table_source"], "spool")
            self.assertEqual(len(res_a["rows"]), 2)
            self.assertEqual(res_a["columns"], ["OBJECT", "TYPE", "LIBRARY", "ATTRIBUTE", "TEXT"])
            self.assertTrue(res_a["vars"]["CL_OK"])
            self.assertTrue(res_a["vars"]["CL_IS_TABLE"])
            self.assertEqual(res_a["vars"]["CL_TABLE_SOURCE"], "spool")
            self.assertEqual(res_a["vars"]["CL_R1_OBJECT"], "OBJ001")
            self.assertEqual(res_a["vars"]["CL_COL_OBJECT"], "OBJ001")
            self.assertEqual(res_a["vars"]["CL_MSG_ID"], "CPC2101")
            self.assertEqual(res_a["vars"]["FIRST_OBJ"], "OBJ001")
            self.assertEqual(res_a["vars"]["FIRST_ATTR"], "PF")
            self.assertTrue(os.path.isfile(xlsx_out), "Excel export file must be generated for CL table")
            self.assertEqual(res_a["vars"]["CL_EXPORT_FILE"], xlsx_out)

            # (B) CPYSPLF Fallback when SYSTOOLS.SPOOLED_FILE_DATA fails
            sess_b = _FakeClSpoolSession(fail_spooled_fn=True)
            res_b = integ.execute_cl_cmd_step(
                {"type": "cl_cmd", "profile": "DB2_PUB400", "cmd": "WRKOBJ OBJ(MYLIB/FALL*)"},
                {},
                session_override=sess_b,
            )
            self.assertTrue(res_b["ok"], res_b)
            self.assertTrue(any("CPYSPLF" in c and "QTEMP/RPACMDTMP" in c for c in sess_b.qcmd_calls), sess_b.qcmd_calls)
            self.assertTrue(res_b["is_table"])
            self.assertEqual(res_b["rows"][0]["OBJECT"], "FALLBK1")

            # Security guard: _read_single_spool_lines rejects unsafe spool names before CPYSPLF
            bad_lines = integ._read_single_spool_lines(
                sess_b,
                {"name": "BAD'; DLTF X/*", "number": 1, "job_name": "123456/U/J"},
            )
            self.assertEqual(bad_lines, [])

        # (C) CPD0043 auto-retry without OUTPUT(*PRINT) + JobLog auto-table when no spool created
        class _FakeCpd0043Session:
            engine_label = "MockDB2"
            def __init__(self):
                self.cmds = []
            def connect(self):
                return {"ok": True}
            def close(self, rollback_uncommitted=False):
                pass
            def query(self, sql, params=None, max_rows=5000):
                su = sql.upper()
                if "MAX(ORDINAL_POSITION)" in su:
                    return {"ok": True, "columns": ["M"], "rows": [{"M": 10}], "row_count": 1}
                if "SPOOLED_FILE_INFO" in su or "OUTPUT_QUEUE_ENTRIES" in su:
                    return {"ok": True, "columns": [], "rows": [], "row_count": 0}
                if "QSYS2.JOBLOG_INFO" in su:
                    return {
                        "ok": True,
                        "columns": ["ORDINAL_POSITION", "MESSAGE_ID", "MESSAGE_TYPE", "SEVERITY", "MESSAGE_TIMESTAMP", "MESSAGE_TEXT"],
                        "rows": [
                            {"ORDINAL_POSITION": 11, "MESSAGE_ID": "CPC2198", "MESSAGE_TYPE": "COMPLETION", "SEVERITY": 0, "MESSAGE_TIMESTAMP": "2026-12-20 14:20:01", "MESSAGE_TEXT": "Current library changed to MYLIB."},
                        ],
                        "row_count": 1,
                    }
                return {"ok": True, "columns": [], "rows": [], "row_count": 0}
            def modify(self, statements, use_tx=False, dry_run=False):
                cmd_txt = str((statements[0].get("params") or [""])[0])
                self.cmds.append(cmd_txt)
                if "OUTPUT(*PRINT)" in cmd_txt.upper():
                    return {"ok": False, "err": "[CPD0043] Keyword OUTPUT not valid for this command."}
                return {"ok": True, "affected": 1, "err": ""}

        sess_c = _FakeCpd0043Session()
        res_c = integ.execute_cl_cmd_step(
            {"type": "cl_cmd", "profile": "DB2_PUB400", "cmd": "DSPJOBD JOBD(MYLIB/MYJOBD)"},
            {},
            session_override=sess_c,
        )
        self.assertTrue(res_c["ok"], res_c)
        self.assertEqual(len(sess_c.cmds), 2, "Must retry once without OUTPUT(*PRINT) on CPD0043")
        self.assertIn("OUTPUT(*PRINT)", sess_c.cmds[0])
        self.assertNotIn("OUTPUT(*PRINT)", sess_c.cmds[1])
        self.assertEqual(res_c["cmd_executed"], "DSPJOBD JOBD(MYLIB/MYJOBD)")
        self.assertTrue(res_c["is_table"])
        self.assertEqual(res_c["table_source"], "joblog")
        self.assertEqual(res_c["vars"]["CL_TABLE_SOURCE"], "joblog")
        self.assertEqual(res_c["vars"]["CL_MSG_ID"], "CPC2198")

    def test_v22_25_dsl_roundtrip_engine_exec_non5250_and_preflight_zero_run_warning(self):
        # 1. DSL serialize & parse round-trip
        step_orig = {
            "type": "cl_cmd",
            "profile": "DB2_PUB400",
            "cmd": "WRKOBJ OBJ(MYLIB/CUST*)",
            "max_lines": "2500",
            "timeout": "45",
            "export_fmt": "xlsx",
            "export_path": "output/cl_objs.xlsx",
            "export_sheet": "CL_Objects",
            "extract": "FIRST_OBJ=sql_cell:0,OBJECT",
        }
        dsl_text = core.serialize_steps([step_orig])
        dsl_line = dsl_text[0] if isinstance(dsl_text, list) else str(dsl_text)
        self.assertTrue(dsl_line.strip().startswith("cl_cmd:"), dsl_line)
        self.assertIn("profile=DB2_PUB400", dsl_line)
        self.assertIn("WRKOBJ OBJ(MYLIB/CUST*)", dsl_line)
        parsed = core.parse_single_command(dsl_line.strip())
        self.assertEqual(parsed["type"], "cl_cmd")
        self.assertEqual(parsed["profile"], "DB2_PUB400")
        self.assertEqual(parsed["cmd"], "WRKOBJ OBJ(MYLIB/CUST*)")
        self.assertEqual(str(parsed["max_lines"]), "2500")
        self.assertEqual(str(parsed["timeout"]), "45")
        self.assertEqual(parsed["export_fmt"], "xlsx")
        self.assertEqual(parsed["export_path"], "output/cl_objs.xlsx")
        self.assertEqual(parsed["export_sheet"], "CL_Objects")
        self.assertEqual(parsed["extract"], "FIRST_OBJ=sql_cell:0,OBJECT")

        # 2. Non-5250 workflow detection & AST variable extraction
        self.assertFalse(core.workflow_requires_5250([parsed]), "cl_cmd-only workflow MUST NOT require 5250 PC5250 session")
        _, _, assigned_vars = core.extract_ast_variables({"setup": [parsed]})
        self.assertIn("CL_EXPORT_FILE", assigned_vars)
        self.assertIn("FIRST_OBJ", assigned_vars)
        self.assertIn("CL_OK", core.BUILTIN_VARS_SET)
        self.assertIn("CL_IS_TABLE", core.BUILTIN_VARS_SET)
        self.assertIn("CL_JOBLOG_JSON", core.BUILTIN_VARS_SET)
        self.assertTrue(core.is_builtin_var("CL_R1_OBJECT"))
        self.assertTrue(core.is_builtin_var("CL_COL_OBJECT"))

        # 3. RPAEngine._exec_cl_cmd populates engine.vars & artifacts
        eng_inst = engine.RPAEngine.__new__(engine.RPAEngine)
        eng_inst.base_dir = tempfile.mkdtemp(prefix="rpa_ut_v2225_eng_")
        eng_inst.headers = {}
        eng_inst.vars = {}
        eng_inst.artifacts = []
        eng_inst.logger = None
        eng_inst._get_auth_vault_for_integration = lambda: {}
        try:
            fake_cl_res = {
                "ok": True,
                "vars": {"CL_OK": True, "CL_IS_TABLE": True, "CL_ROW_COUNT": 3, "CL_OUT": "OBJ1\nOBJ2"},
                "cmd_executed": "WRKOBJ OBJ(MYLIB/CUST*) OUTPUT(*PRINT)",
                "row_count": 3,
                "is_table": True,
                "table_source": "spool",
                "spool_count": 1,
                "msg_id": "CPC2101",
                "err": "",
                "export_file": "",
            }
            with mock.patch("rpa_engine_as400.execute_cl_cmd_step", return_value=fake_cl_res):
                eng_inst._exec_cl_cmd(parsed)
            self.assertTrue(eng_inst.vars.get("CL_OK"))
            self.assertEqual(eng_inst.vars.get("CL_ROW_COUNT"), 3)
            self.assertEqual(eng_inst._trace_step_status(parsed), "OK")
        finally:
            shutil.rmtree(eng_inst.base_dir, ignore_errors=True)

        # 4. Pre-flight validation: uses SQL profile, ZERO warnings on Run even for CLRPFM/DLTF!
        cfg_ok = "\n".join([
            "MODE: none",
            "",
            "[SETUP]",
            'cl_cmd: profile=DB2_TEST_PROF | cmd="CLRPFM FILE(MYLIB/TMPPF)"',
        ])
        with mock.patch.object(studio, "get_connection_profile", return_value={"alias": "DB2_TEST_PROF", "kind": "sql", "host": "pub400.com"}):
            pf_ok = studio.validate_config_preflight(cfg_ok)
        self.assertEqual(pf_ok["errors"], [], f"Unexpected pre-flight errors: {pf_ok}")
        self.assertEqual(pf_ok["warnings"], [], f"Run MUST have zero warnings for CL commands: {pf_ok}")

        cfg_missing_prof = 'MODE: none\n\n[SETUP]\ncl_cmd: cmd="WRKOBJ OBJ(QGPL/*)"\n'
        with mock.patch.object(studio, "get_connection_profile", return_value=None):
            pf_err = studio.validate_config_preflight(cfg_missing_prof)
        self.assertTrue(any("Connection Profile" in e or "SQL" in e for e in pf_err["errors"]), pf_err)

    def test_v22_25_admin_force_lock_and_ui_confirm_modal_zero_presets_gates(self):
        td = tempfile.mkdtemp(prefix="rpa_ut_v2225_lock_")
        orig_file = studio.STUDIO_SETTINGS_FILE
        orig_tokens = dict(studio._ADMIN_UNLOCKED_TOKENS)
        orig_forced = set(studio._ADMIN_FORCE_LOCKED_USERS)
        try:
            studio.STUDIO_SETTINGS_FILE = os.path.join(td, "studio_settings.json")
            studio._ADMIN_UNLOCKED_TOKENS.clear()
            studio._ADMIN_FORCE_LOCKED_USERS.clear()

            # 1. Safeguard: refuse force-lock if no Admin Passcode has been set yet
            ok_no_pw, msg_no_pw, _ = studio.force_lock_admin_session(user_id="IT210301")
            self.assertFalse(ok_no_pw)
            self.assertIn("Sandi Admin", msg_no_pw)
            self.assertNotIn("IT210301", studio._ADMIN_FORCE_LOCKED_USERS)

            # 2. Configure PBKDF2 Admin Passcode & list IT210301 in admin_users (even with lock_enabled=False initially)
            h_hex, s_hex = studio._hash_admin_passcode("Master#2026")
            st = studio.load_studio_settings()
            st["security"]["lock_enabled"] = False
            st["security"]["admin_users"] = ["IT210301"]
            st["security"]["passcode_hash"] = h_hex
            st["security"]["passcode_salt"] = s_hex
            studio.save_studio_settings(st, preserve_security_secrets=False)

            # Before force-lock: IT210301 is admin
            st_loaded = studio.load_studio_settings()
            self.assertTrue(studio.is_studio_admin(st_loaded, user_id="IT210301"))

            # 3. Force-lock immediately -> auto-enables lock_enabled=True AND locks IT210301 even though in admin_users!
            ok_lock, msg_lock, st_after = studio.force_lock_admin_session(user_id="IT210301")
            self.assertTrue(ok_lock, msg_lock)
            self.assertTrue(st_after["security"]["lock_enabled"])
            self.assertFalse(
                studio.is_studio_admin(st_after, user_id="IT210301"),
                "Admin Force-Lock MUST lock session immediately even when user is in admin_users!",
            )
            eff_locked = studio.resolve_effective_studio_profile(st_after, user_id="IT210301")
            self.assertFalse(eff_locked["is_admin"])
            self.assertTrue(eff_locked["force_locked"])

            # 4. Valid Passcode unlock token overrides force-lock and restores admin access
            studio._ADMIN_UNLOCKED_TOKENS["tok_v2225_ok"] = {"unlocked_at": 1.0, "user_id": "IT210301"}
            self.assertTrue(studio.is_studio_admin(st_after, user_id="IT210301", admin_token="tok_v2225_ok"))
            studio._ADMIN_FORCE_LOCKED_USERS.discard("IT210301")
            self.assertTrue(studio.is_studio_admin(st_after, user_id="IT210301"))
        finally:
            studio.STUDIO_SETTINGS_FILE = orig_file
            studio._ADMIN_UNLOCKED_TOKENS.clear()
            studio._ADMIN_UNLOCKED_TOKENS.update(orig_tokens)
            studio._ADMIN_FORCE_LOCKED_USERS.clear()
            studio._ADMIN_FORCE_LOCKED_USERS.update(orig_forced)
            shutil.rmtree(td, ignore_errors=True)

        # 5. UI & Server Quality Gates for v22.25
        html = ui_mod.HTML_APP
        for tok in (
            'id="cl-cmd-confirm-modal"',
            'id="cl-mc-title"',
            'id="cl-mc-cmd"',
            'id="btn-cl-mc-exec"',
            'id="it-tab-joblog"',
            'id="it-pane-joblog"',
            "openClCmdConfirmModal",
            "renderClJobLogPanel",
            "onRailAdminLockClick",
            "lockAdminSessionNow",
            "CL_IS_TABLE",
            "CL_JOBLOG_JSON",
        ):
            self.assertIn(tok, html, f"Missing v22.25 UI token: {tok}")

        # Verify cl_cmd card has SQL Connection Profile dropdown & plain empty command box with ZERO quick-command presets
        m_cl = re.search(r'else if \(s\.type === "cl_cmd"\).*?else if \(s\.type === "log"\)', html, flags=re.S)
        self.assertIsNotNone(m_cl, "Could not locate cl_cmd card renderer in studio_ui.py")
        cl_js = m_cl.group(0)
        self.assertIn('data-k="profile"', cl_js)
        self.assertIn('data-k="cmd"', cl_js)
        for forbidden_preset in ("data-cl-preset", "Quick Command", "WRKACTJOB", "WRKSBSJOB", "WRKOBJ", "DSPLIB", "preset"):
            self.assertNotIn(forbidden_preset, cl_js, f"cl_cmd card MUST NOT contain quick-command presets: {forbidden_preset}")

        # Verify both Play button AND Test & Pick invoke openClCmdConfirmModal for cl_cmd
        self.assertGreaterEqual(html.count("openClCmdConfirmModal("), 2, "Both Play and Test & Pick must require Play confirmation modal")

        # Verify rpa_studio.py wires force_lock_admin_session on /api/studio_settings/admin/lock
        with open(os.path.join(HERE, "rpa_studio.py"), "r", encoding="utf-8") as fp:
            st_src = fp.read()
        self.assertIn("force_lock_admin_session", st_src)
        self.assertIn("_ADMIN_FORCE_LOCKED_USERS", st_src)


class Test68V2226ClCmdAntiHangZeroSystemScanDspjobAndWrkobjBatchTranslate(unittest.TestCase):
    """v22.26 Final: Fixes AS/400 CL Command hang (removes QSYS2.OUTPUT_QUEUE_ENTRIES_BASIC full-system scan,
    fixes SPOOLED_FILE_INFO column SPOOLED_FILE_NUMBER & QUALIFIED_JOB_NAME, adds instant JOB(*) DSPJOB OPTION(*SPLF)
    fallback for IBM i 7.3-), auto-translates interactive-only WRKOBJ/WRKLIB/WRKUSRPRF/WRKOBJPDM/WRKMBRPDM to IBM i
    batch equivalents (preventing CPD0031 & CPD0043), hardens QSYS.QCMDEXC fallback, eliminates JobLog leakage, and
    propagates timeout."""

    def test_v22_26_zero_system_wide_spool_scan_and_correct_spooled_file_info_columns(self):
        with open(os.path.join(HERE, "rpa_integrations.py"), "r", encoding="utf-8") as fp:
            src = fp.read()
        sec6b_idx = src.index("# 6B. AS/400 CL COMMAND ENGINE")
        sec6b_src = src[sec6b_idx:]
        # CRITICAL ANTI-HANG GATE: NEVER query QSYS2.OUTPUT_QUEUE_ENTRIES_BASIC or QSYS2.OUTPUT_QUEUE_ENTRIES!
        self.assertNotIn("FROM QSYS2.OUTPUT_QUEUE_ENTRIES", sec6b_src.upper())
        self.assertNotIn("OUTPUT_QUEUE_ENTRIES_BASIC", sec6b_src.upper())
        # Must use official IBM i SPOOLED_FILE_INFO columns: SPOOLED_FILE_NUMBER & QUALIFIED_JOB_NAME
        self.assertIn("SPOOLED_FILE_NUMBER", sec6b_src)
        self.assertIn("QUALIFIED_JOB_NAME", sec6b_src)

        captured_sqls = []
        class _ProbeSess:
            def query(self, sql, params=None, max_rows=500):
                captured_sqls.append(sql)
                return {
                    "ok": True,
                    "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"],
                    "rows": [
                        {"SPOOLED_FILE_NAME": "QPRTOBJD", "SPOOLED_FILE_NUMBER": 3, "QUALIFIED_JOB_NAME": "654321/HEND/QZDASOINIT"},
                        {"SPOOLED_FILE_NAME": "QPDSPJOB", "SPOOLED_FILE_NUMBER": 4, "QUALIFIED_JOB_NAME": "654321/HEND/QZDASOINIT"},
                    ],
                }
        ok, spools = integ._list_current_job_spools(_ProbeSess())
        self.assertTrue(ok)
        self.assertEqual(len(captured_sqls), 1)
        self.assertIn("SPOOLED_FILE_NUMBER", captured_sqls[0])
        self.assertIn("QUALIFIED_JOB_NAME", captured_sqls[0])
        self.assertNotIn(" FILE_NUMBER,", captured_sqls[0])
        # QPDSPJOB helper spool is excluded
        self.assertEqual(spools, [{"name": "QPRTOBJD", "num": "3", "job": "654321/HEND/QZDASOINIT"}])

    def test_v22_26_dspjob_option_splf_universal_fallback_and_cleanup(self):
        # Simulates IBM i 7.3 (where QSYS2.SPOOLED_FILE_INFO returns SQL0204) -> instant JOB(*) DSPJOB fallback
        class _FakeIbmi73Session:
            engine_label = "MockIBMi73_ODBC"
            def __init__(self):
                self.queries = []
                self.cmds = []
                self.dspobjd_ran = False
            def connect(self):
                return {"ok": True}
            def close(self, rollback_uncommitted=False):
                pass
            def query(self, sql, params=None, max_rows=5000):
                self.queries.append(sql)
                su = sql.upper()
                if "SPOOLED_FILE_INFO" in su:
                    return {"ok": False, "sqlstate": "42704", "error": "[SQL0204] SPOOLED_FILE_INFO in QSYS2 not found."}
                if "MAX(ORDINAL_POSITION)" in su:
                    return {"ok": True, "columns": ["LAST_ORD"], "rows": [{"LAST_ORD": 100}]}
                if "QTEMP.RPASPLLS" in su:
                    rows = [
                        {"RPASPLLS": "5770SS1 V7R3M0 160422                  Display Job Spooled Files                  12/20/26 14:25:10   Page    1"},
                        {"RPASPLLS": "Job . . . :   QZDASOINIT     User . . . :   HEND           Number . . . :   123456"},
                        {"RPASPLLS": "File        User        Device or   User Data   Status   Total   Cur   Copies  Form Type  Pty  File"},
                        {"RPASPLLS": "                        Queue                            Pages   Page                          Nbr"},
                    ]
                    if self.dspobjd_ran:
                        rows.append({"RPASPLLS": "QPRTOBJD    HEND        QPRINT      YIDS01PF    RDY          1          1      *STD        5      2  12/20/26  14:25:10"})
                    rows.append({"RPASPLLS": "QPDSPJOB    HEND        QPRINT                  OPN          1          1      *STD        5      3  12/20/26  14:25:10"})
                    return {"ok": True, "columns": ["RPASPLLS"], "rows": rows}
                if "SYSTOOLS.SPOOLED_FILE_DATA" in su:
                    return {"ok": False, "error": "[SQL0204] SPOOLED_FILE_DATA not found."}
                if "QTEMP.RPACMDTMP" in su:
                    return {
                        "ok": True,
                        "columns": ["RPACMDTMP"],
                        "rows": [
                            {"RPACMDTMP": "5770SS1 V7R3M0 160422               Display Object Description - Basic            12/20/26 14:25:10   Page    1"},
                            {"RPACMDTMP": "  Library  . . . . . . . . . . :   USRLIBSM6"},
                            {"RPACMDTMP": "  Object      Type      Attribute               Size  Text"},
                            {"RPACMDTMP": "  YIDS01PF    *FILE     PF                     49152  Master Data YIDS"},
                            {"RPACMDTMP": "                                * * * * *  E N D  O F  L I S T I N G  * * * * *"},
                        ],
                    }
                if "QSYS2.JOBLOG_INFO" in su:
                    return {
                        "ok": True,
                        "columns": ["ORDINAL_POSITION", "MESSAGE_ID", "MESSAGE_TYPE", "SEVERITY", "MSG_TIME", "FROM_PROGRAM", "MESSAGE_TEXT", "MESSAGE_SECOND_LEVEL_TEXT"],
                        "rows": [
                            {"ORDINAL_POSITION": 101, "MESSAGE_ID": "CPC2101", "MESSAGE_TYPE": "COMPLETION", "SEVERITY": 0, "MSG_TIME": "2026-12-20 14:25:10", "FROM_PROGRAM": "QLIDOBJD", "MESSAGE_TEXT": "Display object description completed.", "MESSAGE_SECOND_LEVEL_TEXT": ""},
                        ],
                    }
                return {"ok": True, "columns": [], "rows": []}

            def modify(self, statements, use_tx=False, dry_run=False):
                cmd_txt = str((statements[0].get("params") or [""])[0])
                self.cmds.append(cmd_txt)
                if cmd_txt.upper().startswith("DSPOBJD"):
                    self.dspobjd_ran = True
                return {"ok": True, "affected": 1}

        sess = _FakeIbmi73Session()
        res = integ.execute_cl_cmd_step(
            {"type": "cl_cmd", "profile": "HEND_118", "cmd": "WRKOBJ USRLIBSM6/YIDS01PF"},
            {},
            session_override=sess,
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["cmd_executed"], "DSPOBJD OBJ(USRLIBSM6/YIDS01PF) OBJTYPE(*ALL) DETAIL(*BASIC) OUTPUT(*PRINT)")
        self.assertFalse(any("OUTPUT_QUEUE_ENTRIES" in q.upper() for q in sess.queries), sess.queries)
        self.assertTrue(any("DSPJOB JOB(*) OPTION(*SPLF) OUTPUT(*PRINT)" in c for c in sess.cmds), sess.cmds)
        self.assertTrue(any("DLTSPLF FILE(QPDSPJOB) JOB(*) SPLNBR(*LAST)" in c for c in sess.cmds), sess.cmds)
        self.assertTrue(res["is_table"], res)
        self.assertEqual(res["table_source"], "spool")
        self.assertEqual(len(res["rows"]), 1)
        self.assertEqual(res["rows"][0]["OBJECT"], "YIDS01PF")
        self.assertEqual(res["rows"][0]["TYPE"], "*FILE")
        self.assertEqual(res["rows"][0]["ATTRIBUTE"], "PF")
        self.assertEqual(res["rows"][0]["SIZE"], "49152")
        self.assertEqual(res["rows"][0]["TEXT"], "Master Data YIDS")

    def test_v22_26_interactive_wrk_to_batch_translation_wrkobj_wrklib_wrkusrprf_pdm(self):
        cases = [
            ("WRKOBJ USRLIBSM6/YIDS01PF", "DSPOBJD OBJ(USRLIBSM6/YIDS01PF) OBJTYPE(*ALL) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKOBJ OBJECT*", "DSPOBJD OBJ(OBJECT*) OBJTYPE(*ALL) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKOBJ USRLIBSM6/YIDS* *FILE", "DSPOBJD OBJ(USRLIBSM6/YIDS*) OBJTYPE(*FILE) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("QSYS/WRKOBJ OBJ(USRLIBSM6/YIDS01PF) OBJTYPE(*FILE)", "DSPOBJD OBJ(USRLIBSM6/YIDS01PF) OBJTYPE(*FILE) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKLIB USRLIB*", "DSPOBJD OBJ(QSYS/USRLIB*) OBJTYPE(*LIB) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKLIB *LIBL", "DSPLIBL OUTPUT(*PRINT)"),
            ("WRKUSRPRF HEND*", "DSPOBJD OBJ(QSYS/HEND*) OBJTYPE(*USRPRF) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKUSRPRF HEND", "DSPUSRPRF USRPRF(HEND) TYPE(*BASIC) OUTPUT(*PRINT)"),
            ("WRKOBJPDM LIB(USRLIBSM6) OBJ(YIDS*)", "DSPOBJD OBJ(USRLIBSM6/YIDS*) OBJTYPE(*ALL) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKMBRPDM FILE(USRLIBSM6/QRPGLESRC)", "DSPFD FILE(USRLIBSM6/QRPGLESRC) TYPE(*MBRLIST) OUTPUT(*PRINT)"),
        ]
        for raw, expected in cases:
            cmd_run, orig_cmd, auto_p, _ = integ.prepare_ibmi_cl_command(raw)
            self.assertEqual(cmd_run, expected, f"Mismatch for {raw!r}")
            self.assertEqual(orig_cmd, raw)
            self.assertFalse(auto_p, f"Translated command should not set auto_print fallback: {raw!r}")

        # Batch-safe WRK* commands remain native with auto OUTPUT(*PRINT)
        c_act, _, a_act, _ = integ.prepare_ibmi_cl_command("WRKACTJOB SBS(QBATCH)")
        self.assertEqual(c_act, "WRKACTJOB SBS(QBATCH) OUTPUT(*PRINT)")
        self.assertTrue(a_act)

    def test_v22_26_qsys_qcmdexc_literal_length_fallback_zero_joblog_leak_and_cpd0031_hint(self):
        # 1. QSYS2.QCMDEXC -> QSYS.QCMDEXC(?, 00000000XX.00000) parameterized fallback (NO CAST(? AS DECIMAL) in CALL!)
        mod_log = []
        class _OldQcmdSess:
            def modify(self, statements, use_tx=False, dry_run=False):
                mod_log.append(statements[0])
                if "QSYS2.QCMDEXC" in statements[0]["sql"]:
                    return {"ok": False, "sqlstate": "42704", "error": "[SQL0204] QCMDEXC in QSYS2 not found."}
                return {"ok": True, "affected": 1}

        cmd_sample = "DSPLIBL OUTPUT(*PRINT)"
        r_fb = integ._run_qcmdexc_on_session(_OldQcmdSess(), cmd_sample)
        self.assertTrue(r_fb["ok"])
        self.assertEqual(len(mod_log), 2)
        self.assertEqual(mod_log[1]["sql"], f"CALL QSYS.QCMDEXC(?, {len(cmd_sample):010d}.00000)")
        self.assertEqual(mod_log[1]["params"], [cmd_sample])
        self.assertNotIn("CAST(", mod_log[1]["sql"])

        # 2. Execution order: JobLog is queried BEFORE post-command spool queries, and CPD0031 gets helpful hint
        event_order = []
        class _OrderAndCpd0031Sess:
            engine_label = "MockDB2"
            def connect(self):
                return {"ok": True}
            def close(self, rollback_uncommitted=False):
                pass
            def query(self, sql, params=None, max_rows=5000):
                su = sql.upper()
                if "SPOOLED_FILE_INFO" in su:
                    event_order.append("SPOOL_LIST")
                    return {"ok": True, "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"], "rows": []}
                if "MAX(ORDINAL_POSITION)" in su:
                    event_order.append("JOBLOG_BASE")
                    return {"ok": True, "columns": ["LAST_ORD"], "rows": [{"LAST_ORD": 10}]}
                if "QSYS2.JOBLOG_INFO" in su:
                    event_order.append("JOBLOG_READ")
                    return {
                        "ok": True,
                        "columns": ["ORDINAL_POSITION", "MESSAGE_ID", "MESSAGE_TYPE", "SEVERITY", "MSG_TIME", "FROM_PROGRAM", "MESSAGE_TEXT", "MESSAGE_SECOND_LEVEL_TEXT"],
                        "rows": [
                            {"ORDINAL_POSITION": 11, "MESSAGE_ID": "SQL0206", "MESSAGE_TYPE": "DIAGNOSTIC", "SEVERITY": 30, "MSG_TIME": "2026-12-20 14:30:00", "FROM_PROGRAM": "QSQRUN1", "MESSAGE_TEXT": "Internal SPOOLED_FILE_INFO probe", "MESSAGE_SECOND_LEVEL_TEXT": ""},
                            {"ORDINAL_POSITION": 12, "MESSAGE_ID": "CPD0031", "MESSAGE_TYPE": "DIAGNOSTIC", "SEVERITY": 30, "MSG_TIME": "2026-12-20 14:30:00", "FROM_PROGRAM": "QCAFLD", "MESSAGE_TEXT": "Command STRPDM not allowed in this setting.", "MESSAGE_SECOND_LEVEL_TEXT": ""},
                        ],
                    }
                return {"ok": True, "columns": [], "rows": []}
            def modify(self, statements, use_tx=False, dry_run=False):
                event_order.append("QCMDEXC")
                return {"ok": False, "error": "[SQL0443] Trigger program or external routine detected an error."}

        res_31 = integ.execute_cl_cmd_step(
            {"type": "cl_cmd", "profile": "HEND_118", "cmd": "STRPDM"},
            {},
            session_override=_OrderAndCpd0031Sess(),
        )
        self.assertFalse(res_31["ok"])
        # Order MUST be: SPOOL_LIST (base) -> JOBLOG_BASE -> QCMDEXC -> JOBLOG_READ -> SPOOL_LIST (after)
        self.assertEqual(event_order, ["SPOOL_LIST", "JOBLOG_BASE", "QCMDEXC", "JOBLOG_READ", "SPOOL_LIST"])
        # Internal SPOOLED_FILE_INFO entry filtered out; CPD0031 preserved + helpful Indonesian *INTERACT hint added
        self.assertEqual(len(res_31["joblog_rows"]), 1)
        self.assertEqual(res_31["joblog_rows"][0]["MSG_ID"], "CPD0031")
        self.assertIn("5250", res_31["vars"]["CL_ERR"])
        self.assertIn("CPD0031", res_31["vars"]["CL_ERR"])

    def test_v22_26_timeout_propagation_and_spooled_file_data_typed_params(self):
        # 1. Verify _read_single_spool_lines uses explicit CAST(? AS VARCHAR) + validated integer SPOOLED_FILE_NUMBER
        seen_q = []
        class _ReadSplfSess:
            def query(self, sql, params=None, max_rows=5000):
                seen_q.append((sql, params))
                return {"ok": True, "columns": ["SPOOLED_DATA"], "rows": [{"SPOOLED_DATA": "LINE 1"}]}
        out_l = integ._read_single_spool_lines(_ReadSplfSess(), {"name": "QPRTOBJD", "num": "7", "job": "123456/HEND/QZDASOINIT"})
        self.assertEqual(out_l, ["LINE 1"])
        self.assertIn("CAST(? AS VARCHAR(28))", seen_q[0][0])
        self.assertIn("CAST(? AS VARCHAR(10))", seen_q[0][0])
        self.assertIn("SPOOLED_FILE_NUMBER => 7", seen_q[0][0])
        self.assertEqual(seen_q[0][1], ["123456/HEND/QZDASOINIT", "QPRTOBJD"])

        # Invalid job string falls back safely to "*"
        seen_q.clear()
        integ._read_single_spool_lines(_ReadSplfSess(), {"name": "QPRTOBJD", "num": "2", "job": "BAD;DROP"})
        self.assertEqual(seen_q[0][1], ["*", "QPRTOBJD"])

        # 2. Verify step["timeout"] propagates into _create_sql_session(prof_open)
        captured_profs = []
        class _DummySess:
            engine_label = "MockODBC"
            def connect(self):
                pass
            def close(self, rollback_uncommitted=False):
                pass
            def query(self, sql, params=None, max_rows=5000):
                return {"ok": True, "columns": [], "rows": []}
            def modify(self, statements, use_tx=False, dry_run=False):
                return {"ok": True, "affected": 1}

        def _fake_create(prof_open, username="", password=""):
            captured_profs.append(dict(prof_open))
            return _DummySess()

        with mock.patch.object(integ, "_resolve_sql_profile", return_value=({"alias": "HEND_118", "host": "10.1.91.118", "driver": "auto", "timeout": 30}, "HEND", "SECRET")):
            with mock.patch.object(integ, "_create_sql_session", side_effect=_fake_create):
                res_t = integ.execute_cl_cmd_step(
                    {"type": "cl_cmd", "profile": "HEND_118", "cmd": "DSPLIBL", "timeout": "45"},
                    {},
                )
        self.assertTrue(res_t["ok"])
        self.assertEqual(len(captured_profs), 1)
        self.assertEqual(captured_profs[0]["timeout"], 45)


class Test69V2227ClCmdQprtjobCurrentUserSpoolCaptureAndExpandedWrkMap(unittest.TestCase):
    """v22.27 Final: Fixes QZDASOINIT swapped-user -> <job>/USER/QPRTJOB spool ownership so DSPOBJD / WRK* / DSP*
    spool output is captured immediately via QSYS2.SPOOLED_FILE_INFO(USER_NAME => '*CURRENT', STARTING_TIMESTAMP => ...)
    with 3-tuple (name, num, qualified_job) diffing, exact QPRTJOB read/CPYSPLF, non-silent read diagnostics, and
    expanded 10-command offline interactive WRK* batch translator."""

    def test_v22_27_qprtjob_swapped_user_spool_capture_and_3tuple_diff(self):
        # Simulates real IBM i QZDASOINIT (654321/QUSER/QZDASOINIT swapped to HEND):
        # - Pre-existing spool QPRTOBJD #1 in OLD QPRTJOB 111111/HEND/QPRTJOB
        # - Running WRKOBJ usrlibdm3/yids* -> DSPOBJD creates NEW QPRTOBJD #1 in NEW QPRTJOB 222222/HEND/QPRTJOB
        #   (same spool name & same spool number #1, different qualified job -> MUST be caught by 3-tuple diff!)
        class _QprtjobSession:
            engine_label = "pyodbc (iSeries Access ODBC Driver)"
            def __init__(self):
                self.queries = []
                self.cmds = []
                self.dspobjd_ran = False
            def connect(self):
                return {"ok": True}
            def close(self, rollback_uncommitted=False):
                pass
            def query(self, sql, params=None, max_rows=5000):
                self.queries.append((sql, params))
                su = sql.upper()
                if "SPOOLED_FILE_INFO" in su:
                    # Must use USER_NAME => '*CURRENT' and STARTING_TIMESTAMP (NOT JOB_NAME => '*' which misses QPRTJOB!)
                    if "USER_NAME => '*CURRENT'" not in su:
                        return {"ok": True, "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"], "rows": []}
                    rows = [
                        {"SPOOLED_FILE_NAME": "QPRTOBJD", "SPOOLED_FILE_NUMBER": 1, "QUALIFIED_JOB_NAME": "111111/HEND/QPRTJOB"},
                    ]
                    if self.dspobjd_ran:
                        rows.append({"SPOOLED_FILE_NAME": "QPRTOBJD", "SPOOLED_FILE_NUMBER": 1, "QUALIFIED_JOB_NAME": "222222/HEND/QPRTJOB"})
                    return {"ok": True, "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"], "rows": rows}
                if "MAX(ORDINAL_POSITION)" in su:
                    return {"ok": True, "columns": ["LAST_ORD"], "rows": [{"LAST_ORD": 50}]}
                if "QSYS2.JOBLOG_INFO" in su:
                    return {"ok": True, "columns": ["ORDINAL_POSITION", "MESSAGE_ID", "MESSAGE_TYPE", "SEVERITY", "MSG_TIME", "FROM_PROGRAM", "MESSAGE_TEXT", "MESSAGE_SECOND_LEVEL_TEXT"], "rows": []}
                if "SYSTOOLS.SPOOLED_FILE_DATA" in su:
                    # Must pass exact new QPRTJOB qualified name!
                    if params == ["222222/HEND/QPRTJOB", "QPRTOBJD"]:
                        return {
                            "ok": True,
                            "columns": ["SPOOLED_DATA"],
                            "rows": [
                                {"SPOOLED_DATA": "5770SS1 V7R4M0 190621               Display Object Description - Basic            12/21/26 15:05:34   Page    1"},
                                {"SPOOLED_DATA": "  Library  . . . . . . . . . . :   USRLIBDM3"},
                                {"SPOOLED_DATA": "  Object      Type      Attribute               Size  Text"},
                                {"SPOOLED_DATA": "  YIDS01PF    *FILE     PF                     49152  YIDS Master File"},
                                {"SPOOLED_DATA": "  YIDS02LF    *FILE     LF                     16384  YIDS Logical View"},
                                {"SPOOLED_DATA": "                                * * * * *  E N D  O F  L I S T I N G  * * * * *"},
                            ],
                        }
                    return {"ok": False, "error": f"Wrong job passed: {params}"}
                return {"ok": True, "columns": [], "rows": []}

            def modify(self, statements, use_tx=False, dry_run=False):
                cmd_txt = str((statements[0].get("params") or [""])[0])
                self.cmds.append(cmd_txt)
                if cmd_txt.upper().startswith("DSPOBJD"):
                    self.dspobjd_ran = True
                return {"ok": True, "affected": 1}

        sess = _QprtjobSession()
        res = integ.execute_cl_cmd_step(
            {"type": "cl_cmd", "profile": "HEND_118", "cmd": "WRKOBJ usrlibdm3/yids*"},
            {},
            session_override=sess,
        )
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["vars"]["CL_SPOOL_COUNT"], 1)
        self.assertGreater(res["vars"]["CL_LINES"], 0)
        self.assertTrue(res["is_table"], res)
        self.assertEqual(res["table_source"], "spool")
        self.assertEqual(len(res["rows"]), 2)
        self.assertEqual(res["rows"][0]["OBJECT"], "YIDS01PF")
        self.assertEqual(res["rows"][1]["OBJECT"], "YIDS02LF")
        self.assertEqual(res["rows"][1]["ATTRIBUTE"], "LF")
        # Confirm query uses USER_NAME => '*CURRENT' + STARTING_TIMESTAMP and zero OUTPUT_QUEUE_ENTRIES
        sp_sqls = [q for q, _ in sess.queries if "SPOOLED_FILE_INFO" in q.upper()]
        self.assertEqual(len(sp_sqls), 2)
        self.assertIn("USER_NAME => '*CURRENT'", sp_sqls[0])
        self.assertIn("STARTING_TIMESTAMP", sp_sqls[0])
        self.assertFalse(any("OUTPUT_QUEUE_ENTRIES" in q.upper() for q, _ in sess.queries))
        self.assertTrue(any("222222/HEND/QPRTJOB" in lg for lg in res["logs"]), res["logs"])

    def test_v22_27_spool_fallback_chain_qprtjob_cpysplf_and_non_silent_read_warn(self):
        # 1. If STARTING_TIMESTAMP fails on older TR, falls back cleanly to Query 1B (USER_NAME => '*CURRENT' FETCH FIRST 200)
        #    and if SYSTOOLS.SPOOLED_FILE_DATA fails, falls back to CPYSPLF with exact QPRTJOB qualified name!
        class _FallbackQprtjobSess:
            engine_label = "MockODBC"
            def __init__(self):
                self.cmds = []
                self.ran = False
            def query(self, sql, params=None, max_rows=5000):
                su = sql.upper()
                if "SPOOLED_FILE_INFO" in su:
                    if "STARTING_TIMESTAMP" in su:
                        return {"ok": False, "sqlstate": "42815", "error": "[SQL0171] STARTING_TIMESTAMP expression unsupported."}
                    rows = []
                    if self.ran:
                        rows.append({"SPOOLED_FILE_NAME": "QPRTSBSJ", "SPOOLED_FILE_NUMBER": 4, "QUALIFIED_JOB_NAME": "333444/HEND/QPRTJOB"})
                    return {"ok": True, "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"], "rows": rows}
                if "MAX(ORDINAL_POSITION)" in su:
                    return {"ok": True, "columns": ["LAST_ORD"], "rows": [{"LAST_ORD": 1}]}
                if "QSYS2.JOBLOG_INFO" in su:
                    return {"ok": True, "columns": [], "rows": []}
                if "SYSTOOLS.SPOOLED_FILE_DATA" in su:
                    return {"ok": False, "error": "[SQL0443] Not authorized to SYSTOOLS."}
                if "QTEMP.RPACMDTMP" in su:
                    return {"ok": True, "columns": ["RPACMDTMP"], "rows": [{"RPACMDTMP": "Subsystem QBATCH active jobs: 3"}]}
                return {"ok": True, "columns": [], "rows": []}
            def modify(self, statements, use_tx=False, dry_run=False):
                cmd_txt = str((statements[0].get("params") or [""])[0])
                self.cmds.append(cmd_txt)
                if cmd_txt.upper().startswith("WRKSBSJOB"):
                    self.ran = True
                return {"ok": True, "affected": 1}

        s_fb = _FallbackQprtjobSess()
        res_fb = integ.execute_cl_cmd_step(
            {"type": "cl_cmd", "profile": "HEND_118", "cmd": "WRKSBSJOB QBATCH"},
            {},
            session_override=s_fb,
        )
        self.assertTrue(res_fb["ok"], res_fb)
        self.assertEqual(res_fb["vars"]["CL_SPOOL_COUNT"], 1)
        self.assertIn("Subsystem QBATCH active jobs: 3", res_fb["body"])
        self.assertTrue(
            any("CPYSPLF FILE(QPRTSBSJ) TOFILE(QTEMP/RPACMDTMP) JOB(333444/HEND/QPRTJOB) SPLNBR(4)" in c for c in s_fb.cmds),
            s_fb.cmds,
        )

        # 2. If a new spool IS detected but both SPOOLED_FILE_DATA and CPYSPLF fail, emit a visible WARN trace (never silent!)
        class _FailReadSess(_FallbackQprtjobSess):
            def modify(self, statements, use_tx=False, dry_run=False):
                cmd_txt = str((statements[0].get("params") or [""])[0])
                self.cmds.append(cmd_txt)
                if cmd_txt.upper().startswith("WRKSBSJOB"):
                    self.ran = True
                    return {"ok": True, "affected": 1}
                if cmd_txt.upper().startswith("CPYSPLF"):
                    return {"ok": False, "error": "[CPF3303] File QPRTSBSJ not found."}
                return {"ok": True, "affected": 1}

        res_warn = integ.execute_cl_cmd_step(
            {"type": "cl_cmd", "profile": "HEND_118", "cmd": "WRKSBSJOB QBATCH"},
            {},
            session_override=_FailReadSess(),
        )
        self.assertTrue(res_warn["ok"])
        self.assertEqual(res_warn["vars"]["CL_SPOOL_COUNT"], 1)
        self.assertTrue(
            any("[WARN]" in lg and "CPF3303" in lg and "333444/HEND/QPRTJOB" in lg for lg in res_warn["logs"]),
            res_warn["logs"],
        )

    def test_v22_27_expanded_10_command_interactive_wrk_to_batch_map(self):
        cases = [
            ("WRKLIBPDM USRLIB*", "DSPOBJD OBJ(QSYS/USRLIB*) OBJTYPE(*LIB) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKLIBPDM *USRLIBL", "DSPLIBL OUTPUT(*PRINT)"),
            ("WRKJOBD *LIBL/QBATCH", "DSPJOBD JOBD(*LIBL/QBATCH) OUTPUT(*PRINT)"),
            ("WRKJOBD QGPL/QB*", "DSPOBJD OBJ(QGPL/QB*) OBJTYPE(*JOBD) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKJOBD", "DSPOBJD OBJ(*LIBL/*ALL) OBJTYPE(*JOBD) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKMSGQ QSYS/QSYSOPR", "DSPOBJD OBJ(QSYS/QSYSOPR) OBJTYPE(*MSGQ) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKDTAARA *LIBL/MYDTA", "DSPDTAARA DTAARA(*LIBL/MYDTA) OUTPUT(*PRINT)"),
            ("WRKDTAARA USRLIB/MY*", "DSPOBJD OBJ(USRLIB/MY*) OBJTYPE(*DTAARA) DETAIL(*BASIC) OUTPUT(*PRINT)"),
            ("WRKAUTL MYAUTL", "DSPAUTL AUTL(MYAUTL) OUTPUT(*PRINT)"),
            ("WRKAUTL MY*", "DSPOBJD OBJ(QSYS/MY*) OBJTYPE(*AUTL) DETAIL(*BASIC) OUTPUT(*PRINT)"),
        ]
        for raw, expected in cases:
            cmd_run, orig_cmd, auto_p, _ = integ.prepare_ibmi_cl_command(raw)
            self.assertEqual(cmd_run, expected, f"Mismatch for {raw!r}")
            self.assertEqual(orig_cmd, raw)
            self.assertFalse(auto_p)

        # Native batch-safe commands remain untouched
        for native in ("WRKACTJOB", "WRKSBSJOB QBATCH", "WRKUSRJOB HEND", "WRKSPLF", "WRKOBJLCK QGPL/F1 *FILE", "DSPLIB USRLIBDM3"):
            cmd_run, orig_cmd, auto_p, _ = integ.prepare_ibmi_cl_command(native)
            self.assertEqual(cmd_run, f"{native} OUTPUT(*PRINT)")
            self.assertTrue(auto_p)


class Test70V2228ExactScreenDumpTxtExportForAllIntegrations(unittest.TestCase):
    """v22.28 Final: Export Text (.txt) on integrations dumps exact AS/400 screen/spool output verbatim (like `dump:`,
    zero `|` or weird delimiters, preserving line-1 leading spaces) for cl_cmd, and clean fixed-width space-aligned
    plain text dump for sql_exec when export_delim is blank; UI hides Delimiter input for TXT/JSON on all export cards."""

    def test_v22_28_cl_cmd_txt_export_dumps_exact_as400_screen_verbatim(self):
        wrkobjlck_lines = [
            "  5770SS1 V7R5M0 220415               Work with Object Locks                21/12/26 15:57:31      Page    1",
            "  Object . . . . :   Y0COL        Library . . . . :   LIBGTWSM6   Type . . . . :   *FILE-PHY   ASP device . . :   *SYSBAS",
            "                                    Object Locks",
            "    Job        User       Number     Lock     Status   Scope      Thread",
            "    #LOGTGSM6  GTWOWNER   241384     *SHRRD    HELD    *JOB",
            "                                    Member Locks",
            "  File . . . . . :   Y0COL        Library . . . . :   LIBGTWSM6   Type . . . . :   PHY         ASP device . . :   *SYSBAS",
            "                                               Lock",
            "    Member     Job        User       Number   Type     Lock     Status         Scope      Thread",
            "    Y0COL      #LOGTGSM6  GTWOWNER   241384   MBR      *SHRRD    HELD          *JOB",
            "                                              DATA     *SHRUPD   HELD          *JOB",
            "                   * * * * *   E N D   O F   L I S T I N G   * * * * *",
        ]

        class _WrkobjlckSess:
            engine_label = "pyodbc (iSeries Access ODBC Driver)"
            def __init__(self):
                self.ran = False
            def query(self, sql, params=None, max_rows=5000):
                su = sql.upper()
                if "SPOOLED_FILE_INFO" in su:
                    rows = []
                    if self.ran:
                        rows.append({"SPOOLED_FILE_NAME": "QPDSPOLK", "SPOOLED_FILE_NUMBER": 1, "QUALIFIED_JOB_NAME": "241384/HEND/QPRTJOB"})
                    return {"ok": True, "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"], "rows": rows}
                if "MAX(ORDINAL_POSITION)" in su:
                    return {"ok": True, "columns": ["LAST_ORD"], "rows": [{"LAST_ORD": 1}]}
                if "QSYS2.JOBLOG_INFO" in su:
                    return {"ok": True, "columns": [], "rows": []}
                if "SYSTOOLS.SPOOLED_FILE_DATA" in su:
                    return {"ok": True, "columns": ["SPOOLED_DATA"], "rows": [{"SPOOLED_DATA": ln} for ln in wrkobjlck_lines]}
                return {"ok": True, "columns": [], "rows": []}
            def modify(self, statements, use_tx=False, dry_run=False):
                self.ran = True
                return {"ok": True, "affected": 1}

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2228_cltxt_") as td:
            out_txt = os.path.join(td, "wrkobjlck_dump.txt")
            # Even if legacy export_delim="|" was present on step, cl_cmd TXT MUST dump exact AS/400 screen verbatim!
            res = integ.execute_cl_cmd_step(
                {
                    "type": "cl_cmd",
                    "profile": "HEND_118",
                    "cmd": "WRKOBJLCK OBJ(LIBGTWSM6/Y0COL) OBJTYPE(*FILE)",
                    "export_fmt": "txt",
                    "export_path": out_txt,
                    "export_delim": "|",
                },
                {},
                session_override=_WrkobjlckSess(),
            )
            self.assertTrue(res["ok"], res)
            self.assertTrue(os.path.isfile(out_txt))
            with open(out_txt, "r", encoding="utf-8") as fp:
                dumped = fp.read()
            expected_exact = "\n".join(wrkobjlck_lines) + "\n"
            self.assertEqual(dumped, expected_exact, "cl_cmd TXT export MUST match exact AS/400 spool/screen output character-for-character!")
            self.assertNotIn("|", dumped)
            self.assertTrue(dumped.startswith("  5770SS1 V7R5M0"), "Line-1 leading indentation must be preserved!")

    def test_v22_28_sql_exec_txt_export_default_fixed_width_aligned_no_pipe(self):
        import sqlite3
        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2228_sqltxt_") as td:
            db_path = os.path.join(td, "q.db")
            c = sqlite3.connect(db_path)
            c.execute("CREATE TABLE T (NO_REK TEXT, NAMA TEXT, STATUS TEXT)")
            c.execute("INSERT INTO T VALUES ('00012345', 'BUDI SANTOSO', 'ACTIVE')")
            c.execute("INSERT INTO T VALUES ('00067890', 'SITI AMINAH', 'CLOSED')")
            c.commit()
            c.close()

            out_plain = os.path.join(td, "sql_plain.txt")
            res = integ.execute_sql_step(
                {
                    "type": "sql_exec",
                    "mode": "query",
                    "driver": "sqlite",
                    "db_path": db_path,
                    "sql": "SELECT NO_REK, NAMA, STATUS FROM T ORDER BY NO_REK",
                    "export_fmt": "txt",
                    "export_path": out_plain,
                    "export_delim": "",
                },
                {},
            )
            self.assertTrue(res["ok"], res)
            with open(out_plain, "r", encoding="utf-8") as fp:
                txt = fp.read()
            self.assertNotIn("|", txt, "Default SQL TXT export must NOT contain pipe delimiters!")
            self.assertNotIn(",", txt, "Default SQL TXT export must NOT contain comma delimiters!")
            lines = txt.splitlines()
            self.assertEqual(len(lines), 4)
            self.assertIn("NO_REK", lines[0])
            self.assertIn("NAMA", lines[0])
            self.assertTrue(set(lines[1].replace(" ", "")) == {"-"}, f"Expected clean dashed divider: {lines[1]!r}")
            self.assertIn("00012345  BUDI SANTOSO  ACTIVE", lines[2])
            self.assertIn("00067890  SITI AMINAH   CLOSED", lines[3])

    def test_v22_28_ui_hides_delimiter_for_txt_json_on_all_export_cards(self):
        html = ui_mod.HTML_APP
        # 1. Both sql_exec and cl_cmd default export_delim to empty string ""
        self.assertIn('export_sheet: "SQL_Result", export_delim: ""', html)
        self.assertIn('export_sheet: "CL_Output", export_delim: ""', html)
        # 2. Both export boxes show Delimiter ONLY when expFmt === "csv" (NEVER for txt or json!)
        self.assertGreaterEqual(html.count('expFmt === "csv" ? mk("Delimiter", "export_delim", ",") : ""'), 2)
        self.assertNotIn('expFmt === "txt" ? "|" : ","', html)
        # 3. Switching export_fmt to txt/json clears export_delim automatically
        self.assertIn('inp.dataset.k === "export_fmt" && (inp.value === "txt" || inp.value === "json")', html)
        # 4. Syntax check JS with node --check
        m_sc = re.search(r"<script>(.*)</script>", html, flags=re.S | re.I)
        self.assertIsNotNone(m_sc)
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(m_sc.group(1))
            js_path = tf.name
        try:
            chk = subprocess.run(["node", "--check", js_path], capture_output=True, text=True, timeout=15)
            self.assertEqual(chk.returncode, 0, f"JS syntax error: {chk.stderr}")
        finally:
            try:
                os.remove(js_path)
            except Exception:
                pass


class Test71V2229FindDataTempSqlitePlayLockAndNumericInputs(unittest.TestCase):
    """v22.29: Shared In-Memory Temporary SQLite Store, Auto-Sequenced Config Sources,
    Zero-Loop Find Data + Built-In Extract Data Rules, Blocking Play Console Overlay & Zero-Spinner Numeric Inputs."""

    def test_v22_29_temp_data_store_speed_loop_overwrite_backup_and_close(self):
        import sqlite3
        import time

        store = integ.TempDataStore()
        try:
            # 1. Load 5,000 lines and benchmark search (< 100 ms)
            lines = [f"ROW {i:05d}  #JOB{i:04d}   USER{i % 50:02d}   {100000 + i}   *SHRRD   HELD" for i in range(1, 5001)]
            lines[3741] = "Y0COL      #LOGTGSM6  GTWOWNER  241384   MBR      *SHRRD   HELD"
            meta = store.put_dataset("CL_1", raw_text="\n".join(lines), source_type="cl_cmd")
            self.assertEqual(meta["dataset_name"], "CL_1")
            self.assertEqual(meta["line_count"], 5000)

            t0 = time.perf_counter()
            res = store.find_in_dataset("CL_1", "GTWOWNER", match_mode="contains", occurrence="first")
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            self.assertTrue(res["found_dataset"], res)
            self.assertEqual(len(res["matches"]), 1)
            self.assertEqual(res["matches"][0]["row_num"], 3742)
            self.assertIn("241384", res["matches"][0]["line"])
            self.assertLess(elapsed_ms, 100.0, f"SQLite find on 5000 rows should be instant, took {elapsed_ms:.2f}ms")

            # 2. Loop overwrite 50x: constant row count, zero accumulation / memory leak
            for i in range(50):
                store.put_dataset("CL_1", raw_text=f"ITER {i} LINE 1\nITER {i} LINE 2", source_type="cl_cmd")
            ds_list = store.list_datasets()
            self.assertEqual(len(ds_list), 1)
            self.assertEqual(ds_list[0]["line_count"], 2)
            r_iter = store.find_in_dataset("CL_1", "ITER 49", match_mode="contains", occurrence="all")
            self.assertTrue(r_iter["found_dataset"])
            self.assertEqual(len(r_iter["matches"]), 2)

            # 3. Optional atomic backup to .db file
            with tempfile.TemporaryDirectory(prefix="rpa_ut_v2229_db_") as td:
                dest_db = os.path.join(td, "test_run_2229.db")
                db_file = store.backup_to_file(dest_db)
                self.assertTrue(os.path.isfile(db_file))
                self.assertTrue(db_file.endswith(".db"))
                chk = sqlite3.connect(db_file)
                try:
                    cnt_meta = chk.execute("SELECT COUNT(*) FROM _datasets").fetchone()[0]
                    cnt_rows = chk.execute("SELECT COUNT(*) FROM _lines WHERE dataset_name = ?", ("CL_1",)).fetchone()[0]
                finally:
                    chk.close()
                self.assertEqual(cnt_meta, 1)
                self.assertEqual(cnt_rows, 2)
        finally:
            store.close()
        self.assertTrue(store.is_closed())

    def test_v22_29_config_source_auto_sequencing_custom_name_and_preflight_validation(self):
        cfg = {
            "headers": dict(core.DEFAULT_HEADERS),
            "setup": [
                {"type": "cl_cmd", "cmd": "WRKOBJLCK OBJ(A)"},
                {"type": "cl_cmd", "cmd": "WRKACTJOB", "temp_name": "DATA_LOCK"},
                {"type": "cl_cmd", "cmd": "DSPOBJD OBJ(B)", "disabled": True},
                {"type": "sql_exec", "mode": "tx", "tx_action": "begin"},
                {"type": "sql_exec", "mode": "query", "sql": "SELECT 1"},
            ],
            "loop": [
                {"type": "cl_cmd", "cmd": "DSPLIBL"},
                {"type": "http_req", "url": "/status"},
                {"type": "find_data", "source": "DATA_LOCK", "search": "HELD"},
            ],
            "end": [],
            "on_error": [],
            "subs": {},
        }
        sources = core.collect_config_temp_sources(cfg)
        names = [s["name"] for s in sources]
        # Disabled cl_cmd still reserves CL_3 so toggling ON/OFF never shifts CL_4!
        # sql_exec mode="tx" is skipped (only produces data on query/modify).
        self.assertEqual(names, ["CL_1", "DATA_LOCK", "CL_3", "SQL_1", "CL_4", "HTTP_1"])
        self.assertTrue(sources[1]["is_custom"])
        self.assertEqual(sources[1]["auto_name"], "CL_2")
        self.assertTrue(sources[2]["disabled"])

        step_map = core.assign_step_temp_names(cfg)
        self.assertEqual(step_map[id(cfg["setup"][0])], "CL_1")
        self.assertEqual(step_map[id(cfg["setup"][1])], "DATA_LOCK")
        self.assertEqual(step_map[id(cfg["setup"][4])], "SQL_1")
        self.assertEqual(step_map[id(cfg["loop"][0])], "CL_4")

        # Pre-flight validation: valid source passes, invalid/unknown source fails!
        errs_ok = []
        studio._validate_steps_safety(cfg["loop"], "LOOP", set(), errs_ok, valid_temp_sources=set(names))
        self.assertEqual(errs_ok, [], f"Valid find_data source should pass safety check, got: {errs_ok}")

        bad_loop = [{"type": "find_data", "source": "GHOST_99", "search": "HELD"}]
        errs_bad = []
        studio._validate_steps_safety(bad_loop, "LOOP", set(), errs_bad, valid_temp_sources=set(names))
        self.assertTrue(any("GHOST_99" in e for e in errs_bad), f"Expected unknown source error, got: {errs_bad}")

        # Full preflight gate check (via serialized DSL text)
        bad_cfg = dict(cfg, loop=bad_loop)
        bad_dsl = core.serialize_config(bad_cfg)
        pf_bad = studio.run_full_preflight_gate(bad_dsl, check_session=False)
        self.assertFalse(pf_bad["ok"], "Preflight must fail for unknown find_data source")
        all_msgs = [str(c.get("detail", "")) + " " + str(c.get("title", "")) for c in pf_bad.get("checks", [])] + list(pf_bad.get("errors", []))
        self.assertTrue(any("GHOST_99" in m for m in all_msgs), pf_bad)

    def test_v22_29_find_data_multi_row_outputs_and_extract_rules_single_and_all(self):
        store = integ.TempDataStore()
        try:
            spool_lines = [
                "  5770SS1 V7R5M0 220415      Work with Object Locks",
                "  Member     Job         User      Number   Type   Lock     Status",
                "  Y0COL      #LOGTGSM6   GTWOWNER  241384   MBR    *SHRRD   HELD",
                "  Y0COL      #BATCH01    OPSUSER   241990   DATA   *SHRUPD  HELD",
                "  Y0COL      #REPORT02   RPTUSER   242111   MBR    *SHRRD   HELD",
                "             * * * * *   END OF LISTING   * * * * *",
            ]
            store.put_dataset("CL_1", raw_text="\n".join(spool_lines), source_type="cl_cmd")

            # 1. Multi-row search (occurrence=all) + extract_target=single
            step_single = {
                "type": "find_data",
                "source": "CL_1",
                "search": "HELD",
                "match_mode": "contains",
                "occurrence": "all",
                "extract_target": "single",
                "extract": "V_JOB=pos:1,14,10 ; V_NUM=pos:1,36,6",
            }
            res1 = integ.execute_find_data_step(step_single, {}, store)
            self.assertTrue(res1["ok"], res1)
            v1 = res1["vars"]
            self.assertTrue(v1["FIND_OK"])
            self.assertEqual(str(v1["FIND_COUNT"]), "3")
            self.assertEqual(str(v1["FIND_ROW_NUM"]), "3")
            self.assertEqual(str(v1["FIND_ROW_1"]), "3")
            self.assertEqual(str(v1["FIND_ROW_2"]), "4")
            self.assertEqual(str(v1["FIND_ROW_3"]), "5")
            self.assertIn("#LOGTGSM6", v1["FIND_LINE_1"])
            self.assertIn("#BATCH01", v1["FIND_LINE_2"])
            self.assertIn("#REPORT02", v1["FIND_LINE_3"])
            self.assertIn("Member     Job", v1["FIND_PREV_LINE"])
            self.assertIn("#BATCH01", v1["FIND_NEXT_LINE"])
            self.assertEqual(v1["V_JOB"], "#LOGTGSM6")
            self.assertEqual(v1["V_NUM"], "241384")

            # 2. Same search with extract_target=all -> slices EVERY matched row into [V_JOB_1..3] & [V_JOB_COUNT]!
            step_all = dict(step_single, extract_target="all")
            res2 = integ.execute_find_data_step(step_all, {}, store)
            self.assertTrue(res2["ok"], res2)
            v2 = res2["vars"]
            self.assertEqual(v2["V_JOB"], "#LOGTGSM6\n#BATCH01\n#REPORT02")
            self.assertEqual(str(v2["V_JOB_COUNT"]), "3")
            self.assertEqual(v2["V_JOB_1"], "#LOGTGSM6")
            self.assertEqual(v2["V_JOB_2"], "#BATCH01")
            self.assertEqual(v2["V_JOB_3"], "#REPORT02")
            self.assertEqual(v2["V_NUM_1"], "241384")
            self.assertEqual(v2["V_NUM_2"], "241990")
            self.assertEqual(v2["V_NUM_3"], "242111")

            # 3. Structured SQL dataset column search -> [FIND_COL_*] & [FIND_R1..2_*]
            store.put_dataset(
                "SQL_1",
                raw_text="000111 | BUDI SANTOSO | ACTIVE\n000222 | SITI AMINAH | ACTIVE\n000333 | ANDI WIJAYA | CLOSED",
                columns=["NO_REK", "NAMA", "STATUS"],
                rows=[
                    ["000111", "BUDI SANTOSO", "ACTIVE"],
                    ["000222", "SITI AMINAH", "ACTIVE"],
                    ["000333", "ANDI WIJAYA", "CLOSED"],
                ],
                source_type="sql_exec",
            )
            res_col = integ.execute_find_data_step(
                {
                    "type": "find_data",
                    "source": "SQL_1",
                    "search": "ACTIVE",
                    "match_mode": "col_eq",
                    "col_name": "STATUS",
                    "occurrence": "all",
                },
                {},
                store,
            )
            self.assertTrue(res_col["ok"], res_col)
            vc = res_col["vars"]
            self.assertEqual(str(vc["FIND_COUNT"]), "2")
            self.assertEqual(vc["FIND_COL_NAMA"], "BUDI SANTOSO")
            self.assertEqual(vc["FIND_R1_NO_REK"], "000111")
            self.assertEqual(vc["FIND_R2_NAMA"], "SITI AMINAH")
        finally:
            store.close()

    def test_v22_29_dsl_roundtrip_engine_end_to_end_and_save_temp_db(self):
        import sqlite3

        with tempfile.TemporaryDirectory(prefix="rpa_ut_v2229_e2e_") as td:
            src_db = os.path.join(td, "sample.db")
            c = sqlite3.connect(src_db)
            c.execute("CREATE TABLE LOCKS (JOB TEXT, USR TEXT, STATUS TEXT)")
            c.execute("INSERT INTO LOCKS VALUES ('#LOGTGSM6', 'GTWOWNER', 'HELD')")
            c.execute("INSERT INTO LOCKS VALUES ('#NIGHT01', 'SYSOPR', 'WAIT')")
            c.execute("INSERT INTO LOCKS VALUES ('#LOGTGSM7', 'GTWOWNER', 'HELD')")
            c.commit()
            c.close()

            temp_db_out = os.path.join(td, "temp_out")
            dsl = "\n".join([
                "mode: none",
                "save_temp_db: yes",
                f"temp_db_dir: {temp_db_out}",
                "[SETUP]",
                f'sql_exec: mode=query | driver=sqlite | db_path="{src_db}" | temp_name=LOCK_TBL | sql="SELECT JOB, USR, STATUS FROM LOCKS"',
                'find_data: source=LOCK_TBL | search="HELD" | match_mode=col_eq | col_name=STATUS | occurrence=all | extract_target=all | extract="V_USR=regex:GTW\\w+"',
                "[LOOP]",
                "[END]",
            ])
            cfg = core.parse_config(dsl)
            self.assertEqual(cfg["headers"].get("save_temp_db"), "yes")
            self.assertEqual(cfg["setup"][0].get("temp_name"), "LOCK_TBL")
            self.assertEqual(cfg["setup"][1]["type"], "find_data")
            self.assertEqual(cfg["setup"][1]["source"], "LOCK_TBL")
            self.assertEqual(cfg["setup"][1]["search"], "HELD")
            self.assertEqual(cfg["setup"][1]["extract_target"], "all")

            # Non-5250 workflow check
            self.assertFalse(engine.workflow_requires_5250(cfg), "sql_exec + find_data must NOT require 5250!")

            # Serialize -> re-parse round-trip
            dsl2 = core.serialize_config(cfg)
            self.assertIn("save_temp_db: yes", dsl2)
            self.assertIn('temp_name="LOCK_TBL"', dsl2)
            self.assertIn("find_data:", dsl2)
            cfg2 = core.parse_config(dsl2)
            self.assertEqual(cfg2["setup"][1]["source"], "LOCK_TBL")
            self.assertEqual(cfg2["setup"][1]["search"], "HELD")
            self.assertEqual(cfg2["setup"][1]["col_name"], "STATUS")
            self.assertEqual(cfg2["setup"][1]["extract_target"], "all")

            # End-to-end Engine run (without 5250!)
            log_dir = os.path.join(td, "logs")
            os.makedirs(log_dir, exist_ok=True)
            cfg2["headers"]["log_dir"] = log_dir
            cfg2["headers"]["audit_pack"] = "no"
            eng_inst = engine.RPAEngine(cfg2)
            eng_inst.run()
            self.assertTrue(eng_inst.temp_store.is_closed(), "TempDataStore MUST be closed in RPAEngine.run() finally!")
            self.assertEqual(eng_inst.vars.get("SQL_TEMP"), "LOCK_TBL")
            self.assertTrue(eng_inst.vars.get("FIND_OK"))
            self.assertEqual(str(eng_inst.vars.get("FIND_COUNT")), "2")
            self.assertEqual(eng_inst.vars.get("FIND_R1_JOB"), "#LOGTGSM6")
            self.assertEqual(eng_inst.vars.get("FIND_R2_JOB"), "#LOGTGSM7")
            self.assertEqual(str(eng_inst.vars.get("V_USR_COUNT")), "2")
            self.assertEqual(eng_inst.vars.get("V_USR_1"), "GTWOWNER")
            saved_db = eng_inst.vars.get("TEMP_DB_FILE", "")
            self.assertTrue(saved_db and os.path.isfile(saved_db), f"Expected saved .db file, got: {saved_db!r}")

    def test_v22_29_ui_strict_dropdown_play_busy_overlay_zero_number_inputs_and_gates(self):
        html = ui_mod.HTML_APP

        # 1. Zero <input type="number"> and zero JS .type = "number" anywhere in studio_ui.py
        m_num_html = re.findall(r'<input[^>]*type=["\']number["\']', html, re.I)
        m_num_js = re.findall(r'\.type\s*=\s*["\']number["\']', html)
        self.assertEqual(m_num_html, [], f"Found disallowed <input type='number'> in studio_ui.py: {m_num_html}")
        self.assertEqual(m_num_js, [], f"Found disallowed .type='number' in studio_ui.py: {m_num_js}")
        self.assertIn("function initNumericTextValidation()", html)
        self.assertIn('data-num-type="int"', html)
        self.assertIn('data-num-type="float"', html)

        # 2. Blocking Play Console Overlay & AbortController
        self.assertIn('id="play-busy-overlay"', html)
        self.assertIn("function showPlayBusyOverlay(", html)
        self.assertIn("function hidePlayBusyOverlay()", html)
        self.assertIn("AbortController", html)
        self.assertIn('id="btn-play-busy-cancel"', html)
        self.assertIn('id="play-busy-console"', html)

        # 3. Strict config-only Find Data dropdown + live custom Temp Name sync (ZERO SQLite query UI)
        self.assertIn('type: "find_data", cat: "integ"', html)
        self.assertIn('data-find-src="1"', html)
        self.assertIn("function collectConfigTempSourcesJS(", html)
        self.assertIn("function syncFindDataSourceDropdownsInDOM(", html)
        self.assertIn('data-temp-name-inp="1"', html)
        self.assertIn('id="run-save-temp-db"', html)
        self.assertNotIn("SQLite Query", html)

        # 4. Zero version string in visible UI + Copyright + JS syntax check
        vis = re.sub(r"<style\b[^>]*>.*?</style>", "", html, flags=re.S | re.I)
        vis = re.sub(r"<script\b[^>]*>.*?</script>", "", vis, flags=re.S | re.I)
        vis = re.sub(r"<!--.*?-->", "", vis, flags=re.S)
        self.assertIsNone(re.search(r"\bv22\.\d+", vis, re.I))
        self.assertIn("Hendrawan CBS 2026", vis)


class Test72V2230ExcelOnlyAs400PageBreakCleaner(unittest.TestCase):
    """v22.30: Excel-only AS/400 Page-Break Cleaner (adaptive Page-1 kop learning + IBM i page-break block rules,
    zero false positives on normal SQL/CL data, strictly scoped to Excel .xlsx export with opt-out toggle)."""

    _DSPOBJD_MULTI_PAGE_SPOOL = (
        "                                Display Object Description - Basic                             Page     1\n"
        "  5770SS1 V7R5M0  220415                                                  S7867040  21/12/26  19:25:52 WIB\n"
        "   Library . . . . . . . :   LIBGTWDM3                          Library ASP device  . . :   *SYSBAS\n"
        "                                                                Library ASP group . . . :   *SYSBAS\n"
        "  Object        Type       Attribute            Size     Text\n"
        "  YWSPMC0R      *PGM       RPGLE              708608     WSV - PMC\n"
        "  YWSRLA0R      *PGM       RPGLE             1245184     WSV - RLA\n"
        "                                Display Object Description - Basic                             Page     2\n"
        "  5770SS1 V7R5M0  220415                                                  S7867040  21/12/26  19:25:52 WIB\n"
        "   Library . . . . . . . :   LIBGTWDM3                          Library ASP device  . . :   *SYSBAS\n"
        "                                                                Library ASP group . . . :   *SYSBAS\n"
        "  Object        Type       Attribute            Size     Text\n"
        "  YWSV001C      *PGM       CLLE               102400     WS Input Driver Activation Group Reclaimer\n"
        "  YWSV001R      *PGM       RPGLE              503808     WS Input Driver\n"
        "  YWSV002R      *PGM       RPGLE              503808     WS Input Driver\n"
        "                        * * * * *   E N D   O F   L I S T I N G   * * * * *\n"
    )

    def test_v22_30_dspobjd_screenshot_case_cleaned_only_for_excel_not_raw_or_txt(self):
        import openpyxl

        # 1. Default parse_ibmi_cl_output_table (clean_page_breaks=False) keeps existing raw behavior intact
        raw_tbl = integ.parse_ibmi_cl_output_table(self._DSPOBJD_MULTI_PAGE_SPOOL, clean_page_breaks=False)
        self.assertTrue(raw_tbl["is_table"])
        self.assertEqual(raw_tbl["row_count"], 6)  # 5 data rows + 1 leaked Page 2 banner row

        # 2. Excel-only parse (clean_page_breaks=True) removes Page 2 banner cleanly -> 5 pure data rows
        clean_tbl = integ.parse_ibmi_cl_output_table(self._DSPOBJD_MULTI_PAGE_SPOOL, clean_page_breaks=True)
        self.assertTrue(clean_tbl["is_table"])
        self.assertEqual(clean_tbl["row_count"], 5)
        objs = [r["OBJECT"] for r in clean_tbl["rows"]]
        self.assertEqual(objs, ["YWSPMC0R", "YWSRLA0R", "YWSV001C", "YWSV001R", "YWSV002R"])
        for r in clean_tbl["rows"]:
            joined = " ".join(r.values())
            self.assertNotIn("Display Obj", joined)
            self.assertNotIn("Page", joined)
            self.assertNotIn("5770SS1", joined)
            self.assertNotIn("END OF LISTING", joined.upper())

        # 3. End-to-end execute_cl_command_step: Excel (.xlsx) is clean, while raw CL_OUT, TXT, CSV stay untouched,
        #    and export_clean_pages=no preserves the raw uncleaned rows in Excel.
        class _FakeClSess:
            engine_label = "MockODBC"
            def execute_non_query(self, sql, params=None):
                return 0
            def execute_query(self, sql, params=None, max_rows=500):
                return [], [], False

        spool_lines = self._DSPOBJD_MULTI_PAGE_SPOOL.splitlines()
        fake_spools = [{"name": "QPRTOBJD", "num": "1", "job": "123456/IT210301/QZDASOINIT"}]
        fake_sess = _FakeClSess()

        with tempfile.TemporaryDirectory() as td:
            xlsx_clean = os.path.join(td, "clean.xlsx")
            xlsx_raw = os.path.join(td, "raw.xlsx")
            txt_dump = os.path.join(td, "dump.txt")

            with mock.patch.object(integ, "_list_current_job_spools", side_effect=[
                     (True, []), (True, fake_spools),
                     (True, []), (True, fake_spools),
                     (True, []), (True, fake_spools),
                 ]), \
                 mock.patch.object(integ, "_read_single_spool_lines", return_value=spool_lines), \
                 mock.patch.object(integ, "_run_qcmdexc_on_session", return_value={"ok": True}), \
                 mock.patch.object(integ, "_get_joblog_last_ordinal", return_value=(True, 0)), \
                 mock.patch.object(integ, "_query_joblog_since", return_value=(True, [])):

                # A) Default Excel export (export_clean_pages="yes")
                res_xlsx = integ.execute_cl_cmd_step(
                    {"profile": "DB2_TEST", "cmd": "DSPOBJD OBJ(LIBGTWDM3/Y*) OBJTYPE(*ALL)", "export_fmt": "xlsx", "export_path": xlsx_clean},
                    {},
                    session_override=fake_sess,
                )
                self.assertTrue(res_xlsx["ok"])
                self.assertGreaterEqual(res_xlsx.get("export_cleaned_rows", 0), 1)
                # Raw CL_OUT MUST still contain original Page 2 banner intact!
                self.assertIn("Display Object Description - Basic", res_xlsx["vars"]["CL_OUT"])
                self.assertIn("Page     2", res_xlsx["vars"]["CL_OUT"])
                wb = openpyxl.load_workbook(xlsx_clean)
                ws = wb.active
                excel_rows = list(ws.iter_rows(values_only=True))
                wb.close()
                self.assertEqual(len(excel_rows), 6)  # 1 header + 5 clean data rows
                self.assertEqual([r[0] for r in excel_rows[1:]], ["YWSPMC0R", "YWSRLA0R", "YWSV001C", "YWSV001R", "YWSV002R"])

                # B) Opt-out Excel export (export_clean_pages="no") -> keeps raw row
                res_raw = integ.execute_cl_cmd_step(
                    {"profile": "DB2_TEST", "cmd": "DSPOBJD OBJ(LIBGTWDM3/Y*) OBJTYPE(*ALL)", "export_fmt": "xlsx", "export_path": xlsx_raw, "export_clean_pages": "no"},
                    {},
                    session_override=fake_sess,
                )
                self.assertTrue(res_raw["ok"])
                self.assertEqual(res_raw.get("export_cleaned_rows", 0), 0)
                wb2 = openpyxl.load_workbook(xlsx_raw)
                ws2 = wb2.active
                excel_raw_rows = list(ws2.iter_rows(values_only=True))
                wb2.close()
                self.assertEqual(len(excel_raw_rows), 7)  # 1 header + 6 raw rows including Page 2 banner

                # C) TXT export -> 100% verbatim untouched dump
                res_txt = integ.execute_cl_cmd_step(
                    {"profile": "DB2_TEST", "cmd": "DSPOBJD OBJ(LIBGTWDM3/Y*) OBJTYPE(*ALL)", "export_fmt": "txt", "export_path": txt_dump},
                    {},
                    session_override=fake_sess,
                )
                self.assertTrue(res_txt["ok"])
                with open(txt_dump, "r", encoding="utf-8") as fp:
                    txt_content = fp.read()
                self.assertIn("Display Object Description - Basic", txt_content)
                self.assertIn("Page     2", txt_content)
                self.assertIn("5770SS1 V7R5M0", txt_content)

    def test_v22_30_adaptive_custom_rpg_report_formfeed_and_superheader_cleaning(self):
        # 1. Custom Indonesian RPG/COBOL multi-page report with formfeed (\f), company kop, =====/----- separators & AKHIR LAPORAN
        custom_rpg = (
            "PT BANK CONTOH INDONESIA (PERSERO) TBK                            HALAMAN : 1\n"
            "LAPORAN DAFTAR REKENING HARIAN - CABANG 012                       TGL : 21/12/2026\n"
            "==================================================================================\n"
            "NO_REK        NAMA_NASABAH              SALDO                  STATUS\n"
            "----------------------------------------------------------------------------------\n"
            "0001234567    BUDI SANTOSO              15,000,000.00          AKTIF\n"
            "0001234568    SITI AMINAH               22,500,000.00          AKTIF\n"
            "\f"
            "PT BANK CONTOH INDONESIA (PERSERO) TBK                            HALAMAN : 2\n"
            "LAPORAN DAFTAR REKENING HARIAN - CABANG 012                       TGL : 21/12/2026\n"
            "==================================================================================\n"
            "NO_REK        NAMA_NASABAH              SALDO                  STATUS\n"
            "----------------------------------------------------------------------------------\n"
            "0001234569    ANDI WIJAYA               10,100,000.00          BLOKIR\n"
            "0001234570    DEWI LESTARI               8,750,000.00          AKTIF\n"
            "                    * * *   A K H I R   L A P O R A N   * * *\n"
        )
        res = integ.parse_ibmi_cl_output_table(custom_rpg, clean_page_breaks=True)
        self.assertTrue(res["is_table"])
        self.assertEqual(res["row_count"], 4)
        self.assertEqual([r["NO_REK"] for r in res["rows"]], ["0001234567", "0001234568", "0001234569", "0001234570"])

        # 2. WRKACTJOB-style report with dashed super-header (------CPU------) repeated on Page 2
        wrkact = (
            " 5770SS1 V7R5M0 220415          Work with Active Jobs           21/12/26 15:57:31   Page    1\n"
            "                                                             ------CPU------\n"
            " Subsystem/Job  User        Type  Function        Status     Time      Pct\n"
            " QBATCH         QSYS        SBS   PGM-QCMD        DEQW        0.1      0.0\n"
            " 5770SS1 V7R5M0 220415          Work with Active Jobs           21/12/26 15:57:31   Page    2\n"
            "                                                             ------CPU------\n"
            " Subsystem/Job  User        Type  Function        Status     Time      Pct\n"
            " MYJOB01        IT210301    BCH   PGM-MYPGM       RUN         1.4      0.2\n"
        )
        res2 = integ.parse_ibmi_cl_output_table(wrkact, clean_page_breaks=True)
        self.assertTrue(res2["is_table"])
        self.assertEqual(res2["row_count"], 2)
        self.assertEqual([r["SUBSYSTEM_JOB"] for r in res2["rows"]], ["QBATCH", "MYJOB01"])

    def test_v22_30_zero_false_positives_on_normal_sql_tables_and_page_text_values(self):
        # 1. Normal multi-column DB2 SQL rows where description text legitimately contains "Page 2" / "Page 10"
        sql_cols = ["CUST_ID", "NAMA", "CATATAN", "SALDO"]
        sql_rows = [
            {"CUST_ID": "000101", "NAMA": "BUDI SANTOSO", "CATATAN": "Web Page 2", "SALDO": "1500000"},
            {"CUST_ID": "000102", "NAMA": "SITI AMINAH", "CATATAN": "Landing Page 10", "SALDO": "2500000"},
            {"CUST_ID": "000103", "NAMA": "ANDI WIJAYA", "CATATAN": "Hal 3 Nota", "SALDO": "900000"},
        ]
        cleaned, removed = integ.clean_as400_excel_rows(sql_cols, sql_rows)
        self.assertEqual(removed, 0)
        self.assertEqual(len(cleaned), 3)

        # 2. Normal 1-column SQL query without AS/400 spool anchors -> 0 rows removed
        one_col_rows = [{"NAMA": "BUDI"}, {"NAMA": "SITI"}, {"NAMA": "ANDI"}]
        c1, r1 = integ.clean_as400_excel_rows(["NAMA"], one_col_rows)
        self.assertEqual(r1, 0)
        self.assertEqual(len(c1), 3)

        # 3. CL spool table where a REAL data row legitimately ends with "Web Page 2"
        cl_with_page_data = (
            "                                Display Object Description - Basic                             Page     1\n"
            "  5770SS1 V7R5M0  220415                                                  S7867040  21/12/26  19:25:52 WIB\n"
            "  Object        Type       Attribute            Size     Text\n"
            "  YWSP01R       *PGM       RPGLE              503808     Web Page 2\n"
            "  YWSP02R       *PGM       RPGLE              604000     Mobile Page 3\n"
        )
        tbl = integ.parse_ibmi_cl_output_table(cl_with_page_data, clean_page_breaks=True)
        self.assertTrue(tbl["is_table"])
        self.assertEqual(tbl["row_count"], 2)
        self.assertEqual(tbl["rows"][0]["TEXT"], "Web Page 2")
        self.assertEqual(tbl["rows"][1]["TEXT"], "Mobile Page 3")

    def test_v22_30_row_level_sliced_banner_and_sql_spooled_file_data_excel_export(self):
        import openpyxl

        # 1. Pre-sliced multi-column rows containing the exact leaked Row 53 from screenshot
        cols = ["OBJECT", "TYPE", "ATTRIBUTE", "SIZE", "TEXT"]
        rows = [
            {"OBJECT": "YWSRLA0R", "TYPE": "*PGM", "ATTRIBUTE": "RPGLE", "SIZE": "1245184", "TEXT": "WSV - RLA"},
            {"OBJECT": "", "TYPE": "", "ATTRIBUTE": "Display Obj", "SIZE": "ect Descript", "TEXT": "ion - Basic Page 2"},
            {"OBJECT": "YWSV001C", "TYPE": "*PGM", "ATTRIBUTE": "CLLE", "SIZE": "102400", "TEXT": "WS Input Driver"},
        ]
        with tempfile.TemporaryDirectory() as td:
            p_xlsx = os.path.join(td, "sliced_clean.xlsx")
            p_csv = os.path.join(td, "sliced_raw.csv")
            stats = {"removed_rows": 0}
            integ.export_sql_result(cols, rows, "xlsx", p_xlsx, clean_pages=True, clean_stats=stats)
            self.assertEqual(stats["removed_rows"], 1)
            wb = openpyxl.load_workbook(p_xlsx)
            ws = wb.active
            ex_rows = list(ws.iter_rows(values_only=True))
            wb.close()
            self.assertEqual(len(ex_rows), 3)  # header + 2 clean rows
            self.assertEqual([r[0] for r in ex_rows[1:]], ["YWSRLA0R", "YWSV001C"])

            # CSV export MUST NOT be cleaned even if clean_pages=True is passed
            integ.export_sql_result(cols, rows, "csv", p_csv, clean_pages=True)
            with open(p_csv, "r", encoding="utf-8-sig") as fp:
                csv_txt = fp.read()
            self.assertIn("Display Obj", csv_txt)

            # 2. SQL SPOOLED_FILE_DATA (ORDINAL_POSITION, SPOOLED_DATA) exported to Excel
            sp_cols = ["ORDINAL_POSITION", "SPOOLED_DATA"]
            sp_rows = [
                {"ORDINAL_POSITION": str(i), "SPOOLED_DATA": ln}
                for i, ln in enumerate(self._DSPOBJD_MULTI_PAGE_SPOOL.splitlines(), start=1)
            ]
            p_sp_xlsx = os.path.join(td, "spool_sql.xlsx")
            sp_stats = {"removed_rows": 0}
            integ.export_sql_result(sp_cols, sp_rows, "xlsx", p_sp_xlsx, clean_pages=True, clean_stats=sp_stats)
            self.assertGreaterEqual(sp_stats["removed_rows"], 5)
            wb3 = openpyxl.load_workbook(p_sp_xlsx)
            ws3 = wb3.active
            sp_texts = [str(r[1] or "") for r in list(ws3.iter_rows(values_only=True))[1:]]
            wb3.close()
            self.assertTrue(any("YWSPMC0R" in t for t in sp_texts))
            self.assertTrue(any("YWSV001C" in t for t in sp_texts))
            self.assertFalse(any("Page     2" in t for t in sp_texts))
            self.assertFalse(any("E N D   O F   L I S T I N G" in t for t in sp_texts))

    def test_v22_30_dsl_roundtrip_and_studio_ui_clean_pages_toggle(self):
        # 1. DSL parse & serialize: default "yes" is omitted cleanly; explicit "no" is preserved on roundtrip
        dsl_in = (
            'mode: none\n'
            '[SETUP]\n'
            'cl_cmd: profile=DB2_CORE | cmd="DSPOBJD OBJ(LIB/Y*) OBJTYPE(*ALL)" | export_fmt=xlsx | export_path="out1.xlsx"\n'
            'cl_cmd: profile=DB2_CORE | cmd="DSPOBJD OBJ(LIB/Y*) OBJTYPE(*ALL)" | export_fmt=xlsx | export_path="out2.xlsx" | export_clean_pages=no\n'
            'sql_exec: profile=DB2_CORE | mode=query | sql="SELECT * FROM T" | export_fmt=xlsx | export_path="out3.xlsx" | export_clean_pages=no\n'
        )
        cfg = core.parse_config(dsl_in)
        s0, s1, s2 = cfg["setup"][0], cfg["setup"][1], cfg["setup"][2]
        self.assertEqual(s0.get("export_clean_pages"), "yes")
        self.assertEqual(s1.get("export_clean_pages"), "no")
        self.assertEqual(s2.get("export_clean_pages"), "no")

        ser = core.serialize_config(cfg)
        lines = [ln.strip() for ln in ser.splitlines() if ln.strip().startswith(("cl_cmd:", "sql_exec:"))]
        self.assertEqual(len(lines), 3)
        self.assertNotIn("export_clean_pages", lines[0])
        self.assertIn("export_clean_pages=no", lines[1])
        self.assertIn("export_clean_pages=no", lines[2])

        cfg2 = core.parse_config(ser)
        self.assertEqual(cfg2["setup"][0].get("export_clean_pages"), "yes")
        self.assertEqual(cfg2["setup"][1].get("export_clean_pages"), "no")
        self.assertEqual(cfg2["setup"][2].get("export_clean_pages"), "no")

        # 2. Studio UI checks: checkbox, badge, zero <input type="number">, balanced divs, zero visible version
        html = ui_mod.HTML_APP
        self.assertIn('data-exp-clean-pages="1"', html)
        self.assertIn("Clean AS/400 Page Breaks (Excel only", html)
        self.assertIn("export_cleaned_rows", html)
        self.assertEqual(re.findall(r'<input[^>]*type=["\']number["\']', html, re.I), [])


class Test73V2231FindDataVerbatimSpacingCleanVarsAndNumericInputFix(unittest.TestCase):
    """v22.31 Final:
    1) Preserve 100% verbatim fixed-width spacing in TempDataStore (_lines & _rows) and Find Data across all modes.
    2) Expose Excel-equivalent clean output variables (CL_CLEAN_OUT/JSON/ROW_COUNT, SQL_CLEAN_OUT/JSON/ROW_COUNT)
       plus optional Find Data data_view=clean while keeping CL_OUT & CL_1 100% raw verbatim untouched.
    3) Fix Find Data grid / Auto-Vars / Debug Vars CSS space collapsing (white-space: pre / pre-wrap) and
       fix numeric text inputs (duration pickers & Visual Pick Ruler) so users can freely delete all digits
       like a 100% normal string input."""

    _DSPFF_MULTI_PAGE_SPOOL = "\n".join([
        "Date printed  21/12/26 20:22:06               DSPFF",
        "Display File Fields                                          Page    1",
        " File . . . . .         SCPF        Format . . . . . . .   SCPFR",
        "   Library  . .         KFILDM3     Length . . . . . . .     718",
        "                                    Number of fields . .     246",
        "File Field information",
        " Field          Length   Position     Text",
        " SCAB           4           1    Account branch",
        " SCAN           6           5    Basic part of account number",
        " SCAS           3          11    Account suffix",
        " SCBALL        15  0       19    The previous day's adjusted balance",
        "Date printed  21/12/26 20:22:06               DSPFF",
        "Display File Fields                                          Page    2",
        " File . . . . .         SCPF        Format . . . . . . .   SCPFR",
        "   Library  . .         KFILDM3     Length . . . . . . .     718",
        "File Field information",
        " Field          Length   Position     Text",
        " SCBALP        15  0       27    The adjusted balance at last profit period end",
        " SCBALC        15  0       35    Current balance",
        "              * * * * *   E N D   O F   L I S T I N G   * * * * *",
    ])

    def test_v22_31_dspff_verbatim_spacing_in_temp_store_and_find_data_all_modes(self):
        tbl_raw = integ.parse_ibmi_cl_output_table(self._DSPFF_MULTI_PAGE_SPOOL, clean_page_breaks=False)
        tbl_clean = integ.parse_ibmi_cl_output_table(self._DSPFF_MULTI_PAGE_SPOOL, clean_page_breaks=True)
        self.assertTrue(tbl_raw["is_table"])
        self.assertTrue(tbl_clean["is_table"])
        self.assertEqual(tbl_raw["columns"], ["FIELD", "LENGTH", "POSITION", "TEXT"])

        store = integ.TempDataStore()
        try:
            res_dict = {
                "ok": True,
                "body": self._DSPFF_MULTI_PAGE_SPOOL,
                "columns": tbl_raw["columns"],
                "rows": tbl_raw["rows"],
                "row_raw_lines": tbl_raw["row_raw_lines"],
                "row_line_nos": tbl_raw["row_line_nos"],
                "clean_line_nos": tbl_clean["clean_line_nos"],
                "clean_row_nos": {
                    ri for ri, lno in enumerate(tbl_raw["row_line_nos"], start=1)
                    if lno in tbl_clean["clean_line_nos"]
                },
                "vars": {"CL_OUT": self._DSPFF_MULTI_PAGE_SPOOL},
            }
            integ.ingest_integration_result_to_temp_store(store, "cl_cmd", "CL_1", res_dict)

            expected_scab_line = " SCAB           4           1    Account branch"
            expected_scan_line = " SCAN           6           5    Basic part of account number"

            # 1) Raw contains search: MUST keep 100% verbatim exact spacing AND enrich structured row cols!
            f_raw = integ.execute_find_data_step(
                {
                    "type": "find_data",
                    "source": "CL_1",
                    "search": "SCAB",
                    "match_mode": "contains",
                    "extract": "F_NAME = pos:1,2,10; F_LEN = pos:1,16,4; F_POS = pos:1,25,6; F_TXT = pos:1,34,30",
                },
                {},
                temp_store=store,
            )
            self.assertTrue(f_raw["ok"])
            self.assertTrue(f_raw["vars"]["FIND_OK"])
            self.assertEqual(f_raw["vars"]["FIND_LINE"], expected_scab_line)
            self.assertEqual(f_raw["vars"]["FIND_ROW_NUM"], 8)
            self.assertEqual(f_raw["vars"]["F_NAME"], "SCAB")
            self.assertEqual(f_raw["vars"]["F_LEN"], "4")
            self.assertEqual(f_raw["vars"]["F_POS"], "1")
            self.assertEqual(f_raw["vars"]["F_TXT"], "Account branch")
            self.assertEqual(int(f_raw["vars"]["F_LEN"]) + int(f_raw["vars"]["F_POS"]), 5)
            # Enriched structured column vars also work seamlessly on raw line search!
            self.assertEqual(f_raw["vars"].get("FIND_COL_FIELD"), "SCAB")
            self.assertEqual(f_raw["vars"].get("FIND_COL_LENGTH"), "4")

            # 2) Column-based col_eq search: MUST ALSO preserve 100% exact verbatim spacing (NEVER collapsed by "  ".join!)
            f_col = integ.execute_find_data_step(
                {
                    "type": "find_data",
                    "source": "CL_1",
                    "search": "SCAN",
                    "match_mode": "col_eq",
                    "col_name": "FIELD",
                    "extract": "F_LEN = pos:1,16,4; F_POS = pos:1,25,6",
                },
                {},
                temp_store=store,
            )
            self.assertTrue(f_col["ok"])
            self.assertTrue(f_col["vars"]["FIND_OK"])
            self.assertEqual(f_col["vars"]["FIND_LINE"], expected_scan_line)
            self.assertEqual(f_col["vars"]["F_LEN"], "6")
            self.assertEqual(f_col["vars"]["F_POS"], "5")
            self.assertEqual(int(f_col["vars"]["F_LEN"]) + int(f_col["vars"]["F_POS"]), 11)

            # 3) Search "SC" in Raw vs Clean view:
            #    Raw view includes Line #3 (" File . . . . .   SCPF ..."), whereas Clean view skips kop/page-breaks!
            f_sc_raw = integ.execute_find_data_step(
                {"type": "find_data", "source": "CL_1", "search": "SC", "match_mode": "contains", "occurrence": "all"},
                {},
                temp_store=store,
            )
            f_sc_clean = integ.execute_find_data_step(
                {
                    "type": "find_data",
                    "source": "CL_1",
                    "search": "SC",
                    "match_mode": "contains",
                    "occurrence": "all",
                    "data_view": "clean",
                },
                {},
                temp_store=store,
            )
            self.assertIn("SCPF", f_sc_raw["vars"]["FIND_ALL_LINES"])
            self.assertNotIn("SCPF", f_sc_clean["vars"]["FIND_ALL_LINES"])
            self.assertEqual(f_sc_clean["vars"]["FIND_COUNT"], 6)
            self.assertEqual(f_sc_clean["vars"]["FIND_LINE_1"], expected_scab_line)
            self.assertEqual(f_sc_clean["vars"]["FIND_LINE_2"], expected_scan_line)
        finally:
            store.close()

    def test_v22_31_sql_temp_store_preserves_uniform_fixed_width_lines(self):
        cols = ["CODE", "QTY", "DESCRIPTION"]
        rows = [
            {"CODE": "A1", "QTY": "10", "DESCRIPTION": "Short"},
            {"CODE": "LONG_CODE_99", "QTY": "2500", "DESCRIPTION": "Longer item name"},
        ]
        store = integ.TempDataStore()
        try:
            integ.ingest_integration_result_to_temp_store(
                store, "sql_exec", "SQL_1", {"ok": True, "columns": cols, "rows": rows, "vars": {}}
            )
            f1 = integ.execute_find_data_step(
                {"type": "find_data", "source": "SQL_1", "search": "A1", "match_mode": "col_eq", "col_name": "CODE"},
                {},
                temp_store=store,
            )
            f2 = integ.execute_find_data_step(
                {"type": "find_data", "source": "SQL_1", "search": "LONG_CODE_99", "match_mode": "col_eq", "col_name": "CODE"},
                {},
                temp_store=store,
            )
            ln1 = f1["vars"]["FIND_LINE"]
            ln2 = f2["vars"]["FIND_LINE"]
            # Column start index for DESCRIPTION MUST be identical across rows of different CODE lengths!
            self.assertEqual(ln1.index("Short"), ln2.index("Longer item name"))
            self.assertEqual(ln1.index("10"), ln2.index("2500"))
        finally:
            store.close()

    def test_v22_31_clean_excel_equivalent_variables_preserve_exact_structure(self):
        # 1) CL Command mock session returning multi-page DSPFF spool
        class _FakeDspffSess:
            def __init__(self, spool_txt):
                self._spool_lines = spool_txt.splitlines()
                self._calls = 0

            def modify(self, sql, params=None, **kwargs):
                return {"ok": True, "affected": 0}

            def query(self, sql, params=None, max_rows=5000):
                su = sql.upper()
                if "JOBLOG_INFO" in su and "MAX(ORDINAL_POSITION)" in su:
                    return {"ok": True, "columns": ["LAST_ORD"], "rows": [{"LAST_ORD": "10"}]}
                if "JOBLOG_INFO" in su:
                    return {"ok": True, "columns": [], "rows": []}
                if "SPOOLED_FILE_INFO" in su:
                    self._calls += 1
                    if self._calls == 1:
                        return {"ok": True, "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"], "rows": []}
                    return {
                        "ok": True,
                        "columns": ["SPOOLED_FILE_NAME", "SPOOLED_FILE_NUMBER", "QUALIFIED_JOB_NAME"],
                        "rows": [{"SPOOLED_FILE_NAME": "QSYSPRT", "SPOOLED_FILE_NUMBER": "1", "QUALIFIED_JOB_NAME": "123456/HEND/QZDASOINIT"}],
                    }
                if "SPOOLED_FILE_DATA" in su:
                    return {
                        "ok": True,
                        "columns": ["SPOOLED_DATA"],
                        "rows": [{"SPOOLED_DATA": ln} for ln in self._spool_lines],
                    }
                return {"ok": True, "columns": [], "rows": []}

            def close(self, rollback_uncommitted=False):
                pass

        fake_sess = _FakeDspffSess(self._DSPFF_MULTI_PAGE_SPOOL)
        with tempfile.TemporaryDirectory() as td:
            xlsx_p = os.path.join(td, "dspff_clean.xlsx")
            res = integ.execute_cl_cmd_step(
                {
                    "type": "cl_cmd",
                    "cmd": "DSPFF FILE(KFILDM3/SCPF)",
                    "export_fmt": "xlsx",
                    "export_path": xlsx_p,
                },
                {},
                session_override=fake_sess,
            )
            self.assertTrue(res["ok"])
            v = res["vars"]
            # Raw CL_OUT MUST stay 100% raw verbatim (includes Page 1 & Page 2 kop)
            self.assertIn("Page    1", v["CL_OUT"])
            self.assertIn("Page    2", v["CL_OUT"])
            self.assertIn("File . . . . .", v["CL_OUT"])

            # CL_CLEAN_OUT MUST strip kop & page breaks while keeping 100% identical fixed-width spacing!
            clean_out = v["CL_CLEAN_OUT"]
            self.assertNotIn("Date printed", clean_out)
            self.assertNotIn("Page    2", clean_out)
            self.assertNotIn("File . . . . .", clean_out)
            self.assertNotIn("E N D   O F   L I S T I N G", clean_out)
            clean_lines = clean_out.splitlines()
            self.assertEqual(clean_lines[0], " Field          Length   Position     Text")
            self.assertEqual(clean_lines[1], " SCAB           4           1    Account branch")
            self.assertEqual(clean_lines[-1], " SCBALC        15  0       35    Current balance")
            self.assertEqual(len(clean_lines), 7)  # 1 header + 6 data rows

            # CL_CLEAN_JSON & CL_CLEAN_ROW_COUNT MUST match Excel .xlsx rows 1:1
            clean_rows = json.loads(v["CL_CLEAN_JSON"])
            self.assertEqual(v["CL_CLEAN_ROW_COUNT"], 6)
            self.assertEqual(len(clean_rows), 6)
            self.assertEqual([r["FIELD"] for r in clean_rows], ["SCAB", "SCAN", "SCAS", "SCBALL", "SCBALP", "SCBALC"])

            import openpyxl
            wb = openpyxl.load_workbook(xlsx_p)
            ws = wb.active
            xl_fields = [r[0] for r in list(ws.iter_rows(values_only=True))[1:]]
            wb.close()
            self.assertEqual(xl_fields, ["SCAB", "SCAN", "SCAS", "SCBALL", "SCBALP", "SCBALC"])

        # 2) SQL Query step MUST also populate SQL_CLEAN_OUT, SQL_CLEAN_JSON, SQL_CLEAN_ROW_COUNT
        import sqlite3
        with tempfile.TemporaryDirectory() as td:
            db_p = os.path.join(td, "test.db")
            con = sqlite3.connect(db_p)
            con.execute("CREATE TABLE t_bal (ACC TEXT, AMT INTEGER)")
            con.executemany("INSERT INTO t_bal VALUES (?, ?)", [("ACC001", 1000), ("ACC002", 2500)])
            con.commit()
            con.close()
            r_sql = integ.execute_sql_step(
                {
                    "type": "sql_exec",
                    "driver": "sqlite",
                    "db_path": db_p,
                    "mode": "query",
                    "sql": "SELECT ACC, AMT FROM t_bal ORDER BY ACC",
                },
                {},
            )
            self.assertTrue(r_sql["ok"])
            sv = r_sql["vars"]
            self.assertEqual(sv["SQL_CLEAN_ROW_COUNT"], 2)
            self.assertEqual(json.loads(sv["SQL_CLEAN_JSON"]), json.loads(sv["SQL_JSON"]))
            self.assertIn("ACC001", sv["SQL_CLEAN_OUT"])
            self.assertIn("2500", sv["SQL_CLEAN_OUT"])

    def test_v22_31_dsl_roundtrip_data_view_and_builtin_clean_vars(self):
        for vname in (
            "CL_CLEAN_OUT", "CL_CLEAN_JSON", "CL_CLEAN_ROW_COUNT",
            "SQL_CLEAN_OUT", "SQL_CLEAN_JSON", "SQL_CLEAN_ROW_COUNT",
        ):
            self.assertTrue(core.is_builtin_var(vname), f"{vname} should be built-in")
            self.assertIn(f'"{vname}"', ui_mod.HTML_APP)

        dsl_in = (
            'mode: none\n'
            '[SETUP]\n'
            'find_data: source="CL_1" | search="SCAB"\n'
            'find_data: source="CL_1" | search="SC" | occurrence=all | data_view=clean\n'
        )
        cfg = core.parse_config(dsl_in)
        self.assertEqual(cfg["setup"][0].get("data_view"), "raw")
        self.assertEqual(cfg["setup"][1].get("data_view"), "clean")
        ser = core.serialize_config(cfg)
        f_lines = [ln.strip() for ln in ser.splitlines() if ln.strip().startswith("find_data:")]
        self.assertEqual(len(f_lines), 2)
        self.assertNotIn("data_view=", f_lines[0])
        self.assertIn("data_view=clean", f_lines[1])

    def test_v22_31_studio_ui_pre_spacing_and_string_like_numeric_editing(self):
        html = ui_mod.HTML_APP
        # 1) Find Data grid & Auto-Vars & Debug Vars MUST preserve exact fixed-width spaces (white-space: pre / pre-wrap)
        self.assertIn(".sql-grid-table tbody td.sql-verbatim-td", html)
        m_td_css = re.search(r"\.sql-grid-table tbody td\s*\{([^}]+)\}", html)
        self.assertIsNotNone(m_td_css)
        self.assertIn("white-space: pre;", m_td_css.group(1))
        self.assertNotIn("white-space: nowrap;", m_td_css.group(1))
        self.assertIn("sql-verbatim-td", html)
        self.assertIn("white-space:pre-wrap;word-break:break-word;", html)

        # 2) Numeric text inputs MUST allow deleting all digits freely while typing (no forced "1" overwrite on input!)
        self.assertNotIn('if (!numEl.value) numEl.value = "1";', html)
        self.assertIn("allowEmptyInput", html)
        self.assertIn("syncPosUI(false, el)", html)
        self.assertIn("if (lInp !== skipInputEl)", html)
        self.assertIn("if (sInp && sInp !== skipInputEl)", html)
        self.assertIn("if (lenInp && lenInp !== skipInputEl)", html)

        # 3) Clean output tags & Find Data data_view selector present with English-only <option> labels
        self.assertIn("[CL_CLEAN_OUT]", html)
        self.assertIn("[CL_CLEAN_JSON]", html)
        self.assertIn("[SQL_CLEAN_OUT]", html)
        self.assertIn('data-k="data_view"', html)
        self.assertIn("Raw (Exact Text)", html)
        self.assertIn("Clean (No Page Breaks)", html)

        # 4) Global UI Quality Gates: zero <input type="number">, copyright intact, balanced <div>, valid JS syntax
        self.assertEqual(re.findall(r'<input[^>]*type=["\']number["\']', html, re.I), [])
        self.assertIn("Copyright &copy; Hendrawan CBS 2026.", html)
        scripts = re.findall(r"<script[^>]*>(.*?)</script>", html, re.S | re.I)
        self.assertTrue(len(scripts) >= 1)
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write("\n;\n".join(scripts))
            js_path = tf.name
        try:
            chk = subprocess.run(["node", "--check", js_path], capture_output=True, text=True)
            self.assertEqual(chk.returncode, 0, f"JS syntax error:\n{chk.stderr}")
        finally:
            try:
                os.unlink(js_path)
            except Exception:
                pass


if __name__ == "__main__":
    unittest.main(verbosity=2)




